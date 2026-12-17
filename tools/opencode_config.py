"""Register or remove the 'voice' MCP server and the button plugin in the global opencode.json.

Usage:  python opencode_config.py add|remove <path-to-opencode.json> <install-folder>

- Makes a dated backup before writing.
- Only touches the two entries of this project; the rest of the file is kept.
- If the file has comments (JSONC) and cannot be read as JSON, nothing is changed and the snippet
  is printed so you can paste it by hand (exit code 3).
"""
import json
import os
import shutil
import sys
import time

MCP_NAME = "voice"


def paths(install_dir):
    if sys.platform == "win32":
        py = os.path.join(install_dir, ".venv", "Scripts", "python.exe")
    else:
        py = os.path.join(install_dir, ".venv", "bin", "python")
    mcp = os.path.join(install_dir, "voice_mcp.py")
    plugin = os.path.join(install_dir, "plugin")
    return py, mcp, plugin


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ("add", "remove"):
        print(__doc__)
        return 2
    action, path, install_dir = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
    py, mcp, plugin = paths(install_dir)

    cfg = {}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8-sig") as f:
                cfg = json.load(f)
        except Exception as e:
            print(f"Could not read {path} as JSON ({e}).")
            print("Add this yourself, in opencode.json:")
            print(json.dumps({"mcp": {"servers": {MCP_NAME: {"type": "local", "command": [py, mcp], "cwd": install_dir}}},
                              "plugins": [plugin]}, indent=2, ensure_ascii=False))
            return 3
        backup = f"{path}.bak-voice-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(path, backup)
        print(f"Backup: {backup}")
    elif action == "remove":
        print("opencode.json does not exist; nothing to remove.")
        return 0

    mcp_block = cfg.setdefault("mcp", {})
    servers = mcp_block.setdefault("servers", {}) if isinstance(mcp_block, dict) else {}
    plugins = cfg.setdefault("plugins", [])

    if action == "add":
        servers[MCP_NAME] = {"type": "local", "command": [py, mcp], "cwd": install_dir}
        if plugin not in plugins:
            plugins.append(plugin)
    else:
        servers.pop(MCP_NAME, None)
        cfg["plugins"] = [p for p in plugins if os.path.normcase(os.path.abspath(str(p))) != os.path.normcase(plugin)]
        if not cfg["plugins"]:
            cfg.pop("plugins")
        if isinstance(mcp_block, dict) and not mcp_block.get("servers"):
            mcp_block.pop("servers", None)
            if not mcp_block:
                cfg.pop("mcp", None)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(("Registered in " if action == "add" else "Removed from ") + path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
