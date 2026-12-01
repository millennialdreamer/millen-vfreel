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
        raise ValueError("响应里没有 Result.MDContent") from exc
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Result.MDContent 是空的")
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
        return ["错误：清单缺少「音色」数组"], 1
    for row in rows:
        if not isinstance(row, dict) or row.get("提供方") != "volc":
            continue
        name = str(row.get("名字", "（没名字）"))
        voice_id = str(row.get("编号", ""))
        official_name = str(row.get("官方名", ""))
        doc = old_doc if voice_id.upper().startswith("BV") else new_doc
        doc_label = "老版" if doc is old_doc else "新版"
        if doc.error:
            messages.append(f"没核实：{name}（{voice_id}），{doc_label}文档读取失败：{doc.error}")
            problems += 1
        elif voice_id not in doc.voices:
            messages.append(f"编号不在文档：{name}（{voice_id}）；请人工确认是否下线或官方文档格式已变")
            problems += 1
        else:
            current = doc.voices[voice_id]
            if current and official_name and current != official_name:
                messages.append(f"官方名有变化：{name}（{voice_id}），清单写「{official_name}」，文档写「{current}」")
                problems += 1
            elif not current:
                messages.append(f"编号还在：{name}（{voice_id}）；官方名没核实（文档表格没解析出名称）")
                problems += 1
            else:
                messages.append(f"正常：{name}（{voice_id}），官方名「{current}」")
    return messages, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="免钥匙检查火山引擎音色清单编号和官方名")
    parser.add_argument("catalog", type=Path, help="声音/清单.json 的路径")
    args = parser.parse_args(argv)
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"清单读取失败：{exc}", file=sys.stderr)
        return 2

    old_doc = read_doc(DOCS["old"])
    new_doc = read_doc(DOCS["new"])
    messages, problems = check_catalog(catalog, old_doc, new_doc)
    for message in messages:
        print(message)
    if old_doc.error or new_doc.error:
        print("巡检未完成：文档读取失败的音色不能据此判定为下线。")
        return 2
    print(f"巡检结束：火山引擎音色 {len(messages)} 项，需复核 {problems} 项。")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
