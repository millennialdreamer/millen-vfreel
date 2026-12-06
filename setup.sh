#!/bin/sh
# 在仓库根目录执行：./setup.sh
set -u

# 提示用中文还是英文：VF_UI_LANG（环境变量 > ~/.config/vidfactory/local.env）> LC_ALL / LC_MESSAGES / LANG 以 zh 开头 > 英文。
# 和 vidfactory/ui.py 同一个顺序。
ui_lang() {
  v=${VF_UI_LANG:-}
  f=${VF_LOCAL_ENV:-${HOME:-}/.config/vidfactory/local.env}
  if [ -z "$v" ] && [ -f "$f" ]; then
    v=$(sed -n 's/^[[:space:]]*VF_UI_LANG[[:space:]]*=[[:space:]]*//p' "$f" | tail -n 1 | tr -d "\"' \r")
  fi
  [ -n "$v" ] || v=${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}
  case "$v" in [Zz][Hh]*) echo zh ;; *) echo en ;; esac
}
UI=$(ui_lang)
say() { if [ "$UI" = zh ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
die() {
  if [ "$UI" = zh ]; then printf '安装失败：%s\n' "$1" >&2; else printf 'Setup failed: %s\n' "$2" >&2; fi
  exit 1
}

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || die "无法确定仓库目录。请在仓库根目录重新执行 ./setup.sh。" \
  "cannot find the repo folder. Run ./setup.sh again from the repo root."
cd "$ROOT_DIR" || die "无法进入仓库目录。请检查目录权限。" "cannot enter the repo folder. Check its permissions."

find_python() {
  for candidate in python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c \
      'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' \
      >/dev/null 2>&1; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

PYTHON=$(find_python) || die "没找到 Python 3.11 或更新版本。macOS 可先装 Homebrew 后执行 brew install python@3.12；Ubuntu 可执行 sudo apt install python3.12 python3.12-venv。" \
  "Python 3.11 or newer not found. macOS: install Homebrew, then run brew install python@3.12. Ubuntu: sudo apt install python3.12 python3.12-venv"
say "使用 Python：$($PYTHON --version)" "Using $($PYTHON --version)"

if [ ! -d .venv ]; then
  say "建立 .venv…" "Creating .venv…"
  "$PYTHON" -m venv .venv || die "建虚拟环境失败。请确认已安装 Python 的 venv 组件；Ubuntu 可执行 sudo apt install python3.12-venv。" \
    "could not create the virtual environment. Make sure Python's venv module is installed (Ubuntu: sudo apt install python3.12-venv)."
fi

VENV_PYTHON=.venv/bin/python
[ -x "$VENV_PYTHON" ] || die ".venv 不完整。请删除当前仓库里的 .venv 后重新执行 ./setup.sh。" \
  ".venv is incomplete. Delete the .venv folder in the repo, then run ./setup.sh again."

say "升级 pip…" "Upgrading pip…"
"$VENV_PYTHON" -m pip install --upgrade pip || die "升级 pip 失败。请检查网络、代理或 Python 的证书配置后重试。" \
  "pip upgrade failed. Check your network, proxy or Python certificates, then run ./setup.sh again."

say "安装 Python 必需包…" "Installing required Python packages…"
"$VENV_PYTHON" -m pip install -r requirements.txt || die "安装 Python 包失败。请检查网络、代理或 Python 版本后重试。" \
  "installing Python packages failed. Check your network, proxy or Python version, then run ./setup.sh again."

if ! command -v node >/dev/null 2>&1; then
  die "没找到 Node.js。macOS 可执行 brew install node@20；Ubuntu 可按 NodeSource 官方说明安装 Node.js 20。装好后重新执行 ./setup.sh。" \
    "Node.js not found. macOS: brew install node@20. Ubuntu: install Node.js 20 following the NodeSource instructions. Then run ./setup.sh again."
fi
NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null) || die "Node.js 无法运行。请重新安装 Node.js 20 或更新版本。" \
  "Node.js does not run. Reinstall Node.js 20 or newer."
case "$NODE_MAJOR" in
  ''|*[!0-9]*) die "无法识别 Node.js 版本。请安装 Node.js 20 或更新版本。" "cannot read the Node.js version. Install Node.js 20 or newer." ;;
esac
if [ "$NODE_MAJOR" -lt 20 ]; then
  die "Node.js 版本过低。需要 20 或更新版本；macOS 可执行 brew install node@20，Ubuntu 请按 NodeSource 官方说明安装 Node.js 20。" \
    "Node.js is too old; 20 or newer is needed. macOS: brew install node@20. Ubuntu: install Node.js 20 following the NodeSource instructions."
fi
if ! command -v npm >/dev/null 2>&1; then
  die "没找到 npm。请重新安装 Node.js 20 或更新版本（自带 npm）。" "npm not found. Reinstall Node.js 20 or newer, which includes npm."
fi
say "使用 Node.js：$(node --version)" "Using Node.js $(node --version)"

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  die "缺少 ffmpeg 或 ffprobe。macOS 可执行 brew install ffmpeg；Ubuntu 可执行 sudo apt install ffmpeg。装好后重新执行 ./setup.sh。" \
    "ffmpeg or ffprobe is missing. macOS: brew install ffmpeg. Ubuntu: sudo apt install ffmpeg. Then run ./setup.sh again."
fi
say "已找到 ffmpeg 和 ffprobe。" "Found ffmpeg and ffprobe."

REMOTION_DIR=vidfactory/visual/remotion
[ -f "$REMOTION_DIR/package.json" ] || die "找不到 Remotion 的 package.json。请确认在完整仓库根目录执行。" \
  "Remotion's package.json is missing. Run this from the root of a complete copy of the repo."
[ -f "$REMOTION_DIR/package-lock.json" ] || die "找不到 Remotion 的 package-lock.json。npm ci 必须有此文件，请重新获取完整仓库。" \
  "Remotion's package-lock.json is missing; npm ci needs it. Get a complete copy of the repo again."

say "安装 Remotion 依赖…" "Installing Remotion packages…"
(cd "$REMOTION_DIR" && npm ci) || die "npm ci 失败。请检查网络、npm 配置与 Node.js 版本，然后重试。" \
  "npm ci failed. Check your network, npm settings and Node.js version, then run ./setup.sh again."

# 画面是用一个无界面的浏览器渲染的。不在这里先下好的话，第一次出片会在渲染那步闷头下载，屏幕上没有任何提示，网慢时看起来像卡死。
say "下载渲染用的浏览器（约 100MB，只下一次；网慢会久一点，下面有进度）…" \
  "Downloading the render browser (about 100 MB, only once; progress shows below)…"
(cd "$REMOTION_DIR" && npx remotion browser ensure) || die "渲染用的浏览器没下载下来。请检查网络后单独重试这一步：cd vidfactory/visual/remotion && npx remotion browser ensure（重跑整个 ./setup.sh 会重装 Node 依赖、重下浏览器）。" \
  "the render browser did not download. Check your network, then retry just this step: cd vidfactory/visual/remotion && npx remotion browser ensure (rerunning the whole ./setup.sh reinstalls the Node packages and downloads the browser again)."

[ -x ./vf ] || die "找不到可执行的 ./vf。请确认仓库文件完整。" "./vf is missing or not executable. Make sure the repo is complete."
say "运行环境体检…" "Checking this machine (./vf doctor)…"
./vf doctor || die "环境体检没有通过。请按上面的缺项处理后再执行 ./setup.sh。" \
  "the machine check did not pass. Fix the items marked ✗ above, then run ./setup.sh again."

say "安装完成。先出一条示例片试试：./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent" \
  "Setup done. Try a demo video: ./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent"
if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ]; then
  say "推荐接着装免费的本机声音（下载约 4.5GB）：./setup-voice.sh" "Recommended next: install the free local voice (about 4.5 GB download): ./setup-voice.sh"
fi

say "觉得有用就给仓库点个星，别人才找得到：https://github.com/millennialdreamer/millen-vfreel" \
  "If it helps, a star is how others find it: https://github.com/millennialdreamer/millen-vfreel"
