"""只往公网走的取数：凡是「按别人给的网址去拿东西」的地方（找图、截出处网页）都先过这里。

拦什么：不是 http/https 的；带账号密码的；非标准端口；主机名解析到本机、内网、链路本地、保留地址的。
跳转每一跳都重查；读的字节数有上限，超了就不要。
挡不住什么：解析和真正建连之间地址被换掉（DNS 重绑定），以及网页自己再去加载的子资源——要防到那一层得走专门的代理，这里没做。
"""
from __future__ import annotations
import ipaddress
import socket
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import ui

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"


class NetError(ValueError):
    """这个地址不取，或者取回来的东西不对。"""


def _public(ip: str) -> bool:
    a = ipaddress.ip_address(ip.split("%")[0])
    if getattr(a, "ipv4_mapped", None):
        a = a.ipv4_mapped
    return not (a.is_private or a.is_loopback or a.is_link_local or a.is_reserved or a.is_multicast or a.is_unspecified)


def check_public(url: str) -> str:
    """能取就原样返回，不能取抛 NetError（带一句人话原因）。"""
    p = urlsplit(str(url or ""))
    if p.scheme not in ("http", "https") or not p.hostname:
        raise NetError(ui.t(f"只取 http/https 的网址：{str(url)[:80]}", f"Only http/https addresses can be fetched: {str(url)[:80]}"))
    if p.username or p.password:
        raise NetError(ui.t("网址里带账号密码，不取", "Not fetched: the address contains a user name or password."))
    try:
        port = p.port
    except ValueError:
        raise NetError(ui.t("网址的端口不对，不取", "Not fetched: the port in the address is not valid."))
    if port not in (None, 80, 443):
        raise NetError(ui.t(f"只取标准端口（80/443），这个是 {port}", f"Only the standard ports (80/443) are fetched. This one is {port}."))
    try:
        infos = socket.getaddrinfo(p.hostname, port or (443 if p.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except OSError:
        raise NetError(ui.t(f"解析不了主机名 {p.hostname}", f"Cannot resolve the host name {p.hostname}"))
    if not infos or not all(_public(i[4][0]) for i in infos):
        raise NetError(ui.t(f"{p.hostname} 指向本机或内网，不取", f"Not fetched: {p.hostname} points to this machine or a private network."))
    return url


class _Guard(HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url: str, limit: int, accept: str = "*/*", timeout: int = 20) -> tuple[bytes, str, str]:
    """取一个公网地址，最多读 limit 字节（超了算失败）。返回 (内容, Content-Type, 最后落到的网址)。"""
    check_public(url)
    try:
        with build_opener(_Guard()).open(Request(url, headers={"User-Agent": UA, "Accept": accept}), timeout=timeout) as r:
            body = r.read(limit + 1)
            ctype, final = r.headers.get("Content-Type", ""), r.geturl()
    except NetError:
        raise
    except (URLError, OSError, ValueError) as exc:
        raise NetError(ui.t(f"没取到（{type(exc).__name__}：{str(exc)[:120]}）", f"Fetch failed ({type(exc).__name__}: {str(exc)[:120]})"))
    if len(body) > limit:
        raise NetError(ui.t(f"超过 {limit / 1e6:.0f} MB，不取", f"Not fetched: larger than {limit / 1e6:.0f} MB."))
    return body, ctype, final
