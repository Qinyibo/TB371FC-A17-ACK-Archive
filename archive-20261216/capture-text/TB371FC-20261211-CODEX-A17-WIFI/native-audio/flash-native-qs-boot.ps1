$ErrorActionPreference = 'Stop'
$id = 'TB371FC-UNIT-A'
$adb = 'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe'
$fb = 'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/fastboot.exe'
$base = 'D:/capture/TB371FC-20261211-CODEX-A17-WIFI/charging/boot_a_RC12-native-pm8150b.img'
$slotImage = Join-Path $PSScriptRoot 'boot_a_RC12-native-qs-capture-v2.img'
$baseSha = '395a632504036b33b84c51045b99ddfa75b4bd83f3b05b7777dedeafb04dc3da'
$expected = ((Get-Content -LiteralPath "$PSScriptRoot/BOOT-V2.SHA256" -Raw).Trim() -split '\s+')[0]
$bytes = (Get-Item -LiteralPath $slotImage).Length
if ($expected -notmatch '^[0-9a-f]{64}$' -or (Get-FileHash -LiteralPath $slotImage).Hash -ne $expected -or
    (Get-FileHash -LiteralPath $base).Hash -ne $baseSha) { throw 'Boot payload or rollback identity mismatch' }

function Invoke-Adb {
    & $adb -s $id @args
    if ($LASTEXITCODE -ne 0) { throw "ADB returned $LASTEXITCODE" }
}

function Read-FastbootVar([string]$Key) {
    $lines = & $fb -s $id getvar $Key 2>&1
    $value = ($lines | Out-String)
    if ($LASTEXITCODE -ne 0 -or $value -notmatch "(?m)^${Key}:\s*(\S+)\s*$") {
        throw "Fastboot getvar $Key failed: $value"
    }
    return $Matches[1]
}

function Wait-Device([string]$Mode,[int]$Seconds) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    do {
        $devices = if ($Mode -eq 'fastboot') { @(& $fb devices) } else { @(& $adb devices -l) }
        if ($devices -match "^$id\s+$Mode\b") { return }
        Start-Sleep -Milliseconds 800
    } while ((Get-Date) -lt $deadline)
    throw "$Mode not seen within $Seconds seconds"
}

Start-Transcript -LiteralPath "$PSScriptRoot/flash-qs-capture-v2.log"
try {
    Get-Date -Format o
    $identity = @(Invoke-Adb shell 'getprop ro.serialno; getprop ro.product.device; getprop ro.boot.slot_suffix; getprop sys.boot_completed')
    if (($identity -join '|') -ne 'TB371FC-UNIT-A|tb371fc|_a|1') { throw 'Initial Android identity mismatch' }
    $before = Invoke-Adb shell 'set -o pipefail; head -c 66531328 /dev/block/by-name/boot_a | sha256sum'
    if (($before -split '\s+')[0] -ne $baseSha) { throw 'Existing RC12 partition hash mismatch' }
    Invoke-Adb shell 'setprop sys.powerctl reboot,bootloader'
    Wait-Device fastboot 110
    Get-Date -Format o
    $values = [ordered]@{ product='spinel'; serialno=$id; 'current-slot'='a'; unlocked='yes'; 'battery-soc-ok'='yes' }
    foreach ($key in $values.Keys) {
        $actual = Read-FastbootVar $key
        "$key=$actual"
        if ($actual -ne $values[$key]) { throw "Identity or battery mismatch for $key" }
    }
    $capacity = Read-FastbootVar 'partition-size:boot_a'
    if ($capacity -notmatch '^0x[0-9a-f]+$' -or $bytes -gt [Convert]::ToInt64($capacity.Substring(2),16)) { throw 'Boot partition capacity not verified' }
    & $fb -s $id flash boot_a $slotImage
    if ($LASTEXITCODE -ne 0) { throw 'Boot flash failed' }
    & $fb -s $id reboot
    if ($LASTEXITCODE -ne 0) { throw 'Fastboot reboot failed' }
    Wait-Device device 195
    Get-Date -Format o
    $after = Invoke-Adb shell "set -o pipefail; head -c $bytes /dev/block/by-name/boot_a | sha256sum"
    "boot_a readback bytes=$bytes sha=$after"
    if (($after -split '\s+')[0] -ne $expected) { throw 'Boot partition readback differs' }
    Invoke-Adb shell 'getprop sys.boot_completed; getprop ro.boot.slot_suffix; cat /sys/class/power_supply/mm8013/capacity'
} finally {
    Stop-Transcript
}