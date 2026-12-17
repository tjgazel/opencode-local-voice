"""Global "hold to talk" hotkey (Windows).

Hold the key (default: Right Alt) for ~0.4 s, speak and release: the transcript is pasted where the cursor is.
If another key joins in (Alt+Tab, Alt+F4...), the dictation is cancelled and the Windows shortcut works as usual.
Uses ctypes only (no extra dependencies).
"""
import ctypes
import logging
import threading
import time
from ctypes import wintypes

log = logging.getLogger("voice.hotkey")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
LLKHF_INJECTED = 0x10
KEYEVENTF_KEYUP = 0x2
VK_CONTROL, VK_V, VK_E8 = 0x11, 0x56, 0xE8

KEYS = {"lalt": 0xA4, "ralt": 0xA5, "lctrl": 0xA2, "rctrl": 0xA3, "lshift": 0xA0, "rshift": 0xA1,
        "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B, "capslock": 0x14}

LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

# ---------------------------------------------------------------- clipboard
CF_UNICODETEXT = 13
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.GetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
user32.SetClipboardData.restype = wintypes.HANDLE
user32.IsClipboardFormatAvailable.argtypes = [wintypes.UINT]
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalLock.restype = wintypes.LPVOID
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]


def _open_clipboard():
    for _ in range(20):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def get_clipboard_text():
    if not user32.IsClipboardFormatAvailable(CF_UNICODETEXT) or not _open_clipboard():
        return None
    try:
        h = user32.GetClipboardData(CF_UNICODETEXT)
        if not h:
            return None
        p = kernel32.GlobalLock(h)
        try:
            return ctypes.wstring_at(p)
        finally:
            kernel32.GlobalUnlock(h)
    finally:
        user32.CloseClipboard()


def set_clipboard_text(text):
    if not _open_clipboard():
        return False
    try:
        user32.EmptyClipboard()
        data = (text + "\0").encode("utf-16-le")
        h = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        p = kernel32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(CF_UNICODETEXT, h)
        return True
    finally:
        user32.CloseClipboard()


def _key(vk, up=False):
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP if up else 0, 0)


def paste_text(text):
    """Paste 'text' into the focused app (Ctrl+V) and put the previous clipboard text back."""
    old = get_clipboard_text()
    if not set_clipboard_text(text):
        return False
    time.sleep(0.05)
    _key(VK_CONTROL)
    _key(VK_V)
    _key(VK_V, up=True)
    _key(VK_CONTROL, up=True)
    if old is not None:
        def restore():
            time.sleep(0.6)
            set_clipboard_text(old)
        threading.Thread(target=restore, daemon=True).start()
    return True


# ---------------------------------------------------------------- global hook
class HoldToTalk:
    def __init__(self, get_cfg, on_begin, on_end, on_cancel):
        self.get_cfg = get_cfg
        self.on_begin, self.on_end, self.on_cancel = on_begin, on_end, on_cancel
        self.down = False
        self.other = False
        self.active = False
        self.timer = None
        self._proc = HOOKPROC(self._hook)  # keep a live reference
        self.hook = None

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        self.hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0)
        if not self.hook:
            log.error("could not install the global hotkey (error %s)", ctypes.get_last_error())
            return
        log.info("hold-to-talk hotkey active")
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass

    def _begin(self):
        if self.down and not self.other and not self.active:
            self.active = True
            _key(VK_E8)            # "neutral" key: stops Windows from opening the Alt menu on release
            _key(VK_E8, up=True)
            threading.Thread(target=self.on_begin, daemon=True).start()

    def _hook(self, nCode, wParam, lParam):
        try:
            cfg = self.get_cfg()
            if nCode == 0 and cfg.get("enabled", True):
                kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if not (kb.flags & LLKHF_INJECTED):
                    vk = kb.vkCode
                    # AltGr (right Alt on ABNT2/ABNT keyboards) comes with a "fake" left Ctrl (scan code 0x21D),
                    # repeated while the key is held: it is not another key pressed by the user.
                    if kb.scanCode == 0x21D:
                        return user32.CallNextHookEx(self.hook, nCode, wParam, lParam)
                    is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
                    is_up = wParam in (WM_KEYUP, WM_SYSKEYUP)
                    target = KEYS.get(str(cfg.get("key", "ralt")).lower(), 0xA5)
                    if vk == target:
                        if is_down and not self.down:
                            self.down, self.other = True, False
                            self.timer = threading.Timer(float(cfg.get("hold_ms", 400)) / 1000.0, self._begin)
                            self.timer.start()
                        elif is_up:
                            if self.timer:
                                self.timer.cancel()
                            was_active = self.active
                            self.down = self.active = False
                            if was_active:
                                threading.Thread(target=self.on_end, daemon=True).start()
                    elif is_down and self.down:
                        self.other = True
                        log.info("hotkey: another key (vk=0x%X sc=0x%X) during the wait/recording", vk, kb.scanCode)
                        if self.active:           # another key came in: cancel the dictation
                            self.active = False
                            threading.Thread(target=self.on_cancel, daemon=True).start()
                        elif self.timer:
                            self.timer.cancel()
        except Exception:
            log.exception("hook error")
        return user32.CallNextHookEx(self.hook, nCode, wParam, lParam)
