function Test-SovereignCoreResilience {
     [CmdletBinding()]
     param(
         [string]$OrchestratorPath = "C:\Users\toome\Desktop\SovereignCore\orchestrator.ps1",
         [string]$MMFName = "SovereignCoreTelemetryBuffer",
         [string]$LogPath = "C:\Users\toome\Desktop\SovereignCore\diagnostics_health.log"
     )

     $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

     try {
         # Check for running orchestrator footprint
         $OrchestratorProc = Get-Process -Name powershell -ErrorAction SilentlyContinue |
             Where-Object { $_.MainWindowTitle -match "orchestrator.ps1" -or $_.CommandLine -match "orchestrator.ps1" }

         $MmfActive = $false
         try {
             $TestMMF = [System.IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($MMFName)
             $MmfActive = $true
             $TestMMF.Dispose()
         } catch { $MmfActive = $false }

         Write-Host "====================================================" -ForegroundColor Yellow
         Write-Host "         SOVEREIGNCORE ACTIVE RECOVERY MONITOR       " -ForegroundColor Yellow
         Write-Host "====================================================" -ForegroundColor Yellow
         Write-Host "[$Timestamp] Running tracking pass..." -ForegroundColor Gray

         if ($OrchestratorProc) {
             Write-Host "[+] NOMINAL: Orchestrator detected (PID: $($OrchestratorProc.Id))." -ForegroundColor Green
             $StatusPayload = "[ $Timestamp ] [WATCHDOG] NOMINAL | Process online."
         } else {
             Write-Host "[!] ALARM: Orchestrator thread down. Initializing auto-resurrection..." -ForegroundColor Red
             
             if (Test-Path $OrchestratorPath) {
                 # Spawn clean, detached background worker console running the orchestrator script
                 $SpawnArgs = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Minimized -File `"$OrchestratorPath`""
                 Start-Process -FilePath "powershell.exe" -ArgumentList $SpawnArgs -NoNewWindow:$false
                 
                 Write-Host "[+] SUCCESS: Background process matrix re-allocated cleanly." -ForegroundColor Green
                 $StatusPayload = "[ $Timestamp ] [WATCHDOG] RESURRECTED | Spawned detached process."
             } else {
                 Write-Host "[-] FATAL: Target orchestrator path missing ($OrchestratorPath)." -ForegroundColor DarkRed
                 $StatusPayload = "[ $Timestamp ] [WATCHDOG] FAILED | Script missing."
             }
         }

         # Persist transactional log row
         $Stream = New-Object System.IO.FileStream($LogPath, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::ReadWrite)
         $Writer = New-Object System.IO.StreamWriter($Stream)
         $Writer.WriteLine($StatusPayload)
         $Writer.Close()
         $Stream.Close()
         Write-Host "====================================================" -ForegroundColor Yellow
     } catch {
         Write-Warning "Resilience framework encountered an allocation error: $_"
     }
}

Set-Alias -Name sheal -Value Test-SovereignCoreResilience
