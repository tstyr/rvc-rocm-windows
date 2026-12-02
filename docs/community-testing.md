# AMD GPU community testing

[日本語](#日本語)

This alpha has been tested by the maintainer on one Windows 11 PC with a Radeon RX 7600 8 GB. Reports from other AMD GPUs and other RX 7600 PCs are welcome. An installation failure, a diagnostic result, or a single successful stage is enough. Testing is optional.

1. On an RX 7600, follow the [normal setup instructions](install.md). From a checkout containing the reporting tool, run `report-amd.bat` for the existing GPU checks. Use `report-amd.bat -InventoryOnly` to collect basic Windows hardware information if setup failed or if you have another GPU. This option needs no project Python. In PowerShell, prefix the commands with `.\`.
2. For an optional short RX 7600 training test after installation, run `report-amd.bat -Smoke`. This first runs the GPU checks. It then uses four bundled synthetic clips for one RVC v2 40 kHz HiFi-GAN epoch with FP32 and batch size 1. Batch size 2 remains the recommendation for regular RX 7600 training.
3. Review the `logs/community-reports/<run>/community-report.json` printed by the command. Paste its contents into an [AMD GPU compatibility issue](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=gpu-compatibility.yml). Choose Success, Failed, or Untested for each step and add a redacted error excerpt if needed. If the form is unavailable, open the [issue chooser](https://github.com/tstyr/rvc-rocm-windows/issues/new/choose) and include the same details.

The public-facing JSON contains the hardware and runtime fields, individual diagnostic outcomes, and error categories. The raw logs and diagnostics in the same run folder may contain personal paths or other private information. Share only the reviewed JSON and relevant redacted excerpts. Leave out usernames, real names, paths, audio, model files, and tokens. The tool saves reports locally.

The smoke test uses already installed model files, an isolated run directory, and a unique output name. Allow about 2 GB of extra disk space for checkpoints and outputs. It checks that G and D weights and AdamW steps advanced, verifies finite losses and weights, reads and queries the FAISS INDEX, and converts the separate held-out clip using both exports. It records training steps per second and PyTorch's peak reserved VRAM. The PTH and INDEX are in `output/`. The checkpoints and converted WAV are in the run directory. GPU diagnostics have a 3-minute limit, and the remaining smoke test has a 7-minute limit. A failure or timeout is reported without an automatic retry. Checkpoint resume and long-run stability require separate tests.

## Experimental diagnostics for another GPU

The default installer and RVC launchers target the RX 7600. If you already have a separate Windows ROCm PyTorch environment for another GPU, you can opt in to FP32 kernel diagnostics. From PowerShell:

```powershell
.\report-amd.bat -ExperimentalGpuIndex 0 -Python ".\other-rocm-venv\Scripts\python.exe"
```

The index is the ROCm-visible GPU index, which may differ from Task Manager. The report lists all visible devices under `hardware.rocm_visible_gpus`, including when the selected device fails the checks. The tool checks for a HIP-enabled Windows runtime and matching versioned TheRock device wheels for the selected GPU's exact `gfx` target. It reports mismatches before exercising kernels. A pass covers the diagnostic operations only. Experimental mode performs no RVC training or automatic installation. [Architecture and package limits](gpu-compatibility.md#upstream-windows-targets)

## 日本語

開発者が実機で確認したのは、Windows 11のRX 7600 8 GB搭載PC 1台です。別のRX 7600環境や他のAMD GPUからの報告を歓迎します。インストールの失敗や診断だけでも報告できます。

1. RX 7600では[通常のセットアップ手順](install.md)を使用します。報告ツールがあるソースから `report-amd.bat` を実行すると、既存のGPU診断が動きます。セットアップ前や対象外GPUでは `report-amd.bat -InventoryOnly` で、PythonなしでWindowsの基本構成を記録できます。PowerShellではコマンドの先頭に `.\` を付けます。
2. 短時間テストは任意です。RX 7600で `report-amd.bat -Smoke` を実行すると、GPU診断の合格後に、同梱の合成音声4本で40 kHz・FP32・バッチ1の学習を1エポック行います。通常学習の推奨はFP32・バッチ2です。
3. 表示された `logs/community-reports/<実行ID>/community-report.json` を確認して、[AMD GPUの動作報告フォーム](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=gpu-compatibility.yml)に貼り付けます。試した工程を「成功」「失敗」で、実行していない工程を「未検証」で報告してください。

共有用JSONは、構成、診断結果、エラーの種類をローカルに保存します。同じフォルダの生ログや診断の内部ファイルにはパスが含まれることがあります。JSONを見直し、補足のエラー文からも個人情報、絶対パス、トークンを除いてください。学習音声・モデルの添付は不要です。

短時間テストではG/Dの重みとAdamWの更新、損失と重みの有限性、PTHとFAISS INDEX、学習外音声の変換を確認します。速度とPyTorchのピーク予約VRAMを記録します。GPU診断の上限は3分、残りの工程は7分で、失敗時の自動再試行はありません。PTHとINDEXは `output/`、チェックポイント・変換WAV・ログは実行ごとのフォルダに保存します。空き容量を約2 GB用意してください。学習再開や長時間の安定性は個別に検証してください。

他のGPUでは、対象カード用の独立したWindows ROCm環境がある場合に限り、[実験的なFP32診断](#experimental-diagnostics-for-another-gpu)を実行できます。対象アーキテクチャのパッケージがない場合は、演算を開始する前に終了します。ドライバーやレジストリの設定変更は不要です。
