#!/usr/bin/env bash
# Tests for prompt-router.sh: new-project and UI/UX prompts get a routing line. Run: bash scripts/prompt-router_test.sh
set -u
R="$(cd "$(dirname "$0")" && pwd)/prompt-router.sh"
FAIL=0
route() { # route <prompt> [env] -> new | ui | new+ui | none
  local out
  out="$(python3 -c 'import json,sys; print(json.dumps({"hook_event_name":"UserPromptSubmit","prompt":sys.argv[1]}))' "$1" | env ${2:-} bash "$R")"
  case "$out" in
    *"NEW PROJECT"*"touches UI/UX"*) echo new+ui ;;
    *"NEW PROJECT"*) echo new ;;
    *"touches UI/UX"*) echo ui ;;
    "") echo none ;;
    *) echo "bad:$out" ;;
  esac
}
expect() { # expect <new|ui|new+ui|none> <prompt> [env]
  local got; got="$(route "$2" "${3:-}")"
  if [ "$got" = "$1" ]; then echo "ok   - $1 <- $2"; else echo "FAIL - expected $1, got $got <- $2"; FAIL=1; fi
}
expect new    "voglio creare una nuova app per gestire le spese di casa"
expect new    "creami un'app per prenotare il padel"
expect new    $'Creami un\xe2\x80\x99app per le ricette'
expect new    "nuovo progetto: un gestionale per palestre"
expect new    "facciamo un sito per il ristorante di mio zio"
expect new    "ho un'idea per un gioco da tavolo online"
expect new    "partiamo da zero con un progetto di e-commerce"
expect new    "build me a new app that tracks habits"
expect new    "let's start a new project for invoicing"
expect new+ui "crea una nuova app con una interfaccia moderna"
expect ui     "migliora la UI della pagina profilo"
expect ui     "implementa la schermata di login"
expect ui     "rifai il design della dashboard"
expect ui     "fai un restyling della homepage"
expect ui     "propose a redesign of the settings screen"
expect none   "il test di login fallisce, sistemalo"
expect none   "fix the null pointer in the parser"
expect none   "rewrite this function from scratch"
expect none   "aggiorna la dipendenza di axios"
expect none   "/code-review high"
expect none   "crea una nuova app" PROMPT_ROUTER_OFF=1
got="$(printf 'not json' | bash "$R")"
if [ -z "$got" ]; then echo "ok   - unreadable input fails open"; else echo "FAIL - unreadable input: $got"; FAIL=1; fi
[ $FAIL -eq 0 ] && echo "all passed" || { echo "SOME FAILED"; exit 1; }
