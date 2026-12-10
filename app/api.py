"""FastAPI backend for YouTube downloader."""
from __future__ import annotations

import asyncio
from pathlib import Path

import aiofiles
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import downloader

app = FastAPI(title="YT Downloader", version="1.0.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

DOWNLOAD_DIR = downloader.DOWNLOAD_DIR


# ─── Models ───────────────────────────────────────────────────────────────────

class InfoRequest(BaseModel):
    url: str


class DownloadRequest(BaseModel):
    url: str
    height: int | None = None   # None = best quality
    audio_only: bool = False


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = STATIC_DIR / "index.html"
    async with aiofiles.open(html_path, encoding="utf-8") as f:
        return await f.read()


@app.post("/api/info")
async def get_info(req: InfoRequest):
    url = req.url.strip()
    if not url:
        raise HTTPException(400, "URL não informada.")
    try:
        info = await _run_in_thread(downloader.get_video_info, url)
    except Exception as exc:
        raise HTTPException(422, f"Não foi possível obter informações: {exc}") from exc
    return info


@app.post("/api/download")
async def start_download(req: DownloadRequest):
    url = req.url.strip()
    if not url:
        raise HTTPException(400, "URL não informada.")
    job_id = await downloader.start_download(url, req.height, req.audio_only)
    return {"job_id": job_id}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = downloader.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job não encontrado.")
    return job


@app.get("/api/jobs")
def list_jobs():
    return downloader.list_jobs()


@app.get("/api/file/{job_id}")
def download_file(job_id: str):
    job = downloader.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Job não encontrado.")
    if job["status"] != "done":
        raise HTTPException(409, "Download ainda não concluído.")
    filepath = job.get("filepath")
    if not filepath or not Path(filepath).exists():
        raise HTTPException(404, "Arquivo não encontrado no servidor.")
    return FileResponse(
        path=filepath,
        filename=job["filename"],
        media_type="application/octet-stream",
    )


@app.delete("/api/file/{job_id}")
def delete_file(job_id: str):
    job = downloader.get_job(job_id)
    if job and job.get("filepath"):
        try:
            Path(job["filepath"]).unlink(missing_ok=True)
        except OSError:
            pass
        job["filepath"] = None
        job["status"] = "deleted"
    return {"ok": True}


# ─── Helper ───────────────────────────────────────────────────────────────────


async def _run_in_thread(fn, *args):
    return await asyncio.to_thread(fn, *args)
