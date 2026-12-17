param([ValidateSet('install','restore')][string]$Mode)
$ErrorActionPreference = 'Stop'
$t = 'D:/capture/test-219-ack-fbe-scratch-data'
$adb = 'D:/TB371FC/platform-tools/adb.exe'
$fb = 'D:/TB371FC/platform-tools/fastboot.exe'
$device = 'TB371FC-UNIT-A'
$log = Join-Path 'D:/capture/test-229-scratch-pdb-traverse-r2' "vendor-$Mode.log"
if (Test-Path -LiteralPath $log) { throw 'Existing operation log' }
function Adb-Checked([string[]]$Arguments) {
    $result = (& $adb -P 5037 -s $device @Arguments 2>&1) | ForEach-Object ToString
    $rc = $LASTEXITCODE
    Add-Content -LiteralPath $log -Value $result
    if ($rc -ne 0) { throw "ADB failed: $Arguments" }
    return $result
}
function Fb-Checked([string[]]$Arguments) {
    $response = (& $fb -s $device @Arguments 2>&1) | ForEach-Object ToString
    $rc = $LASTEXITCODE
    Add-Content -LiteralPath $log -Value $response
    if ($rc -ne 0) { throw "Fastboot failed: $Arguments" }
    return $response
}
function Wait-Mode($mode) {
    $deadline = (Get-Date).AddSeconds(65)
    do {
        if ($mode -eq 'fastboot') {
            if (((& $fb devices) -join '') -match '^TB371FC-UNIT-A\s+fastboot\s*$') { return }
        } else {
            if ((& $adb -P 5037 devices -l) -match '^TB371FC-UNIT-A\s+recovery\b') { return }
        }
        Start-Sleep -Milliseconds 750
    } until ((Get-Date) -gt $deadline)
    throw "Mode $mode did not enumerate"
}
function Var($key, $expected) {
    $response = Fb-Checked @('getvar',$key)
    $match = [regex]::Match(($response -join "`n"),"(?m)^$([regex]::Escape($key)):\s*([^\r\n]+)")
    if (!$match.Success) { throw "Failed getvar $key" }
    $value = $match.Groups[1].Value.Trim()
    if ($null -ne $expected -and $value -ne $expected) { throw "Unexpected ${key}: $value" }
    return $value
}
$originalVendor = 'b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016'
$nextVendor = 'd2a8b1736266262f6b653262c38d6463b080c0d31268d719efc7fc8909a37190'
$originalTwrp = '2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$backup = Join-Path $t 'vendor-a-before.img'
if ((Get-Item -LiteralPath $backup).Length -ne 899739648 -or (Get-FileHash -LiteralPath $backup).Hash.ToLowerInvariant() -ne $originalVendor) { throw 'Backup failed offline verification' }
if ($Mode -eq 'install') {
    $name = 'vendor-228.img'
    $expected = '860d4db8e35ab7a3ef587753916831ab6b552e5a9bf04e07248265d699d5858d'
    if (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
        Wait-Mode 'recovery'
        Adb-Checked @('reboot','bootloader') | Out-Null
    }
} else {
    $name = 'vendor-a-before.img'
    $expected = $originalVendor
}
$image = Join-Path $(if ($Mode -eq 'install') { 'D:/capture/test-228-ueventd-lights' } else { $t }) $name
if ((Get-FileHash -LiteralPath $image).Hash.ToLowerInvariant() -ne $expected) { throw 'Input hash mismatch' }
Wait-Mode 'fastboot'
$variables = [ordered]@{product='spinel';serialno=$device;'current-slot'='a';'is-userspace'='no';unlocked='yes';'battery-soc-ok'='yes';'snapshot-update-status'='none';'slot-unbootable:a'='no'}
foreach ($key in $variables.Keys) { [void](Var $key $variables[$key]) }
if ([int](Var 'battery-voltage' $null) -lt 3700 -or [Convert]::ToInt64((Var 'partition-size:recovery_a' $null).Substring(2),16) -ne 104857600) { throw 'Capacity or voltage check failed' }
if ($Mode -eq 'restore') {
    $recoveryPath = '<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
    if ((Get-Item -LiteralPath $recoveryPath).Length -ne 104857600 -or (Get-FileHash -LiteralPath $recoveryPath).Hash.ToLowerInvariant() -ne $originalTwrp) { throw 'Recovery backup mismatch' }
    $flash = Fb-Checked @('flash','recovery_a',$recoveryPath)
    if (($flash -join "`n") -notmatch "Writing 'recovery_a'\s+OKAY") { throw 'Recovery restoration unconfirmed' }
}
Fb-Checked @('reboot','recovery') | Out-Null
Wait-Mode 'recovery'
$id = @(Adb-Checked @('shell','cat /proc/sys/kernel/random/boot_id'))[0]
if ($id -notmatch '^[0-9a-f-]{36}$') { throw 'Invalid TWRP boot ID' }
Adb-Checked @('shell','mkdir /tmp/tb371fc-219') | Out-Null
Adb-Checked @('push','-Z','D:/capture/test-228-ueventd-lights/scoped-vendor-twrp.sh','/tmp/tb371fc-219/write.sh') | Out-Null
Adb-Checked @('push','-Z',$image,"/tmp/tb371fc-219/$name") | Out-Null
Adb-Checked @('shell',"sh /tmp/tb371fc-219/write.sh $Mode $id $nextVendor")
