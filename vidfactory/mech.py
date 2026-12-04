"""机制库的读取、校验、中文匹配与关联图。"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from pathlib import Path

from .ui import t


class MechError(ValueError):
    """机制库内容不符合接口约定。"""


GROUP_RANGES = {
    "经济商业": range(1, 100),
    "心理社会": range(100, 200),
    "历史制度": range(200, 300),
    "科技科学系统": range(300, 400),
}
_ID = re.compile(r"M[0-9]{3}\Z")
_TEXT_FIELDS = ("名", "一句话", "视觉母题")
_LIST_FIELDS = ("机制链", "适用栏目", "适用类型", "反例与边界", "关联", "热点关键词")
_COLUMNS = {"假如你是X", "为什么会这样", "同题比赛"}
_CONFIDENCE = {"高", "中", "低"}


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def check_mechs(root: Path) -> list[str]:
    """检查整个机制库，返回全部可定位的错误；空列表表示通过。"""
    _, errors = _read_mechs(root)
    return errors


def load_mechs(root: Path) -> list[dict]:
    """从项目根目录读取 mechanisms/*.json，并严格校验。"""
    mechs, errors = _read_mechs(root)
    if errors:
        raise MechError(t("机制库校验失败：", "Mechanism library check failed:") + "\n" + "\n".join(f"- {error}" for error in errors))
    return mechs


def _read_mechs(root: Path) -> tuple[list[dict], list[str]]:
    folder = Path(root) / "mechanisms"
    if not folder.is_dir():
        return [], [t(f"{folder}：机制库目录不存在", f"{folder}: the mechanism library folder does not exist")]
    paths = sorted(folder.glob("*.json"))
    if not paths:
        return [], [t(f"{folder}：没有 JSON 文件", f"{folder}: no JSON files")]

    mechs: list[dict] = []
    errors: list[str] = []
    seen: dict[str, str] = {}
    locations: list[tuple[dict, str]] = []
    for path in paths:
        group = path.stem
        if group not in GROUP_RANGES:
            errors.append(t(f"{path.name}：未知分组，应为 {'、'.join(GROUP_RANGES)}", f"{path.name}: unknown group; the file name must be one of {', '.join(GROUP_RANGES)}"))
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(t(f"{path.name}：无法读取 JSON：{exc}", f"{path.name}: cannot read JSON: {exc}"))
            continue
        if not isinstance(data, list):
            errors.append(t(f"{path.name}：顶层必须是列表", f"{path.name}: the top level must be a list"))
            continue
        for index, item in enumerate(data, 1):
            where = t(f"{path.name} 第 {index} 条", f"{path.name} entry {index}")
            if not isinstance(item, dict):
                errors.append(t(f"{where}：必须是对象", f"{where}: must be an object"))
                continue
            _check_item(item, where, errors)
            mid = item.get("id")
            if isinstance(mid, str) and _ID.fullmatch(mid):
                if mid in seen:
                    errors.append(t(f"{where}：id {mid} 重复，首次位于 {seen[mid]}", f"{where}: id {mid} is a duplicate; first seen at {seen[mid]}"))
                else:
                    seen[mid] = where
                if group in GROUP_RANGES and int(mid[1:]) not in GROUP_RANGES[group]:
                    errors.append(t(f"{where}：{mid} 不在{group}号段", f"{where}: {mid} is outside the id range of {group}"))
            mechs.append(item)
            locations.append((item, where))

    for item, where in locations:
        refs = item.get("关联")
        if not isinstance(refs, list):
            continue
        for ref in refs:
            if isinstance(ref, str) and _ID.fullmatch(ref) and ref not in seen:
                errors.append(t(f"{where}：关联 {ref} 不存在", f"{where}: 关联 points to {ref}, which does not exist"))
    # 文件名的字典序与机制编号无关，对外统一按 id 排列。
    mechs.sort(key=lambda item: str(item.get("id", "")))
    return mechs, errors


def _check_item(item: dict, where: str, errors: list[str]) -> None:
    if not isinstance(item.get("id"), str) or not _ID.fullmatch(item["id"]):
        errors.append(t(f"{where}：id 必须是 M 加三位数字", f"{where}: id must be M plus three digits"))
    for field in _TEXT_FIELDS:
        if not _nonempty(item.get(field)):
            errors.append(t(f"{where}：{field} 必须是非空字符串", f"{where}: {field} must be a non-empty string"))
    for field in _LIST_FIELDS:
        value = item.get(field)
        if not isinstance(value, list) or any(not _nonempty(v) for v in value):
            errors.append(t(f"{where}：{field} 必须是字符串列表", f"{where}: {field} must be a list of strings"))
    chain = item.get("机制链")
    if isinstance(chain, list) and len(chain) < 2:
        errors.append(t(f"{where}：机制链至少需要两个环节", f"{where}: 机制链 needs at least two steps"))
    columns = item.get("适用栏目")
    if isinstance(columns, list):
        for column in columns:
            if isinstance(column, str) and column not in _COLUMNS:
                errors.append(t(f"{where}：未知适用栏目 {column}", f"{where}: unknown 适用栏目 {column}"))
    refs = item.get("关联")
    if isinstance(refs, list):
        for ref in refs:
            if not isinstance(ref, str) or not _ID.fullmatch(ref):
                errors.append(t(f"{where}：关联 id 必须是 M 加三位数字", f"{where}: ids in 关联 must be M plus three digits"))
    if item.get("可信度") not in _CONFIDENCE:
        errors.append(t(f"{where}：可信度必须是高、中或低", f"{where}: 可信度 must be 高, 中 or 低"))
    cases = item.get("经典案例")
    if not isinstance(cases, list):
        errors.append(t(f"{where}：经典案例必须是列表", f"{where}: 经典案例 must be a list"))
    else:
        for number, case in enumerate(cases, 1):
            label = t(f"{where} 经典案例 {number}", f"{where} 经典案例 #{number}")
            if not isinstance(case, dict):
                errors.append(t(f"{label}：必须是对象", f"{label}: must be an object"))
                continue
            for field in ("案例", "要点"):
                if not _nonempty(case.get(field)):
                    errors.append(t(f"{label}：{field} 必须是非空字符串", f"{label}: {field} must be a non-empty string"))
            sources = case.get("来源")
            if not isinstance(sources, list):
                errors.append(t(f"{label}：来源必须是列表", f"{label}: 来源 must be a list"))
            else:
                for source_number, source in enumerate(sources, 1):
                    if not isinstance(source, dict) or any(not _nonempty(source.get(k)) for k in ("title", "url")):
                        errors.append(t(f"{label} 来源 {source_number}：需要非空 title 和 url", f"{label} 来源 #{source_number}: needs a non-empty title and url"))


def _norm(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def match_text(text: str, mechs: list[dict], top: int = 3) -> list[tuple[str, float, list[str]]]:
    """按中文子串命中名称和关键词，返回按相关度排序的结果。"""
    if top <= 0 or not text.strip():
        return []
    haystack = _norm(text)
    results: list[tuple[str, float, list[str]]] = []
    for mech in mechs:
        terms: dict[str, tuple[str, bool]] = {}
        name = mech.get("名", "")
        for term, is_name in [(name, True), *((word, False) for word in mech.get("热点关键词", []))]:
            if not isinstance(term, str):
                continue
            normalized = _norm(term)
            # 单字在中文标题中极易偶然出现；按非空字符计，空格不增加长度。
            if len(normalized.replace(" ", "")) < 2 or normalized not in haystack:
                continue
            previous = terms.get(normalized)
            if previous is None or (is_name and not previous[1]):
                terms[normalized] = (term, is_name)
        if not terms:
            continue
        weight = sum((0.75 if is_name else 0.35) + min(len(key.replace(" ", "")), 8) *
                     (0.05 if is_name else 0.0375) for key, (_, is_name) in terms.items())
        score = round(1 - math.exp(-weight), 4)
        hits = [value[0] for key, value in sorted(terms.items(), key=lambda pair: haystack.index(pair[0]))]
        results.append((mech["id"], score, hits))
    results.sort(key=lambda row: (-row[1], row[0]))
    return results[:top]


def graph(mechs: list[dict]) -> dict[str, list[str]]:
    """生成双向关联图；重复关联只保留一次。"""
    links = {mech["id"]: set() for mech in mechs}
    for mech in mechs:
        mid = mech["id"]
        for ref in mech.get("关联", []):
            if ref in links and ref != mid:
                links[mid].add(ref)
                links[ref].add(mid)
    return {mid: sorted(refs) for mid, refs in links.items()}
