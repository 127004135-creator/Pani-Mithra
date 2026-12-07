# Starts both the Pani Mitra FastAPI backend (port 8000) and Vite frontend (port 5173)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000"
Start-Process pwsh -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm.cmd run dev"
Write-Host "Pani Mitra backend starting on http://127.0.0.1:8000 and frontend on http://localhost:5173"
