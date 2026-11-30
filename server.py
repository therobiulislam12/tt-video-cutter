"""Local YouTube clip cutter. Listens on this computer only (127.0.0.1)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import uuid
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent
# Clips wait here only until the browser downloads them; emptied on start and quit.
CLIPS = Path(tempfile.gettempdir()) / "video-cutter-clips"
BIN = ROOT / "bin"
PORT = int(os.environ.get("PORT", "8765"))
QUALITIES = {360, 480, 720, 1080, 1440, 2160}
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
# Stops yt-dlp and ffmpeg opening windows when the app runs in the background.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

jobs = {}


def ffmpeg_path():
    """Copy the bundled ffmpeg to bin/ so yt-dlp finds it by its usual name."""
    target = BIN / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not target.exists():
        BIN.mkdir(exist_ok=True)
        shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), target)
    return str(target)


def video_id(url):
    """Return the video id from a YouTube link, or None for anything else."""
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    parts = urlparse(url)
    host = (parts.hostname or "").lower()
    segments = [s for s in parts.path.split("/") if s]
    found = None
    if host == "youtu.be":
        found = segments[0] if segments else None
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
        if segments[:1] == ["watch"]:
            found = parse_qs(parts.query).get("v", [None])[0]
        elif len(segments) > 1 and segments[0] in ("shorts", "live", "embed"):
            found = segments[1]
    return found if found and VIDEO_ID.match(found) else None


def ytdlp_command(vid, *args):
    return [
        sys.executable.replace("pythonw.exe", "python.exe"), "-m", "yt_dlp",
        "--ignore-config", "--no-playlist", "--encoding", "utf-8",
        "--js-runtimes", "node",
        "--ffmpeg-location", ffmpeg_path(),
        *args,
        "--", f"https://www.youtube.com/watch?v={vid}",
    ]


def child_env():
    return {**os.environ, "PYTHONIOENCODING": "utf-8"}


def last_error(lines):
    errors = [line for line in lines if line.startswith("ERROR")]
    return (errors or list(lines) or ["yt-dlp failed"])[-1]


def get_info(vid):
    result = subprocess.run(
        ytdlp_command(vid, "--dump-single-json"),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=child_env(), timeout=120, creationflags=NO_WINDOW,
    )
    if result.returncode != 0:
        raise RuntimeError(last_error(result.stderr.strip().splitlines()))
    data = json.loads(result.stdout)
    if data.get("is_live"):
        raise RuntimeError("This video is still live. Try again after the stream ends.")
    heights = {f.get("height") for f in data.get("formats", []) if f.get("vcodec") != "none"}
    heights = [h for h in heights if h]
    top = max(heights, default=360)
    return {
        "id": vid,
        "title": data.get("title") or vid,
        "duration": data.get("duration") or 0,
        "qualities": sorted((q for q in QUALITIES if q <= max(top, 360)), reverse=True),
    }


def stamp(seconds):
    total = int(seconds)
    return f"{total // 3600:02d}.{total % 3600 // 60:02d}.{total % 60:02d}"


def run_job(job_id, vid, start, end, quality, exact):
    job = jobs[job_id]
    length = end - start
    mode = "exact" if exact else "fast"
    name = f"%(title).80B [{stamp(start)}-{stamp(end)}] {quality}p {mode}.%(ext)s"
    args = [
        "--download-sections", f"*{start}-{end}",
        "-f", "bv*+ba/b",
        # H.264 + AAC plays everywhere; YouTube only has it up to 1080p.
        "-S", f"res:{quality},vcodec:h264,acodec:m4a",
        "--merge-output-format", "mp4",
        "--windows-filenames", "--force-overwrites",
        "-o", str(CLIPS / name),
        "--no-quiet", "--progress", "--newline",
        "--print", "after_move:SAVED:%(filepath)s",
    ]
    if exact:
        args.append("--force-keyframes-at-cuts")

    tail = deque(maxlen=30)
    saved = None
    try:
        process = subprocess.Popen(
            ytdlp_command(vid, *args),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            # Universal newlines also splits ffmpeg's "\r" progress updates.
            text=True, encoding="utf-8", errors="replace", env=child_env(),
            creationflags=NO_WINDOW,
        )
        for line in process.stdout:
            line = line.strip()
            if not line:
                continue
            if line.startswith("SAVED:"):
                saved = Path(line[len("SAVED:"):])
                continue
            tail.append(line)
            done = re.search(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", line)
            if done:
                hours, minutes, seconds = done.groups()
                position = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
                job["percent"] = min(99, round(position / length * 100))
        if process.wait() != 0 or not saved or not saved.exists():
            raise RuntimeError(last_error(tail))
        job.update(status="done", percent=100, file=saved.name)
    except Exception as error:
        job.update(status="error", error=str(error))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def local_request(self):
        # Rejects other websites that point their own domain at 127.0.0.1.
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def send_json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self.local_request():
            return self.send_json({"error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        if path == "/":
            body = (ROOT / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.end_headers()
            self.wfile.write(body)
            return
        kind, _, job_id = path.lstrip("/").partition("/")
        job = jobs.get(job_id)
        if job and kind == "status":
            return self.send_json(job)
        if job and kind == "file" and job.get("file"):
            return self.send_file(CLIPS / job["file"])
        self.send_json({"error": "Not found"}, 404)

    def send_file(self, path):
        if not path.is_file():
            return self.send_json({"error": "File was moved or deleted"}, 404)
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(path.stat().st_size))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(path.name)}")
        self.end_headers()
        with path.open("rb") as source:
            shutil.copyfileobj(source, self.wfile)

    def do_POST(self):
        # A JSON content type cannot be sent cross-site without permission.
        if not self.local_request() or self.headers.get("Content-Type") != "application/json":
            return self.send_json({"error": "Forbidden"}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(min(length, 10_000)))
            if self.path == "/quit":
                self.send_json({"ok": True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            vid = video_id(str(data.get("url", "")))
            if not vid:
                return self.send_json({"error": "Paste a YouTube video link."}, 400)
            if self.path == "/info":
                return self.send_json(get_info(vid))
            if self.path == "/cut":
                start = round(float(data["start"]), 1)
                end = round(float(data["end"]), 1)
                quality = int(data["quality"])
                if not (0 <= start < end < 360_000) or quality not in QUALITIES:
                    return self.send_json({"error": "Check the start and end times."}, 400)
                job_id = uuid.uuid4().hex
                jobs[job_id] = {"status": "working", "percent": 0}
                threading.Thread(
                    target=run_job,
                    args=(job_id, vid, start, end, quality, bool(data.get("exact"))),
                    daemon=True,
                ).start()
                return self.send_json({"job": job_id})
            self.send_json({"error": "Not found"}, 404)
        except Exception as error:
            self.send_json({"error": str(error)}, 500)


class Server(ThreadingHTTPServer):
    # On Windows, address reuse would let a second copy share the port.
    allow_reuse_address = os.name != "nt"


def main():
    ffmpeg_path()
    address = f"http://127.0.0.1:{PORT}"
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        # Already running in the background: just show the page.
        if "--no-browser" not in sys.argv:
            webbrowser.open(address)
        return 0
    shutil.rmtree(CLIPS, ignore_errors=True)
    CLIPS.mkdir(exist_ok=True)
    print(f"Video Cutter is running at {address}")
    if "--no-browser" not in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    shutil.rmtree(CLIPS, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
