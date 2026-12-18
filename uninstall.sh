#!/usr/bin/env bash
# Uninstalls opencode-local-voice (Linux and macOS): stops the service, removes the MCP server and plugin
# from opencode.json and deletes the install folder (including the Kokoro models).
#
# Usage:  ./uninstall.sh [--install-dir DIR] [--config FILE] [--yes] [--remove-whisper-cache]
# The Whisper model stays in the Hugging Face cache (~/.cache/huggingface/hub/models--Systran--faster-whisper-small)
# because other programs may use it. --remove-whisper-cache deletes it too.
set -euo pipefail

INSTALL_DIR=""
CONFIG_PATH="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/opencode.json"
YES=0
WHISPER=0
while [ $# -gt 0 ]; do
  case "$1" in
    --install-dir) INSTALL_DIR="$2"; shift 2 ;;
    --config) CONFIG_PATH="$2"; shift 2 ;;
    --yes|-y) YES=1; shift ;;
    --remove-whisper-cache) WHISPER=1; shift ;;
    -h|--help) sed -n '2,7p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
[ -n "$INSTALL_DIR" ] || INSTALL_DIR="$(dirname "$CONFIG_PATH")/local-voice"
say() { printf '\033[36m==> %s\033[0m\n' "$*"; }

[ -d "$INSTALL_DIR" ] || { echo "Nothing installed in $INSTALL_DIR."; exit 0; }
if [ "$YES" != 1 ]; then
  read -r -p "Delete $INSTALL_DIR and remove the OpenCode registration? (y/N) " ans
  case "$ans" in y|Y|s|S) ;; *) echo "Cancelled."; exit 0 ;; esac
fi

say "Stopping the voice service"
if command -v curl >/dev/null 2>&1; then
  # only stop the service if it belongs to THIS install
  PORT=38217
  if [ -f "$INSTALL_DIR/voice_config.json" ]; then
    p="$(grep -o '"port": *[0-9]*' "$INSTALL_DIR/voice_config.json" | grep -o '[0-9]*$' || true)"
    [ -n "$p" ] && PORT="$p"
  fi
  health="$(curl -fsS --max-time 3 "http://127.0.0.1:$PORT/health" 2>/dev/null || true)"
  real="$(cd "$INSTALL_DIR" && pwd -P)"
  case "$health" in
    *"\"dir\": \"$real\""*|*"\"dir\":\"$real\""*)
      curl -fsS --max-time 3 -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:$PORT/quit" >/dev/null 2>&1 || true ;;
  esac
fi
sleep 2

VPY="$INSTALL_DIR/.venv/bin/python"
if [ -x "$VPY" ] && [ -f "$INSTALL_DIR/opencode_config.py" ]; then
  say "Removing the MCP server and the plugin from $CONFIG_PATH"
  "$VPY" "$INSTALL_DIR/opencode_config.py" remove "$CONFIG_PATH" "$INSTALL_DIR" || true
fi

# the /voice command for the OpenCode terminal: only the file install.sh wrote (it carries a marker line)
CLI_DIR="$(dirname "$CONFIG_PATH")/plugins/local-voice"
if [ -f "$CLI_DIR/tui.ts" ] && grep -qF "local-voice-cli-plugin" "$CLI_DIR/tui.ts"; then
  rm -f "$CLI_DIR/tui.ts"
  rmdir "$CLI_DIR" 2>/dev/null || true
  say "Removed the /voice command for the OpenCode terminal"
fi

# the `voice` command: our link in ~/.local/bin and the marked PATH line install.sh may have added to the shell file
BIN="$HOME/.local/bin"
if [ -L "$BIN/voice" ] && [ "$(readlink "$BIN/voice")" = "$INSTALL_DIR/voice" ]; then
  rm -f "$BIN/voice"; say "Removed $BIN/voice"
fi
MARK="# opencode-local-voice: the voice command"
for RC in "$HOME/.bashrc" "$HOME/.zshrc"; do
  if [ -f "$RC" ] && grep -qF "$MARK" "$RC"; then
    awk -v m="$MARK" '$0==m {skip=1; next} skip {skip=0; next} {print}' "$RC" > "$RC.ocv-tmp" && cat "$RC.ocv-tmp" > "$RC"
    rm -f "$RC.ocv-tmp"; say "Removed the PATH line from $RC"
  fi
done

say "Deleting $INSTALL_DIR"
rm -rf "$INSTALL_DIR"

if [ "$WHISPER" = 1 ]; then
  c="$HOME/.cache/huggingface/hub/models--Systran--faster-whisper-small"
  [ -d "$c" ] && { say "Deleting the Whisper cache"; rm -rf "$c"; }
fi
printf '\033[32mUninstalled.\033[0m Reopen OpenCode so the plugin disappears.\n'
