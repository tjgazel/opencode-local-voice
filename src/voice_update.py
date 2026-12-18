"""Updater for opencode-local-voice (standard library only).

  voice_update.py info             print the installed version
  voice_update.py check            ask GitHub for the latest release
  voice_update.py apply [vX.Y.Z]   download that release (default: the latest) and run its installer over this folder

It only talks to github.com/<REPO>, only accepts release tags named vX.Y.Z, and keeps your settings and models
(the installer is run with --no-register --skip-models). Everything it does is written to update.log.

Exit codes:  0 ok / up to date   10 a newer release exists (check)   2 nothing newer to install
             3 could not reach GitHub   4 the installer failed   5 refused (bad tag or archive)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

REPO = "tjgazel/opencode-local-voice"
BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "update.log")
TAG_RE = re.compile(r"^v\d+\.\d+\.\d+$")
MAX_ZIP = 50 * 1024 * 1024
UA = {"User-Agent": "opencode-local-voice-updater"}


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def installed_version():
    try:
        with open(os.path.join(BASE, "VERSION"), encoding="utf-8-sig") as f:
            return f.read().strip()
    except Exception:
        return "0.0.0"


def parse(v):
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)$", str(v).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def latest_tag():
    """The tag of the latest published release, or None when there is none yet. Raises on network errors."""
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={**UA, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8")).get("tag_name")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def emit(obj):
    print(json.dumps(obj))


def cmd_info():
    emit({"version": installed_version()})
    return 0


def cmd_check():
    cur = installed_version()
    try:
        tag = latest_tag()
    except Exception as e:
        log(f"check failed: {e}")
        emit({"ok": False, "current": cur, "error": str(e)})
        return 3
    newer = bool(tag and parse(tag) and parse(cur) and parse(tag) > parse(cur))
    log(f"check: installed {cur}, latest {tag}")
    emit({"ok": True, "current": cur, "latest": tag, "newer": newer})
    return 10 if newer else 0


def _download(tag, dest):
    url = f"https://github.com/{REPO}/archive/refs/tags/{tag}.zip"
    req = urllib.request.Request(url, headers=UA)
    size = 0
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            size += len(chunk)
            if size > MAX_ZIP:
                raise ValueError("archive too large")
            f.write(chunk)


def _safe_extract(zpath, folder):
    root = os.path.realpath(folder)
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            target = os.path.realpath(os.path.join(folder, info.filename))
            if target != root and not target.startswith(root + os.sep):
                raise ValueError(f"unsafe path in the archive: {info.filename}")
        z.extractall(folder)
    inner = [d for d in os.listdir(folder) if os.path.isdir(os.path.join(folder, d))]
    if len(inner) != 1:
        raise ValueError("unexpected archive layout")
    return os.path.join(folder, inner[0])


def _installer(src):
    if sys.platform == "win32":
        script = os.path.join(src, "install.ps1")
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script,
               "-InstallDir", BASE, "-NoRegister", "-SkipModels"]
        flags = 0x08000000  # CREATE_NO_WINDOW
    else:
        script = os.path.join(src, "install.sh")
        cmd = ["bash", script, "--install-dir", BASE, "--no-register", "--skip-models"]
        flags = 0
    return cmd, script, flags


def _service_port():
    try:
        with open(os.path.join(BASE, "voice_config.json"), encoding="utf-8-sig") as f:
            return int(json.load(f).get("port") or 38217)
    except Exception:
        return 38217


def _service_running():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{_service_port()}/health", timeout=2) as r:
            return json.loads(r.read().decode("utf-8")).get("ok") is True
    except Exception:
        return False


def _start_service():
    """The installer stops the voice service so the new code takes over; bring it back if it was running."""
    exe = sys.executable
    if sys.platform == "win32":
        exe = os.path.join(os.path.dirname(exe), "python.exe")   # a console python, so the output can be discarded
        flags = 0x08000000                                       # CREATE_NO_WINDOW
    else:
        flags = 0
    try:
        r = subprocess.run([exe, os.path.join(BASE, "voice_ctl.py"), "start"], cwd=BASE, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, timeout=90)
        log(f"apply: service restarted (exit {r.returncode})")
    except Exception as e:
        log(f"apply: could not restart the service: {e}")


def cmd_apply(tag=None):
    cur = installed_version()
    try:
        tag = tag or latest_tag()
    except Exception as e:
        log(f"apply: could not reach GitHub: {e}")
        return 3
    if not tag:
        log("apply: no release has been published yet")
        return 2
    if not TAG_RE.match(tag):
        log(f"apply: refused, bad tag: {tag!r}")
        return 5
    if not (parse(tag) and parse(cur) and parse(tag) > parse(cur)):
        log(f"apply: nothing newer than {cur} (asked for {tag})")
        return 2
    tmp = tempfile.mkdtemp(prefix="local-voice-update-")
    was_running = _service_running()
    try:
        log(f"apply: {cur} -> {tag}")
        zpath = os.path.join(tmp, "release.zip")
        _download(tag, zpath)
        src = _safe_extract(zpath, os.path.join(tmp, "src"))
        cmd, script, flags = _installer(src)
        if not os.path.isfile(script):
            log("apply: the release has no installer")
            return 5
        with open(LOG, "a", encoding="utf-8") as out:
            r = subprocess.run(cmd, cwd=src, stdin=subprocess.DEVNULL, stdout=out, stderr=out, creationflags=flags)
        if r.returncode != 0:
            log(f"apply: the installer failed with code {r.returncode}")
            return 4
        log(f"apply: updated to {installed_version()}")
        if was_running:
            _start_service()
        return 0
    except (urllib.error.URLError, OSError) as e:
        log(f"apply: download failed: {e}")
        return 3
    except (zipfile.BadZipFile, ValueError) as e:
        log(f"apply: refused the archive: {e}")
        return 5
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if len(argv) >= 2 and argv[1] == "info":
        return cmd_info()
    if len(argv) >= 2 and argv[1] == "check":
        return cmd_check()
    if len(argv) >= 2 and argv[1] == "apply":
        return cmd_apply(argv[2] if len(argv) > 2 else None)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
