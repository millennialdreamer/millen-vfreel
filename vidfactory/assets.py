"""从馆藏单件接口取图，并把可追溯的许可写入剧本。"""
from __future__ import annotations

import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from .paths import Episode
from . import ui

USER_AGENT = "video-factory-assets/0.1 (+local research tool)"
MAX_BYTES = 40 * 1024 * 1024


class AssetError(ValueError):
    """素材不可下载或许可不能自动通过。"""


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(value) -> str:
    parser = _Text()
    parser.feed(html.unescape(str(value or "")))
    return " ".join("".join(parser.parts).split())


def _host_allowed(url: str, hosts: set[str]) -> bool:
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname in hosts and not p.username and not p.password


class _SafeRedirect(HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _host_allowed(newurl, self.hosts):
            raise AssetError(ui.t(f"跳转到未批准的主机，已停止：{newurl}", f"Stopped: redirected to a host that is not on the approved list: {newurl}"))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Client:
    def __init__(self, opener_factory=build_opener):
        self.opener_factory = opener_factory

    def get(self, url: str, hosts: set[str], image=False) -> bytes:
        if not _host_allowed(url, hosts):
            raise AssetError(ui.t(f"非批准的 HTTPS 地址：{url}", f"Not an approved HTTPS address: {url}"))
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "image/*" if image else "application/json"})
        try:
            with self.opener_factory(_SafeRedirect(hosts)).open(request, timeout=25) as response:
                final_url = response.geturl()
                if not _host_allowed(final_url, hosts):
                    raise AssetError(ui.t(f"响应来自未批准的主机：{final_url}", f"The response came from a host that is not approved: {final_url}"))
                content_type = response.headers.get("Content-Type", "").lower()
                if image:
                    if not content_type.startswith("image/"):
                        raise AssetError(ui.t("返回的不是图片；可能是验证页，已停止", "Stopped: the response is not an image. It may be a verification page."))
                    body = response.read(MAX_BYTES + 1)
                    if len(body) > MAX_BYTES:
                        raise AssetError(ui.t("图片超过 40 MiB 上限", "The image is over the 40 MiB limit."))
                    if not (body.startswith(b"\xff\xd8\xff") or body.startswith(b"\x89PNG\r\n\x1a\n") or body[:4] in (b"II*\x00", b"MM\x00*")):
                        raise AssetError(ui.t("图片内容校验失败；可能是验证页，已停止", "Stopped: the image data failed the check. It may be a verification page."))
                else:
                    if "json" not in content_type:
                        raise AssetError(ui.t("接口返回非 JSON；可能是验证页，已停止", "Stopped: the API did not return JSON. It may be a verification page."))
                    body = response.read(5 * 1024 * 1024 + 1)
                    if len(body) > 5 * 1024 * 1024:
                        raise AssetError(ui.t("接口响应过大", "The API response is too large."))
                return body
        except HTTPError as exc:
            if exc.code == 403:
                raise AssetError(ui.t("来源返回 403；已停止，请人工检查访问权限或验证页", "Stopped: the source returned 403. Check access or a verification page by hand.")) from exc
            raise AssetError(ui.t(f"来源返回 HTTP {exc.code}", f"The source returned HTTP {exc.code}")) from exc
        except URLError as exc:
            raise AssetError(ui.t(f"网络请求失败：{exc.reason}", f"Network request failed: {exc.reason}")) from exc

    def json(self, url: str, hosts: set[str]) -> dict:
        try:
            data = json.loads(self.get(url, hosts))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise AssetError(ui.t("接口响应不是有效 JSON", "The API response is not valid JSON.")) from exc
        if not isinstance(data, dict) or "error" in data:
            raise AssetError(ui.t(f"接口返回错误：{data.get('error') if isinstance(data, dict) else data}", f"The API returned an error: {data.get('error') if isinstance(data, dict) else data}"))
        return data


def _cc_by(license_name: str, url: str) -> str | None:
    # 只认明确版本；SA、NC、ND、含混的 CC BY 均交人工审核。
    value = license_name.strip().upper().replace(" ", "-")
    match = re.fullmatch(r"CC-BY-(2\.0|2\.5|3\.0|4\.0)", value)
    if not match:
        return None
    expected = f"https://creativecommons.org/licenses/by/{match.group(1)}/"
    if url and url.rstrip("/").lower() != expected.rstrip("/"):
        return None
    return value


def _license(name: str, url: str = "") -> str:
    value = name.strip().lower().replace(" ", "-")
    parsed = urlsplit(url)
    cc0_url = not url or (parsed.hostname == "creativecommons.org" and parsed.path.rstrip("/").lower() == "/publicdomain/zero/1.0")
    pd_url = not url or (parsed.hostname == "creativecommons.org" and parsed.path.rstrip("/").lower() == "/publicdomain/mark/1.0")
    if value in {"cc0", "cc0-1.0"} and cc0_url:
        return "CC0"
    if value in {"pd", "public-domain", "public-domain-mark", "pdm"} and pd_url:
        return "PD"
    by = _cc_by(name, url)
    if by:
        return by
    raise AssetError(ui.t(f"许可 {name or '缺失'} 未列入自动准入；请人工审核", f"License {name or '(missing)'} is not on the auto-approve list. Review it by hand."))


def _meta_value(meta: dict, key: str) -> str:
    return plain((meta.get(key) or {}).get("value", ""))


def resolve(source: str, identifier: str, client: Client) -> dict:
    if source == "met":
        if not identifier.isdecimal():
            raise AssetError(ui.t("Met objectID 必须是数字", "Met objectID must be a number."))
        obj = client.json(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{identifier}", {"collectionapi.metmuseum.org"})
        if obj.get("isPublicDomain") is not True or not obj.get("primaryImage"):
            raise AssetError(ui.t("Met 单件未标记为公有领域或没有主图；请人工审核", "This Met object is not marked public domain or has no main image. Review it by hand."))
        return dict(url=obj["primaryImage"], hosts={"images.metmuseum.org"}, origin=obj.get("objectURL") or f"https://www.metmuseum.org/art/collection/search/{identifier}", author=plain(obj.get("artistDisplayName")), title=plain(obj.get("title")), license="CC0", provider="met")
    if source == "aic":
        if not identifier.isdecimal():
            raise AssetError(ui.t("AIC id 必须是数字", "AIC id must be a number."))
        obj = client.json(f"https://api.artic.edu/api/v1/artworks/{identifier}?fields=id,title,artist_display,image_id,is_public_domain", {"api.artic.edu"})
        data = obj.get("data") or {}
        if data.get("is_public_domain") is not True or not data.get("image_id"):
            raise AssetError(ui.t("AIC 单件未标记为公有领域或没有 image_id；请人工审核", "This AIC object is not marked public domain or has no image_id. Review it by hand."))
        base = (obj.get("config") or {}).get("iiif_url", "")
        if not _host_allowed(base, {"www.artic.edu"}):
            raise AssetError(ui.t("AIC IIIF 基址异常", "The AIC IIIF base URL looks wrong."))
        url = f"{base.rstrip('/')}/{quote(str(data['image_id']), safe='')}/full/843,/0/default.jpg"
        return dict(url=url, hosts={"www.artic.edu"}, origin=f"https://www.artic.edu/artworks/{identifier}", author=plain(data.get("artist_display")), title=plain(data.get("title")), license="CC0", provider="aic")
    if source == "cma":
        if not re.fullmatch(r"[\w.-]+", identifier, flags=re.ASCII):
            raise AssetError(ui.t("CMA id 格式不合法", "The CMA id format is not valid."))
        obj = client.json(f"https://openaccess-api.clevelandart.org/api/artworks/{quote(identifier)}", {"openaccess-api.clevelandart.org"})
        data = obj.get("data") or {}
        if data.get("share_license_status") != "CC0":
            raise AssetError(ui.t("CMA 图片未标记 CC0；请人工审核", "This CMA image is not marked CC0. Review it by hand."))
        image = ((data.get("images") or {}).get("web") or {}).get("url")
        if not image:
            raise AssetError(ui.t("CMA 单件没有 web 图片", "This CMA object has no web image."))
        creators = data.get("creators") or []
        author = ", ".join(plain(c.get("description")) for c in creators if isinstance(c, dict))
        return dict(url=image, hosts={"openaccess-cdn.clevelandart.org"}, origin=data.get("url") or f"https://www.clevelandart.org/art/{identifier}", author=author, title=plain(data.get("title")), license="CC0", provider="cma")
    if source == "commons":
        if not identifier.startswith("File:") or len(identifier) < 6:
            raise AssetError(ui.t("Commons 名称须以 File: 开头", "A Commons name must start with File:"))
        query = urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url|mime|extmetadata", "titles": identifier, "iiextmetadatalanguage": "en"})
        obj = client.json(f"https://commons.wikimedia.org/w/api.php?{query}", {"commons.wikimedia.org"})
        pages = (obj.get("query") or {}).get("pages") or {}
        page = next(iter(pages.values()), {})
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        if not info.get("url") or not info.get("mime", "").startswith("image/"):
            raise AssetError(ui.t("Commons 文件不存在或不是图片", "The Commons file does not exist or is not an image."))
        license_name = _meta_value(meta, "LicenseShortName")
        license_url = _meta_value(meta, "LicenseUrl")
        license_id = _license(license_name, license_url)
        author = _meta_value(meta, "Artist")
        if license_id.startswith("CC-BY") and not author:
            raise AssetError(ui.t("CC-BY 缺作者，无法生成署名；请人工审核", "CC-BY image with no author, so no credit line can be made. Review it by hand."))
        return dict(url=info["url"], hosts={"upload.wikimedia.org"}, origin=info.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{quote(identifier.replace(' ', '_'), safe=':/()')}", author=author, title=_meta_value(meta, "ObjectName") or page.get("title", identifier)[5:], license=license_id, license_url=license_url, provider="commons")
    raise AssetError(ui.t(f"不支持来源：{source}", f"Unsupported source: {source}"))


def _extension(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    return ".tif"


def fetch(slug: str, source: str, identifier: str, asset_id: str | None = None, *, client: Client | None = None, episode_dir: Path | None = None) -> dict:
    """先核许可，再下载；全部成功后原子写入剧本。"""
    ep = Episode(slug)
    directory = episode_dir or ep.dir
    script_path = directory / "script.json"
    if not script_path.is_file():
        raise AssetError(ui.t(f"剧本不存在：{script_path}", f"Script not found: {script_path}"))
    script = json.loads(script_path.read_text(encoding="utf-8"))
    assets = script.setdefault("assets", [])
    if not isinstance(assets, list):
        raise AssetError(ui.t("script.json 的 assets 必须是列表", "assets in script.json must be a list."))
    ids = {a.get("id") for a in assets if isinstance(a, dict)}
    if asset_id is None:
        last = max((int(x[1:]) for x in ids if isinstance(x, str) and re.fullmatch(r"A\d+", x)), default=0)
        asset_id = f"A{last + 1}"          # 反斜杠不放进 f-string 的花括号里：Python 3.11 不认
    if not re.fullmatch(r"A\d+", asset_id):
        raise AssetError(ui.t("素材 id 必须是 A 加数字，例如 A3", "An asset id must be A plus a number, for example A3."))
    if asset_id in ids:
        raise AssetError(ui.t(f"素材 id 已存在：{asset_id}", f"Asset id already exists: {asset_id}"))
    client = client or Client()
    item = resolve(source, identifier, client)
    image = client.get(item["url"], item["hosts"], image=True)
    digest = hashlib.sha256(image).hexdigest()
    filename = f"{asset_id}_{source}_{digest[:12]}{_extension(image)}"
    asset_dir = directory / "assets"
    if asset_dir.is_symlink():
        raise AssetError(ui.t("assets 目录是符号链接，拒绝写入", "Refusing to write: the assets folder is a symbolic link."))
    asset_dir.mkdir(parents=True, exist_ok=True)
    if not asset_dir.resolve().is_relative_to(directory.resolve()):
        raise AssetError(ui.t("assets 目录不在本集目录内，拒绝写入", "Refusing to write: the assets folder is outside this episode folder."))
    output = asset_dir / filename
    credit = ""
    if item["license"].startswith("CC-BY"):
        license_url = item.get("license_url") or f"https://creativecommons.org/licenses/by/{item['license'].split('-')[-1]}/"
        credit = f"{item['title']} — {item['author']}，{item['origin']}，{item['license']}（{license_url}）；未修改"
    record = {"id": asset_id, "path": f"assets/{filename}", "origin": item["origin"], "author": item["author"], "license": item["license"], "commercial": True, "credit": credit, "sha256": digest, "retrieved": date.today().isoformat()}
    # 同目录临时文件加替换，避免中断后留下半张图或半份 JSON。
    image_tmp = script_tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=asset_dir, delete=False) as f:
            image_tmp = Path(f.name)
            f.write(image)
        os.replace(image_tmp, output)
        script["assets"].append(record)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as f:
            script_tmp = Path(f.name)
            json.dump(script, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(script_tmp, script_path)
    except Exception:
        output.unlink(missing_ok=True)
        if image_tmp:
            image_tmp.unlink(missing_ok=True)
        if script_tmp:
            script_tmp.unlink(missing_ok=True)
        raise
    return record


# ── 从出处网页取图（给排画面那一步用）：先列出页面里有哪些图，再点名下某一张。
# 只走公网（vidfactory/net.py），只收能解码成图片的东西，统一转成 jpg 放进本集 assets/素材/。登记出处和署名是写稿人的事。
PAGE_LIMIT, IMG_LIMIT, MAX_PIXELS = 3_000_000, 15_000_000, 60_000_000


class _Imgs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img":
            src = a.get("src") or a.get("data-src") or ""
            best = (a.get("srcset") or a.get("data-srcset") or "").split(",")[-1].strip().split(" ")[0]
            if best or src:
                self.rows.append((best or src, a.get("alt") or ""))
        elif tag == "meta" and a.get("property") in ("og:image", "twitter:image") and a.get("content"):
            self.rows.insert(0, (a["content"], "页面主图"))


def page_images(url: str, getter=None) -> list[dict]:
    """列出一个网页里的图片地址和它们的说明文字（最多 40 张，去重，相对地址补全）。"""
    from urllib.parse import urljoin
    from . import net
    body, ctype, final = (getter or net.get)(url, PAGE_LIMIT, "text/html,*/*")
    if "html" not in ctype.lower():
        raise AssetError(ui.t(f"这个地址不是网页（{ctype or '没有类型'}）", f"This address is not a web page ({ctype or 'no type'})."))
    parser = _Imgs()
    parser.feed(body.decode("utf-8", "replace"))
    out, seen = [], set()
    for src, alt in parser.rows:
        full = urljoin(final, html.unescape(src.strip()))
        if not full.startswith("http") or full in seen or full.lower().split("?")[0].endswith((".svg", ".gif")):
            continue
        seen.add(full)
        out.append({"图": full, "说明": " ".join(alt.split())[:120]})
    return out[:40]


def grab_image(slug: str, url: str, name: str, *, getter=None, episode_dir: Path | None = None) -> Path:
    """把一张图下到本集 assets/素材/<name>.jpg。不是图片、太大、指向内网的都不要。"""
    import io
    from PIL import Image
    from . import net
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name or ""):
        raise AssetError(ui.t("文件名只用英文、数字、下划线和连字符（不带扩展名），最长 40 个字符", "Use only letters, digits, underscores and hyphens in the file name (no extension), 40 characters at most."))
    directory = episode_dir or Episode(slug).dir
    out = directory / "assets" / "素材"
    if (directory / "assets").is_symlink() or out.is_symlink():
        raise AssetError(ui.t("assets 目录是符号链接，拒绝写入", "Refusing to write: the assets folder is a symbolic link."))
    body, ctype, _ = (getter or net.get)(url, IMG_LIMIT, "image/*")
    try:
        im = Image.open(io.BytesIO(body))
        if im.width * im.height > MAX_PIXELS:
            raise AssetError(ui.t("图太大，不要", "The image is too large. Pick another one."))
        im = im.convert("RGB")
    except AssetError:
        raise
    except Exception:
        raise AssetError(ui.t(f"取回来的不是能用的图片（{ctype or '没有类型'}）；可能是验证页或登录页，换一张", f"What came back is not a usable image ({ctype or 'no type'}). It may be a verification or login page. Pick another one."))
    out.mkdir(parents=True, exist_ok=True)
    dst = out / f"{name}.jpg"
    im.save(dst, "JPEG", quality=90)
    return dst

