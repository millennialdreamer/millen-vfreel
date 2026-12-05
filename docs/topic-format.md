# How to write 选题.json

Save the file as UTF-8 JSON, then run `./vf hot produce --local <选题.json>` from the repository root. The local entry works to the public version's spec and does not need the topic desk. See `docs/选题示例.json` for an example.

This page has two layers: what the program strictly checks when it reads the file, and what must be ready before handing it to the script writer. Passing the first layer only means the program can start; it does not mean the facts are enough.

## What the program strictly checks on reading

Reading a local topic checks only the items below. If one fails, it errors out and the command returns non-zero. `load_local()` in `vidfactory/hot/produce.py` is authoritative.

| Field | How the program checks it |
|---|---|
| `title` | Required, not empty. A Chinese title that shows the subject and the event at a glance. Used to build the script skeleton; check the facts and revise the title when writing the script. |
| `insight.角度` | At least one angle. Without one, the script cannot start. The script covers only the chosen angle. |
| `id` | ID of this topic, such as `moon-tidal-lock`. English letters, digits, underscores and hyphens only, starting with a letter or digit, at most 128 characters (regex `[A-Za-z0-9][A-Za-z0-9_-]{0,127}`). Anything else errors out. If omitted, the program fills in `t_local_<集名或文件名>` (episode name or file name). |
| `slug` | Optional. If written, only lowercase English letters, digits and hyphens, starting with a lowercase letter or digit, 2–61 characters long (regex `[a-z0-9][a-z0-9-]{1,60}`). |

The local entry does not run the desk's full validation; the program does not block any other field.

## id, episode folder name (slug) and resume

- **Task records are stored by `id`**: progress and the reason for any stop are in `hot/成片/<id>/状态.json`.
- **Give every topic its own unique `id`.** An auto-filled `id` takes only the English letters and digits from the episode name or file name (at most 24); if there are none (for example the file is just `选题.json`), it becomes `t_local_topic`. So two topics with the same file name, or with all-Chinese file names, get the same `id` and are treated as the same topic and continued.
- **`slug` decides where things go**: the script is at `episodes/<slug>/script.json`, the release pack at `dist/<slug>/`. It is decided in this order:
  1. The topic has run before: reuse the `slug` in the task record.
  2. The topic file sets `slug`: use it. If the topic file sits directly in `episodes/<slug>/`, the folder name is the `slug`. The program does not check a `slug` you write for clashes; make sure yourself it does not collide with another episode.
  3. Neither: the program names it `hot<月日>-<id 里前 8 个英文数字>` (month and day, then the first 8 English letters/digits of the `id`; the date is Tokyo time, and a leading `t_` in the `id` does not count). If two different topics get the same name, the later one gets `-` and a 4-character digest appended.
- **Check where it will land first**: `./vf hot produce --local docs/选题示例.json --dry-run`. It only says which topic, which angle and what `slug`, without starting. Then use the `slug` shown to find the script and the render.
- **Running the same topic again resumes**: finished steps are not redone. To redo after changing the script, material or voice, add `--from 步骤`, where the step is one of `剧本` (script), `配音` (voice-over), `画面` (picture), `出片` (render), `自审` (self-review), `打包` (pack); that step and all later ones are redone.
- **`--no-agent`**: the model does not write the script. `episodes/<slug>/script.json` must already exist; it goes straight to voice-over, render and pack. If the script fails the machine checks it stops; the program does not edit the script for you.
- **When it stops**: the terminal says which step stopped and why, and the command returns non-zero. After fixing, rerun the same command; it continues from that step.
- Batch runs: give each piece a different `id`, and preferably its own `slug`.

## What to prepare before handing it to the script writer

The program does not check these, but without them you cannot write a script that holds up.

| Field | Prepare | How to write it, and how the script uses it |
|---|---|---|
| `insight.角度[].观众问题` | Yes | The question viewers ask after seeing the news. Decides what the analysis part must answer. |
| `insight.角度[].钩子` | Yes | Can be used as a reference, but the script's first line must still state the fact first; do not copy an abstract question. |
| `insight.角度[].逻辑链` | Yes | 3–5 short steps. The analysis part reasons along it, checking each step. |
| `insight.角度[].见解` | Yes | The judgement this episode sets out to prove; it is not a verified fact. |
| `insight.角度[].最强反方` | Yes | The strongest objection, which the analysis part answers seriously. |
| `insight.角度[].判错条件` | Yes | What evidence would overturn the insight, so it is not stated as absolute. |
| `insight.角度[].判断方法` | Yes | The reusable way of judging that the takeaway part gives viewers. |
| `insight.角度[].机制` | Yes | The causal mechanism to explain, paired with something visible in daily life. |
| Sources: `insight.一手资料` or `insight.角度[].带网址的陈述` | Yes | Either form; at least include real URLs that support the lines. Each `一手资料` (first-hand sources) item has `编号`, `标题`, `URL`, `定位`, `原句` (see `docs/选题示例.json`). Each `带网址的陈述` (statements with URLs) item has `id`, `陈述`, `kind`, `网址` (array) (see `episodes/demo-costco-hundred-dollars/选题.json`). Facts in the script may only cite checked material. |

The above is **the minimum you can responsibly hand to a script writer**. Do not take "the program did not block it" to mean "the facts are enough".

## Optional fields

| Field | How to use it |
|---|---|
| `lang` | Which language this video's script is written in: `zh-CN` (default), `en`, `ja`. If set, the script-writing model writes in that language, and the top-level `lang` of `script.json` must match it (the fully automatic flow checks this; if they differ, the error is fed back for a rewrite). Fields in `insight` can still be written in Chinese. Rules for each language are in `vidfactory/lang.py`. |
| `angle_choice` | An integer counting from **1**. If omitted or out of range, the program picks the first angle with `可用: true` (usable); if none is usable, the first one. Can be omitted if you write only one angle. |
| `insight.角度[].可用` | For automatic angle choice. Can be omitted if you write only one angle. |
| `insight.角度[].视频结构` | Five-part draft from the breakdown. The script treats it only as material, not something to copy; the script follows the structure in 1-script.md (by default "news → analysis → takeaway → back to the news"). |
| `insight.角度[].三问` | Fill each of `3秒懂` (clear in 3 seconds), `有赌注` (a stake), `一直欠着` (an open loop) with `是` (yes) or `否` (no), to help check the hook. |
| `insight.状态`, `分析时间`, `事件`, `冲突`, `数字反差`, `各方说法` | Background recorded by the desk. The script writer may refer to it; it cannot replace sources. The desk's own full validation also requires these fields and a five-part timeline; the local entry does not run that validation, so all can be left out. |
| `primary_url` | URL of the original report or official page. Used as the source when writing and taking screenshots; with the cloud topic desk connected, also used to find public posts (the public version does not include post finding). |
| `evidence` | Array of extra sources, each with `url`. Still verify each one before writing the script. |
| `title_orig` | Original title. |
| `material` | Can be omitted. Can also be an object or a JSON string; inside it, `原图`, `宽`, `来自`, `检索词`, `说明`, `来源页` of `图片` are used to filter and download images, `分段[].图` links image IDs, and `原文[].url` and `检索词.图` are used to find discussion. A video can be rendered with code-drawn pictures and no images. Do not assume images from the web are cleared for commercial use. |
| `深度` | `快讯` (brief), `分析` (analysis, default), `深挖` (deep dive). Write to about 30–45, 45–75 and 60–90 seconds respectively; if the material does not fill it, write shorter. |
| `深度分析` | Can hold `社会层` (social layer), `哲学层` (philosophical layer), `出处` (source). Only supplies material for the closing takeaway; skip it if there is none, and check sources even when there is content. |

A desk angle may also contain `类别`, `一句答案`, `核心证据`, `引用`, `机检问题`, `提醒`. These are angle-choice and checking records, not facts to read out directly. The same goes for `insight.陈述核对`, `取材` and similar.

## Working without the desk

1. Pick a public, verifiable fact. Open the original source and note the URL, the position on the page, and the original sentence that supports your statement. If it will not open, mark it "没核实" (not verified) and keep it out of factual lines.
2. Write one viewer question, a 3–5 step logic chain, the strongest objection and the conditions that would prove it wrong. Keep inference separate from fact.
3. Put them in `insight.角度[0]` and the sources in `insight.一手资料`. Leave out images and desk-only fields.
4. First add `--dry-run` to see the angle choice and `slug`: `./vf hot produce --local <选题.json> --dry-run`. If it looks right, drop `--dry-run` and run for real.
5. After the script is generated, check `episodes/<slug>/script.json`: every fact must have `claims`, every fact claim must have real `sources`; analogies and inferences are marked as such. You can also run `./vf validate <slug>`, `./vf facts <slug>`, `./vf scriptlint <slug>` (returns non-zero on errors). The program checks only IDs, references and registration status; whether a source really supports a line, open the source and check yourself.

You can also say to Claude Code in the repository folder: `用 millen-vfreel 做一条片：<题目或公开网址>。请先核对一手来源，按 docs/topic-format.md 写选题.json，再运行本地出片。找不到出处的事实不要写。` (Use millen-vfreel to make a video: <topic or public URL>. First check the first-hand sources, write 选题.json following docs/topic-format.md, then run the local render. Do not write any fact you cannot find a source for.)

The two routes need different things:

- The model writes the script (default): needs the `claude` command line installed on this machine. Writing, laying out shots and reviewing the video all rely on it.
- You write the script yourself (add `--no-agent`): `claude` is not called. First put `script.json` in `episodes/<slug>/` (fields in `docs/script-schema.md`); the program goes straight to voice-over, render and pack. Check images and measurements are still produced for a person to look at.

How far it has been run: the fully automatic route ran one video end to end in a fresh clone. That video is 42 seconds, took about an hour, with 4 reviewer passes and 3 rounds of rework, and the hand-off notes still listed a few picture details that were not fixed. It has not been run on Linux or Windows.
