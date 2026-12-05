# 更新记录

## v0.2.0

- 作者自己的偏好不再写成规矩。SKILL.md 的「全账号固定不变的」改成「默认做法（改掉它们，变成你自己的）」：每条默认（白字黑边整段字幕、第一句就是新闻、新闻 → 分析 → 升华 → 回到新闻、快口播、声音顺序、配乐顺序）都写了一句为什么这样起步合理、在哪改。抖音、剪映和一条片的价格当作事实写，不再当成唯一目标。`口味档案.example.md` 和 `本机.example.md` 示范了怎么改掉每条默认。中文、日文同步。
- 新设置，默认都是现在的行为：单条片在 `script.json` 里设 `caption_style`（`plain` / `keep`）、`narration_pace`（`fast` / `keep`）和 `voice_speed`（0.5–2.0）；整台机器设 `VF_CAPTION_STYLE`、`VF_NARRATION_PACE`、`VF_VOICE_SPEED`（环境变量或 `~/.config/vidfactory/local.env`）。`narration_pace: "keep"` 时，自审不再套用快口播的语速下限。什么都不设就什么都不变。
- SKILL.md 开头加了「方法（手做或用任何工具都行）」：让这类片子管用的六条规矩，不用这套工具也能照做。
- 技能说明收窄了（热点新闻或文章 → 竖屏代码动画讲解短片），讲故事结构和剪辑指向 millen-plotreel，配乐指向 millen-tunereel。
- `./vf cover`、`shot`、`plot`、`music`、`asset` 以及其它带 slug 的命令，这一集不存在时现在直接说明白、返回 1，不再甩出 traceback（也不再留下一个空的集目录）。
- 英文界面里原来是中文的提示改走界面语言：本机配音模型的安装报错和进度行、出图服务的报错、`./vf hot produce` 里选题和剧本语言不一致的提示、plotreel 检查的说明。
- 全自动写稿的模型现在也会被要求读 `local.md` 和 `taste.md`，平台配乐的提示也不再默认是抖音。

- `docs/structures.md`（三种语言）推荐了约 20 个并不存在的镜头名（`LongTimeline`、`ArgumentMap`、`ExperimentBoard`……），都换成了最接近的真镜头；加了测试，这几页写的镜头名必须真有。
- `./vf new` 的骨架不再原样就能过检查：主张是 `unverified`，`./vf facts` 现在不认 `example.com` / `example.org` / `example.net` 的来源和不存在的素材文件。骨架改成现在的写法：顶层 `base` 加 `visual.tpl`（原来是旧的 `"visual": {"type": "CausalChain"}`）。`./vf validate` 报底座而不是旧的主题。
- 全自动时，几步 `claude` 只加载项目设置（`--setting-sources project`）：你自己的 `~/.claude/settings.json`（放行规则、钩子）不再作用于它们。README 写明了。
- `./vf hot produce` 原来只有中文的提示（卡住的原因、找不到 `claude`、选题文件不对、配乐退路……）跟 `VF_UI_LANG` 走。`--no-agent` 不带 `--local` 时直接说要 `--local`，不再先打一句声音退路。
- `./vf scriptlint` 不再拿新片和自带的 `demo-*` 示例比，比的是 `base` 而不是旧的 `theme`。
- README：本机配置表加了 `VF_UI_LANG` 和 `VF_PYTHON`；Node.js 最低写成 20（18 已停止维护），`./setup.sh` 和 `./vf doctor` 也按 20 查。`./vf doctor` 指向 README 里真有的一节。
- 封面页写明两种主页小图文件名：英文界面 `cover_thumb.jpg`，中文界面 `cover_主页小图.jpg`。
- `./setup.sh`：浏览器没下下来时，提示单独重试这一步（整个重跑会重装 Node 依赖，浏览器就放在里面）。
- 默认值去掉个人痕迹：热点片的日期按本机时区记（原来写死东京），取图的 User-Agent 改成 `millen-vfreel`，工具说明不再描述私人环境。

## v0.1.3

- 分步命令也会说英文了：`./vf new`、`validate`、`scriptlint`、`facts`、`tts`、`visuals`、`mux`、`qa`、`publish`，各家配音和小工具，在 `VF_UI_LANG=en`（或系统语言不是中文）时打英文。`./vf new` 在英文界面下写英文占位句和 `"lang": "en"`，封面小图叫 `cover_thumb.jpg`。结构名、深度档和文件名是数据，不翻。
- `./vf hot produce` 最后一行（做完、卡住、会做什么）也有英文；`--dry-run` 不再拷贝自带示例。
- millen-plotreel、millen-tunereel 装在自定义的 `CLAUDE_CONFIG_DIR` 下也找得到。
- 说明书：自带示例的成片在 `dist/demo-costco-hundred-dollars-run/`（原来漏写了 `-run`）；`--from` 写英文步骤名；写明技能就在克隆目录里，不用另装。

## v0.1.2

- Python 3.11 能用了：`vidfactory/assets.py` 里有一处 f-string 用了只有 Python 3.12 才认的写法，3.11 上所有命令都报错，而说明书写的是 3.11 起都能用。自动测试现在也在 Python 3.11 上跑。
- 配音模型目录不在时的提示也有英文了。

## v0.1.1

- 程序会说英文了：`./setup.sh`、`./setup-voice.sh`、`./vf doctor`、`--help`、进度和常见报错跟 `VF_UI_LANG` 走（`zh` 或 `en`，写在环境变量或 `~/.config/vidfactory/local.env`）；没写时，系统语言是中文才用中文。`./vf hot produce --from` 也认英文步骤名。
- 本机默认声音不再把名字写死在代码里：在 `~/.config/vidfactory/local.env` 写 `VF_LOCAL_VOICE=<名字>`；没写就悄悄跳过这一步。
- 跑仓库自带的示例不再改仓库里的文件：`./vf hot produce` 先拷一份到 `episodes/<名字>-run/` 再做。
- `.gitignore` 在技能的每种语言目录里都挡住 `local.md`、`taste.md`（和中文名的两份）。
- 当 Claude Code 插件装时，技能会发现自己不在克隆下来的仓库里，提醒用户去克隆，不在插件缓存里跑安装。
- 说明书：语言那段照现在的情况写（英文为准；英文、日文全自动各做过一条），英文页不再错标「(Chinese)」。
- 第一帧说清是哪件事：第一句从第二拍站稳的那一刻开演（`picture.lead_in`、`visual.pre`），第 0 帧就有主体和说明，后面的拍照样进来；满屏新闻原图不变。
- 重音字镜头（`BigWord`）分三拍：先砸词，第二拍出小字，第三拍一条强调色从词底下扫过，长句子不再好几秒不动。
- millen-plotreel 按这一集的语言跑，稿子还没写时读选题的 `lang`，口播检查也一样；以前英文片按中文的规矩查。
- 自审不再把深底封面报成「底座串色」：封面一律深底白字是定好的。
- 和 millen-tunereel 的交接：自查结果读它的 `machine` 那块，字段名不跟着界面语言变（老版本 tunereel 的文件照样认），没量出来的硬伤项也写进日志；只能在平台站内加的歌由它写 `music/platform_music.json`，成片不混音乐，交片说明写清加哪首、从第几秒起、多大声、平台没有时换哪首。

## v0.1.0

- 名字定为 millen-vfreel。英文为准：技能页、字段文档、说明书都以英文为准，中文（`zh/`）、日文（`ja/`）是全文；`tools/check_docs.py` 查三种语言的章节和表格行数一致。新增 `AGENTS.md`、`UPDATING.md`、`.claude-plugin/`。
- 合集里另外两个技能装了就接上：millen-plotreel 在写稿前挑解说骨架、排拍子，写完查口播；millen-tunereel 给成片从现成的音乐里挑一首铺上（`music.mode = "pick"`），返工时按同一份点歌单重铺。`./vf doctor` 会报这两个装没装；没装什么都不变。
- 发布 millen-vfreel 公开版，提供 Claude Code、全自动命令和手动分步三种出片入口。
- 支持 macOS、Linux，Windows 走 WSL；输出竖屏 1080×1920 视频，不自动发布。2026-12-01 在全新的 Linux 和 Windows（WSL）云端机器上从零安装并出了示例片；这项自检只手动跑。
- 提供本机配音、已配置的官方配音和 macOS 系统朗读等声音回退路径；配乐可使用本机模型、自备音频、程序合成垫乐或平台后加。
- 画面由 Remotion 代码生成，不使用 AI 生图或生视频。
- `./setup.sh` 会先下好渲染用的浏览器；`./vf doctor` 检查它在不在。
- 本机配乐模型跑不起来时重试一次，仍不行就退回程序合成的垫乐，片子照出，原因写进交片说明。
- 成片从第 0 帧就有第一句的画面；字幕分屏不把词拦腰切开；说明字排成两行时不再和大字、配图叠在一起。
- 全自动时写稿、看片的模型只能读仓库、只能写当前这一集、只能跑指定的几条 `./vf` 子命令；找图和截图只访问公网地址。
- 新增 `./vf shot`、`./vf cover`、`./vf asset page`、`./vf asset grab`；`./vf hot produce` 新增 `--from <步骤>`，卡住时终端说明原因并返回非 0。
- 剧本检查的错误不再被放过；`--no-agent` 找不到剧本时停下，不再用占位稿往下做；镜头名写错会提醒。
- Linux 上装了 `espeak-ng` 可以零配置试跑。
- 新增 `./setup-voice.sh`：一条命令装好免费的本机开源声音（Qwen3-TTS，Apple 芯片的 Mac），之后出片默认用它的预置音色；预置音色可以用 `tools/voices.py use / try <名字>` 选和试读。
- 剧本可以是英文或日文：`script.json` 顶层写 `"lang": "en"` 或 `"ja"`，配音、听写核对、字数上限、字幕分屏、日文字体跟着走。仓库带的示例改成三条，中文、英文、日文各一条，素材和底座也各不一样。英文、日文的规则收在一处（语言包）；全自动写英文、日文稿各实跑过一条。
- 公开版只带用得到的字体和依赖（体积约减半）；第三方小人动画引擎的许可随源码带上。
- 返工只重渲、只复看改过的句子；付费配音被拒时说清是钥匙、开通还是额度的问题；可选的本机口味档案记下人对片子说过的话。
- 首次公开版本的限制和配置要求以仓库使用说明为准。
