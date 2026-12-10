# YT Downloader

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?style=flat-square&logo=fastapi&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-Powered-FF0000?style=flat-square&logo=youtube&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)

A lightweight, modern web application to download **YouTube videos (16:9)** and **YouTube Shorts (9:16)** in all available resolutions or extract **MP3 audio**, with real-time progress tracking.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture & Flow](#architecture--flow)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Running](#installation--running)
- [How to Use](#how-to-use)
- [API Reference](#api-reference)
- [Testing](#testing)
- [License & Legal Notice](#license--legal-notice)

---

## Overview

**YT Downloader** combines an asynchronous **FastAPI** backend with the **`yt-dlp`** extraction engine and **FFmpeg** post-processing, serving a clean **Single Page Application (SPA)** dark-mode web UI with zero external frontend frameworks or build steps.

When you paste a YouTube video or Shorts URL, the application fetches all available video and audio streams, groups resolutions (including high-frame-rate formats such as `1080p60`), runs downloads asynchronously via background jobs, and lets you save or remove the final file straight from your browser.

---

## Features

- **Full YouTube support**: standard landscape videos (`16:9`), YouTube Shorts (`9:16`), live streams, and short links (`youtu.be`).
- **All available resolutions**: lists every quality available for a video (from `144p` up to `4K`/`8K`, including `60fps`), with estimated file sizes.
- **Automatic best quality**: one-click option to fetch and merge the best video and audio streams into `.mp4`.
- **MP3 audio extraction**: extracts and converts audio-only streams to `MP3` at `192 kbps`.
- **Real-time progress tracking**: displays completion percentage, download speed, ETA, and transferred bytes via polling.
- **Concurrent downloads**: in-memory async job queue supporting multiple simultaneous downloads.
- **Responsive dark-mode UI**: YouTube-inspired dark interface with toast notifications, format badges (Shorts vs. 16:9), and completed file management.
- **One-click Windows launcher**: includes `iniciar.bat` to start the server and automatically open the web UI in your browser.

---

## Architecture & Flow

```mermaid
flowchart LR
    User["Browser (HTML/JS SPA)"] -->|"POST /api/info"| API["FastAPI (app/api.py)"]
    API -->|"Thread Pool"| YDL["yt-dlp (app/downloader.py)"]
    User -->|"POST /api/download"| API
    API -->|"asyncio.create_task"| Job["In-Memory Job (_jobs)"]
    Job -->|"Download + Progress Hook"| YDL
    YDL -->|"Merge video/audio or extract MP3"| FFmpeg["FFmpeg"]
    FFmpeg -->|"Write output file"| Disk[("downloads/")]
    User -->|"Polling GET /api/jobs/{id}"| API
    User -->|"GET /api/file/{id}"| API
    API -->|"FileResponse"| Disk
```

### Module Breakdown

| Layer | File | Responsibility |
| :--- | :--- | :--- |
| **Entry Point** | [`main.py`](main.py) | Starts the `uvicorn` server on port `8765`. |
| **HTTP API** | [`app/api.py`](app/api.py) | Exposes REST endpoints, serves the static SPA, and streams/deletes downloaded files. |
| **Download Service** | [`app/downloader.py`](app/downloader.py) | Wraps `yt_dlp`, locates FFmpeg, manages `_jobs`, and updates progress hooks. |
| **Frontend** | [`app/static/index.html`](app/static/index.html) | Self-contained SPA (HTML + CSS + Vanilla JS) with state management and job polling. |

---

## Project Structure

```text
yt-downloader/
├── app/
│   ├── __init__.py          # Package initialization
│   ├── api.py               # FastAPI routes and file serving
│   ├── downloader.py        # yt-dlp integration, FFmpeg lookup, and job queue
│   └── static/
│       └── index.html       # Dark-mode SPA frontend
├── downloads/
│   └── .gitkeep             # Output directory for downloaded video/audio files
├── tests/
│   └── test_app.py          # Automated tests for API routes and helpers
├── .env.example             # Sample environment configuration (FFMPEG_LOCATION)
├── .gitignore               # Ignores downloaded media, Python cache, and .env
├── iniciar.bat              # Windows launcher script (starts server + opens browser)
├── LICENSE                  # MIT License
├── main.py                  # Server entry point (port 8765)
├── pyproject.toml           # Pytest configuration
├── README.md                # Project documentation
└── requirements.txt         # Python dependencies
```

---

## Prerequisites

1. **Python 3.10 or higher**
2. **FFmpeg** (required to merge separate video + audio streams above 720p and to convert audio to MP3)

### Installing FFmpeg

- **Windows (winget)**:
  ```powershell
  winget install Gyan.FFmpeg
  ```
- **Windows (Chocolatey)**:
  ```powershell
  choco install ffmpeg
  ```
- **Linux (Ubuntu/Debian)**:
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
- **macOS (Homebrew)**:
  ```bash
  brew install ffmpeg
  ```

> **Tip:** If `ffmpeg` is not on your system `PATH`, copy `.env.example` to `.env` and set `FFMPEG_LOCATION`:
> ```env
> FFMPEG_LOCATION=C:\path\to\ffmpeg\bin
> ```

---

## Installation & Running

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Reymiguelez/yt-downloader.git
   cd yt-downloader
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Linux / macOS
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the server:**
   ```bash
   python main.py
   ```
   *(On Windows, you can also double-click `iniciar.bat` to start the server and open your browser automatically.)*

5. **Open in your browser:**
   ```text
   http://localhost:8765
   ```

---

## How to Use

1. Paste a YouTube link (standard video, Short, or `youtu.be`) into the search bar and click **Search**.
2. Review the fetched metadata (thumbnail, title, channel, duration, view count, and **Shorts** / **16:9 Video** badge).
3. Pick a resolution (`Best Quality`, `1080p60`, `720p`, ..., or **Audio Only MP3**).
4. Click **Download video** and watch real-time progress in the **Downloads** card.
5. Once status reaches **Completed**, click **Save file** to download it or **Remove** to delete it from the server.

---

## API Reference

The backend can also be used directly via HTTP (interactive OpenAPI docs are available at `http://localhost:8765/docs`):

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the web UI (`index.html`). |
| `GET` | `/api/health` | Health check (`{"status": "ok"}`). |
| `POST` | `/api/info` | Accepts `{"url": "..."}` and returns video metadata and available resolutions. |
| `POST` | `/api/download` | Starts an async download job and returns `{"job_id": "..."}`. |
| `GET` | `/api/jobs` | Lists all jobs in the current session. |
| `GET` | `/api/jobs/{job_id}` | Returns status, progress (`%`), speed, ETA, and error details for a job. |
| `GET` | `/api/file/{job_id}` | Streams the downloaded file once the job status is `done`. |
| `DELETE` | `/api/file/{job_id}` | Deletes the downloaded file from disk and marks the job as `deleted`. |

### Example: Fetch video metadata

```bash
curl -X POST http://localhost:8765/api/info \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"}'
```

### Example: Start a 1080p download

```bash
curl -X POST http://localhost:8765/api/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "height": 1080, "audio_only": false}'
```

---

## Testing

To run the unit test suite (uses a mocked `yt-dlp` client, no network required):

```bash
pip install pytest httpx
pytest -v
```

---

## License & Legal Notice

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

> **Disclaimer:** Use this tool only to download content you own, have permission to download, or that is licensed for downloading, in accordance with the platform's Terms of Service.
