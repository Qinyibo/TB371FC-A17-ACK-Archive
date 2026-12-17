$ErrorActionPreference='Stop'
$d='D:/capture/test-229-scratch-pdb-traverse-r2'
$a='D:/capture/test-223-ack-fbe-physical-misc-ro'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$adb='D:/TB371FC/platform-tools/adb.exe'
$len=(Get-Item -LiteralPath 'D:\capture\test-229-scratch-pdb-traverse\test-229.img').Length
$expected='e0ea89c87790c9d6c17d8cb6a0cd5ab6dfcd1bff97c9a33345fd5b327fc88e58'
if ((Get-FileHash -LiteralPath 'D:\capture\test-229-scratch-pdb-traverse\test-229.img').Hash.ToLowerInvariant() -ne $expected -or $len -gt 104857600) { throw 'Test image verification failed' }
$vendor=[IO.File]::ReadAllText((Join-Path $d 'scoped-vendor-operation.template.ps1'))
[IO.File]::WriteAllText((Join-Path $d 'vendor-operation.ps1'),$vendor)
$source=[IO.File]::ReadAllText((Join-Path $a 'device-r1/run-223.py')).Replace('test-223.img','test-229.img').Replace('57393152',"$len").Replace('71425f141c9dfc7ad6639af26db3dfd87e5e20aba2187715550a1cfc8e77b324',$expected).Replace('if code and "OKAY" not in output:', 'if code and "OKAY" not in output and "Device sent unknown status code:" not in output:').Replace('223 completed','229 completed').Replace('candidate = out.parent / "test-229.img"','candidate = Path("D:/capture/test-229-scratch-pdb-traverse/test-229.img")').Replace('p.pid == 0x0104','p.pid in (0x0104, 0x0106)').Replace('boot_start + 90','boot_start + 177').Replace('"Call trace:"','"Call trace:", "TB371FC_ANDROID_RETURN", "TB371FC_ANDROID_REBOOT"')
$r1=Join-Path $d 'device-r1'
if (Test-Path -LiteralPath $r1) { throw 'Preserve previous recording' }
New-Item -ItemType Directory -Path $r1 | Out-Null
[IO.File]::WriteAllText((Join-Path $r1 'run-229.py'),$source)
python -B -c "import ast,pathlib; ast.parse(pathlib.Path(r'D:/capture/test-229-scratch-pdb-traverse/device-r1/run-229.py').read_bytes())"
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
    $observer=Start-Job -ArgumentList (Join-Path $d 'observe-adb.py') -ScriptBlock { param($path); python -B $path }
    try {
        python -B (Join-Path $r1 'run-229.py')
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