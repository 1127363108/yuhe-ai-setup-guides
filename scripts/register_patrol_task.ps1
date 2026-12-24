[CmdletBinding()]
param(
    [string]$TaskName = 'YuheGuidesDailyPatrol',
    [switch]$Status,
    [switch]$Unregister,
    [switch]$RunNow,
    [switch]$WhatIf
)

$ErrorActionPreference = 'Stop'
$RunnerScript = (Resolve-Path (Join-Path $PSScriptRoot 'run_daily_patrol.ps1')).Path
$PwshExe = (Get-Command pwsh.exe -ErrorAction Stop).Source

if ($Status) {
    $t = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if (-not $t) {
        Write-Host "Task '$TaskName' is NOT registered." -ForegroundColor Yellow
        exit 0
    }
    $info = Get-ScheduledTaskInfo -TaskName $TaskName
    $nextUtc = if ($info.NextRunTime) { $info.NextRunTime.ToUniversalTime().ToString('yyyy-MM-dd HH:mm:ss UTC') } else { 'N/A' }
    $nextBj = if ($info.NextRunTime) { $info.NextRunTime.ToUniversalTime().AddHours(8).ToString('yyyy-MM-dd HH:mm:ss UTC+08:00') } else { 'N/A' }
    [pscustomobject]@{
        TaskName        = $t.TaskName
        State           = "$($t.State)"
        StartBoundary   = "$($t.Triggers[0].StartBoundary)"
        NextRunLocal    = $info.NextRunTime
        NextRunUtc      = $nextUtc
        NextRunBeijing  = $nextBj
        LastRunTime     = $info.LastRunTime
        LastTaskResult  = $info.LastTaskResult
        Execute         = $t.Actions[0].Execute
        Arguments       = $t.Actions[0].Arguments
    } | Format-List
    exit 0
}

if ($Unregister) {
    $existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "Unregistered task '$TaskName'." -ForegroundColor Green
    } else {
        Write-Host "Task '$TaskName' does not exist." -ForegroundColor Yellow
    }
    exit 0
}

if ($RunNow) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host "Triggered '$TaskName' immediately." -ForegroundColor Green
    exit 0
}

# Fixed UTC 01:00:00Z == 09:00:00 Asia/Shanghai all year round (immune to US DST shifts)
$utcNow = (Get-Date).ToUniversalTime()
$utcNext = $utcNow.Date.AddHours(1)
if ($utcNext -le $utcNow) {
    $utcNext = $utcNext.AddDays(1)
}
$boundaryUtc = $utcNext.ToString('yyyy-MM-ddTHH:mm:ssZ')

if ($WhatIf) {
    Write-Host "[WhatIf] Would register '$TaskName' with StartBoundary=$boundaryUtc (09:00 UTC+08:00), Runner=$RunnerScript" -ForegroundColor Cyan
    exit 0
}

$trigger = New-ScheduledTaskTrigger -Daily -At '01:00'
$trigger.StartBoundary = $boundaryUtc

$action = New-ScheduledTaskAction `
    -Execute $PwshExe `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$RunnerScript`""

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 20)

$principal = New-ScheduledTaskPrincipal `
    -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $TaskName `
    -Trigger $trigger `
    -Action $action `
    -Settings $settings `
    -Principal $principal `
    -Description 'Daily 09:00 Asia/Shanghai (01:00 UTC) multi-channel AI setup guides patrol with Magpie DeepSeek triage.' `
    -Force | Out-Null

# Hard post-registration verification (Windows normalizes Z to local offset; verify exact UTC 01:00 == 09:00 UTC+08:00)
$registered = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$info = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction Stop
$actualBoundary = "$($registered.Triggers[0].StartBoundary)"
$boundaryUtcActual = [DateTimeOffset]::Parse($actualBoundary).ToUniversalTime()
if ($boundaryUtcActual.Hour -ne 1 -or $boundaryUtcActual.Minute -ne 0) {
    throw "Registration verification failed: StartBoundary '$actualBoundary' resolves to $($boundaryUtcActual.ToString('HH:mm:ss')) UTC, expected 01:00:00 UTC"
}
if ("$($registered.State)" -eq 'Disabled') {
    throw "Registration verification failed: Task '$TaskName' is Disabled"
}
if (-not $info.NextRunTime) {
    throw "Registration verification failed: NextRunTime is empty"
}
$nextBj = $info.NextRunTime.ToUniversalTime().AddHours(8)
if ($nextBj.Hour -ne 9 -or $nextBj.Minute -ne 0) {
    throw "Registration verification failed: NextRunTime in UTC+08:00 is $($nextBj.ToString('yyyy-MM-dd HH:mm')), expected 09:00"
}

Write-Host "Registered & verified '$TaskName' -> StartBoundary=$actualBoundary ($($boundaryUtcActual.ToString('yyyy-MM-ddTHH:mm:ssZ'))) | NextRunBeijing=$($nextBj.ToString('yyyy-MM-dd HH:mm:ss UTC+08:00')) | NextRunLocal=$($info.NextRunTime)" -ForegroundColor Green
