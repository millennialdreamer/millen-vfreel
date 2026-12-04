"""Breeze TTS 2（BreezeBlue，MLX 移植版）——本地高质量中文配音。

模型与专用 Python 环境的目录用 VF_BREEZE_HOME 指定（环境变量或 ~/.config/vidfactory/local.env，见 vidfactory/local.py）。
同一集所有句子先用 voice design 生成一条「锚点」参考音，再逐句 voice clone，保证全片同一声线。

⚠ 许可：权重与本地生成的音频仅限研究/非商业用途（BreezeBlue Research and Non-Commercial License，
无创作者变现例外）。商用发布要么买 BreezeBlue 商用授权，要么换 provider。
"""
from __future__ import annotations
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from ..util import log, run, need, StageError
from .. import local, ui

HOME = local.breeze_home()
PY = HOME / ".venv" / "bin" / "python"
WORKER = Path(__file__).with_name("breeze_worker.py")
SAMPLE_RATE = 48000

DEFAULT_INSTRUCT = "一位二十多岁的年轻女性知识博主，普通话标准，声音清亮自然，语速中等偏快，语气笃定、亲切，像在给朋友讲一个有意思的发现。"
ANCHOR_TEXT = "大家好，今天我们用几个数字，把一件看起来复杂的事情讲清楚。"


def _model_dir(variant: str) -> Path:
    return HOME / "models" / f"Breeze-TTS-2-mlx-{variant}" if variant != "bf16" else HOME / "models" / "Breeze-TTS-2-mlx"


def check(variant: str = "8bit") -> None:
    if not HOME.exists():
        raise StageError(ui.t(f"找不到 {HOME}（没装，或者外置盘没插？目录用 VF_BREEZE_HOME 指定）",
                              f"Cannot find {HOME}. Breeze TTS is not installed, or the external drive is not plugged in. Set the folder with VF_BREEZE_HOME"))
    if not PY.exists():
        raise StageError(ui.t(f"缺少配音用的 Python 环境 {PY}", f"Missing the voice Python environment {PY}. Install Breeze TTS first"))
    if not (_model_dir(variant) / "config.json").exists():
        raise StageError(ui.t(f"缺少模型 {_model_dir(variant)}", f"Missing model {_model_dir(variant)}. Download it into that folder first"))


def anchor_path(instruct: str, variant: str, seed: int) -> Path:
    h = hashlib.sha1(f"{variant}|{seed}|{instruct}|{ANCHOR_TEXT}".encode()).hexdigest()[:10]
    return HOME / "anchors" / f"anchor_{h}.wav"


def synthesize_batch(items: list[tuple[str, Path]], instruct: str = DEFAULT_INSTRUCT, variant: str = "8bit",
                     anchor_seed: int = 7, seed: int = 42, cfg_scale: float = 4.0, temperature: float = 0.7,
                     direction: str = "", anchor_wav: str = "", anchor_text: str = "",
                     asr: bool = True, min_score: float = 0.85, max_tries: int = 3, **_) -> None:
    """items: [(朗读文本, 输出 wav 路径)]。一次加载模型合成全部，最后统一转 48k。"""
    check(variant)
    need("ffmpeg")
    anc_wav = Path(anchor_wav) if anchor_wav else anchor_path(instruct, variant, anchor_seed)
    job = {
        "model": str(_model_dir(variant)),
        "anchor": {"wav": str(anc_wav), "text": anchor_text or ANCHOR_TEXT, "instruct": instruct, "seed": anchor_seed},
        "items": [{"text": t, "out": str(Path(o).with_suffix(".24k.wav"))} for t, o in items],
        "cfg_scale": cfg_scale, "seed": seed, "temperature": temperature, "instruct": direction,
        "asr": asr, "min_score": min_score, "max_tries": max_tries,
        "asr_model": str(HOME / "models" / "whisper-large-v3-turbo"),
    }
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)
        job_path = f.name
    log(ui.t(f"Breeze TTS 2（{variant}）合成 {len(items)} 句，锚点 {anc_wav.name}",
             f"Breeze TTS 2 ({variant}): synthesizing {len(items)} lines, anchor {anc_wav.name}"))
    proc = subprocess.Popen([str(PY), str(WORKER), job_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env={**os.environ, "HF_HOME": str(HOME / "hf_home"), "HF_HUB_OFFLINE": "1", "VF_UI_LANG": ui.lang()})
    assert proc.stdout
    for line in proc.stdout:
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("event") == "line":
            name = Path(ev['out']).name.split('.')[0]
            flag = "✓" if ev.get("ok", True) else ui.t("⚠ 听写不符", "⚠ transcript mismatch")
            log(ui.t(f"  {flag} {name}: {ev['audio_sec']}s 音频 / 用时 {ev['seconds']}s / 听写相似度 {ev.get('score')}  「{ev.get('heard','')}」",
                     f"  {flag} {name}: {ev['audio_sec']}s audio / took {ev['seconds']}s / transcript match {ev.get('score')}  \"{ev.get('heard','')}\""))
            Path(ev["out"]).with_suffix(".asr.json").write_text(json.dumps(ev, ensure_ascii=False), encoding="utf-8")
        elif ev.get("event") == "try":
            if ev["score"] < min_score:
                log(ui.t(f"    第 {ev['k']+1} 次 {ev['score']}：「{ev['heard']}」→ 换种子重来",
                         f"    try {ev['k']+1} scored {ev['score']}: \"{ev['heard']}\" -> retrying with a new seed"))
        else:
            log(f"  {ev}")
    err = proc.stderr.read() if proc.stderr else ""
    if proc.wait() != 0:
        raise StageError(ui.t(f"Breeze worker 失败:\n{err[-2000:]}", f"Breeze worker failed:\n{err[-2000:]}"))
    os.unlink(job_path)
    for _, out in items:
        src = Path(out).with_suffix(".24k.wav")
        # 统一 48k 单声道 16bit；切掉首尾静音（停顿由 pause_after 控制，不能被模型自带的空白吃掉）
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
             "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
                    "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse,"
                    "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out)], capture=True)
        src.unlink(missing_ok=True)
        asr_src = src.with_suffix(".asr.json")
        if asr_src.exists():
            asr_src.replace(Path(out).with_suffix(".asr.json"))


def synthesize(text: str, out_wav: Path, **opts) -> Path:
    synthesize_batch([(text, out_wav)], **opts)
    return out_wav
