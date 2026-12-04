# Local page (write a `local.md` (or `本机.md`) from this one and put it in the same folder; it does not go into the repo)

This page holds only what is true for **this machine and this account**. The other skill pages are for everyone. When making a video, first read SKILL.md and the sub-pages you need, then read this page; what this page says takes priority.

## Account

- What the account is called, which kind of topic it does only (for example "AI / tech / business trending stories + one underlying mechanism"), and what it stays away from.
- Which voice it always uses (one fixed voice per account, not a different one each video).

## Local voices

- Which voices are in `voices/` under this machine's local voice-over model folder, whose voice each is, and whether it is licensed.
- Which one is used by default (the one chosen with `.venv/bin/python tools/voices.py use <name>`; if none is chosen, the local voice named by `VF_LOCAL_VOICE` in `local.env`).

## Local paths

The paths themselves go in `~/.config/vidfactory/local.env`; here, note only where they are and what to watch out for (for example, the model is on an external drive, and when the drive is not plugged in fully automatic rendering waits and does not start).

## Other

- Whether the cloud topic desk is connected, and whether the scheduled jobs are on.
- Anything else on this machine the video-making model should know.
