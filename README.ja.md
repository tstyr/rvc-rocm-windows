# RVC ROCm for Windows

[English](README.md)

AMD Radeon RX 7600を使い、Windowsネイティブ環境でRVCの学習と推論を行うApplioの非公式フォークです。AMD TheRock版PyTorchを使い、RVC v2モデルとFAISSインデックスを出力します。

## AMD GPUの動作報告を募集しています

現在は実験的なα版です。RX 7600以外のAMD GPUや、別のPC・Windows環境でのRX 7600の報告を募集しています。成功例に加え、インストールや学習に失敗した場合も歓迎します。検証は任意です。プログラミングの知識や長時間の学習は不要で、試した項目だけをGitHub Issueで報告できます。 [AMD GPUの動作を報告](https://github.com/tstyr/rvc-rocm-windows/issues/new?template=gpu-compatibility.yml) · [診断と短時間テスト](docs/community-testing.md#日本語)

## 検証環境

| 項目 | 実機で確認した構成 |
| --- | --- |
| Windows | Windows 11 Pro x64、ビルド26300 |
| GPU | Radeon RX 7600、RDNA 3（`gfx1102`）、8 GB |
| ドライバー | AMD Software: Adrenalin Edition 26.11.2（`32.0.32029.2010`） |
| Python | CPython 3.12 x64、検証時は3.12.13 |
| PyTorch | `2.15.0+rocm10.3.0a20261124` |
| TheRock / HIP | Nightly `10.3.0a20261124` / PyTorchが報告したHIP `7.18.26470` |

上記は1台での検証結果です。 [GPU対応表](docs/gpu-compatibility.md) · [実機テスト報告](TEST_REPORT.md)

## 主な機能

- RX 7600の検出とGPU診断。ROCmがGPUを使用できない場合は、AMD学習をエラーで終了します。
- RVC v2の単一GPU学習。RX 7600の推奨設定はFP32・バッチサイズ2です。FP16は実験的機能です。40 kHzのHiFi-GANと、CPUでのRMVPE・ContentVec抽出を検証しました。
- エポック終了時の一時停止と、G/Dチェックポイントからの再開。
- ローカルのApplio UIで、エポック、ステップ、学習速度、残り時間、損失、GPUメモリ、出力ファイルを確認できます。

## インストールと起動

ソースZIPを展開するか、リポジトリを書き込み可能なローカルフォルダに取得します。保存先の例は `C:\rvc-rocm-windows` です。環境、キャッシュ、初期モデルに約15 GBと、学習データやチェックポイント用の空き容量が必要です。

[uv](https://docs.astral.sh/uv/getting-started/installation/)と[FFmpeg](https://ffmpeg.org/download.html)を導入し、`uv`、`ffmpeg`、`ffprobe`をPATHから実行できるようにします。CPython 3.12がなければ、セットアップがuv経由でユーザー専用のPythonを取得します。

`install-amd.bat`を実行し、完了後に`start-amd.bat`で起動します。PowerShellからは次の手順です。

```powershell
.\install-amd.bat
.\start-amd.bat --open
```

初回セットアップでは、固定した依存関係と40 kHz用モデルを取得するためにネット接続が必要です。専用環境の作成、GPU診断、モデルのハッシュ照合が終わってから起動先を切り替えます。 [セットアップと復元](docs/install.md)

## 学習

1. 自分の声、または学習に使う許可を得た同じ話者の音声を`assets/datasets/my_voice/`に置きます。 [Applio公式のデータセット準備](https://docs.applio.org/guides/how-create-datasets/)
2. 「トレーニング」でデータセットと新しいモデル名を選び、**40000 Hz**、**HiFi-GAN**、音声分割 **Automatic** で前処理します。
3. **RMVPE**と**ContentVec**を選んで特徴量を抽出します。
4. RX 7600では**FP32・バッチサイズ2・40 kHzの既定の事前学習済み重み**を使用します。再開時は同じモデル名を選び、保存エポックより大きい目標を指定し、既存の結果を削除する設定をオフにします。

短い学習で出力までの動作を確認できます。声質の評価には、学習外に取っておいた音声を使ってください。

ローカルUIの「トレーニング → データセットの準備」から、配信・動画URLや音声ファイルを学習用データセットにできます。ボーカル分離はMVSepかRX 7600上のDemucsを選べます。無音区間で切ったWAVを保存し、学習画面でデータセットを自動選択します。 [配信からのデータセット作成手順](docs/dataset-builder.md)

## 出力

| ファイル | 内容 |
| --- | --- |
| `output/<名前>.pth` | RVC v2のGenerator重みと推論設定 |
| `output/<名前>.index` | 学習特徴量を検索する768次元のFAISSインデックス |

対応するRVC環境で両方を選択し、EmbedderにContentVecを指定します。検索を使う場合はIndex Rateを0より大きくします。実験フォルダの`G_*.pth`と`D_*.pth`は学習再開用です。

## 既知の問題とトラブルシューティング

- AMDインストーラーの対象はRX 7600です。RX 7600 XTを含む他のGPUは未検証です。
- TheRockはNightlyビルドを固定しています。別のクリーンなWindows端末での再セットアップ、32/48 kHzでの学習、NVIDIA推論、w-okadaデスクトップ版のマイク入力は未検証です。
- 長時間のFP16学習では勾配が非有限になることがあり、バッチ4ではGPUタイムアウトが発生しました。 [実機テスト報告](TEST_REPORT.md)
- セットアップの記録は`logs/install-amd-*.log`、GPU診断は`logs/amd-diagnostics.json`、学習の記録は実験フォルダの`amd-training.log`に保存されます。 [トラブルシューティング](docs/install.md#troubleshooting)
- セットアップでWindowsエラー1455が出る場合は、システムドライブの空き容量を確保し、メモリ使用量の大きいアプリを閉じてから再試行してください。
- GPUメモリ不足時はバッチサイズ1とGPUキャッシュの無効化を確認し、必要に応じてGradient Checkpointingを有効にしてください。インストールとチェックポイント保存にはローカルSSDを使用してください。

## ライセンスとクレジット

AI Hispanoと[貢献者](https://github.com/IAHispano/Applio/graphs/contributors)による[Applio](https://github.com/IAHispano/Applio)の非公式フォークです。上流の[MITライセンス](LICENSE)と[利用条件](TERMS_OF_USE.md)を維持しています。上流が参照している[gstaffのgradio-screen-recorder](https://huggingface.co/spaces/gstaff/gradio-screen-recorder)と[blaisewfのrvc-cli](https://github.com/blaisewf/rvc-cli)、外部のモデルやライブラリについては、各配布元の案内も参照してください。 [第三者ライセンスと配布物の内訳](THIRD_PARTY_NOTICES.md)

ApplioとRVCを基に、AI支援も用いてコードとドキュメントを整備しています。 [RVC WebUI](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI) · [開発者向け技術解説](docs/development.ja.md)
