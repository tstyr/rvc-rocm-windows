# Third-party notices

Applio is copyright © 2026 AI Hispano. Its original [MIT license](LICENSE) and [terms](TERMS_OF_USE.md) are included. This fork retains the inherited source and credits.

| Project or asset | License and source |
| --- | --- |
| RVC WebUI | MIT. The full copyright and permission notice is included. [Bundled RVC license](licenses/RVC-WebUI-MIT.txt) · [RVC source at `81eed5e`](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/blob/81eed5e/LICENSE) |
| TorchDistX AnyPrecisionAdamW | BSD-3-Clause. The inherited optimizer source retains Meta's copyright header. [Bundled BSD notice](licenses/TorchDistX-BSD-3-Clause.txt) · [Upstream optimizer](https://github.com/pytorch/torchdistx/blob/main/src/python/torchdistx/optimizers/anyprecision_optimizer.py) |
| VITS, HiFi-GAN, and OpenVPI Audio Slicer | MIT notices for projects used in the inherited RVC model and audio preparation lineage. [VITS](licenses/VITS-MIT.txt) · [HiFi-GAN](licenses/HiFi-GAN-MIT.txt) · [OpenVPI Audio Slicer](licenses/OpenVPI-audio-slicer-MIT.txt) |
| TheRock and ROCm | TheRock's build system is MIT. AMD publishes component-specific terms for ROCm. Review those terms and the exact SDK distribution before packaging a runtime. [TheRock license](https://github.com/ROCm/TheRock/blob/main/LICENSE) · [AMD ROCm licenses](https://rocm.docs.amd.com/en/latest/about/license.html) |
| PyTorch and related wheels | PyTorch's source license includes BSD-3-Clause. The inspected TheRock wheel declares other licenses for bundled components and supplies their notices. [PyTorch license](https://github.com/pytorch/pytorch/blob/main/LICENSE) · [TorchAudio license](https://github.com/pytorch/audio/blob/main/LICENSE) · [TorchVision license](https://github.com/pytorch/vision/blob/main/LICENSE) |
| FAISS | MIT. [FAISS license](https://github.com/facebookresearch/faiss/blob/main/LICENSE) |
| Syne font | SIL Open Font License 1.1. The bundled Syne binary credits the 2019 Syne Project Authors. [Font license](assets/ui/Syne-OFL.txt) · [Syne project](https://gitlab.com/bonjour-monde/fonderie/syne-typeface) |
| Lucide icons | ISC for Lucide and MIT for its Feather-derived icons. [Bundled license](assets/ui/LUCIDE-LICENSE.txt) · [lucide-react 1.47.0](https://www.npmjs.com/package/lucide-react/v/1.47.0) |
| FFmpeg | Obtained separately from a distributor. Its LGPL/GPL terms depend on the build configuration. [FFmpeg terms](https://ffmpeg.org/legal.html) |
| yt-dlp | Optional external command for media URLs. The standalone executable carries notices for its bundled dependencies. [yt-dlp license](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE) · [release notices](https://github.com/yt-dlp/yt-dlp/releases) |
| Demucs | MIT. The official `htdemucs` weights are obtained from the publisher at first use. [Demucs license](https://github.com/facebookresearch/demucs/blob/main/LICENSE) · [Demucs models](https://github.com/facebookresearch/demucs#model-zoo) |

The requirements describe dependencies installed from their publishers' package indexes. The source ZIP ships the requirements and installation scripts. It excludes the installed packages, Python, AMD drivers, ROCm and PyTorch wheels, FFmpeg, and yt-dlp. The package metadata review identified Apache-2.0, BSD-family, MIT, ISC, and LGPL components among the inspected packages. Some packages have multiple license expressions or rely on notices outside their Python metadata. For redistribution of an installed environment, review its dependency and binary notices separately. [Application requirements](requirements-amd.txt) · [ROCm requirements](requirements-rocm.txt)

The AMD installer obtains RMVPE, ContentVec, and the 40 kHz HiFi-GAN G/D weights from a pinned Applio model repository revision and checks their SHA-256 hashes. The model repository declares MIT at repository level. Individual asset and training-data rights require separate review for redistribution. The source ZIP excludes the downloaded weights and all user models, checkpoints, and recordings. [Pinned model repository revision](https://huggingface.co/IAHispano/Applio/tree/4d83961296ca8f23007b7df994de7d7086b0d36e) · [Applio model card](https://huggingface.co/IAHispano/Applio)

The source ZIP retains the upstream UI artwork and attribution, the Syne and Lucide notices, and the inherited mute fixtures used for optional silence handling. The mute WAVs were checked for digital silence. The separate upstream evaluation recording and its features are excluded.

The community smoke test adds five short WAVs generated from original sentences with eSpeak NG. The fixture documentation records their provenance and terms. [Synthetic audio fixtures](tests/fixtures/community-smoke/README.md)

Applio's upstream credits include gstaff's screen recorder and blaisewf's command-line RVC project. [gradio-screen-recorder](https://huggingface.co/spaces/gstaff/gradio-screen-recorder) · [rvc-cli](https://github.com/blaisewf/rvc-cli)
