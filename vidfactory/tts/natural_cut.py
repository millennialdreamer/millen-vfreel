"""Word-safe boundaries for onepass narration; no model dependency."""
from __future__ import annotations
import re


def build_text(texts: list[str]) -> str:
    """Keep clause punctuation so onepass reads the passage as written."""
    return "".join(t if re.search(r"[。！？!?，,、；;：:]$", t) else t + "。" for t in texts)


def snap_cuts(cuts: list[float], words: list[tuple[float, float]],
              gaps: list[tuple[float, float]]) -> list[float]:
    """Move each ASR-checked cut to silence or the space between ASR words."""
    out = cuts.copy()
    boundaries = [(a[1] + b[0]) / 2 for a, b in zip(words, words[1:])]
    for i in range(1, len(out) - 1):
        lo, hi = out[i - 1] + 0.02, out[i + 1] - 0.02
        quiet = [g for g, length in gaps
                 if length >= 0.10 and lo < g < hi and abs(g - out[i]) < 0.25
                 and not any(start < g < end for start, end in words)]
        candidates = quiet or [b for b in boundaries if lo < b < hi]
        if not candidates:
            raise ValueError(f"onepass 第 {i} 句附近没有可用的词边界")
        out[i] = min(candidates, key=lambda t: abs(t - out[i]))
    return out
