# Cover and title (the last step of the shot-layout call)

Three things, each with one job. Do not let them say the same sentence:

| | Job | Where it is written |
|---|---|---|
| Cover | Makes people **tap in** from the profile page, search and playlists: one subject + two lines of large text | Top-level `cover` (this page) |
| Title | Makes people **understand who and what happened**, and makes the video findable in search | Top-level `title` (written in `1-script.md`; this step may change it if it does not fit the cover) |
| First frame | Makes people who scroll past **stay**: a full-screen news image + one line that says what the news is (with no usable original image, see section 5 of `2-material.md`) | The first line's `visual` (`4-shots.md`) |

## Who we learned from

- **小Lin说 (Xiao Lin Shuo)** (Bilibili): every cover is "a person + two to four very large characters + one line of small text on top". The text is only a judgement or a topic word (「新王诞生」 "a new king is born", 「日本泡沫」 "Japan's bubble"); the full question is in the title (「芯片新王凭什么是他？」 "Why is he the new king of chips?").
- **Vox Shorts**: every cover has one yellow strip with black text in the same place; the full-frame photo changes with the topic. You recognise the channel at a glance.
- **Bloomberg Originals**: one small fixed badge in a corner; large text no longer than four words, and not the same sentence as the title (cover "The Great Divide", title "How Canada May Win Trump's Trade War").
- **Johnny Harris**: almost no text; relies on a face + topic objects (flags, banknotes, maps); if there is text, it is just one number ("$1 TRILLION").
- In common: **fixed layout and type, only the subject and keyword change; very little text on the cover; cover and title complement each other and do not repeat**.

## The fixed skeleton (set by the program; you do not handle it)

- One layout only (bottom band): subject on top, two lines of large text below.
- **Always white text on a dark background**, whatever base the video uses: bases are black, white or beige, and if the cover followed the base the profile grid would look messy.
- One extra-bold sans-serif typeface; a small accent-colour badge (the subject's name) in the same top-left position; the first line of large text, and the second line on a slanted accent-colour band (the same mark used for conclusions on a band inside the video).
- All text and the subject sit in the **central 3:4** of the frame: Douyin's profile page, for example, crops portrait covers to a centred 3:4, so 240 pixels at the top and bottom are not visible there; other apps crop less, so the central 3:4 is safe everywhere.
- Only two things change with the topic: the **accent colour** (badge, band, bars) follows the video's base, which was already chosen by topic; the **subject** is chosen from the material you have (next section). For bases whose accent colour is too dark (Swiss Grid's dark blue, Financial Newspaper's wine red), big numbers automatically turn white.

## Choose the subject from the material (`kind`; if you leave it out, the program decides from what is there)

Top to bottom, earlier ones grab more; use the earliest one you have. This table is your order of choice. When `kind` is not set, the program tries its own order (`versus` → `face` → `post` → `number` → `word`), which differs from the table, so write `kind` explicitly for the one you want:

| What you have | `kind` | What it looks like | Fill in |
|---|---|---|---|
| A clear, large face photo of the person (official photo, news photo) | `face` | Photo fills the frame, face in the upper half, text below | `img`, `fy` (vertical position of the face in the photo, 0 top to 1 bottom, default 0.2) |
| Two sides in conflict, one photo each | `versus` | Two photos split diagonally left and right, a round stamp in the middle | `img`, `img2`, `sign` (default VS; can be ≠ or →) |
| No good photo, but an unusual number | `number` | One very large number, with bars (money), figures (headcount) or a grid behind it | `big` (with unit: 「7000亿」 "700 billion", 「31%」, 「11天」 "11 days") |
| The lead is an original post or a quote | `post` | Screenshot of the post pasted at an angle as a card | `shot` (a post you captured, like `shots/T1_字.png`) |
| None of these | `word` | Two lines of very large text | Only `lines` |

- Photos of people follow the same rules as in the video: use one as "this person" only if the caption names them or it is an official release image; do not use images with large text in them or stock images (the program measures images with large text and reports them).
- Photos of scenes, products and objects also use `face` (full-frame photo).
- If a photo cannot carry the cover (blurry, small, you cannot tell who it is), do not force `face`; switch to `number` or `post`.

## How to write the two lines of large text (`lines`)

- **Two lines, each no more than 8 characters wide, ideally 3–6 characters** (English letters and digits count as a bit more than half). If it does not fit, shorten it; do not shrink the type.
- Line one is what happened (result, number); line two is the twist, the cost or the question, on the band. Example: 「走了11天」 "gone for 11 days" / 「又请回来」 "then brought back".
- **Do not give the whole answer**: leave an unfinished cause or contrast; the answer is in the video.
- Write only facts that have a source in the video; a number on the cover must be the same number as in the video. Do not use words like 「震惊、炸了、暴跌、史上最」 ("shocking", "exploded", "crashed", "the most ever"); platforms throttle these as clickbait.
- `kicker`: the small top-left badge, the subject's name, at most 8 characters wide (「英伟达」 "Nvidia", 「A股 11·27」 "A-shares 11·27").
- No subtitle, small question text, date, account name or "episode X".

## How the title complements the cover (`title`)

The cover gives **the result, the number or the judgement**; the title gives **who, what happened, and leaves one question**. Read the two cover lines and the title together: they should make one complete hook, not the same sentence twice.

| Cover badge | Cover large text | Title | Why |
|---|---|---|---|
| 英伟达 (Nvidia) | 走了11天 / 又请回来 ("gone for 11 days" / "then brought back") | 英伟达董事会按规矩让黄仁勋走人，为什么又反悔？ ("Nvidia's board followed the rules and let Jensen Huang go. Why did it change its mind?") | The cover is the result; the title says who and what, and leaves "why" for the video |
| A股 11·27 (A-shares 11·27) | 7000亿 (big number) + one line / 值这么多？ ("700 billion" / "worth this much?") | A股成交额多出7000亿，凭的是哪一句话？ ("A-share turnover rose by 700 billion. Which one sentence did that?") | The cover is the number; the title says what the number is |
| ✗ 英伟达 (Nvidia) | 走了11天 / 又被请回来 ("gone for 11 days" / "then brought back again") | 黄仁勋走了11天，又被请回来 ("Jensen Huang was gone for 11 days, then brought back") | The same sentence said twice; and the title lacks 「英伟达」 (Nvidia), so search cannot find it |

- Requirements for the title itself (within 30 characters wide, subject name first, understandable without the cover, only sourced facts) are in the title section of `1-script.md`.
- If this step changes `title`, change the title in `brief.md` to match.

## What the program checks (`vidfactory/cover.py`; results in self-review's `测量.json` → `封面.问题`)

- Large text over two lines, any line over 8 characters wide, badge too long.
- Exaggerated words.
- A number on the cover or in the title that cannot be found in the script's lines or claims.
- A cover image that itself contains large text.
- Cover text repeating the title (60% or more of the cover text is in the title).
- Title over 30 characters wide; title missing the subject name from the badge.
- No `cover` written: the program builds one from the news image + the opening line (it no longer uses a frame of the finished video), but reports it so you fill it in.

The program's checks are limited. Look at these yourself: for numbers on the cover it recognises only Arabic numerals of two or more digits, so single digits and numbers written in Chinese characters (「3 倍」 "3 times", 「三成」 "30%") are missed, and it does not check units; it checks for text only in the main image `img`, not in the second image `img2` or the post screenshot `shot`; it judges repetition with the title only by pairs of adjacent characters, so it cannot see the same thing said in other words.

In the fully automatic pipeline, self-review also renders a real `封面.jpg` (cover), then crops it to the profile-grid size as `封面_主页小图.jpg` (270×360): **if the text and subject cannot be recognised on the small version, it fails**.

## Take a look yourself first

```bash
./vf cover <slug>          # render dist/<slug>/cover.jpg and the thumbnail (cover_thumb.jpg in the English UI, cover_主页小图.jpg in the Chinese UI), and print the problems the program found
```

## Not built yet (do not pretend it is)

- Portrait covers only; 4:3 and 16:9 covers for landscape videos are not built.
- No cut-outs of people: the photo is laid in whole; people are not cut out of the background and layered in front of the text.
- No loop that adjusts covers by click-through rate from the back end.
- Exactly where the Douyin profile grid places the play count and pin badge was not found in any official source; for now everything is kept in the central 3:4, with some extra room at the bottom.
