"""英文界面走一遍分步命令：new → validate → scriptlint 打到终端的话是英文，发布包的主页小图用英文名。"""
import json
import re

import pytest

from vidfactory import cli, cover, paths, scriptlint

CJK = re.compile(r"[一-鿿]")


@pytest.fixture
def en(monkeypatch, tmp_path):
    monkeypatch.setenv("VF_UI_LANG", "en")
    monkeypatch.setattr(paths, "EPISODES", tmp_path)     # 新建、读剧本都在临时目录里
    return tmp_path


def test_scriptlint_warning_in_english(en):
    ep = en / "lint-x"
    ep.mkdir()
    (ep / "script.json").write_text(json.dumps({"lang": "en", "title": "Test", "lines": [
        {"id": "L01", "text": "The moon is slowly drifting away from us."},
        {"id": "L02", "text": "Every year it moves a little further."}]}), "utf-8")
    r = scriptlint.lint_script(ep)
    sr = [w for w in r["warns"] if w.startswith("stop_reason")]
    assert sr and "stop_reason is missing" in sr[0]
    # 结构名（docs/structures.md）和深度档（选题.json 的值）是数据，照原样列；提示本身是英文
    assert not CJK.search(sr[0])
    assert any(w.startswith("Length:") and "(analysis)" in w for w in r["warns"])
    assert not [w for w in r["warns"] + r["errs"] if CJK.search(re.sub(r"\(([^()]*)\)|\"[^\"]*\"", "", w))]


def test_validate_missing_script_in_english(en, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["validate", "no-such-episode"])
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert "No script at" in err and "./vf new no-such-episode" in err
    assert not CJK.search(err)


def test_new_placeholders_follow_ui_language(en, capsys):
    cli.main(["new", "demo-x", "--title", "Test"])
    raw = json.loads((en / "demo-x" / "script.json").read_text("utf-8"))
    assert raw["lang"] == "en"
    filled = [raw["stop_reason"], raw["structure"], raw["hero"], raw["main_claim"], raw["takeaway"],
              raw["lines"][0]["text"], raw["lines"][0]["on_screen"], raw["lines"][0]["visual_prompt"]]
    assert not [x for x in filled if CJK.search(x)]
    cli.main(["validate", "demo-x"])                       # 英文骨架本身是合法剧本
    # 占位话还在 = 没填：scriptlint 照样提醒
    warns = scriptlint.lint_script(en / "demo-x")["warns"]
    assert any(w.startswith("stop_reason is missing") for w in warns)
    assert any(w.startswith("hero is missing") for w in warns)
    assert not CJK.search(capsys.readouterr().err)


def test_new_placeholders_stay_chinese_for_zh(en, monkeypatch):
    monkeypatch.setenv("VF_UI_LANG", "zh")
    cli.main(["new", "demo-z", "--title", "测试"])
    raw = json.loads((en / "demo-z" / "script.json").read_text("utf-8"))
    assert raw["lang"] == "zh-CN" and raw["lines"][0]["text"] == "第一句旁白，二十字以内。"


def test_cover_thumb_name(en, monkeypatch):
    assert cover.thumb_name() == "cover_thumb.jpg"
    monkeypatch.setenv("VF_UI_LANG", "zh")
    assert cover.thumb_name() == "cover_主页小图.jpg"
    assert cover.find_thumb(en) is None
    (en / "cover_主页小图.jpg").write_bytes(b"x")          # 中文界面出的包，英文界面也认
    monkeypatch.setenv("VF_UI_LANG", "en")
    assert cover.find_thumb(en).name == "cover_主页小图.jpg"
    (en / "cover_thumb.jpg").write_bytes(b"x")
    assert cover.find_thumb(en).name == "cover_thumb.jpg"
