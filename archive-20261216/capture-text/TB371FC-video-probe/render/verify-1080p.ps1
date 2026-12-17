$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe';$d='D:\capture\TB371FC-video-probe\render'
function Ad([string]$c){$out=(& $a shell $c) -join "`n";if($LASTEXITCODE){throw $out};$out}
$egl=Ad 'sha256sum /vendor/lib64/egl/libEGL_mesa.so'
if($egl -notmatch '^4e4c52958971725c93a6176a217a3b2d34efa2c2a5b49568f3cf3d7c859c3447 '){throw 'Patched EGL not active'}
if((Ad 'sm list-volumes all') -notmatch 'emulated;0 mounted'){throw 'Shared storage unavailable'}
$app='org.lineageos.glimpse';$name='TB371FC-pure-pattern-1080-7318.mp4';$tmp="/data/local/tmp/$name";$m="/storage/emulated/0/Movies/$name"
$sf=Ad 'pidof surfaceflinger'
$sys=Ad 'pidof system_server'
$now=[long](Ad 'date +%s')
& $a push "$d\synthetic-avc1080" /data/local/tmp/tb371fc-synth-avc1080
try {
 $out=Ad "chmod 0755 /data/local/tmp/tb371fc-synth-avc1080; timeout 20 /data/local/tmp/tb371fc-synth-avc1080 $tmp"
 $out
 if($out -notmatch 'SYNTHETIC_AVC_OK frames=60 1920x1080'){throw 'No synthetic 1080p file'}
 $size=[long](Ad "stat -c %s $tmp")
 Ad "test ! -e $m && cp $tmp $m && content call --uri content://media --method scan_file --arg $m"
 for($i=0;$i -lt 6;$i++){
   $row=Ad "content query --uri content://media/external/video/media --projection _id:_display_name:width:height:duration:_size --where '_size = $size AND date_added >= $now'"
   if($row -match "_id=(\d+), _display_name=$([regex]::Escape($name)), width=1920, height=1080, duration=4000"){break}
   Start-Sleep 1
 }
 if($row -notmatch "_id=(\d+), _display_name=$([regex]::Escape($name)), width=1920, height=1080, duration=4000"){throw 'No exact media row'}
 $u='content://media/external/video/media/'+$Matches[1]
 Ad 'dumpsys SurfaceFlinger --timestats -enable'|Out-Null
 try{
  Ad "am start -W -a android.intent.action.VIEW -d $u -t video/mp4 --grant-read-uri-permission -n $app/.ViewActivity"
  Start-Sleep 4
  $fg=Ad 'dumpsys window | grep mCurrentFocus | head -1; true'
  if($fg -notmatch 'org.lineageos.glimpse'){throw 'No foreground gallery'}
  $list=Ad 'dumpsys SurfaceFlinger --list | grep -F glimpse; true'
  $layers=@([regex]::Matches($list,'RequestedLayerState\{([^{}]+?SurfaceView\[[^\]]*glimpse[^\]]*\]\(BLAST\)#\d+)') | % {$_.Groups[1].Value})
  $stats=Ad 'dumpsys SurfaceFlinger --timestats -dump -maxlayers 24'
  $max=0
  foreach($l in $layers){$pat='(?s)layerName\s*=\s*'+[regex]::Escape($l)+'\s*\r?\n(?:(?!\blayerName\b).)*?\btotalFrames\s*=\s*(\d+)'; if($stats -match $pat){$max=[Math]::Max($max,[int]$Matches[1])}}
  if((Ad 'pidof surfaceflinger') -ne $sf -or (Ad 'pidof system_server') -ne $sys -or $max -lt 12){throw "1080p presentation did not pass. Frames=$max"}
  "NATIVE_1080P_PLAYBACK_PASS frames=$max stableSurfaceFlinger=$sf"
  Ad 'input keyevent 4'
 }finally{Ad 'dumpsys SurfaceFlinger --timestats -disable'|Out-Null}
}finally{
 Ad "rm -f /data/local/tmp/tb371fc-synth-avc1080 $tmp $m; content call --uri content://media --method scan_file --arg $m; true"
}
