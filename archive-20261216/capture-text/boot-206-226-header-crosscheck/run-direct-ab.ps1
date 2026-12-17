$ErrorActionPreference='Stop'
$d='D:/capture/boot-206-226-header-crosscheck'
$seed='D:/capture/test-217-ack-panic-delay'
$fb='D:/TB371FC/platform-tools/fastboot.exe'
$adb='D:/TB371FC/platform-tools/adb.exe'
$template=[IO.File]::ReadAllText((Join-Path $seed 'device-r1/run-217.py'))
$rollbackTemplate=[IO.File]::ReadAllText((Join-Path $seed 'restore-217.ps1'))
$prior='357e5c26751bb35825a78230b34364ad26b43dc765b58b9fdeedf4d894cd1d0d'
foreach($leg in @('good','newer')){
    $image="boot-a-check-$leg.img"
    $line=@(Get-Content (Join-Path $d 'direct-ab.sha256') | Where-Object {$_ -match ('^[a-f0-9]{64}  '+[regex]::Escape($image)+'$')})
    if ($line.Count -ne 1) {throw 'Unambiguous offline manifest required'}
    $hash=$line[0].Substring(0,64)
    if ((Get-FileHash -LiteralPath (Join-Path $d $image)).Hash.ToLowerInvariant() -ne $hash) {throw 'Manifest hash mismatch'}
    $capture=Join-Path $d "device-$leg"
    if(Test-Path -LiteralPath $capture){throw 'Existing capture path'}
    New-Item -ItemType Directory -Path $capture | Out-Null
    $script=$template.Replace('test-217-full.img',$image).Replace($prior,$hash).Replace('TB371FC_NATIVE_FIRSTSTAGE_HANDOFF','TB371FC_DIRECT_BOOT_CONTROL kernel=').Replace('"TB371FC_NATIVE_",','"TB371FC_DIRECT_BOOT_CONTROL",').Replace('217 completed','Early ACK control').Replace('if code and "OKAY" not in output:', 'if code and "OKAY" not in output and "Device sent unknown status code:" not in output:')
    $scriptPath=Join-Path $capture 'run.py'
    [IO.File]::WriteAllText($scriptPath,$script)
    python -B -c 'import ast,sys; ast.parse(open(sys.argv[1],encoding="utf-8").read())' $scriptPath
    if($LASTEXITCODE -ne 0){throw 'Collector parse failed'}
    $restore=$rollbackTemplate.Replace($seed,$capture).Replace($prior,$hash).Replace('if ($status -ne 0) { throw ''TWRP reboot command failed'' }','if ($status -ne 0 -and ($request -join " ") -notmatch "Device sent unknown status code:") { throw ''TWRP reboot command failed'' }')
    $restorePath=Join-Path $capture 'restore.ps1'
    [IO.File]::WriteAllText($restorePath,$restore)
    if (!((& $adb devices -l) -match '^TB371FC-UNIT-A\s+recovery\b')){throw 'Expected TWRP entry'}
    $readback=@(& $adb -s TB371FC-UNIT-A shell 'id -u; getprop ro.boot.slot_suffix; sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a')
    if($LASTEXITCODE -ne 0 -or $readback[0] -ne '0' -or $readback[1] -ne '_a' -or $readback[2] -notmatch '^123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626\s' -or $readback[3] -notmatch '^2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7\s'){throw 'Current originals do not match preflight'}
    & $adb -s TB371FC-UNIT-A reboot bootloader
    if($LASTEXITCODE -ne 0){throw 'TWRP reboot error'}
    $limit=(Get-Date).AddSeconds(45)
    while(((& $fb devices)-join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$'){
        if((Get-Date) -ge $limit){throw 'Fastboot absent'}
        Start-Sleep -Milliseconds 650
    }
    try{
        python -B $scriptPath
        $observed=$LASTEXITCODE
    }finally{
        if(Test-Path -LiteralPath (Join-Path $capture 'events.jsonl')){
            $events=Get-Content -LiteralPath (Join-Path $capture 'events.jsonl')
            if ($events -match '"args": \["-s", "TB371FC-UNIT-A", "flash", "boot_a"') {
                if(((& $fb devices)-join '') -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$'){throw 'Restore needs same-device Fastboot'}
                & $restorePath
            }
        }
    }
    if($observed -ne 0){
        if($leg -eq 'good'){Write-Output 'Known-kernel CDC control unresolved. Second leg not run.'}
        exit $observed
    }
}