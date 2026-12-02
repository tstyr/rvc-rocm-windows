# v0.1.0-alpha.1

[日本語](release-v0.1.0.ja.md)

This is the first alpha of RVC ROCm for Windows, an unofficial Applio fork. The source archive includes setup, recovery, and diagnostic instructions. The installer obtains its runtime and initial 40 kHz models from their publishers.

## Included

- Radeon RX 7600 detection and a 34-check ROCm diagnostic suite.
- RVC v2, 40 kHz HiFi-GAN training. FP32 with batch size 2 is recommended on the RX 7600. FP16 AMP remains experimental.
- Checkpoint pause and resume, inference PTH export, and searchable FAISS index export.
- Windows setup and repair with private install logs, a local UI based on Applio, and a source ZIP with a SHA-256 checksum.
- Dataset preparation with yt-dlp for media URLs, local Demucs on the RX 7600 or 10-minute MVSep inputs, and silence-sliced WAV exports. MVSep export for a full multi-part archive remains unverified. [Dataset preparation guide](dataset-builder.md)

## Tested configuration

Windows 11 Pro x64 build 26300, Radeon RX 7600 8 GB (`gfx1102`), Adrenalin 26.11.2, CPython 3.12.13, and TheRock `10.3.0a20261124` with PyTorch `2.15.0+rocm10.3.0a20261124`.

A fresh application environment on that computer passed setup, the 34 GPU checks, pause and resume, and indexed conversion. The source ZIP also passed installation to a new runtime and local UI launch. The 20-epoch model produced audio with the upstream Applio and RVC WebUI CPU paths and the w-okada RVC v2 CPU pipeline. [Test conditions and results](../TEST_REPORT.md) · [Final audit](release-audit.ja.md)

## Install

Install uv and FFmpeg, extract the source ZIP to a writable folder, and run `install-amd.bat`. Run `start-amd.bat --open` after setup completes to open the local UI. The installer uses a dedicated Python 3.12 environment. [Installation instructions](../README.md#install-and-start)

## Known limits and follow-up

- The Radeon RX 7600 8 GB (`gfx1102`) is the only GPU verified for training and inference. All other GPUs, including the RX 7600 XT, are unverified.
- Use FP32 with batch size 2. Experimental FP16 produced non-finite gradients in a long training run, and batch size 4 caused a GPU timeout. The 20-epoch reference run completed after resuming in FP32 at batch size 2.
- Separate clean-machine installation, 32/48 kHz training, and the w-okada desktop microphone path remain unverified. The alpha pins a TheRock nightly. [Hardware test report](../TEST_REPORT.md)

Applio's MIT license and copyright are retained. The source archive includes the RVC MIT notice and the bundled UI asset notices. [Third-party notices](../THIRD_PARTY_NOTICES.md)
