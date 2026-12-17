param([string]$Log)
$adb='D:/TB371FC/platform-tools/adb.exe'
$timer=[Diagnostics.Stopwatch]::StartNew()
$previous=''
while ($timer.Elapsed.TotalSeconds -lt 95) {
    $list=& $adb devices -l
    $current=$list -join ' '
    if ($previous -cne $current) {
        '{0:o} +{1:F3} {2}' -f [DateTime]::UtcNow,$timer.Elapsed.TotalSeconds,$current | Add-Content -LiteralPath $Log
        $previous=$current
    }
    if ($list -cmatch '^TB371FC-UNIT-A\s+device\s') {
        & $adb -s TB371FC-UNIT-A shell 'uname -r; cat /proc/sys/kernel/random/boot_id; getprop ro.build.version.sdk; getprop sys.boot_completed; getprop init.svc.zygote; pidof system_server surfaceflinger; ls /sys/class/drm' | Add-Content -LiteralPath $Log
        Start-Sleep -Seconds 4
    }
    Start-Sleep -Milliseconds 800
}