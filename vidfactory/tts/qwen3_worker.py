"""Qwen3-TTS CustomVoice 批量合成 worker。由 SSD 上的专用 venv 执行（mlx-audio），主流程不依赖 mlx。

用法: <venv python> qwen3_worker.py job.json
job.json = {"model": "...", "speaker": "ryan", "instruct": "...", "temperature": null, "seed": 42,
            "items": [{"text": "...", "out": ".../L01.24k.wav"}], "asr": true, "min_score": 0.85, "max_tries": 3, "asr_model": "..."}
听写比对、保存、进度输出复用 breeze_worker 里的函数。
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
from breeze_worker import _similarity, _t, transcribe, save_wav, emit  # noqa: E402
from natural_cut import build_text, snap_cuts  # noqa: E402


# 读哪种语言、读多慢算拖拍、听写怎么提示：都由 vidfactory/tts/qwen3.py 按语言包（vidfactory/lang.py）写进 job，这里不另存
QWEN_LANG = {"zh": "chinese", "en": "english", "ja": "japanese"}   # 只给没带 lang_code 的旧 job 兜底


def synth(model, text: str, speaker: str, instruct: str, temperature, seed: int, lang_code: str = "chinese") -> tuple[np.ndarray, int]:
    mx.random.seed(seed)
    kw = dict(text=text, voice=speaker, lang_code=lang_code)
    if instruct:
        kw["instruct"] = instruct
    if temperature is not None:
        kw["temperature"] = temperature
    chunks, sr = [], 24000
    for r in model.generate(**kw):
        chunks.append(np.array(r.audio, dtype=np.float32).reshape(-1))
        sr = r.sample_rate
    if not chunks:
        raise RuntimeError(_t("Qwen3-TTS 没有返回音频", "Qwen3-TTS returned no audio"))
    return np.concatenate(chunks), sr


def main(job_path: str) -> None:
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    t0 = time.time()
    model = load_model(job["model"])
    emit(event="loaded", seconds=round(time.time() - t0, 1), speakers=model.get_supported_speakers())
    min_score, max_tries, check_asr = job.get("min_score", 0.85), job.get("max_tries", 3), job.get("asr", True)
    lang = job.get("lang", "zh")
    lang_code = job.get("lang_code") or QWEN_LANG.get(lang, "chinese")
    min_cps = float(job.get("min_cps", 3.0))
    prompt_line, hint = job.get("asr_prompt_line", lang == "ja"), job.get("asr_hint", "")
    for i, it in enumerate(job["items"]):
        t = time.time()
        best = None
        for k in range(max_tries):
            audio, sr = synth(model, it["text"], job.get("speaker", "ryan"), job.get("instruct", ""),
                              job.get("temperature"), job.get("seed", 42) + i * 100 + k, lang_code)
            if not check_asr:
                best = (1.0, audio, sr, ""); break
            tmp = Path(it["out"]).with_suffix(f".try{k}.wav")
            save_wav(tmp, audio, sr)
            heard = transcribe(tmp, job.get("asr_model"), lang, it["text"] if prompt_line else hint); tmp.unlink(missing_ok=True)
            score = _similarity(it["text"], heard, lang)
            # 语速低于 3 字/秒基本是模型拖拍（2026-11-06 实测一句 14 字读了 10 秒），当失败换种子
            if len(audio) / sr > max(1.0, len(it["text"]) / min_cps):
                score = min(score, 0.5)
            emit(event="try", out=it["out"], k=k, score=round(score, 3), heard=heard, audio_sec=round(len(audio) / sr, 2))
            if best is None or score > best[0]:
                best = (score, audio, sr, heard)
            if score >= min_score:
                break
        score, audio, sr, heard = best
        dur = save_wav(Path(it["out"]), audio, sr)
        extra = {}
        if check_asr and prompt_line:
            # 带原句提示的听写会照原句的汉字出字，读错音也听不出来；再不带提示听一遍，差得多的句交给人听（不拿它重读）
            extra = {"heard_free": transcribe(Path(it["out"]), job.get("asr_model"), lang, "")}   # 打分在出片程序里（要对照屏幕上的原句）
        emit(event="line", out=it["out"], audio_sec=round(dur, 2), seconds=round(time.time() - t, 1),
             score=round(score, 3), heard=heard, ok=score >= min_score, **extra)
    emit(event="done", seconds=round(time.time() - t0, 1))


if __name__ == "__main__" and not (len(sys.argv) > 2 and sys.argv[2] == "onepass"):
    main(sys.argv[1])


# —— 整篇一次合成——
# 逐句合成时模型每句重新「演」，音色语气不连贯。改成整篇一口气生成 → 统一变速 → 按停顿切回每句 → 每句听写核对。
def onepass(job: dict) -> None:
    import re, subprocess, tempfile, wave
    model = load_model(job["model"])
    texts = [it["text"] for it in job["items"]]
    full_text = (build_text(texts) if job.get("natural") else
                 "".join(t if re.search(r"[。！？!?]$", t) else t + "。" for t in texts))
    tempo = float(job.get("tempo", 1.3))
    best = None
    for k in range(int(job.get("max_tries", 3))):
        t0 = time.time()
        audio, sr = synth(model, full_text, job.get("speaker", "uncle_fu"), job.get("instruct", ""), job.get("temperature"), job.get("seed", 42) + k * 1000)
        tmpd = Path(tempfile.mkdtemp())
        raw, fast = tmpd / "raw.wav", tmpd / "fast.wav"
        save_wav(raw, audio, sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atempo={tempo}", "-ar", str(sr), str(fast)], check=True)
        with wave.open(str(fast), "rb") as w:
            pcm = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        dur = len(pcm) / sr
        # 停顿：20ms 窗 RMS 低于 -38 dB 且连续 ≥100ms
        win = int(0.02 * sr); n = len(pcm) // win
        rms = 20 * np.log10(np.sqrt((pcm[: n * win].reshape(n, win) ** 2).mean(axis=1)) + 1e-9)
        quiet = rms < -38
        gaps, i = [], 0
        while i < n:
            if quiet[i]:
                j = i
                while j < n and quiet[j]:
                    j += 1
                if (j - i) * 0.02 >= 0.10:
                    gaps.append(((i + j) / 2 * 0.02, (j - i) * 0.02))
                i = j
            else:
                i += 1
        # 用 whisper 逐字时间戳对齐剧本（2026-11-07：按字数比例估切点会越漂越远，句内逗号也会停顿）
        # 数字读法两边常不一致（「七十四」vs「74」），对齐时跳过数字和数字汉字，只拿其余汉字当锚点
        import difflib, mlx_whisper
        # 数字两边统一转成中文读法（「13.8万」→「十三点八万」，「3%」→「百分之三」），每个字都参与对齐——
        # 之前跳过数字，句尾是数字的句子切点会落进数字中间（「十三点 / 八万」）
        import cn2an
        def num2cn(x):
            def rep(m):
                try:
                    v = cn2an.an2cn(m.group(1), "low")
                except Exception:
                    v = m.group(1)
                return ("百分之" + v) if m.group(2) else v
            return re.sub(r"(\d+(?:\.\d+)?)(%)?", rep, x)
        keep = lambda c: "\u4e00" <= c <= "\u9fff"
        wr = mlx_whisper.transcribe(str(fast), path_or_hf_repo=job.get("asr_model"), language="zh", word_timestamps=True,
                                    initial_prompt=full_text[:200])
        achars = []   # (字, 开始, 结束)
        words = []
        for seg_ in wr["segments"]:
            for wd in seg_.get("words", []):
                words.append((float(wd["start"]), float(wd["end"])))
                cs = [c for c in num2cn(wd["word"].strip())]
                if not cs:
                    continue
                st, en = float(wd["start"]), float(wd["end"])
                for ci, c in enumerate(cs):
                    if keep(c):
                        achars.append((c, st + (en - st) * ci / len(cs), st + (en - st) * (ci + 1) / len(cs)))
        sch, sline = [], []
        for li, tx in enumerate(texts):
            for c in num2cn(tx):
                if keep(c):
                    sch.append(c); sline.append(li)
        sm = difflib.SequenceMatcher(None, "".join(sch), "".join(c for c, _, _ in achars), autojunk=False)
        s2a = {}
        for blk in sm.get_matching_blocks():
            for k_ in range(blk.size):
                s2a[blk.a + k_] = blk.b + k_
        cuts = [0.0]
        # 切点（2026-11-19 修：开头几个字没对上时按字数比例估，越漂越远，「才哪到哪→在哪儿到哪儿」一错把三句切乱）：
        # 在「上一句最后一个对上的字」和「这一句第一个对上的字」之间找最长的停顿——句间停顿比句内逗号长
        first_m = {li: min((s2a[i_] for i_, l_ in enumerate(sline) if l_ == li and i_ in s2a), default=None) for li in range(len(texts))}
        last_m = {li: max((s2a[i_] for i_, l_ in enumerate(sline) if l_ == li and i_ in s2a), default=None) for li in range(len(texts))}
        for li in range(1, len(texts)):
            lo = next((achars[last_m[j]][2] for j in range(li - 1, -1, -1) if last_m[j] is not None), cuts[-1])
            hi = next((achars[first_m[j]][1] for j in range(li, len(texts)) if first_m[j] is not None), dur)
            lo = max(lo, cuts[-1] + 0.2)
            cand = [(L, g) for g, L in gaps if lo - 0.05 <= g <= hi + 0.05]
            if cand:
                # 这一句开头的字没对上时，hi 可能落在句中逗号后面；所以不取离 hi 最近的，而取区间里最长的停顿
                c0 = max(cand)[1]
            else:
                c0 = (lo + hi) / 2 if hi > lo else lo
            cuts.append(max(cuts[-1] + 0.2, c0))
        cuts.append(dur)
        # 逐个边界复核（2026-11-19）：整篇听写会漏听、听错，粗切点可能落错句；
        # 粗切那段单独听写不像这句时，在附近的停顿里挨个试，挑「单独听写最像这句」的切点
        tot = sum(len(x) for x in texts); rate = dur / max(1, tot)
        glen = {g: L for g, L in gaps}
        def seg_score(a_, b_, li_):
            pp = tmpd / "cand.wav"; save_wav(pp, pcm[int(a_ * sr):int(b_ * sr)], sr)
            return _similarity(texts[li_], transcribe(pp, job.get("asr_model")))
        for li in range(len(texts) - 1):
            a0 = cuts[li]
            cuts[li + 1] = max(cuts[li + 1], a0 + 0.2)
            if seg_score(a0, cuts[li + 1], li) >= 0.85:
                continue
            exp = len(texts[li]) * rate
            cand = sorted({g for g in glen if a0 + 0.3 < g < min(dur - 0.2, a0 + 2.5 * exp + 0.6)} | {cuts[li + 1]})
            scored = [(round(seg_score(a0, g, li), 3), glen.get(g, 0), g) for g in cand]
            best_g = max(scored)[2]
            emit(event="recut", line=li, old=round(cuts[li + 1], 2), new=round(best_g, 2), score=max(scored)[0])
            cuts[li + 1] = best_g
            for k_ in range(li + 2, len(cuts) - 1):
                cuts[k_] = max(cuts[k_], cuts[k_ - 1] + 0.2)
        if job.get("natural"):
            cuts = snap_cuts(cuts, words, gaps)
        scores, segs = [], []
        for li, it in enumerate(job["items"]):
            a, b = int(cuts[li] * sr), int(cuts[li + 1] * sr)
            seg = pcm[a:b]
            p = Path(it["out"]).with_suffix(".try.wav"); save_wav(p, seg, sr)
            heard = transcribe(p, job.get("asr_model")); p.unlink(missing_ok=True)
            sc = _similarity(it["text"], heard)
            scores.append(sc); segs.append((seg, heard))
        emit(event="try", k=k, min_score=round(min(scores), 3), scores=[round(s, 2) for s in scores], audio_sec=round(dur, 2), seconds=round(time.time() - t0, 1))
        if best is None or min(scores) > min(best[0]):
            best = (scores, segs, sr)
        if min(scores) >= job.get("min_score", 0.8):
            break
    scores, segs, sr = best
    for it, sc, (seg, heard) in zip(job["items"], scores, segs):
        if job.get("natural"):
            seg = seg.copy()
            k = min(int(sr * 0.01), len(seg) // 2)
            if k:
                seg[:k] *= np.linspace(0, 1, k)
                seg[-k:] *= np.linspace(1, 0, k)
        d = save_wav(Path(it["out"]), seg, sr)
        emit(event="line", out=it["out"], audio_sec=round(d, 2), seconds=0, score=round(sc, 3), heard=heard, ok=sc >= job.get("min_score", 0.8))
    emit(event="done", seconds=0)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "onepass":
    onepass(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    sys.exit(0)
