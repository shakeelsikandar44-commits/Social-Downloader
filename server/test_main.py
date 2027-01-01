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


def test_snapchat_allowed(monkeypatch):
    assert get("https://snapchat.com.evil.com/x", platform="snapchat").status_code == 400
    assert main.on_platform("https://www.snapchat.com/spotlight/abc", "snapchat")


def test_expands_share_link(monkeypatch):
    class Page:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def geturl(self):
            return "https://www.facebook.com/login/?next=https%3A%2F%2Fwww.facebook.com%2Freel%2F1"

    monkeypatch.setattr(main, "urlopen", lambda *a, **k: Page())
    assert main.expand_short_link("https://fb.watch/x", "facebook") == "https://www.facebook.com/reel/1"
    assert main.expand_short_link("https://youtu.be/x", "youtube") == "https://youtu.be/x"


def test_progress(monkeypatch):
    seen = []

    class Fake:
        def __init__(self, options):
            self.options = options

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def download(self, urls):
            hook = self.options["progress_hooks"][0]
            hook({"status": "downloading", "downloaded_bytes": 1, "total_bytes": 2})
            seen.append(main.progress("j1"))
            with open(self.options["outtmpl"].replace("%(ext)s", "mp4"), "wb") as f:
                f.write(b"video")

    monkeypatch.setattr(main, "YoutubeDL", Fake)
    client.get("/download", params={"url": "https://youtu.be/abc", "platform": "youtube", "job": "j1"})
    assert seen == [{"stage": "video", "percent": 50}] and "j1" not in main.PROGRESS


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(main, "RATE_LIMIT", 2)
    main.HITS.clear()
    assert [main.allow("a") for _ in range(3)] == [True, True, False]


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
