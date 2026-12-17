param(
    [Parameter(Mandatory)][string]$Path,
    [ValidateRange(5,300)][int]$Seconds=45
)
$ErrorActionPreference='Stop'
$boot='USB\VID_18D1&PID_D00D\TB371FC-UNIT-A'
$utf8=[Text.UTF8Encoding]::new($false)
$file=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
$writer=[IO.StreamWriter]::new($file,$utf8)
$writer.AutoFlush=$true
$elapsed=[Diagnostics.Stopwatch]::StartNew()
try {
    while ($elapsed.Elapsed.TotalSeconds -lt $Seconds) {
        $timer=[Diagnostics.Stopwatch]::StartNew()
        $device=Get-PnpDevice -PresentOnly -InstanceId $boot -ErrorAction SilentlyContinue
        $record=[ordered]@{
            utc=[DateTimeOffset]::UtcNow.ToString('o')
            monotonic_ms=$elapsed.ElapsedMilliseconds
            pnp_query_ms=$timer.ElapsedMilliseconds
            present=[bool]$device
            status=$device.Status
        }
        $writer.WriteLine(($record | ConvertTo-Json -Compress))
        Start-Sleep -Milliseconds 350
    }
} finally {
    $writer.Dispose()
}
