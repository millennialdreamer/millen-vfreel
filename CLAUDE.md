# millen-vfreel

Read `AGENTS.md` first: how to install, which files matter, and the rules for changes.

- Making or fixing a video: read `.claude/skills/millen-vfreel/SKILL.md` and follow its seven steps. Rules live only on the skill pages; change them there, not in the program.
- First run: `./setup.sh`, then `./vf doctor`.
- Tests: `.venv/bin/python -m pytest tests -q`.
- Voice keys stay in each person's own files under `~/.config/vidfactory/`: never in the repo, never in the chat, never printed.
- Videos are never published by the program. A person uploads them and ticks the platform's "AI-generated" label.
- Narrate only with your own voice, a voice you have permission to use, or a voice an official service provides.
