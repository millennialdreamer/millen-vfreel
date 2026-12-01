"""在现有 vf 入口注册热点工作台命令。"""
import argparse
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

try:
    from . import insight, linker, runner, sync      # 云端选题工作台（采集、聚类、解构、同步）：可选外挂
    from .schedule import TOKYO
    WORKBENCH = True
except ImportError:                                   # 没有工作台这部分时，只留「拿本地选题出片」
    insight = linker = runner = sync = None
    from zoneinfo import ZoneInfo
    TOKYO = ZoneInfo("Asia/Tokyo")
    WORKBENCH = False


def _epoch(value):
    try:
        dt = datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("请使用 ISO 日期时间") from exc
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
    _table(("赛道", "分数下限", "分数上限", "话题"),
           [(t.lane, f"{t.score_lo:.1f}", f"{t.score_hi:.1f}", t.title) for t in topics])


def _status(args):
    now = time.time()
    sources, states, used = runner.current_status(now=now)
    rows = []
    for src in sources:
        st = states[src.id]
        status = "运行中"
        if not src.enabled or st["blocked"]:
            status = "停用"
        elif src.parser == "manual_csv":
            status = "人工导入"
        elif st["pause_until"] > now:
            status = "退避中"
        due = "—"
        if status in ("运行中", "退避中"):
            due = datetime.fromtimestamp(st["next_due"], TOKYO).strftime("%m-%d %H:%M") if st["next_due"] else "已到期"
        rows.append((src.name, src.layer, status, due, st["reason"] or "—"))
    print(f"东京今日已用请求数 {used}")
    _table(("源", "层级", "状态", "下次抓取（东京）", "原因"), rows)


def _run(args):
    return runner.run(now=args.now, offline_fixture=args.offline_fixture)


def _report(args):
    print(runner.make_report(day=args.date))


def _import(args):
    print(f"已导入 {runner.import_csv(args.csv)} 条观测")


def _link(args):
    result = linker.link(day=args.date)
    print(f"机制连接完成：判断 {result['topics']} 条，建议 {result['linked']} 条，写入候选 {result['candidates']} 条")


def _insight(args):
    result = insight.insight(day=args.date, n=args.n, topic_id=args.topic, dry_run=args.dry_run)
    if not args.dry_run:
        print(f"解构完成：处理 {result['topics']} 题，写入 {result['written']} 张卡，候选更新 {result['candidates']} 条")


def _positive(value):
    try:
        n = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("需要正整数") from exc
    if n <= 0:
        raise argparse.ArgumentTypeError("需要正整数")
    return n


def _sync_summary(result):
    print(f"同步完成：上传 {result.uploaded} 条，云端已是同版或更新 {result.current} 条，"
          f"跳过 {result.skipped} 条，失败 {result.failed} 条")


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
    print(f"素材包：{stats['话题']} 个已解构话题，新建 {stats['新建']} 个，图片 {stats['图片']} 张，"
          f"视频 {stats['视频']} 条，上传 {stats['上传']} 个，失败 {stats['失败']} 个，清掉 72 小时前旧包 {stats['清理']} 个")
    print(f"输出在 {runner.ROOT / 'hot' / '素材'}/<topic_id>/素材包.md")
    if stats["失败"]:
        raise SystemExit(1)


def _auto(args):
    analysis, result = sync.auto(n=args.n, url=args.url)
    print(f"自动解构：处理 {analysis['topics']} 题，写入 {analysis['written']} 张卡，失败 {analysis['failed']} 题")
    _sync_summary(result)
    if analysis["failed"] or result.failed:
        raise SystemExit(1)


def _produce(args):
    from . import produce
    out = produce.produce(topic_id=args.topic, url=args.url, dry_run=args.dry_run, local_file=args.local, agent=not args.no_agent, restart=args.restart)
    print(out)
    # 做成了、只是预览、或者这次没活可干：算正常结束；卡住、读不了选题、没有声音：返回 1，脚本和定时任务才看得出来
    if not (out == "待你看" or out.startswith(("会做：", "没有待做的题", "已有 ", "这道题已经有别的进程"))):
        raise SystemExit(1)


def produce_steps() -> list[str]:
    from .produce import STEPS
    return list(STEPS)


def register(sub, add):
    """使用 cli.main 的 add 工厂注册 hot 及各操作。"""
    hot = add("hot", _status, slug=False, help="热点出片（produce）；带云端选题工作台时还有采集、解构、同步")
    actions = hot.add_subparsers(dest="hot_action", required=True)
    make = actions.add_parser("produce", help="自动出片：剧本→配音→画面→出片→自审→打包（一次一条，不上传）。--local 拿本地选题；不带时拉云端工作台标了要做的题")
    cloud_only = (lambda text: text) if WORKBENCH else (lambda text: argparse.SUPPRESS)   # 没接云端工作台时这两个参数用不上，帮助里不列
    make.add_argument("--topic", help=cloud_only("只做指定 topic_id（卡住后重跑也用它）"))
    make.add_argument("--url", help=cloud_only("工作台根地址（默认读取 VF_INSIGHT_URL）"))
    make.add_argument("--from", dest="restart", choices=produce_steps(), metavar="步骤", help="从这一步起重做（改了稿子、素材或声音之后用）：" + " / ".join(produce_steps()))
    make.add_argument("--dry-run", action="store_true", help="只说会做哪题")
    make.add_argument("--local", metavar="选题.json", help="拿一份本地选题直接出片，不连云端（格式见 docs/topic-format.md）")
    make.add_argument("--no-agent", action="store_true", help="和 --local 一起用：不调用 claude，拿 episodes/<slug>/ 里现成的 script.json 直接配音、渲染、打包（示例片、自己写好的稿）")
    make.set_defaults(fn=_produce)
    if not WORKBENCH:      # 没有云端选题工作台这部分：只有上面这一条命令
        return
    run = actions.add_parser("run", help="执行当前一轮")
    run.add_argument("--now", type=_epoch, help="ISO 时间，未写时区时按东京时间")
    run.add_argument("--offline-fixture", type=Path, help="离线样本目录")
    run.set_defaults(fn=_run)
    report = actions.add_parser("report", help="生成指定东京日期的日报")
    report.add_argument("--date", type=date.fromisoformat, help="东京日期 YYYY-MM-DD")
    report.set_defaults(fn=_report)
    link = actions.add_parser("link", help="让 AI 把当天热点接到机制库（一次一批）")
    link.add_argument("--date", type=date.fromisoformat, help="东京日期 YYYY-MM-DD")
    link.set_defaults(fn=_link)
    card = actions.add_parser("insight", help="把日报热点解构成可核验的见解卡")
    card.add_argument("--date", type=date.fromisoformat, help="东京日期 YYYY-MM-DD")
    card.add_argument("--n", type=int, default=5, help="最多处理的话题数")
    card.add_argument("--topic", help="只处理指定 topic_id")
    card.add_argument("--dry-run", action="store_true", help="只显示选题和 Codex 调用次数")
    card.set_defaults(fn=_insight)
    upload = actions.add_parser("sync", help="同步指定东京日期的解构卡到工作台")
    upload.add_argument("--date", type=date.fromisoformat, help="东京日期 YYYY-MM-DD")
    upload.add_argument("--url", help="工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）")
    upload.set_defaults(fn=_sync)
    automatic = actions.add_parser("auto", help="拉云端热榜、粗筛、解构并同步")
    automatic.add_argument("--n", type=_positive, default=5, help="本轮最多解构的话题数，默认 5")
    automatic.add_argument("--url", help="工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）")
    automatic.set_defaults(fn=_auto)
    pack = actions.add_parser("material", help="给已解构的话题收集素材包（原文、真实图片、相关视频，按视频结构分段）")
    pack.add_argument("--date", type=date.fromisoformat, help="东京日期 YYYY-MM-DD")
    pack.add_argument("--topic", help="只处理指定 topic_id")
    pack.add_argument("--force", action="store_true", help="已有素材包也重做")
    pack.add_argument("--upload", action="store_true", help="做完传到工作台")
    pack.add_argument("--save", action="store_true", help="把图片存到本机 img/（要做片时才用；默认只存链接）")
    pack.add_argument("--url", help="工作台根地址（默认读取 VF_INSIGHT_URL 或使用本机 8787 端口）")
    pack.set_defaults(fn=_material)
    actions.add_parser("top", help="当前话题排名").set_defaults(fn=_top)
    actions.add_parser("status", help="源状态与请求预算").set_defaults(fn=_status)
    manual = actions.add_parser("import", help="导入人工整理的 CSV")
    manual.add_argument("csv", type=Path)
    manual.set_defaults(fn=_import)
