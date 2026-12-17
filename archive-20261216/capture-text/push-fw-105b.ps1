param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
function Sh($c) { (& $adb -P $Port shell $c 2>&1) -join "`n" }
function Q($c) { & $adb -P $Port shell $c 2>&1 | Out-Null }

Write-Host '=== clean + push correct layout ==='
Q 'rm -rf /data/local/tmp/fw'
Q 'mkdir -p /data/local/tmp/fw/qcom/sm8250/lenovo/tb371fc'
& $adb -P $Port push 'D:\capture\fw105b\a650_sqe.fw'  '/data/local/tmp/fw/' 2>&1 | Out-Null
& $adb -P $Port push 'D:\capture\fw105b\a650_gmu.bin' '/data/local/tmp/fw/' 2>&1 | Out-Null
foreach ($f in @('a650_zap.mdt','a650_zap.b00','a650_zap.b01','a650_zap.b02')) {
    & $adb -P $Port push ("D:\capture\fw105b\qcom\sm8250\lenovo\tb371fc\$f") '/data/local/tmp/fw/qcom/sm8250/lenovo/tb371fc/' 2>&1 | Out-Null
}
Q 'chmod -R 755 /data/local/tmp/fw'
Write-Host (Sh 'find /data/local/tmp/fw -type f')

Write-Host ''
Write-Host '=== set firmware_class.path ==='
Q 'echo -n /data/local/tmp/fw > /sys/module/firmware_class/parameters/path'
Write-Host ('path  = ' + (Sh 'cat /sys/module/firmware_class/parameters/path'))
Write-Host ('uptime= ' + (Sh 'cat /proc/uptime'))

Write-Host ''
Write-Host '=== GPU driver state before reprobe ==='
Write-Host (Sh 'ls -l /sys/bus/platform/devices/3d00000.gpu/driver')
Write-Host (Sh 'ls /sys/class/drm')
