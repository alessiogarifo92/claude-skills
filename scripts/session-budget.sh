#!/usr/bin/env bash
# Hook for the MAIN session (UserPromptSubmit and PostToolUse), installed by install.sh as
# ~/.claude/hooks/session-budget.sh and registered at user level by templates/cloud-setup-script.sh.
# A long orchestrator/manager session re-reads its whole context on every call, so its cost keeps growing. Past a
# threshold this tells the session to report it to the user when the current task/ticket closes and to propose a
# fresh session with a handover. It never opens, archives or blocks anything.
#   - UserPromptSubmit: once per step (context threshold, then every further step of cache reads)
#   - PostToolUse: each time a task closes (PR merged, issue closed, child session archived)
# Thresholds: SESSION_BUDGET_CONTEXT (200000 tokens of context), SESSION_BUDGET_CACHE_READ (100000000 tokens
# re-read from cache over the session), SESSION_BUDGET_STEP (50000000). Off switch: SESSION_BUDGET_OFF=1.
# Fails open: without python3 or with unreadable input it prints nothing.
set -u
input="$(cat)"
[ "${SESSION_BUDGET_OFF:-}" = "1" ] && exit 0
command -v python3 >/dev/null 2>&1 || exit 0
python3 -I -c '
import json, os, re, sys, tempfile
def env(n, d):
    try: return int(os.environ.get(n) or d)
    except ValueError: return d
try:
    d = json.loads(sys.argv[1])
    if d.get("agent_id"): sys.exit(0)  # a subagent is short-lived and cannot replace itself
    event = d.get("hook_event_name", "")
    if event == "PostToolUse":
        tool, ti = d.get("tool_name", ""), d.get("tool_input") or {}
        cmd = str(ti.get("command", ""))
        closed = (tool.endswith(("merge_pull_request", "archive_session"))
                  or (tool.endswith("issue_write") and ti.get("state") == "closed")
                  or (tool == "Bash" and re.search(r"\bgh (pr merge|issue close)\b|\bgh api\b.*(pulls/\d+/merge\b|\bstate=closed\b)", cmd)))
        if not closed: sys.exit(0)
    elif event != "UserPromptSubmit":
        sys.exit(0)
    reads, context = {}, 0
    with open(d["transcript_path"], encoding="utf-8", errors="replace") as f:
        for line in f:
            if "\"usage\"" not in line: continue
            try: r = json.loads(line)
            except ValueError: continue
            m = r.get("message") or {}
            u = m.get("usage")
            if not u or r.get("isSidechain"): continue
            reads[m.get("id") or len(reads)] = u.get("cache_read_input_tokens") or 0
            context = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
except (SystemExit, KeyboardInterrupt):
    raise
except Exception:
    sys.exit(0)
total = sum(reads.values())
max_context, max_read = env("SESSION_BUDGET_CONTEXT", 200000), env("SESSION_BUDGET_CACHE_READ", 100000000)
if context < max_context and total < max_read: sys.exit(0)
if event == "UserPromptSubmit":
    level = 1 + max(0, total - max_read) // max(1, env("SESSION_BUDGET_STEP", 50000000))
    sid = re.sub(r"[^A-Za-z0-9_-]", "", str(d.get("session_id", "")))
    state = os.path.join(tempfile.gettempdir(), "session-budget-" + sid)
    try:
        with open(state) as f: seen = int(f.read())
    except (OSError, ValueError): seen = 0
    if level <= seen: sys.exit(0)
    try:
        with open(state, "w") as f: f.write(str(level))
    except OSError: pass
msg = ("session-budget: this session has become expensive (context %dK tokens, %dM tokens re-read from cache). "
       "When the current task/ticket closes (now, if none is open), tell the user in visible text, in their language: "
       "that this session should be replaced, with these two numbers. Write the state on the ticket (done, open, next "
       "step, child sessions still running), give a ready-to-paste handover prompt and offer to open the new session "
       "(a manager on model sonnet) and archive this one. Do neither without the user'\''s yes."
       % (context // 1000, total // 1000000))
if event == "PostToolUse":
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
else:
    print(msg)
' "$input"
exit 0
