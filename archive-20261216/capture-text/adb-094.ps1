# test-094: verify the driver clamp keeps timeout=20 through Android, and judge
# feeding freshness from the trace timestamp instead of re-reading old pings.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-094\adb-094.log',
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
$seen = $false; $first = $false
$lastAlive = Get-Date; $lastSample = Get-Date
$prevTimeout = $null

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        $lastAlive = Get-Date
        if (-not $seen) {
            $seen = $true
            Log ('ADB FIRST SIGHT: ' + ($hit -join ' | '))
        }
        if (-not $first) {
            $first = $true
            Log '--- watchdog at first ADB ---'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))
            Log ('identity=' + (Sh 'cat /sys/class/watchdog/watchdog0/identity') +
                 ' state=' + (Sh 'cat /sys/class/watchdog/watchdog0/state') +
                 ' timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout') +
                 ' pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout') +
                 ' max=' + (Sh 'cat /sys/class/watchdog/watchdog0/max_timeout'))
            Log ('pidof watchdogd=' + (Sh 'pidof watchdogd'))
            Log ('clamp marker in dmesg=' + (Sh "dmesg | grep -ci qcom_wdt"))
            $prevTimeout = (Sh 'cat /sys/class/watchdog/watchdog0/timeout').Trim()
        }

        if (((Get-Date) - $lastSample).TotalSeconds -ge 3) {
            $lastSample = Get-Date
            $up = (Sh 'cat /proc/uptime')
            $to = (Sh 'cat /sys/class/watchdog/watchdog0/timeout').Trim()
            $last = (Sh "grep -o '[0-9][0-9]*\.[0-9]*: watchdog_ping: watchdog0 err=[-0-9]*' /sys/kernel/tracing/instances/tb371fc-watchdog/trace 2>/dev/null | tail -1")
            $pingUp = ''
            $delta = ''
            if ($last -match '([0-9]+\.[0-9]+):') { $pingUp = $matches[1] }
            if ($pingUp -and $up -match '^([0-9]+\.[0-9]+)') {
                $delta = [math]::Round([double]$matches[1] - [double]$pingUp, 1)
            }
            Log ("sample up=$up timeout=$to last_ping_uptime=$pingUp ping_age=$delta bootanim=" + (Sh 'getprop init.svc.bootanim') + ' boot_completed=' + (Sh 'getprop sys.boot_completed'))
            if ($prevTimeout -and $to -ne $prevTimeout) {
                Log ("TIMEOUT CHANGED $prevTimeout -> $to")
                $prevTimeout = $to
            }
        }
    } elseif ($seen) {
        if (((Get-Date) - $lastAlive).TotalSeconds -gt 8) { Log 'DEVICE GONE'; break }
    }
    Start-Sleep -Milliseconds 900
}
Log "watch end seen=$seen"
