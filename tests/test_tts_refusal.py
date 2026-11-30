"""付费配音被拒：报错里直接说是钥匙不对、没开通还是额度用完。"""
import io
import urllib.error

import pytest

from vidfactory.tts import azure, refusal, volc
from vidfactory.util import StageError


def test_hint_covers_common_codes():
    assert "钥匙不对" in refusal.hint(401)
    assert "没开通" in refusal.hint(403)
    assert "额度" in refusal.hint(429)
    assert "服务器" in refusal.hint(503)
    assert refusal.hint(418) == ""


def _refuse(code):
    def opener(*a, **k):
        raise urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b'{"message":"denied"}'))
    return opener


def test_volc_refusal_says_why(monkeypatch):
    monkeypatch.setattr(volc, "auth_headers", lambda: {"X-Api-Key": "k"})
    monkeypatch.setattr(volc.urllib.request, "urlopen", _refuse(403))
    with pytest.raises(StageError, match="没开通"):
        volc._fetch({}, "zh_male_x_uranus_bigtts")


def test_azure_refusal_says_why_and_hides_key(monkeypatch):
    monkeypatch.setattr(azure, "keys", lambda: ("secretkey", "eastasia"))
    monkeypatch.setattr(azure.urllib.request, "urlopen", _refuse(401))
    with pytest.raises(StageError, match="钥匙不对") as e:
        azure._fetch("<speak/>")
    assert "secretkey" not in str(e.value)
