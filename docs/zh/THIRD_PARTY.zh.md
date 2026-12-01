# 第三方材料

这是一份源码公开版的说明，不是法律意见。下表只覆盖当前可见的直接依赖、字体和可选模型。依赖由使用者安装；模型、服务和素材各按自己的条款使用。

## 画面工程直接依赖

下列许可字段来自各包已安装的 `package.json`。版本以画面工程的 `package.json` 为准。这里只列直接依赖；它们带进来的间接依赖由 npm 安装，许可见各包自己的 `package.json`（Remotion 自家的几个内部包同样按 Remotion 条款）。

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| @phosphor-icons/react 2.1.10 | 图标 | MIT | https://github.com/phosphor-icons/react | 分发包代码时保留许可。 |
| @react-three/fiber 9.8.1 | Three.js 画面 | MIT | https://github.com/pmndrs/react-three-fiber | 分发包代码时保留许可。 |
| @remotion/cli 4.0.529 | 渲染命令 | SEE LICENSE IN LICENSE.md | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 属于 Remotion 许可，不是 MIT。 |
| @remotion/paths 4.0.529 | 路径动画 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/three 4.0.529 | Three.js 接口 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| d3-geo 3.1.1 | 地图投影 | ISC | https://github.com/d3/d3-geo | 地图数据另看来源。 |
| react 19.2.3 | 画面界面 | MIT | https://github.com/facebook/react | 分发包代码时保留许可。 |
| react-dom 19.2.3 | 画面界面 | MIT | https://github.com/facebook/react | 分发包代码时保留许可。 |
| remotion 4.0.529 | 视频渲染 | SEE LICENSE IN LICENSE.md | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 见下一节。 |
| three 0.186.1 | 三维画面 | MIT | https://github.com/mrdoob/three.js | 分发包代码时保留许可。 |
| topojson-client 3.1.0 | 地图数据处理 | ISC | https://github.com/topojson/topojson-client | 地图数据另看来源。 |
| world-atlas 2.0.2 | 世界地图数据 | ISC | https://github.com/topojson/world-atlas | 地图数据另看来源。 |

## Remotion

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| Remotion 4.0.529 | 画面编排和渲染 | Remotion License | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 原文："an individual"、"a for-profit organization with up to 3 employees"、非营利组织，以及尚未商用的评估者可免费使用。免费资格外必须取得 Company License。原文还允许符合资格者“commercially”制作视频和图片。 |

## Python 环境

下列条目来自当前 Python 环境各 `.dist-info/METADATA` 的 `License` 字段。空字段不代表无许可，只表示该字段没有值。

| 名称 | 用在哪 | 许可字段 | 网址 | 要注意什么 |
|---|---|---|---|---|
| brotli 1.2.1 | 压缩支持 | MIT | https://github.com/google/brotli | 当前环境记录。 |
| fonttools 4.68.0 | 字体处理 | MIT | https://github.com/fonttools/fonttools | 当前环境记录。 |
| iniconfig 2.3.0 | 测试辅助 | 空 | https://github.com/pytest-dev/iniconfig | 当前环境记录；完整许可未随字段核对。 |
| numpy 2.5.4 | 数值计算 | 空 | https://numpy.org | 当前环境记录；完整许可未随字段核对。 |
| packaging 26.0 | 版本处理 | 空 | https://github.com/pypa/packaging | 当前环境记录；完整许可未随字段核对。 |
| pillow 13.0.0 | 图片处理 | 空 | https://python-pillow.org | 当前环境记录；完整许可未随字段核对。 |
| pip 26.1 | 安装工具 | 空 | https://pip.pypa.io | 当前环境记录；不应当作运行依赖。 |
| pluggy 1.6.0 | 测试插件 | MIT | https://github.com/pytest-dev/pluggy | 当前环境记录。 |
| Pygments 2.20.0 | 测试输出 | 空 | https://pygments.org | 当前环境记录；完整许可未随字段核对。 |
| pytest 9.1.0 | 测试 | 空 | https://pytest.org | 当前环境记录；完整许可未随字段核对。 |
| scipy 1.18.1 | 数值计算 | Copyright (c) 2001-2002 Enthought, Inc. 2003, SciPy Developers. | https://scipy.org | 这不是 SPDX 许可名；完整许可未随字段核对。 |

## 可选模型和工具

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| Qwen3-TTS 及 CustomVoice 预置音色 | 本机配音 | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice | 官方模型页的原文是 `license: apache-2.0`。预置音色的录音来源没有逐个核实；不得据此克隆或冒充真人。 |
| mlx-audio | 本机音频推理 | MIT | https://github.com/Blaizzy/mlx-audio/blob/main/LICENSE | 原文："Permission is hereby granted, free of charge"；分发副本时保留版权和许可。 |
| whisper-large-v3-turbo（mlx-community 转换版） | 听写 | 转换仓库页面没有标许可；上游 OpenAI 模型卡标 MIT | https://huggingface.co/mlx-community/whisper-large-v3-turbo | 上游：https://huggingface.co/openai/whisper-large-v3-turbo 。转换文件有没有单独的授权条件没核实；商用前自己确认，或换一个许可写明的转换版。 |
| ACE-Step 1.5 | 本机配乐 | MIT | https://huggingface.co/ACE-Step/Ace-Step1.5 | 模型页标 `License: mit`；代码仓库原文为 “MIT License”。模型包内的其他组件仍要看各自条款。 |
| Breeze TTS 2 代码 | 可选本机配音 | Apache-2.0 | https://huggingface.co/BreezeBlue/Breeze-TTS-2 | 只适用于代码。 |
| Breeze TTS 2 权重、衍生模型和自托管输出 | 可选本机配音 | BreezeBlue Research and Non-Commercial License | https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE | 原文："Commercial use requires a separate written license from BreezeBlue." 非商用不等于可拿来商用出片。 |

## 随源码的第三方代码和图片

| 名称 | 在哪 | 许可 | 来源 | 要注意什么 |
|---|---|---|---|---|
| ToonFlow 的小人动画引擎（stick.tsx） | `vidfactory/visual/remotion/src/vendor/toonflow/` | MIT，Copyright (c) 2026 ToonFlow Studio | https://github.com/ZALPRO/toonflow | 不是本项目原创，不在 Apache-2.0 的授权范围内。许可原文和取用时的提交号在同一目录的 `LICENSE`、`SOURCE_COMMIT`；再分发时一起带上。 |
| NASA Blue Marble / Black Marble 两张地球底图 | `vidfactory/visual/remotion/public/learn/nasa/` | NASA 素材一般不受版权限制 | https://www.nasa.gov/nasa-brand-center/images-and-media/ | 卫星镜头的底图。按 NASA 的使用指引注明来源（镜头画面里已标「底图：NASA」）；不得暗示 NASA 为你的内容背书，不使用 NASA 标志。 |
| world-atlas 里的国界数据 | 由 npm 安装 | ISC；数据源自 Natural Earth（公有领域） | https://github.com/topojson/world-atlas | 地图镜头用。国界画法不代表任何立场，发布前按所在地规定自查。 |

模型的许可只管模型本身：它不代表预置说话人的录音、你喂进去的声音、或生成的仿声已经取得了声音权和本人同意。只用自己的声音或有明确授权的声音。

## 随源码的字体

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| NotoSansSC-Variable.ttf | 中文无衬线字体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt | 原文："Copyright 2014-2021 Adobe ... with Reserved Font Name 'Source'"。仓库已有对应 OFL 文本。 |
| NotoSerifSC-GB.woff2 | Noto Serif SC 的裁剪版 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt | 用 fontTools 从 Noto Serif SC 可变字体裁出的子集（原版 24MB，不随源码带；要重新裁就从 Google Fonts 下原版）（GB2312 汉字、ASCII、常用标点）。许可同上。 |
| Lora[wght].ttf | 拉丁文字体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | 原文："Copyright 2011 The Lora Project Authors ... with Reserved Font Name \"Lora\"." 许可全文在 `LICENSES/OFL-Lora.txt`。 |
| Lora-Italic[wght].ttf | 拉丁斜体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | 同上。 |

OFL 允许字体随软件打包、修改和出售，但字体不能单独出售；修改版不能使用保留名称，且分发时要带版权声明和 OFL 文本。
