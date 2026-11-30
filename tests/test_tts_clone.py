import shutil
import wave
from pathlib import Path

import pytest

from vidfactory.tts import get, qwen3_clone
from vidfactory.util import StageError


def test_registered_and_missing_voice_is_explained(tmp_path, monkeypatch):
    assert get("qwen3_clone") is qwen3_clone
    monkeypatch.setattr(qwen3_clone, "VOICES", tmp_path)
    (tmp_path / "解说甲").mkdir()
    (tmp_path / "解说甲" / "ref.wav").write_bytes(b"x"); (tmp_path / "解说甲" / "ref.txt").write_text("字", "utf-8")
    assert qwen3_clone.voice_dir("解说甲") == tmp_path / "解说甲"
    with pytest.raises(StageError, match="解说甲"):          # 报错里列出现有的声音
        qwen3_clone.voice_dir("没有这个")
    with pytest.raises(StageError):
        qwen3_clone.voice_dir("")


def test_batch_resumes_after_worker_crash_and_drops_stale_leftovers(tmp_path, monkeypatch):
    # 11-29：外置盘掉线，配音进程读到第 12 句崩了。读完的留着，只接着读剩下的；上回留下的半成品要是字变了就不能用。
    if not shutil.which("ffmpeg"):
        pytest.skip("需要 ffmpeg")
    import json, sys
    voices = tmp_path / "voices"; (voices / "甲").mkdir(parents=True)
    (voices / "甲" / "ref.wav").write_bytes(b"x"); (voices / "甲" / "ref.txt").write_text("参考", "utf-8")
    monkeypatch.setattr(qwen3_clone, "VOICES", voices)
    monkeypatch.setattr(qwen3_clone, "check", lambda: None)
    monkeypatch.setattr(qwen3_clone.time, "sleep", lambda s: None)
    fake = tmp_path / "fake_worker.py"      # 假的配音进程：每次只读一句就崩（退出码 138），读的是 1 秒的音
    fake.write_text(
        "import json, sys, wave, struct, math\n"
        "job = json.load(open(sys.argv[1], encoding='utf-8'))\n"
        "it = job['items'][0]\n"
        "w = wave.open(it['out'], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)\n"
        "w.writeframes(b''.join(struct.pack('<h', int(9000 * math.sin(i / 20))) for i in range(24000))); w.close()\n"
        "print(json.dumps({'event': 'line', 'out': it['out'], 'audio_sec': 1.0, 'score': 1.0, 'heard': it['text'], 'ok': True}, ensure_ascii=False), flush=True)\n"
        "open(job['items'][0]['out'] + '.calls', 'a').write(it['text'])\n"
        "sys.exit(138 if len(job['items']) > 1 else 0)\n", "utf-8")
    monkeypatch.setattr(qwen3_clone, "WORKER", fake)
    monkeypatch.setattr(qwen3_clone.breeze, "PY", Path(sys.executable))
    items = [("第一句", tmp_path / "L01.tts.wav"), ("第二句", tmp_path / "L02.tts.wav"), ("第三句", tmp_path / "L03.tts.wav")]
    stale = tmp_path / "L01.tts.24k.wav"; stale.write_bytes(b"old")                # 上回留下的：没有记号，不能用
    qwen3_clone.synthesize_batch(items, name="甲")
    for _, out in items:
        with wave.open(str(out), "rb") as w:
            assert w.getframerate() == 48000 and w.getnframes() > 20000
    assert [(tmp_path / f"L0{i}.tts.24k.wav.calls").read_text("utf-8") for i in (1, 2, 3)] == ["第一句", "第二句", "第三句"]   # 每句只读了一回
    assert not list(tmp_path.glob("*.24k.wav")) and not list(tmp_path.glob("*.24k.txt"))
