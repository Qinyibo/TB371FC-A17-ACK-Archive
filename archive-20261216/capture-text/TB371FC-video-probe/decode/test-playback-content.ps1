$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe';$d='D:\capture\TB371FC-video-probe\decode';$app='com.tb371fc.playbackprobe';$u='content://media/external/video/media/21'
if((Get-FileHash "$d\decode-probe.apk").Hash -ne '3db119671c56b163b1a2340efc1dd61921449c02fcb4ca8a90f2a3a36785dc3d'){throw 'test apk hash'}
$row=(& $a shell "content query --uri $u --projection _id:owner_package_name:duration:_size:_data") -join ''
if($row -notmatch '_id=21, owner_package_name=org\.lineageos\.aperture, duration=4562, _size=3807335, _data=(/storage/emulated/0/DCIM/Camera/[A-Za-z0-9_./-]+\.mp4)$'){throw 'prior test video not found or not confirmed'}
$f=$Matches[1]
$h=(& $a shell "stat -c %s '$f'") -join ''; if($h.Trim() -ne '3807335'){throw 'video size did not survive reboot'}
'NATIVE_MP4_PERSISTED bytes=3807335'
try {
 & $a install "$d\decode-probe.apk"; if($LASTEXITCODE){throw 'install failed'}
 & $a shell "run-as $app mkdir -p files; cat '$f' | run-as $app sh -c 'cat > files/clip.mp4'; run-as $app stat -c %s files/clip.mp4"
 if($LASTEXITCODE){throw 'input staging failed'}
 $sf=([string](& $a shell pidof surfaceflinger)).Trim()
 & $a shell "am start -W -n $app/.Probe"
 for($i=0;$i -lt 16;$i++){Start-Sleep 1;$r=& $a shell "run-as $app cat files/result.txt 2>/dev/null || true";if("$r" -match 'DECODE_OK|DECODE_FAIL'){break}}
 $r | Tee-Object "$d\test-result.txt"
 $sf2=([string](& $a shell pidof surfaceflinger)).Trim(); "SF_STABLE=$($sf -ne '' -and $sf -eq $sf2)"
} finally {
 & $a uninstall $app
 & $a shell "rm -f -- '$f'; test ! -e '$f'; content query --uri $u --projection _id"
}
