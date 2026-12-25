---
name: orchestrating-agents
description: Use when dispatching any subagent or coordinating multi-phase work (research → plan → implement → verify → deploy) — covers picking the model for the task, writing the dispatch brief, and verifying each agent's report before the next phase.
version: 2.15.0
---

# Orchestrating Agents

**Run on:** main · effort high — the orchestrator keeps the session's model, sonnet where possible ("The orchestrator's own model" below); the judgment is bought from opus agents, not by keeping the whole orchestration on opus.

**Pairs with:** `direct-execution` (decides *whether* to delegate; this skill decides *how*), `cross-verification` (blind panels and the critic), `autonomous-workflow` (the stage map that calls the agents), `subagent-driven-development` and `multi-agent-brainstorm` (parallel dispatch shapes).

## Overview

The main session is the **orchestrator**: it owns decisions, verification, git, and the user relationship. Agents execute one scoped job each and report back in a fixed structure; the orchestrator verifies every report **before** building the next phase on it. Delegation transfers work, never accountability.

This skill governs HOW to orchestrate once `direct-execution`'s decision tree says delegation buys something. It does not change WHEN to delegate — direct execution stays the default for linear tasks.

## Workflow phases — who does what, on which model

`autonomous-workflow` holds the full stage map with gates; this table is the delegation view.

| Phase | Who | Model · effort |
|---|---|---|
| 1. Brainstorming / design decisions | Main session, with the user (`brainstorming`; `ticket-interrogation` when a decided direction still has open decisions and must become a ticket). The call is never delegated — decisions need the user, and `ticket-interrogation` needs AskUserQuestion, which no agent has. For high-stakes questions, `cross-verification` Mode A gathers blind parallel proposals (`architect`, `researcher`, `marketing-strategist`, UI/UX `general-purpose`) and a `critic` compares them — the user still decides | main session · `architect`/`critic` opus·high, others sonnet |
| 2. Data gathering | `researcher` (external facts, docs, feasibility); `Explore` (locating things in the codebase) | sonnet·medium / haiku·low |
| 3. Planning | Main session (`writing-plans` only for real multi-step work); `architect` as second opinion on L3 designs; user approves the plan | main session (on opus for a real design; a sonnet session asks `architect`) |
| 4. Implementation | Direct by default (`test-driven-development`). Delegate one whole scoped piece: `implementer` (feature+tests), `quick-debugger` (localized bug), `refactor-optimizer` (behavior-preserving cleanup); independent tickets in parallel via `subagent-driven-development`; `executing-plans` when a written plan drives it | `implementer` opus·high; `quick-debugger` opus·high; `refactor-optimizer` opus·medium |
| 5. Verification | `test-runner` runs suites/lint (keeps logs out of context); `verifier` re-derives a gating claim blind; orchestrator re-checks (gate below); manual browser check with the user per global rules | haiku·low / sonnet·medium + main session |
| 6. Review | `requesting-code-review` decides; level-gated per `cross-verification` (L1 `reviewer` alone; L2 + the relevant lens; L3 `reviewer` + `security-auditor` + `architect` in parallel and a `critic` reconciling, Mode C); `receiving-code-review` governs the feedback; `design-critic` on the running app for a new screen, a redesign or a "make it nicer" request ("Visible UI tickets" below) | opus·high |
| 7. Deploy / closing | Main session decides and does all git (sonnet is enough for the git and ticket bookkeeping; the go/no-go is judged on opus: a sonnet session hands the audit evidence to `critic`). `release-auditor` + `security-auditor` + `verifier` gate the deploy (`deploy-readiness`); `github-ops` only for mechanical follow-through once every decision is made | main session + sonnet·high / haiku·low |
| 8. Launch / marketing | `marketing-strategist` drafts 2+ variants, `critic` red-teams (`cross-verification` Mode F); the user approves anything external | opus·medium |

## Model policy

Three tiers, plus effort. The `model:` and `effort:` in each agent's frontmatter encode this; override per dispatch only with a reason.

- **opus** — judgment where a wrong call is expensive and not caught by a test: architecture, review, security, critique, marketing positioning, and the main session's own decisions; and **writing new product code** (`implementer`, a child session implementing a feature or a non-trivial fix), because design quality inside the code (structure, naming, edge cases the spec missed) is exactly what tests do not catch. Effort high (medium for copy).
- **sonnet** — work that writes no code: coordination, research synthesis (`researcher`), re-deriving a claim (`verifier`), release audit (`release-auditor`), docs, playtest and other agents driving the app, bringing a PR back to green **when the fix touches no code** (re-run CI, merge main, update a branch), and content that is pure data checked by a tool (a level stage the solver accepts) **with zero edits to source code or tests**. Effort medium for research/verify.
- **Code-writing rule (no exception for size or for a passing check).** Whoever edits source or test code — a feature, a mechanic, a bug fix however small, a refactor, a CI fix that changes code — runs on **opus**: `implementer` (also for bug fixes and refactors; `quick-debugger` and `refactor-optimizer` are opus too) or a session created with `model: "opus"`. A passing test does not make sonnet-written code acceptable: tests do not catch structure, naming or the edge case the spec missed. A session **cannot change its own model**, so the decision is taken at dispatch: a ticket that will touch code → the session is opened on opus; a ticket that looks code-free but turns out to need code → the sonnet session **stops writing**, dispatches `implementer` (opus) with the exact scope in its brief and verifies the report, or asks the user for `/model opus`. A sonnet session or agent never types the code itself. Verify the serving model with `get_session` (`session_context.model`, `last_served_model`) before the first code edit of any child session.
- **Pass `model` to `general-purpose`, `claude` and `Plan`:** they inherit the session's model, so from an opus session they run on opus by default.
- **haiku** — mechanical jobs with a narrow contract: run-and-report (`test-runner`), locate-and-point (`Explore`), convention-following git/GitHub ops (`github-ops`). Effort low.
- **main session (no delegation)** — design decisions, ambiguity resolution, anything destructive or user-facing, all git state changes.

### The orchestrator's own model

The orchestrator's tokens are the most expensive in the workflow: it lives longest, its context is the biggest, and every check-in, report and verification re-reads all of it. So **the orchestrating session runs on sonnet wherever its work is coordination**, exactly as an agent would: dispatching, writing briefs, verifying reports (re-running the narrowest test, skimming a diff), git and ticket bookkeeping, labels, check-ins, managing child sessions, relaying a user gate. A deterministic check catches its mistakes there, and the judgment it needs is bought from the opus agents (`architect`, `critic`, `reviewer`, `security-auditor`, `implementer`): for a review, a security or architecture question or a go/no-go, a sonnet session **dispatches the agent**, never only invokes the skill.

**A skill's `model: opus` applies only when the user types `/name`.** When Claude invokes the skill itself (the usual case) the session keeps its model, and in auto mode even `/name` may; so loading `security-review` or `architecture-review` in a sonnet session buys nothing. Where the field does apply, that turn re-reads the whole conversation uncached. An interactive decision phase (`brainstorming`, `ticket-interrogation`, architecture or design with the user) therefore starts in a session **opened on opus**. (**Why:** verified on Claude Code 2.1.358, 25 Dec 2026: Skill-tool invocation of a `model: opus` skill from a sonnet session was served by sonnet, `/name` by opus.) The coordination skills (this one, `autonomous-workflow`, `project-lifecycle`, `subagent-driven-development`, `multi-agent-brainstorm`, `requesting-code-review`) set no model.

The orchestrator stays on **opus** only while it is itself the one doing opus work across many turns: writing new product code directly (`direct-execution` of a feature), or an interactive decision phase with the user (idea, architecture, design, a ticket interview).

The model cannot change its own session model (`/model` is a user command), so:

- **A manager opened with `create_session`** gets `model: "sonnet"` unless it will write product code itself.
- **In an interactive session**, change model by **starting a new session** at the phase boundary (state on the ticket first), not with `/model` mid-conversation: each model has its own cache, so a switch re-writes the whole context (at 200K, sonnet and back to opus pays off only after some 50 calls). Propose `/model` only while the context is still small. Check the model actually serving with `get_session` (`session_context.model`, `external_metadata.last_served_model`), never from memory.
- **Under `autonomous-workflow`**, the conductor checks its own model at the start and at each stage boundary, and makes the same proposal at the next user gate rather than stopping for it.
- **Why:** on 17 Nov 2026 a manager session on opus spent its turns dispatching and verifying, and suggested on its own "Per non consumare il budget ti propongo di fare il prossimo con sonnet dove possibile"; the coordination skills also carried `model: opus`, so each time one was loaded a sonnet session was lifted to opus for the rest of that turn.

Model choice is the smaller lever: on mix-splash the most expensive work (playtest) already ran on sonnet; context size and the number of parallel sessions moved the cost far more, so opus for code is affordable only with the Token budget below in force. Escalate a sonnet agent to opus (via the `model` parameter) when its task turns out to be a judgment call rather than bounded work, and never let one write code. Drop to haiku only for a truly trivial job. Per-skill and per-agent recommendations: `README.md`. Announce model + effort at launch per the global CLAUDE.md rule.

## Token budget

Every request re-reads the whole context, so cost grows with **context size × number of calls**, not with the size of the task. One long session that plays, polls or loops costs far more than the same work split into short ones.

- **Child sessions take the model policy too.** A session opened with `create_session` inherits the caller's model unless `model` is passed, so pass it every time. Opus (`model: "opus"`) for **any session that will write code** (a mechanic, UI, `src/core` rules, any bug fix or refactor, a stage that introduces a new element/mechanic) or runs a decision phase with the user (design, architecture) — **at most 2 opus code sessions at once**; when the ticket is ambiguous, open it on opus. Sonnet (`model: "sonnet"`) only for a session that writes no code: **the manager/orchestrator itself** ("The orchestrator's own model" above), pure-data content with no source edits, a PR to green by re-run/merge only, a playtest turn, research, docs. A sonnet child's prompt carries the line `SESSIONE SENZA CODICE: non modificare codice sorgente o test; se serve, delega a implementer (opus) o fermati e avvisa il manager.` — the `model-guard` hook (`scripts/model-guard.sh`, PreToolUse on `create_session`) **denies** a call with no `model`, or with a non-opus model whose prompt lacks that line, so the choice is made in writing at every dispatch. The line is a declaration, not a way around the rule: write it only when the ticket truly edits no source or test code (a level stage that adds files under `scripts/` or `src/` is code). (**Why:** mix-splash, 22 Nov 2026: the manager passed a sonnet `model` explicitly for #99, a new mechanic, although the rule already required opus — a prose rule loaded days earlier in a compacted context is not enforcement.) State the model when announcing the session.
- **Child sessions report back on their own.** Every `create_session` prompt ends by telling the child to `send_message` the orchestrator (its session id, or `"@parent"`) as soon as its work is done or blocked — PR ready, fix pushed, report written, a question it cannot answer — with status, PR link, head SHA and test evidence, then stop and wait. A finished child that only ends its turn leaves the orchestrator learning about the PR at its next check-in or when the user asks. (**Why:** mix-splash #150, 14 Nov 2026: the child opened PR #194 and went idle; the manager found it only when the user asked to check the session.)
- **Parallel sessions: 2-3, not 5** (of which at most 2 on opus writing code). Each one starts cold (bootstrap, CLAUDE.md, skills listing, repo reads) and they all draw on the same weekly limit. Open the next wave when one closes, and only for tickets whose blockers are merged — a session that waits for a sibling's PR to be aligned is paying to wait.
- **The `session-budget` hook says when.** Past 200K of context or 100M tokens re-read from cache it asks the session to tell the user, at ticket closure, that it should be replaced; do it, with the handover, and open or archive only on the user's yes.
- **One session per ticket or phase.** Cache re-reads of a long context are most of the bill: close the session when its ticket or phase is done, and replace a manager at each wave with a new one that reads the state from the tickets. Do not let one chat run for days across unrelated work. (**Why:** 25 Dec 2026, list-price estimates: a two-week interactive session about $199, a month-old sonnet manager about $153, an opus child that did one ticket $4.)
- **Short contexts, compacted automatically.** The model cannot run `/compact` (it is a user command), so compaction is configuration: `CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000` makes every session and subagent auto-compact near 360K tokens instead of near 800K on the 1M window. 200K was too tight: the fixed prefix plus the post-compaction summary refilled it in a few turns and the session stopped with "Your context window is full" instead of compacting again. The fixed prefix is kept small too: the hook sets `syncClaudeAiPlugins: false` and adds the unused claude.ai connectors in `templates/lean-context.json` to `deniedMcpServers` (from the next session; to use one again, remove it from that file and from `~/.claude/settings.json`). The SessionStart hook writes it into `~/.claude/settings.json` (settings `env` reloads live, so it applies to the running session); `settings.json` and `templates/cloud-setup-script.sh` carry it too. Keep the state (done, open, next step) on the ticket so a compaction loses nothing, and hand a long tail of work to a fresh session rather than dragging a big context. Never ask the user to type `/compact`.
- **Agents that loop on a UI or a simulation** (playtest agents, browser drivers): one bounded job per agent (one level pack, one flow), a hard cap on actions, and read a screenshot only when the screen has settled — every image read stays in that agent's context for every later call. Answer what a deterministic tool can answer (a solver, a script, a test) with the tool, and keep LLM agents for what needs a player's eye.
- **Check-ins.** A `send_later` / scheduled check-in re-reads the whole manager context each time it fires. Space them by how fast the awaited thing changes (CI ~15-30 min, a child ticket 1-2 h), and arm none while parked on a user gate — child sessions report back with `send_message` anyway.
- **The budget never buys a skipped check.** Token rules size verification (fewer agents, tools first, sparse screenshots); they never remove a test, playtest or verification the ticket calls for — `test-verification`, "Never skip a planned check to save tokens". A child report that skipped one for cost is not done: send it back, or run the check before asking the user for the merge OK.
- **Archive finished sessions.** When a child session, or any session that completed one or more tickets, is done — final report verified, its PR merged or its ticket closed, nothing left waiting on it — archive it with `archive_session` in the same closing step, so the session list shows only live work. Archiving loses nothing: an archived session stays readable with `get_session` and `list_events` (verified 2026-11-05 on mix-splash, final result text included), and `unarchive_session` reopens it if it must work again. The orchestrator archives its children; a session never archives itself mid-turn — a standalone session tells the user it can be archived. Don't archive a session that still owns an open PR, a pending check-in or an unanswered question.
- **Why:** on mix-splash (29 Oct-4 Nov 2026) one manager on opus opened 20+ opus child sessions in waves of 4-5; two playtest sessions alone cost ~$120 of the ~$330 total at list price (580M cache-read tokens from sonnet playtest agents driving the game by screenshot), each request carried 200-340K tokens of context, and the weekly limit reached its warning in six days.

## Dispatch brief — what the agent receives

Goal in one sentence; exact scope boundaries (files/areas in scope, what NOT to touch); the spec or reproduction (decisions already made — an agent never decides for you); the verification commands to run; the reminder that git belongs to the orchestrator. That reminder is also enforced: every agent but `github-ops` carries a PreToolUse hook (`scripts/agent-guard.sh`) that blocks git and GitHub writes, so a brief asking an agent to commit, push, merge or close an issue fails by design. Edits to agent files take effect in sessions started after them; a running session keeps the definitions it loaded.

**Skills reach an agent only through its frontmatter or the brief.** A subagent does not inherit the main session's loaded skills. Two supported routes exist (verified against the Claude Code subagent docs):

- **`skills:` in the agent's frontmatter** preloads the full skill text at startup. Use it for the skills that apply to *every* run of that agent (`implementer` → `test-driven-development`, `test-verification`; `security-auditor` → `security-review`; `architect` → `architecture-review`). Keep the list short: each preloaded skill costs context on every dispatch.
- **The `Skill` tool** in the agent's `tools:` lets it load an unlisted skill on demand. The brief says which one ("load `laravel-architecture` before writing"). Mechanical agents (`test-runner`, `Explore`, `github-ops`) do not carry it.

Everything else — project conventions, user rules from the global CLAUDE.md, constraints from a skill the agent was not given — reaches the agent **only** if the brief states it. Examples:

- Delegating Laravel work? Name `laravel-architecture` in the brief (the Boost rule lives there) or restate the rule.
- Delegating a test run that touches a shared DB? Restate the no-destructive-reset constraint.
- Delegating an implementation? Restate the test-coverage expectation (unit tests for changed logic, error paths included).

**Visible UI tickets.** When the change alters what the user sees, the brief tells the implementer to read the project's `DESIGN.md` and impeccable's `reference/craft-floor.md` before writing, to run `impeccable detect` on the changed files and on the running URL, to return desktop and mobile screenshots as EVIDENCE, and never to certify the look itself: its job ends at "built to `DESIGN.md`, detector output attached". The orchestrator then dispatches `design-critic` (opus) for a new screen, a redesign or a "make it nicer" request, at most 2 rounds, and sends its ranked fixes back to the implementer; a small tweak gets the detector only. The rubric both use is `project-lifecycle/anti-generic-checklist.md`. The orchestrator never merges such a ticket before the user has been shown the screenshots (or an artifact) of the built result, and a new visible element is mocked up and confirmed before the implementer is dispatched (`project-lifecycle`, preview rule).

A brief that says "follow our conventions" delegates a lookup the agent may not be able to perform. The failure is silent: plausible work that ignores a rule, surfacing only at your verification gate — or after merge.

**Connecting a connector does not hand it to the agents.** Adding an MCP connector on claude.ai, or a server with `claude mcp add`, makes its tools available to the main session — not to subagents. An agent can use only what its own frontmatter `tools:` lists, and a tool that isn't listed produces no error: the agent doesn't know it exists and falls back in silence to whatever native tool it does have. You get a plausible report produced with the wrong instrument. Update the frontmatter of every agent that should use it in the same move as connecting it — part of adding the connector, not a follow-up.

- **Syntax.** The server-level wildcard `mcp__<Server>__*` works in the frontmatter (`test-runner` carries `mcp__playwright__*`). Spell tools out one by one only where least privilege matters, as `github-ops` does.
- **Prefixed servers need their own entries.** A project server named `github-local` (global rule: repo-level servers must not shadow the built-in `github`) exposes `mcp__github-local__*`; `github-ops` and `release-auditor` list both prefixes, so the same agent works in a cloud session and on a machine with the local server.
- **The server name is load-bearing.** `Context7` (the claude.ai connector) and `context7` (`claude mcp add context7`) are different names. A wildcard that doesn't match the real server name doesn't fail — it matches nothing, silently.
- **The frontmatter is half the change.** If the agent's prompt doesn't say *when* to prefer the new tool, gravity stays with the native tool it already knows. `test-runner` needed an explicit Playwright constraint; `researcher` needed a precedence rule for Context7. Ship both halves or neither.
- **Not every agent should get one.** All four must hold: the agent actually runs that phase (not "it might come up"); without the tool its fallback is materially worse, not merely different; the tool is read-only, or its writes are inside the agent's mandate; the prompt says when to prefer it. An agent failing any one keeps what it has — adding tools "just in case" widens the surface for nothing.

## Report contract — what the agent returns

Every custom agent reports in this structure (their system prompts require it):

- **STATUS**: `done` | `partial` | `blocked` — with the reason if not `done`.
- **CHANGES**: each file touched and what changed (`none` for read-only agents).
- **EVIDENCE**: exact commands run and their outcomes (test counts before/after, repro output, URLs).
- **FINDINGS**: what was learned — root cause, discoveries, anything suspicious left untouched.
- **OPEN**: questions, out-of-scope suggestions, follow-ups.

## Verification gate — before the next phase

An agent's report is a claim, not a fact. Before continuing:

1. **STATUS ≠ done** → resolve the blocker or answer the open question first; never route around a `blocked` report.
2. **Code-changing agents**: run `git status`/`git diff --stat` and skim the diff — does it match CHANGES and the scope you gave? Re-run the narrowest relevant test yourself (or via `test-runner`) — does it match EVIDENCE?
3. **Research/exploration**: spot-check at least one load-bearing claim (open the cited file/line, fetch one key source). If the next phase depends entirely on it, check more.
4. **Verification fails** → send the discrepancy back to the same agent (SendMessage keeps its context) or fix trivially in the main session — but say so. Never silently accept a report that didn't check out, and never start phase N+1 on an unverified phase N.

## Parallel dispatch and comparison

Independent agents go out in **one message with several `Agent` calls**; use `run_in_background` when the main session has other work. When the question is high-stakes, run them blind and compare with a `critic` — the protocol, levels and caps are in `cross-verification`. Panelists get the same problem statement and the minimum context; they never see each other's output in round 1.

## Red flags

- Chaining a second agent on top of an unverified report
- Accepting "all tests pass" without a number or without re-running anything
- Letting an agent resolve an ambiguity the user should decide
- Asking several agents the same question and averaging the answers — compare on evidence (`cross-verification`)
- An agent report mentioning git commit/push — that's a scope violation to flag, not a convenience
