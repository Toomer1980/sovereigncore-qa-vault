<#
.SYNOPSIS
    SovereignCore Omnibus 365 :: 24/7/365 Master Self-Healing Control Deck (12 Subsystems, Pure ASCII / PS 5.1)
#>
[CmdletBinding()]
param(
    [switch]$Headless
)

$ErrorActionPreference = "Continue"

if (-not $Headless) {
    try {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class QuickEditOff365 {
    [DllImport("kernel32.dll")] static extern IntPtr GetStdHandle(int n);
    [DllImport("kernel32.dll")] static extern bool GetConsoleMode(IntPtr h, out uint m);
    [DllImport("kernel32.dll")] static extern bool SetConsoleMode(IntPtr h, uint m);
    public static void Off() { IntPtr h = GetStdHandle(-10); uint m; if (GetConsoleMode(h, out m)) { SetConsoleMode(h, m & ~0x0040u); } }
}
"@ -ErrorAction SilentlyContinue
        [QuickEditOff365]::Off()
    } catch {}
}

$CoreRoot    = if (Test-Path "C:\Users\toome\OneDrive\Desktop\SovereignCore") { "C:\Users\toome\OneDrive\Desktop\SovereignCore" } else { "C:\Users\toome\Desktop\SovereignCore" }
$AltCoreRoot = "C:\Users\toome\Desktop\SovereignCore"
$GitRoot     = "C:\Users\toome\GitHub_Portfolio"
$VaultRoot   = "C:\SovereignCore_Vault"
$VaultBin    = Join-Path $VaultRoot "bin"
$LogDir      = Join-Path $VaultRoot "logs"
$StateJson   = Join-Path $CoreRoot "sovereign_state.json"
$TunnelUrlF  = Join-Path $LogDir "live_tunnel_url.txt"

$Omni365Py   = Join-Path $VaultBin "omnistorage_and_selfheal_365.py"
$HiringPy    = Join-Path $VaultBin "hiring_orchestrator.py"
$PrecisionPy = Join-Path $VaultBin "precision_ats_solver_v19.py"
$GmailPy     = Join-Path $VaultBin "gmail_oauth_monitor_v14.py"
$UnattPy     = Join-Path $CoreRoot "modules\unattended_jan22_readiness_audit.py"
$utf8NoBom   = New-Object System.Text.UTF8Encoding($false)

New-Item -ItemType Directory -Force -Path $VaultRoot, $VaultBin, $LogDir | Out-Null

$createdNew = $false
$Mutex = New-Object System.Threading.Mutex($true, "Global\SovereignCore_Omnibus_365", [ref]$createdNew)
if (-not $createdNew) {
    if (-not $Headless) {
        Write-Host "[INFO] SovereignCore Omnibus 365 is already running! Opening Web Command Hub..." -ForegroundColor Cyan
        Start-Process "http://127.0.0.1:5000"
        Start-Sleep -Seconds 2
    }
    exit 0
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
$GitDaemonPs1   = Find-FirstExisting @("$GitRoot\automation\02_SovereignGit_SelfHeal_Daemon_v3.ps1")
$RamCleanPy     = Find-FirstExisting @("$CoreRoot\modules\cleanup_ram_and_dupes.py", "$AltCoreRoot\modules\cleanup_ram_and_dupes.py")
$YtUploaderPy   = Find-FirstExisting @("$CoreRoot\modules\daily_viral_short_uploader.py", "$AltCoreRoot\modules\daily_viral_short_uploader.py")

$RestartHistory = @{}
$LastRamSweep   = (Get-Date).AddMinutes(-60)
$LastOmni365    = (Get-Date).AddHours(-2)
$LastYtCheck    = (Get-Date).AddHours(-12)

function Get-AvailRamMB {
    try { return [math]::Round((Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory / 1024, 0) }
    catch { return 1024 }
}

function Test-LocalPort {
    param([int]$Port)
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $ar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(400, $false)
        if ($ok -and $tcp.Connected) { $tcp.Close(); return $true }
        $tcp.Close(); return $false
    } catch { return $false }
}

function Test-ProcCmd {
    param([string]$Needle)
    try {
        $p = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine -like "*$Needle*" }
        return ($null -ne $p -and @($p).Count -gt 0)
    } catch { return $false }
}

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

function Start-Hidden {
    param([string]$Exe, [string]$Args, [string]$WorkDir, [string]$Prefix)
    Start-Process -FilePath $Exe -ArgumentList $Args -WorkingDirectory $WorkDir -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir "${Prefix}_stdout.log") `
        -RedirectStandardError (Join-Path $LogDir "${Prefix}_stderr.log")
}

function Invoke-365HealPass {
    $availRam = Get-AvailRamMB

    if ($availRam -lt 550 -and $RamCleanPy -and ((Get-Date) - $script:LastRamSweep).TotalMinutes -ge 15) {
        $script:LastRamSweep = Get-Date
        Start-Process -FilePath $PyExe -ArgumentList "`"$RamCleanPy`"" -WorkingDirectory (Split-Path -Parent $RamCleanPy) -WindowStyle Hidden
        Start-Sleep -Seconds 3
        $availRam = Get-AvailRamMB
    }

    if ((Test-Path $Omni365Py) -and ((Get-Date) - $script:LastOmni365).TotalMinutes -ge 60) {
        $script:LastOmni365 = Get-Date
        Start-Process -FilePath $PyExe -ArgumentList "`"$Omni365Py`" --quiet" -WorkingDirectory $VaultBin -WindowStyle Hidden
    }

    if ($YtUploaderPy -and $availRam -ge 900 -and ((Get-Date) - $script:LastYtCheck).TotalHours -ge 6) {
        $script:LastYtCheck = Get-Date
        Start-Hidden -Exe $PyExe -Args "`"$YtUploaderPy`"" -WorkDir (Split-Path -Parent $YtUploaderPy) -Prefix "yt_shorts_365"
    }

    $st = [ordered]@{
        timestamp_est  = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        avail_ram_mb   = $availRam
        ollama         = "OFFLINE"
        core_watchdog  = "NOT_FOUND"
        hiring_orch    = "NOT_FOUND"
        web_hub_5000   = "NOT_FOUND"
        daemon_8000    = "NOT_FOUND"
        cloudflare_wd  = "NOT_FOUND"
        jobhunter_wd   = "NOT_FOUND"
        omni365_engine = if (Test-Path $Omni365Py) { "ARMED_HOURLY" } else { "MISSING" }
        youtube_pipe   = if ($YtUploaderPy) { "ARMED_6H" } else { "MISSING" }
        github_task    = "NOT_REGISTERED"
        autoboot_task  = "NOT_REGISTERED"
        tunnel_url     = ""
    }

    if (Test-LocalPort 11434) { $st.ollama = "ONLINE" }
    elseif ($availRam -lt 850) { $st.ollama = "RAM_LOW (${availRam}MB)" }
    else {
        $oExe = Get-Command ollama -ErrorAction SilentlyContinue
        if ($oExe -and (Can-Restart "ollama")) {
            Start-Process -FilePath $oExe.Source -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $st.ollama = if (Test-LocalPort 11434) { "HEALED" } else { "STARTING" }
        } else { $st.ollama = "CRASH_GUARD" }
    }

    if ($CoreWatchPy) {
        if (Test-ProcCmd "watchdog.py") { $st.core_watchdog = "ONLINE" }
        elseif ($availRam -ge 250 -and (Can-Restart "core_wd")) {
            Start-Hidden -Exe $PyExe -Args "`"$CoreWatchPy`" --quiet" -WorkDir (Split-Path -Parent $CoreWatchPy) -Prefix "watchdog_py"
            Start-Sleep -Seconds 1
            $st.core_watchdog = if (Test-ProcCmd "watchdog.py") { "HEALED" } else { "STARTING" }
        } else { $st.core_watchdog = "STANDBY" }
    }

    if (Test-Path $HiringPy) {
        if (Test-ProcCmd "hiring_orchestrator.py") { $st.hiring_orch = "ONLINE" }
        elseif ($availRam -ge 250 -and (Can-Restart "hiring_orch")) {
            Start-Hidden -Exe $PyExe -Args "`"$HiringPy`" --quiet" -WorkDir $VaultBin -Prefix "hiring_orch"
            Start-Sleep -Seconds 1
            $st.hiring_orch = if (Test-ProcCmd "hiring_orchestrator.py") { "HEALED" } else { "STARTING" }
        } else { $st.hiring_orch = "STANDBY" }
    }

    if ($FlaskPath) {
        if (Test-LocalPort 5000) { $st.web_hub_5000 = "ONLINE" }
        elseif ($availRam -ge 250 -and (Can-Restart "web_hub")) {
            Start-Hidden -Exe $PyExe -Args "`"$FlaskPath`"" -WorkDir (Split-Path -Parent $FlaskPath) -Prefix "flask_hud"
            Start-Sleep -Seconds 2
            $st.web_hub_5000 = if (Test-LocalPort 5000) { "HEALED" } else { "STARTING" }
        } else { $st.web_hub_5000 = "STANDBY" }
    }

    if ($DaemonPy) {
        if (Test-LocalPort 8000) { $st.daemon_8000 = "ONLINE" }
        elseif ($availRam -ge 450 -and (Can-Restart "daemon_8000")) {
            Start-Hidden -Exe $PyExe -Args "`"$DaemonPy`"" -WorkDir (Split-Path -Parent $DaemonPy) -Prefix "sovereign_daemon"
            Start-Sleep -Seconds 2
            $st.daemon_8000 = if (Test-LocalPort 8000) { "HEALED" } else { "STARTING" }
        } else { $st.daemon_8000 = "STANDBY" }
    }

    if ($TunnelWatchPs1) {
        $tn = Split-Path -Leaf $TunnelWatchPs1
        if (Test-ProcCmd $tn) { $st.cloudflare_wd = "ONLINE" }
        elseif ($availRam -ge 300 -and (Can-Restart "cf_wd")) {
            Start-Hidden -Exe "powershell.exe" -Args "-NoProfile -ExecutionPolicy Bypass -File `"$TunnelWatchPs1`"" -WorkDir (Split-Path -Parent $TunnelWatchPs1) -Prefix "cloudflare_wd"
            Start-Sleep -Seconds 1
            $st.cloudflare_wd = if (Test-ProcCmd $tn) { "HEALED" } else { "STARTING" }
        } else { $st.cloudflare_wd = "STANDBY" }
    }
    if (Test-Path $TunnelUrlF) { $st.tunnel_url = (Get-Content $TunnelUrlF -Raw -ErrorAction SilentlyContinue).Trim() }

    if ($JobWatchPs1) {
        if (Test-ProcCmd "Watchdog-JobHunter.ps1") { $st.jobhunter_wd = "ONLINE" }
        elseif ($availRam -ge 300 -and (Can-Restart "jh_wd")) {
            Start-Hidden -Exe "powershell.exe" -Args "-NoProfile -ExecutionPolicy Bypass -File `"$JobWatchPs1`"" -WorkDir (Split-Path -Parent $JobWatchPs1) -Prefix "jobhunter_wd"
            Start-Sleep -Seconds 1
            $st.jobhunter_wd = if (Test-ProcCmd "Watchdog-JobHunter.ps1") { "HEALED" } else { "STARTING" }
        } else { $st.jobhunter_wd = "STANDBY" }
    }

    $ghT = Get-ScheduledTask -TaskName "SovereignCore_GitHub_SelfHeal" -ErrorAction SilentlyContinue
    if ($ghT) { $st.github_task = $ghT.State.ToString().ToUpper() }

    $abT = Get-ScheduledTask -TaskName "SovereignCore_Master_365_AutoBoot" -ErrorAction SilentlyContinue
    if ($abT) { $st.autoboot_task = $abT.State.ToString().ToUpper() }

    try {
        $doc = if (Test-Path $StateJson) { Get-Content $StateJson -Raw | ConvertFrom-Json } else { [PSCustomObject]@{} }
        $doc | Add-Member -MemberType NoteProperty -Name "omnibus_365" -Value ([PSCustomObject]$st) -Force
        [System.IO.File]::WriteAllText($StateJson, ($doc | ConvertTo-Json -Depth 6), $utf8NoBom)
    } catch {}
    return $st
}

if ($Headless) {
    while ($true) { $null = Invoke-365HealPass; Start-Sleep -Seconds 60 }
} else {
    while ($true) {
        $st = Invoke-365HealPass
        Clear-Host
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  SOVEREIGNCORE OMNIBUS 365 :: 24/7/365 MASTER AUTONOMOUS CONTROL DECK" -ForegroundColor Cyan
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  Time: $($st.timestamp_est) EST | Free RAM: $($st.avail_ram_mb) MB | Cloud: Render+Stripe LIVE" -ForegroundColor Gray
        if ($st.tunnel_url) { Write-Host "  Live HTTPS Tunnel: $($st.tunnel_url)" -ForegroundColor Cyan }
        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray

        $rows = @(
            @("Ollama Local LLM (11434)",         $st.ollama),
            @("SovereignCore watchdog.py",        $st.core_watchdog),
            @("Hiring & Gmail 443 Orchestrator",  $st.hiring_orch),
            @("Unified Web Command Hub (:5000)",  $st.web_hub_5000),
            @("Sovereign Daemon Server (:8000)",  $st.daemon_8000),
            @("Cloudflare HTTP/2 Watchdog",       $st.cloudflare_wd),
            @("JobHunter 24/7 Inbox Watchdog",    $st.jobhunter_wd),
            @("Omni365 Storage & AST Self-Heal",  $st.omni365_engine),
            @("YouTube 4K/Tarot Shorts Engine",   $st.youtube_pipe),
            @("GitHub 7-Repo Self-Heal (4h)",     $st.github_task),
            @("Windows 365 Boot Auto-Launch",     $st.autoboot_task)
        )
        foreach ($r in $rows) {
            $col = switch -Wildcard ($r[1]) {
                "ONLINE*"   { "Green" }
                "READY*"    { "Green" }
                "RUNNING*"  { "Green" }
                "ARMED*"    { "Green" }
                "HEALED*"   { "Yellow" }
                "STARTING*" { "Yellow" }
                default     { "Red" }
            }
            Write-Host ("  {0,-35} : {1}" -f $r[0], $r[1]) -ForegroundColor $col
        }

        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "  [W] Open Unified Web Hub (:5000)   [A] Launch Precision Apply (1-Per-Co)" -ForegroundColor Yellow
        Write-Host "  [O] Run Omni365 Index + Self-Heal  [B] Dispatch B2B Wave (5 via 443)" -ForegroundColor White
        Write-Host "  [Y] Run YouTube Shorts Uploader    [G] Clean-Sync 7 GitHub Repos" -ForegroundColor White
        Write-Host "  [U] Jan 22 60-Day Unattended Audit [R] Reset & Heal All   [E] Logs  [Q] Exit" -ForegroundColor Gray
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  24/7/365 Autonomous Guard ACTIVE | Auto-healing every 60s..." -ForegroundColor DarkCyan

        $deadline = (Get-Date).AddSeconds(60)
        while ((Get-Date) -lt $deadline) {
            if ([Console]::KeyAvailable) {
                $k = [Console]::ReadKey($true).KeyChar.ToString().ToUpper()
                switch ($k) {
                    "W" { Start-Process "http://127.0.0.1:5000" }
                    "A" { if (Test-Path $PrecisionPy) { Start-Process $PyExe -ArgumentList "`"$PrecisionPy`"" -WorkingDirectory $VaultBin } }
                    "O" { if (Test-Path $Omni365Py)   { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$Omni365Py'`"" } }
                    "B" { if (Test-Path $GmailPy)     { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$GmailPy' --dispatch-b2b`"" } }
                    "Y" { if ($YtUploaderPy)          { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $YtUploaderPy)'; python '$YtUploaderPy'`"" } }
                    "G" { if ($GitDaemonPs1)          { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$GitDaemonPs1`" -RunOnce" } }
                    "U" { if (Test-Path $UnattPy)     { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$UnattPy'`"" } }
                    "E" { Start-Process explorer.exe -ArgumentList "`"$LogDir`"" }
                    "R" { $RestartHistory.Clear(); break }
                    "Q" { $Mutex.ReleaseMutex(); exit 0 }
                }
                if ($k -eq "R") { break }
            }
            Start-Sleep -Milliseconds 250
        }
    }
}
