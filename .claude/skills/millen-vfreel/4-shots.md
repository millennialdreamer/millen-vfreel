# 4 Shots: pick one shot per line, fill in the fields, write no code

What each line shows is decided only by that line's `visual` in `script.json`. The base is decided by the top-level `base`, and every shot changes its look automatically across the five bases.
The source code is the reference for fields: `vidfactory/visual/remotion/src/shots/shots.tsx`, `routes.tsx` (figures, map, icon, mechanism chain), `routes2.tsx` (satellite, crowd scene, accent word, part change, money split, share, ranking, chat). This page covers only each line's `visual` and the top-level `music` (`gen` and `bpm`). The other pages in the same shots pass each cover their own part: the material step registers images (top-level `assets` and each line's `assets`; see 2-material.md), the base step writes `base` (3-base.md), and the cover step writes `cover` and changes `title` only when it really does not fit (4b-cover.md). Do not change a single character of `text`, `tts_text`, `claims` and the like.

## Make the picture grab the eye: full, with images, always moving

Measured before these five existed: in a 5-second line only the first second moved, and only 10–30% of the screen had anything on it. It looked like flipping slides. Every shot now has all five built in. **You only need to fill in the three things below correctly**:

| Built in | What it is | What you fill in |
|---|---|---|
| Ground | Behind every line lies a darkened photo or a layer drawn by code. No empty background | `bed`: what to lay under this line (see below) |
| Camera moving | Slow push-in over the whole line while the ground slowly pulls back the other way; the camera bumps when something slams in | Nothing |
| Three beats per line | Beat one: the subject (image, chart, figures) is there from the start. Beat two: the conclusion headline text (`say`) slams in. Beat three: the stamp. Every shot with `say` works this way. Sequence shots (steps, timeline, mechanism chain, chat) spread automatically over the whole line | Leave the time fields out and they are split by line length; to land on a certain word, write `sayAt` / `noteAt` |
| Slam text and highlighter | The headline text slams in row by row, and the words in `sayHl` get a highlighter sweep (when the headline lands early, the highlighter waits until beat three, with a camera bump; the second half of a long line relies on it) | Every shot with `say` also gets `sayHl` (only shots whose field list includes `sayHl` accept it); numbers and the twist word first. For `Quote`, the quote uses `hl` the same way |
| Band | The whole conclusion sits on an accent-colour band. Only for the heaviest few lines in the video | `band: true / false`; leave it out and the program picks by content (see below) |

How to fill `bed` (inside this line's `visual`):
- A photo path (`news.jpg`, `素材/图03.jpg`, a tweet image `shots/T1_图1.jpg`): an image related to the person or event in this line. It is laid as a darkened, blurred layer. **Images with large text and screenshots are never used as ground** (the text shows through and fights the picture).
- `"people"`: a field of small figures. Use it for head counts, groups, users, staff.
- `"grid"`: a slowly moving grid. Use it for data, charts, mechanisms.
- `"bars"`: a row of rising bars. Use it for big numbers about money, market value, rises and falls.
- `"none"`: no ground. Use it only when the shot already fills the screen.
- Left out: the program picks by the line's content (rules in `vidfactory/picture.py`). Charts, mechanism chains, rankings and a `Closeup` carrying its own large original get the grid. A big number about "how many tens of thousands of people" gets figures; a money number without an image gets bars. Other text-led lines get **the nearest photo shown before this line** (continuing the picture above), never an image this line shows itself, and never the previous line's ground. Screenshots and images the program measures as carrying large text (posters, infographics, title cards) are not used. When the whole video has only one photo to lay, two neighbouring lines use two crops of it (add `#2` after the path: mirrored, pushed in). The program does not know who is in an image: **when this line is about another person or another event, write it yourself.**

The `bed` and `band` values the program picks are **written back into the script** after the first pass (`picture.freeze`). During rework after review, lines that were not named keep their ground and band when their neighbours change. So during rework some `bed` / `band` values you see were written by the program. When you change a line, rethink both values for that line; if unsure, delete them and let the program pick again.

Rhythm (the most important rule): **not every line can hit equally hard**. Three lines in a row of "full-screen image + band" tire the viewer. Plan the whole video like this:
- 2–4 lines on a band (`band: true`): the hook pay-off, the twist, the final judgement. All others `band: false`. If you leave it out, the program aims for 2–4 lines, none next to each other. It picks only in the analysis and takeaway parts, only lines with headline text, and prefers lines that judge or turn ("所以、其实、才是、就等于、不是…是" (so, actually, is really, equals, not … but …)), lines that say the same thing as `main_claim` / `takeaway`, the last line of a part, and the line that moves from the news into analysis. When there are not enough suitable lines, the program may pick fewer than 2; if you hand-write more than 4 `band: true`, the program does not remove any. The program reads only the words: **if you know which line is the heaviest judgement in the video, write `band: true` yourself** (the program counts hand-written ones toward its target).
- 1–2 lines with only one big word or one big number (`BigWord`, or `Slam` without an image): a rest for the eye, which also makes the next full screen hit harder.
- Neighbouring lines should not share a ground; neighbouring lines should not use the same shot (except `Line` and `Bars` continuing the same chart with `show` / `from`).
- **Two-item shots on long lines**: when `Compare` or `Mosaic` gets a line of 3.3 seconds or more, the program holds the second item for beat three (compare: top row → the sign on beat two → bottom row slams on beat three; mosaic: images stick on one by one → the conclusion slams on beat three). No time fields needed; if you write `at`, it follows what you wrote. `Slam` without an image has no third thing, so do not use it for lines of 4 seconds or more. Switch to a shot that splits into beats (steps, timeline, mechanism chain, chat), or one with `say` + `sayHl` + `note`.

## How to write it

```json
{"type": "Slam", "tpl": "Slam", "ask": "数字", "heat": "hot", "value": "25.6万", "sub": "压缩线最高到这", "at": 0.3}
```
(`25.6万` is 256,000; `压缩线最高到这` means "the compression line tops out here".)
- For a normal shot, write the shot name in both `type` and `tpl` (validation needs `type`, rendering reads `tpl`). Two are different:
  - The opening news photo: `type` is `NewsPhoto`, plus `component: "newsphoto.NewsPhoto"`, and **no `tpl`**. Rendering reads `component`. Copying a normal shot as `tpl: "NewsPhoto"` passes validation but does not select the photo opening; you get only a line of text.
  - Headline text only: `type` is `Say`, also with no `tpl` (keep `type`; without it validation fails).

```json
{"type": "NewsPhoto", "component": "newsphoto.NewsPhoto", "src": "news.jpg", "headline": "一句话说清这条新闻", "kicker": "日期·机构", "credit": "实际来源"}
{"type": "Say", "say": "提炼大字", "sayHl": "大字"}
```
(`一句话说清这条新闻` "this news in one sentence"; `日期·机构` "date · organisation"; `实际来源` "the actual source"; `提炼大字` "the headline text"; `大字` "the words to highlight".)
- `heat`: write `cold` for the news part and the final back-to-the-news line, `hot` for analysis and the takeaway. The picture does not change colour by it, but the program uses it to add sound effects at part changes, and to decide which lines get a band when `band` is left out (`cold` lines never do).
- Time fields (`at`, `sayAt`, `noteAt`, `markAt`, `hlAt`, `bigAt`, in seconds from the start of the line): **you may leave them all out**. The program puts beat two at about 30% and beat three at about 58% of the line. To make the headline slam exactly when the key word is spoken, write `sayAt`. If this line's `charAt` (the second each character starts) in `visuals/props.json` has values, set it from them; but the render pipeline does not run per-character alignment, so it is usually empty. When it is empty, estimate from the line length and where the key word sits in the line. The slam sound follows `sayAt`. **Something must be on screen within the first 0.3 seconds of the line.**
- Image paths are relative to `episodes/<slug>/assets/` and must exist: `news.jpg`, `素材/图03.jpg`, `shots/S2_c9.png` (web page screenshot), `shots/T1.png` (tweet), `shots/H1_c2.png` (forum comment). Which one to use and how to label similar images: follow sections 3 and 4 of 2-material.md and the material section of brief.md. Do not re-pick here.

## Pick the shot by "what it answers"

| `ask` | Shot | Fields |
|---|---|---|
| `新闻` (news; the first line) | The opening `NewsPhoto` (written differently from other shots: `type` + `component`, no `tpl`; see "How to write it" above). With no usable original image, follow section 5 of 2-material.md and use `Slam`, `BigWord` or `Closeup` instead | `src, headline` (≤16 characters)`, kicker, credit` |
| `证据` (evidence) | `Closeup`: close-up of the original plus headline text. The original flips up over the top half of the screen, the headline slams on beat two, and `note` is stamped on the lower right of the original | `img, source?, say?, sayHl?, sayAt?, note?, noteAt?, mark?, markAt?, context?, fy?` |
| `原话` (quote) | `Quote`: the quote types out row by row (≤ 22 characters is best, 36 at most), the highlighter sweeps `hl`, then our conclusion slams. Put the speaker's photo in `img` and it fills the background | `name, meta, quote, hl?, hlAt?, img?, say?, sayHl?, sayAt?, note?, noteAt?` |
| `数字` (number) | `Slam`: the number counts up from 0 and slams to a stop; beat two, `sub` says what it is; beat three, the `stamp`. For head counts, set `bed` to `people` | `value, unit?, sub?, img?, context?, stamp?, at?` |
| `对比` (comparison) | `Compare`: two items, top and bottom, plus a sign | `top{title,value,img?}, bottom{title,value,img?}, sign(≠ → vs =), at` |
| `经过` (what happened) / `原理` (how it works) | `Steps`: three words, each filling the frame top to bottom, slam in one by one; after the last one lands, the earlier ones dim and a band wipes across the last one. Write 2–4 characters per `label` | `steps[≤3]{label, big?, img?}, gap?` |
| `经过` (what happened, with dates) | `Timeline` | `events[≤5]{date, label, hot?}, title?, at, gap` |
| `涨跌` (rise and fall) | `Line`: line chart | `points[{x,y}], show?, from?, title?, big?, bigAt?, unit?, img?, stamp?` |
| `比例` (proportion) | `Dots`: 100-cell dot grid | `a{n,label}, b{n,label}, at` |
| `哪一项不一样` (which one is different) | `Bars`: bars plus a reference line | `bars[{label,value}], hi?, line?, lineLabel?, title?, stamp?, fmt(wanyi/raw)` |
| `谁压过谁` (who outweighs whom) | `Balance`: scales | `left, right, tilt(none/left/right), at, say?, sayHl?` |
| `问题` (question) / `判断` (judgement) | `Mosaic`: several originals plus one big question | `imgs[1–4], text, at` |
| `谁干了什么` (who did what) | `People`: small figures (1–3) | `people[{name, hot?, pose?}], act(stand/meet/handshake/argue/leave/push/win), say?, sayHl?, note?, at?` |
| `在哪` (where) / `从哪到哪` (from where to where) | `Map` | `places[{name, lon, lat, hot?}], route?` (joins the places in order)`, title?, say?, sayHl?` |
| `是什么东西` (what the thing is) | `Icon`: one big icon | `icon` (a Phosphor icon name, such as Cpu, GasPump, Bank, Robot)`, say?, sayHl?, sub?` |
| `原理` (how it works) / `因果链` (chain of cause and effect) | `Flow`: mechanism chain. One link per beat; the link just reached lights up, and the last link lands on the accent colour. Keep each link to ≤8 characters so the text stays big | `nodes[2–5]` (one phrase per link)`, cut?` (break after which link, counting from 0)`, say?, sayHl?, title?` |
| `在哪` (where, when it needs to feel real) | `Sat`: satellite base map | `places[{name, lon, lat, hot?}], route?, night?` (night lights)`, say?, sayHl?, title?` |
| `人多` (many people) / `规模` (scale) | `Crowd`: a 3D crowd scene. A huge field of small figures, the camera sweeps down, and a few of them light up | `count` (the number shown; at most 16000 figures are placed)`, hi` (how many light up)`, label?` (the text above the lit one)`, unit?, say?, sayHl?, note?` |
| `钱怎么分` (how the money splits) | `Sankey`: money flow | `total` (the amount on the left, e.g. "100 元营收" (100 yuan of revenue))`, parts[{label, value}]≤5, hi?, unit?, say?, title?` |
| `谁占多少` (who has what share) | `Share`: share ring | `parts[{label, value}]≤5, hi?, center?, unit(%), say?, title?` |
| `名次变了` (the ranking changed) | `Rank`: the fewer the rows, the bigger the text (4 rows is best); the move happens on beat two | `items[{label, value?}]≤6, hi` (current position, counting from 0)`, from?` (previous position)`, title?, say?` |
| `谁说了什么` (who said what: chat, group chat, dialogue) | `Chat`: a chat log (a generic look, not a copy of any real app). One message per beat; the text is biggest with few messages of ≤11 characters each (3 messages is best) | `msgs[{who, text, me?}]≤5, title?, say?` |
| **Emphasis**: the hardest line in the video | `BigWord`: accent word | `word` (≤4 characters is best)`, sub?` — at most 1–2 times per video |
| **Emphasis**: part change | `Chapter`: part card | `title, n?` (part number such as "02")`, sub?` — for news → analysis and analysis → takeaway; at most 2 times per video |
| **Emphasis**: the heaviest number | `Crowd` (people) or `Slam` (a number) | At most 1 crowd scene per video |
| Nothing fits | `type` is `Say`, no `tpl`, only `say` (plus `sayHl`) | It becomes one extra-large line of text slamming onto the ground, so the screen is never empty |

With `show`/`from`, `Line` and `Bars` let two neighbouring lines keep drawing the same chart (the previous line draws up to point 3, this line continues from point 3).

## Rules

- Full, with a clear hierarchy: the screen can be full, but only one thing is biggest (one of: headline text, big number, original). Only one thing slams per beat; the three beats come one after another and do not compete.
- One point per line: headline text (`say` / `value` / `text`) ≤ 12 characters, and one comma may split it into two rows (3–5 characters per row hits hardest). `sayHl` is the few characters inside the headline that the highlighter sweeps (numbers first); every shot with `say` gets it.
- `note` / `stamp` is a stamp of 2–4 characters. It says the layer the headline did not say (a conclusion, a stance, "非官方" (unofficial), "本片计算" (our own calculation)) and does not repeat the headline.
- Neighbouring lines usually do not use the same shot (`Line` and `Bars` may run back to back when `show` / `from` keep revealing the same chart); at least 4 kinds of shot per video.
- How many times one image may be used, and what to do without a suitable image: follow "original-image ratio" and "do not force it" in section 4 of 2-material.md.

## Also write at the top level

- How `cover` (the release cover) and `title` work together: do this after every line is laid out; the rules have their own page → `4b-cover.md`.
- `music.gen`: `{"caption": one English sentence describing the music, "tail": 10}`, plus `music.bpm`. Describe the instruments and mood for this video's character, and what the "fast" comes from (pulse, pizzicato, broken chords). **Fast is fine; do not make it hype or edgy**: do not write trap, hype, heavy 808, hard-hitting drop, punchy, viral beat by default; those words produce exactly hype and edge. Use them only when the script itself really is hype. Do not swing to dark and slow either. An example to adapt: `"music": {"bpm": 108, "gen": {"caption": "Light pizzicato strings and a steady pulse under narration", "tail": 10}}`.

When done, run `./vf validate <slug>` and `./vf facts <slug>` until there are no errors. `./vf facts` checks only structure and registration; it does not open the originals, and it cannot find images used in the picture but never registered (see the last section of 1-script.md). So check by hand too: every photo used on screen, as ground (`bed`), or on the cover has a source and is registered as 2-material.md says; every number and claim newly written in this step (headline text, `note`, `stamp`, cover) has a source attached in the script.
