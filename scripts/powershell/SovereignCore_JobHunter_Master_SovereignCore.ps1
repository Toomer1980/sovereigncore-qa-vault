param([switch]$HeadlessWatch, [switch]$InstallWatchdogTask)
$RootDir = "C:\Users\toome\Desktop\SovereignCore\JobHunter"
if ($InstallWatchdogTask) {
    $a = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$RootDir\Watchdog-JobHunter.ps1`""
    $t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
    Register-ScheduledTask -TaskName "SovereignCore_JobHunter_Watchdog" -Action $a -Trigger $t -Force | Out-Null
    Write-Host "[OK] Registered Startup Watchdog Task." -ForegroundColor Green
}
if ($HeadlessWatch) { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$RootDir\Watchdog-JobHunter.ps1" }
else { python "$RootDir\bin\jobhunter_core.py" hud }