"""tts stage：逐句合成 → 拼 master.wav → segments.json（时间轴唯一真源）。

句子起点吸附到 BGM 的拍：每句读完 + pause_after 之后，下一句从下一个拍点开始（画面硬切就落在重拍上）。
silent 句（标题卡/结尾卡）不合成配音，占 pause_after 秒。
"""
from __future__ import annotations
import math
import json
import wave
from pathlib import Path
import numpy as np
from .paths import Episode
from .schema import Script
from . import tts
from . import lang as _lang
from .util import log, write_json, StageError, run
from . import ui

LEAD_IN = 0.30     # 片头静音
TAIL = 0.80        # 片尾静音（最后一句的 pause_after 之外再加）

# —— 声音与节奏（2026-11-19，反对者审视第 8、9 条）：全部调参集中在这两张表 ——
# 语速：合成之后对单句音频做变速（ffmpeg atempo，保音高，不重新合成）。>1 更快，<1 更慢。
# 匹配顺序：pre_drop（下一句是 drop 的那句）> pre_payoff（下一句是 payoff）> 本句 beat > 默认 1.0。
# 可在 script.music.pace 里按同样的键覆盖（不放进 voice，免得改了参数触发整篇重合成）。
PACE = {
    "hook": 1.07,        # 钩子略快、往前冲
    "build": 1.00,
    "drop": 0.96,        # 爆点句稍稳，字字落地
    "breath": 0.93,      # 喘口气
    "payoff": 0.86,      # 收尾放慢
    "pre_drop": 0.90,    # 爆点前一句放慢，把悬念拉住
    "pre_payoff": 0.95,
}
# 真静默：下一句是 drop / payoff 时，在它起点之前留一段人声、音乐、音效全停的空白（genbed/mux 按 silence_before 压音乐）。
# 静默段 = [下一句起点 - 长度, 下一句起点]；吸附到拍/小节多出来的时间留在静默之前（音乐照常）。
SILENCE = {
    "drop": 0.80,        # 爆点前静默秒数
    "payoff": 0.70,      # 收尾前静默秒数
    "min_gap": 6.0,      # 两处静默至少隔这么多秒（太密就不稀罕了）；挑选优先级见 build_master
    "min_count": 2,      # 全片至少几处；不够时无视 min_gap 补 payoff/drop
    "first_line": 1,     # 第几句之后才允许（不在片头留空）
}


def _natural_tempo(script: Script) -> float:
    """One setting for the whole narration; old episode voice.tempo values are bounded."""
    value = float(script.voice.get("tempo", 1.0))
    if not math.isfinite(value):
        raise StageError(ui.t("voice.tempo 必须是有限数字", "voice.tempo must be a finite number."))
    return min(1.15, max(0.95, value))


def _natural_pause(text: str, override: float | None = None) -> float:
    if override is not None:
        value = float(override)
        if not math.isfinite(value):
            raise StageError(ui.t("pause_after 必须是有限数字", "pause_after must be a finite number."))
        return min(0.6, max(0.0, value))
    ending = text.rstrip().rstrip('"”\'’）)]')
    return 0.15 if ending.endswith(("，", ",", "、", "；", ";", "：", ":")) else 0.30


def _active_rms(samples: np.ndarray, rate: int) -> float:
    """Measure 20 ms speech frames; exclude model silence and pauses."""
    mono = samples.mean(axis=1) if samples.ndim == 2 else samples
    win = max(1, int(rate * 0.02))
    if len(mono) < win:
        return float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0.0
    frames = mono[:len(mono) // win * win].reshape(-1, win)
    levels = np.sqrt(np.mean(frames ** 2, axis=1))
    active = levels >= max(10 ** (-65 / 20), float(np.percentile(levels, 95)) * 10 ** (-30 / 20))
    return float(np.sqrt(np.mean(levels[active] ** 2))) if active.any() else 0.0


def _normalize_natural(raw: Path, out: Path, target_db: float = -18.0) -> None:
    """Normalize each utterance to the same active RMS, preserving quiet gaps."""
    stamp = out.with_suffix(".natural.norm.txt")
    sig = f"{raw.stat().st_size}:{raw.stat().st_mtime_ns}:{target_db:.2f}"
    if out.exists() and stamp.exists() and stamp.read_text(encoding="utf-8") == sig:
        return
    pcm, rate, channels, width = _read_pcm(raw)
    if width != 2:
        raise StageError(ui.t(f"{raw} 必须是 16-bit PCM WAV", f"{raw} must be a 16-bit PCM WAV."))
    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32).reshape(-1, channels) / 32768.0
    rms = _active_rms(samples, rate)
    if rms <= 1e-5:
        raise StageError(ui.t(f"{raw} 没有可用人声，无法归一", f"{raw} has no usable speech, so it cannot be normalized."))
    gain = (10 ** (target_db / 20)) / rms
    samples *= gain
    # A stray transient must not hold the entire sentence below target.
    # Limit only samples above -1 dBFS, then remeasure the active speech.
    ceiling = 10 ** (-1 / 20)
    for _ in range(2):
        np.clip(samples, -ceiling, ceiling, out=samples)
        measured = _active_rms(samples, rate)
        if measured <= 1e-5 or abs(20 * math.log10(measured) - target_db) < 0.1:
            break
        samples *= (10 ** (target_db / 20)) / measured
    np.clip(samples, -ceiling, ceiling, out=samples)
    # A 10 ms edit fade keeps independently stored sentence files click-free.
    k = min(int(rate * 0.01), len(samples) // 2)
    if k:
        samples[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
        samples[-k:] *= np.linspace(1, 0, k, dtype=np.float32)[:, None]
    with wave.open(str(out), "wb") as w:
        w.setnchannels(channels); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    stamp.write_text(sig, encoding="utf-8")


def _build_natural_timeline(ep: Episode, script: Script, tempo: float) -> dict:
    # Read explicit pause overrides from source JSON: schema's legacy default is 0.35 s.
    explicit = {}
    if ep.script.exists():
        rows = json.loads(ep.script.read_text(encoding="utf-8")).get("lines", [])
        explicit = {str(row.get("id") or f"L{i+1:02d}"): row["pause_after"]
                    for i, row in enumerate(rows) if "pause_after" in row}
    rate = channels = width = None
    pcms = {}
    for ln in script.lines:
        if ln.silent:
            continue
        raw = _raw_path(ep, ln.id)
        paced = ep.lines_dir / f"{ln.id}.natural.pre.wav"
        wav = ep.lines_dir / f"{ln.id}.wav"
        # Qwen onepass already applied tempo once to the complete passage.
        factor = 1.0 if script.voice.get("provider", "say") == "qwen3" and script.voice.get("onepass", True) else tempo
        _apply_pace(raw, paced, factor)
        _normalize_natural(paced, wav)
        pcm, r, c, w = _read_pcm(wav)
        if rate is None:
            rate, channels, width = r, c, w
        elif (r, c, w) != (rate, channels, width):
            raise StageError(ui.t(f"{wav} 采样格式与其它句子不一致", f"{wav} has a different sample format from the other lines. Re-run ./vf tts <slug> --force."))
        pcms[ln.id] = pcm
    if rate is None:
        raise StageError(ui.t("全是 silent 句，没有配音", "Every line is silent, so there is no voiceover."))
    lead = float(script.music.get("lead_in", LEAD_IN))
    tail = float(script.music.get("tail", 0.30))
    if lead < 0 or tail < 0:
        raise StageError(ui.t("lead_in/tail 不能小于零", "lead_in/tail cannot be negative."))
    parts = [b"\x00" * round(lead * rate) * channels * width]
    cursor = len(parts[0]) // (channels * width)
    segments = []
    for i, ln in enumerate(script.lines):
        pcm = pcms.get(ln.id, b"")
        start = cursor / rate
        speech_frames = len(pcm) // (channels * width)
        cursor += speech_frames
        speech_end = cursor / rate
        override = explicit.get(ln.id)
        if override is None and ln.pause_after != 0.35:
            override = ln.pause_after
        pause = _natural_pause(ln.text, override)
        if i == len(script.lines) - 1:
            pause += tail
        gap_frames = round(pause * rate)
        parts.extend((pcm, b"\x00" * gap_frames * channels * width))
        cursor += gap_frames
        segments.append({"id": ln.id, "index": i, "file": str((ep.lines_dir / f"{ln.id}.wav").relative_to(ep.dir)),
                         "start": round(start, 3), "speech_end": round(speech_end, 3), "end": round(cursor / rate, 3),
                         "speech": round(speech_frames / rate, 3), "text": ln.text, "silent": ln.silent,
                         "beat": ln.beat, "pace": tempo, "silence_before": 0.0})
    with wave.open(str(ep.master_wav), "wb") as out:
        out.setnchannels(channels); out.setsampwidth(width); out.setframerate(rate)
        for part in parts:
            out.writeframes(part)
    meta = {"sample_rate": rate, "channels": channels, "duration": round(cursor / rate, 3),
            "lead_in": lead, "tail": tail, "beat_sec": round(60 / float(script.music.get("bpm", 100)), 6),
            "bpm": script.music.get("bpm", 100), "segments": segments}
    write_json(ep.segments, meta)
    log(ui.t(f"自然旁白 master.wav 共 {cursor / rate:.2f} 秒，{len(segments)} 句", f"Natural narration master.wav: {cursor / rate:.2f} s, {len(segments)} lines"))
    return meta


def _read_pcm(path: Path) -> tuple[bytes, int, int, int]:
    with wave.open(str(path), "rb") as w:
        return w.readframes(w.getnframes()), w.getframerate(), w.getnchannels(), w.getsampwidth()


def _pace_factor(script: Script, i: int) -> float:
    table = {**PACE, **(script.music.get("pace") or {})}
    lines = script.lines
    nxt = lines[i + 1].beat if i + 1 < len(lines) else ""
    if nxt == "drop":
        return float(table["pre_drop"])
    if nxt == "payoff" and lines[i].beat != "payoff":
        return float(table["pre_payoff"])
    return float(table.get(lines[i].beat, 1.0))


def _apply_pace(raw: Path, out: Path, factor: float) -> None:
    """raw（合成原声）→ out（变速后，时间轴和字级对齐都用它）。stamp 记录原声大小+倍率，没变就不重做。"""
    stamp = out.with_suffix(".pace.txt")
    sig = f"{raw.stat().st_size}:{raw.stat().st_mtime_ns}:{factor:.4f}"
    if out.exists() and stamp.exists() and stamp.read_text(encoding="utf-8") == sig:
        return
    if abs(factor - 1.0) < 1e-4:
        out.write_bytes(raw.read_bytes())
    else:
        _, r, c, w = _read_pcm(raw)
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", f"atempo={factor:.4f}",
             "-ar", str(r), "-ac", str(c), "-sample_fmt", "s16", str(out)], capture=True)
    stamp.write_text(sig, encoding="utf-8")


def _raw_path(ep: Episode, lid: str) -> Path:
    """合成原声。旧版直接写 lines/<id>.wav；第一次升级时把它挪成 <id>.tts.wav（不重新合成）。"""
    raw = ep.lines_dir / f"{lid}.tts.wav"
    old = ep.lines_dir / f"{lid}.wav"
    if not raw.exists() and old.exists() and not old.with_suffix(".pace.txt").exists():
        old.replace(raw)
        for ext in (".asr.json",):
            o = old.with_suffix(ext)
            if o.exists():
                o.replace(raw.with_suffix(ext))
    return raw


def build_master(ep: Episode, script: Script, force: bool = False) -> dict:
    natural = script.music.get("natural") is True
    tempo = _natural_tempo(script) if natural else None
    provider = tts.get(script.voice.get("provider", "say"))
    ep.lines_dir.mkdir(parents=True, exist_ok=True)
    pcm_parts: list[bytes] = []
    segments: list[dict] = []
    rate = channels = width = None

    def silence(sec: float) -> bytes:
        return b"\x00" * int(round(sec * rate)) * channels * width

    opts = {k: v for k, v in script.voice.items() if k != "provider"}
    pack = _lang.pack(script)
    if not pack.onepass:
        # 英文、日文：告诉配音这条片的语言（读法、听写核对都跟着走），并且不走只认中文的整篇一次合成（见语言包 vidfactory/lang.py）
        opts["lang"] = pack.code
        opts["onepass"] = False
        script.voice["onepass"] = False
    if natural:
        opts["tempo"] = tempo
        opts["natural"] = True
        if script.voice.get("provider", "say") == "qwen3":
            opts["onepass"] = script.voice.get("onepass", True) and pack.onepass
    todo: list[tuple[str, Path, Path, str]] = []
    for ln in script.lines:
        if ln.silent:
            continue
        wav = _raw_path(ep, ln.id)
        spoken = ln.tts_text or ln.text
        stamp = ep.lines_dir / f"{ln.id}.txt"   # 记录上次合成用的文本+声线，变了才重合成
        sig = f"{script.voice}\n{spoken}" if not natural else f"natural:{tempo:.4f}:{opts.get('onepass', False)}:{script.voice}\n{spoken}"
        if force or not wav.exists() or not stamp.exists() or stamp.read_text(encoding="utf-8") != sig:
            todo.append((spoken, wav, stamp, sig))
    if todo and opts.get("onepass"):
        # 整篇一次合成：任何一句变了都整篇重来（保证全片同一口气）
        todo = []
        for ln in script.lines:
            if ln.silent:
                continue
            wav = _raw_path(ep, ln.id)
            spoken = ln.tts_text or ln.text
            sig = f"{script.voice}\n{spoken}" if not natural else f"natural:{tempo:.4f}:{opts.get('onepass', False)}:{script.voice}\n{spoken}"
            todo.append((spoken, wav, ep.lines_dir / f"{ln.id}.txt", sig))
    if todo:
        if hasattr(provider, "synthesize_batch"):
            provider.synthesize_batch([(t, w) for t, w, _, _ in todo], **opts)
        else:
            for t, w, _, _ in todo:
                log(f"TTS {w.stem}: {t}")
                provider.synthesize(t, w, **opts)
        for _, _, stamp, sig in todo:
            stamp.write_text(sig, encoding="utf-8")

    if natural:
        return _build_natural_timeline(ep, script, tempo)

    beat = 60.0 / float(script.music.get("bpm", 100))
    grid = beat * float(script.music.get("snap", 1.0))   # 对拍粒度：1=整拍，0.5=半拍（2026-11-07 量参考片后改：整拍会给每句白垫几百毫秒）
    lead_in = float(script.music.get("lead_in", LEAD_IN))
    # 先把所有非 silent 句读进来，确定采样格式
    pcms: dict[str, bytes] = {}
    paces: dict[str, float] = {}
    for i, ln in enumerate(script.lines):
        if ln.silent:
            continue
        wav = ep.lines_dir / f"{ln.id}.wav"
        paces[ln.id] = _pace_factor(script, i)
        _apply_pace(_raw_path(ep, ln.id), wav, paces[ln.id])
        pcm, r, c, w = _read_pcm(wav)
        if rate is None:
            rate, channels, width = r, c, w
        elif (r, c, w) != (rate, channels, width):
            raise StageError(ui.t(f"{wav} 采样格式与其它句子不一致", f"{wav} has a different sample format from the other lines. Re-run ./vf tts <slug> --force."))
        pcms[ln.id] = pcm
    if rate is None:
        raise StageError(ui.t("全是 silent 句，没有配音", "Every line is silent, so there is no voiceover."))
    pcm_parts.append(silence(lead_in)); cursor = lead_in
    sil_cfg = {**SILENCE, **(script.music.get("silence") or {})}
    # 先按时间先后挑哪些句子前面留静默（drop/payoff，间隔 ≥ min_gap，按句序近似：用句长累计估时间）
    est, t = [], lead_in
    for i, ln in enumerate(script.lines):
        est.append(t); t += len(pcms.get(ln.id, b"")) / (rate * channels * width) + ln.pause_after
    cand = [i for i, ln in enumerate(script.lines) if i >= int(sil_cfg["first_line"]) and ln.beat in ("drop", "payoff")
            and float(sil_cfg.get(ln.beat, 0)) > 0]
    # 优先级：第一个 drop（片名/第一次爆点）→ payoff（收尾前）→ 其余 drop 按时间先后；与已选的都隔 ≥ min_gap 才要
    drops = [i for i in cand if script.lines[i].beat == "drop"]
    order = drops[:1] + [i for i in cand if script.lines[i].beat == "payoff"] + drops[1:]
    chosen: list[int] = []
    for i in order:
        if all(abs(est[i] - est[j]) >= float(sil_cfg["min_gap"]) for j in chosen):
            chosen.append(i)
    for i in reversed(cand):   # 不够 min_count：从后往前补（收尾 payoff 优先）
        if len(chosen) >= int(sil_cfg["min_count"]):
            break
        if i not in chosen:
            chosen.append(i)
    chosen = set(chosen)
    prev_sil = 0.0
    for i, ln in enumerate(script.lines):
        pcm = pcms.get(ln.id, b"")
        speech = len(pcm) / (rate * channels * width)
        last = i == len(script.lines) - 1
        pause = ln.pause_after + (TAIL if last else 0.0)
        sil_next = float(sil_cfg[script.lines[i + 1].beat]) if (i + 1) in chosen else 0.0
        pause = max(pause, sil_next)   # 静默段整段落在本句读完之后
        start = cursor
        end = start + speech + pause
        if not last:   # 下一句起点吸附到下一个拍点（只延长停顿，不缩短）
            # 下一句是爆点（beat=drop）→ 吸附到小节第一拍，让爆点踩在歌的重拍上；offset = 歌里第一个重拍在成片第几秒
            g = beat * 4 if (script.lines[i + 1].beat == "drop" and script.music.get("drop_on_bar", True)) else grid
            off = float(script.music.get("beat_offset", 0.0))
            end = off + math.ceil(round((end - off) / g, 6)) * g
            pause = end - start - speech
        pcm_parts.append(pcm); pcm_parts.append(silence(pause))
        cursor = end
        segments.append({
            "id": ln.id, "index": i, "file": str(wav.relative_to(ep.dir)),
            "start": round(start, 3), "speech_end": round(start + speech, 3), "end": round(cursor, 3),
            "speech": round(speech, 3), "text": ln.text, "silent": ln.silent,
            "beat": ln.beat, "pace": paces.get(ln.id, 1.0),
            "silence_before": prev_sil,   # 本句起点之前这么多秒是真静默（人声停、音乐压到近无声、音效静音）
        })
        prev_sil = round(sil_next, 3)
        if speech > 5.0:
            log(ui.t(f"⚠ {ln.id} 读了 {speech:.1f} 秒，超过 5 秒，建议拆句", f"⚠ {ln.id} takes {speech:.1f} s, over 5 s. Consider splitting it."))

    with wave.open(str(ep.master_wav), "wb") as out:
        out.setnchannels(channels); out.setsampwidth(width); out.setframerate(rate)
        for p in pcm_parts:
            out.writeframes(p)
    meta = {"sample_rate": rate, "channels": channels, "duration": round(cursor, 3),
            "lead_in": lead_in, "tail": TAIL, "beat_sec": round(beat, 6), "bpm": script.music.get("bpm", 100),
            "segments": segments}
    write_json(ep.segments, meta)
    log(ui.t(f"master.wav 共 {cursor:.2f} 秒，{len(segments)} 句", f"master.wav: {cursor:.2f} s, {len(segments)} lines"))
    return meta
