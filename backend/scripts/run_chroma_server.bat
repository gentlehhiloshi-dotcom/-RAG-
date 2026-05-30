@echo off
REM 启动 Chroma Server（FastAPI 与 Celery 通过 HttpClient 连接此服务）
cd /d "%~dp0.."

if not exist "data\chroma" mkdir "data\chroma"

echo Chroma Server: http://127.0.0.1:8001
echo Persist dir:   %CD%\data\chroma
echo.
echo 请保持此窗口运行，另开终端启动 API 与 Celery。
echo.

chroma run --path data/chroma --host 127.0.0.1 --port 8001
