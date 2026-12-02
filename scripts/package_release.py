"""Build a source ZIP from a Git tree and reject local runtime artifacts."""

import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


REQUIRED = {
    "LICENSE", "README.md", "README.ja.md", "THIRD_PARTY_NOTICES.md", "SECURITY.md",
    "TERMS_OF_USE.md", "licenses/RVC-WebUI-MIT.txt", "licenses/TorchDistX-BSD-3-Clause.txt",
    "licenses/VITS-MIT.txt", "licenses/HiFi-GAN-MIT.txt", "licenses/OpenVPI-audio-slicer-MIT.txt",
    "docs/release-v0.1.0.md", "docs/release-v0.1.0.ja.md", "docs/release-audit.ja.md",
    "assets/ui/Syne-OFL.txt", "assets/ui/LUCIDE-LICENSE.txt", ".github/workflows/ci.yml",
    "app.py", "core.py", "install-amd.ps1", "install-amd.bat",
    "start-amd.bat", "diagnose-amd.bat", "update-amd.ps1", "requirements-amd.txt",
    "report-amd.bat", "scripts/report-amd.ps1", "scripts/smoke_amd.py",
    "docs/community-testing.md", ".github/ISSUE_TEMPLATE/gpu-compatibility.yml",
    "tests/fixtures/community-smoke/README.md",
    "requirements-rocm.txt", "scripts/amd-environment.ps1", "scripts/launch-amd.ps1",
    "scripts/diagnose_amd.py", "rvc/train/train.py",
    "scripts/prepare_dataset.py", "rvc/lib/tools/dataset_builder.py", "tabs/train/dataset_builder.py",
    "docs/dataset-builder.md", "rvc/lib/tools/local_vocals.py",
    "logs/mute/sliced_audios/mute40000.wav",
}
PRIVATE_DIRS = {
    ".git", ".vs", "__pycache__", "output", "dist", "node_modules",
    "assets/datasets", "rvc/models", "logs/reference", ".applio-update",
}
MEDIA_SUFFIXES = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".npy", ".npz"}
RUNTIME_SUFFIXES = {
    ".pth", ".pt", ".th", ".index", ".ckpt", ".onnx", ".bin", ".safetensors", ".whl",
    ".exe", ".dll", ".zip", ".log", ".part", ".pyc", ".pem", ".key", ".pfx",
}
SILENCE = re.compile(
    r"logs/mute(?:_spin(?:-v2)?)?/(?:sliced_audios(?:_16k)?/mute\d*\.wav|"
    r"extracted/mute\.npy|f0(?:_voiced)?/mute\.wav\.npy)"
)
SMOKE_FIXTURES = {
    "tests/fixtures/community-smoke/held-out.wav",
    *(f"tests/fixtures/community-smoke/train/{index:02}.wav" for index in range(1, 5)),
}


def validate_archive(archive, prefix):
    with ZipFile(archive) as bundle:
        files = set()
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            if (
                not path.parts or path.parts[0] != prefix or ".." in path.parts
                or "\\" in entry.filename or stat.S_ISLNK(entry.external_attr >> 16)
            ):
                raise ValueError(f"Unsafe archive member: {entry.filename}")
            if entry.is_dir():
                continue
            inner = PurePosixPath(*path.parts[1:])
            name = inner.as_posix()
            private_path = any(
                name == folder or name.startswith(folder + "/") for folder in PRIVATE_DIRS
            )
            if (
                private_path or any(part.startswith((".venv", ".env")) or part == ".vs" for part in inner.parts)
                or name in {".amd-runtime", ".amd-runtime.previous", "assets/config.json", ".netrc"}
                or name.endswith(".part.json") or inner.suffix.lower() in RUNTIME_SUFFIXES
            ):
                raise ValueError(f"Unexpected runtime file: {name}")
            if (
                (inner.parts[0] == "logs" or inner.suffix.lower() in MEDIA_SUFFIXES)
                and not SILENCE.fullmatch(name)
                and name not in SMOKE_FIXTURES
            ):
                raise ValueError(f"Unexpected audio or dataset file: {name}")
            if name in files:
                raise ValueError(f"Duplicate archive member: {name}")
            files.add(name)
        missing = (REQUIRED | SMOKE_FIXTURES) - files
        if missing:
            raise ValueError(f"Missing source files: {', '.join(sorted(missing))}")
        if damaged := bundle.testzip():
            raise ValueError(f"Damaged archive member: {damaged}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    args = parser.parse_args()
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?", args.version):
        parser.error("version must look like v0.1.0 or v0.1.0-preview")
    tree = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{args.revision}^{{tree}}"], text=True
    ).strip()
    prefix = f"rvc-rocm-windows-{args.version}"
    args.output_dir.mkdir(parents=True, exist_ok=True)
    final = args.output_dir / f"{prefix}.zip"
    with TemporaryDirectory(dir=args.output_dir) as staging:
        archive = Path(staging) / final.name
        subprocess.run(
            ["git", "archive", "--format=zip", f"--prefix={prefix}/", f"--output={archive}", tree],
            check=True,
        )
        validate_archive(archive, prefix)
        archive.replace(final)
    with final.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    final.with_suffix(".zip.sha256").write_text(f"{digest}  {final.name}\n", encoding="ascii")
    print(final)


if __name__ == "__main__":
    main()
