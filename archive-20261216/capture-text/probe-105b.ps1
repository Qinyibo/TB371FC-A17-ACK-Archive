param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$out = 'D:\capture\test-105\probe'
New-Item -ItemType Directory -Force -Path $out | Out-Null
function Dump($name, $cmd) { & $adb -P $Port shell $cmd > (Join-Path $out "$name.txt") 2>&1 }

Dump 'crash'      'logcat -d -b crash -t 200'
Dump 'services'   'service list'
Dump 'props'      'getprop'
Dump 'ps'         'ps -A -o NAME,PID'

Write-Host '=== crash buffer: first fatal lines ==='
Get-Content (Join-Path $out 'crash.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'FATAL|Abort message|signal|F DEBUG|beginning of' |
    Select-Object -First 25 | ForEach-Object { $_.Line }

Write-Host ''
Write-Host '=== allocator / composer services ==='
Get-Content (Join-Path $out 'services.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'allocator|composer|SurfaceFlinger|graphics' |
    Select-Object -First 15 | ForEach-Object { $_.Line }

Write-Host ''
Write-Host '=== zygote/system_server procs ==='
Get-Content (Join-Path $out 'ps.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'zygote|system_server|surfaceflinger|bootanim|audioserver' |
    ForEach-Object { $_.Line }
