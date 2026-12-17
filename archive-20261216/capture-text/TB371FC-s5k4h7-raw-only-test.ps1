$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe'; $f='E:\android-sdk\platform-tools\fastboot.exe'
$s='TB371FC-LINUX618-DIAG'; $id='TB371FC-UNIT-A'
$base='D:\capture\TB371FC-QS-Android-media-DIAG.img'
$trial='D:\capture\TB371FC-S5K4H7-CAMSS-ONLY-DIAG.img'
$ko='D:\capture\TB371FC-CAMCC-PROBE.ko'
$baseSha='07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a'
$trialSha='ab648050d71b4e9830c326ef30ef1e70b3e6b32a6c7efbc38e56e4c11a5cdcf3'
$koSha='f22799464d46c14a02fa302e420f05d3632992e0b2c0b3fc7703bca809dde4e8'
function Run([string]$Exe,[string[]]$Argv,[int]$Ms=6500){
 $psi=[Diagnostics.ProcessStartInfo]::new($Exe)
 foreach($x in $Argv){[void]$psi.ArgumentList.Add($x)}
 $psi.UseShellExecute=$false;$psi.CreateNoWindow=$true
 $psi.RedirectStandardOutput=$true;$psi.RedirectStandardError=$true
 $p=[Diagnostics.Process]::Start($psi)
 $o=$p.StandardOutput.ReadToEndAsync();$e=$p.StandardError.ReadToEndAsync()
 if(!$p.WaitForExit($Ms)){
  try{$p.Kill()}catch{}
  throw "Timed out after $Ms ms: $($Argv[0]) $($Argv[1])"
 }
 [pscustomobject]@{rc=$p.ExitCode;text=($o.Result+$e.Result).Trim()}
}
function Ad([string]$cmd,[int]$Ms=6500,[string]$serial=$s){
 $x=Run $a @('-s',$serial,'shell',$cmd) $Ms
 if($x.rc){throw $x.text}
 $x.text
}
function FB {
 $l=Run $f @('devices') 4000
 $l.text -match "(?m)^$id\s+fastboot"
}
function WaitFB([int]$Secs=35){
 $end=[DateTime]::UtcNow.AddSeconds($Secs)
 do{try{if(FB){return}}catch{}; Start-Sleep -Seconds 1}while([DateTime]::UtcNow -lt $end)
 throw 'Verified Fastboot device not available'
}
function Flash([string]$img){
 foreach($pair in @(@('product','product:\s*spinel\b'),@('current-slot','current-slot:\s*a\b'),@('unlocked','unlocked:\s*(yes|true)\b'),@('is-userspace','is-userspace:\s*(no|false)\b'),@('partition-size:boot_a','partition-size:boot_a:\s*0x0*6000000\b'))){
  $z=Run $f @('-s',$id,'getvar',$pair[0])
  if($z.rc -or $z.text -notmatch $pair[1]){throw "Fastboot guard $($pair[0]): $($z.text)"}
 }
 $z=Run $f @('-s',$id,'flash','boot_a',$img) 23000
 $z.text
 if($z.rc -or $z.text -notmatch "(?m)Writing 'boot_a'\s+OKAY"){throw 'Flash not confirmed'}
 $z=Run $f @('-s',$id,'reboot')
 $z.text
 if($z.rc){throw 'Boot command failed'}
}
function Boot([string]$hash,[int]$Secs=110){
 $end=[DateTime]::UtcNow.AddSeconds($Secs)
 do{
  $ok=$null
  try{$ok=Ad 'getprop sys.boot_completed; getprop ro.boot.serialno; getprop ro.boot.slot_suffix' 2600}catch{}
  if($ok -match "(?s)^1\s+$id\s+_a$"){
   $disk=Ad 'sha256sum /dev/block/by-name/boot_a' 9500
   if($disk -notmatch $hash){throw 'Boot hash readback mismatch'}
   return
  }
  Start-Sleep -Seconds 2
 }while([DateTime]::UtcNow -lt $end)
 throw 'Android did not return within the bounded window'
}
foreach($x in @(@($base,$baseSha),@($trial,$trialSha))){
 if((Get-Item -LiteralPath $x[0]).Length -ne 100663296 -or (Get-FileHash -LiteralPath $x[0]).Hash -ne $x[1]){throw 'Boot input image validation failed'}
}
if((Get-FileHash -LiteralPath $ko).Hash -ne $koSha){throw 'CAMCC module validation failed'}
Boot $baseSha 6
$b=Ad 'cat /sys/class/power_supply/mm8013/capacity'
if($b -notmatch '^\d+$' -or [int]$b -lt 30){throw 'Battery below 30 percent'}
if((Ad 'cat /proc/asound/card0/pcm0p/sub0/status') -ne 'closed'){throw 'User audio is still active; no reboot'}
Ad 'test -b /dev/block/by-name/recovery_a; pidof watchdogd; cat /sys/class/watchdog/watchdog0/state; cat /sys/class/watchdog/watchdog0/timeout'
$log='D:\capture\TB371FC-s5k4h7-raw-only-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log | Out-Null
$changed=$false;$probeAttempted=$false
try{
 $z=Run $a @('-s',$s,'reboot','bootloader')
 if($z.rc){throw $z.text}
 WaitFB
 $changed=$true
 Flash $trial
 Boot $trialSha
 'CAMCC_TRIAL_BOOT_OK'
 $check=@'
set -eu
b=/sys/firmware/devicetree/base/soc@0
test "$(tr -d '\000' < "$b/clock-controller@ad00000/status")" = okay
test "$(tr -d '\000' < "$b/cci@ac4f000/status")" = okay
test $(tr -d "\000" < "$b/camss@ac6a000/status") = okay
for node in cci@ac50000; do
 test "$(tr -d '\000' < "$b/$node/status")" = disabled
done
test ! -L /sys/bus/platform/devices/ad00000.clock-controller/driver
test ! -d /sys/module/camcc_sm8250
test "$(cat /sys/class/watchdog/watchdog0/state)" = active
pidof watchdogd
ls -ld /sys/bus/platform/devices/ad00000.clock-controller
cat /sys/class/watchdog/watchdog0/timeout
'@
 Ad $check
 $dest='/data/local/tmp/tb371fc-camcc-probe-only.ko'
 $z=Run $a @('-s',$s,'push',$ko,$dest)
 if($z.rc -or (Ad "sha256sum $dest") -notmatch $koSha){throw 'CAMCC module transfer mismatch'}
 Ad 'dmesg | grep -Ei "camss|camcc|watchdog|rpmh" | tail -22'
 'CAMCC_MANUAL_PROBE_BEGIN'
 $probeAttempted=$true
 Ad "insmod $dest" 12000
 $link=Ad 'readlink /sys/bus/platform/devices/ad00000.clock-controller/driver'
 $link
 Ad 'dmesg | grep -Ei "cam.cc|camcc|camera|watchdog|abort|SError" | tail -38'
 if($link -notmatch 'cam_cc-sm8250'){throw 'CAMCC module loaded but platform did not bind'}
 Ad 'cat /proc/uptime; getprop sys.boot_completed; sleep 2; cat /proc/uptime'
 'CAMCC_SINGLE_BOUND_AND_ALIVE'
 $cciKo='D:\capture\TB371FC-CCI0-BUS-PROBE.ko'
 $cciSha='317b0d60ad8d93b758ebc258d9141aa28bbccbec9ed5d8721bff6051a874d4b5'
 if((Get-FileHash -LiteralPath $cciKo).Hash -ne $cciSha){throw 'CCI module validation failed'}
 $cciDest='/data/local/tmp/tb371fc-camera-cci-bus-only.ko'
 $z=Run $a @('-s',$s,'push',$cciKo,$cciDest)
 if($z.rc -or (Ad "sha256sum $cciDest") -notmatch $cciSha){throw 'CCI module transfer failed'}
 'CCI0_MANUAL_PROBE_BEGIN'
 Ad "insmod $cciDest" 12000
 $l=Ad 'readlink /sys/bus/platform/devices/ac4f000.cci/driver'
 $l
 if($l -notmatch 'cci'){throw 'CCI0 driver not bound'}
 Ad 'for d in /sys/bus/i2c/devices/i2c-*; do n=$(cat "$d/name"); case "$n" in *CCI*|*cci*) printf "%s %s\n" "$d" "$n";; esac; done; dmesg | grep -Ei "ac4f000|qcom-cci|camera.*error" | tail -15; getprop sys.boot_completed'
 'CCI0_BOUND_BEFORE_SENSOR_PROBE'
 $sensorCheck=@'
set -eu
test "$(getprop sys.boot_completed)" = 1
test -L /sys/bus/platform/devices/ac4f000.cci/driver
n=
for d in /sys/bus/i2c/devices/*-0010; do
 case "$(readlink -f "$d/of_node")" in
 */cci@ac4f000/i2c-bus@0/camera@10) n="$d"; break;;
 esac
done
test -n "$n"
printf '%s\n' "$n"
'@
 $sensor=Ad $sensorCheck
 if($sensor -notmatch '^/sys/bus/i2c/devices/\d+-0010$'){throw "Unexpected rear sensor path: $sensor"}
 $dir='D:\capture\TB371FC-camera-id-modules'
 $manifest=@{}
 Get-Content -LiteralPath "$dir\SHA256SUMS" | ForEach-Object {if($_ -notmatch '^([a-f0-9]{64})  ([a-z0-9-]+\.ko)$'){throw 'Bad manifest'}; $manifest[$Matches[2]]=$Matches[1]}
 foreach($module in @('mc','videodev','v4l2-async','v4l2-fwnode','v4l2-cci','s5k4h7')){
  $name="$module.ko";$file=Join-Path $dir $name;$dest="/data/local/tmp/tb371fc-id-$name";$sha=$manifest[$name]
  if(!$sha -or (Get-FileHash -LiteralPath $file).Hash -ne $sha){throw "Host hash mismatch $name"}
  $z=Run $a @('-s',$s,'push',$file,$dest)
  if($z.rc -or (Ad "sha256sum $dest") -notmatch $sha){throw "Device hash mismatch $name"}
  if($module -eq 's5k4h7'){'REAR_SINGLE_CHIP_ID_PROBE_BEGIN'}
  Ad "insmod $dest" 12000
 }
 Ad 'sleep 2; dmesg | grep -Ei "s5k4h7|ac4f000|qcom-cci|SError|Unable to handle" | tail -30; true'
 $link=Ad "readlink $sensor/driver"
 $link
 if($link -notmatch '/drivers/s5k4h7$'){throw 'S5K4H7 sensor did not bind; inspect chip ID log'}
 Ad "cat $sensor/power/runtime_status; getprop sys.boot_completed; cat /proc/uptime"
 'REAR_S5K4H7_HARDWARE_ID_VERIFIED'
 $dir='D:\capture\TB371FC-camss-modules'
 $manifest=@{}
 Get-Content -LiteralPath "$dir\SHA256SUMS" | ForEach-Object {if($_ -notmatch '^([a-f0-9]{64})  ([a-z0-9-]+\.ko)$'){throw 'Bad CAMSS manifest'}; $manifest[$Matches[2]]=$Matches[1]}
 foreach($module in @('videobuf2-common','videobuf2-memops','videobuf2-dma-sg','videobuf2-v4l2','qcom-camss')){
  $name="$module.ko";$file=Join-Path $dir $name;$dest="/data/local/tmp/tb371fc-id-$name";$sha=$manifest[$name]
  if(!$sha -or (Get-FileHash -LiteralPath $file).Hash -ne $sha){throw "Host hash mismatch $name"}
  $z=Run $a @('-s',$s,'push',$file,$dest)
  if($z.rc -or (Ad "sha256sum $dest") -notmatch $sha){throw "Device hash mismatch $name"}
  if($module -eq 'qcom-camss'){'CAMSS_MANUAL_PROBE_BEGIN'}
  Ad "insmod $dest" 12000
 }
 Ad 'sleep 2; dmesg | grep -Ei "camss|s5k4h7|csiphy|SError|Unable to handle" | tail -30; true'
 $cl=Ad 'readlink /sys/bus/platform/devices/ac6a000.camss/driver'
 $cl
 if($cl -notmatch 'camss'){throw 'CAMSS not bound'}
 Ad 'ls /dev/media* /dev/video* /dev/v4l-subdev*; for d in /sys/class/video4linux/*; do printf "%s " "$d"; cat "$d/name"; done; getprop sys.boot_completed; cat /proc/uptime'
 'REAR_CAMSS_MEDIA_GRAPH_ENUMERATED'
 $exe='D:\capture\TB371FC-rear-raw-probe'
 $sh='daedca07762608d16e3b2d6c4b684a9c230454c400e0453350cec343924a3c93'
 if((Get-FileHash -LiteralPath $exe).Hash -ne $sh){throw 'Rear probe hash mismatch'}
 $dst='/data/local/tmp/tb371fc-rear-raw-probe'
 $z=Run $a @('-s',$s,'push',$exe,$dst)
 if($z.rc -or (Ad "sha256sum $dst") -notmatch $sh){throw 'Rear probe failed copy verification'}
 Ad "chmod 700 $dst"
 $graph=Ad "$dst /dev/media0"
 if($graph -notmatch 's5k4h7' -or $graph -notmatch 'msm_vfe0_video0'){throw 'Unexpected CAMSS entity graph'}
 'REAR_RAW_FRAME_TRIAL_BEGIN'
 try{
  Ad "timeout 13 $dst /dev/media0 msm_vfe0_video0" 17000
 }finally{
  Ad 'dmesg | grep -Ei "camss|s5k4h7|csiphy|csid|vfe|irq.*err|SError|Unable to handle" | tail -28; true'
 }



} catch {
 'TRIAL_FAILED: '+$_.Exception.Message
} finally {
 try{
  if($changed){
   $end=[DateTime]::UtcNow.AddSeconds(140);$ready=$false
   do{
    try{
     if(FB){$ready=$true;break}
     $lst=Run $a @('devices') 3500
     $which=$null
     if($lst.text -match "(?m)^$s\s+device"){$which=$s}
     elseif($lst.text -match "(?m)^$id\s+recovery"){$which=$id}
     if($which){
      $props=Ad 'getprop ro.boot.serialno; getprop ro.boot.slot_suffix; sha256sum /dev/block/by-name/boot_a' 7500 $which
      if($props -match $id -and $props -match '_a' -and $props -match $trialSha){
       try{Ad 'for p in /sys/fs/pstore/*; do if [ -f "$p" ]; then grep -Ei "cam.cc|abort|watchdog|panic" "$p" | tail -12; fi; done; true' 4000 $which}catch{}
       $z=Run $a @('-s',$which,'reboot','bootloader') 4500
       if(!$z.rc){WaitFB 24;$ready=$true;break}
      }
     }
    }catch{}
    Start-Sleep -Seconds 2
   }while([DateTime]::UtcNow -lt $end)
   if(!$ready){throw 'ROLLBACK_WAITING_FOR_BOOTLOADER: No additional partitions were touched'}
   Flash $base
   Boot $baseSha
   'BASE_BOOT_READBACK_OK'
   & 'D:\TB371FC-camera-native\tools\audio\qs\restore-approved-qs-media.ps1' -Apply
   if($LASTEXITCODE){throw 'Audio route restore script returned nonzero'}
   'CAMCC_TEST_ROLLBACK_COMPLETE'
  }
 } finally {Stop-Transcript|Out-Null;$log}
}
