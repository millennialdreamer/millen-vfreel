# Guide for agents

This file tells an AI agent how to install millen-vfreel and how to change it without breaking it.

## What this repo is

One agent skill plus the program it drives. The skill is `.claude/skills/millen-vfreel/SKILL.md` and the step pages next to it; it is what the agent reads when it makes a video. The program behind it is `./vf` (Python in `vidfactory/`, video rendering with Remotion in `vidfactory/visual/remotion/`). `zh/` and `ja/` inside the skill folder hold the same pages in Chinese and Japanese.

## Installing it for a user

1. Clone the repo. The skill only works inside the clone, because its steps run `./vf` from the repo root. Open the agent in the repo folder; Claude Code loads the skill from `.claude/skills/` on its own.
2. Run `./setup.sh`. It needs Python 3.11 or newer, Node.js 18.12 or newer, and `ffmpeg` and `ffprobe` on `PATH`. On Windows, use WSL2 and follow the Ubuntu line in the README.
3. Run `./vf doctor`. It lists what is missing and which voice a video would use.
4. Run `./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent`. It needs no model and no keys. If it ends with a folder under `dist/`, the install works.
5. Do not put voice keys anywhere for the user and do not print them. Each person puts their own keys in `~/.config/vidfactory/`; the program only reads them.

## Key files

- `.claude/skills/millen-vfreel/SKILL.md`: the rules. English is authoritative; `zh/SKILL.zh.md` and `ja/SKILL.ja.md` must say the same thing.
- `vidfactory/hot/produce.py`: the fully automatic run. Its prompts point the model at the skill pages; the rules are not copied into the code.
- `vidfactory/lang.py`: the language pack. Everything that differs between Chinese, English and Japanese videos lives here.
- `docs/script-schema.md`: every field of `script.json`.
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: let Claude Code list the skill as a plugin.
- `CHANGELOG.md`: release notes, newest first.

## Rules for changes

- Change the English page first, then `zh/` and `ja/`. The three must keep the same sections and the same number of table rows; `python tools/check_docs.py` compares them.
- Change a rule only on the skill page. Do not copy rules into the program.
- Keep the version the same in the first versioned `CHANGELOG.md` heading and `.claude-plugin/plugin.json`.
- Do not add anything that publishes a video, logs in to a site, or gets past a CAPTCHA. Upload is done by a person.
- Do not write that a video was judged good. The checks find faults; a person watches and listens.
- A fact in a script needs a source. Do not loosen `./vf facts`.

## Checks before publishing

```bash
.venv/bin/python -m pytest tests -q
python3 tools/check_docs.py
(cd vidfactory/visual/remotion && npx tsc --noEmit)
./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent
claude plugin validate .
git status --porcelain        # the checks must leave nothing behind
```
