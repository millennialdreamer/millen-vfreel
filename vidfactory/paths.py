from __future__ import annotations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPISODES = ROOT / "episodes"
DIST = ROOT / "dist"
REMOTION_DIR = ROOT / "vidfactory" / "visual" / "remotion"


class Episode:
    """一集的所有路径都从这里取，别在别处拼字符串。"""

    def __init__(self, slug: str):
        if not slug or "/" in slug or slug.startswith("."):
            raise ValueError(f"非法 slug: {slug!r}")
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
    def beats(self) -> Path: return self.audio_dir / "beats.json"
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
