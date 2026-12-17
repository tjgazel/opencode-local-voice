"""Global "hold to talk" hotkey through pynput, shared by Linux (X11) and macOS.

Hold the key (default: Right Alt / Right Option) for ~0.4 s, speak and release: the transcript is pasted at the cursor.
If another key joins in (Alt+Tab...), the dictation is cancelled.
"""
import logging
import threading

log = logging.getLogger("voice.hotkey")


class HoldToTalk:
    def __init__(self, get_cfg, on_begin, on_end, on_cancel, unsupported=None):
        self.get_cfg = get_cfg
        self.on_begin, self.on_end, self.on_cancel = on_begin, on_end, on_cancel
        self.unsupported = unsupported      # a reason text when this session cannot have a global hotkey
        self.down = False
        self.other = False
        self.active = False
        self.timer = None

    def start(self):
        if self.unsupported:
            log.warning("%s: the global hotkey is disabled (use the buttons or the MCP tools)", self.unsupported)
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
        log.info("hold-to-talk hotkey active")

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
