"""Global hold-to-talk hotkey + "paste into the focused app", per operating system.

Windows: voice_hotkey_win.py (low-level keyboard hook, ctypes only).
Linux:   voice_hotkey_linux.py (X11 via pynput; Wayland sessions are not supported for the global key).
"""
import sys

if sys.platform == "win32":
    from voice_hotkey_win import HoldToTalk, paste_text  # noqa: F401
else:
    from voice_hotkey_linux import HoldToTalk, paste_text  # noqa: F401
