"""剧本的证据链检查，以及给发布简介生成来源列表。"""
from __future__ import annotations

import re
from urllib.parse import urlparse
from pathlib import Path
from typing import Any

from .paths import DIST, Episode
from .schema import Script, load_script
from . import ui


_NUMBER = re.compile(r"\d")
# 文档专用的示例域名（RFC 2606）：./vf new 的骨架里就是它，留着没改＝来源没填
_PLACEHOLDER_HOSTS = ("example.com", "example.org", "example.net")


def _placeholder_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return any(host == h or host.endswith("." + h) for h in _PLACEHOLDER_HOSTS)


def check(script: Script, ep_dir: Path | None = None) -> dict[str, Any]:
    """返回事实检查报告；调用方决定如何展示和退出。

    这里刻意不把“句子没有 claim”当作错误：带数字的纯叙事或标题卡
    仍可能合理，但需要由作者看见警告后确认。
    给了 ep_dir 就再查素材文件是不是真的在（路径相对这一集的目录）。
    """
    uses: dict[str, list[str]] = {claim["id"]: [] for claim in script.claims}
    for line in script.lines:
        for claim_id in line.claims:
            uses.setdefault(claim_id, []).append(line.id)

    errors: list[str] = []
    warnings: list[str] = []
    mech_root = Path(__file__).resolve().parents[1]
    if script.mechanisms and (mech_root / "mechanisms").is_dir():   # 引用的机制编号必须在机制库里
        from .mech import load_mechs
        known = {m["id"] for m in load_mechs(mech_root)}
        errors += [ui.t(f"机制 {mid} 不在机制库里", f"Mechanism {mid} is not in the mechanism library (see ./vf mech list)") for mid in script.mechanisms if mid not in known]
    claim_rows: list[dict[str, Any]] = []
    for claim in script.claims:
        claim_id = claim["id"]
        status = claim["status"]
        source_ids = claim.get("sources") or []
        used_by = uses.get(claim_id, [])
        claim_rows.append({"id": claim_id, "status": status, "used_by": used_by})
        if claim["kind"] == "fact" and status != "verified":
            errors.append(ui.t(f"{claim_id}: kind=fact 但 status={status}，必须是 verified", f"{claim_id}: kind=fact but status={status}. It must be verified."))
        if claim["kind"] == "fact" and not source_ids:
            errors.append(ui.t(f"{claim_id}: kind=fact 但没有 sources", f"{claim_id}: kind=fact but it has no sources. Add at least one source id."))

    for source in script.sources:
        if _placeholder_url(str(source.get("url") or "")):
            errors.append(ui.t(f"{source['id']}: url 还是示例网址 {source['url']}，换成真实来源", f"{source['id']}: the url is still the placeholder {source['url']}. Use the real source."))

    for line in script.lines:
        if _NUMBER.search(line.text) and not line.claims:
            warnings.append(ui.t(f"{line.id}: 旁白含阿拉伯数字或年份，但没有挂 claims", f"{line.id}: the narration has a number or year but no claims attached."))

    for asset in script.assets:
        asset_id = asset["id"]
        if not isinstance(asset.get("license"), str) or not asset["license"].strip():
            errors.append(ui.t(f"{asset_id}: 资产没有 license", f"{asset_id}: the asset has no license."))
        path = str(asset.get("path") or "")
        if ep_dir is not None and path and not (Path(ep_dir) / path).is_file():
            errors.append(ui.t(f"{asset_id}: 素材文件不存在：{path}", f"{asset_id}: the asset file does not exist: {path}"))
        if asset.get("usage") == "新闻引用":
            # 要求首帧用新闻原图：按新闻报道引用处理，必须写来源页和署名；不是授权素材，只给提醒
            if not asset.get("origin") or not asset.get("credit"):
                errors.append(ui.t(f"{asset_id}: 新闻引用图必须写 origin（来源页）和 credit（署名）", f"{asset_id}: a news image must have origin (source page) and credit (byline)."))
            else:
                warnings.append(ui.t(f"{asset_id}: 新闻引用图（{asset['credit']}），未取得商用授权，发布前自己判断", f"{asset_id}: news image ({asset['credit']}) with no commercial license. Decide yourself before publishing."))
        elif asset.get("commercial") is not True:
            errors.append(ui.t(f"{asset_id}: commercial 必须为 true", f"{asset_id}: commercial must be true."))
    return {"claims": claim_rows, "errors": errors, "warnings": warnings}


def sources_markdown(script: Script) -> str:
    """生成发布包可直接引用的简洁来源页，保留定位与检索日期。"""
    rows = [ui.t("# 来源", "# Sources"), ""]
    if not script.sources:
        rows.append(ui.t("本集未登记外部来源。", "No outside sources listed for this episode."))
    for source in script.sources:
        title = source.get("title") or source["id"]
        meta = " · ".join(str(source[key]).strip() for key in ("org", "published", "retrieved", "locator", "license")
                           if source.get(key))
        url = source.get("url")
        rows.append(f"- [{source['id']}] {title}" + (f" — {meta}" if meta else ""))
        if url:
            rows.append(f"  {url}")
    return "\n".join(rows) + "\n"


def run(ep: Episode, dist_root: Path = DIST) -> dict[str, Any]:
    """检查一集并写出 ``dist/<slug>/sources.md``，供 CLI 与测试复用。"""
    script = load_script(ep.script)
    report = check(script, getattr(ep, "dir", None) or Path(ep.script).parent)
    output = dist_root / ep.slug / "sources.md"   # 和 publish 一样按集分目录
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(sources_markdown(script), encoding="utf-8")
    report["sources_path"] = output
    return report
