---
name: millen-vfreel
description: Turns a trending news story or an existing article into a 30–90 second vertical explainer video in which every frame is drawn by code (Remotion) and every narration line carries a source — topic and angle, script, material, base, shots, voice and music, self-review by looking at frames, and a release pack that a person uploads. Use when the user wants a news story, a URL or an article made into a short vertical code-animated explainer, or wants a video made with this repo (./vf, episodes/<slug>) changed or re-rendered. Not for story structure or narration writing in general, or for editing real footage (use millen-plotreel); not for choosing or laying music (use millen-tunereel). Chinese — 把这条新闻做成竖屏讲解短视频、把这篇文章做成代码动画短片、改这条热点片.
---

# millen-vfreel · one trending-story video, from topic to pack

This English file is authoritative; `zh/` and `ja/` hold the same text in Chinese and Japanese.

## The method (by hand or in any tool)

The first goal is always **to make people want to keep watching**. These videos work because of a few rules, not because of the toolkit; you can follow them by hand, in any editor or animation tool:

1. **Clear in 3 seconds**: after the first line, the viewer knows what this is about and what it has to do with them.
2. **A stake**: from the start there is a question the viewer cares about and can guess at.
3. **An open loop**: as they keep listening, there is always a question not yet answered, and the final answer beats their guess.
4. **One shot per line**: each narration line gets one picture, and the picture answers "what is this line doing?" (a number → a big number, a comparison → two sides, a cause → a chain).
5. **Facts before pictures**: write the words and their sources first, then pick images; never bend a fact to fit an image.
6. **Review by looking at frames**: look at still frames of every line for empty screens, unreadable text and pictures that do not change; fix, then look again.

The toolkit below (`./vf`) automates these: it checks the script (1-script.md covers 1–3 and 5), renders one shot per line from fields you fill in (4-shots.md) and pulls the frames for review (6-review.md).

Read this page first, then open the sub-page in the "Seven steps" table for the step you are on. Read the notes under `voice/` when choosing an official voice or setting up a local voice. If the same folder has `local.md` (or `本机.md`), read it after the pages you need; what it says takes priority. `local.md` holds only what is true for this machine and this account (local voices, account positioning) and does not go into the repo; write it from `local.example.md`. If the same folder has `taste.md` (or `口味档案.md`), read it too: it holds what this person has said about videos and the rules that came from it. Keep it in the format of `taste.example.md`; it does not go into the repo either. Who decides: what the person says this time > `local.md` > `taste.md` > the skill pages. When the person comments on a video, record the exact words in `taste.md`; do not change the skill pages. Only when the same point comes up on two or three videos does it become a "rule" in the profile.

How paths work: the skill's sub-pages (`1-script.md`, `voice/…`) are in the folder of this page; `docs/`, `vidfactory/`, `tools/`, `episodes/` and `./vf` are relative to the repo root, and all commands run from the repo root.

If the folder you are working in has no `./vf` (for example, the skill was installed as a Claude Code plugin and this page sits in the plugin cache), you are not in a clone and none of the steps will run. Stop and tell the user to clone the repository (`git clone https://github.com/millennialdreamer/millen-vfreel`), run `./setup.sh` there and open the agent in that folder. Do not run the setup inside the plugin cache.

On first use, run `./setup.sh` to install the environment, then `./vf doctor` to see whether this machine can render videos and which voice it will use.

## What you have, and where to start

| You have | What to do |
|---|---|
| A topic, a URL, or a finished article | Follow `0-topic.md`: research, check the facts, and write `episodes/<slug>/选题.json`. If the person already gave the angle and depth, use them; ask only if they did not. Then either work through the pages by hand, step by step, or take the next row |
| A `选题.json`, and the claude command line on this machine | `./vf hot produce --local <选题.json>` does everything automatically |
| A `script.json` that already has its shots and cover laid out (a demo video, or a script you wrote yourself) | Put `选题.json` in the same `episodes/<slug>/`, then run `./vf hot produce --local episodes/<slug>/选题.json --no-agent`. Not for a bare topic or a text-only script |
| A finished video that needs changes | See "Changing a video and resuming" under "Commands" |

For a first test run, use a demo that ships with the repo: `./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent`. The repo ships three demos, each with a different language, material and base:

| Demo | Language | Material | Base |
|---|---|---|---|
| `demo-costco-hundred-dollars` | Chinese | Figures from a company annual report | E Financial Newspaper |
| `demo-en-transformer-attention` | English | One paper; no images in the whole video | B Swiss Grid |
| `demo-ja-moon-tidal-lock` | Japanese | Three photos from a NASA page | A Case File |

**English and Japanese videos**: put `"lang": "en"` or `"ja"` at the top level of `script.json`, and write the narration, on-screen text and cover text in that language. Voice-over, read-back check, length limits, caption splitting and fonts follow it (see `lang` in `docs/script-schema.md`, and "English and Japanese videos" in `voice/local-open-voice.md`). Fully automatic works too: put `lang` at the top level of `选题.json`, and the model writes in that language following the "English and Japanese scripts" section of `1-script.md`. The numbers for each language live in the language pack `vidfactory/lang.py`. One fully automatic run has been done in English and one in Japanese.

## Seven steps

| Step | Page to read | Who does it | Output |
|---|---|---|---|
| 0 Topic | `0-topic.md` | **The person picks the topic, picks the angle and sets the depth**, including whether to take it to a social or philosophical level. If the person gave only a topic or a URL, research first and write `选题.json` (format in `docs/topic-format.md`); with the cloud topic desk connected, the desk collects topics and breaks out angles | `episodes/<slug>/选题.json` |
| 1 Script | `1-script.md` | Automatic. Writes only words and facts; does not pick a base or images | `lines` in `script.json`, the fact chain, `brief.md` |
| 2 Material | `2-material.md` | Automatic. Before shots are laid out, the program screenshots the script's source pages (only if playwright is installed); the model takes usable images from the source pages (`./vf asset page`, `./vf asset grab`), looks at each one, filters, and matches them to lines. With the cloud topic desk also connected, the program first downloads candidate images and finds tweets and overseas forum posts to screenshot before the script is written. The video is made even with no usable images. Prefer overseas sources; avoid images from Chinese domestic sources where possible | The "Material" section of `brief.md`, top-level `assets`; `assets/news.jpg` too when there is a usable original image |
| 3 Base | `3-base.md` | Automatic. Picks one of five, based on what the script answers and what material there is. Bases also rotate; follow that page | Top-level `base` in `script.json` |
| 4 Shots | `4-shots.md`, `4b-cover.md` | Automatic. Picks one shot per line and fills its fields; writes no code. Last, designs the cover on its own, as a pair with the title | `visual` for each line, top-level `cover`, `music.gen` |
| 5 Sound | `5-sound.md` | Automatic | Voice-over, music, sound effects → `final.mp4` |
| 6 Self-review and pack | `6-review.md` | Automatic. Looks at frames to find faults, fixes the shots, looks again; the goal is to find nothing left to fix, then pack. If visual problems remain when the self-review limit is reached, it still packs and lists the remaining problems in the job status | `dist/<slug>/`; the upload is done by hand |

The flow of `./vf hot produce` is in `vidfactory/hot/produce.py`, in six steps: `script` → `voice` (voice-over) → `shots` (visuals) → `render` → `review` (self-review) → `pack`. The program also accepts and, in a Chinese interface, prints their Chinese names `剧本`, `配音`, `画面`, `出片`, `自审`, `打包`. To write the script, read this page and `1-script.md`, and write only words. Once the script passes the checks and has its voice-over, at the visuals step the program first screenshots the script's source pages (only if playwright is installed; an existing screenshot list is reused). The model then reads `2-material.md`, `3-base.md`, `4-shots.md` and `4b-cover.md` in that order to filter material, set the base, lay out shots and make the cover. After the shots come music and sound effects, then compositing, then self-review and pack. Making a video by hand uses the same pages, so both follow the same rules. **To change a rule, change only these pages; do not copy it into the program.**

Two things may be prepared before the script is written; check whether they exist. When the topic carries its own material pack (`material` in `选题.json`, made by the cloud topic desk), the program first downloads its candidate images (not again if a material list or first-frame image already exists). With the cloud topic desk also connected, the program also searches once for posts and screenshots them (an existing post list is reused). **Without the desk (the default), neither exists**: the material list may be missing or contain no images, and `帖子.json` may not exist at all. Before writing, read only files that really exist; if they are missing, do not wait and do not search.

In the fully automatic flow, the model that writes the script and lays out the shots has tight permissions: it can read only this repo, write only this episode's folder, and run only these `./vf` commands: `validate`, `facts`, `scriptlint`, `shot`, `cover`, `asset page`, `asset grab` (plus `plot` and `music` when the other millen skills are installed; see "Working with the other millen skills"; its working directory is the episode folder, so `./vf` is written `../../vf` there). It cannot run python3 and cannot search the web. Every page is written with this in mind. When making a video by hand in a Claude Code conversation with web search available, you can search for URLs first, then use the same commands to screenshot and grab images.

## Defaults (change them to make it yours)

What follows is what the skill does when nobody has said otherwise. These are defaults that the demo videos were made with, not rules. Who decides still applies: what the person says this time > `local.md` > `taste.md` > these defaults. To change one for good, write it in `taste.md` (your taste) or `local.md` (this machine and account) and, where the table names one, set the matching setting; for a single video, say so in the request or set the field in that video's `script.json` (fields in `docs/script-schema.md`; machine settings in the table under "Commands"). Each per-video field beats the machine setting.

| Default | Why it is a reasonable start | Where to change it |
|---|---|---|
| Captions are white with a black outline, shown as a whole line (`cap: "plain"`, no English sub-caption) | Readable on every base and background; the headline text carries the other layer of meaning | One video: `"caption_style": "keep"` at the top level of `script.json` keeps each line's own `cap` and `en`. This machine: `VF_CAPTION_STYLE=keep`. Your caption taste: `taste.md` |
| The first line is the news, and frame 0 is complete and readable | A viewer decides in the first second; for a trending story the story itself is the strongest stake | `taste.md` or `local.md` (for example "open with the question, then the news"); the program does not force it, the hook check in `./vf scriptlint` only warns |
| Structure: news → analysis → takeaway → back to the news (1-script.md) | The end answers the start, and there is room for one idea the viewer can reuse | `taste.md` or `local.md`, or ask for another order for one video; `structure` picks the inner pattern from `docs/structures.md` |
| Fast narration: voice 1.15× faster, almost no pause between lines, music sections shaped for it, and self-review flags a whole-video speech rate under the language's floor | Explainers of the news lose viewers when the voice drags | One video: `"narration_pace": "keep"` (keep the pauses and pace written in the script; no rate floor) and/or `"voice_speed": 1.0` in `script.json`. This machine: `VF_NARRATION_PACE`, `VF_VOICE_SPEED` |
| Voice: the first usable one in a fixed order (below) | Free and local first; paid only once you put a key in place | `.venv/bin/python tools/voices.py use <name>`, `VF_VOICE`, `"voice_pick"` in `script.json`, `VF_LOCAL_VOICE` |
| Music: a local generated track, then your own `audio/bgm.*`, then a bed the program synthesises (below) | Something always plays, with no licence to clear | `music.mode` in `script.json`, your own `audio/bgm.*`, or millen-tunereel |

More on each:

- First line: with a usable original image, use `NewsPhoto` (the original news image full screen plus one sentence that states the news) and register it; without one, use a sourced big number, an accent word or a screenshot of the original headline, and give the reason in the "Material" section of `brief.md`. In that case, "use real originals in at least 2–3 lines" does not apply. How to do it: section 5 of 2-material.md.
- Voice. **You can choose the voice-over voice yourself**, four ways: a preset voice that comes with the local open-source model (recommended, free; on an Apple-silicon Mac one command, `./setup-voice.sh`, installs it; see `voice/local-open-voice.md`); a paid official voice (the catalog (`声音/清单.json`) lists 21, chosen because they are the narration voices most often heard on Douyin and in CapCut; when this was written one video cost about 0.1 yuan at the vendor's price; usable as soon as the key is in place); your own local voice (free; see `voice/your-own-voice.md`); the system voice (`say` on macOS; `espeak-ng` on Linux if installed; good only for test runs). Choose with `.venv/bin/python tools/voices.py use <name>`, or temporarily with `VF_VOICE`, or for one video with `"voice_pick"` in its `script.json`. If none is chosen, or the chosen one cannot be used, the fully automatic flow takes the first usable one in a fixed order: the local default voice (the one named by `VF_LOCAL_VOICE=<name>` in `~/.config/vidfactory/local.env`; skipped if unset) → a local preset voice → an official voice whose key is in place → the system voice; if none works, it stops and says what to do. When you run `./vf tts` by hand and the voice this video names cannot be used, it stops; it does not quietly switch voices. Which voice was actually used, and why it fell back to it, is recorded in `voice_report` in `script.json`. Details in 5-sound.md.
- Music: if the script sets `music.mode` to `score` or `platform`, follow it; only if it is not set, look in this order: a local ACE-Step generated track (only if installed; an existing generated track is reused) → your own `audio/bgm.*` → a fallback bed synthesised by the program. If the local music model fails to run, the program retries once; if it still fails, it falls back to the synthesised bed and states the reason in the hand-off notes. The program adds sound effects by section and by shot motion. Details in 5-sound.md.

## How the picture is built

**One video = one base + one shot per line.**

- The base controls colour, fonts, how originals are placed, how emphasis is marked, and how elements enter. The five configurations are in `vidfactory/visual/remotion/src/shots/bases.ts` (every `src/…` below is under `vidfactory/visual/remotion/`).
- Each shot comes with a ground, a slow push-in and three beats per line (a shot that already fills the frame gets no extra ground); shots with big text also get slam text and a highlighter. The parts are in `src/shots/parts.tsx`; the rules are at the start of 4-shots.md. The program puts sound effects on the beats where text actually slams or a stamp lands, with a separate one at the opening.
- The shot controls what the line is doing. Original close-up, quote, big number, comparison, three steps, collage wall, timeline, line chart, scales, dot grid, bars, plus figures, map, icons, mechanism chain, satellite, 3D wide scene, money split, share, ranking, chat, and two kinds of emphasis (accent word, section break): 23 in all. The code is in `src/shots/shots.tsx`, `src/shots/routes.tsx` and `src/shots/routes2.tsx`; the fields are in 4-shots.md.
- When a trending-story script has no top-level `base`, the picture uses the old scrapbook style (`src/explain/vtplA.tsx`, `vtplPlus.tsx`), so old videos can still be re-rendered.

## Commands (repo root)

```bash
./vf new <slug> --title "标题"        # create the skeleton
./vf validate <slug>                 # script format
./vf scriptlint <slug>               # script writing checks (non-zero on errors)
./vf facts <slug>                    # facts, sources, material licences: checks structure and registration only, does not open originals; rerun after changing sources or material (it generates the sources page)
./vf shot <slug> [--url URL…]        # screenshot source pages, tweets, forum posts: without --url, screenshots the URLs in the script's top-level sources (needs playwright; skipped if not installed or the page will not open)
./vf asset page <slug> <source page URL>  # list the image URLs and captions on this page
./vf asset grab <slug> <image URL> --name <english-name>   # download one of them to assets/素材/<english-name>.jpg (afterwards register source and credit as in 2-material.md)
./vf tts <slug>                      # voice-over + timeline (must rerun after changing lines)
./vf visuals <slug>                  # render visuals (shares public/episode; render only one video at a time)
./vf mux <slug> && ./vf qa <slug>    # composite + spec check
./vf cover <slug>                    # look at the cover alone: one render + profile thumbnail + faults the program found
./vf publish <slug>                  # build the release pack (includes the separately designed cover)
./vf hot produce --local <选题.json>  # fully automatic: take one local topic through the seven steps, without the cloud topic desk
./vf hot produce --local <选题.json> --no-agent   # no model: episodes/<slug>/script.json must already be written with shots and cover laid out; goes straight to voice-over, render, pack (demo videos, scripts you wrote yourself; self-review only outputs check images for a person to look at). Stops with an explanation if the script does not exist
./vf hot produce --local <选题.json> --from shots  # redo from this step on; options: script, voice, shots, render, review, pack (the Chinese names 剧本, 配音, 画面, 出片, 自审, 打包 also work)
./vf hot produce                     # fully automatic: pull topics marked "to do" on the cloud desk (only with the cloud topic desk connected)
./setup.sh && ./vf doctor            # install the environment; see what this machine is missing and which voice it will use
./setup-voice.sh                     # recommended: install the free local open-source voice (Apple-silicon Mac, about 4.5GB download)
```

### Changing a video and resuming

- Running `./vf hot produce --local <选题.json>` again on the same topic **resumes**: finished steps are not redone. Running it again on a finished topic only tells you where the release pack is; it does not re-render because you edited the script.
- To redo after changing the script, material or voice, add `--from script|voice|shots|render|review|pack`; that step and every step after it are redone. With the model, the `script` step rewrites the whole script and the `shots` step lays out the shots again; to keep the model from touching your hand edits, add `--no-agent`.
- If you edited lines by hand: `--from script --no-agent`. The program reruns the three checks, then voice-over, render and pack (self-review only outputs check images). Changing the voice also starts from `script` (the voice is decided in that step). If you changed only shot fields or material: `--from shots`.
- When something gets stuck, the terminal says which step and why, and the command returns non-zero. After fixing it, rerun the same command and it continues from the stuck step. Status, leftover self-review issues and hand-off notes are in `hot/成片/<题目id>/状态.json`.
- The single-step commands (`tts`, `visuals`, `mux`, `qa`) skip the things the fully automatic flow does along the way: applying the narration and caption defaults (see "Defaults"; fast narration and `cap: "plain"` unless changed), writing ground and band back into the script, laying out sound effects, and producing the check images and measurements for self-review. For those, use `./vf hot produce --local …` (add `--no-agent` for an existing script). A single-step `./vf qa` leaves only each line's mid-point frame in `qa/frames/`; `qa/自审/第N轮/` exists only in the fully automatic flow.

Paths that hold only for one machine are not written into the code. Use environment variables, or write them into `~/.config/vidfactory/local.env` (one `NAME=value` per line; environment variables take priority):

| Name | What it is | If not set |
|---|---|---|
| `VF_QWEN3_HOME` | Folder of the local voice-over model (Qwen) and `voices/` | `~/.local/share/vidfactory/qwen3-tts` |
| `VF_BREEZE_HOME` | Folder of the shared Python environment for local voice-over and the transcription model | `~/.local/share/vidfactory/breeze-tts-2` |
| `VF_ACE_HOME` | Install folder of the local music model ACE-Step | `~/.local/share/vidfactory/ace-step` |
| `VF_CLAUDE_BIN`, `VF_CLAUDE_MODEL` | The claude command line and model used for fully automatic rendering | Found on PATH; `opus` |
| `VF_INSIGHT_URL` | Address of the cloud topic desk (useful only with the desk connected; without that part, setting it does nothing) | Not connected |
| `VF_CAPTION_STYLE` | Captions in the fully automatic flow: `plain` makes every line white with a black outline and drops the English sub-caption; `keep` leaves each line's `cap` and `en` as written. A video's own `caption_style` wins | `plain` |
| `VF_NARRATION_PACE` | Narration in the fully automatic flow: `fast` sets fast narration (short pauses, music sections, speech-rate floor in self-review); `keep` leaves the pauses and pace in the script and skips the floor. A video's own `narration_pace` wins | `fast` |
| `VF_VOICE_SPEED` | How much faster the voice reads, 0.5–2.0 (the local preset voice and the official voices; a cloned voice follows its reference recording). A video's own `voice_speed` wins | `1.15` with fast narration, `1.0` with `keep` |

If the person set `VF_QWEN3_HOME` and the folder is not there (most likely an external drive is unplugged), fully automatic rendering does not start this time; it waits for the drive. It does not quietly render with another voice.

Before changing a rule, walk the seven steps to see what it affects, and keep the existing checks. For example: the script writes the facts first, and when images are missing it uses shots that do not need images, so facts are not changed to fit a picture. Self-review rework changes only what was named and keeps the existing base and first-frame image; if the picture changes, the sound effects are laid out again, so other shots do not shift and the sound does not stay on the old beats.

## Working with the other millen skills

millen-vfreel is one of the millen skills. The other two are separate repositories, and installing them is up to you: if they are installed, a video uses them automatically; if not, the video is made as before. `./vf doctor` reports whether each one is installed.

| Skill | Step | What it adds | Without it |
|---|---|---|---|
| millen-plotreel (story structure) | 1 script | Before writing, it picks the closest explainer skeleton from its library (WSJ formula, SCQA, inverted pyramid, misconception first and others) and lays the topic into each beat; the lines are then written beat by beat, each with its source. After writing, its narration check runs: the opening question is answered by the end, a question stays open at least every 8 seconds, and no line runs longer than one breath. The top-level `structure` is written `plotreel:<id> <name>` | Pick the structure yourself from `1-script.md` and `docs/structures.md` |
| millen-tunereel (music) | 5 sound | A version with only narration and sound effects is made first; tunereel picks one existing piece of music (it does not generate music), sets the level, lays it under the video and self-checks. The cue sheet is kept in `episodes/<slug>/music/cue_sheet.json`, and when rework makes the video again, the same cue sheet is laid again automatically. If the chosen song may be used only inside a platform, no music is mixed into the finished video, and the hand-off notes say which song to add when uploading, from which second and how loud | A track generated locally, your own `audio/bgm.*`, or the fallback bed synthesised by the program (see `5-sound.md`) |

- Where they are looked for, in order: the path in `VF_PLOTREEL` / `VF_TUNEREEL`, this repo's `.claude/skills/`, `~/.claude/skills/`, `~/.agents/skills/`, and Claude Code's plugin folder. Set either to `off` to treat it as not installed; `VF_SIBLINGS=off` turns both off.
- tunereel needs a Python with numpy, scipy, librosa and soundfile: its own `.venv` is tried first; otherwise point `VF_TUNEREEL_PY` at one.
- In the fully automatic flow, the model that writes the script gets one more command, `./vf plot <slug> <fit|check|narrate|blindread> …`; the model that picks music gets only `./vf music <slug> <command> …`. Both run only inside the episode's `plot/` or `music/` folder, and no argument can leave the episode folder. "I have the right to use this song" can be switched on only by the person, in tunereel's settings; the model cannot declare it for them.
- When the two sets of rules disagree: for the script, follow `1-script.md` (the four-part shell, a source for every line, the hook); for the music, follow tunereel (which song, how to use it legally, the level). tunereel makes a preview: by its own bottom line, someone must listen from start to finish before publishing.

## Not connected yet (do not pretend it is)

- The cloud topic desk is a separate add-on, not in the default install. Without it, none of these exist: automatic collection of trending stories, automatic angle breakdown, material packs (candidate images, similar images, reference videos), automatic search for tweets and forum posts, scheduled jobs. Write the topic yourself (0-topic.md) and take images yourself from the source pages (2-material.md).
- The 251 visual styles studied were grouped by "what they answer", similar ones merged, and made into the 12 new shots above; some packaging and paper textures were merged into the bases. These shots plus the existing ones make 23. Three theme packs are not connected yet: classical Chinese (shadow puppets, woodblock prints), period (retro, old newspapers) and pixel. Ordinary trending topics rarely need them; connect them when such a topic actually comes up.
- The "social and philosophical analysis of events" skill does not exist yet; 0-topic.md reserves a field for it.
- Real news video clips are not yet used in finished videos; material is images and screenshots. Ask the person before downloading anyone else's video.
- Only vertical video for now. Ask the person before making a landscape version, including making a landscape master first and then a vertical cut.
- The finished video file carries no hidden AI-generated label. The hand-off notes must remind the uploader to tick "content generated by AI" by hand.
- The program screenshots only pages that open without logging in. It cannot capture content that needs a login, such as Twitter search and timelines, Xiaohongshu and Weibo; Reddit blocks the browser the program uses. Screenshots need playwright installed separately (in `requirements-optional.txt`, not installed by default); without it they are skipped. See section 6 of 2-material.md.
- Self-review looks at still frames and a 4-frame "motion strip" per line, plus two numbers the program measures: the longest gap in each line before something new appears (slow push-in does not count), and how much of the area above the captions has content. It does not yet watch the video, and no one has listened to the sound.
