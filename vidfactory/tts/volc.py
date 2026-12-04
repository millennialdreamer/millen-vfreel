"""火山引擎豆包语音合成（官方接口）——抖音、剪映里那批固定音色的正规来源。

2026-11-29 查到的：剪映「文本朗读」的音色就是火山引擎语音合成的音色（剪映的「解说小帅」= BV411_streaming），
官方音色列表里直接标了「抖音同款、剪映同款」。这里走官方 V3 接口（HTTP 单向流式），按字符收费（2.0 模型 3 元/万字符，一条片约一毛钱）。


钥匙不进仓库、不进聊天：各人自己放进环境变量，或写进 ~/.config/vidfactory/volc_tts.env（一行一个 KEY=值）：
    VOLC_TTS_API_KEY=……                       （新版控制台，一个值就够）
  或 VOLC_TTS_APP_ID=…… 加 VOLC_TTS_ACCESS_KEY=……（旧版控制台）
程序只读不打印。

script.json 里这样用：
    "voice": {"provider": "volc", "speaker": "磁性解说男声", "speed": 1.15, "instruct": "像新闻评论博主口播，干脆有力"}
speaker 写中文名（见 VOICES）或直接写官方的 voice_type；speed 是服务端原生语速（不是事后拉伸）；instruct 只有 2.0 音色认。

两代音色、两个接口（2026-11-29 对官方文档核过）：
- 新版（豆包语音合成 1.0 / 2.0，编号像 zh_male_xxx_uranus_bigtts）走 V3 接口，一行 VOLC_TTS_API_KEY 就够。
- 老版（编号以 BV 开头，如解说小帅 BV411_streaming、擎苍 BV701_streaming，剪映里一大半是这批）走老接口 /api/v1/tts
  （docs/6561/79820、79823）：必须有 VOLC_TTS_APP_ID 和 VOLC_TTS_ACCESS_KEY 两个值，集群 volcano_tts；
  官方说标免费的音色除 BV001、BV002 外也要先在控制台给这个音色下单（付 0 元），不然报 access denied。
按名字选音色见 vidfactory/tts/catalog.py 和技能目录 .claude/skills/millen-vfreel/声音/清单.json。
"""
from __future__ import annotations
import base64
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from ..util import log, run, need, StageError
from . import refusal
from .. import ui

URL = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
URL_V1 = "https://openspeech.bytedance.com/api/v1/tts"     # 老版（BV 开头）音色的接口
V1_OK = 3000
V1_MAX_BYTES = 1024                                          # 老接口一次最多 1024 字节（约 340 个汉字）
SAMPLE_RATE = 48000
KEY_FILE = Path(os.environ.get("VF_VOLC_ENV") or Path.home() / ".config/vidfactory/volc_tts.env")
OK_CODES = (0, 20000000)

# 中文名 → voice_type，从官方「音色列表」原样抄（docs/6561/1257544，2026-11-06 版）。行尾是官方自己标的「同款」。
VOICES = {
    "磁性解说男声": "zh_male_cixingjieshuonan_uranus_bigtts",   # 抖音同款、剪映同款
    "悬疑解说": "zh_male_xuanyijieshuo_uranus_bigtts",           # 抖音同款、豆包同款、剪映同款
    "解说小明": "zh_male_jieshuoxiaoming_uranus_bigtts",
    "广告解说": "zh_male_guanggaojieshuo_uranus_bigtts",         # 剪映同款
    "译制片男": "zh_male_yizhipiannan_uranus_bigtts",
    "擎苍": "zh_male_qingcang_uranus_bigtts",                    # 番茄小说、豆包、抖音、剪映同款
    "儒雅青年": "zh_male_ruyaqingnian_uranus_bigtts",            # 番茄小说、豆包、剪映同款
    "渊博小叔": "zh_male_yuanboxiaoshu_uranus_bigtts",
    "开朗弟弟": "zh_male_kailangdidi_uranus_bigtts",             # 抖音同款、剪映同款
    "阳光青年": "zh_male_yangguangqingnian_uranus_bigtts",
    "清爽男大": "zh_male_qingshuangnanda_uranus_bigtts",         # 豆包同款
    "深夜播客": "zh_male_shenyeboke_uranus_bigtts",
    "云舟": "zh_male_m191_uranus_bigtts",
    "知性女声": "zh_female_zhixingnv_uranus_bigtts",
    "爽快思思": "zh_female_shuangkuaisisi_uranus_bigtts",
    "流畅女声": "zh_female_liuchangnv_uranus_bigtts",
    "直率英子": "zh_female_zhishuaiyingzi_uranus_bigtts",      # 抖音同款、豆包同款、剪映同款
    "猴哥": "zh_male_sunwukong_uranus_bigtts",
    "熊二": "zh_male_xionger_uranus_bigtts",                    # 抖音同款、豆包同款、剪映同款
}
DEFAULT_SPEAKER = "磁性解说男声"


def voice_type(speaker: str) -> str:
    """中文名换成官方 voice_type；本来就是 voice_type 的原样用。"""
    name = str(speaker or DEFAULT_SPEAKER).strip().removesuffix(" 2.0").removesuffix("2.0").strip()
    if name in VOICES:
        return VOICES[name]
    if "_" in name:
        return name
    raise StageError(ui.t(f"火山引擎配音没有「{speaker}」这个音色名，可选：{'、'.join(VOICES)}；或直接写官方 voice_type",
                          f"Volcengine TTS has no voice named \"{speaker}\". Use one of: {', '.join(VOICES)}; or write the official voice_type"))


def is_classic(vt: str) -> bool:
    """老版音色（小模型，编号以 BV 开头）：走老接口，钥匙要 APP_ID 和 ACCESS_KEY 两个值。"""
    return vt.upper().startswith("BV")


def resource_id(vt: str) -> str:
    """接口用它选模型版本、也决定按哪种价收费：2.0 音色（名字里带 uranus）只能配 seed-tts-2.0，其余大模型音色是 1.0。"""
    return "seed-tts-2.0" if "uranus" in vt else "seed-tts-1.0"


def _read_keys() -> dict[str, str]:
    keys = {k: v for k, v in os.environ.items() if k.startswith("VOLC_TTS_") and v}
    if KEY_FILE.exists():
        for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.strip().partition("=")
            if sep and k.startswith("VOLC_TTS_") and v.strip() and k not in keys:
                keys[k] = v.strip().strip('"').strip("'")
    return keys


def scrub(text: str) -> str:
    """报错原话交出去之前，把钥匙的值抹掉（服务端万一把请求头回显在报错里）。"""
    for v in _read_keys().values():
        if len(v) >= 6:
            text = text.replace(v, "***")
    return text


def auth_headers() -> dict[str, str]:
    keys = _read_keys()
    if keys.get("VOLC_TTS_API_KEY"):
        return {"X-Api-Key": keys["VOLC_TTS_API_KEY"]}
    if keys.get("VOLC_TTS_APP_ID") and keys.get("VOLC_TTS_ACCESS_KEY"):
        return {"X-Api-App-Id": keys["VOLC_TTS_APP_ID"], "X-Api-Access-Key": keys["VOLC_TTS_ACCESS_KEY"]}
    raise StageError(ui.t("火山引擎配音还没有钥匙：在火山引擎控制台开通「豆包语音」拿到 API Key，"
                          f"写进 {KEY_FILE}（一行 VOLC_TTS_API_KEY=你的值）或设成同名环境变量。做法见 .claude/skills/millen-vfreel/5-sound.md",
                          "No Volcengine TTS key yet. Enable Doubao Speech in the Volcengine console to get an API key, then put it in "
                          f"{KEY_FILE} (one line: VOLC_TTS_API_KEY=your-key) or set an environment variable with that name. "
                          "Steps: .claude/skills/millen-vfreel/5-sound.md"))


def classic_keys() -> tuple[str, str, str]:
    """老版音色要的三样：应用编号、令牌、集群（集群默认 volcano_tts）。"""
    keys = _read_keys()
    if keys.get("VOLC_TTS_APP_ID") and keys.get("VOLC_TTS_ACCESS_KEY"):
        return keys["VOLC_TTS_APP_ID"], keys["VOLC_TTS_ACCESS_KEY"], keys.get("VOLC_TTS_CLUSTER") or "volcano_tts"
    raise StageError(ui.t("这个音色是火山引擎的老版音色（编号以 BV 开头），要两个值才能调：在火山引擎控制台「豆包语音」拿到 APP ID 和 Access Token，"
                          f"写进 {KEY_FILE}（两行：VOLC_TTS_APP_ID=…… 和 VOLC_TTS_ACCESS_KEY=……），并在控制台给这个音色下单。做法见 .claude/skills/millen-vfreel/5-sound.md",
                          "This is a classic Volcengine voice (id starts with BV) and needs two values. Get the APP ID and Access Token "
                          f"from Doubao Speech in the Volcengine console, put them in {KEY_FILE} (two lines: VOLC_TTS_APP_ID=... and "
                          "VOLC_TTS_ACCESS_KEY=...), and purchase this voice in the console. Steps: .claude/skills/millen-vfreel/5-sound.md"))


def ready(speaker: str = DEFAULT_SPEAKER) -> str:
    """这个音色现在能不能调：能调返回空字符串，不能调返回一句原因（不抛错，给选音色的清单用）。"""
    try:
        classic_keys() if is_classic(voice_type(speaker)) else auth_headers()
        return ""
    except StageError as e:
        return str(e)


def check(speaker: str = DEFAULT_SPEAKER) -> None:
    classic_keys() if is_classic(voice_type(speaker)) else auth_headers()
    need("ffmpeg")


def request_body_v1(text: str, vt: str, appid: str, cluster: str, speed: float = 1.0, loudness: float = 1.0,
                    emotion: str | None = None) -> dict:
    """老接口的请求（docs/6561/79823）。speed / loudness 直接是倍数：语速 [0.2, 3]，音量 [0.1, 3]。采样率最高 24000。"""
    if len(text.encode("utf-8")) > V1_MAX_BYTES:
        raise StageError(ui.t(f"这句太长（{len(text)} 字），老版音色一次最多约 340 个汉字，拆成两句",
                              f"This line is too long ({len(text)} characters). Classic voices take at most 1024 bytes at a time. Split it into two lines"))
    clamp = lambda x, lo, hi: round(max(lo, min(hi, float(x))), 2)
    audio: dict = {"voice_type": vt, "encoding": "mp3", "rate": 24000, "speed_ratio": clamp(speed, 0.2, 3), "volume_ratio": clamp(loudness, 0.1, 3),
                   "pitch_ratio": 1.0}
    if emotion:
        audio["emotion"] = emotion
    return {"app": {"appid": appid, "token": "access_token", "cluster": cluster}, "user": {"uid": "vidfactory"}, "audio": audio,
            "request": {"reqid": str(uuid.uuid4()), "text": text, "text_type": "plain", "operation": "query"}}


def parse_v1(raw: bytes | str) -> bytes:
    """老接口一次回一个 JSON：code=3000 是成功，data 是 base64 的整段音频。别的 code 是报错，原话交出去。"""
    try:
        row = json.loads(raw)
    except json.JSONDecodeError:
        raise StageError(scrub(ui.t(f"火山引擎配音（老接口）回的不是 JSON：{str(raw)[:200]}",
                                    f"Volcengine TTS (classic API) did not return JSON: {str(raw)[:200]}"))) from None
    if row.get("code") != V1_OK:
        msg = str(row.get("message") or "")
        hint = ui.t("（这个音色还没在控制台下单）", " (this voice is not purchased in the console yet)") if "access denied" in msg else ""
        raise StageError(ui.t(f"火山引擎配音（老接口）报错 {row.get('code')}：{scrub(msg)[:300]}{hint}",
                              f"Volcengine TTS (classic API) error {row.get('code')}: {scrub(msg)[:300]}{hint}"))
    if not row.get("data"):
        raise StageError(ui.t("火山引擎配音（老接口）没有返回音频", "Volcengine TTS (classic API) returned no audio. Try again"))
    return base64.b64decode(row["data"])


def _fetch_v1(text: str, vt: str, speed: float, loudness: float, emotion: str | None, timeout: float = 60.0) -> bytes:
    appid, token, cluster = classic_keys()
    last = ""
    for k in range(3):
        body = request_body_v1(text, vt, appid, cluster, speed, loudness, emotion)      # 每次重试都要新的 reqid
        try:
            req = urllib.request.Request(URL_V1, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                         headers={"Authorization": f"Bearer;{token}", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return parse_v1(resp.read())
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try:
                return parse_v1(raw)                 # 老接口报错时也回 JSON，里面有原因
            except StageError:
                raise
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)
            time.sleep(1.5 * (k + 1))
    raise StageError(ui.t(f"火山引擎配音连不上：{last}", f"Cannot reach Volcengine TTS: {last}. Check the network and retry"))


def request_body(text: str, vt: str, speed: float = 1.0, loudness: float = 1.0, emotion: str | None = None,
                 instruct: str = "") -> dict:
    """speed / loudness 是倍数（1.2 = 快两成）。接口要的是 [-50, 100]：100 代表 2 倍，-50 代表 0.5 倍。"""
    rate = lambda x: int(round(max(-50, min(100, (float(x) - 1.0) * 100))))
    audio: dict = {"format": "mp3", "sample_rate": SAMPLE_RATE, "speech_rate": rate(speed), "loudness_rate": rate(loudness)}
    if emotion:
        audio["emotion"] = emotion
    params: dict = {"text": text, "speaker": vt, "audio_params": audio}
    additions: dict = {"disable_markdown_filter": True}
    if instruct and resource_id(vt) == "seed-tts-2.0":      # 语音指令只有 2.0 音色认；1.0 传了也没用，干脆不传
        additions["context_texts"] = [instruct]
    params["additions"] = json.dumps(additions, ensure_ascii=False)
    return {"user": {"uid": "vidfactory"}, "req_params": params}


def parse_stream(lines) -> bytes:
    """接口一行一个 JSON：data 是一小段 base64 音频，最后一行 code=20000000 表示合成结束。别的 code 都是报错。"""
    audio, ended = bytearray(), False
    for raw in lines:
        raw = raw.strip()
        if not raw:
            continue
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", "replace")
        if raw.startswith("data:"):
            raw = raw[5:].strip()
        try:
            row = json.loads(raw)
        except json.JSONDecodeError:
            continue
        code = row.get("code", 0)
        if code not in OK_CODES:
            msg = str(row.get('message') or '')[:300]
            raise StageError(scrub(ui.t(f"火山引擎配音报错 {code}：{msg}", f"Volcengine TTS error {code}: {msg}")))
        if row.get("data"):
            audio += base64.b64decode(row["data"])
        ended = ended or code == 20000000
    if not audio:
        raise StageError(ui.t("火山引擎配音没有返回音频", "Volcengine TTS returned no audio. Try again"))
    if not ended:          # 断线或服务端中途停了：只收到半句，不能当成读完了交给后面
        raise StageError(ui.t("火山引擎配音没收完（没等到结束标记 20000000），这句作废",
                              "Volcengine TTS stopped early (no end marker 20000000). This line was dropped. Run again"))
    return bytes(audio)


def _fetch(body: dict, vt: str, timeout: float = 60.0) -> bytes:
    headers = {**auth_headers(), "X-Api-Resource-Id": resource_id(vt), "X-Api-Request-Id": str(uuid.uuid4()),
               "Content-Type": "application/json"}
    last = ""
    for k in range(3):
        try:
            req = urllib.request.Request(URL, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return parse_stream(resp)
        except urllib.error.HTTPError as e:      # 钥匙不对、没开通、音色没权限：重试没用，把服务端原话交出去（里面没有钥匙）
            body = scrub(e.read().decode('utf-8', 'replace'))[:300]
            raise StageError(ui.t(f"火山引擎配音被拒（HTTP {e.code}）：{body}{refusal.hint(e.code)}",
                                  f"Volcengine TTS refused the request (HTTP {e.code}): {body}{refusal.hint(e.code)}")) from None
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = str(e)
            time.sleep(1.5 * (k + 1))
    raise StageError(ui.t(f"火山引擎配音连不上：{last}", f"Cannot reach Volcengine TTS: {last}. Check the network and retry"))


def synthesize(text: str, out_wav: Path, speaker: str = DEFAULT_SPEAKER, speed: float = 1.0, loudness: float = 1.0,
               emotion: str | None = None, instruct: str = "", natural: bool = False, **_) -> Path:
    need("ffmpeg")
    vt = voice_type(speaker)
    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    mp3 = out_wav.with_suffix(".volc.mp3")
    if is_classic(vt):
        mp3.write_bytes(_fetch_v1(text, vt, speed, loudness, emotion))
    else:
        mp3.write_bytes(_fetch(request_body(text, vt, speed, loudness, emotion, instruct), vt))
    # 和本机配音同一套收尾：掐头去尾的静音（mp3 句首天生带不到 0.1 秒空白），再统一响度
    af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
          "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
    if not natural:
        af += ",loudnorm=I=-16:TP=-1.5:LRA=11"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af", af,
         "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out_wav)], capture=True)
    mp3.unlink(missing_ok=True)
    return out_wav


def synthesize_batch(items: list[tuple[str, Path]], **opts) -> None:
    check(opts.get("speaker") or DEFAULT_SPEAKER)
    who = opts.get('speaker') or DEFAULT_SPEAKER
    log(ui.t(f"火山引擎配音（{who}）合成 {len(items)} 句", f"Volcengine TTS ({who}): synthesizing {len(items)} lines"))
    for text, out in items:
        synthesize(text, Path(out), **opts)
