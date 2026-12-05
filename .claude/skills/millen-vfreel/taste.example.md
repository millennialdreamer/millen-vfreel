# Taste profile (write a `taste.md` (or `口味档案.md`) from this one and put it in the same folder; it does not go into the repo)

This page records what **this person** has said about videos. The skill pages are starting rules for everyone; this page is their taste. When it differs from a skill page, follow this page.

How to record:
- Which video they commented on and what they said: **record the exact words**, with the date, which video and which layer (script / material / base / shots / cover / sound / music). Do not rewrite or summarise in your own words.
- Something said about only one video changes only that video; record it under "Exact words".
- Only when the same point is said again on two or three different videos, write it into "Rules", noting which instances of exact words it came from. Write a rule as one sentence that can be followed, and say clearly "how far it must not go" (for example "make the music louder" → "make the music louder, but never over the narration").
- If something they say later conflicts with an earlier rule, the new one wins; strike out the old rule and note the date it changed.
- Do not change the skill pages; change them only when many people would run into the same thing.

## Rules (said two or three times)

- (Example) Do not open the hook with a question; give the result directly. — from two instances of exact words, 11-21 《××》 and 11-24 《××》

## Defaults I change

The skill starts from the defaults in the "Defaults" section of SKILL.md. Write here the ones this person wants different, one line each, and say which setting carries it, so the program does the same thing as the pages:

- (Example) Captions: keep each line's own `cap` and the English sub-caption. → `VF_CAPTION_STYLE=keep` in `~/.config/vidfactory/local.env`
- (Example) Narration: calm, not fast; keep the pauses written in the script. → `VF_NARRATION_PACE=keep`, and `VF_VOICE_SPEED=1.0`
- (Example) Open with the viewer's question, then the news in line 2. (Pages only; no setting needed.)
- (Example) Structure: question → three steps of evidence → answer, instead of news → analysis → takeaway → back to the news. (Pages only.)

## Exact words (by date, newest first)

- 2026-11-24｜《××》｜script｜「……」
- 2026-11-21｜《××》｜shots｜「……」
