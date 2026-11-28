[CmdletBinding()]
param(
    [string]$Date = (Get-Date -Format 'yyyy-MM-dd'),
    [string]$BatchRoot,
    [string]$PythonExe = 'python'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($BatchRoot)) {
    $repoRoot = Split-Path -Parent $PSScriptRoot
    $workspaceRoot = Split-Path -Parent (Split-Path -Parent $repoRoot)
    $BatchRoot = Join-Path $workspaceRoot "patent literature/daily_replications/$Date"
}

& $PythonExe (Join-Path $PSScriptRoot 'archive.py') --date $Date --batch-root $BatchRoot
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
