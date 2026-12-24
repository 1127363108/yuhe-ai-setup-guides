[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$NoLlm,
    [int]$LookbackHours = 0
)

$ErrorActionPreference = 'Stop'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$LogDir = Join-Path $RepoRoot '.agent-memory\daily-patrol'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir 'runner.log'

$PythonExe = Join-Path $RepoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $PythonExe)) {
    $cmd = Get-Command python -ErrorAction Stop
    $PythonExe = $cmd.Source
}

$ScriptPath = Join-Path $PSScriptRoot 'daily_patrol.py'
$PyArgs = @('-X', 'utf8', $ScriptPath)
if ($DryRun) { $PyArgs += '--dry-run' }
if ($NoLlm) { $PyArgs += '--no-llm' }
if ($LookbackHours -gt 0) { $PyArgs += @('--lookback-hours', "$LookbackHours") }

$StartTime = Get-Date
$Stamp = $StartTime.ToUniversalTime().AddHours(8).ToString('yyyy-MM-dd HH:mm:ss UTC+08:00')
"[$Stamp] START $PythonExe $($PyArgs -join ' ')" | Add-Content -Path $LogFile -Encoding UTF8

Push-Location $RepoRoot
try {
    $output = & $PythonExe @PyArgs 2>&1
    $exitCode = $LASTEXITCODE
    foreach ($line in $output) {
        $text = "$line"
        $text | Add-Content -Path $LogFile -Encoding UTF8
        Write-Output $text
    }
    $ElapsedSec = [math]::Round(((Get-Date) - $StartTime).TotalSeconds, 1)
    $EndStamp = (Get-Date).ToUniversalTime().AddHours(8).ToString('yyyy-MM-dd HH:mm:ss UTC+08:00')
    "[$EndStamp] EXIT $exitCode (${ElapsedSec}s)" | Add-Content -Path $LogFile -Encoding UTF8
    exit $exitCode
}
finally {
    Pop-Location
}
