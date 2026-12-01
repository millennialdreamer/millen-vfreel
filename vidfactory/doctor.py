"""./vf doctor：这台机器能不能出片。

分三块报：必需（缺了出不了片）/ 声音（现在出片会用哪个声音）/ 可选（没有也能出片）。
只有「必需」缺了才算失败（返回 1）。只看文件和命令在不在：不联网、不启动模型、不打印任何钥匙。
"""
from __future__ import annotations
import importlib.util
import shutil
import subprocess
import sys
from typing import Callable

from . import local
from .paths import REMOTION_DIR
from .util import StageError

PACKAGES = (("numpy", "numpy"), ("scipy", "scipy"), ("PIL", "Pillow"))      # (import 名, 安装名)，和 requirements.txt 一致
BINARIES = (("ffmpeg", "合成声音和视频"), ("ffprobe", "读音视频信息"), ("node", "跑画面渲染"), ("npx", "调用 Remotion"))
INSTALL = "跑 ./setup.sh，或看 README「安装」"


def _node_version() -> tuple[int, int]:
    """Node 的 (主版本, 次版本)；读不到返回 (0, 0)。"""
    try:
        v = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=5).stdout.strip()
        a, b = v.lstrip("v").split(".")[:2]
        return int(a), int(b)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0, 0


def _node_major() -> int:
    return _node_version()[0]


def _browser() -> bool:
    """渲染用的无界面浏览器下好没有（Remotion 放在 node_modules/.remotion/ 下，按平台一个子目录）。"""
    d = REMOTION_DIR / "node_modules" / ".remotion" / "chrome-headless-shell"
    return d.is_dir() and any(p.is_dir() for p in d.iterdir())


def run(out: Callable[[str], object] = print) -> int:
    from .tts import azure, catalog, qwen3, volc
    missing = 0

    def need(ok: bool, name: str, fix: str) -> None:
        nonlocal missing
        missing += 0 if ok else 1
        out(f"  ✓ {name}" if ok else f"  ✗ {name}：{fix}")

    def optional(ok: bool, name: str, note: str) -> None:
        out(f"  ✓ {name}" if ok else f"  – {name}：{note}")

    out("必需（缺了出不了片）")
    need(sys.version_info >= (3, 11), f"Python {sys.version_info.major}.{sys.version_info.minor}", "要 3.11 或更新")
    for mod, pip_name in PACKAGES:
        need(importlib.util.find_spec(mod) is not None, f"Python 包 {pip_name}", INSTALL)
    for b, what in BINARIES:
        need(bool(shutil.which(b)), f"{b}（{what}）", "没装。macOS：brew install ffmpeg node；Ubuntu：sudo apt install ffmpeg nodejs npm")
    if shutil.which("node"):
        major = _node_major()
        ver = _node_version() if major == 18 else (major, 99)       # 画面依赖里有包要求 18.12 以上；主版本更高的不用再看次版本
        need(major >= 18 and ver >= (18, 12), f"Node.js 版本 {major or '读不到'}", "要 18.12 或更新（macOS：brew install node；Ubuntu 系统源太旧时用 NodeSource 或 nvm）")
    need((REMOTION_DIR / "node_modules" / "remotion").exists(), "Remotion 依赖", f"在 {REMOTION_DIR.name} 目录里还没装：{INSTALL}")
    need(_browser(), "渲染用的浏览器", "还没下载（约 100MB，只下一次）：重跑 ./setup.sh，或 cd vidfactory/visual/remotion && npx remotion browser ensure")
    need((REMOTION_DIR / "public" / "fonts" / "NotoSansSC-Variable.ttf").exists(), "中文字体", "仓库文件不全，重新克隆一遍")

    out("声音（按顺序找第一个能用的）")
    try:
        _, report = catalog.auto_voice()
        why = f"（{report['退回原因']}）" if report["退回原因"] else ""
        out(f"  ✓ 现在出片会用：{report['实际']}{why}")
    except StageError as exc:
        missing += 1                                         # 没有声音出不了片：算缺一样必需的
        out("  ✗ " + str(exc).replace("\n", "\n    "))
    names = catalog.local_names()
    optional(not qwen3.ready(), "本机配音模型", "没装（推荐，不花钱：Apple 芯片的 Mac 跑 ./setup-voice.sh 一条命令装好）")
    optional(bool(names), f"本机声音 {len(names)} 个", "还没有（想用自己的声音才需要：见技能的 voice/your-own-voice.md）")
    optional(not volc.ready("zh_male_jieshuoxiaoming_uranus_bigtts"), "火山引擎钥匙（新版音色）", "没放（见技能的 voice/paid-voices.md）")
    optional(not volc.ready("BV701_streaming"), "火山引擎钥匙（老版音色）", "没放")
    optional(not azure.ready(), "微软语音钥匙", "没放")
    if not (volc.ready("zh_male_jieshuoxiaoming_uranus_bigtts") and volc.ready("BV701_streaming") and azure.ready()):
        out("    放了钥匙的，先真读三句听听再出片（按字计费，几分钱）：.venv/bin/python tools/voices.py try <音色名>")
    optional(bool(shutil.which("say") or shutil.which("espeak-ng")), "系统自带朗读", "macOS 自带 say；Linux 装 espeak-ng（sudo apt install espeak-ng）。只够试跑")

    out("可选（没有也能出片）")
    optional(local.ace_python().exists(), "本机配乐模型 ACE-Step", "没装：配乐改用自己放的 audio/bgm 文件，或程序合成的垫乐")
    optional(bool(local.claude_bin()), "claude 命令行", "没找到：./vf hot produce 全自动那条路要它；在 Claude Code 里对话出片或手动一步步做不受影响")
    optional(importlib.util.find_spec("playwright") is not None, "playwright（自动截出处网页）", "没装：pip install -r requirements-optional.txt")
    from . import siblings
    plot, tune = siblings.find("plotreel"), siblings.find("tunereel")
    optional(plot is not None, "故事骨架技能 millen-plotreel" + (f"（{plot}）" if plot else ""),
             "没装：写稿照 1-script.md 自己挑结构。装了会先挑骨架、排拍子，写完查口播")
    optional(tune is not None and siblings.tune_python(tune) is not None, "配乐技能 millen-tunereel" + (f"（{tune}）" if tune else ""),
             "没装：配乐用本机生成曲、自己放的 audio/bgm 文件或程序合成的垫乐。装了会从现成的音乐里挑一首铺上" if tune is None
             else "装了，但找不到装着 numpy、scipy、librosa、soundfile 的 Python：照它的 README 装好，或用 VF_TUNEREEL_PY 指到它")
    optional(bool(local.get("VF_INSIGHT_URL")), "云端选题工作台", "没接：用 ./vf hot produce --local <选题.json> 或直接在 Claude Code 里说题目")
    out("都齐了，可以出片。" if not missing else f"必需的还缺 {missing} 样。")
    return 1 if missing else 0
