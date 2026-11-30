import base64
import json
import shutil
import subprocess

import pytest

from vidfactory.tts import volc, get
from vidfactory.util import StageError


def test_names_and_model_version():
    assert get("volc") is volc
    vt = volc.voice_type("磁性解说男声")
    assert vt == "zh_male_cixingjieshuonan_uranus_bigtts" and volc.voice_type("磁性解说男声 2.0") == vt
    assert volc.voice_type("zh_male_qingcang_mars_bigtts") == "zh_male_qingcang_mars_bigtts"      # 直接写官方 id 也行
    assert volc.resource_id(vt) == "seed-tts-2.0" and volc.resource_id("zh_male_qingcang_mars_bigtts") == "seed-tts-1.0"
    with pytest.raises(StageError):
        volc.voice_type("不存在的音色")
    assert len(set(volc.VOICES.values())) == len(volc.VOICES)


def test_request_body_speed_is_native_not_stretch():
    b = volc.request_body("你好", volc.VOICES["磁性解说男声"], speed=1.2, instruct="像新闻评论口播")
    a = b["req_params"]["audio_params"]
    assert a["speech_rate"] == 20 and a["loudness_rate"] == 0 and a["sample_rate"] == 48000   # 1.2 倍 = 接口的 20
    assert json.loads(b["req_params"]["additions"])["context_texts"] == ["像新闻评论口播"]
    assert volc.request_body("你好", "x_uranus_bigtts", speed=3)["req_params"]["audio_params"]["speech_rate"] == 100   # 封顶 2 倍
    old = volc.request_body("你好", "zh_male_qingcang_mars_bigtts", instruct="快一点")     # 1.0 音色不认语音指令
    assert "context_texts" not in json.loads(old["req_params"]["additions"])


def test_parse_stream_joins_audio_and_raises_service_errors():
    rows = [json.dumps({"code": 0, "message": "", "data": base64.b64encode(b"ab").decode()}).encode(), b"",
            json.dumps({"code": 0, "data": None, "sentence": {"text": "你好"}}).encode(),
            json.dumps({"code": 0, "data": base64.b64encode(b"cd").decode()}).encode(),
            json.dumps({"code": 20000000, "message": "ok", "data": None}).encode()]
    assert volc.parse_stream(rows) == b"abcd"
    with pytest.raises(StageError, match="45000001"):
        volc.parse_stream([json.dumps({"code": 45000001, "message": "speaker permission denied"}).encode()])
    with pytest.raises(StageError):
        volc.parse_stream([json.dumps({"code": 20000000, "message": "ok"}).encode()])       # 一段音频都没有


def test_keys_come_from_file_or_env_and_missing_is_explained(tmp_path, monkeypatch):
    for k in ("VOLC_TTS_API_KEY", "VOLC_TTS_APP_ID", "VOLC_TTS_ACCESS_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(volc, "KEY_FILE", tmp_path / "none.env")
    with pytest.raises(StageError, match="VOLC_TTS_API_KEY"):
        volc.auth_headers()
    f = tmp_path / "volc.env"
    f.write_text('VOLC_TTS_APP_ID=123\nVOLC_TTS_ACCESS_KEY="tok"\n', "utf-8")
    monkeypatch.setattr(volc, "KEY_FILE", f)
    assert volc.auth_headers() == {"X-Api-App-Id": "123", "X-Api-Access-Key": "tok"}
    monkeypatch.setenv("VOLC_TTS_API_KEY", "k")
    assert volc.auth_headers() == {"X-Api-Key": "k"}


def test_synthesize_writes_48k_mono_wav(tmp_path, monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.skip("需要 ffmpeg")
    mp3 = tmp_path / "src.mp3"   # 假装接口返回的 mp3：1 秒的音
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=1", "-ar", "24000", str(mp3)], check=True)
    seen = {}
    monkeypatch.setattr(volc, "_fetch", lambda body, vt, timeout=60.0: seen.update(body=body, vt=vt) or mp3.read_bytes())
    out = volc.synthesize("你好", tmp_path / "L01.wav", speaker="悬疑解说", speed=1.1)
    import wave
    with wave.open(str(out), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (48000, 1, 2) and 0.7 < w.getnframes() / 48000 < 1.2
    assert seen["vt"] == volc.VOICES["悬疑解说"] and seen["body"]["req_params"]["audio_params"]["speech_rate"] == 10
    assert not (tmp_path / "L01.volc.mp3").exists()
