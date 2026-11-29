"""反向测试：宋体静默回退（2026-11-06 S10/S11 黑体）。

两道检查：
1. fonts.ts 加载失败必须 cancelRender，不许用 @remotion/fonts 的 loadFont（它失败不报错）；
2. 剧本里所有会上屏的字（text / on_screen / data 里的字符串 / 组件固定说明字）都在宋体子集里——缺字也会落回别的字体。
故意造错：往字符集里塞一个子集外的生僻字，第 2 道必须报出来。
跑法：.venv/bin/python -m pytest tests/test_fonts.py -q
"""
from __future__ import annotations
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FONTS_TS = ROOT / "vidfactory" / "visual" / "remotion" / "src" / "lib" / "fonts.ts"
SUBSET = ROOT / "vidfactory" / "visual" / "remotion" / "public" / "fonts" / "NotoSerifSC-GB.woff2"
# Vibe.tsx 里写死的说明字
COMPONENT_TEXT = "第年翻倍本金利息的每年一样多早开始晚十年单利差万"


def _cmap() -> set[int]:
    TTFont = pytest.importorskip("fontTools.ttLib").TTFont
    return set(TTFont(str(SUBSET)).getBestCmap().keys())


def _screen_chars() -> set[str]:
    out: set[str] = set(COMPONENT_TEXT)

    def walk(x):
        if isinstance(x, str):
            out.update(x)
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for sp in (ROOT / "episodes").glob("*/script.json"):
        d = json.loads(sp.read_text(encoding="utf-8"))
        if d.get("theme") != "nocturne":
            continue
        out.update(d["title"])
        for ln in d["lines"]:
            for k in ("text", "on_screen"):
                out.update(ln.get(k, ""))
            walk(ln.get("data", {}))
    return {c for c in out if not c.isspace() and ord(c) > 0x7F}   # ASCII 走 Lora/子集里都有


def missing(chars: set[str], cmap: set[int]) -> list[str]:
    return sorted(c for c in chars if ord(c) not in cmap)


def test_fonts_ts_fails_loudly():
    src = FONTS_TS.read_text(encoding="utf-8")
    assert "cancelRender" in src and "document.fonts.check" in src, "字体加载失败要 cancelRender，并用 document.fonts.check 核实"
    assert 'from "@remotion/fonts"' not in src, "别再用 @remotion/fonts 的 loadFont（失败会静默回退）"


def test_all_screen_chars_in_subset():
    cmap = _cmap()
    miss = missing(_screen_chars(), cmap)
    assert miss == [], f"剧本用到了宋体子集外的字 {miss}，重新裁子集（public/fonts/README.md）"


def test_reverse_rare_char_is_caught():
    cmap = _cmap()
    assert missing({"龘"}, cmap) == ["龘"], "子集外的生僻字必须被报出来（证明检查真拦得住）"


def test_en_subline_has_no_yen():
    """英文副字幕里的「¥」会让那一截掉回正体（2026-11-06 S03/S05 实测：Ten years later 斜体、¥1.629M 正体）。"""
    bad = []
    for sp in (ROOT / "episodes").glob("*/script.json"):
        d = json.loads(sp.read_text(encoding="utf-8"))
        bad += [f"{d['slug']}:{ln['id']}" for ln in d["lines"] if "¥" in ln.get("en", "")]
    assert bad == [], f"英文副字幕别用 ¥，写成 million / yuan：{bad}"
