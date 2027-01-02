import logging, os, re, shutil, tempfile, threading, time
from collections import defaultdict, deque
from html import unescape
from urllib.request import Request, urlopen
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import deno
import imageio_ffmpeg
from fastapi import FastAPI, HTTPException
from fastapi import Request as WebRequest
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

app = FastAPI()
HOSTS = {
    "youtube": ("youtube.com", "youtu.be"),
    "tiktok": ("tiktok.com",),
    "instagram": ("instagram.com",),
    "facebook": ("facebook.com", "fb.watch"),
    "snapchat": ("snapchat.com",),
}
HEIGHT = {"hd": 1080, "normal": 480}
MAX_BYTES = int(os.getenv("MAX_MB", "300")) * 1024 * 1024
SLOTS = threading.BoundedSemaphore(int(os.getenv("MAX_JOBS", "3")))
PROGRESS = {}  # job id -> {"stage": ..., "percent": ...}
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "0"))  # downloads per IP per 10 minutes, 0 = off
HITS = defaultdict(deque)


def allow(ip):
    now, hits = time.monotonic(), HITS[ip]
    while hits and now - hits[0] > 600:
        hits.popleft()
    if len(hits) >= RATE_LIMIT:
        return False
    hits.append(now)
    return True


def on_platform(url, platform):
    parsed = urlparse(url)
    host = parsed.hostname or ""
    return parsed.scheme in ("http", "https") and any(
        host == d or host.endswith("." + d) for d in HOSTS.get(platform, ())
    )


def expand_short_link(url, platform):
    """Share wale chhote links (t.snapchat.com, fb.watch, /share/) ko asli link banata hai."""
    parsed = urlparse(url)
    short = parsed.hostname in ("t.snapchat.com", "fb.watch") or parsed.path.startswith(
        {"snapchat": "/t/", "facebook": "/share/"}.get(platform, "//none")
    )
    if not short:
        return url
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r:
            final = r.geturl()
    except Exception:
        return url
    # Facebook kabhi login page par bhejta hai; asli link "next" mein hota hai
    final = parse_qs(urlparse(final).query).get("next", [final])[0]
    return final if on_platform(final, platform) else url


def snapchat_video(url, path):
    """yt-dlp fail ho to Snapchat page se video ka direct link nikal kar download karta hai."""
    headers = {"User-Agent": "Mozilla/5.0"}
    with urlopen(Request(url, headers=headers), timeout=20) as r:
        page = r.read().decode("utf-8", "replace")
    match = (re.search(r'<meta[^>]+property="og:video(?::secure_url)?"[^>]+content="([^"]+)"', page)
             or re.search(r'"contentUrl"\s*:\s*"([^"]+)"', page))
    if not match:
        raise ValueError("no video link on Snapchat page")
    video = unescape(match[1]).replace("\\u0026", "&").replace("\\/", "/")
    parsed = urlparse(video)
    # sirf Snapchat ke CDN se download
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".sc-cdn.net"):
        raise ValueError("unexpected video host")
    size = 0
    with urlopen(Request(video, headers=headers), timeout=30) as r, open(path, "wb") as f:
        while chunk := r.read(1 << 16):
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("file is too large")
            f.write(chunk)


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/logo.svg")
def logo():
    return FileResponse(Path(__file__).with_name("logo.svg"))


@app.get("/favicon.png")
def favicon():
    return FileResponse(Path(__file__).with_name("favicon.png"))


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/progress")
def progress(job: str):
    return PROGRESS.get(job, {"stage": "prepare", "percent": None})


@app.get("/download")
def download(request: WebRequest, url: str, platform: str, quality: str = "hd", job: str = ""):
    if not on_platform(url, platform):
        raise HTTPException(400, "This link does not match the selected platform.")
    if RATE_LIMIT and not allow(request.client.host):
        raise HTTPException(429, "Too many downloads. Please wait a few minutes.")
    url = expand_short_link(url, platform)
    if quality not in HEIGHT:
        raise HTTPException(400, "Invalid quality.")

    if not SLOTS.acquire(blocking=False):
        raise HTTPException(429, "The server is busy. Please try again shortly.")
    folder = tempfile.mkdtemp()

    def on_download(d):
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if job and total and d["status"] == "downloading":
            stage = "audio" if d.get("info_dict", {}).get("vcodec") == "none" else "video"
            percent = min(100, int(d.get("downloaded_bytes", 0) * 100 / total))
            PROGRESS[job] = {"stage": stage, "percent": percent}

    def on_process(d):
        if job:
            PROGRESS[job] = {"stage": "merge", "percent": None}

    options = {
        "format": "bv*+ba/b",
        "format_sort": [f"res:{HEIGHT[quality]}", "vcodec:h264", "acodec:aac"],
        "merge_output_format": "mp4",
        "outtmpl": f"{folder}/video.%(ext)s",
        "noplaylist": True,
        "progress_hooks": [on_download],
        "postprocessor_hooks": [on_process],
        "max_filesize": MAX_BYTES,
        "socket_timeout": 20,
        # kam retries: Cloudflare ~100 sec baad request kaat deta hai
        "extractor_retries": 1,
        # generic extractor band: server sirf in platforms tak jaye
        "allowed_extractors": [f"(?i).*{name}.*" for name in HOSTS],
        # pip se aane wale ffmpeg aur deno: alag install ki zaroorat nahi
        "ffmpeg_location": shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe(),
        "js_runtimes": {"deno": {"path": shutil.which("deno") or deno.find_deno_bin()}},
    }
    try:
        try:
            with YoutubeDL(options) as ydl:
                ydl.download([url])
            file = next(Path(folder).glob("video.*"))
        except Exception:
            if platform != "snapchat":
                raise
            logging.exception("yt-dlp failed, trying Snapchat fallback")
            file = Path(folder) / "video.mp4"
            snapchat_video(url, file)
        if file.suffix != ".mp4" or file.stat().st_size > MAX_BYTES:
            raise ValueError("file is too large or incomplete")
    except Exception as error:
        logging.exception("download failed")
        shutil.rmtree(folder, ignore_errors=True)
        message = "Could not download this video. It may be private or require a login."
        if isinstance(error, DownloadError):
            reason = re.sub(r"\x1b\[[0-9;]*m", "", str(error))
            message += " Reason: " + reason.split("; please report")[0][:200]
        raise HTTPException(422, message)
    finally:
        SLOTS.release()
        PROGRESS.pop(job, None)

    return FileResponse(file, media_type="video/mp4", filename=file.name,
                        background=BackgroundTask(shutil.rmtree, folder, ignore_errors=True))
