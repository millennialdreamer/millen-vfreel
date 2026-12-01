#!/bin/sh
# 一条命令装好推荐的免费本机声音：开源模型 Qwen3-TTS（Apache-2.0），自带 ryan、uncle_fu、vivian 等预置音色，不用钥匙、不花钱。
# 只支持 Apple 芯片的 Mac（模型跑在 MLX 上）。先跑过 ./setup.sh，再在仓库根目录执行：
#
#   ./setup-voice.sh                    装预置音色：下载约 4.5GB，装好约占 6GB
#   ./setup-voice.sh --clone            另外装「用自己的声音」要的复刻版模型（再加约 3GB）
#   ./setup-voice.sh --dir <目录>       装到别处（比如外置盘），位置会记进 ~/.config/vidfactory/local.env
#   ./setup-voice.sh --no-test          装完不试读
#
# 下载慢可以换镜像：HF_ENDPOINT=https://hf-mirror.com ./setup-voice.sh
# 断了重跑同一条命令就行，下过的不会重下。
set -u

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || { echo "安装失败：无法确定仓库目录。" >&2; exit 1; }
cd "$ROOT_DIR" || { echo "安装失败：无法进入仓库目录。" >&2; exit 1; }

die() {
  echo "安装失败：$1" >&2
  exit 1
}

CLONE=0
TEST=1
DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --clone) CLONE=1 ;;
    --no-test) TEST=0 ;;
    --dir) shift; [ $# -gt 0 ] || die "--dir 后面要跟一个目录。"; DIR=$1 ;;
    -h|--help) sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "不认识的参数：$1（./setup-voice.sh --help 看用法）" ;;
  esac
  shift
done

PAID=".claude/skills/millen-vfreel/voice/paid-voices.md"
if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  die "这套本机声音只能在 Apple 芯片的 Mac 上跑（模型用的是 MLX）。这台机器请用付费官方音色（一条片约一毛钱，放好钥匙就能用，见 $PAID），或者先用系统朗读试跑。"
fi
[ -x .venv/bin/python ] || die "还没装运行环境。先执行 ./setup.sh，再回来执行这一条。"
command -v ffmpeg >/dev/null 2>&1 || die "缺少 ffmpeg。先执行 brew install ffmpeg。"

if [ -n "$DIR" ]; then
  mkdir -p "$DIR" || die "建不了目录 $DIR。"
  DIR=$(CDPATH= cd -- "$DIR" && pwd) || die "进不了目录 $DIR。"
  QWEN_HOME="$DIR/qwen3-tts"
  TTS_HOME="$DIR/breeze-tts-2"
else
  # 没指定就照现有设置走（环境变量 > ~/.config/vidfactory/local.env > 默认 ~/.local/share/vidfactory）
  HOMES=$(.venv/bin/python -c 'from vidfactory import local; print(local.qwen3_home()); print(local.breeze_home())') || die "读不到本机设置。先执行 ./setup.sh。"
  QWEN_HOME=$(printf '%s\n' "$HOMES" | sed -n 1p)
  TTS_HOME=$(printf '%s\n' "$HOMES" | sed -n 2p)
fi
echo "模型目录：$QWEN_HOME"
echo "配音用的 Python 环境和听写模型：$TTS_HOME"
mkdir -p "$QWEN_HOME/models" "$QWEN_HOME/voices" "$TTS_HOME/models" || die "建不了上面两个目录。外置盘插着吗？"

NEED_GB=8
[ "$CLONE" -eq 1 ] && NEED_GB=11
FREE_KB=$(df -Pk "$QWEN_HOME" | awk 'NR==2 {print $4}')
case "$FREE_KB" in
  ''|*[!0-9]*) echo "（没量出剩余空间，跳过这项检查）" ;;
  *) [ "$FREE_KB" -ge $((NEED_GB * 1024 * 1024)) ] || die "磁盘空间不够：要留 ${NEED_GB}GB，现在只剩 $((FREE_KB / 1024 / 1024))GB。腾出空间，或用 --dir 装到别的盘。" ;;
esac

find_python() {
  for candidate in python3.12 python3.11 python3.13 python3; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c \
      'import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] <= (3, 13) else 1)' >/dev/null 2>&1; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

VENV="$TTS_HOME/.venv"
if [ ! -x "$VENV/bin/python" ]; then
  PYTHON=$(find_python) || die "没找到 Python 3.11–3.13。执行 brew install python@3.12 后重试。"
  echo "建配音专用的 Python 环境（$($PYTHON --version)）…"
  "$PYTHON" -m venv "$VENV" || die "建 Python 环境失败。"
fi
echo "安装配音要的包（mlx-audio、mlx-whisper 等，装好约 1.5GB；已经装过会很快）…"
"$VENV/bin/python" -m pip install --upgrade pip >/dev/null || die "升级 pip 失败。检查网络后重试。"
# 版本钉在实测跑通的那一版；要升级自己改这里
"$VENV/bin/python" -m pip install "mlx-audio==0.6.4" "mlx-whisper==0.4.3" "cn2an>=0.5.22" "numpy>=1.26.4" "huggingface_hub>=1.0" \
  || die "装包失败。检查网络、代理后重跑同一条命令。"

# 模型钉在实测过的版本号上：以后上游改了文件，装到的还是这一份
fetch() {
  echo "下载 $1 → $3"
  "$VENV/bin/python" - "$1" "$2" "$3" <<'PY' || die "模型 $1 没下完。检查网络后重跑同一条命令（下过的不会重下）；国内可以加 HF_ENDPOINT=https://hf-mirror.com。"
import sys
from huggingface_hub import snapshot_download
snapshot_download(sys.argv[1], revision=sys.argv[2], local_dir=sys.argv[3])
PY
}
fetch mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit 41d3337e8b7f2843a75841595fc14e4b9a7a4b96 "$QWEN_HOME/models/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit"
fetch mlx-community/whisper-large-v3-turbo a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb "$TTS_HOME/models/whisper-large-v3-turbo"
if [ "$CLONE" -eq 1 ]; then
  fetch mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit e7dd0585652209fa0d7783659aad4e8a324de11c "$QWEN_HOME/models/Qwen3-TTS-12Hz-1.7B-Base-8bit"
fi

if [ -n "$DIR" ]; then
  # 装到了别处：把位置记下来，程序才找得到。原来的设置留一份 .bak
  .venv/bin/python - "$QWEN_HOME" "$TTS_HOME" <<'PY' || die "没能把位置写进 ~/.config/vidfactory/local.env。手动加两行：VF_QWEN3_HOME=…/qwen3-tts 和 VF_BREEZE_HOME=…/breeze-tts-2。"
import shutil, sys
from vidfactory import local
f = local.env_file()
f.parent.mkdir(parents=True, exist_ok=True)
old = f.read_text("utf-8").splitlines() if f.exists() else []
if f.exists():
    shutil.copy2(f, f.with_suffix(".env.bak"))
want = {"VF_QWEN3_HOME": sys.argv[1], "VF_BREEZE_HOME": sys.argv[2]}
keep = [ln for ln in old if ln.split("=", 1)[0].strip() not in want]
f.write_text("\n".join(keep + [f"{k}={v}" for k, v in want.items()]) + "\n", "utf-8")
print(f"位置已记进 {f}")
PY
fi

if [ "$TEST" -eq 1 ]; then
  echo "试读三句（第一次加载模型要一分钟左右，之后每句约 20 秒）…"
  .venv/bin/python tools/voices.py try ryan || die "模型装上了，但试读没成功。把上面的报错贴到 issue 里。"
  echo "试读的录音在上面三个 wav 里，可以听一下：afplay dist/试读/ryan/1.wav"
fi

echo
echo "装好了。以后出片默认用预置音色 ryan。"
echo "  看有哪些音色：.venv/bin/python tools/voices.py list"
echo "  换一个：      .venv/bin/python tools/voices.py use uncle_fu"
[ "$CLONE" -eq 1 ] && echo "  用自己的声音：见 .claude/skills/millen-vfreel/voice/your-own-voice.md 第 2 步起"
echo "  付费官方音色（抖音常见的那批解说声，一条片约一毛钱）：见 $PAID"
