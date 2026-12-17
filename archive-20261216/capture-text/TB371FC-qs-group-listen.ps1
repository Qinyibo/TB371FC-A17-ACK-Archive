param([switch]$ListenConfirmed)
if (!$ListenConfirmed) { throw "Listening window not confirmed; no device action" }
[Console]::OutputEncoding=[Text.Encoding]::UTF8

$ErrorActionPreference='Stop';$PSNativeCommandUseErrorActionPreference=$false
$a='E:\android-sdk\platform-tools\adb.exe';$f='E:\android-sdk\platform-tools\fastboot.exe';$s='TB371FC-LINUX618-DIAG';$id='TB371FC-UNIT-A'
$b='D:\capture\TB371FC-QS-FOUR-SEQUENTIAL-DIAG.img';$r='D:\capture\TB371FC-stockhost-S32-BE-cmdline-DIAG.img'
$bh='81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48';$rh='abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241'
$gate='D:\capture\TB371FC-qs-group-host-cue.go';$dir='/data/local/tmp/tb371fc-qs-group'
$rows=@(
 @('D:\capture\TB371FC-QS-group-tfa.ko','tfa.ko','5be8690704b972cd6e3950458a2d662b5ce7d709572288e8154fc0fa15aaf8aa'),
 @('D:\capture\TB371FC-QS-group-card.ko','card.ko','26049e15eee65cf40d7cdb8d8e367331a53c25f318f0d4effabba5cab0de416f'),
 @('D:\capture\TB371FC-QS-group-tone.wav','group.wav','452d55b45ead5167de6f3b2cae757f2a38c1f33500b44c23f8ca45e0be52d7e6'))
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
$log='D:\capture\TB371FC-qs-group-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log |Out-Null
$touched=$false
if(Test-Path -LiteralPath $gate){throw 'Stale cue: do not start'}
try {
 foreach($pair in @(@($b,$bh),@($r,$rh))){if((Get-Item -LiteralPath $pair[0]).Length -ne 100663296 -or (Get-FileHash -LiteralPath $pair[0]).Hash -ne $pair[1]){throw 'Boot image validation failed'}}
 foreach($row in $rows){if((Get-FileHash -LiteralPath $row[0]).Hash -ne $row[2]){throw "Artifact hash: $($row[1])"}}
 $from=$s
 $gauge='/sys/class/power_supply/mm8013/capacity'
 if((& $a devices|Out-String) -match "(?m)^$id\s+recovery") {
  $from=$id
  $gauge='/sys/class/power_supply/battery/capacity'
 }
 $current=(& $a -s $from shell 'getprop ro.boot.serialno; getprop ro.boot.slot_suffix; sha256sum /dev/block/by-name/boot_a'|Out-String)
 if($LASTEXITCODE -or $current -notmatch $id -or $current -notmatch '_a' -or $current -notmatch $rh){throw 'Not the verified fallback'}
 $raw=(& $a -s $from shell "cat $gauge"|Out-String).Trim()
 if($LASTEXITCODE -or $raw -notmatch '^\d+$' -or [int]$raw -lt 25){throw "Battery below 25% or unavailable"}
 & $a -s $from reboot bootloader
 if($LASTEXITCODE){throw 'Bootloader request failed'}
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
  $codec=$false; $card=$false
  try {
   Ad "insmod $dir/tfa.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1"; $codec=$true
   foreach($x in @('34','35','36','37')){Ad "test -L /sys/bus/i2c/devices/15-00$x/driver"}
   Ad "insmod $dir/card.ko permit_test_pcm=1 qs_group=1"; $card=$true
   $bind=Ad "dmesg | grep -E '15-00(34|35|36|37): TB371FC_SEQ: QS_INDEX_OK'"
   $bind
   foreach($x in @('34','35','36','37')){if($bind -notmatch ('15-00'+$x+':')){throw "Missing QS binding: $x"}}
   'QS_GROUP_TEST_START'
   $sample=@"
set -eu
cd $dir
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 1
trap 'tinymix -D 0 "PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1" 0 >/dev/null 2>&1' EXIT
timeout -k 1 6 ./tb371fc-beep group.wav -D 0 -d 0 -p 960 -n 4
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
dmesg | grep -E 'TB371FC_(TRACE|SEQ|GROUP):|TB371FC: supervised stream stopped' | tail -65
"@
   $out=Ad $sample
   $out
   foreach($x in @('34','35','36','37')){
    $tag='15-00'+$x+': '
    if($out -notmatch ($tag+'TB371FC_SEQ: CALIBRATION_OK') -or $out -notmatch ($tag+'TB371FC_GROUP: UNMUTE rc=0') -or $out -notmatch ($tag+'TB371FC: supervised stream stopped')){throw "Group gate or stop failed at $x"}
   }
   if($out -notmatch 'TB371FC_GROUP: all four unmuted'){throw 'Group release absent'}
   'QS_GROUP_KERNEL_PASS'
  } finally {
    try{if($card){Ad 'rmmod tb371fc_firstcard_listen'}}
    finally{if($codec){Ad 'rmmod snd_soc_tfa98xx'}}
  }
 } finally {
  try{Ad "rm -f $dir/tfa.ko $dir/card.ko $dir/group.wav $dir/tb371fc-beep; rmdir $dir"}catch{Write-Output $_}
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
   'ROLLBACK_VERIFIED'
  }
 } finally {Stop-Transcript|Out-Null;Write-Output $log}
}
