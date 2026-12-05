# Changelog

## v0.2.0

- The author's own preferences are no longer stated as rules. SKILL.md's "Fixed for the whole account" is now "Defaults (change them to make it yours)": each default (plain white-outlined captions, the news as the first line, news → analysis → takeaway → back to the news, fast narration, voice order, music order) has a line on why it is a reasonable start and where to change it. Douyin, CapCut and the per-video price are given as facts, not as the only target. `taste.example.md` and `local.example.md` show how to override each default. Same in Chinese and Japanese.
- New settings, each with today's behaviour as the default: per video in `script.json`, `caption_style` (`plain` / `keep`), `narration_pace` (`fast` / `keep`) and `voice_speed` (0.5–2.0); per machine, `VF_CAPTION_STYLE`, `VF_NARRATION_PACE` and `VF_VOICE_SPEED` (environment or `~/.config/vidfactory/local.env`). With `narration_pace: "keep"`, self-review no longer applies the fast-narration speech-rate floor. Nothing changes when none is set.
- SKILL.md opens with "The method (by hand or in any tool)": the six rules that make these videos work, usable without the toolkit.
- The skill description is narrower (trending story or article → short vertical code-animated explainer) and points story structure and editing to millen-plotreel and music to millen-tunereel.
- `./vf cover`, `shot`, `plot`, `music`, `asset` and every other command that takes a slug now stop with a plain message and exit 1 when the episode does not exist, instead of a traceback (and no longer leave an empty episode folder behind).
- Messages that were Chinese in the English interface go through the interface language: the local voice model's setup errors and progress lines, the picture-provider error, the topic/script language mismatch and the plotreel check note in `./vf hot produce`.
- The fully automatic writer is told to read `local.md` and `taste.md` too, and the platform-music message no longer assumes Douyin.

- `docs/structures.md` (all three languages) recommended about 20 shot names that do not exist (`LongTimeline`, `ArgumentMap`, `ExperimentBoard`…); each is replaced with the closest real shot, and a test checks that every shot name on those pages is a real one.
- `./vf new` no longer writes a skeleton that passes the checks as it is: the claim is `unverified`, and `./vf facts` now refuses `example.com` / `example.org` / `example.net` sources and asset files that do not exist. The skeleton uses the current format: top-level `base` and `visual.tpl` (it had the old `"visual": {"type": "CausalChain"}`). `./vf validate` names the base instead of the old theme.
- In the fully automatic run, the `claude` steps load only project settings (`--setting-sources project`): your own `~/.claude/settings.json` (allow rules, hooks) no longer applies to them. The README says so.
- `./vf hot produce` messages that were Chinese only (stuck reasons, missing `claude`, bad topic file, music fallbacks…) follow `VF_UI_LANG`. `--no-agent` without `--local` now says it needs `--local` straight away instead of first printing a voice fallback.
- `./vf scriptlint` no longer compares a new episode with the bundled `demo-*` examples, and compares `base` instead of the old `theme`.
- README: `VF_UI_LANG` and `VF_PYTHON` are in the local configuration table; Node.js 20 is the stated minimum (18 is end-of-life), and `./setup.sh` and `./vf doctor` check for it. `./vf doctor` points to a README section that exists.
- The cover page names both thumbnail files: `cover_thumb.jpg` (English UI) and `cover_主页小图.jpg` (Chinese UI).
- `./setup.sh`: if the browser download fails it says to retry just that step (rerunning everything reinstalls the Node packages, which hold the browser).
- Neutral defaults: hot-topic dates use the machine's time zone instead of Tokyo, the image fetcher's User-Agent is `millen-vfreel`, and tool docstrings no longer describe a private setup.

## v0.1.3

- The step-by-step commands speak English too: `./vf new`, `validate`, `scriptlint`, `facts`, `tts`, `visuals`, `mux`, `qa`, `publish`, the voice providers and the tools print English when `VF_UI_LANG=en` (or the system language is not Chinese). `./vf new` writes English placeholder lines and `"lang": "en"`, and the small cover image is `cover_thumb.jpg`. Structure names, depth names and file names stay as they are, because they are data.
- `./vf hot produce` prints its last line (done, stuck, would make) in English, and `--dry-run` no longer copies a bundled example.
- millen-plotreel and millen-tunereel installed under a custom `CLAUDE_CONFIG_DIR` are found.
- README: the bundled example lands in `dist/demo-costco-hundred-dollars-run/` (it was given without `-run`); `--from` is shown with the English step names; it says that the skill ships in the clone and needs no separate install.

## v0.1.2

- Python 3.11 works again: one f-string in `vidfactory/assets.py` used syntax that only Python 3.12 accepts, so every command failed on 3.11 although the README says 3.11 or newer. CI now also runs the tests on Python 3.11.
- The message for a missing voice model folder is in English too.

## v0.1.1

- The program speaks English: `./setup.sh`, `./setup-voice.sh`, `./vf doctor`, `--help`, progress lines and the common errors follow `VF_UI_LANG` (`zh` or `en`, in the environment or `~/.config/vidfactory/local.env`); when it is unset, Chinese is used only if the system language is Chinese. `./vf hot produce --from` also takes English step names.
- The default local voice is no longer a name fixed in the code: set `VF_LOCAL_VOICE=<name>` in `~/.config/vidfactory/local.env`. When it is unset the step is skipped quietly.
- Running a bundled example no longer changes files in the repo: `./vf hot produce` copies it to `episodes/<name>-run/` and works there.
- `.gitignore` keeps `local.md` and `taste.md` (and their Chinese names) out of the repo in every language folder of the skill.
- Installed as a Claude Code plugin, the skill sees that it is not inside a clone and tells the user to clone it, instead of running the setup in the plugin cache.
- README: the language note says what is true now (English is authoritative; one fully automatic English video and one Japanese video were made), and English pages are no longer marked "(Chinese)".
- The first frame says what the story is: the first line starts from the moment its second beat has landed (`picture.lead_in`, `visual.pre`), so frame 0 already shows the main figure and its caption; later beats still arrive. A full-screen news photo is unchanged.
- The slam-word shot (`BigWord`) comes in three beats: the word, then the small line on the second beat, then an accent band sweeping under the word on the third, so a long line no longer sits still for seconds.
- millen-plotreel runs in the episode's language even before the script exists (the topic's `lang`), and its narration check uses it too; an English video was checked with Chinese rules before.
- Self-review no longer reports the dark cover as a base mismatch: every cover is white on dark by design.
- millen-tunereel hand-off: the self-check is read from its `machine` block, whose names do not change with the interface language (older tunereel files still work), and hard-fault checks it could not measure are logged; a song that may be used only inside a platform comes back as `music/platform_music.json`, the video is delivered without music, and the hand-off notes say which song to add, from which second, how loud and what to use instead.

## v0.1.0

- Works with the other millen skills when they are installed: millen-plotreel picks an explainer skeleton and lays out the beats before the script is written, then checks the narration; millen-tunereel picks one existing piece of music for the finished video and lays it under (`music.mode = "pick"`), and rework lays the same cue sheet again. `./vf doctor` reports both; without them nothing changes.
- Named millen-vfreel. English is authoritative: the skill pages, field docs and README are in English, with full Chinese (`zh/`) and Japanese (`ja/`) copies; `tools/check_docs.py` checks that the three keep the same sections and table rows. `AGENTS.md`, `UPDATING.md` and `.claude-plugin/` added.
- Released the public version of millen-vfreel, with three ways to make a video: Claude Code, a fully automatic command, and manual step by step.
- Supports macOS and Linux; Windows goes through WSL. Outputs vertical 1080×1920 video and does not publish automatically. On 2026-12-01 it was installed from scratch on fresh Linux and Windows (WSL) cloud machines and rendered the examples; this self-check is run by hand only.
- Voice fallbacks: local voice-over, a configured official voice, and the macOS system voice. Music can come from a local model, your own audio, a fallback bed synthesised by the program, or be added on the platform later.
- Frames are generated with Remotion code, with no AI image or AI video generation.
- `./setup.sh` downloads the browser used for rendering up front; `./vf doctor` checks that it is there.
- If the local music model will not run, it retries once; if it still fails, it falls back to the fallback bed synthesised by the program, the video is still made, and the reason is written into the hand-off notes.
- The finished video shows the first line's picture from frame 0; caption splitting no longer cuts a word in half; explanatory text set on two lines no longer overlaps the headline text or images.
- In fully automatic mode the writing and reviewing model can only read the repository, only write the current episode, and only run a few named `./vf` subcommands; image fetching and screenshots visit public addresses only.
- Added `./vf shot`, `./vf cover`, `./vf asset page` and `./vf asset grab`; `./vf hot produce` adds `--from <step>`, and when it gets stuck the terminal says why and it exits non-zero.
- Script check errors are no longer let through; `--no-agent` stops when it cannot find a script instead of carrying on with a placeholder; a misspelled shot name gets a warning.
- On Linux, with `espeak-ng` installed, you can do a trial run with zero configuration.
- Added `./setup-voice.sh`: one command installs the free local open-source voice (Qwen3-TTS, Apple-silicon Macs), and later renders use its preset voice by default; pick and try preset voices with `tools/voices.py use / try <name>`.
- Scripts can be English or Japanese: put `"lang": "en"` or `"ja"` at the top level of `script.json`, and the voice-over, read-back check, length limits, caption splitting and Japanese fonts follow. The bundled examples are now three, one each in Chinese, English and Japanese, each with different material and base. The English and Japanese rules live in one place (the language pack); one English and one Japanese script have each been written in a real fully automatic run.
- The public version ships only the fonts and dependencies it uses (about half the size); the licence of the third-party stick-figure engine ships with the source.
- Rework only re-renders and re-reviews the lines that changed; when a paid voice is refused, it says whether the cause is the key, activation or quota; an optional local taste profile records what people have said about the videos.
- For the limits and configuration requirements of the first public version, the repository's usage notes are authoritative.
