# v0.1.0-alpha.1

[English](release-v0.1.0.md)

RVC ROCm for Windowsの最初のα版です。Applioをベースに、Radeon RX 7600でWindowsネイティブのRVC学習と推論を実行します。

## この版の内容

- RX 7600の検出と34項目のGPU診断
- RVC v2・40 kHz・HiFi-GANのFP32学習、エポック終了時の一時停止、G/Dからの再開
- 推論用PTHと検索データ入りのFAISS INDEXの出力
- CPUのRMVPEとContentVecによる学習用特徴抽出
- ソースZIPに含まれるインストーラー、修復手順、ローカルのApplio UI
- データセット作成時のローカルDemucsまたはMVSep分離。MVSepでの複数パート通しの完了は未検証です。

## 導入

uvとFFmpegを用意し、ソースZIPを書き込み可能な場所に展開します。`install-amd.bat` の完了後、`start-amd.bat --open` でローカルUIを開きます。インストーラーは専用のPython 3.12環境と40 kHz用モデルを用意します。 [導入と復元の手順](install.md)

## 検証結果と制限

- Windows 11 Pro x64（ビルド26300）、Radeon RX 7600 8 GB、Adrenalin 26.11.2、CPython 3.12.13、TheRock `10.3.0a20261124` と同ビルドのPyTorchで確認しました。
- この実機では、ソースZIPの展開先から新規環境へのセットアップとUI起動を確認しました。 [最終監査](release-audit.ja.md)
- 20エポック版のPTHとINDEXで、通常版Applio、公式RVC WebUI、w-okadaのRVC v2 CPUパイプラインによる変換を確認しました。
- RX 7600の推奨設定はFP32・バッチサイズ2です。実験的機能のFP16では勾配が非有限になった例があり、バッチ4ではGPUタイムアウトが発生しました。20エポックの参照試験はFP32・バッチ2で再開して完了しました。
- 学習と推論を検証したGPUはRX 7600のみです。RX 7600 XTを含む他のGPU、別のクリーンなWindows端末でのセットアップ、32/48 kHz学習、w-okadaデスクトップ版のマイク入力は未検証です。 [GPU対応表](gpu-compatibility.md) · [テスト報告](../TEST_REPORT.md)

Applioの著作権表示とMITライセンス、RVCのMITライセンス、同梱UI素材の表示を収録しています。 [第三者ライセンスと配布物の内訳](../THIRD_PARTY_NOTICES.md)
