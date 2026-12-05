"""自动出片：一道选题从剧本做到发布包。

`./vf hot produce --local <选题.json>` 拿一份本地选题直接做，不连任何云端；
带了云端选题工作台（可选外挂）时，不带参数就拉工作台上标了「要做」、本机还没做完的题，每到一步把进度写回去。
一次只做一条，按 剧本 → 配音 → 画面 → 出片 → 自审 → 打包 推进。
规矩全在 .claude/skills/millen-vfreel/，这里不另抄一份：写剧本、排画面、看片交给本机的 claude 命令行（可换，见 _codex），只许写本集目录；机器检查不过就把报错喂回去重写一次，还不过就停在这一步等人。
发布包打好后状态是「待你看」：上传由人手动（平台风控，而且要手动勾「内容由 AI 生成」）。
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import notify
from .. import cover as cover_mod, local, net, picture, ui
from .. import siblings     # 合集里的 millen-plotreel（故事骨架）、millen-tunereel（配乐）：装了就用上
try:
    from . import sync          # 云端选题工作台（可选外挂）。没有这部分时只能用 --local 拿本地选题出片
except ImportError:
    sync = None


ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "hot" / "成片"
STEPS = ["剧本", "配音", "画面", "出片", "自审", "打包"]
STEPS_EN = {"剧本": "script", "配音": "voice", "画面": "shots", "出片": "render", "自审": "review", "打包": "pack"}   # 界面是英文时给人看的步骤名（--from 两种都认，见 cli_hot.py）
REVIEW_ROUNDS = 4   # 看片→挑毛病→改画面→重出，挑不出毛病才交
CODEX_TIMEOUT = 2400
TRIES = 2


def say(msg: str) -> None:
    """进度和结果说给终端听（走 stderr，不混进命令的正式输出）。原来整条流水线一个字不吐，卡住了也只回一个词。"""
    print(ui.t("[成片] ", "[vfreel] ") + msg, file=sys.stderr, flush=True)


ID_OK = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")   # 题目编号会拼进目录名和锁文件名：只收这些字符


def slug_for(topic_id: str, now: float | None = None) -> str:
    day = datetime.fromtimestamp(now or time.time()).strftime("%m%d")   # 本机时区
    tail = re.sub(r"[^a-z0-9]", "", topic_id.lower().removeprefix("t_"))[:8] or "topic"
    return f"hot{day}-{tail}"


def pick_angle(topic: dict) -> tuple[int, dict]:
    """人选了角度就用它；没选用第一个可用角度；都不可用就用第一个（剧本那步会按提醒修）。"""
    angles = (topic.get("insight") or {}).get("角度") or []
    if not angles:
        raise ValueError(ui.t("这题没有角度，做不了", "This topic has no angle (insight.角度), so it cannot be made"))
    choice = topic.get("angle_choice")
    if isinstance(choice, int) and 1 <= choice <= len(angles):
        return choice, angles[choice - 1]
    for i, a in enumerate(angles, 1):
        if a.get("可用"):
            return i, a
    return 1, angles[0]


HEAVY = {"tts", "visuals", "mux", "qa", "publish", "scaffold", "sample"}   # 配音占 GPU、渲染共用 public/episode：同一时间只许一条
_HOLD: list = []


def _vf(*args: str, timeout: int = 3600) -> tuple[bool, str]:
    if args and args[0] in HEAVY:
        WORK.mkdir(parents=True, exist_ok=True)
        with open(WORK / ".重活.lock", "w") as heavy:
            fcntl.flock(heavy, fcntl.LOCK_EX)   # 排队等前一条渲完
            return _vf_run(*args, timeout=timeout)
    return _vf_run(*args, timeout=timeout)


def _vf_run(*args: str, timeout: int = 3600) -> tuple[bool, str]:
    p = subprocess.run([str(ROOT / "vf"), *args], cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return p.returncode == 0, (p.stdout + p.stderr)[-4000:]


AGENT = local.get("VF_PRODUCE_AGENT", "claude")  # 默认用本机的 claude 命令行；想换别的写稿工具，设成一个 Python 文件的路径，里面写 run(task_id, prompt, write_dir, timeout) -> (成没成, 输出)
# 写稿、排画面、看片的模型会读到外面的网页、帖子、图片说明——里面可能藏着冲它来的指令。所以它手里的东西压到最少（11-30 实测过这组参数）：
# 只有读、搜、写文件和跑命令这几样工具，没有上网、没有子代理、不加载任何 MCP；只许读这个仓库；只许写当前这一集的目录；
# 命令只许跑下面这几条 ./vf 子命令（没有 python3、没有任意 shell）。仓库代码它改不了，所以它跑的 ./vf 还是原来那份。
CLAUDE_TOOLS = "Read,Glob,Grep,Write,Edit,Bash"
VF_FOR_AGENT = ("validate", "facts", "scriptlint", "shot", "cover", "asset page", "asset grab")
SECRET_ENV = ("VOLC_TTS_", "AZURE_TTS_", "AWS_", "OPENAI_", "GITHUB_TOKEN", "GH_TOKEN")   # 这些环境变量不带进模型的进程


def claude_cmd(claude: str, prompt: str, write: Path, shell: bool = True, cmds: tuple = VF_FOR_AGENT,
               read: tuple = (), edit: tuple = ()) -> list[str]:
    """无界面跑一次 claude 的完整命令行。write 是它唯一能写的目录；shell=False 时一条命令都不许跑（看片那步）。
    12-01：装了合集里的另外两个技能时，写稿的多给 ./vf plot 和 plotreel 目录的读权限，配乐的只给 ./vf music、./vf validate 和 tunereel 的目录。"""
    allow = [f"Read(/{ROOT}/**)", f"Edit(/{write}/**)"] + [f"Read(/{d}/**)" for d in read] + [f"Edit(/{d}/**)" for d in edit]
    if shell:
        vf = os.path.relpath(ROOT / "vf", write)                       # 在本集目录里就是 ../../vf
        allow += [f"Bash({vf} {sub}:*)" for sub in cmds]
    return [claude, "-p", prompt, "--model", local.claude_model(), "--permission-mode", "acceptEdits",
            "--tools", CLAUDE_TOOLS if shell else "Read,Glob,Grep,Write,Edit", "--allowedTools", *allow, "--strict-mcp-config",
            "--setting-sources", "project"]   # 不加载用户自己的 ~/.claude/settings.json（放行规则、钩子）：权限只按上面这组算


def _claude(task_id: str, prompt: str, write: Path, shell: bool = True, **more) -> tuple[bool, str]:
    """本机 claude 命令行无界面跑一次：当前目录就是 write，权限见 claude_cmd。"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT") + SECRET_ENV)}
    claude = local.claude_bin()
    if not claude:
        return False, ui.t("找不到 claude 命令行（写剧本、排画面、看片这三步要用它）：装好 Claude Code，或用 VF_CLAUDE_BIN 指到它",
                           "The claude command line was not found (the script, shots and review steps need it). Install Claude Code, or point VF_CLAUDE_BIN at it")
    try:
        p = subprocess.run(claude_cmd(claude, prompt, write, shell, **more), cwd=write, env=env, capture_output=True, text=True, timeout=CODEX_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, ui.t(f"{task_id} 超过 {CODEX_TIMEOUT} 秒没写完", f"{task_id} did not finish within {CODEX_TIMEOUT} seconds")
    except OSError as exc:
        return False, ui.t(f"claude 命令行跑不起来（{claude}）：{exc}", f"The claude command line could not start ({claude}): {exc}")
    return p.returncode == 0, (p.stdout + p.stderr)[-2000:]


def _codex(task_id: str, prompt: str, write: Path, **more) -> tuple[bool, str]:
    """写剧本、排画面交给谁：默认本机 claude 命令行；VF_PRODUCE_AGENT 设成一个 Python 文件时用它的 run()。"""
    if AGENT == "claude":
        return _claude(task_id, prompt, write, **more)
    import importlib.util
    plugin = Path(AGENT).expanduser()
    if not plugin.is_file():
        return False, ui.t(f"VF_PRODUCE_AGENT 指的文件不存在：{plugin}（不设就用 claude 命令行）", f"The file VF_PRODUCE_AGENT points to does not exist: {plugin} (leave it unset to use the claude command line)")
    spec = importlib.util.spec_from_file_location("vf_produce_agent", plugin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ok, out = mod.run(task_id, prompt, write, CODEX_TIMEOUT)
    return bool(ok), str(out or "")[-2000:]


# 热点成片的口播：整体偏快、句间几乎不停、收尾不放慢，口吻是新闻评论（慢了像念稿）。
# 没选音色时先用这台机器在 local.env 里用 VF_LOCAL_VOICE 指定的本机声音（voices/ 下的文件夹名；千问复刻版照参考音读，腔调和语速都跟参考音走，不事后拉快）。
# 选了清单里的音色（vidfactory/tts/catalog.py）且钥匙在，就用选的。整条顺序见 catalog.auto_voice。
FAST_VOICE = {"provider": "qwen3_clone"}      # 名字由 catalog.local_default() 填
# 本机没有这个声音时退回本机预置音色 ryan（拉快 1.15 倍），片子照出，说明里会写一句
OLD_FAST_VOICE = {"provider": "qwen3", "speaker": "ryan", "tempo": 1.15,
                  "instruct": "像新闻评论博主口播，语速快，一口气连着讲，句子之间不停顿，干脆有力，有情绪起伏。"}
FAST_PACE = {"hook": 1.05, "build": 1.0, "drop": 1.0, "breath": 1.0, "payoff": 1.0, "pre_drop": 1.0, "pre_payoff": 1.0}
FAST_SILENCE = {"drop": 0.35, "payoff": 0.3, "min_count": 1}


HOT_SPEED = 1.15      # 清单里的官方音色用服务端原生语速，约 5.2–5.8 字/秒


# 下面三样是出片的默认做法，不是规矩：人可以按一条片（script.json 顶层字段）或按这台机器（环境变量 / local.env）改掉。
# 都不设时和以前一模一样。说明在技能页 SKILL.md「默认做法」一节和其中的设置表。
CAPTION_STYLES = ("plain", "keep")      # plain：每句 cap=plain、去掉英文副字幕；keep：照剧本每句自己写的 cap / en
NARRATION_PACES = ("fast", "keep")      # fast：快口播（语速、句间停顿、配乐段落都按快的来）；keep：不动剧本里写的
SPEED_RANGE = (0.5, 2.0)


def _choice(data: dict, key: str, env: str, allowed: tuple[str, ...]) -> str:
    """这条片的 script.json 顶层字段 > 环境变量 / local.env > 默认（allowed 的第一个）。写错了不悄悄猜：说一句，用默认。"""
    raw = data.get(key) if isinstance(data, dict) else None
    where = f"script.json {key}"
    if raw in (None, ""):
        raw, where = local.get(env), env
    v = str(raw or "").strip().lower()
    if not v:
        return allowed[0]
    if v not in allowed:
        print(ui.t(f"{where} 写的「{raw}」不认识（只能是 {' / '.join(allowed)}），这次用默认 {allowed[0]}",
                   f"{where} is \"{raw}\", which is not one of {' / '.join(allowed)}; using the default {allowed[0]}"), flush=True)
        return allowed[0]
    return v


def caption_style(data: dict) -> str:
    """字幕：这条片的 caption_style > VF_CAPTION_STYLE > plain。"""
    return _choice(data, "caption_style", "VF_CAPTION_STYLE", CAPTION_STYLES)


def narration_pace(data: dict) -> str:
    """口播节奏：这条片的 narration_pace > VF_NARRATION_PACE > fast。"""
    return _choice(data, "narration_pace", "VF_NARRATION_PACE", NARRATION_PACES)


def voice_speed(data: dict) -> float:
    """语速倍数：这条片的 voice_speed > VF_VOICE_SPEED > 快口播 1.15（narration_pace=keep 时 1.0，不拉快）。"""
    default = HOT_SPEED if narration_pace(data) == "fast" else 1.0
    raw = data.get("voice_speed") if isinstance(data, dict) else None
    where = "script.json voice_speed"
    if raw in (None, ""):
        raw, where = local.get("VF_VOICE_SPEED"), "VF_VOICE_SPEED"
    if raw in (None, ""):
        return default
    try:
        v = float(raw)
    except (TypeError, ValueError):
        v = -1.0
    if not SPEED_RANGE[0] <= v <= SPEED_RANGE[1]:
        print(ui.t(f"{where} 写的「{raw}」不是 {SPEED_RANGE[0]}–{SPEED_RANGE[1]} 之间的数，这次用默认 {default}",
                   f"{where} is \"{raw}\", not a number from {SPEED_RANGE[0]} to {SPEED_RANGE[1]}; using the default {default}"), flush=True)
        return default
    return v


def hot_voice(pick: str = "", lang: str = "zh", pace: str = "fast", speed: float | None = None) -> dict:
    return hot_voice_report(pick, lang, pace, speed)[0]


def hot_voice_report(pick: str = "", lang: str = "zh", pace: str = "fast", speed: float | None = None) -> tuple[dict, dict]:
    """热点片用哪个声音，外加一份记录 {选的, 实际, 退回原因}。找声音的顺序只写在 vidfactory/tts/catalog.py 的 auto_voice 一处，
    这里只给本机默认声音和本机预置音色带上热点片的语速和口吻。都没有时抛 StageError（说清三条路怎么走）。
    lang：这条片的语言；英文、日文片用那种语言的预置音色（见 catalog.foreign_voice）。
    pace / speed：见 narration_pace、voice_speed。fast 是默认的快口播；keep 时本机声音用模型自己的口吻，speed 不设就不拉快。"""
    from ..tts import catalog
    if speed is None:
        speed = HOT_SPEED if pace == "fast" else 1.0
    if pace == "fast":
        preset = {**OLD_FAST_VOICE, "tempo": speed}
        local_voice = FAST_VOICE
    else:
        preset = {**catalog.PRESET, "tempo": speed} if speed != 1.0 else None
        local_voice = None
    voice, report = catalog.auto_voice(pick, speed, preset=preset, local_voice=local_voice, lang=lang)
    if report["退回原因"]:
        print(ui.t(f"这条片的声音退到「{report['实际']}」：{report['退回原因']}", f"This video falls back to the voice \"{report['实际']}\": {report['退回原因']}"), flush=True)
    return voice, report


def fast_voice(path: Path) -> None:
    """定这条片的声音；默认（narration_pace=fast）再把语速、句间停顿、配乐段落调成快口播。keep 时只定声音，别的照剧本。"""
    if not path.exists():
        return
    data = json.loads(path.read_text("utf-8"))
    from .. import lang as _lang
    pace = narration_pace(data)
    voice, report = hot_voice_report(data.get("voice_pick") or "", _lang.of(data), pace, voice_speed(data))
    data["voice"] = {**voice}
    data["voice_report"] = report          # 自审和交片说明照它写：选的和实际不一样时必须说
    if pace == "fast":
        music = data.setdefault("music", {})
        music["pace"] = {**FAST_PACE}
        music["silence"] = {**FAST_SILENCE}
        for line in data.get("lines", []):
            if not line.get("silent"):
                line["pause_after"] = 0.06 if str(line.get("text", "")).rstrip().endswith(("，", ",", "、")) else 0.12
        extra = _lang.pack(data).pause_extra      # 英文、日文逐句合成，句和句之间停得比中文稍长才不像抢话（语言包定）
        if extra:
            for line in data.get("lines", []):
                if not line.get("silent"):
                    line["pause_after"] = round(float(line["pause_after"]) + extra, 2)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


STOCK_SITES = ("gettyimages", "vcg.com", "vcg.cn", "istockphoto", "shutterstock", "alamy", "dreamstime", "123rf",
               "depositphotos", "icphoto", "quanjing.com", "699pic", "tuchong.com", "huitu.com", "nipic.com",
               "stock.adobe", "photos.com", "reutersconnect", "apimages", "afpforum", "imaginechina")


# 国内站的图排到最后、清单里标出来，有外网图就不用它
CN_SITES = ("weibo.", "sina.", "sinaimg.", "163.com", "126.net", "qq.com", "qpic.cn", "sohu.com", "baidu.", "bdstatic.", "toutiao", "byteimg.",
            "ifeng.", "zhihu.", "zhimg.", "bilibili.", "hdslb.", "douyin", "xiaohongshu", "xhscdn.", "csdn.", "36kr.", "huxiu.", "thepaper.",
            "guancha.", "eastmoney.", "cnblogs.", "aliyun", "alicdn.", "jianshu.", "sogou.", "xinhuanet.", "people.com", "cctv.", "chinadaily",
            "ithome.", "17173.", "gcores.", "jiemian.", "yicai.", "caixin.", "cls.cn", "leiphone.", "pingwest.", "tmtpost.", "woshipcm", "douban.")


def domestic(*urls: str | None) -> bool:
    from urllib.parse import urlsplit
    for u in urls:
        host = urlsplit(str(u or "")).netloc.lower()
        if host and (host.endswith(".cn") or any(k in host for k in CN_SITES)):
            return True
    return False


def fetch_material(topic: dict, ep: Path, limit: int = 14) -> int:
    """把素材包里的图下进本集 assets/素材/，清单标清
    每张是「原文」配图（这条新闻自己的图）还是「搜索」来的同类图、属于视频结构哪一段、用什么词搜到的；
    相关视频只记链接当参考，不下载。规矩见 .claude/skills/millen-vfreel/2-material.md。"""
    mat = topic.get("material")
    if isinstance(mat, str):
        try:
            mat = json.loads(mat)
        except ValueError:
            mat = {}
    mat = mat or {}
    seg_of: dict[str, list[str]] = {}
    for s in mat.get("分段") or []:
        for i in s.get("图") or []:
            seg_of.setdefault(i, []).append(s.get("段", ""))
    imgs = [i for i in mat.get("图片") or [] if isinstance(i, dict) and str(i.get("原图", "")).startswith("http")
            and (i.get("宽") or 0) >= 500]
    # 11-29 实测：搜「San Francisco federal courthouse」回来的 6 张全是 SAN 存储网络示意图——
    # 搜来的图，标题和来源页里一个检索词都对不上就不要
    def on_topic(i: dict) -> bool:
        if i.get("来自") == "原文":
            return True
        q = str(i.get("检索词") or "").lower()
        hay = (str(i.get("说明") or "") + " " + str(i.get("来源页") or "")).lower()
        words = [w for w in re.findall(r"\w{4,}", q) if not re.search(r"[\u3400-\u9fff]", w)]   # 英文、俄文、日文假名等整词
        words += [g[k:k + 2] for g in re.findall(r"[\u3400-\u9fff]+", q) for k in range(len(g) - 1)]
        return any(w in hay for w in words)
    # 图库 / 图片社的图（带水印、会维权，视觉中国这类专门告人）一律不要，原文配图也一样
    def stock(i: dict) -> bool:
        where = (str(i.get("原图") or "") + " " + str(i.get("来源页") or "")).lower()
        return any(d in where for d in STOCK_SITES)
    dropped = [i for i in imgs if stock(i) or not on_topic(i)]
    imgs = [i for i in imgs if i not in dropped]
    # 先原文配图，再每段各轮一张同类图，保证每段至少有候选，最后补其余
    first = [i for i in imgs if i.get("来自") == "原文"]
    rest = [i for i in imgs if i.get("来自") != "原文"]
    order, seen_seg = list(first), set()
    for i in rest:
        segs = seg_of.get(i.get("id", ""), [])
        if segs and not set(segs) <= seen_seg:
            order.append(i)
            seen_seg |= set(segs)
    order += [i for i in rest if i not in order]
    order.sort(key=lambda i: domestic(i.get("原图"), i.get("来源页")))   # 稳定排序：外网的在前，国内的垫后
    out = ep / "assets" / "素材"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for img in order:
        if len(rows) >= limit:
            break
        n = len(rows) + 1
        raw, jpg = out / f"图{n:02d}.raw", out / f"图{n:02d}.jpg"
        try:
            body, ctype, _ = net.get(img["原图"], 15_000_000, "image/*")      # 只走公网、超过 15MB 不要
            if not ctype.startswith("image/"):
                continue
            raw.write_bytes(body)
            ok, _ = _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-frames:v", "1", "-q:v", "2", str(jpg)])
        except Exception:
            ok = False
        raw.unlink(missing_ok=True)
        if ok and jpg.exists() and jpg.stat().st_size > 15_000:
            rows.append({"文件": f"assets/素材/{jpg.name}", "来自": img.get("来自"), "段": seg_of.get(img.get("id", ""), []),
                         "国内": domestic(img.get("原图"), img.get("来源页")),
                         "检索词": img.get("检索词"), "来源页": img.get("来源页"), "说明": img.get("说明"),
                         "宽": img.get("宽"), "高": img.get("高")})
        else:
            jpg.unlink(missing_ok=True)
    videos = [{k: v.get(k) for k in ("平台", "标题", "url", "时长", "播放")} for v in mat.get("视频") or [] if isinstance(v, dict)]
    doc = {"说明": "来自=原文：这条新闻自己的配图；来自=搜索：按检索词搜来的同类图，不一定是这件事。国内=true 的图尽量不用。视频只当参考，不进片。",
           "图": rows, "参考视频": videos[:10],
           "程序筛掉": [{"检索词": i.get("检索词"), "说明": i.get("说明"), "来源页": i.get("来源页")} for i in dropped]}
    (out / "素材清单.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return len(rows)


HOT_DUCK_DB = -4.0   # 说话时配乐只压 4 dB（旧 -10 让配乐比人声低约 16 dB，太小声）
BGM_EXT = (".wav", ".mp3", ".m4a", ".flac")


def music_mode(ep: Path, want: str = "", pick: bool = True) -> str:
    """这条片的配乐走哪条路。剧本自己写了 score / platform / pick 就照它；
    否则：装了 millen-tunereel（且写稿工具是 claude 命令行）→ pick（先出不带音乐的，它从现成的音乐里挑一首铺上）；
    本机有 ACE-Step 或已经有生成曲 → gen；自己在 audio/ 放了 bgm.* → 用它（返回空字符串，合成那步会认）；都没有 → score（程序合成的垫乐，什么都不用装）。
    pick=False：tunereel 没配成时往下找别的路。"""
    if want in ("score", "platform") or (want == "pick" and pick):
        return want
    if pick and AGENT == "claude" and siblings.find("tunereel"):
        return "pick"
    if list((ep / "audio" / "gen").glob("*.wav")) or local.ace_python().exists():
        return "gen"
    if any(p.suffix in BGM_EXT for p in (ep / "audio").glob("bgm.*")):
        return ""
    return "score"


def hot_sound(path: Path) -> None:
    """热点片配乐调大 + 段落起伏。
    配乐走本机 ACE-Step 生成曲（music.mode=gen），说话时压 HOT_DUCK_DB；
    音效标出四段的转折：第一句砸（thud），新闻段→分析段换段（whoosh），每个问句前（rise），最后一句（chord）。"""
    if not path.exists():
        return
    data = json.loads(path.read_text("utf-8"))
    music = data.setdefault("music", {})
    music["mode"] = music_mode(path.parent, str(music.get("mode") or ""))
    music["duck_db"] = HOT_DUCK_DB
    lines = data.get("lines") or []
    speech = _speech_secs(path.parent)
    bands = picture.plan_bands(lines, f"{data.get('main_claim') or ''} {data.get('takeaway') or ''}")   # 和画面同一份分配
    prev = None
    for i, ln in enumerate(lines):
        heat = (ln.get("visual") or {}).get("heat")
        fx = []
        if i == 0:
            fx.append({"at": 0.0, "name": "thud", "pitch": 3})
        elif heat == "hot" and prev == "cold":
            fx.append({"at": 0.0, "name": "whoosh", "pitch": 5})
        elif heat == "cold" and prev == "hot":
            fx.append({"at": 0.0, "name": "whoosh", "pitch": 2})
        if i and str(ln.get("text", "")).rstrip().endswith(("？", "?")) and i < len(lines) - 1:
            fx.append({"at": 0.0, "name": "rise", "pitch": 6})
        if i == len(lines) - 1:
            fx.append({"at": 0.0, "name": "chord", "pitch": 4})
        fx += beat_sfx(ln, i, speech.get(ln.get("id")), bands.get(i))
        if fx:
            ln["sfx"] = fx
        prev = heat or prev
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


# 砸字音效的音量（11-29 真混进黄仁勋那条量过）：第一版轻敲 -25 比配乐还低 6 dB、被盖住听不见；
# 调到轻敲比说话的人声低约 12 dB、比配乐高一点，重砸比人声低约 4 dB。再响就抢人声。
TICK_DB, THUD_DB = -18.0, -15.0


beats_of = picture.beats   # 拍子公式只有 picture.py 一份


def _speech_secs(ep: Path) -> dict[str, float]:
    try:
        segs = json.loads((ep / "audio" / "segments.json").read_text("utf-8"))["segments"]
    except (OSError, ValueError, KeyError):
        return {}
    return {x["id"]: float(x.get("speech") or (x["end"] - x["start"])) for x in segs}


def beat_sfx(line: dict, index: int, length: float | None, band: bool | None = None) -> list[dict]:
    """11-29 画面升级：大字砸下来、章盖下来的那一刻各配一声，声音小、不抢人声。
    哪一刻由 picture.hits 定（和镜头顶一下是同一份）：这一句没有东西砸，就一声都不加。
    压色带的句子砸得重一点（thud），其余轻敲一下（tick）；开场那句自己有一声，不加。
    哪句压色带：剧本写了 band 听剧本的；没写的用 picture.plan_bands 的分配（band 参数，和画面同一份）；都没有就当不压。"""
    v = line.get("visual") or {}
    if index == 0:
        return []
    ts = picture.hits(v, length)
    if not ts:
        return []
    band = v["band"] if isinstance(v.get("band"), bool) else band is True
    out = [{"at": ts[0], "name": "thud", "pitch": 2, "gain_db": THUD_DB} if band
           else {"at": ts[0], "name": "tick", "pitch": 2 + index % 3, "gain_db": TICK_DB}]
    return out + [{"at": t, "name": "tick", "pitch": 7, "gain_db": TICK_DB - 2.0} for t in ts[1:]]


def plain_caps(path: Path) -> None:
    """默认字幕「A 经典白字黑边」：每句 cap=plain，不配英文副字幕。caption_style=keep 时不动，照剧本每句自己写的。"""
    if not path.exists():
        return
    data = json.loads(path.read_text("utf-8"))
    if caption_style(data) == "keep":
        return
    for ln in data.get("lines") or []:
        ln["cap"] = "plain"
        ln["en"] = ""
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def write_collage_index(scenes: Path, ep: Path) -> None:
    """11-26：热点片画面不再每集写代码，每句都挂通用镜头，画面只由 script.json 的 visual（和顶层 base 底座）决定。"""
    sp = ep / "script.json"
    ids = [ln["id"] for ln in json.loads(sp.read_text("utf-8")).get("lines") or []] if sp.exists() else []
    scenes.mkdir(parents=True, exist_ok=True)
    (scenes / "index.tsx").write_text(
        "// 自动生成（vidfactory/hot/produce.py write_collage_index）：每句画面由 script.json 的 visual 决定，见 explain/collage.tsx\n"
        'import { collageScenes } from "../../explain/collage";\n'
        'import type { SceneRegistry } from "../../types";\n'
        f"export const scenes: SceneRegistry = collageScenes({json.dumps(ids)});\n", "utf-8")


SKILL = ROOT / ".claude" / "skills" / "millen-vfreel"   # 11-28 起：规矩只写在技能这几页，程序只叫模型去读，不在这里另写一份
VF = "../../vf"      # 模型的当前目录是 episodes/<slug>/，它只被允许跑这个写法的几条子命令（见 claude_cmd）
TOOLS_NOTE = "你能跑的命令只有 ../../vf 的 validate / facts / scriptlint / shot / cover / asset page / asset grab（装了 millen-plotreel 时还有 plot）这几条，别的命令（python3、curl、cd 等）都会被拒绝，不要试；技能页里写的 ./vf 在这里都写成 ../../vf。"


def script_prompt(slug: str, n: int, errors: str = "") -> str:
    return f"""你在 {ROOT} 这个仓库里给一条竖屏热点短视频写剧本。当前目录就是 episodes/{slug}/，只许写这个目录。

先读（规矩全在这几页，照做）：
1. {SKILL}/SKILL.md（总览、默认做法和怎么改）
2. {SKILL}/1-script.md（三问、默认的四段结构、钩子、事实链、每句写什么）
3. {ROOT}/docs/script-schema.md（字段）
4. 当前目录的 选题.json：人选的是 insight.角度 第 {n} 个（从 1 数）；有「深度」「深度分析」字段就照 1-script.md 用。
5. 当前目录已有的 script.json 是 ./vf new 建的骨架，保留 slug，整份改写。
6. 当前目录 assets/shots/帖子.json（有就读）：程序已经截好的推文和外网讨论帖，「原文」是帖子文字、「指向」是帖子链到的外网原文；怎么引、怎么自己再去截，照 1-script.md「出处」一节。
7. 选题.json 顶层写了 lang（en 英文 / ja 日文）就用那种语言写，script.json 顶层写同样的 lang，照 1-script.md「英文、日文稿」一节。
8. {SKILL}/ 下的 local.md（或 本机.md）、taste.md（或 口味档案.md）：有就读。谁说了算：选题.json 里人这次写的 > local.md > taste.md > 技能页的默认做法。
{_plot_note(slug)}这一步只写文字：不选底座（不写顶层 base）、不挑图，第一句 visual 也先写成 Say；素材和底座在排画面那步定。

写 script.json 和 brief.md，写完在当前目录跑 {VF} validate {slug}、{VF} scriptlint {slug}、{VF} facts {slug}，错误清零。{TOOLS_NOTE}
{('上一版机器检查没过，报错如下，逐条改掉：' + chr(10) + errors) if errors else ''}
最后用一句中文说明写了什么。"""


def plot_more() -> dict:
    """写稿的模型额外的权限：装了 plotreel 才有 ./vf plot 和读 plotreel 目录。"""
    root = siblings.find("plotreel")
    return {"cmds": VF_FOR_AGENT + ("plot",), "read": (root,)} if root else {}


def _plot_note(slug: str) -> str:
    """装了 millen-plotreel 就叫写稿的模型先用它挑骨架、排拍子，写完用它查口播。"""
    root = siblings.find("plotreel")
    if root is None:
        return ""
    return f"""另：这台机器装了故事骨架技能 millen-plotreel（{root}）。写稿前先用它挑骨架、排拍子，再照拍写句子：
  a. 读 {root}/zh/SKILL.zh.md（英文稿读 {root}/SKILL.md）里口播（voiceover）那条路。它的命令在这里写成 {VF} plot {slug} <fit|check|narrate|blindread> …，当前目录是本集的 plot/，文件都放在那里。
  b. {VF} plot {slug} fit --idea "<这条的角度：观众的问题、钩子、主张，一句话>" --seconds <目标秒数> --type voiceover --out . ；退出码 2 是等回答：照它在 plot/ 里留的提示自己写回答文件，再带 --answer 跑一次。只在解说骨架里挑（X1–X13、F7、F5、F14、F1），挑一个，不问人。
  c. 照选中骨架的每一拍写句子：1-script.md 的结构（默认四段：新闻→分析→升华→回到新闻；local.md / taste.md 改过就照改过的）照旧是外壳，骨架排的是里面的顺序和转折；每句照旧挂出处、照旧守 1-script.md 的规矩，两边冲突时听 1-script.md。script.json 顶层 structure 写成 "plotreel:<骨架编号> <骨架名>"。
  d. 把写好的句子照 plotreel 的口播句格式存成 plot/lines.json（文字和 script.json 一字不差，标上属于哪一拍、留下了什么问题、回答了哪句的问题），跑 {VF} plot {slug} narrate lines.json --check，没过就改句子（script.json 一起改）。
"""


def review_prompt(slug: str, shots: Path, only: list[str] | None = None) -> str:
    scope = ("" if not only else
             f"这一轮是返工后的复看：只改过 {'、'.join(only)} 这几句，目录里只有这几句的图（另附前后句的中点帧，查相邻句的毛病用）。"
             "别的句子上一轮看过、这一轮没动，不用再看，也不要凭印象再报它们。\n")
    return f"""你是这条竖屏热点短视频的看片人，只挑毛病，不改任何代码。当前目录是 {shots}。

先读 {SKILL}/6-review.md，按里面「看什么」「挑这几类」逐条看；剧本是 {ROOT}/episodes/{slug}/script.json（顶层 base 是本集底座，样子见 {SKILL}/3-base.md）。
{scope}当前目录的每张图都用 Read 打开看，一张都不能跳。结论按 6-review.md 的格式写成当前目录的 自审.json。宁可多看一遍，也不要放过空屏、看不清的字和不动的画面。
最后一句中文说明看了几张、挑出几条。"""


def pick_prompt(slug: str, root: Path) -> str:
    """配乐那步：交给 millen-tunereel，从现成的音乐里挑一首铺上。当前目录是本集的 music/。"""
    vf = "../../../vf"
    return f"""你在给一条做好的竖屏热点解说片配乐。当前目录是 {ROOT}/episodes/{slug}/music/，只许写这个目录（和 {root}/local/ 里的用过清单）。
voice.mp4 是成片，只有旁白和音效、没有音乐；dialogue_windows.json 是每句在说话的时间段（秒）；剧本在 {ROOT}/episodes/{slug}/script.json。

照配乐技能 millen-tunereel 做：读 {root}/zh/SKILL.zh.md（英文片读 {root}/SKILL.md），{root}/local/ 里有这台机器的口味和用过的歌，有就读。片型是口播（voiceover）。全自动：不问人；只从现成的音乐里挑，不生成音乐。
你能跑的命令只有 {vf} music {slug} <子命令> …（analyze-video / reactions / fetch / lyrics / analyze-track / find-repeats / lay / check / preview），技能页里写的 python tools/bgm.py 在这里都写成它；别的命令都会被拒绝，不要试。
1. 先 analyze-video voice.mp4，读剧本和量出来的结果，定方向，列三首候选（一首主选、两首备选），每首写一句「打算怎么合法地用」。
2. fetch 拿音频（能不能下载由人在 tunereel 的设置里定，你不能替人声明有权使用；拿不到就换备选），analyze-track 量歌。
3. 写 cue_sheet.json：film 写 voice.mp4，film_type 写 voiceover，dialogue_windows 抄 dialogue_windows.json，song 写拿到的音频路径，segments 照技能定，out 写 scored.mp4。跑 preview cue_sheet.json，读 scored.mp4.lay_report.json 的 warnings 和 scored.mp4.self_check.json（看里面 machine 那块：hard_fault_numbers_failed 是没过的硬伤项），有硬伤就改点歌单重跑，最多三次。
4. 最合适的歌如果只能在抖音站内用：不写 cue_sheet.json，照 {root}/references/07_cue_sheet_format.md 在本目录写 platform_music.json（platform 写 douyin，再写 song、artist、song_start、volume、film_start、film_end、why、fallback），成片不混音乐。
5. 最后写 说明.txt（中文两三句）：用了哪首（歌名、作者、从哪来、怎么合法地用）、为什么选它、备选是哪两首。用过的歌照技能记进 {root}/local/ 的用过清单。
最后用一句中文说明配了什么。"""


def scene_prompt(slug: str, errors: str = "") -> str:
    return f"""你在 {ROOT} 这个仓库里给一条竖屏热点短视频排画面。画面全部由现成镜头渲染，你只填每句的 visual，不写任何代码。

按顺序读、按顺序做：
1. {SKILL}/2-material.md：看 {ROOT}/episodes/{slug}/assets/ 下 素材/（素材清单.json）和 shots/（shots.json 是网页截图，帖子.json 是推文和论坛帖截图）里的每张图，按页里的规矩筛掉不能用的，给每句配素材；有可用的新闻原图就挑一张存成 news.jpg 并在顶层 assets 登记，没有可用原图就照这一页第五节「没有可用原图时」做（不硬找图）；筛选结果写进 brief.md 的「素材」一节。已经有 news.jpg 和「素材」一节（这是按看片意见返工）就不重挑，只改被点名的句子。
2. {SKILL}/3-base.md：按这集主要在回答什么、手里是什么素材，选底座写进顶层 base（已有 base 就不动）。
3. {SKILL}/4-shots.md：每句挑镜头、填字段，写顶层 music 的 bpm 和 gen。
4. {SKILL}/4b-cover.md：设计发布封面写进顶层 cover；封面大字和顶层 title 要互补不重复，配不上时按页里的规矩改 title。
5. 还要看：{ROOT}/episodes/{slug}/script.json、brief.md 和 visuals/props.json（每句时长、charAt 每个字的开口秒）；字段以源码为准：{ROOT}/vidfactory/visual/remotion/src/shots/shots.tsx

只许改 script.json 里每句的 visual、句子的 assets，和顶层 base、assets（只增不删）、cover、title（只为和封面互补才改）、music.bpm、music.gen，用 Edit / Write 工具改（保持 UTF-8、两格缩进、合法 JSON）；text、tts_text、claims 等其它字段一个字都不许动。
出处网页里有能用的图：{VF} asset page {slug} <网址> 列出页面里的图，{VF} asset grab {slug} <图片网址> --name <英文名> 下到 assets/素材/，再按 2-material.md 登记出处和署名。
写完在当前目录跑 {VF} validate {slug} 和 {VF} facts {slug}，错误清零。{TOOLS_NOTE}
{('上一版渲染或看片挑出的问题，逐条改掉（没点名的句子不动）：' + chr(10) + errors) if errors else ''}
最后用一句中文说明选了哪个底座、为什么，每句用了什么镜头和素材。"""


class Job:
    def __init__(self, topic: dict, cloud: sync.Cloud | None, agent: bool = True):
        self.topic, self.cloud = topic, cloud
        self.agent = agent      # False：不调用写稿工具，拿现成的 script.json 直接配音、渲染、打包（示例片、自己写好的稿）
        self.dir = WORK / topic["id"]
        self.state_file = self.dir / "状态.json"
        self.state = json.loads(self.state_file.read_text("utf-8")) if self.state_file.exists() else {}
        self.slug = self.state.get("slug") or topic.get("slug") or slug_for(topic["id"])
        if not self.state.get("slug") and not topic.get("slug"):
            # 自动起的集名只取题目编号的前 8 个字，两道题可能撞名：那个目录已经是别的题的，就在后面加这道题编号的摘要
            owner = ROOT / "episodes" / self.slug / "选题.json"
            try:
                taken = owner.exists() and json.loads(owner.read_text("utf-8")).get("id") != topic["id"]
            except (OSError, ValueError):
                taken = True
            if taken:
                import hashlib
                self.slug += "-" + hashlib.sha1(str(topic["id"]).encode("utf-8")).hexdigest()[:4]

    def save(self, **kw):
        self.state.update(kw, slug=self.slug, 更新=datetime.now().astimezone().isoformat(timespec="seconds"))
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(self.state, ensure_ascii=False, indent=2) + "\n", "utf-8")

    def report(self, stage: str, state: str, note: str | None = None):
        self.save(步骤=stage, 状态=state, 说明=note)
        if self.cloud:
            payload = {"topic_id": self.topic["id"], "stage": stage, "state": state, "slug": self.slug}
            if note:
                payload["note"] = note[:900]
            try:
                self.cloud._request("/api/produce", payload)
            except Exception as exc:  # 进度写不上不影响出片
                say(ui.t(f"进度写回云端失败：{exc}", f"Could not write progress back to the cloud: {exc}"))
        if state in ("待你看", "卡住"):
            notify.banner(ui.t("成片" + state, "vfreel: " + ("ready to watch" if state == "待你看" else "stuck")),
                          f"{self.topic.get('title', '')}：{note or stage}")

    def run(self, restart: str | None = None) -> str:
        done = self.state.get("完成", [])
        if restart in STEPS:      # 改了稿子、素材或声音想重做：从这一步起后面的都重做
            done = [x for x in done if STEPS.index(x) < STEPS.index(restart)]
            self.save(完成=done)
        elif all(x in done for x in STEPS):
            say(ui.t(f"这道题上次已经做完，发布包在 dist/{self.slug}/。改过稿子或素材想重做：加 --from 剧本（或 {'、'.join(STEPS[1:])}），从那一步起重做。",
                     f"This topic is already done; the publish pack is in dist/{self.slug}/. To redo it after changing the script or material, add --from script (or {', '.join(STEPS_EN[s] for s in STEPS[1:])})."))
        for i, step in enumerate(STEPS, 1):
            if step in done:
                continue
            say(ui.t(f"第 {i}/{len(STEPS)} 步 {step}…", f"Step {i}/{len(STEPS)}: {STEPS_EN[step]}…"))
            self.report(step, "进行中")
            ok, why = getattr(self, "step_" + step)()
            if not ok:
                self.report(step, "卡住", why)
                say(ui.t(f"卡在「{step}」：{why}\n修好后重跑同一条命令，会从这一步接着做（做完的不重做）。",
                         f"Stuck at \"{STEPS_EN[step]}\": {why}\nFix it and run the same command again; it picks up from this step (finished steps are not redone)."))
                return "卡住"
            done.append(step)
            self.save(完成=done)
        left = self.state.get("遗留") or []
        rounds = len(self.state.get("自审") or [])
        tail = f"；自审 {rounds} 轮后还剩：" + "；".join(left) if left else (f"；自审 {rounds} 轮挑不出毛病" if rounds else "")
        if self.state.get("旁注"):
            tail += "；画面以外：" + "；".join(self.state["旁注"])
        if self.state.get("配乐说明"):
            tail += "；配乐：" + self.state["配乐说明"]
        note = f"发布包在 dist/{self.slug}/，看完满意再手动上传" + tail
        self.report("打包", "待你看", note)
        say(ui.t(note, f"The publish pack is in dist/{self.slug}/. Watch it, then upload it by hand." + (f" Self-review rounds: {rounds}." if rounds else "")
                 + (" Left over: " + "; ".join(left) if left else "")))
        return "待你看"

    def step_剧本(self):
        ep = ROOT / "episodes" / self.slug
        if not self.agent and not (ep / "script.json").exists():
            return False, ui.t(f"episodes/{self.slug}/script.json 不存在。--no-agent 不写稿，要先把写好的剧本放在那儿（字段见 docs/script-schema.md）；想让模型写就去掉 --no-agent",
                               f"episodes/{self.slug}/script.json does not exist. --no-agent does not write a script, so put a finished one there first (fields in docs/script-schema.md); to have the model write it, drop --no-agent")
        if not (ep / "script.json").exists():
            ok, out = _vf("new", self.slug, "--title", self.topic.get("title") or self.slug)
            if not ok:
                return False, out
        ep.mkdir(parents=True, exist_ok=True)
        (ep / "选题.json").write_text(json.dumps(self.topic, ensure_ascii=False, indent=2), "utf-8")
        n, _ = pick_angle(self.topic)
        self.save(角度=n)
        if not (ep / "assets" / "素材" / "素材清单.json").exists() and not (ep / "assets" / "news.jpg").exists():
            fetch_material(self.topic, ep)
        if not (ep / "assets" / "shots" / "帖子.json").exists():
            try:   # 写剧本前先把找得到的推文、外网讨论帖截好，剧本可以直接引
                from . import shots as shots_mod
                shots_mod.social(ep, self.topic)
            except ImportError:
                pass   # 找帖截图要用选题工作台那部分的抓取模块（或没装 playwright）：没有就跳过，剧本照写
            except Exception as exc:
                say(ui.t(f"找帖截图失败（不影响出片）：{exc}", f"Could not screenshot posts (the video is still made): {exc}"))
        errors = ""
        for i in range(TRIES if self.agent else 1):
            if self.agent:
                ok, out = _codex(f"{self.slug}-剧本{i + 1}", script_prompt(self.slug, n, errors), ep, **plot_more())
                if not ok:
                    errors = ui.t("写稿工具没有完成：", "The writing agent did not finish: ") + out
                    continue
            checks = [_vf("validate", self.slug), _vf("facts", self.slug),
                      _vf("scriptlint", self.slug)]
            bad = [out for ok, out in checks if not ok]
            want = self.topic.get("lang")
            if want:      # 选题点了语言，剧本就得是那种语言：配音、听写、字幕都跟 script.json 的 lang 走
                from .. import lang as _lang
                try:
                    got = _lang.of(json.loads((ep / "script.json").read_text("utf-8")))
                except (OSError, ValueError):
                    got = None
                if got is not None and got != _lang.code(want):
                    bad.append(ui.t(f"选题.json 要的是{_lang.NAMES[_lang.code(want)]}（lang: {want}），script.json 顶层 lang 是「{got}」：照选题的语言写稿，并在 script.json 顶层写 \"lang\": \"{want}\"",
                                    f"选题.json asks for lang: {want}, but the top-level lang of script.json is \"{got}\": write the script in the topic's language and put \"lang\": \"{want}\" at the top level of script.json"))
            plot_bad = siblings.plot_check(ep) if not bad else ""
            if plot_bad and i < (TRIES if self.agent else 1) - 1:
                bad.append(ui.t("口播检查（millen-plotreel）没过，照它说的改句子（plot/lines.json 和 script.json 一起改）：\n",
                                "The voiceover check (millen-plotreel) failed; change the lines as it says (change plot/lines.json and script.json together):\n") + plot_bad)
            elif plot_bad:
                self.save(骨架检查="millen-plotreel 的口播检查最后一轮仍有没过的：" + plot_bad[-300:])
            if not bad:
                fast_voice(ep / "script.json")
                plain_caps(ep / "script.json")
                return True, ""
            errors = "\n\n".join(bad)
        return False, (ui.t("剧本机器检查两轮没过：", "The script failed the machine checks twice: ") if self.agent
                       else ui.t("现成的 script.json 没过机器检查（--no-agent 不会替你改稿）：", "The existing script.json failed the machine checks (--no-agent does not fix the script for you): ")) + errors[-800:]

    def step_配音(self):
        # 11-23：整段一次读完再切句，偶尔某处切不开（「没有可用的词边界」）；同一种子每次读得一样，换种子重读
        path = ROOT / "episodes" / self.slug / "script.json"
        for k in range(3):
            ok, out = _vf("tts", self.slug, timeout=5400)
            if ok:
                return ok, out
            # 报错原文常被后面的警告挤出截取范围，所以不认具体字样：配音失败就换种子重读
            data = json.loads(path.read_text("utf-8"))
            data.setdefault("voice", {})["seed"] = 42 + 17 * (k + 1)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
        return ok, out

    def step_画面(self):
        ep = ROOT / "episodes" / self.slug
        scenes = ROOT / "vidfactory/visual/remotion/src/episodes" / self.slug
        if not (scenes / "index.tsx").exists():
            ok, out = _vf("scaffold", self.slug)
            if not ok:
                return False, out
        write_collage_index(scenes, ep)
        if not (ep / "assets" / "shots" / "shots.json").exists():   # 帖子.json 是剧本前截的推文和论坛帖，这里截的是剧本出处的网页
            try:   # 原文网页截图当证据素材；打不开的页跳过，不绕
                from . import shots as shots_mod
                shots_mod.for_episode(ep)
            except ImportError:
                print(ui.t("[成片] 没装 playwright，不截出处网页（不影响出片；要截就 pip install -r requirements-optional.txt）",
                           "[vfreel] playwright is not installed, so source pages are not screenshotted (the video is still made; to get them: pip install -r requirements-optional.txt)"), file=sys.stderr)
            except Exception as exc:
                say(ui.t(f"原文截图失败（不影响出片，模板会少用截图）：{exc}", f"Could not screenshot the source pages (the video is still made, with fewer screenshots): {exc}"))
        errors = ""
        for i in range(TRIES if self.agent else 1):
            if self.agent:
                ok, out = _codex(f"{self.slug}-画面{i + 1}", scene_prompt(self.slug, errors), ep)
                if not ok:
                    errors = ui.t("写稿工具没有完成：", "The writing agent did not finish: ") + out
                    continue
            picture.freeze(ep / "script.json")   # 程序配的铺底、色带写回剧本：之后返工只动点名的句子，别的句子不会跟着变
            ok, out = _vf("visuals", self.slug, timeout=7200)
            if ok:
                return True, ""
            errors = out
        return False, ui.t("画面两轮没渲出来：", "The shots failed to render twice: ") + errors[-800:]

    def step_出片(self):
        ep = ROOT / "episodes" / self.slug
        hot_sound(ep / "script.json")
        try:
            mode = (json.loads((ep / "script.json").read_text("utf-8")).get("music") or {}).get("mode")
        except (OSError, ValueError):
            mode = "gen"
        note = {"score": "本机没有配乐模型，用的是程序合成的垫乐", "platform": "成片没混配乐，发布时在平台里加", "": "用的是自己放的 audio/bgm 文件"}.get(mode or "", "")
        if mode == "pick":
            ok, why = self.pick_music(ep)
            if ok:
                note = why
                mode = (json.loads((ep / "script.json").read_text("utf-8")).get("music") or {}).get("mode")
            else:   # tunereel 没配成不卡片子：往下找别的路，交片说明里写清
                data = json.loads((ep / "script.json").read_text("utf-8"))
                data.setdefault("music", {})["mode"] = mode = music_mode(ep, "", pick=False)
                (ep / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
                note = f"millen-tunereel 没配成（{why[-200:]}），" + {"score": "这条用的是程序合成的垫乐", "gen": "这条用的是本机生成曲", "": "这条用的是自己放的 audio/bgm 文件"}.get(mode or "", "")
                if mode == "gen":
                    self.save(配乐说明=note)
        if mode == "gen" and not list((ep / "audio" / "gen").glob("*.wav")):
            for _ in range(2):   # 11-30 真跑：模型放在外置盘上，盘闪断一下进程就崩，隔一会儿重跑常常就过
                ok, why = music_gen(self.slug)
                if ok:
                    break
            if not ok:   # 配乐模型没跑成不卡片子：退回程序合成的垫乐，交片说明里写清是怎么回事
                try:
                    data = json.loads((ep / "script.json").read_text("utf-8"))
                except (OSError, ValueError):
                    return False, ui.t(f"配乐生成失败：{why}", f"Music generation failed: {why}")
                data.setdefault("music", {})["mode"] = mode = "score"
                (ep / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
                note = f"本机配乐模型两次都没跑成（{why}），这条用的是程序合成的垫乐"
        if mode != "gen":
            self.save(配乐说明=note)
        for args in (("mux", self.slug), ("qa", self.slug)):
            ok, out = _vf(*args, timeout=3600)
            if not ok:
                return False, out
        return True, ""

    def pick_music(self, ep: Path) -> tuple[bool, str]:
        """装了 millen-tunereel：先出一版只有旁白和音效的，交给它从现成的音乐里挑一首；点歌单写好后，后面的合成（含返工重出）都会按它铺歌。
        返回 (配成没有, 交片说明里的一句)。只能在抖音站内用的歌：tunereel 写 platform_music.json，成片不混，改成 platform，交片说明里写清上传时怎么加。"""
        work = ep / "music"
        note_file = work / "说明.txt"
        if (work / siblings.CUE).exists():
            return True, note_file.read_text("utf-8").strip() if note_file.exists() else "配乐：millen-tunereel 选的现成音乐"
        ok, out = _vf("mux", self.slug, timeout=3600)
        if not ok:
            return False, ui.t("不带音乐的那版没合成出来：", "The version without music could not be mixed: ") + out[-300:]
        siblings.prepare_music(ep)
        root = siblings.find("tunereel")
        read, edit = siblings.agent_dirs()
        ok, out = _claude(f"{self.slug}-配乐", pick_prompt(self.slug, root), work,
                          cmds=("music",), read=tuple(read), edit=tuple(edit))
        said = note_file.read_text("utf-8").strip() if note_file.exists() else ""
        if (work / siblings.CUE).exists():
            return True, said or "配乐：millen-tunereel 选的现成音乐"
        plat = siblings.platform_song(ep)   # tunereel 的 platform_music.json；老写法只写在 说明.txt 里也认
        if plat or said:      # 选中的歌只能在平台站内加：成片不混配乐
            data = json.loads((ep / "script.json").read_text("utf-8"))
            data.setdefault("music", {})["mode"] = "platform"
            (ep / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
            return True, "成片没混配乐。" + plat + said
        return False, (ui.t("配乐的模型没写出点歌单：", "The music agent did not write a cue sheet: ") + out[-300:]) if ok else out[-300:]

    # —— 自审循环——
    def review_frames(self, rnd: int, only: list[str] | None = None) -> Path:
        """每句念到一半抽一帧 + 第 0 秒，再把发布封面真渲一张（连同主页格子那么大的小图），给看片的人逐张看。
        12-01：only 给了句子名单（返工后的复看）时，只抽这几句的图，外加它们前后句的中点帧；没改第一句就不抽首帧。"""
        ep = ROOT / "episodes" / self.slug
        out = ep / "qa" / "自审" / f"第{rnd}轮"
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        all_segs = json.loads((ep / "audio" / "segments.json").read_text("utf-8"))["segments"]
        segs = all_segs if not only else [x for x in all_segs if x["id"] in only]
        ids = [x["id"] for x in all_segs]
        near = {ids[j] for i, x in enumerate(ids) if x in (only or []) for j in (i - 1, i + 1) if 0 <= j < len(ids)} - set(only or [])
        mids = segs + [x for x in all_segs if x["id"] in near]
        shots = ([("首帧", 0.0)] if not only or ids[0] in only else []) \
            + [(x["id"], x["start"] + max(0.3, x.get("speech", 1) / 2)) for x in mids] \
            + [(x["id"] + "-开头", x["start"] + 0.4) for x in segs if x["id"] != ids[0]]   # 11-23 漏过：每句开头元素还在淡入，近乎空屏
        for name, t in shots:
            _run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(ep / "final.mp4"), "-frames:v", "1",
                  "-vf", "scale=540:-1", "-q:v", "3", str(out / f"{name}.jpg")])
        # 11-28：静帧看不出动没动——每句开头到结尾等距取 4 帧并排成一张「-动作」
        for x in segs:
            ts = [x["start"] + (x["end"] - x["start"]) * k for k in (0.06, 0.35, 0.65, 0.94)]
            parts = []
            for k, t in enumerate(ts):
                f = out / f".{x['id']}_{k}.jpg"
                _run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(ep / "final.mp4"), "-frames:v", "1",
                      "-vf", "scale=270:-1", "-q:v", "4", str(f)])
                parts.append(f)
            if all(f.exists() for f in parts):
                _run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", str(f)] for f in parts), []),
                      "-filter_complex", "hstack=inputs=4", "-q:v", "4", str(out / f"{x['id']}-动作.jpg")])
            for f in parts:
                f.unlink(missing_ok=True)
        cover_note = self.review_cover(ep, out)
        try:
            script_lines = json.loads((ep / "script.json").read_text("utf-8")).get("lines") or []
        except (OSError, ValueError):
            script_lines = []
        segs = all_segs   # 字每秒、动没动按全片量
        chars = sum(sum(1 for c in x["text"] if "\u4e00" <= c <= "\u9fff" or c.isalnum()) for x in segs)
        moved = measure_motion(ep / "final.mp4", segs)   # 11-29：画面动没动、空不空，用数说话
        from .. import lang as _lang
        try:
            script_data = json.loads((ep / "script.json").read_text("utf-8"))
            script_lang = _lang.of(script_data)
        except (OSError, ValueError):
            script_data, script_lang = {}, "zh"
        # 全片语速下限跟语言走（语言包定）；人把口播节奏改成 keep（不用快口播）时不查下限，写 null
        floor = _lang.pack(script_lang).rate_floor if narration_pace(script_data) == "fast" else None
        heard = {}                                          # 日文这类带提示听写的语言，配音时还不带提示听过一遍
        for f in (ep / "audio" / "lines").glob("*.asr.json"):
            try:
                h = json.loads(f.read_text("utf-8")).get("heard_free")
            except (OSError, ValueError):
                h = None
            if h is not None:
                heard[f.name.split(".")[0]] = h
        (out / "测量.json").write_text(json.dumps({"总秒数": segs[-1]["end"], "字每秒": round(chars / segs[-1]["end"], 2), "语速下限": floor,
            "读音待听": _lang.listen_list(script_lines, heard, script_lang),
            "说明": "最久没新东西秒＝这句里最长隔多久才有新东西出现（镜头慢推不算）；有内容占比＝字幕以上的画面里有东西的地方占多少。「不达标」要报（例外见 6-review.md），「提醒」对着图判断。标准见 6-review.md。",
            "素材提醒": picture.photo_notes(script_lines, ep / "assets"),
            "封面": cover_note,
            "句子": [{"id": x["id"], "秒": [x["start"], x["end"]], "旁白": x["text"], **moved.get(x["id"], {})} for x in segs]}, ensure_ascii=False, indent=2), "utf-8")
        return out

    @staticmethod
    def review_cover(ep: Path, out: Path) -> dict:
        """11-29：封面不再截成片第 1 秒——真渲发布用的那张（封面.jpg），再裁成主页格子的小图（封面_主页小图.jpg），连同程序查出的毛病一起交给看片的人。"""
        try:
            script = json.loads((ep / "script.json").read_text("utf-8"))
        except (OSError, ValueError):
            return {"问题": ["读不了 script.json，封面没渲"]}
        plan = cover_mod.plan(script, ep / "assets")
        note = {"标题": script.get("title"), "主体": plan.get("kind"), "小标": plan.get("kicker"), "大字": plan.get("lines"), "问题": cover_mod.check(script, ep / "assets")}
        try:
            cover_mod.render(ep / "assets", plan, out / "封面.jpg")
            cover_mod.thumb(out / "封面.jpg", out / "封面_主页小图.jpg")
        except Exception as e:   # 渲不出来不卡自审，但要让看片的人知道没看到封面
            note["问题"].append(f"封面没渲出来：{str(e)[-200:]}")
        return note

    def step_自审(self):
        ep = ROOT / "episodes" / self.slug
        scenes = ROOT / "vidfactory/visual/remotion/src/episodes" / self.slug
        left, clean = [], 0
        if not self.agent:      # 不调用看片的模型：把检查图和测量出好，留给人自己看
            shots = self.review_frames(1)
            self.save(旁注=[f"没做模型看片：检查图和测量在 {shots.relative_to(ROOT)}/，交片前自己看一遍"])
            return True, ""
        only: list[str] | None = None      # 12-01：返工后只复看改过的句子（渲染缓存记下的重渲名单）
        for rnd in range(1, REVIEW_ROUNDS + 2):
            shots = self.review_frames(rnd, only)
            ok, out = _claude(f"{self.slug}-自审{rnd}", review_prompt(self.slug, shots, only), shots, shell=False)
            try:
                verdict = json.loads((shots / "自审.json").read_text("utf-8"))
            except (OSError, ValueError):
                return False, ui.t(f"第{rnd}轮看片没交出 自审.json：{out[-500:]}", f"Review round {rnd} did not hand in 自审.json: {out[-500:]}")
            allp = [x for x in verdict.get("问题") or [] if isinstance(x, dict)]
            # 配音/剧本类毛病改画面修不了，不拿来卡循环，只记下来交给人
            notes = [x for x in allp if str(x.get("句")) in ("配音", "剧本")]
            left = [x for x in allp if x not in notes]
            self.save(旁注=[f"{x.get('句')}：{x.get('毛病')}" for x in notes])
            self.save(自审=[{"轮": rnd, "问题数": len(left)}] + [r for r in self.state.get("自审", []) if r.get("轮") != rnd])
            # 11-24：看片人前后看法会不一致（上一轮挑 2 条、没改也可能下一轮说 0 条），连着两轮挑不出毛病才算干净
            clean = clean + 1 if not left else 0
            # 第一轮就干净：看片人前后看法会不一致，再整片看一轮确认。返工过的：改过的句子复看干净就算过（没改的上一轮已经看过）
            if clean >= 2 or (clean and (only or rnd >= REVIEW_ROUNDS)):
                return True, ""
            if rnd >= REVIEW_ROUNDS:
                break
            if not left:
                continue
            errors = "看片挑出的毛病（逐条改掉，没点名的镜头一律不动）：\n" + "\n".join(
                f"- {x.get('句')}：{x.get('毛病')}（改法：{x.get('改法', '')}）" for x in left)
            fixed = False
            for _ in range(TRIES):
                ok, out = _codex(f"{self.slug}-改画面{rnd}", scene_prompt(self.slug, errors), ep)
                if ok:
                    picture.freeze(ep / "script.json")   # 只补被改的句子里没写的铺底、色带
                    hot_sound(ep / "script.json")        # 画面的拍子变了，砸字音效跟着重排（11-29 全盘检查：原来返工后音效停在旧拍子上）
                    for cmd in ("visuals", "mux", "qa"):
                        ok, out = _vf(cmd, self.slug, timeout=7200)
                        if not ok:
                            out = f"./vf {cmd} 失败：" + out
                            break
                if ok:
                    fixed = True
                    break
                errors += "\n上一次改完没渲出来：" + out[-600:]
            if fixed:
                only = changed_lines(ep, [str(x.get("句")) for x in left])
            if not fixed:
                return False, ui.t(f"第{rnd}轮按看片意见改画面没渲出来：", f"Round {rnd}: the shots fixed after review failed to render: ") + out[-600:]
        # 改到上限还有毛病：照样打包交给人，但把剩下的毛病写进说明
        self.save(遗留=[f"{x.get('句')}：{x.get('毛病')}" for x in left])
        return True, ""

    def step_打包(self):
        ok, out = _vf("publish", self.slug)
        if ok:
            trash_unused_material(ROOT / "episodes" / self.slug)
        return ok, out


def changed_lines(ep: Path, named: list[str]) -> list[str] | None:
    """返工后哪些句子的画面真变了：读渲染记录里重渲的段（visuals/render_log.json 的 rerendered）。
    读不到、全片都重渲了（改了底座、素材这类全片的东西），或点名的是「首帧」「封面」这类整片的毛病，就回 None＝整片重看。"""
    try:
        log = json.loads((ep / "visuals" / "render_log.json").read_text("utf-8"))
        done = log["rerendered"]
    except (OSError, ValueError, KeyError):
        return None
    if not done or not log.get("reused") or any(n in ("首帧", "封面", "全片") for n in named):
        return None
    return list(done)


def trash_unused_material(ep: Path) -> int:
    """打包后清过程文件assets/素材/ 里剧本没引用的图挪进废纸篓；
    用到的图和素材清单留着——之后要改片还得靠它们重渲。旧片的 assets/news/ 候选图同理。"""
    try:
        used = (ep / "script.json").read_text("utf-8")
    except OSError:
        return 0
    if not (Path.home() / ".Trash").is_dir():      # 没有废纸篓的系统（Linux）：不替人挪文件，原样留着
        return 0
    trash = Path.home() / ".Trash" / f"vf未用素材_{ep.name}_{datetime.now().strftime('%m%d%H%M%S')}"
    moved = 0
    for folder in ("素材", "news"):
        if (ep / "assets" / folder).is_symlink():
            continue
        for f in sorted((ep / "assets" / folder).glob("*.jpg")):
            if f.is_symlink() or f"{folder}/{f.name}" in used:
                continue
            trash.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(trash / f"{folder}_{f.name}"))
            moved += 1
    return moved


# 自审的硬数据（6-review.md 第 1、4 条）。11-29 全盘检查改过一次：原来量「连续不动几秒」，可画面升级后每句镜头都在慢推，
# 那把尺子永远过关、查不出「出场完就没新东西了」。改成量「隔多久才有新东西出现」，拿黄仁勋那条新旧两版校过：
# 新版除开场外最长 2.07 秒（一句 5 秒的三步，后两秒没东西），旧剪贴本版有 5 句在 2.1–3.4 秒。
EVENT = 2.0          # 相邻两帧（缩到 108×192）平均差超过它，算「有新东西出现」；镜头慢推只有 0.2–1.5
BLOCK_EVENT = 35.0   # 0.2 秒里画面上某一小块（12×12）平均变了这么多，也算有新东西：字一个个打出来时整帧平均差很小，但那一块变得多。
                     # 11-29 在整片上量的：镜头只慢推、照片慢慢放大的 0.2 秒，最大一块只变 5–30；打字、东西出场的 0.2 秒是 40–220
NEW_GAP_MAX = 2.0    # 一句里最多隔几秒必须有新东西出现
FILL_MIN = 0.12      # 字幕以上的画面有内容的地方低于它：空屏，必须改（旧剪贴本的空句子在 8–12%）
FILL_WARN = 0.20     # 低于它只提醒：细线图表、小人铺底本身面积小，19–20% 对着图看并不空，由看片的人判断


def measure_motion(video: Path, segs: list[dict]) -> dict[str, dict]:
    """量每一句：最久隔几秒才有新东西出现、字幕以上有内容的地方占多少。只看上面 70%（下面是字幕，逐字亮会一直在动，不算）。
    做法：整片缩到 108×192 的灰度帧；相邻两帧平均差 > EVENT，或者某一小块 0.2 秒里变了 BLOCK_EVENT 以上（慢慢打出来的字、慢慢画的线），
    算一次「有新东西出现」，句子开头、结尾也算一次；
    一帧里和这帧底色（中位数）差 > 18 的像素算「有内容」。第一句是满屏新闻图，只有镜头慢推，不查新东西。"""
    import numpy as np
    W, H, FPS = 108, 192, 15
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(video), "-vf", f"fps={FPS},scale={W}:{H},format=gray",
                              "-f", "rawvideo", "-"], capture_output=True, timeout=600).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    n = len(raw) // (W * H)
    if n < 2:
        return {}
    top = int(H * 0.70)
    a = np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W)[:, :top].astype(np.float32)
    diff = np.abs(a[1:] - a[:-1]).mean(axis=(1, 2))
    B, K = 12, 3                                   # 小块边长、往回比几帧（0.2 秒）
    bh, bw = (top // B) * B, (W // B) * B
    slow = np.zeros(n, bool)                       # slow[i]：第 i 帧比 0.2 秒前，有一小块变了很多
    for i in range(K, n):
        d = np.abs(a[i, :bh, :bw] - a[i - K, :bh, :bw]).reshape(bh // B, B, bw // B, B).mean(axis=(1, 3))
        slow[i] = d.max() >= BLOCK_EVENT
    out = {}
    for k, x in enumerate(segs):
        i0, i1 = int(x["start"] * FPS), min(n - 1, int(x["end"] * FPS))
        if i1 - i0 < 2:
            continue
        marks = [i0, *[i for i in range(i0, i1) if diff[i] > EVENT or (i - K >= i0 and slow[i])], i1]
        gap = max(b - c for c, b in zip(marks, marks[1:])) / FPS
        fr = a[min(n - 1, i0 + int((i1 - i0) * 0.7))]
        fill = float((np.abs(fr - np.median(fr)) > 18).mean())
        row = {"在动的时间占比": round(float((diff[i0:i1] > 0.12).mean()), 2), "最久没新东西秒": round(gap, 2), "有内容占比": round(fill, 2)}
        flags = ([f"连续 {row['最久没新东西秒']} 秒没有新东西出现"] if k and gap > NEW_GAP_MAX else []) + ([f"只有 {round(fill * 100)}% 有内容"] if fill < FILL_MIN else [])
        if flags:
            row["不达标"] = flags
        elif fill < FILL_WARN:
            row["提醒"] = [f"有内容 {round(fill * 100)}%，偏少：对着图看空不空"]
        out[x["id"]] = row
    return out


def music_gen(slug: str) -> tuple[bool, str]:
    """跑一次本机配乐模型。没成时返回一句人看得懂的原因（原来只截日志最后几行，全是模型加载信息，看不出为什么）。"""
    try:
        p = subprocess.run([str(local.ace_python()), "tools/gen_music.py", slug, "--n", "2"], cwd=ROOT, capture_output=True, text=True, timeout=1800)
    except subprocess.TimeoutExpired:
        return False, ui.t("超过 30 分钟没生成完", "not finished after 30 minutes")
    except OSError as exc:
        return False, ui.t(f"启动不了：{exc}", f"could not start: {exc}")
    if p.returncode == 0:
        return True, ""
    if p.returncode < 0:
        return False, ui.t(f"进程被系统中止（信号 {-p.returncode}；常见原因：模型所在的盘掉线、内存不够）", f"the process was killed by the system (signal {-p.returncode}; common causes: the drive with the model disconnected, not enough memory)")
    lines = [x.strip() for x in (p.stdout + p.stderr).splitlines() if x.strip()]
    hit = next((x for x in reversed(lines) if any(k in x for k in ("Error", "Exception", "失败", "找不到"))), lines[-1] if lines else "没有任何输出")
    return False, hit[-200:]


def _run(cmd: list[str]) -> tuple[bool, str]:
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=600)
    return p.returncode == 0, (p.stdout + p.stderr)[-4000:]


def pending(cloud: sync.Cloud) -> list[str]:
    """云端标了要做、本机还没「待你看」也没「卡住」的题，旧的先做。"""
    rows = cloud._request("/api/marked")["topics"]
    out = []
    for r in sorted(rows, key=lambda r: r.get("updated") or ""):
        if r.get("mark") != "要做":
            continue
        f = WORK / r["id"] / "状态.json"
        d = json.loads(f.read_text("utf-8")) if f.exists() else {}
        # 外置盘没插这种卡住不算题的毛病，盘插回来就接着做
        if d.get("状态") == "放弃":   # 人删掉的题不自动重做
            continue
        if d.get("状态") not in ("待你看", "卡住") or (d.get("状态") == "卡住" and any(k in str(d.get("说明")) for k in ("外置 SSD", "external drive"))):
            out.append(r["id"])
    return out


PARALLEL = 3   # 最多 3 条同时做；写剧本/写画面/看片并行，配音和渲染排队（见 HEAVY）


def _try_lock(path: Path):
    f = open(path, "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except BlockingIOError:
        f.close()
        return None


def load_local(path: Path, copy: bool = True) -> dict:
    """读一份本地的 选题.json（格式见 docs/topic-format.md）。不连任何云端。"""
    from ..util import StageError
    path = Path(path)
    try:
        topic = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError) as exc:
        raise StageError(ui.t(f"读不了选题文件 {path}：{exc}", f"Cannot read the topic file {path}: {exc}"))
    if not isinstance(topic, dict) or not str(topic.get("title") or "").strip():
        raise StageError(ui.t(f"{path} 里没有 title（这条片讲什么）", f"{path} has no title (what the video is about)"))
    if not ((topic.get("insight") or {}).get("角度")):
        raise StageError(ui.t(f"{path} 里没有 insight.角度（至少写一个角度，格式见 docs/topic-format.md）", f"{path} has no insight.角度 (write at least one angle; format in docs/topic-format.md)"))
    inside = path.resolve().parent
    if inside.parent == (ROOT / "episodes").resolve():        # 放在 episodes/<slug>/选题.json：目录名就是 slug
        topic.setdefault("slug", inside.name)
        if topic.get("demo") and not inside.name.endswith("-run"):   # 仓库自带的示例：拷一份到 episodes/<名字>-run/ 再做，自带的文件一个字不动（12-04）
            run = inside.parent / f"{inside.name}-run"
            if copy and not run.exists():                             # 只是 --dry-run 看一眼：不拷
                shutil.copytree(inside, run, ignore=shutil.ignore_patterns("audio", "visuals", "qa", "final.mp4", "captions.srt"))
                print(ui.t(f"示例拷到 episodes/{run.name}/ 再做，仓库自带的示例文件不改", f"The example is copied to episodes/{run.name}/ and made there; the bundled example files stay unchanged"), flush=True)
            topic["slug"] = run.name
    slug = str(topic.get("slug") or "")
    if slug and not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", slug):
        raise StageError(ui.t(f"slug 只能用小写英文、数字和连字符：{slug!r}", f"slug may use only lowercase letters, digits and hyphens: {slug!r}"))
    if not str(topic.get("id") or "").strip():
        topic["id"] = "t_local_" + (re.sub(r"[^a-z0-9]", "", (slug or path.stem).lower())[:24] or "topic")
    if not isinstance(topic["id"], str) or not ID_OK.fullmatch(topic["id"]):
        raise StageError(ui.t(f"选题的 id 只能用英文、数字、下划线和连字符（它会变成目录名）：{topic['id']!r}", f"The topic id may use only letters, digits, underscores and hyphens (it becomes a folder name): {topic['id']!r}"))
    return topic


def voice_gate() -> str:
    """开工前看一眼声音：能出片返回空字符串，不能就返回一句原因。
    人自己指了本机配音模型目录、目录却不在，多半是外置盘没挂上——等盘回来，不悄悄换成别的声音出片。"""
    from ..util import StageError
    home = local.qwen3_home()
    if local.is_set("VF_QWEN3_HOME") and not home.exists():
        return ui.t(f"配音模型目录 {home} 不在（外置 SSD 没插？），这次不开工", f"The voice model folder {home} is missing (external drive not mounted?), so this run does not start")
    try:
        hot_voice_report()
    except StageError as exc:
        return str(exc)
    return ""


def NO_WORKBENCH() -> str:
    return ui.t("这个版本不带云端选题工作台：用 ./vf hot produce --local <选题.json> 拿本地选题出片（格式见 docs/topic-format.md）",
                "This version has no cloud topic desk: use ./vf hot produce --local <topic.json> to make a video from a local topic (format in docs/topic-format.md)")


def produce(topic_id: str | None = None, url: str | None = None, dry_run: bool = False, local_file: str | Path | None = None, agent: bool = True, restart: str | None = None) -> str:
    from ..util import StageError
    WORK.mkdir(parents=True, exist_ok=True)
    if local_file:
        try:
            topic = load_local(Path(local_file), copy=not dry_run)
        except StageError as exc:
            return str(exc)
        if dry_run:
            n, a = pick_angle(topic)
            return f"会做：{topic['title']}（角度{n}：{a.get('观众问题') or a.get('钩子')}），slug {Job(topic, None).slug}"
    if not local_file and not agent:
        return ui.t("--no-agent 要和 --local <选题.json> 一起用", "--no-agent works only together with --local <topic.json>")
    if not local_file and sync is None:
        return NO_WORKBENCH()
    slot = next((f for f in (_try_lock(WORK / f".slot{i}") for i in range(PARALLEL)) if f), None) if not dry_run else True
    if not slot:
        return f"已有 {PARALLEL} 条在做，这次跳过"
    if not dry_run:
        blocked = voice_gate()
        if blocked:
            return blocked
    if local_file:
        held = _try_lock(WORK / f".{topic['id']}.lock")
        if not held:
            return "这道题已经有别的进程在做，这次跳过"
        _HOLD.append(held)
        return Job(topic, None, agent=agent).run(restart)
    cloud = sync.Cloud(ROOT, url)
    try:
        ids = [topic_id] if topic_id else pending(cloud)
    except sync.SyncError as exc:
        # 云端读不了（如 D1 额度用光）：本机已经建过目录、还没做完的题照做（按建目录先后）
        dirs = sorted((d for d in WORK.iterdir() if d.is_dir() and d.name.startswith("t_")), key=lambda d: d.stat().st_mtime)
        ids = [d.name for d in dirs if (json.loads((d / "状态.json").read_text("utf-8")) if (d / "状态.json").exists() else {}).get("状态") not in ("待你看", "卡住", "放弃")]
        print(ui.t(f"云端取清单失败（{exc}），改做本机未完成的 {len(ids)} 题", f"Could not get the list from the cloud ({exc}); making the {len(ids)} unfinished local topic(s) instead"))
    if not dry_run:   # 别的进程正在做的题跳过（每题一把锁，进程退出自动释放）
        held = []
        for i in ids:
            f = _try_lock(WORK / f".{i}.lock")
            if f:
                held.append(f)
                ids = [i]
                break
        else:
            ids = []
        _HOLD.extend(held)
    if not ids:
        return "没有待做的题"
    try:
        topic = cloud.topic(ids[0])
    except sync.SyncError as exc:
        # 11-23：云端 D1 额度用光时 /api/topic 报 500；上次写剧本时存过一份 选题.json，就用本机这份接着做
        tail = slug_for(ids[0]).split("-", 1)[1]
        found = sorted((ROOT / "episodes").glob(f"hot*-{tail}/选题.json"))
        if not found:
            raise
        saved = found[-1]
        topic = json.loads(saved.read_text("utf-8"))
        print(ui.t(f"云端取题失败（{exc}），改用本机 {saved.relative_to(ROOT)}", f"Could not get the topic from the cloud ({exc}); using the local {saved.relative_to(ROOT)}"))
    if dry_run:
        n, a = pick_angle(topic)
        return f"会做：{topic['title']}（角度{n}：{a.get('观众问题') or a.get('钩子')}），slug {slug_for(topic['id'])}，排队 {len(ids)} 题"
    if not isinstance(topic.get("id"), str) or not ID_OK.fullmatch(topic["id"]):
        return ui.t(f"选题的 id 不合规（只能用英文、数字、下划线和连字符）：{topic.get('id')!r}", f"The topic id is not valid (only letters, digits, underscores and hyphens): {topic.get('id')!r}")
    return Job(topic, cloud).run(restart)
