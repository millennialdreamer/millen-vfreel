<p align="center"><img src="docs/media/cover.png" alt="millen-vfreel：一句话热点，一条带出处的竖屏解说片" width="880"></p>

<p align="center"><a href="README.md">English</a> · <b>中文</b> · <a href="README.ja.md">日本語</a></p>

# millen-vfreel

**一句话热点 → 一条 30–90 秒竖屏解说片。画面全是代码画的；事实句都登记出处，没登记的过不了检查。**

[![CI](https://github.com/millennialdreamer/millen-vfreel/actions/workflows/ci.yml/badge.svg)](https://github.com/millennialdreamer/millen-vfreel/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![Node.js 20+](https://img.shields.io/badge/Node.js-20%2B-339933.svg)](https://nodejs.org/)
[![Claude Code Skill](https://img.shields.io/badge/Claude%20Code-Skill-D97757.svg)](.claude/skills/millen-vfreel/zh/SKILL.zh.md)

<table align="center">
<tr>
<td align="center"><img src="docs/media/demo-zh.gif" alt="中文示例片的开头" width="250"><br><sub><b>中文</b> · 公司年报里的数字<br>底座：财经报纸</sub></td>
<td align="center"><img src="docs/media/demo-en.gif" alt="英文示例片的开头" width="250"><br><sub><b>English</b> · 一篇论文，全片不用图<br>底座：瑞士网格</sub></td>
<td align="center"><img src="docs/media/demo-ja.gif" alt="日文示例片的开头" width="250"><br><sub><b>日本語</b> · NASA 页面的照片<br>底座：调查档案（图片来源：NASA）</sub></td>
</tr>
</table>

<p align="center"><sub>仓库自带的三条示例片的开头：现成剧本直接配音、渲染，不调用模型。动图没有声音。</sub></p>

- **给它什么**：一个题目、一个新闻网址，或者一篇写好的稿子。
- **拿到什么**：`dist/<集名>/` 里一个发布包——1080×1920 成片、封面、字幕、出处清单、发布文案。上传由你手动做。
- **它是什么**：一个 Claude Code 技能（技能名 `millen-vfreel`）加一条命令行流水线（命令 `./vf`）。你只定三件事：做哪个题、从哪个角度讲、讲多深。

## 几分钟出第一条示例片

```bash
git clone https://github.com/millennialdreamer/millen-vfreel.git
cd millen-vfreel
./setup.sh
./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent
```

最后一条命令拿仓库自带的剧本直接配音、渲染、打包，不调用任何模型，示例目录会先拷一份到 `episodes/demo-costco-hundred-dollars-run/` 再做，仓库自带的文件不动，成片在 `dist/demo-costco-hundred-dollars-run/`。在一台 Apple 芯片的 Mac 上实测：装环境约 1 分钟（另加下载约 100MB 的渲染用浏览器，看网速），出这条示例片约 3 分钟。

仓库带三条示例，语言、素材、底座各不一样，都是同一条命令，换个目录名：

| 示例 | 语言 | 素材 | 底座 | 命令里的目录名 |
|---|---|---|---|---|
| 开市客年报：利润薄就一定便宜吗 | 中文 | 公司年报里的数字 | E 财经报纸 | `demo-costco-hundred-dollars` |
| Why can Transformer attention run in parallel? | 英文 | 一篇论文，全片不用图 | B 瑞士网格 | `demo-en-transformer-attention` |
| 月はいつも同じ面。それでも自転しているのはなぜ？ | 日文 | NASA 页面的三张照片 | A 调查档案 | `demo-ja-moon-tidal-lock` |

英文、日文片的声音要先装下面的本机声音（没装时退到系统朗读里那种语言的嗓子，只够试跑）。

**推荐接着装免费的本机声音**（Apple 芯片的 Mac）：

```bash
./setup-voice.sh
```

一条命令装好开源配音模型 Qwen3-TTS（Apache-2.0）：下载约 4.5GB，装完自动试读三句。实测在一份全新克隆里从头装到试读完约 10 分钟（下载速度约 7MB/秒时）。之后出片默认用它自带的预置音色 `ryan`，不用密钥，出片时不联网。不装也能跑，用的是系统朗读，只够试跑。别的系统，或者想要抖音上常听到的那批解说声，用付费官方音色：一条片约一毛钱，放好密钥就能直接用，见下面「配音」一节。

先装好这几样：

| 系统 | 要装的 | 状态 |
|---|---|---|
| macOS | `brew install python@3.12 node ffmpeg` | 实测跑通。Apple 芯片的 Mac 推荐再跑 `./setup-voice.sh` 装免费的本机声音；没配任何声音时用系统自带的 `say` 朗读（只够试跑） |
| Ubuntu / Debian | Python 3.11+、Node.js 20+（系统源里的版本可能太旧，用 NodeSource 或 nvm）、`sudo apt install ffmpeg espeak-ng fonts-noto-cjk` | 2026-12-01 在全新的 Ubuntu 24.04 云端机器上从零安装、把三条示例片各出了一遍（`.github/workflows/smoke.yml`，要再验时在 Actions 里手动点）。本机开源声音在 Linux 上装不了，正式出片用付费官方音色；`espeak-ng` 是零配置试跑的声音，没有它又没配别的声音时程序会停下说明 |
| Windows | 原生不支持（入口是 shell 脚本）。用 WSL2（Windows 自带的 Linux），在里面按 Ubuntu 那行装；渲染用的浏览器还要几样系统库，清单在 `.github/workflows/smoke.yml` 的 Windows 那段 | 2026-12-01 在全新的 Windows 云端机器的 WSL（Ubuntu 24.04）里从零安装、出了一条中文示例片 |

装完跑 `./vf doctor`，它会列出必需的齐不齐、现在出片会用哪个声音、哪些可选的没装。

> **关于 Remotion 的许可**：画面用 [Remotion](https://www.remotion.dev/) 渲染，`./setup.sh` 会安装它。Remotion 不是 Apache-2.0：个人（含商用）和 3 人及以下的营利组织可免费使用，更大的组织要买 Company License。开跑前请看[锁定版本的许可原文](https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md)。

然后做你自己的片。在仓库目录打开 Claude Code，说：

> 用 millen-vfreel 做一条片：<题目或新闻网址>

## 一条片怎么做出来

![七步流程](docs/media/pipeline.png)

发布包在 `dist/<集名>/`：成片、封面、字幕、出处清单（`sources.md`）、发布文案。出处清单由 `./vf facts` 生成，改了稿要重跑。

## 它不会假装通过

![一次真实的全自动运行](docs/media/review.png)

上面是一次真实的全自动运行（从全新克隆开始，一条 42 秒的片，约一小时）。看片的模型每轮把成片抽成几十张图逐张看，程序同时量「画面空不空、多久才有新东西」。四轮之后毛病没有清零，流水线就把剩下的逐条写进交片说明，而不是报一句「已通过」。

所以：**它不保证一次出精品。交片前你要自己看一遍、听一遍。**

## 和常见自动短视频工具的差别

- **事实句要登记出处。** 剧本里每条事实陈述挂一个来源；类比、推断、提问分别标明。`./vf facts` 检查的是「挂没挂、登没登记」，**不会替你打开原文核对**——出处是否真的支持这句话，要写稿的人（或模型）对着原文看。
- **画面是代码画的。** 数字、图表、时间线、地图、小人、文字动效都由 Remotion 渲染；不调用 AI 生图、AI 生视频。新闻原图、网页和帖子截图只当有出处的素材用。
- **一条片只用一套视觉底座。** 五套底座各自固定颜色、字体、原件摆法和强调方式，一条片里风格不乱跳。
- **动作跟着旁白走。** 先配音拿到每句的真实时长，再据此排画面和字幕；关键词念到时出大字、标记或转场。
- **自审留痕。** 抽首帧、封面、每句画面和动作条，查空屏、压字、画面和旁白对不对得上；改不完的原样写出来。

## 三种入口

| 入口 | 怎么用 | 适合谁 |
|---|---|---|
| 在 Claude Code 里说一句话 | 在仓库目录说「用 millen-vfreel 做一条片：<题目或新闻网址>」 | 想边做边商量角度和深度 |
| 一条命令全自动 | `./vf hot produce --local <选题.json>`。写稿、排画面、看片三步调用本机的 `claude` 命令行。加 `--no-agent` 不调用模型，要求 `episodes/<集名>/script.json` 已经写好 | 已有选题文件或写好的剧本 |
| 手动一步步来 | `./vf new <集名> --title "标题"` → 填 `script.json`（含顶层 `base` 和每句 `visual`）→ `./vf validate <集名>` → `./vf scriptlint <集名>` → `./vf facts <集名>` → `./vf tts <集名>` → `./vf visuals <集名>` → `./vf mux <集名>` → `./vf qa <集名>` → `./vf publish <集名>` | 想逐步检查、自己排镜头 |

- `选题.json` 可以自己写，也可以让 Claude 写，格式见 [docs/zh/选题格式.md](docs/zh/选题格式.md)，底稿见 [docs/选题示例.json](docs/选题示例.json)。
- 全自动命令重跑同一道题是**断点续跑**，做完的步骤不重做。改了稿子、素材或声音想重做，加 `--from 剧本`（或 `配音`、`画面`、`出片`、`自审`、`打包`；英文名 `script`、`voice`、`shots`、`render`、`review`、`pack` 也认）。卡住时终端会说卡在哪一步、为什么，命令返回非 0。
- 技能不用另装：它就在克隆目录的 `.claude/skills/millen-vfreel/` 里，在克隆目录里打开 Claude Code 就能用。在别处装成插件（比如从 [millen-reels](https://github.com/millennialdreamer/millen-reels) 装）只会让智能体叫你回到克隆目录，因为程序在这里。
- 想自己写每集的 React 场景而不用现成镜头：`./vf tts` 之后跑 `./vf scaffold <集名>`，填好生成的组件再渲。

<p align="center"><img src="docs/media/demo-auto.gif" alt="全自动出的一条片的开头" width="220"><br><sub>全自动真跑出的一条中文片的开头：模型写稿、排画面、看片返工（图片来源：NASA）</sub></p>

哪些会联网：装环境时下载依赖和浏览器；装本机声音时从 Hugging Face 下载模型；全自动的三步会调用你本机登录的 Claude；配了官方音色时调用对应服务商的接口；找图、截图时访问你给的出处网址（只访问公网地址）。本机声音和系统朗读在出片时都不联网，所以 `--no-agent` 加这两种声音，出片过程不联网。

## 配音：免费的本机声音，或者便宜的官方音色

程序按固定顺序找第一个能用的声音，并把「选的是谁、实际用的是谁、为什么退回」记进剧本的 `voice_report`，交片时看得到。

| 路线 | 需要什么 | 费用 | 说明 |
|---|---|---|---|
| **本机开源声音（推荐）** | Apple 芯片的 Mac。`./setup-voice.sh` 一条命令装好 Qwen3-TTS（MLX 版，Apache-2.0）和听写核对用的模型，下载约 4.5GB | 免费。不用密钥，出片时不联网 | 自带 7 个预置音色，默认 `ryan`；`.venv/bin/python tools/voices.py use <名字>` 换。安装脚本在一份全新克隆里从头真跑过一遍，只在一台机器上验证过。见 [本机开源声音](.claude/skills/millen-vfreel/zh/声音/本机开源声音.md) |
| 付费官方音色 | 任何系统都行。火山引擎或微软的账号和密钥；密钥放自己电脑的配置目录，不进仓库。放好后 `.venv/bin/python tools/voices.py use <名字>`，以后出片直接用 | 很便宜：火山引擎新版 3 元/万字，一条片约 300 字、约一毛钱，试用期送 2 万字；微软免费档每月 50 万字符。火山引擎老版 5.5 元/千次（其中不在赠送名单的音色转正式版后要另付 1000 元/音色/月，选音色时避开就行）。以服务商当前控制台为准 | 抖音、剪映上常听到的 21 个解说音色，开通步骤和每个多少钱见 [官方音色与费用](.claude/skills/millen-vfreel/zh/声音/怎么开通和付费.md)。接口按官方文档实现并有测试，**没用真实密钥调用过** |
| 自己的声音 | 上面的本机模型加一个复刻版模型（`./setup-voice.sh --clone`），再放一段自己的录音或已获授权的录音 | 免费 | 见 [用自己的本机声音](.claude/skills/millen-vfreel/zh/声音/用自己的本机声音.md) |
| 系统朗读 | macOS 自带 `say`；Linux 装 `espeak-ng` | 免费 | 只够试跑，念得慢：同一条日文示例，用 `espeak-ng` 是 107 秒，用本机预置音色是 63 秒 |

只用自己的声音，或你有明确授权的声音。模型的开源许可不等于你有权模仿某个人的声音。

## 和 millen-plotreel、millen-tunereel 一起用

millen-vfreel 是 [millen-reels](https://github.com/millennialdreamer/millen-reels) 合集三个技能里的一个。另外两个装了就自动接上，没装什么都不变。`./vf doctor` 会说找到了哪个。

- **[millen-plotreel](https://github.com/millennialdreamer/millen-plotreel)**（故事骨架）：写稿前挑最贴的解说骨架（华尔街日报体、SCQA、倒金字塔等），按选题把每一拍排好；写完用它的规则查口播，保证开头的问题结尾答上、每 8 秒内都有问题悬着。
- **[millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)**（配乐）：先出不带音乐的一版，tunereel 从现成的音乐里挑一首、定音量、铺上、自查；返工时按同一份点歌单重铺。只能在平台站内用的歌不混进成片，交片说明写清上传时加哪首、从第几秒起、多大声。

细节见技能页「和合集里另外两个技能一起用」一节。

## 配乐

装了 millen-tunereel 就先由它挑（见上一节）。没装时按可用项依次选：本机 ACE-Step 生成曲 → 你放进该集目录的 `audio/bgm.*` → 程序合成的垫乐。本机配乐模型跑不起来时程序重试一次，仍不行就退回垫乐并在交片说明里写明原因。也可以设 `music.mode = "platform"`，成片不带配乐，发布时在平台里加。

## 五套底座，23 种镜头

![同一句旁白，五套底座](docs/media/bases.jpg)

| 底座 | 视觉特点 | 适合回答的问题 |
|---|---|---|
| A 调查档案 | 近黑底、黑白原件、红色标注 | 这件事到底是不是真的？ |
| B 瑞士网格 | 白底、黑字、克莱因蓝、大字留白 | 这是什么？数字有多大？ |
| C 构成蒙太奇 | 米纸、黑红配色、网点照片、斜带大字 | 为什么闹成这样？ |
| D 白纸线稿 | 暖白纸、细黑线、一点橙色 | 它怎么运作？ |
| E 财经报纸 | 粉纸、宋体标题、细线图表和出处 | 钱怎么流？数据怎么变？ |

23 种镜头：原件特写、原话、大数字、对比、三步、拼贴墙、时间线、折线图、天平、点阵、柱状图、小人场景、地图、图标、机制链、卫星地图、人群大场面、资金分流、占比环、排名、聊天记录、重音字、换段卡。新闻照片是开场镜头，另算。每种镜头的字段见 [docs/zh/script-schema.md](docs/zh/script-schema.md)。

## 本机配置

写进 `~/.config/vidfactory/local.env`，每行一个 `名称=值`；环境变量优先。

| 名称 | 用途 | 默认值 |
|---|---|---|
| `VF_QWEN3_HOME` | 本机配音模型和声音目录 | `~/.local/share/vidfactory/qwen3-tts` |
| `VF_BREEZE_HOME` | 配音共用的 Python 环境和听写模型目录 | `~/.local/share/vidfactory/breeze-tts-2` |
| `VF_ACE_HOME` | ACE-Step 配乐模型目录 | `~/.local/share/vidfactory/ace-step` |
| `VF_CLAUDE_BIN` | claude 命令行的位置 | 从 PATH 里找 |
| `VF_CLAUDE_MODEL` | 全自动时用的模型 | `opus` |
| `VF_PRODUCE_AGENT` | 把写稿工具换成你自己的（一个 Python 文件的路径） | 用 claude 命令行 |
| `VF_INSIGHT_URL` | 可选的云端选题工作台地址（公开版不带这部分） | 不连接 |
| `VF_UI_LANG` | 程序提示和 `./vf new` 新建剧本用的语言：`en` 或 `zh` | 系统语言是中文就用中文，否则英文 |
| `VF_CAPTION_STYLE` | 自动出片的字幕：`plain`（白字黑边，不配英文副字幕）或 `keep`（每句自己的样式）。片子 `script.json` 里的 `caption_style` 优先 | `plain` |
| `VF_NARRATION_PACE` | 自动出片的口播：`fast` 或 `keep`（保留剧本里写的停顿和节奏）。片子的 `narration_pace` 优先 | `fast` |
| `VF_VOICE_SPEED` | 声音提速倍数，0.5–2.0。片子的 `voice_speed` 优先 | `1.15`（`keep` 时 `1.0`） |
| `VF_PYTHON` | `./vf` 用哪个 Python（只认环境变量，不读 `local.env`） | `./setup.sh` 建的 `.venv/bin/python` |

## 安全上要知道的

全自动时，写稿和看片的模型会读到外面的网页、帖子和图片说明，里面可能藏着冲它来的指令。所以它被限制成：只能读这个仓库，只能写当前这一集的目录，只能跑 `./vf` 的 7 条指定子命令（校验、查出处、截图、取图、看封面）；没有 Python、没有任意命令、没有上网工具。配音密钥不带进它的进程；你自己的 Claude Code 设置（`~/.claude/settings.json` 里的放行规则、钩子）这几步不加载（`--setting-sources project`）。找图和截图只访问公网地址。

这挡得住的是「网页里一句话就让模型在你电脑上乱跑」这一类；挡不住的是你自己把不可信的 `选题.json`、剧本或集目录直接喂给它。别人给的题包先看一眼再跑。报告漏洞见 [SECURITY.md](docs/zh/SECURITY.zh.md)。

## 常见问题

**没有任何密钥，能出片吗？** 能。Apple 芯片的 Mac 跑 `./setup-voice.sh` 装免费的本机声音，不用密钥。别的系统先用系统朗读试跑（macOS 的 `say`，Linux 的 `espeak-ng`），正式出片花约一毛钱一条用官方音色。一个能用的声音都没有时，程序会停下并列出几条路。

**`./setup.sh` 停在「下载渲染用的浏览器」？** 画面由一个无界面浏览器渲染，第一次要下约 100MB。只是这一步失败的话单独重试：`cd vidfactory/visual/remotion && npx remotion browser ensure`。重跑整个 `./setup.sh` 会重装 Node 依赖，浏览器也会重下。

**全自动要多久、花多少？** 实测一条 42 秒的片约一小时，其中大半是模型看片和返工。费用是你本机 Claude 账号的用量，没有单独计过。

**改了稿子，重跑怎么还是旧片？** 同一道题重跑是续跑。加 `--from 剧本`（或你改动影响到的那一步）重做。

**网页打不开、要登录、弹验证码？** 跳过那个来源。不登录、不绕验证。找不到可公开访问的来源，就把那条事实删掉或交给人确认。

**新闻图片能直接用吗？** 剧本里把这类图登记成「新闻引用」只是内部的用途标签，**不代表你已经获得授权**。优先用自己的图、明确公有领域或许可允许的图；别人的新闻照片是否属于合理引用要逐案判断，拿不准就不用。商用、广告、客户项目先确认权利。

**成片会自动加 AI 标识吗？** 不会。millen-vfreel 不写入任何 AI 标识或元数据。发布前按所在地法规和平台当前规则判断并主动声明，使用平台提供的标识功能；不要删除、遮挡或篡改已有标识。用了 AI 配音、AI 配乐或 AI 写稿时尤其要查。

**能做英文、日文片吗？** 能。全自动：`选题.json` 顶层写 `"lang": "en"` 或 `"ja"`，模型就用那种语言写稿。自己写稿：`script.json` 顶层写同样的 `lang`，旁白、屏幕上的字、封面字都用那种语言。仓库带的 `demo-en-transformer-attention`、`demo-ja-moon-tidal-lock` 可以照着改。声音用本机开源模型里那种语言的说话人（英文 `ryan`、日文 `ono_anna`）。每种语言的规矩（念多快、一句多长、钩子和说教的词）收在语言包 `vidfactory/lang.py` 一处，数字是按实跑定的起步值。

**会自动发布吗？** 不会。只在本地打包，上传由你手动做。

**只有竖屏吗？** 是。1080×1920，30fps。

**自审是不是已经替我看过成片？** 自审看的是抽出来的静帧、每句的动作条和程序量的数，不是完整的视频理解；声音没有人耳听过。`--no-agent` 时连模型看片都没有，只把检查图出好留给你。

## 老实话

- 全自动命令（模型写稿、看片）在全新导出的仓库里从头跑通过中文、英文、日文各一条（macOS）。Linux 和 Windows（WSL）的线上自检跑的是不调模型的示例出片。
- 火山引擎和微软的配音接口按官方文档实现并有测试，但没用真实密钥调用过。
- 本机配音模型的安装步骤只在一台机器上验证过。
- 公开版不带「按题目自动找图、找帖」的功能：有出处网址时模型可以用 `./vf asset page` / `./vf asset grab` 从出处页面取图，取不到就用图标、小人、图表和文字版式。
- 中文是主场，调得最多。英文、日文全自动各实跑过一条（各约 45–60 分钟）；外语配音还没有人耳听过。日文的听写核对把原句当提示，汉字读错不一定听得出来，可能读错的句子会列进交片说明的「读音待听」。
- 日文片的字用系统自带的日文字体（macOS 的 Hiragino）。Linux 和 WSL 里要装 Noto Sans CJK JP（Ubuntu：`sudo apt install fonts-noto-cjk`），不然汉字会是简体中文的字形；线上自检装了它，出来的是日文字形。
- 看片返工会「按下葫芦浮起瓢」：修了一处可能冒出另一处，四轮封顶，剩下的写进交片说明。

## 不做什么

- 不自动发布到任何平台。
- 不登录网站，不绕过验证码、登录墙或平台风控。
- 不克隆他人声音。
- 不替你判断版权和肖像权。

## 许可和第三方声明

本项目自己的代码和文档按 Apache-2.0 发布，见 [LICENSE](LICENSE)。随源码带的字体（SIL OFL 1.1）、第三方小人动画引擎（MIT）、NASA 底图和日文示例片用的三张 NASA 照片不在 Apache-2.0 的范围内，见 [NOTICE](NOTICE)。依赖、可选模型、声音服务各有各的许可或条款，清单见 [THIRD_PARTY.md](docs/zh/THIRD_PARTY.zh.md)；其中 Remotion 的许可见上面「几分钟出第一条示例片」里的说明。使用责任见 [免责声明](docs/zh/免责声明.md)。

## 路线图

- 在真人用的 Linux、Windows 电脑上走一遍安装（线上自检用的是全新的云端机器）。
- 用真密钥把火山引擎、微软两家配音接口调通一遍。
- 本机配音模型的跨机器安装脚本。
- 按题目找图的公开实现。
- 每套底座、每种镜头的可查看示例。
- 横屏版。

## 相关文档

- [选题文件格式](docs/zh/选题格式.md) · [剧本字段](docs/zh/script-schema.md)
- [九页制作规矩（技能页）](.claude/skills/millen-vfreel/zh/SKILL.zh.md)
- [配音与声音配置](.claude/skills/millen-vfreel/zh/5-声音.md) · [素材筛选规矩](.claude/skills/millen-vfreel/zh/2-素材.md)
- [更新记录](docs/zh/CHANGELOG.zh.md) · [参与贡献](docs/zh/CONTRIBUTING.zh.md) · [安全](docs/zh/SECURITY.zh.md)

<!-- more-from-author:start -->

## 觉得有用

给 [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel) 点个 ⭐，别人才搜得到它。有问题、想法，或者用它做了什么，欢迎[发个讨论](https://github.com/millennialdreamer/millen-vfreel/discussions)。

同一作者的其他项目：

- [millen-prism](https://github.com/millennialdreamer/millen-prism): 按收藏率而不是点赞给小红书、B站、抖音内容排序
- [millen-cheaplane](https://github.com/millennialdreamer/millen-cheaplane): MCP 服务：把杂活交给便宜模型，省下主力模型的额度
- [millen-reels](https://github.com/millennialdreamer/millen-reels): 三个技能合起来做一条解说短片：结构、画面、配乐
- [millen-plotreel](https://github.com/millennialdreamer/millen-plotreel): 一句想法排成故事结构，逐句写口播
- [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel): 给视频挑一首现成的配乐并铺好
- [millen-mirage](https://github.com/millennialdreamer/millen-mirage): 浏览器自动化被限流时提前知道，别等到封号
- [millen-projtree](https://github.com/millennialdreamer/millen-projtree): 把团队、目标、项目拆成树，每个节点回答同样几个问题

<!-- more-from-author:end -->
