import argparse
from pathlib import Path
import sys

from rvc.lib.tools.dataset_builder import DatasetError, MODELS, build_dataset


def main():
    parser = argparse.ArgumentParser(description="Prepare RVC training WAV files from audio, video or a media URL.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="Local audio or video file.")
    source.add_argument("--url", help="Media URL supported by yt-dlp.")
    parser.add_argument("--output", type=Path, required=True, help="A new output directory.")
    parser.add_argument("--mode", choices=["mvsep", "demucs", "local", "split"], required=True,
                        help="MVSep or local RX 7600 separation, silence slicing, or 10-minute WAV splitting.")
    parser.add_argument("--model", type=int, choices=MODELS, default=40, help="MVSep model: 40 BS Roformer, 20 Demucs4 HT.")
    parser.add_argument("--threshold", type=float, default=-40, help="Silence threshold in dBFS (default -40).")
    parser.add_argument("--min-silence", type=float, default=0.45, help="Minimum silence in seconds (default 0.45).")
    parser.add_argument("--min-clip", type=float, default=1, help="Minimum clip activity in seconds (default 1).")
    parser.add_argument("--wait-minutes", type=float, default=90, help="MVSep wait limit per part (default 90 minutes).")
    args = parser.parse_args()

    def report(stage, done, total):
        parts = f" ({done}/{total})" if total is not None else ""
        print(f"{stage}{parts}", flush=True)

    try:
        count, seconds = build_dataset(
            source=args.input, url=args.url, output=args.output, mode=args.mode, model=args.model,
            threshold=args.threshold, min_silence=args.min_silence, min_clip=args.min_clip,
            wait_minutes=args.wait_minutes, report=report,
        )
    except (DatasetError, OSError) as error:
        print(f"Dataset preparation failed: {error}", file=sys.stderr)
        return 1
    print(f"Saved {count} WAV files ({seconds:.1f} s) to {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
