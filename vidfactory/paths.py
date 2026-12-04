from __future__ import annotations
from pathlib import Path

from . import ui

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes"
DIST = ROOT / "dist"
REMOTION_DIR = ROOT / "vidfactory" / "visual" / "remotion"


def asset_file(assets: Path, name) -> Path | None:
    """剧本里写的素材名 → 本集 assets/ 里的那个文件；写了绝对路径、带 .. 往外走、或顺着链接出了素材目录的，一律当没有。"""
    if not isinstance(name, str) or not name:
        return None
    f = assets / name.split("#")[0].removeprefix("assets/")
    try:
        if f.is_file() and f.resolve().is_relative_to(assets.resolve()):
            return f
    except OSError:
        pass
    return None


class Episode:
    """一集的所有路径都从这里取，别在别处拼字符串。"""

    def __init__(self, slug: str):
        if not slug or "/" in slug or slug.startswith("."):
            raise ValueError(ui.t(f"非法 slug: {slug!r}", f"Invalid slug: {slug!r}. Use a plain folder name with no / and no leading dot."))
        self.slug = slug
        self.dir = EPISODES / slug

    @property
    def script(self) -> Path: return self.dir / "script.json"
    @property
    def audio_dir(self) -> Path: return self.dir / "audio"
    @property
    def master_wav(self) -> Path: return self.audio_dir / "master.wav"
    @property
    def segments(self) -> Path: return self.audio_dir / "segments.json"
    @property
    def lines_dir(self) -> Path: return self.audio_dir / "lines"
    @property
    def bgm_wav(self) -> Path: return self.audio_dir / "bgm_synth.wav"
    @property
    def sfx_wav(self) -> Path: return self.audio_dir / "sfx.wav"
    @property
    def mix_wav(self) -> Path: return self.audio_dir / "mix.wav"
    @property
    def visuals_dir(self) -> Path: return self.dir / "visuals"
    @property
    def props(self) -> Path: return self.visuals_dir / "props.json"
    @property
    def video(self) -> Path: return self.visuals_dir / "video.mp4"
    @property
    def render_log(self) -> Path: return self.visuals_dir / "render_log.json"
    @property
    def final(self) -> Path: return self.dir / "final.mp4"
    @property
    def qa_dir(self) -> Path: return self.dir / "qa"
    @property
    def qa_report(self) -> Path: return self.qa_dir / "report.json"
    @property
    def captions_srt(self) -> Path: return self.dir / "captions.srt"
    @property
    def scenes_dir(self) -> Path: return REMOTION_DIR / "src" / "episodes" / self.slug
