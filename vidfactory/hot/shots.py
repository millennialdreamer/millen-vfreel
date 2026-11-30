"""原文页截图把剧本 sources 里的网页用无头浏览器截成手机竖屏图，给画面当「原件」用。


- 推文走 X 官方给网站嵌入用的页面（platform.twitter.com/embed），不登录就能看单条推文，截出来是干净的一张卡；
- Hacker News 讨论帖截标题那一条和最靠前的几条评论；
- 自己找帖：新闻原文里引用的推文 / HN 链接 + HN 搜索（公开接口）里同一件事的讨论和讨论里贴的推文；
- 写剧本的人自己上网查到的帖子，用 --url 截。
Reddit 会拦无头浏览器、X 的搜索和时间线要登录：都不绕，跳过。

只截公开网页；遇到验证码、登录墙、拦截就跳过，不绕。PDF 不截。
用法：python3 -m vidfactory.hot.shots episodes/<slug>                 → 剧本 sources 的网页：assets/shots/S1.png …，清单 shots.json
      python3 -m vidfactory.hot.shots episodes/<slug> --social        → 自己找帖并截：T1.png（推文）、H1.png（HN）…，清单 帖子.json
      python3 -m vidfactory.hot.shots episodes/<slug> --url <网址>…   → 截指定的推文 / HN 帖 / 网页，并入上面两个清单
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .. import net

BLOCK = ("captcha", "verify you are human", "访问验证", "安全验证", "请登录", "sign in to continue", "access denied", "just a moment")


def _tokens(words: list[str]) -> list[str]:
    """剧本里的数字/版本号 → 网页上可能的写法（256000 / 256,000 / 256K）"""
    import re
    out: list[str] = []
    for w in words:
        for t in re.findall(r"\d[\d,.]*\d|\d", w):
            raw = t.replace(",", "")
            cands = [t, raw]
            if raw.isdigit() and len(raw) >= 4:
                cands.append(f"{int(raw):,}")
                if int(raw) % 1000 == 0:
                    cands.append(f"{int(raw) // 1000}K")
            for c in cands:
                if len(c) >= 3 and c not in out:
                    out.append(c)
    return out


SHELL = Path(__file__).resolve().parents[1] / "visual/remotion/node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell"


def _launch(p):
    # 用 Remotion 自带的无头内核（不另装 playwright 浏览器、不碰用户的 Chrome、不带任何登录）
    return p.chromium.launch(headless=True, executable_path=str(SHELL) if SHELL.exists() else None)


def _merge(path: Path, rows: list[dict]) -> list[dict]:
    """清单按 id 合并：这次截到的覆盖同 id 的旧行，其余旧行留着（几种截法共用一个文件夹）。"""
    old = []
    if path.exists():
        try:
            old = json.loads(path.read_text("utf-8"))
        except ValueError:
            old = []
    ids = {r.get("id") for r in rows}
    out = [r for r in old if isinstance(r, dict) and r.get("id") not in ids] + rows
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return out


def capture(urls: dict[str, str], out: Path, timeout_ms: int = 25000, words: list[str] | None = None) -> list[dict]:
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with sync_playwright() as p:
        browser = _launch(p)
        ctx = browser.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=2, locale="zh-CN",
                                  user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
        for sid, url in urls.items():
            if url.lower().split("?")[0].endswith(".pdf"):
                rows.append({"id": sid, "url": url, "跳过": "PDF"})
                continue
            try:
                net.check_public(url)                      # 只截公网页面：指向本机、内网的不开
            except net.NetError as exc:
                rows.append({"id": sid, "url": url, "跳过": str(exc)})
                continue
            page = ctx.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                page.wait_for_timeout(2500)
                text = (page.inner_text("body") or "")[:4000].lower()
                if any(b in text for b in BLOCK):
                    rows.append({"id": sid, "url": url, "跳过": "拦截/登录页"})
                    continue
                # 去掉贴底/贴顶的 cookie 横幅和弹窗（只删 fixed/sticky 且含 cookie/consent 字样的层）
                page.evaluate("""() => { for (const el of document.querySelectorAll('body *')) { const st = getComputedStyle(el);
                  if ((st.position === 'fixed' || st.position === 'sticky') && /cookie|consent|隐私|Cookie/i.test(el.innerText || '')) el.remove(); } }""")
                f = out / f"{sid}.png"
                page.screenshot(path=str(f), full_page=False)
                rows.append({"id": sid, "url": url, "文件": f"assets/shots/{f.name}", "标题": page.title()[:80], "说明": "整页首屏"})
                # 11-24：再把标题和「含关键数字的那一段」单独截出来，画面里直接用原文那一句，不用在整页上瞎猜红圈位置
                # 截小图前藏掉所有固定/吸顶的栏（网站顶栏滚动后会压在原文上）
                page.evaluate("""() => { for (const el of document.querySelectorAll('body *')) { const st = getComputedStyle(el);
                  if (st.position === 'fixed' || st.position === 'sticky') el.style.visibility = 'hidden'; } }""")
                crops = [("h1", "标题")] + [(f"text={t}", t) for t in _tokens(words or [])]
                seen_boxes = []
                for n, (sel, what) in enumerate(crops):
                    try:
                        loc = page.locator(sel).first
                        if sel.startswith("text="):
                            loc = loc.locator("xpath=ancestor-or-self::*[self::p or self::li or self::h1 or self::h2 or self::td or self::pre or self::blockquote][1]")
                        box = loc.bounding_box(timeout=1500)
                        if not box or box["width"] < 60 or box["height"] < 20:
                            continue
                        key = (loc.inner_text(timeout=1500) or "").strip()[:80]
                        if not key or key in seen_boxes:
                            continue
                        seen_boxes.append(key)
                        loc.scroll_into_view_if_needed(timeout=1500)
                        box = loc.bounding_box(timeout=1500)
                        pad = 14
                        clip = {"x": max(0, box["x"] - pad), "y": max(0, box["y"] - pad), "width": min(430, box["width"] + 2 * pad), "height": min(600, box["height"] + 2 * pad)}
                        cf = out / f"{sid}_c{n}.png"
                        page.screenshot(path=str(cf), clip=clip)
                        rows.append({"id": f"{sid}_c{n}", "url": url, "文件": f"assets/shots/{cf.name}", "说明": f"原文里含「{what}」的那一段",
                                     "原文": (loc.inner_text(timeout=1500) or "")[:200], "宽高": [round(clip["width"] * 2), round(clip["height"] * 2)]})
                    except Exception:
                        continue
            except Exception as exc:  # 打不开就跳过，不重试不绕
                rows.append({"id": sid, "url": url, "跳过": type(exc).__name__})
            finally:
                page.close()
        browser.close()
    _merge(out / "shots.json", rows)
    return rows


TWEET = re.compile(r"(?:^|[/.])(?:x|twitter)\.com/(\w{1,15})/status(?:es)?/(\d{1,20})")
HN_ITEM = re.compile(r"news\.ycombinator\.com/item\?id=(\d+)")
NOT_HANDLES = {"intent", "share", "home", "search", "hashtag"}


def kind(url: str) -> tuple[str, str]:
    """网址 →（类型, 编号）。类型：推文 / HN / 跳过 / 网页。"""
    m = TWEET.search(url)
    if m and m.group(1).lower() not in NOT_HANDLES:
        return "推文", m.group(2)
    m = HN_ITEM.search(url)
    if m:
        return "HN", m.group(1)
    if re.search(r"(?:^|[/.])(?:reddit\.com|redd\.it)/", url):
        return "跳过", "Reddit 拦无头浏览器，不绕"
    return "网页", url


def for_episode(ep: Path) -> list[dict]:
    """剧本 sources 里的网址：推文、HN 帖走各自的截法（进 帖子.json），其余按网页截（进 shots.json）。"""
    script = json.loads((ep / "script.json").read_text("utf-8"))
    urls = {s["id"]: s["url"] for s in script.get("sources") or [] if str(s.get("url", "")).startswith("http")}
    words = [ln.get("text", "") for ln in script.get("lines") or []] + [c.get("text", "") for c in script.get("claims") or []]
    pages = {i: u for i, u in urls.items() if kind(u)[0] == "网页"}
    posts = [{"url": u, "来路": f"剧本出处 {i}"} for i, u in urls.items() if kind(u)[0] in ("推文", "HN")]
    rows = capture(pages, ep / "assets" / "shots", words=words)
    if posts:
        rows += capture_posts(posts, ep / "assets" / "shots")
    return rows


def _topic_urls(topic: dict) -> list[str]:
    mat = topic.get("material")
    if isinstance(mat, str):
        try:
            mat = json.loads(mat)
        except ValueError:
            mat = {}
    ins = topic.get("insight") or {}
    urls = [topic.get("primary_url")] + [e.get("url") for e in topic.get("evidence") or [] if isinstance(e, dict)]
    urls += [e.get("URL") for e in ins.get("一手资料") or [] if isinstance(e, dict)]
    urls += [a.get("url") for a in (mat or {}).get("原文") or [] if isinstance(a, dict)]
    out = []
    for u in urls:
        if isinstance(u, str) and u.startswith("http") and u not in out:
            out.append(u)
    return out


def _queries(topic: dict) -> list[str]:
    """给 HN 搜索用的英文检索词：外文原标题，加素材包里英文的图片检索词。"""
    mat = topic.get("material")
    if isinstance(mat, str):
        try:
            mat = json.loads(mat)
        except ValueError:
            mat = {}
    cands = [topic.get("title_orig") or ""] + list(((mat or {}).get("检索词") or {}).get("图") or [])
    out = []
    for q in cands:
        q = re.sub(r"\s+", " ", str(q)).strip()
        if q and not re.search(r"[\u3400-\u9fff]", q) and q not in out:
            out.append(" ".join(q.split()[:8]))
    return out[:3]


def discover(topic: dict, web=None, max_tweets: int = 8, max_hn: int = 2, days: int = 45) -> list[dict]:
    """自己找帖（不登录）：①话题和原文的网址本身是帖子；②原文网页里引用的推文、HN 链接；
    ③HN 公开搜索里同一件事的高分讨论，和讨论里别人贴的推文。返回 [{url, 来路}]。"""
    import time as _time
    from urllib.parse import quote
    from .material import Web
    web = web or Web()
    found: dict[str, dict] = {}

    def add(url: str, why: str) -> None:
        k, i = kind(url)
        if k in ("推文", "HN"):
            found.setdefault(f"{k}:{i}", {"url": url, "来路": why, "类型": k})

    def links(text: str, why: str) -> None:
        for m in TWEET.finditer(text or ""):
            if m.group(1).lower() not in NOT_HANDLES:
                add(f"https://x.com/{m.group(1)}/status/{m.group(2)}", why)
        for m in HN_ITEM.finditer(text or ""):
            add(f"https://news.ycombinator.com/item?id={m.group(1)}", why)

    seeds = _topic_urls(topic)
    for u in seeds:
        add(u, "话题自带链接")
    for u in [u for u in seeds if kind(u)[0] == "网页"][:8]:
        r = web.get(u)
        if r is not None:
            links(r.text, f"原文里引用：{u}")
    since = int(_time.time()) - days * 86400
    for q in _queries(topic):
        r = web.get("https://hn.algolia.com/api/v1/search?query=" + quote(q) + "&tags=(story,comment)&hitsPerPage=40"
                    f"&numericFilters=created_at_i>{since}")
        if r is None:
            continue
        try:
            hits = json.loads(r.text).get("hits") or []
        except ValueError:
            continue
        stories = sorted([h for h in hits if h.get("title") and (h.get("points") or 0) >= 30], key=lambda h: -(h.get("points") or 0))
        for h in stories[:max_hn]:
            add(f"https://news.ycombinator.com/item?id={h['objectID']}", f"HN 搜「{q}」：{h.get('points')} 分《{h['title'][:60]}》")
            links(h.get("url") or "", f"HN 高分帖指向：{h['title'][:60]}")
        for h in hits:
            links((h.get("comment_text") or "") + " " + (h.get("story_text") or ""), f"HN 搜「{q}」的讨论里有人贴")
    rows = list(found.values())
    tweets = [r for r in rows if r["类型"] == "推文"][:max_tweets]
    hn = [r for r in rows if r["类型"] == "HN"][:max_hn]
    return tweets + hn


TWEET_JS = r"""() => { const a = document.querySelector('article'); if (!a) return null;
  const txt = a.querySelector('[data-testid="tweetText"]');
  const time = a.querySelector('time');
  const like = [...a.querySelectorAll('a')].map(x => x.getAttribute('aria-label') || '').find(x => /likes?$/.test(x)) || '';
  const who = [...a.querySelectorAll('a')].map(x => (x.innerText || '').trim()).filter(Boolean);
  // 藏掉截出来没用的：关注、回复、复制链接、看回复、广告说明
  for (const x of a.querySelectorAll('a')) { const t = (x.innerText || '').trim(), l = x.getAttribute('aria-label') || '';
    if (t === 'Follow' || /^Reply/.test(l) || /^Read .*repl/.test(t) || /Ads info/.test(l)) x.style.visibility = 'hidden';
    if (/^Read .*repl/.test(t)) (x.parentElement || x).style.display = 'none'; }
  for (const x of a.querySelectorAll('[role="button"], button')) if (/Copy link/.test(x.innerText || '')) x.style.visibility = 'hidden';
  return {text: txt ? txt.innerText : '', time: time ? time.getAttribute('datetime') : '', likes: (like.match(/([\d.,]+[KM]?) likes?/) || [])[1] || '',
          name: who[0] || '', handle: who.find(x => x.startsWith('@')) || '', img: !!a.querySelector('img[src*="/media/"], video'),
          media: [...a.querySelectorAll('img[src*="/media/"]')].map(i => i.src).slice(0, 2)}; }"""

HN_JS = r"""() => { const row = document.querySelector('.fatitem'); if (!row) return null;
  const sub = row.querySelector('.subtext'); const title = row.querySelector('.titleline');
  const cs = [...document.querySelectorAll('tr.athing.comtr')].filter(c => { const i = c.querySelector('td.ind'); return i && i.getAttribute('indent') === '0'; })
    .map(c => ({id: c.id, user: ((c.querySelector('a[href^="user?id="]') || {}).textContent || '').trim(), text: ((c.querySelector('.commtext') || {}).innerText || '').trim()}))
    .filter(c => c.text.length >= 60 && c.text.length <= 700).slice(0, 3);
  // 藏掉截出来没用的：发言框、回复、上下条导航、投票箭头
  for (const x of document.querySelectorAll('.fatitem form, .reply, .navs, .togg')) x.style.display = 'none';
  // 留边加在元素自己身上（按外框多裁一圈会把上下邻居裁进来）
  row.style.cssText += ';display:block;padding:18px 18px 18px 6px;background:#f6f6ef';
  for (const x of document.querySelectorAll('tr.athing.comtr td.default')) x.style.cssText += ';display:block;padding:18px;background:#f6f6ef';
  const link = title ? title.querySelector('a') : null;
  const more = [...row.querySelectorAll('.toptext a')].map(x => x.href);
  return {title: title ? title.innerText : '', sub: sub ? sub.innerText : '', comments: cs,
          links: [link ? link.href : ''].concat(more).filter(x => /^https?:/.test(x) && !/ycombinator\.com/.test(x)).slice(0, 4)}; }"""


def capture_posts(posts: list[dict], out: Path, timeout_ms: int = 25000) -> list[dict]:
    """把推文、HN 帖截成图。推文一条一张 T<n>.png；HN 帖标题一张 H<n>.png、靠前的评论各一张 H<n>_c<k>.png。清单并入 帖子.json。"""
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    old = []
    if (out / "帖子.json").exists():
        try:
            old = json.loads((out / "帖子.json").read_text("utf-8"))
        except ValueError:
            old = []
    have = {r.get("url"): r for r in old if isinstance(r, dict)}
    nt = max([int(m.group(1)) for r in old if (m := re.fullmatch(r"T(\d+)", str(r.get("id", ""))))] + [0])
    nh = max([int(m.group(1)) for r in old if (m := re.fullmatch(r"H(\d+)", str(r.get("id", ""))))] + [0])
    rows: list[dict] = []
    with sync_playwright() as p:
        browser = _launch(p)
        ctx = browser.new_context(viewport={"width": 550, "height": 1600}, device_scale_factor=2, locale="en-US")
        for post in posts:
            url, why = post["url"], post.get("来路", "")
            k, i = kind(url)
            if url in have and not have[url].get("跳过"):
                continue
            if k == "跳过":
                rows.append({"id": f"X{len(rows) + 1}", "url": url, "跳过": i})
                continue
            page = ctx.new_page()
            try:
                if k == "推文":
                    nt += 1
                    sid = f"T{nt}"
                    page.goto(f"https://platform.twitter.com/embed/Tweet.html?id={i}&lang=en&theme=light&dnt=true&hideThread=true",
                              wait_until="domcontentloaded", timeout=timeout_ms)
                    try:
                        page.wait_for_selector("article [data-testid='tweetText'], article img", timeout=12000)
                    except Exception:
                        rows.append({"id": sid, "类型": "推文", "url": url, "来路": why, "跳过": "嵌入页没出内容（删了、设了隐私或被限）"})
                        continue
                    page.wait_for_timeout(2500)   # 等头像和配图
                    info = page.evaluate(TWEET_JS) or {}
                    f = out / f"{sid}.png"
                    page.locator("article").first.screenshot(path=str(f))
                    slim = ""   # 带图的推文再截一张只有字的（整张太高，放进画面会被裁掉下半截）
                    if info.get("media"):
                        try:
                            page.evaluate("""() => { const a = document.querySelector('article');
                              for (const x of a.querySelectorAll('a[href*="/photo/"], a[href*="/video/"], [data-testid="videoPlayer"]')) {
                                let box = x; while (box.parentElement && box.parentElement !== a && !box.parentElement.querySelector('[data-testid="tweetText"], time')) box = box.parentElement;
                                box.style.display = 'none'; } }""")
                            sf = out / f"{sid}_字.png"
                            page.locator("article").first.screenshot(path=str(sf))
                            slim = f"assets/shots/{sf.name}"
                        except Exception:
                            slim = ""
                    pics = []   # 推文自带的配图单独存一份大图，可当首帧或原件
                    for n, src in enumerate(info.get("media") or [], 1):
                        try:
                            big = net.check_public(re.sub(r"name=\w+", "name=large", src))
                            r = ctx.request.get(big, timeout=15000)
                            body = r.body() if r.ok else b""
                            if len(body) > 15_000_000:
                                body = b""
                        except Exception:
                            body = b""
                        if len(body) > 15_000:
                            pf = out / f"{sid}_图{n}.jpg"
                            pf.write_bytes(body)
                            pics.append(f"assets/shots/{pf.name}")
                    rows.append({"id": sid, "类型": "推文", "url": url, "来路": why, "文件": f"assets/shots/{f.name}",
                                 "作者": info.get("name", ""), "账号": info.get("handle", ""), "时间": (info.get("time") or "")[:10],
                                 "赞": info.get("likes", ""), "带图": bool(info.get("img")), "只有字的": slim, "配图": pics,
                                 "原文": (info.get("text") or "")[:600]})
                elif k == "HN":
                    nh += 1
                    sid = f"H{nh}"
                    net.check_public(url)
                    page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                    page.wait_for_timeout(1500)
                    info = page.evaluate(HN_JS)
                    if not info:
                        rows.append({"id": sid, "类型": "HN", "url": url, "来路": why, "跳过": "页面没出帖子"})
                        continue
                    f = out / f"{sid}.png"
                    page.locator(".fatitem").first.screenshot(path=str(f))
                    rows.append({"id": sid, "类型": "HN 帖", "url": url, "来路": why, "文件": f"assets/shots/{f.name}",
                                 "标题": info.get("title", "")[:160], "热度": info.get("sub", "")[:120],
                                 "指向": info.get("links") or []})   # 帖子指向的外网原文，可当剧本出处
                    for n, c in enumerate(info.get("comments") or [], 1):
                        cf = out / f"{sid}_c{n}.png"
                        try:
                            page.locator(f"[id='{c['id']}'] td.default").first.screenshot(path=str(cf))
                        except Exception:
                            continue
                        rows.append({"id": f"{sid}_c{n}", "类型": "HN 评论", "url": f"https://news.ycombinator.com/item?id={c['id']}", "来路": why,
                                     "文件": f"assets/shots/{cf.name}", "作者": c.get("user", ""), "原文": c.get("text", "")[:700]})
            except Exception as exc:   # 打不开就跳过，不重试不绕
                rows.append({"id": f"X{len(rows) + 1}", "url": url, "来路": why, "跳过": type(exc).__name__})
            finally:
                page.close()
        browser.close()
    _merge(out / "帖子.json", rows)
    return rows


def social(ep: Path, topic: dict | None = None) -> list[dict]:
    """给一集自己找帖并截图。topic 不给就读本集的 选题.json。"""
    if topic is None:
        f = ep / "选题.json"
        topic = json.loads(f.read_text("utf-8")) if f.exists() else {}
    posts = discover(topic)
    return capture_posts(posts, ep / "assets" / "shots") if posts else []


def grab(ep: Path, urls: list[str]) -> list[dict]:
    """截指定网址（写剧本的人自己上网找到的帖子、网页）：推文 / HN 进 帖子.json，其余网页进 shots.json（编号 W1…）。"""
    out = ep / "assets" / "shots"
    posts = [{"url": u, "来路": "手动指定"} for u in urls if kind(u)[0] != "网页"]
    rows = capture_posts(posts, out) if posts else []
    pages = [u for u in urls if kind(u)[0] == "网页"]
    if pages:
        old = json.loads((out / "shots.json").read_text("utf-8")) if (out / "shots.json").exists() else []
        n = max([int(m.group(1)) for r in old if (m := re.fullmatch(r"W(\d+)", str(r.get("id", ""))))] + [0])
        words = []
        if (ep / "script.json").exists():
            sc = json.loads((ep / "script.json").read_text("utf-8"))
            words = [ln.get("text", "") for ln in sc.get("lines") or []] + [c.get("text", "") for c in sc.get("claims") or []]
        rows += capture({f"W{n + k}": u for k, u in enumerate(pages, 1)}, out, words=words)
    return rows


if __name__ == "__main__":
    ep_dir = Path(sys.argv[1])
    if "--url" in sys.argv:
        result = grab(ep_dir, [a for a in sys.argv[sys.argv.index("--url") + 1:] if a.startswith("http")])
    elif "--social" in sys.argv:
        result = social(ep_dir)
    else:
        result = for_episode(ep_dir)
    for row in result:
        print(row)
