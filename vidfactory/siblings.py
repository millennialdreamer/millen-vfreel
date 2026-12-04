"""合集里的另外两个技能：装了就用上，没装照旧出片。

- millen-plotreel（故事骨架）：写稿前从它的解说骨架里挑一种、把每一拍排好，再照拍写句子；
  写完用它的规则查「开头的问题结尾答上、中间每 8 秒都有问题悬着、一句不超过一口气」。
- millen-tunereel（配乐）：片子先出一版只有旁白和音效的，tunereel 从现成的音乐里挑一首铺上去、
  定音量、自查；点歌单存在 episodes/<slug>/music/cue_sheet.json，返工重出时按同一份点歌单自动重铺。

写稿、配乐的模型手里没有任意 shell，只能跑 ./vf 的几条子命令，所以这里给两个技能各包一个口：
./vf plot <slug> <fit|check|narrate|blindread> …、./vf music <slug> <analyze-video|reactions|fetch|…> …
当前目录固定在本集的 plot/ 或 music/，参数里不许出现 ..（出不了本集目录）。
「我有权使用这首歌」只能由人自己在 tunereel 的设置里打开，模型不能替人声明，所以 --i-have-rights 一律拦下。
"""
from __future__ import annotations
import glob
import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from . import local, ui
from .paths import ROOT

SKILLS = {   # 简称 → (技能名, 认它的标志文件, 指路的设置名)
    "plotreel": ("millen-plotreel", "scripts/fit.py", "VF_PLOTREEL"),
    "tunereel": ("millen-tunereel", "tools/bgm.py", "VF_TUNEREEL"),
}
PLOT_TOOLS = ("fit", "check", "narrate", "blindread")
MUSIC_TOOLS = ("analyze-video", "reactions", "fetch", "lyrics", "analyze-track", "find-repeats", "lay", "check", "preview")
BLOCKED_ARGS = ("--i-have-rights", "--确认有权使用")
CUE = "cue_sheet.json"
PLATFORM = "platform_music.json"   # 只能在平台站内加的歌：tunereel 写这个、不铺进成片（格式见它的 references/07_cue_sheet_format.md）
OFF = ("0", "off", "no", "false", "不用")


def _candidates(name: str) -> list[Path]:
    skill = SKILLS[name][0]
    home = Path.home()
    # Claude Code 的配置目录：设了 CLAUDE_CONFIG_DIR 就先看它，再看默认的 ~/.claude（12-04 验收：只看 ~/.claude 时自定义目录里装的插件找不到）
    custom = [Path(os.environ["CLAUDE_CONFIG_DIR"]).expanduser()] if os.environ.get("CLAUDE_CONFIG_DIR") else []
    configs = list(dict.fromkeys(custom + [home / ".claude"]))
    out = [ROOT / ".claude" / "skills" / skill] + [c / "skills" / skill for c in configs] + [home / ".agents" / "skills" / skill]
    # 当插件装的：<配置目录>/plugins/cache/<市场>/<插件>/<版本>/
    for c in configs:
        out += [Path(p) for p in sorted(glob.glob(str(c / "plugins" / "cache" / "*" / skill / "*")), reverse=True)]
    return out


def find(name: str) -> Path | None:
    """装了就返回技能目录，没装返回 None。设置名（如 VF_TUNEREEL）写成 0/off 就当没装；写成路径就只认那个路径。"""
    skill, marker, key = SKILLS[name]
    want = local.get(key)
    if want.lower() in OFF or local.get("VF_SIBLINGS").lower() in OFF:
        return None
    for d in ([Path(want).expanduser()] if want else _candidates(name)):
        if (d / marker).is_file():
            return d.resolve()
    return None


def found() -> dict[str, Path]:
    return {n: p for n in SKILLS if (p := find(n))}


@lru_cache(maxsize=None)
def tune_python(root: Path) -> str | None:
    """跑 tunereel 用哪个 Python：它要 numpy、scipy、librosa、soundfile。依次试 VF_TUNEREEL_PY、技能自己的 .venv、本仓库的 Python、python3。"""
    tries = [local.get("VF_TUNEREEL_PY"), str(root / ".venv" / "bin" / "python"), sys.executable, shutil.which("python3") or ""]
    for py in tries:
        if not py or not Path(py).expanduser().exists():
            continue
        try:
            r = subprocess.run([str(Path(py).expanduser()), "-c", "import numpy, scipy, librosa, soundfile"], capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            continue
        if r.returncode == 0:
            return str(Path(py).expanduser())
    return None


def music_cache(root: Path) -> Path:
    """tunereel 把下好的歌放在哪（配乐的模型要读那里的分析结果）。"""
    for f in (Path.home() / ".config" / "bgm-director" / "config.json",):
        try:
            conf = json.loads(f.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        for k in ("audio_cache", "音频缓存"):
            if conf.get(k):
                return Path(str(conf[k])).expanduser()
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "bgm-director"


def _safe(args: list[str]) -> str:
    """参数有问题就返回原因，没问题返回空字符串。"""
    for a in args:
        if ".." in Path(a).parts or a.startswith("~"):
            return ui.t(f"参数「{a}」指到了本集目录外面：只用本集 plot/ 或 music/ 里的文件",
                        f"Argument \"{a}\" points outside this episode. Only use files in this episode's plot/ or music/ folder.")
        if a.split("=")[0] in BLOCKED_ARGS:
            return ui.t("「有权使用这首歌」只能由人自己在 tunereel 的设置里打开（allow_download），这里不能替人声明",
                        "\"I have the rights to this song\" can only be turned on by a person in tunereel's settings (allow_download). It cannot be declared from here.")
    return ""


def episode_lang(ep: Path) -> str:
    """这一集的语言：script.json 顶层 lang；稿子还没写（挑骨架是写稿前）就看 选题.json 的 lang；都没有是中文。
    12-04：以前只看 script.json，挑骨架时它还不存在，英文片的骨架和口播检查都按中文跑了（闰秒例片）。"""
    for name in ("script.json", "选题.json"):
        try:
            got = json.loads((ep / name).read_text("utf-8")).get("lang")
        except (OSError, ValueError, AttributeError):
            continue
        if got:
            return str(got)
    return "zh"


def run_plot(ep: Path, tool: str, args: list[str], lang: str = "zh") -> int:
    """在本集 plot/ 目录里跑 plotreel 的一个脚本，输出原样打出来，返回它的退出码（0 过、1 没过、2 等回答）。"""
    root = find("plotreel")
    if root is None:
        print(ui.t("没装 millen-plotreel：写稿照 1-script.md 自己挑结构",
                   "millen-plotreel is not installed. Pick a structure yourself as 1-script.md describes."))
        return 1
    if tool not in PLOT_TOOLS:
        print(ui.t(f"plot 只能跑 {' / '.join(PLOT_TOOLS)}", f"plot can only run: {' / '.join(PLOT_TOOLS)}"))
        return 1
    why = _safe(args)
    if why:
        print(why)
        return 1
    work = ep / "plot"
    work.mkdir(parents=True, exist_ok=True)
    lang = "zh" if lang.startswith("zh") else lang if lang in ("en", "ja") else "zh"
    cmd = [sys.executable, str(root / "scripts" / f"{tool}.py"), *args]
    if "--lang" not in args:
        cmd += ["--lang", "zh" if lang == "zh" else "en"]   # plotreel 的说明只有中英两种；日文稿用英文说明
    return subprocess.run(cmd, cwd=work).returncode


def run_music(ep: Path, tool: str, args: list[str]) -> int:
    """在本集 music/ 目录里跑 tunereel 的一个子命令。"""
    root = find("tunereel")
    if root is None:
        print(ui.t("没装 millen-tunereel", "millen-tunereel is not installed."))
        return 1
    if tool not in MUSIC_TOOLS:
        print(ui.t(f"music 只能跑 {' / '.join(MUSIC_TOOLS)}", f"music can only run: {' / '.join(MUSIC_TOOLS)}"))
        return 1
    why = _safe(args)
    if why:
        print(why)
        return 1
    py = tune_python(root)
    if not py:
        print(ui.t("找不到装着 numpy、scipy、librosa、soundfile 的 Python：照 tunereel 的 README 装好，或用 VF_TUNEREEL_PY 指到它",
                   "No Python with numpy, scipy, librosa and soundfile found. Install them as tunereel's README says, or point VF_TUNEREEL_PY to that Python."))
        return 1
    work = ep / "music"
    work.mkdir(parents=True, exist_ok=True)
    return subprocess.run([py, str(root / "tools" / "bgm.py"), tool, *args], cwd=work).returncode


def speech_windows(ep: Path) -> list[list[float]]:
    """每句真正在说话的时间段（秒），给 tunereel 做「说话时压音乐」用。"""
    segs = json.loads((ep / "audio" / "segments.json").read_text("utf-8"))["segments"]
    out = []
    for s in segs:
        if s.get("silent"):
            continue
        start = float(s["start"])
        end = float(s.get("speech_end") or start + float(s.get("speech") or (float(s["end"]) - start)))
        if end > start:
            out.append([round(start, 3), round(end, 3)])
    return out


def prepare_music(ep: Path) -> Path:
    """出完不带音乐的成片之后：拷一份到 music/voice.mp4，写好说话时间段，给配乐那步用。"""
    work = ep / "music"
    work.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ep / "final.mp4", work / "voice.mp4")
    (work / "dialogue_windows.json").write_text(json.dumps(speech_windows(ep)) + "\n", "utf-8")
    return work


def lay(ep: Path, log=print) -> tuple[bool, str]:
    """有点歌单就把歌铺到刚出的成片上（返工重出时也走这里），成片换成带音乐的那版。
    返回 (铺上没有, 一句说明)。没有点歌单返回 (False, "")。"""
    work = ep / "music"
    cue_path = work / CUE
    root = find("tunereel")
    if not cue_path.exists() or root is None:
        return False, ""
    py = tune_python(root)
    if not py:
        return False, ui.t("找不到能跑 tunereel 的 Python，这次成片没有音乐",
                           "No Python that can run tunereel was found, so this video has no music. Set VF_TUNEREEL_PY.")
    prepare_music(ep)
    cue = json.loads(cue_path.read_text("utf-8"))
    cue["film"] = str(work / "voice.mp4")
    cue["out"] = str(work / "scored.mp4")
    cue["film_type"] = "voiceover"
    cue.pop("subtitles", None)
    length = float(json.loads((ep / "audio" / "segments.json").read_text("utf-8"))["duration"])
    segs = [x for x in cue.get("segments") or [] if float(x.get("film_start", 0)) < length - 0.5]
    for x in segs:                                    # 返工后片子变短：超出片尾的段剪掉
        if float(x.get("film_end", length)) > length:
            x["film_end"] = round(length, 3)
    if segs:
        cue["segments"] = segs
    cue["dialogue_windows"] = speech_windows(ep)       # 返工后句子时间会变：每次按这一版的配音重算
    cue_path.write_text(json.dumps(cue, ensure_ascii=False, indent=1) + "\n", "utf-8")
    p = subprocess.run([py, str(root / "tools" / "bgm.py"), "preview", str(cue_path)], cwd=work, capture_output=True, text=True)
    scored = work / "scored.mp4"
    if not scored.exists():
        return False, ui.t("tunereel 没铺成：", "tunereel could not lay the music: ") + (p.stdout + p.stderr)[-600:]
    # tunereel 出的 mp4 没把索引挪到文件头：重新封装一遍（不重新编码），网上能边下边播，出片检查也认
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(scored), "-c", "copy", "-movflags", "+faststart",
                        str(ep / "final.mp4")], capture_output=True, text=True)
    if r.returncode != 0:
        return False, ui.t("铺好的片子重新封装失败：", "Re-muxing the scored video failed: ") + r.stderr[-300:]
    faults, unmeasured = self_check_faults(work / "scored.mp4.self_check.json")
    song = Path(str(cue.get("song") or "")).parent.name or Path(str(cue.get("song") or "")).name
    sep = ui.t("；", "; ")
    said = ui.t("自查有硬伤：", "self-check found hard faults: ") + sep.join(faults) if faults else ui.t("自查没报硬伤", "self-check found no hard faults")
    if unmeasured:
        said += ui.t("；没量出来的硬伤项：", "; hard-fault items not measured: ") + sep.join(unmeasured)
    log(ui.t(f"配乐：millen-tunereel 铺了 {song}（{said}）", f"Music: millen-tunereel laid {song} ({said})"))
    return True, "；".join(faults)


def self_check_faults(path: Path) -> tuple[list[str], list[str]]:
    """读 tunereel 的自查文件，返回 (没过的硬伤项, 没量出来的硬伤项)。
    先读 machine 那块（字段名不跟着界面语言变）；老版本 tunereel 没有它，就退回读顶层字段（中文界面时字段名是中文）。"""
    try:
        check = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return [], []
    if not isinstance(check, dict):
        return [], []
    m = check.get("machine")
    if isinstance(m, dict) and "hard_fault_numbers_failed" in m:
        return [str(x) for x in m.get("hard_fault_numbers_failed") or []], [str(x) for x in m.get("hard_fault_numbers_unmeasured") or []]
    def pick(*keys):
        for k in keys:
            if isinstance(check.get(k), list):
                return [str(x) for x in check[k]]
        return []
    return pick("hard_faults_failed", "硬伤没过"), pick("hard_faults_unmeasured", "硬伤没量")


def platform_song(ep: Path) -> str:
    """tunereel 判定这首歌只能在平台站内加时写的 platform_music.json，翻成交片说明里给人看的一句。没有这个文件返回空字符串。"""
    try:
        d = json.loads((ep / "music" / PLATFORM).read_text("utf-8"))
    except (OSError, ValueError):
        return ""
    if not isinstance(d, dict) or not d.get("song"):
        return ""
    if ui.lang() == "en":
        where = {"douyin": "Douyin", "tiktok": "TikTok", "youtube": "YouTube", "bilibili": "Bilibili", "xiaohongshu": "Xiaohongshu"}.get(str(d.get("platform", "")).lower(), str(d.get("platform") or "the platform"))
        out = f"When uploading, add \"{d['song']}\"" + (f" ({d['artist']})" if d.get("artist") else "") + f" inside {where}"
        if d.get("song_start") not in (None, ""):
            out += f", starting at {d['song_start']} s into the song"
        if d.get("volume"):
            out += f", volume: {d['volume']}"
        if d.get("film_start") not in (None, "") and d.get("film_end") not in (None, ""):
            out += f", under the video from {d['film_start']} to {d['film_end']} s"
        out += "."
        if d.get("why"):
            out += f" Why this song: {d['why']}."
        if d.get("fallback"):
            out += f" If the platform does not have it, use: {d['fallback']}."
        return out + " Listen to it yourself after adding it (the self-check cannot measure songs added on the platform)."
    where = {"douyin": "抖音", "tiktok": "TikTok", "youtube": "YouTube", "bilibili": "B站", "xiaohongshu": "小红书"}.get(str(d.get("platform", "")).lower(), str(d.get("platform") or "平台"))
    out = f"上传时在{where}站内加《{d['song']}》" + (f"（{d['artist']}）" if d.get("artist") else "")
    if d.get("song_start") not in (None, ""):
        out += f"，从歌的第 {d['song_start']} 秒起"
    if d.get("volume"):
        out += f"，音量：{d['volume']}"
    if d.get("film_start") not in (None, "") and d.get("film_end") not in (None, ""):
        out += f"，铺在片子 {d['film_start']}–{d['film_end']} 秒"
    out += "。"
    if d.get("why"):
        out += f"为什么选它：{d['why']}。"
    if d.get("fallback"):
        out += f"站内没有这首就换：{d['fallback']}。"
    return out + "加完要人自己听一遍再发（自查量不到站内加的歌）。"


def plot_check(ep: Path) -> str:
    """写稿用了 plotreel 的话，跑它的口播检查（plot/ 里的口播句文件）。没过返回它的输出，过了或没用返回空字符串。"""
    root = find("plotreel")
    work = ep / "plot"
    lines = next((p for name in ("lines.json", "口播句.json") if (p := work / name).exists()), None)
    if root is None or lines is None:
        return ""
    lang = "zh" if episode_lang(ep).startswith("zh") else "en"     # plotreel 的说明只有中英两种（同 run_plot）
    p = subprocess.run([sys.executable, str(root / "scripts" / "narrate.py"), lines.name, "--check", "--lang", lang],
                       cwd=work, capture_output=True, text=True)
    return "" if p.returncode == 0 else (p.stdout + p.stderr)[-1500:]


def agent_dirs() -> tuple[list[Path], list[Path]]:
    """写稿、配乐的模型额外能读、能写哪些目录（装了才有）。"""
    read, write = [], []
    if (p := find("plotreel")):
        read.append(p)
    if (t := find("tunereel")):
        read += [t, music_cache(t)]
        write.append(t / "local")      # 用过的歌记在 tunereel 的 local/ 里，下次不重复用
    return read, write
