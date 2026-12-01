# How to update

The rules of this skill grew out of videos that were made and reviewed. Some numbers were tried on only a few videos and are marked as starting values. They will go out of date. There are three kinds of updates.

## Routine updates (after each video)
- What the person said about the video: record their exact words in the taste profile (`taste.md`, or `口味档案.md`, next to `SKILL.md`; it never goes into the repo). Change only the part they named.
- **Do not change a skill page because of one person's opinion.** Put it in their taste profile. Change a skill page only when many people will meet the same problem, or the same point comes up on two or three different videos.
- If a voice misreads a word, write the reading in that line's `tts_text`. If the same kind of word keeps being misread, add it to the reading hints in the language pack (`vidfactory/lang.py`).

## Regular updates (once a quarter is suggested)

| What to update | Why it goes out of date | How to update it |
|---|---|---|
| Voice catalog and prices (`声音/清单.json`, `voice/paid-voices.md`) | Providers rename voices, change prices and change their consoles | Open each provider's official price and voice pages; correct names, IDs and prices; note the date checked |
| Script structures (`docs/structures.md`) | Viewers get used to a structure | Watch the explainer accounts that are growing; add a structure only with a real example and its link |
| Mechanisms (`mechanisms/*.json`) | Some get worn out (see the list on `1-script.md`) | Mark worn-out ones; add new ones with a source |
| Starting values in the language pack (`vidfactory/lang.py`) | Measured on a few videos only | After ten or more videos in a language, compare measured speech rates and lengths and adjust |
| Bases and shots (`vidfactory/visual/remotion/src/shots/`) | Looks date | Change one base at a time; render the three examples before and after and compare |
| Remotion and other dependencies | Versions move | Update Remotion and its packages together; run all checks below |

## Checks after any update

```bash
.venv/bin/python -m pytest tests -q
python3 tools/check_docs.py
(cd vidfactory/visual/remotion && npx tsc --noEmit)
./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent
```

The Linux and Windows (WSL) install-and-render check runs only by hand: on GitHub, open Actions, pick the smoke workflow and press Run workflow.
