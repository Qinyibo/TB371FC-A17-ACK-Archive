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
$log='D:\capture\TB371FC-s5k4h7-hal-camerasrv-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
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
 $hal='D:\capture\TB371FC-native-camera-abi\tb371fc-work\camera-selector.qcom.so'
 $sh='36427528f2cf3bb3d28cca69937e95076fcffb8939d57c1e2d41138573de66d0'
 if((Get-FileHash -LiteralPath $hal).Hash -ne $sh){throw 'HAL hash mismatch'}
 $dst='/data/local/tmp/tb371fc-camera-hal.candidate'
 $z=Run $a @('-s',$s,'push',$hal,$dst)
 if($z.rc -or (Ad "sha256sum $dst") -notmatch $sh){throw 'HAL device copy failed'}
 $launcher='D:\capture\TB371FC-native-camera-abi\tb371fc-work\provider_identity'
 $identitySha='0860f210edbb783991b1fa72da0a2ff9ddaf14f01f0b5e336bf80ff5f90cf73a'
 if((Get-FileHash -LiteralPath $launcher).Hash -ne $identitySha){throw 'Identity launcher hash mismatch'}
 $z=Run $a @('-s',$s,'push',$launcher,'/data/local/tmp/tb371fc-provider-identity')
 if($z.rc -or (Ad 'sha256sum /data/local/tmp/tb371fc-provider-identity') -notmatch $identitySha){throw 'Identity launcher transfer failed'}
 Ad 'chmod 755 /data/local/tmp/tb371fc-provider-identity'
 $mount=@'
set -eu
p=/vendor/lib64/hw/camera.qcom.so
orig=de179802f7b678b18121305b0bc5a838004740ae200d3b0c7fdbbf351729e400
trial=36427528f2cf3bb3d28cca69937e95076fcffb8939d57c1e2d41138573de66d0
test "$(nsenter -t 1 -m -- sha256sum "$p" | cut -d" " -f1)" = "$orig"
test ! -e /dev/tb371fc-cam-hal-only
test -c /dev/media0
for d in /sys/class/video4linux/*; do
 n=$(cat "$d/name")
 case "$n" in "s5k4h7 20-0010"|msm_csiphy0|msm_csid0|msm_vfe0_rdi0|msm_vfe0_video0)
  f=/dev/$(basename "$d")
  test -c "$f"
  chown root:camera "$f"
  chmod 0660 "$f"
 esac
done
chown root:camera /dev/media0
chmod 0660 /dev/media0
setprop ctl.stop vendor.camera-provider-2-4
sleep 1
mkdir -m 0700 /dev/tb371fc-cam-hal-only
q=/dev/tb371fc-cam-hal-only/camera.qcom.so
cp /data/local/tmp/tb371fc-camera-hal.candidate "$q"
chmod 0644 "$q"
chcon u:object_r:vendor_file:s0 "$q"
nsenter -t 1 -m -- mount --bind "$q" "$p"
test "$(nsenter -t 1 -m -- sha256sum "$p" | cut -d" " -f1)" = "$trial"
test -z "$(getprop ro.hardware.camera)"
setprop ro.hardware.camera qcom
test "$(getprop ro.hardware.camera)" = qcom
nsenter -t 1 -m -- sh -c 'setsid /system/bin/timeout -k 2 155 /system/bin/runcon u:r:hal_camera_default:s0 /data/local/tmp/tb371fc-provider-identity > /dev/tb371fc-cam-hal-only/provider.txt 2>&1 </dev/null & echo $! > /dev/tb371fc-cam-hal-only/provider.pid'
'@
 $cleanup=@'
am force-stop org.lineageos.aperture
if [ -f /dev/tb371fc-cam-hal-only/provider.pid ]; then
 n=$(cat /dev/tb371fc-cam-hal-only/provider.pid)
 if [ -d "/proc/$n" ] && tr '\000' ' ' < "/proc/$n/cmdline" | grep -q '/data/local/tmp/tb371fc-provider-identity'; then kill -TERM "$n" 2>/dev/null || true; fi
fi
tail -16 /dev/tb371fc-cam-hal-only/provider.txt 2>/dev/null || true
setprop ctl.stop vendor.camera-provider-2-4
p=/vendor/lib64/hw/camera.qcom.so
if nsenter -t 1 -m -- sha256sum "$p" | grep -q 36427528f2cf3bb3d28cca69937e95076fcffb8939d57c1e2d41138573de66d0; then
 nsenter -t 1 -m -- umount "$p"
fi
nsenter -t 1 -m -- sha256sum "$p"
'@
 try{
  'TB371FC_CAMERA_PROVIDER_TRIAL_BEGIN'
  Ad $mount 10000
  Start-Sleep -Seconds 8
  Ad 'tail -14 /dev/tb371fc-cam-hal-only/provider.txt 2>/dev/null; true'
  Ad 'getprop init.svc.vendor.camera-provider-2-4; timeout 4 dumpsys media.camera | grep -Ei "Number of camera devices|Camera Provider|Device.*status" | head -16; logcat -d -s tb371fc_camera:I tb371fc_mapper:W --tail=20; true' 7500
  $n=Ad 'timeout 4 dumpsys media.camera | grep -E "^Number of camera devices:"'
  if($n -notmatch 'devices: 1'){Ad 'timeout 4 logcat -d -b main,system,crash -t 350 | grep -Ei "camera.provider|CameraProvider|cannot link|HMI|tb371fc_camera" | tail -32; true'; throw 'Android did not enumerate one rear camera'}
  'TB371FC_ANDROID_REAR_ENUMERATED'
  Ad 'am start -W -a android.media.action.STILL_IMAGE_CAMERA -n org.lineageos.aperture/.CameraActivity' 11000
  Start-Sleep -Seconds 18
  $res=Ad 'timeout 5 dumpsys media.camera | grep -Ei "TB371FC_FRAME_COUNTS|TB371FC_BUFFER_DIAG|TB371FC_PLANE_DIAG|TB371FC_CROS_IMPORT|Latest received frame|org.lineageos.aperture|Camera error traces"; true'
  $res
  if($res -match 'TB371FC_FRAME_COUNTS preview=[1-9][0-9]*'){'TB371FC_APERTURE_PREVIEW_VERIFIED'}
  else{'TB371FC_APERTURE_PREVIEW_UNVERIFIED'}

  'TB371FC_C2_TRIAL_BEGIN'
  $apk='D:\capture\TB371FC-native-camera-abi\tb371fc-work\c2stable\camerastability.apk'
  if((Get-FileHash -LiteralPath $apk).Hash -ne 'b6ed13d5f14ca09fe17bcf703e2689098e0de99d4e7c28368d1a2b5428bf7f6e'){throw 'Diagnostic APK hash mismatch'}
  $present=Ad 'pm list packages com.tb371fc.camerastability'
  if($present){throw 'Diagnostic package already exists; will not replace'}
  $installed=$false
  try{
   $z=Run $a @('-s',$s,'install','-g',$apk) 20000
   if($z.rc -or $z.text -notmatch 'Success'){throw "Diagnostic APK install failed: $($z.text)"}
   $installed=$true
   Ad 'am force-stop org.lineageos.aperture; pm path com.tb371fc.camerastability; cmd package resolve-activity --brief -n com.tb371fc.camerastability/.Stable; am start -W -n com.tb371fc.camerastability/.Stable' 13000
   $cend=[DateTime]::UtcNow.AddSeconds(66)
   do {
    $c2=Ad 'run-as com.tb371fc.camerastability cat files/result.txt 2>/dev/null; true' 4000
    if($c2 -match 'CAMERA2_STABILITY_OK|ERROR|TIMEOUT|FAILURE|DISCONNECTED|NO_BACK_CAMERA|BAD_JPEG'){break}
    Start-Sleep -Seconds 2
   }while([DateTime]::UtcNow -lt $cend)
   $c2
   Ad 'timeout 4 dumpsys media.camera | grep -Ei "TB371FC_FRAME_COUNTS|TB371FC_CROS_IMPORT|TB371FC_BUFFER_DIAG|camerastability|Latest received frame" | head -20; true' 6500
   if($c2 -match 'CAMERA2_STABILITY_OK'){ 'TB371FC_THIRD_PARTY_CAMERA2_STABILITY_VERIFIED' }
   else{throw 'Camera2 stability acceptance did not pass'}
  }finally{
   if($installed){Ad 'am force-stop com.tb371fc.camerastability; pm uninstall com.tb371fc.camerastability' 14000}
  }

 }finally{
  try{Ad $cleanup 11000}catch{'RAM_MOUNT_CLEANUP_DEFERRED_TO_REBOOT'}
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
