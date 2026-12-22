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
const T = (en: string, pt: string) => (PT ? pt : en)

const USAGE = T(
  "/voice status | server start|stop|restart|port <n> | replies on|off | silence | speed [0.5-2.0] | voice list|set <id> | pronunciation list|add|remove|hear | plugin check|update",
  "/voice status | server start|stop|restart|port <n> | replies on|off | silence | speed [0.5-2.0] | voice list|set <id> | pronunciation list|add|remove|hear | plugin check|update",
)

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
  if (r.code === -1 && !j) return { ok: false, message: T("Could not run the voice command: ", "Não consegui rodar o comando de voz: ") + r.err.trim() }
  if (a === "plugin") {
    if (b === "check") {
      if (!j) return { ok: false, message: T("Could not check for updates (no network?).", "Não consegui procurar atualizações (sem rede?).") }
      return j.newer
        ? { ok: true, message: T(`New version ${j.latest} available (installed ${j.current}). Run /voice plugin update`, `Versão nova ${j.latest} disponível (instalada ${j.current}). Rode /voice plugin update`) }
        : { ok: true, message: T(`Up to date (${j.current}).`, `Você está em dia (${j.current}).`) }
    }
    if (r.code === 0) return { ok: true, message: T("Updated. Quit and reopen OpenCode.", "Atualizado. Feche e abra o OpenCode.") }
    return { ok: false, message: r.code === 3 ? T("No network: could not reach GitHub.", "Sem rede: não consegui falar com o GitHub.") : T("The update did not finish; see update.log in the install folder.", "A atualização não terminou; veja o update.log na pasta de instalação.") }
  }
  if (!j) return { ok: false, message: T("No answer from the voice command.", "O comando de voz não respondeu.") + (r.err ? " " + r.err.trim() : "") }
  if (j.ok === false) return { ok: false, message: String(j.error || T("Failed.", "Falhou.")) }
  if (a === "status" || a === "info") {
    const state = j.running ? T(`running on port ${j.port}`, `rodando na porta ${j.port}`) : T(`stopped (port ${j.port})`, `parado (porta ${j.port})`)
    return { ok: true, message: T("Voice service ", "Serviço de voz ") + state + " · " + T("replies ", "respostas ") + (j.replies === "on" ? T("on", "ligadas") : T("off", "desligadas")) + " · " + T("voice ", "voz ") + (j.voice || "-") + " · v" + (j.version || "?") }
  }
  if (a === "server") {
    if (b === "stop") return { ok: true, message: T("Voice service stopped.", "Serviço de voz parado.") }
    if (b === "port") return { ok: true, message: T(`Port is now ${j.port}.`, `A porta agora é ${j.port}.`) }
    return { ok: true, message: T(`Voice service running on port ${j.port}.`, `Serviço de voz rodando na porta ${j.port}.`) }
  }
  if (a === "replies") return { ok: true, message: T("Spoken replies: ", "Respostas por voz: ") + (j.replies === "on" ? T("on", "ligadas") : T("off", "desligadas")) }
  if (a === "speed") return { ok: true, message: T("Speaking speed: ", "Velocidade da fala: ") + j.speed + (j.speed === 1 ? T(" (normal)", " (normal)") : "") }
  if (a === "silence") return { ok: true, message: T("Stopped speaking.", "Parei de falar.") }
  if (a === "voice") {
    if (b === "list") {
      const cur = String(j.current || "")
      const same = (j.voices || []).filter((v: string) => v.charAt(0) === cur.charAt(0))
      return { ok: true, message: T(`Voice: ${cur}. Same language: ${same.join(", ")}. (${(j.voices || []).length} in total; /voice voice set <id>)`, `Voz: ${cur}. Do mesmo idioma: ${same.join(", ")}. (${(j.voices || []).length} no total; /voice voice set <id>)`) }
    }
    return { ok: true, message: T("Voice: ", "Voz: ") + j.voice }
  }
  if (a === "pronunciation" || a === "pron") {
    const user = j.user || {}
    const keys = Object.keys(user)
    if (b === "hear") return { ok: true, message: T("Spoke: ", "Falei: ") + j.spoken }
    if (b === "list" || !b) {
      const list = keys.length ? keys.map((k) => `${k} → ${user[k]}`).join("; ") : T("none yet", "nenhuma ainda")
      return { ok: true, message: T(`Your pronunciations: ${list}`, `Suas pronúncias: ${list}`) + (j.builtin ? T(` (+${j.builtin} built in)`, ` (+${j.builtin} embutidas)`) : "") }
    }
    return { ok: true, message: T(`Saved. You have ${keys.length} of your own.`, `Salvo. Você tem ${keys.length} só suas.`) }
  }
  return { ok: true, message: T("Done.", "Pronto.") }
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
    const show = (variant: string, message: string) => context.ui.toast.show({ title: T("Local Voice", "Voz local"), message, variant, duration: 6000 })

    const execute = async (input?: string) => {
      const args = toArgs(input)
      if (args[0] === "help" || args[0] === "?") { show("info", USAGE); return }
      if (SLOW.has(args[0]) && !(args[0] === "plugin" && args[1] === "check") && !(args[0] === "server" && args[1] === "status")) {
        show("info", T("Working on it…", "Trabalhando nisso…"))
      }
      const long = args[0] === "plugin" && args[1] === "update"
      const r = await run(args, long ? 15 * 60_000 : 90_000)
      const d = describe(args, r)
      show(d.ok ? (args[0] === "plugin" && args[1] === "check" && /available|disponível/.test(d.message) ? "warning" : "success") : "error", d.message)
    }

    const palette = (id: string, title: string, input: string) => ({
      id: "voice." + id,
      title: T("Voice: ", "Voz: ") + title,
      group: T("Local Voice", "Voz local"),
      palette: true,
      run: () => { void execute(input) },
    })

    context.keymap.layer(() => ({
      mode: "global",
      commands: [
        {
          id: "voice.command",
          title: T("Voice: run a command (/voice …)", "Voz: rodar um comando (/voice …)"),
          group: T("Local Voice", "Voz local"),
          palette: true,
          slash: { name: "voice", arguments: true },
          run: (input?: string) => { void execute(input) },
        },
        palette("status", T("status", "estado"), "status"),
        palette("start", T("start the service", "iniciar o serviço"), "server start"),
        palette("stop", T("stop the service", "parar o serviço"), "server stop"),
        palette("restart", T("restart the service", "reiniciar o serviço"), "server restart"),
        palette("replies-on", T("spoken replies on", "ligar as respostas por voz"), "replies on"),
        palette("replies-off", T("spoken replies off", "desligar as respostas por voz"), "replies off"),
        palette("silence", T("stop speaking now", "parar de falar agora"), "silence"),
        palette("update-check", T("check for a plugin update", "procurar atualização do plugin"), "plugin check"),
        palette("update", T("update the plugin", "atualizar o plugin"), "plugin update"),
      ],
    }))
  },
})
