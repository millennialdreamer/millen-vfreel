"""画面的自动分配：剧本没写 bed（铺底）、band（色带）的句子，按这句讲的是什么来定，不按序号轮。
画面（timeline.py 写进 props）和声音（hot/produce.py 的砸字音效）都从这里取，两边永远一致。
剧本写了的一律听剧本的；这里只补没写的。"""
from __future__ import annotations
import json
import re

from .paths import asset_file
from . import ui
from pathlib import Path

BED_KINDS = ("people", "grid", "bars", "none")
OPENERS = ("Opener", "Chapter")
# 图表、链条、榜：底下铺网格（像坐标纸），不让照片和数字抢。时间线、聊天讲的是人和事，照样铺照片
GRID_SHOTS = {"Line", "Bars", "Dots", "Rank", "Share", "Sankey", "Flow"}
# 自己已经铺满的镜头（拼贴墙、地图、卫星、人群），不再铺底
FULL_SHOTS = {"Mosaic", "Map", "Sat", "Crowd"}
# 有「主大字」的镜头（parts.tsx 的 Head main）：只有这些句子压色带才看得见
MAIN_SHOTS = {"Closeup", "Slam", "Quote", "Balance", "People", "Map", "Icon", "Flow", "Sat", "Crowd", "Sankey", "Share", "Rank", "Chat"}
# 「多少多少人」：一个够大的数后面跟着人（「一个人」「每个人」不算）
_WHO = r"(?:多|余)?\s*(?:个|名|位)?\s*(?:人|员工|用户|网友|粉丝|学生|工人|居民|观众|乘客|玩家|开发者)"
HEADCOUNT = re.compile(r"(?:\d{3,}[\d,.]*|\d[\d,.]*\s*(?:多|余)?\s*[万亿千百]|[一二三四五六七八九十两几]+(?:多|余|来)?[万亿千百]+)" + _WHO)
# 讲钱：数后面跟着钱的单位，或者直接说市值、股价这些
MONEY = re.compile(r"[\d一二三四五六七八九十百千万亿两几.]+\s*(?:多|余)?\s*(?:万亿|亿|万)?\s*(?:美元|美金|元|块钱|日元|欧元|港元|人民币)|市值|股价|营收|利润|估值|融资|身价|成交额")
# 下判断、反转的说法
VERDICT = re.compile(r"所以|其实|真正|说到底|原来|关键|才是|就等于|等于|就是|而是|意味着|换句话说|本质|根本|管不住|靠的是|押的是|不是.{1,12}是")


def _v(line: dict) -> dict:
    v = line.get("visual")
    return v if isinstance(v, dict) else {}


def _is_opener(v: dict) -> bool:
    return v.get("component") == "newsphoto.NewsPhoto" or v.get("tpl") in OPENERS


def _own_pics(v: dict) -> list[str]:
    return [x for x in [v.get("img"), v.get("context"), *(v.get("imgs") or [])] if isinstance(x, str) and x]


def texty(path: Path) -> bool:
    """这张图是不是带大字的图（海报、信息图、标题卡、界面截图）：铺成底以后字会透出来抢画面，所以不拿来自动铺底。
    量法：缩到 320 宽的灰度图里，一行有 12% 以上的像素是硬边（和隔一个像素的邻居差 90 以上）算「密行」；
    密行占 5% 以上就算带大字。手头 12 张图上试过：4 张照片都在 1% 以下，海报、信息图、标题卡在 6%–45%；
    字很小的深色界面截图（3%）会漏，不过那种字虚化后本来就看不出来。读不了图就当不是。"""
    try:
        import numpy as np
        from PIL import Image
        im = Image.open(path).convert("L")
        im.thumbnail((320, 320))
        a = np.asarray(im, np.float32)
        hard = (np.abs(a[1:-1, 2:] - a[1:-1, :-2]) > 90) | (np.abs(a[2:, 1:-1] - a[:-2, 1:-1]) > 90)
        return float((hard.mean(axis=1) > 0.12).mean()) >= 0.05
    except Exception:
        return False


def plan_beds(lines: list[dict], assets: Path) -> dict[int, str]:
    """每句铺什么底。返回 {第几句: bed}，只含要补的句子（剧本写对了的不动；写了不存在的图会被换掉，免得渲染找不到图）。
    1. 图表、链条、榜 → 网格；自己带一张大原件的（Closeup）→ 网格，让原件自己亮。
       截图和带大字的图（texty）不拿来铺底。
    2. 讲「多少多少人」的大数字 → 一片小人；讲钱（多少亿美元、市值、股价）又没带图的大数字 → 一排走高的柱子。
    3. 其余以字为主的句子 → 照片：铺离这句最近出现过的那张（接着上文的画面），不和这句自己摆出来的图重复，
       也不和上一句的铺底重复；只有一张照片可用又刚铺过，就铺同一张的另一种裁法（文件名后加 #2：镜像、推近）。
    4. 没有任何照片 → 网格。"""
    ok = lambda name: asset_file(assets, name) is not None
    memo: dict[str, bool] = {}
    def photo(name) -> bool:                                         # 截图、带大字的图：字会透出来，不适合铺底
        if not ok(name) or "shots/" in name:
            return False
        if name not in memo:
            memo[name] = not texty(assets / name.removeprefix("assets/"))
        return memo[name]
    seen: list[str] = ["news.jpg"] if photo("news.jpg") else []     # 到这句为止出现过的照片，越靠后越近（带大字的新闻图不算）
    every = list(seen)
    for ln in lines:
        every += [p for p in _own_pics(_v(ln)) if photo(p) and p not in every]
    out: dict[int, str] = {}
    prev = None
    for i, ln in enumerate(lines):
        v = _v(ln)
        if not v and not isinstance(ln.get("visual"), dict):
            continue
        mine = [p for p in _own_pics(v) if photo(p)]
        if _is_opener(v):
            for p in [v.get("src") or "news.jpg", *mine]:
                if photo(p) and p in seen:
                    seen.remove(p)
                if photo(p):
                    seen.append(p)
            prev = None
            continue
        bed = v.get("bed")
        if not (bed in BED_KINDS or ok(bed)):
            tpl = v.get("tpl")
            text = " ".join(str(x) for x in (ln.get("text"), v.get("unit"), v.get("sub"), v.get("label")) if x)
            if tpl in FULL_SHOTS:
                bed = "none"
            elif tpl in GRID_SHOTS or tpl == "Closeup":
                bed = "grid"
            elif tpl in ("Slam", None) and HEADCOUNT.search(text) and prev != "people":
                bed = "people"
            elif tpl in ("Slam", None) and not mine and MONEY.search(text) and prev != "bars":
                bed = "bars"
            else:
                near = [p for p in reversed(seen) if p not in mine] or [p for p in reversed(every) if p not in mine]
                last = (prev or "").split("#")[0]
                pick = next((p for p in near if p != last), None)
                if pick is None and near:          # 只有这一张可用、上一句刚铺过：同一张换个裁法（镜像、推近），不退成网格
                    pick = near[0] + ("" if (prev or "").endswith("#2") else "#2")
                bed = pick or "grid"
            out[i] = bed
        for p in mine:
            if p in seen:
                seen.remove(p)
            seen.append(p)
        prev = bed
    return out


def _bigrams(t: str) -> set[str]:
    cs = [c for c in t if "一" <= c <= "鿿" or c.isalnum()]
    return {cs[k] + cs[k + 1] for k in range(len(cs) - 1)}


def plan_bands(lines: list[dict], claim: str = "") -> dict[int, bool]:
    """哪几句的结论压色带。返回 {第几句: True/False}，只含剧本没写 band 的句子。
    全片 2–4 句（约每五句一句，算上剧本已经写了 true 的），不相邻，只挑有主大字、不在新闻段（heat 不是 cold）的句子。
    挑分数高的：这句在下判断或反转（「所以、其实、才是、就等于、不是…是」）；和全片主张（main_claim / takeaway）说的是一回事；
    是一段的最后一句（下一句回到新闻或换段）；是从新闻转进分析的那一句。"""
    n = len(lines)
    claim_bi = _bigrams(claim or "")
    fixed = {i for i, ln in enumerate(lines) if _v(ln).get("band") is True}
    cand: dict[int, float] = {}
    for i, ln in enumerate(lines):
        v = _v(ln)
        if not isinstance(ln.get("visual"), dict) or _is_opener(v) or isinstance(v.get("band"), bool) or i == 0:
            continue
        tpl = v.get("tpl")
        has_main = (tpl is None) or (tpl in MAIN_SHOTS and bool(v.get("say") or (tpl == "Slam" and v.get("sub"))))
        if v.get("heat") == "cold" or not has_main:
            cand[i] = -1.0
            continue
        text = str(ln.get("text") or "")
        s = 0.0
        if VERDICT.search(text):
            s += 3
        bi = _bigrams(text)
        if bi and claim_bi:
            s += 4 * len(bi & claim_bi) / len(bi)
        nxt = _v(lines[i + 1]) if i + 1 < n else {}
        if i + 1 >= n or nxt.get("heat") == "cold" or nxt.get("tpl") == "Chapter":
            s += 2
        if _v(lines[i - 1]).get("heat") == "cold":
            s += 1.5
        if v.get("sayHl"):
            s += 0.5
        cand[i] = s
    want = max(0, min(4, max(2, round(n / 5))) - len(fixed))
    chosen: set[int] = set()
    for i in sorted((k for k, s in cand.items() if s >= 0), key=lambda k: (-cand[k], k)):
        if len(chosen) >= want:
            break
        if any(abs(i - j) < 2 for j in chosen | fixed):
            continue
        chosen.add(i)
    return {i: i in chosen for i in cand}


def beats(length: float) -> tuple[float, float]:
    """一句的第二拍、第三拍在第几秒。必须和 src/shots/parts.tsx 的 beatsOf 一模一样。"""
    return min(1.6, max(0.6, length * 0.3)), min(3.2, max(1.3, length * 0.58))


def lead_in(v: dict, length: float | None) -> float:
    """第一句的画面从第几秒的样子开演（12-04）：成片第 0 帧就是第一句，要一眼看得出是哪件事（6-review.md 第 6 条）。
    镜头的东西是一拍拍进场的，从第 0 秒演的话第 0 帧只有第一样（闰秒例片：只有一个「2027」，说明和日期都还没来）。
    所以第一句跳过进场：从第二拍的东西已经站稳的那一刻开演，第三拍的东西照样后进来。满屏新闻原图本来第 0 帧就完整，不用。
    collage.tsx 读 visual.pre 把这句的钟往前拨；hits 按它往前挪。"""
    if not length or _is_opener(v):
        return 0.0
    return round(min(1.8, length * 0.5), 2)


LONG = 3.3   # 只有两样东西的镜头（对比、拼图）：句子不短于它，第二样留到第三拍。必须和 parts.tsx 的 LONG 一样


def spread(length: float, n: int, first: float, lo: float = 0.4, hi: float = 1.6) -> float:
    """一串东西一个个出时的间隔：最后一个摊到这句的四分之三处。必须和 parts.tsx 的 spread 一模一样。"""
    return min(hi, max(lo, (length * 0.75 - first) / (n - 1))) if n > 1 else 0.0


def hits(v: dict, length: float | None) -> list[float]:
    """这一句里有东西砸下来的时刻（秒，句内）：第一个是主大字，后面是章或后续的条目。
    镜头在这些时刻顶一下（timeline 写进 visual.hits），声音在这些时刻响（produce.beat_sfx）。
    每一行都对着镜头源码里那样东西真正出场的时刻写——没有东西砸的镜头返回空，不为了热闹硬响一声。"""
    if not length or _is_opener(v):
        return []
    num = lambda x: float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None
    first = lambda *xs: next(x for x in xs if x is not None)
    t2, t3 = beats(length)
    tpl = v.get("tpl")
    sweep = lambda at: [t3] if v.get("sayHl") and at < t3 - 0.6 else []   # 主大字砸得早：荧光笔留到第三拍再扫（parts.tsx 的 Head）
    if tpl is None:                                   # 只有一条大字的句子：开头就在
        out = [0.12] + sweep(0.12 + 0.42 * max(0, len([t for t in re.split(r"，|,(?!\d{3})", str(v.get("say") or "")) if t.strip()]) - 1))
    elif tpl == "Line":                               # 线画到头大数才砸，章再晚一点
        out = []
        if v.get("big"):
            big = first(num(v.get("bigAt")), first(num(v.get("at")), 0.1) + first(num(v.get("dur")), min(2.2, max(1.2, t3 - 0.3))) + 0.1)
            out = [big] + ([first(num(v.get("stampAt")), big + 0.6)] if v.get("stamp") else [])
    elif tpl == "Steps":                              # 第二、三步各砸一下
        n = min(3, len(v.get("steps") or []))
        gap = first(num(v.get("gap")), spread(length, n, 0.2, lo=0.5))
        out = [0.2 + k * gap for k in range(1, n)]
    elif tpl == "Timeline":
        n, at = min(5, len(v.get("events") or [])), first(num(v.get("at")), 0.1)
        gap = first(num(v.get("gap")), spread(length, n, at))
        out = [at + k * gap for k in range(1, n)][-2:]
    elif tpl == "Chat":                               # 消息一条条冒完，结论最后砸
        n, at = min(5, len(v.get("msgs") or [])), first(num(v.get("at")), 0.1)
        gap = first(num(v.get("gap")), spread(length, n + (1 if v.get("say") else 0), at))
        out = [n * gap + at] if v.get("say") else []
    elif tpl == "Slam":                               # 数先跳上来；说明在第二拍，章在第三拍
        ts = max(first(num(v.get("at")), 0.15) + 1.1, t2)
        out = ([ts] if v.get("sub") else []) + ([max(ts + 0.7, t3)] if v.get("stamp") else [])
    elif tpl == "Quote":                              # 原话打完扫荧光笔，结论在第三拍
        out = ([first(num(v.get("hlAt")), t2)] if v.get("hl") else []) + ([first(num(v.get("sayAt")), t3)] if v.get("say") else [])
    elif tpl == "Compare":                            # 下面那行砸；长句子留到第三拍（中间第二拍先出符号）
        out = [first(num(v.get("at")), (t3 if length >= LONG else t2) - 0.2) + 0.2]
    elif tpl == "Mosaic":                             # 结论色带砸；长句子图先一张张贴，结论留到第三拍
        out = [first(num(v.get("at")), t3 - 0.15 if length >= LONG else max(0.6, t2 - 0.15))]
    elif tpl in ("Bars", "Dots", "BigWord", "Chapter"):
        out = []
    else:                                             # 其余镜头：结论大字在第二拍，章在第三拍（parts.tsx 的 useBeat）
        say_at = first(num(v.get("sayAt")), t2)
        rows = max(0, len([t for t in re.split(r"，|,(?!\d{3})", str(v.get("say") or "")) if t.strip()]) - 1)   # 大字逗号断行，一行一行砸，间隔 0.3
        out = ([say_at] + sweep(say_at + 0.3 * rows) if v.get("say") else []) + \
              ([first(num(v.get("noteAt")), num(v.get("stampAt")), t3)] if (v.get("note") or v.get("stamp")) and tpl in ("Closeup", "People") else [])
    pre = num(v.get("pre")) or 0.0                    # 第一句跳过进场（lead_in）：东西出场的时刻都往前挪，已经在场的不再顶
    out = [t - pre for t in out]
    kept: list[float] = []
    for t in sorted(out):
        if 0 <= t < length - 0.15 and all(abs(t - k) > 0.3 for k in kept):
            kept.append(round(t, 2))
    return kept[:3]


def freeze(script_path: Path) -> int:
    """把程序配的铺底、色带写回剧本（只补没写的，写了的不动）。排画面一结束就做。
    为什么：分配是看上下文的（最近出现的照片、全片挑 2–4 句压色带），不写回去的话，返工改一句，别的句子的铺底和色带会跟着变——
    没点名的镜头变了样，还要多重渲几段。写回去以后它们就是剧本里写明的，只有被改的那句会重新配。返回补了几处。"""
    try:
        data = json.loads(script_path.read_text("utf-8"))
    except (OSError, ValueError):
        return 0
    lines = data.get("lines") or []
    if not data.get("base"):
        return 0
    n = 0
    for i, bed in plan_beds(lines, script_path.parent / "assets").items():
        lines[i]["visual"]["bed"] = bed
        n += 1
    for i, band in plan_bands(lines, f"{data.get('main_claim') or ''} {data.get('takeaway') or ''}").items():
        lines[i]["visual"]["band"] = band
        n += 1
    if n:
        script_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return n


def photo_notes(lines: list[dict], assets: Path) -> list[str]:
    """给看片的人的提醒：哪些图被程序量成「带大字」。这把尺子只在十几张图上试过，可能把纹理重的照片也算进去——
    被算进去的图不会自动铺底、不会自动当封面；判错了就在那句写明 bed，或换一张。首帧新闻图带大字要另换。"""
    out, seen = [], set()
    first = _v(lines[0]) if lines else {}
    names = [str(first.get("src") or "news.jpg")] if _is_opener(first) else []
    for ln in lines:
        names += _own_pics(_v(ln))
    for name in names:
        f = assets / name.removeprefix("assets/")
        if name in seen or "shots/" in name or not f.is_file():
            continue
        seen.add(name)
        if texty(f):
            out.append(ui.t(f"{name}：程序量出来带大字，没拿去铺底", f"{name}: the program found big text in it, so it was not used as a background")
                       + (ui.t("；它是首帧新闻图，会和首帧大字打架，换一张干净的", ". It is the first-frame news image and will clash with the first-frame text; use a clean one")
                          if names and name == names[0] and _is_opener(first) else ""))
    return out
