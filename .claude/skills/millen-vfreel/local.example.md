# Local page (write a `local.md` (or `本机.md`) from this one and put it in the same folder; it does not go into the repo)

This page holds only what is true for **this machine and this account**. The other skill pages are for everyone. When making a video, first read SKILL.md and the sub-pages you need, then read this page; what this page says takes priority.

## Account

- What the account is called, which kind of topic it does only (for example "AI / tech / business trending stories + one underlying mechanism"), and what it stays away from.
- Which voice it uses (keeping one voice across a channel helps viewers recognise it; that is a suggestion, not a rule).

## Local voices

- Which voices are in `voices/` under this machine's local voice-over model folder, whose voice each is, and whether it is licensed.
- Which one is used by default (the one chosen with `.venv/bin/python tools/voices.py use <name>`; if none is chosen, the local voice named by `VF_LOCAL_VOICE` in `local.env`).

## Defaults this machine changes

The defaults are in the "Defaults" section of SKILL.md. If this machine or account differs, note it here and put the setting in `~/.config/vidfactory/local.env`, for example:

- Captions keep each line's own style: `VF_CAPTION_STYLE=keep`
- No fast narration: `VF_NARRATION_PACE=keep`; or keep it fast but at a different speed: `VF_VOICE_SPEED=1.05`
- The platform this account posts to (for example Douyin, YouTube Shorts, TikTok) and what that means for covers, music and the "AI-generated" label.

A field in one video's `script.json` (`caption_style`, `narration_pace`, `voice_speed`) still beats these.

## Local paths

The paths themselves go in `~/.config/vidfactory/local.env`; here, note only where they are and what to watch out for (for example, the model is on an external drive, and when the drive is not plugged in fully automatic rendering waits and does not start).

## Other

- Whether the cloud topic desk is connected, and whether the scheduled jobs are on.
- Anything else on this machine the video-making model should know.
