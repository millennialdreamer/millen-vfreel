# Third-party material

This is a note for the public source release, not legal advice. The tables below cover only the direct dependencies, fonts and optional models visible now. Users install the dependencies themselves; models, services and material are each used under their own terms.

## Direct dependencies of the visual project

The licence fields below come from each package's installed `package.json`. The visual project's `package.json` is authoritative for versions. Only direct dependencies are listed; the indirect dependencies they pull in are installed by npm, and their licences are in each package's own `package.json` (Remotion's own internal packages are likewise under the Remotion terms).

| Name | Used for | Licence | URL | What to watch |
|---|---|---|---|---|
| @phosphor-icons/react 2.1.10 | Icons | MIT | https://github.com/phosphor-icons/react | Keep the licence when distributing the package code. |
| @react-three/fiber 9.8.1 | Three.js frames | MIT | https://github.com/pmndrs/react-three-fiber | Keep the licence when distributing the package code. |
| @remotion/cli 4.0.529 | Render command | SEE LICENSE IN LICENSE.md | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | Under the Remotion licence, not MIT. |
| @remotion/paths 4.0.529 | Path animation | MIT | https://github.com/remotion-dev/remotion | Keep the licence when distributing the package code. |
| @remotion/three 4.0.529 | Three.js interface | MIT | https://github.com/remotion-dev/remotion | Keep the licence when distributing the package code. |
| d3-geo 3.1.1 | Map projection | ISC | https://github.com/d3/d3-geo | Check the map data's source separately. |
| react 19.2.3 | Frame UI | MIT | https://github.com/facebook/react | Keep the licence when distributing the package code. |
| react-dom 19.2.3 | Frame UI | MIT | https://github.com/facebook/react | Keep the licence when distributing the package code. |
| remotion 4.0.529 | Video rendering | SEE LICENSE IN LICENSE.md | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | See the next section. |
| three 0.186.1 | 3D frames | MIT | https://github.com/mrdoob/three.js | Keep the licence when distributing the package code. |
| topojson-client 3.1.0 | Map data processing | ISC | https://github.com/topojson/topojson-client | Check the map data's source separately. |
| world-atlas 2.0.2 | World map data | ISC | https://github.com/topojson/world-atlas | Check the map data's source separately. |

## Remotion

| Name | Used for | Licence | URL | What to watch |
|---|---|---|---|---|
| Remotion 4.0.529 | Frame composition and rendering | Remotion License | https://github.com/remotion-dev/remotion/blob/v4.0.529/LICENSE.md | Original text: "an individual", "a for-profit organization with up to 3 employees", non-profit organisations, and evaluators not yet using it commercially may use it for free. Outside free eligibility, a Company License is required. The original text also lets eligible users make videos and images "commercially". |

## Python environment

The entries below come from the `License` field in each `.dist-info/METADATA` of the current Python environment. An empty field does not mean there is no licence, only that the field has no value.

| Name | Used for | Licence field | URL | What to watch |
|---|---|---|---|---|
| brotli 1.2.1 | Compression support | MIT | https://github.com/google/brotli | Recorded from the current environment. |
| fonttools 4.68.0 | Font processing | MIT | https://github.com/fonttools/fonttools | Recorded from the current environment. |
| iniconfig 2.3.0 | Test helper | (empty) | https://github.com/pytest-dev/iniconfig | Recorded from the current environment; full licence not checked against the field. |
| numpy 2.5.4 | Numerical computing | (empty) | https://numpy.org | Recorded from the current environment; full licence not checked against the field. |
| packaging 26.0 | Version handling | (empty) | https://github.com/pypa/packaging | Recorded from the current environment; full licence not checked against the field. |
| pillow 13.0.0 | Image processing | (empty) | https://python-pillow.org | Recorded from the current environment; full licence not checked against the field. |
| pip 26.1 | Install tool | (empty) | https://pip.pypa.io | Recorded from the current environment; should not be treated as a runtime dependency. |
| pluggy 1.6.0 | Test plugins | MIT | https://github.com/pytest-dev/pluggy | Recorded from the current environment. |
| Pygments 2.20.0 | Test output | (empty) | https://pygments.org | Recorded from the current environment; full licence not checked against the field. |
| pytest 9.1.0 | Tests | (empty) | https://pytest.org | Recorded from the current environment; full licence not checked against the field. |
| scipy 1.18.1 | Numerical computing | Copyright (c) 2001-2002 Enthought, Inc. 2003, SciPy Developers. | https://scipy.org | This is not an SPDX licence name; full licence not checked against the field. |

## Optional models and tools

| Name | Used for | Licence | URL | What to watch |
|---|---|---|---|---|
| Qwen3-TTS and the CustomVoice preset voices | Local voice-over | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice | The official model page says `license: apache-2.0`. Where the preset voices were recorded has not been checked one by one; do not use this as grounds to clone or pose as a real person. |
| mlx-audio | Local audio inference | MIT | https://github.com/Blaizzy/mlx-audio/blob/main/LICENSE | Original text: "Permission is hereby granted, free of charge"; keep the copyright and licence when distributing copies. |
| whisper-large-v3-turbo (mlx-community conversion) | Transcription | The conversion repo page lists no licence; the upstream OpenAI model card lists MIT | https://huggingface.co/mlx-community/whisper-large-v3-turbo | Upstream: https://huggingface.co/openai/whisper-large-v3-turbo . Whether the converted files carry separate terms has not been checked; confirm before commercial use, or switch to a conversion that states its licence. |
| ACE-Step 1.5 | Local music | MIT | https://huggingface.co/ACE-Step/Ace-Step1.5 | The model page lists `License: mit`; the code repo's original text is "MIT License". Other components in the model package still follow their own terms. |
| Breeze TTS 2 code | Optional local voice-over | Apache-2.0 | https://huggingface.co/BreezeBlue/Breeze-TTS-2 | Applies to the code only. |
| Breeze TTS 2 weights, derived models and self-hosted output | Optional local voice-over | BreezeBlue Research and Non-Commercial License | https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE | Original text: "Commercial use requires a separate written license from BreezeBlue." Non-commercial does not mean you can use it to make commercial videos. |

## Third-party code and images shipped with the source

| Name | Where | Licence | Source | What to watch |
|---|---|---|---|---|
| ToonFlow stick-figure animation engine (stick.tsx) | `vidfactory/visual/remotion/src/vendor/toonflow/` | MIT, Copyright (c) 2026 ToonFlow Studio | https://github.com/ZALPRO/toonflow | Not original to this project and not covered by the Apache-2.0 grant. The licence text and the commit it was taken from are in `LICENSE` and `SOURCE_COMMIT` in the same directory; include them when redistributing. |
| Two NASA Blue Marble / Black Marble Earth base maps | `vidfactory/visual/remotion/public/learn/nasa/` | NASA material is generally not subject to copyright | https://www.nasa.gov/nasa-brand-center/images-and-media/ | Base maps for the satellite shot. Credit the source according to NASA's guidelines (the shot already shows 「底图：NASA」 (base map: NASA)); do not imply that NASA endorses your content, and do not use the NASA logo. |
| Country borders in world-atlas | Installed by npm | ISC; data from Natural Earth (public domain) | https://github.com/topojson/world-atlas | Used by the map shot. The way borders are drawn does not represent any position; check against local rules before publishing. |

A model's licence covers only the model itself: it does not mean that voice rights and personal consent have been obtained for the preset speakers' recordings, the voices you feed in, or the imitated voices it generates. Use only your own voice or a voice you have explicit permission to use.

## Fonts shipped with the source

| Name | Used for | Licence | URL | What to watch |
|---|---|---|---|---|
| NotoSansSC-Variable.ttf | Chinese sans-serif font | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notosanssc/OFL.txt | Original text: "Copyright 2014-2021 Adobe ... with Reserved Font Name 'Source'". The repo already has the matching OFL text. |
| NotoSerifSC-GB.woff2 | Cut-down Noto Serif SC | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/notoserifsc/OFL.txt | A subset cut with fontTools from the Noto Serif SC variable font (the original is 24MB and does not ship with the source; to cut it again, download the original from Google Fonts) (GB2312 Chinese characters, ASCII, common punctuation). Same licence as above. |
| Lora[wght].ttf | Latin font | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | Original text: "Copyright 2011 The Lora Project Authors ... with Reserved Font Name \"Lora\"." The full licence is in `LICENSES/OFL-Lora.txt`. |
| Lora-Italic[wght].ttf | Latin italic | SIL Open Font License 1.1 | https://github.com/google/fonts/blob/main/ofl/lora/OFL.txt | Same as above. |

The OFL allows fonts to be bundled with software, modified and sold, but a font cannot be sold on its own; a modified version cannot use the reserved name, and distribution must include the copyright notice and the OFL text.
