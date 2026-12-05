"""mux stage：无声 video.mp4 + 旁白 master.wav + 程序合成 BGM + 音效轨 → final.mp4（faststart）。

混音在 numpy 里做，完全确定性：
  - BGM：vidfactory/bgm.py 按 script.music.bpm 合成到旁白总长（有人工 audio/bgm.* 则改用它，循环裁齐）；
         说话时压 duck_db（150 ms 斜坡），停顿处抬回 pause_lift_db，整体 bed_db。
  - 音效：script 每句 sfx 事件（相对本句起点）→ 绝对秒 → vidfactory/sfx.py 合成一条轨。
  - 旁白原样（已 loudnorm -16 LUFS）。三轨相加后软限幅，写 audio/mix.wav，再 ffmpeg 合进 video。
"""
from __future__ import annotations
import json
import wave
from pathlib import Path

import numpy as np

from .paths import Episode
from .schema import Script
from .util import run, need, StageError, log, read_json
from . import bgm as bgm_mod, sfx as sfx_mod, score as score_mod, genbed
from . import ui

SR = 48000

# 旁白按段落起伏（dB，相对 TTS 的 -16 LUFS）：drop 更响更近、breath/payoff 收着说。gen 模式的音乐按人声定响度，会跟着走，
# 所以"人声高于音乐约 10 dB"的比例不变，整片的响度动态范围（LRA）被拉开。可在 script.music.voice_db 里按 beat 覆盖。
AAC_HEADROOM = 1.2   # AAC 编码会把真峰抬高约 1 dB，混音 wav 按 (目标真峰 - 这个) 限幅
VOICE_DB = {"hook": 0.0, "build": -2.5, "drop": 3.0, "breath": -8.0, "payoff": -7.0}


def _read_wav(path: Path) -> np.ndarray:
    """→ float32 (n, 2)，统一到 48k 立体声（用 ffmpeg 重采样到临时 wav 再读）。"""
    tmp = path.with_suffix(".48k2.tmp.wav")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", str(tmp)], capture=True)
    with wave.open(str(tmp), "rb") as w:
        n = w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
    tmp.unlink(missing_ok=True)
    return a.reshape(-1, 2)


def _write_wav(path: Path, a: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767.0).astype("<i2").tobytes())


def _db(x: float) -> float:
    return 10 ** (x / 20)


def _duck_envelope(n: int, segments: list[dict], duck_db: float, lift_db: float, ramp: float = 0.15) -> np.ndarray:
    """说话段 = duck_db，停顿段 = +lift_db（相对 bed），斜坡 ramp 秒；片头片尾按停顿算。"""
    env = np.full(n, _db(lift_db), dtype=np.float32)
    for s in segments:
        if s.get("silent") or s["speech"] <= 0:
            continue
        a, b = int(s["start"] * SR), int(s["speech_end"] * SR)
        env[a:b] = _db(duck_db)
    k = max(1, int(ramp * SR))
    kern = np.ones(k, dtype=np.float32) / k
    return np.convolve(env, kern, mode="same")


def _natural_duck_envelope(n: int, segments: list[dict], duck_db: float,
                           ramp: float = 0.15) -> np.ndarray:
    """Bed duck with >=150 ms attack and release, independent of beat."""
    k = max(1, int(max(0.15, ramp) * SR))
    low = _db(min(0.0, duck_db))
    env = np.ones(n, dtype=np.float32)
    for s in segments:
        if s.get("silent") or float(s.get("speech", 0)) <= 0:
            continue
        a = min(n, max(0, int(float(s["start"]) * SR)))
        b = min(n, max(a, int(float(s["speech_end"]) * SR)))
        pre = max(0, a - k)
        if pre < a:
            env[pre:a] = np.minimum(env[pre:a], np.linspace(1, low, a - pre, dtype=np.float32))
        env[a:b] = low
        end = min(n, b + k)
        if b < end:
            env[b:end] = np.minimum(env[b:end], np.linspace(low, 1, end - b, dtype=np.float32))
    return env


def _natural_gen_bed(bed: np.ndarray, voice: np.ndarray) -> np.ndarray:
    """One global music level for generated tracks; no per-beat automation."""
    active = voice[np.any(np.abs(voice) > 1e-4, axis=1)]
    if not len(active) or not len(bed):
        return bed
    vrms = float(np.sqrt(np.mean(active ** 2)))
    brms = float(np.sqrt(np.mean(bed ** 2)))
    if brms < 1e-6:
        return bed
    return bed * np.float32(min(10.0, vrms * _db(-4.0) / brms))


def _voice_envelope(n: int, script: Script, segments: list[dict], ramp: float = 0.08) -> np.ndarray:
    table = {**VOICE_DB, **(script.music.get("voice_db") or {})}
    env = np.ones(n, dtype=np.float32)
    last = "hook"
    for ln, s in zip(script.lines, segments):
        last = ln.beat or last
        a, b = int(float(s["start"]) * SR), int(float(s["end"]) * SR)
        env[a:b] = _db(float(table.get(last, 0.0)))
    k = max(1, int(ramp * SR))   # 变化只发生在句间停顿里，平滑一下免得台阶
    return np.convolve(env, np.ones(k, dtype=np.float32) / k, mode="same")


def _silence_gate(n: int, segments: list[dict], ramp: float = 0.12) -> np.ndarray:
    """segments.json 的 silence_before：该句起点前这段 = 0（ramp 秒渐出），起点立刻回到 1。"""
    g = np.ones(n, dtype=np.float32)
    for s in segments:
        sb = float(s.get("silence_before") or 0)
        if sb <= 0:
            continue
        d = int(float(s["start"]) * SR); a = max(0, d - int(sb * SR)); r = min(a, int(ramp * SR))
        g[a - r:a] *= np.linspace(1, 0, r); g[a:d] = 0
    return g


def _measure(wav: Path) -> dict:
    import re as _re, subprocess as _sp
    err = _sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
                  capture_output=True, text=True).stderr
    t = err[err.rfind("Summary:"):]
    g = lambda k: float(_re.search(k + r":\s*(-?[\d.]+)", t).group(1))
    return {"I": g("I"), "LRA": g("LRA"), "TP": g("Peak")}


def _loudnorm(wav: Path, target: float = -14.0, tp: float = -1.0, headroom: float | None = None) -> None:
    """拉到 target LUFS、真峰 ≤ tp dBTP（2026-11-19 改）：整体线性增益 + 4 倍过采样限幅，不用 loudnorm 的动态模式——
    它在真峰超标时会退成动态压缩，把刚拉开的段落起伏（LRA）又压平。限幅后再量一遍，差多少补多少（最多 3 轮）。
    未归一的原混音留在 mix.pre.wav，mux() 编码后真峰还超就加大 headroom 从它重做。"""
    src = wav.with_suffix(".pre.wav")
    if headroom is None:          # 第一次：刚混好的 wav 挪成 pre
        wav.replace(src)
        headroom = AAC_HEADROOM
    m0 = _measure(src)
    tpw = tp - headroom
    gain, ceil = target - m0["I"], tpw - 0.3
    for _ in range(3):
        af = (f"aresample=192000,volume={gain:.3f}dB,alimiter=limit={10 ** (ceil / 20):.4f}:attack=5:release=80:level=disabled,"
              f"aresample=48000")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-sample_fmt", "s16", str(wav)], capture=True)
        m = _measure(wav)
        if abs(m["I"] - target) <= 0.3 and m["TP"] <= tpw:
            break
        gain += target - m["I"]
        if m["TP"] > tpw:
            ceil -= m["TP"] - tpw + 0.1
    log(ui.t(f"响度 {m0['I']:.1f} → {m['I']:.1f} LUFS，wav 真峰 {m['TP']:.1f} dBTP，LRA {m0['LRA']:.1f} → {m['LRA']:.1f} LU", f"Loudness {m0['I']:.1f} → {m['I']:.1f} LUFS, wav true peak {m['TP']:.1f} dBTP, LRA {m0['LRA']:.1f} → {m['LRA']:.1f} LU"))


def build_mix(ep: Episode, script: Script) -> Path:
    seg = read_json(ep.segments)
    duration = float(seg["duration"])
    n = int(round(duration * SR))
    music = script.music
    natural = music.get("natural") is True
    voice = _read_wav(ep.master_wav)[:n]
    voice = np.pad(voice, ((0, n - len(voice)), (0, 0)))
    if not natural:
        voice = voice * _voice_envelope(n, script, seg["segments"])[:, None]

    human_bgm = next((p for p in ep.audio_dir.glob("bgm.*") if p.suffix in (".wav", ".mp3", ".m4a", ".flac")), None)
    platform = str(music.get("mode", "")) in ("platform", "pick")   # pick：先出不带音乐的，再交给 millen-tunereel 铺现成的歌（vidfactory/siblings.py）
    scored = str(music.get("mode", "")) == "score"
    if scored:
        secs, last = [], "hook"
        for ln, s in zip(script.lines, seg["segments"]):
            last = ln.beat or last
            secs.append({"start": float(s["start"]), "beat": last})
        score_mod.render_score(secs, duration, ep.bgm_wav, bpm=float(music.get("bpm", 113)), seed=int(music.get("seed", 3)))
        log(ui.t("配乐：按情绪曲线编曲 ", "Music: arranged along the mood curve ") + " → ".join(f"{x['beat']}@{x['start']:.1f}" for x in secs))
        bed = _read_wav(ep.bgm_wav)[:n]
    elif str(music.get("mode", "")) == "gen":
        secs, last = [], "hook"
        for ln, s in zip(script.lines, seg["segments"]):
            last = ln.beat or last
            secs.append({"start": float(s["start"]), "beat": last, "speech_end": float(s["speech_end"]),
                         "silent": bool(s.get("silent")), "silence_before": float(s.get("silence_before") or 0)})
        drop_t = (next((x["start"] for x in secs if x["beat"] == "drop"), secs[0]["start"])
                  if natural else next(x["start"] for x in secs if x["beat"] == "drop"))
        bpm = float(music.get("bpm", 110))
        cands = sorted((ep.audio_dir / "gen").glob("*.wav"))
        pick = music.get("gen", {}).get("pick")
        if pick:
            cands = [c for c in cands if c.name == pick] or cands
        best = None
        for c in cands:
            b, info = genbed.place(_read_wav(c), SR, bpm, drop_t, duration)
            log(ui.t(f"  候选 {c.name}：副歌进场 {info['entry']:.2f}s，能量跳 {info['jump_db']:+.1f} dB，从原曲 {info['start']:.2f}s 起放", f"  Candidate {c.name}: chorus enters at {info['entry']:.2f}s, energy jump {info['jump_db']:+.1f} dB, plays from {info['start']:.2f}s of the track"))
            if best is None or info["jump_db"] > best[1]["jump_db"]:
                best = (b, info, c)
        if best is None:
            raise SystemExit(ui.t("music.mode=gen 但 audio/gen/ 里没有生成曲，先跑 tools/gen_music.py", "music.mode=gen but audio/gen/ has no generated track. Run tools/gen_music.py first."))
        bed = _natural_gen_bed(best[0], voice) if natural else genbed.automate(best[0], SR, secs, duration, voice=voice)
        log(ui.t(f"配乐：ACE-Step 生成曲 {best[2].name}，副歌对到第一个爆点 {drop_t:.2f}s", f"Music: ACE-Step track {best[2].name}, chorus aligned to the first drop at {drop_t:.2f}s"))
    elif platform:
        # 平台曲库（例如抖音）的歌只授权在站内用、不能下载混进成片：成片只留旁白 + 音效，发布时在平台里「选择音乐」加上
        if music.get("mode") == "pick":
            log(ui.t("配乐交给 millen-tunereel：这一步只混旁白和音效，出完再铺它挑的现成音乐", "Music is left to millen-tunereel: this step mixes only voice and sound effects; the chosen track is laid afterwards."))
        else:
            log(ui.t("BGM 走平台曲库：成片不混配乐，发布时在平台里添加（见 episodes/<slug>/发布配乐.md）", "BGM comes from the platform library: no music in the video; add it when posting (see episodes/<slug>/发布配乐.md)."))
        bed = np.zeros((n, 2), dtype=np.float32)
    elif human_bgm:
        log(ui.t(f"BGM 用人工提供的 {human_bgm.name}（循环裁到 {duration:.1f}s）", f"BGM: using the supplied {human_bgm.name} (looped and trimmed to {duration:.1f}s)"))
        b = _read_wav(human_bgm)
        reps = int(np.ceil(n / max(1, len(b))))
        bed = np.tile(b, (reps, 1))[:n]
    else:
        log(ui.t(f"BGM 程序合成 {duration:.1f}s @ {music.get('bpm', 100)} BPM（seed {music.get('seed', 0)}）", f"BGM: synthesized {duration:.1f}s @ {music.get('bpm', 100)} BPM (seed {music.get('seed', 0)})"))
        bgm_mod.render_bgm(duration, ep.bgm_wav, bpm=float(music.get("bpm", 100)), seed=int(music.get("seed", 0)), sr=SR)
        bed = _read_wav(ep.bgm_wav)[:n]
    bed = np.pad(bed, ((0, n - len(bed)), (0, 0)))
    gate = np.ones(n, dtype=np.float32) if natural else _silence_gate(n, seg["segments"])
    if natural:
        env = _natural_duck_envelope(n, seg["segments"], float(music.get("duck_db", -10)),
                                     float(music.get("duck_ramp", 0.15)))
        bed = bed * env[:, None]
        if str(music.get("mode", "")) != "gen":
            bed *= _db(float(music.get("bed_db", -16)))
    elif str(music.get("mode", "")) != "gen":  # gen 模式在 genbed.automate 里已按人声定好响度、做好真静默
        env = _duck_envelope(n, seg["segments"], float(music.get("duck_db", -10)), float(music.get("pause_lift_db", 3)))
        bed = bed * env[:, None] * _db(float(music.get("bed_db", -16))) * gate[:, None]
    _write_wav(ep.audio_dir / "bed.wav", bed)   # 配乐单轨（tools/sound_report.py 分轨核对静默用）

    events = []
    for ln, s in zip(script.lines, seg["segments"]):
        for e in ln.sfx:
            events.append({**e, "at": float(s["start"]) + float(e["at"])})
    if events:
        sfx_mod.render_track(events, duration, ep.sfx_wav, sr=SR, seed=int(music.get("seed", 0)))
        fx = _read_wav(ep.sfx_wav)[:n]
        fx = np.pad(fx, ((0, n - len(fx)), (0, 0))) * gate[:, None]   # 真静默段音效也停（混响尾巴一起掐掉）
        log(ui.t(f"音效 {len(events)} 个事件", f"Sound effects: {len(events)} events"))
    else:
        fx = np.zeros_like(voice)

    mix = voice + bed + fx
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > _db(-1.0):
        mix = np.tanh(mix / peak * 1.2) * _db(-1.0) / np.tanh(1.2)
    _write_wav(ep.mix_wav, mix)
    _loudnorm(ep.mix_wav, float(music.get("lufs", -14)), float(music.get("true_peak", -1.0)))
    bgm_desc = ui.t("不混配乐（交给 millen-tunereel 铺）", "no music (millen-tunereel lays it)") if music.get("mode") == "pick" else ui.t("不混配乐（发布时在抖音加）", "no music (added on the platform when posting)") if platform else ui.t("ACE-Step 生成曲", "ACE-Step track") if music.get("mode") == "gen" else ui.t(f"BGM({music.get('bed_db', -16)} dB, 说话时 {music.get('duck_db', -10)} dB)", f"BGM({music.get('bed_db', -16)} dB, {music.get('duck_db', -10)} dB under speech)")
    log(ui.t(f"mix.wav：旁白 + {bgm_desc} + 音效，峰值 {20*np.log10(float(np.max(np.abs(mix)))+1e-9):.1f} dBFS", f"mix.wav: voice + {bgm_desc} + sound effects, peak {20*np.log10(float(np.max(np.abs(mix)))+1e-9):.1f} dBFS"))
    return ep.mix_wav


def mux(ep: Episode, script: Script | None = None) -> None:
    need("ffmpeg")
    if not ep.video.exists():
        raise StageError(ui.t("没有 visuals/video.mp4，先跑 ./vf visuals <slug>", "No visuals/video.mp4. Run ./vf visuals <slug> first."))
    if not ep.master_wav.exists():
        raise StageError(ui.t("没有 audio/master.wav，先跑 ./vf tts <slug>", "No audio/master.wav. Run ./vf tts <slug> first."))
    if script is None:
        from .schema import load_script
        script = load_script(ep.script)
    audio = build_mix(ep, script)
    music = script.music
    target, tp, headroom = float(music.get("lufs", -14)), float(music.get("true_peak", -1.0)), AAC_HEADROOM
    for k in range(3):   # 编码后量成片真峰：AAC 会把限幅后的尖峰抬高，超了就多留余量从 mix.pre.wav 重做
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ep.video), "-i", str(audio),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
             "-movflags", "+faststart", str(ep.final)], capture=True)
        m = _measure(ep.final)
        log(ui.t(f"成片：{m['I']:.1f} LUFS，真峰 {m['TP']:.1f} dBTP，LRA {m['LRA']:.1f} LU", f"Final video: {m['I']:.1f} LUFS, true peak {m['TP']:.1f} dBTP, LRA {m['LRA']:.1f} LU"))
        if m["TP"] <= tp or k == 2:
            break
        headroom += m["TP"] - tp + 0.2
        _loudnorm(audio, target, tp, headroom)
    if m["TP"] > tp:
        log(ui.t(f"⚠ 成片真峰 {m['TP']:.1f} dBTP 仍高于 {tp}", f"⚠ Final true peak {m['TP']:.1f} dBTP is still above {tp}"))
    if music.get("mode") == "pick":   # 已经有点歌单（第一次配过、或返工重出）：按同一份点歌单把歌重铺上
        from . import siblings
        siblings.lay(ep.dir, log=log)
    log(f"final.mp4 → {ep.final}")
