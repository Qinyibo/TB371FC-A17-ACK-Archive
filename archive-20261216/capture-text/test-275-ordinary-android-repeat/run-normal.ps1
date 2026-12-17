[CmdletBinding()]
param([Parameter(Mandatory)] [ValidateSet('0','4')] [string]$Seconds)
$ErrorActionPreference='Stop'
$d=$PSScriptRoot
$variant="normal-$Seconds"
$target="$d/$variant"
$repo='<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification'
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$ref='D:/capture/test-237-gzip-normal-control/device'
$recovery='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$image="test-273-normal-android.img"
$path="D:/capture/test-273-ack-android-ordinary-boot/$image"
$manifest=Get-Content -LiteralPath "D:/capture/test-273-ack-android-ordinary-boot/SHA256SUMS"
$line=@($manifest | Where-Object { $_ -match ('^([0-9a-f]{64})\s+'+[regex]::Escape($image)+'$') })
if ($line.Length -ne 1) { throw 'Missing or duplicate normal hash' }
$expected=($line[0] -split '\s+')[0]
if ((Get-Item -LiteralPath $path).Length -ne 100663296 -or (Get-FileHash -LiteralPath $path).Hash -ne $expected) { throw 'Normal image does not match approved local manifest' }
$controls = @{}
foreach ($n in 0,4) {
    $root="D:/capture/test-263-start-kernel-marker/recovery-$n"
    $cdc=@(& "D:/capture/test-240-ack-entry-time-marker/read-usb-events.ps1" -TracePath "$root/usb.etl" -EventsPath "$root/device/events.jsonl" |
        Where-Object { $_.VID -eq '1d6b' -and $_.PID -eq '0104' -and $_.SecondsAfterRebootAck -gt 0 })
    if ($cdc.Count -ne 1) { throw "Expected one ACK CDC enumeration for recovery control $n" }
    $controls[$n]=$cdc[0]
}
$delta=$controls[4].SecondsAfterRebootAck-$controls[0].SecondsAfterRebootAck
if ($controls[0].Hub -ne $controls[4].Hub -or $controls[0].Port -ne $controls[4].Port -or $delta -lt 2.5 -or $delta -gt 5.5) {
    throw "Recovery timing was not calibrated on one USB port. Measured shift: $delta s"
}
if (Test-Path -LiteralPath $target) { throw "Test run already exists: $target" }
$listing=@(& $adb -P 5037 devices -l)
if (($listing | Where-Object { $_ -match '^TB371FC-UNIT-A\s+recovery\b' }).Count -ne 1) {
    throw 'Start from the restored original TWRP with the same tablet connected.'
}
New-Item -ItemType Directory -Path $target | Out-Null
$tester=(Get-Content -LiteralPath "$ref/run-237.py" -Raw).
    Replace('out.parent / "test-237.img"', ('Path("'+$path.Replace('\','/')+'")')).
    Replace('61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1',$expected)
[IO.File]::WriteAllText("$target/run-normal.py",$tester,[Text.UTF8Encoding]::new($false))
$restore=(Get-Content -LiteralPath "$ref/restore.ps1" -Raw).
    Replace($ref,$target).
    Replace('61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1',$expected)
[IO.File]::WriteAllText("$target/restore.ps1",$restore,[Text.UTF8Encoding]::new($false))
& "$repo/tools/ack-workflow/trace-usb-boot.ps1" -TracePath "$target/usb.etl" -Capture {
    $before=@(& $adb -P 5037 -s TB371FC-UNIT-A shell 'id -u; getprop ro.product.device; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a')
    if ($LASTEXITCODE -ne 0 -or $before.Count -ne 5 -or $before[0] -ne '0' -or $before[1] -ne 'TB371FC' -or $before[2] -ne '_a' -or $before[3] -notmatch "^$boot\s" -or $before[4] -notmatch "^$recovery\s") { throw 'Original TWRP baseline failed' }
    $before | Set-Content -LiteralPath "$target/stock-before.txt" -Encoding ascii
    & $adb -P 5037 -s TB371FC-UNIT-A reboot bootloader
    if ($LASTEXITCODE -ne 0) { throw 'TWRP did not request Fastboot' }
    $limit=(Get-Date).AddSeconds(45)
    while (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
        if ((Get-Date) -ge $limit) { throw 'Target Fastboot did not enumerate' }
        Start-Sleep -Milliseconds 550
    }
    try {
        $observer = Start-Job -ArgumentList "$d/observe-android.py" -ScriptBlock { param($script) python -B $script }
        try {
            python -B "$target/run-normal.py"
            $status=$LASTEXITCODE
        } finally {
            Stop-Job -Job $observer -ErrorAction SilentlyContinue
            Receive-Job -Job $observer -ErrorAction Continue | Set-Content -LiteralPath "$target/observer-job.txt"
            Remove-Job -Job $observer
        }
        $final=Get-Content -LiteralPath "$target/events.jsonl" -Tail 1 | ConvertFrom-Json
        if ($status -notin @(0,1) -or $final.event -ne 'device-final' -or $final.serial -ne 'TB371FC-UNIT-A' -or $final.slot -ne 'a') { throw 'No established same-device return' }
    } finally {
        if ((Test-Path -LiteralPath "$target/events.jsonl") -and (Select-String -Quiet -Pattern '"flash", "boot_a"' -LiteralPath "$target/events.jsonl")) {
            if ($final.event -eq 'device-final' -and $final.serial -eq 'TB371FC-UNIT-A' -and $final.slot -eq 'a' -and ($final.unbootable -eq 'yes' -or [int]$final.tries -lt 2)) {
                & "D:/capture/test-259-stock-envelope-entry/restore-stock-a.ps1" -Target $target
            } else {
                & "$target/restore.ps1"
            }
        }
    }
}
python -B "D:/capture/test-240-ack-entry-time-marker/summarize-cycle.py" "$target"
if ($LASTEXITCODE -ne 0) { throw 'Failed to summarize normal cycle' }
