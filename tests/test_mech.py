"""机制库接口测试：只使用临时目录中自造的三条机制。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def mech_module():
    # 镜像目录只包含交付文件；其余包模块从只读仓库载入。
    import sys
    import vidfactory

    mirror = str(Path(__file__).resolve().parents[1] / "vidfactory")
    if mirror not in vidfactory.__path__:
        vidfactory.__path__.insert(0, mirror)
    sys.modules.pop("vidfactory.mech", None)
    from vidfactory import mech
    return mech


@pytest.fixture
def library(tmp_path):
    def item(mid, name, words, refs):
        return {
            "id": mid, "名": name, "一句话": f"{name}的判断方法",
            "机制链": ["起点", "结果"], "视觉母题": "两格因果图（CausalChain）",
            "适用栏目": ["为什么会这样"], "适用类型": ["理论_概念模型"],
            "经典案例": [{"案例": "示例事件", "要点": "说明判断边界",
                         "来源": [{"title": "资料", "url": "https://example.com"}]}],
            "反例与边界": ["条件变化时不成立"], "关联": refs,
            "热点关键词": words, "可信度": "中",
        }

    data = {
        "经济商业": [item("M001", "沉没成本", ["止损", "继续投入", "亏"], ["M102"])],
        "心理社会": [item("M102", "从众效应", ["跟风", "大家都买"], ["M205"])],
        "历史制度": [item("M205", "路径依赖", ["旧制度", "转型成本"], [])],
    }
    folder = tmp_path / "mechanisms"
    folder.mkdir()
    for group, items in data.items():
        (folder / f"{group}.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return tmp_path, data


def _save(root, group, items):
    (root / "mechanisms" / f"{group}.json").write_text(
        json.dumps(items, ensure_ascii=False), encoding="utf-8")


def test_load_and_bidirectional_graph(mech_module, library):
    root, _ = library
    mechs = mech_module.load_mechs(root)
    assert [m["id"] for m in mechs] == ["M001", "M102", "M205"]
    assert mech_module.graph(mechs) == {
        "M001": ["M102"], "M205": ["M102"], "M102": ["M001", "M205"]}


def test_chinese_match_length_count_and_single_character(mech_module, library):
    root, _ = library
    mechs = mech_module.load_mechs(root)
    assert mech_module.match_text("亏了之后该止损吗？", mechs)[0][0] == "M001"
    assert mech_module.match_text("亏了", mechs) == []
    rows = mech_module.match_text("沉没成本让人继续投入，还是及时止损？", mechs)
    assert rows[0][0] == "M001"
    assert rows[0][2] == ["沉没成本", "继续投入", "止损"]
    assert 0 < rows[0][1] <= 1
    assert mech_module.match_text("大家都买，所以跟风", mechs)[0][0] == "M102"
    assert mech_module.match_text("止损", mechs, top=0) == []


def test_check_reports_duplicate_range_and_dangling_reference(mech_module, library):
    root, data = library
    data["历史制度"][0]["id"] = "M001"
    data["心理社会"][0]["关联"] = ["M399"]
    _save(root, "历史制度", data["历史制度"])
    _save(root, "心理社会", data["心理社会"])
    errors = mech_module.check_mechs(root)
    assert any("重复" in e for e in errors)
    assert any("号段" in e for e in errors)
    assert any("M399 不存在" in e for e in errors)
    with pytest.raises(mech_module.MechError):
        mech_module.load_mechs(root)


def test_check_reports_bad_fields_and_id(mech_module, library):
    root, data = library
    data["经济商业"][0]["机制链"] = "投入、加码"
    data["经济商业"][0]["经典案例"][0]["来源"] = [{}]
    data["经济商业"][0]["关联"] = ["M99"]
    _save(root, "经济商业", data["经济商业"])
    errors = mech_module.check_mechs(root)
    assert any("机制链" in e for e in errors)
    assert any("title 和 url" in e for e in errors)
    assert any("关联 id" in e for e in errors)


def test_cli_commands(mech_module, library, monkeypatch, capsys):
    import importlib
    import sys

    root, _ = library
    sys.modules.pop("vidfactory.cli", None)
    cli = importlib.import_module("vidfactory.cli")
    monkeypatch.setattr(cli, "ROOT", root)
    cli.main(["mech", "list"])
    assert "M001  沉没成本" in capsys.readouterr().out
    cli.main(["mech", "show", "M102"])
    assert '"名": "从众效应"' in capsys.readouterr().out
    cli.main(["mech", "match", "继续投入还是止损"])
    assert "M001  沉没成本" in capsys.readouterr().out
    cli.main(["mech", "check"])
    assert "校验通过：3 条" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        cli.main(["mech", "show", "M999"])
    assert exc.value.code == 1
    data = json.loads((root / "mechanisms" / "经济商业.json").read_text(encoding="utf-8"))
    data[0]["关联"] = ["M399"]
    _save(root, "经济商业", data)
    with pytest.raises(SystemExit) as exc:
        cli.main(["mech", "check"])
    assert exc.value.code == 1
    assert "M399 不存在" in capsys.readouterr().err
