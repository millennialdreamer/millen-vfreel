"""按情绪曲线编曲的配乐。

每句在 script.json 里标 `beat`（情绪角色），配乐按段落变织体，而不是整首一个循环：
  hook    钩子：低频 drone + 心跳（lub-dub）+ 钟摆 tick，压着、悬着
  build   蓄力：琶音进来、低通逐句打开、kick 四分；下一个 drop 前 1 小节军鼓滚奏 + 上升噪声
  drop    爆点：前 0.32 秒全静（吸气）→ 低频重击 + 镲 + 全和弦砸下，四踩 kick + 八分贝斯 + 亮琶音
  breath  留白：只剩柔 pad + 稀疏钢琴，没有鼓
  payoff  收尾：转大三和弦（皮卡第三度）+ 钟声 + 长尾淡出
只用 numpy/scipy，全部按 seed 可复现。每个段落自己的节拍网格从段落起点算（爆点永远落在重拍上）。
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
from scipy import signal

SR = 48000
PROG = [(0, 3, 7), (8, 12, 15), (3, 7, 10), (10, 14, 17)]  # i VI III VII（小调）


def _db(x: float) -> float:
    return float(10 ** (x / 20))


def _add(buf, x, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 >= len(buf) or len(x) == 0:
        return
    s = 0
    if i0 < 0:
        s, i0 = -i0, 0
    m = min(len(x) - s, len(buf) - i0)
    if m <= 0:
        return
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[i0:i0 + m, 0] += x[s:s + m] * gain * l * 1.414
    buf[i0:i0 + m, 1] += x[s:s + m] * gain * r * 1.414


def _env(n, a=0.005, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(t / max(a, 1e-4), 1) * np.exp(-t / d)


def kick(rng):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 48 + 110 * np.exp(-t / 0.035)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    x[:int(0.004 * SR)] += rng.standard_normal(int(0.004 * SR)) * 0.3
    return x * 0.9


def heart(rng):  # lub-dub
    a = kick(rng) * 0.7
    out = np.zeros(int(0.6 * SR)); out[:len(a)] += a
    b = kick(rng) * 0.45; i = int(0.18 * SR); out[i:i + len(b)] += b[:len(out) - i]
    sos = signal.butter(2, 180, "lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, out) * 1.6


def tick(rng, f=2400):
    n = int(0.05 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * rng.standard_normal(n)) * np.exp(-t / 0.008) * 0.35


def hat(rng, open_=False):
    n = int((0.18 if open_ else 0.04) * SR)
    x = signal.sosfilt(signal.butter(2, 7000, "highpass", fs=SR, output="sos"), rng.standard_normal(n))
    return x * np.exp(-np.arange(n) / SR / (0.06 if open_ else 0.01)) * 0.22


def snare(rng, g=1.0):
    n = int(0.2 * SR); t = np.arange(n) / SR
    nz = signal.sosfilt(signal.butter(2, [1500, 8000], "bandpass", fs=SR, output="sos"), rng.standard_normal(n))
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.03)
    return (nz * np.exp(-t / 0.05) * 0.5 + body * 0.4) * g


def saw_note(f, dur, cutoff=1800, a=0.01, d=None, detune=7):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum(signal.sawtooth(2 * np.pi * f * 2 ** (c / 1200) * t) for c in (-detune, 0, detune)) / 3
    x = signal.sosfilt(signal.butter(2, min(cutoff, SR / 2 - 100), "lowpass", fs=SR, output="sos"), x)
    e = np.minimum(t / a, 1) * (np.exp(-t / d) if d else np.clip((dur - t) / 0.08, 0, 1))
    return x * e


def piano(f, dur=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    x = sum((0.6 ** (k - 1)) * np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) * np.exp(-t / (1.2 / k)) for k in range(1, 7))
    return x * np.minimum(t / 0.003, 1) * 0.5


def bell(f, dur=4.0):
    n = int(dur * SR); t = np.arange(n) / SR
    return sum(g * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (dur / (1 + r))) for r, g in ((1, 1), (2.76, .5), (5.4, .25), (8.9, .12))) * 0.35


def boom(rng):
    n = int(2.2 * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-t / 0.08)) / SR) * np.exp(-t / 0.7)
    crash = signal.sosfilt(signal.butter(2, 3000, "highpass", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.6) * 0.35
    return sub * 1.1 + crash


def riser(rng, dur):
    n = int(dur * SR); t = np.arange(n) / SR; p = t / dur
    nz = rng.standard_normal(n); out = np.zeros(n); blk = 1024
    for b in range(0, n, blk):
        fc = 400 * (12000 / 400) ** p[min(b, n - 1)]
        sos = signal.butter(2, [fc * 0.7, min(fc * 1.3, SR / 2 - 200)], "bandpass", fs=SR, output="sos")
        out[b:b + blk] = signal.sosfilt(sos, nz[b:b + blk])
    tone = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (p * 3)) / SR) * 0.3
    return (out * 0.8 + tone) * p ** 2


def pad(chord, root, dur, cutoff=900, gain=1.0):
    return sum(saw_note(root * 2 * 2 ** (iv / 12), dur + 0.6, cutoff, a=0.4, detune=12) for iv in chord) * 0.35 * gain


def reverb(x, t60=2.8, wet=0.3, seed=5):
    rng = np.random.default_rng(seed); n = int(t60 * SR); t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / t60)[:, None]
    ir = signal.sosfilt(signal.butter(2, 5000, "lowpass", fs=SR, output="sos"), ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(0, keepdims=True))
    wetsig = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], 1)
    return x * (1 - wet) + wetsig * wet


def render_score(sections: list[dict], duration: float, out_wav: Path, bpm: float = 113, root_hz: float = 146.83, seed: int = 3) -> Path:
    """sections: [{start, end, beat}]，按时间排序。返回写好的 wav 路径。"""
    rng = np.random.default_rng(seed)
    n = int(round(duration * SR))
    dry = np.zeros((n, 2)); verb = np.zeros((n, 2))
    B = 60 / bpm
    K, H = kick(rng), heart(rng)
    drops = [s["start"] for s in sections if s["beat"] == "drop" and s["start"] > 0.05]
    build_run = 0
    chord_i = 0
    for si, s in enumerate(sections):
        a, b, kind = s["start"], (sections[si + 1]["start"] if si + 1 < len(sections) else duration), s["beat"]
        nxt = sections[si + 1]["beat"] if si + 1 < len(sections) else None
        build_run = build_run + 1 if kind == "build" else 0
        nb = int(np.ceil((b - a) / B))
        payoff = kind == "payoff"
        for k in range(nb):
            t = a + k * B
            if t >= b - 1e-6:
                break
            if k % 4 == 0:  # 每小节换和弦
                ch = PROG[chord_i % 4]
                if payoff:
                    ch = (0, 4, 7) if (chord_i % 2 == 0) else (5, 9, 12)
                chord_i += 1
                cut = {"hook": 500, "build": 700 + 500 * min(build_run, 4), "drop": 3200, "breath": 600, "payoff": 1600}.get(kind, 900)
                g = {"hook": .55, "build": .8, "drop": 1.0, "breath": .7, "payoff": .9}.get(kind, .7)
                _add(verb, pad(ch, root_hz, min(4 * B, b - t), cut, g), t, 1.0, 0)
                if kind in ("drop", "build"):
                    _add(dry, saw_note(root_hz / 2 * 2 ** (ch[0] / 12), min(4 * B, b - t), 300) * (0.9 if kind == "drop" else 0.5), t, 1.0, 0)
            if kind == "hook":
                if k % 2 == 0:
                    _add(dry, H, t, 0.9)
                _add(dry, tick(rng, 2400 if k % 2 == 0 else 1800), t, 0.5, -0.4 if k % 2 else 0.4)
            elif kind == "build":
                _add(dry, K, t, 0.75)
                if k % 2 == 1:
                    _add(dry, hat(rng), t, 1.0, 0.3)
                for q in range(2 if build_run < 2 else 4):  # 八分→十六分琶音
                    iv = rng.choice(PROG[(chord_i - 1) % 4] + (12,))
                    _add(verb, saw_note(root_hz * 4 * 2 ** (iv / 12), 0.18, 1500 + 800 * build_run, d=0.09), t + q * B / (2 if build_run < 2 else 4), 0.28, rng.uniform(-.6, .6))
            elif kind == "drop":
                _add(dry, K, t, 1.0)
                _add(dry, hat(rng, open_=True), t + B / 2, 1.0, 0.25)
                if k % 2 == 1:
                    _add(dry, snare(rng), t, 0.8)
                for q in range(4):
                    iv = rng.choice(PROG[(chord_i - 1) % 4] + (12, 15))
                    _add(verb, saw_note(root_hz * 4 * 2 ** (iv / 12), 0.16, 4000, d=0.08), t + q * B / 4, 0.3, rng.uniform(-.7, .7))
                if k % 2 == 0:  # 八分贝斯
                    pass
            elif kind == "breath":
                if k % 2 == 0:
                    iv = rng.choice(PROG[(chord_i - 1) % 4])
                    _add(verb, piano(root_hz * 2 * 2 ** (iv / 12)), t, 0.55, rng.uniform(-.3, .3))
            elif payoff:
                if k % 2 == 0:
                    iv = rng.choice((0, 4, 7, 12))
                    _add(verb, piano(root_hz * 2 * 2 ** (iv / 12)), t, 0.5, rng.uniform(-.3, .3))
        if kind == "drop" and a > 0.05:
            _add(dry, boom(rng), a, 1.2)
            _add(verb, pad(PROG[(chord_i - 1) % 4], root_hz, 1.2, 5000, 1.6), a, 1.0)
        if payoff:
            _add(verb, bell(root_hz * 4), a, 0.8)
            _add(verb, bell(root_hz * 4 * 2 ** (7 / 12)), a + 2 * B, 0.5)
        # 进爆点前：1 小节军鼓滚奏 + 上升噪声
        if nxt == "drop":
            roll0 = max(a, b - 4 * B)
            m = int((b - 0.32 - roll0) / (B / 4))
            for q in range(max(0, m)):
                _add(dry, snare(rng, 0.25 + 0.75 * q / max(1, m)), roll0 + q * B / 4, 0.55)
            rd = max(0.6, min(2.5, b - a - 0.32))
            _add(dry, riser(rng, rd), b - 0.32 - rd, 0.6)
    mix = dry + reverb(verb, seed=seed)
    # 情绪音量曲线：蓄力段逐句渐强到爆点，爆点后 2 秒回落，留白压低
    gcurve = np.ones(n)
    run_total = {}
    for si, s in enumerate(sections):
        a0 = s["start"]; b0 = sections[si + 1]["start"] if si + 1 < len(sections) else duration
        i0, i1 = int(a0 * SR), min(n, int(b0 * SR))
        if i1 <= i0:
            continue
        kind = s["beat"]
        if kind == "build":
            j = si
            while j > 0 and sections[j - 1]["beat"] == "build":
                j -= 1
            k = si
            while k + 1 < len(sections) and sections[k + 1]["beat"] == "build":
                k += 1
            ra = sections[j]["start"]; rb = sections[k + 1]["start"] if k + 1 < len(sections) else duration
            tt = (np.arange(i0, i1) / SR - ra) / max(0.1, rb - ra)
            gcurve[i0:i1] = 10 ** ((-5 + 8 * tt) / 20)
        elif kind == "drop":
            tt = np.arange(i1 - i0) / SR
            gcurve[i0:i1] = 10 ** (2.5 * np.exp(-tt / 2.0) / 20)
        elif kind == "breath":
            gcurve[i0:i1] = _db(-4)
        elif kind == "hook":
            gcurve[i0:i1] = _db(-2)
    k = int(0.12 * SR)
    gcurve = np.convolve(gcurve, np.ones(k) / k, mode="same")
    mix *= gcurve[:, None]
    # 爆点前吸气：0.32 秒全静
    for d in drops:
        i0, i1 = int((d - 0.32) * SR), int(d * SR)
        r = int(0.01 * SR)
        if i0 > r:
            mix[i0 - r:i0] *= np.linspace(1, 0, r)[:, None]
            mix[i0:i1] = 0
    mix = signal.sosfilt(signal.butter(2, 28, "highpass", fs=SR, output="sos"), mix, axis=0)
    # 结尾 1.5 秒淡出
    f = int(min(1.5, duration / 4) * SR)
    mix[-f:] *= np.linspace(1, 0, f)[:, None]
    rms = float(np.sqrt((mix ** 2).mean())) or 1
    mix *= _db(-18) / rms
    c = _db(-2)
    mix = c * np.tanh(mix / c)
    out_wav = Path(out_wav); out_wav.parent.mkdir(parents=True, exist_ok=True)
    import wave
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    return out_wav
