$ErrorActionPreference='Stop'
$a='E:\android-sdk\platform-tools\adb.exe'; $s='TB371FC-LINUX618-DIAG'
$dir=Join-Path $env:TEMP ('tb-qs-song-'+[Guid]::NewGuid().ToString('N')); New-Item -ItemType Directory $dir | Out-Null
Copy-Item -LiteralPath D:\capture\TB371FC-QS-music.wav -Destination (Join-Path $dir 'music.wav')
@'
<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>Music</title>
<button style="margin:24px;padding:24px;font-size:24px" id="b">Play music</button><audio id="m" src="music.wav" preload="auto"></audio>
<script>document.getElementById('b').onclick=()=>document.getElementById('m').play();</script>
'@ | Set-Content -LiteralPath (Join-Path $dir 'index.html') -Encoding ascii
$python=(Get-Command python.exe).Source
$p=Start-Process -FilePath $python -ArgumentList @('-m','http.server','8768','--bind','127.0.0.1') -WorkingDirectory $dir -WindowStyle Hidden -PassThru
try {
 for($i=0;$i -lt 15;$i++){try{if((Invoke-WebRequest -Uri 'http://127.0.0.1:8768/' -TimeoutSec 1).Content.Contains('Play music')){break}}catch{}; Start-Sleep -Milliseconds 200}
 if($i -ge 15){throw 'Local music page not ready'}
 & $a -s $s reverse tcp:8768 tcp:8768
 if($LASTEXITCODE){exit $LASTEXITCODE}
 $u='http://127.0.0.1:8768/?rev='+[DateTimeOffset]::Now.ToUnixTimeSeconds()
 & $a -s $s shell "am start -W -a android.intent.action.VIEW -d $u -n org.lineageos.jelly/.MainActivity"
 $hit=$null
 for($i=0;$i -lt 4;$i++){
  $ui=(& $a -s $s shell 'uiautomator dump /data/local/tmp/qs-music-ui.xml >/dev/null && cat /data/local/tmp/qs-music-ui.xml'|Out-String)
  $hit=[regex]::Match($ui,'<node\b(?=[^>]*(?:text|content-desc)="Play music")[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"')
  if($hit.Success) {break}
 }
 if(!$hit.Success){throw 'Play control not visible'}
 $x=([int]$hit.Groups[1].Value+[int]$hit.Groups[3].Value)/2
 $y=([int]$hit.Groups[2].Value+[int]$hit.Groups[4].Value)/2
 & $a -s $s shell "input tap $x $y"
 'MUSIC_STARTED'
 & $a -s $s shell 'sleep 4; cat /proc/asound/card0/pcm0p/sub0/status; sleep 1; cat /proc/asound/card0/pcm0p/sub0/status; dmesg | grep -E "TB371FC_(GROUP|TRACE|SEQ|PCM):|ASoC: error" | tail -75; logcat -d -s TB371FC-QS-Media | tail -14'
 Start-Sleep -Seconds 14
 & $a -s $s shell 'cat /proc/asound/card0/pcm0p/sub0/status; dmesg | grep -E "TB371FC_GROUP:|supervised stream stopped" | tail -16'
} finally {
 & $a -s $s reverse --remove tcp:8768 | Out-Null
 if(!$p.HasExited){Stop-Process -Id $p.Id}
}