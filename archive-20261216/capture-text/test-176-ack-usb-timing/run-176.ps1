param([switch]$Execute)
$ErrorActionPreference='Stop'
$repo='<HOST-HOME>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification'
$root=Split-Path $repo
$backup='<HOST-HOME>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
$fast='E:/android-sdk/platform-tools/fastboot.exe'
$adb='E:/android-sdk/platform-tools/adb.exe'
$python=(Get-Command python.exe).Source
$collector=Join-Path $root 'offline/wt-d-evidence/host-work/session-helpers/2026-11-28-codex/los23-local/los23-evidence-collect.py'
$img='D:/capture/test-175b-ack-usb-stream-sha/tb371fc-android16-firststage.img'
$images='D:/TB371FC-6.18-工程归档/05-共享镜像与构建输入/ACK-6.18系列/Codex-Dot/test-172-ack-usb-only/构建产物'
$dir='D:/capture/test-176-ack-usb-timing-live'
$aux="$dir-aux"
$rule='TB371FC-Test176-NBD'
$serial='TB371FC-UNIT-A'
function Confirm-File([string]$path,[long]$bytes,[string]$sha){
    if ((Get-Item -LiteralPath $path).Length -ne $bytes -or (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $sha) {
        throw "File validation failed for $path"
    }
}
Confirm-File $backup 104857600 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7
Confirm-File $img 84230144 5887a1619133398f26360a82dbc24bd4d388595e9f4bcadbf62cfbfb40f0e628
Confirm-File "$images/images/vendor.raw" 537075712 84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021
Confirm-File "$images/images/system.raw" 1617625088 95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21
Confirm-File 'D:/capture/test-174-ack-usb-data1g/data.gz.nbd' 153329664 d0649df16a842b37fce53408008958a6984254ee946598f0731dae58ac3be7f9
if (!$Execute){'Recovery, stock rollback, system, vendor and padded data SHA-256 verified'; return}
$prior=Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object {
    $_.CommandLine -like '*los23-evidence-collect.py*--handshake*'
}
if($prior){throw 'An earlier CDC handshake collector is still active'}
$devices=@(& $fast devices | Where-Object { $_ -match '\S' })
if ($LASTEXITCODE -ne 0 -or $devices.Count -ne 1 -or $devices[0] -notmatch '^TB371FC-UNIT-A\s+fastboot\s*$'){throw 'Expected only TB371FC-UNIT-A in Fastboot'}
New-Item -Path $aux -ItemType Directory | Out-Null
function Confirm-Var([string]$name,[string]$expected) {
    $out=& $fast -s $serial getvar $name 2>&1 | ForEach-Object { $_.ToString() }
    $out | Add-Content "$aux/fastboot-preflight.txt"
    if ($LASTEXITCODE -ne 0 -or ($out -match "^$([regex]::Escape($name)):\s*$expected\s*$").Count -ne 1) { throw "Fastboot $name mismatch" }
    return ($out -match "^$([regex]::Escape($name)):\s*$expected\s*$")[0]
}
Confirm-Var product 'spinel'
Confirm-Var serialno 'TB371FC-UNIT-A'
Confirm-Var current-slot 'a'
Confirm-Var unlocked 'yes'
Confirm-Var is-userspace 'no'
Confirm-Var partition-size:recovery_a '0x0*6400000'
Confirm-Var battery-soc-ok 'yes'
$voltageLine=Confirm-Var battery-voltage '[0-9]+'
$voltage=[int]($voltageLine -replace '^.*:\s*','')
if ($voltage -lt 3700){throw "Battery voltage $voltage mV is below this run's floor"}
if (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue){throw 'Existing test firewall rule'}
$watch=$null
$server=$null
try {
    New-NetFirewallRule -Name $rule -DisplayName $rule -Direction Inbound -Action Allow -Protocol TCP -LocalAddress <LAN-IP> -RemoteAddress <LAN-IP> -LocalPort 3717,3718,3719 -Program $python | Out-Null
    $watch=Start-Process powershell.exe -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File','D:/TB371FC-6.18-工程归档/01-Codex与Dot/ACK-6.18系列/test-162-ack-usb-nbd-live-aux/源码与补丁/watch-ncm.ps1') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$aux/ncm.log" -RedirectStandardError "$aux/ncm.err"
    $server=Start-Process $python -ArgumentList @("$(Join-Path $repo 'tools/ack-workflow/serve-native-nbd.py')","$images/images",'D:/capture/test-174-ack-usb-data1g/images.sha256','--usb-only','--data-image','D:/capture/test-174-ack-usb-data1g/data.gz.nbd') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$aux/nbd.log" -RedirectStandardError "$aux/nbd.err"
    $collect=Start-Process $python -ArgumentList @($collector,$dir,'--seconds','1050','--post-loss-seconds','60','--handshake','--adb',$adb,'--adb-ports','5037,5038,5039','--adb-serial-auto','--usb-backend','auto') -WindowStyle Hidden -PassThru -RedirectStandardOutput "$aux/collector.stdout" -RedirectStandardError "$aux/collector.stderr"
    $descriptor=Start-Process $python -ArgumentList @('D:/capture/usb-descriptor-watch.py','--out',"$aux/usb-descriptors.jsonl",'--seconds','1050','--interval','0.4') -WindowStyle Hidden -PassThru
    [ordered]@{collector=$collect.Id; descriptor=$descriptor.Id; ncm=$watch.Id; nbd=$server.Id; rule=$rule} | ConvertTo-Json | Set-Content "$aux/pids.json"
    $ready=$false
    for($i=0;$i -lt 60;$i++){
        if ($collect.HasExited -or $watch.HasExited -or $server.HasExited){throw 'Capture or NBD helper exited before flash'}
        if ((Test-Path "$dir/events.jsonl") -and (Select-String -LiteralPath "$dir/events.jsonl" -Pattern '"event": "usb_present".*"fastboot"' -Quiet)){ $ready=$true; break }
        Start-Sleep -Milliseconds 250
    }
    if(!$ready){throw 'No Fastboot observation from the new collector'}
    if (!(Select-String -LiteralPath 'D:/capture/test-175b-ack-usb-stream-sha-live-aux/flash.log' -Pattern "Writing 'recovery_a'.*OKAY" -Quiet)) {throw '175b write evidence missing'}
    'Reused installed 175b recovery. No write in this run.' | Set-Content "$aux/reuse-recovery.txt"
    & $fast -s $serial reboot recovery 2>&1 | Tee-Object "$aux/reboot-recovery.log"
    if ($LASTEXITCODE -ne 0){throw 'recovery reboot failed'}
    Wait-Process -Id $server.Id -Timeout 285 -ErrorAction Stop
    foreach($entry in @('system: closed after 1617625088 bytes','vendor: closed after 537075712 bytes','data: closed after 153329664 bytes')) {
        if (!(Select-String -LiteralPath "$aux/nbd.log" -SimpleMatch $entry -Quiet)) { throw "Missing full transfer $entry" }
    }
} finally {
    if($watch -and !$watch.HasExited){Stop-Process -InputObject $watch}
    if($server -and !$server.HasExited){Stop-Process -InputObject $server}
    if(Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue){Remove-NetFirewallRule -Name $rule}
}