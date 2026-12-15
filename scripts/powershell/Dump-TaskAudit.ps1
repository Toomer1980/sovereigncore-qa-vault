$rows = @()
Get-ScheduledTask -TaskName "SovereignCore_*" -ErrorAction SilentlyContinue | ForEach-Object {
    if ([string]$_.State -eq "Disabled") { return }
    $i = Get-ScheduledTaskInfo -TaskName $_.TaskName -ErrorAction SilentlyContinue
    $a = $_.Actions | Select-Object -First 1
    $exe = if ($a) { [string]$a.Execute } else { "" }
    $rows += [PSCustomObject]@{
        TaskName = $_.TaskName
        State    = [string]$_.State
        LastCode = if ($i) { [int64]$i.LastTaskResult } else { -1 }
        Exe      = $exe
        NextRun  = if ($i -and $i.NextRunTime) { $i.NextRunTime.ToString("MM-dd HH:mm") } else { "OnBoot/Event" }
    }
}
$rows | Sort-Object TaskName | ConvertTo-Json -Depth 3 | Set-Content -Path "C:\Users\toome\OneDrive\Desktop\SovereignCore\reports\all_tasks_audit.json" -Encoding UTF8
