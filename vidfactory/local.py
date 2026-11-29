"""只对一台机器成立的设置：模型装在哪、命令行在哪。

取值顺序：环境变量 > ~/.config/vidfactory/local.env（一行一个 `名字=值`，# 开头是注释）> 默认。
代码里不写死任何一台机器的路径；模型放在外置盘的人，把路径写进 local.env 就行。
"""
from __future__ import annotations
import os
import shutil
from pathlib import Path

SHARE = "~/.local/share/vidfactory"     # 什么都没设时去这里找本机模型（没有也不要紧，声音和配乐会往下找别的路）


def env_file() -> Path:
    return Path(os.environ.get("VF_LOCAL_ENV") or Path.home() / ".config/vidfactory/local.env")


def _file() -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        text = env_file().read_text("utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or _file().get(name, "").strip() or default


def is_set(name: str) -> bool:
    """这个名字是不是人自己设过（环境变量或 local.env）。设过却找不到目录，多半是外置盘没挂上，不该悄悄换别的路。"""
    return bool(get(name))


def path(name: str, default: str) -> Path:
    return Path(get(name, default)).expanduser()


def qwen3_home() -> Path:
    """本机配音模型（千问）和 voices/ 的目录。"""
    return path("VF_QWEN3_HOME", SHARE + "/qwen3-tts")


def breeze_home() -> Path:
    """本机配音共用的 Python 环境（.venv）和听写模型的目录。"""
    return path("VF_BREEZE_HOME", SHARE + "/breeze-tts-2")


def ace_home() -> Path:
    """本机配乐模型 ACE-Step 的安装目录。"""
    return path("VF_ACE_HOME", SHARE + "/ace-step")


def ace_python() -> Path:
    v = get("VF_ACE_PYTHON")
    return Path(v).expanduser() if v else ace_home() / ".venv" / "bin" / "python"


def whisper_model() -> Path:
    v = get("VF_WHISPER_MODEL")
    return Path(v).expanduser() if v else breeze_home() / "models" / "whisper-large-v3-turbo"


def claude_bin() -> str:
    """claude 命令行在哪；找不到返回空字符串。"""
    v = get("VF_CLAUDE_BIN")
    if v:
        return str(Path(v).expanduser())
    found = shutil.which("claude")
    if found:
        return found
    usual = Path.home() / ".local" / "bin" / "claude"
    return str(usual) if usual.exists() else ""


def claude_model() -> str:
    return get("VF_CLAUDE_MODEL", "opus")
