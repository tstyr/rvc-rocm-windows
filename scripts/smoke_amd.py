"""Run one isolated FP32 RVC epoch and verify the resulting files."""

import argparse
import hashlib
import json
import math
import os
import shutil
from pathlib import Path

from rvc.lib.amd_runtime import configure_miopen, rx7600_device, write_amd_progress


def verify_checkpoint(path, initial_path, torch):
    trained = torch.load(path, map_location="cpu", weights_only=True)
    initial = torch.load(initial_path, map_location="cpu", weights_only=True)["model"]
    weights = trained["model"]
    if not all(torch.isfinite(value).all().item() for value in weights.values()):
        raise FloatingPointError("Non-finite checkpoint weights.")
    changed = any(
        not torch.equal(value, initial[name])
        for name, value in weights.items()
        if name in initial and value.is_floating_point() and value.shape == initial[name].shape
    )
    states = trained["optimizer"]["state"].values()
    if not changed or not any(state.get("step", 0) > 0 for state in states):
        raise RuntimeError("Checkpoint weights or AdamW state did not advance.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="Run directory created by report-amd.bat")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    work = args.work.resolve()
    report_root = root / "logs" / "community-reports"
    if work.parent != report_root.resolve() or not work.is_dir():
        parser.error("Expected a run directory inside logs/community-reports.")

    name = f"community-smoke-{work.name}"
    experiment = work / name
    report_path = work / "smoke-status.json"
    result = {"stages": {}, "precision": "FP32", "batch_size": 1}

    def status(stage, outcome):
        result["stages"][stage] = outcome
        write_amd_progress(report_path, result)

    status("prerequisites", "running")
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise RuntimeError("FFmpeg and ffprobe must be available on PATH.")
    # Use the installed model files and give this run its own config and logs.
    config = work / "smoke-config.json"
    with config.open("x", encoding="utf-8") as file:
        file.write("{}\n")
    os.environ.update(
        APPLIO_ROOT=str(root),
        APPLIO_CODE_ROOT=str(root),
        APPLIO_CONFIG_FILE=str(config),
        APPLIO_LOGS_DIR=str(work),
        APPLIO_AMD_NATIVE="1",
        APPLIO_AMD_PRECISION="fp32",
        HF_HUB_OFFLINE="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
    )
    configure_miopen()
    import core
    from rvc.lib.tools.prerequisites_download import AMD_ASSET_HASHES, folder_mapping_list

    for asset, expected_hash in AMD_ASSET_HASHES.items():
        directory, filename = asset.rsplit("/", 1)
        path = root / folder_mapping_list[f"{directory}/"] / filename
        if not path.is_file():
            raise RuntimeError("Required smoke-test model assets are missing. Run setup first.")
        with path.open("rb") as file:
            if hashlib.file_digest(file, "sha256").hexdigest() != expected_hash:
                raise RuntimeError("Required smoke-test model assets failed checksum verification.")
    pretrain = [root / folder_mapping_list["pretrained_v2/"] / f"f0{kind}40k.pth" for kind in "GD"]
    fixtures = root / "tests" / "fixtures" / "community-smoke"
    status("prerequisites", "pass")

    status("preprocessing", "running")
    core.run_preprocess_script(name, str(fixtures / "train"), 40000, 1, "Skip", False, 3.0, 0.3)
    clips = sorted((experiment / "sliced_audios").glob("*.wav"))
    if len(clips) != 4:
        raise RuntimeError("Preprocessing did not produce four training clips.")
    status("preprocessing", "pass")

    status("features", "running")
    core.run_extract_script(name, "rmvpe", 1, "-", 40000, "contentvec", include_mutes=0)
    features = sorted((experiment / "extracted").glob("*.npy"))
    filelist = experiment / "filelist.txt"
    if len(features) != len(clips) or not filelist.is_file() or len(
        filelist.read_text(encoding="utf-8").splitlines()
    ) != len(clips):
        raise RuntimeError("Feature extraction did not prepare each training clip.")
    status("features", "pass")

    status("training", "running")
    progress_file = experiment / "amd-progress.json"
    export_error = None
    try:
        core.run_train_script(
            name, save_every_epoch=1, save_only_latest=True, save_every_weights=False,
            total_epoch=1, sample_rate=40000, batch_size=1, gpu="-",
            pretrained=True, cleanup=False, index_algorithm="Flat", amd_precision="fp32",
            custom_pretrained=True, g_pretrained_path=str(pretrain[0]), d_pretrained_path=str(pretrain[1]),
        )
    except (RuntimeError, OSError) as error:
        if not progress_file.is_file() or not json.loads(
            progress_file.read_text(encoding="utf-8")
        ).get("model"):
            raise
        export_error = error
    progress = json.loads(progress_file.read_text(encoding="utf-8"))
    if progress["epoch"] != 1 or progress["step"] <= 0:
        raise RuntimeError("The smoke training epoch did not complete.")
    if not all(math.isfinite(progress[key]) for key in ("loss_g", "loss_d", "last_epoch_seconds")):
        raise FloatingPointError("Non-finite training metrics.")
    if progress["last_epoch_seconds"] <= 0 or progress["vram_peak"] <= 0:
        raise RuntimeError("Invalid GPU training metrics.")

    import torch

    for kind, initial_path in zip("GD", pretrain, strict=True):
        checkpoint, = experiment.glob(f"{kind}_*.pth")
        verify_checkpoint(checkpoint, initial_path, torch)
    result.update(
        steps=progress["step"],
        epoch_seconds=round(progress["last_epoch_seconds"], 3),
        steps_per_second=round(progress["step"] / progress["last_epoch_seconds"], 3),
        peak_reserved_bytes=progress["vram_peak"],
    )
    status("training", "pass")

    status("exports", "running")
    if export_error is not None:
        raise export_error
    if progress["status"] != "complete":
        raise RuntimeError("Export did not complete.")
    import faiss
    import numpy as np

    model_path = root / "output" / f"{name}.pth"
    index_path = model_path.with_suffix(".index")
    if not model_path.is_file() or model_path.stat().st_size <= 0:
        raise RuntimeError("The inference PTH is missing.")
    index = faiss.read_index(str(index_path))
    query = np.ascontiguousarray(np.load(features[0], allow_pickle=False)[:1], dtype=np.float32)
    if not index.ntotal or index.d != 768 or query.shape != (1, 768):
        raise RuntimeError("Invalid RVC v2 FAISS index.")
    distances, neighbors = index.search(query, 1)
    if not np.isfinite(distances).all() or neighbors[0, 0] < 0:
        raise RuntimeError("The FAISS search did not return a valid match.")
    status("exports", "pass")

    status("conversion", "running")
    import soundfile as sf

    converter = core.import_voice_converter()
    if converter.config.device != str(rx7600_device()):
        raise RuntimeError("Smoke inference did not select the RX 7600.")
    converted = work / "held-out-converted.wav"
    converter.convert_audio(
        audio_input_path=str(fixtures / "held-out.wav"), audio_output_path=str(converted),
        model_path=str(model_path), index_path=str(index_path), f0_method="rmvpe",
        embedder_model="contentvec", index_rate=0.5,
    )
    waveform, sample_rate = sf.read(converted)
    if sample_rate != 40000 or not waveform.size or not np.isfinite(waveform).all() or not waveform.any():
        raise RuntimeError("Invalid converted WAV.")
    status("conversion", "pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
