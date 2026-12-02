from importlib.util import find_spec
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.parse import urljoin, urlsplit
import wave


SAMPLE_RATE = 40_000
UPLOAD_SECONDS = 600
MIN_CLIP_SECONDS = 1
MAX_CLIP_SECONDS = 10
SILENCE_PADDING_SECONDS = 0.09
API = "https://mvsep.com/api"
MODELS = {40: "BS Roformer", 20: "Demucs4 HT"}
WORK_PREFIX = ".dataset-work-"
COPY_FRAMES = SAMPLE_RATE * 5
MAX_STEM_BYTES = 128 * 1024 * 1024


class DatasetError(RuntimeError):
    pass


def dataset_folder_name(name):
    name = name.strip()
    if not re.fullmatch(r"[\w-]{1,80}", name) or re.fullmatch(
        r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])", name, re.IGNORECASE
    ):
        raise DatasetError("Use a dataset name with only letters, numbers, underscores or hyphens (up to 80 characters).")
    return name


def _public_media_url(url):
    try:
        parsed = urlsplit(url)
        valid = parsed.scheme in {"http", "https"} and parsed.hostname and parsed.username is None
    except ValueError:
        valid = False
    if not valid:
        raise DatasetError("Enter an HTTP or HTTPS media URL without credentials.")
    return url


def _run(tool, args, stage):
    exe = shutil.which(tool)
    if not exe:
        raise DatasetError(f"Add {tool} to PATH.")
    try:
        result = subprocess.run(
            [exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        )
    except OSError:
        raise DatasetError(f"Could not start {tool}.") from None
    if result.returncode:
        raise DatasetError(f"{stage} ({tool} exit code {result.returncode}).")
    return result.stderr


def _download_source(url, work):
    _run("yt-dlp", [
        "--ignore-config", "--no-playlist", "--playlist-items", "1", "--no-progress",
        "--no-mtime", "--no-cache-dir", "--retries", "3", "--socket-timeout", "30",
        "-f", "bestaudio/best", "-o", str(work / "source.%(ext)s"), "--", _public_media_url(url),
    ], "Download failed. Check the URL, yt-dlp version and runtime requirements for the site")
    files = list(work.glob("source.*"))
    if len(files) != 1 or not files[0].is_file():
        raise DatasetError("yt-dlp did not produce a single media file.")
    return files[0]


def _decode(source, target, channels, output_format):
    _run("ffmpeg", [
        "-hide_banner", "-nostdin", "-loglevel", "error", "-y", "-protocol_whitelist", "file",
        "-i", str(source), "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "pcm_s16le",
        "-ar", str(SAMPLE_RATE), "-ac", str(channels), "-f", output_format, str(target),
    ], "Audio decoding failed. Check that the file contains a readable audio stream")


def _upload_chunks(source, work):
    """Use PCM frame counts to keep the final block and avoid segment rounding."""
    pcm = work / "upload.pcm"
    channels, width = 2, 2
    _decode(source, pcm, channels, "s16le")
    frame_bytes = channels * width
    total_frames = pcm.stat().st_size // frame_bytes
    if not total_frames:
        raise DatasetError("The input audio is empty.")
    chunk_frames = SAMPLE_RATE * UPLOAD_SECONDS
    total = (total_frames + chunk_frames - 1) // chunk_frames
    with pcm.open("rb") as audio:
        for i in range(1, total + 1):
            chunk = work / f"part_{i:04d}.wav"
            remaining = min(total_frames - (i - 1) * chunk_frames, chunk_frames)
            with wave.open(str(chunk), "wb") as wav:
                wav.setparams((channels, width, SAMPLE_RATE, 0, "NONE", "not compressed"))
                while remaining:
                    frames = min(remaining, COPY_FRAMES)
                    wav.writeframesraw(audio.read(frames * frame_bytes))
                    remaining -= frames
            yield i, total, chunk


def _clip_ranges(log, frames, min_seconds):
    # silencedetect only reports continuous quiet intervals at or above its duration.
    events = re.findall(r"silence_(start|end):\s*([+\-\d.eE]+)", log)
    start = 0
    speech = []
    for kind, seconds in events:
        sample = max(0, min(frames, round(float(seconds) * SAMPLE_RATE)))
        if kind == "start" and sample > start:
            speech.append((start, sample))
        if kind == "end":
            start = sample
    if start < frames and (not events or events[-1][0] != "start"):
        speech.append((start, frames))

    margin = round(SILENCE_PADDING_SECONDS * SAMPLE_RATE)
    smallest = round(min_seconds * SAMPLE_RATE)
    largest = MAX_CLIP_SECONDS * SAMPLE_RATE
    for first, last in speech:
        if last - first < smallest:
            continue
        first, last = max(0, first - margin), min(frames, last + margin)
        length = last - first
        pieces = (length + largest - 1) // largest
        for i in range(pieces):
            yield first + i * length // pieces, first + (i + 1) * length // pieces


def _write_clips(source, work, output, prefix, threshold, min_silence, min_clip):
    mono = work / "mono.wav"
    _decode(source, mono, 1, "wav")
    log = _run("ffmpeg", [
        "-hide_banner", "-nostdin", "-i", str(mono), "-af",
        f"silencedetect=noise={threshold}dB:duration={min_silence}", "-f", "null", "-",
    ], "Silence detection failed")
    count, frames = 0, 0
    with wave.open(str(mono), "rb") as wav:
        for count, (first, last) in enumerate(_clip_ranges(log, wav.getnframes(), min_clip), 1):
            wav.setpos(first)
            with wave.open(str(output / f"{prefix}_{count:04d}.wav"), "wb") as clip:
                clip.setparams(wav.getparams())
                clip.writeframes(wav.readframes(last - first))
            frames += last - first
    mono.unlink()
    return count, frames


def _mvsep_url(url):
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme == "https" and parsed.username is None and parsed.port in (None, 443)
                and (host == "mvsep.com" or host.endswith(".mvsep.com"))):
            return url
    except ValueError:
        pass
    raise DatasetError("MVSep returned an invalid download address.")


def _vocals_url(files):
    for stem in files if isinstance(files, list) else []:
        if not isinstance(stem, dict):
            continue
        url = stem.get("url")
        if isinstance(url, str) and str(stem.get("type", "")).strip().lower() in {"vocals", "vocal"}:
            return _mvsep_url(url)
    raise DatasetError("MVSep returned no vocal stem for the selected model.")


def _api_json(response, stage):
    if not 200 <= response.status_code < 300:
        help_text = {
            400: "Check the model, account limits and API availability.",
            401: "Check your MVSep API token.",
            403: "Check your MVSep account's access to this model and format.",
            429: "Wait for the MVSep rate or job limit to reset.",
        }.get(response.status_code, "Check the MVSep service status.")
        raise DatasetError(f"MVSep {stage}: HTTP {response.status_code}. {help_text}")
    try:
        payload = response.json()
    except ValueError:
        raise DatasetError(f"MVSep returned invalid JSON during {stage}.") from None
    if not isinstance(payload, dict) or not payload.get("success"):
        raise DatasetError(f"MVSep rejected {stage}. Check your token, credits and queue in MVSep.")
    if not isinstance(payload.get("data"), dict):
        raise DatasetError(f"MVSep returned an invalid {stage} response.")
    return payload


def _download_vocals(session, url, target):
    for _ in range(5):
        with session.get(url, stream=True, timeout=(15, 120), allow_redirects=False) as response:
            if response.is_redirect and "Location" in response.headers:
                url = _mvsep_url(urljoin(url, response.headers["Location"]))
                continue
            if response.status_code != 200:
                raise DatasetError(f"MVSep vocal download failed (HTTP {response.status_code}).")
            size = 0
            with target.open("wb") as output:
                for block in response.iter_content(chunk_size=256 * 1024):
                    size += len(block)
                    if size > MAX_STEM_BYTES:
                        raise DatasetError("MVSep vocal download exceeds the expected file size.")
                    output.write(block)
            if not size:
                raise DatasetError("MVSep returned an empty vocal file.")
            return
    raise DatasetError("MVSep vocal download redirected too many times.")


def _separate(chunk, target, token, model, wait_minutes, report):
    import requests

    try:
        with requests.Session() as session:
            with chunk.open("rb") as audio, session.post(
                API + "/separation/create",
                data={"api_token": token, "sep_type": str(model), "output_format": "2", "is_demo": "0"},
                files={"audiofile": (chunk.name, audio, "audio/wav")},
                timeout=(15, 300), allow_redirects=False,
            ) as response:
                job = _api_json(response, "upload")["data"].get("hash")
            if not isinstance(job, str) or not job:
                raise DatasetError("MVSep returned no job ID.")
            report("Waiting for MVSep")
            deadline = time.monotonic() + wait_minutes * 60
            while time.monotonic() < deadline:
                with session.get(
                    API + "/separation/get", params={"hash": job}, timeout=(15, 30), allow_redirects=False
                ) as response:
                    result = _api_json(response, "status check")
                status = result.get("status")
                if status == "done":
                    _download_vocals(session, _vocals_url(result["data"].get("files")), target)
                    return
                if status not in {"waiting", "processing", "distributing", "merging"}:
                    raise DatasetError("MVSep did not finish the separation. Check the job in MVSep.")
                time.sleep(5)
    except requests.RequestException:
        raise DatasetError("MVSep connection failed. Check the account history before sending again.") from None
    raise DatasetError("MVSep wait limit reached. The job may still be running on MVSep.")


def _separate_local(source, target, report):
    report("Loading local Demucs", 0, None)
    with TemporaryFile() as errors, subprocess.Popen(
        [sys.executable, "-X", "utf8", "-m", "rvc.lib.tools.local_vocals", str(source), str(target)],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors,
        encoding="utf-8", errors="replace",
    ) as worker:
        for line in worker.stdout:
            match = re.fullmatch(r"(\d+) (\d+)", line.strip())
            if match:
                done, total = map(int, match.groups())
                report("Separating vocals on RX 7600", done, total)
        if worker.wait():
            errors.seek(0, os.SEEK_END)
            errors.seek(max(0, errors.tell() - 4096))
            details = errors.read().decode("utf-8", errors="replace")
            if "out of memory" in details.lower():
                raise DatasetError("Local Demucs ran out of GPU memory. Stop other GPU tasks and retry.")
            if "ROCm could not detect" in details or "Windows ROCm PyTorch is required" in details:
                raise DatasetError("Local Demucs requires Windows ROCm and an RX 7600. Run diagnose-amd.bat.")
            if "HTTPError" in details or "URLError" in details:
                raise DatasetError("Could not download the Demucs model weights. Check the network and retry.")
            raise DatasetError("Local Demucs failed. Check the AMD setup and input audio.")


def build_dataset(*, output, source=None, url=None, mode="mvsep", token=None, model=40,
                  threshold=-40, min_silence=0.45, min_clip=MIN_CLIP_SECONDS,
                  wait_minutes=90, report=lambda _stage, _done, _total: None):
    """Write a complete set of WAV files into a new directory."""
    if bool(source) == bool(url):
        raise DatasetError("Choose one local file or one media URL.")
    if mode not in {"mvsep", "local", "split", "demucs"} or (mode == "mvsep" and model not in MODELS):
        raise DatasetError("Choose a supported preparation mode and MVSep model.")
    if mode == "demucs" and not find_spec("demucs"):
        raise DatasetError("Local Demucs is missing. Run update-amd.ps1 in the project folder.")
    token = (token or "").strip() or os.environ.get("MVSEP_API_TOKEN", "").strip()
    if mode == "mvsep" and not token:
        raise DatasetError("Enter your MVSep API token or set MVSEP_API_TOKEN.")
    if not (-80 <= threshold <= -10 and 0.1 <= min_silence <= 5 and 1 <= min_clip <= 5
            and math.isfinite(wait_minutes) and wait_minutes > 0):
        raise DatasetError("Check the silence and clip settings.")
    if source and not Path(source).is_file():
        raise DatasetError("The local audio or video file does not exist.")
    output = Path(os.path.abspath(output))
    if output.exists() or output.is_symlink():
        raise DatasetError("The destination already exists. Choose a new dataset name or folder.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=WORK_PREFIX, dir=output.parent) as temporary:
        work = Path(temporary)
        ready = work / "ready"
        ready.mkdir()
        if url:
            report("Downloading audio", 0, None)
            source = _download_source(url, work)
        else:
            source = Path(source).resolve()
        report("Reading audio", 0, None)
        if mode in {"demucs", "local"}:
            if mode == "demucs":
                stem = work / "vocals.wav"
                _separate_local(source, stem, report)
                source = stem
            report("Writing WAV files", 0, None)
            count, frames = _write_clips(source, work, ready, "clip", threshold, min_silence, min_clip)
        else:
            count, frames = 0, 0
            for i, total, chunk in _upload_chunks(source, work):
                if mode == "split":
                    chunk.rename(ready / chunk.name)
                    with wave.open(str(ready / chunk.name), "rb") as wav:
                        frames += wav.getnframes()
                    count += 1
                    report("Writing WAV files", i, total)
                    continue
                try:
                    stem = work / "vocals.flac"
                    report("Sending to MVSep", i - 1, total)
                    _separate(chunk, stem, token, model, wait_minutes, lambda stage: report(stage, i - 1, total))
                    clips, samples = _write_clips(stem, work, ready, f"part_{i:04d}", threshold, min_silence, min_clip)
                    count += clips
                    frames += samples
                    stem.unlink()
                    chunk.unlink()
                    report("Writing WAV files", i, total)
                except DatasetError as error:
                    raise DatasetError(f"Part {i}/{total}: {error}") from None
        if not count:
            raise DatasetError("No clips passed the silence and minimum length settings.")
        if output.exists() or output.is_symlink():
            raise DatasetError("The destination already exists. Choose a new dataset name or folder.")
        ready.rename(output)
    return count, frames / SAMPLE_RATE
