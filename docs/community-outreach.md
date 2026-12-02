# Community reports

Use the [GPU compatibility Issue form](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=gpu-compatibility.yml) for test results. Use the [bug report form](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=bug-report.yml) for a problem that needs a separate reproduction thread.

## Issue labels

| Label | Color | Use |
| --- | --- | --- |
| `gpu-compatibility` | `1D76DB` | AMD GPU compatibility reports |
| `community-test` | `0E8A16` | Results reported by a community member |
| `installation` | `FBCA04` | Setup, dependencies, or launcher |
| `training` | `5319E7` | Preprocessing, features, training, export, or resume |
| `inference` | `006B75` | Loading or using a model for conversion |
| `confirmed` | `2DA44E` | The reported behavior was reproduced on a documented configuration |
| `needs-reproduction` | `D93F0B` | More details or another reproduction would help |

Create the labels when merging the form so GitHub can apply `gpu-compatibility` and `community-test` automatically. Record the exact configuration and stages in the [compatibility table](gpu-compatibility.md). One report can establish what worked on that setup. Coverage of additional GPUs and fixes depend on available hardware and maintainer time.

## Reply templates

### Acknowledge a result

**English**

Thanks for testing. I recorded your GPU, Windows build, driver, and the stages you tried. I'll use this Issue as the source for that configuration in the compatibility table. If you have more results later, you can add them here.

**日本語**

検証ありがとうございます。GPU、Windowsビルド、ドライバーと、試していただいた工程を記録しました。互換性表にはこの構成の報告元としてIssueを掲載します。追加で確認できたことがあれば、このIssueに追記してください。

### Request enough detail to reproduce

**English**

Thanks for the report. Could you add the first step that failed, the project version, and your Windows build and driver version? If available, paste the reviewed `community-report.json` or the relevant error line with paths and private information removed. A short attempt is enough. I may need more reports or access to that GPU before I can reproduce it.

**日本語**

報告ありがとうございます。最初に失敗した工程、使用したプロジェクトの版、Windowsビルド、ドライバーの版を追記していただけますか。可能であれば、内容を確認した `community-report.json` や、パスと個人情報を除いたエラーの該当行もお願いします。短い試行で十分です。再現には追加の報告や該当GPUが必要になる場合があります。

## Draft posts

### X

**English**

Testing RVC ROCm for Windows, an Applio fork for native Windows. Alpha tested on one RX 7600 8 GB PC (Windows 11). Other GPUs and PCs are unverified. Setup failures and short test results welcome. https://github.com/tstyr/rvc-rocm-windows

**日本語**

WindowsでRVCを学習できるApplio派生版を開発しています。α版はWindows 11・RX 7600 8 GBの1台で確認済み。他のGPUや別PCでの導入、短いテストの結果を募集中です。失敗報告も歓迎します。 https://github.com/tstyr/rvc-rocm-windows

### Reddit

**Title (English)**

Looking for AMD GPU test reports for native Windows RVC

**Body (English)**

I'm working on an Applio fork for training and running RVC v2 with AMD TheRock on native Windows. The alpha has been tested on one Windows 11 PC with an RX 7600 8 GB. I'm looking for reports from other Radeon GPUs and other RX 7600 systems, including cases where setup or training stops. You can report a single stage. There is an optional local diagnostic and a short RX 7600 training test with synthetic audio.

Project and reporting instructions are at https://github.com/tstyr/rvc-rocm-windows

**タイトル（日本語）**

WindowsネイティブRVCのAMD GPU動作報告を募集しています

**本文（日本語）**

AMD TheRockを使い、Windows上でRVC v2を学習・推論できるApplio派生版を開発しています。α版はWindows 11・RX 7600 8 GBの1台で確認済みです。他のRadeonや別のRX 7600環境の報告を募集しています。セットアップや学習で止まった場合も、試した工程だけで構いません。任意のローカル診断と、合成音声でのRX 7600短時間テストを用意しています。

手順と報告先は https://github.com/tstyr/rvc-rocm-windows にあります。

### Discord

**English**

I'm collecting AMD GPU reports for a native Windows Applio fork that uses TheRock for RVC v2. So far I've tested one Windows 11 / RX 7600 8 GB setup. If you try another PC or AMD GPU, a quick note on what passed or where it stopped would help. The repo has the Issue form and optional local tests. https://github.com/tstyr/rvc-rocm-windows

**日本語**

AMD TheRockでRVC v2をWindowsネイティブ実行するApplio派生版の動作報告を集めています。現在の実機確認はWindows 11・RX 7600 8 GBの1台です。別PCや他のAMD GPUで、どこまで進んだかだけでも教えていただけると助かります。報告フォームと任意のテスト手順はこちらです。 https://github.com/tstyr/rvc-rocm-windows

### GitHub Discussions

**Title (English)**

AMD GPU compatibility reports for the Windows alpha

**Body (English)**

RVC ROCm for Windows is an Applio fork for native Windows RVC v2 training and conversion. The alpha has one maintainer-verified setup with Windows 11 and an RX 7600 8 GB. We're collecting success, failure, and partial results from other machines and AMD GPUs.

Use this discussion for questions about how to test. Open an Issue for a result so the compatibility table can link to your configuration. The local diagnostic report is optional, as is the short RX 7600 training test. https://github.com/tstyr/rvc-rocm-windows

**タイトル（日本語）**

Windows α版のAMD GPU動作報告

**本文（日本語）**

RVC ROCm for Windowsは、WindowsでRVC v2の学習と音声変換を行うApplio派生版です。開発者の実機確認はWindows 11・RX 7600 8 GBの1台で、他の構成について成功・失敗・一部動作の報告を募集しています。

検証方法の質問はこのDiscussionに、結果は互換性表から参照できるようにIssueへお願いします。ローカル診断とRX 7600での短時間学習は任意です。 https://github.com/tstyr/rvc-rocm-windows
