# script.json 字段

`script.json` 放在 `episodes/<slug>/`。新片先运行 `./vf new <slug> --title "标题"`，再改剧本。只出竖屏 1080×1920；画面由代码生成。下面的新增字段按公开版约定写。当前代码对部分新增字段还未完整透传，见文末说明。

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

这个例子展示字段形状；一条可发布的片还要有完整的新闻、分析、升华和回到新闻，并经过事实检查。当前代码能否把这个最小例子从头出片：**没核实**。

## 顶层

| 字段 | 必须 | 用法 |
|---|---|---|
| `slug` | 是 | 本集目录名。建议小写英文、数字和连字符。 |
| `title` | 是 | 发布标题。讲清是谁、什么事；建议 30 字宽内。 |
| `lines` | 是 | 非空旁白数组，见下表。 |
| `lang`、`theme` | 否 | 默认 `zh-CN`、`ink`；旧主题还有 `paper`、`neon`。选了 `base` 后，热点镜头按底座画。 |
| `format` | 否 | 默认 `width:1080`、`height:1920`、`fps:30`。公开版只支持这个竖屏规格。 |
| `base` | 否 | `A`、`B`、`C`、`D`、`E` 五种底座。写剧本那步先不填，排画面时选。不写则走旧画面样式。 |
| `cover` | 否 | 发布封面。`kind` 取 `face`、`versus`、`number`、`post`、`word`；`lines` 是 1–2 行大字。可填 `kicker`、`img`、`img2`、`shot`、`big`、`sign`、`bed`、`fy`、`fy2`。`bed` 取 `bars`、`people`、`grid`。图片路径相对本集 `assets/`。缺项时程序会补，但建议自己检查成图。 |
| `voice` | 否 | 配音参数对象。默认值见本机可用的声音；`provider`、`speaker` 等随供应方变。 |
| `voice_pick` | 否 | 这条片指定的音色名字，优先于本机默认选择。写了但不可用时，自动出片按公开版的声音顺序回退并记录原因。 |
| `voice_report` | 程序写 | 实际配音记录：`选的`、`实际`、`退回原因`。交片说明应照这份记录写。 |
| `music` | 否 | 见下一节。 |
| `description`、`tags` | 否 | 发布说明和标签。`tags` 是字符串数组。 |
| `stop_reason`、`structure`、`hero` | 否 | 一句停留理由、结构名、贯穿画面的具体主角。 |
| `column` | 否 | `假如你是X`、`为什么会这样`、`同题比赛` 或空字符串。 |
| `mechanisms` | 否 | 机制编号数组，如 `M001`。编号必须是 `M` 加三位数字。 |
| `main_claim`、`takeaway` | 否 | 核心主张和观众带走的判断方法。 |
| `sources` | 否 | 来源数组。每项必须有唯一非空 `id`；建议补 `url`、`title`、`org`、`published`、`retrieved`、`locator`。事实 claim 需要真实来源。 |
| `claims` | 否 | 主张数组。每项必须有唯一 `id`、`text`、`kind`、`status`；`sources` 放已声明来源的 ID。`kind` 取 `fact`、`inference`、`analogy`、`hypothesis`、`simulation`；`status` 取 `verified`、`unverified`、`disputed`。可补 `excerpt`、`scope`、`counter`、`formula`。 |
| `assets` | 否 | 素材数组。每项必须有唯一 `id` 和 `path`；可补 `origin`、`author`、`license`、`commercial`（布尔值）、`credit`、`sha256`、`retrieved`。 |

`schema.py` 当前只严格校验表里的一部分字段。`base`、`cover`、`voice_pick`、`voice_report` 在原始 JSON 中给后续步骤读取，但当前 `parse_script` 不保留它们到 `Script` 对象；自动流程能否完整传到渲染：**没核实**。

## `music.mode`

| 值 | 含义 |
|---|---|
| `gen` | 使用本机生成的配乐；要有本机配乐模型和生成曲。 |
| `score` | 程序合成垫乐，零额外模型；公开版的保底选项。 |
| `platform` | 成片不混配乐，上传时自己在平台加。 |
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

`visual` 的公共字段：`type` 用于剧本校验；`tpl` 是渲染器识别的镜头名，通常与 `type` 相同；`ask` 是这句在回答的问题；`heat` 可用 `cold` / `hot`；`bed` 是铺底图片路径或 `people`、`grid`、`bars`、`none`；`band` 是是否压色带。`say`、`sayHl`、`sayAt` 分别是结论大字、强调片段、入场秒数。镜头的 `at` 等时间字段均以本句起点计秒，不填会自动排节奏。图片路径相对本集 `assets/`，必须真实存在。

## 23 种镜头字段

下表列组件自己的字段；`type`、`tpl` 和上面的公共字段也能写。问号表示可省。对象数组里的字段写在花括号里。`NewsPhoto` 是另一个开场入口，不计入这 23 种：写 `component: "newsphoto.NewsPhoto"` 或 `tpl: "Opener"`，用 `src`、`headline`、`kicker?`、`credit`。

| 镜头 `tpl` | 必填字段 | 可选字段 |
|---|---|---|
| `Closeup` | `img` | `source`, `note`, `noteAt`, `fy`, `context`, `mark`, `markAt`, `say`, `sayHl`, `sayAt` |
| `Compare` | `top{title,value,img?}`, `bottom{title,value,img?}` | `sign`, `at` |
| `Slam` | `value` | `unit`, `sub`, `img`, `at`, `stamp`, `context` |
| `Quote` | `name`, `meta`, `quote` | `hl`, `hlAt`, `img`, `note`, `noteAt`, `say`, `sayHl`, `sayAt` |
| `Steps` | `steps[{label,big?,img?}]` | `gap` |
| `Mosaic` | `imgs[]`, `text` | `at` |
| `Timeline` | `events[{date,label,hot?}]` | `title`, `at`, `gap` |
| `Line` | `points[{x,y}]` | `show`, `from`, `title`, `big`, `bigAt`, `dur`, `at`, `stamp`, `stampAt`, `img`, `unit` |
| `Balance` | `left`, `right` | `tilt` (`none`/`left`/`right`), `at`, `say`, `sayHl`, `sayAt` |
| `Dots` | `a{n,label}`, `b{n,label}` | `at` |
| `Bars` | `bars[{label,value}]` | `show`, `from`, `hi`, `line`, `lineLabel`, `title`, `stamp`, `at`, `fmt` (`wanyi`/`raw`) |
| `People` | `people[{name,hot?,pose?}]` | `act` (`stand`/`meet`/`handshake`/`argue`/`leave`/`push`/`win`), `say`, `sayHl`, `sayAt`, `at`, `note`, `noteAt` |
| `Map` | `places[{name,lon,lat,hot?}]` | `route`, `title`, `say`, `sayHl`, `at`, `gap`, `pad`, `sayAt` |
| `Icon` | `icon` | `say`, `sayHl`, `sayAt`, `sub`, `at` |
| `Flow` | `nodes[]` | `cut`, `title`, `say`, `sayHl`, `at`, `gap`, `sayAt` |
| `Sat` | `places[{name,lon,lat,hot?}]` | `route`, `night`, `say`, `sayHl`, `title`, `at`, `gap`, `pad`, `sayAt` |
| `Crowd` | `count` | `hi`, `label`, `unit`, `say`, `sayHl`, `note`, `at`, `sayAt` |
| `BigWord` | `word` | `sub`, `at`, `hl` |
| `Chapter` | `title` | `n`, `sub`, `at` |
| `Sankey` | `total`, `parts[{label,value}]` | `hi`, `unit`, `title`, `say`, `sayHl`, `at`, `sayAt` |
| `Share` | `parts[{label,value}]` | `hi`, `center`, `title`, `say`, `sayHl`, `at`, `unit`, `sayAt` |
| `Rank` | `items[{label,value?}]`, `hi` | `from`, `title`, `say`, `sayHl`, `at`, `sayAt` |
| `Chat` | `msgs[{who,text,me?}]` | `title`, `say`, `sayHl`, `at`, `gap` |

例：`{"type":"Slam","tpl":"Slam","value":"384,400","unit":"公里","sub":"月地平均距离"}`。数字必须在 `claims` 与 `sources` 中找到依据。排画面后运行 `./vf validate <slug>`、`./vf facts <slug>`，再看实际画面。
