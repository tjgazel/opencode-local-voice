<#
  Uninstalls opencode-local-voice: stops the service, removes the MCP server and the plugin from opencode.json
  and deletes the install folder (including the Kokoro models).

  Usage:  .\uninstall.ps1            (asks for confirmation)
          .\uninstall.ps1 -Yes       (no questions)
  The Whisper model stays in the Hugging Face cache (%USERPROFILE%\.cache\huggingface\hub\models--Systran--faster-whisper-small)
  because other programs may use it. Add -RemoveWhisperCache to delete it too.
#>
param(
    [string]$ConfigPath = (Join-Path $env:USERPROFILE ".config\opencode\opencode.json"),
    [string]$InstallDir = (Join-Path (Split-Path -Parent $ConfigPath) "local-voice"),
    [switch]$Yes,
    [switch]$RemoveWhisperCache
)
$ErrorActionPreference = "Stop"
function Say($m) { Write-Host "==> $m" -ForegroundColor Cyan }

if (-not (Test-Path $InstallDir)) { Write-Host "Nothing installed in $InstallDir."; exit 0 }
if (-not $Yes) {
    $r = Read-Host "Delete $InstallDir and remove the OpenCode registration? (y/N)"
    if ($r -notmatch '^[yYsS]') { Write-Host "Cancelled."; exit 0 }
}

Say "Stopping the voice service"
$port = 38217
try {
    $cfgFile = Join-Path $InstallDir "voice_config.json"
    if (Test-Path $cfgFile) { $p = (Get-Content $cfgFile -Raw | ConvertFrom-Json).port; if ($p) { $port = [int]$p } }
} catch { }
try {
    # only stop the service if it belongs to THIS install (do not kill another copy on the same port)
    $h = Invoke-RestMethod "http://127.0.0.1:$port/health" -TimeoutSec 3
    if ($h.dir -and ((Resolve-Path $h.dir).Path.TrimEnd('\') -ieq (Resolve-Path $InstallDir).Path.TrimEnd('\'))) {
        Invoke-RestMethod "http://127.0.0.1:$port/quit" -Method Post -Body "{}" -ContentType "application/json" -TimeoutSec 3 | Out-Null
    }
} catch { }
Start-Sleep -Seconds 2

$vpy = Join-Path $InstallDir ".venv\Scripts\python.exe"
$cfgTool = Join-Path $InstallDir "opencode_config.py"
if ((Test-Path $vpy) -and (Test-Path $cfgTool)) {
    Say "Removing the MCP server and the plugin from $ConfigPath"
    & $vpy $cfgTool remove $ConfigPath $InstallDir
}

# the /voice command for the OpenCode terminal: only the file this installer wrote (it carries a marker line)
$cliDir = Join-Path (Split-Path -Parent $ConfigPath) "plugins\local-voice"
$cliFile = Join-Path $cliDir "tui.ts"
if ((Test-Path $cliFile) -and (Select-String -Path $cliFile -Pattern "local-voice-cli-plugin" -Quiet)) {
    Remove-Item $cliFile -Force
    if (-not (Get-ChildItem $cliDir -Force)) { Remove-Item $cliDir -Force }
    Say "Removed the /voice command for the OpenCode terminal"
}

# take the install folder out of the user PATH (version 0.1.3 added it; later versions do not touch the PATH)
try {
    . (Join-Path $PSScriptRoot "tools\userpath.ps1")
    if ((Set-UserPathEntry -Dir $InstallDir -Action remove) -eq "removed") { Say "Removed the install folder from your user PATH" }
} catch { }

Say "Deleting $InstallDir"
Remove-Item $InstallDir -Recurse -Force

if ($RemoveWhisperCache) {
    $c = Join-Path $env:USERPROFILE ".cache\huggingface\hub\models--Systran--faster-whisper-small"
    if (Test-Path $c) { Say "Deleting the Whisper cache"; Remove-Item $c -Recurse -Force }
}
Write-Host "Uninstalled. Reopen OpenCode Desktop so the plugin disappears." -ForegroundColor Green
