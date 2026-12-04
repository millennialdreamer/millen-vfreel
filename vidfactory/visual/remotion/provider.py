"""Remotion provider：同步 props/音频 → 生成 scene 注册表 → npx remotion render。"""
from __future__ import annotations
import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path
from ...paths import Episode, REMOTION_DIR
from ...util import log, run, need, write_json, StageError
from ... import ui

COMPOSITION_ID = "Episode"
SRC = REMOTION_DIR / "src"
EPISODES_SRC = SRC / "episodes"
PUBLIC_EPISODE = REMOTION_DIR / "public" / "episode"


def ensure_node_modules() -> None:
    need("npx")
    if not (REMOTION_DIR / "node_modules" / "remotion").exists():
        log(ui.t("首次使用：npm install（约 1–3 分钟）", "First run: npm install (about 1–3 minutes)"))
        run(["npm", "install", "--no-fund", "--no-audit"], cwd=REMOTION_DIR)


def _slug_ident(slug: str) -> str:
    ident = re.sub(r"[^A-Za-z0-9_]", "_", slug)
    return ("ep_" + ident) if re.match(r"^[0-9]", ident) or not ident else "ep_" + ident


def write_registry() -> list[str]:
    """扫 src/episodes/<slug>/index.tsx，生成 registry.ts。没有 scenes 的集走 AutoScene。"""
    EPISODES_SRC.mkdir(parents=True, exist_ok=True)
    slugs = sorted(p.parent.name for p in EPISODES_SRC.glob("*/index.tsx") if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", p.parent.name))   # 目录名要拼进 import，只认规矩的名字
    imports = [f'import {{ scenes as {_slug_ident(s)} }} from "./{s}";' for s in slugs]
    entries = [f'  "{s}": {_slug_ident(s)},' for s in slugs]
    body = (
        ui.t("// 自动生成，勿手改：由 vidfactory/visual/remotion/provider.py 扫描 src/episodes/*/index.tsx 得到\n",
             "// Generated, do not edit: vidfactory/visual/remotion/provider.py builds it from src/episodes/*/index.tsx\n")
        + 'import type { SceneRegistry } from "../types";\n'
        + "\n".join(imports) + ("\n" if imports else "")
        + "\nexport const registry: Record<string, SceneRegistry> = {\n" + "\n".join(entries) + "\n};\n"
    )
    (EPISODES_SRC / "registry.ts").write_text(body, encoding="utf-8")
    return slugs


def sync(ep: Episode, props: dict) -> None:
    """把这一集的 props 和音频放进 Remotion 工程，Studio 和渲染都读同一份。"""
    PUBLIC_EPISODE.mkdir(parents=True, exist_ok=True)
    if ep.master_wav.exists():
        shutil.copy2(ep.master_wav, PUBLIC_EPISODE / "master.wav")
    # 本集素材（新闻原图等）跟着进 public/episode/assets，组件用 staticFile("episode/assets/<文件名>")
    shutil.rmtree(PUBLIC_EPISODE / "assets", ignore_errors=True)
    if (ep.dir / "assets").is_dir():
        shutil.copytree(ep.dir / "assets", PUBLIC_EPISODE / "assets")
    write_json(SRC / "current-props.json", props)
    slugs = write_registry()
    if ep.slug not in slugs:
        log(ui.t(f"提示：src/episodes/{ep.slug}/index.tsx 不存在，所有句子走 AutoScene 默认画面", f"Note: src/episodes/{ep.slug}/index.tsx does not exist, so every line uses the default AutoScene picture"))


def _segments(props: dict) -> list[tuple[str, int, int]]:
    """按句切段：[段名, 起帧, 止帧]（闭区间）。第一段从 0 帧起，覆盖片头静音。"""
    lines = props["lines"]
    starts = [0] + [l["from"] for l in lines[1:]]
    ends = [s - 1 for s in starts[1:]] + [props["durationInFrames"] - 1]
    return [(l["id"], a, b) for l, a, b in zip(lines, starts, ends)]


CACHE_FILE = "cache.json"
CACHE_VERSION = "1"   # 渲染参数（编码、色彩、图片格式）改了就加一，旧缓存全部作废


def _stamp(h, root: Path, skip=lambda rel: False, content: bool = False) -> None:
    """把一个目录的样子记进指纹。画面代码只有几 MB，记内容；字体、素材图记大小和修改时间，不读内容。"""
    for f in sorted(root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(root).as_posix()
        if skip(rel) or "/." in "/" + rel:
            continue
        h.update(rel.encode())
        if content:
            h.update(f.read_bytes())
        else:
            st = f.stat()
            h.update(f"{st.st_size}:{st.st_mtime_ns}".encode())


def _fingerprint(ep: Episode) -> str:
    """一段画面除了自己那句的数据，还取决于：画面代码、这一集的场景代码、字体等公共文件、本集素材。任何一样变了，所有段重渲。"""
    h = hashlib.sha256(CACHE_VERSION.encode())
    _stamp(h, SRC, lambda rel: rel in ("current-props.json", "episodes/registry.ts")
           or (rel.startswith("episodes/") and not rel.startswith(f"episodes/{ep.slug}/")), content=True)
    _stamp(h, REMOTION_DIR / "public", lambda rel: rel.startswith("episode/"))
    for extra in ("package-lock.json", "remotion.config.ts"):
        f = REMOTION_DIR / extra
        if f.exists():
            h.update(f.read_bytes())
    if (ep.dir / "assets").is_dir():
        _stamp(h, ep.dir / "assets")
    return h.hexdigest()


def _whole_film(ep: Episode, props: dict) -> bool:
    """有些画法一句的画面会用到全片的句子（旧片的顶栏、「一个世界」模式），这种片每段的指纹带上全部句子。"""
    if not props.get("base"):
        return True
    idx = ep.scenes_dir / "index.tsx"
    return idx.exists() and "__world" in idx.read_text("utf-8", errors="ignore")


def segment_keys(ep: Episode, props: dict) -> dict[str, str]:
    """每段的指纹：同一个指纹，渲出来逐帧相同（分段渲染是确定的，见 render_segmented），可以直接用上次的文件。"""
    base = _fingerprint(ep)
    # 画面渲染是静音的：配乐、音效只进声音，不改像素。出片那步排音效、定配乐在渲染之后，不能让它们把缓存冲掉
    glob = {k: v for k, v in props.items() if k not in ("lines", "music", "audioSrc")}
    whole = props["lines"] if _whole_film(ep, props) else None     # 「一个世界」会按音效排动作，这种片带全部字段
    lines = {l["id"]: (i, {k: v for k, v in l.items() if k != "sfx"}) for i, l in enumerate(props["lines"])}
    keys = {}
    for name, a, b in _segments(props):
        i, line = lines[name]
        blob = json.dumps({"base": base, "global": glob, "line": line, "index": i, "total": len(props["lines"]),
                           "frames": [a, b], "whole": whole}, ensure_ascii=False, sort_keys=True)
        keys[f"{a:05d}_{name}.mp4"] = hashlib.sha256(blob.encode()).hexdigest()
    return keys


def render_segmented(ep: Episode, props: dict, concurrency: int | None = None, jobs: int = 3) -> Path:
    """每句单独渲染、单独编码（每段从关键帧开始），再无损拼接成 video.mp4。

    2026-11-06 验收教训：整片并发渲染时各标签页的文字抗锯齿缓存不同，没改的镜头也会有 50–85 dB 的细微差异，
    素材哈希一变，「按哈希计数、按哈希盖章」就乱了。单独渲一段两次逐帧相同；每段自带关键帧、互不参考，
    所以改一句只会改那一段的字节，其它镜头逐字节不变。先 bundle 一次，各段共用。

    12-01：每段记一个指纹（segment_keys）。重渲时指纹没变的段直接用上次的文件，只渲变了的句子——
    自审返工改两句，就只渲两句。VF_RENDER_CACHE=0 关掉，全部重渲。
    """
    from concurrent.futures import ThreadPoolExecutor
    ensure_node_modules()
    sync(ep, props)
    seg_dir = ep.visuals_dir / "segments"
    seg_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    segs = _segments(props)
    keys = segment_keys(ep, props)
    old = {}
    if os.environ.get("VF_RENDER_CACHE", "1") != "0":
        try:
            old = json.loads((seg_dir / CACHE_FILE).read_text("utf-8"))
        except (OSError, ValueError):
            old = {}
    names = [f"{a:05d}_{n}.mp4" for n, a, _ in segs]
    for f in seg_dir.glob("*.mp4"):          # 用不上的旧段（句子删了、时间轴挪了、指纹变了）清掉
        if f.name not in names or old.get(f.name) != keys[f.name]:
            f.unlink()
    todo = [s for s, fn in zip(segs, names) if not (seg_dir / fn).exists()]
    (seg_dir / CACHE_FILE).unlink(missing_ok=True)   # 渲到一半断了，下次不会把半截的段当成好的

    if todo:
        bundle = REMOTION_DIR / "build"
        run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={bundle}", "--log=error"], cwd=REMOTION_DIR, env={**os.environ, "CI": "1"})

        def one(seg):
            name, a, b = seg
            out = seg_dir / f"{a:05d}_{name}.mp4"
            cmd = ["npx", "remotion", "render", str(bundle), COMPOSITION_ID, str(out), f"--frames={a}-{b}", "--muted", "--codec=h264",
                   "--image-format=jpeg", "--color-space=bt709", f"--props={ep.props}", "--log=error", "--gl=angle"]
            if concurrency:
                cmd.append(f"--concurrency={concurrency}")
            try:
                run(cmd, cwd=REMOTION_DIR, env={**os.environ, "CI": "1"}, capture=True)
            except StageError:   # 偶发失败（2026-11-07 实测一次）重试一次；分段渲染是确定的，重试不改变结果
                log(ui.t(f"段 {name} 渲染失败，重试一次", f"Segment {name} failed to render. Retrying once."))
                run(cmd, cwd=REMOTION_DIR, env={**os.environ, "CI": "1"}, capture=True)
            return out

        with ThreadPoolExecutor(max(1, jobs)) as ex:
            list(ex.map(one, todo))
    write_json(seg_dir / CACHE_FILE, {fn: keys[fn] for fn in names if (seg_dir / fn).exists()})
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{fn}'\n" for fn in names), encoding="utf-8")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(ep.video)], capture=True)
    elapsed = time.time() - t0
    write_json(ep.render_log, {
        "composition": COMPOSITION_ID, "mode": "segmented", "segments": len(segs), "durationInFrames": props["durationInFrames"],
        "fps": props["fps"], "seconds_of_video": round(props["durationInFrames"] / props["fps"], 2), "render_seconds": round(elapsed, 1),
        "realtime_ratio": round(elapsed / (props["durationInFrames"] / props["fps"]), 2), "machine": os.uname().machine,
        "rerendered": [n for n, _, _ in todo], "reused": len(segs) - len(todo),
    })
    log(ui.t(f"分段渲染 {len(segs)} 段（重渲 {len(todo)} 段，沿用 {len(segs) - len(todo)} 段）、{props['durationInFrames']/props['fps']:.1f}s 视频用了 {elapsed:.1f}s",
             f"Rendered {len(segs)} segments ({len(todo)} re-rendered, {len(segs) - len(todo)} reused): {props['durationInFrames']/props['fps']:.1f}s of video took {elapsed:.1f}s"))
    return ep.video


def render(ep: Episode, props: dict, concurrency: int | None = None, frames: str | None = None,
           scale: float | None = None) -> Path:
    if not frames and not scale and os.environ.get("VF_RENDER_MODE", "segmented") == "segmented":
        return render_segmented(ep, props, concurrency=concurrency)
    ensure_node_modules()
    sync(ep, props)
    ep.visuals_dir.mkdir(parents=True, exist_ok=True)
    out = ep.video
    common = ["npx", "remotion", "render", "src/index.ts", COMPOSITION_ID]
    tail = [f"--props={ep.props}", "--log=info", "--gl=angle"]   # 星芒/漏光是 WebGL（@remotion/starburst、light-leaks）
    if concurrency:
        tail.append(f"--concurrency={concurrency}")
    if scale:
        tail.append(f"--scale={scale}")
    if frames:
        out = ep.visuals_dir / "frames"
        shutil.rmtree(out, ignore_errors=True)
        cmd = common + [str(out), f"--frames={frames}", "--image-format=png"] + tail
    else:
        cmd = common + [str(out), "--muted", "--codec=h264", "--image-format=jpeg", "--color-space=bt709"] + tail
    t0 = time.time()
    run(cmd, cwd=REMOTION_DIR, env={**os.environ, "CI": "1"})
    elapsed = time.time() - t0
    if not frames:
        write_json(ep.render_log, {
            "composition": COMPOSITION_ID, "durationInFrames": props["durationInFrames"], "fps": props["fps"],
            "seconds_of_video": round(props["durationInFrames"] / props["fps"], 2),
            "render_seconds": round(elapsed, 1),
            "realtime_ratio": round(elapsed / (props["durationInFrames"] / props["fps"]), 2),
            "concurrency": concurrency or "default", "machine": os.uname().machine,
        })
        log(ui.t(f"渲染 {props['durationInFrames']/props['fps']:.1f}s 视频用了 {elapsed:.1f}s", f"Rendering {props['durationInFrames']/props['fps']:.1f}s of video took {elapsed:.1f}s"))
    return out


def studio(ep: Episode, props: dict) -> None:
    ensure_node_modules()
    sync(ep, props)
    log(ui.t("Studio 只打印地址，不会自动开浏览器", "Studio only prints its address; it does not open a browser"))
    run(["npx", "remotion", "studio", "src/index.ts", "--no-open"], cwd=REMOTION_DIR)


def scaffold_scenes(ep: Episode, props: dict, force: bool = False) -> Path:
    """给一集生成 scenes 骨架：每句一个 TODO 组件，Claude 在此基础上写画面。"""
    target = ep.scenes_dir / "index.tsx"
    if target.exists() and not force:
        raise StageError(ui.t(f"{target} 已存在，加 --force 覆盖", f"{target} already exists. Add --force to overwrite it."))
    ep.scenes_dir.mkdir(parents=True, exist_ok=True)
    one = lambda t: " ".join(str(t).split())           # 写进注释的字一律压成一行：稿子里带换行的话，后半截会被当成代码
    parts = [
        f"// {one(props['slug'])} — {one(props['title'])}",
        ui.t("// 每个 line id 对应一个 Scene 组件；没写的 id 自动走 AutoScene。", "// One Scene component per line id; ids without one use AutoScene."),
        'import React from "react";',
        'import type { SceneRegistry, SceneProps } from "../../types";',
        'import { KineticText } from "../../components";',
        "",
    ]
    names = []
    for ln in props["lines"]:
        name = "Scene_" + re.sub(r"[^A-Za-z0-9_]", "_", ln["id"])
        names.append((ln["id"], name))
        parts += [
            ui.t(f"// {one(ln['id'])} 旁白：{one(ln['text'])}", f"// {one(ln['id'])} narration: {one(ln['text'])}"),
            ui.t(f"// 画面要求：{one(ln['visualPrompt'] or '（未填 visual_prompt）')}", f"// Picture: {one(ln['visualPrompt'] or '(no visual_prompt yet)')}"),
            f"const {name}: React.FC<SceneProps> = ({{ line, theme }}) => (",
            f"  <KineticText text={{line.onScreen}} theme={{theme}} />",
            ");", "",
        ]
    parts.append("export const scenes: SceneRegistry = {")
    parts += [f'  "{lid}": {name},' for lid, name in names]
    parts.append("};")
    target.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return target
