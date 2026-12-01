# 自分のローカル音声を使う

**使うのは自分の声か、使う許可を得た声だけです。**

これは無料のローカル音声の方法です：モデルがあなたの録音のスタイルで読み、声も話し方もその録音に従います。声とモデルは自分の Mac にだけ置かれ、キーは不要です。

録音なしですぐ使える無料の音声がほしいだけなら、同じフォルダの `local-open-voice.md` を参照してください。コマンド一つでプリセット音声が入ります。

## 必要なもの

- Apple シリコンの Mac。Intel の Mac、Linux、Windows には対応していません。
- ユニファイドメモリは 16 GB をすすめます。8 GB で安定して動くかは**確かめていません**。
- ディスクの空きを少なくとも 11 GB 残します。

## 1. モデルを入れる

先に `./setup.sh` を実行し、それからリポジトリのルートで次を実行します：

```bash
./setup-voice.sh --clone
```

プリセット音声に必要なものすべて（`local-open-voice.md` を参照）に加えて、声のクローン用の `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`（約 2.9 GB、Apache-2.0）を入れます。すでに `--clone` なしで実行していてもかまいません。このコマンドを実行すると、足りないモデルだけを足します。

外付けドライブに入れるには：`./setup-voice.sh --clone --dir /<drive>/vidfactory`。以下の `~/.local/share/vidfactory` は自分のフォルダに置き換えてください。

インストール後、プログラムは次の場所を見ます（`VF_QWEN3_HOME` の既定は `~/.local/share/vidfactory/qwen3-tts`、`VF_BREEZE_HOME` の既定は `~/.local/share/vidfactory/breeze-tts-2`）：

```text
<VF_QWEN3_HOME>/models/Qwen3-TTS-12Hz-1.7B-Base-8bit/config.json
<VF_QWEN3_HOME>/voices/<name>/ref.wav
<VF_QWEN3_HOME>/voices/<name>/ref.txt
<VF_BREEZE_HOME>/.venv/bin/python
<VF_BREEZE_HOME>/models/whisper-large-v3-turbo/
```

## 2. 自分の参照録音を録る

8〜15 秒録ります。静かな部屋で、ふだん話す音量と速さで。音楽なし、残響なし。一語ずつに切り詰めないでください。

録音を 24 kHz モノラルの WAV に変換します：

```bash
ffmpeg -i 我的录音.m4a -ar 24000 -ac 1 -c:a pcm_s16le ref.wav
```

（`我的录音.m4a` は「自分の録音.m4a」の意味です。自分のファイル名を使ってください。）

音声のフォルダを作ります。例の名前は自分のものに変えてかまいません。他人と同じ名前にはしないでください：

```bash
mkdir -p ~/.local/share/vidfactory/qwen3-tts/voices/我的声音
mv ref.wav ~/.local/share/vidfactory/qwen3-tts/voices/我的声音/ref.wav
```

（`我的声音` は「自分の声」の意味で、このページの以降で使う例の音声名です。）

同じフォルダに `ref.txt` を作ります。`ref.wav` で実際に話している内容を、数字の読み方も含めて一字一句そのまま書かなければなりません。プロンプトは書かず、要約もしません。

フォルダは最終的に次のようになります：

```text
<VF_QWEN3_HOME>/voices/我的声音/
├── ref.wav
└── ref.txt
```

## 3. 自分の音声を選ぶ

リポジトリのルートで次を実行します：

```bash
.venv/bin/python tools/voices.py use 我的声音
```

これでこのマシンの既定の選択が記録されます。以後の描画はこれを最優先で使います。

一本の動画だけで使うには、その動画の `script.json` に次を書きます：

```json
"voice_pick": "我的声音"
```

## 4. 確かめる

同じくリポジトリのルートで次を実行します：

```bash
./vf doctor
.venv/bin/python tools/voices.py list
```

`doctor` の「声音」（音声）の節に、ローカルモデルと選んだ音声が使えると表示されるはずです。`list` の最後には「这台机器自己存的本机声音」（このマシンに保存したローカル音声）とあなたの名前が表示されるはずです。

表示されないときは、まずフォルダ名、`ref.wav`、`ref.txt`、`local.env` の二行が正確に一致しているかを確かめます。
