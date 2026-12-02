# GPU compatibility

| GPU | Architecture | VRAM | GPU detection | Feature extraction | Training | Inference | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Radeon RX 7600 | RDNA 3, `gfx1102` | 8 GB | Passed | RMVPE and ContentVec passed on CPU | 20 epochs at 40 kHz. FP32 with batch size 2 is recommended. Experimental FP16 produced non-finite gradients on a long run. | Passed with RVC v2 models | One Windows 11 x64 system |
| Radeon RX 7600 XT | RDNA 3, `gfx1102` | 16 GB | Untested | Untested | Untested | Untested | Outside the installer target |
| Radeon Graphics (integrated) | RDNA 2, `gfx1035` | Shared | Enumerated in PyTorch | Untested | Untested | Untested | Same PC. No kernels exercised on this device. |
| Other AMD or NVIDIA GPUs | Varies | Varies | Untested | Untested | Untested | Untested | Outside the installer target |

The RX 7600 is the only GPU tested for training or inference. Setup on a separate Windows PC is untested. The AMD launchers require the RX 7600 model name and the `gfx1102` target. The diagnostic report lists each GPU that this PyTorch build sees and exercises the target GPU in FP32 and FP16. The pinned installer ships the `gfx1102` device requirements.

## Upstream Windows targets

TheRock's Windows build status covers targets in the following families. Check the exact device and current package before testing a new machine. AMD's released ROCm matrix lists its supported operating system and hardware separately. [TheRock Windows targets](https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md) · [AMD ROCm compatibility](https://rocm.docs.amd.com/en/docs-10.2.0/compatibility/compatibility-matrix.html)

| Family | Examples of upstream targets | Project verification |
| --- | --- | --- |
| RDNA 1 | `gfx1010`–`gfx1012` | No hardware tests |
| RDNA 2 | `gfx1030`–`gfx1036` | Integrated `gfx1035` enumeration only |
| RDNA 3 | `gfx1100`–`gfx1103` | RX 7600 only. `gfx1103` integrated GPUs untested. |
| RDNA 3.5 | `gfx1150`–`gfx1153` | Integrated GPUs untested |
| RDNA 4 | `gfx1200`, `gfx1201` | No hardware tests |

See the [hardware test report](../TEST_REPORT.md) for software versions and inference interoperability. GitHub-hosted CI checks syntax, code, dependency resolution, and Windows launcher behavior without testing GPU training.
