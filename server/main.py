import logging, os, secrets, shutil, tempfile, threading
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from yt_dlp import YoutubeDL

app = FastAPI()
HOSTS = {
    "youtube": ("youtube.com", "youtu.be"),
    "tiktok": ("tiktok.com",),
    "instagram": ("instagram.com",),
    "facebook": ("facebook.com", "fb.watch"),
}
HEIGHT = {"hd": 1080, "normal": 480}
API_KEY = os.getenv("API_KEY", "")
MAX_BYTES = int(os.getenv("MAX_MB", "300")) * 1024 * 1024
SLOTS = threading.BoundedSemaphore(int(os.getenv("MAX_JOBS", "3")))


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/download")
def download(url: str, platform: str, quality: str, x_api_key: str = Header("")):
    if API_KEY and not secrets.compare_digest(x_api_key.encode(), API_KEY.encode()):
        raise HTTPException(401, "Ijazat nahi hai.")
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if parsed.scheme not in ("http", "https") or not any(
        host == d or host.endswith("." + d) for d in HOSTS.get(platform, ())
    ):
        raise HTTPException(400, "Link chune hue platform ka nahi hai.")
    if quality not in HEIGHT:
        raise HTTPException(400, "Quality ghalat hai.")

    if not SLOTS.acquire(blocking=False):
        raise HTTPException(429, "Server masroof hai, thori der baad koshish karein.")
    folder = tempfile.mkdtemp()
    options = {
        "format": "bv*+ba/b",
        "format_sort": [f"res:{HEIGHT[quality]}", "vcodec:h264", "acodec:aac"],
        "merge_output_format": "mp4",
        "outtmpl": f"{folder}/video.%(ext)s",
        "noplaylist": True,
        "max_filesize": MAX_BYTES,
        "socket_timeout": 30,
        # generic extractor band: server sirf in platforms tak jaye
        "allowed_extractors": [f".*{name}.*" for name in HOSTS],
    }
    try:
        with YoutubeDL(options) as ydl:
            ydl.download([url])
        file = next(Path(folder).glob("video.*"))
        if file.suffix != ".mp4" or file.stat().st_size > MAX_BYTES:
            raise ValueError("file bari hai ya adhoori hai")
    except Exception:
        logging.exception("download failed")
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(422, "Video nahi mili. Private ya login wali video ho sakti hai.")
    finally:
        SLOTS.release()

    return FileResponse(file, media_type="video/mp4", filename=file.name,
                        background=BackgroundTask(shutil.rmtree, folder, ignore_errors=True))
