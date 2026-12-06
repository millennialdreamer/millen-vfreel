<p align="center"><img src="docs/media/cover-en.png" alt="millen-vfreel: one topic in, a sourced vertical explainer out" width="880"></p>

<p align="center"><b>English</b> · <a href="README.zh.md">中文</a> · <a href="README.ja.md">日本語</a></p>

# millen-vfreel

**Give it a topic. Get a 30–90 second vertical explainer video. Every frame is drawn by code, and every factual line has to carry a registered source or the checks fail.**

[![CI](https://github.com/millennialdreamer/millen-vfreel/actions/workflows/ci.yml/badge.svg)](https://github.com/millennialdreamer/millen-vfreel/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![Node.js 20+](https://img.shields.io/badge/Node.js-20%2B-339933.svg)](https://nodejs.org/)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757.svg)](.claude/skills/millen-vfreel/SKILL.md)

<table align="center">
<tr>
<td align="center"><img src="docs/media/demo-zh.gif" alt="Opening of the Chinese example" width="250"><br><sub><b>中文</b> · figures from an annual report<br>Look: financial newspaper</sub></td>
<td align="center"><img src="docs/media/demo-en.gif" alt="Opening of the English example" width="250"><br><sub><b>English</b> · one paper, no pictures at all<br>Look: Swiss grid</sub></td>
<td align="center"><img src="docs/media/demo-ja.gif" alt="Opening of the Japanese example" width="250"><br><sub><b>日本語</b> · photos from a NASA page<br>Look: case file (images: NASA)</sub></td>
</tr>
</table>

<p align="center"><sub>The openings of the three bundled examples: ready-made scripts, voiced and rendered without calling any model. The GIFs are silent.</sub></p>

> **Three languages.** The skill pages are in English (authoritative), Chinese and Japanese, and a video can be Chinese, English or Japanese: set `"lang": "en"` or `"ja"` in the topic file or `script.json`, and the voice, the read-back check, the caption splitting and the fonts follow. Chinese is the most tuned. One fully automatic English video and one Japanese video have been made end to end; see the honest notes below.

- **What you give it:** a topic, a news URL, or a script you already wrote.
- **What you get:** a publish package in `dist/<episode>/` with a 1080×1920 video, a cover image, subtitles, a source list and post copy. Uploading is up to you.
- **What it is:** a Claude Code skill (named `millen-vfreel`) plus a command-line pipeline (`./vf`). You decide three things: which topic, which angle, how deep.

## Your first example video in a few minutes

```bash
git clone https://github.com/millennialdreamer/millen-vfreel.git
cd millen-vfreel
./setup.sh
./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent
```

The last command takes a script that ships with the repo and runs voice-over, rendering and packaging without calling any model. The example folder is copied to `episodes/demo-costco-hundred-dollars-run/` first, so the shipped files stay untouched, and the result lands in `dist/demo-costco-hundred-dollars-run/`. Measured on an Apple-silicon Mac: setup takes about a minute, plus a one-time download of the ~100 MB headless browser used for rendering; the example itself takes about three minutes.

`选题.json` means "topic.json". It is a real filename, so copy it exactly as shown.

Three examples ship with the repo. They differ in language, in source material and in look, and they all run with the same command; only the folder name changes:

| Example | Language | Material | Look | Folder name in the command |
|---|---|---|---|---|
| Costco's annual report: do thin margins mean low prices? | Chinese | figures from an annual report | E, financial newspaper | `demo-costco-hundred-dollars` |
| Why can Transformer attention run in parallel? | English | one paper, no pictures | B, Swiss grid | `demo-en-transformer-attention` |
| 月はいつも同じ面。それでも自転しているのはなぜ？ | Japanese | three photos from a NASA page | A, case file | `demo-ja-moon-tidal-lock` |

For the English and Japanese examples, install the local voice below first. Without it they fall back to the system voice for that language, which is only good enough for a trial run.

**Recommended next step: install the free local voice** (Apple-silicon Macs):

```bash
./setup-voice.sh
```

One command installs the open-source TTS model Qwen3-TTS (Apache-2.0): about 4.5 GB to download, and it reads three test sentences when it finishes. Measured in a fresh clone: about 10 minutes from start to the end of the test read, at roughly 7 MB/s download speed. After that, every run uses its preset speaker `ryan` by default, with no keys and no network access while producing. You can skip it and the pipeline falls back to the system voice, which is only good enough for a trial run. On other systems, or if you want the narrator voices people know from Douyin, use a paid official voice: roughly ¥0.1 per video, and it works as soon as the key is in place. See "Voice" below.

Install these first:

| System | What to install | Status |
|---|---|---|
| macOS | `brew install python@3.12 node ffmpeg` | Verified. On Apple silicon, run `./setup-voice.sh` next to install the free local voice; with no voice configured it falls back to the built-in `say` voice, which is only good enough for a trial run |
| Ubuntu / Debian | Python 3.11+, Node.js 20+ (distro packages may be too old; use NodeSource or nvm), `sudo apt install ffmpeg espeak-ng fonts-noto-cjk` | On 2026-12-01 a fresh Ubuntu 24.04 cloud runner installed from scratch and rendered all three examples (`.github/workflows/smoke.yml`; run it by hand from Actions to check again). The local open-source voice cannot be installed on Linux; use a paid official voice for real videos. `espeak-ng` is the zero-config trial voice; without it and without any other voice the pipeline stops and tells you why |
| Windows | Not supported natively (the entry point is a shell script). Use WSL2 and follow the Ubuntu row inside it; the render browser also needs a few system libraries, listed in the Windows job of `.github/workflows/smoke.yml` | On 2026-12-01 a fresh Windows cloud runner installed inside WSL (Ubuntu 24.04) and rendered the Chinese example |

Then run `./vf doctor`. It lists what is required, which voice a run would use right now, and which optional parts are missing.

> **Remotion licensing.** Frames are rendered with [Remotion](https://www.remotion.dev/), which `./setup.sh` installs. Remotion is not Apache-2.0: individuals (including commercial use) and for-profit organisations with up to 3 employees can use it for free; larger organisations need a Company License. Read [the licence of the pinned version](https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md) before you start.

To make your own video, open Claude Code in the repo and say:

> Use millen-vfreel to make a video about <topic or news URL>

or, in Chinese:

> 用 millen-vfreel 做一条片：<topic or news URL>

## How a video gets made

![The seven steps](docs/media/pipeline.png)

Seven steps: topic → script → assets → look → shots → voice and music → review and packaging. You do step 0; the rest runs on its own. Two gates sit on top: a factual line without a registered source fails the checks, and a review loop looks at the rendered frames, lists problems, fixes the shots and re-renders, for at most four rounds.

The package in `dist/<episode>/` contains the video, the cover, subtitles, the source list (`sources.md`) and post copy. `sources.md` is written by `./vf facts`; rerun it after you change the script.

## It does not pretend to pass

![A real fully automatic run](docs/media/review.png)

The chart is from a real fully automatic run, started from a fresh clone: one 42-second video in about an hour. In each round the reviewing model opens dozens of extracted frames one by one, while the program measures how empty each shot is and how long it goes without anything new on screen. After four rounds the list was not empty, so the pipeline wrote the remaining items into the handover note instead of reporting success.

So: **it does not promise a polished video in one go. Watch and listen to the result yourself before you publish.**

## How it differs from typical auto-video tools

- **Factual lines must register a source.** Each factual statement in the script points to a source; analogies, inferences and questions are labelled as such. `./vf facts` checks that the links and registrations exist. **It does not open the source and verify it for you.** Whether a source really supports a line is for the writer (human or model) to check against the original.
- **Frames are drawn by code.** Numbers, charts, timelines, maps, stick figures and kinetic type are rendered with Remotion. No AI image or AI video generation. News photos and screenshots of pages and posts are used only as attributed material.
- **One look per video.** Five looks, each with fixed colours, fonts, ways of placing evidence and ways of emphasising, so the style does not jump around inside one video.
- **Motion follows the narration.** Voice-over is synthesised first; shot timing and captions are built from the real duration of each line.
- **Review leaves a trail.** First frame, cover, one frame per line and a motion strip per line are checked for empty screens, overlapping text and picture–narration mismatch. Whatever is not fixed is written down.

## Three ways in

| Entry | How | For whom |
|---|---|---|
| One sentence in Claude Code | In the repo, say "用 millen-vfreel 做一条片：<topic or URL>" | You want to discuss angle and depth as you go |
| One command, fully automatic | `./vf hot produce --local <topic.json>`. Script writing, shot layout and review call your local `claude` CLI. Add `--no-agent` to skip the model; this requires a finished `episodes/<episode>/script.json` | You already have a topic file or a finished script |
| Step by step | `./vf new <episode> --title "…"` → fill in `script.json` (including the top-level `base` and each line's `visual`) → `./vf validate <episode>` → `./vf scriptlint <episode>` → `./vf facts <episode>` → `./vf tts <episode>` → `./vf visuals <episode>` → `./vf mux <episode>` → `./vf qa <episode>` → `./vf publish <episode>` | You want to inspect every stage |

- The topic file can be written by hand or by Claude. Format: [docs/topic-format.md](docs/topic-format.md); a starting point: [docs/选题示例.json](docs/选题示例.json).
- Running the automatic command again on the same topic **resumes**: finished steps are not redone. After changing the script, assets or voice, add `--from script`, `voice`, `shots`, `render`, `review` or `pack` to redo from that step (the Chinese names `剧本`, `配音`, `画面`, `出片`, `自审`, `打包` work too). When a run gets stuck, the terminal says at which step and why, and the command exits non-zero.
- The skill needs no separate install: it ships in the clone at `.claude/skills/millen-vfreel/`, and Claude Code picks it up when you open the clone folder. Installing it as a plugin elsewhere (for example from [millen-reels](https://github.com/millennialdreamer/millen-reels)) only makes the agent tell you to come back to the clone, because the pipeline lives here.
- To write your own React scenes instead of using the built-in shots, run `./vf scaffold <episode>` after `./vf tts` and fill in the generated components before rendering.

<p align="center"><img src="docs/media/demo-auto.gif" alt="Opening of a fully automatic run" width="220"><br><sub>The opening of a fully automatic run, in Chinese: a model wrote the script, laid out the shots and reviewed the result (images: NASA)</sub></p>

What touches the network: setup downloads dependencies and the browser; installing the local voice downloads models from Hugging Face; the three automatic steps call the Claude account you are logged into locally; official voices call their provider's API when configured; fetching images and screenshots visits the source URLs you supplied (public addresses only). Neither the local voice nor the system voice uses the network while producing, so the `--no-agent` route with either of them produces a video without any network access.

## Voice: a free local voice, or cheap official voices

The program walks a fixed order, uses the first voice that works, and records "picked / actually used / why it fell back" in the script's `voice_report`.

| Route | What you need | Cost | Notes |
|---|---|---|---|
| **Local open-source voice (recommended)** | An Apple-silicon Mac. `./setup-voice.sh` installs Qwen3-TTS (MLX build, Apache-2.0) and the speech-recognition model used to check each line; about 4.5 GB to download | Free. No keys, no network while producing | Ships with 7 preset speakers; the default is `ryan`, switch with `.venv/bin/python tools/voices.py use <name>`. The install script has been run end to end in a fresh clone, on one machine only. See [the local open-source voice](.claude/skills/millen-vfreel/voice/local-open-voice.md) |
| Paid official voices | Any OS. A Volcengine or Azure account and keys, kept in your own config directory, never in the repo. Once the keys are in place, `.venv/bin/python tools/voices.py use <name>` and every later run uses that voice | Cheap: Volcengine new API ¥3 per 10k characters, roughly ¥0.1 for a ~300-character video, with 20k free trial characters; Azure free tier 500k characters per month. Volcengine old API ¥5.5 per 1k calls (voices outside its free list cost an extra ¥1,000 per voice per month after the trial, so pick around them). Check the provider's console for current prices | The 21 narrator voices most often heard on Douyin and CapCut; activation steps and per-voice pricing are in [official voices and pricing](.claude/skills/millen-vfreel/voice/paid-voices.md). The integrations follow the official docs and have tests, but **have never been called with real keys** |
| Your own voice | The local model above plus a cloning model (`./setup-voice.sh --clone`), and a recording of your own voice or one you are authorised to use | Free | See [using your own local voice](.claude/skills/millen-vfreel/voice/your-own-voice.md) |
| System voice | `say` on macOS; `espeak-ng` on Linux | Free | Trial runs only, and slow: the Japanese example runs 107 s with `espeak-ng` versus 63 s with the local preset voice |

Use only your own voice or a voice you have explicit permission to use. An open-source model licence does not give you the right to imitate a person.

## Works with millen-plotreel and millen-tunereel

millen-vfreel is one of three skills in [millen-reels](https://github.com/millennialdreamer/millen-reels). The other two plug in when they are installed; nothing changes when they are not. `./vf doctor` says which ones it found.

- **[millen-plotreel](https://github.com/millennialdreamer/millen-plotreel)** (story structure): before the script is written it picks the closest explainer skeleton (WSJ formula, SCQA, inverted pyramid and others) and lays the topic into each beat. After writing, its narration check makes sure the opening question gets answered and a question stays open at least every 8 seconds.
- **[millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)** (music): the video is made without music first, then tunereel picks one existing piece of music, sets the level, lays it under and self-checks. Rework lays the same cue sheet again. A song that may be used only inside a platform is not mixed in; the hand-off notes say which song to add when uploading, from which second and how loud.

Details are in the skill page, section "Working with the other millen skills".

## Music

If millen-tunereel is installed, it picks the music first (see above). Otherwise, in order of availability: a track generated by a local ACE-Step install → your own `audio/bgm.*` in the episode folder → a code-synthesised bed. If the local music model fails, the program retries once and then falls back to the synthesised bed, noting the reason in the handover. You can also set `music.mode = "platform"` to ship without music and add it on the platform.

## Five looks, 23 shots

![One narration line in five looks](docs/media/bases.jpg)

| Look | Style | The question it suits |
|---|---|---|
| A Dossier | Near-black, monochrome evidence, red annotations | Is this actually true? |
| B Swiss grid | White, black type, Klein blue, lots of space | What is it? How big is the number? |
| C Constructivist montage | Paper, black and red, halftone photos, slanted bands | Why did it blow up? |
| D Line drawing | Warm white paper, thin black lines, a touch of orange | How does it work? |
| E Financial paper | Salmon paper, serif headlines, hairline charts and sources | Where does the money go? How did the data move? |

23 shots: evidence close-up, quote, big number, comparison, three steps, collage wall, timeline, line chart, balance, dot grid, bar chart, stick-figure scene, map, icon, mechanism chain, satellite map, crowd, money flow, share ring, ranking, chat log, accent word, chapter card. The news-photo opener is counted separately. Fields for every shot: [docs/script-schema.md](docs/script-schema.md).

## Local configuration

Put settings in `~/.config/vidfactory/local.env`, one `NAME=value` per line. Environment variables win.

| Name | Purpose | Default |
|---|---|---|
| `VF_QWEN3_HOME` | Local TTS model and voices | `~/.local/share/vidfactory/qwen3-tts` |
| `VF_BREEZE_HOME` | Shared Python environment for TTS and the transcription model | `~/.local/share/vidfactory/breeze-tts-2` |
| `VF_ACE_HOME` | ACE-Step music model | `~/.local/share/vidfactory/ace-step` |
| `VF_CLAUDE_BIN` | Path to the `claude` CLI | Looked up on PATH |
| `VF_CLAUDE_MODEL` | Model used by the automatic steps | `opus` |
| `VF_PRODUCE_AGENT` | Swap the writer for your own tool (path to a Python file) | The `claude` CLI |
| `VF_INSIGHT_URL` | Optional cloud topic workspace (not part of this public release) | Not connected |
| `VF_UI_LANG` | Language of the program's messages and of new `./vf new` scripts: `en` or `zh` | Chinese if the system language is Chinese, otherwise English |
| `VF_CAPTION_STYLE` | Captions in the automatic run: `plain` (white, black outline, no English sub-caption) or `keep` (each line's own style). A video's `caption_style` in `script.json` wins | `plain` |
| `VF_NARRATION_PACE` | Narration in the automatic run: `fast` or `keep` (the pauses and pace written in the script). A video's `narration_pace` wins | `fast` |
| `VF_VOICE_SPEED` | Voice speed multiplier, 0.5–2.0. A video's `voice_speed` wins | `1.15` (`1.0` with `keep`) |
| `VF_PYTHON` | Python that `./vf` runs (environment variable only; `local.env` is not read for this one) | `.venv/bin/python` made by `./setup.sh` |

## Security notes

In automatic mode the writing and reviewing model reads web pages, posts and image captions from outside, which may contain instructions aimed at it. It is therefore restricted: it can read only this repository, write only the current episode folder, and run only seven named `./vf` subcommands (validate, check sources, lint, screenshot, list and fetch images, preview the cover). No Python, no arbitrary shell, no web tools. Voice API keys are not passed into its process, and your own Claude Code settings (`~/.claude/settings.json`: allow rules, hooks) are not loaded for these runs (`--setting-sources project`). Image and screenshot fetching only visits public addresses.

That stops the "one sentence on a web page makes the model run things on your machine" class of problem. It does not protect you if you feed it an untrusted topic file, script or episode folder yourself; look at packages from other people before running them. To report a vulnerability, see [SECURITY.md](SECURITY.md).

## FAQ

**Can I make a video with no API keys at all?** Yes. On an Apple-silicon Mac, `./setup-voice.sh` installs the free local voice, which needs no keys. On other systems, do a trial run with the system voice (`say` on macOS, `espeak-ng` on Linux) and spend roughly ¥0.1 per video on an official voice for real output. If no voice is available at all, the program stops and lists the routes.

**`./setup.sh` hangs at the browser download.** Rendering uses a headless browser that is downloaded once (~100 MB). If only that step failed, retry it alone: `cd vidfactory/visual/remotion && npx remotion browser ensure`. Rerunning the whole `./setup.sh` reinstalls the Node dependencies and downloads the browser again.

**How long does a fully automatic run take, and what does it cost?** One measured run: about an hour for a 42-second video, most of it model review and rework. The cost is usage on your own Claude account; it was not measured separately.

**I changed the script but got the old video back.** Running the same topic again resumes. Add `--from script` (or the step your change affects).

**A page will not open, needs a login, or shows a CAPTCHA.** Skip that source. No logins, no bypassing. If no publicly accessible source can be found, drop the claim or leave it for a human.

**Can I just use news photos?** Registering such an image as "新闻引用" (news quotation) in the script is an internal usage label. **It does not mean you have a licence.** Prefer your own images and images that are clearly public domain or licensed for your use. Whether someone else's news photo counts as permitted quotation depends on the case and the jurisdiction; if unsure, do not use it. Clear rights first for commercial, advertising or client work.

**Does it add an AI label?** No. millen-vfreel writes no AI label or metadata. Before publishing, check the law where you are and the platform's current rules, declare AI-generated content yourself, and use the platform's labelling feature. Do not remove, hide or alter existing labels. Check especially when AI voice, AI music or AI-written scripts are involved.

**Can it make English or Japanese videos?** Yes. Fully automatic: put `"lang": "en"` or `"ja"` at the top of `选题.json` and the model writes the script in that language. Your own script: set the same `lang` at the top of `script.json` and write the narration, the on-screen text and the cover lines in that language. `demo-en-transformer-attention` and `demo-ja-moon-tidal-lock` are there to copy from. The voice is the speaker of that language in the local open-source model (`ryan` for English, `ono_anna` for Japanese). Each language's rules (reading speed, line length, hook and preachy-ending words) live in one place, the language pack in `vidfactory/lang.py`; the numbers are starting values measured on real runs.

**Does it publish automatically?** No. It only builds a local package.

**Vertical only?** Yes. 1080×1920 at 30 fps.

**Has the review already watched the video for me?** The review looks at extracted frames, a motion strip per line and a few measured numbers. It is not full video understanding, and nobody has listened to the audio. With `--no-agent` there is no model review at all; the check images are produced and left for you.

## Honest notes

- The fully automatic command (a model writes the script and reviews the cut) has been run end to end from a fresh export in Chinese, English and Japanese, on macOS. The Linux and Windows (WSL) smoke runs render the examples without a model.
- The Volcengine and Azure voice integrations follow the official docs and have unit tests, but have never been called with real keys.
- The local TTS install steps have been verified on one machine.
- This public release does not include automatic image or post discovery by topic. Given source URLs, the model can use `./vf asset page` and `./vf asset grab` to take images from the source pages; otherwise it falls back to icons, stick figures, charts and type.
- Chinese is the home ground and the most tuned. One fully automatic English video and one Japanese video have been made end to end (about 45–60 minutes each); nobody has listened to the non-Chinese voice-over by ear yet. The Japanese read-back check uses the script line as a prompt, so a misread kanji may slip through; lines that might be misread are listed under "listen to these" in the hand-off notes.
- Japanese text is drawn with the system's Japanese fonts (Hiragino on macOS). On Linux and in WSL, install Noto Sans CJK JP (`sudo apt install fonts-noto-cjk` on Ubuntu); otherwise kanji appear in their Simplified Chinese shapes. The smoke runs install it and render proper Japanese glyphs.
- Review and rework can chase their own tail: fixing one thing may surface another. The loop is capped at four rounds and the rest is written into the handover note.

## What it will not do

- Publish to any platform.
- Log in to websites or get around CAPTCHAs, login walls or platform risk controls.
- Clone someone else's voice.
- Judge copyright or likeness rights for you.

## Licence and third-party notices

The project's own code and documentation are released under Apache-2.0; see [LICENSE](LICENSE). The bundled fonts (SIL OFL 1.1), the third-party stick-figure engine (MIT), the NASA base maps and the three NASA photos used by the Japanese example are outside the Apache-2.0 grant; see [NOTICE](NOTICE). Dependencies, optional models and voice services each have their own licence or terms; see [THIRD_PARTY.md](THIRD_PARTY.md). Remotion's licence is described under the quick start above. For responsibility of use, see the [disclaimer](DISCLAIMER.md).

## Roadmap

- Run the install on people's own Linux and Windows machines (the smoke runs use fresh cloud machines).
- Call both voice APIs once with real keys.
- A cross-machine install script for the local TTS model.
- A public implementation of image discovery by topic.
- A browsable example for every look and every shot.
- Landscape output.

## More

- [Topic file format](docs/topic-format.md) · [Script fields](docs/script-schema.md)
- [The nine skill pages](.claude/skills/millen-vfreel/SKILL.md)
- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

<!-- more-from-author:start -->

## If it helped

A ⭐ on [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel) is how other people find it. Questions, ideas, or what you made with it: [open a discussion](https://github.com/millennialdreamer/millen-vfreel/discussions).

More from the same author:

- [millen-prism](https://github.com/millennialdreamer/millen-prism): rank social posts by save-rate instead of likes (Xiaohongshu, Bilibili, Douyin)
- [millen-cheaplane](https://github.com/millennialdreamer/millen-cheaplane): an MCP server that hands grunt work to cheap models and keeps your premium quota
- [millen-reels](https://github.com/millennialdreamer/millen-reels): three skills that make a short explainer video: structure, video, music
- [millen-plotreel](https://github.com/millennialdreamer/millen-plotreel): story structure and voiceover, line by line, from a one-line idea
- [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel): score a video with music that already exists
- [millen-mirage](https://github.com/millennialdreamer/millen-mirage): know when your browser automation is being throttled, before you are banned
- [millen-projtree](https://github.com/millennialdreamer/millen-projtree): break teams, goals and projects into trees where every node answers the same questions

<!-- more-from-author:end -->
