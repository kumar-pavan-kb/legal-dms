@echo off
setlocal
cd /d "%~dp0"
echo [1/3] Starting Docker services (PostgreSQL, Redis, SeaweedFS)...
docker compose up -d
if errorlevel 1 (
    echo ERROR: Docker Desktop is not running. Start Docker Desktop and try again.
    pause
    exit /b 1
)
echo [2/3] Starting Legal-DMS backend API...
powershell -NoProfile -Command "if (-not (Test-NetConnection -ComputerName 127.0.0.1 -Port 8000 -InformationLevel Quiet)) { Start-Process -FilePath '%~dp0backend\.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory '%~dp0backend' -WindowStyle Hidden }"
echo Waiting for API health check...
powershell -NoProfile -Command "for ($i=0; $i -lt 20; $i++) { try { $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Milliseconds 750 }; exit 1"
if errorlevel 1 (
    echo ERROR: Backend API did not respond on port 8000.
    pause
    exit /b 1
)
echo [3/3] Launching Legal-DMS Desktop Client...
start "" "%~dp0desktop\dist\LegalDMS\LegalDMS.exe"
