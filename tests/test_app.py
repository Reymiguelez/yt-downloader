"""Automated tests for YT Downloader API and downloader helpers."""
from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from app import downloader
from app.api import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index_returns_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "YT Downloader" in response.text


def test_info_rejects_empty_url():
    response = client.post("/api/info", json={"url": "   "})
    assert response.status_code == 400


def test_info_returns_parsed_metadata():
    fake_info = {
        "id": "abc123",
        "title": "Video Teste",
        "duration": 95,
        "thumbnail": "https://example.com/thumb.jpg",
        "uploader": "Canal Teste",
        "view_count": 1200,
        "formats": [
            {"height": 1080, "vcodec": "avc1", "acodec": "none", "fps": 60, "ext": "mp4", "filesize": 50_000_000, "format_id": "137"},
            {"height": 720, "vcodec": "avc1", "acodec": "mp4a", "fps": 30, "ext": "mp4", "filesize": 20_000_000, "format_id": "22"},
            {"height": None, "vcodec": "none", "acodec": "mp4a", "ext": "m4a", "format_id": "140"},
        ],
    }

    with patch("app.downloader.yt_dlp.YoutubeDL") as mock_ydl:
        mock_ydl.return_value.__enter__.return_value.extract_info.return_value = fake_info
        response = client.post("/api/info", json={"url": "https://www.youtube.com/watch?v=abc123"})

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "abc123"
    assert data["title"] == "Video Teste"
    assert data["is_shorts"] is False
    assert data["has_audio_only"] is True
    assert [r["height"] for r in data["resolutions"]] == [1080, 720]
    assert data["resolutions"][0]["label"] == "1080p60"


def test_youtube_url_helper_and_shorts_detection():
    assert downloader._is_youtube_url("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    assert downloader._is_youtube_url("https://youtube.com/shorts/abc123XYZ")
    assert downloader._is_youtube_url("https://youtu.be/dQw4w9WgXcQ")
    assert not downloader._is_youtube_url("https://example.com/video")
    assert downloader._is_shorts("https://www.youtube.com/shorts/abc123")
    assert not downloader._is_shorts("https://www.youtube.com/watch?v=abc123")


def test_progress_hook_updates_job_state():
    jobs = {"job1": {"status": "starting", "progress": 0}}
    downloader._progress_hook(
        {"status": "downloading", "downloaded_bytes": 500, "total_bytes": 1000, "speed": 250, "eta": 2},
        "job1",
        jobs,
    )
    assert jobs["job1"]["status"] == "downloading"
    assert jobs["job1"]["progress"] == 50.0
    assert jobs["job1"]["speed"] == 250

    downloader._progress_hook({"status": "finished"}, "job1", jobs)
    assert jobs["job1"]["status"] == "processing"
    assert jobs["job1"]["progress"] == 99.0


def test_job_not_found_returns_404():
    response = client.get("/api/jobs/nonexistent")
    assert response.status_code == 404
