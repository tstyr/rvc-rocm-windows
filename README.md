# RVC ROCm for Windows

[日本語](README.ja.md)

An unofficial Applio fork for training and running Retrieval-based Voice Conversion (RVC) models on an AMD Radeon RX 7600 under native Windows. It uses AMD TheRock PyTorch and exports an RVC v2 inference model and a FAISS index.

## Help Test AMD GPU Compatibility

This is an experimental alpha. Reports from other AMD GPUs and from RX 7600s on different PCs or Windows builds are welcome, including installation or training failures. Testing is optional. You can report a single step without programming knowledge or a long training run. [Submit an AMD GPU report](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=gpu-compatibility.yml) · [Optional local diagnostics and quick test](docs/community-testing.md)

## Tested environment

| Component | Tested configuration |
| --- | --- |
| Windows | Windows 11 Pro x64, build 26300 |
| GPU | Radeon RX 7600, RDNA 3 (`gfx1102`), 8 GB |
| Driver | AMD Software: Adrenalin Edition 26.11.2 (`32.0.32029.2010`) |
| Python | CPython 3.12 x64, tested with 3.12.13 |
| PyTorch | `2.15.0+rocm10.3.0a20261124` |
| TheRock / HIP | `10.3.0a20261124` nightly / HIP `7.18.26470` as reported by PyTorch |

These are test results for one machine. See [GPU compatibility](docs/gpu-compatibility.md) and the [hardware test report](TEST_REPORT.md).

## Features

- RX 7600 detection and GPU diagnostics. AMD training stops if ROCm cannot use the target GPU.
- Single-GPU RVC v2 training with FP32 and optional experimental FP16. The tested configuration uses HiFi-GAN at 40 kHz. Standard training preprocessing uses CPU RMVPE and ContentVec.
- Pause at the end of an epoch and resume from the saved generator and discriminator checkpoints.
- Local Applio interface with epoch and step progress, steps per second, ETA, loss, GPU memory, and output file access.

## Install and start

Extract the source ZIP or clone the repository into a writable local folder, such as `C:\rvc-rocm-windows`. Allow about 15 GB for the environment, cache, and initial models, plus space for training data and checkpoints.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and [FFmpeg](https://ffmpeg.org/download.html). Make `uv`, `ffmpeg`, and `ffprobe` available on `PATH`. Setup can obtain a user-local CPython 3.12 from uv if it is missing. Use the tested AMD driver as a reference.

Run `install-amd.bat`, then `start-amd.bat`. In PowerShell, use these commands from the project folder.

```powershell
.\install-amd.bat
.\start-amd.bat --open
```

First-time setup needs a network connection for the pinned dependencies and 40 kHz model assets. Setup uses a dedicated environment, checks dependencies, and runs GPU diagnostics before switching the launcher to the new environment. [Setup logs, diagnostics, repair, and rollback](docs/install.md)

## Train a model

1. Put one speaker's recordings in `assets/datasets/my_voice/`. Use your own recordings or audio cleared for training. [Applio dataset guide](https://docs.applio.org/guides/how-create-datasets/)
2. In **Training**, set the dataset and a new model name. Choose **40000 Hz**, **HiFi-GAN**, and **Automatic** audio cutting.
3. Run preprocessing, then extract pitch with **RMVPE** and features with **ContentVec**.
4. Use **FP32**, **batch size 2**, and the default 40 kHz pretrained weights on the RX 7600. Set an epoch target and a checkpoint interval. To resume after pausing, use the same model name and a target above the recorded epoch, with cleanup disabled.

A short run checks that training and export work. Evaluate voice quality with an audio clip held out from the dataset.

Under **Training → Prepare Dataset**, the local interface can also build a dataset from a media URL or a local audio/video file. It can separate vocals with Demucs on the RX 7600 or send 10-minute parts to MVSep. It slices the audio at silence and selects the resulting dataset for preprocessing. [Dataset preparation guide](docs/dataset-builder.md)

## Output

After training, the interface shows these files:

| File | Purpose |
| --- | --- |
| `output/<name>.pth` | RVC v2 generator weights and inference configuration |
| `output/<name>.index` | FAISS index of 768-dimensional training features for retrieval |

Open both files in an RVC-compatible client, select ContentVec, and set a positive index rate to use retrieval. The `G_*.pth` and `D_*.pth` files in the experiment folder are training checkpoints.

## Known issues and troubleshooting

- The installer targets the RX 7600 specifically. Other GPUs, including the RX 7600 XT, have no validation in this project.
- The pinned TheRock build is a nightly. Reinstallation on a separate clean Windows machine, 32/48 kHz training, NVIDIA inference, and the w-okada desktop microphone path remain unverified.
- FP16 is experimental. Long FP16 runs have encountered non-finite gradients. A batch size of 4 has encountered a GPU timeout. The [test report](TEST_REPORT.md) records the 20-epoch run and benchmark conditions.
- Setup failures identify the failing stage. See `logs/install-amd-*.log`, [troubleshooting](docs/install.md#troubleshooting), and the experiment's `amd-training.log`.
- If setup reports Windows error 1455, free space on the system drive and close memory-intensive applications before retrying.
- For GPU memory errors, use batch size 1, turn off the GPU data cache, or enable gradient checkpointing. Use a local SSD for installation and checkpoint storage.

## License and credits

The fork retains Applio's [MIT license](LICENSE) and [upstream terms](TERMS_OF_USE.md). The source ZIP includes the third-party notices and the Syne font license. Setup obtains models and libraries from their publishers. [Third-party notices](THIRD_PARTY_NOTICES.md)

Based on Applio by AI Hispano and its contributors, and the Retrieval-based Voice Conversion project. This fork is maintained independently. AI tools assisted development and documentation. Verification results are recorded with their hardware and software context. [Applio](https://github.com/IAHispano/Applio) · [RVC WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) · [Third-party credits](THIRD_PARTY_NOTICES.md)
