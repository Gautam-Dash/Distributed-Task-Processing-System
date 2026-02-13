Param(
    [int]$uvpid,
    [int]$wkpid
)

if ($uvpid) {
    try { Stop-Process -Id $uvpid -Force -ErrorAction Stop; Write-Host "Stopped uvicorn ($uvpid)" }
    catch { Write-Host "uvicorn process $uvpid not found" -ForegroundColor Yellow }
}

if ($wkpid) {
    try { Stop-Process -Id $wkpid -Force -ErrorAction Stop; Write-Host "Stopped worker ($wkpid)" }
    catch { Write-Host "worker process $wkpid not found" -ForegroundColor Yellow }
}
