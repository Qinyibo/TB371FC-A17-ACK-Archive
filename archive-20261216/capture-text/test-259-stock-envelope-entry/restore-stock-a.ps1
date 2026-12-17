param([Parameter(Mandatory)] [string]$Target)
$ErrorActionPreference='Stop'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$adb='D:/TB371FC/platform-tools/adb.exe'
$id='TB371FC-UNIT-A'
$log=Join-Path $Target 'restore-stock-a.log'
$backup='D:/capture/test-214-ack-normal-boot-full/boot-a-before.img'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$recovery='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
if ((Get-Item -LiteralPath $backup).Length -ne 100663296 -or (Get-FileHash -LiteralPath $backup).Hash -ne $boot) {throw 'Stock boot backup mismatch'}
function Read-Var([string]$Key) {
    $lines=@(& $fb -s $id getvar $Key 2>&1 | ForEach-Object ToString)
    $result=$LASTEXITCODE
    $lines | Add-Content -LiteralPath $log
    $hit=[regex]::Match(($lines -join "`n"),"(?m)^$([regex]::Escape($Key)):\s*([^\r\n]+)")
    if ($result -ne 0 -or !$hit.Success) {throw "Unable to read $Key"}
    $hit.Groups[1].Value.Trim()
}
if (((& $fb devices) -join "`n") -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {throw 'Same-device Fastboot required for rollback'}
$vars=[ordered]@{'serialno'=$id;'product'='spinel';'current-slot'='a';'is-userspace'='no';'unlocked'='yes';'snapshot-update-status'='none';'battery-soc-ok'='yes';'partition-size:boot_a'='0x6000000'}
foreach($k in $vars.Keys) {if ((Read-Var $k) -ne $vars[$k]) {throw "Unexpected $k"}}
if ([int](Read-Var 'battery-voltage') -lt 3700) {throw 'Battery below rollback threshold'}
$oldB=@(foreach($k in @('slot-retry-count:b','slot-unbootable:b','slot-successful:b')){Read-Var $k})
$flash=@(& $fb -s $id flash boot_a $backup 2>&1 | ForEach-Object ToString)
$result=$LASTEXITCODE
$flash | Tee-Object -FilePath $log -Append
if ($result -ne 0 -or ($flash -join "`n") -notmatch "Writing 'boot_a'\s+OKAY") {throw 'Stock flash did not finish'}
$newB=@(foreach($k in @('slot-retry-count:b','slot-unbootable:b','slot-successful:b')){Read-Var $k})
if (($oldB -join ' ') -ne ($newB -join ' ')) {throw 'Unexpected B-slot state change'}
if ((Read-Var 'current-slot') -ne 'a' -or (Read-Var 'slot-unbootable:a') -ne 'no' -or [int](Read-Var 'slot-retry-count:a') -lt 2) {throw 'A-slot health check failed'}
$req=@(& $fb -s $id reboot recovery 2>&1 | ForEach-Object ToString)
$result=$LASTEXITCODE
$req | Add-Content -LiteralPath $log
if ($result -ne 0 -and ($req -join ' ') -notmatch 'Device sent unknown status code:') {throw 'TWRP reboot failed'}
$wait=(Get-Date).AddSeconds(65)
while (!((& $adb -P 5037 devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')) {
    if ((Get-Date) -ge $wait) {throw 'TWRP did not reconnect for readback'}
    Start-Sleep -Milliseconds 700
}
$rows=@(& $adb -P 5037 -s $id shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a; cat /sys/class/power_supply/battery/capacity')
if ($LASTEXITCODE -ne 0 -or $rows.Count -ne 5 -or $rows[0] -ne '0' -or $rows[1] -ne '_a' -or $rows[2] -notmatch "^$boot\s" -or $rows[3] -notmatch "^$recovery\s") {throw 'Stock partitions did not verify'}
$rows | Tee-Object -FilePath $log -Append