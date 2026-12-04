#!/usr/bin/env python3
"""音色清单巡检：对着火山引擎官方公开的音色表，查清单里每个编号还在不在、官方名变没变。不读钥匙、不调用配音接口、不花钱。

    .venv/bin/python tools/voices_check.py .claude/skills/millen-vfreel/声音/清单.json
只报告，不自动改清单；文档取不到时写「没核实」，不把取不到当成下线。建议发版前和每月跑一次。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vidfactory.ui import t  # noqa: E402

DOCS = {
    "old": "https://www.volcengine.com/api/doc/getDocDetail?LibraryID=6561&DocumentID=97465",
    "new": "https://www.volcengine.com/api/doc/getDocDetail?LibraryID=6561&DocumentID=1257544",
}
VOICE_ID = re.compile(r"(?<![A-Za-z0-9_])(?:BV\d+_[A-Za-z0-9_]+|zh_(?:male|female)_[A-Za-z0-9_]+_bigtts)(?![A-Za-z0-9_])", re.I)


@dataclass(frozen=True)
class DocResult:
    voices: dict[str, str]
    error: str = ""


def fetch_doc(url: str, opener: Callable = urllib.request.urlopen) -> str:
    """读取用户指定的火山引擎公开文档 JSON，提取 Result.MDContent。"""
    request = urllib.request.Request(url, headers={"User-Agent": "voices-check/1.0"})
    with opener(request, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))
    try:
        content = payload["Result"]["MDContent"]
    except (KeyError, TypeError) as exc:
        raise ValueError(t("响应里没有 Result.MDContent", "The response has no Result.MDContent")) from exc
    if not isinstance(content, str) or not content.strip():
        raise ValueError(t("Result.MDContent 是空的", "Result.MDContent is empty"))
    return content


def parse_voice_table(markdown: str) -> dict[str, str]:
    """从官方 Markdown 表格行提取编号及同一行里最像音色名的单元格。"""
    found: dict[str, str] = {}
    for line in markdown.splitlines():
        if not VOICE_ID.search(line):
            continue
        cells = [re.sub(r"<[^>]*>", "", cell).strip() for cell in line.strip().strip("|").split("|")]
        for id_index, id_cell in enumerate(cells):
            ids = VOICE_ID.findall(id_cell)
            for voice_id in ids:
                name = ""
                # 名称一般紧挨编号列；先找编号左边最近的内容，再看右边。
                candidates = list(reversed(cells[:id_index])) + cells[id_index + 1:]
                for cell in candidates:
                    plain = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cell)
                    plain = re.sub(r"[`*_~]", "", plain).strip()
                    plain = re.sub(r"\\(.)", r"\1", plain)          # 官方文档里的转义（如 \-）还原
                    if not plain or VOICE_ID.search(plain):
                        continue
                    if plain in {"音色名称", "音色名", "voice_type", "VoiceType", "编号"}:
                        continue
                    if re.fullmatch(r"[-: ]+", plain):
                        continue
                    name = plain
                    break
                found[voice_id] = name
    return found


def read_doc(url: str, opener: Callable = urllib.request.urlopen) -> DocResult:
    try:
        return DocResult(parse_voice_table(fetch_doc(url, opener)))
    except (OSError, urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
        return DocResult({}, str(exc))


def check_catalog(catalog: dict, old_doc: DocResult, new_doc: DocResult) -> tuple[list[str], int]:
    """返回中文逐项结果和异常数。接口取不到时明确标成没核实，不误报下线。"""
    messages: list[str] = []
    problems = 0
    rows = catalog.get("音色")
    if not isinstance(rows, list):
        return [t("错误：清单缺少「音色」数组", "Error: the catalog has no \"音色\" (voices) array")], 1
    for row in rows:
        if not isinstance(row, dict) or row.get("提供方") != "volc":
            continue
        name = str(row.get("名字", "（没名字）"))
        voice_id = str(row.get("编号", ""))
        official_name = str(row.get("官方名", ""))
        doc = old_doc if voice_id.upper().startswith("BV") else new_doc
        doc_label = t("老版" if doc is old_doc else "新版", "classic" if doc is old_doc else "current")
        if doc.error:
            messages.append(t(f"没核实：{name}（{voice_id}），{doc_label}文档读取失败：{doc.error}",
                              f"Not verified: {name} ({voice_id}). Could not read the {doc_label} voice list: {doc.error}"))
            problems += 1
        elif voice_id not in doc.voices:
            messages.append(t(f"编号不在文档：{name}（{voice_id}）；请人工确认是否下线或官方文档格式已变",
                              f"Id not in the docs: {name} ({voice_id}). Check by hand whether the voice was retired or the docs changed format"))
            problems += 1
        else:
            current = doc.voices[voice_id]
            if current and official_name and current != official_name:
                messages.append(t(f"官方名有变化：{name}（{voice_id}），清单写「{official_name}」，文档写「{current}」",
                                  f"Official name changed: {name} ({voice_id}). Catalog says \"{official_name}\", docs say \"{current}\""))
                problems += 1
            elif not current:
                messages.append(t(f"编号还在：{name}（{voice_id}）；官方名没核实（文档表格没解析出名称）",
                                  f"Id still listed: {name} ({voice_id}). Official name not verified (no name found in the docs table)"))
                problems += 1
            else:
                messages.append(t(f"正常：{name}（{voice_id}），官方名「{current}」", f"OK: {name} ({voice_id}), official name \"{current}\""))
    return messages, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=t("免钥匙检查火山引擎音色清单编号和官方名",
                                                   "Check Volcengine voice ids and official names in the catalog (no key needed)"))
    parser.add_argument("catalog", type=Path, help=t("声音/清单.json 的路径", "Path to 声音/清单.json"))
    args = parser.parse_args(argv)
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(t(f"清单读取失败：{exc}", f"Could not read the catalog: {exc}"), file=sys.stderr)
        return 2

    old_doc = read_doc(DOCS["old"])
    new_doc = read_doc(DOCS["new"])
    messages, problems = check_catalog(catalog, old_doc, new_doc)
    for message in messages:
        print(message)
    if old_doc.error or new_doc.error:
        print(t("巡检未完成：文档读取失败的音色不能据此判定为下线。",
                "Check not finished: voices whose docs could not be read are not counted as retired. Run again later."))
        return 2
    print(t(f"巡检结束：火山引擎音色 {len(messages)} 项，需复核 {problems} 项。",
            f"Check done: {len(messages)} Volcengine voices, {problems} need a review."))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
