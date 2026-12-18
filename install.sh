#!/usr/bin/env bash
# Installer for opencode-local-voice (Linux, and macOS in experimental form).
#
# Usage:  ./install.sh [--install-dir DIR] [--config FILE] [--no-register] [--skip-models]
#   --config FILE       opencode.json to change (default: ${XDG_CONFIG_HOME:-~/.config}/opencode/opencode.json)
#   --install-dir DIR   where to install (default: a "local-voice" folder next to opencode.json,
#                       i.e. ~/.config/opencode/local-voice)
#   --no-register       do not touch opencode.json (register the MCP server and plugin by hand)
#   --skip-models       do not download the models now (Whisper downloads itself on first use)
#   --voice NAME        Kokoro voice, e.g. pf_dora (default, Brazilian Portuguese), af_heart (US English), em_alex (Spanish).
#                       The speech language follows the voice. See the voice table in the README.
#   --whisper NAME      speech-recognition size: tiny, base, small (default), medium, large-v3
#   --no-path           do not put the `voice` command on your PATH (it then only runs from the install folder)
set -euo pipefail

INSTALL_DIR=""
CONFIG_PATH="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json"
REGISTER=1
MODELS=1
VOICE=""
WHISPER=""
PATHCMD=1
while [ $# -gt 0 ]; do
  case "$1" in
    --voice) VOICE="$2"; shift 2 ;;
    --whisper) WHISPER="$2"; shift 2 ;;
    --install-dir) INSTALL_DIR="$2"; shift 2 ;;
    --config) CONFIG_PATH="$2"; shift 2 ;;
    --no-register) REGISTER=0; shift ;;
    --skip-models) MODELS=0; shift ;;
    --no-path) PATHCMD=0; shift ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

[ -n "$INSTALL_DIR" ] || INSTALL_DIR="$(dirname "$CONFIG_PATH")/local-voice"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
say()  { printf '\033[36m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[33m!!  %s\033[0m\n' "$*"; }
die()  { printf '\033[31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

# ---- 1. Python 3.10+
say "Looking for Python (3.10 or newer)"
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
OS="$(uname -s)"
[ -n "$PY" ] || die "Python 3.10+ not found. Install it ('sudo apt install python3 python3-venv' on Debian/Ubuntu, 'brew install python' on macOS) and run this again."
say "Python: $($PY --version)"
"$PY" -c 'import venv, ensurepip' 2>/dev/null || die "The Python 'venv' module is missing. On Debian/Ubuntu: sudo apt install python3-venv"

# ---- 2. System libraries (only checked, never installed for you)
SESSION="${XDG_SESSION_TYPE:-unknown}"
if [ "$OS" = "Darwin" ]; then
  warn "macOS support is experimental. On first use macOS will ask for permissions:"
  warn "  Microphone, and (System Settings > Privacy & Security) Accessibility + Input Monitoring for the hold-to-talk key and pasting."
  warn "  The 'Right Alt' key of the config is the Right Option key."
else
  if ! ldconfig -p 2>/dev/null | grep -q libportaudio; then
    warn "PortAudio was not found (needed for the microphone and speakers)."
    warn "  Debian/Ubuntu: sudo apt install libportaudio2     Fedora: sudo dnf install portaudio     Arch: sudo pacman -S portaudio"
  fi
fi
if [ "$OS" = "Darwin" ]; then
  :
elif [ "$SESSION" = "wayland" ]; then
  warn "Wayland session: the global hold-to-talk hotkey is not available (buttons and MCP tools still work)."
  command -v wl-copy >/dev/null 2>&1 && command -v wtype >/dev/null 2>&1 || warn "  For pasting on Wayland: sudo apt install wl-clipboard wtype"
else
  for t in xdotool xclip; do
    command -v "$t" >/dev/null 2>&1 || warn "'$t' not found (needed to paste with the hotkey): sudo apt install xdotool xclip"
  done
fi

# ---- 3. Copy files
say "Installing into $INSTALL_DIR"
mkdir -p "$INSTALL_DIR/plugin/gui/icons"

# Updating? Stop this install's running voice service, so the new code is the one that runs afterwards.
PORT=38217
if [ -f "$INSTALL_DIR/voice_config.json" ]; then
  p="$(grep -o '"port": *[0-9]*' "$INSTALL_DIR/voice_config.json" | grep -o '[0-9]*$' || true)"
  [ -n "$p" ] && PORT="$p"
fi
if command -v curl >/dev/null 2>&1; then
  health="$(curl -fsS --max-time 2 "http://127.0.0.1:$PORT/health" 2>/dev/null || true)"
  real="$(cd "$INSTALL_DIR" && pwd -P)"
  case "$health" in
    *"\"dir\": \"$real\""*|*"\"dir\":\"$real\""*)
      say "Stopping the running voice service (it starts again when you use it)"
      curl -fsS --max-time 3 -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:$PORT/quit" >/dev/null 2>&1 || true
      sleep 2 ;;
  esac
fi
cp "$REPO"/src/*.py "$INSTALL_DIR/"
cp "$REPO/VERSION" "$INSTALL_DIR/"
cp "$REPO/tools/opencode_config.py" "$REPO/tools/render_plugin.py" "$INSTALL_DIR/"
cp "$REPO/tools/voice" "$INSTALL_DIR/voice" && chmod +x "$INSTALL_DIR/voice"
cp "$REPO/plugin/package.json" "$INSTALL_DIR/plugin/"
cp "$REPO/plugin/gui/plugin.toml" "$REPO/plugin/gui/init.template.js" "$INSTALL_DIR/plugin/gui/"
cp "$REPO/plugin/tui.template.ts" "$INSTALL_DIR/plugin/"
cp "$REPO"/plugin/gui/icons/* "$INSTALL_DIR/plugin/gui/icons/"

# ---- 4. Python environment and packages
if [ ! -x "$INSTALL_DIR/.venv/bin/python" ]; then
  say "Creating the Python environment"
  "$PY" -m venv "$INSTALL_DIR/.venv"
fi
VPY="$INSTALL_DIR/.venv/bin/python"
say "Installing packages (kokoro-onnx, faster-whisper, sounddevice...)"
"$VPY" -m pip install --quiet --upgrade pip
"$VPY" -m pip install --quiet -r "$REPO/requirements.txt"

# ---- 5. Render the plugin for this machine
"$VPY" "$INSTALL_DIR/render_plugin.py" "$INSTALL_DIR/plugin/gui/init.template.js" "$INSTALL_DIR/plugin/gui/init.js" "$INSTALL_DIR"

# The /voice slash command for the OpenCode terminal UI (the CLI): a plugin OpenCode finds in its plugins folder.
# Put there when registering, and refreshed on an update (which runs with --no-register) when it is already there.
CLI_PLUGIN="$(dirname "$CONFIG_PATH")/plugins/local-voice/tui.ts"
if [ "$REGISTER" = 1 ] || [ -f "$CLI_PLUGIN" ]; then
  "$VPY" "$INSTALL_DIR/render_plugin.py" "$INSTALL_DIR/plugin/tui.template.ts" "$CLI_PLUGIN" "$INSTALL_DIR" \
    || warn "Could not install the /voice command for the OpenCode terminal (CLI)."
fi

# ---- 6. Models
if [ "$MODELS" = 1 ]; then
  BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
  for f in kokoro-v1.0.onnx voices-v1.0.bin; do
    if [ ! -f "$INSTALL_DIR/$f" ]; then
      say "Downloading $f (Kokoro voice model)"
      if command -v curl >/dev/null 2>&1; then curl -fL --progress-bar -o "$INSTALL_DIR/$f" "$BASE_URL/$f"
      elif command -v wget >/dev/null 2>&1; then wget -q --show-progress -O "$INSTALL_DIR/$f" "$BASE_URL/$f"
      else die "Neither curl nor wget found."; fi
    fi
  done
  WM="${WHISPER:-small}"
  say "Downloading the Whisper '$WM' speech-recognition model (first time only; 'small' is about 460 MB)"
  "$VPY" -c "import sys; from faster_whisper import WhisperModel; WhisperModel(sys.argv[1], device='cpu', compute_type='int8'); print('ok')" "$WM" \
    || warn "Could not download Whisper now; it will try again on first use."
else
  if [ -f "$INSTALL_DIR/kokoro-v1.0.onnx" ] && [ -f "$INSTALL_DIR/voices-v1.0.bin" ]; then
    say "Models already in place (skipped the download)"
  else
    warn "Models not downloaded (--skip-models). Put kokoro-v1.0.onnx and voices-v1.0.bin in $INSTALL_DIR before using it."
  fi
fi

# ---- 6b. Voice choices
if [ -n "$VOICE" ] || [ -n "$WHISPER" ]; then
  cp "$REPO/tools/write_config.py" "$INSTALL_DIR/"
  args=("$INSTALL_DIR/write_config.py" "$INSTALL_DIR")
  [ -n "$VOICE" ] && args+=(--voice "$VOICE")
  [ -n "$WHISPER" ] && args+=(--whisper "$WHISPER")
  "$VPY" "${args[@]}" || die "Could not save the voice choice."
fi

# ---- 7. Register in OpenCode
if [ "$REGISTER" = 1 ]; then
  say "Registering the MCP server and the plugin in $CONFIG_PATH"
  set +e
  "$VPY" "$INSTALL_DIR/opencode_config.py" add "$CONFIG_PATH" "$INSTALL_DIR"
  rc=$?
  set -e
  if [ $rc -eq 3 ]; then warn "Manual registration needed (see the snippet above)."
  elif [ $rc -ne 0 ]; then die "Could not register in OpenCode."; fi
fi

# ---- 8. The `voice` command on the PATH: a link in ~/.local/bin (and, if that folder is not on the PATH yet,
#         one marked line in your shell's startup file)
VOICE_LINKED=0
if [ "$PATHCMD" = 1 ]; then
  BIN="$HOME/.local/bin"
  mkdir -p "$BIN"
  if [ ! -e "$BIN/voice" ] && [ ! -L "$BIN/voice" ]; then
    ln -s "$INSTALL_DIR/voice" "$BIN/voice" && VOICE_LINKED=1
  elif [ -L "$BIN/voice" ] && [ "$(readlink "$BIN/voice")" = "$INSTALL_DIR/voice" ]; then
    VOICE_LINKED=1                      # ours already (a reinstall or an update)
  else
    warn "$BIN/voice already exists and is not ours; left alone. Use $INSTALL_DIR/voice instead."
  fi
  if [ "$VOICE_LINKED" = 1 ]; then
    case ":$PATH:" in
      *":$BIN:"*) ;;
      *)
        RC="$HOME/.bashrc"
        case "${SHELL:-}" in */zsh) RC="$HOME/.zshrc" ;; esac
        MARK="# opencode-local-voice: the voice command"
        if ! grep -qF "$MARK" "$RC" 2>/dev/null; then
          printf '\n%s\nexport PATH="$HOME/.local/bin:$PATH"\n' "$MARK" >> "$RC"
          say "Added ~/.local/bin to your PATH in $RC"
        fi ;;
    esac
    say "The voice command is ready: open a new terminal and type  voice status"
  fi
fi

echo
printf '\033[32mDone.\033[0m\n'
echo "Next steps:"
echo "  1. Quit and reopen OpenCode (Desktop 2.6.1 or newer)."
echo "  2. In OpenCode Desktop: Settings > Extensions > Plugins, approve 'Local Voice' (it asks for 'process' and 'network')."
echo "  3. Use the Talk / Voice buttons above the message box, or hold Right Alt to talk (Linux: X11 only; macOS: Right Option)."
[ "$VOICE_LINKED" = 1 ] && echo "Command line (in a NEW terminal):  voice status   |   voice server restart   |   voice replies off"
echo "To uninstall: ./uninstall.sh"
