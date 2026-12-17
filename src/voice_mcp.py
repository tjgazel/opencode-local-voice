"""MCP server (stdio) for voice: tools 'speak', 'listen' and 'voice_state'.

Talks to the local service (voice_service.py) and starts it, windowless, when it is not running yet.

It speaks the MCP protocol (JSON-RPC, one message per line) with the standard library only. The official `mcp`
package would add ~40 MB to every instance, and the client starts one of these per open session.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
SUPPORTED = ("2025-06-18", "2025-03-26", "2024-11-05")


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


# ---- the tools

def speak(text: str) -> str:
    _ensure_service()
    r = _call("/speak", {"text": text})
    return f"speaking ({r.get('chars', 0)} characters)"


def listen(max_seconds: int = 60) -> str:
    _ensure_service()
    max_seconds = int(max_seconds)
    r = _call("/listen", {"max_s": max_seconds}, timeout=max_seconds + 60)
    return r.get("text", "") or "(nothing was said)"


def voice_state() -> str:
    _ensure_service()
    s = _call("/state")
    return "spoken replies are ON" if s.get("auto_speak") else "spoken replies are OFF"


TOOLS = {
    "speak": {
        "fn": speak,
        "description": "Speak the text aloud in a natural voice. Use it to give the user a short spoken answer or "
                       "summary. Do not pass code or long lists.",
        "schema": {"type": "object", "properties": {"text": {"type": "string", "title": "Text"}},
                   "required": ["text"]},
    },
    "listen": {
        "fn": listen,
        "description": "Listen to the microphone until the user stops talking and return what they said, "
                       "transcribed. Returns an empty result if nobody spoke. Use it to talk with the user by voice.",
        "schema": {"type": "object",
                   "properties": {"max_seconds": {"type": "integer", "title": "Max Seconds", "default": 60}}},
    },
    "voice_state": {
        "fn": voice_state,
        "description": "Tell whether spoken replies are turned ON (on = the user wants to hear the replies).",
        "schema": {"type": "object", "properties": {}},
    },
}

# ---- the protocol

_out_lock = threading.Lock()


def _send(msg):
    line = json.dumps(msg, ensure_ascii=False, separators=(",", ":"))
    with _out_lock:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()


def _reply(rid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": rid}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    _send(msg)


def _run_tool(rid, params):
    name = params.get("name")
    tool = TOOLS.get(name)
    if tool is None:
        _reply(rid, {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True})
        return
    try:
        text = tool["fn"](**(params.get("arguments") or {}))
        _reply(rid, {"content": [{"type": "text", "text": str(text)}], "isError": False})
    except Exception as e:
        _reply(rid, {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True})


def _handle(msg):
    method, rid = msg.get("method"), msg.get("id")
    if rid is None:                      # a notification: nothing to answer
        return
    params = msg.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        _reply(rid, {"protocolVersion": asked if asked in SUPPORTED else SUPPORTED[0],
                     "capabilities": {"tools": {"listChanged": False}},
                     "serverInfo": {"name": "voice", "version": "0.1.0"}})
    elif method == "ping":
        _reply(rid, {})
    elif method == "tools/list":
        _reply(rid, {"tools": [{"name": n, "description": t["description"], "inputSchema": t["schema"]}
                               for n, t in TOOLS.items()]})
    elif method == "tools/call":
        # on its own thread: 'listen' can take a minute and must not block 'ping' or other calls
        threading.Thread(target=_run_tool, args=(rid, params), daemon=True).start()
    else:
        _reply(rid, error={"code": -32601, "message": f"Method not found: {method}"})


def main():
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8", newline="\n")
        except Exception:
            pass

    def _warm():
        try:
            _ensure_service()   # start the service as soon as the client starts this MCP server (hotkey ready)
        except Exception:
            pass

    threading.Thread(target=_warm, daemon=True).start()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            _reply(None, error={"code": -32700, "message": "Parse error"})
            continue
        if isinstance(msg, dict):
            _handle(msg)


if __name__ == "__main__":
    main()
