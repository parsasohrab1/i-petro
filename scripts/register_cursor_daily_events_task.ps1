[CmdletBinding()]
param(
    [string]$Time = "07:30",
    [string]$TaskName = "i-petro-cursor-iran-ai-events",
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
if ($Time -notmatch '^(?:[01]\d|2[0-3]):[0-5]\d$') {
    throw "Time must use 24-hour HH:mm format, e.g. 07:30."
}

$Runner = Join-Path $RepoRoot "scripts/run_cursor_daily_events.ps1"
if (-not (Test-Path $Runner)) { throw "Runner script not found: $Runner" }

$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Runner`" -RepoRoot `"$RepoRoot`""
$Trigger = New-ScheduledTaskTrigger -Daily -At $Time
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Daily Cursor Agent refresh of Iranian AI events in i-petro through Jalali 1405." -Force | Out-Null
Write-Host "Registered '$TaskName' daily at $Time (local computer time)."
Write-Host "Run now: Start-ScheduledTask -TaskName '$TaskName'"
