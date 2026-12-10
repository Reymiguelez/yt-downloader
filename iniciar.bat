@echo off
title YT Downloader
cd /d "%~dp0"
echo Iniciando YT Downloader...
echo Acesse no navegador: http://localhost:8765
start http://localhost:8765
python main.py
pause
