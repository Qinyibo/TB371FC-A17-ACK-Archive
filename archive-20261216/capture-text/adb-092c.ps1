# test-092c: borrow watchdogd's /dev/watchdog descriptor and change the effective
# hard timeout 30 -> 20 s, then measure where the natural reset lands.
#
# If the ~62 s window moves ~10 s earlier, the window is a watchdog bite.
# If it stays put, the watchdog is not the reset source.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-092c\adb-092c.log',
    [int]$Port = 5038,
    [int]$Seconds = 600,
    [int]$NewTimeout = 20
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$env:ADB_LIBUSB = '1'
$toolHost = '\\wsl.localhost\Ubuntu-24.04\var\tmp\tb371fc-los23-local-20261128\tb371fc-set-watchdog-timeout-borrow'
$toolSha = '75781848f4dbbd4ccd0bb8bedd9184d907ba0743740aa4d4e7fe60e06218749b'
$remote = '/data/local/tmp/tb371fc-092/set-wd'

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
function Log($m) { Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }
function Sh($c) { return ((& $adb -P $Port shell $c 2>&1) -join ' ') }

Log "watch start port=$Port newTimeout=$NewTimeout"
$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false; $done = $false; $lastAlive = Get-Date; $lastSample = Get-Date

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        $lastAlive = Get-Date
        if (-not $seen) { $seen = $true; Log ('ADB FIRST SIGHT: ' + ($hit -join ' | ')) }

        if (-not $done) {
            $done = $true
            Log 'BORROW BEGIN'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))

            $local = (Get-FileHash -LiteralPath $toolHost -Algorithm SHA256).Hash.ToLower()
            Log "tool local sha=$local expect=$toolSha"
            if ($local -ne $toolSha) { Log 'TOOL HASH MISMATCH - abort' }
            else {
                Sh "mkdir -p /data/local/tmp/tb371fc-092" | Out-Null
                & $adb -P $Port push $toolHost $remote 2>&1 | Out-Null
                Log ('pushed: ' + (Sh "sha256sum $remote 2>&1"))
                Sh "chmod 0700 $remote; chcon u:object_r:shell_data_file:s0 $remote" | Out-Null

                # watchdogd can restart under us, so retry until a live pid with a
                # borrowed watchdog descriptor is found (or we run out of time).
                $deadline2 = (Get-Date).AddSeconds(45)
                $ok = $false
                while (-not $ok -and (Get-Date) -lt $deadline2) {
                    $pids = (Sh 'pidof watchdogd').Trim()
                    foreach ($pid in ($pids -split '\s+' | Where-Object { $_ -match '^\d+$' })) {
                        $fds = (Sh "ls /proc/$pid/fd 2>&1")
                        if ($fds -notmatch '^\d') { continue }
                        foreach ($fd in ($fds -split '\s+' | Where-Object { $_ -match '^\d+$' })) {
                            $link = (Sh "readlink /proc/$pid/fd/$fd 2>&1").Trim()
                            if ($link -match '^/dev/watchdog') {
                                Log ("candidate pid=$pid fd=$fd -> $link")
                                $res = (Sh "$remote --borrow $pid $fd $link --timeout $NewTimeout 2>&1")
                                Log ('borrow result: ' + $res)
                                Log ('sysfs timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout') +
                                     ' pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout') +
                                     ' state=' + (Sh 'cat /sys/class/watchdog/watchdog0/state'))
                                Log ('pidof after borrow=' + (Sh 'pidof watchdogd'))
                                $ok = $true
                                break
                            }
                        }
                        if ($ok) { break }
                    }
                    if (-not $ok) { Start-Sleep -Milliseconds 700 }
                }
                if (-not $ok) { Log 'BORROW FAILED: no live watchdogd fd found' }
            }
            Log ('uptime after borrow=' + (Sh 'cat /proc/uptime'))
            Log 'BORROW END'
        }
        if (((Get-Date) - $lastSample).TotalSeconds -ge 5) {
            $lastSample = Get-Date
            Log ('t up=' + (Sh 'cat /proc/uptime') +
                 ' wd_timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout 2>&1') +
                 ' boot_completed=' + (Sh 'getprop sys.boot_completed') +
                 ' bootanim=' + (Sh 'getprop init.svc.bootanim') +
                 ' dpu_to=' + (Sh "dmesg | grep -c 'frame done timeout'"))
        }
    } elseif ($seen) {
        if (((Get-Date) - $lastAlive).TotalSeconds -gt 8) { Log 'DEVICE GONE'; break }
    }
    Start-Sleep -Milliseconds 900
}
Log "watch end seen=$seen done=$done"


