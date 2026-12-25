#!/usr/bin/env bash
# Tests for session-budget.sh.
set -u
here="$(cd "$(dirname "$0")" && pwd)"; tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
fail=0
check() { local n="$1"; shift; if "$@"; then echo "ok   - $n"; else echo "FAIL - $n"; fail=1; fi; }
transcript() { # transcript <file> <cache_read> <calls>; each call is written twice, as Claude Code does per content block
  : > "$1"
  for i in $(seq "$3"); do
    l="{\"message\":{\"id\":\"m$i\",\"usage\":{\"input_tokens\":1,\"cache_read_input_tokens\":$2,\"cache_creation_input_tokens\":0}}}"
    printf '%s\n%s\n' "$l" "$l" >> "$1"
  done
}
run() { printf '%s' "$1" | TMPDIR="$tmp" bash "$here/session-budget.sh"; }
prompt() { run "{\"hook_event_name\":\"UserPromptSubmit\",\"session_id\":\"$1\",\"transcript_path\":\"$2\"}"; }
tool() { run "{\"hook_event_name\":\"PostToolUse\",\"session_id\":\"s\",\"transcript_path\":\"$1\",\"tool_name\":\"$2\",\"tool_input\":$3}"; }
transcript "$tmp/small" 50000 3; transcript "$tmp/big" 250000 3; transcript "$tmp/dup" 30000000 2
check "small session stays silent" test -z "$(prompt a "$tmp/small")"
check "large context warns" grep -q "context 250K" <<<"$(prompt b "$tmp/big")"
check "same step warns only once" test -z "$(prompt b "$tmp/big")"
check "repeated lines of one call are counted once" grep -q " 60M tokens re-read" <<<"$(SESSION_BUDGET_CACHE_READ=1 prompt c "$tmp/dup")"
check "closing a PR warns" grep -q additionalContext <<<"$(tool "$tmp/big" Bash '{"command":"gh api -X PUT repos/o/r/pulls/3/merge"}')"
check "closing an issue through MCP warns" grep -q additionalContext <<<"$(tool "$tmp/big" mcp__github__issue_write '{"state":"closed"}')"
check "an ordinary command stays silent" test -z "$(tool "$tmp/big" Bash '{"command":"ls"}')"
check "a subagent stays silent" test -z "$(run "{\"hook_event_name\":\"UserPromptSubmit\",\"agent_id\":\"x\",\"transcript_path\":\"$tmp/big\"}")"
check "unreadable input fails open" test -z "$(run 'not json')"
check "off switch" test -z "$(SESSION_BUDGET_OFF=1 prompt d "$tmp/big")"
[ $fail = 0 ] && echo "all passed"
exit $fail
