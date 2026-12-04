"""每句第 0 帧必须有内容（错题本 2026-11-06：入场从 0 不透明起步 → 切句闪空画面）。

渲染每句起始帧（props 的 from），只看主视觉区（去掉顶栏和字幕框），
统计明显亮于背景的像素占比；低于阈值判空画面。
"""
from __future__ import annotations
import struct
import zlib
from pathlib import Path
from .paths import Episode
from .util import read_json, log, StageError
from . import ui

MIN_INK = 0.002          # 主视觉区里"有内容"的像素至少占 0.2%
LUMA_DELTA = 40          # 比该帧主视觉区中位亮度亮 40 以上算内容


def _png_gray(path: Path) -> tuple[int, int, list[list[int]]]:
    """极简 PNG 解码（8bit RGB/RGBA，非隔行），避免引入 PIL 依赖。"""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n = struct.unpack(">I", data[pos:pos + 4])[0]; typ = data[pos + 4:pos + 8]; body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if depth != 8 or ctype not in (2, 6):
                raise ValueError(ui.t(f"不支持的 PNG 格式 depth={depth} type={ctype}", f"Unsupported PNG format depth={depth} type={ctype}"))
            bpp = 3 if ctype == 2 else 4
        elif typ == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat); stride = w * bpp; rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([(line[x] * 299 + line[x + 1] * 587 + line[x + 2] * 114) // 1000 for x in range(0, stride, bpp)])
        prev = line
    return w, h, rows


def ink_ratio(path: Path, top: float = 300 / 1920, bottom: float = 540 / 1920) -> float:
    w, h, rows = _png_gray(path)
    region = [v for r in rows[int(h * top):int(h * (1 - bottom))] for v in r[int(w * 0.067):int(w * 0.933)]]
    med = sorted(region)[len(region) // 2]
    return sum(1 for v in region if v > med + LUMA_DELTA) / max(1, len(region))


def check(ep: Episode) -> list[dict]:
    from .visual.remotion import provider
    props = read_json(ep.props)
    # 爆点句（beat=drop）第 0 帧是有意的整屏闪白，查闪白退掉后的第一帧（0.47 秒）
    fps = int(props.get("fps", 30))
    for l in props["lines"]:
        l["_ck"] = l["from"] + (round(0.47 * fps) if l.get("beat") == "drop" else 0)
    frames = ",".join(str(l["_ck"]) for l in props["lines"])
    out = provider.render(ep, props, frames=frames, scale=0.25)
    res = []
    for l in props["lines"]:
        f = next(out.glob(f"element-*{l['_ck']:0{len(str(l['_ck']))}d}.png"), None) or next(out.glob(f"*-{l['_ck']}.png"), None)
        if f is None:
            cand = sorted(out.glob("element-*.png"))
            f = next((c for c in cand if int(c.stem.split("-")[-1]) == l["_ck"]), None)
        if f is None:
            raise StageError(ui.t(f"没找到 {l['id']} 第 0 帧（帧 {l['from']}）", f"Frame 0 of {l['id']} not found (frame {l['from']})"))
        r = ink_ratio(f)
        ok = r >= MIN_INK
        res.append({"id": l["id"], "frame": l["from"], "ink": round(r, 4), "ok": ok})
        log(ui.t(f"{'✓' if ok else '✗ 空画面'} {l['id']} 第 0 帧（帧 {l['from']}）主视觉区内容占比 {r:.2%}",
                 f"{'✓' if ok else '✗ empty frame'} {l['id']} frame 0 (frame {l['from']}): {r:.2%} of the main area has content"))
    return res
