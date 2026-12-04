#!/usr/bin/env python3
"""逐字对齐：找出每句 emph（染金词）开口的时刻（2026-11-08，借 video-talkcraft「动效锚在确切的字上」）。

用本机配音那个 Python 环境里的 mlx_whisper 对每句配音（audio/lines/<id>.wav，已去首尾静音，起点 = segments 的 start）
做逐字时间戳，再用 difflib 把 emph 的字对到听写字上。输出 audio/words.json：{id: {"emph_at": 秒, "heard": 听写, "char_at": [每个非空白字的开口秒]}}。
对不上就不写 emph_at（画面退回句首出字）。
用法：<VF_BREEZE_HOME>/.venv/bin/python tools/word_align.py episodes/<slug>
听写模型默认在 <VF_BREEZE_HOME>/models/whisper-large-v3-turbo，可用 VF_WHISPER_MODEL 另指（见 vidfactory/local.py）。
"""
import difflib, json, re, sys
from pathlib import Path
import cn2an, mlx_whisper

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vidfactory import local   # 只用标准库
from vidfactory import ui      # 只用标准库
ASR = str(local.whisper_model())

def num2cn(x: str) -> str:
    def rep(m):
        try: v = cn2an.an2cn(m.group(1), "low")
        except Exception: v = m.group(1)
        return ("百分之" + v) if m.group(2) else v
    return re.sub(r"(\d+(?:\.\d+)?)(%)?", rep, x)

han = lambda c: "一" <= c <= "鿿"

def char_times(text: str, chars: list, dur: float) -> list:
    """给 text 的每个非空白字一个开口秒数（2026-11-19：字幕按真实配音逐字点亮，snapcn karaoke 的字级时间轴）。
    数字按读法展开后对齐；标点取后一个字的时间；对不上的字在前后已知字之间线性插值。"""
    toks = [(m.group(0), m.start()) for m in re.finditer(r"\d+(?:[.,]\d+)*%?|.", text, re.S)]
    norm, owner = "", []          # norm 的每个字属于 text 的第几个 token
    for ti, (tok, _) in enumerate(toks):
        h = "".join(c for c in num2cn(tok.replace(",", "")) if han(c))
        norm += h; owner += [ti] * len(h)
    heard = "".join(c for c, _ in chars)
    nt = [None] * len(norm)
    for a, b, n in difflib.SequenceMatcher(None, norm, heard, autojunk=False).get_matching_blocks():
        for k in range(n): nt[a + k] = chars[b + k][1]
    known = [(i, v) for i, v in enumerate(nt) if v is not None]
    if not known: known = [(0, 0.0)]
    for i in range(len(nt)):
        if nt[i] is None:
            lo = max((k for k in known if k[0] < i), default=(-1, 0.0), key=lambda k: k[0])
            hi = min((k for k in known if k[0] > i), default=(len(nt), dur), key=lambda k: k[0])
            nt[i] = lo[1] + (hi[1] - lo[1]) * (i - lo[0]) / max(1, hi[0] - lo[0])
    tok_t = {}
    for i, ti in enumerate(owner): tok_t.setdefault(ti, nt[i])
    out, nxt = [], None
    seq = []
    for ti, (tok, _) in enumerate(toks):
        for j, c in enumerate(tok):
            if c.isspace(): continue
            seq.append((ti, j, len(tok)))
    res = [None] * len(seq)
    for k in range(len(seq) - 1, -1, -1):           # 从后往前：标点没有读音，用后一个字的时间
        ti, j, L = seq[k]
        if ti in tok_t:
            t0 = tok_t[ti]
            t1 = next((tok_t[x] for x in range(ti + 1, len(toks)) if x in tok_t), dur)
            res[k] = t0 + (t1 - t0) * j / max(1, L)
        else:
            res[k] = res[k + 1] if k + 1 < len(seq) else dur
    return [round(max(0.0, x - 0.03), 3) for x in res]

def main(ep_dir: str) -> None:
    ep = Path(ep_dir)
    script = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    out = {}
    for ln in script["lines"]:
        if ln.get("silent"):
            continue
        wav = ep / "audio" / "lines" / f"{ln['id']}.wav"
        if not wav.exists():
            continue
        r = mlx_whisper.transcribe(str(wav), path_or_hf_repo=ASR, language="zh", word_timestamps=True, initial_prompt=ln["text"])
        chars = []   # (字, 开始秒)
        for seg in r.get("segments", []):
            for wd in seg.get("words", []):
                t = [c for c in num2cn(wd["word"]) if han(c)]
                if not t:
                    continue
                d = (wd["end"] - wd["start"]) / len(t)
                chars += [(c, wd["start"] + i * d) for i, c in enumerate(t)]
        heard = "".join(c for c, _ in chars)
        line = "".join(c for c in num2cn(ln["text"]) if han(c))
        emph = "".join(c for c in num2cn(ln["emph"]) if han(c))
        k = line.find(emph)
        import wave
        with wave.open(str(wav)) as w:
            dur = w.getnframes() / w.getframerate()
        rec = {"heard": heard, "char_at": char_times(ln["text"], chars, dur)}
        if not ln.get("emph"):
            out[ln["id"]] = rec; print(ln["id"], ui.t("(字级)", "(per character)"), heard); continue
        if k >= 0 and chars:
            sm = difflib.SequenceMatcher(None, line, heard, autojunk=False)
            for a, b, n in sm.get_matching_blocks():
                if a <= k < a + n:
                    rec["emph_at"] = round(max(0.0, chars[b + (k - a)][1] - 0.04), 3)
                    break
        if "emph_at" not in rec and k >= 0:   # 对不上（数字读法不同等）→ 按字在句中的位置比例估
            rec["emph_at"] = round(dur * k / max(1, len(line)), 3); rec["estimated"] = True
        out[ln["id"]] = rec
        print(ln["id"], ln["emph"], rec.get("emph_at"), heard)
    (ep / "audio" / "words.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main(sys.argv[1])
