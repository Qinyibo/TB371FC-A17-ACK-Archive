$ErrorActionPreference='Stop'
$root214 = 'D:\capture\test-272-ack-labelled-pre-start-kernel/normal-0'
$fastboot = 'D:/TB371FC/platform-tools/fastboot.exe'
$adb = 'D:/TB371FC/platform-tools/adb.exe'
$device = 'TB371FC-UNIT-A'
$record = Join-Path $root214 'restore.log'
$backup = 'D:/capture/test-214-ack-normal-boot-full/boot-a-before.img'
$beforeSha = '123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$testSha = '42071b544b894003e52da0345732007e214127378c1db030c446f3a9a2d7a235'
$recoverySha = '2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
function Read-Var($key) {
    $value = (& $fastboot -s $device getvar $key 2>&1) | ForEach-Object ToString
    $status = $LASTEXITCODE
    Add-Content -LiteralPath $record -Value $value
    $match = [regex]::Match(($value -join "`n"), "(?m)^$([regex]::Escape($key)):\s*([^\r\n]+)")
    if ($status -ne 0 -or !$match.Success) { throw "Could not read $key" }
    return $match.Groups[1].Value.Trim()
}
function Wait-Fastboot {
    $deadline = (Get-Date).AddSeconds(45)
    do {
        $seen = & $fastboot devices
        if ($seen -match '^TB371FC-UNIT-A\s+fastboot\s*$') { return }
        Start-Sleep -Milliseconds 700
    } until ((Get-Date) -gt $deadline)
    throw 'Target fastboot unavailable'
}
function Read-Recovery {
    $request = (& $fastboot -s $device reboot recovery 2>&1) | ForEach-Object ToString
    $status = $LASTEXITCODE
    Add-Content -LiteralPath $record -Value $request
    if ($status -ne 0 -and ($request -join " ") -notmatch "Device sent unknown status code:") { throw 'TWRP reboot command failed' }
    $deadline = (Get-Date).AddSeconds(60)
    do {
        $seen = & $adb -P 5037 devices -l
        if ($seen -match '^TB371FC-UNIT-A\s+recovery\b') {
            $result = & $adb -P 5037 -s $device shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a'
            Add-Content -LiteralPath $record -Value $result
            if ($LASTEXITCODE -ne 0 -or $result.Count -ne 4 -or $result[0] -ne '0' -or $result[1] -ne '_a' -or $result[3].Split(' ')[0] -ne $recoverySha) { throw 'Independent TWRP readback failed' }
            return $result[2].Split(' ')[0]
        }
        Start-Sleep -Milliseconds 850
    } until ((Get-Date) -gt $deadline)
    throw 'TWRP did not enumerate'
}
if ((Get-Item -LiteralPath $backup).Length -ne 100663296 -or (Get-FileHash -LiteralPath $backup).Hash.ToLowerInvariant() -ne $beforeSha) { throw 'Backup failed validation' }
Wait-Fastboot
foreach ($key in @('reboot-reason','boot-reason','power-on-reason')) {
    try { [void](Read-Var $key) } catch { Add-Content -LiteralPath $record -Value $_.Exception.Message }
}
$firstSha = Read-Recovery
if ($firstSha -ne $testSha) { throw "Candidate differs on readback: $firstSha" }
& $adb -P 5037 -s $device reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'ADB reboot failed' }
Wait-Fastboot
foreach ($pair in @(@('serialno',$device),@('product','spinel'),@('current-slot','a'),@('is-userspace','no'),@('unlocked','yes'),@('snapshot-update-status','none'),@('battery-soc-ok','yes'))) {
    if ((Read-Var $pair[0]) -ne $pair[1]) { throw "Unexpected $($pair[0])" }
}
if ([Convert]::ToInt64((Read-Var 'partition-size:boot_a').Substring(2),16) -ne 100663296 -or [int](Read-Var 'battery-voltage') -lt 3700) { throw 'Capacity or battery failed' }
$written = (& $fastboot -s $device flash boot_a $backup 2>&1) | ForEach-Object ToString
$status = $LASTEXITCODE
Add-Content -LiteralPath $record -Value $written
if ($status -ne 0 -or ($written -join "`n") -notmatch "Writing 'boot_a'\s+OKAY") { throw 'Boot rollback write failed' }
$afterSha = Read-Recovery
if ($afterSha -ne $beforeSha) { throw "Boot rollback readback mismatch: $afterSha" }
Write-Output "Both candidate and rollback verified. boot_a=$afterSha recovery_a=$recoverySha"
