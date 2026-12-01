"""可选的配音音色清单——抖音、剪映上最常见的那批原声，谁拿到技能都能按名字选。

清单和试听文件跟着技能走：.claude/skills/millen-vfreel/声音/清单.json、试听/<名字>.m4a、全部原声试听.mp4。
选哪个是每个人自己的事，不写进技能：
    一条片单独指定：script.json 里写  "voice_pick": "解说小帅"
    这台机器的默认：tools/voices.py use 解说小帅   （存在 ~/.config/vidfactory/voice.txt）
    临时换一次：    环境变量 VF_VOICE=解说小帅
清单里的音色要那一家的钥匙（见清单里的「钥匙」和 5-sound.md）。
同样的三种写法也能选本机开源模型自带的预置音色（ryan、uncle_fu、vivian…，见下面 PRESETS；./setup-voice.sh 一条命令装好，不用钥匙），
和这台机器自己存的本机声音（本机配音模型目录 voices/ 里的名字）。
什么都没选、或者选的用不了时，auto_voice() 按固定顺序往下找第一个能用的，并把原因记下来。
"""
from __future__ import annotations
import json
import os
import shutil
from pathlib import Path
from ..util import StageError

DIR = Path(__file__).resolve().parents[2] / ".claude/skills/millen-vfreel/声音"
PICK_FILE = Path(os.environ.get("VF_VOICE_FILE") or Path.home() / ".config/vidfactory/voice.txt")


def load() -> dict:
    return json.loads((DIR / "清单.json").read_text("utf-8"))


def entries() -> list[dict]:
    return load()["音色"]


def find(name: str) -> dict:
    """按剪映里的名字、官方名或官方编号找；找不到就把能选的名字列出来。"""
    want = str(name or "").strip()
    rows = entries()
    for key in ("名字", "编号", "官方名"):
        for v in rows:
            if want and v[key] == want:
                return v
    raise StageError(f"清单里没有「{name}」这个音色。能选的：{'、'.join(v['名字'] for v in rows)}")


def voice(entry: dict, speed: float = 1.0) -> dict:
    """换成 script.json 里 voice 那一格的写法。语速是服务端原生语速，不是事后拉伸。"""
    return {"provider": entry["提供方"], "speaker": entry["编号"], "speed": speed}


def ready(entry: dict) -> str:
    """这个音色现在能不能用：能用返回空字符串，不能用返回一句原因（缺哪把钥匙）。"""
    from . import get
    return get(entry["提供方"]).ready(entry["编号"])


def local_names() -> list[str]:
    """这台机器自己存的本机声音（千问复刻版，在本机配音模型目录的 voices/ 里），按名字也能选。不跟着技能走。"""
    from . import qwen3_clone
    d = qwen3_clone.VOICES
    return sorted(p.name for p in d.iterdir() if (p / "ref.wav").exists() and (p / "ref.txt").exists()) if d.exists() else []


# 本机开源配音模型（Qwen3-TTS CustomVoice，Apache-2.0）自带的预置说话人。名字是模型里的编号；说明照官方模型页翻的。
# 官方建议每个说话人读自己的母语效果最好；ryan 的母语是英语，读中文是这条流水线实测用过的，所以仍是默认。
PRESETS = {
    "ryan": "男｜有冲劲、节奏感强（没选音色时的默认）",
    "uncle_fu": "男｜年长，低沉醇厚",
    "aiden": "男｜阳光，中频清亮",
    "vivian": "女｜年轻，明亮、略带锋芒",
    "serena": "女｜年轻，温暖柔和",
    "dylan": "男｜年轻，北京口音",
    "eric": "男｜活泼，成都口音、略沙（读出来是四川话，听写核对对不上，每句会重读几次）",
    "ono_anna": "女｜俏皮，日语母语（日文片没选音色时的默认）",
    "sohee": "女｜温暖，韩语母语",
}
INSTALL_LOCAL = "没装本机配音模型（Apple 芯片的 Mac 跑一条命令就装好：./setup-voice.sh）"


def preset_ready() -> str:
    """本机预置音色现在能不能用：能用返回空字符串，不能用返回一句原因。"""
    from . import qwen3
    return "" if not qwen3.ready() else INSTALL_LOCAL


def resolve(name: str, speed: float = 1.0) -> dict:
    """按名字换成 voice 那一格：本机声音直接用；清单里的音色要那一家的钥匙在，不在就报错——人点了名的音色不许悄悄换成别的。"""
    from . import qwen3_clone
    name = str(name or "").strip()
    if name and (qwen3_clone.VOICES / name / "ref.wav").exists():
        return {"provider": "qwen3_clone", "name": name}
    if name in PRESETS:
        why = preset_ready()
        if why:
            raise StageError(f"选的预置音色「{name}」现在用不了：{why}")
        return {"provider": "qwen3", "speaker": name}
    entry = find(name)
    why = ready(entry)
    if why:
        raise StageError(f"选的音色「{entry['名字']}」现在用不了：{why}")
    return voice(entry, speed)


def picked() -> str:
    """这台机器选的默认音色名；没选过返回空字符串。"""
    name = os.environ.get("VF_VOICE", "").strip()
    if not name and PICK_FILE.exists():
        name = PICK_FILE.read_text("utf-8").strip()
    return name


def pick(name: str) -> dict | None:
    """把默认音色记下来（传空字符串 = 取消，回到本机声音）。"""
    if not str(name or "").strip():
        PICK_FILE.unlink(missing_ok=True)
        return None
    if str(name).strip() in local_names():          # 本机声音：记名字就行
        entry = {"名字": str(name).strip(), "提供方": "qwen3_clone", "编号": str(name).strip()}
    elif str(name).strip() in PRESETS:              # 本机开源模型自带的预置音色
        entry = {"名字": str(name).strip(), "提供方": "qwen3", "编号": str(name).strip()}
    else:
        entry = find(name)
    PICK_FILE.parent.mkdir(parents=True, exist_ok=True)
    PICK_FILE.write_text(entry["名字"] + "\n", "utf-8")
    return entry


LOCAL_DEFAULT = "新闻播音腔"          # 本机配音模型目录 voices/ 里有这个名字，就是没选音色时的默认声音
PRESET = {"provider": "qwen3", "speaker": "ryan"}
SAY = {"provider": "say", "voice": "Tingting", "rate": 240}   # 190 实测约 3.7 字/秒，像念稿；240 接近快口播
NO_VOICE = """这台机器上没有能用的声音。三条路任选一条：
  1. 免费的本机开源声音（推荐，Apple 芯片的 Mac）：在仓库根目录跑 ./setup-voice.sh，一条命令装好，约 4.5GB；
     想用自己的声音，再看 .claude/skills/millen-vfreel/voice/your-own-voice.md；
  2. 付费官方音色（一条片约一毛钱，任何系统都能用）：按 .claude/skills/millen-vfreel/voice/paid-voices.md 开通，把钥匙放进 ~/.config/vidfactory/ 下的文件；
  3. 系统朗读（只够试跑）：macOS 自带 say；Linux 装 espeak-ng（Ubuntu：sudo apt install espeak-ng）。这台机器上两个都没找到。
装好后跑 ./vf doctor 看「声音」那一块。"""


def auto_voice(pick: str = "", speed: float = 1.0, preset: dict | None = None, local_voice: dict | None = None,
               lang: str = "zh") -> tuple[dict, dict]:
    """这条片用哪个声音，外加一份记录 {选的, 实际, 退回原因}——选了甲却用乙出片，不能只在日志里说一句。
    顺序：选的（这条片的 voice_pick > 这台机器选的默认）→ 本机默认声音 → 本机预置音色 → 已放钥匙的官方音色 → 系统自带朗读；都没有就停下说清三条路。
    preset / local_voice：出片程序可以给本机预置音色和本机默认声音带上自己的语速、口吻设置。
    lang：这条片的语言（zh / en / ja）。英文、日文片只在「本机预置音色 → 系统朗读」里找，见 foreign_voice。"""
    from . import qwen3, qwen3_clone
    from .. import lang as _lang
    if _lang.code(lang) != "zh":
        return foreign_voice(pick, _lang.code(lang), preset)
    name = str(pick or "").strip() or picked()
    why: list[str] = []
    done = lambda v, shown: ({**v}, {"选的": name, "实际": shown, "退回原因": "；".join(why)})
    if name and (qwen3_clone.VOICES / name / "ref.wav").exists():      # 点名要这台机器自己存的本机声音
        return done({"provider": "qwen3_clone", "name": name}, name)
    if name in PRESETS:                                                # 点名要本机开源模型自带的某个预置音色
        bad = preset_ready()
        if not bad:
            return done({**(preset or PRESET), "speaker": name}, f"预置音色 {name}")
        why.append(f"选的预置音色「{name}」现在用不了：{bad}")
    elif name:
        try:
            entry = find(name)
            bad = ready(entry)
            if not bad:
                return done(voice(entry, speed), f"{entry['名字']}（{entry['编号']}）")
            why.append(f"选的音色「{entry['名字']}」现在用不了：{bad}")
        except StageError as e:
            why.append(str(e))
    if (qwen3_clone.VOICES / LOCAL_DEFAULT / "ref.wav").exists():
        return done(local_voice or {"provider": "qwen3_clone", "name": LOCAL_DEFAULT}, LOCAL_DEFAULT)
    why.append(f"本机也没有「{LOCAL_DEFAULT}」这个声音")
    if not qwen3.ready():
        p = preset or PRESET
        return done(p, f"预置音色 {p.get('speaker', '')}".strip())
    why.append(INSTALL_LOCAL)
    for entry in entries():                                            # 清单按把握从高到低排，取第一个钥匙在的
        if not ready(entry):
            return done(voice(entry, speed), f"{entry['名字']}（{entry['编号']}）")
    why.append("没放任何一家官方音色的钥匙")
    if shutil.which("say") or shutil.which("espeak-ng"):
        return done(SAY, "系统自带朗读（只够试跑）")
    raise StageError(NO_VOICE)


def foreign_voice(pick: str, lang: str, preset: dict | None = None) -> tuple[dict, dict]:
    """英文、日文片用哪个声音。清单里的官方音色和本机复刻的声音都是中文的，不拿来读外语；
    顺序：点名的本机预置音色 → 这种语言默认的预置音色（英文 ryan、日文 ono_anna）→ 系统朗读里这种语言的嗓子。"""
    from . import qwen3
    from .. import lang as _lang
    name = str(pick or "").strip() or picked()
    why: list[str] = []
    done = lambda v, shown: ({**v}, {"选的": name, "实际": shown, "退回原因": "；".join(why)})
    base = {k: v for k, v in (preset or PRESET).items() if k not in ("instruct", "tempo")}
    base = {**base, "provider": "qwen3", "instruct": _lang.INSTRUCT[lang], "lang": lang, "onepass": False}
    bad = preset_ready()
    if name and name not in PRESETS:
        why.append(f"选的「{name}」是中文音色，这条片是{_lang.NAMES[lang]}，没用它")
    if not bad:
        speaker = name if name in PRESETS else _lang.SPEAKER[lang]
        return done({**base, "speaker": speaker}, f"预置音色 {speaker}（{_lang.NAMES[lang]}）")
    why.append(INSTALL_LOCAL)
    voice_name, espeak, rate = _lang.SAY[lang]
    if shutil.which("say") or shutil.which("espeak-ng"):
        return done({"provider": "say", "voice": voice_name, "espeak": espeak, "rate": rate, "lang": lang},
                    f"系统自带朗读（{_lang.NAMES[lang]}，只够试跑）")
    raise StageError(NO_VOICE)
