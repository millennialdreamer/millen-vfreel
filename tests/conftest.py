import pytest


@pytest.fixture(autouse=True)
def _ui_zh(monkeypatch):
    """The older tests check the Chinese messages, so the UI language is fixed to Chinese; tests/test_ui.py switches it itself."""
    monkeypatch.setenv("VF_UI_LANG", "zh")


@pytest.fixture(autouse=True)
def _no_siblings(monkeypatch):
    """Treat millen-plotreel / millen-tunereel as not installed, even if they are on this machine.
    The older tests describe making a video alone; the tests for working with them switch them back on."""
    monkeypatch.setenv("VF_SIBLINGS", "0")
