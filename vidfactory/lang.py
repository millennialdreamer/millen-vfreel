"""这条片说哪种语言，各处照它办。只认三种：zh 中文（默认）、en 英文、ja 日文。

script.json 顶层 "lang" 写 "zh-CN" / "en" / "ja"（"en-US"、"ja-JP" 这类带地区的写法也认）。
配音模型用哪种语言读、听写按哪种语言核对、一句最多多长、系统朗读用哪个嗓子，都从这里取；画面那边的字体和字幕分段在
vidfactory/visual/remotion/src/lib/fonts.ts 和 lib/anim.ts（按同一个 lang 走）。
英文、日文现在能走的是「现成剧本出片」；让模型全自动写英文、日文稿还没实跑过。
"""
from __future__ import annotations

LANGS = ("zh", "en", "ja")
NAMES = {"zh": "中文", "en": "英文", "ja": "日文"}


def code(lang: str | None) -> str:
    """把 "zh-CN" / "en-US" / "ja" 这类写法归成 zh / en / ja；不认识的按中文办。"""
    head = str(lang or "").strip().lower().replace("_", "-").split("-")[0]
    return head if head in LANGS else "zh"


def of(script) -> str:
    """Script 对象或 script.json 的字典 → zh / en / ja。"""
    raw = script.get("lang") if isinstance(script, dict) else getattr(script, "lang", "")
    return code(raw)


# 本机开源配音模型（Qwen3-TTS CustomVoice）：读哪种语言、没点名时用哪个说话人、口吻怎么交代
QWEN_LANG = {"zh": "chinese", "en": "english", "ja": "japanese"}
SPEAKER = {"en": "ryan", "ja": "ono_anna"}          # 中文不在这里：中文用出片程序自己的默认
INSTRUCT = {
    "en": "Speak like a news commentator on a short video: brisk, energetic, clear, with natural rises and falls.",
    "ja": "ニュース解説の動画のように、テンポよく、はっきりと、抑揚をつけて自然に話す。",
}
# 系统朗读：（macOS say 的嗓子，espeak-ng 的语言，语速）
SAY = {"zh": ("Tingting", "cmn", 240), "en": ("Samantha", "en-us", 190), "ja": ("Kyoko", "ja", 210)}
# 听写核对：whisper 的语言代码
ASR = {"zh": "zh", "en": "en", "ja": "ja"}
# 一句旁白的长度：英文一个字母远比一个汉字短（实测约每秒 13 个字符，中文约 5 个），上限放宽到 3.2 倍；日文假名多（实测约每秒 6.5 个），放宽到 1.45 倍
LEN_FACTOR = {"zh": 1.0, "en": 3.2, "ja": 1.45}
# 读得太慢（模型拖拍）的线：每秒至少念这么多个字符
MIN_CPS = {"zh": 3.0, "en": 8.0, "ja": 3.5}


def max_chars(base: int, lang: str) -> int:
    return int(round(base * LEN_FACTOR.get(code(lang), 1.0)))
