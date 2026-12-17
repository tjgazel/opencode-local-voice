"""Render plugin/gui/init.js from init.template.js for this machine.

Usage: python render_plugin.py <template> <output> <install-folder>
Fills in the install folder, the interpreter that starts the service and the service script,
as proper JavaScript string literals (works for Windows and Linux paths).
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
    service = os.path.join(install_dir, "voice_service.py")

    with open(template, encoding="utf-8") as f:
        text = f.read()
    text = (text.replace("__VOICE_DIR__", json.dumps(install_dir))
                .replace("__VOICE_PYTHON__", json.dumps(python))
                .replace("__VOICE_SERVICE__", json.dumps(service)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(f"Rendered {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
