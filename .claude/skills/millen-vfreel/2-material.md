# 2 Material: how to find, filter, choose and use real originals

Before you write the script you may already have a batch of candidates (only when the topic came with a material pack). **Settling the material comes after the script**: for each line, look at what it says and which sources it cites, then take screenshots and images, filter them one by one, and match them to lines. Choose the base (`3-base.md`) only after the material is settled, because whether you hold mostly screenshots, mostly photos of people or mostly data affects which base fits best.

One-line principle: **real originals are evidence and texture; the point is always the Chinese headline text we write.** Nobody reads the content of a screenshot closely. The original makes viewers believe; the headline text makes them understand.

## 1. Where it comes from (use what you have; do not wait for what you lack)

First check what is actually in this episode's `assets/`. **Without the cloud topic desk (the default), the program does one thing only: before laying out shots, it screenshots the web pages the script cites (and only if playwright is installed).** Get candidate images and post screenshots yourself as described below; if you cannot get any, use no images and render the video anyway. Rows marked "material pack only" appear automatically only when the topic came with a material pack (made by the cloud topic desk); otherwise do not wait for them.

| Source | What it is | Where | When you have it |
|---|---|---|---|
| **Original article images** | Photos on the news story's own web page (scene, people, product, documents) | `assets/素材/`, listed in `素材清单.json` with `来自: "原文"` (from the original); images you fetch yourself are `assets/素材/<english-name>.jpg` | With a material pack: the program downloads them before the script is written. Without one: take them yourself from the source page (see "No material pack: take images from the source page yourself" below) |
| **Similar images** | Images found on Bing by search terms (one set of terms per part of the video structure: organisation, place, product, scene objects) | Same as above, `来自: "搜索"` (from search); `段` says which part it belongs to, `检索词` says how it was found | Material pack only |
| **Posts you screenshot yourself** | Tweets (one clean card each: avatar, name, text, image, time, like count) and Hacker News posts (one of the title with its score, one each for the top comments) | `assets/shots/T*.png`, `H*.png`, listed in `帖子.json` (`原文`, `作者`, `账号`, `时间`, `赞`, `来路`) | If you already know the URL, capture it any time with `./vf shot <slug> --url …`. With the desk connected, the program also searches once automatically before the script is written |
| **Original page screenshots** | For every URL in the script's top-level `sources` (`claims[].sources` stores source IDs; the URLs are at the top level): the first screen in phone portrait, plus small separate captures of "the title paragraph" and "the paragraph with the script's key number" | `assets/shots/S*.png`, listed in `shots.json` (the `原文` field is the text that was captured) | After the script passes its checks and before shots are laid out, the program captures them with a headless browser (needs playwright; skipped if it is not installed or the page will not open). When making a video by hand, run `./vf shot <slug>` |
| **Reference videos** | Links to Bilibili / YouTube videos about the same story | `参考视频` in `素材清单.json` | Material pack only |
| **Drawn by us** | Maps, satellite base maps (NASA public-domain images, already in the repo), icons, figures, charts | Nothing to find; the shots draw them | Always |

The `段` values in the list (`钩子` hook, `铺垫` setup, `反转` twist …) are the video structure from **topic breakdown**, not the four parts of our script. Treat them only as a hint of "roughly what kind of content this image goes with".

The material pack is made by `./vf hot material` at the topic stage when the cloud topic desk is connected (at most a few articles, at most 40 images, at most 30 videos, auto-deleted after 72 hours), and is recorded under `material` in `选题.json` along with the topic. Only when the topic has a material pack does the program download anything: it stores at most 14 images in the episode, original article images first, then one similar image per part of the video structure in turn, with images from outside China ahead and images from China at the back. Images that fail to download are skipped, so you may get fewer than 14, or none. At most 10 reference video links are kept. On a captcha, login wall or refusal, it skips; it does not work around it. Without a material pack the program downloads no images.

**So one thing to do at the script step**: attach key facts to **first-hand web pages outside China** wherever possible (official announcements, papers, financial reports, the person's own post, original foreign-press articles), because screenshots are taken only of URLs in the script's top-level `sources`. Good sources give you evidence shots (for the order, see the sources section of `1-script.md`).

### No material pack: take images from the source page yourself

When there is no material pack (the default) and you want original article images, take them from the story's own source pages. Both commands go only to the public internet and only accept images, saved as jpg in this episode's `assets/素材/`:

```bash
./vf asset page <slug> <source-page-url>                # list image URLs and captions on this page
./vf asset grab <slug> <image-url> --name <english-name>     # download one of them to assets/素材/<english-name>.jpg
```

- Use pages from the script's top-level `sources` (official announcements, original foreign-press articles). Only images taken from the story's own source page count as original article images.
- Pick by the captions that `page` lists: scene, people, product, documents. Skip logos, ads, avatars and images belonging to other stories on the page. A few usable ones are enough.
- `--name` uses only English letters, digits, underscores and hyphens, with no extension.
- After downloading, open each one with Read and filter it as in section 2. The program only checks that it is an image; it checks nothing else.
- Every image that goes into the video must be registered with its source and credit in the top-level `assets`, as in "Registration" in section 4 (`origin` is the URL of the source page the image is on; `credit` is that website or outlet). Images taken this way are not in the material list, so in the `素材` (material) section of `brief.md`, write down which page each came from.
- If you cannot get one (page will not open, needs login, no suitable image on the page), do not take one and do not work around it. Follow "no usable original image" in section 5.

### How post screenshots are taken (`vidfactory/hot/shots.py`)

Everything runs in Remotion's own headless browser. **No login, never the user's own browser, no accounts touched.** If blocked, it skips; it does not work around it. Needs playwright (in `requirements-optional.txt`, not installed by default); if it is not installed or a page will not open, it skips, the video still renders, and those lines use shots that do not need images.

Commands: `./vf shot <slug>` captures the URLs in the script's top-level `sources`; `./vf shot <slug> --url <url…>` captures only those. If `shots.json` already exists, the fully automatic pipeline does not capture again before laying out shots: if sources changed or some captures are missing, run `./vf shot <slug>` again yourself.

| Where | How it is captured | What cannot be captured |
|---|---|---|
| **Twitter / X** | Uses the page X provides for embedding tweets on other sites, which shows a single tweet without login. Before capturing, it hides the Follow, Reply, Copy link and Read replies buttons, keeping only avatar, name, text, image, time and like count. For a tweet with an image, it also captures a text-only version and saves a large copy of the image | Deleted or protected tweets; **search and a person's timeline need login, so the program cannot search** |
| **Hacker News** | Opens the post page and hides the comment box and reply buttons; one capture of the title, one each for the top 3 comments of suitable length | — |
| **Other pages** (official blogs, foreign press, GitHub, paper pages) | One phone-portrait first screen, plus small captures of the title paragraph and the paragraph with the script's key number | Login walls, captchas, PDFs |
| **Reddit** | Cannot be captured: it blocks headless browsers | Whole site skipped |

How posts are found (the program cannot search Twitter, so it goes around, always by public routes). The first two are automatic post search and rely on the scraping module of the cloud topic desk; without the desk the whole round is skipped and only item 3 remains:
1. Links the topic itself carries, and **tweets quoted** in the news article's page plus Hacker News links;
2. **High-scoring discussions of the same story** in public Hacker News search (≥ 30 points, within 45 days), and tweets that others posted in those discussions;
3. URLs you already know (carried by the topic, quoted on a source page, or found yourself online when making a video by hand): capture them with `./vf shot <slug> --url …` (see `1-script.md`).

Each post's `来路` says where it was found. Tweets pulled out of HN discussions may be off topic; read the `原文` to judge.

## 2. How to filter (open each one with Read; skip none)

The program filters only hard conditions (for images from a material pack; images you fetch with `./vf asset grab` are not filtered by the program): width ≥ 500, actually an image, file not too small. The program does not deduplicate, so the same image may be downloaded twice; if you spot it, keep one. Searched images whose title and source page match none of the search terms are dropped outright (recorded in `程序筛掉` in the list). Example: searching "San Francisco federal courthouse" returned 6 images, all SAN storage network diagrams. The program is loose here; **most of the similar images that remain are still wrong**. Judge the rest by looking. If any of the following applies, do not use it:

1. **Not this story**: same name but a different event, an image from an old story, an image from another time or place. Images with `来自: "搜索"` are assumed not to be this story and can only serve as illustration (see below).
2. **Fake or second-hand**: AI-generated fake photos, memes, large watermarks / channel logos / "exclusive" badges from other outlets, marketing posters (official product release images excepted).
3. **Unclear**: blurry, too dark, subject too small, or the image is all small text with no visible subject.
4. **Broken screenshot**: block page, blank page, a pop-up or cookie banner covering the text, garbled text, only the nav bar captured.
5. **Avoid images from China where possible**: images with `国内: true` in the list come last. If the same line has an image from outside China or a post you captured, do not use it. Use it only when the story happened in China and there is no image from outside China.
6. **Off limits**: the face of a private person (not a public figure) as the main subject, minors, casualties and gore, China-related political images.
7. **Not sure who it is**: a photo of a person must be confirmed to be that person: the caption or description of the original article image names them, or it is an official release image from their company. Searched portraits are never used as "this person". Putting the wrong face on a negative story spreads a rumour about an unrelated person; this is the most serious mistake at this step.
8. **Stock libraries and photo agencies**: Getty, VCG (视觉中国), Shutterstock, Reuters / AP image libraries and the like (the program already drops them once by URL; anything carrying their watermark is still not used). These agencies enforce rights in bulk; one image can get the whole video reported and taken down.

After filtering, write the `素材` (material) section in `brief.md`, one line per image: `file · use/skip · one-line reason · which line it is for`. Do not delete skipped files; they just do not go into the video.

## 3. How to choose: match by each line's `ask`

| This line answers | Preferred material | Which field of which shot |
|---|---|---|
| `新闻` (news; the first line) | The **most striking** original article image: scene > a person's expression or action > the physical product > documents; text-only posters and logos last | `NewsPhoto.src` (saved as `assets/news.jpg`); with no usable original image, follow section 5 |
| `证据` (evidence) | A tweet screenshot from the person or official account, or **the small piece of an original page screenshot that contains this line's key number or quote** (`S*_c*.png`); next best, the whole first screen | `Closeup.img`, with `source` set to "X @handle", the outlet or the organisation |
| `原话` (quote; what the person posted) | **A screenshot of their tweet** (`T*.png`) is best; failing that, a photo of the speaker plus a screenshot of the quoted passage | `Closeup.img` holds the tweet screenshot, `say` gives the Chinese meaning, `source` is "X @handle"; with `Quote`, `quote` holds the Chinese translation and `img` holds only the speaker's photo (it fills the frame as a darkened background, so a screenshot put there cannot be read) |
| How others see it (users, peers) | 2–4 post screenshots from different people (tweets, HN comments) as a wall; a single weighty comment also works | `Mosaic.imgs` + `text` with one Chinese summary line; or `Closeup.img` + `say` |
| Numbers / comparison | A physical object if there is one (chip, product, financial report page); otherwise nothing | `Slam.img`, `Compare.top.img / bottom.img` |
| What happened / how it works | One real-world, photographable thing per step | `Steps.steps[].img` |
| Question / judgement | A wall of 2–4 originals from **different sources** | `Mosaic.imgs` |
| Where, who and whom, how money splits, proportions, rankings | No photos; use shots we draw (Map, Sat, People, Sankey, Dots, Rank …) | — |
| Cover | A clear, large face photo of the person is best; failing that, an unusual number or a screenshot of the original post (see `4b-cover.md`) | Top-level `cover` |

## 4. How to use it

- **Prefer what you captured yourself**: if one line has both a post / page screenshot you captured and someone else's news photo, use your own. Apart from the first frame, the fewer photos taken by others in the video, the better. When there is a usable original image, use a full-screen photo for the first frame: when the person's or a foreign blogger's tweet carries a scene or product image, use the copy the program saved separately (`配图` in `帖子.json`, e.g. `shots/T1_图1.jpg`) as the first frame, set `credit` to "X @handle", register it in `assets` as `新闻引用` (news citation), and set `origin` to the tweet URL.
- **A tweet with an image comes in three files**: the full card (`T1.png`, very tall; it gets cropped in the lower half of the frame), text only (`T1_字.png`, the right fit for `Closeup.img`), and the large image (`T1_图1.jpg`). To show the image in full: put the image in `img` and the text-only card in `context`.
- **Posts are in English; viewers read our Chinese headline text**: do not translate or edit the text in screenshots; give the Chinese meaning next to it in `say` / `quote`. One post per line as the main subject; at most 4 posts in a wall.
- **Do not change the meaning**: the screenshot is the whole post, never cut mid-sentence; quote only words that are really in `原文`; the post date must fit the story (an old post used as a new reaction is the most common mistake).
- **Ordinary users are not targets**: an ordinary person's post goes only into a `Mosaic` wall to mean "many people are saying this", or on its own with the narration saying only "a user"; do not read out the account name and do not criticise the person. Official accounts, public figures and well-known bloggers can be named.
- **Like counts are part of the picture**: a highly liked post can show "many people agree"; do not call a post with a handful of likes "a hot topic online".
- **Similar images are illustration only**: images with `来自: "搜索"` may not be the first frame and may not go into `Closeup` as "evidence of this story". If used, put them in `Mosaic` for texture, or in `Steps` / `Slam` as "this kind of thing looks like this", and **they must carry a "示意图" (illustration) label viewers can see**. These three shots do not show the `source` field, so viewers would not see it there. Write it this way: for `Slam`, `stamp: "示意图"`; for `Mosaic`, say it in `text` (e.g. 「示意图：这类机房长这样」 "illustration: this is what such a server room looks like"); for `Steps`, say it in the text shown at the step with the image (`label`). If the text does not fit, change the image or use a shot that needs no image. Register the source separately in top-level `assets`.
- **Share of originals**: apart from the first line, at least 2–3 lines use real originals (screenshots or original article images), but two adjacent lines do not use the same image as the main image, and one image appears at most 3 times in the whole video. When you have no usable original (nothing captured, nothing fetched, nothing passed filtering), this rule does not apply: you may use none, and write the reason in the `素材` section of `brief.md`.
- **Do not force it**: if a line has no suitable original, use a shot that needs no image (`Slam`, `Compare`, `Flow`, `Balance` …); do not fill it with an unrelated image.
- **The base decides the look**: the same image is black-and-white, framed and grainy in A; halftone and pasted at an angle in C; a thin line frame in original colour in D; a thin line frame in original colour with paper texture in E. Do not grade or crop it yourself. Screenshots keep their aspect ratio, but whatever is taller than the frame is cropped (long tweets, long pages): to let people read the quote, use the text-only card or the small capture with the key sentence.
- **Paths**: fields hold paths relative to `assets/`, e.g. `素材/图03.jpg`, `shots/S2_c9.png`, `news.jpg`, and the files must exist.
- **Registration**: posts and page screenshots you captured do not need registering in `assets` (the source is in the claim's source; posts not cited by the script and used only in a wall get their URL noted in the `素材` section of brief.md). The first-frame image is registered in top-level `assets` (next item). Every other original article image and similar image used also gets one entry, in the same format as the first frame (`id` of your choice, e.g. `IMG3`; `usage` always `新闻引用` (news citation), because `./vf facts` accepts only this or a commercial licence; `origin` is the `来源页` (source page) from the list, or for an image you fetched, the URL of the source page it is on; `credit` is the source website or outlet). Similar images illustrate the story, so this must be written where viewers can see it on screen (see "Similar images are illustration only" above). A screenshot's source is the claim's source; no separate registration. `./vf facts` checks only registered material and cannot find images used on screen but not registered: after laying out shots, check every photo used on screen, as ground (`bed`) and on the cover against the registrations yourself.
- **Videos do not go into the video**: reference videos are only for seeing how others tell and shoot the story; do not download them or cut them in.
- **Clean-up after packing**: after the fully automatic pipeline packs, the program moves images not used in the video to the Trash (`trash_unused_material` in `produce.py`). Used images and the list stay, so you can still re-render after edits.

## 5. First frame: use the original image if there is one; if not, a clear big number, slam word or title screenshot

In one line (same rule in SKILL.md and `6-review.md`): **with a usable original image, use `NewsPhoto` and register it; without one, use a sourced big number, a slam word or a screenshot of the original headline, make frame 0 understandable, and write the reason in the `素材` section of `brief.md`; in that case "at least 2–3 lines use real originals" does not apply.**

With a usable original image:

- From the images with `来自: "原文"` (or images you took from the source page yourself), pick by the "news" row above, copy it to `assets/news.jpg`, and register it in top-level `assets`: `{"id": "NEWS", "path": "assets/news.jpg", "origin": <来源页 source page>, "credit": <outlet name>, "usage": "新闻引用", "license": "新闻引用（标注来源）", "commercial": false, "retrieved": <today>}` (`新闻引用（标注来源）` = news citation, source credited).
- First line: `assets: ["NEWS"]`, `visual: {"type": "NewsPhoto", "component": "newsphoto.NewsPhoto", "src": "news.jpg", "headline": <one line that says what the news is (≤16 characters)>, "kicker": "<date>·<organisation>", "credit": <outlet name>}`.

Without a usable original image (no material pack and nothing fetched, or none of the images you hold is this story):

- No photo, and do not substitute searched similar images or unrelated images. Make the first line one of these three: a sourced big number (`Slam`, with the number attached to a claim), a slam word (`BigWord`), or a screenshot of the original headline (`Closeup` with the title paragraph from `shots/`).
- Frame 0 must be understandable: without hearing the narration, viewers know which story it is. `Slam` and `BigWord` text slams in, so when the first line uses them, set `at` to a negative value (e.g. `-1.0`, as the sample video in the repo does) so the entrance finishes before the video starts and frame 0 already shows the complete number or word. After rendering, check self-review's `首帧.jpg` to confirm.
- Write the reason in the `素材` section of `brief.md` (e.g. 「出处页面没有可用配图，首帧改用大数」 "the source page has no usable image, so the first frame uses a big number"). Self-review judges the first frame by this note.
- In this case "at least 2–3 lines use real originals" does not apply; the video may contain no originals at all.

## 6. Not built yet (do not pretend it is)

- The material pack (candidate images, similar images, reference videos) and automatic post search exist only when the cloud topic desk is connected (the material pack is made by `./vf hot material` at the topic stage). Without it you have only three things: screenshots of source pages and of posts with known URLs (`./vf shot`), images you take from source pages yourself (`./vf asset page`, `./vf asset grab`), and shots we draw. You can also put a `news.jpg` in by hand for the first frame and register it as in section 5.
- Museum / public-domain image libraries were for the old explainer videos; use them for history or art topics: `./vf asset fetch <slug> --met <objectID>` (or `--aic <id>`, `--cma <id>`, `--commons 'File:<name>.jpg'`) downloads and registers by collection object ID. CC0 / public domain is allowed; for Commons, CC BY with a stated version (2.0, 2.5, 3.0, 4.0) is also allowed; any other licence goes to a person.
- Video clips (real news footage) in the video: not built; it means downloading other people's videos. Ask a person before doing it.
- **Anything visible only after login cannot be captured**: Twitter search, a person's timeline, reply threads, Reddit, Discord, Xiaohongshu, Weibo. Capturing these would mean opening a browser with a logged-in account, which risks the account being banned; not built. Ask a person before doing it.
- For a video in a tweet, only the cover frame can be captured.
