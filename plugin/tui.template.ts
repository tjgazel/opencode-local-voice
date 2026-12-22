// Local Voice for the OpenCode terminal UI (the CLI): the /voice slash command.
// local-voice-cli-plugin (marker used by the uninstaller): installed into ~/.config/opencode/plugins/local-voice/tui.ts
// by the installer, generated from plugin/tui.template.ts (the install folder is filled in below).
//
// It gives the CLI what the Desktop has in Settings > Local Voice: the voice service (start, stop, restart, port),
// spoken replies, the voice, your own pronunciations and plugin updates. Type  /voice  and what you want:
//   /voice status | server start|stop|restart|port <n> | replies on|off | silence | speed [0.5-2.0] | voice list|set <id>
//   /voice pronunciation list|add <word> <how it sounds>|remove <word>|hear <text> | plugin check|update
// Each one runs voice_ctl.py from the install folder and shows the answer as a toast. Needs Bun (the CLI finds it).
import { Plugin } from "@opencode/plugin/tui"
import { spawn } from "node:child_process"
import { join } from "node:path"

const DIR: string = __VOICE_DIR__
const WIN = process.platform === "win32"
const PY = WIN ? join(DIR, ".venv", "Scripts", "python.exe") : join(DIR, ".venv", "bin", "python")
const CTL = join(DIR, "voice_ctl.py")

// ---- texts: English, and Portuguese when the system language is Portuguese
const lang = String(process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || Intl.DateTimeFormat().resolvedOptions().locale || "en")
const PT = /^pt/i.test(lang)
const ES = /^es/i.test(lang)
// English by default; Portuguese or Spanish when the system language is one of them (es falls back to English)
const T = (en: string, pt: string, es?: string) => (PT ? pt : ES ? (es ?? en) : en)

const HELP = T(
  [
    "Local Voice: type /voice and a command",
    "/voice status: is the voice service running, and the current settings",
    "/voice server start|stop|restart: turn the voice service on or off (it also starts by itself when needed)",
    "/voice server port 38300: change the service port",
    "/voice replies on|off: read the agent's replies aloud (on) or keep them silent (off)",
    "/voice silence: stop talking right now (replies stay as they were)",
    "/voice speed 1.2: speaking speed from 0.5 to 2.0 (1.0 is normal); alone it shows the current one",
    "/voice voice list: the available voices;  /voice voice set pm_alex  switches the voice",
    "/voice pronunciation list|add|remove|hear: your respellings for words the voice reads badly, e.g. /voice pronunciation add deploy diplói",
    "/voice plugin check|update: look for a newer version, or install it",
  ].join("\n"),
  [
    "Voz local: digite /voice e um comando",
    "/voice status: mostra se o serviço de voz está rodando e as configurações atuais",
    "/voice server start|stop|restart: liga ou desliga o serviço de voz (ele também liga sozinho quando precisa)",
    "/voice server port 38300: muda a porta do serviço",
    "/voice replies on|off: lê as respostas do agente em voz alta (on) ou deixa em silêncio (off)",
    "/voice silence: para de falar agora (as respostas continuam como estavam)",
    "/voice speed 1.2: velocidade da fala, de 0,5 a 2,0 (1,0 é o normal); sozinho mostra a atual",
    "/voice voice list: as vozes disponíveis;  /voice voice set pm_alex  troca a voz",
    "/voice pronunciation list|add|remove|hear: suas grafias para palavras que a voz lê mal, ex.: /voice pronunciation add deploy diplói",
    "/voice plugin check|update: procura uma versão nova, ou instala",
  ].join("\n"),
  [
    "Voz local: escribe /voice y un comando",
    "/voice status: muestra si el servicio de voz está en marcha y la configuración actual",
    "/voice server start|stop|restart: enciende o apaga el servicio de voz (también se enciende solo cuando hace falta)",
    "/voice server port 38300: cambia el puerto del servicio",
    "/voice replies on|off: lee las respuestas del agente en voz alta (on) o las deja en silencio (off)",
    "/voice silence: deja de hablar ahora (las respuestas siguen como estaban)",
    "/voice speed 1.2: velocidad del habla, de 0,5 a 2,0 (1,0 es lo normal); sin número muestra la actual",
    "/voice voice list: las voces disponibles;  /voice voice set pm_alex  cambia la voz",
    "/voice pronunciation list|add|remove|hear: tus escrituras para palabras que la voz lee mal, p. ej. /voice pronunciation add deploy diplói",
    "/voice plugin check|update: busca una versión nueva, o la instala",
  ].join("\n"),
)

// one example per command, shown after an error so the person sees how to type it
const USES: Record<string, [string, string, string]> = {
  speed: ["/voice speed 1.2   (0.5 to 2.0)", "/voice speed 1.2   (de 0,5 a 2,0)", "/voice speed 1.2   (de 0,5 a 2,0)"],
  server: ["/voice server start | stop | restart | port 38300", "/voice server start | stop | restart | port 38300", "/voice server start | stop | restart | port 38300"],
  replies: ["/voice replies on   or   /voice replies off", "/voice replies on   ou   /voice replies off", "/voice replies on   o   /voice replies off"],
  voice: ["/voice voice list   or   /voice voice set pm_alex", "/voice voice list   ou   /voice voice set pm_alex", "/voice voice list   o   /voice voice set pm_alex"],
  pronunciation: ["/voice pronunciation add deploy diplói   (also: list, remove, hear)", "/voice pronunciation add deploy diplói   (também: list, remove, hear)", "/voice pronunciation add deploy diplói   (también: list, remove, hear)"],
  plugin: ["/voice plugin check   or   /voice plugin update", "/voice plugin check   ou   /voice plugin update", "/voice plugin check   o   /voice plugin update"],
}
const KNOWN = new Set(["status", "info", "server", "replies", "silence", "speed", "voice", "pronunciation", "pron", "plugin", "help", "?"])

type Result = { code: number; out: string; err: string }

function run(args: string[], timeoutMs: number): Promise<Result> {
  return new Promise((resolve) => {
    let out = ""
    let err = ""
    let child: ReturnType<typeof spawn>
    try {
      child = spawn(PY, [CTL, ...args], { cwd: DIR, windowsHide: true })
    } catch (e) {
      resolve({ code: -1, out, err: String(e) })
      return
    }
    const timer = setTimeout(() => {
      try { child.kill() } catch {}
    }, timeoutMs)
    child.stdout?.on("data", (d) => { out += d })
    child.stderr?.on("data", (d) => { err += d })
    child.on("error", (e) => { clearTimeout(timer); resolve({ code: -1, out, err: String(e) }) })
    child.on("close", (code) => { clearTimeout(timer); resolve({ code: code ?? -1, out, err }) })
  })
}

// the command prints one JSON line (voice_update.py may print more lines: take the last JSON one)
function lastJson(text: string): any {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter((l) => l.startsWith("{"))
  for (let i = lines.length - 1; i >= 0; i--) {
    try { return JSON.parse(lines[i]) } catch {}
  }
  return null
}

// words, with "double quotes" keeping a phrase together
function words(input?: string): string[] {
  const out: string[] = []
  const re = /"([^"]*)"|(\S+)/g
  let m: RegExpExecArray | null
  while ((m = re.exec(String(input ?? "")))) out.push(m[1] !== undefined ? m[1] : m[2])
  return out
}

function describe(args: string[], r: Result): { ok: boolean; message: string } {
  const j = lastJson(r.out)
  const [a, b] = [args[0] || "status", args[1]]
  if (r.code === -1 && !j) return { ok: false, message: T("Could not run the voice command: ", "Não consegui rodar o comando de voz: ", "No pude ejecutar el comando de voz: ") + r.err.trim() }
  if (a === "plugin") {
    if (b === "check") {
      if (!j) return { ok: false, message: T("Could not check for updates (no network?).", "Não consegui procurar atualizações (sem rede?).", "No pude buscar actualizaciones (¿sin red?).") }
      return j.newer
        ? { ok: true, message: T(`New version ${j.latest} available (installed ${j.current}). Run /voice plugin update`, `Versão nova ${j.latest} disponível (instalada ${j.current}). Rode /voice plugin update`, `Versión nueva ${j.latest} disponible (instalada ${j.current}). Ejecuta /voice plugin update`) }
        : { ok: true, message: T(`Up to date (${j.current}).`, `Você está em dia (${j.current}).`, `Estás al día (${j.current}).`) }
    }
    if (r.code === 0) return { ok: true, message: T("Updated. Quit and reopen OpenCode.", "Atualizado. Feche e abra o OpenCode.", "Actualizado. Cierra y vuelve a abrir OpenCode.") }
    return { ok: false, message: r.code === 3 ? T("No network: could not reach GitHub.", "Sem rede: não consegui falar com o GitHub.", "Sin red: no pude conectar con GitHub.") : T("The update did not finish; see update.log in the install folder.", "A atualização não terminou; veja o update.log na pasta de instalação.", "La actualización no terminó; mira update.log en la carpeta de instalación.") }
  }
  if (!j) return { ok: false, message: T("No answer from the voice command.", "O comando de voz não respondeu.", "El comando de voz no respondió.") + (r.err ? " " + r.err.trim() : "") }
  if (j.ok === false) {
    let msg = String(j.error || T("Failed.", "Falhou.", "Falló."))
    if (a === "speed" && /speed must be/.test(msg)) msg = T("The speed must be a number from 0.5 to 2.0 (1.0 is normal).", "A velocidade deve ser um número de 0,5 a 2,0 (1,0 é o normal).", "La velocidad debe ser un número de 0,5 a 2,0 (1,0 es lo normal).")
    if (/^usage:/i.test(msg)) msg = T("That command is incomplete.", "Esse comando está incompleto.", "Ese comando está incompleto.")
    const use = USES[a === "pron" ? "pronunciation" : a]
    return { ok: false, message: msg + (use ? "\n" + T("Example: ", "Exemplo: ", "Ejemplo: ") + T(use[0], use[1], use[2]) : "") }
  }
  if (a === "status" || a === "info") {
    const state = j.running ? T(`running on port ${j.port}`, `rodando na porta ${j.port}`, `en marcha en el puerto ${j.port}`) : T(`stopped (port ${j.port})`, `parado (porta ${j.port})`, `detenido (puerto ${j.port})`)
    return { ok: true, message: T("Voice service ", "Serviço de voz ", "Servicio de voz ") + state + "\n" + T("Spoken replies: ", "Respostas por voz: ", "Respuestas por voz: ") + (j.replies === "on" ? T("on", "ligadas", "activadas") : T("off", "desligadas", "desactivadas")) + " · " + T("voice ", "voz ", "voz ") + (j.voice || "-") + " · " + T("speed ", "velocidade ", "velocidad ") + (j.speed != null ? Number(j.speed).toFixed(2).replace(/0$/, "") : "-") + " · v" + (j.version || "?") + "\n" + T("Type /voice help for the commands.", "Digite /voice help para ver os comandos.", "Escribe /voice help para ver los comandos.") }
  }
  if (a === "server") {
    if (b === "stop") return { ok: true, message: T("Voice service stopped. It starts again by itself the next time you use the voice.", "Serviço de voz parado. Ele liga sozinho de novo na próxima vez que você usar a voz.", "Servicio de voz detenido. Se enciende solo la próxima vez que uses la voz.") }
    if (b === "port") return { ok: true, message: T(`The service port is now ${j.port}. The service restarted on it.`, `A porta do serviço agora é ${j.port}. O serviço reiniciou nela.`, `El puerto del servicio ahora es ${j.port}. El servicio se reinició en él.`) }
    return { ok: true, message: T(`Voice service running on port ${j.port}.`, `Serviço de voz rodando na porta ${j.port}.`, `Servicio de voz en marcha en el puerto ${j.port}.`) }
  }
  if (a === "replies") {
    const on = j.replies === "on"
    return { ok: true, message: on
      ? T("Spoken replies ON: new replies will be read aloud.", "Respostas por voz LIGADAS: as próximas respostas serão lidas em voz alta.", "Respuestas por voz ACTIVADAS: las próximas respuestas se leerán en voz alta.")
      : T("Spoken replies OFF: replies stay silent. Use /voice replies on to hear them.", "Respostas por voz DESLIGADAS: as respostas ficam em silêncio. Use /voice replies on para ouvir.", "Respuestas por voz DESACTIVADAS: las respuestas quedan en silencio. Usa /voice replies on para oírlas.") }
  }
  if (a === "silence") return { ok: true, message: T("Stopped speaking. Spoken replies stay as they were.", "Parei de falar. As respostas por voz continuam como estavam.", "Dejé de hablar. Las respuestas por voz siguen como estaban.") }
  if (a === "speed") {
    const v = Number(j.speed).toFixed(2).replace(/0$/, "")
    return { ok: true, message: b === undefined
      ? T(`Speaking speed: ${v} (1.0 is normal). Change it with /voice speed 1.2`, `Velocidade da fala: ${v} (1,0 é o normal). Mude com /voice speed 1.2`, `Velocidad del habla: ${v} (1,0 es lo normal). Cámbiala con /voice speed 1.2`)
      : T(`Speaking speed set to ${v} (1.0 is normal). It applies to the next thing the voice says.`, `Velocidade da fala ajustada para ${v} (1,0 é o normal). Vale para a próxima fala.`, `Velocidad del habla ajustada a ${v} (1,0 es lo normal). Se aplica a lo siguiente que diga la voz.`) }
  }
  if (a === "voice") {
    if (b === "list") {
      const cur = String(j.current || "")
      const same = (j.voices || []).filter((v: string) => v.charAt(0) === cur.charAt(0))
      return { ok: true, message: T(`Voice: ${cur}. Same language: ${same.join(", ")}. (${(j.voices || []).length} in total; switch with /voice voice set <id>)`, `Voz: ${cur}. Do mesmo idioma: ${same.join(", ")}. (${(j.voices || []).length} no total; troque com /voice voice set <id>)`, `Voz: ${cur}. Del mismo idioma: ${same.join(", ")}. (${(j.voices || []).length} en total; cambia con /voice voice set <id>)`) }
    }
    if (b === "set") return { ok: true, message: T(`Voice changed to ${j.voice}. The speech and listening language follow the voice.`, `Voz trocada para ${j.voice}. O idioma da fala e da escuta acompanham a voz.`, `Voz cambiada a ${j.voice}. El idioma del habla y de la escucha siguen a la voz.`) }
    return { ok: true, message: T("Voice: ", "Voz: ", "Voz: ") + j.voice }
  }
  if (a === "pronunciation" || a === "pron") {
    const user = j.user || {}
    const keys = Object.keys(user)
    if (b === "hear") return { ok: true, message: T("Spoke: ", "Falei: ", "Dije: ") + j.spoken }
    if (b === "list" || !b) {
      const list = keys.length ? keys.map((k) => `${k} → ${user[k]}`).join("; ") : T("none yet (add one with /voice pronunciation add deploy diplói)", "nenhuma ainda (adicione com /voice pronunciation add deploy diplói)", "ninguna todavía (añade una con /voice pronunciation add deploy diplói)")
      return { ok: true, message: T(`Your pronunciations: ${list}`, `Suas pronúncias: ${list}`, `Tus pronunciaciones: ${list}`) + (j.builtin ? T(` (+${j.builtin} built in)`, ` (+${j.builtin} embutidas)`, ` (+${j.builtin} incluidas)`) : "") }
    }
    return { ok: true, message: (b === "add" ? T("Added. ", "Adicionada. ", "Añadida. ") : T("Removed. ", "Removida. ", "Quitada. ")) + T(`Your own pronunciations: ${keys.length}. They apply right away.`, `Pronúncias suas: ${keys.length}. Valem na hora.`, `Pronunciaciones tuyas: ${keys.length}. Se aplican al instante.`) }
  }
  return { ok: true, message: T("Done.", "Pronto.", "Listo.") }
}

// "/voice server restart" -> the arguments voice_ctl.py takes. Grouped forms are understood by voice_ctl.py itself.
function toArgs(input?: string): string[] {
  const w = words(input)
  return w.length ? w : ["status"]
}

const SLOW = new Set(["server", "plugin", "restart", "start"])

export default Plugin.define({
  id: "local-voice.cli",
  setup(context) {
    const show = (variant: string, message: string, duration = 8000) => context.ui.toast.show({ title: T("Local Voice", "Voz local", "Voz local"), message, variant, duration })

    const execute = async (input?: string) => {
      const args = toArgs(input)
      if (args[0] === "help" || args[0] === "?") { show("info", HELP, 30000); return }
      if (!KNOWN.has(args[0])) { show("warning", T(`"${args[0]}" is not a voice command.\n`, `"${args[0]}" não é um comando de voz.\n`, `"${args[0]}" no es un comando de voz.\n`) + HELP, 30000); return }
      if (SLOW.has(args[0]) && !(args[0] === "plugin" && args[1] === "check") && !(args[0] === "server" && args[1] === "status")) {
        show("info", T("Working on it…", "Trabalhando nisso…", "Trabajando en ello…"))
      }
      const long = args[0] === "plugin" && args[1] === "update"
      const r = await run(args, long ? 15 * 60_000 : 90_000)
      const d = describe(args, r)
      show(d.ok ? (args[0] === "plugin" && args[1] === "check" && /available|disponível/.test(d.message) ? "warning" : "success") : "error", d.message)
    }

    const palette = (id: string, title: string, input: string) => ({
      id: "voice." + id,
      title: T("Voice: ", "Voz: ", "Voz: ") + title,
      group: T("Local Voice", "Voz local", "Voz local"),
      palette: true,
      run: () => { void execute(input) },
    })

    context.keymap.layer(() => ({
      mode: "global",
      commands: [
        {
          id: "voice.command",
          title: T("Voice: type a command (/voice help lists them)", "Voz: digitar um comando (/voice help mostra a lista)", "Voz: escribir un comando (/voice help muestra la lista)"),
          group: T("Local Voice", "Voz local", "Voz local"),
          palette: true,
          slash: { name: "voice", arguments: true },
          run: (input?: string) => { void execute(input) },
        },
        palette("status", T("status", "estado", "estado"), "status"),
        palette("start", T("start the service", "iniciar o serviço", "iniciar el servicio"), "server start"),
        palette("stop", T("stop the service", "parar o serviço", "detener el servicio"), "server stop"),
        palette("restart", T("restart the service", "reiniciar o serviço", "reiniciar el servicio"), "server restart"),
        palette("replies-on", T("spoken replies on", "ligar as respostas por voz", "activar las respuestas por voz"), "replies on"),
        palette("replies-off", T("spoken replies off", "desligar as respostas por voz", "desactivar las respuestas por voz"), "replies off"),
        palette("silence", T("stop speaking now", "parar de falar agora", "dejar de hablar ahora"), "silence"),
        palette("speed-slow", T("speak slower (speed 0.9)", "falar mais devagar (velocidade 0,9)", "hablar más despacio (velocidad 0,9)"), "speed 0.9"),
        palette("speed-normal", T("normal speaking speed (1.0)", "velocidade normal da fala (1,0)", "velocidad normal del habla (1,0)"), "speed 1.0"),
        palette("speed-fast", T("speak faster (speed 1.2)", "falar mais rápido (velocidade 1,2)", "hablar más rápido (velocidad 1,2)"), "speed 1.2"),
        palette("voices", T("show the available voices", "ver as vozes disponíveis", "ver las voces disponibles"), "voice list"),
        palette("pronunciations", T("show my pronunciations", "ver minhas pronúncias", "ver mis pronunciaciones"), "pronunciation list"),
        palette("help", T("help: what each command does", "ajuda: o que cada comando faz", "ayuda: qué hace cada comando"), "help"),
        palette("update-check", T("check for a plugin update", "procurar atualização do plugin", "buscar una actualización del plugin"), "plugin check"),
        palette("update", T("update the plugin", "atualizar o plugin", "actualizar el plugin"), "plugin update"),
      ],
    }))
  },
})
