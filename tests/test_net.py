"""只走公网的取数（vidfactory/net.py）和两个取图命令：内网地址不取、不是图片不要、文件只落在本集素材目录。"""
import io

import pytest

from vidfactory import assets, net


def resolver(ip):
    return lambda host, port, **k: [(2, 1, 6, "", (ip, port))]


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://a.com/x", "http://user:pw@example.com/", "http://a.com:8080/x", "http:///nohost"])
def test_refuses_non_web_urls(url):
    with pytest.raises(net.NetError):
        net.check_public(url)


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1", "0.0.0.0", "::ffff:10.0.0.1"])
def test_refuses_hosts_that_resolve_inside(monkeypatch, ip):
    monkeypatch.setattr(net.socket, "getaddrinfo", resolver(ip))
    with pytest.raises(net.NetError, match="内网"):
        net.check_public("https://looks-public.example/x.jpg")


def test_public_host_passes_and_redirects_are_rechecked(monkeypatch):
    monkeypatch.setattr(net.socket, "getaddrinfo", resolver("93.184.216.34"))
    assert net.check_public("https://example.org/a.jpg") == "https://example.org/a.jpg"
    monkeypatch.setattr(net.socket, "getaddrinfo", lambda host, port, **k: [(2, 1, 6, "", ("10.0.0.1" if host == "inner" else "93.184.216.34", port))])
    with pytest.raises(net.NetError):
        net._Guard().redirect_request(None, None, 302, "", {}, "http://inner/secret")     # 公网跳到内网：停


def jpeg(w=80, h=60):
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (w, h), (200, 30, 30)).save(b, "JPEG"); return b.getvalue()


def test_grab_image_keeps_only_real_images_inside_the_episode(tmp_path):
    ep = tmp_path / "ep"; ep.mkdir()
    dst = assets.grab_image("x", "https://a/b.jpg", "moon_1", getter=lambda *a, **k: (jpeg(), "image/jpeg", a[0]), episode_dir=ep)
    assert dst == ep / "assets" / "素材" / "moon_1.jpg" and dst.stat().st_size > 300
    with pytest.raises(assets.AssetError, match="不是能用的图片"):                             # 验证页、登录页：不要
        assets.grab_image("x", "https://a/b.jpg", "bad", getter=lambda *a, **k: (b"<html>verify you are human</html>", "text/html", a[0]), episode_dir=ep)
    for name in ("../x", "a/b", "", "带中文", "x" * 41):
        with pytest.raises(assets.AssetError, match="文件名"):                               # 名字不能带路径
            assets.grab_image("x", "https://a/b.jpg", name, getter=lambda *a, **k: (jpeg(), "image/jpeg", a[0]), episode_dir=ep)
    assert sorted(p.name for p in (ep / "assets" / "素材").iterdir()) == ["moon_1.jpg"]


def test_page_images_lists_absolute_urls_with_captions():
    html = b'<html><head><meta property="og:image" content="/hero.jpg"></head><body><img src="a.png" alt="Near side  of the Moon"><img srcset="s.jpg 400w, big.jpg 1600w"><img src="icon.svg"><img src="a.png"></body></html>'
    rows = assets.page_images("https://site.org/p/1", getter=lambda *a, **k: (html, "text/html; charset=utf-8", "https://site.org/p/1"))
    assert [r["图"] for r in rows] == ["https://site.org/hero.jpg", "https://site.org/p/a.png", "https://site.org/p/big.jpg"]
    assert rows[1]["说明"] == "Near side of the Moon"
    with pytest.raises(assets.AssetError, match="不是网页"):
        assets.page_images("https://site.org/x.pdf", getter=lambda *a, **k: (b"%PDF", "application/pdf", a[0]))
