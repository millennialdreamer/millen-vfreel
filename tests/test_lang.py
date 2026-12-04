"""一条片说哪种语言（script.json 顶层的 lang）：声音、字数上限、提醒都跟着走。"""
from pages import zh_page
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
    monkeypatch.setattr(catalog, "local_default", lambda: "")      # 这台机器的 local.env 里写的默认声音不算数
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
    monkeypatch.setattr(catalog, "local_default", lambda: "my-voice")
    (clean / "voices" / "my-voice").mkdir(parents=True)
    (clean / "voices" / "my-voice" / "ref.wav").write_bytes(b"x")
    v, r = produce.hot_voice_report("my-voice", "en")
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


# ---------------- 语言包：每种语言的规则一处定义 ----------------
import dataclasses
from pathlib import Path

from vidfactory import scriptlint

ROOT = Path(__file__).resolve().parent.parent


def test_every_language_pack_is_complete():
    assert set(lang.PACKS) == set(lang.LANGS)
    for code, p in lang.PACKS.items():
        assert p.code == code and p.name and p.qwen and p.asr and p.unit and p.say_max and p.caption
        assert len(p.say) == 3 and p.len_factor > 0 and p.min_cps > 0 and 0 < p.rate_floor < p.est_cps
        assert p.hook_question and p.hook_counter and p.hook_suspense and p.preachy, code
        assert p.echo in ("bigram", "word", "kanji")
        if code != "zh":
            assert p.speaker and p.instruct and not p.onepass      # 外语逐句合成、有默认说话人
    # 旧名字都是从语言包生成的，不是另一份
    assert lang.MIN_CPS["ja"] == lang.PACKS["ja"].min_cps and lang.SPEAKER["en"] == lang.PACKS["en"].speaker
    assert lang.pack({"lang": "ja-JP"}).code == "ja" and lang.pack("fr").code == "zh"


def test_pack_matches_the_remotion_side_and_the_skill_page():
    fonts = (ROOT / "vidfactory/visual/remotion/src/lib/fonts.ts").read_text("utf-8")
    for f in lang.PACKS["ja"].fonts:
        assert f in fonts, f"日文字体 {f} 在 fonts.ts 里找不到"
    page = zh_page("1-script.md").read_text("utf-8")
    for p in lang.PACKS.values():
        floor = f"{p.rate_floor:g}"
        assert floor in page and p.say_max in page, f"{p.name}的语速下限 {floor} 或大字上限 {p.say_max} 和 1-script.md 不一致"


def _ep(tmp_path, name, lines, code, **top):
    d = tmp_path / name
    d.mkdir()
    raw = {"lang": code, "title": top.pop("title", ""), "stop_reason": "x", "structure": "", "hero": top.pop("hero", ""),
           "lines": [{"id": f"L{i:02d}", "text": t} for i, t in enumerate(lines, 1)], **top}
    (d / "script.json").write_text(json.dumps(raw, ensure_ascii=False), "utf-8")
    return d


def test_japanese_hook_is_not_misread_as_flat(tmp_path):
    first = "月はいつも同じ顔。なのにNASAは、自転していると言う。"
    r = scriptlint.lint_script(_ep(tmp_path, "ja", [first, "月は一回転するあいだに、地球を一周する。", "だから月の顔は、ずっと同じに見える。"], "ja"))
    assert not [w for w in r["warns"] if "平铺陈述" in w]
    assert not [w for w in r["warns"] if "没回扣" in w]          # 结尾的「月」「顔」回扣了第一句
    flat = scriptlint.lint_script(_ep(tmp_path, "ja2", ["月は地球の衛星である。", "月は地球の衛星である。"], "ja"))
    assert [w for w in flat["warns"] if "平铺陈述" in w]


def test_english_and_japanese_preachy_endings_are_caught(tmp_path):
    en = scriptlint.lint_script(_ep(tmp_path, "en", ["Why does the moon never turn away?", "Remember: you should always check the source."], "en"))
    assert [e for e in en["errs"] if "说教" in e]
    ok = scriptlint.lint_script(_ep(tmp_path, "en2", ["Why does the moon never turn away?", "So which side of the moon have you never seen?"], "en"))
    assert not ok["errs"]
    ja = scriptlint.lint_script(_ep(tmp_path, "ja3", ["なぜ月はいつも同じ顔なのか。", "だから、情報は自分で確かめるべきだ。"], "ja"))
    assert [e for e in ja["errs"] if "说教" in e]


def test_a_language_without_word_lists_says_unchecked(tmp_path, monkeypatch):
    bare = dataclasses.replace(lang.PACKS["en"], hook_question=(), hook_counter=(), hook_suspense=(), preachy=())
    monkeypatch.setitem(lang.PACKS, "en", bare)
    r = scriptlint.lint_script(_ep(tmp_path, "en", ["The moon spins.", "Remember to check."], "en"))
    assert not r["errs"]                                           # 没词表不能说它没毛病……
    assert any("钩子这项没查" in w for w in r["warns"]) and any("结尾说教这项没查" in w for w in r["warns"])   # ……要明说没查


def test_chinese_lint_is_unchanged(tmp_path):
    r = scriptlint.lint_script(_ep(tmp_path, "zh", ["这家公司去年赚了多少？", "说到底，还是要看现金流。"], "zh-CN"))
    assert [e for e in r["errs"] if "说到底" in e]
    flat = scriptlint.lint_script(_ep(tmp_path, "zh2", ["这家公司发布了年报。", "年报里写着营收。"], "zh-CN"))
    assert [w for w in flat["warns"] if "平铺陈述" in w]


def test_script_must_be_in_the_language_the_topic_asked_for(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce.notify, "banner", lambda *a: True)
    monkeypatch.setattr(produce, "fast_voice", lambda p: None)
    monkeypatch.setattr(produce, "plain_caps", lambda p: None)
    monkeypatch.setattr(produce, "fetch_material", lambda *a, **k: 0)
    prompts = []

    def vf(*a, **k):
        if a[0] == "new":
            (tmp_path / "episodes" / a[1]).mkdir(parents=True, exist_ok=True)
            (tmp_path / "episodes" / a[1] / "script.json").write_text('{"lines": []}', "utf-8")
        return True, ""

    def codex(task, prompt, ep):
        prompts.append(prompt)
        lang_written = "ja" if len(prompts) > 1 else "zh-CN"       # 第一版写成了中文，第二版改对
        (ep / "script.json").write_text(json.dumps({"lang": lang_written, "lines": []}), "utf-8")
        return True, "ok"

    monkeypatch.setattr(produce, "_vf", vf)
    monkeypatch.setattr(produce, "_codex", codex)
    t = {"id": "t_moon", "title": "月", "lang": "ja", "insight": {"角度": [{"观众问题": "q"}]}}
    job = produce.Job(t, None)
    ok, _ = job.step_剧本()
    assert ok and len(prompts) == 2
    assert "lang" in prompts[0] and "日文" in prompts[1] and '"lang": "ja"' in prompts[1]


def test_script_length_is_estimated_per_language_against_the_depth(tmp_path):
    page = zh_page("1-script.md").read_text("utf-8")
    for depth, (lo, hi) in scriptlint.DEPTH_SECS.items():
        assert f"{depth} {lo}–{hi} 秒" in page                     # 页上的深度档和程序是同一组数
    long_ja = ["なぜ月はいつも同じ顔なのか。" + "月は地球のまわりを回りながら、同じ速さで自分も回っている。" * 2] * 12
    d = _ep(tmp_path, "ja_long", long_ja, "ja")
    (d / "选题.json").write_text(json.dumps({"深度": "快讯"}, ensure_ascii=False), "utf-8")
    assert [w for w in scriptlint.lint_script(d)["warns"] if w.startswith("时长") and "删句" in w]
    short_en = ["Why does the moon never turn away?", "Because it spins once per orbit. So which side have you never seen?"]
    d = _ep(tmp_path, "en_short", short_en, "en")
    assert [w for w in scriptlint.lint_script(d)["warns"] if w.startswith("时长") and "补一步" in w]   # 没写深度按「分析」


def test_japanese_latin_letters_must_be_spelled_out_for_the_voice(tmp_path):
    d = _ep(tmp_path, "ja_jaxa", ["なぜJAXAがキャベツを？", "JAXAの実験は続く。"], "ja")
    warns = [w for w in scriptlint.lint_script(d)["warns"] if "读错" in w]
    assert warns and "L01「JAXA」" in warns[0] and "ジャクサ" in warns[0]
    raw = json.loads((d / "script.json").read_text("utf-8"))
    for l in raw["lines"]:
        l["tts_text"] = l["text"].replace("JAXA", "ジャクサ")
    (d / "script.json").write_text(json.dumps(raw, ensure_ascii=False), "utf-8")
    assert not [w for w in scriptlint.lint_script(d)["warns"] if "读错" in w]
    assert not lang.PACKS["en"].spell_out and not lang.PACKS["zh"].spell_out      # 英文、中文不查这项


def test_free_listening_lists_lines_a_person_should_hear():
    lines = [{"id": "L01", "text": "なぜJAXAが？", "tts_text": "なぜジャクサが？"},
             {"id": "L02", "text": "とれる時期は献立や関連商品の広告で売り込む。減る時期は広告を調整する。"},
             {"id": "L03", "text": "献立を提案する。"}]
    # L02 是全自动日文片里真读错的一句（実測：献立→片手、減る→昼）
    heard = {"L01": "なぜジャクサが", "L02": "撮れる時期は片手や関連商品の広告で揺り込む昼時期は広告を調整する", "L03": "献立を提案する"}
    out = lang.listen_list(lines, heard, "ja")
    assert [x["句"] for x in out] == ["L02"] and "昼時期" in out[0]["不带提示听到"]
    assert lang.listen_list(lines, heard, "en") == []                              # 英文本来就不带提示听写
