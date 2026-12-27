#!/usr/bin/env bash
# Tests for project-lifecycle/design-distinct.py. Run: bash scripts/design-distinct_test.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/distinct-test.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
FAIL=0
S="$ROOT/project-lifecycle/design-distinct.py"
d() { printf '{"name":"%s","ground":"%s","accent":"%s","display":"%s","body":"%s","nav":"%s"%s}' "$@"; }
run() { # run <expected exit> <desc> <grep pattern or ""> <drafts json> [portfolio]
  printf '%s' "$4" > "$TMP/d.json"
  out="$(python3 "$S" "$TMP/d.json" --portfolio "${5:-$TMP/p.json}" 2>&1)"; code=$?
  if [ "$code" = "$1" ] && { [ -z "$3" ] || grep -q -- "$3" <<<"$out"; }; then echo "ok   - $2"
  else echo "FAIL - $2 (exit $code): $out"; FAIL=1; fi
}
echo '{"shipped":[{"date":"2026-01-01","ground":"#ffffff","accent":"#4338ca","display":"Gloock","body":"Source Sans 3","nav":"top-tabs"}]}' > "$TMP/p.json"

A="$(d A '#101418' '#c9f25e' Anybody Figtree sidebar '')"
B="$(d B '#1f6f5c' '#ff7ab6' Bungee Karla single-screen '')"
C="$(d C '#ffffff' '#d9480f' Alumni Sora cards-home '')"
run 0 "three distinct drafts pass" "0 findings" "[$A,$B,$C]"
run 2 "fewer than three drafts" "at least 3" "[$A,$B]"
run 2 "cream ground is spent" "cream/paper ground" "[$A,$B,$(d C '#f6f1e7' '#d9480f' Alumni Sora cards-home '')]"
run 2 "default face" "model default" "[$A,$B,$(d C '#ffffff' '#d9480f' Fraunces Sora cards-home '')]"
run 2 "shipped display face" "already shipped" "[$A,$B,$(d C '#ffffff' '#d9480f' Gloock Sora cards-home '')]"
run 2 "repeats a shipped app" "repeats the 2026-01-01" "[$A,$B,$(d C '#ffffff' '#3b2fb0' Alumni Sora top-tabs '')]"
run 2 "palette swap between drafts" "not two directions" "[$A,$B,$(d C '#101418' '#d9480f' Alumni Sora sidebar '')]"
run 2 "all drafts light" "dark or saturated" "[$(d A '#ffffff' '#c9f25e' Anybody Figtree sidebar ''),$(d B '#eef2ff' '#ff7ab6' Bungee Karla single-screen ''),$C]"
run 2 "two bottom-tab drafts" "bottom tabs" "[$(d A '#101418' '#c9f25e' Anybody Figtree bottom-tabs ''),$(d B '#1f6f5c' '#ff7ab6' Bungee Karla bottom-tabs ''),$C]"
run 0 "a pinned brand is waived" "0 findings" "[$A,$B,$(d C '#f6f1e7' '#d9480f' Fraunces Inter cards-home ',"pinned":"existing brand"')]"
run 1 "bad colour" "bad input" "[$(d A 'red' '#c9f25e' Anybody Figtree sidebar '')]"
run 1 "unknown nav" "bad input" "[$(d A '#101418' '#c9f25e' Anybody Figtree tabs '')]"
run 1 "broken json" "bad input" "[{"
run 0 "real portfolio parses and accepts a fresh set" "0 findings" "[$A,$B,$C]" "$ROOT/project-lifecycle/design-portfolio.json"
exit $FAIL
