"""剧本层 lint：只读 script.json，不碰音频和画面。

lint_script(ep_dir) -> {"errs": [...], "warns": [...]}，每条按界面语言（vidfactory/ui.py）写、带句子 id。
规则：
  钩子：第一句旁白不是问题 / 反常识 / 悬念 → 警告
  结尾：最后一句旁白是说教句式 → 错误；没回扣钩子/片名/主角 → 警告
  选题：stop_reason 缺失或还是骨架占位 → 警告；structure 不在 docs/structures.md 结构库 → 警告；hero 缺失 → 警告
  三重重复：顶部大字（emph / on_screen / data 里的大字字段）是字幕原句的一部分、且 cap 不是 quiet/hidden → 警告
  跨集：structure / hero / base 与最近 2 集（按目录修改时间，不算仓库自带的示例 demo-*）相同 → 警告
  同模板：整集句长全部 ≤18 字且句数 12–14 → 警告
  时长：按语言包的念速（est_cps）估全片多长，和选题.json 的深度档（快讯 30–45 / 分析 45–75 / 深挖 60–90 秒）差一成以上 → 警告
钩子、说教、回扣、同模板的长度都按这条片的语言查，词表在语言包 vidfactory/lang.py（觉得漏了往那里加）；
某种语言没有词表的那项会明说「没查」，不悄悄放过。
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STRUCTURES_MD = ROOT / "docs" / "structures.md"

from . import lang as _lang
from . import ui

# 中文词表的旧名字（都在语言包里，这里只是指过去）
_ZH = _lang.PACKS["zh"]
HOOK_QUESTION, HOOK_COUNTER, HOOK_SUSPENSE = list(_ZH.hook_question), list(_ZH.hook_counter), list(_ZH.hook_suspense)
PREACHY = list(_ZH.preachy)

# data 里会被当成"顶部大字"的字段名
BIG_KEYS = ("big", "stamp", "headline", "word", "punch", "on_screen", "onScreen", "title_word")

# 深度档的时长（秒），和 1-script.md「口吻和长度」、6-review.md 第 8 条同一组数（tests/test_lang.py 核对）
DEPTH_SECS = {"快讯": (30, 45), "分析": (45, 75), "深挖": (60, 90)}
DEPTH_EN = {"快讯": " (brief)", "分析": " (analysis)", "深挖": " (deep dive)"}   # 选题.json 的「深度」值照旧是中文，英文界面提示里带上意思

PLACEHOLDERS = ("观众凭什么停下来（", "从 docs/structures.md", "画面主角：一个具体物件",
                # 英文界面 ./vf new 写的占位（vidfactory/cli.py 的 SKELETON_EN）
                "Why would a viewer stop scrolling?", "Pick a structure name from docs/structures.md", "Hero of the picture: one concrete object")

TEMPLATE_MAX_CHARS = 18
TEMPLATE_LINES = (12, 14)

_PUNCT = re.compile(r"[\s，,。．.！!？?、；;：:“”\"'‘’（）()《》…—\-]")


def _norm(s: str) -> str:
    return _PUNCT.sub("", s or "")


def _hit(pats, text: str) -> str:
    for p in pats:
        m = re.search(p, text, re.I)
        if m:
            return m.group(0)
    return ""


def structure_names(md: Path = STRUCTURES_MD) -> list[str]:
    if not md.exists():
        return []
    names = []
    for ln in md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", ln)
        if m and "正反例" not in m.group(1):
            names.append(m.group(1))
    return names


def _bigrams(s: str) -> set[str]:
    s = _norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


_EN_STOP = {"this", "that", "with", "from", "they", "them", "their", "there", "what", "when", "which", "have", "been", "were",
            "will", "would", "could", "should", "into", "than", "then", "your", "about", "just", "only", "more", "most", "some"}


def _echo_keys(s: str, how: str) -> set[str]:
    """结尾回扣用的「词」：bigram 两字一组（中文）；word 四个字母以上的单词（英文）；kanji 只取汉字、片假名、字母数字的两字组（日文，免得「ている」这种词尾也算回扣）。"""
    if how == "word":
        return {w for w in re.findall(r"[a-z0-9']{4,}", (s or "").lower()) if w not in _EN_STOP}
    if how == "kanji":
        out = set()
        for run in re.findall(r"[\u4e00-\u9fff\u30a0-\u30ffA-Za-z0-9０-９]+", s or ""):
            out |= {run[i:i + 2] for i in range(len(run) - 1)} or {run}
        return out
    return _bigrams(s)


def _load(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _recent_others(ep_dir: Path, n: int = 2) -> list[tuple[str, dict]]:
    others = []
    for d in ep_dir.parent.iterdir():
        # 仓库自带的示例（demo-*，连同它们的 -run 拷贝）不是这个人做过的片，不拿来比
        if not d.is_dir() or d.resolve() == ep_dir.resolve() or d.name.startswith((".", "demo-")):
            continue
        sj = d / "script.json"
        if sj.exists():
            raw = _load(sj)
            if raw is not None:
                others.append((d.stat().st_mtime, d.name, raw))
    others.sort(key=lambda x: x[0], reverse=True)
    return [(name, raw) for _, name, raw in others[:n]]


def lint_script(ep_dir: Path) -> dict:
    ep_dir = Path(ep_dir)
    errs: list[str] = []
    warns: list[str] = []
    raw = _load(ep_dir / "script.json")
    if raw is None:
        return {"errs": [ui.t(f"{ep_dir.name}: 读不到 script.json 或不是合法 JSON",
                              f"{ep_dir.name}: cannot read script.json, or it is not valid JSON. Create it with ./vf new {ep_dir.name}, or fix the JSON.")], "warns": []}
    lines = [l for l in raw.get("lines") or [] if isinstance(l, dict)]
    spoken = [l for l in lines if not l.get("silent") and str(l.get("text", "")).strip()]
    if not spoken:
        return {"errs": [ui.t(f"{ep_dir.name}: 没有旁白句", f"{ep_dir.name}: no narration lines. Add lines with text to script.json.")], "warns": []}

    # ---- 选题三件套 ----
    sr = str(raw.get("stop_reason") or "").strip()
    st = str(raw.get("structure") or "").strip()
    hero = str(raw.get("hero") or "").strip()
    if not sr or any(sr.startswith(p) for p in PLACEHOLDERS):
        warns.append(ui.t("stop_reason 缺失：先写一句「观众凭什么停下来」（反常识结论 / 与观众有关的情绪 / 一个想知道答案的问题）",
                          "stop_reason is missing: write one sentence on why a viewer would stop (a surprising conclusion, a feeling that concerns them, or a question they want answered)."))
    names = structure_names()
    if not st or any(p in st for p in PLACEHOLDERS):
        warns.append(ui.t(f"structure 缺失：从 docs/structures.md 选一个（{' / '.join(names)}）",
                          f"structure is missing: pick one from docs/structures.md ({' / '.join(names)})."))
    elif names and st not in names and not st.startswith("plotreel:"):   # 用 millen-plotreel 挑的骨架写成 plotreel:<编号> <名字>
        warns.append(ui.t(f"structure「{st}」不在结构库里：用 docs/structures.md 的原名，或先在那页加一节",
                          f"structure \"{st}\" is not in the structure library. Use a name exactly as written in docs/structures.md, or add a section there first."))
    if not hero or any(hero.startswith(p) for p in PLACEHOLDERS):
        warns.append(ui.t("hero 缺失：写一个画面主角（具体物件或角色，开头出现、中途变形、结尾回来）",
                          "hero is missing: name one hero for the picture (a concrete object or character that appears at the start, changes midway and returns at the end)."))

    # ---- 钩子 ----
    pack = _lang.pack(raw)
    h = spoken[0]
    htxt = str(h["text"])
    hooks = pack.hook_question + pack.hook_counter + pack.hook_suspense
    if not hooks:
        warns.append(ui.t(f"钩子这项没查（没有{pack.name}词表，见 vidfactory/lang.py）：第一句是不是问题/反常识/悬念，自己对着 1-script.md 看",
                          f"Hook not checked (no {pack.name_en} word list, see vidfactory/lang.py). Check yourself against 1-script.md that the first line is a question, a surprise or suspense."))
    elif not _hit(hooks, htxt):
        warns.append(ui.t(f"{h.get('id', '?')}: 钩子「{htxt}」是平铺陈述，不是问题/反常识/悬念；"
                          f"把后面的反转或问题提到第一句（见 docs/structures.md 钩子正反例）",
                          f"{h.get('id', '?')}: the hook \"{htxt}\" is a flat statement, not a question, surprise or suspense. "
                          f"Move a later twist or question into the first line (see the hook examples in docs/structures.md)."))

    # ---- 结尾 ----
    e = spoken[-1]
    etxt = str(e["text"])
    if not pack.preachy:
        warns.append(ui.t(f"结尾说教这项没查（没有{pack.name}词表，见 vidfactory/lang.py）：最后一句有没有替观众下结论，自己看",
                          f"Preachy ending not checked (no {pack.name_en} word list, see vidfactory/lang.py). Check yourself that the last line does not draw the conclusion for the viewer."))
    for pat, label in pack.preachy:
        if re.search(pat, etxt, re.I):
            errs.append(ui.t(f"{e.get('id', '?')}: 结尾「{etxt}」是说教句式（{label}）；改成翻转/回扣/留问，不替观众下结论",
                             f"{e.get('id', '?')}: the ending \"{etxt}\" preaches ({label}). End on a twist, a callback or an open question; let the viewer conclude."))
            break
    keys = lambda t: _echo_keys(t, pack.echo)      # noqa: E731
    echo = keys(etxt) & (keys(htxt) | keys(str(raw.get("title", ""))) | keys(hero))
    if not echo:
        warns.append(ui.t(f"{e.get('id', '?')}: 结尾没回扣钩子、片名或主角（没有共同的词）；结尾回到开头的物件/句式，只改一处",
                          f"{e.get('id', '?')}: the ending does not call back to the hook, title or hero (no shared words). Bring back the opening object or phrase, changing one thing."))

    # ---- 顶部大字与字幕重复 ----
    dup = []
    # 染金词只有被组件盖成顶部大字时才算"大字"：本集组件没用 Punch（worldkit 的关键词盖章）就不把 emph 当大字（2026-11-19 生日悖论样片的误报）
    comp = Path(__file__).resolve().parent / "visual" / "remotion" / "src" / "episodes" / Path(ep_dir).name / "index.tsx"
    emph_is_big = (not comp.exists()) or ("Punch" in comp.read_text(encoding="utf-8"))
    for l in spoken:
        cap = str(l.get("cap") or "full")
        if cap in ("quiet", "hidden"):
            continue
        cap_txt = _norm(str(l.get("text", "")))
        bigs = [str(l.get("emph") or "") if emph_is_big else "", str(l.get("on_screen") or "")]
        data = l.get("data") or {}
        if isinstance(data, dict):
            bigs += [str(data[k]) for k in BIG_KEYS if isinstance(data.get(k), (str, int, float))]
        for b in bigs:
            nb = _norm(b)
            if nb and nb in cap_txt:
                dup.append(f"{l.get('id', '?')}「{b}」")
                break
    if dup:
        warns.append(ui.t(f"顶部大字=字幕=配音三重重复 {len(dup)}/{len(spoken)} 句：{'、'.join(dup)}；"
                          f"大字只放字幕里没有的那层意思（换算/后果/对比），或给这句设 cap: \"quiet\"",
                          f"Big text = caption = voice, said three times in {len(dup)}/{len(spoken)} lines: {', '.join(dup)}. "
                          f"Put only what the caption does not say in the big text (a conversion, consequence or contrast), or set cap: \"quiet\" on the line."))

    # ---- 跨集重复 ----
    recent = _recent_others(ep_dir, 2)
    for key, label in (("structure", ui.t("结构", "structure")), ("hero", ui.t("画面主角", "hero")), ("base", ui.t("底座 base", "base"))):   # theme 是旧字段，现在长相由 base 定
        mine = str(raw.get(key) or "").strip()
        if not mine:
            continue
        same = [name for name, o in recent if str(o.get(key) or "").strip() == mine]
        if same:
            warns.append(ui.t(f"{label}「{mine}」和最近的 {'、'.join(same)} 相同：每集换{label}，连用写明理由",
                              f"{label} \"{mine}\" is the same as in recent {', '.join(same)}. Change the {label} each episode, or write down why you reuse it."))

    # ---- 同模板 ----
    lens = [len(_norm(str(l["text"]))) for l in spoken]
    cap = _lang.max_chars(TEMPLATE_MAX_CHARS, pack.code)
    if max(lens) <= cap and TEMPLATE_LINES[0] <= len(lines) <= TEMPLATE_LINES[1]:
        warns.append(ui.t(f"同模板：{len(lines)} 句、每句都 ≤{cap} {pack.unit}（最长 {max(lens)}），和前几集一个形状；"
                          f"按所选结构安排长短句和真静默，别每句一样长",
                          f"Same template: {len(lines)} lines, each ≤{cap} {pack.unit_en} (longest {max(lens)}), the same shape as earlier episodes. "
                          f"Mix long and short lines and real silences as the structure asks; do not make every line the same length."))

    # ---- 配音会读错的字（语言包定；屏幕上照旧，tts_text 里改写） ----
    if pack.spell_out:
        bad = []
        for l in spoken:
            said = str(l.get("tts_text") or l["text"])
            m = re.search(pack.spell_out, said)
            if m:
                bad.append(f"{l.get('id', '?')}「{m.group(0)}」")
        if bad:
            warns.append(ui.t(f"{pack.name}配音会读错这些字：{'、'.join(bad)}；在这句的 tts_text 里写成{pack.spell_how}，屏幕上照旧",
                              f"{pack.name_en} voiceover will misread: {', '.join(bad)}. Write them as {pack.spell_how_en or pack.spell_how} in that line's tts_text; the screen stays as is."))

    # ---- 时长（写稿时就估，别等配完音才发现超了） ----
    topic = _load(ep_dir / "选题.json") or {}
    depth = str(topic.get("深度") or "分析")
    lo, hi = DEPTH_SECS.get(depth, DEPTH_SECS["分析"])
    n = sum(sum(1 for c in str(l["text"]) if "\u4e00" <= c <= "\u9fff" or c.isalnum()) for l in spoken)
    est = n / pack.est_cps + 0.3 * len(spoken)          # 句间停顿按每句 0.3 秒算
    if est > hi * 1.1 or est < lo * 0.9:
        warns.append(ui.t(f"时长：{len(spoken)} 句共 {n} {pack.unit}，按{pack.name}每秒约 {pack.est_cps:g} {pack.unit}估，全片约 {est:.0f} 秒；"
                          f"深度「{depth}」要 {lo}–{hi} 秒，{'删句或合句' if est > hi else '补一步分析'}（估算是起步值，见 vidfactory/lang.py）",
                          f"Length: {len(spoken)} lines, {n} {pack.unit_en}; at about {pack.est_cps:g} {pack.unit_en}/s in {pack.name_en} the video runs about {est:.0f} s. "
                          f"Depth \"{depth}\"{DEPTH_EN.get(depth, '')} needs {lo}–{hi} s: {'cut or merge lines' if est > hi else 'add one more step of analysis'} (a rough estimate, see vidfactory/lang.py)."))

    return {"errs": errs, "warns": warns}


if __name__ == "__main__":
    import sys
    failed = False
    for arg in sys.argv[1:]:
        r = lint_script(Path(arg))
        failed = failed or bool(r["errs"])
        print(ui.t(f"== {Path(arg).name}: {len(r['errs'])} 错误 / {len(r['warns'])} 警告",
                   f"== {Path(arg).name}: {len(r['errs'])} error(s) / {len(r['warns'])} warning(s)"))
        for x in r["errs"]:
            print("  ✗ " + x)
        for x in r["warns"]:
            print("  ⚠ " + x)
    sys.exit(2 if failed else 0)      # 和 ./vf scriptlint 一样：有错误就返回 2
