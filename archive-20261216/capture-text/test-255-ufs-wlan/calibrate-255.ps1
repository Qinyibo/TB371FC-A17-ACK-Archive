$ErrorActionPreference='Stop'
$env:PYTHONIOENCODING='utf-8:backslashreplace'
$env:PYTHONUTF8='1'
$d=$PSScriptRoot
$repo='<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification'
$adb='D:/TB371FC/platform-tools/adb.exe'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$stock='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$backup='<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
if ((Get-Item -LiteralPath $backup).Length -ne 104857600 -or (Get-FileHash -LiteralPath $backup).Hash -ne $stock) { throw 'Rollback file mismatch' }
$matches=@(Get-Content -LiteralPath "$d/SHA256SUMS" | Where-Object { $_ -match '^[a-f0-9]{64}  test-255.img$' })
if ($matches.Count -ne 1) { throw 'Expected one candidate hash' }
$sha=$matches[0].Substring(0,64)
$len=(Get-Item -LiteralPath "$d/test-255.img").Length
if ((Get-FileHash -LiteralPath "$d/test-255.img").Hash -ne $sha -or $len -gt 104857600) { throw 'Candidate hash or size mismatch' }
$runner="$d/device/run-255.py"
$source=[IO.File]::ReadAllText($runner)
if (!$source.Contains('CANDIDATE_SIZE') -or !$source.Contains('CANDIDATE_SHA')) { throw 'Unexpected staged runner' }
$enc=[Text.UTF8Encoding]::new($false)
[IO.File]::WriteAllText($runner,$source.Replace('CANDIDATE_SIZE',"$len").Replace('CANDIDATE_SHA',$sha),$enc)
if (!((& $adb devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')) { throw 'Expected same-device TWRP' }
$fixture=@(& $adb -s TB371FC-UNIT-A shell 'getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/recovery_a /dev/block/bootdevice/by-name/boot_a')
if ($LASTEXITCODE -ne 0 -or $fixture.Count -ne 3 -or $fixture[0] -ne '_a' -or $fixture[1] -notmatch "^$stock\s" -or $fixture[2] -notmatch "^$boot\s") { throw 'Initial readback mismatch' }
$fixture | Set-Content -LiteralPath "$d/stock-before.txt"
& "$repo/tools/ack-workflow/trace-usb-boot.ps1" -TracePath "$d/usb-255.etl" -Capture {
    & $adb -s TB371FC-UNIT-A reboot bootloader
    if ($LASTEXITCODE -ne 0) { throw 'Reboot to bootloader failed' }
    & "$d/run-and-restore.ps1"
}
