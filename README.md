# opencode-local-voice

![Os botões Talk e Voice acima da caixa de mensagem](docs/images/social-post.png)

**English** · [Português (Brasil)](README.pt-BR.md)

Hands-free **voice conversation for OpenCode Desktop**, running **100% locally on the CPU**:
no GPU use, and no audio leaves your computer. Built and tested with **Brazilian Portuguese**,
but the language and voice are configurable (English, Spanish, French, Italian, Japanese, Chinese and Hindi voices come with Kokoro).

- **Talk**: a button above the message box, or **hold Right Alt**, speak and release; the transcript is pasted at your cursor.
- **Spoken replies**: a **Voice: on/off** button. When on, OpenCode reads new replies aloud, at the **speaking speed** you choose (0.5 to 2.0).
- **MCP server `voice`**: tools `converse` (say something and hear the answer in one call), `speak`, `listen` and `voice_state`, so the agent itself can talk to you.
- **Button texts follow the OpenCode interface language** (English by default; Portuguese and Spanish included).

Speech: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) via [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx).
Recognition: [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (`small` model, int8). The end of your speech is found with the [Silero VAD](https://github.com/snakers4/silero-vad) speech detector that ships with it.

> **Experimental and unaffiliated.** This project is not related to OpenCode or Anomaly.
> The plugin uses OpenCode Desktop's GUI plugin API, which is experimental and may change.
> Tested on Windows 11 with OpenCode Desktop 2.6.1 and a Brazilian ABNT2 keyboard. **The Linux installer is untested and macOS support is experimental** (nobody has run it on a Mac yet); reports and fixes are welcome.

## Works with the OpenCode CLI too?

Partly. The **MCP server** (`converse`, `speak` / `listen`, so the agent can talk to you), the **hold-to-talk hotkey** (pastes into whatever has focus, terminal included) and the **`/voice` slash commands** (service, spoken replies, speaking speed, voice, pronunciations, updates: see [below](#slash-commands-in-the-opencode-terminal-cli))
work with the CLI. The **buttons** and the **automatic reading of replies** are part of the Desktop plugin, so they need OpenCode Desktop.

## What it looks like

The **Talk** and **Voice** buttons sit above the message box:

![The Talk and Voice buttons above the message box](docs/images/composer-full.png)

Under **Settings → Preferences**, the **Local Voice** section at the bottom of the page has the voice select, the **Speaking speed** field (0.5 to 2.0, with a **Hear** button), the **Start / Stop / Restart** buttons for the voice service, the **Port** field and the **Plugin version** row with the update check:

![The Local Voice section in Preferences: voice, speaking speed, service buttons, port, pronunciation and plugin version](docs/images/settings-voice.png)

## Requirements

- Windows 10/11, Linux (X11 for the global hotkey; on Wayland the buttons and MCP tools work, the hotkey does not), or macOS (experimental)
- OpenCode Desktop **2.6.1 or newer** (for the buttons)
- Python **3.10 – 3.14** (on Windows, with "Add to PATH"; on Debian/Ubuntu also `python3-venv`)
- Linux only: PortAudio (`libportaudio2`), plus `xdotool` and `xclip` for pasting on X11 (`wl-clipboard` and `wtype` on Wayland)
- macOS only: Python from Homebrew or python.org. macOS asks for **Microphone** access and, for the hotkey and pasting, **Accessibility** and **Input Monitoring** (System Settings → Privacy & Security). The "Right Alt" key is the **Right Option** key.
- A microphone and speakers
- About **1.2 GB** of disk space and an internet connection during installation (models)

## Install

```powershell
git clone https://github.com/tjgazel/opencode-local-voice.git
cd opencode-local-voice
.\install.ps1          # Windows (PowerShell)
```

```bash
./install.sh           # Linux or macOS (options: --install-dir, --config, --no-register, --skip-models, --voice, --whisper)
```

The installer:
1. creates a `local-voice` folder next to your `opencode.json`, i.e. `%USERPROFILE%\.config\opencode\local-voice` (Linux: `~/.config/opencode/local-voice`),
   with an isolated Python environment, and installs the packages. Everything lives in that one folder (scripts, plugin, config, log, models and the Python environment);
2. downloads the models: Kokoro (the ~92 MB int8 model, from the `kokoro-onnx` GitHub release) and Whisper `small` (~460 MB, from Hugging Face);
3. registers the `voice` MCP server and the plugin in your global `opencode.json`
   (`%USERPROFILE%\.config\opencode\opencode.json`), **with a backup first**;
4. changes nothing else on your system.

Then restart OpenCode Desktop and approve **Local Voice** under **Settings → Extensions → Plugins**
(it asks for `process`, to start the local service, and `network`, to talk to `127.0.0.1`).

If your `opencode.json` contains comments (JSONC) the installer leaves it untouched and prints the snippet to paste by hand.
Options: `-InstallDir`, `-ConfigPath`, `-NoRegister`, `-SkipModels`.

## Usage

| Action | How |
|---|---|
| Dictate with the button | Click **Talk**, speak, click again: the text is pasted into the prompt |
| Dictate from anywhere | Hold **Right Alt** (~0.4 s until the high beep), speak, release (low beep) |
| Hear the replies | Click **Voice: off** to turn it on |
| Stop speaking | **Stop voice** button (shown while speaking) |

The buttons only show in sessions that already exist (after the first message); the Right Alt hotkey works everywhere.
Pressing any other key together with Alt cancels the dictation, so Alt+Tab and friends keep working.

## Choosing a voice and language

The Kokoro download already contains **all 54 voices**, so changing voice never needs another download.
The speech language and the listening (Whisper) language follow the voice you pick.

| Language | Voices |
|---|---|
| Portuguese (Brazil) `pt-br` | `pf_dora` (default), `pm_alex`, `pm_santa` |
| English (US) `en-us` | `af_heart`, `af_bella`, `af_nicole`, `af_sarah`, `af_sky`, `af_alloy`, `af_aoede`, `af_jessica`, `af_kore`, `af_nova`, `af_river`, `am_adam`, `am_echo`, `am_eric`, `am_fenrir`, `am_liam`, `am_michael`, `am_onyx`, `am_puck`, `am_santa` |
| English (UK) `en-gb` | `bf_alice`, `bf_emma`, `bf_isabella`, `bf_lily`, `bm_daniel`, `bm_fable`, `bm_george`, `bm_lewis` |
| Spanish `es` | `ef_dora`, `em_alex`, `em_santa` |
| French `fr-fr` | `ff_siwis` |
| Italian `it` | `if_sara`, `im_nicola` |
| Hindi `hi` | `hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi` |
| Japanese `ja` | `jf_alpha`, `jf_gongitsune`, `jf_nezumi`, `jf_tebukuro`, `jm_kumo` |
| Chinese (Mandarin) `cmn` | `zf_xiaobei`, `zf_xiaoni`, `zf_xiaoxiao`, `zf_xiaoyi`, `zm_yunjian`, `zm_yunxi`, `zm_yunxia`, `zm_yunyang` |

(`f` = female, `m` = male. Quality varies by language; English and Portuguese have the most training data.)

**At install time**

```powershell
.\install.ps1 -Voice af_heart -WhisperModel base      # Windows
```
```bash
./install.sh --voice af_heart --whisper base          # Linux
```

`-WhisperModel` / `--whisper` is the speech-recognition size: `tiny`, `base`, `small` (default, ~460 MB), `medium` or `large-v3`.
Bigger is more accurate and slower on a CPU.

**Later, without reinstalling**, while the service runs (it starts by itself when you use a button):

```powershell
Invoke-RestMethod http://127.0.0.1:38217/voices                                   # list the voices
Invoke-RestMethod http://127.0.0.1:38217/state -Method Post -ContentType application/json -Body '{"voice":"af_heart"}'
```

The choice is saved in `voice_config.json` (see below), which you can also edit by hand.

## Configuration

File `local-voice\voice_config.json` in the install folder, i.e. `%USERPROFILE%\.config\opencode\local-voice\voice_config.json` (created on the first change):

```json
{
  "port": 38217,
  "auto_speak": false,
  "language": "pt-br",
  "voice": "pf_dora",
  "stt_language": "pt",
  "stt_prompt": "",
  "stt_corrections": {},
  "vad": true,
  "save_audio": false,
  "speed": 1.0,
  "input_device": null,
  "output_device": null,
  "whisper_model": "small",
  "max_chars": 1200,
  "pronunciations": {},
  "hotkey": { "enabled": true, "key": "ralt", "hold_ms": 400 }
}
```

- `pronunciations`: your own respellings for words the voice reads badly, e.g. `{"kubernetes": "cubernétis"}`. The easy way is **Settings → Preferences → Local Voice → Pronunciation**: type the word, type how it should sound (spell it the way it is spoken), press **Add**, and use **Hear** to check it. It applies at once, no restart; the words you add show up in a list with **Hear** and **Remove**. Your words win over the built-in list (for the Portuguese voice, 328 English tech terms come built in: some tested by ear, the rest from community lists and from the rules below). Whole words, case-insensitive; yours win over the built-in list and work in every language.
  With a Portuguese voice, common English tech terms (deploy, commit, push, branch, GitHub, API...) already have a built-in respelling; these are approximations by ear, so fix any that sound off.

  **How to write a good respelling** (how a Brazilian says the word, spelled the Portuguese way): a word that ends in a consonant gets an `i` (`push` → `púchi`, `log` → `lógui`); `ch` is `ch`, `j`/`ge` is `j`, hard c/k before e or i is `qu`, hard g before e or i is `gu`; English long *a* → `êi`, long *i* → `ái`, long *o* → `ôu`, *ow/ou* → `áu`, long *u* → `iú`; `w` → `u`, a leading `y` → `i`, a leading `h` → `rr`; `-er` stays `er`, `-ing` → `in`. An accent marks the stressed syllable. Two things the voice gets wrong: **never leave an accented letter alone** (`á pê í` is read as "í agudo"; write `á pê i`), and write acronyms by their Portuguese letter names (`api` → `á pê i`). The full list of rules and the extra respellings live in `src/pronunciations_pt.py`; it is the last resort, so every other list and your own words win over it.

- `language` / `voice`: Kokoro language and voice. Brazilian Portuguese: `pt-br` with `pf_dora`, `pm_alex` or `pm_santa`.
  American English: `en-us` with `af_heart`, `af_bella`, `am_adam`... (see the [Kokoro voice list](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md)).
- `speed`: how fast the voice talks, from `0.5` to `2.0` (`1.0` is normal; `1.1` to `1.25` sounds natural; Kokoro rejects anything outside that range). Easiest in **Settings → Preferences → Local Voice → Speaking speed** or with `/voice speed 1.2`; it applies to the next thing the voice says, no restart.
- `stt_language`: Whisper language code (`pt`, `en`, `es`, ...) or `null` to auto-detect.
- `stt_prompt`: words Whisper should spell right, e.g. `"deploy, commit, kubectl, OpenCode"` (up to ~400 characters). Helps with English terms inside Portuguese speech.
- `stt_corrections`: fixes applied to what you said, e.g. `{"cubernetes": "kubernetes"}`. Whole words, any case; the mirror image of `pronunciations`.
- `vad`: `true` (default) uses the Silero speech detector to decide when you stopped talking in `listen` / `converse`, which copes better with background noise than loudness alone. `false` goes back to the loudness threshold.
- `save_audio`: `true` keeps the last 30 recordings as WAV files in the `audio` folder of the install folder, to find out why a word was misheard. Off by default (nothing is stored).
- `input_device` / `output_device`: part of the device name (e.g. `"Realtek"`) or its index. `null` uses the Windows default.
- `hotkey.key`: `lalt`, `ralt`, `lctrl`, `rctrl`, `lshift`, `rshift`, `f9`–`f12`, `capslock`. Set `"enabled": false` to turn it off.
- After editing the file by hand, restart the service: `Invoke-RestMethod http://127.0.0.1:38217/quit -Method Post`
  (it starts again by itself the next time you use a button).

Example for English: `"language": "en-us", "voice": "af_heart", "stt_language": "en"`.

## How it works

```
OpenCode Desktop ── "Local Voice" plugin (buttons) ───────┐
OpenCode agent ───── MCP "voice" (converse/speak/listen) ─┼─► local service  127.0.0.1:38217
Right Alt (global hotkey) ────────────────────────────────┘      Kokoro (speech) + faster-whisper (listening), CPU only
```

The service listens on **127.0.0.1 only**. Nothing is sent out; the internet is used only during installation to download models.
The log is `voice.log` in the install folder.

## Troubleshooting

- **Buttons missing**: check the approval under Settings → Extensions → Plugins and restart the Desktop. In a brand-new session they show up after the first message.
- **Hotkey does not record**: read `voice.log` (every hotkey step is logged). Apps running as administrator can block a global hotkey.
- **Wrong microphone**: set `input_device` in `voice_config.json`.
- **A word is read badly**: teach it in **Settings → Preferences → Local Voice → Pronunciation** or with `/voice pronunciation add <word> <how it sounds>` (see the rules under [Configuration](#configuration)).
- **A word is misheard**: add it to `stt_prompt` (so Whisper spells it right) or fix it afterwards with `stt_corrections`. Turn `save_audio` on to keep the last recordings and listen to what was actually captured.
- **It cuts you off, or never stops listening**: the end of speech is found with a speech detector (`"vad": true`). With a very noisy room try `"vad": false`, and in `listen` / `converse` the agent can pass a longer `silence_seconds`.
- **Voice stuck or silent**: open **Settings → Preferences → Local Voice** and click **Restart**. If the service hangs and does not answer, Restart ends the process and starts it again.
  The same in the OpenCode terminal (CLI): `/voice server restart` (also `start`, `stop`), see [Slash commands](#slash-commands-in-the-opencode-terminal-cli).
- **Port in use**: the service listens on 38217 by default. If another program has that port, type another one (1024 to 65535) under **Settings → Preferences → Local Voice → Port** and click **Apply**.
  The service restarts on the new port; it is saved as `"port"` in `voice_config.json`, and the MCP server and the plugin follow it.

## Adding a button language

Button texts live in the `TEXTS` table at the top of `plugin/gui/init.template.js`. Copy the `en` block under your language's
two-letter code, translate it, and add the OpenCode locale id/tag to `ALIASES` if it differs. Unknown languages fall back to English.
Pull requests are welcome.

## Slash commands in the OpenCode terminal (CLI)

The Desktop has a settings page; the terminal UI (the `opencode` CLI) does not. So the installer also adds a small plugin that gives the CLI the same controls as a `/voice` slash command, typed right inside OpenCode. It runs the [`voice` command](#command-line) for you and shows the answer as a notification, without sending anything to the model (so it costs no tokens).

| Type this | What it does |
|---|---|
| `/voice status` (or just `/voice`) | Service running or not, port, spoken replies, voice, version |
| `/voice server start` / `stop` / `restart` | The voice service |
| `/voice server port 38300` | Change the service port |
| `/voice replies on` / `off` | Spoken replies on or off |
| `/voice silence` | Stop speaking right now (replies stay on) |
| `/voice speed` / `/voice speed 1.2` | Show / set the speaking speed (0.5 to 2.0, 1.0 is normal) |
| `/voice voice list` / `/voice voice set pm_alex` | Show / switch the voice |
| `/voice pronunciation list` | Your own pronunciations |
| `/voice pronunciation add deploy diplói` | Add one (use "double quotes" around a phrase); `remove <word>` takes it out, `hear <text>` says a text out loud |
| `/voice plugin check` / `update` | Look for a newer release / install it |
| `/voice help` | What each command does, with an example, in English, Portuguese or Spanish (follows your system language; the commands themselves are always in English) |

Answers say what happened (for example, that spoken replies are now on and will be read aloud), and a wrong command shows an example of how to type it. The same actions are in the command palette (**Local Voice** group), including slower / normal / faster speaking speed, the list of voices and your pronunciations. The plugin lives in `~/.config/opencode/plugins/local-voice/` and is refreshed when you update; the uninstaller removes it. It needs [Bun](https://bun.sh), which the OpenCode CLI uses to run TypeScript plugins (see the OpenCode plugin docs if `/voice` does not show up). Quit and reopen the CLI after installing.

To keep the MCP server out of a session without uninstalling anything, set `"disabled": true` on the `voice` entry under `mcp.servers` in `opencode.json` and restart OpenCode (or turn it off for now with Space in the `/mcps` dialog). The settings buttons and the service keep working; `/voice server stop` ends the service.

## Updating

**From OpenCode:** in **Settings → Preferences → Local Voice**, the **Plugin version** row shows the installed version. Press **Check for updates**; if a newer release exists, a **Update to X** button appears, and nothing is installed until you press it. It downloads that release from this repository on GitHub (only tags named `vX.Y.Z`), runs its installer over your install folder (settings and models are kept) and writes what it did to `update.log`. Then quit and reopen OpenCode. Nothing is checked in the background: GitHub is only contacted when you press the button.

**In the OpenCode terminal (CLI), no Desktop needed:** type `/voice plugin check` to see if there is a newer release (it only asks GitHub) and `/voice plugin update` to install it. Same as the button: settings and models are kept, the voice service restarts if it was running, and it logs to `update.log`. Then quit and reopen OpenCode.

**By hand:** pull the latest version and run the installer again. It keeps your `voice_config.json` and the downloaded models, stops the running service so the new code takes over, and backs up `opencode.json` before registering again:

```powershell
cd opencode-local-voice
git pull
.\install.ps1          # Linux: ./install.sh
```

Then restart OpenCode Desktop. If Desktop asks you to approve the plugin again, approve it.

## Uninstall

```powershell
.\uninstall.ps1
```

Stops the service, removes the MCP server and plugin from `opencode.json` (with a backup) and deletes the install folder.
The Whisper model stays in the Hugging Face cache; add `-RemoveWhisperCache` to delete it too.

## Credits and licenses

This repository is MIT-licensed. The models and libraries have their own licenses; check them before redistributing:
Kokoro-82M (hexgrad), kokoro-onnx (thewh1teagle), faster-whisper (SYSTRAN), Whisper (OpenAI) and Silero VAD (snakers4, MIT; it comes bundled with faster-whisper).
Some of the built-in Brazilian Portuguese respellings come from [tts-ptbr](https://github.com/peterwkdev-creator/tts-ptbr) (MIT) and [dizione-ptbr](https://github.com/SemFence/dizione-ptbr) (Apache-2.0).
The models are **not** in this repository: they are downloaded from their original sources during installation.
