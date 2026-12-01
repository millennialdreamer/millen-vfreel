"""测试里读中文技能页用这个：主仓库里中文页在技能目录根上，公开版里在 zh/ 下。

公开版导出时会把文中的中文页名换成英文页名（英文为准），所以这里两种名字都认，统一找到中文那份。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import doc_pages  # noqa: E402

SKILL = ROOT / ".claude" / "skills" / "millen-vfreel"
EN_TO_ZH = dict(doc_pages.SKILL_PAGES)
NAMES = {zh: en for en, zh in doc_pages.SKILL_PAGES} | {en: en for en, _ in doc_pages.SKILL_PAGES}


def zh_page(name: str) -> Path:
    zh = EN_TO_ZH.get(name, name)
    if (SKILL / "zh").is_dir():                                   # 公开版
        return SKILL / "zh" / ("SKILL.zh.md" if zh == "SKILL.md" else zh)
    return SKILL / zh


def either(name: str) -> tuple[str, str]:
    """一页的中文名和英文名（程序提示里写哪个，看是主仓库还是公开版）。"""
    zh = EN_TO_ZH.get(name, name)
    return zh, NAMES.get(zh, zh)
