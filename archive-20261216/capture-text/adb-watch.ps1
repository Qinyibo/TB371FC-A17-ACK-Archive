# Watch the SDK adb server (5038) and, the instant a device appears, dump state fast.
# Read-only on the device: getprop / service list / dumpsys / cat / ps only.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-081-run3\adb-watch.log',
    [int]$Seconds = 420,
    [int]$Port = 5038
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false
$captured = $false

function Log($m) {
    Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m)
}

function Sh($label, $cmd) {
    Log "CMD $label :: $cmd"
    $o = & $adb -P $Port shell $cmd 2>&1
    foreach ($l in $o) { Add-Content -LiteralPath $Out -Value ("    " + $l) }
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
Log "watch start port=$Port"
while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $lines = @($devs | Where-Object { $_ -match '\t(device|offline|unauthorized|no permissions)' })
    if ($lines.Count -gt 0) {
        if (-not $seen) { $seen = $true; Log ("FIRST SIGHT: " + ($lines -join ' | ')) }
        $state = ($lines[0] -split '\t')[-1].Trim()
        if ($state -eq 'device' -and -not $captured) {
            $captured = $true
            Log 'CAPTURE BEGIN'
            Sh 'boot-state' 'getprop sys.boot_completed; getprop init.svc.zygote; getprop init.svc.system_server; getprop init.svc.adbd; getprop init.svc.surfaceflinger; getprop init.svc.vendor.graphics.allocator'
            Sh 'props' 'getprop sys.use_memfd; getprop vendor.minigbm.debug; getprop ro.hardware.egl; getprop ro.frp.pst; getprop sys.usb.config; getprop sys.usb.ffs.ready'
            Sh 'uptime' 'cat /proc/uptime; cat /proc/sys/kernel/random/boot_id'
            Sh 'pdb' 'cat /sys/class/block/loop54/loop/backing_file 2>&1; readlink -f /dev/block/bootdevice/by-name/frp'
            Sh 'services' 'service list | grep -iE "allocator|mapper|SurfaceFlinger|composer"'
            Sh 'checks' 'service check SurfaceFlinger; service check activity; service check window; service check package'
            Sh 'sf' 'dumpsys SurfaceFlinger --display-id 2>&1 | head -30'
            Sh 'ps' 'ps -A -o PID,NAME | grep -iE "surfaceflinger|system_server|zygote|allocator|hwcomposer"'
            Sh 'kmsg' 'dmesg | tail -80'
            Log 'CAPTURE END'
        }
    }
    Start-Sleep -Milliseconds 700
}
Log "watch end seen=$seen captured=$captured"
