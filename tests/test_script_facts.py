import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vidfactory import facts
from vidfactory.schema import ScriptError, parse_script
from vidfactory.timeline import build_props


def _raw(**extra):
    raw = {
        "slug": "demo", "title": "演示", "lines": [
            {"id": "L01", "text": "没有数字的旧句子", "data": {"n": 1}},
        ],
    }
    raw.update(extra)
    return raw


def _episode(tmp_path: Path) -> SimpleNamespace:
    audio = tmp_path / "audio"
    audio.mkdir()
    (audio / "segments.json").write_text(json.dumps({
        "duration": 1.2,
        "segments": [{"id": "L01", "index": 0, "start": 0, "end": 1.2,
                      "speech": 0.8, "speech_end": 0.8}],
    }), encoding="utf-8")
    return SimpleNamespace(segments=audio / "segments.json", dir=tmp_path,
                           props=tmp_path / "visuals" / "props.json", slug="demo")


def test_old_script_props_bytes_are_unchanged(tmp_path):
    script = parse_script(_raw())
    ep = _episode(tmp_path)
    build_props(ep, script)
    expected = {
        "slug": "demo", "title": "演示", "theme": "ink", "lang": "zh-CN",
        "fps": 30, "width": 1080, "height": 1920, "durationInFrames": 36,
        "audioSrc": "episode/master.wav",
        "music": {"bpm": 100, "seed": 0, "bed_db": -16, "duck_db": -10,
                  "pause_lift_db": 3, "beatFrames": 18.0},
        "lines": [{
            "id": "L01", "index": 0, "text": "没有数字的旧句子",
            "onScreen": "没有数字的旧句子", "visualPrompt": "", "brollKeywords": [],
            "data": {"n": 1}, "from": 0, "durationInFrames": 36,
            "speechFrames": 24, "en": "", "emph": "", "silent": False,
            "beat": "", "emphAt": 0.0, "charAt": None, "sfx": [],
            "startSec": 0, "endSec": 1.2, "speechEndSec": 0.8,
        }],
    }
    assert ep.props.read_bytes() == (json.dumps(expected, ensure_ascii=False, indent=2) + "\n").encode()


def test_new_fields_are_validated_and_transparent_to_props(tmp_path):
    script = parse_script(_raw(
        column="为什么会这样", mechanisms=["M007"], main_claim="规则改变结果",
        takeaway="先找规则", sources=[{"id": "S1", "title": "报告", "url": "https://x.test"}],
        claims=[{"id": "C1", "text": "一个事实", "kind": "fact", "sources": ["S1"], "status": "verified"}],
        assets=[{"id": "A1", "path": "assets/a.jpg", "license": "CC0", "commercial": True}],
        lines=[{"id": "L01", "text": "2026 年的数字", "claims": ["C1"], "assets": ["A1"],
                "visual": {"type": "CausalChain", "nodes": ["规则", "结果"]}}],
    ))
    ep = _episode(tmp_path)
    props = build_props(ep, script)
    assert props["mainClaim"] == "规则改变结果"
    assert props["mechanisms"] == ["M007"]
    assert props["sources"][0]["id"] == "S1"
    assert props["claims"][0]["id"] == "C1"
    assert props["lines"][0]["claims"] == ["C1"]
    assert props["lines"][0]["assets"] == ["A1"]
    assert props["lines"][0]["visual"]["type"] == "CausalChain"


def test_new_field_references_and_visual_type_are_validated():
    with pytest.raises(ScriptError, match="不存在的 claim"):
        parse_script(_raw(lines=[{"id": "L01", "text": "一句话", "claims": ["C404"]}]))
    with pytest.raises(ScriptError, match="visual.type"):
        parse_script(_raw(lines=[{"id": "L01", "text": "一句话", "visual": {"type": ""}}]))


def test_facts_reports_each_error_and_number_warning():
    script = parse_script(_raw(
        claims=[
            {"id": "C1", "text": "未核验事实", "kind": "fact", "sources": [], "status": "unverified"},
        ],
        assets=[
            {"id": "A1", "path": "assets/no-license.jpg", "commercial": False},
            {"id": "A2", "path": "assets/no-commercial.jpg", "license": "CC-BY-4.0"},
        ],
        lines=[{"id": "L01", "text": "2026 年增长 12%"}],
    ))
    report = facts.check(script)
    assert any("status=unverified" in x for x in report["errors"])
    assert any("没有 sources" in x for x in report["errors"])
    assert any("A1: 资产没有 license" == x for x in report["errors"])
    assert any("A1: commercial 必须为 true" == x for x in report["errors"])
    assert any("A2: commercial 必须为 true" == x for x in report["errors"])
    assert report["warnings"] == ["L01: 旁白含阿拉伯数字或年份，但没有挂 claims"]


def test_facts_lists_claim_usage_and_writes_source_markdown(tmp_path):
    raw = _raw(
        sources=[{"id": "S1", "title": "年度报告", "url": "https://example.test", "org": "统计局"}],
        claims=[{"id": "C1", "text": "已核验", "kind": "fact", "sources": ["S1"], "status": "verified"}],
        lines=[{"id": "L01", "text": "2026 年已核验", "claims": ["C1"]}],
    )
    script = parse_script(raw)
    report = facts.check(script)
    assert report["errors"] == []
    assert report["warnings"] == []
    assert report["claims"] == [{"id": "C1", "status": "verified", "used_by": ["L01"]}]
    text = facts.sources_markdown(script)
    assert "[S1] 年度报告" in text and "https://example.test" in text
    script_path = tmp_path / "script.json"
    script_path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    report = facts.run(SimpleNamespace(script=script_path, slug="demo"), tmp_path / "dist")
    assert report["sources_path"].read_text(encoding="utf-8") == text


def test_shot_names_match_the_render_code_and_typos_are_flagged():
    """剧本里能写的镜头名以画面工程登记的为准；写错名字渲染时会悄悄退成纯文字，校验要提醒出来。"""
    import re
    from pathlib import Path
    from vidfactory import schema
    src = Path(__file__).resolve().parents[1] / "vidfactory/visual/remotion/src/shots"
    names = set()
    for f, var in (("shots.tsx", "SHOTS"), ("routes.tsx", "ROUTES"), ("routes2.tsx", "ROUTES2")):
        body = re.search(rf"export const {var}[^=]*=\s*\{{([^}}]*)\}}", (src / f).read_text("utf-8")).group(1)
        names |= {part.split(":")[0].strip() for part in body.split(",") if part.strip()}
    assert names | {"Opener"} == set(schema.SHOT_NAMES), names ^ (set(schema.SHOT_NAMES) - {"Opener"})
    line = lambda v: type("L", (), {"id": "L01", "text": "短句", "visual_prompt": "", "visual": v})()
    warn = lambda v: schema.warnings_for(type("S", (), {"lines": [line(v)]})())
    assert any("Salm" in w and "纯文字" in w for w in warn({"type": "Salm", "tpl": "Salm"}))
    assert any("按 tpl 画" in w for w in warn({"type": "Slam", "tpl": "Icon", "icon": "Cpu"}))
    assert any("newsphoto.NewsPhoto" in w for w in warn({"type": "NewsPhoto", "tpl": "NewsPhoto"}))
    assert warn({"type": "Slam", "tpl": "Slam", "value": "3"}) == [] and warn({"type": "Say", "say": "字"}) == []
    assert warn({"type": "NewsPhoto", "component": "newsphoto.NewsPhoto", "src": "news.jpg"}) == []


def test_warns_about_characters_the_bundled_serif_does_not_have():
    """随带的宋体只裁了最常用的 6763 个汉字（原版 24MB 不带）：稿子里有生僻字时要说出来，不然那个字悄悄换成别的字体。"""
    from pathlib import Path
    from vidfactory import schema
    mk = lambda text, visual: type("S", (), {"title": "标题", "lines": [type("L", (), {"id": "L01", "text": text, "on_screen": "", "visual_prompt": "x", "visual": visual})()]})()
    assert schema.warnings_for(mk("规则管得住普通人。", {"type": "Slam", "tpl": "Slam", "value": "3 倍"})) == []
    w = schema.warnings_for(mk("陶喆发了新歌。", {"type": "Slam", "tpl": "Slam", "value": "朱镕基"}))
    assert len(w) == 1 and "喆" in w[0] and "镕" in w[0] and "陶" not in w[0]
    cmap = pytest.importorskip("fontTools.ttLib").TTFont(str(Path(schema.__file__).parent / "visual/remotion/public/fonts/NotoSerifSC-GB.woff2")).getBestCmap()
    assert ord("喆") not in cmap and ord("陶") in cmap           # 提醒说的和字体里真有的对得上


def test_structure_docs_name_only_real_shots():
    """docs/structures.md（三种语言）推荐的镜头名必须都是真有的镜头：写了不存在的名字，照着写的剧本会被画成纯文字。"""
    import re
    from vidfactory import schema
    root = Path(__file__).resolve().parents[1]
    pages = [root / "docs/structures.md", root / "docs/zh/structures.md", root / "docs/ja/structures.md"]
    for page in pages:
        names = set(re.findall(r"`([A-Z][a-z]+(?:[A-Z][a-z]+)*)`", page.read_text("utf-8")))
        assert names, page
        assert names <= schema.SHOT_NAMES, (page.name, sorted(names - schema.SHOT_NAMES))


def test_new_skeleton_does_not_pass_the_fact_check_until_filled(tmp_path):
    """./vf new 的骨架是占位：主张没核过、来源是示例网址、素材文件不存在，facts 都要报出来，不能直接过。"""
    from vidfactory import schema
    raw = schema.skeleton("demo", "题")
    assert raw["claims"][0]["status"] == "unverified"
    assert raw["base"] and "theme" not in raw
    visual = raw["lines"][0]["visual"]
    assert visual["tpl"] in schema.SHOT_NAMES and visual["type"] == visual["tpl"]
    script = parse_script(raw)
    assert not [w for w in schema.warnings_for(script) if "tpl" in w]
    report = facts.check(script, tmp_path)
    assert any("status=unverified" in x for x in report["errors"])
    assert any(x.startswith("S1:") and "example.com" in x for x in report["errors"])
    assert any(x.startswith("A1:") and "assets/example.jpg" in x for x in report["errors"])


def test_facts_refuses_example_urls_and_missing_asset_files(tmp_path):
    raw = _raw(
        sources=[{"id": "S1", "title": "a", "url": "https://www.example.org/x"},
                 {"id": "S2", "title": "b", "url": "https://real.test/x"}],
        claims=[{"id": "C1", "text": "x", "kind": "fact", "sources": ["S1", "S2"], "status": "verified"}],
        assets=[{"id": "A1", "path": "assets/here.jpg", "license": "CC0", "commercial": True},
                {"id": "A2", "path": "assets/gone.jpg", "license": "CC0", "commercial": True}],
    )
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "here.jpg").write_bytes(b"x")
    report = facts.check(parse_script(raw), tmp_path)
    assert [x for x in report["errors"] if x.startswith("S")] == [x for x in report["errors"] if x.startswith("S1:")] != []
    assert [x.split(":")[0] for x in report["errors"] if x.startswith("A")] == ["A2"]
    assert not [x for x in facts.check(parse_script(raw))["errors"] if x.startswith("A")]   # 不给目录就不查文件在不在
