[CmdletBinding()]
param([Parameter(Mandatory)] [ValidateSet('0','4')] [string]$Seconds)
$ErrorActionPreference='Stop'
$d=$PSScriptRoot
$variant="recovery-$Seconds"
$target="$d/$variant"
$repo='<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification'
$adb='D:/TB371FC/platform-tools/adb.exe'
$ref='D:/capture/test-238-xbl-log-control'
$recovery='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$image="test-263-$variant.img"
$path="$d/$image"
$manifest=Get-Content -LiteralPath "$d/SHA256SUMS"
$line=@($manifest | Where-Object { $_ -match ('^([0-9a-f]{64})\s+'+[regex]::Escape($image)+'$') })
if ($line.Length -ne 1) { throw 'Missing or duplicate recovery hash' }
$expected=($line[0] -split '\s+')[0]
$length=(Get-Item -LiteralPath $path).Length
if ($length -le 4096 -or $length -gt 104857600 -or (Get-FileHash -LiteralPath $path).Hash -ne $expected) { throw 'Recovery image does not match approved local manifest' }
if (Test-Path -LiteralPath $target) { throw "Test run already exists: $target" }
New-Item -ItemType Directory -Path "$target/device" | Out-Null
$runner=(Get-Content -LiteralPath "$ref/run-238-template.py" -Raw).
    Replace('out.parent / "test-238.img"', ('Path("'+$path.Replace('\','/')+'")')).
    Replace('EXPECTED_SIZE',[string]$length).
    Replace('EXPECTED_SHA256',$expected)
[IO.File]::WriteAllText("$target/device/run-238.py",$runner,[Text.UTF8Encoding]::new($false))
$restore=(Get-Content -LiteralPath "$ref/run-and-restore.ps1" -Raw).Replace($ref,$target)
[IO.File]::WriteAllText("$target/run-and-restore.ps1",$restore,[Text.UTF8Encoding]::new($false))
& "$repo/tools/ack-workflow/trace-usb-boot.ps1" -TracePath "$target/usb.etl" -Capture {
    $before=@(& $adb -P 5037 -s TB371FC-UNIT-A shell 'id -u; getprop ro.product.device; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a')
    if ($LASTEXITCODE -ne 0 -or $before.Count -ne 5 -or $before[0] -ne '0' -or $before[1] -ne 'TB371FC' -or $before[2] -ne '_a' -or $before[3] -notmatch "^$boot\s" -or $before[4] -notmatch "^$recovery\s") { throw 'Original TWRP baseline failed' }
    $before | Set-Content -LiteralPath "$target/stock-before.txt" -Encoding ascii
    & $adb -P 5037 -s TB371FC-UNIT-A reboot bootloader
    if ($LASTEXITCODE -ne 0) { throw 'TWRP did not request Fastboot' }
    & "$target/run-and-restore.ps1"
}
python -B "$ref/decode-xbl-cdc.py" "$target/device/cdc.bin"
if ($LASTEXITCODE -ne 0) { Write-Warning 'XBL transfer incomplete. Timing still uses ETW and the confirmed Fastboot return.' }
python -B "D:/capture/test-240-ack-entry-time-marker/summarize-cycle.py" "$target/device"
if ($LASTEXITCODE -ne 0) { throw 'Failed to summarize recovery cycle' }
