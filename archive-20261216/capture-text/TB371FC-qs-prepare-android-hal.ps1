$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
$a='E:\android-sdk\platform-tools\adb.exe'; $f='E:\android-sdk\platform-tools\fastboot.exe'
$s='TB371FC-LINUX618-DIAG'; $id='TB371FC-UNIT-A'
$b='D:\capture\TB371FC-QS-Android-media-DIAG.img'; $r='D:\capture\TB371FC-stockhost-S32-BE-cmdline-DIAG.img'
$bh='07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a'
$rh='abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241'
$rows=@(
 @('D:\capture\TB371FC-QS-group-tfa.ko','tfa.ko','5be8690704b972cd6e3950458a2d662b5ce7d709572288e8154fc0fa15aaf8aa'),
 @('D:\capture\TB371FC-QS-media-card.ko','card.ko','e0047de72e9771cf1dbd9247eb64baae4f3bb798c2d83cd6d12b6a3f8b2c41a7'))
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

foreach($p in @(@($b,$bh),@($r,$rh))){
 if((Get-Item -LiteralPath $p[0]).Length -ne 100663296 -or (Get-FileHash -LiteralPath $p[0]).Hash -ne $p[1]){throw 'Boot image integrity failure'}
}
foreach($row in $rows) {if((Get-FileHash -LiteralPath $row[0]).Hash -ne $row[2]){throw "Module integrity failure: $($row[1])"}}
WaitBoot '81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48'
$raw=(Ad 'cat /sys/class/power_supply/mm8013/capacity').Trim()
if($raw -notmatch '^\d+$' -or [int]$raw -lt 25){throw 'Battery below 25 percent'}
$dir='/data/local/tmp/tb371fc-qs-android-media'
$log='D:\capture\TB371FC-qs-hal-'+(Get-Date -Format yyyyMMdd-HHmmss)+'.log'
Start-Transcript -LiteralPath $log |Out-Null
$touched=$false; $codec=$false; $card=$false
try{
 & $a -s $s reboot bootloader
 if($LASTEXITCODE){throw 'Bootloader request failed'}
 WaitFB
 $touched=$true
 Flash $b
 WaitBoot $bh
 Ad @'
set -eu
state=/sys/firmware/devicetree/base/soc@0/pinctrl@f100000/pri-mi2s-active-state
afe=/sys/bus/platform/devices/17300000.remoteproc:glink-edge:apr:service@4:dais
test "$(basename "$(readlink "$afe/driver")")" = q6afe-dai
test "$(od -An -t x1 "$afe/of_node/pinctrl-0" | tr -d ' \n')" = 00000114
for pin in data0-pins data1-pins; do test ! -e "$state/$pin/output-high"; done
test "$(cat /sys/module/tb371fc_tdm_diag/parameters/allow_pcm)" = N
test "$(sha256sum /vendor/firmware/tfa98xx_QS.cnt | cut -d' ' -f1)" = a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
test "$(sha256sum /vendor/lib/hw/audio.primary.kona.so | cut -d' ' -f1)" = face6e04cbe4ae8d63b1d33562071e7e96ef2d2982cec12449da4fbe18d6532f
test "$(cat /sys/class/power_supply/mm8013/capacity)" -ge 25
base=/sys/firmware/devicetree/base/soc@0/geniqup@8c0000/i2c@884000
for x in 34 35 36 37; do
 test "$(tr -d '\000' < "$base/tfa98xx@$x/status")" = okay
 test ! -L "/sys/bus/i2c/devices/15-00$x/driver"
done
test ! -e /dev/snd/pcmC0D0p
test ! -d /sys/module/snd_soc_tfa98xx
'@
 Ad "mkdir -p $dir"
 foreach($row in $rows){
  $dst="$dir/$($row[1])"
  & $a -s $s push $row[0] $dst
  if($LASTEXITCODE -or (Ad "sha256sum $dst") -notmatch $row[2]){throw 'Module readback mismatch'}
 }
 Ad "insmod $dir/tfa.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1";$codec=$true
 foreach($x in @('34','35','36','37')){Ad "test -L /sys/bus/i2c/devices/15-00$x/driver"}
 Ad "insmod $dir/card.ko qs_group=1 permit_test_pcm=1 android_media=1";$card=$true
 $bind=Ad "dmesg | grep -E '15-00(34|35|36|37): TB371FC_SEQ: QS_INDEX_OK'"
 $bind
 foreach($x in @('34','35','36','37')){
  if($bind -notmatch ('15-00'+$x+':')){throw "Missing QS binding: $x"}
 }
 Ad @'
set -eu
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 1
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1'
grep -q '^closed$' /proc/asound/card0/pcm0p/sub0/status
cat /proc/asound/cards
cat /proc/asound/pcm
'@
 'QS_ANDROID_READY_NO_AUDIO_PLAYED'
} catch {
 $failure=$_.Exception.Message
 'SETUP_ERROR: '+$failure
 if($touched){
  if((& $a devices|Out-String) -match "(?m)^$s\s+device"){
   if((Ad 'getprop ro.boot.serialno').Trim() -ne $id -or (Ad 'getprop ro.boot.slot_suffix').Trim() -ne '_a' -or (Ad 'sha256sum /dev/block/by-name/boot_a') -notmatch $bh){throw 'Rollback device/image mismatch'}
   & $a -s $s reboot bootloader
   if($LASTEXITCODE){throw 'Rollback reboot request failed'}
  }
  WaitFB
  Flash $r
  WaitBoot $rh
  'ROLLBACK_VERIFIED'
 }
 throw $failure
} finally {Stop-Transcript|Out-Null; Write-Output $log}
