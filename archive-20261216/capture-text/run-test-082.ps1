# test-082 one-command run: start every capture channel, then flash/reboot once.
#
#   pwsh -File run-test-082.ps1 -Tag test-082-run1 -AdbPort 5038
#   pwsh -File run-test-082.ps1 -Tag test-082-run1 -Recovery <img> -Reboot
#
# Channels (all started BEFORE the device boots):
#   * evidence collector (python) - owns the stage-1 console, sends the handshake trigger
#   * independent PnP USB monitor (powershell)
#   * full USB descriptor watcher (python, pyusb) - tells whether an ff/42/01 ADB
#     interface ever exists inside the composite
#   * adb watcher on the SDK server port - dumps device state the instant adb answers
#
# No device command is issued except the optional fixed `flash recovery_a` + reboot.
[CmdletBinding()]
param(
    [string]$Tag = "test-082-run1",
    [string]$OutRoot = "D:\capture",
    [int]$Seconds = 1800,
    [int]$PostLossSeconds = 120,
    [string]$Recovery = "",
    [switch]$Reboot,
    [int]$AdbPort = 5038,
    [int]$MonitorSeconds = 3600
)

$ErrorActionPreference = 'Stop'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$fastboot = 'E:\android-sdk\platform-tools\fastboot.exe'
$py = '<HOST-HOME>\AppData\Local\Programs\Python\Python312\python.exe'
$collector = '<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-collect.py'
$usbMonitor = '<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local\los23-usb-monitor.ps1'
$descWatch = 'D:\capture\usb-descriptor-watch.py'
$adbWatch = 'D:\capture\adb-watch.ps1'

function Step($m) { Write-Host "== $m" -ForegroundColor Cyan }
function Fail($m) { Write-Host "FATAL: $m" -ForegroundColor Red; exit 2 }

$out = Join-Path $OutRoot $Tag
$aux = Join-Path $OutRoot "$Tag-aux"
if (Test-Path $out) { Fail "$out already exists - the collector refuses to reuse a directory; pick a new -Tag" }
New-Item -ItemType Directory -Force -Path $aux | Out-Null

# Never leave a stale collector holding the console: it would swallow the handshake.
$stale = Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match 'los23-evidence-collect' }
if ($stale) { Fail "a collector is already running (pid $($stale.ProcessId -join ',')); stop it first - two collectors fight over the COM port" }

Step "inputs"
foreach ($f in @($collector, $usbMonitor, $descWatch, $adbWatch)) { if (-not (Test-Path $f)) { Fail "missing $f" } }
if ($Recovery) {
    if (-not (Test-Path $Recovery)) { Fail "recovery image not found: $Recovery" }
    $rh = (Get-FileHash -LiteralPath $Recovery -Algorithm SHA256).Hash.ToLower()
    Write-Host ("recovery {0} {1}" -f (Get-Item $Recovery).Length, $rh)
}

Step "start channels"
$env:ANDROID_ADB_SERVER_PORT = "$AdbPort"

$pCollector = Start-Process -FilePath $py -ArgumentList @(
    $collector, $out, '--seconds', "$Seconds", '--post-loss-seconds', "$PostLossSeconds",
    '--handshake', '--adb', $adb, '--adb-ports', "$AdbPort", '--adb-serial-auto', '--usb-backend', 'auto'
) -PassThru -WindowStyle Hidden

$pUsb = Start-Process -FilePath 'powershell.exe' -ArgumentList @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $usbMonitor,
    '-OutFile', (Join-Path $aux 'usb-monitor.jsonl'), '-IntervalSeconds', '0.5',
    '-DurationSeconds', "$MonitorSeconds", '-Quiet'
) -PassThru -WindowStyle Hidden

$pDesc = Start-Process -FilePath $py -ArgumentList @(
    $descWatch, '--out', (Join-Path $aux 'usb-descriptors.jsonl'),
    '--seconds', "$MonitorSeconds", '--interval', '0.4'
) -PassThru -WindowStyle Hidden

$pAdb = Start-Process -FilePath 'powershell.exe' -ArgumentList @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $adbWatch,
    '-Out', (Join-Path $aux 'adb-watch.log'), '-Seconds', "$MonitorSeconds", '-Port', "$AdbPort"
) -PassThru -WindowStyle Hidden

Write-Host ("collector pid={0}" -f $pCollector.Id)
Write-Host ("usb-monitor pid={0}" -f $pUsb.Id)
Write-Host ("descriptor  pid={0}" -f $pDesc.Id)
Write-Host ("adb-watch   pid={0}" -f $pAdb.Id)
Start-Sleep -Seconds 4
if ($pCollector.HasExited) { Fail "the collector exited immediately; check $out" }

Step "capture is live"
$mani = [ordered]@{
    tag = $Tag
    startedLocal = (Get-Date).ToString('o')
    out = $out
    aux = $aux
    seconds = $Seconds
    postLossSeconds = $PostLossSeconds
    adbPort = $AdbPort
    recovery = $Recovery
    recoverySha256 = if ($Recovery) { (Get-FileHash -LiteralPath $Recovery -Algorithm SHA256).Hash.ToLower() } else { $null }
    pids = @{ collector = $pCollector.Id; usbMonitor = $pUsb.Id; descriptor = $pDesc.Id; adbWatch = $pAdb.Id }
}
$mani | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $aux 'run-manifest.json') -Encoding UTF8

if ($Recovery) {
    Step "flash recovery_a"
    & $fastboot flash recovery_a $Recovery
    if ($LASTEXITCODE -ne 0) { Fail "fastboot flash failed ($LASTEXITCODE)" }
}
if ($Reboot) {
    Step "boot"
    & $fastboot reboot recovery
    Write-Host ("boot issued {0}" -f (Get-Date -Format 'HH:mm:ss.fff'))
}

Write-Host ""
Write-Host "watch:" -ForegroundColor Yellow
Write-Host "  Get-Content $out\events.jsonl -Tail 20"
Write-Host "  Get-Content $aux\usb-descriptors.jsonl | Select-String ADB_INTERFACE_SEEN"
Write-Host "  Get-Content $aux\adb-watch.log -Tail 30"
