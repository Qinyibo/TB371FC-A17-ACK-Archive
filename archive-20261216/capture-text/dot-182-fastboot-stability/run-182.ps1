param([switch]$Execute)
$ErrorActionPreference = 'Stop'
$dir = $PSScriptRoot
$fb = 'D:\TB371FC\platform-tools\fastboot.exe'
$adb = 'D:\TB371FC\platform-tools\adb.exe'
$serial = 'TB371FC-UNIT-A'
$backup = "$home\Documents\Codex\2026-11-20\new-chat-6\outputs\tb371fc-overnight-20261128\run-a-001\recovery-original.img"
$image = Join-Path $dir 'tb371fc-android16-firststage.img'
function Check-Image([string]$path,[long]$size,[string]$hash) {
    if ((Get-Item -LiteralPath $path).Length -ne $size -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hash) {
        throw "Image SHA-256 or size mismatch: $path"
    }
}
Check-Image $backup 104857600 '2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
Check-Image $image 84525056 '4a0c4da80a7985303d51f4c22ccf0ebf8d76ea9ffa93fb4d8859159ae213d82f'
if (!$Execute) { 'PASS image and original recovery hashes. No device changes.'; return }

$busy=Get-CimInstance Win32_Process | Where-Object {
    $_.Name -eq 'fastboot.exe' -or ($_.Name -eq 'python.exe' -and $_.CommandLine -match '(collector\.py|--handshake)')
}
if ($busy) { throw 'Existing Fastboot command or CDC collector. Do not compete for the device.' }
$devices=@(& $fb devices | Where-Object { $_ -match '\S' })
if ($LASTEXITCODE -ne 0 -or $devices.Count -ne 1 -or $devices[0] -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
    throw 'Not exactly the expected test tablet in Fastboot.'
}
function Query([string]$key,[string]$value) {
    $out = @(& $fb -s $serial getvar $key 2>&1 | ForEach-Object ToString)
    if ($LASTEXITCODE -ne 0) { throw "Query failed: $key" }
    $matches = @($out | Select-String -Pattern "^$([regex]::Escape($key)):\s*($value)\s*$")
    if ($matches.Count -ne 1) { throw "Unexpected response: $key" }
    $matches[0].Matches[0].Groups[1].Value
}
$pre=[ordered]@{
    serial=Query 'serialno' 'TB371FC-UNIT-A'
    product=Query 'product' 'spinel'
    slot=Query 'current-slot' 'a'
    unlocked=Query 'unlocked' 'yes'
    userspace=Query 'is-userspace' 'no'
    capacity=Query 'partition-size:recovery_a' '0x0*6400000'
    battery=Query 'battery-soc-ok' 'yes'
    mv=[int](Query 'battery-voltage' '[0-9]+')
}
if ($pre.mv -lt 3700) { throw "Battery voltage $($pre.mv) mV is below the established 3700 mV test floor." }

$python=(Get-Command python.exe).Source
$collector='D:\capture\test-178-ack-host-ready-short\collector.py'
& $python -B -c 'import serial' 
if ($LASTEXITCODE) { throw 'Collector dependency pyserial unavailable; no flash performed.' }
$run=Join-Path $dir ("live-"+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$aux="$run-aux"
New-Item -Path $aux -ItemType Directory | Out-Null
$pre | ConvertTo-Json | Set-Content "$aux\preflight.json" -Encoding utf8
$argsForCollector=@('-B',$collector,$run,'--seconds','235','--post-loss-seconds','35','--handshake','--adb',$adb,'--adb-serial','TB371FC-LINUX618-DIAG','--usb-backend','auto')
$watch=Start-Process $python -ArgumentList $argsForCollector -WindowStyle Hidden -PassThru -RedirectStandardOutput "$aux\collector.out" -RedirectStandardError "$aux\collector.err"
$observed=$false
for ($i=0; $i -lt 60; $i++) {
    if ($watch.HasExited) { throw 'Collector exited before flash.' }
    if ((Test-Path "$run\events.jsonl") -and
        (Select-String -LiteralPath "$run\events.jsonl" -Pattern '"event": "usb_present".*"fastboot"' -Quiet)) {
        $observed=$true
        break
    }
    Start-Sleep -Milliseconds 250
}
if (!$observed) { throw 'Collector did not observe the device in Fastboot before flash.' }
if ([int](Query 'battery-voltage' '[0-9]+') -lt 3700) { throw 'Battery voltage dropped below the floor before flash.' }
& $fb -s $serial flash recovery_a $image 2>&1 | Tee-Object -FilePath "$aux\flash.log"
if ($LASTEXITCODE -ne 0) { throw 'Recovery flash failed; stop and preserve evidence.' }
& $fb -s $serial reboot recovery 2>&1 | Tee-Object -FilePath "$aux\reboot.log"
if ($LASTEXITCODE -ne 0) { throw 'Reboot to recovery failed; stop and preserve evidence.' }
Wait-Process -InputObject $watch -Timeout 300
& $fb devices | Tee-Object -FilePath "$aux\return.txt"
foreach($file in (Get-ChildItem -LiteralPath $run -File | Sort-Object Name)) {
    $h=Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256
    '{0}  {1}' -f $h.Hash.ToLowerInvariant(),$file.Name | Add-Content -LiteralPath "$aux\SHA256SUMS"
}
if (@(& $fb devices | Where-Object { $_ -match '^TB371FC-UNIT-A\s+fastboot\s*$' }).Count -ne 1 -or
    (Query 'is-userspace' 'no') -ne 'no') {
    throw 'Independent return to bootloader Fastboot not confirmed; do not rerun.'
}
$tagged=Get-ChildItem -LiteralPath $run -Filter '*cdc*' -File | Where-Object {$_.Extension -eq '.txt'}
if (!$tagged -or !($tagged | Select-String -Pattern 'PASS all five A-slot filesystems mounted and read from UFS' -Quiet)) {
    throw 'No five-filesystem PASS in the CDC capture. Inspect raw logs before retrying.'
}
'PASS five read-only UFS roots and same-device return to bootloader Fastboot.'
