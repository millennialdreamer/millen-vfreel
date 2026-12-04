import pytest
from pages import either, zh_page
import json

from vidfactory.hot import produce

needs_cloud = pytest.mark.skipif(produce.sync is None, reason="这个版本不带云端选题工作台")


def topic(choice=None, usable=(False, True)):
    return {"id": "t_ab-12", "title": "题", "angle_choice": choice,
            "insight": {"角度": [{"可用": u, "观众问题": f"问{i}"} for i, u in enumerate(usable, 1)]}}


def test_pick_angle_prefers_human_choice_then_first_usable():
    assert produce.pick_angle(topic(1))[0] == 1
    assert produce.pick_angle(topic())[0] == 2
    assert produce.pick_angle(topic(usable=(False, False)))[0] == 1


def test_slug_is_short_and_safe():
    s = produce.slug_for("t_d5a5117f-09ec-41c9", now=1795390000)
    assert s.startswith("hot") and s.endswith("-d5a5117f")


class FakeCloud:
    def __init__(self, marked=()):
        self.posts, self.marked = [], list(marked)

    def _request(self, path, payload=None):
        if payload is None:
            return {"topics": self.marked}
        self.posts.append(payload)


SEEN: list = []   # 每轮看片拿到的句子名单（None＝整片）


def clean_review(tmp_path, monkeypatch, rounds=None):
    """看片：rounds 给每轮挑出的毛病列表，用完后都算干净。"""
    rounds = list(rounds or [])
    def frames(self, rnd, only=None):
        SEEN.append(only)
        d = tmp_path / "shots" / str(rnd)
        d.mkdir(parents=True, exist_ok=True)
        return d
    def claude(task, prompt, cwd, shell=True):
        (cwd / "自审.json").write_text(json.dumps({"问题": rounds.pop(0) if rounds else []}, ensure_ascii=False), "utf-8")
        return True, "ok"
    monkeypatch.setattr(produce.Job, "review_frames", frames)
    monkeypatch.setattr(produce, "_claude", claude)


def test_job_runs_all_steps_resumes_and_reports(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce.notify, "banner", lambda *a: True)
    calls = []
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (calls.append(a[0]), (True, ""))[1])
    monkeypatch.setattr(produce, "_run", lambda cmd: (True, ""))
    monkeypatch.setattr(produce, "music_gen", lambda slug: (True, ""))
    monkeypatch.setattr(produce, "_codex", lambda *a: (calls.append("codex"), (True, "ok"))[1])
    clean_review(tmp_path, monkeypatch)
    cloud = FakeCloud()
    job = produce.Job(topic(), cloud)
    assert job.run() == "待你看"
    assert calls == ["new", "codex", "validate", "facts", "scriptlint", "tts", "scaffold", "codex", "visuals", "mux", "qa", "publish"]
    assert "自审 2 轮挑不出毛病" in cloud.posts[-1]["note"]
    assert cloud.posts[-1]["state"] == "待你看" and cloud.posts[0]["stage"] == "剧本"
    state = json.loads((tmp_path / "t_ab-12" / "状态.json").read_text("utf-8"))
    assert state["完成"] == produce.STEPS and state["角度"] == 2


def test_job_stops_at_failed_step_and_retries_once(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce.notify, "banner", lambda *a: True)
    prompts = []
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (a[0] != "facts", "未核实事实 C3"))
    monkeypatch.setattr(produce, "_run", lambda cmd: (True, ""))
    monkeypatch.setattr(produce, "music_gen", lambda slug: (True, ""))
    monkeypatch.setattr(produce, "_codex", lambda tid, prompt, w: (prompts.append(prompt), (True, ""))[1])
    cloud = FakeCloud()
    assert produce.Job(topic(), cloud).run() == "卡住"
    assert len(prompts) == 2 and "未核实事实 C3" in prompts[1]
    assert cloud.posts[-1]["state"] == "卡住" and cloud.posts[-1]["stage"] == "剧本"


def test_pending_skips_finished_and_non_todo(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    (tmp_path / "t_done").mkdir()
    (tmp_path / "t_done" / "状态.json").write_text(json.dumps({"状态": "待你看"}), "utf-8")
    cloud = FakeCloud([{"id": "t_done", "mark": "要做", "updated": "1"}, {"id": "t_wait", "mark": "待定", "updated": "2"},
                       {"id": "t_new", "mark": "要做", "updated": "3"}])
    assert produce.pending(cloud) == ["t_new"]


def test_pending_retries_jobs_stuck_only_on_missing_disk(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    (tmp_path / "t_disk").mkdir()
    (tmp_path / "t_disk" / "状态.json").write_text(json.dumps({"状态": "卡住", "说明": "找不到 /mnt/models/qwen3-tts（外置 SSD 没插？）"}), "utf-8")
    assert produce.pending(FakeCloud([{"id": "t_disk", "mark": "要做", "updated": "1"}])) == ["t_disk"]


def test_codex_routes_to_local_claude_by_default(tmp_path, monkeypatch):
    seen = {}
    class P: returncode, stdout, stderr = 0, "写好了", ""
    def fake_run(cmd, **kw):
        seen.update(cmd=cmd, cwd=kw["cwd"]); return P()
    monkeypatch.setattr(produce, "AGENT", "claude")
    monkeypatch.setattr(produce.local, "claude_bin", lambda: "claude")      # 测试机上不一定装了 claude（线上持续集成就没装）
    monkeypatch.setattr(produce.subprocess, "run", fake_run)
    assert produce._codex("x", "写剧本", tmp_path) == (True, "写好了")
    assert seen["cwd"] == tmp_path and "-p" in seen["cmd"] and "acceptEdits" in seen["cmd"]
    assert "--dangerously-skip-permissions" not in seen["cmd"] and "--add-dir" not in seen["cmd"] and "Bash(./vf:*)" not in seen["cmd"]


def test_fast_voice_sets_quick_narration(tmp_path, monkeypatch):
    from vidfactory.tts import catalog
    monkeypatch.delenv("VF_VOICE", raising=False)
    monkeypatch.setattr(catalog, "PICK_FILE", tmp_path / "voice.txt")     # 这台机器自己选了哪个音色，不该影响这条测试
    monkeypatch.setattr(catalog, "local_default", lambda: "my-voice")    # local.env 里 VF_LOCAL_VOICE 写的本机声音
    f = tmp_path / "script.json"
    f.write_text(json.dumps({"voice": {"provider": "qwen3", "speaker": "ryan"}, "lines": [
        {"id": "L01", "text": "特朗普签了新令，"}, {"id": "L02", "text": "承包商得先报白宫。"}, {"id": "T", "text": "", "silent": True}]}, ensure_ascii=False))
    from vidfactory.tts import qwen3, qwen3_clone
    monkeypatch.setattr(qwen3, "ready", lambda: "")       # 当作装了本机配音模型
    voices = tmp_path / "voices"
    qwen3_clone_voices = qwen3_clone.VOICES
    try:
        qwen3_clone.VOICES = voices                     # 外置盘里还没有学好的声音：退回老办法，片子照出
        produce.fast_voice(f)
        d = json.loads(f.read_text("utf-8"))
        assert d["voice"]["provider"] == "qwen3" and d["voice"]["tempo"] == 1.15 and "口播" in d["voice"]["instruct"]
        (voices / "my-voice").mkdir(parents=True)
        (voices / "my-voice" / "ref.wav").write_bytes(b"x")
        produce.fast_voice(f)                           # 学好的固定声音在：用它，不再拉快
        d = json.loads(f.read_text("utf-8"))
        assert d["voice"] == {"provider": "qwen3_clone", "name": "my-voice"}
    finally:
        qwen3_clone.VOICES = qwen3_clone_voices
    assert [l.get("pause_after") for l in d["lines"]] == [0.06, 0.12, None]
    assert d["music"]["pace"]["payoff"] == 1.0
    produce.fast_voice(tmp_path / "missing.json")


def test_script_prompt_reads_script_page_only_no_base():
    # 剧本那步只读 1-script.md，不选底座、不挑图；四段结构写在技能页里
    p = produce.script_prompt("s", 1)
    assert any(n in p for n in either("1-script.md")) and "不写顶层 base" in p
    assert not any(n in p for n in either("3-base.md") + either("2-material.md"))
    page = zh_page("1-script.md").read_text("utf-8")
    assert page.index("**新闻**") < page.index("**分析**") < page.index("**升华**") < page.index("**回到新闻**")


@needs_cloud
def test_falls_back_to_saved_topic_when_cloud_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    monkeypatch.setattr(produce, "voice_gate", lambda: "")
    saved = tmp_path / "episodes" / "hot1122-ab12" / "选题.json"
    saved.parent.mkdir(parents=True)
    saved.write_text(json.dumps({"id": "t_ab12", "title": "本机题", "insight": {"角度": [{"可用": True, "观众问题": "问？"}]}}, ensure_ascii=False))

    class Cloud:
        def __init__(self, *a): pass
        def topic(self, _):
            raise produce.sync.SyncError("GET 请求失败（HTTP 500）")
    monkeypatch.setattr(produce.sync, "Cloud", Cloud)
    assert "会做：本机题" in produce.produce("t_ab12", dry_run=True)


@needs_cloud
def test_local_queue_when_cloud_list_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    monkeypatch.setattr(produce, "voice_gate", lambda: "")
    for tid in ["t_done01", "t_todo01"]:
        (tmp_path / "hot" / "成片" / tid).mkdir(parents=True)
        saved = tmp_path / "episodes" / f"hot1123-{tid[2:]}" / "选题.json"
        saved.parent.mkdir(parents=True)
        saved.write_text(json.dumps({"id": tid, "title": "题" + tid, "insight": {"角度": [{"可用": True, "观众问题": "问？"}]}}, ensure_ascii=False))
    (tmp_path / "hot" / "成片" / "t_done01" / "状态.json").write_text(json.dumps({"状态": "待你看"}), "utf-8")

    class Cloud:
        def __init__(self, *a): pass
        def _request(self, _):
            raise produce.sync.SyncError("GET 请求失败（HTTP 500）")
        def topic(self, _):
            raise produce.sync.SyncError("GET 请求失败（HTTP 500）")
    monkeypatch.setattr(produce.sync, "Cloud", Cloud)
    assert "会做：题t_todo01" in produce.produce(dry_run=True)


def test_tts_retries_with_new_seed_when_cut_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    ep = tmp_path / "episodes" / "hot1123-ab12"
    ep.mkdir(parents=True)
    (ep / "script.json").write_text(json.dumps({"voice": {"provider": "qwen3"}, "lines": []}), "utf-8")
    calls = []
    def fake(*args, **kw):
        calls.append(json.loads((ep / "script.json").read_text("utf-8"))["voice"].get("seed"))
        return (len(calls) == 2, "" if len(calls) == 2 else "ValueError: onepass 第 11 句附近没有可用的词边界")
    monkeypatch.setattr(produce, "_vf", fake)
    job = produce.Job({"id": "t_ab12", "title": "题"}, None)
    job.slug = "hot1123-ab12"
    assert job.step_配音()[0] is True
    assert calls == [None, 59]


def test_review_loop_fixes_until_clean(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce.notify, "banner", lambda *a: True)
    calls, prompts = [], []
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (calls.append(a[0]), (True, ""))[1])
    monkeypatch.setattr(produce, "_codex", lambda tid, prompt, w: (prompts.append(prompt), (True, "ok"))[1])
    clean_review(tmp_path, monkeypatch, [[{"句": "L07", "毛病": "几乎空屏", "改法": "做大字卡"}]])
    job = produce.Job(topic(), FakeCloud())
    job.state["完成"] = ["剧本", "配音", "画面", "出片"]
    assert job.run() == "待你看"
    assert "L07：几乎空屏" in prompts[-1] and calls == ["visuals", "mux", "qa", "publish"]
    assert [r["问题数"] for r in sorted(job.state["自审"], key=lambda r: r["轮"])] == [1, 0, 0]


def test_review_loop_reports_leftovers_after_max_rounds(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce.notify, "banner", lambda *a: True)
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (True, ""))
    monkeypatch.setattr(produce, "_codex", lambda *a: (True, "ok"))
    bad = [{"句": "L03", "毛病": "字太小"}]
    clean_review(tmp_path, monkeypatch, [bad] * produce.REVIEW_ROUNDS)
    cloud = FakeCloud()
    job = produce.Job(topic(), cloud)
    job.state["完成"] = ["剧本", "配音", "画面", "出片"]
    assert job.run() == "待你看"
    assert "还剩：L03：字太小" in cloud.posts[-1]["note"]


def test_plain_caps_and_collage_index(tmp_path):
    ep = tmp_path / "ep"; ep.mkdir()
    (ep / "script.json").write_text(json.dumps({"lines": [{"id": "L01", "en": "x", "cap": "full"}, {"id": "L02"}]}), "utf-8")
    produce.plain_caps(ep / "script.json")
    lines = json.loads((ep / "script.json").read_text("utf-8"))["lines"]
    assert all(x["cap"] == "plain" and x["en"] == "" for x in lines)
    scenes = tmp_path / "scenes"
    produce.write_collage_index(scenes, ep)
    src = (scenes / "index.tsx").read_text("utf-8")
    assert 'collageScenes(["L01", "L02"])' in src


def test_scene_prompt_material_then_base_then_shots():
    p = produce.scene_prompt("hot1126-x")
    assert "不写任何代码" in p and "text、tts_text、claims" in p
    at = lambda name: min(p.index(n) for n in either(name) if n in p)
    assert at("2-material.md") < at("3-base.md") < at("4-shots.md") < at("4b-cover.md")   # 封面最后做，和标题配成一对
    for page in ("2-material.md", "3-base.md", "4-shots.md", "6-review.md"):
        assert zh_page(page).exists() and any((produce.SKILL / n).exists() for n in either(page))


def test_fetch_material_drops_search_images_off_topic(tmp_path, monkeypatch):
    # 11-29 实测：搜「San Francisco federal courthouse」回来的是 SAN 存储图，标题对不上检索词的要丢
    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    img = lambda i, frm, q, t: {"id": i, "原图": f"http://x/{i}.jpg", "来自": frm, "检索词": q, "说明": t, "来源页": "http://x", "宽": 800}
    mat = {"图片": [img("I01", "原文", None, "原文图"),
                    img("I02", "搜索", "San Francisco federal courthouse", "What is a Storage Area Network? SAN"),
                    img("I03", "搜索", "San Francisco federal courthouse", "Federal courthouse in San Francisco"),
                    img("I04", "搜索", "欧洲 工会 抗议", "德国金属业工会罢工")],
           "分段": [], "视频": [{"平台": "B站", "标题": "t", "url": "u"}]}
    produce.fetch_material({"material": mat}, tmp_path)
    doc = json.loads((tmp_path / "assets" / "素材" / "素材清单.json").read_text("utf-8"))
    assert [d["说明"] for d in doc["程序筛掉"]] == ["What is a Storage Area Network? SAN"]
    assert doc["参考视频"][0]["url"] == "u"


def test_fetch_material_drops_stock_photo_sites(tmp_path, monkeypatch):
    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    mat = {"图片": [{"id": "I01", "原图": "https://media.gettyimages.com/a.jpg", "来自": "原文", "说明": "x",
                     "来源页": "http://news", "宽": 900}], "分段": []}
    produce.fetch_material({"material": mat}, tmp_path)
    doc = json.loads((tmp_path / "assets" / "素材" / "素材清单.json").read_text("utf-8"))
    assert len(doc["程序筛掉"]) == 1


def test_trash_unused_material_keeps_used(tmp_path, monkeypatch):
    monkeypatch.setattr(produce.Path, "home", lambda: tmp_path / "home")
    ep = tmp_path / "ep"
    (ep / "assets" / "素材").mkdir(parents=True)
    assert produce.trash_unused_material(ep) == 0 and not (tmp_path / "home").exists()      # 没有废纸篓的系统：不挪文件，也不新建一个
    (tmp_path / "home" / ".Trash").mkdir(parents=True)
    for n in ("图01.jpg", "图02.jpg"):
        (ep / "assets" / "素材" / n).write_bytes(b"x")
    (ep / "assets" / "素材" / "素材清单.json").write_text("{}", "utf-8")
    (ep / "script.json").write_text('{"lines": [{"visual": {"img": "素材/图02.jpg"}}]}', "utf-8")
    assert produce.trash_unused_material(ep) == 1
    assert (ep / "assets" / "素材" / "图02.jpg").exists() and not (ep / "assets" / "素材" / "图01.jpg").exists()
    assert (ep / "assets" / "素材" / "素材清单.json").exists()
    assert list((tmp_path / "home" / ".Trash").glob("*/素材_图01.jpg"))


# ---- 11-29 画面升级：拍子、音效、硬数据 ----

def test_beats_match_the_renderer():
    # 画面按 parts.tsx 的 beatsOf / spread 出东西，砸点按 picture.py 的 beats / spread 算：两边公式必须一个字不差
    from vidfactory import picture
    ts = (produce.ROOT / "vidfactory/visual/remotion/src/shots/parts.tsx").read_text("utf-8")
    assert "t2: Math.min(1.6, Math.max(0.6, len * 0.3)), t3: Math.min(3.2, Math.max(1.3, len * 0.58))" in ts
    assert "Math.min(hi, Math.max(lo, (sh.len * 0.75 - first) / (n - 1)))" in ts and "lo = 0.4, hi = 1.6" in ts
    assert picture.beats(4.0) == (1.2, 2.32) and picture.beats(1.0) == (0.6, 1.3) and picture.beats(9.0) == (1.6, 3.2)
    assert picture.spread(5.0, 3, 0.2, lo=0.5) == 1.6 and picture.spread(3.0, 4, 0.1) == (3.0 * 0.75 - 0.1) / 3
    assert produce.beats_of is picture.beats                    # 拍子公式只有一份
    collage = (produce.ROOT / "vidfactory/visual/remotion/src/explain/collage.tsx").read_text("utf-8")
    assert "index % 3" not in collage   # 哪句压色带只在 vidfactory/picture.py 一处定，画面和声音都不再各带一份按序号的规则
    assert "after - 0.42 < sh.t3 - 0.6 ? sh.t3 : after" in ts and "gap = 0.3" in ts   # 荧光笔留到第三拍的条件，和 picture.hits 的 sweep 是同一条
    assert "Array.isArray(v.hits)" in collage                   # 镜头在哪一刻顶一下，读的是 timeline 按 picture.hits 写进去的那份


def test_hits_follow_what_really_lands_in_each_shot():
    from vidfactory import picture
    h = picture.hits
    assert h({"tpl": "Closeup", "say": "连胜时踢走乔丹", "note": "非官方"}, 4.0) == [1.2, 2.32]     # 大字第二拍，章第三拍
    assert h({"tpl": "Closeup", "say": "一句", "sayAt": 2.0}, 4.0) == [2.0]                         # 剧本写了时间就听剧本的
    assert h({"tpl": "Balance", "say": "罚他就是罚公司"}, 4.0) == [1.2]
    assert h({"tpl": "Balance", "say": "罚他就是罚公司", "sayHl": "罚公司"}, 4.0) == [1.2, 2.32]   # 荧光笔留到第三拍再扫：长句后半段有东西
    assert h({"tpl": "Balance", "say": "罚他，就是，罚公司", "sayHl": "罚公司"}, 4.0) == [1.2]      # 三行字砸完已经快到第三拍：紧跟着扫，不另算
    assert h({"say": "规则", "sayHl": "规则"}, 4.0) == [0.12, 2.32]
    assert h({"tpl": "Flow", "nodes": ["a", "b", "c"], "say": "卡在哪一环"}, 4.0) == [1.2]
    assert h({"tpl": "Flow", "nodes": ["a", "b", "c"]}, 4.0) == []                                 # 没有结论大字：没有东西砸，不响
    assert h({"tpl": "Bars"}, 4.0) == [] and h({"tpl": "Chapter", "title": "二"}, 4.0) == []
    assert h({}, 4.0) == [0.12]                                                                    # 只有一条大字：开头就在
    assert h({"tpl": "Slam", "value": "20万", "sub": "人在签名", "stamp": "员工"}, 4.0) == [1.25, 2.32]
    assert h({"tpl": "Slam", "value": "20万"}, 4.0) == []                                           # 只有一个数自己跳上来
    assert h({"tpl": "Line", "big": "+31%", "stamp": "最大"}, 5.0) == [2.4, 3.0]                    # 线画到头大数才砸
    assert h({"tpl": "Steps", "steps": [1, 2, 3]}, 5.0) == [1.8, 3.4]                              # 第二、三步摊到四分之三处
    assert h({"tpl": "Chat", "msgs": [1, 2, 3], "say": "规矩敌不过人心"}, 4.0) == [round(3 * ((4.0 * 0.75 - 0.1) / 3) + 0.1, 2)]
    assert h({"tpl": "Closeup", "say": "一句", "note": "章"}, 1.4) == [0.6]                         # 句子太短，第三拍放不下就不要
    assert h({"tpl": "Quote", "quote": "…", "hl": "关键", "say": "一句", "sayAt": 0.6}, 4.0) == [0.6, 1.2]   # 按时间先后排
    assert h({"component": "newsphoto.NewsPhoto"}, 4.0) == [] and h({"tpl": "Slam", "sub": "x"}, None) == []


def test_beat_sfx_sounds_only_when_something_lands():
    hot = {"visual": {"tpl": "Closeup", "heat": "hot", "say": "一句", "note": "非官方"}}
    fx = produce.beat_sfx(hot, 1, 4.0, band=True)           # 压色带的句子 → 重一点
    assert [f["name"] for f in fx] == ["thud", "tick"] and fx[0]["at"] == 1.2 and fx[1]["at"] == 2.32
    assert all(-22 <= f["gain_db"] <= -15 for f in fx)       # 听得见（比配乐高），又不抢人声
    assert produce.beat_sfx(hot, 2, 4.0)[0]["name"] == "tick"                                # 没人说压色带就不压，不按序号猜
    assert produce.beat_sfx({"visual": {**hot["visual"], "band": False}}, 2, 4.0, band=True)[0]["name"] == "tick"   # 剧本写了的最大
    assert produce.beat_sfx({"visual": {**hot["visual"], "sayAt": 2.0}}, 1, 4.0)[0]["at"] == 2.0   # 跟着剧本写的 sayAt
    assert produce.beat_sfx({"visual": {"tpl": "Bars", "heat": "hot"}}, 3, 4.0) == []          # 这句没有东西砸：不为了热闹硬响一声
    assert produce.beat_sfx(hot, 0, 4.0) == []               # 开场自己有一声
    assert produce.beat_sfx(hot, 1, None) == []              # 没有配音时长就不加


def test_hot_sound_uses_the_same_bands_as_the_picture(tmp_path):
    from vidfactory import picture
    (tmp_path / "audio").mkdir()
    lines = [{"id": f"L{i}", "text": t, "visual": v} for i, (t, v) in enumerate([
        ("开场", {"component": "newsphoto.NewsPhoto"}),
        ("据报道", {"tpl": "Quote", "heat": "cold", "say": "按规矩"}),
        ("有人这么说", {"tpl": "Quote", "heat": "hot", "say": "没有他不投"}),
        ("罚他，就等于罚公司自己。", {"tpl": "Balance", "heat": "hot", "say": "罚他就是罚公司"}),
        ("回到新闻", {"tpl": "Closeup", "heat": "cold", "say": "新设合规官"})])]
    (tmp_path / "audio/segments.json").write_text(json.dumps({"segments": [{"id": ln["id"], "start": i * 4, "end": i * 4 + 4, "speech": 4.0} for i, ln in enumerate(lines)]}), "utf-8")
    (tmp_path / "script.json").write_text(json.dumps({"main_claim": "罚他等于罚公司", "lines": lines}, ensure_ascii=False), "utf-8")
    produce.hot_sound(tmp_path / "script.json")
    got = json.loads((tmp_path / "script.json").read_text("utf-8"))["lines"]
    bands = picture.plan_bands(lines, "罚他等于罚公司 ")
    assert bands[3] is True
    for i, ln in enumerate(got[1:], 1):
        beat = [f for f in ln.get("sfx") or [] if "gain_db" in f][0]
        assert beat["name"] == ("thud" if bands[i] else "tick")
    assert "band" not in got[3]["visual"]                    # 只算不写：剧本里没写的 band 仍留给程序按内容配


def test_measure_motion_flags_nothing_new_and_empty(tmp_path):
    import shutil as sh
    import subprocess
    if not sh.which("ffmpeg"):
        pytest.skip("需要 ffmpeg")
    v = tmp_path / "v.mp4"   # 开场 2 秒；然后 3 秒一直有新东西且铺满；最后 3 秒纯色不动
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=216x384:r=30:d=2", "-f", "lavfi", "-i", "testsrc2=s=216x384:r=30:d=3",
                    "-f", "lavfi", "-i", "color=c=black:s=216x384:r=30:d=3", "-filter_complex", "[0][1][2]concat=n=3:v=1[o]", "-map", "[o]", "-pix_fmt", "yuv420p", str(v)], check=True)
    m = produce.measure_motion(v, [{"id": "L0", "start": 0.0, "end": 1.9}, {"id": "L1", "start": 2.1, "end": 5.0}, {"id": "L2", "start": 5.2, "end": 8.0}])
    assert not any("新东西" in f for f in m["L0"].get("不达标", []))          # 开场是满屏新闻图，只有慢推，不查新东西
    assert "不达标" not in m["L1"] and m["L1"]["最久没新东西秒"] < 1.0
    assert m["L2"]["最久没新东西秒"] > produce.NEW_GAP_MAX and m["L2"]["有内容占比"] < produce.FILL_MIN and len(m["L2"]["不达标"]) == 2


def test_slow_camera_push_does_not_count_as_something_new(tmp_path):
    # 11-29 全盘检查：每句镜头都在慢推，旧尺子「连续不动几秒」永远过关。慢推不算新东西。
    import shutil as sh
    import subprocess
    if not sh.which("ffmpeg"):
        pytest.skip("需要 ffmpeg")
    import numpy as np
    from PIL import Image
    yy, xx = np.mgrid[0:768, 0:432]   # 一张柔和的图（像压暗虚化的铺底照片），4 秒里慢慢放大 4%
    base = Image.fromarray((90 + 70 * np.sin(xx / 70.0) * np.cos(yy / 90.0)).astype("uint8"))
    frames = b"".join(base.crop((int(216 - 216 / z), int(384 - 384 / z), int(216 + 216 / z), int(384 + 384 / z))).resize((216, 384), Image.BICUBIC).tobytes()
                      for z in (1 + 0.04 * k / 120 for k in range(120)))
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "216x384", "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", str(v)], input=frames, check=True)
    m = produce.measure_motion(v, [{"id": "L0", "start": 0.0, "end": 0.3}, {"id": "L1", "start": 0.4, "end": 4.0}])
    assert m["L1"]["最久没新东西秒"] > produce.NEW_GAP_MAX and any("新东西" in f for f in m["L1"]["不达标"])


def test_slowly_typed_text_counts_as_something_new(tmp_path):
    # 11-29：原话一个字一个字打出来，整帧平均差很小，旧尺子当成「2 秒没有新东西」。一小块里变得多就算。
    import shutil as sh
    import subprocess
    if not sh.which("ffmpeg"):
        pytest.skip("需要 ffmpeg")
    import numpy as np
    frames = []
    for k in range(120):                 # 4 秒：深色底上每 0.2 秒多一个 20×26 的亮块（一个字），一共打 20 个
        a = np.full((384, 216), 18, "uint8")
        for c in range(min(20, k // 6 + 1)):
            x, y = 12 + (c % 8) * 24, 60 + (c // 8) * 36
            a[y:y + 26, x:x + 20] = 235
        frames.append(a.tobytes())
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "216x384", "-r", "30", "-i", "-", "-pix_fmt", "yuv420p", str(v)], input=b"".join(frames), check=True)
    m = produce.measure_motion(v, [{"id": "L0", "start": 0.0, "end": 0.3}, {"id": "L1", "start": 0.4, "end": 4.0}])
    assert m["L1"]["最久没新东西秒"] < 1.0 and "不达标" not in m["L1"]


def test_rework_reorders_beat_sfx_and_freezes_picture_plan():
    # 返工改了画面的拍子，砸字音效必须跟着重排；程序配的铺底、色带要先写回剧本，别的句子才不会跟着变
    src = (produce.ROOT / "vidfactory/hot/produce.py").read_text("utf-8")
    fix = src[src.index("-改画面{rnd}"):src.index("errors += ")]
    assert fix.index("picture.freeze(") < fix.index("hot_sound(") < fix.index('"visuals", "mux", "qa"')
    first = src[src.index("def step_画面"):src.index("def step_出片")]
    assert first.index("picture.freeze(") < first.index('_vf("visuals"')


def test_local_topic_file_needs_no_cloud(tmp_path, monkeypatch):
    """别人没有云端工作台：拿一份本地 选题.json 就能开工。"""
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    monkeypatch.setattr(produce, "voice_gate", lambda: "")
    if produce.sync is not None:
        monkeypatch.setattr(produce.sync, "Cloud", lambda *a, **k: (_ for _ in ()).throw(AssertionError("本地选题不该连云端")))
    ep = tmp_path / "episodes" / "demo-x"; ep.mkdir(parents=True)
    f = ep / "选题.json"
    f.write_text(json.dumps({"title": "一个题", "insight": {"角度": [{"观众问题": "为什么", "可用": True}]}}, ensure_ascii=False), "utf-8")
    assert "slug demo-x" in produce.produce(dry_run=True, local_file=f)                # 放在 episodes/<slug>/ 里：目录名就是 slug
    ran = {}
    monkeypatch.setattr(produce.Job, "run", lambda self, restart=None: ran.update(id=self.topic["id"], slug=self.slug, cloud=self.cloud) or "待你看")
    assert produce.produce(local_file=f) == "待你看"
    assert ran == {"id": "t_local_demox", "slug": "demo-x", "cloud": None}
    bad = tmp_path / "空.json"; bad.write_text("{}", "utf-8")
    assert "title" in produce.produce(local_file=bad)                                  # 缺东西说清缺什么，不崩
    bad.write_text(json.dumps({"title": "题"}), "utf-8")
    assert "角度" in produce.produce(local_file=bad)


def test_missing_disk_waits_instead_of_swapping_voice(tmp_path, monkeypatch):
    """人指了本机配音模型目录、目录却不在（外置盘没插）：不开工，等盘回来；不悄悄换成系统朗读出片。"""
    monkeypatch.setenv("VF_QWEN3_HOME", str(tmp_path / "没挂上"))
    assert "外置 SSD" in produce.voice_gate() and "不开工" in produce.voice_gate()


def test_music_falls_back_when_no_local_music_model(tmp_path, monkeypatch):
    from vidfactory import local
    ep = tmp_path / "ep"; (ep / "audio").mkdir(parents=True)
    monkeypatch.setattr(local, "ace_python", lambda: tmp_path / "没有")
    assert produce.music_mode(ep) == "score"                                           # 什么都没有：程序合成的垫乐
    assert produce.music_mode(ep, "platform") == "platform" and produce.music_mode(ep, "gen") == "score"
    (ep / "audio" / "bgm.mp3").write_bytes(b"x")
    assert produce.music_mode(ep) == ""                                                # 自己放了配乐文件：用它
    (ep / "audio" / "gen").mkdir(); (ep / "audio" / "gen" / "a.wav").write_bytes(b"x")
    assert produce.music_mode(ep) == "gen"                                             # 已有生成曲：沿用
    monkeypatch.setattr(local, "ace_python", lambda: tmp_path)
    assert produce.music_mode(tmp_path / "别的") == "gen"


def test_music_model_crash_does_not_block_the_film(tmp_path, monkeypatch):
    """11-30 真跑：配乐模型读外置盘时被系统中止。重跑一次；还不成就退回程序合成的垫乐，片子照出，说明里写清原因。"""
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    ep = tmp_path / "episodes" / "demo-x"; (ep / "audio").mkdir(parents=True)
    (ep / "script.json").write_text(json.dumps({"slug": "demo-x", "music": {"mode": "gen"}, "lines": []}), "utf-8")
    monkeypatch.setattr(produce, "hot_sound", lambda path: None)
    calls, vf = [], []
    monkeypatch.setattr(produce, "music_gen", lambda slug: (calls.append(slug), (False, "进程被系统中止（信号 10）"))[1])
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (vf.append(a[0]), (True, ""))[1])
    job = produce.Job({"id": "t1", "title": "题", "slug": "demo-x"}, None)
    assert job.step_出片() == (True, "") and len(calls) == 2 and vf == ["mux", "qa"]
    assert json.loads((ep / "script.json").read_text("utf-8"))["music"]["mode"] == "score"
    assert "信号 10" in job.state["配乐说明"] and "垫乐" in job.state["配乐说明"]
    monkeypatch.setattr(produce.subprocess, "run", lambda *a, **k: type("P", (), {"returncode": -10, "stdout": "", "stderr": ""})())
    assert "信号 10" in produce.music_gen("demo-x")[1]                                   # 被系统中止：说信号，不贴一堆加载日志


def test_agent_can_be_swapped_by_a_plugin_file(tmp_path, monkeypatch):
    plugin = tmp_path / "agent.py"
    plugin.write_text("def run(task_id, prompt, write, timeout):\n    return True, f'{task_id}:{timeout}'\n", "utf-8")
    monkeypatch.setattr(produce, "AGENT", str(plugin))
    assert produce._codex("t1", "写", tmp_path) == (True, f"t1:{produce.CODEX_TIMEOUT}")
    monkeypatch.setattr(produce, "AGENT", str(tmp_path / "没有.py"))
    assert produce._codex("t1", "写", tmp_path)[0] is False


def test_no_claude_cli_says_so_instead_of_crashing(tmp_path, monkeypatch):
    from vidfactory import local
    monkeypatch.setattr(local, "claude_bin", lambda: "")
    ok, why = produce._claude("t1", "写", tmp_path)
    assert not ok and "claude" in why


def test_no_agent_uses_the_ready_script_and_never_calls_the_writer(tmp_path, monkeypatch):
    """示例片、自己写好的稿：--no-agent 不调用写稿工具，机器检查过了就往下做；没过就说清，不替人改稿。"""
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    monkeypatch.setattr(produce, "_codex", lambda *a, **k: (_ for _ in ()).throw(AssertionError("不该调用写稿工具")))
    monkeypatch.setattr(produce, "_claude", lambda *a, **k: (_ for _ in ()).throw(AssertionError("不该调用看片的模型")))
    monkeypatch.setattr(produce, "fetch_material", lambda *a, **k: 0)
    monkeypatch.setattr(produce, "fast_voice", lambda p: None)
    monkeypatch.setattr(produce, "plain_caps", lambda p: None)
    ep = tmp_path / "episodes" / "demo-x"; (ep / "assets" / "shots").mkdir(parents=True)
    (ep / "script.json").write_text("{}", "utf-8"); (ep / "assets" / "shots" / "帖子.json").write_text("[]", "utf-8")
    job = produce.Job({"id": "t_local_x", "slug": "demo-x", "title": "题", "insight": {"角度": [{"可用": True}]}}, None, agent=False)
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (True, ""))
    monkeypatch.setattr(produce, "_run", lambda *a, **k: (True, ""))
    monkeypatch.setattr(produce, "music_gen", lambda slug: (True, ""))
    assert job.step_剧本() == (True, "")
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (a[0] != "validate", "L01 太长"))
    ok, why = job.step_剧本()
    assert not ok and "不会替你改稿" in why and "L01 太长" in why
    monkeypatch.setattr(produce.Job, "review_frames", lambda self, rnd, only=None: ep / "qa" / "自审" / "第1轮")
    assert job.step_自审() == (True, "") and "自己看一遍" in job.state["旁注"][0]


def test_stuck_run_exits_nonzero_and_says_where(tmp_path, monkeypatch, capsys):
    """出过的毛病：卡住了终端只回一个词、退出码还是 0；--no-agent 找不到稿就拿占位稿往下做。"""
    from types import SimpleNamespace
    from vidfactory.hot import cli_hot
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    monkeypatch.setattr(produce, "voice_gate", lambda: "")
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (_ for _ in ()).throw(AssertionError("没有稿不该往下做")))
    f = tmp_path / "选题.json"
    f.write_text(json.dumps({"id": "t_x1", "title": "题", "slug": "demo-y", "insight": {"角度": [{"钩子": "钩"}]}}, ensure_ascii=False), "utf-8")
    args = SimpleNamespace(topic=None, url=None, dry_run=False, local=str(f), no_agent=True, restart=None)
    with pytest.raises(SystemExit) as e:
        cli_hot._produce(args)
    err = capsys.readouterr().err
    assert e.value.code == 1 and "卡在「剧本」" in err and "script.json 不存在" in err and "重跑同一条命令" in err
    f.write_text(json.dumps({"id": "../../x", "title": "题", "insight": {"角度": [{"钩子": "钩"}]}}, ensure_ascii=False), "utf-8")
    assert "id 只能用" in produce.produce(local_file=f)                                   # 编号会变成目录名：带路径符号的不收


def test_from_step_redoes_that_step_and_later(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    job = produce.Job({"id": "t_x2", "title": "题", "slug": "demo-z"}, None)
    job.save(完成=list(produce.STEPS))
    ran = []
    for st in produce.STEPS:
        monkeypatch.setattr(produce.Job, "step_" + st, lambda self, st=st: (ran.append(st), (True, ""))[1])
    assert job.run() == "待你看" and ran == []                                             # 做完的题直接重跑：不重做
    assert job.run("画面") == "待你看" and ran == ["画面", "出片", "自审", "打包"]


def test_two_topics_never_share_one_episode_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    monkeypatch.setattr(produce, "WORK", tmp_path / "hot" / "成片")
    a = produce.Job({"id": "t_local_costco", "title": "甲"}, None)
    (tmp_path / "episodes" / a.slug).mkdir(parents=True)
    (tmp_path / "episodes" / a.slug / "选题.json").write_text(json.dumps({"id": "t_local_costco"}), "utf-8")
    b = produce.Job({"id": "t_local_costing", "title": "乙"}, None)
    assert produce.slug_for("t_local_costco") == produce.slug_for("t_local_costing") and b.slug != a.slug and b.slug.startswith(a.slug + "-")
    assert produce.Job({"id": "t_local_costco", "title": "甲"}, None).slug == a.slug       # 同一道题续跑还是原来那个目录


def test_writer_model_gets_the_narrowest_permissions(tmp_path, monkeypatch):
    """写稿的模型会读到外面的网页和帖子。它只能读仓库、只能写这一集的目录、只能跑点名的几条 ./vf；看片那步一条命令都不给。
    （这组参数 11-30 拿真的 claude 实测过：读仓库外、写仓库代码、python3、拼接别的命令，全被拒。）"""
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    ep = tmp_path / "episodes" / "demo-x"
    cmd = produce.claude_cmd("claude", "写", ep)
    allow = cmd[cmd.index("--allowedTools") + 1: cmd.index("--strict-mcp-config")]
    assert f"Read(/{tmp_path}/**)" in allow and f"Edit(/{ep}/**)" in allow
    assert not [a for a in allow if a in ("Read", "Write", "Edit", "Bash") or "python" in a or a.startswith("Bash(./vf:")]
    assert all(a.startswith(("Read(", "Edit(", "Bash(../../vf ")) for a in allow) and "--add-dir" not in cmd
    assert cmd[cmd.index("--tools") + 1] == "Read,Glob,Grep,Write,Edit,Bash"                 # 没有上网、没有子代理
    assert cmd[cmd.index("--setting-sources") + 1] == "project"                               # 用户自己的 ~/.claude/settings.json（放行规则、钩子）不加载
    review = produce.claude_cmd("claude", "看", ep / "qa", shell=False)
    assert "Bash" not in review[review.index("--tools") + 1] and not [a for a in review if a.startswith("Bash(")]
    seen = {}
    monkeypatch.setenv("VOLC_TTS_API_KEY", "sk-secret"); monkeypatch.setenv("AZURE_TTS_KEY", "az-secret")
    monkeypatch.setattr(produce.local, "claude_bin", lambda: "claude")
    monkeypatch.setattr(produce.subprocess, "run", lambda cmd, **k: seen.update(k["env"]) or type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})())
    produce._claude("t", "写", ep)
    assert seen and "VOLC_TTS_API_KEY" not in seen and "AZURE_TTS_KEY" not in seen            # 配音钥匙不带进模型的进程
    for prompt in (produce.script_prompt("demo-x", 1), produce.scene_prompt("demo-x")):
        assert "python3 -m" not in prompt and "../../vf validate demo-x" in prompt


# —— 12-01：返工后只复看改过的句子 ——
def test_after_rework_only_changed_lines_are_reviewed_and_one_clean_pass_ends(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    ep = tmp_path / "episodes" / "s1"
    (ep / "visuals").mkdir(parents=True)

    def vf(*a, **k):
        if a[0] == "visuals":   # 渲染缓存：只重渲了 L02
            (ep / "visuals" / "render_log.json").write_text(json.dumps({"rerendered": ["L02"], "reused": 5}), "utf-8")
        return True, ""
    monkeypatch.setattr(produce, "_vf", vf)
    monkeypatch.setattr(produce, "_codex", lambda *a: (True, "ok"))
    monkeypatch.setattr(produce.picture, "freeze", lambda p: None)
    monkeypatch.setattr(produce, "hot_sound", lambda p: None)
    SEEN.clear()
    clean_review(tmp_path, monkeypatch, rounds=[[{"句": "L02", "毛病": "空屏", "改法": "加大数"}]])
    job = produce.Job.__new__(produce.Job)
    job.slug, job.agent, job.state = "s1", True, {}
    job.save = lambda **kw: job.state.update(kw)
    assert job.step_自审() == (True, "")
    assert SEEN == [None, ["L02"]]   # 第 1 轮整片；返工后只看 L02，干净就交


def test_changed_lines_falls_back_to_whole_film(tmp_path):
    ep = tmp_path
    assert produce.changed_lines(ep, ["L02"]) is None                      # 没有渲染记录
    (ep / "visuals").mkdir()
    log = ep / "visuals" / "render_log.json"
    log.write_text(json.dumps({"rerendered": ["L01", "L02"], "reused": 0}), "utf-8")
    assert produce.changed_lines(ep, ["L02"]) is None                      # 全片都重渲了
    log.write_text(json.dumps({"rerendered": ["L02"], "reused": 4}), "utf-8")
    assert produce.changed_lines(ep, ["首帧"]) is None                     # 整片的毛病
    assert produce.changed_lines(ep, ["L02"]) == ["L02"]


def test_review_prompt_names_the_lines_to_recheck(tmp_path):
    assert "只改过 L03、L05" in produce.review_prompt("s", tmp_path, ["L03", "L05"])
    assert "只改过" not in produce.review_prompt("s", tmp_path)


def test_review_frames_only_extracts_changed_lines_and_neighbours(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    ep = tmp_path / "episodes" / "s1"
    (ep / "audio").mkdir(parents=True)
    segs = [{"id": f"L0{i}", "text": "一二三", "start": i * 2.0, "end": i * 2.0 + 2, "speech": 1.5} for i in range(1, 5)]
    (ep / "audio" / "segments.json").write_text(json.dumps({"segments": segs}), "utf-8")
    (ep / "script.json").write_text(json.dumps({"lines": []}), "utf-8")
    made = []
    def run(cmd):
        Path(cmd[-1]).touch()
        made.append(Path(cmd[-1]).name)
        return True, ""
    monkeypatch.setattr(produce, "_run", run)
    monkeypatch.setattr(produce, "measure_motion", lambda v, s: {})
    monkeypatch.setattr(produce.Job, "review_cover", staticmethod(lambda e, o: {}))
    monkeypatch.setattr(produce.picture, "photo_notes", lambda *a: [])
    job = produce.Job.__new__(produce.Job)
    job.slug = "s1"
    job.review_frames(2, ["L03"])
    shown = {n for n in made if not n.startswith(".")}
    assert shown == {"L02.jpg", "L03.jpg", "L04.jpg", "L03-开头.jpg", "L03-动作.jpg"}
    made.clear()
    job.review_frames(3, ["L01"])
    assert "首帧.jpg" in made and "L01-开头.jpg" not in made


def test_no_agent_without_local_stops_before_the_voice_check(monkeypatch, tmp_path, capsys):
    """--no-agent 只和 --local 一起用：没给 --local 时直接说清楚，不先跑声音检查（原来先打一句“退到系统朗读”再报错）。"""
    monkeypatch.setattr(produce, "WORK", tmp_path)
    monkeypatch.setattr(produce, "voice_gate", lambda: (_ for _ in ()).throw(AssertionError("voice checked")))
    monkeypatch.setenv("VF_UI_LANG", "en")
    out = produce.produce(agent=False)
    assert out.startswith("--no-agent works only together with --local")
    if produce.sync is None:
        assert produce.produce().startswith("This version has no cloud topic desk")
    assert capsys.readouterr().out == ""


def test_produce_messages_follow_the_ui_language(monkeypatch, tmp_path):
    import re
    monkeypatch.setenv("VF_UI_LANG", "en")
    monkeypatch.setattr(produce.local, "claude_bin", lambda: "")
    ok, why = produce._claude("t", "p", tmp_path)
    assert not ok and "claude command line was not found" in why and not re.search(r"[一-鿿]", why)
    bad = tmp_path / "topic.json"
    bad.write_text("{}", "utf-8")
    assert "has no title" in produce.produce(local_file=bad, dry_run=True)
    monkeypatch.setattr(produce.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("nope")))
    assert produce.music_gen("x") == (False, "could not start: nope")
