$ErrorActionPreference='Stop'
$id='TB371FC-UNIT-A'
$adb='D:/TB371FC/platform-tools/adb.exe'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$d=$PSScriptRoot
$boot='D:/capture/test-214-ack-normal-boot-full/boot-a-before.img'
$dtbo='D:/capture/test-195-normal-boot-dtbo-readback/dtbo-a-original.img'
$hashboot='123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626'
$hashdtbo='d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17'
$hashrec='2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7'
function F {
    param([string[]]$ArgumentList)
    $lines=@(& $fb -s $id @ArgumentList 2>&1 | ForEach-Object ToString)
    $rc=$LASTEXITCODE
    $lines | Add-Content -LiteralPath "$dlate-restore.log"
    if($rc -ne 0){throw "Fastboot failed: $($ArgumentList[0])"}
    return ($lines -join "`n")
}
if((Get-Content -LiteralPath "$dun-status.log" -Raw) -match 'runner completed including rollback readback'){throw 'Original runner already restored stock'}
$old=[IO.File]::Open("$doard-owner.lock",[IO.FileMode]::Open,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
try {
 if((Get-Content -LiteralPath "$dun-status.log" -Raw) -match 'runner completed including rollback readback'){throw 'Original runner already restored stock'}
 if((Get-Item -LiteralPath $boot).Length -ne 100663296 -or (Get-FileHash -LiteralPath $boot).Hash -ne $hashboot){throw 'Boot backup mismatch'}
 if((Get-Item -LiteralPath $dtbo).Length -ne 25165824 -or (Get-FileHash -LiteralPath $dtbo).Hash -ne $hashdtbo){throw 'DTBO backup mismatch'}
 $devices=@(& $fb devices | Where-Object {$_ -match '\S'})
 if($devices.Count -ne 1 -or $devices[0] -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$'){throw 'Expected exactly one known Fastboot board'}
 $log="$dlate-restore.log"
 "[late rollback] $(Get-Date -Format o)"| Add-Content -LiteralPath $log
 $guard=[ordered]@{'product'='spinel';'serialno'=$id;'current-slot'='a';'is-userspace'='no';'unlocked'='yes';'battery-soc-ok'='yes';'snapshot-update-status'='none';'partition-size:boot_a'='0x6000000';'partition-size:dtbo_a'='0x1800000';'partition-size:recovery_a'='0x6400000'}
 foreach($k in $guard.Keys){$v=F @('getvar',$k); if($v -notmatch ('(?m)^'+[regex]::Escape($k)+':\s*'+[regex]::Escape($guard[$k])+'\s*$')){throw "Unexpected $k"}}
 $v=F @('getvar','battery-voltage')
 if($v -notmatch '(?m)^battery-voltage:\s*(\d+)' -or [int]$Matches[1] -lt 3700){throw 'Voltage preflight failed'}
 if((F @('flash','boot_a',$boot)) -notmatch "Writing 'boot_a'\s+OKAY"){throw 'Boot restore not confirmed'}
 if((F @('flash','dtbo_a',$dtbo)) -notmatch "Writing 'dtbo_a'\s+OKAY"){throw 'DTBO restore not confirmed'}
 F @('reboot','recovery') | Out-Null
 $end=(Get-Date).AddSeconds(70)
 while(-not ((& $adb -P 5037 devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')){if((Get-Date) -gt $end){throw 'No TWRP readback after restore'}; Start-Sleep -Milliseconds 750}
 $read=@(& $adb -P 5037 -s $id shell 'getprop ro.product.device; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/dtbo_a /dev/block/bootdevice/by-name/recovery_a')
 $read | Add-Content -LiteralPath $log
 if($LASTEXITCODE -ne 0 -or $read.Count -ne 5 -or $read[0] -ne 'TB371FC' -or $read[1] -ne '_a' -or $read[2] -notmatch "^$hashboot\s" -or $read[3] -notmatch "^$hashdtbo\s" -or $read[4] -notmatch "^$hashrec\s"){throw 'Final stock readback failed'}
 "$(Get-Date -Format o) runner completed including rollback readback (late recovery)" | Add-Content -LiteralPath "$dun-status.log"
 Write-Output 'All original partition hashes confirmed in TWRP'
} finally { $old.Dispose() }
