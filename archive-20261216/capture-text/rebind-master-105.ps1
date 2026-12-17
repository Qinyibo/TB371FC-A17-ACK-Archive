param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
function Sh($c) { (& $adb -P $Port shell $c 2>&1) -join "`n" }
function Q($c) { & $adb -P $Port shell $c 2>&1 | Out-Null }

Write-Host ('fw path = ' + (Sh 'cat /sys/module/firmware_class/parameters/path'))
Write-Host ('drm     = ' + (Sh 'ls /sys/class/drm'))

Write-Host ''
Write-Host '=== unbind display master (tears down dsi/dpu/gpu children) ==='
Q 'echo ae01000.display-controller > /sys/bus/platform/drivers/msm_dpu/unbind'
Start-Sleep -Seconds 4
Write-Host ('drm after unbind: ' + (Sh 'ls /sys/class/drm'))
Write-Host ('gpu driver      : ' + (Sh 'ls -l /sys/bus/platform/devices/3d00000.gpu/driver'))

Write-Host ''
Write-Host '=== bind display master again (full re-init with firmware in place) ==='
Q 'echo ae01000.display-controller > /sys/bus/platform/drivers/msm_dpu/bind'
Start-Sleep -Seconds 8

Write-Host '=== result ==='
Write-Host ('gpu driver: ' + (Sh 'ls -l /sys/bus/platform/devices/3d00000.gpu/driver'))
Write-Host ('drm       : ' + (Sh 'ls /sys/class/drm'))
Write-Host ('uptime    : ' + (Sh 'cat /proc/uptime'))
Write-Host ('alive adb : ' + (Sh 'echo yes'))

& $adb -P $Port shell dmesg > 'D:\capture\test-105\probe\dmesg-rebind.txt' 2>&1
Write-Host ''
Write-Host '=== dmesg tail (adreno/fw) ==='
Get-Content 'D:\capture\test-105\probe\dmesg-rebind.txt' -ErrorAction SilentlyContinue |
    Select-String -Pattern 'adreno|a650|zap|gmu|firmware|msm_dpu|msm_dsi' |
    Select-Object -Last 20 | ForEach-Object { $_.Line }
