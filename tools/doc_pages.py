"""技能页、字段文档的三种语言各在哪：英文为准，中文、日文是同内容的全文。

两种摆法：
- 本仓库（公开版，和 millen-tunereel 一样）：英文在技能目录根上，中文在 zh/，日文在 ja/。
- 另一种摆法（check_docs.py --main）：英文在 en/ 和 docs/en/，中文页在原位，日文在 ja/ 和 docs/ja/。
tools/check_docs.py 按这里比对三种语言。
"""
from __future__ import annotations
from pathlib import Path

# (英文名, 中文名)
SKILL_PAGES = [
    ("SKILL.md", "SKILL.md"),
    ("0-topic.md", "0-选题.md"),
    ("1-script.md", "1-剧本.md"),
    ("2-material.md", "2-素材.md"),
    ("3-base.md", "3-底座.md"),
    ("4-shots.md", "4-画面.md"),
    ("4b-cover.md", "4b-封面.md"),
    ("5-sound.md", "5-声音.md"),
    ("6-review.md", "6-自审.md"),
    ("voice/paid-voices.md", "声音/怎么开通和付费.md"),
    ("voice/local-open-voice.md", "声音/本机开源声音.md"),
    ("voice/your-own-voice.md", "声音/用自己的本机声音.md"),
    ("local.example.md", "本机.example.md"),
    ("taste.example.md", "口味档案.example.md"),
]
DOC_PAGES = [
    ("script-schema.md", "script-schema.md"),
    ("topic-format.md", "选题格式.md"),
    ("brief-template.md", "brief-template.md"),
    ("structures.md", "structures.md"),
]
LANGS = ("en", "zh", "ja")


def main_repo(lang: str, en: str, zh: str, kind: str) -> Path:
    """另一种摆法（--main）里的相对路径。kind 是 skill 或 docs。"""
    base = Path(".claude/skills/millen-vfreel") if kind == "skill" else Path("docs")
    return {"en": base / "en" / en, "zh": base / zh, "ja": base / "ja" / en}[lang]


def public(lang: str, en: str, zh: str, kind: str, skill: str = "millen-vfreel") -> Path:
    """公开版里的相对路径。"""
    base = Path(".claude/skills") / skill if kind == "skill" else Path("docs")
    if lang == "en":
        return base / en
    if lang == "zh":
        return base / "zh" / ("SKILL.zh.md" if en == "SKILL.md" else zh)
    return base / "ja" / ("SKILL.ja.md" if en == "SKILL.md" else en)


def pairs():
    for kind, table in (("skill", SKILL_PAGES), ("docs", DOC_PAGES)):
        for en, zh in table:
            yield kind, en, zh


def renames(lang: str) -> list[tuple[str, str]]:
    """导出时文中提到别的页要换成的名字：英文、日文那份（和程序）指英文页；中文那份指 zh/ 里的中文页。"""
    if lang == "zh":
        out = [(f"docs/{zh}", f"docs/zh/{zh}") for _, zh in DOC_PAGES]
        return out
    out = [(zh, en) for en, zh in SKILL_PAGES if zh != en]
    out += [(f"docs/{zh}", f"docs/{en}") for en, zh in DOC_PAGES if zh != en]
    return sorted(out, key=lambda p: -len(p[0]))          # 长的先换，免得「声音/本机开源声音.md」被短名字切开
