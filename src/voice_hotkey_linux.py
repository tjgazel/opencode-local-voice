"""Global "hold to talk" hotkey for Linux (X11).

Hold the key (default: Right Alt / AltGr) for ~0.4 s, speak and release: the transcript is pasted at the cursor.
If another key joins in (Alt+Tab...), the dictation is cancelled.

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

log = logging.getLogger("voice.hotkey")

WAYLAND = os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or (
    bool(os.environ.get("WAYLAND_DISPLAY")) and not os.environ.get("DISPLAY"))


def _run(cmd, text=None, timeout=5):
    return subprocess.run(cmd, input=text, capture_output=True, text=True, timeout=timeout)


# ---------------------------------------------------------------- clipboard + paste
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


# ---------------------------------------------------------------- global hotkey (X11, pynput)
class HoldToTalk:
    def __init__(self, get_cfg, on_begin, on_end, on_cancel):
        self.get_cfg = get_cfg
        self.on_begin, self.on_end, self.on_cancel = on_begin, on_end, on_cancel
        self.down = False
        self.other = False
        self.active = False
        self.timer = None

    def start(self):
        if WAYLAND:
            log.warning("Wayland session: the global hotkey is disabled (use the buttons or the MCP tools)")
            return
        try:
            from pynput import keyboard
        except Exception as e:
            log.warning("pynput is not available (%s); the global hotkey is disabled", e)
            return
        self._kb = keyboard
        self.listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self.listener.daemon = True
        self.listener.start()
        log.info("hold-to-talk hotkey active (X11)")

    def _targets(self):
        k = self._kb.Key
        key = str(self.get_cfg().get("key", "ralt")).lower()
        names = {
            "lalt": ["alt_l", "alt"], "ralt": ["alt_gr", "alt_r"], "lctrl": ["ctrl_l"], "rctrl": ["ctrl_r"],
            "lshift": ["shift_l"], "rshift": ["shift_r"], "f9": ["f9"], "f10": ["f10"], "f11": ["f11"],
            "f12": ["f12"], "capslock": ["caps_lock"],
        }.get(key, ["alt_gr", "alt_r"])
        return {getattr(k, n) for n in names if hasattr(k, n)}

    def _begin(self):
        if self.down and not self.other and not self.active:
            self.active = True
            threading.Thread(target=self.on_begin, daemon=True).start()

    def _press(self, key):
        try:
            cfg = self.get_cfg()
            if not cfg.get("enabled", True):
                return
            if key in self._targets():
                if not self.down:
                    self.down, self.other = True, False
                    self.timer = threading.Timer(float(cfg.get("hold_ms", 400)) / 1000.0, self._begin)
                    self.timer.start()
            elif self.down:
                self.other = True
                if self.active:
                    self.active = False
                    threading.Thread(target=self.on_cancel, daemon=True).start()
                elif self.timer:
                    self.timer.cancel()
        except Exception:
            log.exception("hotkey press error")

    def _release(self, key):
        try:
            if key in self._targets() and self.down:
                if self.timer:
                    self.timer.cancel()
                was_active = self.active
                self.down = self.active = False
                if was_active:
                    threading.Thread(target=self.on_end, daemon=True).start()
        except Exception:
            log.exception("hotkey release error")
