param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
function Sh($c) { (& $adb -P $Port shell $c 2>&1) -join "`n" }
function Q($c) { & $adb -P $Port shell $c 2>&1 | Out-Null }

Write-Host '=== BEFORE: drm + component state ==='
Write-Host (Sh 'ls /sys/class/drm')
Write-Host (Sh 'ls -l /sys/bus/platform/devices/3d00000.gpu/driver')
Q 'dmesg | tail -40 > /data/local/tmp/dmesg-before.txt'

Write-Host ''
Write-Host '=== unbind GPU ==='
Q 'echo 3d00000.gpu > /sys/bus/platform/drivers/adreno/unbind'
Start-Sleep -Seconds 3
Write-Host ('drm after unbind: ' + (Sh 'ls /sys/class/drm'))

Write-Host ''
Write-Host '=== bind GPU (should request a650_sqe.fw / a650_gmu.bin / zap) ==='
Q 'echo 3d00000.gpu > /sys/bus/platform/drivers/adreno/bind'
Start-Sleep -Seconds 6

Write-Host '=== AFTER ==='
Write-Host ('driver: ' + (Sh 'ls -l /sys/bus/platform/devices/3d00000.gpu/driver'))
Write-Host ('drm   : ' + (Sh 'ls /sys/class/drm'))
Write-Host ('uptime: ' + (Sh 'cat /proc/uptime'))

Write-Host ''
Write-Host '=== recent dmesg: firmware / adreno ==='
& $adb -P $Port shell dmesg > 'D:\capture\test-105\probe\dmesg-after-gpu.txt' 2>&1
Get-Content 'D:\capture\test-105\probe\dmesg-after-gpu.txt' -ErrorAction SilentlyContinue |
    Select-String -Pattern 'adreno|a650|zap|gmu|firmware|card0|msm_dpu' |
    Select-Object -Last 25 | ForEach-Object { $_.Line }
