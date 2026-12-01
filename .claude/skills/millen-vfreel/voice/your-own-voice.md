# Use your own local voice

**Use only your own voice or a voice you are authorised to use.**

This is the free local voice-over option: the model reads in the style of a recording of you, and both the voice and the manner follow that recording. The voice and the model stay only on your Mac; no key is needed.

If you just want a free voice that works out of the box, with no recording: see `local-open-voice.md` in the same folder; one command installs the preset voices.

## Requirements

- An Apple-silicon Mac. Intel Macs, Linux and Windows are not supported.
- 16 GB of unified memory is recommended; whether 8 GB runs stably is **not verified**.
- Keep at least 11 GB of free disk space.

## 1. Install the model

Run `./setup.sh` first, then in the repository root run:

```bash
./setup-voice.sh --clone
```

It installs everything the preset voices need (see `local-open-voice.md`), plus `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit` for voice cloning (about 2.9 GB, Apache-2.0). If you already ran the command without `--clone`, that is fine; running this one only adds the missing model.

To install on an external drive: `./setup-voice.sh --clone --dir /<drive>/vidfactory`. Replace `~/.local/share/vidfactory` below with your folder.

After installing, the program looks in these places (`VF_QWEN3_HOME` defaults to `~/.local/share/vidfactory/qwen3-tts`, `VF_BREEZE_HOME` defaults to `~/.local/share/vidfactory/breeze-tts-2`):

```text
<VF_QWEN3_HOME>/models/Qwen3-TTS-12Hz-1.7B-Base-8bit/config.json
<VF_QWEN3_HOME>/voices/<name>/ref.wav
<VF_QWEN3_HOME>/voices/<name>/ref.txt
<VF_BREEZE_HOME>/.venv/bin/python
<VF_BREEZE_HOME>/models/whisper-large-v3-turbo/
```

## 2. Record a reference clip of yourself

Record 8–15 seconds. In a quiet room, at your normal speaking volume and speed. No music, no reverb, and do not cut it down to single words.

Convert the recording to a 24 kHz mono WAV:

```bash
ffmpeg -i 我的录音.m4a -ar 24000 -ac 1 -c:a pcm_s16le ref.wav
```

(`我的录音.m4a` is "my recording.m4a"; use your own file name.)

Create the voice folder. The name in the example can be changed to your own; do not share it with someone else's:

```bash
mkdir -p ~/.local/share/vidfactory/qwen3-tts/voices/我的声音
mv ref.wav ~/.local/share/vidfactory/qwen3-tts/voices/我的声音/ref.wav
```

(`我的声音` means "my voice"; it is the example voice name used on the rest of this page.)

In the same folder create `ref.txt`. It must write out, word for word, what is actually said in `ref.wav`, including how numbers are read. Do not write a prompt, and do not summarise.

The folder should end up as:

```text
<VF_QWEN3_HOME>/voices/我的声音/
├── ref.wav
└── ref.txt
```

## 3. Select your own voice

In the repository root run:

```bash
.venv/bin/python tools/voices.py use 我的声音
```

This records the default choice for this machine. Later renders use it first.

To use it for one video only, write this in that video's `script.json`:

```json
"voice_pick": "我的声音"
```

## 4. Verify

Still in the repository root, run:

```bash
./vf doctor
.venv/bin/python tools/voices.py list
```

The "声音" (voice) section of `doctor` should show that the local model and the selected voice are usable. The end of `list` should show "这台机器自己存的本机声音" (local voices saved on this machine) and your name.

If it is not listed, first check that the folder name, `ref.wav`, `ref.txt` and the two lines in `local.env` match exactly.
