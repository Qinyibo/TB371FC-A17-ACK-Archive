$ErrorActionPreference = 'Stop'
$p = Start-Process -FilePath "$env:SystemRoot\System32\wsl.exe" -WindowStyle Hidden -ArgumentList @('-d','Ubuntu-24.04','-u','root','--exec','systemd-run','--wait','--unit=tb371fc-ninja-14','--property=Type=exec','/bin/bash','/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/boot-source/native09/watch-14.sh') -PassThru -RedirectStandardOutput "$PSScriptRoot\watch14.out" -RedirectStandardError "$PSScriptRoot\watch14.err"
Write-Output $p.Id
