"""qa stage：规格、时长对齐、faststart、音轨，并抽每句中点一帧供人工/AI 看。"""
from __future__ import annotations
import shutil
from pathlib import Path
from .paths import Episode
from .util import ffprobe_json, run, need, write_json, read_json, log, StageError
from . import ui

DURATION_TOLERANCE = 0.25


def _moov_before_mdat(path: Path) -> bool:
    data = path.read_bytes()[:4_000_000]
    i_moov, i_mdat = data.find(b"moov"), data.find(b"mdat")
    return i_moov != -1 and (i_mdat == -1 or i_moov < i_mdat)


def check(ep: Episode, extract_frames: bool = True) -> dict:
    need("ffmpeg")
    if not ep.final.exists():
        raise StageError(ui.t("没有 final.mp4，先跑 ./vf mux <slug>", "final.mp4 does not exist. Run ./vf mux <slug> first."))
    props = read_json(ep.props)
    info = ffprobe_json(ep.final)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    checks: dict[str, dict] = {}

    def add(name, ok, got, want=None):
        checks[name] = {"ok": bool(ok), "got": got, **({"want": want} if want is not None else {})}

    add("has_video", v is not None, bool(v))
    add("has_audio", a is not None, bool(a))
    if v:
        add("codec", v["codec_name"] == "h264", v["codec_name"], "h264")
        add("pix_fmt", v.get("pix_fmt") == "yuv420p", v.get("pix_fmt"), "yuv420p")
        add("size", (v["width"], v["height"]) == (props["width"], props["height"]),
            [v["width"], v["height"]], [props["width"], props["height"]])
        num, den = v["r_frame_rate"].split("/")
        fps = float(num) / float(den)
        add("fps", abs(fps - props["fps"]) < 0.01, round(fps, 3), props["fps"])
    if a:
        add("audio_codec", a["codec_name"] == "aac", a["codec_name"], "aac")
    dur = float(info["format"]["duration"])
    want = props["durationInFrames"] / props["fps"]
    add("duration", abs(dur - want) <= DURATION_TOLERANCE, round(dur, 3), round(want, 3))
    add("faststart", _moov_before_mdat(ep.final), _moov_before_mdat(ep.final), True)
    add("decodes", _decodes(ep.final), True, True)

    frames = []
    if extract_frames:
        fdir = ep.qa_dir / "frames"
        shutil.rmtree(fdir, ignore_errors=True); fdir.mkdir(parents=True)
        for ln in props["lines"]:
            mid = (ln["startSec"] + ln["speechEndSec"]) / 2
            out = fdir / f"{ln['index']+1:02d}_{ln['id']}.jpg"
            run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", str(ep.final),
                 "-frames:v", "1", "-q:v", "3", str(out)], capture=True)
            frames.append({"id": ln["id"], "t": round(mid, 2), "file": str(out.relative_to(ep.dir)), "text": ln["text"]})
    passed = all(c["ok"] for c in checks.values())
    report = {"passed": passed, "file": str(ep.final), "checks": checks, "frames": frames,
              "render": read_json(ep.render_log) if ep.render_log.exists() else None}
    write_json(ep.qa_report, report)
    for k, c in checks.items():
        log(f"{'✓' if c['ok'] else '✗'} {k}: {c['got']}" + (ui.t(f" (要 {c['want']})", f" (want {c['want']})") if not c["ok"] and "want" in c else ""))
    log("QA " + (ui.t("通过", "passed") if passed else ui.t("未通过", "failed")) + f" → {ep.qa_report}")
    return report


def _decodes(path: Path) -> bool:
    try:
        run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"], capture=True)
        return True
    except StageError:
        return False
