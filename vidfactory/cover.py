"""发布封面：自动定主体、查毛病、单独渲一张。
长什么样在 vidfactory/visual/remotion/src/shots/cover.tsx（统一骨架 + 五种主体）；规矩在 .claude/skills/millen-vfreel/4b-cover.md。
这里做三件事：plan 把剧本写的 cover 补全成能渲的一份（没写就自己凑一张，不再截成片的帧）；check 查字数、夸张词、
封面上的数有没有出处、封面大字和标题是不是在说同一句话；render / thumb 渲封面和主页格子那么大的小图。"""
from __future__ import annotations
import re
from pathlib import Path

from . import picture
from .paths import asset_file

KINDS = ("face", "versus", "number", "post", "word")
LINE_MAX, KICKER_MAX = 8, 8        # 每行最多几个字（英文数字算半个多）；主体名小标最多几个字
HYPE = re.compile(r"震惊|炸了|炸裂|暴跌|暴涨|疯了|惊天|史上最|全网|必看|绝了|吓人|崩了|封神|王炸")


def units(t: str) -> float:
    """和画面里量字宽同一把尺子：汉字 1，英文数字 0.58，% 这类宽的 0.92。"""
    return sum(0.92 if c in "%@WMwm" else 0.64 if c in "+-=<>~" else 0.58 if ord(c) < 128 else 1 for c in t)


def _core(t: str) -> str:
    return "".join(c for c in str(t or "") if "\u4e00" <= c <= "\u9fff" or c.isalnum())


_bigrams = picture._bigrams   # 和挑色带用的是同一把尺子


def _first_headline(script: dict) -> str:
    for ln in script.get("lines") or []:
        v = ln.get("visual") if isinstance(ln.get("visual"), dict) else {}
        if v.get("headline"):
            return str(v["headline"])
        break
    return str(script.get("title") or "")


def plan(script: dict, assets: Path) -> dict:
    """剧本的 cover → 一份能直接渲的封面。主体 kind 不写就按手里有什么定：
    两张人物照 → versus 对峙；一张照片 → face 满屏；一张原帖截图 → post；一个大数 → number；都没有 → word。
    整个 cover 没写：用新闻图（不带大字的才用）+ 开场那句的大字凑一张。"""
    ok = lambda n: asset_file(assets, n) is not None
    c = {k: v for k, v in (script.get("cover") or {}).items() if v not in (None, "", [])}
    for k in ("img", "img2", "shot"):
        if k in c and not ok(c[k]):
            c.pop(k)                                   # 写了不存在的图：去掉，免得渲染失败
    lines = [str(t).strip() for t in (c.get("lines") or []) if str(t).strip()]
    if not lines:
        lines = [t for t in re.split(r"[，,。？?！!\s]+", _first_headline(script)) if t]
    c["lines"] = lines[:2]
    if not any(c.get(k) for k in ("img", "shot", "big")) and ok("news.jpg") and not picture.texty(assets / "news.jpg"):
        c["img"] = "news.jpg"
    want = c.get("kind")
    need = {"face": c.get("img"), "versus": c.get("img") and c.get("img2"), "number": c.get("big"), "post": c.get("shot"), "word": True}
    if want not in KINDS or not need[want]:
        want = "versus" if need["versus"] else "face" if need["face"] else "post" if need["post"] else "number" if need["number"] else "word"
    c["kind"] = want
    if want in ("number", "word") and c.get("bed") not in ("bars", "people", "grid"):
        text = " ".join([str(c.get("big") or ""), *c["lines"], str(script.get("title") or "")])
        money = picture.MONEY.search(text) or re.search(r"\d\s*(?:万亿|亿|万元|美元|元)", str(c.get("big") or ""))
        c["bed"] = "people" if picture.HEADCOUNT.search(text) else "bars" if money else "grid"
    if script.get("base"):
        c["base"] = script["base"]
    from . import lang as _lang
    if _lang.of(script) != "zh":
        c["lang"] = _lang.of(script)                   # 封面单独渲，语言要跟着传：日文片的封面字才会用日文字体
    return c


def check(script: dict, assets: Path) -> list[str]:
    """封面和标题的毛病（给自审看；每条都是一句能照着改的话）。"""
    out: list[str] = []
    raw = script.get("cover") or {}
    c = plan(script, assets)
    title = str(script.get("title") or "")
    if not raw:
        out.append("剧本没写 cover，程序按开场那句凑了一张：照 4b-cover.md 写一份")
    for k in ("img", "img2", "shot"):
        if raw.get(k) and k not in c:
            out.append(f"cover.{k} 写的图 {raw[k]} 不在 assets/ 里")
    if len([t for t in (raw.get("lines") or []) if str(t).strip()]) > 2:
        out.append("封面大字超过两行：只留两行，其余的话交给标题")
    for i, t in enumerate(c["lines"], 1):
        if units(t) > LINE_MAX:
            out.append(f"封面第 {i} 行「{t}」有 {units(t):.0f} 个字宽，超过 {LINE_MAX}：压短，不要缩字号硬塞")
    if not c["lines"]:
        out.append("封面没有大字")
    if c.get("kicker") and units(str(c["kicker"])) > KICKER_MAX:
        out.append(f"主体名小标「{c['kicker']}」太长（最多 {KICKER_MAX} 个字宽）")
    words = "".join(c["lines"]) + str(c.get("kicker") or "")
    m = HYPE.search(words) or HYPE.search(title)
    if m:
        out.append(f"「{m.group(0)}」是夸张词：平台按标题党限流，评论区也会拆穿；换成有出处的数或事实")
    body = re.sub(r"[,，\s]", "", " ".join(str(ln.get("text") or "") + str(ln.get("tts_text") or "") for ln in script.get("lines") or [])
                  + " ".join(str(x.get("text") or x.get("claim") or "") for x in script.get("claims") or [] if isinstance(x, dict)))
    for where, text in (("封面", " ".join([str(c.get("big") or ""), *c["lines"]])), ("标题", title)):
        for num in dict.fromkeys(re.findall(r"\d[\d.,]*\d|\d", text.replace(",", ""))):
            if len(num.replace(".", "")) >= 2 and num not in body:
                out.append(f"{where}上的数「{num}」在剧本的句子和 claims 里找不到：{where}的数必须是片里有出处的那个数")
    if c.get("img") and picture.texty(assets / str(c["img"]).removeprefix("assets/")):
        out.append(f"封面图 {c['img']} 自己带大字，会和封面大字打架：换一张干净的人物或现场照，或者改成 number / post")
    cov = _core("".join(c["lines"]))
    if cov and title:
        bi = _bigrams("".join(c["lines"]))
        same = len(bi & _bigrams(title)) / len(bi) if bi else 0.0
        if cov in _core(title) or same >= 0.6:
            out.append(f"封面大字和标题在说同一句话（重了 {round(same * 100)}%）：封面只给结果、数字或判断，标题说清是谁、什么事、留一个问题")
    if title:
        if units(title) > 30:
            out.append(f"标题 {units(title):.0f} 个字宽，太长：30 以内，主体名放前面")
        parts = [p for p in re.split(r"[\s·・/|、]+|vs|VS", re.sub(r"[\d.·:：月日-]+", " ", str(c.get("kicker") or ""))) if len(_core(p)) >= 2]
        if parts and not any(_core(p) in _core(title) for p in parts):
            out.append(f"标题里没有主体名「{'、'.join(parts)}」：标题是给搜索和不认识这件事的人看的，要写出是谁")
    return out


def render(assets: Path, cover: dict, dst: Path) -> None:
    """单独渲一张封面。图读成 data URL 传进去，不依赖 public/episode 现在放的是哪一集。"""
    import base64, json, mimetypes, tempfile
    from .paths import REMOTION_DIR
    from .util import run
    props = dict(cover)
    for k in ("img", "img2", "shot"):
        if props.get(k):
            f = asset_file(assets, str(props[k]))
            if f is None:                                   # 不在本集素材目录里的文件不读（剧本可能是别人给的）
                props.pop(k); continue
            mime = mimetypes.guess_type(f.name)[0] or "image/jpeg"
            props[k] = f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(props, tf, ensure_ascii=False)
    try:
        run(["npx", "remotion", "still", "src/index.ts", "Cover", str(dst), f"--props={tf.name}", "--log=error", "--jpeg-quality=92"], cwd=REMOTION_DIR, capture=True)
    finally:
        Path(tf.name).unlink(missing_ok=True)


def thumb(cover_jpg: Path, dst: Path) -> None:
    """主页格子里的样子：居中裁成 3:4，缩到 270×360。自审就看这张小图上字和主体还认不认得出。"""
    from .util import run
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(cover_jpg), "-vf", "crop=iw:iw*4/3:0:(ih-iw*4/3)/2,scale=270:360", "-q:v", "3", str(dst)], capture=True)


if __name__ == "__main__":   # python3 -m vidfactory.cover <slug>：单看封面
    import json, sys
    from .paths import DIST, Episode
    ep = Episode(sys.argv[1])
    script = json.loads(ep.script.read_text("utf-8"))
    out = DIST / ep.slug
    out.mkdir(parents=True, exist_ok=True)
    p = plan(script, ep.dir / "assets")
    render(ep.dir / "assets", p, out / "cover.jpg")
    thumb(out / "cover.jpg", out / "cover_主页小图.jpg")
    print(f"封面：{out / 'cover.jpg'}（主体 {p['kind']}，大字 {p['lines']}）\n标题：{script.get('title')}")
    for line in check(script, ep.dir / "assets"):
        print("·", line)
