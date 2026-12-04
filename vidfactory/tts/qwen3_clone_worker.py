"""在外置盘的 Python 里跑：千问复刻版（Base）照一段参考音的嗓音和腔调读每一句。由 qwen3_clone.py 调用。

job.json = {"model": "...Base-8bit", "ref_audio": "ref.wav（24k 单声道）", "ref_text": "参考音的文字", "seed": 42,
            "items": [{"text": "...", "out": "x.24k.wav"}], "asr": true, "min_score": 0.85, "max_tries": 3, "asr_model": "..."}
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

sys.path.insert(0, str(Path(__file__).parent))
from breeze_worker import _similarity, transcribe, save_wav, emit, _t  # noqa: E402


def synth(model, text: str, ref_audio: str, ref_text: str, seed: int) -> tuple[np.ndarray, int]:
    mx.random.seed(seed)
    chunks, sr = [], 24000
    for r in model.generate(text=text, ref_audio=ref_audio, ref_text=ref_text, lang_code="chinese"):
        chunks.append(np.array(r.audio, dtype=np.float32).reshape(-1))
        sr = r.sample_rate
    if not chunks:
        raise RuntimeError(_t("千问复刻版没有返回音频", "The Qwen3 clone voice returned no audio"))
    return np.concatenate(chunks), sr


def main(job_path: str) -> None:
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    t0 = time.time()
    model = load_model(job["model"])
    emit(event="loaded", seconds=round(time.time() - t0, 1))
    min_score, max_tries, check_asr = job.get("min_score", 0.85), job.get("max_tries", 3), job.get("asr", True)
    for i, it in enumerate(job["items"]):
        t = time.time()
        best = None
        for k in range(max_tries):
            audio, sr = synth(model, it["text"], job["ref_audio"], job["ref_text"], job.get("seed", 42) + i * 100 + k)
            if not check_asr:
                best = (1.0, audio, sr, ""); break
            tmp = Path(it["out"]).with_suffix(f".try{k}.wav")
            save_wav(tmp, audio, sr)
            heard = transcribe(tmp, job.get("asr_model")); tmp.unlink(missing_ok=True)
            score = _similarity(it["text"], heard)
            if len(audio) / sr > max(1.0, len(it["text"]) / 3.0):   # 慢过 3 字/秒基本是模型拖拍，当失败换种子
                score = min(score, 0.5)
            emit(event="try", out=it["out"], k=k, score=round(score, 3), heard=heard, audio_sec=round(len(audio) / sr, 2))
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
