"""跑仓库自带的示例不改仓库里的文件：拷一份到 episodes/<名字>-run/ 再做（12-04）。"""
import json

from vidfactory.hot import produce


def test_a_shipped_demo_runs_in_a_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path)
    ep = tmp_path / "episodes" / "demo-x"
    (ep / "assets" / "素材").mkdir(parents=True)
    (ep / "assets" / "素材" / "a.jpg").write_bytes(b"jpg")
    (ep / "audio").mkdir()
    topic = {"demo": True, "title": "一个题", "insight": {"角度": [{"观众问题": "为什么", "可用": True}]}}
    (ep / "选题.json").write_text(json.dumps(topic, ensure_ascii=False), "utf-8")
    (ep / "script.json").write_text('{"lines": []}', "utf-8")
    before = {p.relative_to(ep): p.read_bytes() for p in ep.rglob("*") if p.is_file()}
    t = produce.load_local(ep / "选题.json")
    run = tmp_path / "episodes" / "demo-x-run"
    assert t["slug"] == "demo-x-run" and (run / "script.json").exists() and (run / "assets" / "素材" / "a.jpg").exists()
    assert not (run / "audio").exists()                                     # 产物不拷
    assert {p.relative_to(ep): p.read_bytes() for p in ep.rglob("*") if p.is_file()} == before
    assert produce.load_local(run / "选题.json")["slug"] == "demo-x-run"     # 拿拷贝再跑：就在拷贝里接着做
    (ep / "选题.json").write_text(json.dumps({**topic, "demo": False}, ensure_ascii=False), "utf-8")
    assert produce.load_local(ep / "选题.json")["slug"] == "demo-x"          # 不是自带示例：照旧在原目录做
