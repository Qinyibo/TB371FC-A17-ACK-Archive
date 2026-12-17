param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$out = 'D:\capture\test-106\probe'
New-Item -ItemType Directory -Force -Path $out | Out-Null
function Sh($c) { (& $adb -P $Port shell $c 2>&1) -join "`n" }

Write-Host ('uptime = ' + (Sh 'cat /proc/uptime'))
Write-Host '--- services ---'
Write-Host ('sf      = ' + (Sh 'getprop init.svc.surfaceflinger'))
Write-Host ('zygote  = ' + (Sh 'getprop init.svc.zygote'))
Write-Host ('bootani = ' + (Sh 'getprop init.svc.bootanim'))
Write-Host ('sysui   = ' + (Sh 'getprop init.svc.systemui'))
Write-Host ('boot    = ' + (Sh 'getprop sys.boot_completed'))
Write-Host ('egl     = ' + (Sh 'getprop ro.hardware.egl'))

Write-Host ''
Write-Host '--- allocator / composer ---'
& $adb -P $Port shell service list > (Join-Path $out 'services.txt') 2>&1
Get-Content (Join-Path $out 'services.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'allocator|composer|SurfaceFlinger' | ForEach-Object { $_.Line }

Write-Host ''
Write-Host '--- latest crash ---'
& $adb -P $Port shell logcat -d -b crash -t 120 > (Join-Path $out 'crash.txt') 2>&1
Get-Content (Join-Path $out 'crash.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'Abort message|Cmdline:' | Select-Object -Last 8 | ForEach-Object { $_.Line }

Write-Host ''
Write-Host '--- screencap ---'
& $adb -P $Port shell screencap -p /data/local/tmp/shot.png 2>&1
Write-Host (Sh 'ls -l /data/local/tmp/shot.png')

Write-Host ''
Write-Host '--- gmu / adreno errors ---'
& $adb -P $Port shell dmesg > (Join-Path $out 'dmesg3.txt') 2>&1
Get-Content (Join-Path $out 'dmesg3.txt') -ErrorAction SilentlyContinue |
    Select-String -Pattern 'gmu|adreno|a6xx|smmu|fault' |
    Select-Object -Last 15 | ForEach-Object { $_.Line }
