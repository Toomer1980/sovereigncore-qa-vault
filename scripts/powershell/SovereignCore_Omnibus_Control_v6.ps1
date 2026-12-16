<#
.SYNOPSIS
    SovereignCore Omnibus Apex Control & Self-Heal Deck v6 (9 Daemons + Autonomous Hiring Hub, Pure ASCII / PS 5.1)
#>
[CmdletBinding()]
param(
    [switch]$Headless,
    [switch]$CatalogOnly
)

$ErrorActionPreference = "Continue"

if (-not $Headless -and -not $CatalogOnly) {
    try {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class ConsoleQuickEditFixV6 {
    const uint ENABLE_QUICK_EDIT = 0x0040;
    const int STD_INPUT_HANDLE = -10;
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr GetStdHandle(int nStdHandle);
    [DllImport("kernel32.dll")] static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);
    [DllImport("kernel32.dll")] static extern bool SetConsoleMode(IntPtr hConsoleHandle, uint dwMode);
    public static void Disable() {
        IntPtr h = GetStdHandle(STD_INPUT_HANDLE);
        uint mode;
        if (GetConsoleMode(h, out mode)) { mode &= ~ENABLE_QUICK_EDIT; SetConsoleMode(h, mode); }
    }
}
"@ -ErrorAction SilentlyContinue
        [ConsoleQuickEditFixV6]::Disable()
    } catch {}
}

$CoreRoot    = if (Test-Path "C:\Users\toome\OneDrive\Desktop\SovereignCore") { "C:\Users\toome\OneDrive\Desktop\SovereignCore" } else { "C:\Users\toome\Desktop\SovereignCore" }
$AltCoreRoot = "C:\Users\toome\Desktop\SovereignCore"
$LocalAIRoot = "C:\Users\toome\LocalAI_Core"
$GitRoot     = "C:\Users\toome\GitHub_Portfolio"
$VaultRoot   = "C:\SovereignCore_Vault"
$LogDir      = Join-Path $VaultRoot "logs"
$MasterLog   = Join-Path $LogDir "omnibus_v6.log"
$CatalogTxt  = Join-Path $LogDir "master_program_catalog.txt"
$ApexPy      = Join-Path $VaultRoot "bin\apex_audit_and_sync.py"
$ForgePy     = Join-Path $VaultRoot "bin\apex_resume_forge_v11.py"
$HiringPy    = Join-Path $VaultRoot "bin\hiring_orchestrator.py"
$UnattPy     = Join-Path $CoreRoot "modules\unattended_jan22_readiness_audit.py"
$TunnelUrlF  = Join-Path $LogDir "live_tunnel_url.txt"
$StateJson   = Join-Path $CoreRoot "sovereign_state.json"

New-Item -ItemType Directory -Force -Path $VaultRoot, $LogDir | Out-Null

function Write-Utf8NoBom {
    param([string]$Path, [string]$Text)
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($Path, $Text, $utf8)
}

function Log-Omni {
    param([string]$Msg, [string]$Level = "INFO")
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Msg"
    Add-Content -Path $MasterLog -Value $line -ErrorAction SilentlyContinue
}

$createdNew = $false
$Mutex = New-Object System.Threading.Mutex($true, "Global\SovereignCore_Omnibus_Control_v6", [ref]$createdNew)
if (-not $createdNew -and -not $CatalogOnly) {
    Write-Host "[INFO] SovereignCore Omnibus v6 is already active. Exiting duplicate instance." -ForegroundColor Yellow
    Start-Sleep -Seconds 2
    exit 0
}

function Get-AvailRamMB {
    try { return [math]::Round((Get-Counter '\Memory\Available MBytes' -ErrorAction Stop).CounterSamples[0].CookedValue, 0) }
    catch {
        try { return [math]::Round((Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory / 1024, 0) }
        catch { return 1024 }
    }
}

function Test-LocalPort {
    param([int]$Port)
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $ar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(450, $false)
        if ($ok -and $tcp.Connected) { $tcp.Close(); return $true }
        $tcp.Close(); return $false
    } catch { return $false }
}

function Test-ProcessByCmdLine {
    param([string]$Needle)
    try {
        $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine -like "*$Needle*" }
        return ($null -ne $procs -and @($procs).Count -gt 0)
    } catch { return $false }
}

function Find-FirstExisting {
    param([string[]]$Candidates)
    foreach ($c in $Candidates) { if ($c -and (Test-Path $c)) { return $c } }
    return $null
}

$PyExe = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $PyExe) { $PyExe = "python.exe" }

$FlaskPath      = Find-FirstExisting @("$CoreRoot\flask_server.py", "$AltCoreRoot\flask_server.py")
$DaemonPy       = Find-FirstExisting @("$CoreRoot\sovereign_daemon.py", "$AltCoreRoot\sovereign_daemon.py")
$TunnelWatchPs1 = Find-FirstExisting @("$CoreRoot\watch_cloudflare_tunnel.ps1", "$AltCoreRoot\watch_cloudflare_tunnel.ps1")
$CoreWatchPy    = Find-FirstExisting @("$CoreRoot\watchdog.py", "$AltCoreRoot\watchdog.py")
$JobWatchPs1    = Find-FirstExisting @("$AltCoreRoot\JobHunter\Watchdog-JobHunter.ps1", "$CoreRoot\JobHunter\Watchdog-JobHunter.ps1")
$JobHudPy       = Find-FirstExisting @("$AltCoreRoot\JobHunter\bin\jobhunter_core.py", "$CoreRoot\JobHunter\bin\jobhunter_core.py")
$GitDaemonPs1   = Find-FirstExisting @("$GitRoot\automation\02_SovereignGit_SelfHeal_Daemon_v3.ps1")
$RamCleanPy     = Find-FirstExisting @("$CoreRoot\modules\cleanup_ram_and_dupes.py", "$AltCoreRoot\modules\cleanup_ram_and_dupes.py")
$RevSwarmPs1    = Find-FirstExisting @("$CoreRoot\Deploy_Autonomous_Revenue_Swarm.ps1", "$AltCoreRoot\Deploy_Autonomous_Revenue_Swarm.ps1")
$YtUploaderPy   = Find-FirstExisting @("$CoreRoot\modules\daily_viral_short_uploader.py", "$AltCoreRoot\modules\daily_viral_short_uploader.py")

$RestartHistory = @{}
$LastRamSweep   = (Get-Date).AddMinutes(-60)
$LastDbAudit    = (Get-Date).AddHours(-12)

function Can-Restart {
    param([string]$Key)
    $now = Get-Date
    if (-not $RestartHistory.ContainsKey($Key)) { $RestartHistory[$Key] = New-Object System.Collections.Generic.List[datetime] }
    $recent = $RestartHistory[$Key] | Where-Object { ($now - $_).TotalMinutes -lt 10 }
    $RestartHistory[$Key] = New-Object System.Collections.Generic.List[datetime]
    foreach ($t in $recent) { $RestartHistory[$Key].Add($t) }
    if ($RestartHistory[$Key].Count -ge 3) { return $false }
    $RestartHistory[$Key].Add($now)
    return $true
}

function Start-LoggedDaemon {
    param([string]$FilePath, [string]$ArgumentList, [string]$WorkingDirectory, [string]$LogPrefix)
    $outLog = Join-Path $LogDir "${LogPrefix}_stdout.log"
    $errLog = Join-Path $LogDir "${LogPrefix}_stderr.log"
    Start-Process -FilePath $FilePath -ArgumentList $ArgumentList -WorkingDirectory $WorkingDirectory -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog
}

function Invoke-SelfHealPass {
    $availRam = Get-AvailRamMB

    if ($availRam -lt 550 -and $RamCleanPy -and ((Get-Date) - $script:LastRamSweep).TotalMinutes -ge 15) {
        $script:LastRamSweep = Get-Date
        Log-Omni "Low Available RAM ($availRam MB). Running cleanup_ram_and_dupes.py..." "WARN"
        Start-Process -FilePath $PyExe -ArgumentList "`"$RamCleanPy`"" -WorkingDirectory (Split-Path -Parent $RamCleanPy) -WindowStyle Hidden
        Start-Sleep -Seconds 3
        $availRam = Get-AvailRamMB
    }

    if ((Test-Path $ApexPy) -and ((Get-Date) - $script:LastDbAudit).TotalHours -ge 6) {
        $script:LastDbAudit = Get-Date
        Start-Process -FilePath $PyExe -ArgumentList "`"$ApexPy`" `"$CoreRoot`" `"$VaultRoot`"" -WindowStyle Hidden
    }

    $st = [ordered]@{
        timestamp_est = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        avail_ram_mb  = $availRam
        ollama        = "OFFLINE"
        core_watchdog = "NOT_FOUND"
        hiring_orch   = "NOT_FOUND"
        flask_hud     = "NOT_FOUND"
        daemon_8000   = "NOT_FOUND"
        cloudflare_wd = "NOT_FOUND"
        jobhunter_wd  = "NOT_FOUND"
        github_task   = "NOT_REGISTERED"
        autoboot_task = "NOT_REGISTERED"
        tunnel_url    = ""
    }

    if (Test-LocalPort -Port 11434) { $st.ollama = "ONLINE" }
    elseif ($availRam -lt 900) { $st.ollama = "RAM_LOW (${availRam}MB)" }
    else {
        $oExe = Get-Command ollama -ErrorAction SilentlyContinue
        if ($oExe -and (Can-Restart "ollama")) {
            Start-Process -FilePath $oExe.Source -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $st.ollama = if (Test-LocalPort -Port 11434) { "HEALED" } else { "STARTING" }
        } else { $st.ollama = "CRASH_GUARD" }
    }

    if ($CoreWatchPy) {
        if (Test-ProcessByCmdLine -Needle "watchdog.py") { $st.core_watchdog = "ONLINE" }
        elseif ($availRam -lt 250) { $st.core_watchdog = "RAM_LOW" }
        elseif (Can-Restart "core_watchdog") {
            Start-LoggedDaemon -FilePath $PyExe -ArgumentList "`"$CoreWatchPy`" --quiet" -WorkingDirectory (Split-Path -Parent $CoreWatchPy) -LogPrefix "watchdog_py"
            Start-Sleep -Seconds 2
            $st.core_watchdog = if (Test-ProcessByCmdLine -Needle "watchdog.py") { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.core_watchdog = "CRASH_GUARD" }
    }

    if (Test-Path $HiringPy) {
        if (Test-ProcessByCmdLine -Needle "hiring_orchestrator.py") { $st.hiring_orch = "ONLINE" }
        elseif ($availRam -lt 250) { $st.hiring_orch = "RAM_LOW" }
        elseif (Can-Restart "hiring_orch") {
            Start-LoggedDaemon -FilePath $PyExe -ArgumentList "`"$HiringPy`" --quiet" -WorkingDirectory (Split-Path -Parent $HiringPy) -LogPrefix "hiring_orch"
            Start-Sleep -Seconds 2
            $st.hiring_orch = if (Test-ProcessByCmdLine -Needle "hiring_orchestrator.py") { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.hiring_orch = "CRASH_GUARD" }
    }

    if ($FlaskPath) {
        if (Test-LocalPort -Port 5000) { $st.flask_hud = "ONLINE" }
        elseif ($availRam -lt 250) { $st.flask_hud = "RAM_LOW" }
        elseif (Can-Restart "flask_hud") {
            Start-LoggedDaemon -FilePath $PyExe -ArgumentList "`"$FlaskPath`"" -WorkingDirectory (Split-Path -Parent $FlaskPath) -LogPrefix "flask_hud"
            Start-Sleep -Seconds 2
            $st.flask_hud = if (Test-LocalPort -Port 5000) { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.flask_hud = "CRASH_GUARD" }
    }

    if ($DaemonPy) {
        if (Test-LocalPort -Port 8000) { $st.daemon_8000 = "ONLINE" }
        elseif ($availRam -lt 450) { $st.daemon_8000 = "RAM_LOW" }
        elseif (Can-Restart "daemon_8000") {
            Start-LoggedDaemon -FilePath $PyExe -ArgumentList "`"$DaemonPy`"" -WorkingDirectory (Split-Path -Parent $DaemonPy) -LogPrefix "sovereign_daemon"
            Start-Sleep -Seconds 3
            $st.daemon_8000 = if (Test-LocalPort -Port 8000) { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.daemon_8000 = "CRASH_GUARD" }
    }

    if ($TunnelWatchPs1) {
        $tName = Split-Path -Leaf $TunnelWatchPs1
        if (Test-ProcessByCmdLine -Needle $tName) { $st.cloudflare_wd = "ONLINE" }
        elseif ($availRam -lt 300) { $st.cloudflare_wd = "RAM_LOW" }
        elseif (Can-Restart "cloudflare_wd") {
            Start-LoggedDaemon -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$TunnelWatchPs1`"" -WorkingDirectory (Split-Path -Parent $TunnelWatchPs1) -LogPrefix "cloudflare_wd"
            Start-Sleep -Seconds 2
            $st.cloudflare_wd = if (Test-ProcessByCmdLine -Needle $tName) { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.cloudflare_wd = "CRASH_GUARD" }
    }
    if (Test-Path $TunnelUrlF) { $st.tunnel_url = (Get-Content $TunnelUrlF -Raw -ErrorAction SilentlyContinue).Trim() }

    if ($JobWatchPs1) {
        if (Test-ProcessByCmdLine -Needle "Watchdog-JobHunter.ps1") { $st.jobhunter_wd = "ONLINE" }
        elseif ($availRam -lt 300) { $st.jobhunter_wd = "RAM_LOW" }
        elseif (Can-Restart "jobhunter_wd") {
            Start-LoggedDaemon -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$JobWatchPs1`"" -WorkingDirectory (Split-Path -Parent $JobWatchPs1) -LogPrefix "jobhunter_wd"
            Start-Sleep -Seconds 2
            $st.jobhunter_wd = if (Test-ProcessByCmdLine -Needle "Watchdog-JobHunter.ps1") { "HEALED" } else { "CHECK_ERR_LOG" }
        } else { $st.jobhunter_wd = "CRASH_GUARD" }
    }

    $ghTask = Get-ScheduledTask -TaskName "SovereignCore_GitHub_SelfHeal" -ErrorAction SilentlyContinue
    if ($ghTask) { $st.github_task = $ghTask.State.ToString().ToUpper() }

    $abTask = Get-ScheduledTask -TaskName "SovereignCore_Master_AutoBoot" -ErrorAction SilentlyContinue
    if ($abTask) { $st.autoboot_task = $abTask.State.ToString().ToUpper() }

    try {
        $doc = if (Test-Path $StateJson) { Get-Content $StateJson -Raw | ConvertFrom-Json } else { [PSCustomObject]@{} }
        $doc | Add-Member -MemberType NoteProperty -Name "omnibus_v6" -Value ([PSCustomObject]$st) -Force
        Write-Utf8NoBom -Path $StateJson -Text ($doc | ConvertTo-Json -Depth 6)
    } catch {}
    return $st
}

if ($Headless) {
    while ($true) { $null = Invoke-SelfHealPass; Start-Sleep -Seconds 60 }
} else {
    while ($true) {
        $st = Invoke-SelfHealPass
        Clear-Host
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  SOVEREIGNCORE :: OMNIBUS APEX CONTROL & HIRING DECK v6 (9/9 SELF-HEAL)" -ForegroundColor Cyan
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  Live Root: $CoreRoot | Vault: $VaultRoot" -ForegroundColor Gray
        Write-Host "  Time: $($st.timestamp_est) EST | Avail RAM: $($st.avail_ram_mb) MB | Cloud: sovereigncore-gateway.onrender.com" -ForegroundColor Gray
        if ($st.tunnel_url) { Write-Host "  Live HTTPS Tunnel: $($st.tunnel_url)" -ForegroundColor Cyan }
        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray

        $rows = @(
            @("Ollama Local LLM (11434)",         $st.ollama),
            @("SovereignCore watchdog.py",        $st.core_watchdog),
            @("Autonomous Hiring Orchestrator",   $st.hiring_orch),
            @("Self-Aware Web Command Hub (5000)",$st.flask_hud),
            @("Sovereign Daemon Server (8000)",   $st.daemon_8000),
            @("Cloudflare HTTP/2 Watchdog",       $st.cloudflare_wd),
            @("JobHunter 24/7 Inbox Watchdog",    $st.jobhunter_wd),
            @("GitHub Self-Heal Task (4h)",       $st.github_task),
            @("Boot Auto-Launch Task",            $st.autoboot_task)
        )
        foreach ($r in $rows) {
            $col = switch -Wildcard ($r[1]) {
                "ONLINE*"   { "Green" }
                "READY*"    { "Green" }
                "RUNNING*"  { "Green" }
                "HEALED*"   { "Yellow" }
                "STARTING*" { "Yellow" }
                "NOT_*"     { "DarkGray" }
                default     { "Red" }
            }
            Write-Host ("  {0,-35} : {1}" -f $r[0], $r[1]) -ForegroundColor $col
        }

        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "  [W] Open Web Command Hub (:5000)  [H] Rebuild 11 v11 Resumes + Cycle" -ForegroundColor Yellow
        Write-Host "  [5] Open JobHunter CLI HUD        [U] Jan 22 60-Day Unattended Audit" -ForegroundColor White
        Write-Host "  [2] Revenue & B2B Wave            [3] YouTube 4D Shorts Uploader" -ForegroundColor White
        Write-Host "  [4] SQLite Audit + DR Vault       [6] Clean-Sync 7 GitHub Repos" -ForegroundColor White
        Write-Host "  [R] Reset & Heal All              [E] Logs   [D] Ready Queue   [Q] Exit" -ForegroundColor Gray
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  QuickEdit Lock DISABLED | Auto-healing 9 services every 60s..." -ForegroundColor DarkCyan

        $deadline = (Get-Date).AddSeconds(60)
        while ((Get-Date) -lt $deadline) {
            if ([Console]::KeyAvailable) {
                $k = [Console]::ReadKey($true).KeyChar.ToString().ToUpper()
                switch ($k) {
                    "R" { $RestartHistory.Clear(); break }
                    "W" { Start-Process "http://127.0.0.1:5000" }
                    "H" { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$ForgePy'; python '$HiringPy' --once --dispatch`"" }
                    "U" { if (Test-Path $UnattPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$UnattPy'`"" } }
                    "2" { if ($RevSwarmPs1) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$RevSwarmPs1`"" } }
                    "3" { if ($YtUploaderPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $YtUploaderPy)'; python '$YtUploaderPy'`"" } }
                    "4" { if (Test-Path $ApexPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$ApexPy' '$CoreRoot' '$VaultRoot'`"" } }
                    "5" { if ($JobHudPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$JobHudPy' hud`"" } }
                    "6" { if ($GitDaemonPs1) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$GitDaemonPs1`" -RunOnce" } }
                    "D" { $rq = Join-Path $CoreRoot "deliverables\ready_to_send_today.txt"; if (Test-Path $rq) { Start-Process notepad.exe -ArgumentList "`"$rq`"" } }
                    "E" { Start-Process explorer.exe -ArgumentList "`"$LogDir`"" }
                    "Q" { $Mutex.ReleaseMutex(); exit 0 }
                }
                if ($k -eq "R") { break }
            }
            Start-Sleep -Milliseconds 250
        }
    }
}
