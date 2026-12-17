$ErrorActionPreference='Stop'
$d='D:/capture/test-226-ack-fbe-panel'
$a='D:/capture/test-223-ack-fbe-physical-misc-ro'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$adb='D:/TB371FC/platform-tools/adb.exe'
$len=(Get-Item -LiteralPath (Join-Path $d 'test-226.img')).Length
$expected='de8e0626d439254f2d6d1dbbc86967bee3de2bdceb020d24534c01603e10694d'
if ((Get-FileHash -LiteralPath (Join-Path $d 'test-226.img')).Hash.ToLowerInvariant() -ne $expected -or $len -gt 104857600) { throw 'Test image verification failed' }
$vendor=[IO.File]::ReadAllText((Join-Path $a 'vendor-operation.ps1')).Replace($a,$d)
[IO.File]::WriteAllText((Join-Path $d 'vendor-operation.ps1'),$vendor)
$source=[IO.File]::ReadAllText((Join-Path $a 'device-r1/run-223.py')).Replace('test-223.img','test-226.img').Replace('57393152',"$len").Replace('71425f141c9dfc7ad6639af26db3dfd87e5e20aba2187715550a1cfc8e77b324',$expected).Replace('if code and "OKAY" not in output:', 'if code and "OKAY" not in output and "Device sent unknown status code:" not in output:').Replace('223 completed','226 completed')
$r1=Join-Path $d 'device-r1'
if (Test-Path -LiteralPath $r1) { throw 'Preserve previous recording' }
New-Item -ItemType Directory -Path $r1 | Out-Null
[IO.File]::WriteAllText((Join-Path $r1 'run-226.py'),$source)
python -B -c "import ast,pathlib; ast.parse(pathlib.Path(r'D:/capture/test-226-ack-fbe-panel/device-r1/run-226.py').read_bytes())"
if ($LASTEXITCODE -ne 0) { throw 'Invalid recording runner' }
pwsh.exe -NoProfile -File (Join-Path $d 'vendor-operation.ps1') -Mode install
if ($LASTEXITCODE -ne 0) { throw 'Scratch vendor installation failed; inspect existing device logs before any other write' }
try {
    & $adb -s TB371FC-UNIT-A reboot bootloader
    if ($LASTEXITCODE -ne 0) { throw 'Could not request Fastboot from TWRP' }
    $limit=(Get-Date).AddSeconds(65)
    while (((& $fb devices) -join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$') {
        if ((Get-Date) -ge $limit) { throw 'Fastboot did not enumerate' }
        Start-Sleep -Milliseconds 750
    }
    $observer=Start-Job -ArgumentList (Join-Path $d 'observe-adb.ps1'),(Join-Path $d 'adb-observation.log') -ScriptBlock { param($path,$log); & $path -Log $log }
    try {
        python -B (Join-Path $r1 'run-226.py')
        if ($LASTEXITCODE -ne 0) { throw 'ACK diagnostic failed validation' }
    } finally {
        Stop-Job -Job $observer
        Remove-Job -Job $observer
    }
    if ($LASTEXITCODE -ne 0) { throw 'ACK diagnostic failed validation' }
} finally {
    if (((& $fb devices) -join '') -match '^TB371FC-UNIT-A\s+fastboot\s*$') {
        pwsh.exe -NoProfile -File (Join-Path $d 'vendor-operation.ps1') -Mode restore
        if ($LASTEXITCODE -ne 0) { throw 'Vendor and recovery restore failed; inspect restore log' }
        $post=& $adb -s TB371FC-UNIT-A shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/misc /dev/block/bootdevice/by-name/recovery_a'
        $post | Set-Content -LiteralPath (Join-Path $d 'restore-readback.txt')
        if ($LASTEXITCODE -ne 0 -or @($post)[2] -notmatch '^8da2a417164d16dc15e3d41de1e769b8cf652c65254f784055d3c82a25c56a06\s' -or @($post)[3] -notmatch '^2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7\s') { throw 'Expected misc and recovery hashes not confirmed' }
    } else {
        throw 'Same-device Fastboot needed for tested restore'
    }
}