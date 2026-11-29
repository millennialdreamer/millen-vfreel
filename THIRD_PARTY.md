# 第三方材料

这是一份源码公开版的说明，不是法律意见。下表只覆盖当前可见的直接依赖、字体和可选模型。依赖由使用者安装；模型、服务和素材各按自己的条款使用。

## 画面工程直接依赖

下列许可字段来自各包已安装的 `package.json`。版本以画面工程的 `package.json` 为准。

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| @phosphor-icons/react 2.1.10 | 图标 | MIT | https://github.com/phosphor-icons/react | 分发包代码时保留许可。 |
| @react-three/fiber 9.8.1 | Three.js 画面 | MIT | https://github.com/pmndrs/react-three-fiber | 分发包代码时保留许可。 |
| @remotion/cli 4.0.529 | 渲染命令 | SEE LICENSE IN LICENSE.md | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 属于 Remotion 许可，不是 MIT。 |
| @remotion/fonts 4.0.529 | 字体加载 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/layout-utils 4.0.529 | 布局 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/light-leaks 4.0.529 | 光效 | Remotion License | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 按 Remotion 条款使用。 |
| @remotion/motion-blur 4.0.529 | 动态模糊 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/noise 4.0.529 | 噪声效果 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/paths 4.0.529 | 路径动画 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/starburst 4.0.529 | 光芒效果 | Remotion License | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | 按 Remotion 条款使用。 |
| @remotion/three 4.0.529 | Three.js 接口 | MIT | https://github.com/remotion-dev/remotion | 分发包代码时保留许可。 |
| @remotion/transitions 4.0.529 | 转场 | 包里的许可字段写的是 UNLICENSED | https://www.npmjs.com/package/@remotion/transitions | 本项目不分发它，由 npm 安装；出片用到的镜头没有引用它。商用前按 Remotion 的条款自己核对。 |
| @tabler/icons-react 3.53.0 | 图标 | MIT | https://github.com/tabler/tabler-icons | 分发包代码时保留许可。 |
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
| whisper-large-v3-turbo | 听写 | Apache-2.0（模型页） | https://huggingface.co/mlx-community/whisper-large-v3-turbo-fp16 | 模型页标 `License: apache-2.0`。OpenAI Whisper 源代码是 MIT：https://github.com/openai/whisper/blob/main/LICENSE 。模型和代码不要混写。 |
| ACE-Step 1.5 | 本机配乐 | MIT | https://huggingface.co/ACE-Step/Ace-Step1.5 | 模型页标 `License: mit`；代码仓库原文为 “MIT License”。模型包内的其他组件仍要看各自条款。 |
| Breeze TTS 2 代码 | 可选本机配音 | Apache-2.0 | https://huggingface.co/BreezeBlue/Breeze-TTS-2 | 只适用于代码。 |
| Breeze TTS 2 权重、衍生模型和自托管输出 | 可选本机配音 | BreezeBlue Research and Non-Commercial License | https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE | 原文："Commercial use requires a separate written license from BreezeBlue." 非商用不等于可拿来商用出片。 |

## 随源码的字体

| 名称 | 用在哪 | 许可 | 网址 | 要注意什么 |
|---|---|---|---|---|
| NotoSansSC-Variable.ttf | 中文无衬线字体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt | 原文："Copyright 2014-2021 Adobe ... with Reserved Font Name 'Source'"。仓库已有对应 OFL 文本。 |
| NotoSerifSC[wght].ttf | 中文衬线字体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt | 字体文件里写的版权：(c) 2017-2024 Adobe。许可全文在 `LICENSES/OFL-NotoSerifSC.txt`。 |
| NotoSerifSC-GB.woff2 | Noto Serif SC 的裁剪版 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt | 用 fontTools 从上面那个字体裁出的子集（GB2312 汉字、ASCII、常用标点）。许可同上。 |
| Lora[wght].ttf | 拉丁文字体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | 原文："Copyright 2011 The Lora Project Authors ... with Reserved Font Name \"Lora\"." 许可全文在 `LICENSES/OFL-Lora.txt`。 |
| Lora-Italic[wght].ttf | 拉丁斜体 | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | 同上。 |

OFL 允许字体随软件打包、修改和出售，但字体不能单独出售；修改版不能使用保留名称，且分发时要带版权声明和 OFL 文本。
