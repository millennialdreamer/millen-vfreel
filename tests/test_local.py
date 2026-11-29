from vidfactory import local


def test_env_beats_file_beats_default(tmp_path, monkeypatch):
    f = tmp_path / "local.env"
    monkeypatch.setenv("VF_LOCAL_ENV", str(f))
    for k in ("VF_QWEN3_HOME", "VF_ACE_HOME", "VF_ACE_PYTHON", "VF_BREEZE_HOME", "VF_WHISPER_MODEL", "VF_CLAUDE_MODEL"):
        monkeypatch.delenv(k, raising=False)
    assert str(local.qwen3_home()).endswith(".local/share/vidfactory/qwen3-tts") and not local.is_set("VF_QWEN3_HOME")
    f.write_text("# 注释\nVF_QWEN3_HOME = \"/mnt/a/qwen3\"\nVF_ACE_HOME=~/ace\n\n乱写的一行\n", "utf-8")
    assert str(local.qwen3_home()) == "/mnt/a/qwen3" and local.is_set("VF_QWEN3_HOME")
    assert local.ace_python() == local.ace_home() / ".venv" / "bin" / "python" and "~" not in str(local.ace_home())
    monkeypatch.setenv("VF_QWEN3_HOME", "/mnt/b")
    assert str(local.qwen3_home()) == "/mnt/b"
    assert local.whisper_model() == local.breeze_home() / "models" / "whisper-large-v3-turbo"
    assert local.claude_model() == "opus"
