import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rvc.lib import amd_runtime


def torch_stub(devices, hip="7.18", available=True):
    return SimpleNamespace(
        version=SimpleNamespace(hip=hip),
        cuda=SimpleNamespace(
            is_available=lambda: available,
            device_count=lambda: len(devices),
            get_device_properties=devices.__getitem__,
        ),
        device=lambda kind, index: (kind, index),
    )


class TestAmdRuntime(unittest.TestCase):
    def test_amd_jobs_use_single_windows_directory_names(self):
        with TemporaryDirectory() as root:
            self.assertEqual(amd_runtime.amd_experiment_path(root, "練習.v2"), Path(root).resolve() / "練習.v2")
            for name in ("", "..", "logs/other", "logs\\other", "C:other", "NUL.txt", "trailing.", "trailing "):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    amd_runtime.amd_experiment_path(root, name)

    def test_selects_discrete_rx7600(self):
        devices = [
            SimpleNamespace(name="AMD Integrated Graphics", gcnArchName="gfx1103"),
            SimpleNamespace(name="AMD Radeon RX 7600", gcnArchName="gfx1102:xnack-"),
        ]
        with patch.object(sys, "platform", "win32"), patch.dict(sys.modules, torch=torch_stub(devices)):
            self.assertEqual(amd_runtime.rx7600_device(), ("cuda", 1))

    def test_rejects_unavailable_device_and_other_boards(self):
        xt = SimpleNamespace(name="AMD Radeon RX 7600 XT", gcnArchName="gfx1102")
        wrong_arch = SimpleNamespace(name="AMD Radeon RX 7600", gcnArchName="gfx1100")
        for backend in (torch_stub([]), torch_stub([xt]), torch_stub([wrong_arch]),
                        torch_stub([], hip=None), torch_stub([], available=False)):
            with self.subTest(backend=backend), patch.object(sys, "platform", "win32"), patch.dict(sys.modules, torch=backend):
                with self.assertRaisesRegex(RuntimeError, " / "):
                    amd_runtime.rx7600_device()

    def test_overwrites_progress_with_valid_json(self):
        with TemporaryDirectory() as root:
            path = Path(root) / "amd-progress.json"
            amd_runtime.write_amd_progress(path, {"status": "running"})
            amd_runtime.write_amd_progress(path, {"status": "complete"})
            with self.assertRaises(ValueError):
                amd_runtime.write_amd_progress(path, {"loss": float("nan")})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"status": "complete"})


if __name__ == "__main__":
    unittest.main()
