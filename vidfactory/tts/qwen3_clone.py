"""千问复刻版（Base，外置盘本机，Apache-2.0）——照一段参考音的嗓音和腔调来读，全片、每条片都是同一个声音。

复刻版模型会连参考音的腔调（重音、句尾、节奏）一起学过来，所以读出来的嗓音和腔调都跟着参考音走。

声音放在 $VF_QWEN3_HOME/voices/<名字>/：ref.wav（24k 单声道，8–15 秒）、ref.txt（参考音的文字）。
只许用自己的声音或已获授权的声音；怎么放见 .claude/skills/millen-vfreel/voice/your-own-voice.md。
script.json 里这样用：  "voice": {"provider": "qwen3_clone", "name": "<名字>"}
"""
from __future__ import annotations
import json
import os
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from ..util import log, run, need, StageError
from . import breeze, qwen3
from .. import ui

MODEL_DIR = qwen3.HOME / "models" / "Qwen3-TTS-12Hz-1.7B-Base-8bit"
VOICES = qwen3.HOME / "voices"
WORKER = Path(__file__).with_name("qwen3_clone_worker.py")
SAMPLE_RATE = 48000


def voice_dir(name: str) -> Path:
    d = VOICES / str(name)
    if not name or not (d / "ref.wav").exists() or not (d / "ref.txt").exists():
        have = sorted(p.name for p in VOICES.iterdir() if (p / "ref.wav").exists()) if VOICES.exists() else []
        raise StageError(ui.t(f"没有叫「{name}」的声音（{VOICES}）。现有：{'、'.join(have) or '还没有'}；怎么放自己的声音见 .claude/skills/millen-vfreel/voice/your-own-voice.md",
                              f"No voice named \"{name}\" in {VOICES}. Available: {', '.join(have) or 'none yet'}. "
                              "To add your own voice see .claude/skills/millen-vfreel/voice/your-own-voice.md"))
    return d


def check() -> None:
    if not qwen3.HOME.exists():
        raise StageError(ui.t(f"找不到 {qwen3.HOME}（没装本机配音模型，或者外置盘没插？目录用 VF_QWEN3_HOME 指定）",
                              f"Cannot find {qwen3.HOME}. The local voice model is not installed, or the external drive is not plugged in. Set the folder with VF_QWEN3_HOME"))
    if not (MODEL_DIR / "config.json").exists():
        raise StageError(ui.t(f"缺少复刻版模型 {MODEL_DIR}", f"Missing the voice-clone model {MODEL_DIR}. Run setup-voice.sh to download it"))
    need("ffmpeg")


def _env() -> dict:
    return {**os.environ, "HF_HOME": str(breeze.HOME / "hf_home"), "HF_HUB_OFFLINE": "1", "VF_UI_LANG": ui.lang()}


def _wav_ok(path: Path) -> bool:
    """这句读完了没有：文件在、能打开、里面有声音（进程崩在写文件半截时会留下坏文件）。"""
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() > 2400
    except (OSError, EOFError, wave.Error):
        return False


def synthesize_batch(items: list[tuple[str, Path]], name: str = "", seed: int = 42, asr: bool = True, min_score: float = 0.85,
                     max_tries: int = 3, natural: bool = False, **_) -> None:
    check()
    d = voice_dir(name)
    ref_text = (d / "ref.txt").read_text("utf-8").strip()
    raw = lambda o: Path(o).with_suffix(".24k.wav")
    mark = lambda o: Path(o).with_suffix(".24k.txt")        # 记下这段半成品读的是哪个声音、哪句话
    sig = {str(raw(o)): f"{name}\n{t}" for t, o in items}
    for t, o in items:                                       # 上回崩掉留下的半成品：声音和字都没变才接着用，变了就扔
        if raw(o).exists() and (not mark(o).exists() or mark(o).read_text("utf-8") != sig[str(raw(o))]):
            raw(o).unlink()
    log(ui.t(f"千问复刻版（{name}）合成 {len(items)} 句", f"Qwen3 clone voice ({name}): synthesizing {len(items)} lines"))
    err = ""
    for attempt in range(4):
        # 外置盘偶尔掉一下线，进程会直接崩（退出码 138）。读完的句子留着，只接着读没读完的，最多接三回。
        todo = [(t, o) for t, o in items if not _wav_ok(raw(o))]
        if not todo:
            break
        if attempt:
            log(ui.t(f"  配音进程断了，接着读剩下的 {len(todo)} 句（第 {attempt} 回）",
                     f"  The voice process stopped. Continuing with the remaining {len(todo)} lines (retry {attempt})"))
            time.sleep(8)
        job = {"model": str(MODEL_DIR), "ref_audio": str(d / "ref.wav"), "ref_text": ref_text, "seed": seed,
               "items": [{"text": t, "out": str(raw(o))} for t, o in todo],
               "asr": asr, "min_score": min_score, "max_tries": max_tries,
               "asr_model": str(breeze.HOME / "models" / "whisper-large-v3-turbo")}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(job, f, ensure_ascii=False)
            job_path = f.name
        proc = subprocess.Popen([str(breeze.PY), str(WORKER), job_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_env())
        assert proc.stdout
        for line in proc.stdout:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("event") == "line":
                flag = "✓" if ev.get("ok", True) else ui.t("⚠ 听写不符", "⚠ transcript mismatch")
                stem = Path(ev['out']).name.split('.')[0]
                log(ui.t(f"  {flag} {stem}: {ev['audio_sec']}s / 听写相似度 {ev.get('score')}  「{ev.get('heard', '')}」",
                         f"  {flag} {stem}: {ev['audio_sec']}s / transcript match {ev.get('score')}  \"{ev.get('heard', '')}\""))
                Path(ev["out"]).with_suffix(".asr.json").write_text(json.dumps(ev, ensure_ascii=False), encoding="utf-8")
                Path(ev["out"]).with_suffix(".txt").write_text(sig.get(ev["out"], ""), encoding="utf-8")
        err = proc.stderr.read() if proc.stderr else ""
        proc.wait()
        os.unlink(job_path)
    left = [Path(o).name for _, o in items if not _wav_ok(raw(o))]
    if left:
        raise StageError(ui.t(f"千问复刻版失败，接了三回还有 {len(left)} 句没读出来（{'、'.join(left[:4])}）:\n{err[-1500:]}",
                              f"Qwen3 clone voice failed: after three retries {len(left)} lines are still missing ({', '.join(left[:4])}). "
                              f"Check the external drive and run again:\n{err[-1500:]}"))
    for _, out in items:
        src = Path(out).with_suffix(".24k.wav")
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
              "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse")
        if not natural:
            af += ",loudnorm=I=-16:TP=-1.5:LRA=11"
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", af,
             "-ar", str(SAMPLE_RATE), "-ac", "1", "-sample_fmt", "s16", str(out)], capture=True)
        src.unlink(missing_ok=True)
        src.with_suffix(".txt").unlink(missing_ok=True)
        asr_src = src.with_suffix(".asr.json")
        if asr_src.exists():
            asr_src.replace(Path(out).with_suffix(".asr.json"))


def speak(items: list[tuple[str, Path]], ref_audio: Path, ref_text: str, seed: int = 42) -> None:
    """照任意一段参考音读，原样出 24k 单声道 wav。"""
    check()
    job = {"model": str(MODEL_DIR), "ref_audio": str(ref_audio), "ref_text": ref_text, "seed": seed, "asr": False,
           "items": [{"text": t, "out": str(o)} for t, o in items]}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)
        job_path = f.name
    p = subprocess.run([str(breeze.PY), str(WORKER), job_path], capture_output=True, text=True, env=_env())
    os.unlink(job_path)
    if p.returncode != 0 or not all(Path(o).exists() for _, o in items):
        raise StageError(ui.t(f"千问复刻版失败（退出码 {p.returncode}，138 多半是外置盘掉线）:\n{p.stderr[-800:]}",
                              f"Qwen3 clone voice failed (exit code {p.returncode}; 138 usually means the external drive dropped):\n{p.stderr[-800:]}"))


def synthesize(text: str, out_wav: Path, **opts) -> Path:
    synthesize_batch([(text, out_wav)], **opts)
    return out_wav
