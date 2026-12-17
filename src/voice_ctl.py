"""Control the local voice service: start, stop, restart, change its port.

Usage: python voice_ctl.py info | start | stop | restart | set-port <port>

Standard library only. Every command prints one line of JSON. Used by the "Local Voice" settings buttons
and handy from a terminal when the service is stuck:  python voice_ctl.py restart
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE, "voice_config.json")
PID_PATH = os.path.join(BASE, "voice.pid")
DEFAULT_PORT = 38217
WIN = sys.platform == "win32"
if WIN:
    PY = os.path.join(BASE, ".venv", "Scripts", "pythonw.exe")   # windowless interpreter
else:
    PY = os.path.join(BASE, ".venv", "bin", "python")


def load_cfg():
    try:
        with open(CONFIG_PATH, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return {}


def port():
    try:
        return int(load_cfg().get("port") or DEFAULT_PORT)
    except Exception:
        return DEFAULT_PORT


def call(path, body=None, timeout=3, p=None):
    url = f"http://127.0.0.1:{p or port()}{path}"
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def mine():
    """The running service of THIS install (None if nothing answers or it is another copy)."""
    try:
        h = call("/health", timeout=2)
    except Exception:
        return None
    return h if os.path.normcase(os.path.abspath(str(h.get("dir", "")))) == os.path.normcase(BASE) else None


def port_in_use(p):
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", p))
        return False
    except OSError:
        return True
    finally:
        s.close()


def _pid_is_ours(pid):
    """Guards against a stale pid file pointing at an unrelated process."""
    try:
        if WIN:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True,
                                 text=True, timeout=10, creationflags=0x08000000).stdout.lower()
            return "python" in out
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return b"voice_service.py" in f.read()
    except Exception:
        return False


def kill_stuck():
    """Last resort for a service that no longer answers: end the process from the pid file."""
    try:
        with open(PID_PATH) as f:
            pid = int(f.read().strip())
    except Exception:
        return False
    if not _pid_is_ours(pid):
        return False
    try:
        if WIN:
            subprocess.run(["taskkill", "/PID", str(pid), "/F", "/T"], capture_output=True, timeout=15,
                           creationflags=0x08000000)
        else:
            os.kill(pid, 9)
    except Exception:
        return False
    return True


def stop():
    if mine():
        try:
            call("/quit", {}, timeout=3)
        except Exception:
            pass
        for _ in range(16):
            time.sleep(0.25)
            if not mine():
                return {"ok": True, "stopped": True}
    killed = kill_stuck()          # it did not answer, or did not quit
    for _ in range(12):
        time.sleep(0.25)
        if not mine() and not port_in_use(port()):
            return {"ok": True, "stopped": True, "killed": killed}
    return {"ok": not mine(), "stopped": not mine(), "killed": killed}


def start():
    if mine():
        return {"ok": True, "running": True, "port": port()}
    if port_in_use(port()):
        return {"ok": False, "error": f"port {port()} is used by another program; pick another port"}
    kwargs = {}
    if WIN:
        kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000   # DETACHED | NEW_PROCESS_GROUP | NO_WINDOW
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([PY, os.path.join(BASE, "voice_service.py")], cwd=BASE, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
    for _ in range(60):
        time.sleep(0.5)
        if mine():
            return {"ok": True, "running": True, "port": port()}
    return {"ok": False, "error": "the service did not start; see voice.log"}


def set_port(value):
    try:
        p = int(value)
    except Exception:
        return {"ok": False, "error": "the port must be a number"}
    if not 1024 <= p <= 65535:
        return {"ok": False, "error": "the port must be between 1024 and 65535"}
    was_running = bool(mine())
    if p != port():
        if was_running:
            stop()
        if port_in_use(p):
            if was_running:
                start()      # put the service back on its old port
            return {"ok": False, "error": f"port {p} is used by another program"}
        cfg = load_cfg()
        cfg["port"] = p
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        if was_running:
            r = start()
            return {**r, "port": p}
    return {"ok": True, "port": p}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    if cmd == "info":
        out = {"ok": True, "port": port(), "running": bool(mine())}
    elif cmd == "start":
        out = start()
    elif cmd == "stop":
        out = stop()
    elif cmd == "restart":
        stop()
        out = start()
    elif cmd == "set-port" and len(sys.argv) > 2:
        out = set_port(sys.argv[2])
    else:
        out = {"ok": False, "error": "usage: voice_ctl.py info|start|stop|restart|set-port <port>"}
    print(json.dumps(out))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
