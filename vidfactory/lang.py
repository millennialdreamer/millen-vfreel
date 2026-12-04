"""语言包：一条片说哪种语言，各处照这一页办。只认三种：zh 中文（默认）、en 英文、ja 日文。

script.json 顶层 "lang" 写 "zh-CN" / "en" / "ja"（"en-US"、"ja-JP" 这类带地区的写法也认）；选题.json 顶层也可以写 lang，
写剧本的模型照它选语言。

每种语言的全部规则都在下面 PACKS 里一处定义：配音（模型读哪种语言、默认说话人、口吻、系统朗读）、听写核对、
一句多长、读多慢算拖拍、全片语速下限、剧本检查的钩子 / 说教 / 回扣 / 同模板、字幕怎么分屏、用什么字体。
别的模块只问 pack(lang) 要，不自己写 if lang == ...；加一种语言 = 在这里加一个 Pack（再让 tests/test_lang.py 过）。
画面那边（vidfactory/visual/remotion/src/lib/fonts.ts、lib/anim.ts）是另一种语言写的程序，读不到这页：
字体和字幕分屏在那边按同一个 lang 实现，这里的 fonts / caption 两格写它们该是什么样，测试核对两边一致。

带「起步值」的数字只在一两条片上量过（见各格注释），以后多做几条再调。
"""
from __future__ import annotations

from dataclasses import dataclass, field

LANGS = ("zh", "en", "ja")


@dataclass(frozen=True)
class Pack:
    code: str
    name: str                      # 给人看的名字（中文）
    # ---- 配音 ----
    qwen: str                      # 本机开源配音模型（Qwen3-TTS）的 lang_code
    speaker: str                   # 没点名时的默认说话人；中文是空：中文走出片程序自己的默认声音
    instruct: str                  # 给配音模型的口吻说明；中文是空：中文的口吻在出片程序里定
    say: tuple                     # 系统朗读：(macOS say 的嗓子, espeak-ng 的语言, 语速)
    onepass: bool                  # 能不能整篇一次合成再按逐字对齐切句（只有中文做了对齐）
    pause_extra: float             # 逐句合成时句间多停几秒，才不像抢话
    # ---- 听写核对 ----
    asr: str                       # whisper 的语言代码
    asr_hint: str                  # 不给原句当提示时，给听写的一句开场提示
    asr_prompt_line: bool          # 听写时把原句当提示（日文：让它照原句的汉字假名写法出字）。代价：读错汉字听不出来
    # ---- 长短快慢 ----
    unit: str                      # 长度按什么数
    len_factor: float              # 一句的长度上限 = 中文上限 × 它
    min_cps: float                 # 每秒至少念几个字符，再慢就是模型拖拍，换种子重读
    rate_floor: float              # 全片每秒至少几个字符（只数字母、数字、汉字、假名，不数空格标点），低于它自审要报
    est_cps: float                 # 估时长用：念的时候每秒约几个字符（同上的数法）；剧本检查拿它估全片多长
    say_max: str                   # 提炼大字（visual.say）最长多少：写稿规矩，1-script.md 的表照抄，测试核对两边一致
    # ---- 剧本检查（vidfactory/scriptlint.py 照这些查；空表 = 这项没查，会明说） ----
    hook_question: tuple = ()
    hook_counter: tuple = ()
    hook_suspense: tuple = ()
    preachy: tuple = ()            # ((正则, 给人看的说明), ...)
    echo: str = "bigram"           # 结尾回扣怎么算「有共同的词」：bigram 两个字一组；word 按单词；kanji 只取汉字片假名的两字组
    # ---- 画面（实现在 remotion 那边，这里写它该是什么样） ----
    caption: str = ""              # 字幕怎么分屏
    fonts: tuple = ()              # 排在最前的字体；空 = 用仓库自带字体
    rare_chars: bool = False       # 要不要查自带字体缺的生僻字（只有中文用自带字体）
    spell_out: str = ""            # 配音常读错、要在 tts_text 里改写的字（正则）；空 = 不查
    spell_how: str = ""            # 改写成什么
    free_listen_below: float = 0.0 # 不带提示再听一遍，相似度低于它的句列进「读音待听」；0 = 不做（带提示听写的语言才需要）
    notes: tuple = field(default=())   # 拿不准的地方，交片说明和技能页照抄
    # ---- 英文界面给人看的说法（vidfactory/ui.py 是英文时，剧本检查的提示用这几格） ----
    name_en: str = ""              # 语言的英文名
    unit_en: str = "characters"    # 长度单位的英文说法
    spell_how_en: str = ""         # spell_how 的英文说法


_ZH = Pack(
    code="zh", name="中文", name_en="Chinese", qwen="chinese", speaker="", instruct="",
    say=("Tingting", "cmn", 240), onepass=True, pause_extra=0.0,
    asr="zh", asr_hint="以下是普通话的句子。", asr_prompt_line=False,
    unit="字", len_factor=1.0, min_cps=3.0,
    rate_floor=4.8,                # 起步值：账号前十几条片定的「快口播」下限
    est_cps=5.2,                   # 起步值：快口播目标 5.2–5.8 字/秒取低头
    say_max="≤ 12 字",
    hook_question=(r"[？?]", r"吗", r"呢[，,。！!]?$", r"为什么", r"凭什么", r"怎么", r"多少", r"多久", r"多远", r"几[个次年天]",
                   r"谁", r"哪", r"什么", r"能不能", r"会不会", r"是不是", r"猜"),
    hook_counter=(r"你(总)?以为", r"总以为", r"其实", r"竟然?", r"居然", r"反而", r"不是.{0,12}而是", r"恰恰", r"偏偏",
                  r"真相", r"没人告诉你", r"越.{1,6}越", r"错了", r"假的", r"骗", r"并不", r"根本不", r"却"),
    hook_suspense=(r"直到", r"没想到", r"结果", r"后来", r"最后一", r"秘密", r"差点", r"只剩", r"还剩", r"第[0-9一二三四五六七八九十百千万]+[天次年个]",
                   r"如果", r"要是", r"假如", r"万年", r"亿", r"已经", r"^我是", r"被.{0,6}[0-9一二三四五六七八九十百千万]+"),
    preachy=(
        (r"要知道", "要知道…"), (r"记住", "记住…"), (r"应该", "应该…"), (r"别再", "别再…"), (r"不要再?", "不要…"),
        (r"一定要", "一定要…"), (r"千万", "千万…"), (r"可以.{0,12}[，,]?\s*但", "可以…但…"), (r"就.{0,12}吧", "就…吧"),
        (r"吧[。！!]?$", "…吧（劝人）"), (r"[，,]\s*就[^，,。]{1,10}[。！!]?$", "（条件），就…（劝人怎么做）"), (r"才是", "…才是…"),
        (r"学会", "学会…"), (r"不如", "不如…"), (r"请[你您大]", "请…"), (r"所以说", "所以说…"), (r"说到底", "说到底…"),
        (r"归根(结|到)底", "归根结底…"), (r"道理", "…道理"), (r"建议", "建议…"), (r"务必", "务必…"), (r"(我们|你)要", "我们/你要…"),
    ),
    echo="bigram",
    caption="按词分屏（Intl.Segmenter 中文分词），一屏不超过一行半",
    rare_chars=True,
)

_EN = Pack(
    code="en", name="英文", name_en="English", qwen="english", speaker="ryan",
    instruct="Speak like a news commentator on a short video: brisk, energetic, clear, with natural rises and falls.",
    say=("Samantha", "en-us", 190), onepass=False, pause_extra=0.1,
    asr="en", asr_hint="", asr_prompt_line=False,
    unit="字符", len_factor=3.2,  # 起步值：英文连空格标点每秒约 13 个字符，中文约 5 个字
    min_cps=8.0,
    rate_floor=9.5,                # 起步值：两条英文片（ryan，1.15 倍）全片实测 10.5、10.9
    est_cps=11.0,                  # 起步值：全自动英文片念的时候实测每秒 11.0 个字母数字
    say_max="≤ 4 个词",            # 起步值：12 个汉字的意思量，英文大约 3–4 个词
    hook_question=(r"\?", r"\b(why|how|what|who|whose|which|when|where)\b", r"\b(guess|can you|could you|would you|do you|did you|is it|are you)\b"),
    hook_counter=(r"\b(actually|but|yet|instead|however|surprising(ly)?|despite|even though|turns out|wrong|myth|secret|nobody|no one|never)\b",
                  r"\bnot\b.{0,30}\bbut\b", r"\b(all at once|backwards|the opposite)\b"),
    hook_suspense=(r"\b(until|finally|almost|nearly|already|only|still|just|left)\b",
                   r"\b\d[\d,.]*\s*(%|percent|thousand|million|billion|trillion|years?|days?|hours?|times|x)\b", r"\$\s?\d", r"^(if|what if)\b"),
    preachy=(
        (r"\bremember\b", "remember…"), (r"\b(you|we) (should|must|need to|have to|ought to)\b", "you/we should…"),
        (r"(^|[.!?]\s+)(don'?t|do not|never|stop)\b", "don't… / never…（劝人）"), (r"\bmake sure\b", "make sure…"),
        (r"\blearn to\b", "learn to…"), (r"\bthe (lesson|moral|takeaway)\b", "the lesson/moral…"),
        (r"\bat the end of the day\b", "at the end of the day…"), (r"\bwhat (really )?matters is\b", "what matters is…"),
        (r"\bthat'?s (the|what) .{0,20}\b(truth|point|key)\b", "that's the truth/key…"), (r"\blet'?s all\b", "let's all…"),
    ),
    echo="word",
    caption="按单词分屏，句中标点后先断，再让每屏长度尽量平均（不留一两个词的尾巴）；字号比中文小一号",
    notes=("剧本检查的英文词表只在两三条片上试过，漏报、误报都可能有；拿不准就对着 1-script.md 自己看。",),
)

_JA = Pack(
    code="ja", name="日文", name_en="Japanese", qwen="japanese", speaker="ono_anna",
    instruct="ニュース解説の動画のように、テンポよく、はっきりと、抑揚をつけて自然に話す。",
    say=("Kyoko", "ja", 210), onepass=False, pause_extra=0.1,
    asr="ja", asr_hint="", asr_prompt_line=True,
    unit="文字", len_factor=1.45,  # 起步值：日文一句要比中文多写些假名才说得清
    min_cps=3.5,
    rate_floor=4.2,                # 起步值：两条日文片（ono_anna）全片实测 4.5、4.6
    est_cps=4.8,                   # 起步值：全自动日文片念的时候实测每秒 4.8 个字（汉字、假名都算一个）
    say_max="≤ 12 字",
    hook_question=(r"[？?]", r"(なぜ|なんで|どうして|どうやって|何|なに|誰|だれ|どこ|いつ|いくら|どれ|どっち)", r"(でしょうか|だろうか|かな|のか)[。？?]?$"),
    hook_counter=(r"(なのに|でも|しかし|ところが|実は|じつは|意外|逆に|むしろ|ではなく|じゃなく|本当は|まさか|にもかかわらず|思われがち|と思って)",),
    hook_suspense=(r"(ついに|とうとう|結局|最後の|残り|あと[0-9０-９一二三四五六七八九十]|もし|まだ|すでに|もう)",
                   r"[0-9０-９一二三四五六七八九十百千万億]+(億|万|年|日|回|倍|%|％|秒|キロ|ドル|円)"),
    preachy=(
        (r"べき", "…べき"), (r"(しなければ|しないと)(いけない|ならない|だめ)", "…しなければ"), (r"(大切|大事|重要)(です|だ|なのは|なこと)", "…が大切"),
        (r"(覚えて|忘れないで)(おこう|ください|ほしい)", "覚えておこう…"), (r"ましょう[。！!]?$", "…しましょう（劝人）"),
        (r"てください[。！!]?$", "…てください（劝人）"), (r"(教訓|要するに|結局のところ|つまり大事)", "要するに…"),
    ),
    echo="kanji",
    caption="按词分屏，只在平假名转到汉字、片假名、字母处断，不把动词词尾拆到下一屏；「」里的名字不断开",
    fonts=("Hiragino Sans", "Yu Gothic", "Noto Sans CJK JP"),
    spell_out=r"[A-Za-zＡ-Ｚａ-ｚ]{2,}",   # 实测：「JAXA」被读成「ジャックさん」
    spell_how="片假名（JAXA → ジャクサ，NASA → ナサ）",
    spell_how_en="katakana (JAXA → ジャクサ, NASA → ナサ)",
    free_listen_below=0.87,        # 起步值：两条全自动日文片，读错的句（JAXA、献立、減る）0.81–0.86；读对的句因汉字和假名写法不同也会低到 0.85，宁可多听几句。没有读音转换工具，只能这样粗比
    notes=("听写时把原句当提示，汉字读错（音读、训读）听不出来；拿不准读法的词在 tts_text 里写成假名。",
           "Linux、Windows 要自己装 Noto Sans CJK JP，没装会落到中文字形。"),
)

PACKS: dict[str, Pack] = {p.code: p for p in (_ZH, _EN, _JA)}
NAMES = {k: p.name for k, p in PACKS.items()}


def code(lang: str | None) -> str:
    """把 "zh-CN" / "en-US" / "ja" 这类写法归成 zh / en / ja；不认识的按中文办。"""
    head = str(lang or "").strip().lower().replace("_", "-").split("-")[0]
    return head if head in LANGS else "zh"


def of(script) -> str:
    """Script 对象或 script.json 的字典 → zh / en / ja。"""
    raw = script.get("lang") if isinstance(script, dict) else getattr(script, "lang", "")
    return code(raw)


def pack(lang) -> Pack:
    """语言代码、Script 对象或 script.json 字典 → 这种语言的 Pack。"""
    if isinstance(lang, dict) or hasattr(lang, "lines"):
        return PACKS[of(lang)]
    return PACKS[code(lang)]


def plain(text: str, lang) -> str:
    """比对读音用的归一：全角转半角、小写、去标点空白；日文把片假名并成平假名。"""
    import re, unicodedata
    t = unicodedata.normalize("NFKC", str(text or "")).lower()
    if pack(lang).code == "ja":
        t = "".join(chr(ord(c) - 0x60) if "\u30a1" <= c <= "\u30f6" else c for c in t)
    return re.sub(r"[\W_]+", "", t)


def similar(a: str, b: str, lang) -> float:
    from difflib import SequenceMatcher
    x, y = plain(a, lang), plain(b, lang)
    return 1.0 if not x else round(SequenceMatcher(None, x, y).ratio(), 3)


def listen_list(lines: list[dict], heard: dict[str, str], lang) -> list[dict]:
    """不带提示的听写（heard：句 id → 听到的）和原句、tts_text 都差得多的句 → 交给人听的清单。"""
    p = pack(lang)
    if not p.free_listen_below:
        return []
    out = []
    for l in lines:
        h = heard.get(str(l.get("id")))
        if h is None:
            continue
        s = max(similar(t, h, lang) for t in (l.get("text", ""), l.get("tts_text")) if t)
        if s < p.free_listen_below:
            out.append({"句": l.get("id"), "原句": l.get("text"), "不带提示听到": h, "相似度": s})
    return out


def max_chars(base: int, lang: str) -> int:
    return int(round(base * pack(lang).len_factor))


# 旧名字（别的模块和测试还在用），都从 PACKS 生成，不另写一份
QWEN_LANG = {k: p.qwen for k, p in PACKS.items()}
SPEAKER = {k: p.speaker for k, p in PACKS.items() if p.speaker}
INSTRUCT = {k: p.instruct for k, p in PACKS.items() if p.instruct}
SAY = {k: p.say for k, p in PACKS.items()}
ASR = {k: p.asr for k, p in PACKS.items()}
LEN_FACTOR = {k: p.len_factor for k, p in PACKS.items()}
MIN_CPS = {k: p.min_cps for k, p in PACKS.items()}
