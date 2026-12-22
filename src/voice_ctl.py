"""Command line for the local voice service: start/stop it, spoken replies on/off, the voice, the port, updates.

The /voice slash command of the OpenCode terminal plugin and the Desktop settings buttons run this script; you can also run it
by hand: `python voice_ctl.py status`, `python voice_ctl.py server restart`, ... The commands below are written as `voice ...`:

  voice status                      one look: running, port, spoken replies, voice, version
  voice server start|stop|restart   the voice service (server status = status)
  voice server port <port>          change the service port (1024-65535)
  voice replies on|off              spoken replies (the same switch as the Voice button); `voice replies` shows it
  voice silence                     stop speaking right now (the Stop button); the replies switch stays as it is
  voice pronunciation list          your own pronunciations (the Pronunciation row in Settings)
  voice pronunciation add <word> <how it sounds>    e.g. voice pronunciation add deploy diplói
  voice pronunciation remove <word> | hear <text>
  voice voice                       the current voice
  voice voice list                  the voice ids
  voice voice set <id>              switch voice (the service must be running)
  voice plugin check                is there a newer plugin release? (exit code 10 when there is)
  voice plugin update [vX.Y.Z]      install the latest (or that) release; settings and models are kept

The older flat forms still work (start, stop, restart, set-port, info, voices, update check|apply): the settings
buttons use some of them.

Standard library only. Every command prints one line of JSON (plugin check/update print what voice_update.py prints).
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


def version():
    try:
        with open(os.path.join(BASE, "VERSION"), encoding="utf-8-sig") as f:
            return f.read().strip() or None
    except OSError:
        return None


def status():
    out = {"ok": True, "version": version(), "port": port(), "running": False}
    st = mine()
    if st:
        out.update(running=True, replies="on" if st.get("auto_speak") else "off", voice=st.get("voice"),
                   speed=st.get("speed"), speaking=bool(st.get("speaking")))
    else:
        cfg = load_cfg()
        out.update(replies="on" if cfg.get("auto_speak") else "off", voice=cfg.get("voice"), speed=cfg.get("speed"))
    return out


def replies(value):
    """Spoken replies on/off. Applies at once when the service runs, otherwise it is saved for the next start."""
    if value not in ("on", "off"):
        return {"ok": False, "error": "usage: replies on|off"}
    want = value == "on"
    if mine():
        try:
            call("/state", {"auto_speak": want}, timeout=5)
        except Exception as e:
            return {"ok": False, "error": f"the service did not answer: {e}"}
        return {"ok": True, "replies": value, "running": True}
    cfg = load_cfg()
    cfg["auto_speak"] = want
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return {"ok": True, "replies": value, "running": False, "note": "saved; it applies when the service starts"}


def silence():
    """Stop speaking right now (the Stop button); it does not change the spoken-replies switch."""
    if not mine():
        return {"ok": True, "silenced": False, "running": False}
    try:
        call("/stop", {}, timeout=5)
    except Exception as e:
        return {"ok": False, "error": f"the service did not answer: {e}"}
    return {"ok": True, "silenced": True}


def voices():
    if not mine():
        return {"ok": False, "error": "the service is not running; start it first (voice_ctl.py start)"}
    try:
        r = call("/voices", timeout=60)       # the first call loads the voice model
    except Exception as e:
        return {"ok": False, "error": f"the service did not answer: {e}"}
    return {"ok": True, "current": r.get("current"), "voices": [v["id"] for v in r.get("voices", [])]}


def voice(name=None):
    if name is None:
        return {"ok": True, "voice": (mine() or load_cfg()).get("voice")}
    if not mine():
        return {"ok": False, "error": "the service is not running; start it first (voice_ctl.py start)"}
    known = voices()
    if not known.get("ok"):
        return known
    if name not in known["voices"]:
        return {"ok": False, "error": f"unknown voice '{name}'; run: voice_ctl.py voices", "voices": known["voices"]}
    try:
        call("/state", {"voice": name}, timeout=10)      # also switches the speech and listening language
    except Exception as e:
        return {"ok": False, "error": f"the service did not answer: {e}"}
    return {"ok": True, "voice": name}


def speed(value=None):
    """Speaking speed (Kokoro accepts 0.5 to 2.0). Applies at once when the service runs, otherwise it is saved."""
    cfg = load_cfg()
    if value is None:
        return {"ok": True, "speed": (mine() or cfg).get("speed", 1.0)}
    try:
        n = round(float(str(value).replace(",", ".")), 2)
    except ValueError:
        n = 0.0
    if not 0.5 <= n <= 2.0:
        return {"ok": False, "error": "the speed must be a number from 0.5 to 2.0 (1.0 is normal)"}
    if mine():
        try:
            call("/state", {"speed": n}, timeout=5)
        except Exception as e:
            return {"ok": False, "error": f"the service did not answer: {e}"}
        return {"ok": True, "speed": n, "running": True}
    cfg["speed"] = n
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    return {"ok": True, "speed": n, "running": False, "note": "saved; it applies when the service starts"}


def pronunciation(args):
    """Your own respellings (Settings > Local Voice > Pronunciation): list | add <word> <how to say it> | remove <word> | hear <text>."""
    sub = args[0].lower() if args else "list"
    rest = args[1:]
    if not mine():
        return {"ok": False, "error": "the service is not running; start it first (/voice server start)"}
    try:
        if sub == "list":
            r = call("/pronunciations", timeout=5)
            return {"ok": True, "user": r.get("user", {}), "builtin": r.get("builtin_count", 0)}
        if sub == "add":
            if len(rest) < 2:
                return {"ok": False, "error": "usage: pronunciation add <word> <how it should sound>"}
            r = call("/pronunciations", {"set": {rest[0]: " ".join(rest[1:])}}, timeout=10)
            return {"ok": True, "user": r.get("user", {})}
        if sub in ("remove", "rm", "delete"):
            if not rest:
                return {"ok": False, "error": "usage: pronunciation remove <word>"}
            r = call("/pronunciations", {"remove": [" ".join(rest)]}, timeout=10)
            return {"ok": True, "user": r.get("user", {})}
        if sub == "hear":
            if not rest:
                return {"ok": False, "error": "usage: pronunciation hear <text to say>"}
            call("/speak", {"text": " ".join(rest)}, timeout=10)
            return {"ok": True, "spoken": " ".join(rest)}
    except Exception as e:
        return {"ok": False, "error": f"the service did not answer or refused: {e}"}
    return {"ok": False, "error": "usage: pronunciation list | add <word> <how it sounds> | remove <word> | hear <text>"}


def update(args):
    """Plugin updates: runs voice_update.py (check | apply [tag]) and passes its output and exit code through."""
    if not args or args[0] not in ("check", "apply"):
        print(json.dumps({"ok": False, "error": "usage: update check | update apply [vX.Y.Z]"}))
        return 1
    return subprocess.run([sys.executable, os.path.join(BASE, "voice_update.py")] + args).returncode


USAGE = ("usage: voice status | voice server start|stop|restart|port <n> | voice replies on|off | voice silence | voice speed [0.5-2.0] | "
         "voice pronunciation list|add <word> <how>|remove <word>|hear <text> | "
         "voice voice [list|set <id>] | voice plugin check|update [vX.Y.Z]")


def normalize(argv):
    """Grouped commands ('server start', 'plugin check', 'voice set X') -> the flat form main() runs."""
    if len(argv) >= 2 and argv[0] == "server":
        if argv[1] == "port":
            return ["set-port"] + argv[2:]
        if argv[1] in ("start", "stop", "restart"):
            return [argv[1]]
        if argv[1] == "status":
            return ["status"]
    if argv and argv[0] == "plugin":
        sub = argv[1] if len(argv) > 1 else ""
        if sub == "check":
            return ["update", "check"]
        if sub in ("update", "apply"):
            return ["update", "apply"] + argv[2:]
    if len(argv) >= 2 and argv[0] == "voice":
        if argv[1] == "list":
            return ["voices"]
        if argv[1] == "set":
            return ["voice"] + argv[2:] if len(argv) > 2 else ["voice-set-missing"]
        return argv
    return argv


def main():
    argv = normalize(sys.argv[1:])
    cmd = argv[0] if argv else "status"
    if cmd == "update":
        return update(argv[1:])
    if cmd == "voice-set-missing":
        print(json.dumps({"ok": False, "error": "usage: voice voice set <id>  (see: voice voice list)"}))
        return 1
    if cmd in ("status", "info"):
        out = status()
    elif cmd == "start":
        out = start()
    elif cmd == "stop":
        out = stop()
    elif cmd == "restart":
        stop()
        out = start()
    elif cmd == "replies":
        out = replies(argv[1].lower()) if len(argv) > 1 else {"ok": True, "replies": status()["replies"]}
    elif cmd == "voice":
        out = voice(argv[1] if len(argv) > 1 else None)
    elif cmd == "voices":
        out = voices()
    elif cmd == "speed":
        out = speed(argv[1] if len(argv) > 1 else None)
    elif cmd in ("silence", "hush"):
        out = silence()
    elif cmd in ("pronunciation", "pron"):
        out = pronunciation(argv[1:])
    elif cmd == "set-port" and len(argv) > 1:
        out = set_port(argv[1])
    else:
        out = {"ok": False, "error": USAGE}
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
