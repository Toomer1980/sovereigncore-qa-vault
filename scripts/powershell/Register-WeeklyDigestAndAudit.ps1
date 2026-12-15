$act = New-ScheduledTaskAction -Execute "C:\Users\toome\AppData\Local\Programs\Python\Python311\pythonw.exe" -Argument '"C:\Users\toome\OneDrive\Desktop\SovereignCore\modules\weekly_health_digest_443.py"' -WorkingDirectory "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$trg = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At "08:00AM"
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -WakeToRun -StartWhenAvailable
Register-ScheduledTask -TaskName "SovereignCore_WeeklyHealthDigest_Sun8AM" -Action $act -Trigger $trg -Settings $set -Force | Out-Null
Write-Host "[PASS] Registered SovereignCore_WeeklyHealthDigest_Sun8AM (Full pythonw.exe + WakeToRun)"
$names = @("SovereignCore_DailyOutreachDispatch","SovereignCore_B2B_Followup_Daily","SovereignCore_OnBoot_Bootstrap","SovereignCore_WeeklyHealthDigest_Sun8AM")
foreach ($n in $names) {
    $t = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
    if (-not $t) { Write-Host ("  [MISS] " + $n); continue }
    $i = Get-ScheduledTaskInfo -TaskName $n -ErrorAction SilentlyContinue
    $a = $t.Actions | Select-Object -First 1
    $nr = if ($i -and $i.NextRunTime) { $i.NextRunTime.ToString("yyyy-MM-dd HH:mm") } else { "OnBoot/Trigger" }
    Write-Host ("  [TASK] " + $n + " | State=" + $t.State + " | Next=" + $nr + " | Exe=" + $a.Execute)
}
