<#
.SYNOPSIS
    SovereignCore Omnibus Autonomous Control, Full-PC Script Discovery & Self-Healing Deck v3 (Pure ASCII / PS 5.1)
#>
[CmdletBinding()]
param(
    [switch]$Headless,
    [switch]$CatalogOnly
)

$ErrorActionPreference = "Continue"

$CandidateCores = @(
    "C:\Users\toome\OneDrive\Desktop\SovereignCore",
    "C:\Users\toome\Desktop\SovereignCore"
) | Where-Object { Test-Path $_ }

$CoreRoot = "C:\Users\toome\OneDrive\Desktop\SovereignCore"
$bestCount = -1
foreach ($c in $CandidateCores) {
    $n = (Get-ChildItem -Path $c -File -ErrorAction SilentlyContinue | Measure-Object).Count
    if ($n -gt $bestCount) { $bestCount = $n; $CoreRoot = $c }
}
if (-not (Test-Path $CoreRoot)) { New-Item -ItemType Directory -Force -Path $CoreRoot | Out-Null }

$AltCoreRoot = if ($CoreRoot -like "*OneDrive*") { "C:\Users\toome\Desktop\SovereignCore" } else { "C:\Users\toome\OneDrive\Desktop\SovereignCore" }
$LocalAIRoot = "C:\Users\toome\LocalAI_Core"
$GitRoot     = "C:\Users\toome\GitHub_Portfolio"
$VaultRoot   = "C:\SovereignCore_Vault"
$LogDir      = Join-Path $VaultRoot "logs"
$MasterLog   = Join-Path $LogDir "omnibus_v3.log"
$CatalogTxt  = Join-Path $LogDir "master_program_catalog.txt"
$CatalogJson = Join-Path $LogDir "master_program_catalog.json"
$ApexPy      = Join-Path $VaultRoot "bin\apex_audit_and_sync.py"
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
    $ts = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $line = "[$ts] [$Level] $Msg"
    Add-Content -Path $MasterLog -Value $line -ErrorAction SilentlyContinue
    if (-not $Headless) {
        switch ($Level) {
            "OK"    { Write-Host $line -ForegroundColor Green }
            "WARN"  { Write-Host $line -ForegroundColor Yellow }
            "ERR"   { Write-Host $line -ForegroundColor Red }
            default { Write-Host $line -ForegroundColor Cyan }
        }
    }
}

# Global Single-Instance Mutex (Zero runaway windows)
$createdNew = $false
$Mutex = New-Object System.Threading.Mutex($true, "Global\SovereignCore_Omnibus_Control_v3", [ref]$createdNew)
if (-not $createdNew -and -not $CatalogOnly) {
    Write-Host "[INFO] SovereignCore Omnibus v3 is already active. Exiting duplicate instance." -ForegroundColor Yellow
    Start-Sleep -Seconds 2
    exit 0
}

# Strictly excludes third-party venvs (INCLUDING friday_env & site-packages!) + OS/archive junk
$NoiseDirRegex = "\\\.venv\\|\\venv\\|\\friday_env\\|\\site-packages\\|\\node_modules\\|\\\.git\\|\\__pycache__\\|\\backups\\|\\storage\\backups\\|\\Tor Browser\\|\\New folder \(2\)\\|\\PowerShell-7|\\ESD-ISO\\|\\ESD-USB\\|\\win 10 OEM\\|\\BitcoinADDER|\\Bitcoin_Fake|\\Zenbot|\\bfgminer|\\cgminer|\\takeout-|\\facebook-|\\Magisk|\\AirDroid|\\Old Firefox|\\snapshot_|\\nssm-|\\python-3\.12"

$CategoryRules = @(
    @{ Name = "01_BATCH_CMD_LAUNCHERS";  Regex = "\.(bat|cmd)$" },
    @{ Name = "02_AI_VOICE_UI_CORE";     Regex = "monday|friday|ai_bridge|logic_engine|voice_|launch_ui|flask_server|hud|ollama|state_manager|context_loader|trigger\.py|exp_mod_|batch_v2_" },
    @{ Name = "03_TUNNELS_WATCHDOGS_DR"; Regex = "watchdog|tunnel|cloudflare|disaster_recovery|backup_off|cleanup_ram|clean_git|self_heal|verify_do|verify_google|update_rclone|jobhunter|apex_audit" },
    @{ Name = "04_REVENUE_COMMERCE";     Regex = "stripe|storefront|codex|printify|tiktok|shopify|commerce|revenue|catalog|active_liquidity|tier1|license_fulfillment|aura49" },
    @{ Name = "05_B2B_CRM_OUTREACH";     Regex = "b2b_|crm|outbound|motionvillee|dispatch_untouched|autoreplenish|studio_harvester|utm_|funnel" },
    @{ Name = "06_YOUTUBE_4D5D_MEDIA";   Regex = "youtube|short|4d|5d|cinema_mastering|content_visual_|viral|tarot|render" },
    @{ Name = "07_QUANT_CRYPTO_AIGIS";   Regex = "aigis|aegis|alpha_engine|arbitrage|block10|treasury|quant|btc|crypto|ledger" },
    @{ Name = "08_TELEMETRY_EREBUS_QA";  Regex = "erebus|telemetry|audit|briefing|qa_|network_|worker|swarm|compound_expansion|vault_manager|deploy_all|finish_100|activate_missing" }
)

function Invoke-MasterCatalog {
    $scanRoots = @(
        $CoreRoot,
        $AltCoreRoot,
        $LocalAIRoot,
        $GitRoot,
        "C:\Users\toome\OneDrive\Desktop",
        "C:\Users\toome\Desktop"
    ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -Unique

    $seen = @{}
    $catalog = New-Object System.Collections.Generic.List[object]

    foreach ($r in $scanRoots) {
        $isTopDesk = ($r -eq "C:\Users\toome\Desktop" -or $r -eq "C:\Users\toome\OneDrive\Desktop")
        $files = if ($isTopDesk) {
            Get-ChildItem -Path $r -File -ErrorAction SilentlyContinue
        } else {
            Get-ChildItem -Path $r -Recurse -File -ErrorAction SilentlyContinue
        }

        $filtered = $files | Where-Object {
            ($_.Extension -in @(".py", ".ps1", ".psm1", ".bat", ".cmd", ".sh")) -and
            ($_.FullName -notmatch $NoiseDirRegex)
        }

        foreach ($f in $filtered) {
            $key = $f.FullName.ToLower()
            if ($seen.ContainsKey($key)) { continue }
            $seen[$key] = $true

            $cat = "09_OTHER_SCRIPTS"
            $blob = ($f.Directory.Name + "/" + $f.Name)
            foreach ($rule in $CategoryRules) {
                if ($blob -match $rule.Regex) { $cat = $rule.Name; break }
            }

            $catalog.Add([PSCustomObject]@{
                Category = $cat
                Name     = $f.Name
                Ext      = $f.Extension.ToLower()
                SizeKB   = [math]::Round($f.Length / 1024, 1)
                Modified = $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm")
                Path     = $f.FullName
            })
        }
    }

    Write-Utf8NoBom -Path $CatalogJson -Text ($catalog | ConvertTo-Json -Depth 4)

    $counts = @{
        Total = $catalog.Count
        Py    = ($catalog | Where-Object { $_.Ext -eq ".py" } | Measure-Object).Count
        Ps1   = ($catalog | Where-Object { $_.Ext -in @(".ps1",".psm1") } | Measure-Object).Count
        Bat   = ($catalog | Where-Object { $_.Ext -in @(".bat",".cmd") } | Measure-Object).Count
        Sh    = ($catalog | Where-Object { $_.Ext -eq ".sh" } | Measure-Object).Count
    }

    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add("=============================================================================")
    $lines.Add("  SOVEREIGNCORE OMNIBUS v3 PROGRAM CATALOG ($(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))")
    $lines.Add("  Primary Live Root: $CoreRoot | Vault: $VaultRoot")
    $lines.Add("  Totals: $($counts.Total) programs | $($counts.Py) .py | $($counts.Ps1) .ps1 | $($counts.Bat) .bat/.cmd | $($counts.Sh) .sh")
    $lines.Add("=============================================================================")
    $lines.Add("")

    $groups = $catalog | Group-Object Category | Sort-Object Name
    foreach ($g in $groups) {
        $lines.Add("-------------------- $($g.Name) ($($g.Count) files) --------------------")
        foreach ($item in ($g.Group | Sort-Object Name)) {
            $lines.Add(("  [{0}] {1,-48} ({2} KB) -> {3}" -f $item.Modified, $item.Name, $item.SizeKB, $item.Path))
        }
        $lines.Add("")
    }
    Write-Utf8NoBom -Path $CatalogTxt -Text ($lines -join "`r`n")
    return [PSCustomObject]@{ Counts = $counts; Items = $catalog }
}

if ($CatalogOnly) {
    $res = Invoke-MasterCatalog
    Write-Host "[OK] Cataloged $($res.Counts.Total) clean original programs ($($res.Counts.Py) py, $($res.Counts.Ps1) ps1, $($res.Counts.Bat) bat/cmd) -> $CatalogTxt" -ForegroundColor Green
    exit 0
}

function Get-FreeRamMB {
    try { return [math]::Round((Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreePhysicalMemory / 1024, 0) }
    catch { return 2048 }
}

function Test-LocalPort {
    param([int]$Port)
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $ar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(450, $false)
        if ($ok -and $tcp.Connected) { $tcp.Close(); return $true }
        $tcp.Close()
        return $false
    } catch { return $false }
}

function Test-ProcessByCmdLine {
    param([string]$Needle)
    try {
        $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.CommandLine -and $_.CommandLine -like "*$Needle*"
        }
        return ($null -ne $procs -and @($procs).Count -gt 0)
    } catch { return $false }
}

function Find-FirstExisting {
    param([string[]]$Candidates)
    foreach ($c in $Candidates) { if ($c -and (Test-Path $c)) { return $c } }
    return $null
}

$FlaskPath      = Find-FirstExisting @("$CoreRoot\flask_server.py", "$AltCoreRoot\flask_server.py", "$LocalAIRoot\flask_server.py")
$LaunchUiPath   = Find-FirstExisting @("$CoreRoot\launch_ui.py", "$AltCoreRoot\launch_ui.py")
$TunnelWatchPs1 = Find-FirstExisting @("$CoreRoot\watch_cloudflare_tunnel.ps1", "$CoreRoot\tunnel_watchdog.ps1", "$AltCoreRoot\watch_cloudflare_tunnel.ps1")
$CoreWatchPy    = Find-FirstExisting @("$CoreRoot\watchdog.py", "$AltCoreRoot\watchdog.py", "$LocalAIRoot\watchdog.py")
$JobWatchPs1    = Find-FirstExisting @("$AltCoreRoot\JobHunter\Watchdog-JobHunter.ps1", "$CoreRoot\JobHunter\Watchdog-JobHunter.ps1")
$JobHudPy       = Find-FirstExisting @("$AltCoreRoot\JobHunter\bin\jobhunter_core.py", "$CoreRoot\JobHunter\bin\jobhunter_core.py")
$GitDaemonPs1   = Find-FirstExisting @("$GitRoot\automation\02_SovereignGit_SelfHeal_Daemon_v3.ps1")
$RamCleanPy     = Find-FirstExisting @("$CoreRoot\modules\cleanup_ram_and_dupes.py", "$AltCoreRoot\modules\cleanup_ram_and_dupes.py")
$RevSwarmPs1    = Find-FirstExisting @("$CoreRoot\Deploy_Autonomous_Revenue_Swarm.ps1", "$AltCoreRoot\Deploy_Autonomous_Revenue_Swarm.ps1")
$B2BDispatchPy  = Find-FirstExisting @("$CoreRoot\modules\dispatch_untouched_b2b.py", "$AltCoreRoot\modules\dispatch_untouched_b2b.py")
$YtUploaderPy   = Find-FirstExisting @("$CoreRoot\modules\daily_viral_short_uploader.py", "$AltCoreRoot\modules\daily_viral_short_uploader.py")
$VoiceSwitchPy  = Find-FirstExisting @("$CoreRoot\voice_switch.py", "$AltCoreRoot\voice_switch.py")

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

function Invoke-SelfHealPass {
    $freeRam = Get-FreeRamMB

    if ($freeRam -lt 1000 -and $RamCleanPy -and ((Get-Date) - $script:LastRamSweep).TotalMinutes -ge 15) {
        $script:LastRamSweep = Get-Date
        Log-Omni "Low RAM ($freeRam MB free). Running cleanup_ram_and_dupes.py..." "WARN"
        Start-Process -FilePath "python.exe" -ArgumentList "`"$RamCleanPy`"" -WorkingDirectory (Split-Path -Parent $RamCleanPy) -WindowStyle Hidden
        Start-Sleep -Seconds 3
        $freeRam = Get-FreeRamMB
    }

    # Automatic 6-hour SQLite Integrity + Off-OneDrive Vault Backup + Manifest Refresh
    if ((Test-Path $ApexPy) -and ((Get-Date) - $script:LastDbAudit).TotalHours -ge 6) {
        $script:LastDbAudit = Get-Date
        Start-Process -FilePath "python.exe" -ArgumentList "`"$ApexPy`" `"$CoreRoot`" `"$VaultRoot`"" -WindowStyle Hidden
        Log-Omni "Scheduled 6-hour SQLite Integrity Audit & Off-OneDrive Vault Snapshot triggered." "OK"
    }

    $st = [ordered]@{
        timestamp_est = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        primary_root  = $CoreRoot
        vault_root    = $VaultRoot
        free_ram_mb   = $freeRam
        ollama        = "OFFLINE"
        cloudflare_wd = "NOT_FOUND"
        flask_hud     = "NOT_FOUND"
        jobhunter_wd  = "NOT_FOUND"
        core_watchdog = "NOT_FOUND"
        github_task   = "NOT_REGISTERED"
        autoboot_task = "NOT_REGISTERED"
    }

    if (Test-LocalPort -Port 11434) {
        $st.ollama = "ONLINE"
    } elseif ($freeRam -gt 1200) {
        $oExe = Get-Command ollama -ErrorAction SilentlyContinue
        if ($oExe -and (Can-Restart "ollama")) {
            Start-Process -FilePath $oExe.Source -ArgumentList "serve" -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $st.ollama = if (Test-LocalPort -Port 11434) { "HEALED" } else { "STARTING" }
            Log-Omni "Self-healed Ollama server (11434)." "OK"
        }
    } else { $st.ollama = "RAM_GUARD_SKIP" }

    if ($TunnelWatchPs1) {
        $tName = Split-Path -Leaf $TunnelWatchPs1
        if (Test-ProcessByCmdLine -Needle $tName) { $st.cloudflare_wd = "ONLINE" }
        elseif ($freeRam -gt 850 -and (Can-Restart "cloudflare_wd")) {
            Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$TunnelWatchPs1`"" -WindowStyle Hidden
            $st.cloudflare_wd = "HEALED"
            Log-Omni "Self-healed Cloudflare tunnel watchdog ($tName)." "OK"
        } else { $st.cloudflare_wd = "THROTTLED" }
    }

    if ($FlaskPath) {
        if (Test-LocalPort -Port 5000) { $st.flask_hud = "ONLINE" }
        elseif ($freeRam -gt 900 -and (Can-Restart "flask_hud")) {
            Start-Process -FilePath "python.exe" -ArgumentList "`"$FlaskPath`"" -WorkingDirectory (Split-Path -Parent $FlaskPath) -WindowStyle Hidden
            Start-Sleep -Seconds 2
            $st.flask_hud = if (Test-LocalPort -Port 5000) { "HEALED" } else { "STARTING" }
            Log-Omni "Self-healed Flask HUD ($FlaskPath)." "OK"
        } else { $st.flask_hud = "THROTTLED" }
    }

    if ($JobWatchPs1) {
        if (Test-ProcessByCmdLine -Needle "Watchdog-JobHunter.ps1") { $st.jobhunter_wd = "ONLINE" }
        elseif ($freeRam -gt 800 -and (Can-Restart "jobhunter_wd")) {
            Start-Process -FilePath "powershell.exe" -ArgumentList "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$JobWatchPs1`"" -WindowStyle Hidden
            $st.jobhunter_wd = "HEALED"
            Log-Omni "Self-healed JobHunter 24/7 Watchdog." "OK"
        } else { $st.jobhunter_wd = "THROTTLED" }
    }

    if ($CoreWatchPy) {
        if (Test-ProcessByCmdLine -Needle "watchdog.py") { $st.core_watchdog = "ONLINE" }
        elseif ($freeRam -gt 800 -and (Can-Restart "core_watchdog")) {
            Start-Process -FilePath "python.exe" -ArgumentList "`"$CoreWatchPy`"" -WorkingDirectory (Split-Path -Parent $CoreWatchPy) -WindowStyle Hidden
            $st.core_watchdog = "HEALED"
            Log-Omni "Self-healed watchdog.py." "OK"
        } else { $st.core_watchdog = "THROTTLED" }
    }

    $ghTask = Get-ScheduledTask -TaskName "SovereignCore_GitHub_SelfHeal" -ErrorAction SilentlyContinue
    if ($ghTask) { $st.github_task = $ghTask.State.ToString().ToUpper() }

    $abTask = Get-ScheduledTask -TaskName "SovereignCore_Master_AutoBoot" -ErrorAction SilentlyContinue
    if ($abTask) { $st.autoboot_task = $abTask.State.ToString().ToUpper() }

    try {
        $doc = if (Test-Path $StateJson) { Get-Content $StateJson -Raw | ConvertFrom-Json } else { [PSCustomObject]@{} }
        $doc | Add-Member -MemberType NoteProperty -Name "omnibus_v3" -Value ([PSCustomObject]$st) -Force
        Write-Utf8NoBom -Path $StateJson -Text ($doc | ConvertTo-Json -Depth 6)
    } catch {}

    return $st
}

function Invoke-KeywordLauncher {
    param([object[]]$Items)
    Write-Host ""
    $q = Read-Host "  Enter keyword to search ALL $($Items.Count) clean scripts/batches (e.g. stripe, youtube, b2b, bat)"
    if (-not $q) { return }
    $hits = @($Items | Where-Object { $_.Name -like "*$q*" -or $_.Category -like "*$q*" } | Select-Object -First 20)
    if ($hits.Count -eq 0) {
        Write-Host "  [NONE] No matching scripts found for '$q'." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
        return
    }
    Write-Host ""
    for ($i = 0; $i -lt $hits.Count; $i++) {
        Write-Host ("  [{0,2}] {1,-44} ({2})" -f ($i + 1), $hits[$i].Name, $hits[$i].Category) -ForegroundColor White
    }
    Write-Host ""
    $pick = Read-Host "  Enter number to launch in a new window (or Enter to cancel)"
    if ($pick -match '^\d+$') {
        $idx = [int]$pick - 1
        if ($idx -ge 0 -and $idx -lt $hits.Count) {
            $target = $hits[$idx]
            $wd = Split-Path -Parent $target.Path
            switch ($target.Ext) {
                ".py"  { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$wd'; python '$($target.Path)'`"" }
                ".ps1" { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$($target.Path)`"" }
                ".bat" { Start-Process cmd.exe -ArgumentList "/k `"$($target.Path)`"" -WorkingDirectory $wd }
                ".cmd" { Start-Process cmd.exe -ArgumentList "/k `"$($target.Path)`"" -WorkingDirectory $wd }
            }
            Log-Omni "User launched program: $($target.Path)" "OK"
        }
    }
}

$catData = Invoke-MasterCatalog
Log-Omni "Omnibus v3 online. Clean programs: $($catData.Counts.Total) | Vault: $VaultRoot" "OK"

if ($Headless) {
    while ($true) { $null = Invoke-SelfHealPass; Start-Sleep -Seconds 60 }
} else {
    while ($true) {
        $st = Invoke-SelfHealPass
        Clear-Host
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  SOVEREIGNCORE :: OMNIBUS APEX CONTROL & SELF-HEAL DECK v3 (ORACLE)" -ForegroundColor Cyan
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  Live Root: $CoreRoot | Vault: $VaultRoot" -ForegroundColor Gray
        Write-Host "  Time: $($st.timestamp_est) EST | Free RAM: $($st.free_ram_mb) MB | Clean Scripts: $($catData.Counts.Total) ($($catData.Counts.Py) py / $($catData.Counts.Ps1) ps1 / $($catData.Counts.Bat) bat)" -ForegroundColor Gray
        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray

        $rows = @(
            @("Ollama Local LLM (11434)",         $st.ollama),
            @("Cloudflare Tunnel Watchdog",       $st.cloudflare_wd),
            @("SovereignCore Flask HUD (5000)",   $st.flask_hud),
            @("JobHunter 24/7 Inbox Watchdog",    $st.jobhunter_wd),
            @("SovereignCore watchdog.py",        $st.core_watchdog),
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
            Write-Host ("  {0,-34} : {1}" -f $r[0], $r[1]) -ForegroundColor $col
        }

        Write-Host "-----------------------------------------------------------------------------" -ForegroundColor DarkGray
        Write-Host "  [1] Launch UI / Voice   [2] Revenue & B2B Wave   [3] YouTube 4D Uploader" -ForegroundColor White
        Write-Host "  [4] SQLite Audit + DR   [5] Open JobHunter HUD   [6] Clean-Sync 7 Git Repos" -ForegroundColor White
        Write-Host "  [7] Search & Run ANY of $($catData.Counts.Total) Clean Scripts      [C] Open Full Catalog" -ForegroundColor Yellow
        Write-Host "  [D] Daily Ready Queue   [R] Force Heal Now       [L] Log    [Q] Exit" -ForegroundColor Gray
        Write-Host "=============================================================================" -ForegroundColor Cyan
        Write-Host "  Auto-healing every 60s + 6h Off-OneDrive SQLite Vault... Press key or minimize." -ForegroundColor DarkCyan

        $deadline = (Get-Date).AddSeconds(60)
        while ((Get-Date) -lt $deadline) {
            if ([Console]::KeyAvailable) {
                $k = [Console]::ReadKey($true).KeyChar.ToString().ToUpper()
                switch ($k) {
                    "R" { break }
                    "1" {
                        if ($LaunchUiPath) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $LaunchUiPath)'; python '$LaunchUiPath'`"" }
                        elseif ($VoiceSwitchPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $VoiceSwitchPy)'; python '$VoiceSwitchPy'`"" }
                    }
                    "2" {
                        if ($RevSwarmPs1) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$RevSwarmPs1`"" }
                        elseif ($B2BDispatchPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $B2BDispatchPy)'; python '$B2BDispatchPy'`"" }
                    }
                    "3" {
                        if ($YtUploaderPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"cd '$(Split-Path -Parent $YtUploaderPy)'; python '$YtUploaderPy'`"" }
                    }
                    "4" {
                        if (Test-Path $ApexPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$ApexPy' '$CoreRoot' '$VaultRoot'`"" }
                    }
                    "5" {
                        if ($JobHudPy) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -Command `"python '$JobHudPy' hud`"" }
                    }
                    "6" {
                        if ($GitDaemonPs1) { Start-Process powershell.exe -ArgumentList "-NoExit -NoProfile -ExecutionPolicy Bypass -File `"$GitDaemonPs1`" -RunOnce" }
                    }
                    "7" {
                        $catData = Invoke-MasterCatalog
                        Invoke-KeywordLauncher -Items $catData.Items
                        break
                    }
                    "C" {
                        $catData = Invoke-MasterCatalog
                        if (Test-Path $CatalogTxt) { Start-Process notepad.exe -ArgumentList "`"$CatalogTxt`"" }
                    }
                    "D" {
                        $rq = Join-Path $CoreRoot "deliverables\ready_to_send_today.txt"
                        if (Test-Path $rq) { Start-Process notepad.exe -ArgumentList "`"$rq`"" }
                    }
                    "L" {
                        if (Test-Path $MasterLog) { Start-Process notepad.exe -ArgumentList "`"$MasterLog`"" }
                    }
                    "Q" { $Mutex.ReleaseMutex(); exit 0 }
                }
                if ($k -in @("R","7")) { break }
            }
            Start-Sleep -Milliseconds 250
        }
    }
}
