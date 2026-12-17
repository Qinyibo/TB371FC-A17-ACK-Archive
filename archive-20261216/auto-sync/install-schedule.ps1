# Install TB371FC GitHub auto-sync scheduled task (current user, every 15 min + at logon).
$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$syncPy = Join-Path $scriptDir 'sync_archive.py'
if (-not (Test-Path $syncPy)) { throw "sync_archive.py not found: $syncPy" }
$python = (Get-Command python -ErrorAction Stop).Source
$action = New-ScheduledTaskAction -Execute $python -Argument "-B -X utf8 `"$syncPy`""
$trigger1 = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration (New-TimeSpan -Days 3650)
$trigger2 = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2)
Register-ScheduledTask -TaskName 'TB371FC-GitHub-AutoSync' -Action $action -Trigger @($trigger1, $trigger2) -Settings $settings -Description 'TB371FC dual-repo GitHub incremental autosync (redacted archive + source branches)' -Force | Out-Null
Write-Output "Installed TB371FC-GitHub-AutoSync -> $python $syncPy"
