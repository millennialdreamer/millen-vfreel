from types import SimpleNamespace

from vidfactory import picture, timeline


def _ep(tmp_path, files):
    for f in files:
        p = tmp_path / "assets" / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x")
    return SimpleNamespace(dir=tmp_path)


def _L(text="", **v):
    return {"text": text, "visual": v}


def test_beds_follow_content(tmp_path):
    ep = _ep(tmp_path, ["news.jpg", "素材/图02.jpg", "shots/S1.png"])
    lines = [{"text": "开场", "visual": {"component": "newsphoto.NewsPhoto"}},
             _L("他被请走了", tpl="Balance"),                                     # 字为主 → 最近出现的照片
             _L("原帖这么写", tpl="Closeup", img="shots/S1.png", context="素材/图02.jpg"),  # 自己带大原件 → 网格
             _L("股价一路跌", tpl="Line"),                                         # 图表 → 网格
             _L("约一万名员工请愿", tpl="Slam", value="1万"),                       # 讲人数 → 小人
             _L("剧本自己写了", tpl="Quote", bed="people"),
             _L("写了一张不存在的图", tpl="Slam", bed="没有这张.jpg"),
             _L("押的是一个人", tpl="Slam", value="1"),                             # 「一个人」不是人数
             _L("拼贴墙自己铺满", tpl="Mosaic", imgs=["shots/S1.png"])]
    timeline._dress(ep, {"lines": lines})
    beds = [ln["visual"].get("bed") for ln in lines]
    assert beds[0] is None                       # 开场自己是满屏图
    assert beds[1] == "news.jpg"
    assert beds[2] == "grid" and beds[3] == "grid"
    assert beds[4] == "people"
    assert beds[5] == "people"                   # 剧本写了就听剧本的
    assert beds[6] in ("news.jpg", "素材/图02.jpg")   # 不存在的图 → 换成有的，免得渲染找不到图
    assert beds[7] in ("news.jpg", "素材/图02.jpg") and beds[7] != beds[6]   # 相邻两句不铺同一张
    assert beds[8] == "none"
    assert "shots/S1.png" not in beds            # 截图是字，不进铺底


def test_bed_takes_nearest_shown_photo_not_its_own(tmp_path):
    ep = _ep(tmp_path, ["news.jpg", "a.jpg", "b.jpg"])
    lines = [_L("一", tpl="Slam", img="a.jpg"), _L("二", tpl="Balance"), _L("三", tpl="Slam", context="b.jpg"), _L("四", tpl="Balance")]
    beds = picture.plan_beds(lines, tmp_path / "assets")
    assert beds[0] == "news.jpg"                 # 自己摆出来的 a.jpg 不再拿来铺底
    assert beds[1] == "a.jpg"                    # 接着上一句刚出现的那张
    assert beds[2] == "news.jpg" and beds[3] == "b.jpg"


def test_money_number_gets_bars(tmp_path):
    _ep(tmp_path, ["news.jpg"])
    beds = picture.plan_beds([_L("市值蒸发约1.16万亿美元", tpl="Slam", value="1.16", unit="万亿"), _L("一天又涨回三千亿美元", tpl="Slam", value="3000亿"),
                              _L("带着图的钱数", tpl="Slam", value="96万美元", img="news.jpg")], tmp_path / "assets")
    assert beds[0] == "bars" and beds[1] == "news.jpg"       # 讲钱 → 柱子；连着两句不重复
    assert beds[2] != "bars"                                  # 自己带图的不铺柱子


def test_beds_fall_back_to_grid_without_photos(tmp_path):
    ep = _ep(tmp_path, [])
    lines = [_L("一", tpl="Slam"), _L("二", tpl="Flow")]
    timeline._dress(ep, {"lines": lines})
    assert [ln["visual"]["bed"] for ln in lines] == ["grid", "grid"]


def test_one_photo_alternates_between_two_crops(tmp_path):
    _ep(tmp_path, ["news.jpg"])
    beds = picture.plan_beds([_L("一", tpl="Balance"), _L("二", tpl="Balance"), _L("三", tpl="Balance")], tmp_path / "assets")
    assert [beds[i] for i in range(3)] == ["news.jpg", "news.jpg#2", "news.jpg"]   # 同一张换裁法，不退成网格
    lines = [_L("一", tpl="Balance", bed="news.jpg#2"), _L("二", tpl="Balance")]
    assert picture.plan_beds(lines, tmp_path / "assets") == {1: "news.jpg"}          # 剧本写的 #2 也认


def _film():
    return [{"text": "董事会让他走了", "visual": {"component": "newsphoto.NewsPhoto"}},
            _L("据报道他违规", tpl="Quote", heat="cold", say="按规矩，他得走"),
            _L("这11天里，规则输给了谁？", tpl="Balance", heat="hot", say="规则输给了谁？"),
            _L("一万名员工请愿", tpl="Slam", heat="hot", value="1万"),
            _L("股价跌了", tpl="Line", heat="hot"),
            _L("董事会罚他，就等于罚公司自己。", tpl="Balance", heat="hot", say="罚他，就是罚公司"),
            _L("有人这么说", tpl="Quote", heat="hot", say="没有他不投"),
            _L("规则管得住普通人，管不住公司离不开的人。", tpl="Balance", heat="hot", say="管不住离不开的人"),
            _L("所以这次配了合规官", tpl="Closeup", heat="cold", say="新设合规官"),
            _L("管得住吗？", tpl="Mosaic", heat="cold")]


def test_bands_go_to_verdicts_not_by_index():
    lines = _film()
    bands = picture.plan_bands(lines, "按规则处罚他就等于处罚公司自己，规则管不住公司离不开的人")
    on = sorted(i for i, b in bands.items() if b)
    assert 5 in on and 7 in on                   # 下判断的两句
    assert 2 <= len(on) <= 4
    assert all(b - a >= 2 for a, b in zip(on, on[1:]))                  # 不相邻
    assert not any(bands.get(i) for i in (1, 8, 9))                     # 新闻段不压
    assert not bands.get(4) and not bands.get(3)                        # 没有主大字的图表、没写 sub 的数字不压
    assert 0 not in bands                                               # 开场不参与


def test_bands_respect_script(tmp_path):
    lines = _film()
    lines[6]["visual"]["band"] = True            # 剧本点名这一句
    lines[5]["visual"]["band"] = False
    bands = picture.plan_bands(lines, "")
    assert 6 not in bands and 5 not in bands     # 写了的不动
    assert not bands.get(7)                      # 紧挨着剧本点名那句的不再压
    ep = _ep(tmp_path, [])
    props = {"lines": lines, "mainClaim": "", "takeaway": ""}
    timeline._dress(ep, props)
    assert lines[6]["visual"]["band"] is True and lines[5]["visual"]["band"] is False
    assert all(isinstance(ln["visual"].get("band"), bool) for ln in lines[1:])   # 每句都写明，渲染不用再猜


def test_pictures_with_big_text_are_not_used_as_beds(tmp_path):
    import numpy as np
    from PIL import Image
    a = tmp_path / "assets"; a.mkdir()
    g = np.tile(np.linspace(40, 200, 320, dtype=np.float32), (320, 1))          # 平滑的照片
    Image.fromarray(g.astype("uint8")).save(a / "news.jpg", quality=92)
    t = np.full((320, 320), 20, np.uint8)                                        # 黑底白色大字：一行行硬边
    for y in range(30, 150, 30):
        t[y:y + 16, 20:300:12] = 250; t[y:y + 16, 24:304:12] = 250
    Image.fromarray(t).save(a / "海报.jpg", quality=92)
    assert picture.texty(a / "海报.jpg") and not picture.texty(a / "news.jpg")
    assert not picture.texty(a / "没有.jpg")                                       # 读不了就当不是
    lines = [_L("一", tpl="Slam", context="海报.jpg"), _L("二", tpl="Balance"), _L("三", tpl="Balance")]
    beds = picture.plan_beds(lines, a)
    assert "海报.jpg" not in beds.values()
    assert [beds[i] for i in range(3)] == ["news.jpg", "news.jpg#2", "news.jpg"]   # 只剩一张照片：两种裁法交替
    Image.fromarray(t).save(a / "news.jpg", quality=92)                           # 连新闻图自己也带大字：一张都不铺，全用网格
    assert set(picture.plan_beds([_L("一", tpl="Balance"), _L("二", tpl="Balance")], a).values()) == {"grid"}


def test_freeze_writes_the_plan_back_so_rework_keeps_other_lines(tmp_path):
    import json
    _ep(tmp_path, ["news.jpg", "a.jpg"])
    lines = _film()
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"base": "A", "main_claim": "罚他就等于罚公司", "lines": lines}, ensure_ascii=False), "utf-8")
    assert picture.freeze(script) > 0
    got = json.loads(script.read_text("utf-8"))["lines"]
    beds = [ln["visual"].get("bed") for ln in got]
    bands = [ln["visual"].get("band") for ln in got]
    assert all(b for b in beds[1:]) and all(isinstance(b, bool) for b in bands[1:])
    assert picture.freeze(script) == 0                         # 写过一次就都是剧本里写明的了
    # 返工：只改第 3 句（换了镜头、带了张新图、把它的 bed/band 删了），别的句子一个不变
    got[3]["visual"] = {"tpl": "Slam", "heat": "hot", "value": "1万", "img": "a.jpg", "sub": "所以才是关键"}
    script.write_text(json.dumps({"base": "A", "main_claim": "罚他就等于罚公司", "lines": got}, ensure_ascii=False), "utf-8")
    picture.freeze(script)
    again = json.loads(script.read_text("utf-8"))["lines"]
    assert [ln["visual"].get("bed") for i, ln in enumerate(again) if i != 3] == [b for i, b in enumerate(beds) if i != 3]
    assert [ln["visual"].get("band") for i, ln in enumerate(again) if i != 3] == [b for i, b in enumerate(bands) if i != 3]
    assert again[3]["visual"]["bed"] and isinstance(again[3]["visual"]["band"], bool)


def test_freeze_leaves_old_films_alone(tmp_path):
    import json
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"lines": _film()}, ensure_ascii=False), "utf-8")   # 没有 base = 旧剪贴本
    assert picture.freeze(script) == 0


def test_photo_notes_tell_the_reviewer_which_pictures_were_judged_texty(tmp_path):
    import numpy as np
    from PIL import Image
    a = tmp_path / "assets"; a.mkdir()
    t = np.full((320, 320), 20, np.uint8)
    for y in range(30, 150, 30):
        t[y:y + 16, 20:300:12] = 250; t[y:y + 16, 24:304:12] = 250
    Image.fromarray(t).save(a / "news.jpg", quality=92)
    Image.fromarray(np.tile(np.linspace(40, 200, 320, dtype=np.float32), (320, 1)).astype("uint8")).save(a / "好.jpg", quality=92)
    notes = picture.photo_notes([{"visual": {"component": "newsphoto.NewsPhoto"}}, _L("一", tpl="Slam", img="好.jpg")], a)
    assert len(notes) == 1 and "news.jpg" in notes[0] and "首帧" in notes[0]


def test_dress_writes_hits_for_the_camera(tmp_path):
    ep = _ep(tmp_path, [])
    lines = [dict(_L("开场", component="newsphoto.NewsPhoto"), speechFrames=90),
             dict(_L("一", tpl="Closeup", say="大字", note="章"), speechFrames=120), dict(_L("二", tpl="Bars"), speechFrames=120)]
    timeline._dress(ep, {"lines": lines, "fps": 30})
    assert "pre" not in lines[0]["visual"]                     # 满屏新闻原图第 0 帧本来就完整
    assert lines[1]["visual"]["hits"] == picture.hits(lines[1]["visual"], 4.0) == [1.2, 2.32]
    assert lines[2]["visual"]["hits"] == []                    # 没有东西砸：镜头不顶、声音不响


def test_first_line_starts_settled(tmp_path):
    # 12-04 闰秒例片：第 0 帧只有一个「2027」，说明和日期还没进场，看不出是什么新闻。第一句跳过进场，从第二拍站稳的那一刻开演。
    ep = _ep(tmp_path, [])
    lines = [dict(_L("2027", tpl="Slam", value="2027", sub="Leap second ends", stamp="From 20 May"), speechFrames=114),
             dict(_L("二", tpl="Slam", value="1", sub="说明", stamp="章"), speechFrames=114)]
    timeline._dress(ep, {"lines": lines, "fps": 30})
    pre = lines[0]["visual"]["pre"]
    assert pre == picture.lead_in(lines[0]["visual"], 3.8) == 1.8
    assert "pre" not in lines[1]["visual"]                     # 只有第一句
    whole = picture.hits({k: v for k, v in lines[0]["visual"].items() if k not in ("pre", "hits")}, 3.8)
    assert lines[0]["visual"]["hits"] == [round(t - pre, 2) for t in whole if t - pre >= 0]   # 说明已经在场不再顶，章照样后砸
    assert lines[0]["visual"]["hits"] and lines[0]["visual"]["hits"][0] < 1.0
    assert picture.lead_in({"tpl": "Slam"}, 2.0) == 1.0         # 短句：开演点不超过半句
    from pathlib import Path
    src = (Path(picture.__file__).parent / "visual/remotion/src/explain/collage.tsx").read_text("utf-8")
    assert "v.pre" in src                                      # 画面那边按同一个数拨钟


def test_two_element_shots_hold_second_element_for_long_sentences():
    # 11-29：对比、拼图只有两样东西，3.7 秒以上的句子里 1.5 秒就出完，后面两秒多没有新东西。长句子把第二样留到第三拍。
    short, long = 2.6, 3.9
    assert picture.hits({"tpl": "Compare"}, short) == [round(picture.beats(short)[0], 2)]
    assert picture.hits({"tpl": "Compare"}, long) == [round(picture.beats(long)[1], 2)]
    assert picture.hits({"tpl": "Mosaic"}, long) == [round(picture.beats(long)[1] - 0.15, 2)]
    assert picture.hits({"tpl": "Compare", "at": 1.2}, long) == [1.4]          # 剧本写死了时刻的照旧
    from pathlib import Path
    src = (Path(picture.__file__).parent / "visual/remotion/src/shots/parts.tsx").read_text("utf-8")
    assert f"export const LONG = {picture.LONG};" in src                       # 两边的门槛必须一样
