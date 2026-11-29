"""ACE-Step 生成曲 → 对齐成片的配乐床（music.mode == "gen"）。
1) 按已知 BPM 在能量起音上扫一遍，找拍子相位；
2) 在每个小节线上算「后两小节能量 − 前两小节能量」，最大的那一跳就是副歌砸下来的点；
3) 平移整首，让这一跳落在第一个 drop 句的起点；多条候选选跳得最狠、且前面留得够长的那条；
4) 情绪自动化：音乐比人声低 REL[beat] dB（breath 更轻、drop 更满，2026-11-19 拉大落差让 LRA ≥6）；
   section 带 silence_before 的，起点前这段压到 SILENCE_GAIN（真静默），起点瞬间音乐回来；
   没有静默的 drop 前 0.32 秒收成近静（吸气）；片尾 0.8 秒淡出。"""
from __future__ import annotations
import numpy as np

FPS = 100  # 能量包络帧率

# —— 配乐段落起伏（集中调参）——
REL_DB = {"hook": -13.0, "build": -12.0, "drop": -7.0, "breath": -22.0, "payoff": -14.0}   # 说话时音乐比人声低多少 dB
LIFT_DB = {"hook": 2.0, "build": 2.0, "drop": 10.0, "breath": 6.0, "payoff": 2.0}       # 本句读完后的停顿里音乐抬多少 dB（drop 段更满）
SILENCE_GAIN = 10 ** (-60 / 20)   # 真静默段音乐增益（-60 dB ≈ 无声）
SILENCE_RAMP = 0.12               # 进静默前的渐出秒数（太短会"咔"一声）


def _env(a: np.ndarray, sr: int) -> np.ndarray:
    mono = a.mean(axis=1)
    hop = sr // FPS
    k = len(mono) // hop
    return np.sqrt((mono[: k * hop].reshape(k, hop) ** 2).mean(axis=1) + 1e-9)


def analyse(a: np.ndarray, sr: int, bpm: float) -> dict:
    e = _env(a, sr)
    le = np.log(e)
    onset = np.maximum(0, np.diff(le, prepend=le[0]))
    beat = 60.0 / bpm
    best, phase = -1.0, 0.0
    for ph in np.arange(0, beat, 0.01):  # 拍子相位
        idx = ((np.arange(ph, len(e) / FPS, beat)) * FPS).astype(int)
        idx = idx[idx < len(onset)]
        sc = onset[idx].mean()
        if sc > best:
            best, phase = sc, ph
    bar = beat * 4
    jumps = []
    for b in range(4):  # 小节相位（四个拍里哪个是一拍）
        for t in np.arange(phase + b * beat, len(e) / FPS - 2 * bar, bar):
            if t < 2 * bar:
                continue
            i, w = int(t * FPS), int(2 * bar * FPS)
            pre, post = le[i - w : i].mean(), le[i : i + w].mean()
            jumps.append((post - pre, float(t)))
    jumps.sort(reverse=True)
    keep = []  # 同一处的相邻拍只留最强的一个
    for j, t in jumps:
        if all(abs(t - u) > bar * 0.9 for _, u in keep):
            keep.append((j, t))
    jumps = keep
    return {"phase": float(phase), "jumps": jumps[:6], "len": len(e) / FPS}


def place(a: np.ndarray, sr: int, bpm: float, drop_t: float, duration: float) -> tuple[np.ndarray, dict]:
    """返回已平移、裁到 duration 的 (n,2) 床，以及对齐信息。"""
    info = analyse(a, sr, bpm)
    n = int(round(duration * sr))
    best = None
    for jump, t in info["jumps"]:
        start = t - drop_t           # 原曲从 start 秒开始放；负数 = 片头先空一小段再淡入
        if start < -1.5 or start + duration > info["len"] + 0.5:
            continue
        score = jump - (0.15 if start < 0 else 0)
        if best is None or score > best[0]:
            best = (score, jump, t, start)
    if best:
        _, jump, t, start = best
        s0 = int(start * sr)
        seg = a[max(0, s0) : max(0, s0) + n - max(0, -s0)]
        seg = np.pad(seg, ((max(0, -s0), 0), (0, 0)))
        seg = np.pad(seg, ((0, max(0, n - len(seg))), (0, 0)))[:n]
        if s0 < 0:  # 淡入
            k = -s0 + int(0.3 * sr)
            seg[:k] *= np.linspace(0, 1, k)[:, None]
        return seg, {"jump_db": float(jump * 20 / np.log(10)), "entry": t, "start": start}
    return np.zeros((n, 2), np.float32), {"jump_db": -99, "entry": 0, "start": 0}


def automate(bed: np.ndarray, sr: int, sections: list[dict], duration: float, voice: np.ndarray | None = None) -> np.ndarray:
    """sections: [{start, end, beat}]。有 voice 时按每句人声响度定音乐响度（音乐比人声低 REL[beat] dB），
    没人声的段（无旁白卡、片名卡）用全片人声均值做参照；增益限制在 -45..+15 dB（-30 会让副歌里的 breath 段压不下去），0.15 秒平滑。"""
    # 音乐相对人声的 dB（2026-11-19 前：hook -12 / build -9 / drop -6 / breath -12 / payoff -10）
    REL = REL_DB
    n = len(bed)
    rms = lambda x: float(np.sqrt((x ** 2).mean()) + 1e-9)
    vref = rms(voice[voice.any(axis=1)]) if voice is not None else 0.1
    g = np.ones(n, np.float32)
    for i, s in enumerate(sections):
        a = int(s["start"] * sr)
        b = int(sections[i + 1]["start"] * sr) if i + 1 < len(sections) else n
        if b <= a:
            continue
        se = s.get("speech_end")   # 有人声的句子只量说话那段（2026-11-19：整段量会被停顿/片尾稀释，payoff 人声只比音乐高 3 dB）
        c = int(float(se) * sr) if (se is not None and not s.get("silent")) else b
        c = c if c - a > int(0.3 * sr) else b
        v = rms(voice[a:c]) if voice is not None else vref
        v = v if v > vref * 0.3 else vref
        m = rms(bed[a:c])
        want = v * 10 ** (REL.get(s["beat"], -9.0) / 20)
        g[a:b] = float(np.clip(want / m, 10 ** (-45 / 20), 10 ** (15 / 20)))
        lift = LIFT_DB.get(s["beat"], 0.0)
        if se is not None and lift and not s.get("silent"):
            c, e = int((float(se) + 0.05) * sr), b - int(0.12 * sr)   # 下一句开口前 0.12 秒收回，别让平滑把抬起的音乐带进人声
            if c < e:
                g[c:e] *= 10 ** (lift / 20)
        elif s.get("silent") and lift:   # 无旁白卡（片名卡）整段都是音乐
            g[a:b] *= 10 ** (lift / 20)
    k = int(0.15 * sr)
    g = np.convolve(g, np.ones(k) / k, mode="same").astype(np.float32)
    for s in sections:  # 真静默：起点前 silence_before 秒压到近无声，ramp 渐出，起点 10 ms 内回来
        sb = float(s.get("silence_before") or 0)
        if sb <= 0:
            continue
        d = int(s["start"] * sr)
        a = max(0, d - int(sb * sr))
        r = min(a, int(SILENCE_RAMP * sr))
        g[a - r : a] *= np.linspace(1, SILENCE_GAIN, r)
        g[a:d] *= SILENCE_GAIN
        u = int(0.01 * sr)   # drop 那一刻音乐回来：抹掉 0.15 秒平滑造成的慢爬升
        tgt = g[min(n - 1, d + int(0.08 * sr))]
        g[d : d + u] = np.linspace(SILENCE_GAIN, tgt, len(g[d : d + u]))
        g[d + u : d + int(0.08 * sr)] = tgt
    for s in sections:  # drop 前吸气（已有真静默的跳过）
        if s["beat"] == "drop" and s["start"] > 0.5 and not s.get("silence_before"):
            d = int(s["start"] * sr)
            a = d - int(0.32 * sr)
            r = int(0.06 * sr)
            g[a - r : a] *= np.linspace(1, 0.08, r)
            g[a:d] *= 0.08
    f = int(0.8 * sr)
    g[-f:] *= np.linspace(1, 0, f)
    return bed * g[:, None]
