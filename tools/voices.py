#!/usr/bin/env python3
"""选配音音色：抖音、剪映上最常见的那批原声，清单和试听在 .claude/skills/millen-vfreel/声音/。

    .venv/bin/python tools/voices.py list              # 列出能选的音色、各自要哪把钥匙、现在能不能用
    .venv/bin/python tools/voices.py use 解说小帅       # 这台机器以后出片都用它（存在 ~/.config/vidfactory/voice.txt）
    .venv/bin/python tools/voices.py use --clear       # 取消，回到本机声音
    .venv/bin/python tools/voices.py try 解说小帅       # 用它真读三句（要钥匙，花几分钱），存成 wav 给你听
    .venv/bin/python tools/voices.py try ryan          # 本机开源模型自带的预置音色也一样（不用钥匙；先跑 ./setup-voice.sh 装模型）
    .venv/bin/python tools/voices.py fetch [名字…]     # 把试听原声从公开地址取到本机（不带名字 = 全部；录音不进仓库）
一条片单独换音色：script.json 里写 "voice_pick": "解说小帅"。先听后选：先 fetch，再打开 声音/试听/<名字>.m4a。
"""
from __future__ import annotations
import argparse
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from vidfactory.tts import catalog, get  # noqa: E402
from vidfactory.util import StageError  # noqa: E402

TEXT = ["英伟达董事会让黄仁勋走了，十一天后又把他请了回来。", "他走后七个交易日，市值蒸发约一点一六万亿美元。", "规则管得住普通人，管不住公司离不开的人。"]
WHO = {"volc": "火山引擎", "azure": "微软"}


def list_() -> None:
    now = catalog.picked()
    print(f"现在选的：{now or '没选（用本机声音）'}\n")
    for v in catalog.entries():
        rank = f"{v['排行']:>2}" if v["排行"] else " —"
        state = "能用" if not catalog.ready(v) else "缺钥匙"
        mark = "→" if v["名字"] == now else " "
        fit = "适合热点解说" if v["适合热点解说"] else ""
        print(f"{mark}{rank} {v['名字']}｜{v['男女']}｜{v['用途']}｜{WHO[v['提供方']]} {v['编号']}｜{state}｜{fit}")
        print(f"      {v['费用']}")
    why = catalog.preset_ready()
    print(f"\n本机开源模型自带的预置音色（免费、不用钥匙；{'能用' if not why else why}）：")
    for n, note in catalog.PRESETS.items():
        print(f"{'→' if n == now else ' '}   {n}｜{note}")
    local = catalog.local_names()
    if local:
        print("\n这台机器自己存的本机声音（不用钥匙，同样用 use <名字> 选）：" + "、".join(("→" if n == now else "") + n for n in local))
    have = sum((catalog.DIR / v["试听"]).exists() for v in catalog.entries())
    print(f"\n试听：{catalog.DIR / '试听'}/<名字>.m4a（本机已有 {have}/{len(catalog.entries())} 段；没有的跑 tools/voices.py fetch 现取）")
    print("怎么开通、怎么付费：.claude/skills/millen-vfreel/voice/paid-voices.md")


def fetch(names: list[str]) -> None:
    """试听原声不跟仓库走（那是各家的录音）：从清单里记的公开地址现取，每段最多留 15 秒，放本机 声音/试听/。"""
    rows = [catalog.find(n) for n in names] if names else catalog.entries()
    for v in rows:
        out = catalog.DIR / v["试听"]
        out.parent.mkdir(parents=True, exist_ok=True)
        url = v["试听来源"]["地址"]
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r, tempfile.NamedTemporaryFile(suffix=Path(url).suffix or ".mp3") as tmp:
                tmp.write(r.read()); tmp.flush()
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-t", "15", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                                "-ar", "48000", "-ac", "1", "-c:a", "aac", "-b:a", "96k", str(out)], check=True)
            print(f"✓ {v['名字']} → {out}（{v['试听来源']['谁放的']}）")
        except Exception as e:      # noqa: BLE001  一个取不到不耽误别的
            print(f"✗ {v['名字']} 没取到：{e}\n  自己打开听：{url}")


def use(name: str, clear: bool) -> None:
    if clear or not name:
        catalog.pick("")
        print("已取消，以后出片用本机声音")
        return
    v = catalog.pick(name)
    if v["提供方"] == "qwen3_clone":
        print(f"已选本机声音「{v['名字']}」，以后出片都用它（不用钥匙；模型放在外置盘的话要插着盘）")
        return
    if v["提供方"] == "qwen3":
        why = catalog.preset_ready()
        print(f"已选本机预置音色「{v['名字']}」，以后出片都用它（不用钥匙）" + (f"\n注意：现在还用不了，出片会退回别的声音。{why}" if why else ""))
        return
    why = catalog.ready(v)
    print(f"已选「{v['名字']}」（{WHO[v['提供方']]} {v['编号']}），以后出片都用它")
    if why:
        print(f"注意：现在还用不了，出片会先退回本机声音。{why}")


def try_(name: str, out: str, speed: float) -> None:
    v = catalog.resolve(name, speed)          # 清单里的官方音色、本机预置音色、自己存的本机声音都认；用不了会说原因
    if v["provider"] == "qwen3":              # 预置音色照全自动流程的口吻和语速读，听到的就是出片的样子
        from vidfactory.hot import produce
        v = {**produce.OLD_FAST_VOICE, "speaker": v["speaker"]}
    d = Path(out or ROOT / "dist" / "试读") / str(name).strip()
    d.mkdir(parents=True, exist_ok=True)
    opts = {k: x for k, x in v.items() if k != "provider"}
    mod = get(v["provider"])
    outs = [d / f"{i}.wav" for i in range(1, len(TEXT) + 1)]
    if hasattr(mod, "synthesize_batch"):      # 本机模型加载一次要几十秒，三句一起读
        mod.synthesize_batch(list(zip(TEXT, outs)), **opts)
    else:
        for t, o in zip(TEXT, outs):
            mod.synthesize(t, o, **opts)
    for o in outs:
        print(o)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    u = sub.add_parser("use"); u.add_argument("name", nargs="?", default=""); u.add_argument("--clear", action="store_true")
    f = sub.add_parser("fetch"); f.add_argument("names", nargs="*")
    t = sub.add_parser("try"); t.add_argument("name"); t.add_argument("--out", default=""); t.add_argument("--speed", type=float, default=1.15)
    a = ap.parse_args()
    try:
        if a.cmd == "list":
            list_()
        elif a.cmd == "fetch":
            fetch(a.names)
        elif a.cmd == "use":
            use(a.name, a.clear)
        else:
            try_(a.name, a.out, a.speed)
    except StageError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
