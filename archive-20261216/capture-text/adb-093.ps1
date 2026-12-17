# test-093: verify the DTB-declared 20 s watchdog timeout survives into Android,
# then measure the natural reset window and the last successful feed.
#
# Three questions only:
#  1. as early as ADB answers, is timeout 20?
#  2. after watchdogd-gsi starts, is it still 20?
#  3. if 20 holds, where does the natural reset land and when was the last ping?
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-093\adb-093.log',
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
$seen = $false; $reported = $false; $firstAt = $null
$lastAlive = Get-Date; $lastSample = Get-Date
$prevTimeout = $null

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        $lastAlive = Get-Date
        if (-not $seen) {
            $seen = $true; $firstAt = Get-Date
            Log ('ADB FIRST SIGHT: ' + ($hit -join ' | '))
            Log '--- earliest readable watchdog state ---'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))
            Log ('identity=' + (Sh 'cat /sys/class/watchdog/watchdog0/identity') +
                 ' state=' + (Sh 'cat /sys/class/watchdog/watchdog0/state') +
                 ' timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout') +
                 ' pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout') +
                 ' max=' + (Sh 'cat /sys/class/watchdog/watchdog0/max_timeout') +
                 ' min=' + (Sh 'cat /sys/class/watchdog/watchdog0/min_timeout'))
            Log ('pidof watchdogd=' + (Sh 'pidof watchdogd') + ' watchdogd-gsi=' + (Sh 'pidof watchdogd-gsi'))
            Log ('dmesg wdt=' + (Sh "dmesg | grep -iE 'qcom_wdt|wdt_bark|watchdogd' | tail -12 | tr '\n' '|'"))
            $prevTimeout = (Sh 'cat /sys/class/watchdog/watchdog0/timeout').Trim()
        }

        if (((Get-Date) - $lastSample).TotalSeconds -ge 3) {
            $lastSample = Get-Date
            $to = (Sh 'cat /sys/class/watchdog/watchdog0/timeout').Trim()
            $pi = (Sh 'pidof watchdogd-gsi').Trim()
            $tr = (Sh "grep -o 'watchdog_ping: watchdog[0-9]* err=[-0-9]*' /sys/kernel/tracing/instances/tb371fc-watchdog/trace 2>/dev/null | tail -2 | tr '\n' '|'")
            $up = (Sh 'cat /proc/uptime')
            $bc = (Sh 'getprop sys.boot_completed')
            $ba = (Sh 'getprop init.svc.bootanim')
            $alive = ((Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue) | Measure-Object).Count
            Log ("sample up=$up timeout=$to wdtgsi_pid=$pi boot_completed=$bc bootanim=$ba last_pings=$tr")
            if ($prevTimeout -and $to -ne $prevTimeout) {
                Log ("TIMEOUT CHANGED $prevTimeout -> $to at up=$up")
                $prevTimeout = $to
            } elseif (-not $prevTimeout) { $prevTimeout = $to }
        }
    } elseif ($seen) {
        if (((Get-Date) - $lastAlive).TotalSeconds -gt 8) {
            $win = if ($firstAt) { [math]::Round(((Get-Date) - $firstAt).TotalSeconds, 1) } else { 'n/a' }
            Log ("DEVICE GONE (about $win s after ADB first sight)")
            break
        }
    }
    Start-Sleep -Milliseconds 900
}
Log "watch end seen=$seen"
