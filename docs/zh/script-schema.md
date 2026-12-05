# script.json 字段

`script.json` 放在 `episodes/<slug>/`。新片先运行 `./vf new <slug> --title "标题"`，再改剧本。只出竖屏 1080×1920；画面由代码生成。下面的字段按公开版约定写。`base`、`cover`、`voice_pick`、`voice_report` 四项由后面的步骤直接从文件里读，去向见「顶层」表后的说明。

## 最小例子

```json
{
  "slug": "moon-tidal-lock",
  "title": "月球为什么总用同一面对着地球？",
  "base": "B",
  "cover": {"kind": "word", "lines": ["月球在转", "却不换脸"]},
  "format": {"width": 1080, "height": 1920, "fps": 30},
  "music": {"mode": "score", "bpm": 100},
  "sources": [{"id": "S1", "url": "https://science.nasa.gov/moon/tidal-locking/", "title": "Tidal Locking", "org": "NASA"}],
  "claims": [{"id": "C1", "text": "月球自转一圈的时间与绕地球公转一圈相同", "kind": "fact", "status": "verified", "sources": ["S1"]}],
  "lines": [{"id": "L01", "text": "月球会自转，却总用同一面对着地球。", "visual_prompt": "用两种运动的同步关系开场", "claims": ["C1"], "visual": {"type": "Say", "say": "月球也在转", "ask": "新闻"}}]
}
```

这个例子展示字段形状，已通过解析和引用检查，这只说明字段和引用合法。一条可发布的片还要有完整的新闻、分析、升华和回到新闻，并由作者核对出处。没拿这个只有一句的例子从头出过片。全自动那条路另用一道完整选题，在一份全新克隆里从头跑通过一条；没在 Linux、Windows 上跑过。

## 顶层

| 字段 | 必须 | 用法 |
|---|---|---|
| `slug` | 是 | 本集目录名。建议小写英文、数字和连字符。 |
| `title` | 是 | 发布标题。讲清是谁、什么事；建议 30 字宽内。 |
| `lines` | 是 | 非空旁白数组，见下表。 |
| `lang` | 否 | 这条片的语言：`zh-CN`（默认）、`en`、`ja`。配音读哪种语言、听写按哪种语言核对、一句最多多长、字幕怎么分屏、日文用哪套字体，都跟着它走（规则在 `vidfactory/lang.py`）。旁白、屏幕上的字、封面字都用这种语言写；`structure`、`beat`、`ask`、`bed` 这类填固定选项的格子照旧填中文。 |
| `theme` | 否 | 默认 `ink`；旧主题还有 `paper`、`neon`。选了 `base` 后，热点镜头按底座画。 |
| `format` | 否 | 默认 `width:1080`、`height:1920`、`fps:30`。公开版只支持这个竖屏规格。 |
| `base` | 否 | `A`、`B`、`C`、`D`、`E` 五种底座。写剧本那步先不填，排画面时选。不写则走旧画面样式。 |
| `cover` | 否 | 发布封面。`kind` 取 `face`、`versus`、`number`、`post`、`word`；`lines` 是 1–2 行大字。可填 `kicker`、`img`、`img2`、`shot`、`big`、`sign`、`bed`、`fy`、`fy2`。`bed` 取 `bars`、`people`、`grid`。图片路径相对本集 `assets/`。缺项时程序会补，但建议自己检查成图：`./vf cover <slug>` 单渲一张封面和主页小图，并列出程序查出的毛病。 |
| `voice` | 否 | 配音参数对象。默认值见本机可用的声音；`provider`、`speaker` 等随供应方变。 |
| `voice_pick` | 否 | 这条片指定的音色名字，优先于本机默认选择。写了但不可用时，自动出片按公开版的声音顺序回退并记录原因。 |
| `voice_report` | 程序写 | 实际配音记录：`选的`、`实际`、`退回原因`。交片说明应照这份记录写。 |
| `caption_style`、`narration_pace`、`voice_speed` | 否 | 只对这条片改全自动流程的默认做法（见 SKILL.md 的「默认做法」）。`caption_style`：`plain`（默认；每句都是 `cap: "plain"`，不配英文副字幕）或 `keep`（保留每句自己的 `cap` 和 `en`）。`narration_pace`：`fast`（默认；句间停顿短、配乐按快口播分段、自审查语速下限）或 `keep`（保留这里写的停顿和节奏，不查下限）。`voice_speed`：0.5–2.0，声音读快多少（`fast` 时默认 1.15，`keep` 时默认 1.0）。各自压过机器设置 `VF_CAPTION_STYLE`、`VF_NARRATION_PACE`、`VF_VOICE_SPEED`。 |
| `music` | 否 | 见下一节。 |
| `description`、`tags` | 否 | 发布说明和标签。`tags` 是字符串数组。 |
| `stop_reason`、`structure`、`hero` | 否 | 一句停留理由、结构名（用 millen-plotreel 挑的骨架写 `plotreel:<编号> <名字>`）、贯穿画面的具体主角。 |
| `column` | 否 | `假如你是X`、`为什么会这样`、`同题比赛` 或空字符串。 |
| `mechanisms` | 否 | 机制编号数组，如 `M001`。编号必须是 `M` 加三位数字。 |
| `main_claim`、`takeaway` | 否 | 核心主张和观众带走的判断方法。 |
| `sources` | 否 | 来源数组。每项必须有唯一非空 `id`，程序只强制这一项；`url`、`title`、`org`、`published`、`retrieved`、`locator` 要自己补全。事实 claim 必须挂真实来源，见下面「出处要做到哪一步」。 |
| `claims` | 否 | 主张数组。每项必须有唯一 `id`、`text`、`kind`、`status`；`sources` 放已声明来源的 ID。`kind` 取 `fact`、`inference`、`analogy`、`hypothesis`、`simulation`；`status` 取 `verified`、`unverified`、`disputed`。事实写 `fact`，推断、类比、假设、模拟各标各的，不混写。可补 `excerpt`、`scope`、`counter`、`formula`。 |
| `assets` | 否 | 素材数组。每项必须有唯一 `id` 和 `path`；可补 `origin`、`author`、`license`、`commercial`（布尔值）、`credit`、`sha256`、`retrieved`。要过 `./vf facts` 还得写授权，见下面「出处要做到哪一步」。 |

`schema.py` 当前只严格校验表里的一部分字段。`base`、`cover`、`voice_pick`、`voice_report`、`caption_style`、`narration_pace`、`voice_speed` 不进 `Script` 对象，后面的步骤直接读 `script.json`，每项都有用：

- `base`：排时间轴时读出来交给画面（`vidfactory/timeline.py`）。
- `cover`：打发布包和 `./vf cover <slug>` 读它渲封面，并带上 `base`（`vidfactory/cover.py`、`vidfactory/publish.py`）。
- `voice_pick`：配音前读它定声音（`vidfactory/cli.py` 的 `pick_voice`、`vidfactory/hot/produce.py`）。
- `caption_style`、`narration_pace`、`voice_speed`：自动出片在剧本那步最后读（`vidfactory/hot/produce.py` 里的 `caption_style`、`narration_pace`、`voice_speed`）；单步命令不套用它们。
- `voice_report`：自动出片在剧本那步写；手动配音只在剧本没写声音、本机也没选过默认音色、由程序自动挑时才写。

## 出处要做到哪一步

分两层。第一层程序会查，第二层只能作者自己核对。

**程序查的**（`./vf validate <slug>`、`./vf facts <slug>`，以 `vidfactory/schema.py`、`vidfactory/facts.py` 为准）：

- 编号：`sources`、`claims`、`assets` 里的 `id` 不能重复。
- 引用：claim 引的来源、句子引的 claim 和素材，都必须是顶层声明过的编号。
- 登记状态：`kind` 是 `fact` 的 claim，`status` 必须是 `verified`，`sources` 至少挂一个来源。否则报错。
- 旁白里有阿拉伯数字、这句却没挂 `claims`：只给警告，不拦。
- 素材：每项要有非空 `license`。普通素材还要 `commercial: true`。写了 `usage: "新闻引用"` 的图要有 `origin`（来源页）和 `credit`（署名），过了也会提醒发布前自己判断授权。

**程序不查的**：来源有没有填网址、网页打不打得开、原文是不是真的支持这句台词。`verified` 是作者自己填的，程序照单全收。所以检查通过只说明登记齐了，出处是否真的支持台词，要作者逐条打开来源核对。

怎么标：

- 事实陈述：`kind: "fact"`，登记来源。
- 类比、推断、假设、模拟：分别标 `analogy`、`inference`、`hypothesis`、`simulation`，可以不挂来源，台词里也要说清这是类比或推断。
- 提问、过渡句：可以不挂 claim（`claims: []`）。

因此不是每一句旁白都能追到一个网址；能追到的是每一条事实陈述。

## `music.mode`

| 值 | 含义 |
|---|---|
| `gen` | 使用本机生成的配乐；要有本机配乐模型和生成曲。 |
| `score` | 程序合成垫乐，零额外模型；公开版的保底选项。 |
| `platform` | 成片不混配乐，上传时自己在平台加。 |
| `pick` | 装了配乐技能 millen-tunereel 时：先出不带音乐的，它从现成的音乐里挑一首铺上；点歌单在 `music/cue_sheet.json`，返工重出时自动重铺。公开版自动出片装了它就先走这条。 |
| 不写或空字符串 | 旧模式：优先本集 `audio/bgm.*`，否则程序合成普通垫乐。公开版自动出片会按规格优先本机生成曲，再查自带配乐，最后用 `score`。 |

常用配乐字段：`bpm`（默认 100）、`seed`（默认 0）、`bed_db`（默认 -16）、`duck_db`（默认 -10）、`pause_lift_db`（默认 3）。`gen` 可带 `gen.caption`（英文风格描述）、`gen.tail`、`gen.pick`。`natural`、`pace`、`voice_db` 等是进阶参数，可省略。

## 每句 `lines[]`

| 字段 | 用法 |
|---|---|
| `id` | 可省，自动生成 `L01` 等；建议自己写唯一编号，只用字母、数字、下划线、连字符。 |
| `text` | 必须，非空，最多 **40 个字符**；旧文档写的“最多 24 字”是建议值，不是校验上限。旁白原文也是字幕。 |
| `tts_text` | 可选，给配音读的版本；数字和符号可改成中文读法。 |
| `on_screen`、`visual_prompt` | 可选，屏幕大字和画面意图。没写 `visual_prompt` 会警告。 |
| `broll_keywords`、`data` | 可选，检索词数组和组件数据对象。 |
| `pause_after` | 可选，句末停顿秒数，默认 0.35。 |
| `en`、`emph` | 可选，英文副字幕、唯一强调词。`emph` 必须出现在 `text` 中。 |
| `sfx` | 可选，音效数组；每项至少有 `at`（相对本句秒数）和 `name`。 |
| `beat` | 可选：`hook`、`build`、`drop`、`breath`、`payoff`。`score` 配乐会用。 |
| `silent` | 可选布尔值；无旁白卡的时长由 `pause_after` 决定。 |
| `cap` | 可选：`full`（默认）、`quiet`、`hidden`、`pop`、`plain`。旧文档漏了后两种。 |
| `claims`、`assets` | 可选，引用顶层已声明的 ID 数组，不可重复。 |
| `visual` | 可选对象；有值时必须有字符串 `type`。写剧本时先用 `{"type":"Say","say":"大字","ask":"新闻"}`；排画面时填 `tpl` 和对应镜头字段。 |

`visual` 的公共字段：`type` 用于剧本校验；`tpl` 是渲染器识别的镜头名，通常与 `type` 相同；`ask` 是这句在回答的问题；`heat` 可用 `cold` / `hot`；`bed` 是铺底图片路径或 `people`、`grid`、`bars`、`none`；`band` 是是否压色带。`say`、`sayHl`、`sayAt` 分别是结论大字、强调片段、入场秒数。镜头的 `at` 等时间字段均以本句起点计秒，不填会自动排节奏。图片路径相对本集 `assets/`，必须真实存在。出处网页里的图：`./vf asset page <slug> <网页网址>` 列出页面里的图，`./vf asset grab <slug> <图片网址> --name <英文名>` 把一张下到本集 `assets/素材/`，出处和署名自己登记进顶层 `assets`。出处网页、帖子的截图：`./vf shot <slug>` 截剧本 `sources` 里的网址，加 `--url 网址…` 只截指定的几个（要装 playwright），图存在 `assets/shots/`。

## 23 种镜头字段

下表列组件自己的字段；`type`、`tpl` 和上面的公共字段也能写。问号表示可省。对象数组里的字段写在花括号里。`NewsPhoto` 是另一个开场入口，不计入这 23 种：写 `component: "newsphoto.NewsPhoto"` 或 `tpl: "Opener"`，用 `src`、`headline`、`kicker?`、`credit`。

| 镜头 `tpl` | 必填字段 | 可选字段 |
|---|---|---|
| `Closeup` | `img` | `source`, `note`, `noteAt`, `fy`, `context`, `mark`, `markAt`, `say`, `sayHl`, `sayAt` |
| `Compare` | `top{title,value,img?}`, `bottom{title,value,img?}` | `sign`, `at` |
| `Slam` | `value` | `unit`, `sub`, `img`, `at`, `stamp`, `context` |
| `Quote` | `name`, `meta`, `quote` | `hl`, `hlAt`, `img`, `note`, `noteAt`, `say`, `sayHl`, `sayAt` |
| `Steps` | `steps[{label,big?,img?}]`（最多 3 项） | `gap` |
| `Mosaic` | `imgs[]`（最多 4 张）, `text` | `at` |
| `Timeline` | `events[{date,label,hot?}]`（最多 5 项） | `title`, `at`, `gap` |
| `Line` | `points[{x,y}]` | `show`, `from`, `title`, `big`, `bigAt`, `dur`, `at`, `stamp`, `stampAt`, `img`, `unit` |
| `Balance` | `left`, `right` | `tilt` (`none`/`left`/`right`), `at`, `say`, `sayHl`, `sayAt` |
| `Dots` | `a{n,label}`, `b{n,label}` | `at` |
| `Bars` | `bars[{label,value}]` | `show`, `from`, `hi`, `line`, `lineLabel`, `title`, `stamp`, `at`, `fmt` (`wanyi`/`raw`，默认 `wanyi`，见表后说明) |
| `People` | `people[{name,hot?,pose?}]`（最多 3 个） | `act` (`stand`/`meet`/`handshake`/`argue`/`leave`/`push`/`win`), `say`, `sayHl`, `sayAt`, `at`, `note`, `noteAt` |
| `Map` | `places[{name,lon,lat,hot?}]` | `route`, `title`, `say`, `sayHl`, `at`, `gap`, `pad`, `sayAt` |
| `Icon` | `icon` | `say`, `sayHl`, `sayAt`, `sub`, `at` |
| `Flow` | `nodes[]`（最多 5 环） | `cut`, `title`, `say`, `sayHl`, `at`, `gap`, `sayAt` |
| `Sat` | `places[{name,lon,lat,hot?}]` | `route`, `night`, `say`, `sayHl`, `title`, `at`, `gap`, `pad`, `sayAt` |
| `Crowd` | `count`（最多摆 16000 个小人） | `hi`, `label`, `unit`, `say`, `sayHl`, `note`, `at`, `sayAt` |
| `BigWord` | `word` | `sub`, `at`, `hl` |
| `Chapter` | `title` | `n`, `sub`, `at` |
| `Sankey` | `total`, `parts[{label,value}]`（最多 5 项，见表后说明） | `hi`, `unit`, `title`, `say`, `sayHl`, `at`, `sayAt` |
| `Share` | `parts[{label,value}]`（最多 5 项，见表后说明） | `hi`, `center`, `title`, `say`, `sayHl`, `at`, `unit`, `sayAt` |
| `Rank` | `items[{label,value?}]`（最多 6 行）, `hi` | `from`, `title`, `say`, `sayHl`, `at`, `sayAt` |
| `Chat` | `msgs[{who,text,me?}]`（最多 5 条） | `title`, `say`, `sayHl`, `at`, `gap` |

### 显示上限：超出的部分直接不画

表里写了「最多 N」的，程序只取前 N 项，后面的直接丢掉。`./vf validate` 不报错，也不提醒。上限以源码为准：`vidfactory/visual/remotion/src/shots/` 下的 `shots.tsx`、`routes.tsx`、`routes2.tsx`。

- `Sankey`、`Share`：只画 `parts` 的前 5 项，比例也只按这 5 项的合计算。给 6 个一样大的类别，`Share` 中心会显示 20%，而这一类在全部里只占约 16.7%。所以前 5 项的合计必须就是要展示的总体。超过 5 项时，先把尾部合成一项「其他」，或者换一种镜头。
- `Share` 中心的数：不写 `center` 时，程序按前 5 项的合计重新算百分比；图例照写每项的 `value` 加 `unit`（默认 `%`）。`value` 不是合计 100 的百分数时，两处会对不上，要自己写 `center` 和 `unit`。
- `Sankey` 的 `total` 是原样显示的文字，程序不拿它和 `parts` 对账。
- `Bars`：`fmt` 不写就是 `wanyi`，柱顶的数会除以 10000、留两位小数、后面加「万亿」，等于把 `value` 当成以亿为单位。普通数量或金额请写 `"fmt": "raw"`，照原数显示。
- `Crowd`：最多摆 16000 个小人；大字仍显示原来的 `count`（取整）。
- `Line`、`Bars` 的 `show` 是有意只画前几个，不算截数据。

例：`{"type":"Slam","tpl":"Slam","value":"384,400","unit":"公里","sub":"月地平均距离"}`。数字必须在 `claims` 与 `sources` 中找到依据。写完剧本运行 `./vf scriptlint <slug>`（有错误返回非 0）；排画面后运行 `./vf validate <slug>`、`./vf facts <slug>`，再看实际画面。
