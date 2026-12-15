<#
.SYNOPSIS
    SovereignCore Deep Record & Photo OCR Miner (Native PowerShell 5.1 - Zero Dependencies)
.PARAMETER MaxOcrImages
    Maximum local images to OCR (newest + likely document names prioritized). Default: 300.
.PARAMETER SkipBrowserTabs
    Skip opening Hotmail, OneDrive, Google Photos, and Google Drive tabs in Edge.
#>
param(
    [int]$MaxOcrImages = 300,
    [switch]$SkipBrowserTabs
)

$ErrorActionPreference = "SilentlyContinue"
$LogDir     = "C:\Users\toome\Desktop\SovereignCore\JobHunter\logs"
if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }
$ReportPath = Join-Path $LogDir "found_records_deep_report.txt"
$JsonPath   = Join-Path $LogDir "found_records_deep_report.json"

Add-Type -AssemblyName System.IO.Compression.FileSystem

# 1. Initialize Built-in Windows 10/11 WinRT OCR Engine (Graceful Fallback)
$OcrReady  = $false
$OcrEngine = $null
$AsTaskGen = $null
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
    [Windows.Storage.FileAccessMode, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
    [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime] | Out-Null
    [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
    [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime] | Out-Null
    [Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime] | Out-Null
    [Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType = WindowsRuntime] | Out-Null

    $AsTaskGen = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]

    $OcrEngine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($OcrEngine -and $AsTaskGen) { $OcrReady = $true }
} catch {
    $OcrReady = $false
}

function Invoke-WinRTAsync($WinRtTask, [Type]$ResultType) {
    $netTask = $AsTaskGen.MakeGenericMethod($ResultType).Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

function Read-ImageOcr([string]$ImagePath) {
    if (-not $OcrReady) { return "" }
    $stream = $null
    $bitmap = $null
    try {
        $sf      = Invoke-WinRTAsync ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
        $stream  = Invoke-WinRTAsync ($sf.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        $decoder = Invoke-WinRTAsync ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap  = Invoke-WinRTAsync ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $res     = Invoke-WinRTAsync ($OcrEngine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        return $res.Text
    } catch {
        return ""
    } finally {
        if ($bitmap) { $bitmap.Dispose() }
        if ($stream) { $stream.Dispose() }
    }
}

function Test-IsCloudPlaceholder($FileInfo) {
    $attr = [int]$FileInfo.Attributes
    # Offline (0x1000) | RecallOnOpen (0x40000) | RecallOnDataAccess (0x400000)
    return (($attr -band 0x1000) -ne 0) -or (($attr -band 0x40000) -ne 0) -or (($attr -band 0x400000) -ne 0)
}

function Get-SnippetAndYears([string]$Text, [string]$Pattern) {
    $m = [regex]::Match($Text, $Pattern, "IgnoreCase")
    if (-not $m.Success) { return $null }
    $start = [Math]::Max(0, $m.Index - 90)
    $len   = [Math]::Min($Text.Length - $start, 240)
    $snip  = ($Text.Substring($start, $len) -replace '[\r\n\t]+', ' ' -replace '\s{2,}', ' ').Trim()
    $years = ([regex]::Matches($Text, '\b(199[5-9]|20[0-2][0-9])\b') | ForEach-Object { $_.Value } | Sort-Object -Unique) -join ", "
    return [PSCustomObject]@{
        Keyword = $m.Value
        Years   = $years
        Snippet = $snip
    }
}

# 2. Target Roots (User Folders + OneDrive + LocalAI_Core + Mounted USB/External Drives)
$Roots = New-Object System.Collections.Generic.List[string]
@(
    "$env:USERPROFILE\OneDrive",
    "$env:USERPROFILE\Desktop",
    "$env:USERPROFILE\Documents",
    "$env:USERPROFILE\Downloads",
    "$env:USERPROFILE\Pictures",
    "$env:USERPROFILE\LocalAI_Core"
) | Where-Object { Test-Path $_ } | ForEach-Object { $Roots.Add($_) }

Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Name -notin @("C") -and (Test-Path $_.Root) } | ForEach-Object {
    $Roots.Add($_.Root)
}

$NameRegex    = "resume|cv|dd214|dd-214|coast|uscg|military|veteran|morrisville|binghamton|suny|empire|transcript|diploma|degree|w2|w-2|1099|tax|emt|nremt|relief|conduct|certificate|work|history|career|sba|paystub|offer"
$ContentRegex = "Coast Guard|USCG|DD-?214|Morrisville|Binghamton|Empire State|Bachelor|Associate|B\.?A\.?S\.?|Transcript|Diploma|Certificate of Good Conduct|Certificate of Relief|Work History|Employment History|W-2|NREMT|Honorable Discharge|Petty Officer|Seaman"
$SkipRegex    = "\\JobHunter\\|\\JobEngine\\|\\node_modules\\|\\.git\\|\\__pycache__\\|\\AppData\\|\\Windows\\|\\Program Files|\\\$RECYCLE\.BIN\\"

$Results     = New-Object System.Collections.Generic.List[object]
$OcrQueue    = New-Object System.Collections.Generic.List[object]
$CloudOnly   = New-Object System.Collections.Generic.List[string]
$ImgFolders  = @{}

Write-Host "`n==========================================================================" -ForegroundColor Cyan
Write-Host "  SOVEREIGNCORE :: DEEP RECORD & PHOTO OCR MINER" -ForegroundColor Cyan
Write-Host "  Windows WinRT OCR: $(if ($OcrReady) {'ONLINE'} else {'UNAVAILABLE (text/filename scan only)'})" -ForegroundColor $(if ($OcrReady) {'Green'} else {'Yellow'})
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host "Scanning roots: $($Roots -join ' | ')" -ForegroundColor Gray

foreach ($Root in $Roots) {
    $Files = Get-ChildItem -Path $Root -Recurse -File | Where-Object { $_.FullName -notmatch $SkipRegex }
    foreach ($f in $Files) {
        $ext = $f.Extension.ToLower()
        $isCloud = Test-IsCloudPlaceholder $f

        # Track image/PDF folders
        if ($ext -in ".jpg",".jpeg",".png",".heic",".pdf") {
            $dir = $f.DirectoryName
            if (-not $ImgFolders.ContainsKey($dir)) { $ImgFolders[$dir] = 0 }
            $ImgFolders[$dir]++
        }

        # A. Filename Match (Works on both local AND cloud-only OneDrive placeholders)
        if ($f.Name -match $NameRegex) {
            $tag = if ($isCloud) { "ONEDRIVE_CLOUD_FILENAME" } else { "FILENAME" }
            $obj = [PSCustomObject]@{
                Type    = $tag
                Date    = $f.LastWriteTime.ToString("yyyy-MM-dd")
                SizeKB  = [math]::Round($f.Length / 1KB, 1)
                Keyword = ([regex]::Match($f.Name, $NameRegex, "IgnoreCase")).Value
                Years   = ""
                Path    = $f.FullName
                Snippet = ""
            }
            $Results.Add($obj)
            if ($isCloud) { $CloudOnly.Add($f.FullName) }
            Write-Host "[$tag] $($obj.Date) | $($obj.SizeKB) KB | $($obj.Path)" -ForegroundColor Green
        }

        # Skip reading bytes of cloud-only placeholders to protect Frontier DSL bandwidth
        if ($isCloud) { continue }

        # B. Queue Local Images for Native Windows OCR
        if ($OcrReady -and $ext -in ".jpg",".jpeg",".png" -and $f.Length -gt 8KB -and $f.Length -lt 15MB) {
            $prio = if ($f.Name -match "scan|doc|cert|screenshot|resume|dd|tax|w2|school|college|emt|img_|pxl_") { 1 } else { 2 }
            $OcrQueue.Add([PSCustomObject]@{ Priority = $prio; Time = $f.LastWriteTime; File = $f })
            continue
        }

        # C. Plain Text / Code / HTML / CSV / JSON / RTF Content Scan
        if ($ext -in ".txt",".md",".csv",".json",".html",".htm",".rtf",".xml" -and $f.Length -lt 5MB) {
            $raw = [System.IO.File]::ReadAllText($f.FullName)
            $hit = Get-SnippetAndYears -Text $raw -Pattern $ContentRegex
            if ($hit) {
                $obj = [PSCustomObject]@{
                    Type    = "TEXT_CONTENT"
                    Date    = $f.LastWriteTime.ToString("yyyy-MM-dd")
                    SizeKB  = [math]::Round($f.Length / 1KB, 1)
                    Keyword = $hit.Keyword
                    Years   = $hit.Years
                    Path    = $f.FullName
                    Snippet = $hit.Snippet
                }
                $Results.Add($obj)
                Write-Host "[TEXT HIT: $($hit.Keyword)] $($obj.Path) | Years: $($hit.Years)" -ForegroundColor Yellow
            }
        }
        # D. Word (.docx) & Excel (.xlsx) XML Scan (Zero Office Dependency)
        elseif ($ext -in ".docx",".xlsx" -and $f.Length -lt 15MB) {
            try {
                $zip = [System.IO.Compression.ZipFile]::OpenRead($f.FullName)
                $entryName = if ($ext -eq ".docx") { "word/document.xml" } else { "xl/sharedStrings.xml" }
                $entry = $zip.GetEntry($entryName)
                if ($entry) {
                    $sr = New-Object System.IO.StreamReader($entry.Open())
                    $xmlTxt = $sr.ReadToEnd() -replace '<[^>]+>', ' '
                    $sr.Close()
                    $hit = Get-SnippetAndYears -Text $xmlTxt -Pattern $ContentRegex
                    if ($hit) {
                        $obj = [PSCustomObject]@{
                            Type    = "$($ext.TrimStart('.').ToUpper())_CONTENT"
                            Date    = $f.LastWriteTime.ToString("yyyy-MM-dd")
                            SizeKB  = [math]::Round($f.Length / 1KB, 1)
                            Keyword = $hit.Keyword
                            Years   = $hit.Years
                            Path    = $f.FullName
                            Snippet = $hit.Snippet
                        }
                        $Results.Add($obj)
                        Write-Host "[$($obj.Type): $($hit.Keyword)] $($obj.Path) | Years: $($hit.Years)" -ForegroundColor Yellow
                    }
                }
                $zip.Dispose()
            } catch {}
        }
        # E. PDF Uncompressed Stream Text Scan
        elseif ($ext -eq ".pdf" -and $f.Length -lt 15MB) {
            try {
                $bytes = [System.IO.File]::ReadAllBytes($f.FullName)
                $ascii = [System.Text.Encoding]::ASCII.GetString($bytes)
                $hit = Get-SnippetAndYears -Text $ascii -Pattern $ContentRegex
                if ($hit) {
                    $obj = [PSCustomObject]@{
                        Type    = "PDF_TEXT"
                        Date    = $f.LastWriteTime.ToString("yyyy-MM-dd")
                        SizeKB  = [math]::Round($f.Length / 1KB, 1)
                        Keyword = $hit.Keyword
                        Years   = $hit.Years
                        Path    = $f.FullName
                        Snippet = $hit.Snippet
                    }
                    $Results.Add($obj)
                    Write-Host "[PDF HIT: $($hit.Keyword)] $($obj.Path) | Years: $($hit.Years)" -ForegroundColor Yellow
                }
            } catch {}
        }
    }
}

# 3. Execute Native Windows OCR on Local Photos & Screenshots
if ($OcrReady -and $OcrQueue.Count -gt 0) {
    $Selected = $OcrQueue | Sort-Object Priority, @{Expression="Time"; Descending=$true} | Select-Object -First $MaxOcrImages
    Write-Host "`n[OCR PHASE] Scanning $($Selected.Count) of $($OcrQueue.Count) local photos/screenshots for text..." -ForegroundColor Cyan
    $idx = 0
    foreach ($item in $Selected) {
        $idx++
        if ($idx % 25 -eq 0) { Write-Host "  ...OCR progress: $idx / $($Selected.Count)" -ForegroundColor DarkGray }
        $ocrTxt = Read-ImageOcr $item.File.FullName
        if ($ocrTxt) {
            $hit = Get-SnippetAndYears -Text $ocrTxt -Pattern $ContentRegex
            if ($hit) {
                $obj = [PSCustomObject]@{
                    Type    = "PHOTO_OCR_HIT"
                    Date    = $item.File.LastWriteTime.ToString("yyyy-MM-dd")
                    SizeKB  = [math]::Round($item.File.Length / 1KB, 1)
                    Keyword = $hit.Keyword
                    Years   = $hit.Years
                    Path    = $item.File.FullName
                    Snippet = $hit.Snippet
                }
                $Results.Add($obj)
                Write-Host "[PHOTO OCR HIT: $($hit.Keyword)] $($obj.Path) | Years: $($hit.Years)" -ForegroundColor Magenta
            }
        }
    }
}

# 4. Build Clean Human-Readable Report + JSON Export
$Lines = New-Object System.Collections.Generic.List[string]
$Lines.Add("================================================================================")
$Lines.Add("  SOVEREIGNCORE DEEP RECORD & PHOTO OCR REPORT - $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
$Lines.Add("  Total Hits: $($Results.Count) | OCR Engine: $(if ($OcrReady) {'ACTIVE'} else {'OFF'}) | Images Queued: $($OcrQueue.Count)")
$Lines.Add("================================================================================")
$Lines.Add("")
$Lines.Add("CLOUD SEARCH QUERIES TO PASTE INTO HOTMAIL / ONEDRIVE TABS:")
$Lines.Add('  Query 1 (Military):  "Coast Guard" OR USCG OR DD214 OR "DD-214"')
$Lines.Add('  Query 2 (Education): Morrisville OR Binghamton OR transcript OR diploma OR FAFSA')
$Lines.Add('  Query 3 (Jobs/Cert): resume OR "W-2" OR Indeed OR "offer letter" OR "Good Conduct" OR "Relief from Disabilities"')
$Lines.Add("")
$Lines.Add("=== VERIFIED LOCAL & OCR MATCHES ===")

if ($Results.Count -eq 0) {
    $Lines.Add("  No matching local files or OCR hits detected in scanned folders.")
} else {
    foreach ($r in ($Results | Sort-Object Type, Date -Descending)) {
        $Lines.Add("[$($r.Type)] $($r.Date) | Match: $($r.Keyword) | Years: $($r.Years)")
        $Lines.Add("  File: $($r.Path)")
        if ($r.Snippet) { $Lines.Add("  Text: $($r.Snippet)") }
        $Lines.Add("")
    }
}

if ($CloudOnly.Count -gt 0) {
    $Lines.Add("=== ONEDRIVE CLOUD-ONLY FILES (Right-click -> 'Always keep on this device' to scan contents) ===")
    foreach ($c in $CloudOnly) { $Lines.Add("  $c") }
    $Lines.Add("")
}

$Lines.Add("=== TOP PHOTO / PDF FOLDERS ON THIS PC ===")
$ImgFolders.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 15 | ForEach-Object {
    $Lines.Add("  $($_.Value) files -> $($_.Key)")
}

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllLines($ReportPath, $Lines, $Utf8NoBom)
[System.IO.File]::WriteAllText($JsonPath, ($Results | ConvertTo-Json -Depth 4), $Utf8NoBom)

# Copy report to clipboard so you can paste results straight back into Gemini
($Lines -join "`r`n") | Set-Clipboard
Write-Host "`n[DONE] Report saved to: $ReportPath" -ForegroundColor Green
Write-Host "[CLIPBOARD] Full report copied to clipboard (ready to Ctrl+V)." -ForegroundColor Cyan

# 5. Open 4 Targeted Cloud Tabs in Edge (Lightweight for 7.82 GB RAM)
if (-not $SkipBrowserTabs) {
    $Edge = @(
        "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
        "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
        "$env:LOCALAPPDATA\Microsoft\Edge\Application\msedge.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1

    $CloudUrls = @(
        "https://outlook.live.com/mail/0/",
        "https://onedrive.live.com/",
        "https://photos.google.com/search/Coast%20Guard%20OR%20Morrisville%20OR%20Binghamton%20OR%20Certificate%20OR%20Resume",
        "https://drive.google.com/drive/search?q=modified:2026-07-07"
    )
    Write-Host "[BROWSER] Launching 4 cloud search tabs (Hotmail, OneDrive, Google Photos OCR, Google Drive Jul-7 Scans)..." -ForegroundColor Cyan
    foreach ($u in $CloudUrls) {
        if ($Edge) { Start-Process -FilePath $Edge -ArgumentList $u }
        else { Start-Process $u }
        Start-Sleep -Milliseconds 600
    }
}

Start-Process notepad.exe -ArgumentList "`"$ReportPath`""