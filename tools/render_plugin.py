"""Render plugin/gui/init.js from init.template.js for this machine.

Usage: python render_plugin.py <template> <output> <install-folder>
Fills in the install folder, the interpreter that starts the service, the control script (voice_ctl.py), the updater
(voice_update.py) and the installed version (the VERSION file), as proper JavaScript string literals (works for
Windows and Linux paths).
"""
import json
import os
import sys


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    template, out, install_dir = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    if sys.platform == "win32":
        python = os.path.join(install_dir, ".venv", "Scripts", "pythonw.exe")  # windowless
    else:
        python = os.path.join(install_dir, ".venv", "bin", "python")
    ctl = os.path.join(install_dir, "voice_ctl.py")
    updater = os.path.join(install_dir, "voice_update.py")
    try:
        with open(os.path.join(install_dir, "VERSION"), encoding="utf-8-sig") as f:
            version = f.read().strip() or "0.0.0"
    except OSError:
        version = "0.0.0"

    with open(template, encoding="utf-8") as f:
        text = f.read()
    text = (text.replace("__VOICE_DIR__", json.dumps(install_dir))
                .replace("__VOICE_PYTHON__", json.dumps(python))
                .replace("__VOICE_CTL__", json.dumps(ctl))
                .replace("__VOICE_UPDATER__", json.dumps(updater))
                .replace("__VOICE_VERSION__", json.dumps(version)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Rendered {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
