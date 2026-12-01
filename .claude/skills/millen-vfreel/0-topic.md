# 0 Topic: the only step a person must take part in

## Start from a local topic (the default)

The person gives a topic, a sentence, the URL of a news story, or a finished article. The model making the video in the conversation does the following (this step needs to open web pages; in the fully automatic flow the script-writing model cannot go online, so facts and URLs must be written into `选题.json` in this step):

1. Research: find the first-hand source for the story (official announcement, original data, original report). Record the URL for every fact you will use, and open and check the original. Use only public pages that open without logging in. If the person gave a finished article, check every fact in it the same way; anything without a source is not written as fact.
2. Break out 1–3 **angles** (viewer question, hook, chain of reasoning, strongest counter-argument, checked statements with URLs), using the three questions in 1-script.md (with the cloud topic desk also connected, the repo also has `docs/解构法.md` with details; the public version does not have this file, so do not look for it). If the person already gave an angle, use it and do not break out others.
3. If the angle and depth are not set yet, ask the person which angle and how deep (items 2 and 3 under "What the person does" below); do not ask again for what they already gave. Use `docs/选题示例.json` as the base and write `episodes/<slug>/选题.json` following `docs/topic-format.md`.
4. After that, either follow the skill step by step, or run `./vf hot produce --local episodes/<slug>/选题.json` to do it all automatically (needs the claude command line on this machine).

If you already have a `选题.json` in the same format (written yourself, or exported by another topic tool), start at step 4.

Do not make videos on sensitive current-politics topics.

## Only with the cloud topic desk connected (skip this section if it is not)

The cloud topic desk is a separate add-on, not in the default install. Without it, `./vf hot` has only `produce`; the commands, folders and scheduled jobs in this section do not exist. Do not look for them and do not wait for them. With it connected:

- Collect: `./vf hot run` (160 public sources, no login, no verification bypass, a source is stopped when it blocks), daily report in `hot/日报/`.
- Break down: `./vf hot insight` gives each candidate topic a few **angles** (viewer question, hook, chain of reasoning, strongest counter-argument, checked statements with URLs); see `docs/解构法.md`.
- The cloud desk shows candidates and angles; `./vf hot auto` syncs the local results up. The desk address can be set with the environment variable `VF_INSIGHT_URL`.
- Topics are first filtered by lane, then ranked by heat; the current default lane word list is `DEFAULT_KEYWORDS["lanes"]` in `vidfactory/hot/defaults.py`. Topics that match no lane are marked 「未匹配赛道」 (no matching lane). Politics involving China is off limits; the viral-prediction flow skips such candidates.
- Two scheduled-job templates (`hot/launchd/`: `hot-auto` automatic topic selection, `hot-produce` automatic rendering), not loaded by default; ask the person before turning them on.
- The person marks a topic 「要做」 ("to do") on the desk, and `./vf hot produce` (without `--local`) pulls the marked topics down and makes them.

## What the person does

1. Set the topic: give a topic, URL or article (with the desk connected, mark the topic 「要做」 ("to do") on the desk).
2. Pick one angle (`angle_choice`, counting from 1); if none is picked, the first usable angle is used.
3. Set the depth (optional): write it into the `深度` field of `选题.json`, three levels —
   - `快讯` (brief): say clearly what happened + one mechanism, 30–45 seconds;
   - `分析` (analysis, the default): mechanism + counter-argument + one tool for judging, 45–75 seconds;
   - `深挖` (deep dive): go further up to questions at the social and philosophical level, 60–90 seconds.
   When making a video by hand, if the person has not said the angle or depth, ask once in the conversation (for content, ask only about these two; do not ask about what is already set). The desk does not have a depth button yet.

## What goes to the next step: `episodes/<slug>/选题.json`

One topic record (`id`, `title`, `insight`, `angle_choice`…; fields in `docs/topic-format.md`): when making a video locally, it is the one you wrote; with the desk connected, it is the full cloud record for this topic. The fully automatic flow writes it into the episode folder at the script step. The script first uses the checked facts with URLs inside it; when making a video by hand, first-hand sources found later can also be used: record the URL, date and original sentence first, then attach a claim (see "Fact chain" in 1-script.md).

## Interfaces left for later

- Once the "social and philosophical analysis of events" skill exists, write its output into the `深度分析` field of `选题.json` (suggested: `{"社会层": "...", "哲学层": "...", "出处": [...]}`); the "takeaway" part in 1-script.md uses it first. For now, if the field does not exist, skip it.
- Automatic topic-selection skill: as long as it outputs `选题.json` in the same format, the later five steps need no change.
