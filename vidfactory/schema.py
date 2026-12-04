"""script.json 的结构与校验。字段定义见 docs/script-schema.md。"""
from __future__ import annotations
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from . import lang as _lang
from . import ui

DEFAULT_FORMAT = {"width": 1080, "height": 1920, "fps": 30}
DEFAULT_VOICE = {"provider": "qwen3", "speaker": "ryan"}   # 剧本没写 voice 时读进来的占位；真配音前 cli.pick_voice 会按这台机器的情况换掉。Qwen3-TTS（Apache-2.0）；备选 {"provider": "say", "voice": "Tingting"}
DEFAULT_MUSIC = {"bpm": 100, "seed": 0, "bed_db": -16, "duck_db": -10, "pause_lift_db": 3}   # 程序合成 BGM：句子起点吸附到拍；人声时压 duck_db，停顿抬 pause_lift_db
MAX_LINE_CHARS = 40          # 一句旁白超过这个长度基本必超 5 秒
WARN_LINE_CHARS = 24
CAP_MODES = ("full", "quiet", "hidden", "pop", "plain")   # 字幕显示档：full 正常 / quiet 弱化（顶部大字在说时让位）/ hidden 不显示
COLUMNS = ("假如你是X", "为什么会这样", "同题比赛", "")
CLAIM_KINDS = ("fact", "inference", "analogy", "hypothesis", "simulation")
CLAIM_STATUSES = ("verified", "unverified", "disputed")


@dataclass
class Line:
    id: str
    text: str                              # 旁白原文 = 字幕显示（可含阿拉伯数字、%）
    tts_text: str = ""                     # 给 TTS 读的版本（空则读 text）；数字写成中文可避免读错
    on_screen: str = ""                    # 屏幕大字（空则用 text）
    visual_prompt: str = ""                # 给写组件的人/AI 的画面描述
    broll_keywords: list[str] = field(default_factory=list)
    pause_after: float = 0.35              # 这句读完后的停顿秒数（画面仍属于这句）
    data: dict[str, Any] = field(default_factory=dict)   # 图表数字等结构化数据，组件直接取用
    en: str = ""                           # 英文副字幕（Vibe 夜曲风：中文宋体 + 英文 Lora Italic）
    emph: str = ""                         # 这句字幕里唯一染金的词（一句最多一处）
    sfx: list[dict[str, Any]] = field(default_factory=list)   # 音效事件 [{"at": 相对本句起点秒, "name": "tick", ...}]
    beat: str = ""                         # 情绪角色 hook/build/drop/breath/payoff（music.mode=score 时驱动配乐段落，画面也可读）
    silent: bool = False                   # 无旁白卡（标题卡/结尾卡）：不合成配音，时长 = pause_after
    cap: str = "full"                      # 字幕档 full/quiet/hidden（2026-11-19，反对者审视第 6 条：大字和字幕别说同一句）
    claims: list[str] = field(default_factory=list)  # 本句使用的事实/推论编号
    assets: list[str] = field(default_factory=list)  # 本句使用的素材编号
    visual: dict[str, Any] = field(default_factory=dict)  # 可执行的讲解组件输入


@dataclass
class Script:
    slug: str
    title: str
    lines: list[Line]
    lang: str = "zh-CN"
    theme: str = "ink"
    format: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_FORMAT))
    voice: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_VOICE))
    description: str = ""
    tags: list[str] = field(default_factory=list)
    music: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_MUSIC))
    # 2026-11-19 选题与结构（反对者审视第 1、4 条），都可选，旧剧本不写照常通过
    stop_reason: str = ""                  # 一句话：观众凭什么停下来
    structure: str = ""                    # 结构名，从 docs/structures.md 的结构库里选
    hero: str = ""                         # 画面主角：一个具体物件或角色（开头出现、中途变形、结尾回来）
    column: str = ""                       # 栏目：三档之一；空值表示旧剧本未归类
    mechanisms: list[str] = field(default_factory=list)
    main_claim: str = ""
    takeaway: str = ""
    sources: list[dict[str, Any]] = field(default_factory=list)
    claims: list[dict[str, Any]] = field(default_factory=list)
    assets: list[dict[str, Any]] = field(default_factory=list)



class ScriptError(ValueError):
    pass


def load_script(path: Path) -> Script:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ScriptError(ui.t(f"找不到剧本: {path}", f"No script at {path}. Create it first with ./vf new <slug>."))
    except json.JSONDecodeError as e:
        raise ScriptError(ui.t(f"剧本不是合法 JSON: {path}: {e}", f"The script is not valid JSON: {path}: {e}"))
    return parse_script(raw)


def parse_script(raw: dict) -> Script:
    for key in ("slug", "title", "lines"):
        if key not in raw:
            raise ScriptError(ui.t(f"剧本缺少字段 {key!r}", f"The script is missing the field {key!r}."))
    if not isinstance(raw["lines"], list) or not raw["lines"]:
        raise ScriptError(ui.t("lines 必须是非空数组", "lines must be a non-empty array."))
    column = raw.get("column", "")
    if column is None:
        column = ""
    if not isinstance(column, str) or column not in COLUMNS:
        raise ScriptError(ui.t("column 只能是 假如你是X/为什么会这样/同题比赛/空字符串", "column must be one of 假如你是X / 为什么会这样 / 同题比赛, or an empty string."))

    def ids(value: Any, name: str, pattern: str | None = None) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
            raise ScriptError(ui.t(f"{name} 必须是非空字符串数组", f"{name} must be an array of non-empty strings."))
        result = [x.strip() for x in value]
        if len(set(result)) != len(result):
            raise ScriptError(ui.t(f"{name} 不能有重复项", f"{name} has duplicate items."))
        if pattern and any(not re.fullmatch(pattern, x) for x in result):
            raise ScriptError(ui.t(f"{name} 的编号格式不合法", f"{name} has an id in the wrong format."))
        return result

    mechanisms = ids(raw.get("mechanisms"), "mechanisms", r"M\d{3}")
    def records(value: Any, name: str, required: tuple[str, ...]) -> list[dict[str, Any]]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ScriptError(ui.t(f"{name} 必须是对象数组", f"{name} must be an array of objects."))
        result = []
        seen_ids: set[str] = set()
        for i, row in enumerate(value):
            if not isinstance(row, dict):
                raise ScriptError(ui.t(f"{name}[{i}] 不是对象", f"{name}[{i}] is not an object."))
            item = dict(row)
            for key in required:
                if not isinstance(item.get(key), str) or not item[key].strip():
                    raise ScriptError(ui.t(f"{name}[{i}].{key} 必须是非空字符串", f"{name}[{i}].{key} must be a non-empty string."))
                item[key] = item[key].strip()
            if item["id"] in seen_ids:
                raise ScriptError(ui.t(f"{name} 有重复 id: {item['id']}", f"{name} has a duplicate id: {item['id']}"))
            seen_ids.add(item["id"])
            result.append(item)
        return result

    sources = records(raw.get("sources"), "sources", ("id",))
    claims = records(raw.get("claims"), "claims", ("id", "text", "kind", "status"))
    assets = records(raw.get("assets"), "assets", ("id", "path"))
    for claim in claims:
        if claim["kind"] not in CLAIM_KINDS:
            raise ScriptError(ui.t(f"claim {claim['id']}: kind 不合法", f"claim {claim['id']}: kind is not valid."))
        if claim["status"] not in CLAIM_STATUSES:
            raise ScriptError(ui.t(f"claim {claim['id']}: status 不合法", f"claim {claim['id']}: status is not valid."))
        claim["sources"] = ids(claim.get("sources"), f"claim {claim['id']}.sources")
    for asset in assets:
        commercial = asset.get("commercial")
        if commercial is not None and not isinstance(commercial, bool):
            raise ScriptError(ui.t(f"asset {asset['id']}: commercial 必须是布尔值", f"asset {asset['id']}: commercial must be true or false."))

    lines: list[Line] = []
    seen: set[str] = set()
    for i, item in enumerate(raw["lines"]):
        if not isinstance(item, dict):
            raise ScriptError(ui.t(f"lines[{i}] 不是对象", f"lines[{i}] is not an object."))
        lid = str(item.get("id") or f"L{i+1:02d}")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", lid):
            raise ScriptError(ui.t(f"lines[{i}].id 只能用字母数字下划线: {lid!r}", f"lines[{i}].id may only use letters, digits, - and _: {lid!r}"))
        if lid in seen:
            raise ScriptError(ui.t(f"重复的 line id: {lid}", f"Duplicate line id: {lid}"))
        seen.add(lid)
        text = str(item.get("text", "")).strip()
        if not text:
            raise ScriptError(ui.t(f"{lid}: text 为空", f"{lid}: text is empty."))
        cap = _lang.max_chars(MAX_LINE_CHARS, raw.get("lang"))     # 英文、日文一个字符比一个汉字短，上限按语言放宽
        if len(text) > cap:
            raise ScriptError(ui.t(f"{lid}: 旁白 {len(text)} 字，超过 {cap} 字上限，请拆句", f"{lid}: the narration is {len(text)} characters, over the limit of {cap}. Split the line."))
        kw = item.get("broll_keywords") or []
        if isinstance(kw, str):
            kw = [k.strip() for k in re.split(r"[,，;；/]", kw) if k.strip()]
        line_claims = ids(item.get("claims"), f"{lid}.claims")
        line_assets = ids(item.get("assets"), f"{lid}.assets")
        visual = item.get("visual") or {}
        if not isinstance(visual, dict):
            raise ScriptError(ui.t(f"{lid}: visual 必须是对象", f"{lid}: visual must be an object."))
        if visual and (not isinstance(visual.get("type"), str) or not visual["type"].strip()):
            raise ScriptError(ui.t(f"{lid}: visual.type 必须是组件名", f"{lid}: visual.type must be a component name."))
        lines.append(Line(
            id=lid,
            text=text,
            tts_text=str(item.get("tts_text", "")).strip(),
            on_screen=str(item.get("on_screen", "")).strip(),
            visual_prompt=str(item.get("visual_prompt", "")).strip(),
            broll_keywords=[str(k) for k in kw],
            pause_after=float(item.get("pause_after", 0.35)),
            data=dict(item.get("data") or {}),
            en=str(item.get("en", "")).strip(),
            emph=str(item.get("emph", "")).strip(),
            sfx=[dict(e) for e in (item.get("sfx") or [])],
            silent=bool(item.get("silent", False)),
            beat=str(item.get("beat", "")).strip(),
            cap=str(item.get("cap") or "full").strip(),
            claims=line_claims, assets=line_assets, visual=dict(visual),
        ))
        if lines[-1].cap not in CAP_MODES:
            raise ScriptError(ui.t(f"{lid}: cap 只能是 full/quiet/hidden/pop/plain，现在是 {lines[-1].cap!r}", f"{lid}: cap must be full/quiet/hidden/pop/plain, not {lines[-1].cap!r}."))
        if lines[-1].beat and lines[-1].beat not in ("hook", "build", "drop", "breath", "payoff"):
            raise ScriptError(ui.t(f"{lid}: beat 只能是 hook/build/drop/breath/payoff", f"{lid}: beat must be hook/build/drop/breath/payoff."))
        if lines[-1].emph and lines[-1].emph not in text:
            raise ScriptError(ui.t(f"{lid}: emph「{lines[-1].emph}」不在 text 里", f"{lid}: emph \"{lines[-1].emph}\" is not in text."))
        for e in lines[-1].sfx:
            if "at" not in e or "name" not in e:
                raise ScriptError(ui.t(f"{lid}: sfx 每项要有 at 和 name", f"{lid}: every sfx item needs at and name."))
    fmt = dict(DEFAULT_FORMAT); fmt.update(raw.get("format") or {})
    voice = dict(DEFAULT_VOICE); voice.update(raw.get("voice") or {})
    music = dict(DEFAULT_MUSIC); music.update(raw.get("music") or {})
    for k in ("width", "height", "fps"):
        if not isinstance(fmt[k], int) or fmt[k] <= 0:
            raise ScriptError(ui.t(f"format.{k} 必须是正整数", f"format.{k} must be a positive integer."))
    extra = {}
    for k in ("stop_reason", "structure", "hero", "main_claim", "takeaway"):
        v = raw.get(k, "")
        if v is None: v = ""
        if not isinstance(v, str):
            raise ScriptError(ui.t(f"{k} 必须是一句字符串（现在是 {type(v).__name__}）", f"{k} must be a single string (it is a {type(v).__name__})."))
        extra[k] = v.strip()
    source_ids = {row["id"] for row in sources}
    claim_ids = {row["id"] for row in claims}
    asset_ids = {row["id"] for row in assets}
    for claim in claims:
        unknown = set(claim["sources"]) - source_ids
        if unknown:
            raise ScriptError(ui.t(f"claim {claim['id']}: 引用了不存在的 source: {', '.join(sorted(unknown))}", f"claim {claim['id']}: refers to sources that do not exist: {', '.join(sorted(unknown))}"))
    for line in lines:
        unknown_claims = set(line.claims) - claim_ids
        unknown_assets = set(line.assets) - asset_ids
        if unknown_claims:
            raise ScriptError(ui.t(f"{line.id}: 引用了不存在的 claim: {', '.join(sorted(unknown_claims))}", f"{line.id}: refers to claims that do not exist: {', '.join(sorted(unknown_claims))}"))
        if unknown_assets:
            raise ScriptError(ui.t(f"{line.id}: 引用了不存在的 asset: {', '.join(sorted(unknown_assets))}", f"{line.id}: refers to assets that do not exist: {', '.join(sorted(unknown_assets))}"))
    return Script(
        slug=str(raw["slug"]), title=str(raw["title"]), lines=lines,
        lang=str(raw.get("lang", "zh-CN")), theme=str(raw.get("theme", "ink")),
        format=fmt, voice=voice, description=str(raw.get("description", "")),
        tags=[str(t) for t in (raw.get("tags") or [])], music=music,
        column=column, mechanisms=mechanisms, sources=sources, claims=claims, assets=assets, **extra,
    )


# 剧本 visual.tpl 能写的镜头名（和画面工程 src/shots/ 里登记的一致，tests/test_script_facts.py 会对着源码查）
SHOT_NAMES = frozenset("""Closeup Compare Slam Quote Steps Mosaic Timeline Line Balance Dots Bars
People Map Icon Flow Sat Crowd BigWord Chapter Sankey Share Rank Chat Opener""".split())


def warnings_for(script: Script) -> list[str]:
    out = []
    for ln in script.lines:
        if len(ln.text) > _lang.max_chars(WARN_LINE_CHARS, getattr(script, "lang", "")):
            out.append(ui.t(f"{ln.id}: {len(ln.text)} 字，可能超过 5 秒，建议拆句", f"{ln.id}: {len(ln.text)} characters, probably over 5 seconds. Consider splitting it."))
        v = ln.visual if isinstance(ln.visual, dict) else {}
        if not ln.visual_prompt and not v:
            out.append(ui.t(f"{ln.id}: 没写 visual_prompt，画面只能用默认大字", f"{ln.id}: no visual_prompt, so the picture falls back to plain big text."))
        tpl, typ = v.get("tpl"), v.get("type")
        # 镜头名写错不会报错，渲染时悄悄退成纯文字——所以这里提醒出来
        if isinstance(tpl, str) and tpl and tpl not in SHOT_NAMES:
            out.append(ui.t(f"{ln.id}: visual.tpl「{tpl}」不是已有的镜头名，会被画成纯文字（镜头名见 docs/script-schema.md）", f"{ln.id}: visual.tpl \"{tpl}\" is not a known shot name and will render as plain text (shot names are in docs/script-schema.md)."))
        elif isinstance(tpl, str) and tpl and typ and typ != tpl:
            out.append(ui.t(f"{ln.id}: visual.type「{typ}」和 tpl「{tpl}」不一样，画面按 tpl 画", f"{ln.id}: visual.type \"{typ}\" differs from tpl \"{tpl}\"; the picture follows tpl."))
        if typ == "NewsPhoto" and v.get("component") != "newsphoto.NewsPhoto" and tpl != "Opener":
            out.append(ui.t(f"{ln.id}: 新闻照片开场要写 \"component\": \"newsphoto.NewsPhoto\"（不写 tpl），否则照片出不来", f"{ln.id}: a news-photo opener needs \"component\": \"newsphoto.NewsPhoto\" (and no tpl), or the photo will not show."))
    rare = _rare_chars(script) if _lang.pack(script).rare_chars else []     # 英文不用汉字；日文片的字走系统自带的日文字体
    if rare:
        out.append(ui.t(f"这几个字不在随带的宋体里（只带了最常用的 6763 个汉字）：{'、'.join(rare)}。用宋体的底座上它们会换成系统字体，字形会和旁边的不一样；"
                        "能换常用字就换，不能换就照 vidfactory/visual/remotion/public/fonts/README.md 重新裁一份字体",
                        f"These characters are not in the bundled serif font (only the 6763 most common Chinese characters): {', '.join(rare)}. "
                        "On serif bases they fall back to a system font and look different from their neighbours. "
                        "Use a common character instead, or re-subset the font as vidfactory/visual/remotion/public/fonts/README.md explains."))
    return out


def _rare_chars(script) -> list[str]:
    """会上屏的字里，随带的宋体子集（GB2312 的 6763 个汉字）没有的那些。只看汉字；标点和符号子集里另外带了。"""
    seen: set[str] = set(getattr(script, "title", "") or "")

    def walk(x):
        if isinstance(x, str):
            seen.update(x)
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    for ln in script.lines:
        seen.update(getattr(ln, "on_screen", "") or getattr(ln, "text", "") or "")
        walk(getattr(ln, "visual", None))
    out = []
    for c in sorted(seen):
        if "\u4e00" <= c <= "\u9fff":
            try:
                c.encode("gb2312")
            except UnicodeEncodeError:
                out.append(c)
    return out


def skeleton(slug: str, title: str) -> dict:
    return {
        "slug": slug, "title": title, "lang": "zh-CN",
        "base": "B",                         # 画面底座 A–E，排画面时按 .claude/skills/millen-vfreel/3-base.md 重新选
        "description": "", "tags": [],
        "stop_reason": "观众凭什么停下来（一句话，先填这个再写 lines）",
        "structure": "从 docs/structures.md 里选一个结构名",
        "hero": "画面主角：一个具体物件或角色",
        "column": "为什么会这样",
        "mechanisms": ["M001"],
        "main_claim": "一句话主张",
        "takeaway": "观众带走的判断工具",
        # 占位：status 是 unverified、url 是示例网址、素材文件不存在，./vf facts 会一直报错，直到填成真的
        "sources": [{"id": "S1", "url": "https://example.com", "title": "来源标题", "org": "机构"}],
        "claims": [{"id": "C1", "text": "一条可核查主张", "kind": "fact", "sources": ["S1"], "status": "unverified"}],
        "assets": [{"id": "A1", "path": "assets/example.jpg", "license": "CC0", "commercial": True}],
        "format": dict(DEFAULT_FORMAT),      # 不写 voice：配音那步自己找这台机器上能用的声音（见 vidfactory/tts/catalog.py 的 auto_voice），找到后写回来
        "music": {**DEFAULT_MUSIC, "natural": True},
        "lines": [{
            "id": "L01", "text": "第一句旁白，二十字以内。", "tts_text": "", "on_screen": "屏幕大字",
            "visual_prompt": "描述画面：用什么组件、强调什么数字、什么动效",
            "broll_keywords": ["关键词"], "data": {},
            "en": "English subline", "emph": "", "sfx": [{"at": 0.0, "name": "tick"}],
            "claims": ["C1"], "assets": ["A1"],
            "visual": {"type": "BigWord", "tpl": "BigWord", "word": "屏幕大字"},
        }],
    }
