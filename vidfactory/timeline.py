"""把 script.json + segments.json 合成 Remotion 要吃的 props.json。帧数以音频为准。"""
from __future__ import annotations
import math
from . import picture
from .paths import Episode
from .schema import Script
from .util import read_json, write_json, StageError
from . import ui


def build_props(ep: Episode, script: Script) -> dict:
    if not ep.segments.exists():
        raise StageError(ui.t("还没有 audio/segments.json，先跑 ./vf tts <slug>", "audio/segments.json does not exist yet. Run ./vf tts <slug> first."))
    seg = read_json(ep.segments)
    by_id = {s["id"]: s for s in seg["segments"]}
    fps = script.format["fps"]
    total_frames = int(math.ceil(seg["duration"] * fps))
    words_p = ep.dir / "audio" / "words.json"   # tools/word_align.py：每句染金词开口的时刻
    words = read_json(words_p) if words_p.exists() else {}
    lines = []
    for ln in script.lines:
        s = by_id.get(ln.id)
        if not s:
            raise StageError(ui.t(f"segments.json 里没有 {ln.id}，剧本改过了？重跑 ./vf tts {ep.slug} --force", f"{ln.id} is not in segments.json. Did the script change? Run ./vf tts {ep.slug} --force"))
        start_f = int(round(s["start"] * fps))
        end_f = int(round(s["end"] * fps))
        lines.append({
            "id": ln.id, "index": s["index"], "text": ln.text,
            "onScreen": ln.on_screen or ln.text, "visualPrompt": ln.visual_prompt,
            "brollKeywords": ln.broll_keywords, "data": ln.data,
            "from": start_f, "durationInFrames": max(1, end_f - start_f),
            "speechFrames": max(1, int(round(s["speech"] * fps))),
            "en": ln.en, "emph": ln.emph, "silent": ln.silent, "beat": ln.beat,
            "emphAt": float(words.get(ln.id, {}).get("emph_at", 0.0)),
            "charAt": words.get(ln.id, {}).get("char_at") or None,   # 字幕逐字点亮时刻（秒，句内），没有就按整句线性
            "sfx": [{**e, "frame": start_f + int(round(float(e["at"]) * fps))} for e in ln.sfx],
            "startSec": s["start"], "endSec": s["end"], "speechEndSec": s["speech_end"],
        })
        if ln.cap and ln.cap != "full":
            lines[-1]["capMode"] = ln.cap      # 字幕档：quiet 弱化 / hidden 不显示；缺省不写 = full
        # 可选字段只在有值时写入，确保旧剧本的 props 序列化结果保持不变。
        for key, value in (("claims", ln.claims), ("assets", ln.assets), ("visual", ln.visual)):
            if value:
                lines[-1][key] = value
    # 最后一句延长到总帧数，保证画面覆盖整条音频
    lines[-1]["durationInFrames"] = max(1, total_frames - lines[-1]["from"])
    props = {
        "slug": script.slug, "title": script.title, "theme": script.theme, "lang": script.lang,
        "fps": fps, "width": script.format["width"], "height": script.format["height"],
        "durationInFrames": total_frames, "audioSrc": "episode/master.wav",
        "music": {**script.music, "beatFrames": fps * 60.0 / float(script.music.get("bpm", 100))},
        "lines": lines,
    }
    # 选题与结构字段（可选）：只在剧本写了时进 props，旧剧本的 props 字节不变
    for key, val in (("stopReason", script.stop_reason), ("structure", script.structure), ("hero", script.hero)):
        if val:
            props[key] = val
    for key, val in (("column", script.column), ("mechanisms", script.mechanisms),
                     ("mainClaim", script.main_claim), ("takeaway", script.takeaway),
                     ("sources", script.sources), ("claims", script.claims)):
        if val:
            props[key] = val
    # 底座：script.json 顶层 "base": "A"…"E"，画面按 src/shots/bases.ts 那套画；不写就是旧剪贴本
    raw = read_json(ep.dir / "script.json") if (ep.dir / "script.json").exists() else {}   # 测试里只传剧本对象、没有文件
    if raw.get("base"):
        props["base"] = raw["base"]
        _dress(ep, props)
    write_json(ep.props, props)
    return props


def _dress(ep: Episode, props: dict) -> None:
    """铺底、色带、砸点（2026-11-29 画面升级）：剧本写了 visual.bed / visual.band 的听剧本的；没写的按这句的内容配，
    规则在 vidfactory/picture.py（声音那边的砸字音效也从那里取，两边一致）。写了不存在的图会被换掉，免得渲染找不到图整片失败。"""
    lines = props.get("lines") or []
    for i, bed in picture.plan_beds(lines, ep.dir / "assets").items():
        lines[i]["visual"]["bed"] = bed
    claim = f"{props.get('mainClaim') or ''} {props.get('takeaway') or ''}"
    for i, band in picture.plan_bands(lines, claim).items():
        lines[i]["visual"]["band"] = band
    fps = props.get("fps") or 30
    first = lines[0] if lines and isinstance(lines[0].get("visual"), dict) else None   # 成片第 0 帧就是这一句（Episode.tsx）
    if first is not None:   # 第一句跳过进场，第 0 帧就是站稳的样子（picture.lead_in）
        pre = picture.lead_in(first["visual"], (first.get("speechFrames") or first.get("durationInFrames") or 0) / fps)
        if pre:
            first["visual"]["pre"] = pre
    for ln in lines:   # 砸点：镜头在这些时刻顶一下，和砸字音效是同一份（只进 props，不写回剧本——句长一变就要重算）
        if isinstance(ln.get("visual"), dict):
            ln["visual"]["hits"] = picture.hits(ln["visual"], (ln.get("speechFrames") or ln.get("durationInFrames") or 0) / fps)


def write_srt(ep: Episode, props: dict) -> None:
    def ts(sec: float) -> str:
        ms = int(round(sec * 1000))
        h, ms = divmod(ms, 3600_000); m, ms = divmod(ms, 60_000); s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    out = []
    for i, ln in enumerate([l for l in props["lines"] if not l.get("silent")], 1):
        out.append(f"{i}\n{ts(ln['startSec'])} --> {ts(ln['speechEndSec'])}\n{ln['text']}\n")
    ep.captions_srt.write_text("\n".join(out), encoding="utf-8")
