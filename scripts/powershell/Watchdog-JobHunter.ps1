$RootDir = "C:\Users\toome\Desktop\SovereignCore\JobHunter"
while ($true) {
    try { $null = Invoke-RestMethod "http://127.0.0.1:11434/api/tags" -TimeoutSec 4 } catch {
        $o = Get-Command ollama -ErrorAction SilentlyContinue
        if ($o) { Start-Process $o.Source "serve" -WindowStyle Hidden; Start-Sleep 5 }
    }
    $p = Start-Process python -ArgumentList "`"$RootDir\bin\jobhunter_core.py`" watch" -Wait -NoNewWindow -PassThru
    if ($p.ExitCode -in 0, 2) { break }
    Start-Sleep 20
}