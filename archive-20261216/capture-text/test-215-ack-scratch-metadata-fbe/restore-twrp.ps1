param([Parameter(Mandatory)][string]$Log)
$ErrorActionPreference = 'Stop'
$fastboot = 'D:/TB371FC/platform-tools/fastboot.exe'
$adb = 'D:/TB371FC/platform-tools/adb.exe'
$serial = 'TB371FC-UNIT-A'
$backup = '<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
$expected = '2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
if (Test-Path -LiteralPath $Log) {throw 'Restore log exists'}
if ((Get-Item -LiteralPath $backup).Length -ne 104857600 -or (Get-FileHash -LiteralPath $backup).Hash.ToLowerInvariant() -ne $expected) {throw 'Backup mismatch'}
if (((& $fastboot devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {throw 'Wrong or missing Fastboot device'}
function Invoke-Fastboot([string[]]$Command) {
    $response = (& $fastboot -s $serial @Command 2>&1) | ForEach-Object ToString
    $code = $LASTEXITCODE
    Add-Content -LiteralPath $Log -Value $response
    if ($code -ne 0) {throw "Fastboot failed: $Command"}
    return $response
}
function Get-VariableValue([string]$Key) {
    $result = Invoke-Fastboot @('getvar',$Key)
    $match = [regex]::Match(($result -join "`n"),"(?m)^$([regex]::Escape($Key)):\s*([^\r\n]+)")
    if (!$match.Success) {throw "Cannot read $Key"}
    return $match.Groups[1].Value.Trim()
}
$checks = [ordered]@{product='spinel'; serialno=$serial; 'current-slot'='a'; 'is-userspace'='no'; unlocked='yes'; 'battery-soc-ok'='yes'; 'snapshot-update-status'='none'}
foreach ($key in $checks.Keys) {if ((Get-VariableValue $key) -ne $checks[$key]) {throw "Mismatch for $key"}}
$sizeText = Get-VariableValue 'partition-size:recovery_a'
if ([Convert]::ToInt64($sizeText.Substring(2),16) -ne 104857600 -or [int](Get-VariableValue 'battery-voltage') -lt 3700) {throw 'Capacity or battery check failed'}
$written = Invoke-Fastboot @('flash','recovery_a',$backup)
if (($written -join "`n") -notmatch "Writing 'recovery_a'\s+OKAY") {throw 'TWRP write not confirmed'}
Invoke-Fastboot @('reboot','recovery') | Out-Null
$deadline = (Get-Date).AddSeconds(65)
do {
    $seen = & $adb -P 5037 devices -l
    if ($seen -match '^TB371FC-UNIT-A\s+recovery\b') {
        $state = & $adb -P 5037 -s $serial shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/recovery_a /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/metadata'
        Add-Content -LiteralPath $Log -Value $state
        if ($LASTEXITCODE -ne 0 -or $state.Length -ne 5 -or $state[0] -ne '0' -or $state[1] -ne '_a' -or $state[2].Split(' ')[0] -ne $expected) {throw 'TWRP readback failed'}
        $state
        exit 0
    }
    Start-Sleep -Milliseconds 850
} until ((Get-Date) -gt $deadline)
throw 'TWRP did not enumerate'
