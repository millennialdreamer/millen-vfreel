"""微软 Azure 语音合成（官方接口）——云希、云健、云扬这三个抖音上常见的音色的正规来源。

走官方 REST 接口（一句一个请求，回整段 48k 单声道 wav）。钥匙不进仓库、不进聊天：自己放进环境变量，
或写进 ~/.config/vidfactory/azure_tts.env（一行一个 KEY=值）：
    AZURE_TTS_KEY=……        （Azure 门户「语音服务」资源的密钥）
    AZURE_TTS_REGION=……     （资源所在区域，如 eastasia、japaneast）
程序只读不打印。

script.json 里这样用：  "voice": {"provider": "azure", "speaker": "zh-CN-YunxiNeural", "speed": 1.15}
speed 是服务端原生语速（不是事后拉伸）。2026-11-29 按官方文档写好、有测试，没真调过（等钥匙）。
"""
from __future__ import annotations
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
from ..util import log, run, need, StageError
from . import refusal
from .. import ui

SAMPLE_RATE = 48000
KEY_FILE = Path(os.environ.get("VF_AZURE_ENV") or Path.home() / ".config/vidfactory/azure_tts.env")
DEFAULT_SPEAKER = "zh-CN-YunxiNeural"


def _read_keys() -> dict[str, str]:
    keys = {k: v for k, v in os.environ.items() if k.startswith("AZURE_TTS_") and v}
    if KEY_FILE.exists():
        for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.strip().partition("=")
            if sep and k.startswith("AZURE_TTS_") and v.strip() and k not in keys:
                keys[k] = v.strip().strip('"').strip("'")
    return keys


def keys() -> tuple[str, str]:
    k = _read_keys()
    if k.get("AZURE_TTS_KEY") and k.get("AZURE_TTS_REGION"):
        return k["AZURE_TTS_KEY"], k["AZURE_TTS_REGION"]
    raise StageError(ui.t("微软配音还没有钥匙：在 Azure 门户建一个「语音服务」资源，把密钥和区域写进 "
                          f"{KEY_FILE}（两行：AZURE_TTS_KEY=…… 和 AZURE_TTS_REGION=……）或设成同名环境变量。做法见 .claude/skills/millen-vfreel/5-sound.md",
                          "No Azure Speech key yet. Create a Speech resource in the Azure portal, then put its key and region in "
                          f"{KEY_FILE} (two lines: AZURE_TTS_KEY=... and AZURE_TTS_REGION=...) or set environment variables with those names. "
                          "Steps: .claude/skills/millen-vfreel/5-sound.md"))


def ready(speaker: str = DEFAULT_SPEAKER) -> str:
    try:
        keys()
        return ""
    except StageError as e:
        return str(e)


def check(speaker: str = DEFAULT_SPEAKER) -> None:
    keys()
    need("ffmpeg")


def ssml(text: str, speaker: str = DEFAULT_SPEAKER, speed: float = 1.0) -> str:
    """speed 是倍数（1.15 = 快一成半），写成官方要的百分比。"""
    pct = int(round((max(0.5, min(2.0, float(speed))) - 1.0) * 100))
    lang = "-".join(speaker.split("-")[:2]) or "zh-CN"
    return (f"<speak version='1.0' xml:lang='{lang}'><voice name='{escape(speaker)}'>"
            f"<prosody rate='{pct:+d}%'>{escape(text)}</prosody></voice></speak>")


def _fetch(body: str, timeout: float = 60.0) -> bytes:
    key, region = keys()
    url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
    headers = {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
               "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm", "User-Agent": "vidfactory"}
    last = ""
    for k in range(3):
        try:
            req = urllib.request.Request(url, data=body.encode("utf-8"), headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            if not data:
                raise StageError(ui.t("微软配音没有返回音频", "Azure Speech returned no audio. Try again"))
            return data
        except urllib.error.HTTPError as e:      # 钥匙不对、区域不对、音色名写错：重试没用
            body = e.read().decode('utf-8', 'replace').replace(key, '***')[:300]
            raise StageError(ui.t(f"微软配音被拒（HTTP {e.code}）：{body}{refusal.hint(e.code)}",
                                  f"Azure Speech refused the request (HTTP {e.code}): {body}{refusal.hint(e.code)}")) from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)
            time.sleep(1.5 * (k + 1))
    raise StageError(ui.t(f"微软配音连不上：{last}", f"Cannot reach Azure Speech: {last}. Check the network and the region, then retry"))


def synthesize(text: str, out_wav: Path, speaker: str = DEFAULT_SPEAKER, speed: float = 1.0, natural: bool = False, **_) -> Path:
    need("ffmpeg")
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw = out_wav.with_suffix(".azure.wav")
    raw.write_bytes(_fetch(ssml(text, speaker, speed)))
    af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
          "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
    if not natural:
        af += ",loudnorm=I=-16:TP=-1.5:LRA=11"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af,
         "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out_wav)], capture=True)
    raw.unlink(missing_ok=True)
    return out_wav


def synthesize_batch(items: list[tuple[str, Path]], **opts) -> None:
    check()
    who = opts.get('speaker') or DEFAULT_SPEAKER
    log(ui.t(f"微软配音（{who}）合成 {len(items)} 句", f"Azure Speech ({who}): synthesizing {len(items)} lines"))
    for text, out in items:
        synthesize(text, Path(out), **opts)
