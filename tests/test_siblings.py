"""合集里的另外两个技能（millen-plotreel、millen-tunereel）怎么接：找得到、口子守得住、歌铺得上、没装照旧。"""
import json
import sys
from pathlib import Path

import pytest

from vidfactory import siblings


def fake_skill(tmp_path: Path, name: str) -> Path:
    root = tmp_path / name
    marker = root / siblings.SKILLS[name][1]
    marker.parent.mkdir(parents=True)
    marker.write_text("", "utf-8")
    return root


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("VF_SIBLINGS", "on")      # 这台机器的 local.env 里关着也照样打开


def test_find_follows_the_setting(tmp_path, monkeypatch, on):
    root = fake_skill(tmp_path, "tunereel")
    monkeypatch.setenv("VF_TUNEREEL", str(root))
    assert siblings.find("tunereel") == root.resolve()
    monkeypatch.setenv("VF_TUNEREEL", "off")
    assert siblings.find("tunereel") is None
    monkeypatch.setenv("VF_TUNEREEL", str(tmp_path / "nowhere"))
    assert siblings.find("tunereel") is None            # 指了路径就只认那个路径，不去别处找
    monkeypatch.setenv("VF_TUNEREEL", str(root))
    monkeypatch.setenv("VF_SIBLINGS", "0")
    assert siblings.find("tunereel") is None


def test_the_doors_stay_inside_the_episode(tmp_path, monkeypatch, on, capsys):
    root = fake_skill(tmp_path, "tunereel")
    monkeypatch.setenv("VF_TUNEREEL", str(root))
    monkeypatch.setattr(siblings, "tune_python", lambda r: sys.executable)
    ep = tmp_path / "ep"
    assert siblings.run_music(ep, "fetch", ["歌", "--i-have-rights"]) == 1
    assert "只能由人自己" in capsys.readouterr().out
    assert siblings.run_music(ep, "preview", ["../../secret.json"]) == 1
    assert siblings.run_music(ep, "config", []) == 1      # 改设置（比如打开下载）不给模型
    assert siblings.run_plot(ep, "fit", ["--out", "/etc/../x"]) == 1


def test_plot_runs_in_the_plot_folder_with_a_language(tmp_path, monkeypatch, on):
    root = fake_skill(tmp_path, "plotreel")
    (root / "scripts" / "check.py").write_text(
        "import os, sys, json; json.dump({'cwd': os.getcwd(), 'argv': sys.argv[1:]}, open('seen.json', 'w'))", "utf-8")
    monkeypatch.setenv("VF_PLOTREEL", str(root))
    ep = tmp_path / "ep"
    assert siblings.run_plot(ep, "check", ["version_A.json"], "en") == 0
    seen = json.loads((ep / "plot" / "seen.json").read_text("utf-8"))
    assert Path(seen["cwd"]).resolve() == (ep / "plot").resolve()
    assert seen["argv"] == ["version_A.json", "--lang", "en"]


def episode(tmp_path: Path, length: float = 20.0) -> Path:
    ep = tmp_path / "ep"
    (ep / "audio").mkdir(parents=True)
    segs = [{"id": "L01", "start": 0.0, "end": 6.0, "speech_end": 5.5},
            {"id": "T01", "start": 6.0, "end": 8.0, "silent": True},
            {"id": "L02", "start": 8.0, "end": length, "speech": 9.0}]
    (ep / "audio" / "segments.json").write_text(json.dumps({"duration": length, "segments": segs}), "utf-8")
    (ep / "final.mp4").write_bytes(b"voice only")
    return ep


def test_speech_windows_skip_silent_cards(tmp_path):
    assert siblings.speech_windows(episode(tmp_path)) == [[0.0, 5.5], [8.0, 17.0]]


FAKE_BGM = """import json, shutil, sys
cue = json.load(open(sys.argv[2]))
json.dump(cue, open('seen_cue.json', 'w'))
shutil.copyfile(cue['film'], cue['out'])
open(cue['out'], 'ab').write(b' + music')
json.dump({'硬伤没过': ['9'], 'machine': {'hard_fault_numbers_failed': [3], 'hard_fault_numbers_unmeasured': []}},
          open(cue['out'] + '.self_check.json', 'w'))
"""


def test_lay_puts_the_song_under_the_new_cut(tmp_path, monkeypatch, on):
    import subprocess as sp
    real = sp.run

    def run(cmd, **kw):     # 重新封装那一步不真调 ffmpeg：原样拷过去
        if cmd[0] != "ffmpeg":
            return real(cmd, **kw)
        Path(cmd[-1]).write_bytes(Path(cmd[cmd.index("-i") + 1]).read_bytes())
        return sp.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(siblings.subprocess, "run", run)
    root = fake_skill(tmp_path, "tunereel")
    (root / "tools" / "bgm.py").write_text(FAKE_BGM, "utf-8")
    monkeypatch.setenv("VF_TUNEREEL", str(root))
    monkeypatch.setattr(siblings, "tune_python", lambda r: sys.executable)
    ep = episode(tmp_path, length=15.0)             # 返工后片子比点歌单写的时候短
    assert siblings.lay(ep) == (False, "")           # 还没有点歌单：什么都不做
    (ep / "music").mkdir()
    (ep / "music" / siblings.CUE).write_text(json.dumps({
        "film": "old.mp4", "song": "/cache/冷峻电子_某人/audio.m4a", "subtitles": "x.srt",
        "segments": [{"film_start": 0, "film_end": 12, "song_start": 3}, {"film_start": 12, "film_end": 20, "song_start": 40},
                     {"film_start": 18, "film_end": 20, "song_start": 60}]}), "utf-8")
    laid, faults = siblings.lay(ep)
    assert laid and faults == "3"
    assert (ep / "final.mp4").read_bytes() == b"voice only + music"
    assert (ep / "music" / "voice.mp4").read_bytes() == b"voice only"
    cue = json.loads((ep / "music" / "seen_cue.json").read_text("utf-8"))
    assert cue["film_type"] == "voiceover" and "subtitles" not in cue
    assert cue["dialogue_windows"] == [[0.0, 5.5], [8.0, 17.0]]
    assert [s["film_end"] for s in cue["segments"]] == [12, 15.0]   # 超出片尾的段剪短、整段在片尾之后的去掉


def test_produce_picks_music_with_tunereel_only_when_installed(tmp_path, monkeypatch, on):
    from vidfactory.hot import produce
    ep = tmp_path / "ep"
    (ep / "audio").mkdir(parents=True)
    monkeypatch.setattr(produce.local, "ace_python", lambda: tmp_path / "no-ace")
    monkeypatch.setenv("VF_TUNEREEL", "off")
    assert produce.music_mode(ep) == "score"
    monkeypatch.setenv("VF_TUNEREEL", str(fake_skill(tmp_path, "tunereel")))
    assert produce.music_mode(ep) == "pick"
    assert produce.music_mode(ep, "platform") == "platform"   # 剧本自己定了就照剧本
    assert produce.music_mode(ep, "pick", pick=False) == "score"   # tunereel 没配成：往下找别的路


def test_agent_permissions_grow_only_with_what_is_installed(tmp_path, monkeypatch, on):
    from vidfactory.hot import produce
    monkeypatch.setenv("VF_PLOTREEL", "off")
    assert produce.plot_more() == {} and produce._plot_note("x") == ""
    root = fake_skill(tmp_path, "plotreel")
    monkeypatch.setenv("VF_PLOTREEL", str(root))
    more = produce.plot_more()
    cmd = produce.claude_cmd("claude", "p", tmp_path / "ep", True, **more)
    assert f"Read(/{root.resolve()}/**)" in cmd and "Bash(../vf plot:*)" not in cmd
    assert any(c.endswith(" plot:*)") for c in cmd)
    assert not any(" music:*)" in c for c in cmd)      # 写稿的模型碰不到配乐的口子
    music = produce.claude_cmd("claude", "p", tmp_path / "ep" / "music", True, cmds=("music",))
    assert [c for c in music if c.startswith("Bash(")] == [c for c in music if c.endswith(" music:*)")]
    assert "plotreel:" in produce._plot_note("x")


def test_scriptlint_accepts_a_plotreel_skeleton(tmp_path):
    from vidfactory import scriptlint
    ep = tmp_path / "ep"
    ep.mkdir()
    (ep / "script.json").write_text(json.dumps({"structure": "plotreel:X2 华尔街日报体", "lines": [{"id": "L01", "text": "为什么月亮在走？"}]},
                                               ensure_ascii=False), "utf-8")
    out = scriptlint.lint_script(ep)
    assert not any("structure" in w for w in out["warns"])


def test_self_check_reads_the_machine_block_first(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"hard_faults_failed": [8], "machine": {"hard_fault_numbers_failed": [1],
                                                                     "hard_fault_numbers_unmeasured": [9]}}), "utf-8")
    assert siblings.self_check_faults(f) == (["1"], ["9"])
    f.write_text(json.dumps({"硬伤没过": [8], "硬伤没量": [1]}, ensure_ascii=False), "utf-8")   # 老版本 tunereel、中文界面
    assert siblings.self_check_faults(f) == (["8"], ["1"])
    f.write_text("not json", "utf-8")
    assert siblings.self_check_faults(f) == ([], [])


def test_platform_song_becomes_a_note_for_the_person(tmp_path):
    ep = tmp_path / "ep"
    assert siblings.platform_song(ep) == ""
    (ep / "music").mkdir(parents=True)
    (ep / "music" / siblings.PLATFORM).write_text(json.dumps({
        "platform": "douyin", "song": "某首歌", "artist": "某人", "song_start": 12.0, "volume": "约 30%",
        "film_start": 0.0, "film_end": 58.0, "why": "冷", "fallback": "公开授权的备选"}, ensure_ascii=False), "utf-8")
    note = siblings.platform_song(ep)
    for part in ("抖音", "《某首歌》（某人）", "第 12.0 秒", "约 30%", "0.0–58.0", "公开授权的备选", "听一遍"):
        assert part in note


def test_pick_music_turns_a_platform_song_into_platform_mode(tmp_path, monkeypatch, on):
    from vidfactory.hot import produce
    ep = tmp_path / "episodes" / "x"
    (ep / "audio").mkdir(parents=True)
    (ep / "script.json").write_text(json.dumps({"music": {"mode": "pick"}}), "utf-8")
    monkeypatch.setattr(produce, "_vf", lambda *a, **k: (True, ""))
    monkeypatch.setattr(siblings, "prepare_music", lambda e: (e / "music").mkdir(exist_ok=True))
    monkeypatch.setenv("VF_TUNEREEL", str(fake_skill(tmp_path, "tunereel")))

    def model(name, prompt, work, **kw):     # 配乐的模型判定只能站内加：只写 platform_music.json
        assert "platform_music.json" in prompt
        (work / siblings.PLATFORM).write_text(json.dumps({"platform": "douyin", "song": "站内歌"}, ensure_ascii=False), "utf-8")
        return True, ""
    monkeypatch.setattr(produce, "_claude", model)
    job = produce.Job.__new__(produce.Job)
    job.slug = "x"
    ok, note = job.pick_music(ep)
    assert ok and "成片没混配乐" in note and "《站内歌》" in note
    assert json.loads((ep / "script.json").read_text("utf-8"))["music"]["mode"] == "platform"


def test_scriptlint_ignores_bundled_demos_and_compares_base(tmp_path):
    """跨集重复只比这个人自己做过的片：仓库自带的 demo-* 不算；比的是 base（theme 是旧字段）。"""
    import os
    from vidfactory import scriptlint
    eps = tmp_path / "episodes"
    for name, raw in (("demo-x", {"base": "B", "theme": "ink"}), ("demo-x-run", {"base": "B"}), ("old-ep", {"base": "B", "theme": "ink"})):
        (eps / name).mkdir(parents=True)
        (eps / name / "script.json").write_text(json.dumps({**raw, "lines": [{"id": "L01", "text": "一句话"}]}), "utf-8")
    mine = eps / "new-ep"
    mine.mkdir()
    (mine / "script.json").write_text(json.dumps({"base": "B", "theme": "ink", "lines": [{"id": "L01", "text": "为什么月亮在走？"}]},
                                                 ensure_ascii=False), "utf-8")
    os.utime(eps / "old-ep", (1, 1))          # 自己的旧片最旧，两条示例更新：示例不该把它挤出“最近 2 集”
    warns = scriptlint.lint_script(mine)["warns"]
    same = [w for w in warns if "相同" in w]
    assert len(same) == 1 and "base" in same[0] and "old-ep" in same[0] and "demo-" not in same[0]
    assert not [w for w in warns if "theme" in w]
