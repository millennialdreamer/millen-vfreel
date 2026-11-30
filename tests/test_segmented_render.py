"""分段渲染（2026-11-06）：每句单独渲、单独编码再拼接，改一句只改那一段字节。
这里只做快速检查：默认走分段模式；分段覆盖全片每一帧且不重叠。逐字节稳定性用 tools/clip_hashes.py 渲两次对照（实测 16/16 相同）。"""
from vidfactory.visual.remotion import provider as P


def test_default_mode_is_segmented():
    import inspect
    assert 'os.environ.get("VF_RENDER_MODE", "segmented") == "segmented"' in inspect.getsource(P.render)


def test_segments_cover_every_frame_once():
    props = {"durationInFrames": 100, "lines": [{"id": "L01", "from": 9}, {"id": "L02", "from": 40}, {"id": "L03", "from": 70}]}
    segs = P._segments(props)
    frames = [f for _, a, b in segs for f in range(a, b + 1)]
    assert frames == list(range(100))
    assert [s[0] for s in segs] == ["L01", "L02", "L03"]


# —— 12-01：按句缓存，返工只重渲改了的句子 ——
import json
from pathlib import Path
from types import SimpleNamespace


def _ep(tmp_path: Path):
    d = tmp_path / "ep"
    (d / "assets").mkdir(parents=True)
    return SimpleNamespace(slug="cache-test", dir=d, scenes_dir=tmp_path / "scenes", visuals_dir=d / "visuals",
                           props=d / "props.json", video=d / "visuals" / "video.mp4", render_log=d / "render.json")


def _props(say2="二", base="A"):
    return {"slug": "cache-test", "title": "t", "base": base, "fps": 30, "durationInFrames": 90,
            "lines": [{"id": "L01", "from": 0, "visual": {"say": "一"}}, {"id": "L02", "from": 30, "visual": {"say": say2}},
                      {"id": "L03", "from": 60, "visual": {"say": "三"}}]}


def test_keys_change_only_for_the_edited_line(tmp_path):
    ep = _ep(tmp_path)
    a, b = P.segment_keys(ep, _props()), P.segment_keys(ep, _props(say2="改过"))
    assert [k for k in a if a[k] != b[k]] == ["00030_L02.mp4"]


def test_old_films_without_base_rerender_everything(tmp_path):
    """旧画法（没有底座，有顶栏）一句的画面会用到全片句子：改一句，所有段指纹都变。"""
    ep = _ep(tmp_path)
    a, b = P.segment_keys(ep, _props(base=None)), P.segment_keys(ep, _props(say2="改过", base=None))
    assert all(a[k] != b[k] for k in a)


def test_global_change_or_new_asset_rerenders_everything(tmp_path):
    ep = _ep(tmp_path)
    a = P.segment_keys(ep, _props())
    g = _props(); g["title"] = "换了标题"
    assert all(a[k] != v for k, v in P.segment_keys(ep, g).items())
    (ep.dir / "assets" / "new.jpg").write_bytes(b"x")
    assert all(a[k] != v for k, v in P.segment_keys(ep, _props()).items())


def test_second_render_reuses_unchanged_segments(tmp_path, monkeypatch):
    ep = _ep(tmp_path)
    rendered = []

    def fake_run(cmd, **kw):
        if "render" in cmd:
            out = Path(cmd[cmd.index("Episode") + 1])
            out.write_bytes(b"seg")
            rendered.append(out.name)
        if cmd[0] == "ffmpeg":
            Path(cmd[-1]).write_bytes(b"film")

    monkeypatch.setattr(P, "ensure_node_modules", lambda: None)
    monkeypatch.setattr(P, "sync", lambda e, p: None)
    monkeypatch.setattr(P, "run", fake_run)
    P.render_segmented(ep, _props())
    assert sorted(rendered) == ["00000_L01.mp4", "00030_L02.mp4", "00060_L03.mp4"]
    rendered.clear()
    P.render_segmented(ep, _props())
    assert rendered == []
    P.render_segmented(ep, _props(say2="改过"))
    assert rendered == ["00030_L02.mp4"]
    log = json.loads(ep.render_log.read_text("utf-8"))
    assert log["rerendered"] == ["L02"] and log["reused"] == 2
    monkeypatch.setenv("VF_RENDER_CACHE", "0")
    rendered.clear()
    P.render_segmented(ep, _props(say2="改过"))
    assert len(rendered) == 3


def test_sound_only_changes_keep_the_cache(tmp_path):
    """出片那步在渲染之后才排音效、定配乐：这两样只进声音，不能让画面全部重渲。"""
    ep = _ep(tmp_path)
    a = P.segment_keys(ep, _props())
    p = _props(); p["music"] = {"mode": "gen"}; p["audioSrc"] = "episode/master.wav"
    for l in p["lines"]:
        l["sfx"] = [{"kind": "pop", "at": 0.3}]
    assert P.segment_keys(ep, p) == a
