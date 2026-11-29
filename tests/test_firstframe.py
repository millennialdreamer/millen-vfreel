"""反向测试：故意造一张"只有背景"的第 0 帧，证明 firstframe 检查会判空画面；有内容的帧判通过。
运行：python3 -m tests.test_firstframe
"""
import struct
import tempfile
import zlib
from pathlib import Path
from vidfactory.firstframe import ink_ratio, MIN_INK


def write_png(path: Path, w: int, h: int, pixel) -> None:
    raw = b"".join(b"\x00" + bytes(c for x in range(w) for c in pixel(x, y)) for y in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def main():
    w, h = 270, 480
    bg = lambda x, y: (11, 16, 32 + (y * 20) // h)                     # 深色渐变背景
    def content(x, y):                                                  # 背景 + 中部一块白色大字区域
        return (245, 247, 255) if 100 < x < 170 and 150 < y < 190 else bg(x, y)
    with tempfile.TemporaryDirectory() as d:
        blank, full = Path(d) / "blank.png", Path(d) / "full.png"
        write_png(blank, w, h, bg); write_png(full, w, h, content)
        rb, rf = ink_ratio(blank), ink_ratio(full)
        assert rb < MIN_INK, f"空画面没被拦住：{rb}"
        assert rf >= MIN_INK, f"有内容的帧被误判为空：{rf}"
        print(f"PASS 空帧 {rb:.4f} < {MIN_INK}，有内容 {rf:.4f} ≥ {MIN_INK}")


if __name__ == "__main__":
    main()
