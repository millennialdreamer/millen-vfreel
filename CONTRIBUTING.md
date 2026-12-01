# Contributing

Thank you for helping improve millen-vfreel. Bug reports, feature ideas and fixes are all welcome.

## Reporting a problem

Open a new GitHub issue and pick the `问题报告` (bug report) template. Give your operating system, your Python and Node.js versions, the steps to reproduce, what happened and what you expected. Before you paste logs, remove keys, personal information and local file paths. Describe one problem per issue so it is easier to reproduce and handle.

## Proposing a feature

Open a new issue and pick the `功能建议` (feature request) template. Describe the use case, the result you want and any ways of building it you have considered. If it adds a new shot or a new voice-over provider, describe the need and the interface behaviour first, before you start building it.

## Adding a shot

First read the shot and frame rules in `.claude/skills/millen-vfreel/`, then build the shot on the existing shot interface. The input data decides what a shot draws; it must not depend on files or services on the author's machine. Add tests that cover normal input and edge cases, and update the user notes where needed. The creative rules for a shot live only in the skill pages; do not copy the same rules into the code.

## Adding a voice-over provider

Follow the way the existing voice-over providers are called. When configuration is missing, give a clear message. Read keys from environment variables or the user's local config, and never commit keys. Test requests, audio saving and error handling with fake responses; tests must not call a real paid API. Update the install or configuration notes, and in your hand-off notes state which behaviours were not checked with a real account.

## Local checks

After installing the project dependencies, run:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt   # first time only
.venv/bin/python -m pytest tests -q
```

Remotion TypeScript check:

```sh
cd vidfactory/visual/remotion
npm ci
npx tsc --noEmit
```

Before you submit, make sure the change contains no keys, no personal voices and no material you are not authorised to use. In the pull request, list the checks you ran and their results.

## Changing the skill pages

The skill pages are the only source of the creative rules. Rules are written only in the skill pages, and the code does not keep a second copy. When the code needs to apply a rule, it reads or follows the convention the skill page defines; do not create a parallel set of rules with the same meaning in code comments, config or other notes. User-facing instructions may explain how to use something, but must not copy the creative rules.
