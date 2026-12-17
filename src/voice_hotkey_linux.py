"""Linux: "paste into the focused app" and the global hold-to-talk hotkey (X11).

Needs (install with your package manager):
  - X11 session: xdotool and xclip (or xsel)
  - Python package pynput (installed by install.sh)
Wayland: a global key listener is not possible for native Wayland windows, so the hotkey is disabled there
(the buttons and the MCP tools still work). Pasting on Wayland uses wl-clipboard + wtype when they exist.
"""
import logging
import os
import shutil
import subprocess
import threading
import time

from voice_hotkey_pynput import HoldToTalk as _PynputHoldToTalk

log = logging.getLogger("voice.hotkey")

WAYLAND = os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or (
    bool(os.environ.get("WAYLAND_DISPLAY")) and not os.environ.get("DISPLAY"))


def HoldToTalk(get_cfg, on_begin, on_end, on_cancel):
    return _PynputHoldToTalk(get_cfg, on_begin, on_end, on_cancel,
                             unsupported="Wayland session" if WAYLAND else None)


def _run(cmd, text=None, timeout=5):
    return subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=timeout)


def get_clipboard_text():
    cmds = []
    if WAYLAND and shutil.which("wl-paste"):
        cmds.append(["wl-paste", "--no-newline"])
    if shutil.which("xclip"):
        cmds.append(["xclip", "-selection", "clipboard", "-o"])
    if shutil.which("xsel"):
        cmds.append(["xsel", "--clipboard", "--output"])
    for c in cmds:
        try:
            r = _run(c)
            if r.returncode == 0:
                return r.stdout
        except Exception:
            continue
    return None


def set_clipboard_text(text):
    cmds = []
    if WAYLAND and shutil.which("wl-copy"):
        cmds.append(["wl-copy"])
    if shutil.which("xclip"):
        cmds.append(["xclip", "-selection", "clipboard"])
    if shutil.which("xsel"):
        cmds.append(["xsel", "--clipboard", "--input"])
    for c in cmds:
        try:
            if _run(c, text=text).returncode == 0:
                return True
        except Exception:
            continue
    log.error("no clipboard tool found (install xclip or xsel; wl-clipboard on Wayland)")
    return False


def _send_ctrl_v():
    if WAYLAND and shutil.which("wtype"):
        _run(["wtype", "-M", "ctrl", "v", "-m", "ctrl"])
        return True
    if shutil.which("xdotool"):
        _run(["xdotool", "key", "--clearmodifiers", "ctrl+v"])
        return True
    log.error("cannot paste: install xdotool (X11) or wtype (Wayland)")
    return False


def paste_text(text):
    """Paste 'text' into the focused app (Ctrl+V) and put the previous clipboard text back."""
    old = get_clipboard_text()
    if not set_clipboard_text(text):
        return False
    time.sleep(0.08)
    ok = _send_ctrl_v()
    if ok and old is not None:
        def restore():
            time.sleep(0.8)
            set_clipboard_text(old)
        threading.Thread(target=restore, daemon=True).start()
    return ok
