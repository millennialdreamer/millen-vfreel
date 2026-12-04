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

from . import local, ui
from .paths import REMOTION_DIR
from .util import StageError

PACKAGES = (("numpy", "numpy"), ("scipy", "scipy"), ("PIL", "Pillow"))      # (import 名, 安装名)，和 requirements.txt 一致
BINARIES = (("ffmpeg", "合成声音和视频", "mixes sound and video"), ("ffprobe", "读音视频信息", "reads audio and video info"),
            ("node", "跑画面渲染", "renders the picture"), ("npx", "调用 Remotion", "runs Remotion"))


def _install() -> str:
    return ui.t("跑 ./setup.sh，或看 README「安装」", "run ./setup.sh, or see \"Install\" in the README")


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
    t = ui.t
    missing = 0
    install = _install()

    def need(ok: bool, name: str, fix: str) -> None:
        nonlocal missing
        missing += 0 if ok else 1
        out(f"  ✓ {name}" if ok else f"  ✗ {name}{t('：', ': ')}{fix}")

    def optional(ok: bool, name: str, note: str) -> None:
        out(f"  ✓ {name}" if ok else f"  – {name}{t('：', ': ')}{note}")

    out(t("必需（缺了出不了片）", "Required (no video without these)"))
    need(sys.version_info >= (3, 11), f"Python {sys.version_info.major}.{sys.version_info.minor}", t("要 3.11 或更新", "needs 3.11 or newer"))
    for mod, pip_name in PACKAGES:
        need(importlib.util.find_spec(mod) is not None, t(f"Python 包 {pip_name}", f"Python package {pip_name}"), install)
    for b, zh, en in BINARIES:
        need(bool(shutil.which(b)), t(f"{b}（{zh}）", f"{b} ({en})"),
             t("没装。macOS：brew install ffmpeg node；Ubuntu：sudo apt install ffmpeg nodejs npm",
               "not installed. macOS: brew install ffmpeg node; Ubuntu: sudo apt install ffmpeg nodejs npm"))
    if shutil.which("node"):
        major = _node_major()
        ver = _node_version() if major == 18 else (major, 99)       # 画面依赖里有包要求 18.12 以上；主版本更高的不用再看次版本
        need(major >= 18 and ver >= (18, 12), t(f"Node.js 版本 {major or '读不到'}", f"Node.js version {major or 'unknown'}"),
             t("要 18.12 或更新（macOS：brew install node；Ubuntu 系统源太旧时用 NodeSource 或 nvm）",
               "needs 18.12 or newer (macOS: brew install node; on Ubuntu, if the system package is too old, use NodeSource or nvm)"))
    need((REMOTION_DIR / "node_modules" / "remotion").exists(), t("Remotion 依赖", "Remotion packages"),
         t(f"在 {REMOTION_DIR.name} 目录里还没装：{install}", f"not installed in {REMOTION_DIR.name}: {install}"))
    need(_browser(), t("渲染用的浏览器", "Render browser"),
         t("还没下载（约 100MB，只下一次）：重跑 ./setup.sh，或 cd vidfactory/visual/remotion && npx remotion browser ensure",
           "not downloaded yet (about 100 MB, once): run ./setup.sh again, or cd vidfactory/visual/remotion && npx remotion browser ensure"))
    need((REMOTION_DIR / "public" / "fonts" / "NotoSansSC-Variable.ttf").exists(), t("中文字体", "Chinese font"),
         t("仓库文件不全，重新克隆一遍", "repo files are incomplete; clone the repo again"))

    out(t("声音（按顺序找第一个能用的）", "Voice (the first one that works, in order)"))
    try:
        _, report = catalog.auto_voice()
        why = t(f"（{report['退回原因']}）", f" ({report['退回原因']})") if report["退回原因"] else ""
        out(t(f"  ✓ 现在出片会用：{report['实际']}{why}", f"  ✓ Videos will use: {report['实际']}{why}"))
    except StageError as exc:
        missing += 1                                         # 没有声音出不了片：算缺一样必需的
        out("  ✗ " + str(exc).replace("\n", "\n    "))
    names = catalog.local_names()
    own, paid = catalog.page("voice/your-own-voice.md"), catalog.page("voice/paid-voices.md")
    optional(not qwen3.ready(), t("本机配音模型", "Local voice model"),
             t("没装（推荐，不花钱：Apple 芯片的 Mac 跑 ./setup-voice.sh 一条命令装好）",
               "not installed (recommended and free: on an Apple silicon Mac run ./setup-voice.sh)"))
    optional(bool(names), t(f"本机声音 {len(names)} 个", f"Local voices ({len(names)})"),
             t(f"还没有（想用自己的声音才需要：见 {own}）", f"none yet (only needed for your own voice: see {own})"))
    optional(not volc.ready("zh_male_jieshuoxiaoming_uranus_bigtts"), t("火山引擎钥匙（新版音色）", "Volcano Engine key (new voices)"),
             t(f"没放（见 {paid}）", f"not set (see {paid})"))
    optional(not volc.ready("BV701_streaming"), t("火山引擎钥匙（老版音色）", "Volcano Engine key (old voices)"), t("没放", "not set"))
    optional(not azure.ready(), t("微软语音钥匙", "Microsoft Azure speech key"), t("没放", "not set"))
    if not (volc.ready("zh_male_jieshuoxiaoming_uranus_bigtts") and volc.ready("BV701_streaming") and azure.ready()):
        out(t("    放了钥匙的，先真读三句听听再出片（按字计费，几分钱）：.venv/bin/python tools/voices.py try <音色名>",
              "    With a key set, read three test lines before making a video (billed per character, a few cents): .venv/bin/python tools/voices.py try <voice name>"))
    optional(bool(shutil.which("say") or shutil.which("espeak-ng")), t("系统自带朗读", "System speech"),
             t("macOS 自带 say；Linux 装 espeak-ng（sudo apt install espeak-ng）。只够试跑",
               "macOS has say built in; on Linux install espeak-ng (sudo apt install espeak-ng). Test runs only"))

    out(t("可选（没有也能出片）", "Optional (videos work without these)"))
    optional(local.ace_python().exists(), t("本机配乐模型 ACE-Step", "Local music model ACE-Step"),
             t("没装：配乐改用自己放的 audio/bgm 文件，或程序合成的垫乐",
               "not installed: music falls back to your own audio/bgm file or a synthesized bed"))
    optional(bool(local.claude_bin()), t("claude 命令行", "claude CLI"),
             t("没找到：./vf hot produce 全自动那条路要它；在 Claude Code 里对话出片或手动一步步做不受影响",
               "not found: the fully automatic ./vf hot produce needs it; making videos by chatting in Claude Code or step by step still works"))
    optional(importlib.util.find_spec("playwright") is not None, t("playwright（自动截出处网页）", "playwright (screenshots of source pages)"),
             t("没装：pip install -r requirements-optional.txt", "not installed: pip install -r requirements-optional.txt"))
    from . import siblings
    plot, tune = siblings.find("plotreel"), siblings.find("tunereel")
    optional(plot is not None, t("故事骨架技能 millen-plotreel", "Story-structure skill millen-plotreel") + (f"（{plot}）" if plot and ui.lang() == "zh" else f" ({plot})" if plot else ""),
             t("没装：写稿照 1-script.md 自己挑结构。装了会先挑骨架、排拍子，写完查口播",
               "not installed: the script step picks a structure by itself (1-script.md). With it, a structure and beats are picked first and the voiceover is checked"))
    optional(tune is not None and siblings.tune_python(tune) is not None, t("配乐技能 millen-tunereel", "Music skill millen-tunereel") + (f"（{tune}）" if tune and ui.lang() == "zh" else f" ({tune})" if tune else ""),
             t("没装：配乐用本机生成曲、自己放的 audio/bgm 文件或程序合成的垫乐。装了会从现成的音乐里挑一首铺上",
               "not installed: music comes from the local music model, your own audio/bgm file or a synthesized bed. With it, an existing track is picked and laid under the video") if tune is None
             else t("装了，但找不到装着 numpy、scipy、librosa、soundfile 的 Python：照它的 README 装好，或用 VF_TUNEREEL_PY 指到它",
                    "installed, but no Python with numpy, scipy, librosa and soundfile was found: install it as its README says, or point VF_TUNEREEL_PY at one"))
    optional(bool(local.get("VF_INSIGHT_URL")), t("云端选题工作台", "Cloud topic desk"),
             t("没接：用 ./vf hot produce --local <选题.json> 或直接在 Claude Code 里说题目",
               "not connected: use ./vf hot produce --local <topic.json>, or just tell Claude Code the topic"))
    out(t("都齐了，可以出片。", "All set. You can make videos.") if not missing
        else t(f"必需的还缺 {missing} 样。", f"{missing} required item(s) missing. Fix them, then run ./vf doctor again."))
    return 1 if missing else 0
