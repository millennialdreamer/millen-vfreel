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
try:
    from . import craft, learn      # 讲解片的打磨流程和发布后学习账本（可选；没有这两个模块时对应的命令不出现）
except ImportError:
    craft = learn = None


def cmd_new(a):
    ep = Episode(a.slug)
    if ep.script.exists() and not a.force:
        raise StageError(f"{ep.script} 已存在")
    ep.dir.mkdir(parents=True, exist_ok=True)
    write_json(ep.script, skeleton(a.slug, a.title or a.slug))
    log(f"已建 {ep.script}，去填 lines")


def cmd_validate(a):
    ep = Episode(a.slug)
    s = load_script(ep.script)
    for w in warnings_for(s):
        log("⚠ " + w)
    log(f"剧本合法：{len(s.lines)} 句，主题 {s.theme}，{s.format['width']}x{s.format['height']}@{s.format['fps']}")
    return s


def cmd_facts(a):
    """核对主张、引用和素材授权，并生成发布简介可用的来源列表。"""
    ep = Episode(a.slug)
    report = facts.run(ep)
    for claim in report["claims"]:
        used = "、".join(claim["used_by"]) or "未被句子使用"
        log(f"{claim['id']}: {claim['status']}；使用于 {used}")
    for warning in report["warnings"]:
        log("⚠ " + warning)
    for error in report["errors"]:
        log("✗ " + error)
    log(f"来源列表 → {report['sources_path']}")
    if report["errors"]:
        raise StageError(f"事实检查失败：{len(report['errors'])} 项错误")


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
        log(f"配音用选的音色：{name}")
    elif not raw.get("voice"):
        # 这条片什么声音都没写、这台机器也没选过：按固定顺序找第一个能用的，并写回剧本——以后重跑还是同一个声音，交片时看得到用的是谁
        from . import lang as _lang
        voice, report = catalog.auto_voice(lang=_lang.of(raw))
        s.voice = {**voice}
        raw["voice"], raw["voice_report"] = {**voice}, report
        ep.script.write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", "utf-8")
        log(f"这条片没指定声音，自动用：{report['实际']}" + (f"（{report['退回原因']}）" if report["退回原因"] else "") + "。想换：tools/voices.py list")


def cmd_tts(a):
    ep = Episode(a.slug); s = load_script(ep.script)
    pick_voice(ep, s)
    audio.build_master(ep, s, force=a.force)
    props = timeline.build_props(ep, s)
    timeline.write_srt(ep, props)
    log(f"时间轴 → {ep.props}（{props['durationInFrames']} 帧 @ {props['fps']}fps）")


def _props(ep: Episode):
    """每次都从 script.json + segments.json 重建，避免改了剧本描述却用旧 props。"""
    s = load_script(ep.script)
    timeline.build_props(ep, s)
    return s, read_json(ep.props)


def cmd_scaffold(a):
    ep = Episode(a.slug); _, props = _props(ep)
    p = visual.get("remotion").scaffold_scenes(ep, props, force=a.force)
    log(f"scenes 骨架 → {p}")


def cmd_visuals(a):
    ep = Episode(a.slug); s, props = _props(ep)
    if read_json(ep.script).get("base") and not (ep.scenes_dir / "index.tsx").exists():
        from .hot.produce import write_collage_index      # 剧本定了底座：每句画面由 visual 决定，自动挂通用镜头，不用手写场景
        write_collage_index(ep.scenes_dir, ep.dir)
    provider = visual.get(a.provider)
    if a.studio:
        provider.studio(ep, props); return
    out = provider.render(ep, props, concurrency=a.concurrency, frames=a.frames, scale=a.scale)
    log(f"画面 → {out}")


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
        log("✗ 有句子第 0 帧是空画面，先修组件入场"); sys.exit(2)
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
    log(f"剧本 lint：{len(r['errs'])} 错误 / {len(r['warns'])} 警告")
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
        raise MechError(f"机制 {a.id} 不存在")
    print(json.dumps(mech, ensure_ascii=False, indent=2))


def cmd_mech_match(a):
    mechs = load_mechs(ROOT)
    names = {m["id"]: m["名"] for m in mechs}
    matches = match_text(a.text, mechs, top=a.top)
    if not matches:
        print("没有匹配的机制")
    for mid, score, hits in matches:
        print(f"{mid}  {names[mid]}  {score:.4f}  命中：{'、'.join(hits)}")


def cmd_mech_check(a):
    errors = check_mechs(ROOT)
    if errors:
        raise MechError("机制库校验失败：\n" + "\n".join(f"- {error}" for error in errors))
    print(f"机制库校验通过：{len(load_mechs(ROOT))} 条")


def main(argv=None):
    p = argparse.ArgumentParser(prog="vf", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, slug=True, **kw):
        sp = sub.add_parser(name, **kw)
        if slug:
            sp.add_argument("slug")
        sp.set_defaults(fn=fn)
        return sp

    sp = add("new", cmd_new, help="新建一集的 script.json 骨架"); sp.add_argument("--title"); sp.add_argument("--force", action="store_true")
    asset = sub.add_parser("asset", help="取开放许可图片并登记到 script.json")
    asset_actions = asset.add_subparsers(dest="asset_action", required=True)
    fetch = asset_actions.add_parser("fetch", help="按馆藏单件 ID 下载图片")
    fetch.add_argument("slug")
    sources = fetch.add_mutually_exclusive_group(required=True)
    sources.add_argument("--met", metavar="objectID")
    sources.add_argument("--aic", metavar="id")
    sources.add_argument("--cma", metavar="id")
    sources.add_argument("--commons", metavar="File:xxx.jpg")
    fetch.add_argument("--id", dest="asset_id", help="素材编号，例如 A3；默认自动递增")
    def cmd_asset_fetch(a):
        source = next(name for name in ("met", "aic", "cma", "commons") if getattr(a, name) is not None)
        record = asset_mod.fetch(a.slug, source, getattr(a, source), a.asset_id)
        log(f"素材已登记：{record['id']} → {record['path']}（{record['license']}，SHA256 {record['sha256']}）")
    fetch.set_defaults(fn=cmd_asset_fetch)
    page = asset_actions.add_parser("page", help="列出一个出处网页里的图片地址（只走公网；找到想用的再 asset grab）")
    page.add_argument("slug"); page.add_argument("url")
    def cmd_asset_page(a):
        for row in asset_mod.page_images(a.url):
            print(f"{row['图']}\t{row['说明']}")
    page.set_defaults(fn=cmd_asset_page)
    grab = asset_actions.add_parser("grab", help="把一张图下到本集 assets/素材/<名字>.jpg（只收图片；出处和署名自己登记进 script.json）")
    grab.add_argument("slug"); grab.add_argument("url"); grab.add_argument("--name", required=True, help="存成什么名字（英文数字，不带扩展名）")
    def cmd_asset_grab(a):
        dst = asset_mod.grab_image(a.slug, a.url, a.name)
        log(f"已存 {dst.relative_to(Episode(a.slug).dir)}（剧本里写 素材/{dst.name}）")
    grab.set_defaults(fn=cmd_asset_grab)
    def cmd_shot(a):
        from .hot import shots as shots_mod
        ep = Episode(a.slug)
        rows = shots_mod.grab(ep.dir, a.url) if a.url else shots_mod.for_episode(ep.dir)
        for row in rows:
            print(json.dumps(row, ensure_ascii=False))
    sp = add("shot", cmd_shot, help="截出处网页、推文、论坛帖当素材（要装 playwright）：不带 --url 截剧本 sources 里的网址")
    sp.add_argument("--url", nargs="+", help="只截这几个网址")
    def cmd_cover(a):
        from . import cover as cover_mod
        from .paths import DIST
        ep = Episode(a.slug)
        script = read_json(ep.script)
        out = DIST / ep.slug
        out.mkdir(parents=True, exist_ok=True)
        plan = cover_mod.plan(script, ep.dir / "assets")
        cover_mod.render(ep.dir / "assets", plan, out / "cover.jpg")
        cover_mod.thumb(out / "cover.jpg", out / "cover_主页小图.jpg")
        print(f"封面：{out / 'cover.jpg'}（主体 {plan['kind']}，大字 {plan['lines']}）\n标题：{script.get('title')}")
        for line in cover_mod.check(script, ep.dir / "assets"):
            print("·", line)
    add("cover", cmd_cover, help="单看封面：渲一张 + 主页小图，并列出程序查出的毛病")
    def cmd_plot(a):
        from . import siblings
        lang = str(read_json(Episode(a.slug).script).get("lang") or "zh") if Episode(a.slug).script.exists() else "zh"
        sys.exit(siblings.run_plot(Episode(a.slug).dir, a.tool, a.args, lang))
    sp = add("plot", cmd_plot, help="装了 millen-plotreel 时：在本集 plot/ 里跑它的 fit / check / narrate / blindread（挑骨架、排拍子、查口播）")
    sp.add_argument("tool"); sp.add_argument("args", nargs=argparse.REMAINDER)
    def cmd_music(a):
        from . import siblings
        sys.exit(siblings.run_music(Episode(a.slug).dir, a.tool, a.args))
    sp = add("music", cmd_music, help="装了 millen-tunereel 时：在本集 music/ 里跑它的子命令（找歌、量歌、铺歌、自查）")
    sp.add_argument("tool"); sp.add_argument("args", nargs=argparse.REMAINDER)
    add("validate", cmd_validate, help="校验剧本")
    add("facts", cmd_facts, help="核对 claims/素材授权，并生成 dist/sources.md")
    sp = add("tts", cmd_tts, help="逐句配音，生成 master.wav + segments.json + props.json + srt"); sp.add_argument("--force", action="store_true")
    sp = add("scaffold", cmd_scaffold, help="生成这一集的 Remotion scenes 骨架"); sp.add_argument("--force", action="store_true")
    sp = add("visuals", cmd_visuals, help="渲染画面（provider=remotion）")
    sp.add_argument("--provider", default="remotion"); sp.add_argument("--studio", action="store_true", help="开 Remotion Studio 预览（不自动开浏览器）")
    sp.add_argument("--concurrency", type=int); sp.add_argument("--frames", help="只出几帧 PNG，如 0,90,180"); sp.add_argument("--scale", type=float, help="缩放渲染，0.5 快速看效果")
    add("mux", cmd_mux, help="合成 final.mp4")
    sp = add("qa", cmd_qa, help="检查规格并抽帧"); sp.add_argument("--no-frames", action="store_true")
    add("publish", cmd_publish, help="打好发布包到 dist/<slug>/（不上传；上传由人手动）")
    add("firstframe", cmd_firstframe, help="检查每句第 0 帧不是空画面")
    sp = add("all", cmd_all, help="validate→tts→visuals→mux→qa→publish")
    sp.add_argument("--provider", default="remotion"); sp.add_argument("--concurrency", type=int); sp.add_argument("--scale", type=float)
    sp.add_argument("--force", action="store_true"); sp.add_argument("--no-frames", action="store_true"); sp.add_argument("--no-publish", action="store_true")
    add("scriptlint", cmd_scriptlint, help="剧本层检查：钩子/说教结尾/stop_reason/三重重复/跨集重复/同模板")
    if craft and learn:
        sp = add("sample", cmd_sample, help="只渲前 N 秒并混音 → qa/sample.mp4（先把开头做对）"); sp.add_argument("--until", type=float, default=15)
        sp = add("sheet", cmd_sheet, help="抽帧总览 + 每句中点帧 → qa/sheet/"); sp.add_argument("--sample", action="store_true")
        sp = add("lint", cmd_lint, help="机器审美检查：蓝紫霓虹、整句画面不变、第0帧太暗、长静止、同帧弹入、源码禁令"); sp.add_argument("--sample", action="store_true")
        sp = add("jury", cmd_jury, help="独立评审：看图模型按 7 维给参考意见（只看得到静态帧，不设及格线、不拦片）"); sp.add_argument("--sample", action="store_true"); sp.add_argument("--models", type=int, default=2)
        sp = add("loop", cmd_loop, help="一轮自检：样片/整片 → lint → jury"); sp.add_argument("--until", type=float); sp.add_argument("--models", type=int, default=2)
        sp = add("styleframe", cmd_styleframe, help="首帧确认：渲钩子/爆点/收尾 3 张关键帧拼成 qa/styleframes.png（整片前先看）"); sp.add_argument("--frames", help="自定帧号，如 30,400,900")
        sp = add("status", cmd_status, help="更新 episodes/<slug>/STATUS.md（开工先读、收工必跑）"); sp.add_argument("--note", help="追加一条人工记录")
        sp = add("card", cmd_card, help="建/查作品卡 learning/episodes/<slug>.json（配方、预测、失败标准、取数、下一步）"); sp.add_argument("--freeze", action="store_true", help="锁定预测，之后改了会报错")
        sp = add("obs", cmd_obs, help="追加一次发布后取数（第 2/7/30 天，原始文件必填）"); sp.add_argument("--day", type=int, required=True); sp.add_argument("--raw", required=True); sp.add_argument("--set", nargs="*", help="指标=值，如 播放=320 完播率=0.31")
        add("ledger", cmd_ledger, slug=False, help="重建总账 learning/ledger.tsv，列出该取数/该对答案/该决定的集")
        add("budget", cmd_budget, slug=False, help="复杂度预算：规则数、拦片检查、记忆量、场景代码行数、提交牵动面（只报数）")
        sp = add("calib", cmd_calib, slug=False, help="给一批“先预测再看”的盲测记分"); sp.add_argument("batch")
    add("doctor", cmd_doctor, slug=False, help="检查环境")
    from .hot import cli_hot
    cli_hot.register(sub, add)
    mech = add("mech", cmd_mech_list, slug=False, help="机制库：列出、查看、匹配、校验")
    actions = mech.add_subparsers(dest="mech_action", required=True)
    actions.add_parser("list", help="列出全部机制").set_defaults(fn=cmd_mech_list)
    show = actions.add_parser("show", help="查看一条机制的完整字段")
    show.add_argument("id")
    show.set_defaults(fn=cmd_mech_show)
    match = actions.add_parser("match", help="按标题或文本匹配机制")
    match.add_argument("text")
    match.add_argument("--top", type=int, default=3, help="最多返回几条，默认 3")
    match.set_defaults(fn=cmd_mech_match)
    actions.add_parser("check", help="校验字段、id、号段与关联引用").set_defaults(fn=cmd_mech_check)

    a = p.parse_args(argv)
    try:
        a.fn(a)
    except (StageError, ScriptError, ValueError) as e:
        log(f"✗ {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
