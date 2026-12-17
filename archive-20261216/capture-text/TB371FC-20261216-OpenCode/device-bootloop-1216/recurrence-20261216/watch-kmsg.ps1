# Live kmsg watcher: reconnects across reboots, appends one continuous log.
$adb = 'D:\TB371FC\platform-tools\adb.exe'
$log = 'D:\capture\TB371FC-20261216-OpenCode\device-bootloop-1216\recurrence-20261216\kmsg-live.log'
while ($true) {
    Add-Content $log ("=== CONNECT " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff zzz'))
    & $adb wait-for-device 2>$null
    & $adb shell "su 0 cat /dev/kmsg" >> $log 2>&1
    Add-Content $log ("=== DISCONNECT " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss.fff zzz'))
    Start-Sleep -Seconds 3
}
