<p align="center"><img src="docs/media/cover.png" alt="FactReel: one trending topic in, one sourced vertical explainer out" width="880"></p>

<p align="center">English · <a href="README.md">中文</a></p>

# FactReel

**One trending topic in → one 30–90 second vertical explainer out. Every frame is drawn by code, every line of narration carries a source.**

<p align="center"><img src="docs/media/demo.gif" alt="First 15 seconds of the bundled example" width="300"></p>

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![Node.js 18+](https://img.shields.io/badge/Node.js-18%2B-339933.svg)](https://nodejs.org/)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757.svg)](.claude/skills/vf-make/SKILL.md)

FactReel is a Claude Code skill (the skill is named `vf-make`, the CLI is `./vf`) plus a rendering pipeline for short news explainers: topic → fact chain → script with per-line sources → voice-over → shots → cover → self-review → publish bundle. You decide three things — which topic, which angle, how deep. The pipeline does the rest.

The skill pages, the shot fields and the narration are written in Chinese, because the pipeline was built for Chinese-language short video (Douyin-style 9:16). The code runs anywhere; adapting the skill pages to another language is on the roadmap.

![One narration line, five visual bases](docs/media/bases.jpg)

## Your first video in three minutes

Requirements: macOS or Linux, Python 3.11+, Node.js 18+, ffmpeg. No API keys and no models needed.

```bash
git clone https://github.com/millennialdreamer/factreel.git
cd factreel
./setup.sh
./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent
```

`./setup.sh` installs the Python packages and Remotion dependencies and downloads the headless browser used for rendering (about 100 MB, once). If that download stalls, rerun `./setup.sh`, or run `cd vidfactory/visual/remotion && npx remotion browser ensure`.

The last command takes a bundled example script and runs voice-over, rendering and packaging without calling any model. The result lands in `dist/demo-costco-hundred-dollars/`. With nothing configured, macOS falls back to the built-in system voice (good enough for a trial run only) and a code-synthesised music bed. See "Voice: three routes" below for a real voice.

Then make your own. Open Claude Code in the repo and say:

> 用 FactReel 做一条片：<a topic or a news URL>

## What makes it different

- **Sources per line.** The script is built on a fact chain; every claim points to a URL that was actually opened. Pages behind a login or a CAPTCHA are skipped, never worked around, and a guess is never promoted to a fact.
- **Code-drawn visuals.** Numbers, charts, timelines, maps and kinetic type are React components rendered with Remotion. No AI image or video generation. Renders are deterministic: change one line, re-render one segment.
- **One visual base per video.** Five bases each fix colour, type, how evidence is placed and how emphasis is marked. The base is chosen from what the video is answering, then every line picks one of 23 shot types.
- **Motion follows the voice.** Voice-over is synthesised first; frame ranges, captions and sound effects are derived from the real audio timing.
- **A review you can audit.** Before packaging, the pipeline extracts first frames, per-line stills, four-frame motion strips and two measured numbers (longest gap without anything new on screen, share of the frame that has content), has a model look at every image, fixes what it flags and repeats.

## Three ways in

| Entry | How | For |
|---|---|---|
| Say it in Claude Code | "用 FactReel 做一条片：<topic or URL>" in the repo directory | Letting Claude follow the nine skill pages end to end |
| One command | `./vf hot produce --local <选题.json>` (script, shots and review call your local `claude` CLI). Add `--no-agent` to skip all model calls and produce from an existing `script.json` | You already have a topic file or a finished script |
| Step by step | `./vf new <slug> --title "…"`, fill in the script, then `./vf tts`, `./vf visuals`, `./vf mux`, `./vf qa`, `./vf publish` | Checking every stage yourself |

Nothing connects to any cloud service. The topic file format is described in [docs/选题格式.md](docs/选题格式.md).

## Voice: three routes

The pipeline walks a fixed order and uses the first voice that works: the one you picked → your default local voice → the local preset voice → an official voice whose key is present → the macOS system voice. Which voice was used, and why it fell back, is recorded in `voice_report` inside the script.

| Route | Needs | Cost | Notes |
|---|---|---|---|
| System voice | macOS `say` | Free | Trial runs only |
| Paid official voices | Your own Volcengine or Azure Speech key, kept in `~/.config/vidfactory/` | Volcengine: about CNY 3 per 10k characters for the new voices, CNY 5.5 per 1k calls for the classic ones; Azure has a free monthly tier. Check each provider's console for current prices | 21 voices commonly heard on Douyin / CapCut are catalogued in [`声音/清单.json`](.claude/skills/vf-make/声音/清单.json); sign-up steps in [`声音/怎么开通和付费.md`](.claude/skills/vf-make/声音/怎么开通和付费.md) |
| Your own local voice | An Apple-silicon Mac, the MLX build of Qwen3-TTS, and a short recording of **your own voice or one you are licensed to use** | Free | See [`声音/用自己的本机声音.md`](.claude/skills/vf-make/声音/用自己的本机声音.md) |

Keys never go into the repo, the chat or the logs.

## Music

In order: a track generated by a local ACE-Step install (optional) → your own `episodes/<slug>/audio/bgm.*` → a code-synthesised bed. Or set `music.mode = "platform"` to ship without music and add it in the platform's editor.

## Five bases, 23 shots

| Base | Look | Best for |
|---|---|---|
| A Investigation file | Near-black, monochrome evidence, red marks | "Is this actually true?" |
| B Swiss grid | White, black type, Klein blue, big numbers | "What is it? How big is the number?" |
| C Constructivist montage | Paper, black and red, halftone photos, slanted bands | "Why did this blow up?" |
| D Line drawing on white | Warm white, thin black lines, a touch of orange | "How does it work?" |
| E Financial paper | Salmon paper, serif headlines, thin-line charts | "Where does the money go?" |

Shot types include evidence close-up, quote, big number, comparison, three steps, collage wall, timeline, line chart, balance, dot grid, bars, stick figures, map, icon, causal chain, satellite map, crowd scene, money flow, share ring, ranking, chat log, plus two accents (stress word, section break).

## Local configuration

Machine-specific paths live in environment variables or in `~/.config/vidfactory/local.env` (one `NAME=value` per line; the environment wins). Nothing machine-specific is hard-coded.

| Variable | What | Default |
|---|---|---|
| `VF_QWEN3_HOME` | Local TTS model and `voices/` | `~/.local/share/vidfactory/qwen3-tts` |
| `VF_BREEZE_HOME` | Python env shared by local TTS, plus the ASR model | `~/.local/share/vidfactory/breeze-tts-2` |
| `VF_ACE_HOME` | ACE-Step install | `~/.local/share/vidfactory/ace-step` |
| `VF_CLAUDE_BIN`, `VF_CLAUDE_MODEL` | `claude` CLI and model for the one-command route | found on `PATH`; `opus` |

Run `./vf doctor` at any time: it reports what is required, which voice a render would use right now, and which optional pieces are missing.

## Honest notes

- The Volcengine and Azure voice modules follow the official docs and are covered by tests, but have not been called with real keys yet.
- The local TTS install steps are only known to work on the author's machine.
- Output is vertical 1080×1920 only. Nothing is published automatically. The video carries no AI watermark: tick "AI-generated content" yourself when you upload.
- The self-review looks at stills and motion strips, not at the moving video, and nobody has listened to the audio for you.
- Windows is untested.

## What it will not do

- Publish to any platform for you.
- Log in to sites or get around CAPTCHAs, login walls or platform risk controls.
- Clone someone else's voice.

## License

Code is released under [Apache-2.0](LICENSE). Third-party software, fonts, models and voice services keep their own terms — see [THIRD_PARTY.md](THIRD_PARTY.md). Note that **Remotion has a separate paid license for companies**; read its terms before commercial use. You are responsible for what you make and publish with this tool; see the [disclaimer](免责声明.md).

## Roadmap

- A clean-machine run on Linux.
- Real-key verification of both voice providers.
- An install script for the local TTS model.
- Landscape output.
- English skill pages.
