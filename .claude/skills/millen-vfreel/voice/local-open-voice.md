# Local open-source voice (recommended, free)

When no voice is chosen, rendering uses this by default: the preset voices of the open-source voice model Qwen3-TTS. The model runs on your own Mac, needs no key, costs nothing, and does not go online while rendering.

If you want the narration voices often heard on Douyin, or your machine is not an Apple-silicon Mac, see `paid-voices.md` in the same folder: about 0.1 yuan per video, and it works as soon as the key is in place.

## Install with one command

Run `./setup.sh` first, then in the repository root run:

```bash
./setup-voice.sh
```

It does these steps in order. Each step stops and says why if it fails; rerunning the same command picks up where it left off (nothing already downloaded is downloaded again):

1. Check the machine: Apple-silicon Mac, `ffmpeg`, Python 3.11–3.13, free space (keep at least 8GB).
2. Create a Python environment just for voice and install `mlx-audio`, `mlx-whisper` and other packages, pinned to the versions tested to work. These packages are not installed into the project's own `.venv`.
3. Download two models from Hugging Face, also pinned to fixed versions:
   - `mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit`, about 2.9GB, Apache-2.0, for synthesising speech;
   - `mlx-community/whisper-large-v3-turbo`, about 1.5GB, for listening: after each line is read, the program transcribes it and compares it with the line, and if it was misread, reads it again once.
4. Read three test lines with the preset voice `ryan`. The recordings go in `dist/试读/ryan/` and you can play them directly: `afplay dist/试读/ryan/1.wav`.

Measured (2026-11-30, one Apple-silicon Mac, fresh clone, fresh folder): about 10 minutes from start to the finished test read, download speed about 7MB/s; the install takes 5.9GB (Python environment 1.5GB, the two models 4.4GB). Verified only on this one machine; if something fails on another machine, please open an issue.

Common variants:

| What you want | Command |
|---|---|
| Install somewhere else, e.g. an external drive | `./setup-voice.sh --dir /<drive>/vidfactory` (the location is recorded in `~/.config/vidfactory/local.env`, and the old file is kept as `.bak`) |
| Slow downloads in mainland China: use a mirror | `HF_ENDPOINT=https://hf-mirror.com ./setup-voice.sh` |
| Also install the clone model needed for "use your own voice" | `./setup-voice.sh --clone` (about 2.9GB more) |
| Skip the test read after install | `./setup-voice.sh --no-test` |

Without `--dir`, it installs under `~/.local/share/vidfactory/`. To uninstall, delete the two folders `qwen3-tts` and `breeze-tts-2` there; nothing is left anywhere else.

## Which voices there are

The model has 9 built-in speakers; 7 of them suit Chinese and can all be chosen. The descriptions are translated from the official model page. The other two are `ono_anna` (native Japanese) and `sohee` (native Korean); see "English and Japanese videos" below.

| Name | Gender | Official description |
|---|---|---|
| `ryan` | Male | Driving, strong sense of rhythm. **The default when no voice is chosen** |
| `uncle_fu` | Male | Older, low and mellow |
| `aiden` | Male | Sunny, clear mid range |
| `vivian` | Female | Young, bright, a little edgy |
| `serena` | Female | Young, warm and soft |
| `dylan` | Male | Young, Beijing accent |
| `eric` | Male | Lively, Chengdu accent, slightly husky. Reads in Sichuanese |

The official advice is that each speaker sounds best in its native language: `ryan` and `aiden` are native English speakers; `uncle_fu`, `vivian`, `serena`, `dylan`, `eric` are native Chinese speakers. The default is still `ryan`, because this pipeline's speed and manner were tuned by testing with it; the others have not been tuned one by one, so do a test read before deciding.

Measured (the same three lines): `ryan`, `uncle_fu`, `aiden`, `vivian`, `serena` and `dylan` all passed the read-back check; `eric` reads in Sichuanese, the transcription does not match the lines, and all three failed. Rendering with it rereads every line up to the limit, takes about three times as long, and self-review carries a 「听写不符」 (read-back mismatch) warning.

```bash
.venv/bin/python tools/voices.py list             # 看有哪些、现在能不能用
.venv/bin/python tools/voices.py try uncle_fu     # 用它真读三句，照出片时的口吻和语速
.venv/bin/python tools/voices.py use uncle_fu     # 这台机器以后出片都用它；取消：use --clear
```

(The comments mean: see what exists and whether it is usable now; read three real lines with it, in the manner and speed used for rendering; use it for every video on this machine from now on, undo with `use --clear`.)

For one video only: write `"voice_pick": "uncle_fu"` in that video's `script.json`.

## English and Japanese videos

Write `"lang": "en"` or `"lang": "ja"` at the top level of `script.json`, and the voice-over is read in that language, with the read-back check done in that language too. When no voice is named:

| Language | Default speaker | Official description |
|---|---|---|
| English | `ryan` | Male, driving, strong sense of rhythm; English is its native language |
| Japanese | `ono_anna` | Female, playful; native Japanese |

To change it: set `"voice_pick"` to another preset voice (for English you can try `aiden`). The official voices in the catalog and your own cloned local voices are all Chinese; foreign-language videos do not use them, and the hand-off notes say why in one sentence. When the local model is not installed, it falls back to the system voice for that language (macOS: Samantha for English, Kyoko for Japanese), good only for test runs.

What differs from Chinese videos:

- Chinese is synthesised in one go and then cut into lines; English and Japanese are synthesised line by line, with a pause between lines 0.1 seconds longer than in Chinese.
- The Japanese read-back check gives the original line to the listening model as a hint, so that the same words written in kanji or in kana are not judged as misreads; this makes the check a little looser than for Chinese. **It cannot catch a wrong kanji reading** (measured: 「潮汐ロック」 (tidal locking) was read with the kun reading, and the check still gave full marks). For words whose reading you are unsure of, write them in kana in that line's `tts_text` (the captions still show the kanji in `text`), for example `"tts_text": "…ちょうせきロックと呼ぶ。"` (… is called tidal locking.).
- `sohee` (Korean) can be chosen, but no Korean video has been made, and the program has not been tuned for Korean in any way.

Measured (2026-11-30): the repository's English and Japanese sample videos, 11 lines each, both passed the read-back check. **No one has listened to them**; judge accent and phrasing by ear yourself.

## Good to know

- Runs only on Apple-silicon Macs (the model uses MLX). Intel Macs, Linux and Windows cannot install it; use the paid official voices.
- 16GB of memory is recommended. Whether 8GB runs stably is **not verified**.
- Measured about 20 seconds per line (including the read-back check after reading); a video of a dozen or so lines takes about 5 minutes of voice-over. It is shorter with the model on the internal drive and a faster machine.
- The fully automatic pipeline sets the preset voice's manner to 「新闻评论博主口播」 (news-commentary blogger narration), then speeds it up to 1.15× after reading. To change it, edit `OLD_FAST_VOICE` in `vidfactory/hot/produce.py`.
- When the model sits on an external drive, the drive occasionally crashes the voice process outright: rerun that step; lines already made are not redone.
- The preset voices come with the model; we have not checked where each recording came from. Do not use them to pass as a real person.
- The model cannot hear sound: when handing off, say clearly that no one has listened to the voice-over.

## License

Qwen3-TTS is Apache-2.0 and can be used commercially. The listening model is a converted version of OpenAI Whisper; the upstream is marked MIT, and the converted repository has no license of its own. Details in `THIRD_PARTY.md` at the repository root.
