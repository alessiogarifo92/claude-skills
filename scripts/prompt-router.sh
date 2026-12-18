#!/usr/bin/env bash
# UserPromptSubmit hook for the MAIN session, installed by install.sh as ~/.claude/hooks/prompt-router.sh and
# registered at user level by templates/cloud-setup-script.sh (locally: the entry in settings.json).
# Skill choice is otherwise left to the model reading skill descriptions, and "crea una nuova app per X" was
# answered by writing code straight away: project-lifecycle (study, stack/cost, architecture, design phases) was
# never loaded, and the UI was built from a single improvised take. This hook reads the prompt and, when it matches,
# puts a short routing line next to it (stdout of a UserPromptSubmit hook becomes context for that turn):
#   - a new project/app (Italian or English phrasing)       -> invoke project-lifecycle first
#   - UI/UX implementation or redesign (Italian or English) -> project-lifecycle "UI/UX work": UX research + >=3 drafts
#     (also "improve the look" wording with no UI noun, e.g. "rendila più bella"; "design" of code, data or an API is not UI)
# Never blocks a prompt; prints nothing when nothing matches. Fails open without python3. Off switch: PROMPT_ROUTER_OFF=1.
set -u
input="$(cat)"
[ "${PROMPT_ROUTER_OFF:-}" = "1" ] && exit 0
command -v python3 >/dev/null 2>&1 || exit 0
python3 -c '
import json, re, sys
try:
    p = str(json.loads(sys.argv[1]).get("prompt") or "")
except Exception:
    sys.exit(0)
t = " " + p.lower().replace("\u2019", "\x27") + " "
# Slash commands and pasted tool output are not requests to route.
if t.strip().startswith("/"):
    sys.exit(0)
thing = r"(app|applicazione|applicazioni|progetto|progetti|sito|sito web|webapp|web app|gioco|videogioco|piattaforma|saas|gestionale|dashboard|bot|tool|servizio)"
new_project = [
    r"\bnuov[oaie] " + thing + r"\b",
    r"\b" + thing + r" nuov[oaie]\b",
    r"\b(crea|creare|creami|creiamo|costruisci|costruire|costruiamo|sviluppa|sviluppare|sviluppiamo|realizza|realizzare|realizziamo|fammi|facciamo|fare|progetta|progettare|progettiamo|avviare|avvia|iniziare|inizia|partire|parti)\s+(da zero\s+)?(un|una|uno|un\x27)\s?(nuov[oa]\s+)?(mia\s+|mio\s+)?" + thing + r"\b",
    r"\bda zero\b.*\b" + thing + r"\b|\b" + thing + r"\b.*\bda zero\b",
    r"\bidea (per|di) (un|una|un\x27)\s?" + thing + r"\b",
    r"\bnew (project|app|application|website|site|game|platform|saas|tool)\b",
    r"\b(build|create|make|start|develop|design) (me )?(a|an) (new )?(app|application|website|web app|webapp|site|game|platform|saas|tool)\b",
    r"\b(app|application|website|project|game) from scratch\b",
]
# one character of a short span that names no code thing ("rendi il codice più bello" is not UI work)
nocode = r"(?:(?!codic|code|funzion|function|query|test|script|class|metod|method|api|error|messag|log\b)[^.?!\n])"
ui = [
    r"\b(ui|ux|ui/ux|gui)\b",
    r"\binterfacc(ia|e)\b",
    r"\b(grafica|restyling|redesign|re-design|mockup|mock-up|wireframe|bozz[ae]|schermat[ae]|landing page|homepage|home page|tema grafico|palette|look and feel|look & feel)\b",
    r"\b(layout|front-?end|frontend)\b",
    r"\b(design|aspetto|stile) (dell[ae\x27 ]|del|della|dello|of the|for the)\b",
    r"\b(user interface|user experience|screen design|visual design)\b",
    # "improve the look" wording with no UI noun: an improvement verb on the look itself ...
    r"\b(migliora|migliorare|miglioriamo|rifai|rifare|rinnova|rinnovare|svecchia|svecchiare|modernizza|modernizzare|abbellisci|abbellire|cura|curare"
    r"|improve|polish|refresh|revamp|modernize|modernise|rework|redo|beautify|prettify)\s+(il |lo |la |l\x27|the |its |this )?"
    r"(design|look|aspetto|estetica|grafica|visuals|styling|appearance)\b",
    # ... "make it" + a looks-only adjective, unless the thing being made is code ...
    r"\b(rend\w*|fall[aoie]|fammel[aoie]|make)\b" + nocode + r"{0,40}?\b(bell[aoei]|carin[aoei]|accattivant[ei]|attraent[ei]|gradevol[ei]"
    r"|esteticamente|graficamente|visibilmente (più |piu )?miglior[ei]|nicer|prettier|more beautiful|more attractive|more appealing|better[- ]looking)\b",
    r"\bmake (it|this|that|them|the \w+( \w+)?) look\b",
    # ... or the look called ugly or dated.
    r"\b(design|grafica|app|applicazione|interfaccia|pagina|sito|aspetto|look)\b.{0,20}\b(è|e\x27|e|sembra) (brutt[aoei]|vecchi[aoei]|datat[aoei]|anonim[aoei]|sterile|scialb[aoei])\b",
    r"\b(design|app|page|screen|site|interface|layout)\b.{0,20}\b(is|looks|feels) (ugly|dated|outdated|bland|generic|boring|sterile)\b",
]
# "design"/"style" of code, data or an API is not UI work: drop those phrases before the UI check,
# so "migliora il design del database" stays quiet while "... e la UI" still routes.
not_ui = (r"\b(design|stile|style|aspetto)\s+(of the |of |del |dell\x27|dell |della |dello |dei |degli )?"
          r"(database|db|api|apis|schema|backend|back-end|codice|code|test|query|classi|classes|sistema|system|architettura|architecture)\b"
          r"|\b(database|db|api|schema|backend|system|software|code|class|data)\s+design\b|\bdesign patterns?\b|\bcode style\b")
t_ui = re.sub(not_ui, " ", t)
hit_new = any(re.search(r, t) for r in new_project)
hit_ui = any(re.search(r, t_ui) for r in ui)
out = []
if hit_new:
    out.append("prompt-router: this reads as a NEW PROJECT/APP. Before any code, repo, ticket or design, invoke the Skill "
               "`project-lifecycle` and run its phases with the user steering each gate: 1 idea + market/competitor study, "
               "2 tools & cost, 3 architecture, 3.5 design (UX research + at least 3 visual drafts), then tickets. "
               "If the user only asked a question about an existing project, ignore this line.")
if hit_ui:
    out.append("prompt-router: this touches UI/UX. Invoke the Skill `project-lifecycle` and follow \"UI/UX work\" "
               "(phase 3.5): UX market research with sources first, then at least 3 rough visual drafts "
               "(layout/format + palette + type) for the user to pick from, before any UI code. Exempt only a fix "
               "inside a direction already recorded in DESIGN.md that the user did not ask to rethink. Use `impeccable` for "
               "the direction, run `impeccable detect` on every draft, and score the drafts with "
               "`project-lifecycle/anti-generic-checklist.md`. A new screen, a redesign or a \"make it nicer\" request also "
               "gets a `design-critic` pass on the built result (a small tweak: the detector only).")
if out:
    print("\n".join(out))
' "$input"
exit 0
