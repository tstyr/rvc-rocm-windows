# セットアップと復元

## インストール

1. Windows 11 x64でRadeon RX 7600を確認します。検証したドライバーとランタイムはREADMEに記載しています。
2. uvとFFmpegを導入し、`uv --version`、`ffmpeg -version`、`ffprobe -version`を実行できる状態にします。 [uv](https://docs.astral.sh/uv/getting-started/installation/) · [FFmpeg](https://ffmpeg.org/download.html)
3. ソースZIPを空き容量のあるローカルSSDに展開し、`install-amd.bat`を実行します。完了後、`start-amd.bat`を起動します。

引数を付けずにセットアップした場合は、結果表示のあと終了待ちになります。`start-amd.bat` はローカルURLを表示し、`start-amd.bat --open` はブラウザーも開きます。

セットアップはPython 3.12の仮想環境にAMD版PyTorchを導入し、GPUで演算と重み更新を確認してから、40 kHz用モデルを取得・照合します。Python 3.12が見つからなければ、uvで現在のユーザー専用に取得します。ドライバーの導入は利用者が管理します。

## 修復と切り戻し

- `install-amd.bat -Repair` は別名の仮想環境を作成し、セットアップの確認後に起動先を切り替えます。旧環境と新環境の両方を保持する空き容量が必要です。
- `install-amd.bat -DiagnosticsOnly` または `diagnose-amd.bat` で既存環境のGPU診断を再実行できます。
- `-RuntimeDirectory` で環境の位置、`-Python312` で使用するPython実行ファイルを指定できます。更新用の `update-amd.ps1` も新しい環境を作ります。
- 切り戻す場合はアプリを終了してから、`.amd-runtime.previous` に記録されたフォルダを確認します。そのフォルダに `Scripts/python.exe` があれば、`.amd-runtime.previous` の内容を `.amd-runtime` に戻します。続けてGPU診断を実行してください。

## Troubleshooting

| 症状 | 確認する箇所 |
| --- | --- |
| インストールが止まる | 最新の `logs/install-amd-*.log` で最後に開始した工程を確認します。PyTorchやROCmの取得に失敗した場合は、固定バージョンの配布状況とダウンロード先への接続を確認します。 |
| Windowsエラー1455 | システムドライブの空き容量と利用可能メモリを確認し、メモリ使用量の大きいアプリを閉じて再試行します。 |
| RX 7600が表示されない | デバイスマネージャーでGPUとドライバーを確認し、`diagnose-amd.bat` を実行します。`logs/amd-diagnostics.json` にPyTorchが認識したGPU名とアーキテクチャを記録します。 |
| 学習が止まる | 実験フォルダの `amd-training.log` で最後のステップとエラーを確認します。FP16で勾配が非有限の場合はFP32に戻し、同じモデル名で最後のG/Dから再開します。 |
| GPUメモリ不足 | バッチ1、GPUデータキャッシュ無効を試します。必要なら勾配チェックポイントを有効にします。 |

## 開発時の保存点から復元

ローカルの安定ブランチは `codex/rx7600-stable` です。現在の作業と分けて再現する場合は、`git worktree add --detach ../rvc-stable codex/rx7600-stable` で別のフォルダを作ります。同梱のソースZIPから展開する場合も、空のフォルダを使います。

非公開のバックアップでは、`environment/` にソフトウェアのバージョン、依存一覧、学習の実行スクリプト、モデルのSHA-256を記録します。`training-run.tar` に、G/D、推論用PTH・INDEX、学習設定、特徴量を保管します。展開先で成果物のSHA-256を確認してから使用します。学習ファイル一覧に絶対パスを記録した実験を別の場所で再開する場合は、一覧を復元先に合わせます。

`runtime.tar` には検証時の仮想環境と、その基になるPythonを保存します。Windowsの仮想環境には元のPythonへのパスが記録されるため、コピーから復旧する場合は元のパスを復元します。別のパスに置く場合はセットアップで仮想環境を作り、`environment/` の依存一覧と照合します。ドライバーのバージョンは `radeon.json` に記録します。
