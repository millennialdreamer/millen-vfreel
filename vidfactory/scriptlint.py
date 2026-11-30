"""剧本层 lint：只读 script.json，不碰音频和画面。

lint_script(ep_dir) -> {"errs": [...], "warns": [...]}，每条中文、带句子 id。
规则：
  钩子：第一句旁白不是问题 / 反常识 / 悬念 → 警告
  结尾：最后一句旁白是说教句式 → 错误；没回扣钩子/片名/主角 → 警告
  选题：stop_reason 缺失或还是骨架占位 → 警告；structure 不在 docs/structures.md 结构库 → 警告；hero 缺失 → 警告
  三重重复：顶部大字（emph / on_screen / data 里的大字字段）是字幕原句的一部分、且 cap 不是 quiet/hidden → 警告
  跨集：structure / hero / theme 与最近 2 集（按目录修改时间）相同 → 警告
  同模板：整集句长全部 ≤18 字且句数 12–14 → 警告
词表都是模块常量，觉得漏了就往里加。
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STRUCTURES_MD = ROOT / "docs" / "structures.md"

# ---------- 词表（可扩充） ----------
# 钩子：问题
HOOK_QUESTION = [r"[？?]", r"吗", r"呢[，,。！!]?$", r"为什么", r"凭什么", r"怎么", r"多少", r"多久", r"多远", r"几[个次年天]",
                 r"谁", r"哪", r"什么", r"能不能", r"会不会", r"是不是", r"猜"]
# 钩子：反常识
HOOK_COUNTER = [r"你(总)?以为", r"总以为", r"其实", r"竟然?", r"居然", r"反而", r"不是.{0,12}而是", r"恰恰", r"偏偏",
                r"真相", r"没人告诉你", r"越.{1,6}越", r"错了", r"假的", r"骗", r"并不", r"根本不", r"却"]
# 钩子：悬念
HOOK_SUSPENSE = [r"直到", r"没想到", r"结果", r"后来", r"最后一", r"秘密", r"差点", r"只剩", r"还剩", r"第[0-9一二三四五六七八九十百千万]+[天次年个]",
                 r"如果", r"要是", r"假如", r"万年", r"亿", r"已经", r"^我是", r"被.{0,6}[0-9一二三四五六七八九十百千万]+"]

# 结尾说教句式（命中即错误）。每项 (正则, 人话说明)
PREACHY = [
    (r"要知道", "要知道…"),
    (r"记住", "记住…"),
    (r"应该", "应该…"),
    (r"别再", "别再…"),
    (r"不要再?", "不要…"),
    (r"一定要", "一定要…"),
    (r"千万", "千万…"),
    (r"可以.{0,12}[，,]?\s*但", "可以…但…"),
    (r"就.{0,12}吧", "就…吧"),
    (r"吧[。！!]?$", "…吧（劝人）"),
    (r"[，,]\s*就[^，,。]{1,10}[。！!]?$", "（条件），就…（劝人怎么做）"),
    (r"才是", "…才是…"),
    (r"学会", "学会…"),
    (r"不如", "不如…"),
    (r"请[你您大]", "请…"),
    (r"所以说", "所以说…"),
    (r"说到底", "说到底…"),
    (r"归根(结|到)底", "归根结底…"),
    (r"道理", "…道理"),
    (r"建议", "建议…"),
    (r"务必", "务必…"),
    (r"(我们|你)要", "我们/你要…"),
]

# data 里会被当成"顶部大字"的字段名
BIG_KEYS = ("big", "stamp", "headline", "word", "punch", "on_screen", "onScreen", "title_word")

PLACEHOLDERS = ("观众凭什么停下来（", "从 docs/structures.md", "画面主角：一个具体物件")

TEMPLATE_MAX_CHARS = 18
TEMPLATE_LINES = (12, 14)

_PUNCT = re.compile(r"[\s，,。．.！!？?、；;：:“”\"'‘’（）()《》…—\-]")


def _norm(s: str) -> str:
    return _PUNCT.sub("", s or "")


def _hit(pats: list[str], text: str) -> str:
    for p in pats:
        m = re.search(p, text)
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


def _load(p: Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _recent_others(ep_dir: Path, n: int = 2) -> list[tuple[str, dict]]:
    others = []
    for d in ep_dir.parent.iterdir():
        if not d.is_dir() or d.resolve() == ep_dir.resolve() or d.name.startswith("."):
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
        return {"errs": [f"{ep_dir.name}: 读不到 script.json 或不是合法 JSON"], "warns": []}
    lines = [l for l in raw.get("lines") or [] if isinstance(l, dict)]
    spoken = [l for l in lines if not l.get("silent") and str(l.get("text", "")).strip()]
    if not spoken:
        return {"errs": [f"{ep_dir.name}: 没有旁白句"], "warns": []}

    # ---- 选题三件套 ----
    sr = str(raw.get("stop_reason") or "").strip()
    st = str(raw.get("structure") or "").strip()
    hero = str(raw.get("hero") or "").strip()
    if not sr or any(sr.startswith(p) for p in PLACEHOLDERS):
        warns.append("stop_reason 缺失：先写一句「观众凭什么停下来」（反常识结论 / 与观众有关的情绪 / 一个想知道答案的问题）")
    names = structure_names()
    if not st or any(p in st for p in PLACEHOLDERS):
        warns.append(f"structure 缺失：从 docs/structures.md 选一个（{' / '.join(names)}）")
    elif names and st not in names:
        warns.append(f"structure「{st}」不在结构库里：用 docs/structures.md 的原名，或先在那页加一节")
    if not hero or any(hero.startswith(p) for p in PLACEHOLDERS):
        warns.append("hero 缺失：写一个画面主角（具体物件或角色，开头出现、中途变形、结尾回来）")

    # ---- 钩子 ----
    h = spoken[0]
    htxt = str(h["text"])
    if not (_hit(HOOK_QUESTION, htxt) or _hit(HOOK_COUNTER, htxt) or _hit(HOOK_SUSPENSE, htxt)):
        warns.append(f"{h.get('id', '?')}: 钩子「{htxt}」是平铺陈述，不是问题/反常识/悬念；"
                     f"把后面的反转或问题提到第一句（见 docs/structures.md 钩子正反例）")

    # ---- 结尾 ----
    e = spoken[-1]
    etxt = str(e["text"])
    for pat, label in PREACHY:
        if re.search(pat, etxt):
            errs.append(f"{e.get('id', '?')}: 结尾「{etxt}」是说教句式（{label}）；改成翻转/回扣/留问，不替观众下结论")
            break
    echo = _bigrams(etxt) & (_bigrams(htxt) | _bigrams(str(raw.get("title", ""))) | _bigrams(hero))
    if not echo:
        warns.append(f"{e.get('id', '?')}: 结尾没回扣钩子、片名或主角（没有共同的词）；结尾回到开头的物件/句式，只改一处")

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
        warns.append(f"顶部大字=字幕=配音三重重复 {len(dup)}/{len(spoken)} 句：{'、'.join(dup)}；"
                     f"大字只放字幕里没有的那层意思（换算/后果/对比），或给这句设 cap: \"quiet\"")

    # ---- 跨集重复 ----
    recent = _recent_others(ep_dir, 2)
    for key, label in (("structure", "结构"), ("hero", "画面主角"), ("theme", "风格 theme")):
        mine = str(raw.get(key) or "").strip()
        if not mine:
            continue
        same = [name for name, o in recent if str(o.get(key) or "").strip() == mine]
        if same:
            warns.append(f"{label}「{mine}」和最近的 {'、'.join(same)} 相同：每集换{label}，连用写明理由")

    # ---- 同模板 ----
    lens = [len(_norm(str(l["text"]))) for l in spoken]
    if max(lens) <= TEMPLATE_MAX_CHARS and TEMPLATE_LINES[0] <= len(lines) <= TEMPLATE_LINES[1]:
        warns.append(f"同模板：{len(lines)} 句、每句都 ≤{TEMPLATE_MAX_CHARS} 字（最长 {max(lens)}），和前几集一个形状；"
                     f"按所选结构安排长短句和真静默，别每句一样长")

    return {"errs": errs, "warns": warns}


if __name__ == "__main__":
    import sys
    failed = False
    for arg in sys.argv[1:]:
        r = lint_script(Path(arg))
        failed = failed or bool(r["errs"])
        print(f"== {Path(arg).name}: {len(r['errs'])} 错误 / {len(r['warns'])} 警告")
        for x in r["errs"]:
            print("  ✗ " + x)
        for x in r["warns"]:
            print("  ⚠ " + x)
    sys.exit(2 if failed else 0)      # 和 ./vf scriptlint 一样：有错误就返回 2
