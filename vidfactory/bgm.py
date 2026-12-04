"""程序化合成“夜曲感”电子氛围 BGM。

只用 numpy + scipy，标准库 wave 写 16-bit PCM 立体声 wav。
所有随机量都来自显式的 numpy.random.default_rng(seed)，结果可复现。
"""
from __future__ import annotations

import argparse
import wave
from pathlib import Path

import numpy as np
from scipy import signal

from .util import log, write_json
from . import ui


# 和弦进行：i - VI - III - VII（相对根音的半音数，每个和弦 3 个音）
CHORDS = [
    (0, 3, 7),      # i
    (8, 12, 15),    # VI
    (3, 7, 10),     # III
    (10, 14, 17),   # VII
]

# 小调五声音阶
PENTATONIC_MINOR = (0, 3, 5, 7, 10)


def _db_to_amp(db: float) -> float:
    """分贝（dBFS）转线性幅度。"""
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


def _add_mono(buf: np.ndarray, mono: np.ndarray, start_sec: float, sr: int,
              gain: float = 1.0, pan: tuple[float, float] = (1.0, 1.0)) -> None:
    """把单声道片段叠加到立体声缓冲区，越界自动裁剪。"""
    n = buf.shape[0]
    i0 = int(round(start_sec * sr))
    src = 0
    if i0 < 0:
        src = -i0
        i0 = 0
    if i0 >= n or src >= mono.shape[0]:
        return
    m = min(mono.shape[0] - src, n - i0)
    if m <= 0:
        return
    buf[i0:i0 + m, 0] += mono[src:src + m] * gain * pan[0]
    buf[i0:i0 + m, 1] += mono[src:src + m] * gain * pan[1]


def _kick(sr: int, rng: np.random.Generator) -> np.ndarray:
    """心跳式 kick：120 Hz 快速下滑到 60 Hz，指数衰减。"""
    dur = 0.30
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    # 指数音高包络，时间常数 60 ms
    freq = 60.0 + 60.0 * np.exp(-t / 0.060)
    phase = 2.0 * np.pi * np.cumsum(freq) / sr
    env = np.exp(-t / 0.080)
    # 结尾 5 ms 淡出，避免爆音
    fade = min(n, int(0.005 * sr))
    if fade > 1:
        env[-fade:] *= np.linspace(1.0, 0.0, fade)
    x = np.sin(phase) * env
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x *= _db_to_amp(-16.0) / peak
    return x


def _hat(sr: int, rng: np.random.Generator) -> np.ndarray:
    """hi-hat 式 tick：白噪高通 6 kHz，25 ms 指数衰减。"""
    dur = 0.025
    n = int(round(dur * sr))
    noise = rng.standard_normal(n)
    sos = signal.butter(2, 6000.0, btype="highpass", fs=sr, output="sos")
    x = signal.sosfilt(sos, noise)
    t = np.arange(n) / sr
    x *= np.exp(-t / 0.006)
    fade = min(n, int(0.002 * sr))
    if fade > 1:
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x *= _db_to_amp(-30.0) / peak
    return x


def _pluck(freq: float, sr: int) -> np.ndarray:
    """带衰减的正弦 + 2 次泛音，作为琶音单音。"""
    dur = 0.35
    n = int(round(dur * sr))
    t = np.arange(n) / sr
    phase = 2.0 * np.pi * freq * t
    env = np.exp(-t / 0.10)
    harmonic_2 = np.exp(-t / 0.055)
    harmonic_3 = np.exp(-t / 0.035)
    x = (np.sin(phase)
         + 0.50 * np.sin(2.0 * phase) * harmonic_2
         + 0.25 * np.sin(3.0 * phase) * harmonic_3) * env
    fade = min(n, int(0.005 * sr))
    if fade > 1:
        x[-fade:] *= np.linspace(1.0, 0.0, fade)
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x *= _db_to_amp(-24.0) / peak
    return x


def _sweep_lowpass(x: np.ndarray, sr: int, bar_sec: float,
                   block: int = 2048) -> np.ndarray:
    """2 阶 butter 低通，截止频率随小节在 900–1600 Hz 之间缓慢往返。"""
    n = x.shape[0]
    if n == 0:
        return x
    y = np.zeros_like(x)
    sos0 = signal.butter(2, 900.0, btype="lowpass", fs=sr, output="sos")
    zis = [np.zeros((sos0.shape[0], 2), dtype=np.float64) for _ in range(2)]

    for b0 in range(0, n, block):
        b1 = min(n, b0 + block)
        t_mid = 0.5 * (b0 + b1) / sr
        # 每 4 小节一个完整循环：900 → 1600 → 900 Hz
        phase = 2.0 * np.pi * (t_mid / (4.0 * bar_sec))
        cutoff = 900.0 + 700.0 * (0.5 - 0.5 * np.cos(phase))
        sos = signal.butter(2, cutoff, btype="lowpass", fs=sr, output="sos")
        for ch in range(2):
            y[b0:b1, ch], zis[ch] = signal.sosfilt(
                sos, x[b0:b1, ch], zi=zis[ch])
    return y


def _build_pad(sr: int, n: int, duration_sec: float, root_hz: float,
               bar_sec: float) -> np.ndarray:
    """按 i-VI-III-VII 构造 pad，再低通、归一化并做 sidechain 抽吸。"""
    pad = np.zeros((n, 2), dtype=np.float64)
    chord_len = 2.0 * bar_sec
    n_chords = int(np.ceil(duration_sec / chord_len)) if duration_sec > 0 else 0

    for ci in range(n_chords):
        start = ci * chord_len
        i0 = int(round(start * sr))
        if i0 >= n:
            break
        seg_n = min(n - i0, int(round((chord_len + 1.5) * sr)))
        tt = np.arange(seg_n) / sr

        env = np.ones(seg_n, dtype=np.float64)
        env *= np.minimum(tt / 1.2, 1.0)                 # attack 1.2 s
        env *= np.clip(1.0 - (tt - chord_len) / 1.5, 0.0, 1.0)  # release 1.5 s

        for interval in CHORDS[ci % len(CHORDS)]:
            base = root_hz * 2.0 ** (interval / 12.0) * 2.0  # 抬一个八度
            # 每个音 2 个轻微失谐的锯齿波，左右交叠摆位
            for detune, gl, gr in ((-6.0, 0.70, 0.30), (6.0, 0.30, 0.70)):
                f = base * 2.0 ** (detune / 1200.0)
                saw = signal.sawtooth(2.0 * np.pi * f * tt)
                pad[i0:i0 + seg_n, 0] += saw * env * gl
                pad[i0:i0 + seg_n, 1] += saw * env * gr

    pad = _sweep_lowpass(pad, sr, bar_sec)

    peak = float(np.max(np.abs(pad))) if pad.size else 0.0
    if peak > 0:
        pad *= _db_to_amp(-20.0) / peak

    if n > 0:
        t = np.arange(n) / sr
        beat_sec = bar_sec / 4.0
        beat_phase = (t % beat_sec) / beat_sec
        # 每拍开头降 4 dB，0.25 拍内线性恢复
        duck_db = np.where(beat_phase < 0.25,
                           -4.0 * (1.0 - beat_phase / 0.25), 0.0)
        pad *= (10.0 ** (duck_db / 20.0))[:, None]
    return pad


def render_bgm(duration_sec: float, out_wav: Path | str, bpm: float = 100.0,
               root_hz: float = 146.83, seed: int = 0,
               sr: int = 48000) -> dict:
    """合成一首 BGM，写 wav 与同目录 beats.json，返回节拍元数据。"""
    duration_sec = float(duration_sec)
    bpm = float(bpm)
    root_hz = float(root_hz)
    sr = int(sr)
    beat_sec = 60.0 / bpm
    bar_sec = 4.0 * beat_sec
    n = int(round(duration_sec * sr))

    rng = np.random.default_rng(seed)
    mix = np.zeros((n, 2), dtype=np.float64)
    t = np.arange(n) / sr

    # 前 2 小节只有 drone + pad；最后 2 小节淡出
    intro_end = min(duration_sec, 2.0 * bar_sec)
    outro_start = max(0.0, duration_sec - 2.0 * bar_sec)
    middle = outro_start > intro_end + 1e-9

    if n > 0:
        # 低频 drone：根音低八度正弦 + 0.1 Hz 很慢的音量起伏
        lfo = 0.65 + 0.35 * (0.5 + 0.5 * np.sin(2.0 * np.pi * 0.1 * t))
        drone = _db_to_amp(-22.0) * lfo * np.sin(
            2.0 * np.pi * (root_hz / 2.0) * t)
        mix[:, 0] += drone
        mix[:, 1] += drone

        # pad
        mix += _build_pad(sr, n, duration_sec, root_hz, bar_sec)

    # 心跳 kick：每小节第 1、3 拍
    kick = _kick(sr, rng)
    bar_i = 0
    while bar_i * bar_sec < duration_sec:
        bar_start = bar_i * bar_sec
        for beat in (0, 2):
            pos = bar_start + beat * beat_sec
            if middle and intro_end - 1e-9 <= pos < outro_start - 1e-9:
                _add_mono(mix, kick, pos, sr)
        bar_i += 1

    # hi-hat tick：八分音符反拍，左右交替
    hat = _hat(sr, rng)
    eighth = beat_sec / 2.0
    k = 1
    while k * eighth < duration_sec:
        pos = k * eighth
        if middle and intro_end - 1e-9 <= pos < outro_start - 1e-9:
            if (k // 2) % 2 == 0:
                pan = (0.85, 0.45)
            else:
                pan = (0.45, 0.85)
            _add_mono(mix, hat, pos, sr, pan=pan)
        k += 2

    # 十六分音符拨弦琶音
    if middle:
        sixteenth = beat_sec / 4.0
        chord_len = 2.0 * bar_sec
        delay = 3.0 * beat_sec / 16.0
        k = int(np.ceil(intro_end / sixteenth - 1e-9))
        while True:
            pos = k * sixteenth
            if pos >= outro_start - 1e-9:
                break
            if pos >= intro_end - 1e-9:
                ci = int(pos / chord_len) % len(CHORDS)
                intervals = sorted(set(CHORDS[ci]) | set(PENTATONIC_MINOR))
                interval = int(rng.choice(intervals))
                octave = float(rng.choice((2.0, 4.0)))
                freq = root_hz * 2.0 ** (interval / 12.0) * octave
                note = _pluck(freq, sr)
                if k % 2 == 0:
                    dry_pan = (0.70, 0.45)
                else:
                    dry_pan = (0.45, 0.70)
                _add_mono(mix, note, pos, sr, pan=dry_pan)
                # 3/16 拍回声，反馈 0.35；右声道多 10 ms 形成宽度
                for tap in range(1, 4):
                    g = 0.35 ** tap
                    left_at = pos + tap * delay
                    right_at = left_at + 0.010
                    _add_mono(mix, note, left_at, sr, gain=g, pan=(0.55, 0.0))
                    _add_mono(mix, note, right_at, sr, gain=g, pan=(0.0, 0.55))
            k += 1

    # 最后 2 小节线性淡出到 0
    if n > 0 and outro_start < duration_sec:
        i0 = int(round(outro_start * sr))
        i0 = max(0, min(n, i0))
        if i0 < n:
            mix[i0:] *= np.linspace(1.0, 0.0, n - i0)[:, None]

    # 混音后：30 Hz 高通
    if n > 0:
        sos = signal.butter(2, 30.0, btype="highpass", fs=sr, output="sos")
        mix = signal.sosfilt(sos, mix, axis=0)

        # 整体响度约 -18 dBFS RMS
        rms = float(np.sqrt(np.mean(mix ** 2)))
        if rms > 0:
            mix *= _db_to_amp(-18.0) / rms

        # tanh 软限幅，峰值 ≤ -3 dBFS
        ceiling = _db_to_amp(-3.0)
        mix = ceiling * np.tanh(mix / ceiling)

    out_path = _write_wav(out_wav, mix, sr)

    beats: list[float] = []
    b = 0.0
    while b < duration_sec - 1e-9:
        beats.append(round(b, 9))
        b += beat_sec

    bars: list[float] = []
    b = 0.0
    while b < duration_sec - 1e-9:
        bars.append(round(b, 9))
        b += bar_sec

    meta = {
        "bpm": bpm,
        "beat_sec": beat_sec,
        "beats": beats,
        "bars": bars,
        "duration": duration_sec,
        "sr": sr,
    }
    write_json(out_path.parent / "beats.json", meta)
    log(f"BGM {duration_sec:.2f}s @ {bpm:g} BPM -> {out_path}")
    return meta


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=ui.t("程序合成电子氛围 BGM", "Synthesize an ambient electronic background track"))
    parser.add_argument("duration", type=float, help=ui.t("时长（秒）", "Length in seconds"))
    parser.add_argument("out_wav", help=ui.t("输出 wav 路径", "Output wav path"))
    parser.add_argument("--bpm", type=float, default=100.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--root-hz", type=float, default=146.83)
    parser.add_argument("--sr", type=int, default=48000)
    args = parser.parse_args(argv)
    render_bgm(args.duration, args.out_wav, bpm=args.bpm,
               root_hz=args.root_hz, seed=args.seed, sr=args.sr)


if __name__ == "__main__":
    main()
