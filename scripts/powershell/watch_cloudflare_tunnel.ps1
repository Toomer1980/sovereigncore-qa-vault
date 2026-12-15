<#
.SYNOPSIS
    SovereignCore Resilient Cloudflare Tunnel Watchdog v2 (HTTP/2 Frontier-DSL Safe, Pure ASCII / PS 5.1)
#>
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$CoreRoot   = if (Test-Path "C:\Users\toome\OneDrive\Desktop\SovereignCore") { "C:\Users\toome\OneDrive\Desktop\SovereignCore" } else { "C:\Users\toome\Desktop\SovereignCore" }
$VaultRoot  = "C:\SovereignCore_Vault"
$BinDir     = Join-Path $VaultRoot "bin"
$LogDir     = Join-Path $VaultRoot "logs"
$CfExe      = Join-Path $BinDir "cloudflared.exe"
$CfOutLog   = Join-Path $LogDir "cloudflared_tunnel.log"
$UrlFile    = Join-Path $LogDir "live_tunnel_url.txt"
$WatchLog   = Join-Path $LogDir "cloudflare_watchdog_v2.log"

New-Item -ItemType Directory -Force -Path $BinDir, $LogDir | Out-Null

# Single-instance Mutex so tunnel never double-spawns
$isNew = $false
$CfMutex = New-Object System.Threading.Mutex($true, "Global\SovereignCore_Cloudflare_Watchdog_v2", [ref]$isNew)
if (-not $isNew) { exit 0 }

function Log-Cf {
    param([string]$Msg)
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [CF-WD] $Msg"
    Add-Content -Path $WatchLog -Value $line -ErrorAction SilentlyContinue
}

function Test-Port {
    param([int]$Port)
    try {
        $tcp = New-Object System.Net.Sockets.TcpClient
        $ar = $tcp.BeginConnect("127.0.0.1", $Port, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne(400, $false)
        if ($ok -and $tcp.Connected) { $tcp.Close(); return $true }
        $tcp.Close()
        return $false
    } catch { return $false }
}

function Ensure-Cloudflared {
    if (Test-Path $CfExe) { return $CfExe }
    $sysCf = Get-Command cloudflared.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1
    if ($sysCf) { return $sysCf }
    foreach ($alt in @(
        "$CoreRoot\cloudflared.exe",
        "C:\Users\toome\Desktop\SovereignCore\cloudflared.exe"
    )) {
        if (Test-Path $alt) {
            Copy-Item -Path $alt -Destination $CfExe -Force -ErrorAction SilentlyContinue
            if (Test-Path $CfExe) { return $CfExe }
        }
    }
    try {
        Log-Cf "Downloading official cloudflared.exe to $CfExe ..."
        $url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
        $wc = New-Object System.Net.WebClient
        $wc.DownloadFile($url, $CfExe)
        if (Test-Path $CfExe) { Log-Cf "Downloaded cloudflared.exe successfully."; return $CfExe }
    } catch {
        Log-Cf "Download attempt failed: $($_.Exception.Message)"
    }
    return $null
}

Log-Cf "Cloudflare Tunnel Watchdog v2 ONLINE (HTTP/2 mode)."

while ($true) {
    $exe = Ensure-Cloudflared
    if (-not $exe) {
        Start-Sleep -Seconds 30
        continue
    }

    # Check if a live cloudflared tunnel process is already running
    $running = Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue
    if (-not $running) {
        # Prefer Port 8000 (sovereign_daemon.py) if online, else Port 5000 (Live Web HUD)
        $targetPort = if (Test-Port -Port 8000) { 8000 } else { 5000 }
        Log-Cf "Starting HTTP/2 Cloudflare quick tunnel -> http://127.0.0.1:$targetPort ..."
        Remove-Item -Path $CfOutLog -Force -ErrorAction SilentlyContinue

        $proc = Start-Process -FilePath $exe `
            -ArgumentList "tunnel --url http://127.0.0.1:$targetPort --protocol http2 --no-autoupdate --logfile `"$CfOutLog`"" `
            -WorkingDirectory $BinDir `
            -WindowStyle Hidden `
            -PassThru

        # Wait up to 45s for the live trycloudflare.com URL to appear in the log
        $foundUrl = $null
        for ($i = 0; $i -lt 45; $i++) {
            Start-Sleep -Seconds 1
            if ($proc.HasExited) { break }
            if (Test-Path $CfOutLog) {
                $raw = Get-Content -Path $CfOutLog -Raw -ErrorAction SilentlyContinue
                if ($raw -match 'https://[a-zA-Z0-9-]+\.trycloudflare\.com') {
                    $foundUrl = $Matches[0]
                    break
                }
            }
        }

        if ($foundUrl) {
            $utf8 = New-Object System.Text.UTF8Encoding($false)
            [System.IO.File]::WriteAllText($UrlFile, $foundUrl, $utf8)
            Log-Cf "LIVE TUNNEL ACTIVE: $foundUrl -> http://127.0.0.1:$targetPort"
        } else {
            Log-Cf "Tunnel URL not captured within 45s (will retry on next 30s health tick)."
        }
    }

    Start-Sleep -Seconds 30
}
