$ErrorActionPreference='Stop'
$d=$PSScriptRoot
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$id='TB371FC-UNIT-A'
$boot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$recovery='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
$stock='d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17'
$neutral='7f2238bef5134a945cfb211ef785f57528baa4922ef854c1890158cf9e2059fa'
$source='D:/capture/test-195-normal-boot-dtbo-readback'
$log=Join-Path $d 'dtbo-transaction.log'
function Verify-Image($Path,$Hash) {
    if ((Get-Item -LiteralPath $Path).Length -ne 25165824 -or (Get-FileHash -LiteralPath $Path).Hash -ne $Hash){throw "DTBO image mismatch $Path"}
}
function Wait-Mode([ValidateSet('recovery','fastboot')]$Mode) {
    $end=(Get-Date).AddSeconds(65)
    do {
        if ($Mode -eq 'recovery'){
            if ((& $adb -P 5037 devices -l) -match '^TB371FC-UNIT-A\s+recovery\b'){return}
        } elseif (((& $fb devices) -join "`n") -match '^TB371FC-UNIT-A\s+fastboot\s*$'){return}
        Start-Sleep -Milliseconds 750
    } until ((Get-Date) -gt $end)
    throw "Did not find same-device $Mode"
}
function Check-Recovery($Hash) {
    $lines=@(& $adb -P 5037 -s $id shell 'id -u; getprop ro.product.device; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a /dev/block/bootdevice/by-name/dtbo_a')
    $result=$LASTEXITCODE
    $lines | Tee-Object -FilePath $log -Append
    if ($result -ne 0 -or $lines.Count -ne 6 -or $lines[0] -ne '0' -or $lines[1] -ne 'TB371FC' -or $lines[2] -ne '_a' -or $lines[3] -notmatch "^$boot\s" -or $lines[4] -notmatch "^$recovery\s" -or $lines[5] -notmatch "^$Hash\s"){throw 'TWRP readback mismatch'}
}
function Enter-Fastboot {
    if ((& $adb -P 5037 devices -l) -match '^TB371FC-UNIT-A\s+recovery\b'){
        & $adb -P 5037 -s $id reboot bootloader
        if ($LASTEXITCODE -ne 0){throw 'TWRP reboot failed'}
    }
    Wait-Mode fastboot
    $vars=[ordered]@{'product'='spinel';'serialno'=$id;'current-slot'='a';'is-userspace'='no';'unlocked'='yes';'battery-soc-ok'='yes';'snapshot-update-status'='none';'partition-size:dtbo_a'='0x1800000'}
    foreach($k in $vars.Keys){
        $v=@(& $fb -s $id getvar $k 2>&1 | ForEach-Object ToString)
        $status=$LASTEXITCODE
        $v | Add-Content -LiteralPath $log
        $m=[regex]::Match(($v -join "`n"),"(?m)^$([regex]::Escape($k)):\s*([^\r\n]+)")
        if ($status -ne 0 -or !$m.Success -or $m.Groups[1].Value.Trim() -ne $vars[$k]){throw "Unexpected $k"}
    }
    $v=@(& $fb -s $id getvar battery-voltage 2>&1 | ForEach-Object ToString)
    if ($LASTEXITCODE -ne 0 -or ($v -join "`n") -notmatch '(?m)^battery-voltage:\s*(\d+)' -or [int]$Matches[1] -lt 3700){throw 'Voltage preflight failed'}
}
function Flash-Overlay($Path) {
    $f=@(& $fb -s $id flash dtbo_a $Path 2>&1 | ForEach-Object ToString)
    $status=$LASTEXITCODE
    $f | Tee-Object -FilePath $log -Append
    if ($status -ne 0 -or ($f -join "`n") -notmatch "Writing 'dtbo_a'\s+OKAY"){throw 'Incomplete DTBO write'}
}
function Enter-Recovery {
    $r=@(& $fb -s $id reboot recovery 2>&1 | ForEach-Object ToString)
    $status=$LASTEXITCODE
    $r | Add-Content -LiteralPath $log
    if ($status -ne 0 -and ($r -join ' ') -notmatch 'Device sent unknown status code:'){throw 'Recovery reboot failed'}
    Wait-Mode recovery
}
$original="$source/dtbo-a-original.img"
$candidate="D:/capture/test-270-ack-labelled-overlay/dtbo-a-entry2-control.img"
Verify-Image $original $stock
Verify-Image $candidate $neutral
Wait-Mode recovery
Check-Recovery $stock
Enter-Fastboot
try {
    Flash-Overlay $candidate
    Enter-Recovery
    Check-Recovery $neutral
    & "$d/run-normal.ps1" -Seconds 0
    Check-Recovery $neutral
    & "$d/run-normal.ps1" -Seconds 4
} finally {
    Enter-Fastboot
    Flash-Overlay $original
    Enter-Recovery
    Check-Recovery $stock
}