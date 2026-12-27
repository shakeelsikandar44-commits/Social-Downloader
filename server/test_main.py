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


def test_home_page():
    assert "Social Downloader" in client.get("/").text


def test_download_returns_video(monkeypatch):
    class Fake:
        def __init__(self, options):
            self.path = options["outtmpl"].replace("%(ext)s", "mp4")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def download(self, urls):
            with open(self.path, "wb") as f:
                f.write(b"video")

    monkeypatch.setattr(main, "YoutubeDL", Fake)
    response = get("https://youtu.be/abc")
    assert response.status_code == 200 and response.content == b"video"
