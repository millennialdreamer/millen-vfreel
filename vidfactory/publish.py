"""publish stage：final.mp4 + 封面 + 文案 + 字幕 → dist/<slug>/。只是打包，不是发布：平台上看得到才算发布，上传由人手动做。"""
from __future__ import annotations
import shutil
from . import cover as cover_mod
from .paths import Episode, DIST
from .util import run, read_json, write_json, log, StageError
from . import ui


def _render_cover(ep: Episode, cover: dict, dst) -> None:
    """用 Cover 合成单独渲一张（11-29 起主体自动定，见 vidfactory/cover.py）。"""
    cover_mod.render(ep.dir / "assets", cover, dst)
    log(ui.t(f"封面单独渲：{cover.get('kind', '')} {cover.get('lines')}", f"Cover rendered on its own: {cover.get('kind', '')} {cover.get('lines')}"))


def publish(ep: Episode) -> None:
    if not ep.qa_report.exists() or not read_json(ep.qa_report)["passed"]:
        raise StageError(ui.t("QA 没通过或没跑，不发布。先 ./vf qa <slug>", "QA has not passed (or has not run), so nothing is packed. Run ./vf qa <slug> first."))
    props = read_json(ep.props)
    out = DIST / ep.slug
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ep.final, out / f"{ep.slug}.mp4")
    script = read_json(ep.script)
    if script.get("cover") or script.get("base"):   # 有底座的片一律单独设计封面（没写 cover 程序也会凑一张），不截成片的帧
        _render_cover(ep, cover_mod.plan(script, ep.dir / "assets"), out / "cover.jpg")
        cover_mod.thumb(out / "cover.jpg", out / cover_mod.thumb_name())
        for line in cover_mod.check(script, ep.dir / "assets"):
            log(ui.t(f"封面提醒：{line}", f"Cover note: {line}"))
    else:
        run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.5", "-i", str(ep.final), "-frames:v", "1", str(out / "cover.jpg")], capture=True)
    if ep.captions_srt.exists():
        shutil.copy2(ep.captions_srt, out / f"{ep.slug}.srt")
    script = read_json(ep.script)
    body = "\n".join(l["text"] for l in props["lines"])
    (out / "post.md").write_text(
        f"# {props['title']}\n\n{script.get('description','')}\n\n## {ui.t('旁白全文', 'Full narration')}\n\n{body}\n\n"
        f"{ui.t('标签：', 'Tags: ')}{' '.join('#'+t for t in script.get('tags', []))}\n", encoding="utf-8")
    write_json(out / "meta.json", {
        "slug": ep.slug, "title": props["title"], "duration_sec": round(props["durationInFrames"] / props["fps"], 2),
        "size": [props["width"], props["height"]], "fps": props["fps"], "lines": len(props["lines"]),
        "qa": read_json(ep.qa_report)["checks"], "render": read_json(ep.render_log) if ep.render_log.exists() else None,
    })
    log(ui.t(f"发布包已备好（还没上传到平台）：{out}", f"Publish pack is ready (not uploaded to any platform yet): {out}"))
