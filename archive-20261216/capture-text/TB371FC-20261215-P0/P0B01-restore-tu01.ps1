$ErrorActionPreference = 'Stop'
$adb='D:/TB371FC/platform-tools/adb.exe'
function Invoke-Tb371fcRecoveryAdb {
    & $adb -s TB371FC-UNIT-A @args
    if ($LASTEXITCODE -ne 0) {throw "adb failed $LASTEXITCODE"}
}
if ((& $adb -s TB371FC-UNIT-A get-state) -ne 'recovery') {throw 'TWRP required'}
$img=Join-Path $PSScriptRoot vendor-tu01.raw
if ((Get-FileHash -LiteralPath $img -Algorithm SHA256).Hash -ne 'bfdc3e4a1d3c25ea4dc36807138126fdaad63db24b96f7ba052c300e19da28f1') {throw 'rollback file hash'}
Invoke-Tb371fcRecoveryAdb push $img /tmp/rc01.raw
Invoke-Tb371fcRecoveryAdb push (Join-Path $PSScriptRoot vendor-a.sh) /tmp/vendor-a.sh
Invoke-Tb371fcRecoveryAdb shell sh -ex /tmp/vendor-a.sh 109228032 396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e 109223936 bfdc3e4a1d3c25ea4dc36807138126fdaad63db24b96f7ba052c300e19da28f1
Invoke-Tb371fcRecoveryAdb reboot
