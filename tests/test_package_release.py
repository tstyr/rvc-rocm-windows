from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.package_release import REQUIRED, SMOKE_FIXTURES, validate_archive


class TestPackageRelease(unittest.TestCase):
    def test_accepts_source_and_synthetic_fixtures(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "source.zip"
            with ZipFile(path, "w") as bundle:
                for name in REQUIRED | SMOKE_FIXTURES:
                    bundle.writestr(f"source/{name}", b"")
            validate_archive(path, "source")

    def test_rejects_runtime_files_and_unsafe_paths(self):
        for member in (
            ".amd-runtime", "output/trained.pth", "rvc/models/model.pt", "logs/job/run.json",
            "logs/reference/reference.wav", "assets/datasets/voice.wav", ".venv-amd/pyvenv.cfg",
            "logs/mute/voice.wav", "tests/fixtures/community-smoke/train/private.wav",
            "../outside", r"logs\mute\speech.wav",
        ):
            with self.subTest(member=member), TemporaryDirectory() as root:
                path = Path(root) / "source.zip"
                with ZipFile(path, "w") as bundle:
                    bundle.writestr(f"source/{member}", b"")
                with self.assertRaisesRegex(ValueError, "Unsafe|Unexpected"):
                    validate_archive(path, "source")


if __name__ == "__main__":
    unittest.main()
