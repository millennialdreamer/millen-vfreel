from pathlib import Path

from vidfactory import cover


def _assets(tmp_path, *names):
    a = tmp_path / "assets"
    for n in names:
        (a / n).parent.mkdir(parents=True, exist_ok=True)
        (a / n).write_bytes(b"x")
    a.mkdir(exist_ok=True)
    return a


def test_kind_follows_the_material(tmp_path):
    a = _assets(tmp_path, "news.jpg", "他.jpg", "shots/T1_字.png")
    k = lambda c: cover.plan({"base": "A", "title": "标题", "cover": c}, a)["kind"]
    assert k({"img": "news.jpg", "img2": "他.jpg", "lines": ["甲", "乙"]}) == "versus"
    assert k({"img": "news.jpg", "big": "7000亿", "lines": ["甲"]}) == "face"          # 有清楚的照片先用照片
    assert k({"shot": "shots/T1_字.png", "big": "31%", "lines": ["甲"]}) == "post"
    assert k({"big": "31%", "lines": ["甲"]}) == "number"
    assert k({"kind": "number", "big": "31%", "img": "news.jpg", "lines": ["甲"]}) == "number"   # 剧本点名了就听剧本的
    assert k({"kind": "versus", "img": "news.jpg", "lines": ["甲"]}) == "face"         # 点名的主体缺图 → 退到手里有的
    assert k({"img": "没有.jpg", "lines": ["甲"], "big": "3倍"}) == "number"            # 写了不存在的图：去掉，不让渲染失败


def test_no_photo_no_number_falls_back_to_word_or_news(tmp_path):
    assert cover.plan({"base": "B", "cover": {"lines": ["规则", "输给了谁"]}}, _assets(tmp_path))["kind"] == "word"
    p = cover.plan({"base": "B", "cover": {"lines": ["规则", "输给了谁"]}}, _assets(tmp_path, "news.jpg"))
    assert p["kind"] == "face" and p["img"] == "news.jpg"                              # 什么图都没写但有新闻图：用它


def test_missing_cover_is_built_from_the_opening_line(tmp_path):
    script = {"base": "A", "title": "英伟达为什么反悔", "lines": [{"text": "…", "visual": {"component": "newsphoto.NewsPhoto", "headline": "走了11天，又被请回来"}}]}
    p = cover.plan(script, _assets(tmp_path, "news.jpg"))
    assert p["lines"] == ["走了11天", "又被请回来"] and p["kind"] == "face" and p["base"] == "A"
    assert any("没写 cover" in x for x in cover.check(script, _assets(tmp_path, "news.jpg")))


def test_number_cover_gets_a_bed_by_content(tmp_path):
    a = _assets(tmp_path)
    assert cover.plan({"base": "E", "cover": {"big": "7000亿", "lines": ["一句话", "值这么多？"]}}, a)["bed"] == "bars"
    assert cover.plan({"base": "A", "cover": {"big": "20万+", "lines": ["二十万人签名", "请他回来"]}}, a)["bed"] == "people"
    assert cover.plan({"base": "B", "cover": {"big": "31%", "lines": ["一天", "涨回来"]}}, a)["bed"] == "grid"


def _script(title, lines, **cov):
    return {"base": "A", "title": title, "cover": {"lines": lines, **cov},
            "lines": [{"text": "他回来那天，股价一天涨了31%。"}, {"text": "英伟达董事会让黄仁勋走了，11天后又请他回来。"}], "claims": [{"text": "市值蒸发约1.16万亿美元"}]}


def test_cover_and_title_must_complement_not_repeat(tmp_path):
    a = _assets(tmp_path, "news.jpg")
    bad = cover.check(_script("黄仁勋走了11天，又被请回来", ["走了11天", "又被请回来"], img="news.jpg", kicker="英伟达"), a)
    assert any("同一句话" in x for x in bad) and any("没有主体名" in x for x in bad)
    good = cover.check(_script("英伟达董事会按规矩让黄仁勋走人，为什么又反悔？", ["走了11天", "又请回来"], img="news.jpg", kicker="英伟达"), a)
    assert good == []


def test_cover_checks_length_hype_and_numbers(tmp_path):
    a = _assets(tmp_path)
    c = lambda **kw: cover.check(_script("英伟达为什么又反悔？", **kw), a)
    assert any("超过 8" in x for x in c(lines=["董事会按规矩开除了黄仁勋", "又请回来"]))
    assert any("两行" in x for x in c(lines=["一", "二", "三"]))
    assert any("夸张词" in x for x in c(lines=["股价暴跌", "谁的错"]))
    assert any("找不到" in x for x in c(lines=["一天", "涨回来"], big="45%"))
    assert not any("找不到" in x for x in c(lines=["一天", "涨回来"], big="31%"))        # 片里有这个数
    assert not any("找不到" in x for x in c(lines=["蒸发", "谁买单"], big="1.16万亿"))  # claims 里有
    assert any("太长" in x for x in cover.check(_script("英伟达" + "很长" * 20, ["走了", "又回"]), a))
    assert any("小标" in x for x in c(lines=["走了", "又回"], kicker="英伟达董事会和黄仁勋"))


def test_cover_photo_with_big_text_is_flagged(tmp_path):
    import numpy as np
    from PIL import Image
    a = tmp_path / "assets"; a.mkdir()
    t = np.full((320, 320), 20, np.uint8)
    for y in range(30, 150, 30):
        t[y:y + 16, 20:300:12] = 250; t[y:y + 16, 24:304:12] = 250
    Image.fromarray(t).save(a / "海报.jpg", quality=92)
    Image.fromarray(t).save(a / "news.jpg", quality=92)
    assert any("自己带大字" in x for x in cover.check(_script("英伟达为什么又反悔？", ["走了", "又回"], img="海报.jpg"), a))
    assert cover.plan({"base": "A", "cover": {"lines": ["走了", "又回"]}}, a)["kind"] == "word"   # 新闻图带大字：不拿来自动当封面
