# test-089: as soon as authenticated ADB answers, stop the six min-a services in
# this boot, then keep sampling until the device goes away.
#
# Nothing is repacked: the six services are stopped at runtime with
# `setprop ctl.stop`. The DAC fixes, authenticated ADB and the USB composite
# layout from 084/085 are left exactly as they are.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-089\adb-089.log',
    [int]$Port = 5038,
    [int]$Seconds = 600
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$env:ADB_LIBUSB = '1'

$services = @(
    'wfdhdcphalservice',
    'wfdvndservice',
    'wifidisplayhalservice',
    'sxrd',
    'qvrd_vndr',
    'display-color-hal-1-0'
)

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
function Log($m) { Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }

function Sh($cmd) {
    $o = & $adb -P $Port shell $cmd 2>&1
    return ($o -join ' ')
}

Log "watch start port=$Port"

$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false
$stopped = $false
$lastAlive = Get-Date

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        if (-not $seen) {
            $seen = $true
            $lastAlive = Get-Date
            Log ("ADB FIRST SIGHT: " + ($hit -join ' | '))
        }

        if (-not $stopped) {
            $stopped = $true
            Log 'STOP-SERVICES BEGIN'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))
            Log ('boot_completed=' + (Sh 'getprop sys.boot_completed'))
            Log ('before: zygote=' + (Sh 'getprop init.svc.zygote') + ' system_server=' + (Sh 'getprop init.svc.system_server') + ' surfaceflinger=' + (Sh 'getprop init.svc.surfaceflinger'))
            foreach ($s in $services) {
                $before = Sh ("getprop init.svc.$s")
                Sh ("setprop ctl.stop $s") | Out-Null
                $after = Sh ("getprop init.svc.$s")
                Log ("stop {0,-26} before={1,-12} after={2}" -f $s, $before, $after)
            }
            Log ('updatable_crashing=' + (Sh 'getprop sys.init.updatable_crashing'))
            Log ('updatable_crashing_list=' + (Sh 'getprop sys.init.updatable_crashing_process_name'))
            Log 'STOP-SERVICES END'
        }

        # periodic sample while the device is still alive
        if (((Get-Date) - $lastAlive).TotalSeconds -ge 5) {
            $lastAlive = Get-Date
            $up = Sh 'cat /proc/uptime'
            $bc = Sh 'getprop sys.boot_completed'
            $zy = Sh 'getprop init.svc.zygote'
            $ss = Sh 'getprop init.svc.system_server'
            $sf = Sh 'getprop init.svc.surfaceflinger'
            $pc = Sh 'getprop sys.powerctl'
            $uc = Sh 'getprop sys.init.updatable_crashing'
            Log ("sample up={0} boot_completed={1} zygote={2} system_server={3} sf={4} powerctl={5} updatable_crashing={6}" -f $up, $bc, $zy, $ss, $sf, $pc, $uc)
        }
    } elseif ($seen) {
        $gone = ((Get-Date) - $lastAlive).TotalSeconds
        if ($gone -gt 8) {
            Log ("DEVICE GONE (last alive {0:N1}s ago)" -f $gone)
            break
        }
    }

    Start-Sleep -Milliseconds 900
}

Log "watch end seen=$seen stopped=$stopped"
