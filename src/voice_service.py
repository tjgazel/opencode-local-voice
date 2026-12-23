"""Local voice service for OpenCode (text-to-speech + speech-to-text, CPU only).

- TTS: Kokoro (ONNX)          - STT: faster-whisper (int8)
- HTTP API on 127.0.0.1:38217 only (used by the plugin buttons, the MCP server and the hotkey).
Nothing uses the GPU and nothing leaves the computer.
"""
import json
import logging
import os
import queue
import re
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import sounddevice as sd

try:                                  # more respellings, the last resort (pronunciations_pt.py, next to this file)
    from pronunciations_pt import LEARNED as PRONUNCIATIONS_PT_LEARNED
except Exception:
    PRONUNCIATIONS_PT_LEARNED = {}

BASE = os.path.dirname(os.path.abspath(__file__))
PID_PATH = os.path.join(BASE, "voice.pid")
CONFIG_PATH = os.path.join(BASE, "voice_config.json")
LOG_PATH = os.path.join(BASE, "voice.log")

DEFAULTS = {
    "port": 38217,             # local port of this service (127.0.0.1 only); change it in Settings if another program uses it
    "auto_speak": False,       # spoken replies (the on/off button)
    "language": "pt-br",       # Kokoro language: pt-br, en-us, en-gb, es, fr-fr, it, ja, cmn, hi
    "voice": "pf_dora",        # pt-br: pf_dora, pm_alex, pm_santa | en-us: af_heart, af_bella, am_adam ...
    "stt_language": "pt",      # Whisper language code (pt, en, es, ...) or null to auto-detect
    "stt_corrections": {},     # fixes applied to what you said, e.g. {"cubernetes": "kubernetes"}; whole words, any case
    "save_audio": False,       # keep the last recordings in the "audio" folder (to find out why a word was misheard)
    "vad": True,               # decide with a speech detector (Silero) when you stopped talking; False = loudness only
    "stt_prompt": "",          # hint for Whisper: words it should spell right, e.g. "deploy, commit, kubectl, OpenCode"
    "speed": 1.0,
    "input_device": None,      # part of the device name or its index; None = Windows default
    "output_device": None,
    "whisper_model": "small",
    "max_chars": 1200,         # limit of spoken text per reply
    "pronunciations": {},      # your own respellings, e.g. {"kubernetes": "cubernétis"}; see README
    # Global hold-to-talk hotkey: hold the key ~0.4 s, speak, release; the transcript is pasted in the focused app.
    # key: lalt, ralt, lctrl, rctrl, lshift, rshift, f9..f12, capslock
    "hotkey": {"enabled": True, "key": "ralt", "hold_ms": 400},
}

# Phrases that are spoken, per language (the first two letters of "language"). Falls back to English.
PHRASES = {
    "en": {"code": " (code block omitted). ", "link": " link ", "path": " path ", "dot": " dot ", "rest": " The rest is on screen."},
    "pt": {"code": " (trecho de código omitido). ", "link": " link ", "path": " caminho ", "dot": " ponto ", "rest": " O restante está na tela."},
    "es": {"code": " (bloque de código omitido). ", "link": " enlace ", "path": " ruta ", "dot": " punto ", "rest": " El resto está en pantalla."},
}

logging.basicConfig(
    filename=LOG_PATH, level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8",
)
log = logging.getLogger("voice")

_cfg_lock = threading.Lock()


def load_cfg():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8-sig") as f:   # utf-8-sig: Notepad on Windows may add a BOM
            cfg.update(json.load(f))
    except FileNotFoundError:
        pass
    except Exception as e:  # unreadable config: keep the defaults
        log.warning("unreadable config: %s", e)
    return cfg


def save_cfg(cfg):
    with _cfg_lock:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)


CFG = load_cfg()
try:
    PORT = int(CFG.get("port") or 38217)
except (TypeError, ValueError):
    PORT = 38217


def phrases():
    return PHRASES.get(str(CFG["language"])[:2].lower(), PHRASES["en"])


def resolve_device(spec, kind):
    """kind: 'input' or 'output'. Accepts an index, part of a name, or None."""
    if spec is None or spec == "":
        return None
    if isinstance(spec, int):
        return spec
    key = "max_input_channels" if kind == "input" else "max_output_channels"
    for i, d in enumerate(sd.query_devices()):
        if d[key] > 0 and str(spec).lower() in d["name"].lower():
            return i
    log.warning("device %r not found; using the default", spec)
    return None


# ---------------------------------------------------------------- text -> speech
_kokoro = None
_kokoro_lock = threading.Lock()


def get_kokoro():
    global _kokoro
    with _kokoro_lock:
        if _kokoro is None:
            from kokoro_onnx import Kokoro
            t = time.time()
            model = os.path.join(BASE, "kokoro-v1.0.int8.onnx")      # 92 MB; installs from before 0.2.1 have the 325 MB one
            if not os.path.exists(model):
                model = os.path.join(BASE, "kokoro-v1.0.onnx")
            _kokoro = Kokoro(model, os.path.join(BASE, "voices-v1.0.bin"))
            log.info("Kokoro loaded in %.1fs", time.time() - t)
        return _kokoro


# Kokoro voice-name prefix -> (Kokoro language, Whisper language)
VOICE_LANGS = {
    "a": ("en-us", "en"), "b": ("en-gb", "en"), "e": ("es", "es"), "f": ("fr-fr", "fr"),
    "h": ("hi", "hi"), "i": ("it", "it"), "j": ("ja", "ja"), "p": ("pt-br", "pt"), "z": ("cmn", "zh"),
}


def voice_language(name):
    """('pt-br', 'pt') for 'pf_dora', or None for an unknown prefix."""
    return VOICE_LANGS.get(str(name)[:1])


def list_voices():
    out = []
    for v in sorted(get_kokoro().get_voices()):
        lang = voice_language(v)
        out.append({"id": v, "language": lang[0] if lang else None, "gender": "female" if v[1:2] == "f" else "male"})
    return out


# Spoken respellings of English tech terms, so the Portuguese voice does not read them with Portuguese rules.
# They are approximations written for Kokoro's pt-br voices; add or fix terms in "pronunciations" in voice_config.json
# (your entries win, and apply to every language).
PRONUNCIATIONS_PT = {
    "deploy": "diplói", "commit": "cómiti", "push": "púchi", "pull request": "pul riquést", "merge": "mérji",
    "branch": "brénchi", "bug": "bâgui", "build": "bíldi", "backend": "béquêndi", "frontend": "fronteêndi",
    "framework": "freimuérqui", "script": "scrípti", "plugin": "pluguim", "plugins": "pluguins", "pronunciations": "pronunciéchions", "device": "deváice", "devices": "deváicis", "cache": "quéchi", "token": "tôquen",
    "prompt": "prômpti", "log": "lógui", "app": "épi", "github": "guíthâbi", "opencode": "ôupen côude",
    "claude": "clód", "api": "á pê i", "mcp": "ême cê pê", "cli": "cê éli i", "json": "jêison",
    "url": "u érre éli", "python": "páiton", "javascript": "jávascrípti", "typescript": "taipscrípti",
    "windows": "uíndous", "linux": "línucs", "readme": "ríd-mi", "whisper": "uísper", "kokoro": "cocóro",
    "change": "chêinji", "changes": "chêinjis", "changelog": "chêinjilógui",
}

# Community respellings, shipped as defaults but NOT yet checked by ear with the Kokoro pt-br voices: listen and fix
# anything that sounds off. When the same word is in more than one list, the most reliable source wins:
# tts-ptbr > dizione-ptbr > PRONUNCIATIONS_PT above (the oldest and least tested). Your own "pronunciations" in
# voice_config.json win over all of them.
# tts-ptbr (MIT, https://github.com/peterwkdev-creator/tts-ptbr), tuned by ear for Kokoro by its author:
PRONUNCIATIONS_PT_TTSPTBR = {
    "claude code": "Cláude Côude", "tokens": "tôquens", "token": "tôquen", "prompts": "prómpts", "prompt": "prómpt",
    "reels": "Ríls", "reel": "Ríl", "github": "Guít Râb", "elevenlabs": "Iléven Lébs", "skill": "squíl",
    "deploy": "diplói", "commit": "comít", "cache": "quéche", "claude.ai": "claude ponto ei ai",
    "subagentes": "súbi agentes", "subagente": "súbi agente",
}
# dizione-ptbr data/loanwords.tsv (Apache-2.0, https://github.com/SemFence/dizione-ptbr), written for that project's own
# phonemizer rules, so not tuned for Kokoro:
PRONUNCIATIONS_PT_DIZIONE = {
    "app": "épi", "apps": "épis", "byte": "báiti", "bytes": "báitis", "kilobyte": "quilobáiti",
    "kilobytes": "quilobáitis", "megabyte": "megabáiti", "megabytes": "megabáitis", "gigabyte": "gigabáiti",
    "gigabytes": "gigabáitis", "terabyte": "terabáiti", "terabytes": "terabáitis", "software": "sófituer",
    "softwares": "sófituers", "hardware": "rárduer", "download": "dãulôudi", "downloads": "dãulôudis",
    "upload": "aplôudi", "online": "onláini", "offline": "ofláini", "email": "imêiu", "emails": "imêius",
    "wifi": "uaifái", "website": "uebsáiti", "browser": "bráuzer", "login": "lóguin", "logout": "logáuti",
    "feedback": "fidibéqui", "podcast": "pódiquésti", "podcasts": "pódiquéstis", "streaming": "istrímin",
    "smartphone": "ismartifôuni", "smartphones": "ismartifôunis", "notebook": "noutibúqui", "laptop": "léptópi",
    "cloud": "cláudi", "chatbot": "chetibóti", "startup": "istartápi", "startups": "istartápis",
    "marketing": "márquetin", "designer": "dizáiner", "gamer": "guêimer", "youtube": "iutúbi", "youtuber": "iutúber",
    "google": "gúgou", "whatsapp": "uótsápi", "facebook": "feicibúqui", "twitter": "tuíter", "tiktok": "tiquitóqui",
    "netflix": "nétiflíquis", "spotify": "ispótifai", "iphone": "aifôuni", "android": "andróidi",
    "windows": "uíndous", "linux": "línuquis", "apple": "épou", "macbook": "mékibúqui", "macos": "mékôs",
    "microsoft": "maicrosófiti", "github": "guitirrábi", "freelancer": "frilâncer", "selfie": "sélfi",
    "cookie": "cúqui", "cookies": "cúquis", "pendrive": "pendráivi", "bluetooth": "blutúfi", "update": "apidêiti",
    "upgrade": "apigrêidi", "whisper": "uísper", "token": "tôuquen", "tokens": "tôuquens", "prompt": "prómpiti",
    "prompts": "prómpitis",
}


def pronunciation_table():
    table = {}
    if str(CFG["language"])[:2].lower() == "pt":
        table.update(PRONUNCIATIONS_PT_LEARNED)
        table.update(PRONUNCIATIONS_PT)
        table.update(PRONUNCIATIONS_PT_DIZIONE)
        table.update(PRONUNCIATIONS_PT_TTSPTBR)
    user = CFG.get("pronunciations")
    if isinstance(user, dict):
        table.update({str(k).lower(): str(v) for k, v in user.items()})
    return table


def apply_pronunciations(text):
    table = pronunciation_table()
    if not table:
        return text
    pattern = re.compile(r"(?<![\w])(" + "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True)) + r")(?![\w])",
                         re.I)
    return pattern.sub(lambda m: table[m.group(1).lower()], text)


CODE_FENCE = re.compile(r"```.*?```", re.S)
URL = re.compile(r"https?://\S+")
INLINE_CODE = re.compile(r"`([^`]*)`")
MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
# a dot glued to a word, with a letter on at least one side (file names, domains): spoken as "dot"/"ponto"/"punto".
# Sentence ends ("end. Next") and numbers ("1.200", "0.1.4") are left alone.
DOT_IN_NAME = re.compile(r"(?<=[^\W\d_])\.(?=\w)|(?<=\w)\.(?=[^\W\d_])")
PATHLIKE = re.compile(r"\b[A-Za-z]:\\[^\s]+|(?:[\w.-]+/){2,}[\w.-]+")


def clean_for_speech(text, max_chars):
    p = phrases()
    t = CODE_FENCE.sub(p["code"], text)
    t = MD_LINK.sub(r"\1", t)
    t = URL.sub(p["link"], t)
    t = PATHLIKE.sub(p["path"], t)
    t = INLINE_CODE.sub(r"\1", t)
    t = re.sub(r"^\s*[#>*\-+]+\s*", "", t, flags=re.M)      # markdown markers
    t = re.sub(r"^\s*\d+[.)]\s+", "", t, flags=re.M)
    t = re.sub(r"[*_~|]+", "", t)
    t = EMOJI.sub("", t)
    t = apply_pronunciations(t)
    t = DOT_IN_NAME.sub(p["dot"], t)                        # "config.json" -> "config ponto json"
    t = re.sub(r"\s*\n\s*", ". ", t)
    t = re.sub(r"\.\s*\.", ".", t)
    t = re.sub(r"\s{2,}", " ", t).strip()
    if len(t) > max_chars:
        cut = t[:max_chars]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        t = (cut[: end + 1] if end > 200 else cut) + p["rest"]
    return t


def split_sentences(t):
    parts = re.split(r"(?<=[.!?])\s+", t)
    out, buf = [], ""
    for p in parts:
        buf = (buf + " " + p).strip()
        if len(buf) >= 60:
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return out


class Speaker:
    def __init__(self):
        self.gen = 0
        self.q = queue.Queue()
        self.speaking = False
        threading.Thread(target=self._player, daemon=True).start()

    def speak(self, text):
        text = clean_for_speech(text, CFG["max_chars"])
        if not text:
            return 0
        self.stop()
        gen = self.gen
        self.speaking = True      # set now, so a caller that waits for the end does not see a gap before synthesis starts
        threading.Thread(target=self._synth, args=(gen, text), daemon=True).start()
        return len(text)

    def wait_done(self, timeout=180):
        """Block until the current speech has finished (or was stopped)."""
        t0 = time.time()
        while self.speaking and time.time() - t0 < timeout:
            time.sleep(0.05)

    def stop(self):
        self.gen += 1
        try:
            sd.stop()
        except Exception:
            pass
        while not self.q.empty():
            try:
                self.q.get_nowait()
            except queue.Empty:
                break
        self.speaking = False

    def _synth(self, gen, text):
        try:
            k = get_kokoro()
            self.speaking = True
            for s in split_sentences(text):
                if gen != self.gen:
                    return
                samples, sr = k.create(s, voice=CFG["voice"], speed=float(CFG["speed"]), lang=CFG["language"])
                if gen != self.gen:
                    return
                self.q.put((gen, samples, sr))
            self.q.put((gen, None, None))  # end marker
        except Exception as e:
            log.exception("synthesis failed: %s", e)
            self.speaking = False

    def _player(self):
        while True:
            gen, samples, sr = self.q.get()
            if gen != self.gen:
                continue
            if samples is None:
                self.speaking = False
                continue
            try:
                sd.play(samples, sr, device=resolve_device(CFG["output_device"], "output"))
                dur = len(samples) / sr
                t0 = time.time()
                while time.time() - t0 < dur + 0.3 and gen == self.gen:
                    time.sleep(0.03)
                if gen == self.gen:
                    sd.wait()
            except Exception as e:
                log.exception("playback failed: %s", e)
                self.speaking = False


SPEAKER = Speaker()

# ---------------------------------------------------------------- speech -> text
_whisper = None
_whisper_lock = threading.Lock()


def get_whisper():
    global _whisper
    with _whisper_lock:
        if _whisper is None:
            from faster_whisper import WhisperModel
            t = time.time()
            try:  # use the local cache; only download if the model is missing
                _whisper = WhisperModel(CFG["whisper_model"], device="cpu", compute_type="int8",
                                        local_files_only=True)
            except Exception:
                log.info("Whisper model '%s' not cached; downloading...", CFG["whisper_model"])
                _whisper = WhisperModel(CFG["whisper_model"], device="cpu", compute_type="int8")
            log.info("Whisper '%s' loaded in %.1fs", CFG["whisper_model"], time.time() - t)
        return _whisper


SR = 16000
_vad_model = None
_vad_failed = False


class Recorder:
    """Manual recording (button/hotkey: start/stop) or until silence (the MCP 'listen' tool)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stream = None
        self.chunks = []
        self.active = False

    def _cb(self, indata, frames, t, status):
        self.chunks.append(indata[:, 0].copy())

    def start(self):
        with self.lock:
            if self.active:
                return False
            SPEAKER.stop()  # do not record our own voice
            self.chunks = []
            self.stream = sd.InputStream(samplerate=SR, channels=1, dtype="float32",
                                         device=resolve_device(CFG["input_device"], "input"),
                                         callback=self._cb)
            self.stream.start()
            self.active = True
            return True

    def stop_audio(self):
        with self.lock:
            if not self.active:
                return np.zeros(0, dtype="float32")
            self.stream.stop()
            self.stream.close()
            self.active = False
            audio = np.concatenate(self.chunks) if self.chunks else np.zeros(0, dtype="float32")
            self.chunks = []
            return audio

    def _speaking_now(self):
        """True if the last ~0.35 s of the microphone contain speech (Silero VAD; None if it is not available)."""
        global _vad_model, _vad_failed
        if _vad_failed or not CFG.get("vad", True):
            return None
        try:
            if _vad_model is None:
                from faster_whisper.vad import get_vad_model
                _vad_model = get_vad_model()
            need, tail, n = 512 * 11, [], 0         # 11 windows of 512 samples = 0.35 s
            for c in reversed(self.chunks[-40:]):
                tail.append(c)
                n += len(c)
                if n >= need:
                    break
            if n < need:
                return False
            audio = np.concatenate(tail[::-1])[-need:].astype("float32")
            return bool(float(np.max(_vad_model(audio))) > 0.5)
        except Exception as e:
            _vad_failed = True
            log.warning("speech detector unavailable, using loudness only: %s", e)
            return None

    def level(self):
        if not self.chunks:
            return 0.0
        return float(np.sqrt(np.mean(self.chunks[-1] ** 2)))

    def until_silence(self, max_s=60, silence_s=1.3, first_s=10):
        if not self.start():
            return np.zeros(0, dtype="float32")
        t0 = time.time()
        levels = []
        for _ in range(6):                      # measure background noise for ~0.5 s
            time.sleep(0.08)
            levels.append(self.level())
        noise = max(0.003, float(np.median(levels)))
        thr = max(0.012, noise * 3.5)
        heard, last_voice = False, time.time()
        while time.time() - t0 < max_s:
            time.sleep(0.08)
            v = self._speaking_now()
            if v is None:                       # no speech detector: fall back to loudness
                v = self.level() > thr
            elif v and self.level() < 0.004:    # the detector fired on near silence: ignore it
                v = False
            if v:
                heard, last_voice = True, time.time()
            if heard and time.time() - last_voice > silence_s:
                break
            if not heard and time.time() - t0 > first_s:
                break
        audio = self.stop_audio()
        return audio if heard else np.zeros(0, dtype="float32")


REC = Recorder()


def apply_corrections(text):
    fixes = CFG.get("stt_corrections")
    if not isinstance(fixes, dict) or not fixes or not text:
        return text
    table = {str(k).lower(): str(v) for k, v in fixes.items() if str(k).strip()}
    pattern = re.compile(r"(?<![\w])(" + "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True)) + r")(?![\w])",
                         re.I)
    return pattern.sub(lambda m: table[m.group(1).lower()], text)


def save_recording(audio, text):
    """With "save_audio" on: keep the last 30 recordings (wav) in the "audio" folder, next to the log."""
    try:
        folder = os.path.join(BASE, "audio")
        os.makedirs(folder, exist_ok=True)
        name = time.strftime("%Y%m%d-%H%M%S") + ".wav"
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()
        with wave.open(os.path.join(folder, name), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm)
        log.info("saved recording %s (%.1fs): %r", name, len(audio) / SR, text[:60])
        for old in sorted(os.listdir(folder))[:-30]:
            os.remove(os.path.join(folder, old))
    except Exception:
        log.exception("could not save the recording")


def transcribe(audio):
    if audio is None or len(audio) < SR * 0.4:
        return ""
    if float(np.sqrt(np.mean(audio ** 2))) < 0.004:
        return ""
    t = time.time()
    segs, _ = get_whisper().transcribe(audio, language=CFG.get("stt_language") or None, beam_size=1,
                                       vad_filter=True, condition_on_previous_text=False,
                                       initial_prompt=(str(CFG.get("stt_prompt") or "").strip()[:400] or None))
    text = apply_corrections(" ".join(s.text.strip() for s in segs).strip())
    if CFG.get("save_audio"):
        save_recording(audio, text)
    log.info("transcribed %.1fs of audio in %.1fs: %r", len(audio) / SR, time.time() - t, text[:80])
    return text


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception:
            return {}

    def _state(self):
        return {"ok": True, "auto_speak": CFG["auto_speak"], "voice": CFG["voice"], "speed": CFG["speed"],
                "speaking": SPEAKER.speaking, "recording": REC.active,
                "hotkey": CFG.get("hotkey", {}), "dir": BASE}

    def do_GET(self):
        if self.path in ("/health", "/state"):
            return self._send(200, self._state())
        if self.path == "/voices":
            return self._send(200, {"ok": True, "current": CFG["voice"], "voices": list_voices()})
        if self.path == "/pronunciations":
            return self._send(200, self._pronunciations())
        self._send(404, {"ok": False, "error": "not found"})

    def _pronunciations(self):
        user = CFG.get("pronunciations")
        return {"ok": True, "user": user if isinstance(user, dict) else {},
                "builtin_count": len({**PRONUNCIATIONS_PT_LEARNED, **PRONUNCIATIONS_PT, **PRONUNCIATIONS_PT_DIZIONE, **PRONUNCIATIONS_PT_TTSPTBR}), "builtin_applies": str(CFG["language"])[:2].lower() == "pt"}

    def do_POST(self):
        try:
            b = self._body()
            p = self.path
            if p == "/state":
                if "speed" in b:                  # Kokoro only accepts 0.5 to 2.0
                    try:
                        sp = float(b["speed"])
                    except (TypeError, ValueError):
                        sp = 0.0
                    if not 0.5 <= sp <= 2.0:
                        return self._send(400, {"ok": False, "error": "speed must be a number from 0.5 to 2.0"})
                    b["speed"] = round(sp, 2)
                for k in ("auto_speak", "language", "voice", "stt_language", "stt_prompt", "stt_corrections", "save_audio", "vad", "speed", "input_device", "output_device"):
                    if k in b:
                        CFG[k] = b[k]
                # picking a voice also switches the speech language and the listening language (unless given)
                lang = voice_language(b["voice"]) if "voice" in b else None
                if lang and "language" not in b:
                    CFG["language"] = lang[0]
                if lang and "stt_language" not in b:
                    CFG["stt_language"] = lang[1]
                if isinstance(b.get("hotkey"), dict):
                    CFG["hotkey"] = {**CFG.get("hotkey", {}), **b["hotkey"]}
                save_cfg(CFG)
                return self._send(200, self._state())
            if p == "/pronunciations":
                # {"set": {"word": "how to say it"}, "remove": ["word"]}: your own respellings, applied at once
                user = dict(CFG.get("pronunciations") if isinstance(CFG.get("pronunciations"), dict) else {})
                for k, v in (b.get("set") or {}).items():
                    k, v = str(k).strip().lower(), str(v).strip()
                    if not k or not v or len(k) > 60 or len(v) > 100:
                        return self._send(400, {"ok": False, "error": "a word and how to say it are required"})
                    user[k] = v
                for k in (b.get("remove") or []):
                    user.pop(str(k).strip().lower(), None)
                if len(user) > 500:
                    return self._send(400, {"ok": False, "error": "too many entries"})
                CFG["pronunciations"] = user
                save_cfg(CFG)
                return self._send(200, self._pronunciations())
            if p == "/speak":
                n = SPEAKER.speak(str(b.get("text", "")))
                if b.get("wait") and n:
                    SPEAKER.wait_done()
                return self._send(200, {"ok": True, "chars": n})
            if p == "/stop":
                SPEAKER.stop()
                return self._send(200, {"ok": True})
            if p == "/listen/start":
                return self._send(200, {"ok": REC.start()})
            if p == "/listen/stop":
                text = transcribe(REC.stop_audio())
                return self._send(200, {"ok": True, "text": text})
            if p == "/listen":  # until silence (used by the MCP 'listen' tool)
                if b.get("after_speech"):          # do not record while the voice is still talking (it would hear itself)
                    SPEAKER.wait_done()
                    time.sleep(0.25)
                kw = {k: float(b[k]) for k in ("silence_s", "first_s") if b.get(k) is not None}
                audio = REC.until_silence(max_s=float(b.get("max_s", 60)), **kw)
                return self._send(200, {"ok": True, "text": transcribe(audio)})
            if p == "/quit":
                self._send(200, {"ok": True})
                threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
                return
            self._send(404, {"ok": False, "error": "not found"})
        except Exception as e:
            log.exception("error in %s", self.path)
            self._send(500, {"ok": False, "error": str(e)})


def beep(freq, ms=90):
    try:
        t = np.linspace(0, ms / 1000, int(44100 * ms / 1000), endpoint=False)
        tone = (0.18 * np.sin(2 * np.pi * freq * t) * np.hanning(len(t))).astype("float32")
        sd.play(tone, 44100, device=resolve_device(CFG["output_device"], "output"))
    except Exception:
        pass


def start_hotkey():
    try:
        import voice_hotkey

        def on_begin():
            try:
                ok = REC.start()
                log.info("hotkey: recording started (%s)", ok)
                if ok:
                    beep(880)
            except Exception:
                log.exception("hotkey: could not start recording")

        def on_end():
            try:
                beep(600)
                audio = REC.stop_audio()
                log.info("hotkey: recording ended (%.1fs of audio)", len(audio) / SR)
                text = transcribe(audio)
                if text:
                    ok = voice_hotkey.paste_text(text)
                    log.info("hotkey: text pasted=%s", ok)
                else:
                    log.info("hotkey: nothing was heard")
            except Exception:
                log.exception("hotkey: transcription/paste failed")

        def on_cancel():
            REC.stop_audio()
            log.info("hotkey: cancelled (another key was pressed)")

        hk = voice_hotkey.HoldToTalk(lambda: CFG.get("hotkey", {}), on_begin, on_end, on_cancel)
        hk.start()
    except Exception:
        log.exception("global hotkey unavailable")


def warmup():
    try:
        get_kokoro()
        get_whisper()
    except Exception:
        log.exception("model preload failed")


class SingleInstanceServer(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets several processes bind the same port; refuse that so only one service runs.
    allow_reuse_address = False
    daemon_threads = True


def main():
    srv = SingleInstanceServer(("127.0.0.1", PORT), Handler)
    log.info("voice service up on 127.0.0.1:%d (pid %d)", PORT, os.getpid())
    try:
        with open(PID_PATH, "w") as f:      # lets voice_ctl.py end a stuck service
            f.write(str(os.getpid()))
    except OSError:
        pass
    threading.Thread(target=warmup, daemon=True).start()
    start_hotkey()
    srv.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        log.error("could not open port %d: %s", PORT, e)
        sys.exit(1)
