param([switch]$SourceOnly)
$ErrorActionPreference='Stop'
$p=$PSScriptRoot
$bundle=Join-Path $p ($(if($SourceOnly){'TB371FC-Jelly-source-and-tests.zip'}else{'TB371FC-Jelly-test-candidate.zip'}))
if(Test-Path -LiteralPath $bundle){throw "Refusing to overwrite $bundle"}
$files=@('README-OFFLINE.md','jelly-external-link.patch','external-link-smoke.html','serve-smoke.py','PolicyHarness.kt','policy-tests.log')
if(-not $SourceOnly){
 $sdk='D:\capture\test-281-native-fast-persistent\dot-usb-r2-live\jelly-link-fix\sdk\build-tools\36.0.0'
 $a=Join-Path $p 'jelly\app\build\outputs\apk\debug\app-debug.apk'
 if(-not (Test-Path -LiteralPath $a)){throw 'APK not built'}
 $badging=& "$sdk\aapt2.exe" dump badging $a
 if(($LASTEXITCODE -ne 0) -or -not (($badging -join [char]10) -match "package: name='org\.lineageos\.jelly\.tb371fc\.test'")){throw 'APK app-id guard failed'}
 $verify=& "$sdk\apksigner.bat" verify --verbose --print-certs $a
 if($LASTEXITCODE -ne 0){throw 'APK signature verification failed'}
 $candidate=Join-Path $p 'Jelly-TB371FC-test.apk'
 if(Test-Path -LiteralPath $candidate){throw 'APK filename already exists'}
 Copy-Item -LiteralPath $a -Destination $candidate
 $files+=@('Jelly-TB371FC-test.apk','APK-VERIFY.txt')
 (@($badging | Select-String "package:|sdkVersion:|targetSdkVersion:|launchable-activity:") + $verify) | Set-Content -LiteralPath "$p\APK-VERIFY.txt" -Encoding utf8
}
$sumFile=$(if($SourceOnly){'SOURCE-SHA256SUMS.txt'}else{'SHA256SUMS.txt'})
$files | ForEach-Object { $h=Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $p $_); "$($h.Hash.ToLowerInvariant())  $_" } | Set-Content -LiteralPath (Join-Path $p $sumFile) -Encoding ascii
$files+=@($sumFile)
$paths=$files | ForEach-Object { Join-Path $p $_ }
Compress-Archive -LiteralPath $paths -DestinationPath $bundle
Get-FileHash -LiteralPath $bundle
Get-Item -LiteralPath $bundle | Select-Object Name,Length

