$ErrorActionPreference='Stop'
$d='D:/capture/test-224-ack-pstore-retention-control'
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$id='TB371FC-UNIT-A'
$rollback='<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
$hash='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
if ((Get-Item -LiteralPath $rollback).Length -ne 104857600 -or (Get-FileHash -LiteralPath $rollback).Hash.ToLowerInvariant() -ne $hash) { throw 'Rollback file mismatch' }
if (!((& $adb devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')) { throw 'Expected same-device TWRP' }
& $adb -s $id reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'TWRP could not enter bootloader' }
$limit=(Get-Date).AddSeconds(40)
while (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
    if ((Get-Date) -ge $limit) { throw 'Fastboot did not enumerate' }
    Start-Sleep -Milliseconds 600
}
try {
    python -B (Join-Path $d 'seed/run-224.py')
    if ($LASTEXITCODE -ne 0) { throw 'Seed run did not return through the established path' }
    python -B (Join-Path $d 'readback/run-224.py')
    if ($LASTEXITCODE -ne 0) { throw 'Reader did not return through the established path' }
} finally {
    if (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') { throw 'Device restoration requires same-device Fastboot enumeration' }
    function Read-Fastboot([string]$key) {
        $response=(& $fb -s $id getvar $key 2>&1 | ForEach-Object ToString) -join "`n"
        $status=$LASTEXITCODE
        $response | Add-Content -LiteralPath (Join-Path $d 'restore-twrp.log')
        $match=[regex]::Match($response,"(?m)^$([regex]::Escape($key)):\s*([^\r\n]+)\r?$")
        if ($status -ne 0 -or !$match.Success) { throw "Missing $key" }
        return $match.Groups[1].Value.Trim()
    }
    $identity=@{product='spinel';serialno=$id;'current-slot'='a';'is-userspace'='no';unlocked='yes';'battery-soc-ok'='yes';'snapshot-update-status'='none';'partition-size:recovery_a'='0x6400000'}
    foreach ($key in $identity.Keys) { if ((Read-Fastboot $key) -ne $identity[$key]) { throw "Restore identity mismatch $key" } }
    if ([int](Read-Fastboot 'battery-voltage') -lt 3700) { throw 'Restore battery below safety threshold' }
    $response=(& $fb -s $id flash recovery_a $rollback 2>&1 | ForEach-Object ToString) -join "`n"
    $code=$LASTEXITCODE
    $response | Add-Content -LiteralPath (Join-Path $d 'restore-twrp.log')
    if ($code -ne 0 -or $response -notmatch "Writing 'recovery_a'\s+OKAY") { throw 'Recovery restoration unconfirmed' }
    & $fb -s $id reboot recovery 2>&1 | ForEach-Object ToString | Add-Content -LiteralPath (Join-Path $d 'restore-twrp.log')
    if ($LASTEXITCODE -ne 0) { throw 'TWRP boot request failed' }
    $limit=(Get-Date).AddSeconds(65)
    while (!((& $adb devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')) {
        if ((Get-Date) -ge $limit) { throw 'Original TWRP did not enumerate' }
        Start-Sleep -Milliseconds 750
    }
    $readback=& $adb -s $id shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/recovery_a'
    $readback | Add-Content -LiteralPath (Join-Path $d 'restore-twrp.log')
    if ($LASTEXITCODE -ne 0 -or @($readback)[0] -ne '0' -or @($readback)[1] -ne '_a' -or @($readback)[2] -notmatch "^$hash\s") { throw 'TWRP full readback failed' }
    Write-Output "Restored TWRP, recovery_a SHA-256 $hash"
}