"""事件音效合成与音效轨拼装。

只用 numpy + scipy，标准库 wave 写 16-bit PCM 立体声 wav。
所有随机量都来自显式的 numpy.random.default_rng(seed)，结果可复现。
"""
from __future__ import annotations

import argparse
import wave
from pathlib import Path

import numpy as np
from scipy import signal

from .util import log
from . import ui


# 事件名 -> 默认峰值增益（dBFS）
EVENTS: dict[str, float] = {
    "tick": -20.0,
    "count": -24.0,
    "rise": -18.0,
    "whoosh": -18.0,
    "thud": -12.0,
    "chord": -16.0,
    "shimmer": -22.0,
    "hush": 0.0,
}

# 小调五声音阶（半音）。音效和 BGM 同调（bgm.py 默认 D 小调，根音 146.83 Hz）：
# 2026-11-06 发现原来按 C 大调取音，和 D 小调 BGM 一起响会打架（参考 vibe-knowledge-film/engine/audio.py：音高跟和弦走）
MINOR_PENTATONIC = (0, 3, 5, 7, 10)
KEY_ROOT_HZ = 146.83


def _db_to_amp(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _write_wav(path: Path | str, data: np.ndarray, sr: int) -> Path:
    """把 (n, 2) 浮点立体声写成 16-bit PCM wav，返回路径。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = np.asarray(data, dtype=np.float64)
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    if data.shape[0] == 0:
        data = np.zeros((0, 2), dtype=np.float64)

    pcm = np.round(np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(int(sr))
        out.writeframes(pcm.tobytes())
    return path


def _ensure_stereo(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    return x


def _norm_peak(x: np.ndarray, gain_db: float) -> np.ndarray:
    """把峰值归一到指定 dBFS，并转 float32。"""
    x = _ensure_stereo(x)
    if x.shape[0] == 0:
        return x.astype(np.float32)
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x = x * (_db_to_amp(gain_db) / peak)
    return x.astype(np.float32)


def _pitch_freq(pitch: int) -> float:
    """pitch 0..9 按 D 小调五声音阶映射到频率（D5 起跨两个八度）。"""
    p = int(np.clip(int(pitch), 0, 9))
    octave, degree = divmod(p, 5)
    semitones = MINOR_PENTATONIC[degree] + 12 * octave
    return KEY_ROOT_HZ * 4.0 * 2.0 ** (semitones / 12.0)


def _noise_click(sr: int, rng: np.random.Generator, dur: float = 0.002,
                 cutoff: float = 2000.0, decay: float = 0.0004) -> np.ndarray:
    """很短的高通噪声 click。"""
    n = max(1, int(round(dur * sr)))
    noise = rng.standard_normal(n)
    sos = signal.butter(4, cutoff, btype="highpass", fs=sr, output="sos")
    noise = signal.sosfilt(sos, noise)
    t = np.arange(n) / sr
    return noise * np.exp(-t / decay)


def _tick(sr: int, rng: np.random.Generator, pitch: int,
          dur: float, decay: float, with_third: bool) -> np.ndarray:
    """短促有音高的“嗒”：正弦 + 泛音 + 极短噪声 click。"""
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    f = _pitch_freq(pitch)
    env = np.exp(-t / decay)
    x = np.sin(2.0 * np.pi * f * t) * env
    x += 0.50 * np.sin(2.0 * np.pi * 2.0 * f * t) * env
    if with_third:
        x += 0.25 * np.sin(2.0 * np.pi * 3.0 * f * t) * env

    click = _noise_click(sr, rng)
    m = min(n, click.shape[0])
    x[:m] += 0.60 * click[:m]

    fade = min(n, int(0.005 * sr))
    if fade > 1:
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    return x


def _rise(sr: int, rng: np.random.Generator) -> np.ndarray:
    """0.7 s 向上滑音：220 → 880 Hz 指数扫频，带轻微混响尾巴。"""
    dur = 0.7
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    freq = 220.0 * (4.0 ** (t / dur))
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.minimum(t / 0.010, 1.0)
    fade = min(n, int(0.080 * sr))
    if fade > 1:
        env[-fade:] *= np.linspace(1.0, 0.0, fade)
    x = np.sin(phase) * env

    y = np.zeros((n, 2), dtype=np.float64)
    y[:, 0] += x
    y[:, 1] += x
    # 左右不同的几个延迟抽头，模拟很轻的混响
    for delay, gain in ((0.070, 0.30), (0.130, 0.16), (0.210, 0.08)):
        d = int(round(delay * sr))
        if d < n:
            y[d:, 0] += x[:n - d] * gain
        d2 = int(round((delay + 0.012) * sr))
        if d2 < n:
            y[d2:, 1] += x[:n - d2] * gain * 0.9
    return y


def _whoosh(sr: int, rng: np.random.Generator) -> np.ndarray:
    """0.5 s 白噪带通，中心频率 300 Hz → 3 kHz → 回落，Hann 包络。"""
    dur = 0.5
    n = int(round(dur * sr))
    x = rng.standard_normal((n, 2))
    y = np.zeros_like(x)
    block = 256
    zis: list[np.ndarray | None] = [None, None]

    for b0 in range(0, n, block):
        b1 = min(n, b0 + block)
        t_mid = 0.5 * (b0 + b1) / sr
        center = 300.0 + 2700.0 * np.sin(np.pi * t_mid / dur)
        low = max(40.0, center / 2.0)
        high = min(sr * 0.45, center * 2.0)
        if low >= high:
            continue
        sos = signal.butter(2, (low, high), btype="bandpass",
                            fs=sr, output="sos")
        if zis[0] is None:
            zis = [np.zeros((sos.shape[0], 2), dtype=np.float64)
                   for _ in range(2)]
        for ch in range(2):
            y[b0:b1, ch], zis[ch] = signal.sosfilt(
                sos, x[b0:b1, ch], zi=zis[ch])

    y *= np.hanning(n)[:, None]
    return y


def _thud(sr: int, rng: np.random.Generator) -> np.ndarray:
    """低频冲击：正弦 90 → 45 Hz 下滑 + 短噪声瞬态，0.5 s 衰减。"""
    dur = 0.5
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    freq = 45.0 + 45.0 * np.exp(-t / 0.060)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.exp(-t / 0.120)
    x = np.sin(phase) * env

    click = _noise_click(sr, rng, dur=0.030, cutoff=300.0, decay=0.008)
    # 低频冲击的噪声瞬态用低通，避免太“嘶”
    sos = signal.butter(2, 1200.0, btype="lowpass", fs=sr, output="sos")
    click = signal.sosfilt(sos, click)
    m = min(n, click.shape[0])
    x[:m] += 0.6 * click[:m]

    fade = min(n, int(0.010 * sr))
    if fade > 1:
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    return x


def _chord(sr: int, rng: np.random.Generator, root_hz: float) -> np.ndarray:
    """钟一样的和弦垫：根音、五度、八度、九度，8 s 指数衰减。"""
    dur = 8.0
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    vibrato = 2.0 * np.pi * 4.3 * t
    # 4.3 Hz 轻微颤音：瞬时频率偏移 ±1.5 Hz
    vib_phase = (1.5 / 4.3) * np.sin(vibrato)
    env = np.exp(-t / 2.5)

    y = np.zeros((n, 2), dtype=np.float64)
    pans = ((0.80, 0.35), (0.50, 0.50), (0.35, 0.80), (0.25, 0.70))
    for interval, (gl, gr) in zip((0, 7, 12, 14), pans):
        f = root_hz * 2.0 ** (interval / 12.0)
        phase = 2.0 * np.pi * f * t + vib_phase
        tone = (np.sin(phase) + 0.30 * np.sin(2.0 * phase)) * env
        y[:, 0] += tone * gl
        y[:, 1] += tone * gr

    fade = min(n, int(0.020 * sr))
    if fade > 1:
        y[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    return y


def _shimmer(sr: int, rng: np.random.Generator) -> np.ndarray:
    """高频闪光：6 个随机 2–6 kHz 正弦，0.8 s 快衰减。"""
    dur = 0.8
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    y = np.zeros((n, 2), dtype=np.float64)

    for _ in range(6):
        f = float(rng.uniform(2000.0, 6000.0))
        start = float(rng.uniform(0.0, 0.20))
        local = t - start
        env = np.where(local >= 0.0,
                       np.exp(-np.maximum(local, 0.0) / 0.080), 0.0)
        env *= np.clip(local / 0.003, 0.0, 1.0)
        tone = np.sin(2.0 * np.pi * f * t) * env
        pan = rng.uniform(0.25, 0.85)
        y[:, 0] += tone * pan
        y[:, 1] += tone * (1.0 - pan * 0.6)
    return y


def render_event(name: str, sr: int = 48000, seed: int = 0,
                 **params) -> np.ndarray:
    """合成单个事件，返回 (n, 2) float32，峰值归一到事件默认 dB。"""
    if name not in EVENTS:
        raise ValueError(ui.t(f"未知事件 {name!r}，可选：{', '.join(EVENTS)}", f"Unknown sound event {name!r}. Choose one of: {', '.join(EVENTS)}"))

    gain_db = float(params.pop("gain_db", EVENTS[name]))
    if name == "hush":
        return np.zeros((0, 2), dtype=np.float32)

    rng = np.random.default_rng(seed)

    if name in ("tick", "count"):
        pitch = int(params.get("pitch", 0))
        if name == "tick":
            x = _tick(sr, rng, pitch, dur=0.4, decay=0.090,
                      with_third=True)
        else:
            x = _tick(sr, rng, pitch, dur=0.12, decay=0.030,
                      with_third=False)
    elif name == "rise":
        x = _rise(sr, rng)
    elif name == "whoosh":
        x = _whoosh(sr, rng)
    elif name == "thud":
        x = _thud(sr, rng)
    elif name == "chord":
        root_hz = float(params.get("root_hz", KEY_ROOT_HZ * 2.0))
        x = _chord(sr, rng, root_hz)
    elif name == "shimmer":
        x = _shimmer(sr, rng)
    else:  # pragma: no cover - 上面的分支已覆盖 EVENTS
        raise ValueError(ui.t(f"未实现的事件 {name!r}", f"Sound event not implemented: {name!r}"))

    return _norm_peak(x, gain_db)


def _reverb_ir(sr: int, t60: float = 3.6, seed: int = 7) -> np.ndarray:
    """立体声混响脉冲：去相关白噪 × 指数衰减（t60 秒降 60 dB），低通 5.2 kHz，前 12 ms 渐入，能量归一。
    参数照 vibe-knowledge-film/engine/audio.py reverb(t60=3.6, wet=.42)。"""
    from scipy.signal import butter, lfilter
    rng = np.random.default_rng(seed)
    n = int(t60 * sr)
    t = np.arange(n) / sr
    env = np.exp(-6.9078 * t / t60) * np.minimum(1.0, t / 0.012)
    ir = rng.standard_normal((n, 2)) * env[:, None]
    b, a = butter(2, 5200 / (sr / 2), "low")
    ir = lfilter(b, a, ir, axis=0)
    return ir / np.sqrt(np.sum(ir ** 2, axis=0, keepdims=True))


def _apply_reverb(buf: np.ndarray, sr: int, wet: float = 0.42, t60: float = 3.6) -> np.ndarray:
    from scipy.signal import fftconvolve
    ir = _reverb_ir(sr, t60)
    tail = np.stack([fftconvolve(buf[:, c], ir[:, c])[: len(buf)] for c in range(2)], axis=1)
    return (1.0 - wet * 0.5) * buf + wet * tail


def render_track(events: list[dict], duration_sec: float, out_wav,
                 sr: int = 48000, seed: int = 0, reverb: bool = True) -> Path:
    """把事件按 at 秒叠加成音效轨，软限幅后写 16-bit 立体声 wav。"""
    sr = int(sr)
    n = int(round(float(duration_sec) * sr))
    buf = np.zeros((n, 2), dtype=np.float64)

    for i, ev in enumerate(events):
        name = ev["name"]
        at = float(ev.get("at", 0.0))
        params = {k: v for k, v in ev.items() if k not in ("at", "name")}
        audio = render_event(name, sr=sr, seed=seed + i, **params)
        if audio.shape[0] == 0 or n == 0:
            continue

        i0 = int(round(at * sr))
        src = 0
        if i0 < 0:
            src = -i0
            i0 = 0
        if i0 >= n or src >= audio.shape[0]:
            continue
        m = min(audio.shape[0] - src, n - i0)
        if m <= 0:
            continue
        seg = audio[src:src + m].astype(np.float64)
        # 每个事件左右错开一点（等功率声像），不让所有声音挤在正中（参考 audio.py：每个事件都带 pan）
        pan = float(ev.get("pan", ((i * 0.37) % 1.0 - 0.5) * 0.6))
        gl, gr = np.cos((pan + 1) * np.pi / 4) * np.sqrt(2), np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        seg = seg * np.array([gl, gr])
        buf[i0:i0 + m] += seg

    if reverb and n > 0:
        buf = _apply_reverb(buf, sr)

    # 软限幅，峰值 ≤ -3 dBFS
    if n > 0:
        ceiling = _db_to_amp(-3.0)
        buf = ceiling * np.tanh(buf / ceiling)

    out_path = _write_wav(out_wav, buf, sr)
    log(ui.t(f"音效轨 {duration_sec:.2f}s / {len(events)} 个事件 -> {out_path}", f"Sound effects track {duration_sec:.2f}s / {len(events)} events -> {out_path}"))
    return out_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=ui.t("事件音效合成", "Synthesize sound effect events"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    demo = sub.add_parser("demo", help=ui.t("每隔 1.2 秒依次播放全部事件", "Play every event in turn, one every 1.2 seconds"))
    demo.add_argument("out_wav", help=ui.t("输出 wav 路径", "Output wav path"))
    demo.add_argument("--sr", type=int, default=48000)
    demo.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    if args.cmd == "demo":
        names = list(EVENTS)
        spacing = 1.2
        events = [{"at": i * spacing, "name": name}
                  for i, name in enumerate(names)]
        # 留够最后一个事件（chord 8 s）的余量
        duration = (len(names) - 1) * spacing + 8.5
        render_track(events, duration, args.out_wav,
                     sr=args.sr, seed=args.seed)


if __name__ == "__main__":
    main()
