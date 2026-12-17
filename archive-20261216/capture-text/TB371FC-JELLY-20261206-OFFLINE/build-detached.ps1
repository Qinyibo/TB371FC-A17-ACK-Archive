$p='D:\capture\TB371FC-JELLY-20261206-OFFLINE'
& '<HOST-HOME>\AppData\Local\Programs\Python\Python312\python.exe' "$p\build-official-resume.py"
$code=$LASTEXITCODE
Set-Content -LiteralPath "$p\detached-build.exit" -Value $code -Encoding ascii
if($code -eq 0){ & "$p\package-candidate.ps1" }
exit $code
