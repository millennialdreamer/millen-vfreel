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
