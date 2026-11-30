#!/bin/sh
# 在仓库根目录执行：./setup.sh
set -u

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || {
  echo "安装失败：无法确定仓库目录。请在仓库根目录重新执行 ./setup.sh。" >&2
  exit 1
}
cd "$ROOT_DIR" || {
  echo "安装失败：无法进入仓库目录。请检查目录权限。" >&2
  exit 1
}

die() {
  echo "安装失败：$1" >&2
  exit 1
}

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

PYTHON=$(find_python) || die "没找到 Python 3.11 或更新版本。macOS 可先装 Homebrew 后执行 brew install python@3.12；Ubuntu 可执行 sudo apt install python3.12 python3.12-venv。"
echo "使用 Python：$($PYTHON --version)"

if [ ! -d .venv ]; then
  echo "建立 .venv…"
  "$PYTHON" -m venv .venv || die "建虚拟环境失败。请确认已安装 Python 的 venv 组件；Ubuntu 可执行 sudo apt install python3.12-venv。"
fi

VENV_PYTHON=.venv/bin/python
[ -x "$VENV_PYTHON" ] || die ".venv 不完整。请删除当前仓库里的 .venv 后重新执行 ./setup.sh。"

echo "升级 pip…"
"$VENV_PYTHON" -m pip install --upgrade pip || die "升级 pip 失败。请检查网络、代理或 Python 的证书配置后重试。"

echo "安装 Python 必需包…"
"$VENV_PYTHON" -m pip install -r requirements.txt || die "安装 Python 包失败。请检查网络、代理或 Python 版本后重试。"

if ! command -v node >/dev/null 2>&1; then
  die "没找到 Node.js。macOS 可执行 brew install node@20；Ubuntu 可按 NodeSource 官方说明安装 Node.js 20。装好后重新执行 ./setup.sh。"
fi
NODE_MAJOR=$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null) || die "Node.js 无法运行。请重新安装 Node.js 18.12 或更新版本。"
case "$NODE_MAJOR" in
  ''|*[!0-9]*) die "无法识别 Node.js 版本。请安装 Node.js 18.12 或更新版本。" ;;
esac
if [ "$NODE_MAJOR" -lt 18 ]; then
  die "Node.js 版本过低。需要 18.12 或更新版本；macOS 可执行 brew install node@20，Ubuntu 请按 NodeSource 官方说明安装 Node.js 20。"
fi
if ! command -v npm >/dev/null 2>&1; then
  die "没找到 npm。请重新安装与 Node.js 18.12 或更新版本配套的 Node.js。"
fi
echo "使用 Node.js：$(node --version)"

if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  die "缺少 ffmpeg 或 ffprobe。macOS 可执行 brew install ffmpeg；Ubuntu 可执行 sudo apt install ffmpeg。装好后重新执行 ./setup.sh。"
fi
echo "已找到 ffmpeg 和 ffprobe。"

REMOTION_DIR=vidfactory/visual/remotion
[ -f "$REMOTION_DIR/package.json" ] || die "找不到 Remotion 的 package.json。请确认在完整仓库根目录执行。"
[ -f "$REMOTION_DIR/package-lock.json" ] || die "找不到 Remotion 的 package-lock.json。npm ci 必须有此文件，请重新获取完整仓库。"

echo "安装 Remotion 依赖…"
(cd "$REMOTION_DIR" && npm ci) || die "npm ci 失败。请检查网络、npm 配置与 Node.js 版本，然后重试。"

# 画面是用一个无界面的浏览器渲染的。不在这里先下好的话，第一次出片会在渲染那步闷头下载，屏幕上没有任何提示，网慢时看起来像卡死。
echo "下载渲染用的浏览器（约 100MB，只下一次；网慢会久一点，下面有进度）…"
(cd "$REMOTION_DIR" && npx remotion browser ensure) || die "渲染用的浏览器没下载下来。请检查网络后重新执行 ./setup.sh（已经装好的不会重装）。"

[ -x ./vf ] || die "找不到可执行的 ./vf。请确认仓库文件完整。"
echo "运行环境体检…"
./vf doctor || die "环境体检没有通过。请按上面的缺项处理后再执行 ./setup.sh。"

echo "安装完成。先出一条示例片试试：./vf hot produce --local episodes/demo-costco-hundred-dollars/选题.json --no-agent"
if [ "$(uname -s)" = "Darwin" ] && [ "$(uname -m)" = "arm64" ]; then
  echo "推荐接着装免费的本机声音（下载约 4.5GB）：./setup-voice.sh"
fi
