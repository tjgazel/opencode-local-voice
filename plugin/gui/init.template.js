// "Local Voice" plugin for OpenCode Desktop.
// Buttons above the message box:
//   Talk        -> click to record, click again to transcribe and paste into the prompt
//   Voice: on   -> turns reading the replies aloud on/off
//   Stop voice  -> shown only while the assistant is speaking
// Everything talks to the local service at http://127.0.0.1:38217 (voice_service.py).
// The button texts follow the OpenCode interface language (English by default).
const plugin = require("@opencode/plugin")
const ui = require("@opencode/ui")

const DEFAULT_PORT = 38217 // the service port unless it was changed in Settings (kept in voice_config.json)
// The installer (tools/render_plugin.py) fills these in for this machine:
const DIR = __VOICE_DIR__         // install folder
const PYTHON = __VOICE_PYTHON__   // interpreter that starts the service (windowless on Windows)
const CTL = __VOICE_CTL__         // voice_ctl.py: start / stop / restart / set the port of the service

// Built-in texts. Add a language by copying "en" under its two-letter code (see README).
const TEXTS = {
  en: {
    "talk": "Talk",
    "talk.title": "Click, speak, then click again to paste the text into the prompt",
    "recording": "Recording… (click to stop)",
    "recording.title": "Click to stop and paste the text",
    "transcribing": "Transcribing…",
    "transcribing.title": "Turning your speech into text",
    "starting": "Starting voice…",
    "starting.title": "Starting the local voice service",
    "voice.on": "Voice: on",
    "voice.off": "Voice: off",
    "voice.on.title": "Click to stop reading the replies aloud",
    "voice.off.title": "Click to have the replies read aloud",
    "stop": "Stop voice",
    "stop.title": "Stop reading aloud",
    "settings.title": "Local Voice",
    "settings.voice": "Voice",
    "settings.voice.desc": "The voice that reads the replies aloud. The speech language follows the voice. The list appears once the voice service is running.",
    "settings.voice.placeholder": "Choose a voice",
    "settings.voice.keywords": "voice speech tts speak kokoro language",
    "settings.service": "Voice service",
    "settings.service.desc": "If voice stops working or hangs, restart it here.",
    "settings.service.running": "Running on port",
    "settings.service.stopped": "Stopped",
    "settings.start": "Start",
    "settings.stop": "Stop",
    "settings.restart": "Restart",
    "settings.port": "Port",
    "settings.port.desc": "Local port of the voice service (1024 to 65535). Change it if another program uses this one; the service restarts.",
    "settings.apply": "Apply",
    "toast.badport": "The port must be a number from 1024 to 65535.",
    "toast.portfail": "Could not change the port. It may be in use by another program.",
    "toast.title": "Local Voice",
    "toast.nostart": "Could not start the voice service. See voice.log in the install folder.",
    "toast.nomic": "Could not open the microphone.",
    "toast.nospeech": "I did not hear anything. Try again, closer to the microphone.",
    "toast.spawn": "Could not start the voice service: ",
  },
  pt: {
    "talk": "Falar",
    "talk.title": "Clique, fale e clique de novo para colar o texto no prompt",
    "recording": "Gravando… (clique para parar)",
    "recording.title": "Clique para parar e colar o texto",
    "transcribing": "Transcrevendo…",
    "transcribing.title": "Transformando sua fala em texto",
    "starting": "Iniciando voz…",
    "starting.title": "Iniciando o serviço de voz local",
    "voice.on": "Voz: ligada",
    "voice.off": "Voz: desligada",
    "voice.on.title": "Clique para parar de ler as respostas em voz alta",
    "voice.off.title": "Clique para o assistente ler as respostas em voz alta",
    "stop": "Parar voz",
    "stop.title": "Interromper a leitura em voz alta",
    "settings.title": "Voz local",
    "settings.voice": "Voz",
    "settings.voice.desc": "A voz que lê as respostas em voz alta. O idioma da fala acompanha a voz. A lista aparece quando o serviço de voz está no ar.",
    "settings.voice.placeholder": "Escolha uma voz",
    "settings.voice.keywords": "voz fala tts falar kokoro idioma voice",
    "settings.service": "Serviço de voz",
    "settings.service.desc": "Se a voz parar de funcionar ou travar, reinicie por aqui.",
    "settings.service.running": "Em execução na porta",
    "settings.service.stopped": "Parado",
    "settings.start": "Iniciar",
    "settings.stop": "Parar",
    "settings.restart": "Reiniciar",
    "settings.port": "Porta",
    "settings.port.desc": "Porta local do serviço de voz (1024 a 65535). Troque se outro programa usar esta; o serviço reinicia.",
    "settings.apply": "Aplicar",
    "toast.badport": "A porta deve ser um número de 1024 a 65535.",
    "toast.portfail": "Não consegui trocar a porta. Ela pode estar em uso por outro programa.",
    "toast.title": "Voz local",
    "toast.nostart": "Não consegui iniciar o serviço de voz. Veja voice.log na pasta de instalação.",
    "toast.nomic": "Não consegui abrir o microfone.",
    "toast.nospeech": "Não ouvi nada. Tente de novo, mais perto do microfone.",
    "toast.spawn": "Não consegui iniciar o serviço de voz: ",
  },
  es: {
    "talk": "Hablar",
    "talk.title": "Haz clic, habla y haz clic de nuevo para pegar el texto en el prompt",
    "recording": "Grabando… (clic para parar)",
    "recording.title": "Clic para parar y pegar el texto",
    "transcribing": "Transcribiendo…",
    "transcribing.title": "Convirtiendo tu voz en texto",
    "starting": "Iniciando voz…",
    "starting.title": "Iniciando el servicio de voz local",
    "voice.on": "Voz: activada",
    "voice.off": "Voz: desactivada",
    "voice.on.title": "Clic para dejar de leer las respuestas en voz alta",
    "voice.off.title": "Clic para que se lean las respuestas en voz alta",
    "stop": "Detener voz",
    "stop.title": "Detener la lectura en voz alta",
    "settings.title": "Voz local",
    "settings.voice": "Voz",
    "settings.voice.desc": "La voz que lee las respuestas en voz alta. El idioma del habla sigue a la voz. La lista aparece cuando el servicio de voz está activo.",
    "settings.voice.placeholder": "Elige una voz",
    "settings.voice.keywords": "voz habla tts hablar kokoro idioma voice",
    "settings.service": "Servicio de voz",
    "settings.service.desc": "Si la voz deja de funcionar o se cuelga, reinícialo aquí.",
    "settings.service.running": "En ejecución en el puerto",
    "settings.service.stopped": "Detenido",
    "settings.start": "Iniciar",
    "settings.stop": "Detener",
    "settings.restart": "Reiniciar",
    "settings.port": "Puerto",
    "settings.port.desc": "Puerto local del servicio de voz (1024 a 65535). Cámbialo si otro programa usa este; el servicio se reinicia.",
    "settings.apply": "Aplicar",
    "toast.badport": "El puerto debe ser un número de 1024 a 65535.",
    "toast.portfail": "No se pudo cambiar el puerto. Puede estar en uso por otro programa.",
    "toast.title": "Voz local",
    "toast.nostart": "No se pudo iniciar el servicio de voz. Mira voice.log en la carpeta de instalación.",
    "toast.nomic": "No se pudo abrir el micrófono.",
    "toast.nospeech": "No oí nada. Inténtalo de nuevo, más cerca del micrófono.",
    "toast.spawn": "No se pudo iniciar el servicio de voz: ",
  },
}
// Locale ids/tags of the OpenCode language picker that map to a built-in language.
const ALIASES = { br: "pt", "pt-br": "pt", pt: "pt", "pt-pt": "pt", es: "es", en: "en" }

module.exports = plugin.defineWindow((ctx) => {
  const Composer = ctx.GetService("Composer")
  const Sessions = ctx.GetService("Sessions")
  const Timeline = ctx.GetService("Timeline")
  const Http = ctx.GetService("Http")
  const Process = ctx.GetService("Process")
  const Toast = ctx.GetService("Toast")
  let I18n = null
  try { I18n = ctx.GetService("I18n") } catch (e) {}

  const changed = ctx.CreateSignal()
  const contributions = []
  let disposed = false
  let pollHandle = null

  // ---- interface language -> table of texts (English when unknown)
  const currentLang = () => {
    try {
      const l = I18n && I18n.Locale()
      const cands = l ? [String(l.tag || "").toLowerCase(), String(l.id || "").toLowerCase()] : []
      for (const c of cands) {
        if (ALIASES[c]) return ALIASES[c]
        const p = c.split("-")[0]
        if (ALIASES[p]) return ALIASES[p]
      }
    } catch (e) {}
    return "en"
  }
  const tr = (key) => {
    const table = TEXTS[currentLang()] || TEXTS.en
    return table[key] !== undefined ? table[key] : TEXTS.en[key] !== undefined ? TEXTS.en[key] : key
  }

  // cached state (the truth lives in the service)
  let st = { online: false, autoSpeak: false, speaking: false, recording: false, voice: "" }
  let voices = null // [{id, language, gender}] once fetched from the service
  let settingsContribution = null
  let busy = "" // "", "transcribing", "starting"
  let lastSpokenId = null
  let startedService = false

  const touch = () => {
    changed.Fire()
    for (const c of contributions) {
      try { c.Refresh && c.Refresh() } catch (e) {}
    }
  }

  // The service port: saved by the plugin (Store) and in voice_config.json (read by the service and the MCP server).
  // Both are changed together from Settings > Local Voice > Port.
  let portStore = null
  try { portStore = ctx.GetService("Store").Value("port", DEFAULT_PORT) } catch (e) {}
  let port = (portStore && portStore.Get()) || DEFAULT_PORT
  const portEditor = ctx.CreateEditor(String(port))
  let serviceBusy = "" // "", "start", "stop", "restart", "port": a settings button is working

  const api = async (method, path, json, timeout) => {
    return await Http.FetchAsync({ url: "http://127.0.0.1:" + port + path, method, json, timeout: timeout || 10 })
  }

  // voice_ctl.py starts, stops and restarts the service, and can end it when it hangs. Its exit code says if it worked.
  const runCtl = async (args, timeout) => {
    return await Process.RunAsync({ program: PYTHON, args: [CTL].concat(args), cwd: DIR, timeout: timeout || 30 })
  }

  const ensureService = async () => {
    const h = await api("GET", "/health", undefined, 2)
    if (h.ok) return true
    if (startedService) return false
    startedService = true
    busy = "starting"
    touch()
    try {
      await runCtl(["start"], 45)
    } catch (e) {
      Toast.Error(tr("toast.title"), tr("toast.spawn") + e)
      busy = ""
      touch()
      return false
    }
    const r = await api("GET", "/health", undefined, 3)
    busy = ""
    touch()
    if (r.ok) return true
    Toast.Error(tr("toast.title"), tr("toast.nostart"))
    return false
  }

  // ---- settings buttons: start / stop / restart / change the port
  const serviceAction = async (kind, args) => {
    if (serviceBusy) return
    serviceBusy = kind
    touch()
    let out = null
    try { out = await runCtl(args, 60) } catch (e) {}
    startedService = false
    await refreshState()
    serviceBusy = ""
    touch()
    if ((kind === "start" || kind === "restart") && !st.online) Toast.Error(tr("toast.title"), tr("toast.nostart"))
    return out
  }

  const applyPort = async (text) => {
    const n = parseInt(String(text).trim(), 10)
    if (!(n >= 1024 && n <= 65535)) { Toast.Error(tr("toast.title"), tr("toast.badport")); return }
    if (n === port || serviceBusy) return
    serviceBusy = "port"
    touch()
    let out = null
    try { out = await runCtl(["set-port", String(n)], 90) } catch (e) {}
    if (out && out.ok) {
      port = n
      if (portStore) portStore.Set(n)
      startedService = false
    } else {
      Toast.Error(tr("toast.title"), tr("toast.portfail"))
    }
    portEditor.SetText(String(port))
    await refreshState()
    serviceBusy = ""
    touch()
  }

  const refreshState = async () => {
    const r = await api("GET", "/state", undefined, 3)
    const prev = JSON.stringify(st)
    if (r.ok && r.json) {
      st = { online: true, autoSpeak: !!r.json.auto_speak, speaking: !!r.json.speaking, recording: !!r.json.recording, voice: r.json.voice || "" }
    } else {
      st = { online: false, autoSpeak: false, speaking: false, recording: false, voice: "" }
    }
    if (JSON.stringify(st) !== prev) touch()
  }

  // ---- voice list for the settings select (fetched once, when the service is up)
  const LANG_ORDER = ["pt-br", "en-us", "en-gb", "es", "fr-fr", "it", "hi", "ja", "cmn"]
  const LANG_NAMES = { "pt-br": "Português (BR)", "en-us": "English (US)", "en-gb": "English (UK)", es: "Español", "fr-fr": "Français", it: "Italiano", hi: "हिन्दी", ja: "日本語", cmn: "中文" }
  const loadVoices = async () => {
    if (voices || !st.online) return
    const r = await api("GET", "/voices", undefined, 15)
    if (r.ok && r.json && r.json.voices) {
      voices = r.json.voices.slice().sort((a, b) => {
        const ia = LANG_ORDER.indexOf(a.language), ib = LANG_ORDER.indexOf(b.language)
        return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) || (a.id < b.id ? -1 : 1)
      })
      if (settingsContribution) settingsContribution.Refresh()
    }
  }
  const voiceLabel = (v) => {
    const name = v.id.slice(3)
    return (LANG_NAMES[v.language] || v.language || "?") + " · " + name.charAt(0).toUpperCase() + name.slice(1) + " (" + (v.gender === "female" ? "♀" : "♂") + ")"
  }
  const chooseVoice = async (id) => {
    if (!id || id === st.voice) return
    await api("POST", "/state", { voice: id }, 5)
    await refreshState()
    if (settingsContribution) settingsContribution.Refresh()
  }

  // ---- last assistant reply of this window's session
  const currentSessionId = () => {
    try {
      const s = Sessions.Routed()
      return s ? s.id : null
    } catch (e) {
      return null
    }
  }

  const lastAssistantTurn = (completedOnly) => {
    try {
      const sid = currentSessionId()
      if (!sid) return null
      const turns = Timeline.Turns(sid) || []
      for (let i = turns.length - 1; i >= 0; i--) {
        if (turns[i].role === "assistant" && (!completedOnly || turns[i].completed)) return turns[i]
      }
    } catch (e) {}
    return null
  }

  // Everything already in the session counts as "heard"; only replies that finish later are read.
  const markCurrentAsSpoken = () => {
    const t = lastAssistantTurn(true)
    lastSpokenId = t ? (t.messageId || t.id) : null
  }

  // Switching sessions must not read that session's old replies, nor keep talking about the previous one.
  let watchedSession
  let settling = false
  const handleSessionSwitch = () => {
    const sid = currentSessionId()
    if (sid === watchedSession) return false
    watchedSession = sid
    markCurrentAsSpoken()
    if (st.speaking) api("POST", "/stop", {}, 5)
    // the new session's turns may load a moment later: during this short window just re-mark them as heard
    settling = true
    task.delay(1.5, () => { settling = false; markCurrentAsSpoken() })
    return true
  }

  const speakNewResponse = async () => {
    if (handleSessionSwitch() || settling) {
      if (settling) markCurrentAsSpoken()
      return
    }
    if (!st.autoSpeak) return
    const t = lastAssistantTurn(true)
    if (!t || !t.completed || !t.text) return
    const id = t.messageId || t.id
    if (id === lastSpokenId) return
    lastSpokenId = id
    await api("POST", "/speak", { text: t.text }, 10)
  }

  // ---- button actions
  const toggleRecording = async () => {
    if (busy) return
    if (!(await ensureService())) return
    await refreshState()
    if (!st.recording) {
      const r = await api("POST", "/listen/start", {}, 10)
      if (!r.ok || !(r.json && r.json.ok)) Toast.Error(tr("toast.title"), tr("toast.nomic"))
      await refreshState()
      touch()
      return
    }
    busy = "transcribing"
    touch()
    const r = await api("POST", "/listen/stop", {}, 180)
    busy = ""
    await refreshState()
    const text = r.ok && r.json ? (r.json.text || "").trim() : ""
    if (!text) {
      Toast.Info(tr("toast.title"), tr("toast.nospeech"))
    } else {
      const existing = Composer.Text() || ""
      const sep = existing.length > 0 && !/\s$/.test(existing) ? " " : ""
      Composer.InsertText(sep + text)
      Composer.Focus()
    }
    touch()
  }

  const toggleAutoSpeak = async () => {
    if (busy) return
    if (!(await ensureService())) return
    const next = !st.autoSpeak
    await api("POST", "/state", { auto_speak: next }, 5)
    if (next) markCurrentAsSpoken() // only speak new replies
    else await api("POST", "/stop", {}, 5)
    await refreshState()
    touch()
  }

  const stopSpeaking = async () => {
    await api("POST", "/stop", {}, 5)
    await refreshState()
  }

  // ---- buttons
  contributions.push(ctx.AddComposerPill({
    id: "talk",
    order: 0,
    show: () => {
      if (busy === "transcribing") return { label: tr("transcribing"), icon: "voice-mic", tone: "accent", title: tr("transcribing.title") }
      if (busy === "starting") return { label: tr("starting"), icon: "voice-mic", tone: "accent", title: tr("starting.title") }
      if (st.recording) return { label: tr("recording"), icon: "voice-mic", tone: "danger", title: tr("recording.title") }
      return { label: tr("talk"), icon: "voice-mic", title: tr("talk.title") }
    },
    run: () => { toggleRecording() },
  }))

  contributions.push(ctx.AddComposerPill({
    id: "voice",
    order: 1,
    show: () => ({
      label: st.autoSpeak ? tr("voice.on") : tr("voice.off"),
      icon: "voice-speaker",
      tone: st.autoSpeak ? "success" : undefined,
      title: st.autoSpeak ? tr("voice.on.title") : tr("voice.off.title"),
    }),
    run: () => { toggleAutoSpeak() },
  }))

  contributions.push(ctx.AddComposerPill({
    id: "stop",
    order: 2,
    show: () => (st.speaking ? { label: tr("stop"), icon: "voice-stop", tone: "warning", title: tr("stop.title") } : null),
    run: () => { stopSpeaking() },
  }))

  // ---- settings: a "Local Voice" section on the General page with a voice select
  try {
    settingsContribution = ctx.AddSettingsPage({
      id: "local-voice",
      title: tr("settings.title"),
      page: "general",
      entries: [{ id: "voice", title: tr("settings.voice"), description: tr("settings.voice.desc"), keywords: tr("settings.voice.keywords") }],
      // same look as the app's own sections: a heading, then a card of rows
      render: () => ui.col({ gap: 12, pt: 24 }, [
        ui.text(tr("settings.title"), { weight: "semibold" }),
        ui.settingsList({}, [
          ui.settingsRow(
            { id: "voice", title: tr("settings.voice"), description: tr("settings.voice.desc") },
            ui.select({
              value: st.voice,
              placeholder: tr("settings.voice.placeholder"),
              disabled: !voices,
              options: (voices || []).map((v) => ({ value: v.id, label: voiceLabel(v) })),
              onChange: (ev) => { chooseVoice(ev.value) },
            })
          ),
          ui.settingsRow(
            {
              id: "service", title: tr("settings.service"),
              description: (st.online ? tr("settings.service.running") + " " + port : tr("settings.service.stopped")) + ". " + tr("settings.service.desc"),
            },
            ui.row({ gap: 8 }, [
              ui.button({ text: tr("settings.start"), size: "small", disabled: !!serviceBusy, loading: serviceBusy === "start", onPress: () => { serviceAction("start", ["start"]) } }),
              ui.button({ text: tr("settings.stop"), size: "small", disabled: !!serviceBusy, loading: serviceBusy === "stop", onPress: () => { serviceAction("stop", ["stop"]) } }),
              ui.button({ text: tr("settings.restart"), size: "small", disabled: !!serviceBusy, loading: serviceBusy === "restart", onPress: () => { serviceAction("restart", ["restart"]) } }),
            ])
          ),
          ui.settingsRow(
            { id: "port", title: tr("settings.port"), description: tr("settings.port.desc") },
            ui.row({ gap: 8 }, [
              ui.field({ editor: portEditor, size: "small", w: 90, disabled: !!serviceBusy, onSubmit: (ev) => { applyPort(ev.text) } }),
              ui.button({ text: tr("settings.apply"), size: "small", disabled: !!serviceBusy, loading: serviceBusy === "port", onPress: () => { applyPort(portEditor.Text()) } }),
            ])
          ),
        ]),
      ]),
    })
    contributions.push(settingsContribution)
  } catch (e) {
    // an OpenCode version without settings pages: the buttons still work
  }

  // ---- watch loop (service state + new replies)
  const loop = async () => {
    if (disposed) return
    try {
      await refreshState()
      if (st.online) { await loadVoices(); await speakNewResponse() }
    } catch (e) {}
    if (!disposed) pollHandle = task.delay(st.autoSpeak || st.recording || st.speaking ? 1.0 : 3.0, loop)
  }

  try {
    Timeline.Changed.Connect(() => { speakNewResponse() })
    Sessions.Changed.Connect(() => { handleSessionSwitch(); touch() })
    if (I18n) I18n.Changed.Connect(() => { touch() })
  } catch (e) {}

  watchedSession = currentSessionId()
  markCurrentAsSpoken()
  task.spawn(loop)

  ctx.Disposing.Connect(() => {
    disposed = true
    try { if (pollHandle) task.cancel(pollHandle) } catch (e) {}
  })
})
