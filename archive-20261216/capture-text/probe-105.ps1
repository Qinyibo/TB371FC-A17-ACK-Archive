param([int]$Port = 5038)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$out = 'D:\capture\test-105\probe'
New-Item -ItemType Directory -Force -Path $out | Out-Null

function Cap($name, $cmd) {
    $f = Join-Path $out "$name.txt"
    & $adb -P $Port shell $cmd > $f 2>&1
    Write-Host "== $name =="
    Get-Content $f -ErrorAction SilentlyContinue | Select-Object -First 40
    Write-Host ""
}

Cap 'uptime'      'cat /proc/uptime'
Cap 'boot'        'getprop sys.boot_completed'
Cap 'svc'         'getprop init.svc.surfaceflinger'
Cap 'zygote'      'getprop init.svc.zygote'
Cap 'bootanim'    'getprop init.svc.bootanim'
Cap 'systemui'    'getprop init.svc.systemui'
Cap 'audioserver' 'getprop init.svc.audioserver'
Cap 'drm'         'ls /sys/class/drm'
Cap 'drmnodes'    'ls -l /dev/dri'
Cap 'dmesg'       'dmesg'
Cap 'pgrep'       'ps -A -o NAME,PID'
