"""Qwen3-TTS 1.7B CustomVoice（MLX 8bit）——本地中文配音，Apache-2.0，可商用。

模型目录用 VF_QWEN3_HOME 指定（环境变量或 ~/.config/vidfactory/local.env，见 vidfactory/local.py），复用 VF_BREEZE_HOME 下的 Python 环境（mlx-audio ≥0.6）。
预置说话人 speaker（ryan / vivian / serena / uncle_fu / aiden …），instruct 用自然语言定语气。
每句 whisper 回读比对，低于 min_score 换种子重来（逻辑与 breeze_worker 一致）。
"""
from __future__ import annotations
import json
import os
import subprocess
import tempfile
from pathlib import Path
from ..util import log, run, need, StageError
from . import breeze
from .. import local, ui

HOME = local.qwen3_home()
PY = breeze.PY                                   # 和 Breeze 共用一个 Python 环境（mlx-audio、mlx-whisper、cn2an 都在）
WORKER = Path(__file__).with_name("qwen3_worker.py")
SAMPLE_RATE = 48000
MODEL_DIR = HOME / "models" / "Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit"

DEFAULT_SPEAKER = "ryan"
DEFAULT_INSTRUCT = "像知识博主讲解，自然流畅，语速正常偏快，干脆利落。"   # 2026-11-06 实测：写「语速偏慢」会慢到 1.3 字/秒，这版约 5.4 字/秒


def check() -> None:
    if not HOME.exists():
        raise StageError(ui.t(f"找不到 {HOME}（没装本机配音模型，或者外置盘没插？目录用 VF_QWEN3_HOME 指定）",
                              f"{HOME} not found (the local voice model is not installed, or an external drive is not mounted? Set the folder with VF_QWEN3_HOME)"))
    if not PY.exists():
        raise StageError(ui.t(f"缺少配音用的 Python 环境 {PY}", f"The Python environment for the voice model is missing: {PY}"))
    if not (MODEL_DIR / "config.json").exists():
        raise StageError(ui.t(f"缺少模型 {MODEL_DIR}", f"The voice model is missing: {MODEL_DIR}"))


def ready() -> str:
    """本机预置音色现在能不能用：能用返回空字符串，不能用返回一句原因（不抛错，给自动找声音用）。"""
    try:
        check()
        return ""
    except StageError as e:
        return str(e)


def synthesize_batch(items: list[tuple[str, Path]], speaker: str = DEFAULT_SPEAKER, instruct: str = DEFAULT_INSTRUCT,
                     temperature: float | None = None, seed: int = 42, asr: bool = True, min_score: float = 0.85,
                     max_tries: int = 3, onepass: bool = False, tempo: float = 1.0,
                     natural: bool = False, lang: str = "zh", **_) -> None:
    check()
    need("ffmpeg")
    from .. import lang as _lang
    if not _lang.pack(lang).onepass:
        onepass = False        # 整篇一次合成靠中文逐字对齐来切句，英文、日文逐句合成
    job = {
        "model": str(MODEL_DIR), "speaker": speaker, "instruct": instruct, "temperature": temperature, "seed": seed,
        "items": [{"text": t, "out": str(Path(o).with_suffix(".24k.wav"))} for t, o in items],
        "asr": asr, "min_score": min_score if not onepass else min(min_score, 0.8), "max_tries": max_tries, "tempo": tempo,
        "asr_model": str(breeze.HOME / "models" / "whisper-large-v3-turbo"), "lang": lang,
    }
    from .. import lang as _lang      # 读法、拖拍线、听写提示都按语言包给，工人那边不另存一份
    pack = _lang.pack(lang)
    job.update({"lang_code": pack.qwen, "min_cps": pack.min_cps, "asr_hint": pack.asr_hint, "asr_prompt_line": pack.asr_prompt_line})
    if natural:
        job["natural"] = True
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)
        job_path = f.name
    log(ui.t(f"Qwen3-TTS（{speaker}）合成 {len(items)} 句", f"Qwen3-TTS ({speaker}): synthesising {len(items)} lines"))
    proc = subprocess.Popen([str(PY), str(WORKER), job_path] + (["onepass"] if onepass else []), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env={**os.environ, "HF_HOME": str(breeze.HOME / "hf_home"), "HF_HUB_OFFLINE": "1", "VF_UI_LANG": ui.lang()})
    assert proc.stdout
    for line in proc.stdout:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("event") == "line":
            name = Path(ev['out']).name.split('.')[0]
            flag = "✓" if ev.get("ok", True) else ui.t("⚠ 听写不符", "⚠ read-back does not match")
            log(ui.t(f"  {flag} {name}: {ev['audio_sec']}s 音频 / 用时 {ev['seconds']}s / 听写相似度 {ev.get('score')}  「{ev.get('heard','')}」",
                         f"  {flag} {name}: {ev['audio_sec']}s audio / took {ev['seconds']}s / read-back similarity {ev.get('score')}  \"{ev.get('heard','')}\""))
            Path(ev["out"]).with_suffix(".asr.json").write_text(json.dumps(ev, ensure_ascii=False), encoding="utf-8")
        elif ev.get("event") == "try":
            sc = ev.get("score", ev.get("min_score", 1))
            if "scores" in ev:   # 整篇一次合成：每句听写分
                log(ui.t(f"    整篇第 {ev['k']+1} 次：{ev['audio_sec']}s，逐句听写 {ev['scores']}",
                         f"    Whole text, try {ev['k']+1}: {ev['audio_sec']}s, read-back per line {ev['scores']}"))
            elif sc < min_score:
                log(ui.t(f"    第 {ev['k']+1} 次 {sc}：「{ev.get('heard','')}」→ 换种子重来",
                         f"    Try {ev['k']+1} {sc}: \"{ev.get('heard','')}\" → retrying with a new seed"))
        else:
            log(f"  {ev}")
    err = proc.stderr.read() if proc.stderr else ""
    if proc.wait() != 0:
        raise StageError(ui.t(f"Qwen3 worker 失败:\n{err[-2000:]}", f"The Qwen3 worker failed:\n{err[-2000:]}"))
    os.unlink(job_path)
    for _, out in items:
        src = Path(out).with_suffix(".24k.wav")
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
              "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
        if not natural:
            af += ",loudnorm=I=-16:TP=-1.5:LRA=11"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
             "-af", af,
             "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out)], capture=True)
        src.unlink(missing_ok=True)
        asr_src = src.with_suffix(".asr.json")
        if asr_src.exists():
            asr_src.replace(Path(out).with_suffix(".asr.json"))


def synthesize(text: str, out_wav: Path, **opts) -> Path:
    synthesize_batch([(text, out_wav)], **opts)
    return out_wav
