"""YouTube downloader service using yt-dlp."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

import yt_dlp

BASE_DIR = Path(__file__).parent.parent
DOWNLOAD_DIR = BASE_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)


def _read_env_var(key: str) -> str | None:
    """Return environment variable value, falling back to a local .env file."""
    value = os.environ.get(key)
    if value:
        return value.strip()

    env_file = BASE_DIR / ".env"
    if not env_file.is_file():
        return None

    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == key:
            cleaned = v.strip().strip('"').strip("'")
            return cleaned or None
    return None


def _find_ffmpeg() -> str | None:
    """Locate FFmpeg via FFMPEG_LOCATION env var, system PATH, or local tools folder."""
    configured = _read_env_var("FFMPEG_LOCATION") or _read_env_var("FFMPEG_PATH")
    if configured:
        cfg_path = Path(configured)
        if cfg_path.is_file():
            return str(cfg_path.parent)
        if cfg_path.is_dir():
            return str(cfg_path)

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return str(Path(system_ffmpeg).parent)

    local_tool = BASE_DIR / "tools" / "ffmpeg" / "ffmpeg.exe"
    if local_tool.exists():
        return str(local_tool.parent)

    return None


FFMPEG_LOCATION = _find_ffmpeg()


def _is_youtube_url(url: str) -> bool:
    patterns = [
        r"(?:https?://)?(?:www\.|m\.|music\.)?youtube\.com/watch\?v=[\w-]+",
        r"(?:https?://)?(?:www\.|m\.)?youtube\.com/shorts/[\w-]+",
        r"(?:https?://)?youtu\.be/[\w-]+",
        r"(?:https?://)?(?:www\.|m\.)?youtube\.com/live/[\w-]+",
    ]
    return any(re.match(p, url.strip()) for p in patterns)


def _is_shorts(url: str) -> bool:
    return "shorts" in url.lower()


def get_video_info(url: str) -> dict[str, Any]:
    """Fetch video metadata and available formats."""
    ydl_opts: dict = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
    }
    if FFMPEG_LOCATION:
        ydl_opts["ffmpeg_location"] = FFMPEG_LOCATION
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = info.get("formats", [])

    # Build resolution list — merge video+audio streams
    seen: dict[str, dict] = {}
    for f in formats:
        height = f.get("height")
        if not height:
            continue
        vcodec = f.get("vcodec", "none")
        acodec = f.get("acodec", "none")
        if vcodec == "none":
            continue

        label = f"{height}p"
        fps = f.get("fps") or 0
        if fps and fps > 30:
            label += f"{int(fps)}"

        ext = f.get("ext", "mp4")
        filesize = f.get("filesize") or f.get("filesize_approx") or 0

        if label not in seen or (filesize and filesize > (seen[label].get("filesize") or 0)):
            seen[label] = {
                "label": label,
                "height": height,
                "fps": fps,
                "ext": ext,
                "filesize": filesize,
                "format_id": f.get("format_id"),
                "has_audio": acodec != "none",
            }

    # Sort by height descending
    resolutions = sorted(seen.values(), key=lambda x: x["height"], reverse=True)

    # Deduplicate by height keeping best fps
    best: dict[int, dict] = {}
    for r in resolutions:
        h = r["height"]
        if h not in best:
            best[h] = r
        elif r["fps"] > best[h]["fps"]:
            best[h] = r

    final_resolutions = sorted(best.values(), key=lambda x: x["height"], reverse=True)

    # Add audio-only option
    audio_formats = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") != "none"]
    has_audio_only = bool(audio_formats)

    return {
        "id": info.get("id"),
        "title": info.get("title"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "uploader": info.get("uploader"),
        "view_count": info.get("view_count"),
        "is_shorts": _is_shorts(url),
        "resolutions": final_resolutions,
        "has_audio_only": has_audio_only,
        "url": url,
    }


def _progress_hook(progress_data: dict, job_id: str, jobs: dict):
    status = progress_data.get("status")
    if status == "downloading":
        downloaded = progress_data.get("downloaded_bytes", 0)
        total = progress_data.get("total_bytes") or progress_data.get("total_bytes_estimate") or 0
        speed = progress_data.get("speed") or 0
        eta = progress_data.get("eta") or 0
        pct = (downloaded / total * 100) if total else 0
        jobs[job_id].update({
            "status": "downloading",
            "progress": round(pct, 1),
            "speed": speed,
            "eta": eta,
            "downloaded_bytes": downloaded,
            "total_bytes": total,
        })
    elif status == "finished":
        jobs[job_id]["status"] = "processing"
        jobs[job_id]["progress"] = 99.0


# Global job tracker
_jobs: dict[str, dict] = {}


def get_job(job_id: str) -> dict | None:
    return _jobs.get(job_id)


def list_jobs() -> list[dict]:
    return list(_jobs.values())


async def start_download(url: str, height: int | None, audio_only: bool = False) -> str:
    """Start a download job and return its job_id."""
    job_id = str(uuid.uuid4())[:8]
    _jobs[job_id] = {
        "id": job_id,
        "url": url,
        "status": "pending",
        "progress": 0,
        "filename": None,
        "filepath": None,
        "error": None,
        "height": height,
        "audio_only": audio_only,
    }
    asyncio.create_task(_run_download(job_id, url, height, audio_only))
    return job_id


async def _run_download(job_id: str, url: str, height: int | None, audio_only: bool):
    _jobs[job_id]["status"] = "starting"
    try:
        await asyncio.to_thread(_do_download, job_id, url, height, audio_only)
    except Exception as exc:
        _jobs[job_id]["status"] = "error"
        _jobs[job_id]["error"] = str(exc)


def _do_download(job_id: str, url: str, height: int | None, audio_only: bool):
    out_tmpl = str(DOWNLOAD_DIR / "%(title).80s_%(height)sp_%(id)s.%(ext)s")

    if audio_only:
        fmt = "bestaudio/best"
        postprocessors = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
        out_tmpl = str(DOWNLOAD_DIR / "%(title).80s_audio_%(id)s.%(ext)s")
    elif height:
        # Pick best video at this resolution (merge with best audio if needed)
        fmt = f"bestvideo[height<={height}]+bestaudio/bestvideo[height<={height}]/best[height<={height}]"
        postprocessors = []
    else:
        fmt = "bestvideo+bestaudio/best"
        postprocessors = []

    ydl_opts: dict = {
        "format": fmt,
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "merge_output_format": "mp4",
        "progress_hooks": [lambda d: _progress_hook(d, job_id, _jobs)],
        "postprocessors": postprocessors,
        "socket_timeout": 30,
        "retries": 3,
    }
    if FFMPEG_LOCATION:
        ydl_opts["ffmpeg_location"] = FFMPEG_LOCATION

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filepath = ydl.prepare_filename(info)

    # Find the actual file (may have been merged/converted)
    p = Path(filepath)
    candidates = [
        p,
        p.with_suffix(".mp4"),
        p.with_suffix(".mp3"),
        p.with_suffix(".webm"),
        p.with_suffix(".mkv"),
    ]
    actual = next((c for c in candidates if c.exists()), None)
    if actual is None:
        # Scan downloads dir for most recent downloaded file (ignore hidden files like .gitkeep)
        files = sorted(
            (f for f in DOWNLOAD_DIR.glob("*") if f.is_file() and not f.name.startswith(".")),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        actual = files[0] if files else None

    _jobs[job_id]["status"] = "done"
    _jobs[job_id]["progress"] = 100.0
    _jobs[job_id]["filepath"] = str(actual) if actual else None
    _jobs[job_id]["filename"] = actual.name if actual else None
