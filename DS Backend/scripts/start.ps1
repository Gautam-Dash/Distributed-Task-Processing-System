Param(
    [int]$Port = 8000
)

$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
Push-Location $root

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtualenv not found. Run 'pip install -r requirements.txt' or create .venv first." -ForegroundColor Yellow
}

# Start Uvicorn (API)
$uvicornCmd = "& .\\.venv\\Scripts\\python.exe -m uvicorn src.app.main:app --reload --host 127.0.0.1 --port $Port"
$uv = Start-Process -FilePath powershell -ArgumentList "-NoProfile -WindowStyle Hidden -Command $uvicornCmd" -PassThru

# Start worker
$workerCmd = "& .\\.venv\\Scripts\\python.exe -m src.app.worker"
$wk = Start-Process -FilePath powershell -ArgumentList "-NoProfile -WindowStyle Hidden -Command $workerCmd" -PassThru

Write-Host "Started uvicorn PID $($uv.Id) and worker PID $($wk.Id)"
Write-Host "To stop: .\scripts\stop.ps1 -uvpid $($uv.Id) -wkpid $($wk.Id)"

Pop-Location
