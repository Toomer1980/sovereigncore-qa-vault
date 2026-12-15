<#
.SYNOPSIS
    Automated PowerShell Script Writer, Syntax Validator, Archiver & Runner
.DESCRIPTION
    Grabs scripts from the Windows clipboard, validates PowerShell syntax via AST,
    saves with automatic versioned backups, and launches scripts in isolated windows.
#>

param(
    [string]$Name = "",
    [switch]$Install,
    [switch]$RunAll,
    [switch]$SaveOnly
)

$ErrorActionPreference = "Stop"
$ScriptDir = "C:\Users\toome\LocalAI_Core\Scripts"
$BackupDir = "$ScriptDir\backups"
$LogFile   = "$ScriptDir\runner.log"

foreach ($d in @($ScriptDir, $BackupDir)) {
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
}

function Write-RunnerLog {
    param([string]$Msg, [string]$Level = "INFO")
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Msg"
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
    $color = switch ($Level) { "ERROR" {"Red"} "WARN" {"Yellow"} "OK" {"Green"} default {"Cyan"} }
    Write-Host $line -ForegroundColor $color
}

function Test-PsSyntax {
    param([string]$Code)
    $errors = $null
    [System.Management.Automation.Language.Parser]::ParseInput($Code, [ref]$null, [ref]$errors) | Out-Null
    return $errors
}

# --- MODE 1: INSTALL PERMANENT 'runps' & 'runall' COMMANDS ---
if ($Install) {
    $ProfileDir = Split-Path -Parent $PROFILE
    if (-not (Test-Path $ProfileDir)) { New-Item -ItemType Directory -Path $ProfileDir -Force | Out-Null }
    if (-not (Test-Path $PROFILE))    { New-Item -ItemType File -Path $PROFILE -Force | Out-Null }

    $Marker = "# === SOVEREIGN AUTO-SCRIPTRUNNER ==="
    $CurrentProfile = Get-Content $PROFILE -Raw -ErrorAction SilentlyContinue
    if ($CurrentProfile -notmatch [regex]::Escape($Marker)) {
        $Hook = @"

$Marker
function runps {
    param([string]`$Name = "", [switch]`$SaveOnly)
    & "$ScriptDir\Auto-ScriptRunner.ps1" -Name `$Name -SaveOnly:`$SaveOnly
}
function runall {
    & "$ScriptDir\Auto-ScriptRunner.ps1" -RunAll
}
"@
        Add-Content -Path $PROFILE -Value $Hook -Encoding UTF8
        Write-RunnerLog "Installed global commands 'runps' and 'runall' into $PROFILE" "OK"
    } else {
        Write-RunnerLog "'runps' and 'runall' are already installed in $PROFILE" "OK"
    }
    return
}

# --- MODE 2: LAUNCH ALL SAVED .PS1 SCRIPTS IN ISOLATED WINDOWS ---
if ($RunAll) {
    $Files = Get-ChildItem -Path $ScriptDir -Filter "*.ps1" |
             Where-Object { $_.Name -ne "Auto-ScriptRunner.ps1" } |
             Sort-Object Name

    if (-not $Files) {
        Write-RunnerLog "No saved .ps1 scripts found in $ScriptDir." "WARN"
        return
    }

    Write-RunnerLog "Launching $($Files.Count) saved script(s) from $ScriptDir..." "INFO"
    foreach ($f in $Files) {
        $code = Get-Content -Path $f.FullName -Raw
        $errs = Test-PsSyntax -Code $code
        if ($errs -and $errs.Count -gt 0) {
            Write-RunnerLog "SKIPPED $($f.Name) — Syntax error on line $($errs[0].Extent.StartLineNumber): $($errs[0].Message)" "ERROR"
            continue
        }
        Unblock-File -Path $f.FullName -ErrorAction SilentlyContinue
        Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$($f.FullName)`""
        Write-RunnerLog "Started $($f.Name) in a new window." "OK"
        Start-Sleep -Seconds 2
    }
    return
}

# --- MODE 3: SAVE & RUN SCRIPT DIRECTLY FROM CLIPBOARD ---
$ClipCode = Get-Clipboard -Raw
if ([string]::IsNullOrWhiteSpace($ClipCode)) {
    Write-RunnerLog "Clipboard is empty. Copy a PowerShell script first, then run 'runps <Name>'." "ERROR"
    return
}

# Validate PowerShell syntax before saving or running
$SyntaxErrors = Test-PsSyntax -Code $ClipCode
if ($SyntaxErrors -and $SyntaxErrors.Count -gt 0) {
    Write-RunnerLog "Aborted: Clipboard does not contain valid PowerShell syntax." "ERROR"
    foreach ($e in $SyntaxErrors | Select-Object -First 3) {
        Write-Host "  Line $($e.Extent.StartLineNumber): $($e.Message)" -ForegroundColor Red
    }
    return
}

if ([string]::IsNullOrWhiteSpace($Name)) {
    $Name = "Script_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
}
if (-not $Name.EndsWith(".ps1")) { $Name = "$Name.ps1" }

$TargetPath = Join-Path $ScriptDir $Name

# Auto-backup if overwriting an existing script
if (Test-Path $TargetPath) {
    $BakName = "$($Name -replace '\.ps1$','')_$(Get-Date -Format 'yyyyMMdd_HHmmss').bak.ps1"
    Copy-Item -Path $TargetPath -Destination (Join-Path $BackupDir $BakName) -Force
    Write-RunnerLog "Backed up previous version to backups\$BakName" "WARN"
}

$ClipCode | Out-File -FilePath $TargetPath -Encoding UTF8
Unblock-File -Path $TargetPath -ErrorAction SilentlyContinue
Write-RunnerLog "Saved validated script to $TargetPath" "OK"

if (-not $SaveOnly) {
    Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$TargetPath`""
    Write-RunnerLog "Launched $Name in an isolated PowerShell window." "OK"
}
