"""Device selection for the native Windows ROCm launcher."""

import json
import os
import sys
from pathlib import Path, PureWindowsPath
from time import sleep


def native_amd_requested():
    return os.environ.get("APPLIO_AMD_NATIVE") == "1"


def configure_miopen():
    # Use fast selection with the solver database enabled.
    os.environ.setdefault("MIOPEN_FIND_MODE", "2")
    os.environ.setdefault("MIOPEN_DEBUG_DISABLE_FIND_DB", "0")


def amd_experiment_path(logs, name):
    """Keep native AMD job files inside the configured training directory."""
    if (
        not name
        or name != name.strip()
        or name.endswith(".")
        or PureWindowsPath(name).name != name
        or PureWindowsPath(name).is_reserved()
        or any(character in '<>:"/\\|?*' or ord(character) < 32 for character in name)
    ):
        raise ValueError("Use a single valid Windows directory name. / Windowsで有効なフォルダ名を指定してください。")
    root = Path(logs).resolve()
    experiment = root / name
    if experiment.resolve().parent != root:
        raise ValueError("The experiment is outside the logs directory. / 学習フォルダがログ保存先の外部を参照しています。")
    return experiment


def write_amd_progress(path, values):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(values, allow_nan=False), encoding="utf-8")
    for attempt in range(5):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 4:
                raise
            sleep(0.02)


def rx7600_device():
    import torch

    if sys.platform != "win32" or not torch.version.hip:
        raise RuntimeError(
            "Windows ROCm PyTorch is required. / Windows用ROCm版PyTorchが必要です。"
        )
    if not torch.cuda.is_available():
        raise RuntimeError(
            "ROCm could not detect a GPU. Run diagnose-amd.bat. / "
            "ROCmがGPUを認識できません。diagnose-amd.batを実行してください。"
        )
    for index in range(torch.cuda.device_count()):
        properties = torch.cuda.get_device_properties(index)
        arch = getattr(properties, "gcnArchName", "").split(":", 1)[0]
        if properties.name.strip().casefold() == "amd radeon rx 7600" and arch == "gfx1102":
            return torch.device("cuda", index)
    raise RuntimeError(
        "ROCm could not detect the Radeon RX 7600 (gfx1102). / "
        "ROCmがRadeon RX 7600（gfx1102）を認識できません。"
    )
