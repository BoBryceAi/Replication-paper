[CmdletBinding()]
param(
    [switch]$Check,
    [string]$PythonExe = 'python'
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$archiveArguments = @()
if ($Check) {
    $archiveArguments += '--check'
}

& $PythonExe (Join-Path $PSScriptRoot 'archive.py') @archiveArguments
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
