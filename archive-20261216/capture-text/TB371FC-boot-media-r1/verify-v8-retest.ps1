$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe'; $f='E:\android-sdk\platform-tools\fastboot.exe'
$s='TB371FC-LINUX618-DIAG'; $id='TB371FC-UNIT-A'
$base='D:\capture\TB371FC-boot-media-r1\boot-integrated-v7.img'
$trial='D:\capture\TB371FC-boot-media-r1\boot-integrated-v8.img'
$ko='D:\capture\TB371FC-CAMCC-PROBE.ko'
$baseSha='437836b96e302ae86f4f6a41c3505ff31ecbe2794e4b8a8e98ea3d32f9d59b1d'
$trialSha='0e7ec4993e12c4f733f82b70123b22421b22815f057f65d2fe7affb8ecd85d8d'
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
$sp='com.tb371fc.storageprobe'
$apk='D:\capture\TB371FC-video-probe\storage\storage-probe.apk'
if((Get-FileHash $apk).Hash -ne '6aae52d466cfcbe829ae6e00d2545d43280786e21b60364b13f41d3bdd79d26b'){throw 'Unexpected I/O probe hash'}
function StorageProbe([string]$step,[string]$marker){
 Ad "am start -W -n $sp/.Probe --es step $step" 12000
 for($j=0;$j -lt 12;$j++){
   $obs=Ad "run-as $sp cat files/result.txt 2>/dev/null || true"
   if($obs -match $marker){$obs;return}
   if($obs -match 'STORAGE_FAIL'){break}
   Start-Sleep 1
 }
 throw "Storage probe failed: $obs"
}
Boot $baseSha 6
$b=Ad 'cat /sys/class/power_supply/mm8013/capacity'
if($b -notmatch '^\d+$' -or [int]$b -lt 30){throw 'Battery below 30 percent'}
if((Ad 'cat /proc/asound/card0/pcm0p/sub0/status') -ne 'closed'){throw 'User audio is still active; no reboot'}
Ad 'test -b /dev/block/by-name/recovery_a; pidof watchdogd; cat /sys/class/watchdog/watchdog0/state; cat /sys/class/watchdog/watchdog0/timeout'
$log='D:\capture\TB371FC-boot-media-r1\verify-v8-retest-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log | Out-Null
$changed=$false;$keep=$false
try{
 $vol=Ad 'sm list-volumes all'
 if($vol -notmatch 'emulated;0 mounted'){throw 'Need live mounted storage to create persistence sample'}
 $install=Run $a @('-s',$s,'install','-g',$apk) 16000
 if($install.rc -or $install.text -notmatch 'Success'){throw 'Could not install nonprivileged storage probe'}
 StorageProbe 'write' 'STORAGE_WRITE_READ_OK'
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
 $fs=Ad 'test -c /dev/fuse && grep "^fuse " /proc/modules && sm list-volumes all'
 $fs
 if($fs -notmatch 'emulated;0 mounted'){throw 'Primary shared storage did not mount automatically'}
 'NATIVE_FUSE_COLD_BOOT_MOUNT_VERIFIED'
 StorageProbe 'read-delete' 'STORAGE_PERSIST_READ_DELETE_OK'
 $c=Run $a @('-s',$s,'uninstall',$sp) 7000
 if($c.rc){throw 'Could not remove temporary storage probe'}
  $configured=Ad 'getprop media.settings.xml; getprop debug.stagefright.c2inputsurface; getprop debug.stagefright.c2-poolmask'
  "COLD_BOOT_VIDEO_SETTINGS $configured"
  if($configured -notmatch '(?s)^/vendor/etc/media_profiles.xml\s+-1\s+851968$'){throw 'Video properties not set at boot'}
  $app='com.tb371fc.videoprobe'
  $p=Run $a @('-s',$s,'install','-g','D:\capture\TB371FC-video-probe\video-probe-v2.apk') 14000
  if($p.rc -or $p.text -notmatch 'Success'){throw 'Unable to install test harness'}
  try{
   Ad "am start -W -n $app/.Probe" 12000
   $until=[DateTime]::UtcNow.AddSeconds(35)
   do {
    $res=Ad "run-as $app cat files/result.txt 2>/dev/null || true"
    if($res -match 'PROBE_END'){break}
    Start-Sleep 2
   }while([DateTime]::UtcNow -lt $until)
   $res
   if($res -notmatch 'PROFILE 5 1280x720' -or $res -notmatch 'ENCODE_PASS default n=40 .*camera=40 errors=0' -or $res -notmatch 'ENCODE_PASS c2.android.avc.encoder n=40 .*camera=40 errors=0'){throw 'Cold-boot camera recording preflight did not pass'}
  }finally {Run $a @('-s',$s,'uninstall',$app) 7000 | Out-Null}
   $egl=Ad 'sha256sum /vendor/lib64/egl/libEGL_mesa.so'
  if($egl -notmatch '^4e4c52958971725c93a6176a217a3b2d34efa2c2a5b49568f3cf3d7c859c3447\s'){throw 'Patched library missing'}
  $uri='content://media/external/video/media/23'
  $meta=Ad "content query --uri $uri --projection _id:_display_name:width:height:duration:_size"
  if($meta -notmatch 'TB371FC-pure-pattern-7318\.mp4.*width=1280.*height=720.*duration=4000.*_size=1082539'){throw 'Synthetic clip not confirmed'}
  Ad 'dumpsys SurfaceFlinger --timestats -enable' | Out-Null
  try { for($repeat=1;$repeat -le 2;$repeat++){
   $systemBefore=Ad 'pidof system_server'
   Ad "am start -W -a android.intent.action.VIEW -d $uri -t video/mp4 --grant-read-uri-permission -n org.lineageos.glimpse/.ViewActivity" 10000
   Start-Sleep 3
   $list=Ad 'dumpsys SurfaceFlinger --list | grep -E "SurfaceView.*glimpse|glimpse.*BLAST"; true'
   $list
   $layers=@([regex]::Matches($list,'RequestedLayerState\{([^{}]+?SurfaceView\[[^\]]*glimpse[^\]]*\]\(BLAST\)#\d+)') | % {$_.Groups[1].Value})
   $presented=0
   foreach($layer in $layers){
    if($layer -notmatch '^[A-Za-z0-9 ._/#:\[\](){}@+-]+$'){continue}
    $lat=Ad "dumpsys SurfaceFlinger --latency '$layer'" 6500
    $presented=[Math]::Max($presented,@(($lat -split '\r?\n') | ? {$_ -match '^\s*[1-9]\d*\s+[1-9]\d*\s+[1-9]\d*\s*$' -and $_ -notmatch '9223372036854775807'}).Count)
   }
   $stats=Ad 'dumpsys SurfaceFlinger --timestats -dump -maxlayers 24' 7500
   foreach($layer in $layers){
    $pat='(?s)layerName\s*=\s*'+[regex]::Escape($layer)+'\s*\r?\n(?:(?!\blayerName\b).)*?\btotalFrames\s*=\s*(\d+)'
    if($stats -match $pat){$presented=[Math]::Max($presented,[int]$Matches[1])}
   }
   if($presented -lt 10){($stats -split '\r?\n' | Select-String -Pattern 'SurfaceView.*glimpse' -Context 0,5)}
   "GAL_PLAY_REPEAT=$repeat PRESENTED_FRAMES=$presented"
   $fg=Ad 'dumpsys window | grep mCurrentFocus | head -1; true'
   if($fg -notmatch 'org.lineageos.glimpse' -or (Ad 'pidof surfaceflinger') -ne $sfBefore -or (Ad 'pidof system_server') -ne $systemBefore){throw 'Gallery playback crashed or left foreground'}
   if($presented -lt 10){throw 'No verified gallery frame presentation'}
   Ad 'input keyevent 4'
   Start-Sleep 1
  }
  } finally {try{Ad 'dumpsys SurfaceFlinger --timestats -disable'|Out-Null}catch{}}
  'GALLERY_PLAYBACK_PRESENTED_TWICE'
  $sfAfter=Ad 'pidof surfaceflinger'
  if($sfAfter -ne $sfBefore){throw 'Display did not remain up across the regression tests'}
  Ad 'test "$(cat /sys/class/watchdog/watchdog0/state)" = active; pidof watchdogd'
  $keep=$true
  'VIDEO_AND_STORAGE_COLD_BOOT_PREFLIGHT_VERIFIED'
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
   Ad 'grep AUDIO_RESULT=0 /dev/tb371fc-boot-media.log || true'; 'VIDEO_TEST_ROLLBACK_COMPLETE'
  }
 } finally {Stop-Transcript|Out-Null;$log}
}




