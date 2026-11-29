import json
import wave

import numpy as np
import pytest

from vidfactory.bgm import render_bgm
from vidfactory.sfx import EVENTS, render_event, render_track


def test_render_bgm(tmp_path):
    out = tmp_path / "bgm.wav"
    meta = render_bgm(8.0, out, bpm=120)

    with wave.open(str(out), "rb") as w:
        assert w.getnframes() == 8 * 48000
        assert w.getnchannels() == 2
        assert w.getsampwidth() == 2

    beats_json = tmp_path / "beats.json"
    assert beats_json.exists()
    saved = json.loads(beats_json.read_text(encoding="utf-8"))
    assert saved["beats"] == meta["beats"]

    assert abs((meta["beats"][1] - meta["beats"][0]) - 0.5) < 1e-9
    assert len(meta["bars"]) == 4


@pytest.mark.parametrize("name", list(EVENTS))
def test_render_event(name):
    x = render_event(name)
    assert x.ndim == 2
    assert x.shape[1] == 2
    assert x.dtype == np.float32
    if name == "hush":
        assert x.shape[0] == 0
    else:
        assert np.max(np.abs(x)) <= 1.0


def test_render_track(tmp_path):
    out = tmp_path / "track.wav"
    events = [
        {"at": 0.10, "name": "tick"},
        {"at": 0.50, "name": "rise", "gain_db": -20},
    ]
    path = render_track(events, 3.0, out)

    with wave.open(str(path), "rb") as w:
        assert w.getnframes() == 3 * 48000
        assert w.getnchannels() == 2
        assert w.getsampwidth() == 2
