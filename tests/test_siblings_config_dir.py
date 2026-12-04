"""Claude Code 的配置放在别处（CLAUDE_CONFIG_DIR）时，当插件装的另外两个技能也找得到（12-04 验收发现）。"""
from pathlib import Path

from vidfactory import siblings


def test_plugins_under_a_custom_claude_config_dir_are_found(tmp_path, monkeypatch):
    monkeypatch.setenv("VF_SIBLINGS", "on")
    monkeypatch.delenv("VF_TUNEREEL", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
    config = tmp_path / "elsewhere"
    root = config / "plugins" / "cache" / "millen-reels" / siblings.SKILLS["tunereel"][0] / "0.13.1"
    marker = root / siblings.SKILLS["tunereel"][1]
    marker.parent.mkdir(parents=True)
    marker.write_text("", "utf-8")
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    assert root not in siblings._candidates("tunereel")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config))
    assert root in siblings._candidates("tunereel")
    assert siblings.find("tunereel") == root.resolve()
