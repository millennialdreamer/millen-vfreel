"""出片的默认做法可以改：字幕、口播节奏、语速（这条片的 script.json 顶层字段 > 环境变量 / local.env > 默认）。
什么都不设时和以前一模一样；另外带 slug 的命令碰到不存在的集，说一句人话、返回非零。"""
import json
import re

import pytest

from vidfactory import cli, paths
from vidfactory.hot import produce
from vidfactory.tts import azure, catalog, qwen3, volc


@pytest.fixture
def clean(tmp_path, monkeypatch):
    for k in ("VOLC_TTS_API_KEY", "VOLC_TTS_APP_ID", "VOLC_TTS_ACCESS_KEY", "VOLC_TTS_CLUSTER", "AZURE_TTS_KEY", "AZURE_TTS_REGION",
              "VF_VOICE", "VF_QWEN3_HOME", "VF_CAPTION_STYLE", "VF_NARRATION_PACE", "VF_VOICE_SPEED"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(volc, "KEY_FILE", tmp_path / "volc.env")
    monkeypatch.setattr(azure, "KEY_FILE", tmp_path / "azure.env")
    monkeypatch.setattr(catalog, "PICK_FILE", tmp_path / "voice.txt")
    monkeypatch.setattr(catalog, "local_default", lambda: "")
    monkeypatch.setattr(qwen3, "ready", lambda: "")
    monkeypatch.setenv("VF_LOCAL_ENV", str(tmp_path / "local.env"))
    return tmp_path


def _script(path, **top):
    path.write_text(json.dumps({"lines": [{"id": "L01", "text": "第一句，", "cap": "full", "en": "x", "pause_after": 0.5},
                                          {"id": "L02", "text": "第二句。", "cap": "quiet", "en": "y", "pause_after": 0.7}], **top},
                               ensure_ascii=False), "utf-8")
    return path


def test_nothing_set_keeps_the_old_defaults(clean):
    f = _script(clean / "script.json")
    produce.fast_voice(f)
    produce.plain_caps(f)
    d = json.loads(f.read_text("utf-8"))
    assert d["voice"] == produce.OLD_FAST_VOICE                              # 快口播的预置音色，拉快 1.15 倍
    assert d["music"]["pace"] == produce.FAST_PACE and d["music"]["silence"] == produce.FAST_SILENCE
    assert [x["pause_after"] for x in d["lines"]] == [0.06, 0.12]
    assert all(x["cap"] == "plain" and x["en"] == "" for x in d["lines"])


def test_per_video_fields_keep_the_script_as_written(clean):
    f = _script(clean / "script.json", caption_style="keep", narration_pace="keep")
    produce.fast_voice(f)
    produce.plain_caps(f)
    d = json.loads(f.read_text("utf-8"))
    assert d["voice"] == catalog.PRESET                                      # 模型自己的口吻，不拉快
    assert "pace" not in d.get("music", {}) and [x["pause_after"] for x in d["lines"]] == [0.5, 0.7]
    assert [(x["cap"], x["en"]) for x in d["lines"]] == [("full", "x"), ("quiet", "y")]


def test_machine_setting_and_per_video_override(clean, monkeypatch):
    (clean / "local.env").write_text("VF_CAPTION_STYLE=keep\nVF_NARRATION_PACE=keep\n", "utf-8")
    f = _script(clean / "script.json")
    produce.plain_caps(f)
    assert json.loads(f.read_text("utf-8"))["lines"][0]["cap"] == "full"   # 这台机器设了 keep
    g = _script(clean / "g.json", caption_style="plain")
    produce.plain_caps(g)
    assert json.loads(g.read_text("utf-8"))["lines"][0]["cap"] == "plain"  # 这条片自己写的优先
    monkeypatch.setenv("VF_CAPTION_STYLE", "plain")                          # 环境变量优先于 local.env
    assert produce.caption_style({}) == "plain"
    assert produce.narration_pace({}) == "keep" and produce.narration_pace({"narration_pace": "fast"}) == "fast"


def test_voice_speed(clean, monkeypatch, capsys):
    assert produce.voice_speed({}) == produce.HOT_SPEED
    assert produce.voice_speed({"narration_pace": "keep"}) == 1.0
    monkeypatch.setenv("VF_VOICE_SPEED", "1.3")
    assert produce.voice_speed({}) == 1.3 and produce.voice_speed({"voice_speed": 1.05}) == 1.05
    v = produce.hot_voice("", "zh", "fast", 1.3)
    assert v["tempo"] == 1.3 and v["instruct"] == produce.OLD_FAST_VOICE["instruct"]
    assert produce.hot_voice("", "zh", "keep", 1.1) == {**catalog.PRESET, "tempo": 1.1}
    assert produce.voice_speed({"voice_speed": "fast"}) == produce.HOT_SPEED     # 写错了：说一句，用默认
    assert "voice_speed" in capsys.readouterr().out


def test_unknown_value_falls_back_and_says_so(clean, capsys):
    assert produce.caption_style({"caption_style": "fancy"}) == "plain"
    assert produce.narration_pace({"narration_pace": "slow"}) == "fast"
    out = capsys.readouterr().out
    assert "fancy" in out and "slow" in out


def test_settings_are_documented():
    """新设置的名字写进了 SKILL.md 的设置表和 docs/script-schema.md，三种语言都有。"""
    from pages import ROOT, SKILL
    pages = [SKILL / "SKILL.md", SKILL / "zh" / "SKILL.zh.md", SKILL / "ja" / "SKILL.ja.md"]
    for p in pages:
        text = p.read_text("utf-8")
        for name in ("VF_CAPTION_STYLE", "VF_NARRATION_PACE", "VF_VOICE_SPEED", "caption_style", "narration_pace", "voice_speed"):
            assert name in text, (p.name, name)
    for p in (ROOT / "docs").rglob("script-schema.md"):
        text = p.read_text("utf-8")
        assert all(n in text for n in ("caption_style", "narration_pace", "voice_speed")), p


def test_skill_pages_state_defaults_not_account_rules():
    from pages import SKILL
    en = (SKILL / "SKILL.md").read_text("utf-8")
    assert "Fixed for the whole account" not in en and "## Defaults" in en
    assert "## The method" in en
    desc = re.search(r"^description: (.+)$", en, re.M).group(1)
    assert len(desc) < 1024 and "Read this when the user asks to make a video" not in desc
    assert "全账号" not in (SKILL / "zh" / "SKILL.zh.md").read_text("utf-8")
    assert "アカウント全体で固定" not in (SKILL / "ja" / "SKILL.ja.md").read_text("utf-8")


@pytest.fixture
def en(monkeypatch, tmp_path):
    monkeypatch.setenv("VF_UI_LANG", "en")
    monkeypatch.setattr(paths, "EPISODES", tmp_path)
    return tmp_path


@pytest.mark.parametrize("argv", [["cover", "nope"], ["shot", "nope"], ["facts", "nope"], ["mux", "nope"], ["qa", "nope"],
                                  ["publish", "nope"], ["plot", "nope", "fit"], ["music", "nope", "check"],
                                  ["asset", "grab", "nope", "https://example.org/a.jpg", "--name", "a"]])
def test_missing_episode_is_a_clean_error(en, capsys, argv):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert 'No episode "nope"' in err and "Traceback" not in err
    assert not (en / "nope").exists()                                        # 也没顺手留下空目录


def test_cover_with_folder_but_no_script(en, capsys):
    (en / "half").mkdir()
    with pytest.raises(SystemExit) as e:
        cli.main(["cover", "half"])
    assert e.value.code == 1 and "No script at" in capsys.readouterr().err
