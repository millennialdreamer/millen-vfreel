"""macOS 自带 `say`，零依赖，开发/样片用。正式发布换更好的声线（见 README「换配音」）。"""
from __future__ import annotations
from pathlib import Path
from ..util import run, need

SAMPLE_RATE = 48000


def synthesize(text: str, out_wav: Path, voice: str = "Tingting", rate: int = 190, **_) -> Path:
    need("say")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    aiff = out_wav.with_suffix(".aiff")
    run(["say", "-v", voice, "-r", str(rate), "-o", str(aiff), text], capture=True)
    # 统一成 48k 单声道 16bit PCM，后面 wave 模块直接拼接
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff),
         "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out_wav)], capture=True)
    aiff.unlink(missing_ok=True)
    return out_wav
