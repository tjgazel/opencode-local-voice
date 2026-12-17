"""Write the voice choices into <install-folder>/voice_config.json (merging with what is already there).

Usage: python write_config.py <install-folder> [--voice pf_dora] [--whisper small]
The Kokoro language and the Whisper language are derived from the voice name (first letter):
a=en-us b=en-gb e=es f=fr-fr h=hi i=it j=ja p=pt-br z=cmn.
"""
import argparse
import json
import os
import sys

VOICE_LANGS = {
    "a": ("en-us", "en"), "b": ("en-gb", "en"), "e": ("es", "es"), "f": ("fr-fr", "fr"),
    "h": ("hi", "hi"), "i": ("it", "it"), "j": ("ja", "ja"), "p": ("pt-br", "pt"), "z": ("cmn", "zh"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("install_dir")
    ap.add_argument("--voice")
    ap.add_argument("--whisper")
    a = ap.parse_args()
    if not a.voice and not a.whisper:
        return 0
    path = os.path.join(a.install_dir, "voice_config.json")
    cfg = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as f:
            cfg = json.load(f)
    if a.voice:
        lang = VOICE_LANGS.get(a.voice[:1])
        if not lang or "_" not in a.voice:
            print(f"Unknown voice '{a.voice}'. Voice names look like pf_dora, af_heart, em_alex (see README).", file=sys.stderr)
            return 2
        cfg["voice"], cfg["language"], cfg["stt_language"] = a.voice, lang[0], lang[1]
    if a.whisper:
        cfg["whisper_model"] = a.whisper
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"Saved {path}: " + ", ".join(f"{k}={v}" for k, v in cfg.items() if k in ("voice", "language", "stt_language", "whisper_model")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
