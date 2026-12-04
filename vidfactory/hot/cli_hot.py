"""在现有 vf 入口注册热点工作台命令。"""
import argparse
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

from .. import ui
from ..ui import t

try:
    from . import insight, linker, runner, sync      # 云端选题工作台（采集、聚类、解构、同步）：可选外挂
    from .schedule import TOKYO
    WORKBENCH = True
except ImportError:                                   # 没有工作台这部分时，只留「拿本地选题出片」
    insight = linker = runner = sync = None
    TOKYO = datetime.now().astimezone().tzinfo       # 本机时区（名字沿用工作台那边的）
    WORKBENCH = False


def _epoch(value):
    try:
        dt = datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(t("请使用 ISO 日期时间", "use an ISO date-time, e.g. 2026-12-04T21:00")) from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TOKYO)
    return dt.timestamp()


def _table(headers, rows):
    def width(cell):
        return sum(0 if unicodedata.combining(c) else 2 if unicodedata.east_asian_width(c) in "WF" else 1
                   for c in cell)

    cells = [[str(s).replace("\n", " ").replace("\t", " ") for s in row] for row in [headers, *rows]]
    widths = [max(map(width, column)) for column in zip(*cells)]
    for row in cells:
        print("  ".join(s + " " * (w - width(s)) for s, w in zip(row, widths)).rstrip())


def _top(args):
    topics = runner.current_top()
    _table(t(("赛道", "分数下限", "分数上限", "话题"), ("Lane", "Score low", "Score high", "Topic")),
           [(t.lane, f"{t.score_lo:.1f}", f"{t.score_hi:.1f}", t.title) for t in topics])


def _status(args):
    now = time.time()
    sources, states, used = runner.current_status(now=now)
    rows = []
    for src in sources:
        st = states[src.id]
        status = "running"
        if not src.enabled or st["blocked"]:
            status = "off"
        elif src.parser == "manual_csv":
            status = "manual"
        elif st["pause_until"] > now:
            status = "backoff"
        due = "—"
        if status in ("running", "backoff"):
            due = datetime.fromtimestamp(st["next_due"], TOKYO).strftime("%m-%d %H:%M") if st["next_due"] else t("已到期", "due")
        shown = {"running": t("运行中", "running"), "off": t("停用", "off"), "manual": t("人工导入", "manual import"), "backoff": t("退避中", "backing off")}[status]
        rows.append((src.name, src.layer, shown, due, st["reason"] or "—"))
    print(t(f"东京今日已用请求数 {used}", f"Requests used today (Tokyo time): {used}"))
    _table(t(("源", "层级", "状态", "下次抓取（东京）", "原因"), ("Source", "Layer", "Status", "Next fetch (Tokyo)", "Reason")), rows)


def _run(args):
    return runner.run(now=args.now, offline_fixture=args.offline_fixture)


def _report(args):
    print(runner.make_report(day=args.date))


def _import(args):
    n = runner.import_csv(args.csv)
    print(t(f"已导入 {n} 条观测", f"Imported {n} observation(s)"))


def _link(args):
    result = linker.link(day=args.date)
    print(t(f"机制连接完成：判断 {result['topics']} 条，建议 {result['linked']} 条，写入候选 {result['candidates']} 条",
            f"Mechanism linking done: {result['topics']} judged, {result['linked']} suggested, {result['candidates']} written to candidates"))


def _insight(args):
    result = insight.insight(day=args.date, n=args.n, topic_id=args.topic, dry_run=args.dry_run)
    if not args.dry_run:
        print(t(f"解构完成：处理 {result['topics']} 题，写入 {result['written']} 张卡，候选更新 {result['candidates']} 条",
                f"Insight done: {result['topics']} topic(s), {result['written']} card(s) written, {result['candidates']} candidate(s) updated"))


def _positive(value):
    try:
        n = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(t("需要正整数", "needs a positive integer")) from exc
    if n <= 0:
        raise argparse.ArgumentTypeError(t("需要正整数", "needs a positive integer"))
    return n


def _sync_summary(result):
    print(t(f"同步完成：上传 {result.uploaded} 条，云端已是同版或更新 {result.current} 条，"
            f"跳过 {result.skipped} 条，失败 {result.failed} 条",
            f"Sync done: {result.uploaded} uploaded, {result.current} already current in the cloud, "
            f"{result.skipped} skipped, {result.failed} failed"))


def _sync(args):
    result = sync.sync(day=args.date, url=args.url)
    _sync_summary(result)
    if result.failed:
        raise SystemExit(1)


def _material(args):
    from . import material
    from .schedule import TOKYO
    from datetime import datetime
    upload = sync.Cloud(runner.ROOT, args.url).material if args.upload else None
    stats = material.build_day(runner.ROOT, args.date or datetime.now(TOKYO).date(), topic=args.topic,
                               force=args.force, upload=upload, save=args.save)
    print(t(f"素材包：{stats['话题']} 个已解构话题，新建 {stats['新建']} 个，图片 {stats['图片']} 张，"
            f"视频 {stats['视频']} 条，上传 {stats['上传']} 个，失败 {stats['失败']} 个，清掉 72 小时前旧包 {stats['清理']} 个",
            f"Material packs: {stats['话题']} analysed topic(s), {stats['新建']} new, {stats['图片']} image(s), "
            f"{stats['视频']} video(s), {stats['上传']} uploaded, {stats['失败']} failed, {stats['清理']} pack(s) older than 72 h removed"))
    print(t(f"输出在 {runner.ROOT / 'hot' / '素材'}/<topic_id>/素材包.md", f"Output: {runner.ROOT / 'hot' / '素材'}/<topic_id>/素材包.md"))
    if stats["失败"]:
        raise SystemExit(1)


def _auto(args):
    analysis, result = sync.auto(n=args.n, url=args.url)
    print(t(f"自动解构：处理 {analysis['topics']} 题，写入 {analysis['written']} 张卡，失败 {analysis['failed']} 题",
            f"Auto insight: {analysis['topics']} topic(s), {analysis['written']} card(s) written, {analysis['failed']} failed"))
    _sync_summary(result)
    if analysis["failed"] or result.failed:
        raise SystemExit(1)


def _shown(out: str) -> str:
    """produce 返回的是中文状态词（脚本和定时任务按它判断）；界面是英文时，打给人看的那一行换成英文。"""
    if ui.lang() == "zh":
        return out
    if out == "待你看":
        return "Done. The publish pack is in dist/; watch it, then upload it by hand."
    if out == "卡住":
        return "Stuck. The reason is printed above; fix it and run the same command again (finished steps are not redone)."
    if out.startswith("会做："):
        return "Would make: " + out[3:].replace("（角度", " (angle ").replace("），slug ", "), slug ").replace("：", ": ")
    for zh, en in (("没有待做的题", "No topic is waiting."), ("已有 ", "The maximum number of videos is already being made; skipped this time."),
                   ("这道题已经有别的进程", "Another process is already making this topic; skipped this time.")):
        if out.startswith(zh):
            return en
    return out


def _produce(args):
    from . import produce
    out = produce.produce(topic_id=args.topic, url=args.url, dry_run=args.dry_run, local_file=args.local, agent=not args.no_agent, restart=args.restart)
    print(_shown(out))
    # 做成了、只是预览、或者这次没活可干：算正常结束；卡住、读不了选题、没有声音：返回 1，脚本和定时任务才看得出来
    if not (out == "待你看" or out.startswith(("会做：", "没有待做的题", "已有 ", "这道题已经有别的进程"))):
        raise SystemExit(1)


def produce_steps() -> list[str]:
    from .produce import STEPS
    return list(STEPS)


# --from 的英文别名：出片程序只认中文步骤名（produce.STEPS），这里先换过去再交给它。一步一个别名。
STEP_ALIASES = {"script": "剧本", "voice": "配音", "shots": "画面", "render": "出片", "review": "自审", "pack": "打包"}


def _step(value: str) -> str:
    """--from 的取值：中文步骤名原样，英文别名（大小写都行）换成中文。认不出的原样交给 argparse 报错。"""
    v = str(value).strip()
    return STEP_ALIASES.get(v.lower(), v)


def _steps_help() -> str:
    en = {zh: alias for alias, zh in STEP_ALIASES.items()}
    return " / ".join(t(f"{s}（{en[s]}）", f"{en[s]} ({s})") if s in en else s for s in produce_steps())


def register(sub, add):
    """使用 cli.main 的 add 工厂注册 hot 及各操作。"""
    hot = add("hot", _status, slug=False, help=t("热点出片（produce）；带云端选题工作台时还有采集、解构、同步",
                                                 "Make a video from a topic (produce); with the cloud topic desk also collect, analyse and sync"))
    actions = hot.add_subparsers(dest="hot_action", required=True)
    make = actions.add_parser("produce", help=t("自动出片：剧本→配音→画面→出片→自审→打包（一次一条，不上传）。--local 拿本地选题；不带时拉云端工作台标了要做的题",
                                                "Make a video automatically: script → voice → shots → render → review → pack (one at a time, no upload). "
                                                "--local uses a local topic file; without it, takes the topic marked in the cloud topic desk"))
    cloud_only = (lambda text: text) if WORKBENCH else (lambda text: argparse.SUPPRESS)   # 没接云端工作台时这两个参数用不上，帮助里不列
    make.add_argument("--topic", help=cloud_only(t("只做指定 topic_id（卡住后重跑也用它）", "Only make this topic_id (also used to rerun after it got stuck)")))
    make.add_argument("--url", help=cloud_only(t("工作台根地址（默认读取 VF_INSIGHT_URL）", "Topic desk base URL (default: VF_INSIGHT_URL)")))
    make.add_argument("--from", dest="restart", type=_step, choices=produce_steps(), metavar=t("步骤", "STEP"),
                      help=t("从这一步起重做（改了稿子、素材或声音之后用）：", "Redo from this step on (after you change the script, assets or voice): ") + _steps_help())
    make.add_argument("--dry-run", action="store_true", help=t("只说会做哪题", "Only say which topic would be made"))
    make.add_argument("--local", metavar=t("选题.json", "TOPIC.json"), help=t("拿一份本地选题直接出片，不连云端（格式见 docs/topic-format.md）",
                                                                        "Make a video from a local topic file, no cloud (format: docs/topic-format.md)"))
    make.add_argument("--no-agent", action="store_true", help=t("和 --local 一起用：不调用 claude，拿 episodes/<slug>/ 里现成的 script.json 直接配音、渲染、打包（示例片、自己写好的稿）",
                                                                "With --local: do not call claude; voice, render and pack the existing script.json in episodes/<slug>/ (demo videos, scripts you wrote)"))
    make.set_defaults(fn=_produce)
    if not WORKBENCH:      # 没有云端选题工作台这部分：只有上面这一条命令
        return
    run = actions.add_parser("run", help=t("执行当前一轮", "Run the current collection round"))
    run.add_argument("--now", type=_epoch, help=t("ISO 时间，未写时区时按东京时间", "ISO time; Tokyo time if no time zone"))
    run.add_argument("--offline-fixture", type=Path, help=t("离线样本目录", "Offline sample folder"))
    run.set_defaults(fn=_run)
    report = actions.add_parser("report", help=t("生成指定东京日期的日报", "Make the daily report for a Tokyo date"))
    report.add_argument("--date", type=date.fromisoformat, help=t("东京日期 YYYY-MM-DD", "Tokyo date YYYY-MM-DD"))
    report.set_defaults(fn=_report)
    link = actions.add_parser("link", help=t("让 AI 把当天热点接到机制库（一次一批）", "Let AI link the day's topics to the mechanism library (one batch)"))
    link.add_argument("--date", type=date.fromisoformat, help=t("东京日期 YYYY-MM-DD", "Tokyo date YYYY-MM-DD"))
    link.set_defaults(fn=_link)
    card = actions.add_parser("insight", help=t("把日报热点解构成可核验的见解卡", "Turn the report's topics into checkable insight cards"))
    card.add_argument("--date", type=date.fromisoformat, help=t("东京日期 YYYY-MM-DD", "Tokyo date YYYY-MM-DD"))
    card.add_argument("--n", type=int, default=5, help=t("最多处理的话题数", "Most topics to process"))
    card.add_argument("--topic", help=t("只处理指定 topic_id", "Only process this topic_id"))
    card.add_argument("--dry-run", action="store_true", help=t("只显示选题和 Codex 调用次数", "Only show the picks and the number of Codex calls"))
    card.set_defaults(fn=_insight)
    upload = actions.add_parser("sync", help=t("同步指定东京日期的解构卡到工作台", "Sync the insight cards of a Tokyo date to the topic desk"))
    upload.add_argument("--date", type=date.fromisoformat, help=t("东京日期 YYYY-MM-DD", "Tokyo date YYYY-MM-DD"))
    upload.add_argument("--url", help=t("工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）", "Topic desk base URL (default: VF_INSIGHT_URL or local port 8787)"))
    upload.set_defaults(fn=_sync)
    automatic = actions.add_parser("auto", help=t("拉云端热榜、粗筛、解构并同步", "Pull the cloud ranking, screen, analyse and sync"))
    automatic.add_argument("--n", type=_positive, default=5, help=t("本轮最多解构的话题数，默认 5", "Most topics to analyse this round, default 5"))
    automatic.add_argument("--url", help=t("工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）", "Topic desk base URL (default: VF_INSIGHT_URL or local port 8787)"))
    automatic.set_defaults(fn=_auto)
    pack = actions.add_parser("material", help=t("给已解构的话题收集素材包（原文、真实图片、相关视频，按视频结构分段）", "Collect material packs for analysed topics (source text, real images, related videos, split by video structure)"))
    pack.add_argument("--date", type=date.fromisoformat, help=t("东京日期 YYYY-MM-DD", "Tokyo date YYYY-MM-DD"))
    pack.add_argument("--topic", help=t("只处理指定 topic_id", "Only process this topic_id"))
    pack.add_argument("--force", action="store_true", help=t("已有素材包也重做", "Redo existing packs too"))
    pack.add_argument("--upload", action="store_true", help=t("做完传到工作台", "Upload to the topic desk when done"))
    pack.add_argument("--save", action="store_true", help=t("把图片存到本机 img/（要做片时才用；默认只存链接）", "Save images to img/ (only when making a video; links only by default)"))
    pack.add_argument("--url", help=t("工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）", "Topic desk base URL (default: VF_INSIGHT_URL or local port 8787)"))
    pack.set_defaults(fn=_material)
    actions.add_parser("top", help=t("当前话题排名", "Current topic ranking")).set_defaults(fn=_top)
    actions.add_parser("status", help=t("源状态与请求预算", "Source status and request budget")).set_defaults(fn=_status)
    manual = actions.add_parser("import", help=t("导入人工整理的 CSV", "Import a hand-made CSV"))
    manual.add_argument("csv", type=Path)
    manual.set_defaults(fn=_import)
