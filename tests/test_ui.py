"""界面语言（vidfactory/ui.py）：提示用中文还是英文、--from 的英文步骤名、几句常见提示的英文版。"""
import argparse
import re
import subprocess
from pathlib import Path

import pytest

from vidfactory import doctor, ui
from vidfactory.hot import cli_hot
from vidfactory.tts import catalog

ROOT = Path(__file__).resolve().parents[1]
CJK = re.compile(r"[一-鿿]")


@pytest.fixture
def clean(tmp_path, monkeypatch):
    """什么都没设：没有 VF_UI_LANG、local.env 是个空的临时文件、系统语言变量全清掉。"""
    for k in ("VF_UI_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(k, raising=False)
    f = tmp_path / "local.env"
    monkeypatch.setenv("VF_LOCAL_ENV", str(f))
    return f


def test_default_is_english(clean):
    assert ui.lang() == "en"


def test_locale_fallback(clean, monkeypatch):
    monkeypatch.setenv("LANG", "zh_CN.UTF-8")
    assert ui.lang() == "zh"
    monkeypatch.setenv("LC_ALL", "ja_JP.UTF-8")                 # 第一个有值的说了算：LC_ALL > LC_MESSAGES > LANG
    assert ui.lang() == "en"
    monkeypatch.setenv("LC_ALL", "")
    monkeypatch.setenv("LC_MESSAGES", "zh_TW.UTF-8")
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert ui.lang() == "zh"


def test_local_env_beats_locale_and_env_beats_file(clean, monkeypatch):
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    clean.write_text("# 注释\nVF_UI_LANG = \"zh\"\n", "utf-8")
    assert ui.lang() == "zh"
    monkeypatch.setenv("VF_UI_LANG", "en")
    assert ui.lang() == "en"
    monkeypatch.setenv("VF_UI_LANG", "zh-CN")
    assert ui.lang() == "zh"


def test_t_picks_by_language(clean, monkeypatch):
    monkeypatch.setenv("VF_UI_LANG", "zh")
    assert ui.t("中文", "English") == "中文"
    monkeypatch.setenv("VF_UI_LANG", "en")
    assert ui.t("中文", "English") == "English"


def _produce_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")

    def add(name, fn, slug=True, **kw):
        sp = sub.add_parser(name, **kw)
        sp.set_defaults(fn=fn)
        return sp
    cli_hot.register(sub, add)
    return p


def test_from_takes_english_step_names():
    steps = cli_hot.produce_steps()
    assert sorted(cli_hot.STEP_ALIASES.values()) == sorted(steps)          # 每一步正好一个英文名
    p = _produce_parser()
    for alias, zh in cli_hot.STEP_ALIASES.items():
        assert p.parse_args(["hot", "produce", "--from", alias]).restart == zh
        assert p.parse_args(["hot", "produce", "--from", alias.upper()]).restart == zh
        assert p.parse_args(["hot", "produce", "--from", zh]).restart == zh  # 中文名照样认
    with pytest.raises(SystemExit):
        p.parse_args(["hot", "produce", "--from", "nonsense"])


def test_help_lists_both_names(monkeypatch, capsys):
    monkeypatch.setenv("VF_UI_LANG", "en")
    with pytest.raises(SystemExit):
        _produce_parser().parse_args(["hot", "produce", "--help"])
    out = " ".join(capsys.readouterr().out.split())
    assert all(f"{alias} ({zh})" in out for alias, zh in cli_hot.STEP_ALIASES.items())


def test_no_voice_in_english_points_at_pages_that_exist(monkeypatch):
    monkeypatch.setenv("VF_UI_LANG", "en")
    text = catalog.no_voice()
    assert text.startswith("No voice is available") and "./setup-voice.sh" in text
    pages = re.findall(r"\.claude/skills/\S+?\.md", text)
    assert len(pages) == 2
    for page in pages:
        assert (ROOT / page).is_file(), page                                   # 主仓库和公开版摆法不同，两边都得指到真有的那页
        assert not CJK.search(page), page                                      # 英文界面指英文页
    monkeypatch.setenv("VF_UI_LANG", "zh")
    for page in re.findall(r"\.claude/skills/\S+?\.md", catalog.no_voice()):
        assert (ROOT / page).is_file(), page


def test_doctor_speaks_english(clean, monkeypatch):
    monkeypatch.setenv("VF_UI_LANG", "en")
    lines = []
    doctor.run(lines.append)
    heads = [ln for ln in lines if not ln.startswith(" ")]
    assert heads[:3] == ["Required (no video without these)", "Voice (the first one that works, in order)", "Optional (videos work without these)"]
    assert heads[-1].startswith("All set.") or "required item(s) missing" in heads[-1]
    assert not [ln for ln in heads if CJK.search(ln)]


def test_setup_voice_script_follows_the_same_rule(clean, tmp_path):
    def run(**env):
        base = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "VF_LOCAL_ENV": str(clean)}
        return subprocess.run(["sh", str(ROOT / "setup-voice.sh"), "--no-such-option"], capture_output=True, text=True,
                              env={**base, **env}).stderr
    assert run().startswith("Voice setup failed: unknown option")
    assert run(LANG="zh_CN.UTF-8").startswith("安装失败：不认识的参数")
    clean.write_text("VF_UI_LANG=en\n", "utf-8")
    assert run(LANG="zh_CN.UTF-8").startswith("Voice setup failed")
    assert run(LANG="en_US.UTF-8", VF_UI_LANG="zh").startswith("安装失败")
