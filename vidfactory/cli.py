"""./vf <stage> <slug> [options]。stage 顺序：new → (写 script.json) → tts → scaffold → (写 scenes) → visuals → mux → qa → publish。"""
from __future__ import annotations
import argparse
import json
import sys
from .paths import Episode, EPISODES, REMOTION_DIR, ROOT
from .mech import MechError, check_mechs, load_mechs, match_text
from .schema import load_script, warnings_for, skeleton, ScriptError
from .util import StageError, log, need, write_json, read_json
from . import scriptlint
from . import assets as asset_mod
from . import audio, timeline, mux as mux_mod, qa as qa_mod, publish as publish_mod, visual, firstframe, facts
from .ui import t, lang as ui_lang
try:
    from . import craft, learn      # 讲解片的打磨流程和发布后学习账本（可选；没有这两个模块时对应的命令不出现）
except ImportError:
    craft = learn = None


def cmd_new(a):
    ep = Episode(a.slug)
    if ep.script.exists() and not a.force:
        raise StageError(t(f"{ep.script} 已存在", f"{ep.script} already exists (add --force to overwrite)"))
    ep.dir.mkdir(parents=True, exist_ok=True)
    write_json(ep.script, new_skeleton(a.slug, a.title or a.slug))
    log(t(f"已建 {ep.script}，去填 lines", f"Created {ep.script}. Fill in its lines next."))


# 英文界面新建的剧本：占位话换成英文，片子语言也默认英文（中文上限 40 字，英文占位句按中文数会超）。
# 只换给人填的占位话；column、format、music 这些程序读的值照旧。scriptlint.PLACEHOLDERS 认这几句的开头。
SKELETON_EN = {
    "lang": "en",
    "stop_reason": "Why would a viewer stop scrolling? (one sentence; fill this in before writing lines)",
    "structure": "Pick a structure name from docs/structures.md",
    "hero": "Hero of the picture: one concrete object or character",
    "main_claim": "The main claim in one sentence",
    "takeaway": "The judgment tool the viewer takes away",
}
SKELETON_EN_LINE = {
    "text": "First narration line, short.", "on_screen": "Big screen text",
    "visual_prompt": "Describe the picture: which component, which number to stress, what motion",
    "broll_keywords": ["keyword"],
}


def new_skeleton(slug: str, title: str) -> dict:
    """./vf new 写的骨架：占位话跟界面语言走。"""
    sk = skeleton(slug, title)
    if ui_lang() == "en":
        sk.update(SKELETON_EN)
        sk["sources"][0].update({"title": "Source title", "org": "Organization"})
        sk["claims"][0]["text"] = "One checkable claim"
        sk["lines"][0].update(SKELETON_EN_LINE)
        sk["lines"][0]["visual"]["word"] = SKELETON_EN_LINE["on_screen"]
    return sk


def _need_script(ep: Episode) -> None:
    if not ep.script.exists():
        raise StageError(t(f"找不到剧本: {ep.script}", f"No script at {ep.script}. Create it first: ./vf new {ep.slug} --title \"...\""))


def _need_episode(a) -> None:
    """带 slug 的命令（new 除外）都要这一集已经在：不在就说一句人话、返回非零，不甩 traceback，
    也不留下空的集目录（plot / music / shot / asset 会顺手建目录）。"""
    slug = getattr(a, "slug", None)
    if not slug or a.cmd == "new":
        return
    ep = Episode(slug)
    if not ep.dir.is_dir():
        raise StageError(t(f"没有这一集：{ep.dir} 不存在。先用 ./vf new {slug} --title \"...\" 建，或检查 slug 拼写",
                           f"No episode \"{slug}\": {ep.dir} does not exist. Create it with ./vf new {slug} --title \"...\", or check the spelling."))


def cmd_validate(a):
    ep = Episode(a.slug)
    _need_script(ep)
    s = load_script(ep.script)
    for w in warnings_for(s):
        log("⚠ " + w)
    look = read_json(ep.script).get("base")      # 长相由底座 base 定；没写 base 的老剧本才看 theme
    look_zh, look_en = (f"底座 {look}", f"base {look}") if look else (f"主题 {s.theme}", f"theme {s.theme}")
    log(t(f"剧本合法：{len(s.lines)} 句，{look_zh}，{s.format['width']}x{s.format['height']}@{s.format['fps']}",
          f"Script is valid: {len(s.lines)} lines, {look_en}, {s.format['width']}x{s.format['height']}@{s.format['fps']}"))
    return s


def cmd_facts(a):
    """核对主张、引用和素材授权，并生成发布简介可用的来源列表。"""
    ep = Episode(a.slug)
    report = facts.run(ep)
    for claim in report["claims"]:
        used = t("、", ", ").join(claim["used_by"]) or t("未被句子使用", "not used by any line")
        log(t(f"{claim['id']}: {claim['status']}；使用于 {used}", f"{claim['id']}: {claim['status']}; used by {used}"))
    for warning in report["warnings"]:
        log("⚠ " + warning)
    for error in report["errors"]:
        log("✗ " + error)
    log(t(f"来源列表 → {report['sources_path']}", f"Source list → {report['sources_path']}"))
    if report["errors"]:
        raise StageError(t(f"事实检查失败：{len(report['errors'])} 项错误", f"Fact check failed: {len(report['errors'])} error(s)"))


def pick_voice(ep: Episode, s) -> None:
    """手动配音也认选的音色：这条片 script.json 写了 voice_pick 就用它；没写、也没自己写 voice 那一格，就用这台机器 voices.py use 选的。
    点了名的音色用不了就停下说清楚，不悄悄换声音（自动出片那边是退回本机声音并记进 voice_report）。"""
    from .tts import catalog
    raw = read_json(ep.script)
    if raw.get("voice_report"):          # 自动出片已经定过这条片用哪个声音（退回也记了原因），这里不再改
        return
    name = str(raw.get("voice_pick") or "").strip() or ("" if raw.get("voice") else catalog.picked())
    if name:
        s.voice = {**catalog.resolve(name, float((raw.get("voice") or {}).get("speed") or 1.0))}
        log(t(f"配音用选的音色：{name}", f"Voiceover uses the picked voice: {name}"))
    elif not raw.get("voice"):
        # 这条片什么声音都没写、这台机器也没选过：按固定顺序找第一个能用的，并写回剧本——以后重跑还是同一个声音，交片时看得到用的是谁
        from . import lang as _lang
        voice, report = catalog.auto_voice(lang=_lang.of(raw))
        s.voice = {**voice}
        raw["voice"], raw["voice_report"] = {**voice}, report
        ep.script.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", "utf-8")
        why = t(f"（{report['退回原因']}）", f" ({report['退回原因']})") if report["退回原因"] else ""
        log(t(f"这条片没指定声音，自动用：{report['实际']}{why}。想换：tools/voices.py list",
              f"No voice set for this video, using: {report['实际']}{why}. To change it: tools/voices.py list"))


def cmd_tts(a):
    ep = Episode(a.slug); _need_script(ep); s = load_script(ep.script)
    pick_voice(ep, s)
    audio.build_master(ep, s, force=a.force)
    props = timeline.build_props(ep, s)
    timeline.write_srt(ep, props)
    log(t(f"时间轴 → {ep.props}（{props['durationInFrames']} 帧 @ {props['fps']}fps）", f"Timeline → {ep.props} ({props['durationInFrames']} frames @ {props['fps']}fps)"))


def _props(ep: Episode):
    """每次都从 script.json + segments.json 重建，避免改了剧本描述却用旧 props。"""
    _need_script(ep)
    s = load_script(ep.script)
    timeline.build_props(ep, s)
    return s, read_json(ep.props)


def cmd_scaffold(a):
    ep = Episode(a.slug); _, props = _props(ep)
    p = visual.get("remotion").scaffold_scenes(ep, props, force=a.force)
    log(t(f"scenes 骨架 → {p}", f"Scene skeleton → {p}"))


def cmd_visuals(a):
    ep = Episode(a.slug); s, props = _props(ep)
    if read_json(ep.script).get("base") and not (ep.scenes_dir / "index.tsx").exists():
        from .hot.produce import write_collage_index      # 剧本定了底座：每句画面由 visual 决定，自动挂通用镜头，不用手写场景
        write_collage_index(ep.scenes_dir, ep.dir)
    provider = visual.get(a.provider)
    if a.studio:
        provider.studio(ep, props); return
    out = provider.render(ep, props, concurrency=a.concurrency, frames=a.frames, scale=a.scale)
    log(t(f"画面 → {out}", f"Picture → {out}"))


def cmd_mux(a):
    mux_mod.mux(Episode(a.slug))


def cmd_qa(a):
    rep = qa_mod.check(Episode(a.slug), extract_frames=not a.no_frames)
    if not rep["passed"]:
        sys.exit(2)


def cmd_publish(a):
    publish_mod.publish(Episode(a.slug))


def cmd_firstframe(a):
    ep = Episode(a.slug); _props(ep)
    if not all(r["ok"] for r in firstframe.check(ep)):
        sys.exit(2)


def cmd_all(a):
    cmd_validate(a); cmd_tts(a)
    a.studio = False; a.frames = None
    if not all(r["ok"] for r in firstframe.check(Episode(a.slug))):
        log(t("✗ 有句子第 0 帧是空画面，先修组件入场", "✗ Some lines start on an empty frame 0. Fix the component entrance first.")); sys.exit(2)
    cmd_visuals(a); cmd_mux(a); cmd_qa(a)
    if not a.no_publish:
        cmd_publish(a)


def cmd_sample(a):
    ep = Episode(a.slug); _, props = _props(ep); craft.sample(ep, props, a.until)


def cmd_sheet(a):
    ep = Episode(a.slug); _, props = _props(ep); craft.sheet(ep, props, a.sample)


def cmd_lint(a):
    ep = Episode(a.slug); _, props = _props(ep)
    if craft.lint(ep, props, a.sample)["问题"]: sys.exit(2)


def cmd_jury(a):
    ep = Episode(a.slug); _, props = _props(ep); craft.jury(ep, props, a.sample, a.models)


def cmd_loop(a):
    """一轮制作自检：样片（或整片）→ 机器审美检查 → 独立评审。评委分数只是参考意见，不设及格线、没有否决权（2026-11-20）。"""
    ep = Episode(a.slug); _, props = _props(ep)
    if a.until: craft.sample(ep, props, a.until)
    else: visual.get("remotion").render(ep, props); mux_mod.mux(ep)
    craft.lint(ep, props, bool(a.until)); craft.jury(ep, props, bool(a.until), a.models)


def cmd_scriptlint(a):
    r = scriptlint.lint_script(Episode(a.slug).dir)
    for x in r["errs"]: log("✗ " + x)
    for x in r["warns"]: log("⚠ " + x)
    log(t(f"剧本 lint：{len(r['errs'])} 错误 / {len(r['warns'])} 警告", f"Script lint: {len(r['errs'])} error(s) / {len(r['warns'])} warning(s)"))
    if r["errs"]: sys.exit(2)


def cmd_styleframe(a):
    ep = Episode(a.slug); _, props = _props(ep)
    craft.styleframe(ep, props, [int(x) for x in a.frames.split(",")] if a.frames else None)


def cmd_status(a):
    craft.status(Episode(a.slug), a.note)


def cmd_card(a):
    errs, _ = learn.check(learn.card(a.slug, a.freeze))
    if errs: sys.exit(2)


def cmd_obs(a):
    learn.obs(a.slug, a.day, a.raw, a.set or [])


def cmd_ledger(a):
    learn.ledger()


def cmd_budget(a):
    learn.budget()


def cmd_calib(a):
    learn.calib(a.batch)


def cmd_doctor(a):
    from . import doctor
    sys.exit(doctor.run())


def cmd_mech_list(a):
    for mech in load_mechs(ROOT):
        print(f"{mech['id']}  {mech['名']}  {mech['一句话']}")


def cmd_mech_show(a):
    mech = next((m for m in load_mechs(ROOT) if m["id"] == a.id), None)
    if mech is None:
        raise MechError(t(f"机制 {a.id} 不存在", f"Mechanism {a.id} does not exist"))
    print(json.dumps(mech, ensure_ascii=False, indent=2))


def cmd_mech_match(a):
    mechs = load_mechs(ROOT)
    names = {m["id"]: m["名"] for m in mechs}
    matches = match_text(a.text, mechs, top=a.top)
    if not matches:
        print(t("没有匹配的机制", "No matching mechanism"))
    for mid, score, hits in matches:
        print(f"{mid}  {names[mid]}  {score:.4f}  {t('命中：', 'hits: ')}{t('、', ', ').join(hits)}")


def cmd_mech_check(a):
    errors = check_mechs(ROOT)
    if errors:
        raise MechError(t("机制库校验失败：", "Mechanism library check failed:") + "\n" + "\n".join(f"- {error}" for error in errors))
    print(t(f"机制库校验通过：{len(load_mechs(ROOT))} 条", f"Mechanism library OK: {len(load_mechs(ROOT))} entries"))


DESCRIPTION_EN = """./vf <stage> <slug> [options]. Stage order: new → (write script.json) → tts → scaffold → (write scenes) → visuals → mux → qa → publish.
Make a whole video from a topic file: ./vf hot produce --local <topic.json>. Check this machine: ./vf doctor."""


def main(argv=None):
    p = argparse.ArgumentParser(prog="vf", description=t(__doc__, DESCRIPTION_EN))
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, slug=True, **kw):
        sp = sub.add_parser(name, **kw)
        if slug:
            sp.add_argument("slug")
        sp.set_defaults(fn=fn)
        return sp

    sp = add("new", cmd_new, help=t("新建一集的 script.json 骨架", "Create a script.json skeleton for a new episode")); sp.add_argument("--title"); sp.add_argument("--force", action="store_true")
    asset = sub.add_parser("asset", help=t("取开放许可图片并登记到 script.json", "Fetch openly licensed images and register them in script.json"))
    asset_actions = asset.add_subparsers(dest="asset_action", required=True)
    fetch = asset_actions.add_parser("fetch", help=t("按馆藏单件 ID 下载图片", "Download an image by museum object ID"))
    fetch.add_argument("slug")
    sources = fetch.add_mutually_exclusive_group(required=True)
    sources.add_argument("--met", metavar="objectID")
    sources.add_argument("--aic", metavar="id")
    sources.add_argument("--cma", metavar="id")
    sources.add_argument("--commons", metavar="File:xxx.jpg")
    fetch.add_argument("--id", dest="asset_id", help=t("素材编号，例如 A3；默认自动递增", "Asset ID, e.g. A3; auto-increments by default"))
    def cmd_asset_fetch(a):
        source = next(name for name in ("met", "aic", "cma", "commons") if getattr(a, name) is not None)
        record = asset_mod.fetch(a.slug, source, getattr(a, source), a.asset_id)
        log(t(f"素材已登记：{record['id']} → {record['path']}（{record['license']}，SHA256 {record['sha256']}）",
              f"Asset registered: {record['id']} → {record['path']} ({record['license']}, SHA256 {record['sha256']})"))
    fetch.set_defaults(fn=cmd_asset_fetch)
    page = asset_actions.add_parser("page", help=t("列出一个出处网页里的图片地址（只走公网；找到想用的再 asset grab）", "List image URLs on a source page (public web only; then use asset grab)"))
    page.add_argument("slug"); page.add_argument("url")
    def cmd_asset_page(a):
        for row in asset_mod.page_images(a.url):
            print(f"{row['图']}\t{row['说明']}")
    page.set_defaults(fn=cmd_asset_page)
    grab = asset_actions.add_parser("grab", help=t("把一张图下到本集 assets/素材/<名字>.jpg（只收图片；出处和署名自己登记进 script.json）", "Download one image to assets/素材/<name>.jpg of this episode (images only; register source and credit in script.json yourself)"))
    grab.add_argument("slug"); grab.add_argument("url"); grab.add_argument("--name", required=True, help=t("存成什么名字（英文数字，不带扩展名）", "File name to save as (letters and digits, no extension)"))
    def cmd_asset_grab(a):
        dst = asset_mod.grab_image(a.slug, a.url, a.name)
        log(t(f"已存 {dst.relative_to(Episode(a.slug).dir)}（剧本里写 素材/{dst.name}）",
              f"Saved {dst.relative_to(Episode(a.slug).dir)} (in the script, write 素材/{dst.name})"))
    grab.set_defaults(fn=cmd_asset_grab)
    def cmd_shot(a):
        from .hot import shots as shots_mod
        ep = Episode(a.slug)
        if not a.url:
            _need_script(ep)
        rows = shots_mod.grab(ep.dir, a.url) if a.url else shots_mod.for_episode(ep.dir)
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
    sp = add("shot", cmd_shot, help=t("截出处网页、推文、论坛帖当素材（要装 playwright）：不带 --url 截剧本 sources 里的网址", "Screenshot source pages, posts or threads as assets (needs playwright); without --url, uses the URLs in the script's sources"))
    sp.add_argument("--url", nargs="+", help=t("只截这几个网址", "Only screenshot these URLs"))
    def cmd_cover(a):
        from . import cover as cover_mod
        from .paths import DIST
        ep = Episode(a.slug)
        _need_script(ep)
        script = read_json(ep.script)
        out = DIST / ep.slug
        out.mkdir(parents=True, exist_ok=True)
        plan = cover_mod.plan(script, ep.dir / "assets")
        cover_mod.render(ep.dir / "assets", plan, out / "cover.jpg")
        cover_mod.thumb(out / "cover.jpg", out / cover_mod.thumb_name())
        print(t(f"封面：{out / 'cover.jpg'}（主体 {plan['kind']}，大字 {plan['lines']}）\n标题：{script.get('title')}",
                f"Cover: {out / 'cover.jpg'} (subject {plan['kind']}, big text {plan['lines']})\nTitle: {script.get('title')}"))
        for line in cover_mod.check(script, ep.dir / "assets"):
            print("·", line)
    add("cover", cmd_cover, help=t("单看封面：渲一张 + 主页小图，并列出程序查出的毛病", "Cover only: render the cover and the profile thumbnail, and list problems found"))
    def cmd_plot(a):
        from . import siblings
        ep = Episode(a.slug).dir
        sys.exit(siblings.run_plot(ep, a.tool, a.args, siblings.episode_lang(ep)))
    sp = add("plot", cmd_plot, help=t("装了 millen-plotreel 时：在本集 plot/ 里跑它的 fit / check / narrate / blindread（挑骨架、排拍子、查口播）", "With millen-plotreel installed: run its fit / check / narrate / blindread in this episode's plot/ (structure, beats, voiceover check)"))
    sp.add_argument("tool"); sp.add_argument("args", nargs=argparse.REMAINDER)
    def cmd_music(a):
        from . import siblings
        sys.exit(siblings.run_music(Episode(a.slug).dir, a.tool, a.args))
    sp = add("music", cmd_music, help=t("装了 millen-tunereel 时：在本集 music/ 里跑它的子命令（找歌、量歌、铺歌、自查）", "With millen-tunereel installed: run its subcommands in this episode's music/ (find, measure, lay and check a track)"))
    sp.add_argument("tool"); sp.add_argument("args", nargs=argparse.REMAINDER)
    add("validate", cmd_validate, help=t("校验剧本", "Validate the script"))
    add("facts", cmd_facts, help=t("核对 claims/素材授权，并生成 dist/sources.md", "Check claims and asset licenses, and write dist/sources.md"))
    sp = add("tts", cmd_tts, help=t("逐句配音，生成 master.wav + segments.json + props.json + srt", "Voice every line; writes master.wav + segments.json + props.json + srt")); sp.add_argument("--force", action="store_true")
    sp = add("scaffold", cmd_scaffold, help=t("生成这一集的 Remotion scenes 骨架", "Create the Remotion scenes skeleton for this episode")); sp.add_argument("--force", action="store_true")
    sp = add("visuals", cmd_visuals, help=t("渲染画面（provider=remotion）", "Render the picture (provider=remotion)"))
    sp.add_argument("--provider", default="remotion"); sp.add_argument("--studio", action="store_true", help=t("开 Remotion Studio 预览（不自动开浏览器）", "Start Remotion Studio for preview (does not open a browser)"))
    sp.add_argument("--concurrency", type=int); sp.add_argument("--frames", help=t("只出几帧 PNG，如 0,90,180", "Only render these frames as PNG, e.g. 0,90,180")); sp.add_argument("--scale", type=float, help=t("缩放渲染，0.5 快速看效果", "Render scale; 0.5 for a quick look"))
    add("mux", cmd_mux, help=t("合成 final.mp4", "Mix and mux final.mp4"))
    sp = add("qa", cmd_qa, help=t("检查规格并抽帧", "Check specs and extract frames")); sp.add_argument("--no-frames", action="store_true")
    add("publish", cmd_publish, help=t("打好发布包到 dist/<slug>/（不上传；上传由人手动）", "Build the publish pack in dist/<slug>/ (no upload; you upload by hand)"))
    add("firstframe", cmd_firstframe, help=t("检查每句第 0 帧不是空画面", "Check that no line starts on an empty frame 0"))
    sp = add("all", cmd_all, help="validate→tts→visuals→mux→qa→publish")
    sp.add_argument("--provider", default="remotion"); sp.add_argument("--concurrency", type=int); sp.add_argument("--scale", type=float)
    sp.add_argument("--force", action="store_true"); sp.add_argument("--no-frames", action="store_true"); sp.add_argument("--no-publish", action="store_true")
    add("scriptlint", cmd_scriptlint, help=t("剧本层检查：钩子/说教结尾/stop_reason/三重重复/跨集重复/同模板", "Script checks: hook, preachy ending, stop_reason, triple repetition, repeats across episodes, same template"))
    if craft and learn:
        sp = add("sample", cmd_sample, help=t("只渲前 N 秒并混音 → qa/sample.mp4（先把开头做对）", "Render and mix only the first N seconds → qa/sample.mp4 (get the opening right first)")); sp.add_argument("--until", type=float, default=15)
        sp = add("sheet", cmd_sheet, help=t("抽帧总览 + 每句中点帧 → qa/sheet/", "Frame overview + the middle frame of every line → qa/sheet/")); sp.add_argument("--sample", action="store_true")
        sp = add("lint", cmd_lint, help=t("机器审美检查：蓝紫霓虹、整句画面不变、第0帧太暗、长静止、同帧弹入、源码禁令", "Machine look checks: blue-purple neon, static lines, dark frame 0, long stills, simultaneous pop-ins, banned source patterns")); sp.add_argument("--sample", action="store_true")
        sp = add("jury", cmd_jury, help=t("独立评审：看图模型按 7 维给参考意见（只看得到静态帧，不设及格线、不拦片）", "Independent review: vision models give advice on 7 dimensions (still frames only, no pass mark, never blocks)")); sp.add_argument("--sample", action="store_true"); sp.add_argument("--models", type=int, default=2)
        sp = add("loop", cmd_loop, help=t("一轮自检：样片/整片 → lint → jury", "One self-check round: sample or full video → lint → jury")); sp.add_argument("--until", type=float); sp.add_argument("--models", type=int, default=2)
        sp = add("styleframe", cmd_styleframe, help=t("首帧确认：渲钩子/爆点/收尾 3 张关键帧拼成 qa/styleframes.png（整片前先看）", "Style frames: render hook / first payoff / ending into qa/styleframes.png (look before the full render)")); sp.add_argument("--frames", help=t("自定帧号，如 30,400,900", "Custom frame numbers, e.g. 30,400,900"))
        sp = add("status", cmd_status, help=t("更新 episodes/<slug>/STATUS.md（开工先读、收工必跑）", "Update episodes/<slug>/STATUS.md (read it first, run it last)")); sp.add_argument("--note", help=t("追加一条人工记录", "Append a manual note"))
        sp = add("card", cmd_card, help=t("建/查作品卡 learning/episodes/<slug>.json（配方、预测、失败标准、取数、下一步）", "Create or check the episode card learning/episodes/<slug>.json")); sp.add_argument("--freeze", action="store_true", help=t("锁定预测，之后改了会报错", "Freeze the predictions; later edits raise an error"))
        sp = add("obs", cmd_obs, help=t("追加一次发布后取数（第 2/7/30 天，原始文件必填）", "Add a post-publish observation (day 2/7/30; raw file required)")); sp.add_argument("--day", type=int, required=True); sp.add_argument("--raw", required=True); sp.add_argument("--set", nargs="*", help=t("指标=值，如 播放=320 完播率=0.31", "metric=value, e.g. 播放=320 完播率=0.31"))
        add("ledger", cmd_ledger, slug=False, help=t("重建总账 learning/ledger.tsv，列出该取数/该对答案/该决定的集", "Rebuild learning/ledger.tsv and list episodes that need data, review or a decision"))
        add("budget", cmd_budget, slug=False, help=t("复杂度预算：规则数、拦片检查、记忆量、场景代码行数、提交牵动面（只报数）", "Complexity budget: rules, blocking checks, memory size, scene code lines, commit spread (report only)"))
        sp = add("calib", cmd_calib, slug=False, help=t("给一批“先预测再看”的盲测记分", "Score a batch of predict-then-look blind tests")); sp.add_argument("batch")
    add("doctor", cmd_doctor, slug=False, help=t("检查环境", "Check this machine: what is installed and which voice videos will use"))
    from .hot import cli_hot
    cli_hot.register(sub, add)
    mech = add("mech", cmd_mech_list, slug=False, help=t("机制库：列出、查看、匹配、校验", "Mechanism library: list, show, match, check"))
    actions = mech.add_subparsers(dest="mech_action", required=True)
    actions.add_parser("list", help=t("列出全部机制", "List all mechanisms")).set_defaults(fn=cmd_mech_list)
    show = actions.add_parser("show", help=t("查看一条机制的完整字段", "Show all fields of one mechanism"))
    show.add_argument("id")
    show.set_defaults(fn=cmd_mech_show)
    match = actions.add_parser("match", help=t("按标题或文本匹配机制", "Match mechanisms against a title or text"))
    match.add_argument("text")
    match.add_argument("--top", type=int, default=3, help=t("最多返回几条，默认 3", "Return at most this many, default 3"))
    match.set_defaults(fn=cmd_mech_match)
    actions.add_parser("check", help=t("校验字段、id、号段与关联引用", "Check fields, ids, ranges and cross references")).set_defaults(fn=cmd_mech_check)

    a = p.parse_args(argv)
    try:
        _need_episode(a)
        a.fn(a)
    except (StageError, ScriptError, ValueError) as e:
        log(f"✗ {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
