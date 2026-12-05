# Brief template (write into episodes/<slug>/brief.md before starting each episode; record material filtering and the base choice here too)

> The format draws on the brief-template of xilo-opus-video (MIT). Write this first, then script.json.

```xml
<role>You are the director, motion designer and engineer of this video. Award-shortlist / high-end commercial standard; a clean but template-looking result counts as a failure.</role>

<pitch>(Required. Write these three lines before anything else; also write them into stop_reason / structure / hero in script.json)
stop_reason: Why would viewers stop — one sentence. It can only be one of three: a counter-intuitive conclusion / an emotion tied to the viewer's own life / a question they want the answer to.
  ✗ "讲讲彩票的中奖概率" (talk about lottery odds — this is a topic, not a reason)
  ✓ "每周买三张，中一次头奖要 11 万年——比人类有文字还久 20 倍" (three tickets a week, one jackpot takes 110,000 years — 20 times longer than humans have had writing)
structure: Pick one from docs/structures.md (悬念揭晓 Mystery reveal / 反常识翻转 Counter-intuitive flip / 倒计时 Countdown / 一个物件贯穿 One object throughout / 时间轴推到屏外 Timeline pushed off screen / 对照实验 Controlled experiment / 第一人称独白 First-person monologue / 尺度缩放 Scale zoom / 一个人的一天 A day in one life); it must not be the same as either of the last 2 episodes.
hero: The main subject of the picture, one concrete object or character (a lottery ticket, a coin, a cup of coffee); it must not be the same as either of the last 2 episodes. "Stick figure + line chart" does not count as a hero.
Hook line: ... (a question / counter-intuitive / suspense; not a flat statement like "他每…" (he every…) or "小A小B…" (A and B…))
Ending line: ... (a flip / callback to the opening object or sentence pattern / leave a question; no "要知道、记住、应该、可以…但…、…就…" (you should know, remember, should, can… but…, … then…))
</pitch>

<inputs>
Topic: ...
The one sentence to remember after watching: ... (one sentence, at most 20 characters)
Length/format: about 35 seconds, 1080×1920, 30fps
Base: pick one of A–E and write it into the top-level base of script.json (how to choose: .claude/skills/millen-vfreel/3-base.md; choose after the script and material are settled; one video uses only one base)
Sound: Chinese voice-over + music (use a generated track if this machine has a music model; otherwise a track you supply or the program's fallback bed; the downbeat lands on the first big moment)
</inputs>

<hook>
Frame 0: a complete picture carrying a conflict of its own (the number is already lit / something is about to go wrong). No fade-up from black.
First line: by default the news itself (see Defaults in SKILL.md); the hook grows from the news, not from a separate abstract question.
The hook sits in the first or second line; pick one of five kinds: an abnormal number / a hard fact in plain words / a pain everyone has had / a celebrity or big company / second person (see the "Hook" section of .claude/skills/millen-vfreel/1-script.md).
Numbers and statements in the hook must have a claim; do not exaggerate to grab attention.
</hook>

<protagonist>The one hero object of the whole video: ... (= hero in pitch; appears at the start, changes in the middle, returns at the end)</protagonist>

<caption_layers>
Headline text carries only the layer of meaning the caption does not: if the caption says "平均要买 11.4 万年" (on average you'd buy for 114,000 years), the headline does not say "11.4万年" (114,000 years); it says something like "×23 部人类文明史" (×23 histories of human civilisation) — a conversion, consequence or comparison.
By default captions are white text with a black outline, shown as a whole line (cap: "plain", no English sub-caption): the automatic render writes every line this way, so do not rely on cap: "quiet" to make captions step aside, unless this video sets "caption_style": "keep" (see Defaults in SKILL.md). If the headline text repeats the line, change the headline; do not let voice-over, caption and headline say the same thing three times.
</caption_layers>

<structure>
Shot N [start–end s] | Picture (composition, elements, text) | Motion (enter → main action → exit) | Camera (push/pull/follow/fixed + purpose) | Sound (sound effect/beat) | Transition
...
</structure>

<data>Write the source and the calculation for every number (years/names/numbers/quotes all need sources; delete anything you cannot find).</data>

<avoid>
Dark background with neon glow; all text piled in the centre; blue-purple gradients; every element fading in and out together; small eyebrow label above the title; the "big number + small label" template;
more than 20 characters on one screen; unexplained jargon; text moving while the picture stays still for more than 2 seconds.
</avoid>

<check>
First run ./vf scriptlint <slug>: 0 errors (the command returns non-zero on errors); handle each warning or write down why not. Then run ./vf validate <slug> and ./vf facts <slug>.
To check only whether frame 0 of each line is empty: ./vf firstframe <slug> (after the voice-over is done and the shots are laid out).
For the full self-review of the video, see .claude/skills/millen-vfreel/6-review.md.
</check>
```
