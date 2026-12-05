# 1 Script: get the words right first, then think about the picture

The script is the first step. This step writes only words and facts; it does not pick a base or images. Material and base are decided in steps 2 and 3, from the finished script.

If you have `assets/素材/素材清单.json`, you can skim its 「说明」 (description) entries first to see roughly what originals there are (scene photos, portraits, release images), so you know while writing. This list may not exist, or may contain no images (that is the case when the topic came without a material pack): if so, do not wait and do not search; write as usual. **Do not change facts or add lines to use a certain image**; choosing images is the next step.

Write `episodes/<slug>/script.json` and `brief.md`. Field notes are in `docs/script-schema.md`. For a new episode, first run `./vf new <slug> --title "标题"` to create the skeleton, keep the slug, and rewrite the whole thing (the sample URLs and sample lines in the skeleton are placeholders; leave none of them).

## First pass the three questions (rewrite if it fails)

1. **Clear in 3 seconds**: someone with no background knows, after the first line, what this is about and what it has to do with them. Do not open with an unexplained term.
2. **A stake**: the first line gives a question or an unexpected result the viewer cares about and can guess at (money, face, things they run into every day).
3. **An open loop**: every 1–2 lines, leave a question not yet answered; the final answer must be more surprising than what the viewer guessed.

## Set three things first: reason to stop, structure, hero

Before writing, set these three, both at the top level of `script.json` and at the start of `brief.md` (template in `docs/brief-template.md`); `./vf scriptlint` warns if any is missing:
- `stop_reason`: why the viewer would stop, in one sentence. It must be one of three kinds: a counter-intuitive conclusion, an emotion tied to the viewer's own life, or a question they want the answer to.
- `structure`: pick one structure from `docs/structures.md` and write its original name (the section headings on that page). The program warns if it is the same as the last 2 episodes; to use it again in a row, give the reason in `brief.md`.
- `hero`: the visual hero that runs through the whole video, one concrete thing or person (a lottery ticket, a coin). It appears at the start, changes shape in the middle and comes back at the end; "stick figure plus line chart" does not count. It must also differ from the last 2 episodes.

## Hook: lines 1 and 2 use one of these five kinds

By default the first line is the news itself (a default, not a rule: see "Defaults" in SKILL.md); the hook grows inside the news, not as a separate abstract question:
1. **An unexpected number**: 「号称 100 万，实测只到 25.6 万」 ("Claimed 1 million, measured only 256,000").
2. **Hard stuff in plain words**: swap the term for something everyone understands, 「给大模型装了个刹车」 ("put brakes on a large model").
3. **A pain point everyone has had**: money, face, overtime, being cheated, a near miss.
4. **A famous person / big company**: who did what; the name itself is the stake.
5. **Second person**: 「你手机里那个 App，今天……」 ("That app on your phone, today…").

**Numbers and claims in the hook must have a claim attached**; do not exaggerate to grab attention (unsourced words like 「暴跌」 "plunges" or 「全网炸了」 "the whole internet exploded" are not allowed). Once the comment section exposes a clickbait title, it damages the credibility of the whole account.

Overused mechanisms (entropy, prisoner's dilemma, survivorship bias, Murphy's law, compound interest) are not the core mechanism of an episode unless you have an angle no one else has used.

## Title (top-level `title`, also the release title)

- Say clearly **who and what happened**, and leave a question or something unexpected: 「英伟达董事会按规矩让黄仁勋走人，为什么又反悔？」 ("Nvidia's board followed the rules and let Jensen Huang go — why did it then reverse?").
- Within 30 characters wide; put the main name (company, person, product) first, and include words people would search for. Search results show only the title, so it must be understandable without the cover.
- Write only sourced facts; no exaggerated words.
- The big cover text is written later, in the shots step, and pairs with the title (the cover gives the result or number, the title gives who and what); the rules are in `4b-cover.md`. This step only needs to finish the title.

## Structure: four parts (the default order)

This is the default structure (see "Defaults" in SKILL.md). If the person asked for another order this time, or `local.md` / `taste.md` sets one, follow that; the three questions above still apply.

1. **The news** (1–3 lines): who, when, did what, and why it is worth watching now. The first line is the news itself; it can be gripping, but do not open with an abstract question.
2. **Analysis**: from the news, lead into the viewer question of the chosen angle; explain it step by step following the chain of reasoning and evidence in `选题.json`, and bring in the strongest counter-argument.
3. **The takeaway**: lift the story to a way of judging that the viewer can also use in their own life; do not preach, do not draw the conclusion for the viewer. The whole video has at most two "so that's why" moments (counter-intuitive turns), placed in the later part of the analysis and in the takeaway. When `深度` is `深挖` (deep dive) or there is a `深度分析` field, this part goes one step further toward the social and philosophical level (only as a flavour at the end, not taking over).
4. **Back to the news** (1–2 lines): land back on the story itself — what to watch next, that concrete person / document / number, so the end answers the start. The last line can be an **open question for the viewer** (no standard answer, the viewer can answer from their own experience) to draw comments; it must not be an empty question like "what do you think"; nor a divisive question (region, gender, political sides, "does XX deserve to die") — the comments turn into fights, and the platform may judge it low quality and limit reach. A good question lets viewers answer with their own choice, such as 「你会为这个功能多付 20 块吗」 ("Would you pay 20 yuan more for this feature?").

The 「视频结构」 (video structure) given by the breakdown in `选题.json` is only material; do not copy its sections.

## A mechanism needs something you can see

In the analysis, each time you explain an abstract mechanism, give it, in the same line or the next, **a visible counterpart from everyday life** (compression → shrinking a book to its table of contents; leverage → borrowing money to buy a house). This counterpart is the most useful line for laying out shots, and the line viewers can repeat to others.

## Tone and length

- The tone of a news commentary creator: short sentences, flowing on, like telling someone about it; do not write page-turning words like 「先看」「再看」「我们来看」 ("first look", "next look", "let's look").
- Total length follows `深度`: brief 30–45 seconds, analysis 45–75 seconds, deep dive 60–90 seconds; do not add lines to fill time. With the default fast narration, overall speech rate ≥ 4.8 characters/second (`narration_pace: "keep"` turns this floor off).

## English and Japanese scripts

If `"lang": "en"` or `"ja"` is at the top level of `选题.json` or `script.json`, write the narration (`text`), headline text (`visual.say`) and title in that language; fields filled from fixed options, such as `structure`, `ask` and `kind`, still use the original Chinese names. Put the same `lang` at the top level of `script.json`; voice-over, read-back, captions and fonts all follow it.

The rules for each language live in one place only: the language pack `vidfactory/lang.py`. Below is what you need to know to write; all numbers are **starting values** (each measured on only one or two demo videos):

| | Chinese | English | Japanese |
|---|---|---|---|
| How long one line can be | The original limit | By character count, limit × 3.2 | Limit × 1.45 |
| How fast it is read (for estimating length) | About 5.2 characters/second | About 11 letters and digits/second | About 4.8 characters/second (kanji and kana each count as one) |
| Minimum overall speech rate | 4.8 characters/second | 9.5 letters and digits/second | 4.2 characters/second |
| Headline text `say` | ≤ 12 characters | ≤ 4 words | ≤ 12 characters |
| Default voice | The render program's default | Preset voice `ryan` | Preset voice `ono_anna` |

- **Estimate the length before writing**: total seconds ≈ character count ÷ the reading speed above, plus 0.3 seconds of pause per line; it must fall in the depth range (brief 30–45, analysis 45–75, deep dive 60–90 seconds). Japanese reads slower than Chinese, so write a few fewer lines for the same depth. `./vf scriptlint` estimates this way and warns if it is off by more than 10%.
- **The three questions, five hook kinds, four-part structure and fact chain all still apply**, just in another language. English hooks rely on *but / actually / why / concrete numbers*; Japanese on 「なのに」 ("and yet"), 「実は」 ("actually"), 「なぜ」 ("why") and concrete numbers. `./vf scriptlint` checks hooks and preachy endings against the word lists in the language pack; for items with no word list, it says plainly 「没查」 ("not checked").
- **Tone**: English is like a news commentary creator telling the story — short sentences, active voice, few stacked clauses and abbreviations, and numbers written as they are read (*$4.5 billion*). Japanese uses either 「だ・である」 (plain style) or 「です・ます」 (polite style) throughout the whole video, never mixed, and rarely softens sentence endings with things like 「〜と言えるでしょう」 ("it could be said that…").
- **Ending**: the open question likewise must not be empty or divisive.
- **Japanese readings**: the read-back check uses the original sentence as a hint, so a misread kanji (on-reading vs kun-reading) cannot be heard. For proper nouns and words whose reading you are unsure of, write `tts_text` for that line with the word in kana (the on-screen text still uses kanji).
- **Sources**: English and Japanese videos likewise prefer first-hand sources from the people involved and overseas originals; Japanese videos may use original Japanese official and Japanese media sources.

## Fact chain (no inventing)

- Every fact has `claims`; every claim has `sources` (real URL, title, publish date). The three layers connect like this: a line's `claims` holds claim IDs, a claim's `sources` holds source IDs, and the source itself is registered in top-level `sources` (with the URL in its `url`). Facts come first from the statements with URLs, first-hand material and gathered material in `选题.json`; when making a video by hand, first-hand sources found later can also be used: record the URL, date and original sentence first, then attach. Delete lines with no source.
- Mark inference, analogy and hypothesis each with `kind`, and say in the line itself that it is inference.

## Sources: prefer first-hand overseas sources; screenshot what you can yourself

The sources you attach decide which originals the picture has (screenshots are taken only of URLs in top-level `sources`), so attach sources in this order:
1. **Published by the people involved**: official announcements / blogs, tweets from the people involved or official accounts, papers, financial reports, GitHub repos and issues.
2. **Original overseas media** (Reuters, Bloomberg, The Verge, CNBC and the like) and **overseas discussion** (high-scoring Hacker News posts).
3. **Chinese domestic media**: only when the story happened in China and there is no overseas original; domestic reposts and translated articles are not sources — follow them to the overseas original they cite and attach that.

What you may already have: `assets/shots/帖子.json`. With the cloud topic desk also connected, the program searches once for tweets and Hacker News posts and screenshots them before the script is written (how it searches: see 2-material.md); without the desk this file does not exist unless you screenshotted with the command below. If it is missing, do not wait. If it exists, `原文` is the post text and `指向` is the overseas original URL the post links to (only Hacker News main posts have it) — when a domestic article gives no original link, take it from here.

To screenshot more yourself: for tweets, forum posts and official pages whose URL you already know, run from the repo root

```bash
./vf shot <slug> --url <URL1> <URL2>
```

Take URLs from `选题.json`, links cited in source pages, and the existing post list. When making a video by hand in a Claude Code conversation, and you have web search, you can search for URLs first and then screenshot them (the program cannot log in to search Twitter; in the fully automatic flow the script-writing model cannot search the web and screenshots only known URLs). Screenshots need playwright; if it is not installed or the page will not open, skip it and keep writing.

Tweets and Hacker News posts are captured as a clean card and merged into `帖子.json`; other pages are merged into `shots.json`. If a capture fails (deleted post, login required, blocked), it is recorded as 「跳过」 (skipped); do not work around it, use something else.

If you screenshotted ordinary pages this way while writing, `shots.json` already exists, and the fully automatic flow will see it before laying out shots and not screenshot all sources again. If sources changed later, or some were not captured, run `./vf shot <slug>` again yourself before laying out shots (without `--url`, it screenshots the URLs in top-level `sources`).

Rules for quoting posts:
- If you quote it, attach a claim: add the post's URL to top-level `sources`, write 「X @账号」 ("X @handle") or 「Hacker News」 in `org`, and the post date in `published`. **The screenshot is first-hand evidence**, so quote only words that are really in `原文`; the Chinese is our translation, and the line says 「他发帖说」 ("he posted that") or 「有人在论坛上指出」 ("someone on a forum pointed out").
- Posts by the people involved and official accounts can be sources of fact; **a post by an ordinary user only proves "someone said this"**, not that what they said is true.
- Do not name ordinary users: when quoting an ordinary person's comment, say only 「有网友」 ("a netizen"); do not read out the account name or make them a target.

## What to write for each line

- `text`: narration = caption.
- `visual_prompt`: one sentence on what this line's picture focuses on.
- `visual`: in this step write only `{"type": "Say", "say": 这句的提炼大字, "ask": 这句在回答什么}` (`say`: this line's headline text; `ask`: what this line answers).
  - `say` ≤ 12 characters, can be split into two lines with one comma; write the layer of meaning the caption does not have, or this line's number; do not restate the whole line.
  - `ask` is one of: `新闻` (news) `原话` (quote) `证据` (evidence) `数字` (number) `对比` (comparison) `经过` (sequence of events) `涨跌` (rise and fall) `比例` (proportion) `谁压过谁` (who beats whom) `原理` (how it works) `判断` (judgement) `问题` (question). The next step picks the shot from it.
- The first line (the news) also starts as Say (`ask: "新闻"`); swapping it for the full-screen original news image (or, with no usable original image, a big number, an accent word or a screenshot of the original headline) is the job of 2-material.md.
- Do not write top-level `base`.

## Run these yourself before handing in, clear all errors; then check facts line by line

```bash
./vf validate <slug>
./vf scriptlint <slug>
./vf facts <slug>
```

- `./vf scriptlint` returns non-zero on errors, which must be cleared; warnings do not block, but read every one. Trending-story captions are fixed at `cap: "plain"`: when it warns that the big text repeats the narration, change this line's big text (`visual.say`); do not follow its suggestion to change the caption to `quiet`. It cannot check the three questions or the four-part structure; still review those yourself against the rules above.
- **Passing machine checks ≠ facts checked.** `./vf facts` checks only structure: whether facts have sources attached, whether sources and material are registered. It does not open originals; a source with no URL or a miscopied number gets through. So after the three commands are clear, check every fact against the original once more: from the line's `claims` find the claim, from the claim's `sources` find the source, and check date, original sentence and number against the original. If you can go online, open the page; in the fully automatic flow you cannot, so check against the `原句` in the first-hand material of `选题.json` and the `原文` in the screenshot list. Delete anything not verified, or change it to stated inference.
