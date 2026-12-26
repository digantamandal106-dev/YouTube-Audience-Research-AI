# Start both FastAPI backend (port 8000) and React Vite frontend (port 5173)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-Command", "cd '$root'; .\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000"

Write-Host "Starting Vite frontend on http://localhost:5173 ..." -ForegroundColor Green
Set-Location (Join-Path $root "frontend")
npm run dev
