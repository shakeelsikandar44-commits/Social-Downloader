import main
from fastapi.testclient import TestClient

client = TestClient(main.app)


def get(url, platform="youtube", quality="hd", **kw):
    return client.get("/download", params={"url": url, "platform": platform, "quality": quality}, **kw)


def test_health():
    assert client.get("/health").status_code == 200


def test_rejects_other_hosts():
    assert get("http://localhost/x").status_code == 400
    assert get("https://youtube.com.evil.com/x").status_code == 400


def test_rejects_bad_quality():
    assert get("https://youtu.be/abc", quality="4k").status_code == 400


def test_api_key(monkeypatch):
    monkeypatch.setattr(main, "API_KEY", "secret")
    assert get("https://youtu.be/abc").status_code == 401
