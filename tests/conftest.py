import pytest


@pytest.fixture(autouse=True)
def _no_siblings(monkeypatch):
    """Treat millen-plotreel / millen-tunereel as not installed, even if they are on this machine.
    The older tests describe making a video alone; the tests for working with them switch them back on."""
    monkeypatch.setenv("VF_SIBLINGS", "0")
