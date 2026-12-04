import base64
from pages import zh_page
import json

import pytest

from vidfactory.hot import produce
from vidfactory.tts import azure, catalog, get, qwen3, qwen3_clone, volc
from vidfactory.util import StageError


@pytest.fixture
def no_keys(tmp_path, monkeypatch):
    for k in ("VOLC_TTS_API_KEY", "VOLC_TTS_APP_ID", "VOLC_TTS_ACCESS_KEY", "VOLC_TTS_CLUSTER", "AZURE_TTS_KEY", "AZURE_TTS_REGION", "VF_VOICE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(volc, "KEY_FILE", tmp_path / "volc.env")
    monkeypatch.setattr(azure, "KEY_FILE", tmp_path / "azure.env")
    monkeypatch.setattr(catalog, "PICK_FILE", tmp_path / "voice.txt")
    monkeypatch.setattr(qwen3, "ready", lambda: "")        # 当作装了本机配音模型（不看这台机器真装没装）
    monkeypatch.setenv("VF_LOCAL_ENV", str(tmp_path / "local.env"))     # 不读这台机器自己的本机设置（外置盘插没插不该影响测试）
    monkeypatch.delenv("VF_QWEN3_HOME", raising=False)
    return tmp_path


def test_catalog_is_complete_and_every_voice_has_a_sample():
    rows = catalog.entries()
    assert len(rows) >= 20 and len({v["名字"] for v in rows}) == len(rows) and len({v["编号"] for v in rows}) == len(rows)
    for v in rows:
        assert get(v["提供方"]) in (volc, azure)
        assert v["试听来源"]["地址"].startswith("https://") and v["试听来源"]["谁放的"]    # 录音不跟仓库走，只记公开地址，要听现取
        f = catalog.DIR / v["试听"]
        assert not f.exists() or f.stat().st_size > 10_000, v["名字"]
        assert v["男女"] and v["用途"] and v["官方名"] and v["和剪映里的关系"]
        assert v["费用"]                                                             # 给别人用：每个音色都写清要花多少
        assert not v["名字"].startswith("学_")                                       # 清单里只放官方原声
    assert zh_page("voice/paid-voices.md").exists()
    assert "1000 元" in catalog.find("解说小帅")["费用"] and "赠送" in catalog.find("沉稳解说")["费用"]   # 官方赠送名单里有擎苍，没有解说小帅
    assert set(catalog.load()["钥匙"]) == {v["提供方"] for v in rows}


def test_find_by_any_name_and_voice_block():
    v = catalog.find("解说小帅")
    assert v["编号"] == "BV411_streaming" and catalog.find("BV411_streaming") is not None and catalog.find("影视解说小帅")["名字"] == "解说小帅"
    assert catalog.find("沉稳解说")["编号"] == "BV701_streaming"                     # 剪映的沉稳解说 = 官方的擎苍
    assert catalog.voice(v, 1.15) == {"provider": "volc", "speaker": "BV411_streaming", "speed": 1.15}
    assert catalog.voice(catalog.find("云希"))["provider"] == "azure"
    with pytest.raises(StageError, match="解说小帅"):                                 # 找不到时把能选的列出来
        catalog.find("学_解说小帅")


def test_pick_is_personal_and_env_wins(no_keys, monkeypatch):
    assert catalog.picked() == ""
    assert catalog.pick("影视解说小帅")["名字"] == "解说小帅" and catalog.picked() == "解说小帅"
    monkeypatch.setenv("VF_VOICE", "云希")
    assert catalog.picked() == "云希"
    monkeypatch.delenv("VF_VOICE")
    catalog.pick("")
    assert catalog.picked() == "" and not catalog.PICK_FILE.exists()
    with pytest.raises(StageError):
        catalog.pick("没有这个")


def test_ready_says_which_key_is_missing(no_keys, monkeypatch):
    old, new, ms = catalog.find("解说小帅"), catalog.find("悬疑解说"), catalog.find("云希")
    assert "VOLC_TTS_APP_ID" in catalog.ready(old) and "VOLC_TTS_API_KEY" in catalog.ready(new) and "AZURE_TTS_KEY" in catalog.ready(ms)
    monkeypatch.setenv("VOLC_TTS_API_KEY", "k")            # 新版一把钥匙够；老版音色还得要 APP_ID + ACCESS_KEY
    assert catalog.ready(new) == "" and catalog.ready(old)
    monkeypatch.setenv("VOLC_TTS_APP_ID", "1"); monkeypatch.setenv("VOLC_TTS_ACCESS_KEY", "t")
    assert catalog.ready(old) == ""
    monkeypatch.setenv("AZURE_TTS_KEY", "k"); monkeypatch.setenv("AZURE_TTS_REGION", "eastasia")
    assert catalog.ready(ms) == ""


def test_hot_voice_uses_the_pick_only_when_its_key_is_there(no_keys, monkeypatch, capsys):
    monkeypatch.setattr(qwen3_clone, "VOICES", no_keys / "voices")
    assert produce.hot_voice() == produce.OLD_FAST_VOICE                       # 没选：照旧
    catalog.pick("解说小帅")
    assert produce.hot_voice() == produce.OLD_FAST_VOICE                       # 选了但没钥匙：片子照出，说清原因
    assert "解说小帅" in capsys.readouterr().out
    monkeypatch.setenv("VOLC_TTS_APP_ID", "1"); monkeypatch.setenv("VOLC_TTS_ACCESS_KEY", "t")
    assert produce.hot_voice() == {"provider": "volc", "speaker": "BV411_streaming", "speed": produce.HOT_SPEED}
    monkeypatch.setenv("VOLC_TTS_API_KEY", "k")
    assert produce.hot_voice("悬疑解说")["speaker"] == "zh_male_xuanyijieshuo_uranus_bigtts"   # 这条片单独指定的优先
    assert produce.hot_voice("瞎写的名字") == produce.OLD_FAST_VOICE
    d = no_keys / "voices" / "我的声音"                                  # 这台机器自己存的本机声音：点名就用，不用钥匙
    d.mkdir(parents=True); (d / "ref.wav").write_bytes(b"x"); (d / "ref.txt").write_text("字", "utf-8")
    assert produce.hot_voice("我的声音") == {"provider": "qwen3_clone", "name": "我的声音"}
    assert catalog.local_names() == ["我的声音"] and catalog.pick("我的声音")["提供方"] == "qwen3_clone"
    assert produce.hot_voice() == {"provider": "qwen3_clone", "name": "我的声音"}
    catalog.pick("解说小帅")
    p = no_keys / "script.json"
    p.write_text(json.dumps({"voice_pick": "悬疑解说"}), "utf-8")
    produce.fast_voice(p)
    d = json.loads(p.read_text("utf-8"))
    assert d["voice"]["speaker"] == "zh_male_xuanyijieshuo_uranus_bigtts"
    assert d["voice_report"] == {"选的": "悬疑解说", "实际": "悬疑解说（zh_male_xuanyijieshuo_uranus_bigtts）", "退回原因": ""}
    for k in ("VOLC_TTS_API_KEY", "VOLC_TTS_APP_ID", "VOLC_TTS_ACCESS_KEY"):
        monkeypatch.delenv(k)                                                  # 钥匙没了：片子照出，但记录里写清选的和实际不一样、为什么
    produce.fast_voice(p)
    r = json.loads(p.read_text("utf-8"))["voice_report"]
    assert r["选的"] == "悬疑解说" and r["实际"] != r["选的"] and "VOLC_TTS_API_KEY" in r["退回原因"]


def test_classic_voice_goes_to_the_old_endpoint(no_keys, monkeypatch):
    assert volc.is_classic("BV411_streaming") and not volc.is_classic("zh_male_qingcang_uranus_bigtts")
    b = volc.request_body_v1("你好", "BV411_streaming", "app1", "volcano_tts", speed=1.15, loudness=9)
    assert b["app"] == {"appid": "app1", "token": "access_token", "cluster": "volcano_tts"}
    assert b["audio"]["voice_type"] == "BV411_streaming" and b["audio"]["speed_ratio"] == 1.15 and b["audio"]["volume_ratio"] == 3
    assert b["request"]["operation"] == "query" and b["request"]["text"] == "你好" and len(b["request"]["reqid"]) == 36
    with pytest.raises(StageError, match="太长"):
        volc.request_body_v1("字" * 400, "BV411_streaming", "a", "c")
    assert volc.parse_v1(json.dumps({"code": 3000, "data": base64.b64encode(b"mp3").decode()})) == b"mp3"
    with pytest.raises(StageError, match="下单"):
        volc.parse_v1(json.dumps({"code": 3001, "message": "extract request resource id: get resource id: access denied"}))
    with pytest.raises(StageError, match="VOLC_TTS_APP_ID"):
        volc.classic_keys()
    seen = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"code": 3000, "data": base64.b64encode(b"ok").decode()}).encode()

    def fake(req, timeout=0):
        seen["url"], seen["auth"], seen["body"] = req.full_url, req.get_header("Authorization"), json.loads(req.data)
        return Resp()

    monkeypatch.setenv("VOLC_TTS_APP_ID", "app1"); monkeypatch.setenv("VOLC_TTS_ACCESS_KEY", "tok")
    monkeypatch.setattr(volc.urllib.request, "urlopen", fake)
    assert volc._fetch_v1("你好", "BV411_streaming", 1.0, 1.0, None) == b"ok"
    assert seen["url"] == volc.URL_V1 and seen["auth"] == "Bearer;tok" and seen["body"]["app"]["appid"] == "app1"


def test_azure_ssml_and_keys(no_keys, monkeypatch):
    x = azure.ssml("A&B <好>", "zh-CN-YunxiNeural", 1.15)
    assert "name='zh-CN-YunxiNeural'" in x and "rate='+15%'" in x and "A&amp;B &lt;好&gt;" in x and "xml:lang='zh-CN'" in x
    assert "rate='+0%'" in azure.ssml("好", speed=1.0)
    with pytest.raises(StageError, match="AZURE_TTS_KEY"):
        azure.keys()
    (no_keys / "azure.env").write_text("AZURE_TTS_KEY=k\nAZURE_TTS_REGION=eastasia\n", "utf-8")
    assert azure.keys() == ("k", "eastasia")
    seen = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"RIFFxxxx"

    def fake(req, timeout=0):
        seen["url"], seen["fmt"] = req.full_url, req.get_header("X-microsoft-outputformat")
        return Resp()

    monkeypatch.setattr(azure.urllib.request, "urlopen", fake)
    assert azure._fetch(x) == b"RIFFxxxx"
    assert seen["url"] == "https://eastasia.tts.speech.microsoft.com/cognitiveservices/v1" and seen["fmt"] == "riff-48khz-16bit-mono-pcm"


def test_manual_tts_also_honours_the_pick_and_never_swaps_silently(no_keys, monkeypatch):
    from types import SimpleNamespace
    from vidfactory import cli
    monkeypatch.setattr(qwen3_clone, "VOICES", no_keys / "voices")
    ep = SimpleNamespace(script=no_keys / "script.json")
    def run(raw):
        ep.script.write_text(json.dumps(raw), "utf-8")
        s = SimpleNamespace(voice={"provider": "qwen3", "speaker": "ryan"})
        cli.pick_voice(ep, s)
        return s.voice
    assert run({})["provider"] == "qwen3"                                    # 没选：不动
    assert run({"voice_pick": "解说小帅", "voice_report": {"选的": "解说小帅", "实际": "my-voice", "退回原因": "缺钥匙"}})["provider"] == "qwen3"   # 自动出片定过的不再卡
    with pytest.raises(StageError, match="用不了"):                           # 点了名但没钥匙：停下说清楚，不换声音
        run({"voice_pick": "解说小帅"})
    monkeypatch.setenv("VOLC_TTS_APP_ID", "1"); monkeypatch.setenv("VOLC_TTS_ACCESS_KEY", "t")
    assert run({"voice_pick": "解说小帅", "voice": {"speed": 1.2}}) == {"provider": "volc", "speaker": "BV411_streaming", "speed": 1.2}
    catalog.pick("沉稳解说")
    assert run({})["speaker"] == "BV701_streaming"                           # 这台机器选的默认
    assert run({"voice": {"provider": "say"}})["provider"] == "qwen3"        # 剧本自己写了 voice 那一格：不用机器默认去盖它
    d = no_keys / "voices" / "我的声音甲"; d.mkdir(parents=True); (d / "ref.wav").write_bytes(b"x")
    assert run({"voice_pick": "我的声音甲"}) == {"provider": "qwen3_clone", "name": "我的声音甲"}


def test_auto_voice_walks_down_to_whatever_this_machine_has(no_keys, monkeypatch):
    """别人的机器：没有本机模型、没选音色。有钥匙用官方音色，没钥匙用系统朗读，都没有就停下说清三条路。"""
    monkeypatch.setattr(qwen3_clone, "VOICES", no_keys / "voices")
    monkeypatch.setattr(qwen3, "ready", lambda: "找不到模型")
    monkeypatch.setattr(catalog.shutil, "which", lambda name: "/usr/bin/say")
    v, r = catalog.auto_voice()
    assert v == catalog.SAY and r["实际"].startswith("系统自带朗读")
    assert "没装本机配音模型" in r["退回原因"] and "钥匙" in r["退回原因"]             # 用了系统朗读，交片时看得到为什么
    monkeypatch.setenv("AZURE_TTS_KEY", "k"); monkeypatch.setenv("AZURE_TTS_REGION", "eastasia")
    v, r = catalog.auto_voice()
    assert v["provider"] == "azure" and "没装本机配音模型" in r["退回原因"]              # 放了哪家的钥匙就用哪家清单里排最前的
    monkeypatch.delenv("AZURE_TTS_KEY"); monkeypatch.setattr(catalog.shutil, "which", lambda name: None)
    with pytest.raises(StageError, match="三条路"):
        catalog.auto_voice()
    with pytest.raises(StageError, match="三条路"):
        produce.hot_voice_report()                                                    # 自动出片同一条顺序
    assert "三条路" in produce.voice_gate()


def test_manual_tts_finds_a_voice_itself_and_writes_it_back(no_keys, monkeypatch):
    from types import SimpleNamespace
    from vidfactory import cli
    monkeypatch.setattr(qwen3_clone, "VOICES", no_keys / "voices")
    monkeypatch.setattr(qwen3, "ready", lambda: "找不到模型")
    monkeypatch.setattr(catalog.shutil, "which", lambda name: "/usr/bin/say")
    ep = SimpleNamespace(script=no_keys / "script.json")
    ep.script.write_text(json.dumps({"slug": "x", "lines": []}), "utf-8")
    s = SimpleNamespace(voice={"provider": "qwen3", "speaker": "ryan"})
    cli.pick_voice(ep, s)
    saved = json.loads(ep.script.read_text("utf-8"))
    assert s.voice == catalog.SAY == saved["voice"] and saved["voice_report"]["实际"].startswith("系统自带朗读")
    monkeypatch.setenv("AZURE_TTS_KEY", "k"); monkeypatch.setenv("AZURE_TTS_REGION", "eastasia")
    s2 = SimpleNamespace(voice=saved["voice"])
    cli.pick_voice(ep, s2)
    assert s2.voice == catalog.SAY                                                    # 定过就不再变，重跑还是同一个声音


def test_linux_system_voice_uses_espeak_ng(tmp_path, monkeypatch):
    """Linux 没有 say：装了 espeak-ng 就拿它当系统朗读，零配置也能试跑一条。"""
    from vidfactory.tts import macos_say
    monkeypatch.setattr(macos_say.shutil, "which", lambda b: "/usr/bin/espeak-ng" if b == "espeak-ng" else None)
    cmds = []
    monkeypatch.setattr(macos_say, "run", lambda cmd, **k: cmds.append(cmd))
    macos_say.synthesize("你好", tmp_path / "a.wav", rate=240)
    assert cmds[0][:5] == ["espeak-ng", "-v", "cmn", "-s", "240"] and cmds[1][0] == "ffmpeg"
    monkeypatch.setattr(macos_say.shutil, "which", lambda b: None)
    with pytest.raises(StageError, match="espeak-ng"):
        macos_say.synthesize("你好", tmp_path / "b.wav")


def test_preset_speakers_of_the_local_open_model_can_be_picked_by_name(no_keys, monkeypatch, capsys):
    """本机开源模型自带的预置音色（ryan、uncle_fu…）和清单里的官方音色一样按名字选；模型没装时说清怎么装，不悄悄换声音。"""
    import sys
    from pathlib import Path
    monkeypatch.setattr(qwen3_clone, "VOICES", no_keys / "voices")
    assert "ryan" in catalog.PRESETS and catalog.PRESET["speaker"] in catalog.PRESETS
    assert not set(catalog.PRESETS) & {v["名字"] for v in catalog.entries()}             # 不和官方音色重名
    assert catalog.resolve("uncle_fu") == {"provider": "qwen3", "speaker": "uncle_fu"}
    v, r = produce.hot_voice_report("vivian")                                            # 自动出片：只换说话人，口吻和语速照热点片的来
    assert v == {**produce.OLD_FAST_VOICE, "speaker": "vivian"} and r["实际"] == "预置音色 vivian" and not r["退回原因"]
    assert catalog.pick("serena")["提供方"] == "qwen3" and catalog.picked() == "serena"
    assert catalog.auto_voice()[0]["speaker"] == "serena"                                # 这台机器选的默认
    monkeypatch.setattr(qwen3, "ready", lambda: "找不到模型")
    with pytest.raises(StageError, match=r"setup-voice\.sh"):                            # 点了名但没装：停下，告诉人一条命令装好
        catalog.resolve("uncle_fu")
    monkeypatch.setattr(catalog.shutil, "which", lambda name: "/usr/bin/say")
    v, r = catalog.auto_voice("uncle_fu")
    assert v == catalog.SAY and "setup-voice.sh" in r["退回原因"]                         # 自动出片退到别的声音，原因看得到
    sys.path.insert(0, str(Path(catalog.__file__).resolve().parents[2] / "tools"))
    import voices
    voices.list_()
    out = capsys.readouterr().out
    assert "uncle_fu" in out and "setup-voice.sh" in out
    assert zh_page("voice/local-open-voice.md").exists()
    for name in catalog.PRESETS:                                                         # 说明页和代码里的名单对得上
        assert f"`{name}`" in zh_page("voice/local-open-voice.md").read_text("utf-8"), name


def test_setup_voice_script_pins_what_it_installs():
    """一键装本机声音的脚本：模型和包都钉了版本（上游改了文件，装到的还是测过的那一份），装到的目录名就是程序去找的目录名。"""
    import re
    from pathlib import Path
    root = Path(catalog.__file__).resolve().parents[2]
    sh = (root / "setup-voice.sh").read_text("utf-8")
    assert qwen3.MODEL_DIR.name in sh and qwen3_clone.MODEL_DIR.name in sh and "whisper-large-v3-turbo" in sh
    assert len(re.findall(r"^\s*fetch \S+ [0-9a-f]{40} ", sh, re.M)) == 3 and len(re.findall(r"^\s*fetch mlx-community/", sh, re.M)) == 3
    assert '"mlx-audio==' in sh and '"mlx-whisper==' in sh
    assert (root / "setup-voice.sh").stat().st_mode & 0o111
