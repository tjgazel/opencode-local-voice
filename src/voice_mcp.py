"""MCP server (stdio) for voice: tools 'speak', 'listen' and 'voice_state'.

Talks to the local service (voice_service.py) and starts it, windowless, when it is not running yet.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

from mcp.server.fastmcp import FastMCP

BASE = os.path.dirname(os.path.abspath(__file__))


def _url():
    """The service address; the port comes from voice_config.json (default 38217), read on every call."""
    port = 38217
    try:
        with open(os.path.join(BASE, "voice_config.json"), encoding="utf-8-sig") as f:
            port = int(json.load(f).get("port") or 38217)
    except Exception:
        pass
    return f"http://127.0.0.1:{port}"

if sys.platform == "win32":
    PYW = os.path.join(BASE, ".venv", "Scripts", "pythonw.exe")   # windowless interpreter
else:
    PYW = os.path.join(BASE, ".venv", "bin", "python")

mcp = FastMCP("voice")


def _call(path, body=None, timeout=15):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(_url() + path, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _ensure_service():
    try:
        _call("/health", timeout=2)
        return
    except Exception:
        pass
    kwargs = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED | NEW_PROCESS_GROUP | NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([PYW, os.path.join(BASE, "voice_service.py")], cwd=BASE,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
    for _ in range(40):
        time.sleep(0.5)
        try:
            _call("/health", timeout=2)
            return
        except Exception:
            continue
    raise RuntimeError("the voice service did not start (see voice.log in the install folder)")


@mcp.tool()
def speak(text: str) -> str:
    """Speak the text aloud in a natural voice. Use it to give the user a short spoken answer or summary.
    Do not pass code or long lists."""
    _ensure_service()
    r = _call("/speak", {"text": text})
    return f"speaking ({r.get('chars', 0)} characters)"


@mcp.tool()
def listen(max_seconds: int = 60) -> str:
    """Listen to the microphone until the user stops talking and return what they said, transcribed.
    Returns an empty result if nobody spoke. Use it to talk with the user by voice."""
    _ensure_service()
    r = _call("/listen", {"max_s": max_seconds}, timeout=max_seconds + 60)
    return r.get("text", "") or "(nothing was said)"


@mcp.tool()
def voice_state() -> str:
    """Tell whether spoken replies are turned ON (on = the user wants to hear the replies)."""
    _ensure_service()
    s = _call("/state")
    return "spoken replies are ON" if s.get("auto_speak") else "spoken replies are OFF"


if __name__ == "__main__":
    import threading

    def _warm():
        try:
            _ensure_service()   # start the service as soon as the client starts this MCP server (hotkey ready)
        except Exception:
            pass

    threading.Thread(target=_warm, daemon=True).start()
    mcp.run()
