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
import functools
import importlib.util
import json
import os
import shutil
from pathlib import Path
from .. import ui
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
    raise StageError(ui.t(f"清单里没有「{name}」这个音色。能选的：{'、'.join(v['名字'] for v in rows)}",
                          f"No voice named \"{name}\" in the list. You can pick: {', '.join(v['名字'] for v in rows)}"))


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
PRESETS_EN = {          # 同上，给英文界面看
    "ryan": "male | energetic, strong rhythm (the default when no voice is picked)",
    "uncle_fu": "male | older, deep and mellow",
    "aiden": "male | sunny, clear mid range",
    "vivian": "female | young, bright, a little edgy",
    "serena": "female | young, warm and soft",
    "dylan": "male | young, Beijing accent",
    "eric": "male | lively, Chengdu accent, slightly husky (reads Sichuanese; the transcript check often fails, so lines get re-read)",
    "ono_anna": "female | playful, native Japanese (the default for Japanese videos)",
    "sohee": "female | warm, native Korean",
}
LANG_EN = {"zh": "Chinese", "en": "English", "ja": "Japanese"}


@functools.lru_cache(maxsize=1)
def _doc_pages():
    """tools/doc_pages.py：技能页三种语言在主仓库和公开版里各摆在哪。读不到返回 None。"""
    f = Path(__file__).resolve().parents[2] / "tools" / "doc_pages.py"
    try:
        spec = importlib.util.spec_from_file_location("_vf_doc_pages", f)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except (OSError, AttributeError, ImportError):
        return None


def page(en: str) -> str:
    """技能里一页的路径（相对仓库根），按界面语言挑那一份。en 是英文页名，如 voice/paid-voices.md。
    主仓库（英文在 en/、中文在根上）和公开版（英文在根上、中文在 zh/）摆法不同，挑这台机器上真有的那份。"""
    root = Path(__file__).resolve().parents[2]
    dp = _doc_pages()
    zh = dict(dp.SKILL_PAGES).get(en) if dp else None
    if not zh:
        return f".claude/skills/millen-vfreel/{en}"
    want = ui.lang()
    for lang in (want, "en" if want == "zh" else "zh"):
        for rel in (dp.public(lang, en, zh, "skill"), dp.main_repo(lang, en, zh, "skill")):   # 先认公开版：主仓库里没有公开版的目录
            if (root / rel).is_file():
                return rel.as_posix()
    return dp.public(want, en, zh, "skill").as_posix()


def install_local() -> str:
    return ui.t("没装本机配音模型（Apple 芯片的 Mac 跑一条命令就装好：./setup-voice.sh）",
                "local voice model not installed (on an Apple silicon Mac, run ./setup-voice.sh)")


def preset_ready() -> str:
    """本机预置音色现在能不能用：能用返回空字符串，不能用返回一句原因。"""
    from . import qwen3
    return "" if not qwen3.ready() else install_local()


def resolve(name: str, speed: float = 1.0) -> dict:
    """按名字换成 voice 那一格：本机声音直接用；清单里的音色要那一家的钥匙在，不在就报错——人点了名的音色不许悄悄换成别的。"""
    from . import qwen3_clone
    name = str(name or "").strip()
    if name and (qwen3_clone.VOICES / name / "ref.wav").exists():
        return {"provider": "qwen3_clone", "name": name}
    if name in PRESETS:
        why = preset_ready()
        if why:
            raise StageError(ui.t(f"选的预置音色「{name}」现在用不了：{why}", f"The preset voice \"{name}\" cannot be used now: {why}"))
        return {"provider": "qwen3", "speaker": name}
    entry = find(name)
    why = ready(entry)
    if why:
        raise StageError(ui.t(f"选的音色「{entry['名字']}」现在用不了：{why}", f"The voice \"{entry['名字']}\" cannot be used now: {why}"))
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


def local_default() -> str:
    """没选音色时先用的本机声音：这台机器在 local.env（或环境变量）里用 VF_LOCAL_VOICE 写的名字，
    即本机配音模型目录 voices/ 下的文件夹名。没写就跳过这一步，不提示（12-04：别把一台机器的声音名写死在代码里）。"""
    from .. import local
    return local.get("VF_LOCAL_VOICE")


PRESET = {"provider": "qwen3", "speaker": "ryan"}
SAY = {"provider": "say", "voice": "Tingting", "rate": 240}   # 190 实测约 3.7 字/秒，像念稿；240 接近快口播


def no_voice() -> str:
    """一个能用的声音都没有时说的话。提到的技能页按界面语言、按这里的摆法（主仓库 / 公开版）挑真有的那份。"""
    own, paid = page("voice/your-own-voice.md"), page("voice/paid-voices.md")
    return ui.t(f"""这台机器上没有能用的声音。三条路任选一条：
  1. 免费的本机开源声音（推荐，Apple 芯片的 Mac）：在仓库根目录跑 ./setup-voice.sh，一条命令装好，约 4.5GB；
     想用自己的声音，再看 {own}；
  2. 付费官方音色（一条片约一毛钱，任何系统都能用）：按 {paid} 开通，把钥匙放进 ~/.config/vidfactory/ 下的文件；
  3. 系统朗读（只够试跑）：macOS 自带 say；Linux 装 espeak-ng（Ubuntu：sudo apt install espeak-ng）。这台机器上两个都没找到。
装好后跑 ./vf doctor 看「声音」那一块。""", f"""No voice is available on this machine. Pick one of three ways:
  1. Free local open-source voice (recommended, Apple silicon Mac): run ./setup-voice.sh in the repo root. One command, about 4.5 GB.
     To use your own voice, then read {own}.
  2. Paid official voices (about 0.1 yuan per video, any OS): follow {paid} and put the key in a file under ~/.config/vidfactory/.
  3. System speech (good for a test run only): macOS has say built in; on Linux install espeak-ng (Ubuntu: sudo apt install espeak-ng). Neither was found here.
Then run ./vf doctor and check the "Voice" section.""")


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
    done = lambda v, shown: ({**v}, {"选的": name, "实际": shown, "退回原因": ui.t("；", "; ").join(why)})
    if name and (qwen3_clone.VOICES / name / "ref.wav").exists():      # 点名要这台机器自己存的本机声音
        return done({"provider": "qwen3_clone", "name": name}, name)
    if name in PRESETS:                                                # 点名要本机开源模型自带的某个预置音色
        bad = preset_ready()
        if not bad:
            return done({**(preset or PRESET), "speaker": name}, ui.t(f"预置音色 {name}", f"preset voice {name}"))
        why.append(ui.t(f"选的预置音色「{name}」现在用不了：{bad}", f"the preset voice \"{name}\" cannot be used now: {bad}"))
    elif name:
        try:
            entry = find(name)
            bad = ready(entry)
            if not bad:
                return done(voice(entry, speed), f"{entry['名字']}（{entry['编号']}）")
            why.append(ui.t(f"选的音色「{entry['名字']}」现在用不了：{bad}", f"the voice \"{entry['名字']}\" cannot be used now: {bad}"))
        except StageError as e:
            why.append(str(e))
    default = local_default()
    if default and (qwen3_clone.VOICES / default / "ref.wav").exists():
        return done({**(local_voice or {"provider": "qwen3_clone"}), "name": default}, default)
    if default:
        why.append(ui.t(f"VF_LOCAL_VOICE 写的本机声音「{default}」不在 voices/ 里", f"the local voice \"{default}\" set in VF_LOCAL_VOICE is not in voices/"))
    if not qwen3.ready():
        p = preset or PRESET
        return done(p, ui.t(f"预置音色 {p.get('speaker', '')}", f"preset voice {p.get('speaker', '')}").strip())
    why.append(install_local())
    for entry in entries():                                            # 清单按把握从高到低排，取第一个钥匙在的
        if not ready(entry):
            return done(voice(entry, speed), f"{entry['名字']}（{entry['编号']}）")
    why.append(ui.t("没放任何一家官方音色的钥匙", "no key for any paid voice provider"))
    if shutil.which("say") or shutil.which("espeak-ng"):
        return done(SAY, ui.t("系统自带朗读（只够试跑）", "system speech (test runs only)"))
    raise StageError(no_voice())


def foreign_voice(pick: str, lang: str, preset: dict | None = None) -> tuple[dict, dict]:
    """英文、日文片用哪个声音。清单里的官方音色和本机复刻的声音都是中文的，不拿来读外语；
    顺序：点名的本机预置音色 → 这种语言默认的预置音色（英文 ryan、日文 ono_anna）→ 系统朗读里这种语言的嗓子。"""
    from . import qwen3
    from .. import lang as _lang
    name = str(pick or "").strip() or picked()
    why: list[str] = []
    done = lambda v, shown: ({**v}, {"选的": name, "实际": shown, "退回原因": ui.t("；", "; ").join(why)})
    base = {k: v for k, v in (preset or PRESET).items() if k not in ("instruct", "tempo")}
    base = {**base, "provider": "qwen3", "instruct": _lang.INSTRUCT[lang], "lang": lang, "onepass": False}
    bad = preset_ready()
    if name and name not in PRESETS:
        why.append(ui.t(f"选的「{name}」是中文音色，这条片是{_lang.NAMES[lang]}，没用它",
                        f"\"{name}\" is a Chinese voice and this video is in {LANG_EN[lang]}, so it was not used"))
    if not bad:
        speaker = name if name in PRESETS else _lang.SPEAKER[lang]
        return done({**base, "speaker": speaker}, ui.t(f"预置音色 {speaker}（{_lang.NAMES[lang]}）", f"preset voice {speaker} ({LANG_EN[lang]})"))
    why.append(install_local())
    voice_name, espeak, rate = _lang.SAY[lang]
    if shutil.which("say") or shutil.which("espeak-ng"):
        return done({"provider": "say", "voice": voice_name, "espeak": espeak, "rate": rate, "lang": lang},
                    ui.t(f"系统自带朗读（{_lang.NAMES[lang]}，只够试跑）", f"system speech ({LANG_EN[lang]}, test runs only)"))
    raise StageError(no_voice())
