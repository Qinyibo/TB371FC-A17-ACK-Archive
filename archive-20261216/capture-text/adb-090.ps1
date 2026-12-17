# test-090: as soon as authenticated ADB answers, apply the two 085 RAM-path DAC
# fixes, then sample the DPU / framework state until the device goes away.
#
# The two fixes (documented in TEST-085-RUNTIME-DAC.md):
#   * /sys/class/backlight  is a 0700 RAM dir -> 0755 (Lights HAL path traversal)
#   * /dev/block/bootdevice{,/by-name} are 0711 so the PDB loop node is reachable
# Nothing else is touched; no service is stopped.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-090\adb-090.log',
    [int]$Port = 5038,
    [int]$Seconds = 900
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$env:ADB_LIBUSB = '1'

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
function Log($m) { Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }
function Sh($cmd) { return ((& $adb -P $Port shell $cmd 2>&1) -join ' ') }

Log "watch start port=$Port"
$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false
$fixed = $false
$lastAlive = Get-Date
$lastSample = Get-Date

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\tdevice$' })

    if ($hit.Count -gt 0) {
        if (-not $seen) { $seen = $true; $lastAlive = Get-Date; Log ("ADB FIRST SIGHT: " + ($hit -join ' | ')) }

        if (-not $fixed) {
            $fixed = $true
            Log 'DAC-FIX BEGIN'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))
            Log ('before: ' + (Sh "stat -Lc '%a %u %g %n' /sys/class/backlight /dev/block/bootdevice /dev/block/bootdevice/by-name"))
            Sh 'chmod 0755 /sys/class/backlight' | Out-Null
            Sh 'chmod 0711 /dev/block/bootdevice' | Out-Null
            Sh 'chmod 0711 /dev/block/bootdevice/by-name' | Out-Null
            Log ('after:  ' + (Sh "stat -Lc '%a %u %g %n' /sys/class/backlight /dev/block/bootdevice /dev/block/bootdevice/by-name"))
            Log ('boot_completed=' + (Sh 'getprop sys.boot_completed'))
            Log 'DAC-FIX END'
        }

        if (((Get-Date) - $lastSample).TotalSeconds -ge 5) {
            $lastSample = Get-Date
            $lastAlive = Get-Date
            $up   = Sh 'cat /proc/uptime'
            $bc   = Sh 'getprop sys.boot_completed'
            $zy   = Sh 'getprop init.svc.zygote'
            $sf   = Sh 'getprop init.svc.surfaceflinger'
            $ba   = Sh 'getprop init.svc.bootanim'
            $pc   = Sh 'getprop sys.powerctl'
            $uc   = Sh 'getprop sys.init.updatable_crashing'
            $dpu  = Sh "dmesg | grep -c 'frame done timeout'"
            Log ("sample up={0} boot_completed={1} zygote={2} sf={3} bootanim={4} powerctl={5} crashing={6} dpu_timeouts={7}" -f $up, $bc, $zy, $sf, $ba, $pc, $uc, $dpu)
        }
    } elseif ($seen) {
        $gone = ((Get-Date) - $lastAlive).TotalSeconds
        if ($gone -gt 10) { Log ("DEVICE GONE (last alive {0:N1}s ago)" -f $gone); break }
    }

    Start-Sleep -Milliseconds 900
}

Log "watch end seen=$seen fixed=$fixed"
