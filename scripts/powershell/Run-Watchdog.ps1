$EnginePath = "$HOME\MONDAY_Master_Engine\Start-Monday.ps1"
while ($true) {
    try {
        Write-Host "[+] Launching M.O.N.D.A.Y. Engine..." -ForegroundColor Green
        powershell.exe -NoProfile -ExecutionPolicy Bypass -File $EnginePath
    }
    catch {
        Write-Host "[!] Engine terminated. Restarting..." -ForegroundColor Red
        Start-Sleep -Seconds 3
    }
}
