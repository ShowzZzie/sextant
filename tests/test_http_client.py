import httpx
import pytest

from sextant import http_client

calls: list[str] = []


def fake_call(url: str) -> httpx.Response:
    calls.append(url)
    return httpx.Response(status_code=404, request=httpx.Request("GET", url))


def test_fake_call_404(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(httpx, "get", fake_call)
    with pytest.raises(httpx.HTTPStatusError):
        http_client.get_json("https://test.com")
    assert len(calls) == 1
