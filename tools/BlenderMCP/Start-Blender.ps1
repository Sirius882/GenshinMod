$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$taskCache = Join-Path $projectRoot '.cache\blender-mcp'
New-Item -ItemType Directory -Force -Path $taskCache | Out-Null
$env:TEMP = $taskCache
$env:TMP = $taskCache
$env:PYTHONPYCACHEPREFIX = Join-Path $taskCache 'pycache'
$env:DISABLE_TELEMETRY = 'true'
if (Get-Process blender -ErrorAction SilentlyContinue) {
    Write-Output 'Blender is already running. Reuse its MCP connection at 127.0.0.1:9876.'
    return
}
Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $taskCache 'blender.log') -RedirectStandardError (Join-Path $taskCache 'blender-error.log') -PassThru | Select-Object Id,ProcessName