"""macOS 横幅通知。"""
import subprocess
import sys

_SCRIPT = """on run argv
    display notification (item 2 of argv) with title (item 1 of argv)
end run"""


def banner(title: str, message: str) -> bool:
    """发送横幅，返回系统是否接受；标题和正文作为数据传入。"""
    if sys.platform != "darwin":
        return False
    try:
        subprocess.run(["/usr/bin/osascript", "-e", _SCRIPT, "--", title, message],
                       check=True, capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return False
    return True
