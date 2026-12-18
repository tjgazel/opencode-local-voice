<#
  Installer for opencode-local-voice (Windows 10/11).

  Usage (PowerShell):   .\install.ps1
  Options:
    -ConfigPath <file>     opencode.json to change (default: %USERPROFILE%\.config\opencode\opencode.json)
    -InstallDir <folder>   where to install (default: a "local-voice" folder next to opencode.json,
                           i.e. %USERPROFILE%\.config\opencode\local-voice)
    -NoRegister            do not touch opencode.json (you register the MCP server and plugin by hand)
    -SkipModels            do not download the models now (Whisper downloads itself on first use)
    -NoPath                do not add the install folder to your user PATH (the `voice` command then only
                           works from that folder)
    -Voice <name>          Kokoro voice, e.g. pf_dora (default, Brazilian Portuguese), af_heart (US English),
                           em_alex (Spanish). The speech language follows the voice. See the voice table in the README.
    -WhisperModel <name>   speech-recognition size: tiny, base, small (default), medium, large-v3
#>
param(
    [string]$ConfigPath = (Join-Path $env:USERPROFILE ".config\opencode\opencode.json"),
    [string]$InstallDir = (Join-Path (Split-Path -Parent $ConfigPath) "local-voice"),
    [switch]$NoRegister,
    [switch]$SkipModels,
    [switch]$NoPath,
    [string]$Voice = "",
    [ValidateSet("", "tiny", "base", "small", "medium", "large-v3")][string]$WhisperModel = ""
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path

function Say($m)  { Write-Host "==> $m" -ForegroundColor Cyan }
function Warn($m) { Write-Host "!!  $m" -ForegroundColor Yellow }

# ---- 1. Python 3.10 - 3.14
Say "Looking for Python (3.10 or newer)"
$py = $null
foreach ($cand in @(@("py", "-3"), @("python"))) {
    try {
        $v = & $cand[0] @($cand[1..($cand.Count - 1)] + @("-c", "import sys; print('%d.%d' % sys.version_info[:2])")) 2>$null
        if ($LASTEXITCODE -eq 0 -and $v) {
            $parts = $v.Trim().Split(".")
            if ([int]$parts[0] -eq 3 -and [int]$parts[1] -ge 10) { $py = $cand; break }
        }
    } catch { }
}
if (-not $py) { throw "Python 3.10+ not found. Install it from https://www.python.org/downloads/ (tick 'Add to PATH') and run this again." }
Say ("Python: " + (& $py[0] @($py[1..($py.Count - 1)] + @("--version"))))

# ---- 2. Copy files
Say "Installing into $InstallDir"
New-Item -ItemType Directory -Force $InstallDir | Out-Null

# Updating? Stop this install's running voice service, so the new code is the one that runs afterwards.
$port = 38217
try {
    $cfgFile = Join-Path $InstallDir "voice_config.json"
    if (Test-Path $cfgFile) { $p = (Get-Content $cfgFile -Raw | ConvertFrom-Json).port; if ($p) { $port = [int]$p } }
} catch { }
try {
    $h = Invoke-RestMethod "http://127.0.0.1:$port/health" -TimeoutSec 2
    if ($h.dir -and ((Resolve-Path $h.dir).Path.TrimEnd('\') -ieq (Resolve-Path $InstallDir).Path.TrimEnd('\'))) {
        Say "Stopping the running voice service (it starts again when you use it)"
        Invoke-RestMethod "http://127.0.0.1:$port/quit" -Method Post -Body "{}" -ContentType "application/json" -TimeoutSec 3 | Out-Null
        Start-Sleep -Seconds 2
    }
} catch { }

Copy-Item (Join-Path $Repo "src\*.py") $InstallDir -Force
Copy-Item (Join-Path $Repo "VERSION") $InstallDir -Force
Copy-Item (Join-Path $Repo "tools\opencode_config.py") $InstallDir -Force
Copy-Item (Join-Path $Repo "tools\voice.cmd") $InstallDir -Force
Copy-Item (Join-Path $Repo "tools\voice") $InstallDir -Force   # the same command for Git Bash
$pluginDst = Join-Path $InstallDir "plugin"
New-Item -ItemType Directory -Force (Join-Path $pluginDst "gui\icons") | Out-Null
Copy-Item (Join-Path $Repo "plugin\package.json") $pluginDst -Force
Copy-Item (Join-Path $Repo "plugin\gui\plugin.toml") (Join-Path $pluginDst "gui") -Force
Copy-Item (Join-Path $Repo "plugin\gui\icons\*") (Join-Path $pluginDst "gui\icons") -Force
Copy-Item (Join-Path $Repo "tools\render_plugin.py") $InstallDir -Force
Copy-Item (Join-Path $Repo "plugin\gui\init.template.js") (Join-Path $pluginDst "gui") -Force
Copy-Item (Join-Path $Repo "plugin\tui.template.ts") $pluginDst -Force

# ---- 3. Python environment and packages
$venv = Join-Path $InstallDir ".venv"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    Say "Creating the Python environment"
    & $py[0] @($py[1..($py.Count - 1)] + @("-m", "venv", $venv))
}
$vpy = Join-Path $venv "Scripts\python.exe"
Say "Installing packages (kokoro-onnx, faster-whisper, sounddevice...)"
& $vpy -m pip install --quiet --upgrade pip
& $vpy -m pip install --quiet -r (Join-Path $Repo "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Could not install the Python packages." }

# ---- 3b. Render the plugin for this machine
& $vpy (Join-Path $InstallDir "render_plugin.py") (Join-Path $pluginDst "gui\init.template.js") (Join-Path $pluginDst "gui\init.js") $InstallDir
if ($LASTEXITCODE -ne 0) { throw "Could not render the plugin." }

# The /voice slash command for the OpenCode terminal UI (the CLI): a plugin OpenCode finds in its plugins folder.
# Put there when registering, and refreshed on an update (which runs with -NoRegister) when it is already there.
$cliPlugin = Join-Path (Split-Path -Parent $ConfigPath) "plugins\local-voice\tui.ts"
if ((-not $NoRegister) -or (Test-Path $cliPlugin)) {
    & $vpy (Join-Path $InstallDir "render_plugin.py") (Join-Path $pluginDst "tui.template.ts") $cliPlugin $InstallDir
    if ($LASTEXITCODE -ne 0) { Warn "Could not install the /voice command for the OpenCode terminal (CLI)." }
}

# ---- 4. Models
if (-not $SkipModels) {
    $base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
    foreach ($f in @("kokoro-v1.0.onnx", "voices-v1.0.bin")) {
        $out = Join-Path $InstallDir $f
        if (-not (Test-Path $out)) {
            Say "Downloading $f (Kokoro voice model)"
            Invoke-WebRequest "$base/$f" -OutFile $out -UseBasicParsing
        }
    }
    $wm = if ($WhisperModel) { $WhisperModel } else { "small" }
    Say "Downloading the Whisper '$wm' speech-recognition model (first time only; 'small' is about 460 MB)"
    & $vpy -c "import sys; from faster_whisper import WhisperModel; WhisperModel(sys.argv[1], device='cpu', compute_type='int8'); print('ok')" $wm
    if ($LASTEXITCODE -ne 0) { Warn "Could not download Whisper now; it will try again on first use." }
} else {
    $missing = @("kokoro-v1.0.onnx", "voices-v1.0.bin") | Where-Object { -not (Test-Path (Join-Path $InstallDir $_)) }
    if ($missing) { Warn "Models not downloaded (-SkipModels). Put $($missing -join ' and ') in $InstallDir before using it." }
    else { Say "Models already in place (skipped the download)" }
}

# ---- 4b. Voice choices
if ($Voice -or $WhisperModel) {
    Copy-Item (Join-Path $Repo "tools\write_config.py") $InstallDir -Force
    $args2 = @((Join-Path $InstallDir "write_config.py"), $InstallDir)
    if ($Voice) { $args2 += @("--voice", $Voice) }
    if ($WhisperModel) { $args2 += @("--whisper", $WhisperModel) }
    & $vpy @args2
    if ($LASTEXITCODE -ne 0) { throw "Could not save the voice choice." }
}

# ---- 5. Register in OpenCode
if (-not $NoRegister) {
    Say "Registering the MCP server and the plugin in $ConfigPath"
    & $vpy (Join-Path $InstallDir "opencode_config.py") add $ConfigPath $InstallDir
    if ($LASTEXITCODE -eq 3) { Warn "Manual registration needed (see the snippet above)." }
    elseif ($LASTEXITCODE -ne 0) { throw "Could not register in OpenCode." }
}

# ---- 6. The `voice` command on the PATH (user PATH: no administrator needed, new terminals see it)
if (-not $NoPath) {
    try {
        . (Join-Path $Repo "tools\userpath.ps1")
        $res = Set-UserPathEntry -Dir $InstallDir -Action add
        if ($res -eq "added") { Say "Added the install folder to your user PATH: open a new terminal and type  voice status" }
    } catch {
        Warn "Could not add the install folder to your PATH ($($_.Exception.Message)). Run it from the folder instead: .\voice status"
    }
}

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "Next steps:"
Write-Host "  1. Quit and reopen OpenCode Desktop (2.6.1 or newer)."
Write-Host "  2. Under Settings > Extensions > Plugins, approve 'Local Voice' (it asks for 'process' and 'network')."
Write-Host "  3. Use the Talk / Voice buttons above the message box, or hold Right Alt to talk."
if (-not $NoPath) { Write-Host "Command line (in a NEW terminal):  voice status   |   voice server restart   |   voice replies off" }
Write-Host "To uninstall: .\uninstall.ps1"
