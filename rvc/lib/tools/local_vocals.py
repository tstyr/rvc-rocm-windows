"""Run Demucs vocal separation in an isolated ROCm worker process."""

import argparse
from pathlib import Path
import random
import sys

from rvc.lib.amd_runtime import configure_miopen, rx7600_device


def separate(source, output):
    configure_miopen()

    import soundfile as sf
    import torch
    from demucs.apply import apply_model
    from demucs.audio import AudioFile
    from demucs.pretrained import get_model

    device = rx7600_device()
    torch.hub.set_dir(str(Path(sys.prefix) / "demucs-cache"))
    torch.set_num_threads(3)
    random.seed(10)
    model = get_model("htdemucs").eval().to(device)
    vocal_index = model.sources.index("vocals")
    audio = AudioFile(source)
    rate = model.samplerate
    frames = round(audio.duration * rate)
    if frames <= 0:
        raise ValueError("The input audio is empty.")

    block = 60 * rate
    offsets = range(0, frames, block)
    print(0, len(offsets), flush=True)
    with sf.SoundFile(str(output), "w", samplerate=rate, channels=1, subtype="FLOAT") as stem:
        for part, offset in enumerate(offsets, 1):
            # Decode one extra second on each side and trim it after separation.
            first = max(0, offset - rate)
            end = min(frames, offset + block)
            last = min(frames, end + rate)
            signal = audio.read(
                seek_time=first / rate, duration=(last - first + 0.25) / rate,
                streams=0, samplerate=rate, channels=model.audio_channels,
            )
            reference = signal.mean(0)
            average, deviation = reference.mean(), reference.std()
            if deviation > 1e-7:
                signal.sub_(average).div_(deviation)
                with torch.inference_mode():
                    stems = apply_model(model, signal[None], device=device, shifts=1, split=True, overlap=0.25)[0]
                vocals = stems[vocal_index].mean(0).mul_(deviation).add_(average)
                del stems
                if not torch.isfinite(vocals).all():
                    raise ValueError(f"Demucs produced invalid samples in part {part}.")
            else:
                vocals = torch.zeros(signal.shape[-1], dtype=signal.dtype)
            stem.write(vocals[offset - first : end - first].numpy())
            print(part, len(offsets), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    separate(args.source, args.output)


if __name__ == "__main__":
    main()
