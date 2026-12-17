$ErrorActionPreference = 'Stop'
$fast = 'E:/android-sdk/platform-tools/fastboot.exe'
$serial = 'TB371FC-UNIT-A'
$img = '<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
$rollback = 'D:/capture/test-177-ack-dsi-150s/tb371fc-android16-firststage.img'
$aux = 'D:/capture/test-181-fastbootd-readonly'
New-Item -ItemType Directory -Path $aux | Out-Null
$timeline = "$aux/timeline.txt"
$clock = [Diagnostics.Stopwatch]::StartNew()
function Mark([string]$s) {
    "{0:o} +{1:F3}s {2}" -f [DateTimeOffset]::Now,$clock.Elapsed.TotalSeconds,$s |
        Tee-Object -FilePath $timeline -Append
}
function AssertFile($path, [long]$size, $sha) {
    if ((Get-Item -LiteralPath $path).Length -ne $size -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $sha) {
        throw "File check failed: $path"
    }
}
function Probe($name, $value) {
    $lines = @(& $fast -s $serial getvar $name 2>&1 | ForEach-Object { $_.ToString() })
    $rc = $LASTEXITCODE
    $lines | Add-Content "$aux/fastboot-getvar.txt"
    if ($rc -ne 0 -or (@($lines -match "^$([regex]::Escape($name)):\s*$value\s*$")).Count -ne 1) {
        throw "Device check failed: $name"
    }
    $lines -match "^$([regex]::Escape($name)):"
}
AssertFile $img 104857600 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
AssertFile $rollback 84230144 cd5acb26e2155c33affdfdac597602b1230b582fd1272708eb116539d0a89ba0
$existing = @(& $fast devices | Where-Object { $_ -match '\S' })
if ($existing.Count -ne 1 -or $existing[0] -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') { throw 'Unexpected Fastboot devices' }
Probe serialno TB371FC-UNIT-A
Probe product spinel
Probe current-slot a
Probe unlocked yes
Probe is-userspace no
Probe partition-size:recovery_a '0x0*6400000'
Probe battery-soc-ok yes
$voltage = Probe battery-voltage '[0-9]+'
if ([int]($voltage -replace '^.*:\s*','') -lt 3700) { throw "Battery gate: $voltage" }
$watcher = Start-Process python.exe -ArgumentList @('D:/capture/usb-descriptor-watch.py','--out',"$aux/usb-descriptors.jsonl",'--seconds','220','--interval','0.4') -WindowStyle Hidden -PassThru
Mark "Started USB descriptor capture PID=$($watcher.Id)"
Mark "Same-device TWRP recovery only"
& $fast -s $serial flash recovery_a $img 2>&1 | ForEach-Object { $_.ToString() } | Tee-Object "$aux/flash.log"
if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$aux/flash.log" -Pattern "Writing 'recovery_a'.*OKAY" -Quiet)) { throw 'Recovery flash failed' }
Mark "Request recovery userspace fastboot"
& $fast -s $serial reboot fastboot 2>&1 | ForEach-Object { $_.ToString() } | Tee-Object "$aux/reboot-fastboot.log"
if ($LASTEXITCODE -ne 0) {
    Mark 'Bootloader fastbootd reboot rejected; starting TWRP recovery for the ADB entry'
    & $fast -s $serial reboot recovery 2>&1 | Tee-Object "$aux/reboot-recovery.log"
    if ($LASTEXITCODE -ne 0) { throw 'Recovery reboot rejected' }
}

