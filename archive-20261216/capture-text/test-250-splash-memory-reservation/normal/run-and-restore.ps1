$ErrorActionPreference='Stop'
$d='D:/capture/test-250-splash-memory-reservation/normal'
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
& $adb -P 5037 -s TB371FC-UNIT-A reboot bootloader
if ($LASTEXITCODE -ne 0) { throw 'TWRP could not request Fastboot' }
$deadline=(Get-Date).AddSeconds(45)
while (!((& $fb devices) -match '^TB371FC-UNIT-A\s+fastboot\s*$')) {
    if ((Get-Date) -ge $deadline) { throw 'Same-device Fastboot not available' }
    Start-Sleep -Milliseconds 700
}
$observer=Start-Job -ArgumentList "$d/observe-adb.py" -ScriptBlock { param($path); python -B $path }
try {
    python -B "$d/device/run-250-normal.py"
    $result=$LASTEXITCODE
} finally {
    Stop-Job -Job $observer
    Remove-Job -Job $observer
    if ((Test-Path "$d/device/events.jsonl") -and (Select-String -Quiet -Pattern '"flash", "boot_a"' -LiteralPath "$d/device/events.jsonl")) {
        & pwsh.exe -NoProfile -File "$d/device/restore.ps1"
        if ($LASTEXITCODE -ne 0) { throw 'Restore did not complete' }
    }
}
exit $result