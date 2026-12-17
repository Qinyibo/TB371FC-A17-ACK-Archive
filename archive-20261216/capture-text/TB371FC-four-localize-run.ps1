[Console]::OutputEncoding=[Text.Encoding]::UTF8

$ErrorActionPreference='Stop';$PSNativeCommandUseErrorActionPreference=$false
$a='E:\android-sdk\platform-tools\adb.exe';$f='E:\android-sdk\platform-tools\fastboot.exe';$s='TB371FC-LINUX618-DIAG';$id='TB371FC-UNIT-A'
$b='D:\capture\TB371FC-QS-FOUR-SEQUENTIAL-DIAG.img';$r='D:\capture\TB371FC-stockhost-S32-BE-cmdline-DIAG.img'
$bh='81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48';$rh='abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241'
$gate='D:\capture\TB371FC-four-localize-host-cue.go';$dir='/data/local/tmp/tb371fc-four-seq'
$rows=@(
 @('D:\capture\TB371FC-QS-four-seq-tfa.ko','tfa.ko','3ae528c8d7f8cabda22e422d4779c4c6a6945c2075194587f70201b57ea2c8b0'),
 @('D:\capture\TB371FC-QS-four-seq-card.ko','card.ko','e4b59ba2eaf7543d1f1a1e7356f459485517a750a7b8ca918fa5413ac20b3186'),
 @('D:\capture\TB371FC-first-listen-lead1000.wav','sample01.wav','15974e68e774b08ec29481d51783b6b338c91998ac811eead08b35bceb4163bc'),
 @('D:\capture\TB371FC-listen-lead1000-slots23.wav','sample23.wav','34310c471dcf69283ba3c45c590b53e0c4a4e328bbc88ab094a2af8a0a721e6d'))
function Ad([string]$spec){$o=(& $a -s $s shell $spec 2>&1|Out-String);if($LASTEXITCODE){throw "ADB shell failed: $o"};$o}
function WaitFB {for($i=0;$i -lt 35;$i++){if((& $f devices|Out-String) -match "(?m)^$id\s+fastboot"){return};Start-Sleep -Seconds 1};throw 'Fastboot unavailable'}
function Flash([string]$img){
 foreach($pair in @(@('product','product:\s*spinel\b'),@('current-slot','current-slot:\s*a\b'),@('unlocked','unlocked:\s*(yes|true)\b'),@('is-userspace','is-userspace:\s*(no|false)\b'),@('partition-size:boot_a','partition-size:boot_a:\s*0x0*6000000\b'))){
  $o=(& $f -s $id getvar $pair[0] 2>&1|Out-String);if($o -notmatch $pair[1]){throw "Fastboot guard: $o"}
 }
 & $f -s $id flash boot_a $img 2>&1|Out-String;if($LASTEXITCODE){throw 'Flash failed'}
 & $f -s $id reboot 2>&1|Out-String;if($LASTEXITCODE){throw 'Reboot failed'}
}
function WaitBoot([string]$hash){for($i=0;$i -lt 48;$i++){if((& $a devices|Out-String) -match "(?m)^$s\s+device"){try{if((Ad 'getprop sys.boot_completed').Trim() -eq '1'){break}}catch{}};Start-Sleep -Seconds 2}
 if($i -ge 48 -or (Ad 'getprop ro.boot.serialno').Trim() -ne $id -or (Ad 'getprop ro.boot.slot_suffix').Trim() -ne '_a' -or (Ad 'sha256sum /dev/block/by-name/boot_a') -notmatch $hash){throw 'Android boot verification failed'}}
$log='D:\capture\TB371FC-four-localize-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log |Out-Null
$touched=$false
if(Test-Path -LiteralPath $gate){throw 'Stale cue: do not start'}
try {
 if(!(Invoke-WebRequest -Uri 'http://127.0.0.1:8767/' -TimeoutSec 3).Content.Contains('TB371FC')){throw 'Loop endpoint unavailable'}
 foreach($pair in @(@($b,$bh),@($r,$rh))){if((Get-Item -LiteralPath $pair[0]).Length -ne 100663296 -or (Get-FileHash -LiteralPath $pair[0]).Hash -ne $pair[1]){throw 'Boot image validation failed'}}
 foreach($row in $rows){if((Get-FileHash -LiteralPath $row[0]).Hash -ne $row[2]){throw "Artifact hash: $($row[1])"}}
 if((Ad 'getprop ro.boot.serialno').Trim() -ne $id -or (Ad 'getprop ro.boot.slot_suffix').Trim() -ne '_a' -or (Ad 'getprop sys.boot_completed').Trim() -ne '1' -or (Ad 'sha256sum /dev/block/by-name/boot_a') -notmatch $rh){throw 'Current device or image is not the verified fallback'}
 $battery=[regex]::Match((Ad 'dumpsys battery'),'(?m)^\s*level:\s*(\d+)').Groups[1].Value
 if(!$battery -or [int]$battery -lt 20){throw "Battery below required 20%: $battery"}
 $rawBattery=(Ad 'cat /sys/class/power_supply/mm8013/capacity').Trim()
if($rawBattery -notmatch '^\d+$' -or [int]$rawBattery -lt 25){throw "Replay preflight needs 25%: $rawBattery"}
 & $a -s $s reboot bootloader;if($LASTEXITCODE){throw 'Bootloader request failed'}
 WaitFB;$touched=$true;Flash $b;WaitBoot $bh
 $pre=@'
set -e
dev=/sys/bus/platform/devices/17300000.remoteproc:glink-edge:apr:service@4:dais
test "$(basename "$(readlink "$dev/driver")")" = q6afe-dai
node="$dev/of_node"
state=/sys/firmware/devicetree/base/soc@0/pinctrl@f100000/pri-mi2s-active-state
test "$(tr -d '\000' < "$node/pinctrl-names")" = default
test "$(od -An -t x1 "$node/pinctrl-0" | tr -d ' \n')" = 00000114
test "$(od -An -t x1 "$state/phandle" | tr -d ' \n')" = 00000114
for p in data0-pins data1-pins; do test ! -e "$state/$p/output-high"; done
echo 'PINCTRL_DEFAULT_BINDING_VERIFIED'
dir_pin=/data/local/tmp/tb371fc-pinmux-debug
if mkdir "$dir_pin" 2>/dev/null; then
 if mount -t debugfs -o ro,nodev,nosuid,noexec debugfs "$dir_pin" 2>/dev/null; then
  (for f in "$dir_pin"/pinctrl/*/pinmux-pins; do [ -r "$f" ] || continue; grep -E 'pin (138|139|140|141) ' "$f" || :; done) || :
  umount "$dir_pin" || exit 14
 else
  echo 'PINCTRL_DEBUGFS_MOUNT_UNAVAILABLE'
 fi
 rmdir "$dir_pin" || :
fi
for f in /sys/kernel/debug/pinctrl/*/pinmux-pins; do [ -r "$f" ] || continue; grep -E 'pin (138|139|140|141) ' "$f" || :; done
test "$(cat /sys/module/tb371fc_tdm_diag/parameters/allow_pcm)" = N
test "$(cat /sys/module/tb371fc_tdm_diag/parameters/test_be_s32)" = N
base=/sys/firmware/devicetree/base/soc@0/geniqup@8c0000/i2c@884000
for x in 34 35 36 37; do
 st=$(tr -d '\000' < "$base/tfa98xx@$x/status")
 echo "$x=$st"
 test "$st" = okay
 test ! -L "/sys/bus/i2c/devices/15-00$x/driver"
done
test "$(sha256sum /vendor/firmware/tfa98xx_QS.cnt | cut -d' ' -f1)" = a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
test ! -d /sys/module/snd_soc_tfa98xx
'@
 Ad $pre
 Ad "mkdir -p $dir && cp /system/bin/tinyplay $dir/tb371fc-beep && chmod 0700 $dir/tb371fc-beep"
 $cued=$false
 try {
  foreach($row in $rows){
   $dst="$dir/$($row[1])"
   & $a -s $s push $row[0] $dst
   if($LASTEXITCODE -or (Ad "sha256sum $dst") -notmatch $row[2]){throw 'Device artifact hash mismatch'}
  }
  'FOUR_SEQUENCE_READY_WAITING_FOR_NOTICE'
  for($i=0;$i -lt 140 -and !(Test-Path -LiteralPath $gate);$i++){Start-Sleep -Milliseconds 500}
  if(!(Test-Path -LiteralPath $gate)){throw 'No cue: no playback'}
  Remove-Item -LiteralPath $gate
  $cued=$true
  $i=0
  foreach($stage in @(@('34','pri_l','01','0/1'),@('37','pri_r','01','0/1'),@('36','sec_l','23','2/3'),@('35','sec_r','23','2/3'))){
   $i++
   $h=$stage[0];$pair=$stage[2];$codec=$false;$card=$false
   $raw=(Ad 'cat /sys/class/power_supply/mm8013/capacity').Trim()
   if($raw -notmatch '^\d+$' -or [int]$raw -lt 20){throw "Gauge below 20% before tone $i"}
   try {
    Ad "insmod $dir/tfa.ko audition_addr=0x$h fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0";$codec=$true
    foreach($x in @('34','35','36','37')){
     if($x -eq $h){Ad "test -L /sys/bus/i2c/devices/15-00$x/driver && readlink /sys/bus/i2c/devices/15-00$x/driver"}
     else{Ad "test ! -L /sys/bus/i2c/devices/15-00$x/driver"}
    }
    Ad "insmod $dir/card.ko permit_test_pcm=1 audition_addr=0x$h";$card=$true
    Ad "dmesg | grep '15-00${h}: TB371FC_SEQ: QS_INDEX_OK' | tail -1 | grep QS_INDEX_OK"
    "FOUR_TONE_START number=$i addr=0x$h label=$($stage[1])"
    $single=@"
set -eu
cd $dir
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 1
trap 'tinymix -D 0 "PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1" 0 >/dev/null 2>&1' EXIT
timeout -k 1 3 ./tb371fc-beep sample${pair}.wav -D 0 -d 0 -p 960 -n 4
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
dmesg | grep -E '15-00${h}:.*(TB371FC_TRACE:|TB371FC_SEQ:|TB371FC: supervised stream stopped)' | tail -15
"@
    $one=Ad $single;$one
    if($one -notmatch 'CALIBRATION_OK' -or $one -notmatch 'UNMUTE returned 0' -or $one -notmatch 'supervised stream stopped' -or $one -notmatch ('clock read=0 .*clks=1 plls=1 noclk=0 amps=1 slot-read=0 sink='+$stage[3])){
     throw "Tone $i did not meet clock, slot, DSP or stop checks; do not continue"
    }
    "FOUR_TONE_DONE number=$i addr=0x$h"
   } finally {
    try{if($card){Ad 'rmmod tb371fc_firstcard_listen'}}
    finally{if($codec){Ad 'rmmod snd_soc_tfa98xx'}}
   }
   if($i -lt 4){Start-Sleep -Seconds 6}
  }
  'FOUR_SEQUENCE_COMPLETE'
 } finally {
  try{Ad "rm -f $dir/tfa.ko $dir/card.ko $dir/sample01.wav $dir/sample23.wav $dir/tb371fc-beep; rmdir $dir"}catch{Write-Output $_}
  if($cued){'FOUR_SEQUENCE_END_NO_REBOOT_YET';Start-Sleep -Seconds 22}
 }
} catch { 'TRIAL_ERROR: '+$_.Exception.Message } finally {
 try {
  if($touched){
   if((& $a devices|Out-String) -match "(?m)^$s\s+device"){
    if((Ad 'getprop ro.boot.serialno').Trim() -ne $id -or (Ad 'getprop ro.boot.slot_suffix').Trim() -ne '_a'){throw 'Rollback device guard'}
    $live=Ad 'sha256sum /dev/block/by-name/boot_a'
    if($live -match $bh){& $a -s $s reboot bootloader;WaitFB;Flash $r}
    elseif($live -notmatch $rh){throw 'Unexpected live boot hash'}
   } else {WaitFB;Flash $r}
   WaitBoot $rh
   & $a -s $s reverse tcp:8767 tcp:8767
   Ad 'am start -W -a android.intent.action.VIEW -d http://127.0.0.1:8767/ -n org.lineageos.jelly/.MainActivity'
   $started=$false
   for($i=0;$i -lt 10;$i++){
    Start-Sleep -Seconds 2
    $ui=Ad 'uiautomator dump /data/local/tmp/tb-loop.xml >/dev/null && cat /data/local/tmp/tb-loop.xml'
    if($ui -match '低音量循环播放中|停止循环'){$started=$true;break}
    $m=[regex]::Match($ui,'(?s)<node\b[^>]*text="开始循环播放"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"')
    if($m.Success){$x=([int]$m.Groups[1].Value+[int]$m.Groups[3].Value)/2;$y=([int]$m.Groups[2].Value+[int]$m.Groups[4].Value)/2;Ad "input tap $([int]$x) $([int]$y)"}
   }
   Ad 'grep -E "state:|hw_ptr" /proc/asound/card0/pcm0p/sub0/status; sleep 1; grep -E "state:|hw_ptr" /proc/asound/card0/pcm0p/sub0/status'
   if($started){'LOOP_CONFIRMED'}else{'LOOP_UI_NOT_CONFIRMED'}
  }
 } finally {Stop-Transcript|Out-Null;Write-Output $log}
}
