# test-092: watchdog experiment, with authenticated ADB as the entry point.
#
# Phase 1: inventory the watchdog (identity / state / timeout / pretimeout /
#          bootstatus / sysfs modes) and try to change the effective timeout.
# Phase 2: stop the userspace feeder (watchdogd) once and measure how long the
#          hardware watchdog takes to reset the box.
#
# Nothing is disabled globally: the hardware watchdog stays armed, watchdogd is
# only stopped for this measurement, and the fallback is a normal fastboot boot.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-092\adb-092.log',
    [int]$Port = 5038,
    [int]$Seconds = 600
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$env:ADB_LIBUSB = '1'

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
function Log($m) { Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }
function Sh($c) { return ((& $adb -P $Port shell $c 2>&1) -join ' ') }

Log "watch start port=$Port"
$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false; $phase1 = $false; $stopped = $false
$stopAt = $null; $lastAlive = Get-Date

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        $lastAlive = Get-Date
        if (-not $seen) { $seen = $true; Log ('ADB FIRST SIGHT: ' + ($hit -join ' | ')) }

        if (-not $phase1) {
            $phase1 = $true
            Log 'PHASE1 BEGIN'
            Log ('uptime=' + (Sh 'cat /proc/uptime') + ' boot_completed=' + (Sh 'getprop sys.boot_completed'))
            Log ('watchdog class: ' + (Sh 'ls /sys/class/watchdog/'))
            Log ('sysfs modes: ' + (Sh 'ls -l /sys/class/watchdog/watchdog0/ | tr "\n" " "'))
            Log ('identity=' + (Sh 'cat /sys/class/watchdog/watchdog0/identity') +
                 ' state=' + (Sh 'cat /sys/class/watchdog/watchdog0/state') +
                 ' timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout') +
                 ' pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout') +
                 ' bootstatus=' + (Sh 'cat /sys/class/watchdog/watchdog0/bootstatus'))
            Log ('proc watchdog=' + (Sh 'cat /proc/sys/kernel/watchdog 2>&1') +
                 ' thresh=' + (Sh 'cat /proc/sys/kernel/watchdog_thresh 2>&1') +
                 ' nmi=' + (Sh 'cat /proc/sys/kernel/nmi_watchdog 2>&1'))
            Log ('who feeds: ' + (Sh 'ps -A -o PID,NAME | grep -i watchdog | tr "\n" " "'))
            Log ('dmesg wdt: ' + (Sh "dmesg | grep -iE 'qcom_wdt|watchdog' | tail -10 | tr '\n' '|'"))
            Log ('write timeout=40: ' + (Sh 'echo 40 > /sys/class/watchdog/watchdog0/timeout 2>&1; echo rc=$?'))
            Log ('readback timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout'))
            Log ('write pretimeout=15: ' + (Sh 'echo 15 > /sys/class/watchdog/watchdog0/pretimeout 2>&1; echo rc=$?'))
            Log ('readback pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout'))
            Log 'PHASE1 END'
        }

        if ($phase1 -and -not $stopped) {
            $stopped = $true
            $stopAt = Get-Date
            Log 'PHASE2 BEGIN: stop the userspace feeder'
            Log ('uptime before stop=' + (Sh 'cat /proc/uptime'))
            Log ('pidof watchdogd=' + (Sh 'pidof watchdogd watchdogd-gsi 2>&1'))
            Log ('ctl.stop watchdogd-gsi: ' + (Sh 'setprop ctl.stop watchdogd-gsi 2>&1; echo rc=$?'))
            Start-Sleep -Milliseconds 500
            Log ('pidof after stop=' + (Sh 'pidof watchdogd watchdogd-gsi 2>&1'))
            Log ('init.svc.watchdogd=' + (Sh 'getprop init.svc.watchdogd-gsi'))
            Log ('uptime after stop=' + (Sh 'cat /proc/uptime'))
            Log 'PHASE2 armed: waiting for a hardware bite (expected ~30 s after the feeder really stops)'
        }

        if ($stopped -and ((Get-Date) - $stopAt).TotalSeconds -ge 2) {
            $elapsed = [math]::Round(((Get-Date) - $stopAt).TotalSeconds, 1)
            Log ("t+{0}s up={1} pidof_wd={2} dpu_to={3}" -f $elapsed, (Sh 'cat /proc/uptime'), (Sh 'pidof watchdogd watchdogd-gsi 2>&1'), (Sh "dmesg | grep -c 'frame done timeout'"))
            Start-Sleep -Seconds 2
            continue
        }
    } elseif ($seen) {
        if (((Get-Date) - $lastAlive).TotalSeconds -gt 6) {
            if ($stopAt) { Log ("DEVICE GONE t+" + [math]::Round(((Get-Date) - $stopAt).TotalSeconds, 1) + "s after watchdogd stop") }
            else { Log 'DEVICE GONE' }
            break
        }
    }
    Start-Sleep -Milliseconds 800
}
Log "watch end seen=$seen phase1=$phase1 stopArmed=$stopped"

