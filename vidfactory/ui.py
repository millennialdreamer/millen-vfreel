"""界面语言：程序打给人看的话用中文还是英文（只管提示、报错、--help；不管片子说哪种语言，那是 lang.py）。

取值顺序：VF_UI_LANG（环境变量 > ~/.config/vidfactory/local.env，写 zh 或 en）> 系统语言 LC_ALL / LC_MESSAGES / LANG
（第一个有值的，以 zh 开头就是中文）> 英文。setup.sh、setup-voice.sh、vf 三个脚本照同一个顺序判断。
"""
from __future__ import annotations
import os

from . import local


def lang() -> str:
    """"zh" 或 "en"。"""
    v = local.get("VF_UI_LANG")
    if not v:
        v = next((os.environ[k] for k in ("LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(k)), "")
    return "zh" if v.strip().lower().startswith("zh") else "en"


def t(zh: str, en: str) -> str:
    """按界面语言挑一句。"""
    return zh if lang() == "zh" else en
