# GPU compatibility

The RX 7600 is the only GPU the maintainer has used for training and inference. Setup on a separate Windows PC is untested. Community results describe the exact environment and stages tested. [How to report your result](community-testing.md)

| GPU | Architecture | VRAM | Windows | AMD driver | Install | GPU diagnostics | Training | Inference | Recommended batch size | Verification | Source | Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Radeon RX 7600 | RDNA 3, `gfx1102` | 8 GB | Windows 11 Pro x64, 26300 | Adrenalin 26.11.2 (`32.0.32029.2010`) | Passed on one PC | 34 checks passed | RVC v2, 40 kHz, 20 epochs with resume. FP16 was unstable in a long run. | RVC v2 PTH + INDEX passed | 2, FP32 | Maintainer Verified | [Hardware tests](../TEST_REPORT.md) | 2026-12-02 |
| Radeon RX 7600 XT | RDNA 3, `gfx1102` | 16 GB | — | — | — | — | — | — | — | Untested | — | — |
| Radeon Graphics (integrated) | RDNA 2, `gfx1035` | Shared | Windows 11 Pro x64, 26300 | — | — | Enumerated by PyTorch | — | — | — | Untested | [Hardware tests](../TEST_REPORT.md) | — |
| Other AMD GPUs | Varies | Varies | — | — | — | — | — | — | — | Untested | — | — |

The table currently has no community-verified entries. Add one row per reported configuration and link the original Issue in **Source**. Use the test date if provided. Record the GPU used for inference if it differs from the training GPU. A single successful report covers the tested GPU, driver, Windows build, project version, and stages.

| Verification | Meaning |
| --- | --- |
| Maintainer Verified | The maintainer reproduced the listed operations on hardware. |
| Community Verified | A community Issue documents installation, GPU diagnostics, training, and inference on the listed configuration. |
| Partial | A subset of operations was confirmed. List the stages tested and any failures. |
| Failed | A reported configuration failed at a named stage. Missing tests can stay untested. |
| Untested | There is no operation-level evidence for this configuration. Detection alone is recorded separately. |

## Upstream Windows targets

TheRock lists Windows build and sanity-test status by architecture. AMD's released ROCm matrix separately lists validated hardware and drivers. The project pins Windows CPython 3.12 wheels for TheRock `10.3.0a20261124` and the `gfx1102` device extras. For another architecture, the pinned environment lacks the matching per-device package even if the ROCm runtime enumerates the adapter. The RX 7600 XT shares the target, but the default installer, training, and inference launchers require the exact RX 7600 model. [TheRock Windows targets](https://github.com/ROCm/TheRock/blob/main/SUPPORTED_GPUS.md) · [TheRock wheel packaging](https://github.com/ROCm/TheRock/blob/main/RELEASES.md#supported-python-device--install-extras) · [AMD ROCm compatibility](https://rocm.docs.amd.com/en/latest/compatibility/compatibility-matrix.html) · [Pinned dependencies](../requirements-rocm.txt)

| Family | Examples of upstream targets | Project verification |
| --- | --- | --- |
| RDNA 1 | `gfx1010`–`gfx1012` | No hardware tests |
| RDNA 2 | `gfx1030`–`gfx1036` | Integrated `gfx1035` enumeration only |
| RDNA 3 | `gfx1100`–`gfx1103` | RX 7600 only. `gfx1103` integrated GPUs untested. |
| RDNA 3.5 | `gfx1150`–`gfx1153` | Integrated GPUs untested |
| RDNA 4 | `gfx1200`, `gfx1201` | No hardware tests |

With a separate Windows ROCm PyTorch installation, opt in to diagnostics by ROCm GPU index. The test checks for matching device wheels before running FP32 kernels. A missing, mismatched, or unavailable target stops the test before any RVC training. Keep driver and Windows settings managed separately. [Experimental diagnostic steps](community-testing.md#experimental-diagnostics-for-another-gpu)

See the [hardware test report](../TEST_REPORT.md) for software versions and inference interoperability. GitHub-hosted CI covers software and Windows launcher behavior. GPU training requires hardware verification.
