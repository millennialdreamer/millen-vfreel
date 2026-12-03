"""12-04：挑骨架在写稿之前，那时还没有 script.json，语言要从 选题.json 读；口播检查也按这一集的语言跑。"""
import json
import sys

from vidfactory import siblings


def test_episode_lang_reads_the_topic_before_the_script_exists(tmp_path):
    ep = tmp_path / "ep"
    ep.mkdir()
    assert siblings.episode_lang(ep) == "zh"
    (ep / "选题.json").write_text(json.dumps({"lang": "en"}), "utf-8")
    assert siblings.episode_lang(ep) == "en"
    (ep / "script.json").write_text(json.dumps({"lang": "ja"}), "utf-8")
    assert siblings.episode_lang(ep) == "ja"                 # 稿子写了就听稿子的
    (ep / "script.json").write_text("坏的", "utf-8")
    assert siblings.episode_lang(ep) == "en"


def test_plot_check_runs_in_the_episode_language(tmp_path, monkeypatch):
    root = tmp_path / "plotreel"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "fit.py").write_text("", "utf-8")
    (root / "scripts" / "narrate.py").write_text(
        "import sys; print(' '.join(sys.argv[1:])); sys.exit(1)", "utf-8")
    monkeypatch.setenv("VF_SIBLINGS", "on")
    monkeypatch.setenv("VF_PLOTREEL", str(root))
    ep = tmp_path / "ep"
    (ep / "plot").mkdir(parents=True)
    (ep / "plot" / "lines.json").write_text("[]", "utf-8")
    (ep / "选题.json").write_text(json.dumps({"lang": "en"}), "utf-8")
    assert "--lang en" in siblings.plot_check(ep)
    (ep / "选题.json").write_text(json.dumps({}), "utf-8")
    assert "--lang zh" in siblings.plot_check(ep)
