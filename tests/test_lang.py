"""一条片说哪种语言（script.json 顶层的 lang）：声音、字数上限、提醒都跟着走。"""
import json

import pytest

from vidfactory import lang, schema
from vidfactory.hot import produce
from vidfactory.tts import catalog, qwen3, qwen3_clone
from vidfactory.util import StageError


def test_lang_codes_fold_to_three():
    assert [lang.code(x) for x in ("zh-CN", "zh", "", None, "en", "en-US", "EN_us", "ja", "ja-JP", "fr")] == \
           ["zh", "zh", "zh", "zh", "en", "en", "en", "ja", "ja", "zh"]
    assert lang.of({"lang": "ja-JP"}) == "ja" and lang.of({}) == "zh"
    assert lang.max_chars(40, "zh") == 40 and lang.max_chars(40, "en") > 100 > lang.max_chars(40, "ja") > 40


@pytest.fixture
def clean(tmp_path, monkeypatch):
    """一台没选过音色、没有本机复刻声音的机器。"""
    monkeypatch.delenv("VF_VOICE", raising=False)
    monkeypatch.setattr(catalog, "PICK_FILE", tmp_path / "voice.txt")
    monkeypatch.setattr(qwen3_clone, "VOICES", tmp_path / "voices")
    return tmp_path


def test_english_and_japanese_films_get_a_voice_that_speaks_the_language(clean, monkeypatch):
    monkeypatch.setattr(qwen3, "ready", lambda: "")                       # 本机开源模型装了
    v, r = produce.hot_voice_report("", "en")
    assert v["provider"] == "qwen3" and v["speaker"] == "ryan" and v["lang"] == "en" and v["onepass"] is False
    assert v["instruct"] == lang.INSTRUCT["en"] and "英文" in r["实际"] and not r["退回原因"]
    v, r = produce.hot_voice_report("", "ja-JP")
    assert v["speaker"] == "ono_anna" and v["lang"] == "ja" and "日文" in r["实际"]
    assert produce.hot_voice("aiden", "en")["speaker"] == "aiden"          # 点名的预置音色照用
    # 这台机器的默认是一个中文的本机声音：英文片不拿它读，改用英文默认，并说清原因
    (clean / "voices" / "新闻播音腔").mkdir(parents=True)
    (clean / "voices" / "新闻播音腔" / "ref.wav").write_bytes(b"x")
    v, r = produce.hot_voice_report("新闻播音腔", "en")
    assert v["speaker"] == "ryan" and "中文音色" in r["退回原因"]
    assert produce.hot_voice("", "zh")["provider"] == "qwen3_clone"        # 中文片不受影响


def test_without_the_local_model_foreign_films_use_the_system_voice_of_that_language(clean, monkeypatch):
    monkeypatch.setattr(qwen3, "ready", lambda: "找不到模型")
    monkeypatch.setattr(catalog.shutil, "which", lambda name: "/usr/bin/say")
    v, r = catalog.auto_voice(lang="ja")
    assert v == {"provider": "say", "voice": "Kyoko", "espeak": "ja", "rate": 210, "lang": "ja"} and "setup-voice.sh" in r["退回原因"]
    assert catalog.auto_voice(lang="en")[0]["voice"] == "Samantha"
    monkeypatch.setattr(catalog.shutil, "which", lambda name: None)
    with pytest.raises(StageError, match="三条路"):
        catalog.auto_voice(lang="en")


def _script(lang_code: str, text: str, on_screen: str = "") -> dict:
    raw = schema.skeleton("t", "题")
    raw["lang"] = lang_code
    raw["lines"] = [{**raw["lines"][0], "text": text, "on_screen": on_screen, "visual_prompt": "x"}]
    return raw


def test_line_length_limits_follow_the_language():
    en = "Self-attention lets each word read the whole sentence, then weighs what matters."     # 80 个字符，约 5 秒
    assert schema.parse_script(_script("en", en)).lines[0].text == en
    with pytest.raises(schema.ScriptError, match="上限"):
        schema.parse_script(_script("zh-CN", en))
    ja = "月はいつも同じ顔。なのにNASAは、自転していると言う。"
    s = schema.parse_script(_script("ja", ja))
    assert not [w for w in schema.warnings_for(s) if "建议拆句" in w]
    assert [w for w in schema.warnings_for(schema.parse_script(_script("zh-CN", ja))) if "建议拆句" in w]


def test_rare_character_warning_is_only_for_chinese_films():
    """生僻字提醒说的是随带的中文宋体子集；日文片的字走系统的日文字体，不该报。"""
    assert not [w for w in schema.warnings_for(schema.parse_script(_script("ja", "この字を画面に出す。", "喆"))) if "宋体" in w]
    assert [w for w in schema.warnings_for(schema.parse_script(_script("zh-CN", "这个字要上屏。", "喆"))) if "宋体" in w]


def test_fast_voice_writes_language_voice_into_the_script(clean, monkeypatch):
    monkeypatch.setattr(qwen3, "ready", lambda: "")
    p = clean / "script.json"
    p.write_text(json.dumps({"lang": "ja", "lines": [{"id": "L01", "text": "月はいつも同じ顔。"}]}, ensure_ascii=False), "utf-8")
    produce.fast_voice(p)
    d = json.loads(p.read_text("utf-8"))
    assert d["voice"]["speaker"] == "ono_anna" and d["voice"]["lang"] == "ja" and d["lines"][0]["pause_after"] > 0.12
