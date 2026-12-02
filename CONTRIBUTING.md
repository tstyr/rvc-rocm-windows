# Contributing

Use a branch and a short English commit message. Keep changes scoped to the Windows ROCm path when possible and document the GPU, driver, Python, and ROCm versions used for hardware tests.

Run the CPU checks from the repository root in PowerShell:

```powershell
python -m compileall -q app.py core.py assets rvc scripts tabs tests
uvx ruff@0.15.2 check --select E9,F63,F7,F82 app.py core.py rvc/lib/amd_runtime.py rvc/lib/tools/prerequisites_download.py rvc/train tabs/train/train.py scripts tests
python -m unittest discover -s tests -v
.\tests\windows-smoke.ps1
```

For a hardware change, run `diagnose-amd.bat` on the target GPU. For training or export changes, report the checkpoint and conversion tests separately. The standard CI uses no AMD GPU.

Share only the diagnostic details required to reproduce an issue. Remove machine-specific paths, account identifiers, and credentials from logs. Keep private recordings, trained weights and indexes, and environments outside tracked files.
