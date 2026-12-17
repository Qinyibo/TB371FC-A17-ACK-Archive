$ErrorActionPreference = 'Stop'
$d = $PSScriptRoot
$id = 'TB371FC-UNIT-A'
$adb = 'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe'
$fb = 'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/fastboot.exe'
$name = 'vendor_a_RC19h-aidlwifi.img'
$img = Join-Path $d $name
$expected = ((Get-Content -LiteralPath "$d/SHA256SUMS.aidlwifi" -Raw).Trim() -split '\s+')[0]
$size = (Get-Item -LiteralPath $img).Length
if ($expected -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $img).Hash -ne $expected -or $size -gt 580661248) {
    throw 'Image verification failed'
}
$base = 'D:/WSL/A17-RC11'
if ((Get-FileHash -LiteralPath "$base/vendor_a_RC19h.img").Hash -ne '04ead7f3466a4df56d78435b6cdd80a667b1e5d7a41e2b9ba02fa66afc0e402a' -or
    (Get-FileHash -LiteralPath "$base/vendor_a_RC19c.img").Hash -ne '1cd9ea0b6c9b4dde14b249352696d9a9c610b0ce8e8e46e16464f01df53f2214') {
    throw 'Recovery image identities failed'
}
function Invoke-Adb {
    & $adb -s $id @args
    if ($LASTEXITCODE -ne 0) {
        throw "ADB returned $LASTEXITCODE"
    }
}
function Get-TabletMode {
    $adbList = @(& $adb devices -l)
    if ($LASTEXITCODE -ne 0) { throw 'ADB enumeration failed' }
    foreach ($mode in @('device','recovery')) {
        if (@($adbList -match "^$id\s+$mode\b").Count -eq 1) { return $mode }
    }
    $fbList = @(& $fb devices)
    if ($LASTEXITCODE -ne 0) { throw 'Fastboot enumeration failed' }
    if (@($fbList -match "^$id\s+fastboot\s*$").Count -eq 1) { return 'fastboot' }
    return 'absent'
}
function Wait-TabletMode([string[]]$Modes,[int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    do {
        $mode = Get-TabletMode
        if ($mode -in $Modes) {
            Write-Host ("{0:o} Mode {1}" -f (Get-Date), $mode)
            return $mode
        }
        Start-Sleep -Milliseconds 600
    } while ((Get-Date) -lt $deadline)
    throw "Tablet did not enter $($Modes -join '/')"
}
Start-Transcript -LiteralPath "$d/flash-aidlwifi-verified.log"
try {
    $mode = Get-TabletMode
    if ($mode -eq 'device') {
        $identity = @(Invoke-Adb shell 'getprop ro.serialno; getprop ro.product.device; getprop ro.boot.slot_suffix; getprop ro.boot.flash.locked')
        if (($identity -join '|') -ne 'TB371FC-UNIT-A|tb371fc|_a|0') { throw 'Initial device identity changed' }
        Invoke-Adb shell 'setprop sys.powerctl reboot,bootloader'
        $mode = Wait-TabletMode @('fastboot') 100
    } elseif ($mode -notin @('fastboot','recovery')) {
        throw 'Tablet mode unavailable'
    }
    if ($mode -eq 'fastboot') {
        $pairs = [ordered]@{product='spinel';serialno=$id;'current-slot'='a';unlocked='yes';'battery-soc-ok'='yes'}
        foreach ($key in $pairs.Keys) {
            $reply = (& $fb -s $id getvar $key 2>&1 | Out-String)
            if ($LASTEXITCODE -ne 0 -or $reply -notmatch ("(?m)^"+[regex]::Escape($key)+":\s*"+[regex]::Escape($pairs[$key])+"\r?$")) {
                throw "Fastboot identity check failed for $key"
            }
            $reply.Trim()
        }
        & $fb -s $id reboot recovery
        if ($LASTEXITCODE -ne 0) { throw 'Fastboot could not enter TWRP' }
        $mode = Wait-TabletMode @('recovery') 90
    }
    $pre = @(Invoke-Adb shell 'id -u; getprop ro.serialno; getprop ro.product.device; getprop ro.boot.slot_suffix; getprop ro.boot.verifiedbootstate; getprop ro.twrp.version; df -k /tmp')
    $pre
    if ($pre.Count -lt 8 -or ($pre[0..5] -join '|') -ne '0|TB371FC-UNIT-A|TB371FC|_a|orange|3.7.1_12-0') {
        throw 'TWRP identity check failed'
    }
    $stats = $pre[-1].Trim() -split '\s+'
    if ($stats.Length -lt 6 -or $stats[3] -notmatch '^\d+$' -or ([long]$stats[3]*1024) -le $size) {
        throw 'Insufficient or unknown TWRP tmpfs free space'
    }
    Invoke-Adb push $img /tmp/tb371fc-rc19h-aidlwifi.img
    Invoke-Adb push "$d/flash-aidlwifi.sh" /tmp/tb371fc-flash-aidlwifi.sh
    Invoke-Adb shell sh /tmp/tb371fc-flash-aidlwifi.sh $size $expected
    Invoke-Adb reboot
    $mode = Wait-TabletMode @('device') 190
    Invoke-Adb shell 'getprop ro.product.device; getprop ro.boot.slot_suffix; getprop sys.boot_completed; cat /sys/class/power_supply/mm8013/capacity'
} finally {
    Stop-Transcript
}
