from __future__ import annotations
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import ui


class StageError(RuntimeError):
    pass


def log(msg: str) -> None:
    print(f"[vf] {msg}", file=sys.stderr, flush=True)


def need(binary: str) -> str:
    p = shutil.which(binary)
    if not p:
        raise StageError(ui.t(f"缺少可执行文件 {binary}，请先安装", f"{binary} is not installed. Install it first (./vf doctor shows what is missing)."))
    return p


def run(cmd: list[str], cwd: Path | None = None, capture: bool = False, env: dict | None = None) -> subprocess.CompletedProcess:
    log("$ " + " ".join(str(c) for c in cmd))
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None,
                       capture_output=capture, text=True, env=env)
    if r.returncode != 0:
        tail = (r.stderr or r.stdout or "")[-2000:] if capture else ""
        raise StageError(ui.t(f"命令失败 (exit {r.returncode}, {time.time()-t0:.1f}s): {' '.join(cmd[:3])} …\n{tail}",
                                f"Command failed (exit {r.returncode}, {time.time()-t0:.1f}s): {' '.join(cmd[:3])} …\n{tail}"))
    return r


def ffprobe_json(path: Path) -> dict:
    need("ffprobe")
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)], capture=True)
    return json.loads(r.stdout)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))
