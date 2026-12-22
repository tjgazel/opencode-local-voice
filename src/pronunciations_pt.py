"""More spoken respellings of English tech words, for the Brazilian Portuguese voices (Kokoro pt-br).

NOT YET CHECKED BY EAR. These were written by applying the rules below, which come from the lists that were already
tested (tts-ptbr, dizione-ptbr and ours), and each one was checked against the phonemes Kokoro makes from it (no
English "a", no soft "g" where a hard one is meant). Listen to the ones you use and fix what sounds off; your own
"pronunciations" in voice_config.json always win. This table is the LAST resort: every other list wins over it.

The rules (how a Brazilian says an English word, written the way Portuguese is spelled):

  1. A word that ends in a consonant gets an "i" after it: push -> púchi, script -> scrípti, log -> lógui, app -> épi.
  2. English sounds, in Portuguese letters:   ch = "ch"   j / ge = "j"   sh = "ch"   th = "t" or "f"
     hard c / k before e or i = "qu" (clique -> clíqui)    hard g before e or i = "gu" (bug -> bâgui)
  3. Vowels:   long a -> "êi"  (base -> bêisi)     long i -> "ái" (type -> táipi)    long o -> "ôu" (node -> nôudi)
              ow / ou -> "áu" (cloud -> cláudi)    long u / ew -> "iú" (new -> niú)  oo -> "u"    ee / ea -> "i"
              er / ir / ur -> "er" / "ér"           -ing -> "-in"    -ware -> "-uér"
  4. w -> "u"   y (at the start) -> "i"   h (at the start) -> "r" or "rr" (hook -> rrúqui)   x -> "cs"   qu -> "qu"
  5. Accent marks the stressed syllable: acute (á é ó) for open sounds, circumflex (â ê ô) for closed ones.
  6. Acronyms are spelled by their Portuguese letter names: api -> "á pê í", url -> "u érre éli".
  7. A plural adds "s" to the respelling (the table below does it for the words that need it).
"""

LEARNED = {
    # ---- git and code hosting
    "repo": "rípou", "fork": "fórqui", "clone": "clôuni", "stash": "stéchi", "rebase": "rribêisi",
    "checkout": "chéquiáute", "pipeline": "páipelain", "workflow": "uôrqueflôu", "issue": "íchiu", "hotfix": "rótifícs",
    "release": "rilíssi", "tag": "tégui", "patch": "péchi", "revert": "rivérti", "reset": "rissêti",
    "upstream": "apstrími", "staging": "istêijin", "lint": "línti", "linter": "línter", "refactor": "rifáctor",
    "monorepo": "mónorípou", "opensource": "ôupen sórsi", "open source": "ôupen sórsi", "review": "rrivíu",
    "reviewer": "rrivíuer", "diff": "dífi", "git": "guíti",
    # ---- programming
    "debug": "dibâgui", "debugger": "dibâguer", "debugging": "dibâguin", "compiler": "compáiler",
    "parser": "párser", "runtime": "rântaimi", "bundle": "bândol", "async": "assínqui", "await": "uêiti",
    "promise": "prómissi", "callback": "cólbéqui", "middleware": "mídiluér", "endpoint": "êndpóinti",
    "payload": "pêilôudi", "header": "rréder", "headers": "rréders", "footer": "fúter", "snippet": "snípeti",
    "stack": "stéqui", "thread": "trédi", "threads": "trédis", "queue": "quiú", "socket": "sóquete", "webhook": "uébrúqui",
    "hook": "rrúqui", "hooks": "rrúquis", "regex": "rréjecs", "yaml": "iâmou", "markdown": "márcdáun",
    "dataset": "dêitaséti", "benchmark": "bêntchimárqui", "default": "difóuti", "setup": "sétâpi", "config": "cônfigui",
    "settings": "séttins", "mock": "móqui", "fixture": "fíquischer", "coverage": "cóverij", "formatter": "fórmater",
    "prettier": "prítier", "eslint": "eslínti", "embedding": "embédin", "embeddings": "embédins", "stream": "istrími",
    "agent": "êijent", "agents": "êijents", "skills": "squíls", "commits": "cómitis", "builds": "bíldis",
    "bugs": "bâguis", "branches": "brénchis", "install": "instól", "installer": "instóler", "uninstall": "anínstol",
    "testing": "téstin", "placeholder": "plêisrrôuder", "inputs": "ínputis", "output": "áutputi",
    # ---- infrastructure
    "server": "sérver", "servers": "sérvers", "client": "cláient", "clients": "cláients", "proxy": "próqui",
    "cluster": "clâster", "host": "rôusti", "localhost": "lôucalrôusti", "docker": "dóquer", "kubernetes": "cubernétis",
    "nginx": "ênjinécs", "redis": "rédis", "postgres": "pôustgrés", "postgresql": "pôustgrés ésse quê éli",
    "mongodb": "môngo dê bê", "backup": "béquiapi", "backups": "béquiapis", "restore": "ristór", "rollback": "rrôlbéqui",
    "timeout": "táimiáute", "retry": "ritrái", "fallback": "fólbéqui", "uptime": "âptáimi", "downtime": "dáuntáimi",
    "password": "péssuórdi", "username": "iúzernêimi", "oauth": "ôuót", "serverless": "sérverlési", "firewall": "fáirruól",
    "bash": "béchi", "powershell": "páuerchél", "curl": "cérl", "pip": "pípi", "venv": "vêenvi", "pytest": "páitést",
    "aws": "êi dáblio ésse", "vercel": "vérssel", "netlify": "nétlifái", "firebase": "fáirbêisi",
    "supabase": "supabêisi", "cloudflare": "cláudiflér",
    # ---- stacks and tools
    "node": "nôudi", "nodejs": "nôudi jêi ésse", "npm": "ême pê ême", "yarn": "iárn", "webpack": "uébpéqui",
    "react": "riáqui", "tailwind": "têiluíndi", "bootstrap": "butistrépi", "ruby": "rrúbi", "rust": "rrâsti",
    "golang": "gôulêngui", "swift": "suífti", "kotlin": "cótlin", "sass": "séssi", "django": "djângo",
    "vscode": "vê ésse côude", "chatgpt": "chéti jê pê tê", "openai": "ôupen ei ái", "stripe": "istráipi",
    "slack": "isléqui", "notion": "nôuchion", "figma": "fígma", "discord": "discórdi", "jira": "jíra",
    # ---- acronyms (spelled by their Portuguese letter names)
    "sdk": "ésse dê cá", "ui": "iú ái", "ux": "iú écs", "ide": "ái dê e", "html": "agá tê ême éli", "css": "cê ésse ésse",
    "sql": "ésse quê éli", "http": "agá tê tê pê", "https": "agá tê tê pê ésse", "ssh": "ésse ésse agá",
    "cpu": "cê pê u", "gpu": "jê pê u", "llm": "éle éle ême", "gpt": "jê pê tê", "ci": "cê i",
    "apis": "á pê is", "urls": "u érre élis", "jsx": "jóta ésse écs", "tsx": "tê ésse écs",
    # ---- interface and everyday computing
    "desktop": "déscitópi", "mobile": "môubail", "tablet": "tábleti", "touch": "tâchi", "scroll": "iscrôu",
    "click": "clíqui", "clicks": "clíquis", "hover": "rrôver", "drag": "drégui", "swipe": "uáipi", "theme": "tími",
    "emoji": "imôji", "pixel": "píquissel", "pixels": "píquisseis", "font": "fónti", "fullscreen": "fulscrín",
    "screenshot": "iscrinchóti", "screenshots": "iscrinchótis", "popup": "pópâpi", "toast": "tôusti", "banner": "bâner",
    "slider": "sláider", "checkbox": "chéquibócs", "dropdown": "drópdáun", "modal": "môudal", "tooltip": "tultípi",
    "toggle": "tógol", "button": "bâton", "buttons": "bâtons", "layout": "lêiaute", "template": "témplêiti",
    "templates": "témplêitis", "shortcut": "chortcâti", "shortcuts": "chortcâtis", "widget": "uíjeti", "dashboard": "déchibórdi",
    "mockup": "mócápi", "wireframe": "uáirfrêimi", "fullstack": "fulstéqui", "sidebar": "sáidibár",
    "workspace": "uôrquispêisi", "dark mode": "dárqui môudi", "bookmark": "búquimárqui", "newsletter": "niúsléter",
}
