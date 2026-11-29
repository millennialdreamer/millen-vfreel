"""Breeze TTS 2 批量合成 worker。由 SSD 上的专用 venv 执行（mlx-audio），主流程不依赖 mlx。

用法: <breeze venv python> breeze_worker.py job.json
job.json = {
  "model": "/Volumes/.../Breeze-TTS-2-mlx-8bit",
  "anchor": {"wav": "...", "text": "...", "instruct": "...", "seed": 7},   # 没有 wav 就先用 voice design 生成
  "items": [{"text": "...", "out": ".../L01.wav"}, ...],
  "cfg_scale": 4, "seed": 42, "temperature": 0.7,
  "instruct": "可选：每句额外的语气指令（voice direction）"
}
每句：用 anchor 做 voice clone（同一声线），输出 24k 单声道 16bit wav。进度一行一个 JSON 打到 stdout。
自动听写：每句用 whisper-large-v3-turbo 转写，和原文比对（数字/标点归一后的字符相似度）；
低于 min_score 就换种子重来，最多 max_tries 次，保留得分最高的一条。
"""
from __future__ import annotations
import json
import sys
import time
import wave
from pathlib import Path

import numpy as np
from mlx_audio.tts import load

ASR_MODEL = "mlx-community/whisper-large-v3-turbo"
_PUNCT = set("，。、；：？！“”‘’（）《》…—,.;:?!\"'()<> \t\n·-")


def _norm(t: str, direction: str = "cn2an") -> str:
    import warnings
    try:
        import cn2an
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            t = cn2an.transform(t, direction)
    except Exception:
        pass
    if direction == "cn2an":
        import re  # 「100万」「162.9万」统一成完整数字，和 cn2an 的「1000000」对齐
        def _wan(m):
            v = round(float(m.group(1)) * 10000, 4)
            return str(int(v)) if v == int(v) else f"{v:.4f}".rstrip("0").rstrip(".")
        t = re.sub(r"(\d+(?:\.\d+)?)万", _wan, t)
    t = t.replace("百分之", "%").replace("後", "后").replace("萬", "万").replace("點", "点")
    return "".join(c for c in t if c not in _PUNCT).lower()


def _similarity(a: str, b: str) -> float:
    """数字写法两个方向都归一一次，取较高分（whisper 有时写汉字数字、有时写阿拉伯数字）。"""
    return max(_edit_sim(_norm(a, d), _norm(b, d)) for d in ("cn2an", "an2cn"))


def _edit_sim(a: str, b: str) -> float:
    if not a:
        return 1.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return max(0.0, 1.0 - prev[-1] / max(len(a), len(b)))


def transcribe(path: Path, model_path: str = ASR_MODEL) -> str:
    import mlx_whisper
    return mlx_whisper.transcribe(str(path), path_or_hf_repo=model_path, language="zh",
                                  initial_prompt="以下是普通话的句子。")["text"].strip()


def save_wav(path: Path, audio: np.ndarray, sr: int) -> float:
    path.parent.mkdir(parents=True, exist_ok=True)
    a = np.clip(np.asarray(audio, dtype=np.float32).reshape(-1), -1.0, 1.0)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((a * 32767.0).astype("<i2").tobytes())
    return len(a) / sr


def synth(model, **kw) -> tuple[np.ndarray, int]:
    chunks, sr = [], 24000
    for r in model.generate(stream=False, **kw):
        chunks.append(np.array(r.audio, dtype=np.float32).reshape(-1))
        sr = r.sample_rate
    if not chunks:
        raise RuntimeError("Breeze 没有返回音频")
    return np.concatenate(chunks), sr


def emit(**kw):
    print(json.dumps(kw, ensure_ascii=False), flush=True)


def main(job_path: str) -> None:
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    t0 = time.time()
    model = load(job["model"])
    emit(event="loaded", seconds=round(time.time() - t0, 1))
    common = dict(cfg_scale=job.get("cfg_scale", 4), temperature=job.get("temperature", 0.7))

    anc = job["anchor"]
    anc_wav = Path(anc["wav"])
    if not anc_wav.exists():
        t = time.time()
        audio, sr = synth(model, text=anc["text"], instruct=anc["instruct"], seed=anc.get("seed", 7), **common)
        dur = save_wav(anc_wav, audio, sr)
        emit(event="anchor", file=str(anc_wav), audio_sec=round(dur, 2), seconds=round(time.time() - t, 1))

    min_score = job.get("min_score", 0.85)
    max_tries = job.get("max_tries", 3)
    check_asr = job.get("asr", True)
    for i, it in enumerate(job["items"]):
        t = time.time()
        best = None
        for k in range(max_tries):
            kw = dict(text=it["text"], ref_audio=str(anc_wav), ref_text=anc["text"],
                      seed=job.get("seed", 42) + i * 100 + k, **common)
            if job.get("instruct"):
                kw["instruct"] = job["instruct"]
            audio, sr = synth(model, **kw)
            if not check_asr:
                best = (1.0, audio, sr, ""); break
            tmp = Path(it["out"]).with_suffix(f".try{k}.wav")
            save_wav(tmp, audio, sr)
            heard = transcribe(tmp, job.get("asr_model", ASR_MODEL)); tmp.unlink(missing_ok=True)
            score = _similarity(it["text"], heard)
            emit(event="try", out=it["out"], k=k, score=round(score, 3), heard=heard)
            if best is None or score > best[0]:
                best = (score, audio, sr, heard)
            if score >= min_score:
                break
        score, audio, sr, heard = best
        dur = save_wav(Path(it["out"]), audio, sr)
        emit(event="line", out=it["out"], audio_sec=round(dur, 2), seconds=round(time.time() - t, 1),
             score=round(score, 3), heard=heard, ok=score >= min_score)
    emit(event="done", seconds=round(time.time() - t0, 1))


if __name__ == "__main__":
    main(sys.argv[1])
