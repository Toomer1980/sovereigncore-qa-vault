# PowerShell 5.1 pure-ASCII runner for upload JSON check, intricate report audit & next 20 modules
param(
    [int]$MaxModules = 20
)
$ErrorActionPreference = 'Continue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Root = 'C:\Users\toome\Desktop\SovereignCore'
$ModDir = Join-Path $Root 'Modules'
$RepDir = Join-Path $Root 'reports'
New-Item -ItemType Directory -Path $Root, $ModDir, $RepDir -Force | Out-Null
Set-Location $Root

$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:RCLONE_BIND = '0.0.0.0'

$b64Suite = "aW1wb3J0IGFyZ3BhcnNlCmltcG9ydCBkYXRldGltZSBhcyBkdAppbXBvcnQgZ2xvYgppbXBvcnQgaGFzaGxpYgppbXBvcnQg" +
    "anNvbgppbXBvcnQgb3MKaW1wb3J0IHNodXRpbAppbXBvcnQgc3FsaXRlMwppbXBvcnQgc3VicHJvY2VzcwppbXBvcnQgc3lz" +
    "CmltcG9ydCB1cmxsaWIucmVxdWVzdAoKCmRlZiBsb2NhbF9ub3coKToKICAgIHJldHVybiBkdC5kYXRldGltZS5ub3coKS5z" +
    "dHJmdGltZSgiJVktJW0tJWQgJUg6JU06JVMiKQoKCmRlZiB1dGNfbm93KCk6CiAgICByZXR1cm4gZHQuZGF0ZXRpbWUubm93" +
    "KGR0LnRpbWV6b25lLnV0Yykuc3RyZnRpbWUoIiVZLSVtLSVkVCVIOiVNOiVTWiIpCgoKZGVmIGluc3BlY3RfdXBsb2FkX2pz" +
    "b25fYW5kX3ZhdWx0KHJvb3RfZGlyLCBsb2dzKToKICAgIHN0YXRlX3BhdGggPSBvcy5wYXRoLmpvaW4ocm9vdF9kaXIsICJk" +
    "YXRhIiwgInlvdXR1YmVfdWx0cmFfNGQ1ZF91cGxvYWRzLmpzb24iKQogICAgZnVsbF9kaXIgPSBvcy5wYXRoLmpvaW4ocm9v" +
    "dF9kaXIsICJDb250ZW50X1ZhdWx0XzREX0Z1bGwiKQogICAgc2hvcnRfZGlyID0gb3MucGF0aC5qb2luKHJvb3RfZGlyLCAi" +
    "Q29udGVudF9WYXVsdF80RF9TaG9ydHMiKQoKICAgIGZ1bGxfZmlsZXMgPSBzb3J0ZWQoZ2xvYi5nbG9iKG9zLnBhdGguam9p" +
    "bihmdWxsX2RpciwgIioubXA0IikpKSBpZiBvcy5wYXRoLmlzZGlyKGZ1bGxfZGlyKSBlbHNlIFtdCiAgICBzaG9ydF9maWxl" +
    "cyA9IHNvcnRlZChnbG9iLmdsb2Iob3MucGF0aC5qb2luKHNob3J0X2RpciwgIioubXA0IikpKSBpZiBvcy5wYXRoLmlzZGly" +
    "KHNob3J0X2RpcikgZWxzZSBbXQoKICAgIGlmIG5vdCBvcy5wYXRoLmV4aXN0cyhzdGF0ZV9wYXRoKToKICAgICAgICBsb2dz" +
    "LmFwcGVuZCgiW1VQTE9BRCBKU09OXSBGaWxlIG1pc3NpbmcgYXQgZGF0YS95b3V0dWJlX3VsdHJhXzRkNWRfdXBsb2Fkcy5q" +
    "c29uLiIpCiAgICBlbHNlOgogICAgICAgIHNpemVfYiA9IG9zLnBhdGguZ2V0c2l6ZShzdGF0ZV9wYXRoKQogICAgICAgIHRy" +
    "eToKICAgICAgICAgICAgcmF3ID0ganNvbi5sb2FkKG9wZW4oc3RhdGVfcGF0aCwgInIiLCBlbmNvZGluZz0idXRmLTgtc2ln" +
    "IiwgZXJyb3JzPSJpZ25vcmUiKSkKICAgICAgICAgICAgaWYgaXNpbnN0YW5jZShyYXcsIGRpY3QpOgogICAgICAgICAgICAg" +
    "ICAga2V5cyA9IGxpc3QocmF3LmtleXMoKSkKICAgICAgICAgICAgICAgIHVwX21hcCA9IHJhdy5nZXQoInVwbG9hZGVkX2Zp" +
    "bGVzIikKICAgICAgICAgICAgICAgIHVwX2xpc3QgPSByYXcuZ2V0KCJ1cGxvYWRlZCIpCiAgICAgICAgICAgICAgICBzYW1w" +
    "bGVfa2V5cyA9IGxpc3QodXBfbWFwLmtleXMoKSlbOjVdIGlmIGlzaW5zdGFuY2UodXBfbWFwLCBkaWN0KSBlbHNlIFtdCiAg" +
    "ICAgICAgICAgICAgICBsaXN0X2NvdW50ID0gbGVuKHVwX2xpc3QpIGlmIGlzaW5zdGFuY2UodXBfbGlzdCwgbGlzdCkgZWxz" +
    "ZSAwCiAgICAgICAgICAgICAgICBtYXBfY291bnQgPSBsZW4odXBfbWFwKSBpZiBpc2luc3RhbmNlKHVwX21hcCwgZGljdCkg" +
    "ZWxzZSAwCiAgICAgICAgICAgICAgICBsb2dzLmFwcGVuZCgKICAgICAgICAgICAgICAgICAgICBmIltVUExPQUQgSlNPTl0g" +
    "dHlwZT1kaWN0IHwgYnl0ZXM9e3NpemVfYn0gfCB0b3Bfa2V5cz17a2V5c30gfCAiCiAgICAgICAgICAgICAgICAgICAgZiJ1" +
    "cGxvYWRlZF9maWxlc19jb3VudD17bWFwX2NvdW50fSB8IHVwbG9hZGVkX2xpc3RfY291bnQ9e2xpc3RfY291bnR9IgogICAg" +
    "ICAgICAgICAgICAgKQogICAgICAgICAgICAgICAgaWYgc2FtcGxlX2tleXM6CiAgICAgICAgICAgICAgICAgICAgbG9ncy5h" +
    "cHBlbmQoZiJbVVBMT0FEIEpTT04gU0FNUExFXSB7JywgJy5qb2luKHNhbXBsZV9rZXlzKX0iKQogICAgICAgICAgICBlbGlm" +
    "IGlzaW5zdGFuY2UocmF3LCBsaXN0KToKICAgICAgICAgICAgICAgIHNhbXBsZV9pdGVtcyA9IFtzdHIoeCkgZm9yIHggaW4g" +
    "cmF3Wzo1XV0KICAgICAgICAgICAgICAgIGxvZ3MuYXBwZW5kKGYiW1VQTE9BRCBKU09OXSB0eXBlPWxpc3QgfCBieXRlcz17" +
    "c2l6ZV9ifSB8IGxlbj17bGVuKHJhdyl9IHwgc2FtcGxlPXtzYW1wbGVfaXRlbXN9IikKICAgICAgICAgICAgZWxzZToKICAg" +
    "ICAgICAgICAgICAgIGxvZ3MuYXBwZW5kKGYiW1VQTE9BRCBKU09OXSB0eXBlPXt0eXBlKHJhdykuX19uYW1lX199IHwgYnl0" +
    "ZXM9e3NpemVfYn0iKQogICAgICAgIGV4Y2VwdCBFeGNlcHRpb24gYXMgZXhjOgogICAgICAgICAgICBsb2dzLmFwcGVuZChm" +
    "IltVUExPQUQgSlNPTiBFUlJPUl0gRmFpbGVkIHBhcnNpbmcgSlNPTiAoe3NpemVfYn0gYnl0ZXMpOiB7ZXhjfSIpCgogICAg" +
    "bG9ncy5hcHBlbmQoZiJbVkFVTFQgRklMRVNdIENvbnRlbnRfVmF1bHRfNERfRnVsbD17bGVuKGZ1bGxfZmlsZXMpfSBNUDQo" +
    "cykgfCBDb250ZW50X1ZhdWx0XzREX1Nob3J0cz17bGVuKHNob3J0X2ZpbGVzKX0gTVA0KHMpIikKICAgIGlmIHNob3J0X2Zp" +
    "bGVzOgogICAgICAgIGxvZ3MuYXBwZW5kKCJbVkFVTFQgU0hPUlRTIFNBTVBMRV0gIiArICIsICIuam9pbihvcy5wYXRoLmJh" +
    "c2VuYW1lKHgpIGZvciB4IGluIHNob3J0X2ZpbGVzWzozXSkpCiAgICBpZiBmdWxsX2ZpbGVzOgogICAgICAgIGxvZ3MuYXBw" +
    "ZW5kKCJbVkFVTFQgRlVMTCBTQU1QTEVdICIgKyAiLCAiLmpvaW4ob3MucGF0aC5iYXNlbmFtZSh4KSBmb3IgeCBpbiBmdWxs" +
    "X2ZpbGVzWzozXSkpCgoKZGVmIGNoZWNrX2ludHJpY2F0ZV9yZXBvcnQocm9vdF9kaXIsIGxvZ3MpOgogICAgcmVwX2ZpbGUg" +
    "PSBvcy5wYXRoLmpvaW4ocm9vdF9kaXIsICJyZXBvcnRzIiwgIlNvdmVyZWlnbkNvcmVfSW50cmljYXRlX1JlcG9ydC5tZCIp" +
    "CiAgICBpZiBub3Qgb3MucGF0aC5leGlzdHMocmVwX2ZpbGUpOgogICAgICAgIGxvZ3MuYXBwZW5kKCJbSU5UUklDQVRFIFJF" +
    "UE9SVF0gcmVwb3J0cy9Tb3ZlcmVpZ25Db3JlX0ludHJpY2F0ZV9SZXBvcnQubWQgbm90IGZvdW5kIHlldC4iKQogICAgICAg" +
    "IHJldHVybgogICAgdHh0ID0gb3BlbihyZXBfZmlsZSwgInIiLCBlbmNvZGluZz0idXRmLTgtc2lnIiwgZXJyb3JzPSJpZ25v" +
    "cmUiKS5yZWFkKCkuc3BsaXRsaW5lcygpCiAgICBub25femVybyA9IFtsbiBmb3IgbG4gaW4gdHh0IGlmICJyYz0iIGluIGxu" +
    "IGFuZCAicmM9MCIgbm90IGluIGxuXQogICAgbG9ncy5hcHBlbmQoZiJbSU5UUklDQVRFIFJFUE9SVF0gRm91bmQge2xlbih0" +
    "eHQpfSBsaW5lKHMpIHwgTm9uLXplcm8gcmMgZW50cmllcz17bGVuKG5vbl96ZXJvKX0iKQogICAgZm9yIGl0ZW0gaW4gbm9u" +
    "X3plcm9bOjZdOgogICAgICAgIGxvZ3MuYXBwZW5kKGYiW0lOVFJJQ0FURSBOT04tWkVST10ge2l0ZW19IikKCgpkZWYgcnVu" +
    "X25leHRfMjBfbW9kdWxlcyhyb290X2RpciwgbG9ncywgbWF4X21vZHM9MjApOgogICAgbW9kX2RpciA9IG9zLnBhdGguam9p" +
    "bihyb290X2RpciwgIk1vZHVsZXMiKQogICAgaWYgbm90IG9zLnBhdGguaXNkaXIobW9kX2Rpcik6CiAgICAgICAgbG9ncy5h" +
    "cHBlbmQoIltORVhULTIwIE1PRFVMRVNdIE1vZHVsZXMgZGlyZWN0b3J5IG5vdCBmb3VuZC4iKQogICAgICAgIHJldHVybgoK" +
    "ICAgIHNraXBfbmFtZXMgPSB7CiAgICAgICAgInNvdmVyZWlnbl9uZXh0MjBfc3VpdGUucHkiLAogICAgICAgICJzb3ZlcmVp" +
    "Z25faW50cmljYXRlX3N1aXRlLnB5IiwKICAgICAgICAic292ZXJlaWduX2NsZWFuX3J1bm5lci5weSIsCiAgICAgICAgInpl" +
    "cm9fY2xpY2tfb21lZ2FfcnVubmVyLnB5IiwKICAgICAgICAiYjJiX2NsaWVudF9hY3F1aXNpdGlvbl9lbmdpbmUucHkiLAog" +
    "ICAgfQoKICAgIGNhbmRpZGF0ZXMgPSBbXQogICAgZm9yIHAgaW4gc29ydGVkKGdsb2IuZ2xvYihvcy5wYXRoLmpvaW4obW9k" +
    "X2RpciwgIioucHkiKSkpOgogICAgICAgIGJuYW1lID0gb3MucGF0aC5iYXNlbmFtZShwKQogICAgICAgIGlmIGJuYW1lLnN0" +
    "YXJ0c3dpdGgoIl9fIikgb3IgYm5hbWUgaW4gc2tpcF9uYW1lczoKICAgICAgICAgICAgY29udGludWUKICAgICAgICBjYW5k" +
    "aWRhdGVzLmFwcGVuZChwKQoKICAgIHNlbGVjdGVkID0gY2FuZGlkYXRlc1s6bWF4X21vZHNdCiAgICBsb2dzLmFwcGVuZChm" +
    "IltORVhULTIwIE1PRFVMRVNdIFRvdGFsIGNhbmRpZGF0ZSBtb2R1bGVzPXtsZW4oY2FuZGlkYXRlcyl9IHwgRXhlY3V0aW5n" +
    "IHVwIHRvIHtsZW4oc2VsZWN0ZWQpfS4iKQoKICAgIGZvciBpZHgsIG1wIGluIGVudW1lcmF0ZShzZWxlY3RlZCwgc3RhcnQ9" +
    "MSk6CiAgICAgICAgcmVsID0gb3MucGF0aC5yZWxwYXRoKG1wLCByb290X2RpcikKICAgICAgICAjIEZpcnN0IGNoZWNrIHN5" +
    "bnRheCB3aXRoIHB5X2NvbXBpbGUgc28gYnJva2VuIGZpbGVzIGFyZSBmbGFnZ2VkIGNsZWFubHkKICAgICAgICBjaGsgPSBz" +
    "dWJwcm9jZXNzLnJ1bihbc3lzLmV4ZWN1dGFibGUsICItbSIsICJweV9jb21waWxlIiwgbXBdLCBjd2Q9cm9vdF9kaXIsIGNh" +
    "cHR1cmVfb3V0cHV0PVRydWUsIHRleHQ9VHJ1ZSwgY2hlY2s9RmFsc2UpCiAgICAgICAgaWYgY2hrLnJldHVybmNvZGUgIT0g" +
    "MDoKICAgICAgICAgICAgZXJyX2xuID0gKChjaGsuc3RkZXJyIG9yICIiKS5zdHJpcCgpLnNwbGl0bGluZXMoKSBvciBbInN5" +
    "bnRheC9jb21waWxlIGVycm9yIl0pWy0xXQogICAgICAgICAgICBsb2dzLmFwcGVuZChmIlt7aWR4OjAyZH0ve2xlbihzZWxl" +
    "Y3RlZCk6MDJkfSB7cmVsfV0gQ09NUElMRV9FUlIgLT4ge2Vycl9sbn0iKQogICAgICAgICAgICBjb250aW51ZQoKICAgICAg" +
    "ICBwcm9jID0gc3VicHJvY2Vzcy5ydW4oW3N5cy5leGVjdXRhYmxlLCBtcF0sIGN3ZD1yb290X2RpciwgY2FwdHVyZV9vdXRw" +
    "dXQ9VHJ1ZSwgdGV4dD1UcnVlLCBjaGVjaz1GYWxzZSkKICAgICAgICBvdXRfdGFpbCA9ICIgfCAiLmpvaW4oKHByb2Muc3Rk" +
    "b3V0IG9yICIiKS5zdHJpcCgpLnNwbGl0bGluZXMoKVstMjpdKQogICAgICAgIGVycl90YWlsID0gIiB8ICIuam9pbigocHJv" +
    "Yy5zdGRlcnIgb3IgIiIpLnN0cmlwKCkuc3BsaXRsaW5lcygpWy0yOl0pCiAgICAgICAgbGluZSA9IGYiW3tpZHg6MDJkfS97" +
    "bGVuKHNlbGVjdGVkKTowMmR9IHtyZWx9XSByYz17cHJvYy5yZXR1cm5jb2RlfSIKICAgICAgICBpZiBvdXRfdGFpbDoKICAg" +
    "ICAgICAgICAgbGluZSArPSBmIiB8IHtvdXRfdGFpbH0iCiAgICAgICAgaWYgcHJvYy5yZXR1cm5jb2RlICE9IDAgYW5kIGVy" +
    "cl90YWlsOgogICAgICAgICAgICBsaW5lICs9IGYiIHwgZXJyOiB7ZXJyX3RhaWx9IgogICAgICAgIGxvZ3MuYXBwZW5kKGxp" +
    "bmUpCgoKZGVmIHByb2JlX2FuZF9zbmFwc2hvdChyb290X2RpciwgbG9ncyk6CiAgICBmb3IgZXAgaW4gKCIvc3RvcmUiLCAi" +
    "L2FwaS9leGVjLXRlbGVtZXRyeSIsICIvYXBpL2xpdmUtcHVsc2UiKToKICAgICAgICBzYyA9IDAKICAgICAgICB0cnk6CiAg" +
    "ICAgICAgICAgIHdpdGggdXJsbGliLnJlcXVlc3QudXJsb3BlbigiaHR0cDovLzEyNy4wLjAuMTo4MDAwIiArIGVwLCB0aW1l" +
    "b3V0PTMpIGFzIHI6CiAgICAgICAgICAgICAgICBzYyA9IHIuZ2V0Y29kZSgpCiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoK" +
    "ICAgICAgICAgICAgc2MgPSAwCiAgICAgICAgbG9ncy5hcHBlbmQoZiJbUFJPQkUgMTI3LjAuMC4xOjgwMDB7ZXB9XSBIVFRQ" +
    "IHtzY30iKQoKICAgIHNuYXBfcm9vdCA9IG9zLnBhdGguam9pbihyb290X2RpciwgImJhY2t1cHMiLCAibmV4dDIwX3NuYXBz" +
    "aG90cyIpCiAgICBvcy5tYWtlZGlycyhzbmFwX3Jvb3QsIGV4aXN0X29rPVRydWUpCiAgICBzbmFwX2RpciA9IG9zLnBhdGgu" +
    "am9pbihzbmFwX3Jvb3QsICJzbmFwXyIgKyBkdC5kYXRldGltZS5ub3coKS5zdHJmdGltZSgiJVklbSVkXyVIJU0lUyIpKQog" +
    "ICAgb3MubWFrZWRpcnMoc25hcF9kaXIsIGV4aXN0X29rPVRydWUpCiAgICBpdGVtcyA9IFtdCiAgICBmb3IgcmVsIGluICgi" +
    "LmVudiIsICJjb25maWcvbWVyY2hfY2F0YWxvZy5qc29uIiwgImNvbmZpZy9wdWJsaWNfdXJsLnR4dCIsICJkYXRhL3lvdXR1" +
    "YmVfdWx0cmFfNGQ1ZF91cGxvYWRzLmpzb24iKToKICAgICAgICBzcmMgPSBvcy5wYXRoLmpvaW4ocm9vdF9kaXIsIHJlbCkK" +
    "ICAgICAgICBpZiBvcy5wYXRoLmV4aXN0cyhzcmMpOgogICAgICAgICAgICBmbGF0ID0gcmVsLnJlcGxhY2UoIi8iLCAiXyIp" +
    "LnJlcGxhY2UoIlxcIiwgIl8iKQogICAgICAgICAgICBkc3QgPSBvcy5wYXRoLmpvaW4oc25hcF9kaXIsIGZsYXQpCiAgICAg" +
    "ICAgICAgIHNodXRpbC5jb3B5MihzcmMsIGRzdCkKICAgICAgICAgICAgaDE2ID0gaGFzaGxpYi5zaGEyNTYob3Blbihkc3Qs" +
    "ICJyYiIpLnJlYWQoKSkuaGV4ZGlnZXN0KClbOjE2XQogICAgICAgICAgICBpdGVtcy5hcHBlbmQoeyJyZWwiOiByZWwsICJz" +
    "dG9yZWQiOiBmbGF0LCAic2hhMjU2XzE2IjogaDE2fSkKICAgIGpzb24uZHVtcCh7ImxvY2FsIjogbG9jYWxfbm93KCksICJ1" +
    "dGMiOiB1dGNfbm93KCksICJmaWxlcyI6IGl0ZW1zfSwgb3Blbihvcy5wYXRoLmpvaW4oc25hcF9kaXIsICJtYW5pZmVzdC5q" +
    "c29uIiksICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiksIGluZGVudD0yKQogICAgc25hcHMgPSBzb3J0ZWQoZ2xvYi5nbG9iKG9z" +
    "LnBhdGguam9pbihzbmFwX3Jvb3QsICJzbmFwXyoiKSkpCiAgICBmb3Igb2xkX3MgaW4gc25hcHNbOi01XToKICAgICAgICBz" +
    "aHV0aWwucm10cmVlKG9sZF9zLCBpZ25vcmVfZXJyb3JzPVRydWUpCiAgICBsb2dzLmFwcGVuZChmIltTTkFQU0hPVF0gQXJj" +
    "aGl2ZWQge2xlbihpdGVtcyl9IGZpbGUocykgaW4ge29zLnBhdGguYmFzZW5hbWUoc25hcF9kaXIpfSAoa2VwdCBuZXdlc3Qg" +
    "NSkuIikKCgpkZWYgbWFpbigpOgogICAgYXAgPSBhcmdwYXJzZS5Bcmd1bWVudFBhcnNlcihkZXNjcmlwdGlvbj0iTmV4dC0y" +
    "MCBtb2R1bGUgYXVkaXQgYW5kIHVwbG9hZCBKU09OIGluc3BlY3RvciIpCiAgICBhcC5hZGRfYXJndW1lbnQoIi0tcm9vdCIs" +
    "IGRlZmF1bHQ9ciJDOlxVc2Vyc1x0b29tZVxEZXNrdG9wXFNvdmVyZWlnbkNvcmUiKQogICAgYXAuYWRkX2FyZ3VtZW50KCIt" +
    "LW1heC1tb2R1bGVzIiwgdHlwZT1pbnQsIGRlZmF1bHQ9MjApCiAgICBhcmdzID0gYXAucGFyc2VfYXJncygpCgogICAgcm9v" +
    "dF9kaXIgPSBhcmdzLnJvb3QKICAgIG9zLm1ha2VkaXJzKHJvb3RfZGlyLCBleGlzdF9vaz1UcnVlKQogICAgb3MuY2hkaXIo" +
    "cm9vdF9kaXIpCiAgICByZXBfZGlyID0gb3MucGF0aC5qb2luKHJvb3RfZGlyLCAicmVwb3J0cyIpCiAgICBvcy5tYWtlZGly" +
    "cyhyZXBfZGlyLCBleGlzdF9vaz1UcnVlKQoKICAgIGxvZ3MgPSBbZiJbU1RBUlRdIExvY2FsPXtsb2NhbF9ub3coKX0gfCBV" +
    "VEM9e3V0Y19ub3coKX0gfCBNYXhNb2R1bGVzPXthcmdzLm1heF9tb2R1bGVzfSJdCiAgICBpbnNwZWN0X3VwbG9hZF9qc29u" +
    "X2FuZF92YXVsdChyb290X2RpciwgbG9ncykKICAgIGNoZWNrX2ludHJpY2F0ZV9yZXBvcnQocm9vdF9kaXIsIGxvZ3MpCiAg" +
    "ICBydW5fbmV4dF8yMF9tb2R1bGVzKHJvb3RfZGlyLCBsb2dzLCBtYXhfbW9kcz1hcmdzLm1heF9tb2R1bGVzKQogICAgcHJv" +
    "YmVfYW5kX3NuYXBzaG90KHJvb3RfZGlyLCBsb2dzKQoKICAgIHJlcG9ydF9wYXRoID0gb3MucGF0aC5qb2luKHJlcF9kaXIs" +
    "ICJTb3ZlcmVpZ25Db3JlX05leHQyMF9BdWRpdF9SZXBvcnQubWQiKQogICAgbWRfbGluZXMgPSBbIiMgU292ZXJlaWduQ29y" +
    "ZSBOZXh0LTIwIE1vZHVsZXMgJiBVcGxvYWQgQXVkaXQgUmVwb3J0IiwgIiIsICIjIyBMb2ciLCAiIl0gKyBbZiItIHt4fSIg" +
    "Zm9yIHggaW4gbG9nc10KICAgIG9wZW4ocmVwb3J0X3BhdGgsICJ3IiwgZW5jb2Rpbmc9InV0Zi04IiwgbmV3bGluZT0iXG4i" +
    "KS53cml0ZSgiXG4iLmpvaW4obWRfbGluZXMpICsgIlxuIikKICAgIHByaW50KGYiW1JFUE9SVF0gV3JvdGUge3JlcG9ydF9w" +
    "YXRofSIpCgoKaWYgX19uYW1lX18gPT0gIl9fbWFpbl9fIjoKICAgIG1haW4oKQo="
$pyTarget = Join-Path $ModDir 'sovereign_next20_suite.py'
[System.IO.File]::WriteAllBytes($pyTarget, [System.Convert]::FromBase64String($b64Suite))

python $pyTarget --root $Root --max-modules $MaxModules

if (Get-Command rclone -ErrorAction SilentlyContinue) {
    try {
        rclone copy $RepDir 'gdrive:Oracle_Audit_2026/reports' --update --bind 0.0.0.0 | Out-Null
        Write-Host '[DRIVE] Synced reports.'
    } catch {
        Write-Host ('[DRIVE NOTE] ' + $_.Exception.Message)
    }
}

if (Get-Command git -ErrorAction SilentlyContinue) {
    try {
        git add -A
        $staged = git diff --cached --name-only
        if ($staged) {
            git commit -m 'Audit upload JSON, intricate report & execute next 20 modules'
            $br = (git rev-parse --abbrev-ref HEAD).Trim()
            git push -u origin $br
        }
    } catch {
        Write-Host ('[GIT NOTE] ' + $_.Exception.Message)
    }
}

Write-Host ('[DONE] Review ' + (Join-Path $RepDir 'SovereignCore_Next20_Audit_Report.md'))
