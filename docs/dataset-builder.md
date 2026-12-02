# 配信・動画からデータセットを作成する

自分の配信や、音声の学習利用について許可を得たアーカイブを使います。通話相手やゲストの声が入っている場合、ボーカルを抽出した後も複数人の声が残るため、学習する話者だけのクリップを選んでください。

## 学習画面から作成

1. FFmpegを`PATH`に追加します。配信・動画URLを使う場合は [yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/Installation) も`PATH`に追加します。YouTubeの処理に必要なJavaScriptランタイムは [yt-dlpの依存関係](https://github.com/yt-dlp/yt-dlp#dependencies) を参照してください。
2. `start-amd.bat` で起動し、「トレーニング」のデータセット準備欄で「配信・ファイルからデータセットを作成」を開きます。この欄はローカル起動時に表示されます。
3. URLかローカルファイルのどちらかを指定し、新しいデータセット名を入力します。
4. 「ボーカル分離」で方法を選びます。「ローカル分離（Demucs / RX 7600）」を選ぶと、このPCで `htdemucs` の分離を実行します。初回は公式のモデル重み（約80 MiB）を取得します。既存のAMD環境でローカル分離が見つからない場合は、`powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\update-amd.ps1` を実行してApplioを起動し直してください。 [Demucs](https://github.com/facebookresearch/demucs)
5. 「データセットを作成」を押します。完了後、`assets/datasets/<名前>/` が選択され、音声分割が`Skip`に切り替わります。何本か試聴したら、いつもどおり前処理と特徴抽出を実行します。

「MVSep」を選ぶと、音声を最大600秒のステレオWAVに分け、順番に送信します。1時間ちょうどで6本、端数があれば末尾の1本も処理します。各パートは100 MB未満で、返却されたボーカルを使います。利用にはAPIトークンと送信への同意が必要です。トークン欄が空の場合は起動時の環境変数`MVSEP_API_TOKEN`を使います。モデルやアカウント設定によってはクレジットを消費します。 [APIトークン](https://mvsep.com/en/full_api) · [MVSepのプラン](https://www.mvsep.com/en/plans)

すでに声だけのファイルは「無音カットのみ」で処理できます。PC内のファイルなら、ローカル分離と無音カットはPC内で完結します。URL入力の場合はどの方法でもyt-dlpで音声を取得します。

初期値は無音しきい値`-40 dBFS`、無音区間`0.45秒`、最小長`1秒`です。分割点の周りに最大90ミリ秒を残し、長く続く区間は10秒以下に分けます。出力は40 kHz、16 bit、モノラルのWAVです。小声が途切れる場合は、しきい値を`-45 dBFS`などに下げてください。

処理が途中で止まった場合、作成中のデータセットは保存されません。受付済みのMVSepジョブはサービス側で続く場合があるため、再実行前にMVSepの履歴を確認してください。配信の取得は、公開済みのアーカイブがyt-dlpで取得できる場合に使用できます。

## コマンドライン

プロジェクトのフォルダでPowerShellを開きます。仮想環境を別の場所へ作成した場合は、Pythonのパスを読み替えてください。

```powershell
# トークンは環境変数 MVSEP_API_TOKEN で渡す
.\.venv-amd\Scripts\python.exe -m scripts.prepare_dataset --url 'https://example.com/archive' --mode mvsep --output 'assets/datasets/my_voice'

# RX 7600でボーカルを分離して、学習用WAVを作る
.\.venv-amd\Scripts\python.exe -m scripts.prepare_dataset --input 'D:\audio\archive.mp4' --mode demucs --output 'assets/datasets/my_voice_demucs'

# ボーカル素材をローカルで分割する
.\.venv-amd\Scripts\python.exe -m scripts.prepare_dataset --input 'D:\audio\voice.wav' --mode local --output 'assets/datasets/my_voice_local'

# MVSepに手動で出すための10分WAVだけを作る
.\.venv-amd\Scripts\python.exe -m scripts.prepare_dataset --input 'D:\audio\archive.mp4' --mode split --output 'D:\audio\mvsep_parts'
```

`--mode split`は無音処理をせず、ステレオの10分パートを保存します。保存先には新しいフォルダを指定します。
