"""系统朗读：macOS 自带的 say；Linux 上装了 espeak-ng 就用它。不要钥匙、不联网，声音只够试跑，正式发布换更好的（见技能的 5-sound.md）。
espeak-ng 这条是照它的命令行文档写的（-v cmn 普通话、-s 语速、-w 写 wav），还没在 Linux 实机上跑过。"""
from __future__ import annotations
import shutil
from pathlib import Path
from ..util import StageError, run
from ..ui import t

SAMPLE_RATE = 48000
ENGINES = ("say", "espeak-ng")


def engine() -> str:
    """这台机器能用哪个系统朗读；都没有返回空字符串。"""
    return next((b for b in ENGINES if shutil.which(b)), "")


def synthesize(text: str, out_wav: Path, voice: str = "Tingting", rate: int = 190, espeak: str = "cmn", **_) -> Path:
    eng = engine()
    if not eng:
        raise StageError(t("没找到系统朗读：macOS 自带 say；Linux 先装 espeak-ng（Ubuntu：sudo apt install espeak-ng）",
                           "No system speech found. macOS has `say` built in; on Linux install espeak-ng first (Ubuntu: sudo apt install espeak-ng)"))
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw = out_wav.with_suffix(".aiff" if eng == "say" else ".raw.wav")
    if eng == "say":
        run(["say", "-v", voice, "-r", str(rate), "-o", str(raw), text], capture=True)
    else:
        run(["espeak-ng", "-v", espeak, "-s", str(max(80, min(int(rate), 260))), "-w", str(raw), text], capture=True)
    # 统一成 48k 单声道 16bit PCM，后面 wave 模块直接拼接
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
         "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out_wav)], capture=True)
    raw.unlink(missing_ok=True)
    return out_wav
