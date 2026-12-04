"""三种语言的技能页、字段文档是不是同一份：每页的标题数、表格行数、代码块数要一样。

python3 tools/check_docs.py            # 在仓库根目录跑
python3 tools/check_docs.py --main     # 另一种摆法（英文在 en/、docs/en/，日文在 ja/、docs/ja/），见 tools/doc_pages.py
有对不上的就列出来、返回 1。
"""
from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doc_pages as D  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vidfactory.ui import t  # noqa: E402

SHAPE_EN = {"标题": "headings", "表格行": "table rows", "代码块": "code blocks"}   # shape() 的键给英文界面看的名字


def shape(text: str) -> dict[str, int]:
    lines = text.splitlines()
    fences = sum(1 for l in lines if l.lstrip().startswith("```"))
    inside, heads, rows = False, 0, 0
    for l in lines:
        if l.lstrip().startswith("```"):
            inside = not inside
            continue
        if inside:
            continue
        if re.match(r"#{1,6} ", l):
            heads += 1
        elif l.lstrip().startswith("|"):
            rows += 1
    return {"标题": heads, "表格行": rows, "代码块": fences // 2}


def check(root: Path, main: bool = False) -> list[str]:
    where = D.main_repo if main else D.public
    bad = []
    for kind, en, zh in D.pairs():
        shapes = {}
        for lang in D.LANGS:
            p = root / where(lang, en, zh, kind)
            if not p.exists():
                bad.append(t(f"缺 {p.relative_to(root)}", f"Missing {p.relative_to(root)}"))
                continue
            shapes[lang] = shape(p.read_text("utf-8"))
        if "en" in shapes:
            for lang, s in shapes.items():
                if s != shapes["en"]:
                    diff = t("、", ", ").join(t(f"{k} 英文 {shapes['en'][k]} / {lang} {v}", f"{SHAPE_EN.get(k, k)}: en {shapes['en'][k]} / {lang} {v}")
                                              for k, v in s.items() if v != shapes["en"][k])
                    bad.append(t(f"{where(lang, en, zh, kind)}：{diff}", f"{where(lang, en, zh, kind)}: {diff}"))
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--main", action="store_true")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    a = ap.parse_args(argv)
    bad = check(a.root, a.main)
    for b in bad:
        print(b)
    print(t("三种语言对得上" if not bad else f"{len(bad)} 处对不上",
            "All three languages line up" if not bad else f"{len(bad)} mismatch(es). Make the pages match the English page"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
