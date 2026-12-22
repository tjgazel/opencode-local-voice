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
const UPDATER = __VOICE_UPDATER__ // voice_update.py: check for and install a newer release
const VERSION = __VOICE_VERSION__ // installed version (the VERSION file)
const REPO = "tjgazel/opencode-local-voice"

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
    "settings.speed": "Speaking speed",
    "settings.speed.desc": "How fast the voice talks, from 0.5 to 2.0 (1.0 is normal; 1.1 to 1.25 sounds natural). Applies to the next thing it says.",
    "settings.speed.keywords": "speed rate fast slow velocity tempo",
    "settings.speed.sample": "Hello! This is how I sound at this speed.",
    "settings.apply": "Apply",
    "settings.update": "Plugin version",
    "settings.update.installed": "Installed:",
    "settings.update.desc": "Checks the project's latest release on GitHub. It only installs after you press Update; your settings and models are kept.",
    "settings.update.check": "Check for updates",
    "settings.update.checking": "Checking…",
    "settings.update.uptodate": "You have the latest version.",
    "settings.update.available": "New version available:",
    "settings.update.availableunknown": "A new version is available.",
    "settings.update.button": "Update to",
    "settings.update.buttonunknown": "Update",
    "settings.update.updating": "Updating… this can take a few minutes.",
    "settings.update.done": "Updated. Quit and reopen OpenCode to use the new version.",
    "settings.update.failed": "Could not update. See update.log in the install folder.",
    "settings.pron": "Pronunciation",
    "settings.pron.desc": "Teach the voice how to say a word. Type the word, then how it should sound (spell it the way it is spoken), then press Add. It applies at once.",
    "settings.pron.builtin": "Built in for Portuguese:",
    "settings.pron.terms": "English tech terms.",
    "settings.pron.word": "Word",
    "settings.pron.say": "How to say it",
    "settings.pron.add": "Add",
    "settings.pron.hear": "Hear",
    "settings.pron.remove": "Remove",
    "settings.pron.empty": "No words of your own yet.",
    "toast.pronbad": "Type the word and how it should be said.",
    "toast.pronfail": "Could not save the pronunciation. Is the voice service running?",
    "toast.updated": "Plugin updated. Quit and reopen OpenCode to finish.",
    "toast.updatefail": "Could not update the plugin. See update.log in the install folder.",
    "toast.updatenet": "Could not reach GitHub. Check your connection.",
    "toast.badport": "The port must be a number from 1024 to 65535.",
    "toast.badspeed": "The speed must be a number from 0.5 to 2.0.",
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
    "settings.speed": "Velocidade da fala",
    "settings.speed.desc": "Quão rápido a voz fala, de 0,5 a 2,0 (1,0 é o normal; de 1,1 a 1,25 soa natural). Vale para a próxima fala.",
    "settings.speed.keywords": "velocidade fala rápido devagar ritmo speed",
    "settings.speed.sample": "Olá! É assim que eu soo nesta velocidade.",
    "settings.apply": "Aplicar",
    "settings.update": "Versão do plugin",
    "settings.update.installed": "Instalada:",
    "settings.update.desc": "Consulta a última versão do projeto no GitHub. Só instala depois que você clicar em Atualizar; suas configurações e modelos são mantidos.",
    "settings.update.check": "Verificar atualizações",
    "settings.update.checking": "Verificando…",
    "settings.update.uptodate": "Você está com a versão mais recente.",
    "settings.update.available": "Nova versão disponível:",
    "settings.update.availableunknown": "Há uma nova versão disponível.",
    "settings.update.button": "Atualizar para",
    "settings.update.buttonunknown": "Atualizar",
    "settings.update.updating": "Atualizando… isso pode levar alguns minutos.",
    "settings.update.done": "Atualizado. Feche e abra o OpenCode para usar a nova versão.",
    "settings.update.failed": "Não foi possível atualizar. Veja o update.log na pasta de instalação.",
    "settings.pron": "Pronúncia",
    "settings.pron.desc": "Ensine a voz a falar uma palavra. Digite a palavra e depois como ela deve soar (escreva do jeito que se fala) e clique em Adicionar. Vale na hora.",
    "settings.pron.builtin": "Já incluídos para o português:",
    "settings.pron.terms": "termos técnicos em inglês.",
    "settings.pron.word": "Palavra",
    "settings.pron.say": "Como falar",
    "settings.pron.add": "Adicionar",
    "settings.pron.hear": "Ouvir",
    "settings.pron.remove": "Remover",
    "settings.pron.empty": "Nenhuma palavra sua ainda.",
    "toast.pronbad": "Digite a palavra e como ela deve ser falada.",
    "toast.pronfail": "Não foi possível salvar a pronúncia. O serviço de voz está rodando?",
    "toast.updated": "Plugin atualizado. Feche e abra o OpenCode para concluir.",
    "toast.updatefail": "Não foi possível atualizar o plugin. Veja o update.log na pasta de instalação.",
    "toast.updatenet": "Não foi possível acessar o GitHub. Verifique a conexão.",
    "toast.badport": "A porta deve ser um número de 1024 a 65535.",
    "toast.badspeed": "A velocidade deve ser um número de 0,5 a 2,0.",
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
    "settings.speed": "Velocidad del habla",
    "settings.speed.desc": "Qué tan rápido habla la voz, de 0,5 a 2,0 (1,0 es lo normal; de 1,1 a 1,25 suena natural). Se aplica a lo siguiente que diga.",
    "settings.speed.keywords": "velocidad habla rápido lento ritmo speed",
    "settings.speed.sample": "¡Hola! Así sueno a esta velocidad.",
    "settings.apply": "Aplicar",
    "settings.update": "Versión del plugin",
    "settings.update.installed": "Instalada:",
    "settings.update.desc": "Consulta la última versión del proyecto en GitHub. Solo se instala cuando pulsas Actualizar; tus ajustes y modelos se conservan.",
    "settings.update.check": "Buscar actualizaciones",
    "settings.update.checking": "Comprobando…",
    "settings.update.uptodate": "Tienes la versión más reciente.",
    "settings.update.available": "Nueva versión disponible:",
    "settings.update.availableunknown": "Hay una nueva versión disponible.",
    "settings.update.button": "Actualizar a",
    "settings.update.buttonunknown": "Actualizar",
    "settings.update.updating": "Actualizando… puede tardar unos minutos.",
    "settings.update.done": "Actualizado. Cierra y abre OpenCode para usar la nueva versión.",
    "settings.update.failed": "No se pudo actualizar. Mira update.log en la carpeta de instalación.",
    "settings.pron": "Pronunciación",
    "settings.pron.desc": "Enseña a la voz cómo decir una palabra. Escribe la palabra, luego cómo debe sonar (escríbela como se pronuncia) y pulsa Añadir. Se aplica al instante.",
    "settings.pron.builtin": "Incluidos para el portugués:",
    "settings.pron.terms": "términos técnicos en inglés.",
    "settings.pron.word": "Palabra",
    "settings.pron.say": "Cómo decirla",
    "settings.pron.add": "Añadir",
    "settings.pron.hear": "Escuchar",
    "settings.pron.remove": "Quitar",
    "settings.pron.empty": "Aún no hay palabras tuyas.",
    "toast.pronbad": "Escribe la palabra y cómo debe decirse.",
    "toast.pronfail": "No se pudo guardar la pronunciación. ¿Está en marcha el servicio de voz?",
    "toast.updated": "Plugin actualizado. Cierra y abre OpenCode para terminar.",
    "toast.updatefail": "No se pudo actualizar el plugin. Mira update.log en la carpeta de instalación.",
    "toast.updatenet": "No se pudo acceder a GitHub. Revisa la conexión.",
    "toast.badport": "El puerto debe ser un número de 1024 a 65535.",
    "toast.badspeed": "La velocidad debe ser un número de 0,5 a 2,0.",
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
  let st = { online: false, autoSpeak: false, speaking: false, recording: false, voice: "", speed: 1 }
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

  // ---- pronunciation: the user's own respellings, kept by the service in voice_config.json and applied at once
  let pron = { user: {}, builtin: 0 }
  let pronLoaded = false
  const wordEditor = ctx.CreateEditor("")
  const sayEditor = ctx.CreateEditor("")
  const loadPron = async () => {
    if (pronLoaded || !st.online) return
    const r = await api("GET", "/pronunciations", undefined, 5)
    if (r.ok && r.json && r.json.user) {
      pron = { user: r.json.user, builtin: r.json.builtin_count || 0 }
      pronLoaded = true
      touch()
    }
  }
  const changePron = async (body) => {
    const r = await api("POST", "/pronunciations", body, 10)
    if (r.ok && r.json && r.json.user) {
      pron = { user: r.json.user, builtin: r.json.builtin_count || 0 }
      touch()
      return true
    }
    Toast.Error(tr("toast.title"), tr("toast.pronfail"))
    return false
  }
  const addPron = async () => {
    const w = wordEditor.Text().trim()
    const s = sayEditor.Text().trim()
    if (!w || !s) { Toast.Error(tr("toast.title"), tr("toast.pronbad")); return }
    if (await changePron({ set: { [w]: s } })) { wordEditor.SetText(""); sayEditor.SetText("") }
  }
  const hear = async (text) => {
    if (!text) return
    await api("POST", "/speak", { text }, 10)
  }
  // ---- speaking speed: 0.5 to 2.0 (what Kokoro accepts), applied by the service at once
  const speedEditor = ctx.CreateEditor("1.0")
  let speedShown = false
  const applySpeed = async (text, thenHear) => {
    const n = parseFloat(String(text).trim().replace(",", "."))
    if (!(n >= 0.5 && n <= 2.0)) { Toast.Error(tr("toast.title"), tr("toast.badspeed")); return }
    const r = await api("POST", "/state", { speed: n }, 5)
    if (!(r.ok && r.json)) { Toast.Error(tr("toast.title"), tr("toast.badspeed")); return }
    speedEditor.SetText(String(Number(r.json.speed)))
    await refreshState()
    if (settingsContribution) settingsContribution.Refresh()
    if (thenHear) await hear(tr("settings.speed.sample"))
  }
  const pronRows = () => {
    const rows = [ui.settingsRow(
      {
        id: "pron", title: tr("settings.pron"),
        description: tr("settings.pron.desc") + (pron.builtin ? " " + tr("settings.pron.builtin") + " " + pron.builtin + " " + tr("settings.pron.terms") : ""),
      },
      ui.row({ gap: 8 }, [
        ui.field({ editor: wordEditor, size: "small", w: 110, placeholder: tr("settings.pron.word"), disabled: !st.online }),
        ui.field({ editor: sayEditor, size: "small", w: 140, placeholder: tr("settings.pron.say"), disabled: !st.online, onSubmit: () => { addPron() } }),
        ui.button({ text: tr("settings.pron.add"), size: "small", disabled: !st.online, onPress: () => { addPron() } }),
        ui.button({ text: tr("settings.pron.hear"), size: "small", disabled: !st.online, onPress: () => { hear(sayEditor.Text().trim()) } }),
      ])
    )]
    for (const w of Object.keys(pron.user).sort()) {
      rows.push(ui.settingsRow(
        { id: "pron-" + w, title: w, description: "→ " + pron.user[w] },
        ui.row({ gap: 8 }, [
          ui.button({ text: tr("settings.pron.hear"), size: "small", disabled: !st.online, onPress: () => { hear(w) } }),
          ui.button({ text: tr("settings.pron.remove"), size: "small", disabled: !st.online, onPress: () => { changePron({ remove: [w] }) } }),
        ])
      ))
    }
    return rows
  }

  // ---- plugin updates: look for a newer release on GitHub; install it only after the user presses the button
  let upd = { state: "idle", latest: "" } // idle | checking | uptodate | available | updating | done | failed
  const parseVer = (v) => {
    const m = /^v?(\d+)\.(\d+)\.(\d+)$/.exec(String(v || "").trim())
    return m ? [+m[1], +m[2], +m[3]] : null
  }
  const isNewer = (a, b) => {
    for (let i = 0; i < 3; i++) { if (a[i] !== b[i]) return a[i] > b[i] }
    return false
  }
  // voice_update.py runs windowless, so only its exit code comes back: 0 ok/up to date, 10 newer exists, 2..5 problems
  const runUpdater = async (args, timeout) => {
    return await Process.RunAsync({ program: PYTHON, args: [UPDATER].concat(args), cwd: DIR, timeout })
  }

  const checkUpdate = async () => {
    if (upd.state === "checking" || upd.state === "updating") return
    upd = { state: "checking", latest: "" }
    touch()
    let state = "failed"
    let latest = ""
    try {
      const r = await Http.FetchAsync({ url: "https://api.github.com/repos/" + REPO + "/releases/latest", method: "GET", timeout: 20 })
      if (r.ok && r.json && r.json.tag_name) {
        latest = String(r.json.tag_name)
        const a = parseVer(latest), b = parseVer(VERSION)
        state = a && b && isNewer(a, b) ? "available" : "uptodate"
      }
    } catch (e) {}
    if (state === "failed") {
      // no answer (no release yet, or the plugin may not reach GitHub): let the updater script ask
      let out = null
      try { out = await runUpdater(["check"], 40) } catch (e) {}
      if (out && out.code === 10) { state = "available"; latest = "" }
      else if (out && out.code === 0) state = "uptodate"
      else Toast.Error(tr("toast.title"), tr("toast.updatenet"))
    }
    upd = { state: state === "failed" ? "idle" : state, latest }
    touch()
  }

  const doUpdate = async () => {
    if (upd.state !== "available") return
    const latest = upd.latest
    upd = { state: "updating", latest }
    touch()
    let out = null
    try { out = await runUpdater(latest ? ["apply", latest] : ["apply"], 900) } catch (e) {}
    startedService = false // the installer stops the voice service; it starts again on use
    if (out && out.code === 0) {
      upd = { state: "done", latest }
      Toast.Success(tr("toast.title"), tr("toast.updated"))
    } else {
      upd = { state: "failed", latest }
      Toast.Error(tr("toast.title"), out && out.code === 3 ? tr("toast.updatenet") : tr("toast.updatefail"))
    }
    touch()
  }

  const updateStatus = () => {
    switch (upd.state) {
      case "checking": return tr("settings.update.checking")
      case "uptodate": return tr("settings.update.uptodate")
      case "available": return upd.latest ? tr("settings.update.available") + " " + upd.latest.replace(/^v/, "") : tr("settings.update.availableunknown")
      case "updating": return tr("settings.update.updating")
      case "done": return tr("settings.update.done")
      case "failed": return tr("settings.update.failed")
      default: return ""
    }
  }
  const updateButtons = () => {
    const busy = upd.state === "checking" || upd.state === "updating"
    const list = [ui.button({ text: tr("settings.update.check"), size: "small", disabled: busy || upd.state === "done", loading: upd.state === "checking", onPress: () => { checkUpdate() } })]
    if (upd.state === "available" || upd.state === "updating") {
      list.push(ui.button({
        text: upd.latest ? tr("settings.update.button") + " " + upd.latest.replace(/^v/, "") : tr("settings.update.buttonunknown"),
        size: "small", variant: "primary", disabled: upd.state === "updating", loading: upd.state === "updating", onPress: () => { doUpdate() },
      }))
    }
    return list
  }

  const refreshState = async () => {
    const r = await api("GET", "/state", undefined, 3)
    const prev = JSON.stringify(st)
    if (r.ok && r.json) {
      st = { online: true, autoSpeak: !!r.json.auto_speak, speaking: !!r.json.speaking, recording: !!r.json.recording, voice: r.json.voice || "", speed: Number(r.json.speed) || 1 }
    } else {
      st = { online: false, autoSpeak: false, speaking: false, recording: false, voice: "", speed: st.speed }
    }
    if (st.online && !speedShown) { speedEditor.SetText(String(st.speed)); speedShown = true } // show the saved speed once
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
      entries: [
        { id: "voice", title: tr("settings.voice"), description: tr("settings.voice.desc"), keywords: tr("settings.voice.keywords") },
        { id: "speed", title: tr("settings.speed"), description: tr("settings.speed.desc"), keywords: tr("settings.speed.keywords") },
        { id: "pron", title: tr("settings.pron"), description: tr("settings.pron.desc"), keywords: "pronunciation pronúncia pronunciación words palavras dictionary dicionário keywords" },
        { id: "update", title: tr("settings.update"), description: tr("settings.update.desc"), keywords: "update upgrade version release github atualizar versão actualizar" },
      ],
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
            { id: "speed", title: tr("settings.speed"), description: tr("settings.speed.desc") },
            ui.row({ gap: 8 }, [
              ui.field({ editor: speedEditor, size: "small", w: 70, disabled: !st.online, onSubmit: (ev) => { applySpeed(ev.text, true) } }),
              ui.button({ text: tr("settings.apply"), size: "small", disabled: !st.online, onPress: () => { applySpeed(speedEditor.Text(), false) } }),
              ui.button({ text: tr("settings.pron.hear"), size: "small", disabled: !st.online, onPress: () => { applySpeed(speedEditor.Text(), true) } }),
            ])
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
        ].concat(pronRows(), [
          ui.settingsRow(
            {
              id: "update", title: tr("settings.update"),
              description: tr("settings.update.installed") + " " + VERSION + (updateStatus() ? " · " + updateStatus() : "") + ". " + tr("settings.update.desc"),
            },
            ui.row({ gap: 8 }, updateButtons())
          ),
        ])),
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
      if (!st.online) pronLoaded = false
      if (st.online) { await loadVoices(); await loadPron(); await speakNewResponse() }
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
