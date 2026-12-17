$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe'; $f='E:\android-sdk\platform-tools\fastboot.exe'
$s='TB371FC-LINUX618-DIAG'; $id='TB371FC-UNIT-A'
$base='D:\capture\TB371FC-QS-Android-media-DIAG.img'
$trial='D:\capture\TB371FC-boot-media-r1\boot-integrated-v4.img'
$ko='D:\capture\TB371FC-CAMCC-PROBE.ko'
$baseSha='07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a'
$trialSha='0cd98a0d4b4b7e698fd9eb349060b8b12457d278659f5e4fd8a14f89bd28ef4d'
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
$log='D:\capture\TB371FC-boot-media-r1\verify-v4-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log | Out-Null
$changed=$false;$keep=$false
try{
 $z=Run $a @('-s',$s,'reboot','bootloader')
 if($z.rc){throw $z.text}
 WaitFB
 $changed=$true
 Flash $trial
 Boot $trialSha
 'BOOT_MEDIA_INTEGRATED_BOOT_OK'
 $endStartup=[DateTime]::UtcNow.AddSeconds(70)
 do {
  $startup=Ad 'cat /dev/tb371fc-boot-media.log 2>/dev/null | tail -24; getprop init.svc.tb371fc_boot_media; true'
  if($startup -match 'DEADLINE_RELEASED_HARDWARE_WATCHDOG_ACTIVE|DEADLINE_NOT_RELEASED|CAMERA_RESULT=[1-9]'){break}
  Start-Sleep -Seconds 2
 }while([DateTime]::UtcNow -lt $endStartup)
 $startup
 if($startup -notmatch 'AUDIO_RESULT=0' -or $startup -notmatch 'CAMERA_RESULT=0' -or $startup -notmatch 'DEADLINE_RELEASED_HARDWARE_WATCHDOG_ACTIVE'){
  Ad 'dmesg | grep -E "BOOT_MEDIA|tb371fc.media.layer|tb371fc_boot_media" | tail -22; grep " /vendor " /proc/mounts; ls -ld /vendor/etc/tb371fc-boot-media /vendor/etc/init/tb371fc-boot-media.rc; true'
  throw 'Boot-time media service did not validate camera and audio'
 }
 $au=Ad 'for i in 34 35 36 37; do test -L "/sys/bus/i2c/devices/15-00$i/driver" || exit 1; done; tinymix -D 0 "PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1"'
 $au
 if($au -notmatch ': On\s*$'){throw 'Speaker route did not enable'}
 $sfBefore=Ad 'pidof surfaceflinger'
 if(!$sfBefore){throw 'Display service missing'}
 'BOOT_MEDIA_AUTOCONFIG_VERIFIED'
  'TB371FC_C2_STABILITY_TRIAL_BEGIN'
  if((Ad 'cmd package resolve-activity --brief -n com.tb371fc.camerastability/.Stable') -notmatch 'com\.tb371fc\.camerastability/'){throw 'Stable Camera2 activity not installed for current user'}
  $pre=Ad 'pidof system_server; pidof surfaceflinger; pidof cameraserver; getprop sys.boot_completed'
  "C2_BEFORE $pre"
  Ad 'am start -W -n com.tb371fc.camerastability/.Stable' 11000
  $endC2=[DateTime]::UtcNow.AddSeconds(65)
  do {
   $c2=Ad 'run-as com.tb371fc.camerastability cat files/result.txt 2>/dev/null || true'
   if($c2 -match 'CAMERA2_STABILITY_OK|CAPTURE_FAILURE|CYCLE_TIMEOUT|OPEN_ERROR|CONFIG_ERROR|BAD_JPEG|INVALID_YUV|NO_BACK_CAMERA'){break}
   Start-Sleep -Seconds 2
  }while([DateTime]::UtcNow -lt $endC2)
  $c2
  Ad 'pidof system_server; pidof surfaceflinger; pidof cameraserver; getprop sys.boot_completed; logcat -d -s tb371fc_camera:I | grep -F TB371FC_IMPORT_CLONED | head -12; true'
  if($c2 -notmatch 'CAMERA2_STABILITY_OK cycles=3 frames>=180 jpeg=3 background-resume=1'){throw 'Camera2 stress test did not pass'}
  'TB371FC_C2_STABILITY_VERIFIED'
  $pidBefore=Ad 'pidof cameraserver'
  Ad 'printf "INIT_BEFORE "; getprop init.svc.cameraserver; pidof system_server surfaceflinger cameraserver android.hardware.camera.provider@2.4-service_64; true'
  Ad 'am start -W -a android.media.action.STILL_IMAGE_CAMERA -n org.lineageos.aperture/.CameraActivity' 11000
  $samples=New-Object 'System.Collections.Generic.List[int]'
  for($step=0;$step -lt 9;$step++) {
   "NATIVE_SAMPLE=$step"
   $obs=Ad 'getprop init.svc.cameraserver; getprop init.svc.vendor.camera-provider-2-4; pidof cameraserver; pidof android.hardware.camera.provider@2.4-service_64; timeout 3 dumpsys media.camera | grep -E "TB371FC_BUFFER_DIAG|TB371FC_FRAME_COUNTS|TB371FC_CROS_IMPORT|Latest received frame|Camera error traces|Client package name"; true' 6500
   $obs
   if($obs -match 'TB371FC_FRAME_COUNTS preview=(\d+)'){$samples.Add([int]$Matches[1])}
   Start-Sleep -Milliseconds 2200
  }
  $pidAfter=Ad 'pidof cameraserver || true'
  "CAMERA_SERVER_BEFORE=$pidBefore AFTER=$pidAfter"
  Ad 'logcat -d -b events -t 1900 | grep -Ei "am_crash|am_kill|am_proc_died|watchdog" | grep -Ei "aperture|cameraserver|surfaceflinger|system_server|watchdog" | tail -24; dmesg | grep -Ei "Out of memory|oom.kill|Killed process.*camera|watchdog.*lock" | tail -24; true'
  Ad 'logcat -d -s CameraService:I Camera3-Device:W Camera3-Stream:W CameraX:W tb371fc_camera:I | tail -80; true' 7500
  if($pidBefore -and $pidAfter -eq $pidBefore -and $samples.Count -ge 4 -and $samples[$samples.Count-1] - $samples[0] -ge 120){'TB371FC_APERTURE_SUSTAINED_VERIFIED'}else{throw 'Native app sustained preview did not pass'}

  $sfAfter=Ad 'pidof surfaceflinger'
  if($sfAfter -ne $sfBefore){throw 'Display did not remain up across the regression tests'}
  Ad 'test "$(cat /sys/class/watchdog/watchdog0/state)" = active; pidof watchdogd'
  $keep=$true
  'BOOT_MEDIA_DEPLOYMENT_VERIFIED'
} catch {
 'TRIAL_FAILED: '+$_.Exception.Message
} finally {
 try{
  if($changed -and !$keep){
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
