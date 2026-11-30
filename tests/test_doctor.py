import shutil

import pytest

from vidfactory import doctor, local
from vidfactory.tts import azure, catalog, qwen3, qwen3_clone, volc
from vidfactory.util import StageError


@pytest.fixture
def bare(tmp_path, monkeypatch):
    """一台什么外挂都没有的机器：没本机模型、没钥匙、没配乐模型。"""
    for k in ("VOLC_TTS_API_KEY", "VOLC_TTS_APP_ID", "VOLC_TTS_ACCESS_KEY", "AZURE_TTS_KEY", "AZURE_TTS_REGION", "VF_VOICE", "VF_INSIGHT_URL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("VF_LOCAL_ENV", str(tmp_path / "local.env"))
    monkeypatch.setattr(volc, "KEY_FILE", tmp_path / "volc.env")
    monkeypatch.setattr(azure, "KEY_FILE", tmp_path / "azure.env")
    monkeypatch.setattr(catalog, "PICK_FILE", tmp_path / "voice.txt")
    monkeypatch.setattr(qwen3_clone, "VOICES", tmp_path / "voices")
    monkeypatch.setattr(qwen3, "ready", lambda: "没装")
    monkeypatch.setattr(local, "ace_python", lambda: tmp_path / "没有")
    monkeypatch.setattr(local, "claude_bin", lambda: "")
    return tmp_path


def text_of(monkeypatch=None):
    lines = []
    return lines, doctor.run(lines.append)


def test_optional_things_missing_is_still_a_pass(bare, monkeypatch):
    real = shutil.which
    monkeypatch.setattr(doctor.shutil, "which", lambda b: "/usr/bin/" + b if b in ("ffmpeg", "ffprobe", "node", "npx", "say") else real(b))
    monkeypatch.setattr(doctor, "_node_major", lambda: 20)
    monkeypatch.setattr(doctor, "REMOTION_DIR", bare)
    (bare / "node_modules/remotion").mkdir(parents=True); (bare / "public/fonts").mkdir(parents=True)
    (bare / "node_modules/.remotion/chrome-headless-shell/mac-arm64").mkdir(parents=True)
    (bare / "public/fonts/NotoSansSC-Variable.ttf").write_bytes(b"x")
    lines, code = text_of()
    out = "\n".join(lines)
    assert code == 0 and "都齐了" in out
    assert "现在出片会用：系统自带朗读" in out and "没装本机配音模型" in out          # 说清用的是哪个声音、为什么
    assert "– 本机配乐模型" in out and "– claude 命令行" in out                      # 可选的缺了只提示


def test_missing_required_fails_and_says_how_to_fix(bare, monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda b: None)
    monkeypatch.setattr(catalog.shutil, "which", lambda b: None)
    monkeypatch.setattr(doctor, "REMOTION_DIR", bare)
    lines, code = text_of()
    out = "\n".join(lines)
    assert code == 1 and "✗ ffmpeg" in out and "setup.sh" in out
    assert "✗ 渲染用的浏览器" in out and "browser ensure" in out                       # 11-30 真跑发现：没先下好，第一次渲染会闷头下载、像卡死
    assert "三条路" in out                                                            # 一个能用的声音都没有：告诉人三条路


def test_never_prints_a_key(bare, monkeypatch):
    monkeypatch.setenv("VOLC_TTS_API_KEY", "sk-secret-123456"); monkeypatch.setenv("AZURE_TTS_KEY", "az-secret-654321"); monkeypatch.setenv("AZURE_TTS_REGION", "eastasia")
    lines, _ = text_of()
    out = "\n".join(lines)
    assert "secret" not in out and "✓ 火山引擎钥匙（新版音色）" in out and "✓ 微软语音钥匙" in out
