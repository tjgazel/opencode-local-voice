"""macOS (experimental): "paste into the focused app" and the global hold-to-talk hotkey.

The hotkey uses pynput; the paste sends Cmd+V through System Events. macOS asks for permissions the first time:
  - Microphone (the Python that runs the service)
  - Accessibility and Input Monitoring (System Settings > Privacy & Security), for the global key and for pasting
The "Right Alt" key of the config is the Right Option key on a Mac.
"""
import logging
import os
import subprocess
import threading
import time

from voice_hotkey_pynput import HoldToTalk as _PynputHoldToTalk

log = logging.getLogger("voice.hotkey")

_ENV = {**os.environ, "LC_ALL": "en_US.UTF-8", "LANG": "en_US.UTF-8"}   # pbcopy/pbpaste: keep UTF-8


def HoldToTalk(get_cfg, on_begin, on_end, on_cancel):
    return _PynputHoldToTalk(get_cfg, on_begin, on_end, on_cancel)


def get_clipboard_text():
    try:
        r = subprocess.run(["pbpaste"], capture_output=True, text=True, timeout=5, env=_ENV)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def set_clipboard_text(text):
    try:
        return subprocess.run(["pbcopy"], input=text, text=True, timeout=5, env=_ENV).returncode == 0
    except Exception:
        log.exception("pbcopy failed")
        return False


def _send_cmd_v():
    script = 'tell application "System Events" to keystroke "v" using command down'
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    if r.returncode != 0:
        log.error("cannot paste (allow Accessibility for the app that runs the service): %s", r.stderr.strip())
        return False
    return True


def paste_text(text):
    """Paste 'text' into the focused app (Cmd+V) and put the previous clipboard text back."""
    old = get_clipboard_text()
    if not set_clipboard_text(text):
        return False
    time.sleep(0.08)
    ok = _send_cmd_v()
    if ok and old is not None:
        def restore():
            time.sleep(0.8)
            set_clipboard_text(old)
        threading.Thread(target=restore, daemon=True).start()
    return ok
