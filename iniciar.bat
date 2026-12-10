@echo off
title YT Downloader
cd /d "%~dp0"
echo Starting YT Downloader...
echo Open in your browser: http://localhost:8765
start http://localhost:8765
python main.py
pause
