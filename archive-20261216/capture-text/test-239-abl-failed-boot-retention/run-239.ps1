$ErrorActionPreference='Stop'
$d='D:/capture/test-239-abl-failed-boot-retention'
$repo='<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification'
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$rec='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$paths=@(
    @('D:/capture/test-237-gzip-normal-control/test-237.img',100663296,'61245d76d1ea588b45f0afadeaf53e146353d6937e204be1ba8a20fa127397f1'),
    @('D:/capture/test-238-xbl-log-control/test-238.img',57004032,'bf91d308adffe932ec0437c9cca9cc2be5aeba52c038bbb91b7e09d861f1f5d1'),
    @('D:/capture/test-214-ack-normal-boot-full/boot-a-before.img',100663296,$boot),
    @('<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img',104857600,$rec)
)
foreach ($file in $paths) {
    if ((Get-Item -LiteralPath $file[0]).Length -ne $file[1] -or (Get-FileHash -LiteralPath $file[0]).Hash -ne $file[2]) { throw "Image failed validation: $($file[0])" }
}
if (Test-Path -LiteralPath "$d/normal/events.jsonl") { throw 'This control was already attempted.' }
& "$repo/tools/ack-workflow/trace-usb-boot.ps1" -TracePath "$d/usb-239.etl" -Capture {
    $baseline=@(& $adb -P 5037 -s TB371FC-UNIT-A shell 'id -u; getprop ro.product.device; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a')
    if ($LASTEXITCODE -ne 0 -or $baseline.Count -ne 5 -or $baseline[0] -ne '0' -or $baseline[1] -ne 'TB371FC' -or $baseline[2] -ne '_a' -or $baseline[3] -notmatch "^$boot\s" -or $baseline[4] -notmatch "^$rec\s") { throw 'Original TWRP baseline verification failed' }
    $baseline | Set-Content -LiteralPath "$d/stock-before.txt" -Encoding ascii
    & $adb -P 5037 -s TB371FC-UNIT-A reboot bootloader
    if ($LASTEXITCODE -ne 0) { throw 'Original TWRP did not request bootloader' }
    $limit=(Get-Date).AddSeconds(45)
    while (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
        if ((Get-Date) -ge $limit) { throw 'Target Fastboot not available' }
        Start-Sleep -Milliseconds 600
    }
    try {
        python -B "$d/normal/run-237-replay.py"
        $code=$LASTEXITCODE
        $last=Get-Content -LiteralPath "$d/normal/events.jsonl" -Tail 1 | ConvertFrom-Json
        if ($code -notin @(0,1) -or $last.event -ne 'device-final' -or $last.serial -ne 'TB371FC-UNIT-A' -or $last.slot -ne 'a' -or $last.unbootable -ne 'no') { throw 'Normal boot did not reach the verified Fastboot return' }
        & "$d/next-recovery/run-and-restore.ps1"
    } finally {
        if ((Test-Path -LiteralPath "$d/normal/events.jsonl") -and (Select-String -Quiet -Pattern '"flash", "boot_a"' -LiteralPath "$d/normal/events.jsonl")) {
            & "$d/normal/restore.ps1"
        }
    }
}
