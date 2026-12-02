import importlib.util
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import Mock, call, patch


class ModelInformationTests(unittest.TestCase):
    def setUp(self):
        self.torch = ModuleType("torch")
        self.torch.load = Mock()
        path = Path(__file__).resolve().parents[1] / "rvc/train/process/model_information.py"
        spec = importlib.util.spec_from_file_location("model_information_under_test", path)
        self.inspector = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"torch": self.torch}):
            spec.loader.exec_module(self.inspector)

    def test_supported_model_uses_restricted_loading(self):
        self.torch.load.return_value = {"model_name": "fixture"}
        self.assertIn("Model Name: fixture", self.inspector.model_information("fixture.pth"))
        self.torch.load.assert_called_once_with("fixture.pth", map_location="cpu", weights_only=True)

    def test_rejected_checkpoint_does_not_trigger_default_fallback(self):
        for error in (ValueError("unsupported checkpoint"), TypeError("legacy torch")):
            with self.subTest(error=type(error).__name__):
                self.torch.load.reset_mock()
                self.torch.load.side_effect = error
                with self.assertRaisesRegex(RuntimeError, "safe inspection"):
                    self.inspector.model_information("fixture.pth")
                self.torch.load.assert_called_once_with("fixture.pth", map_location="cpu", weights_only=True)

    def test_explicit_legacy_mode_preserves_local_inspection(self):
        self.torch.load.side_effect = [ValueError("legacy checkpoint"), {"model_name": "legacy fixture"}]
        result = self.inspector.model_information("fixture.pth", trusted_legacy_pickle=True)
        self.assertIn("Model Name: legacy fixture", result)
        self.assertEqual(self.torch.load.call_args_list, [
            call("fixture.pth", map_location="cpu", weights_only=True),
            call("fixture.pth", map_location="cpu", weights_only=False),
        ])


if __name__ == "__main__":
    unittest.main()
