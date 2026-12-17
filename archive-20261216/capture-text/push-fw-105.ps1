param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
function Sh($c) { (& $adb -P $Port shell $c 2>&1) -join "`n" }

Write-Host '=== current firmware paths ==='
Write-Host ('firmware_class.path = ' + (Sh 'cat /sys/module/firmware_class/parameters/path'))
Write-Host ('/proc/cmdline       = ' + (Sh 'cat /proc/cmdline'))
Write-Host '--- existing firmware dirs on device ---'
Write-Host (Sh 'ls /vendor/firmware 2>/dev/null')
Write-Host (Sh 'ls /lib/firmware 2>/dev/null')

Write-Host ''
Write-Host '=== push firmware to /data/local/tmp/fw ==='
& $adb -P $Port shell mkdir -p /data/local/tmp/fw/qcom/sm8250/lenovo/tb371fc 2>&1 | Out-Null
& $adb -P $Port push 'D:\capture\fw105\qcom\a650_sqe.fw' '/data/local/tmp/fw/qcom/' 2>&1
& $adb -P $Port push 'D:\capture\fw105\qcom\a650_gmu.bin' '/data/local/tmp/fw/qcom/' 2>&1
foreach ($f in @('a650_zap.mdt','a650_zap.b00','a650_zap.b01','a650_zap.b02')) {
    & $adb -P $Port push ("D:\capture\fw105\qcom\sm8250\lenovo\tb371fc\$f") '/data/local/tmp/fw/qcom/sm8250/lenovo/tb371fc/' 2>&1
}

Write-Host ''
Write-Host '=== verify pushed files ==='
Write-Host (Sh 'ls -l /data/local/tmp/fw/qcom')
Write-Host (Sh 'ls -l /data/local/tmp/fw/qcom/sm8250/lenovo/tb371fc')

Write-Host ''
Write-Host '=== point the kernel firmware loader at it ==='
& $adb -P $Port shell "echo -n /data/local/tmp/fw > /sys/module/firmware_class/parameters/path" 2>&1
Write-Host ('new path = ' + (Sh 'cat /sys/module/firmware_class/parameters/path'))
