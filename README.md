# claude-skills

Private skills, agents and global rules for Claude Code. Goal: run a project from idea to deploy and launch with the right skill, agent and model at every step, parallel agents that check each other, and hard gates only where a human decision is needed.

## Where to start

| You want to… | Invoke |
|---|---|
| Build a whole app / run a backlog end to end, even unattended | `project-lifecycle` first for a new project, then `autonomous-workflow` to run it unattended |
| Turn a chosen-but-vague plan into a well-specified ticket | `ticket-interrogation`, then `product-ownership` |
| Work one ticket | `product-ownership` |
| Decide something high-stakes with independent agents compared against each other | `cross-verification` |
| Ship to production | `deploy-readiness` |
| Fix a linear task fast | nothing — `direct-execution` is the default |

## Layout

- `CLAUDE.md` — global rules, loaded in every session.
- `<skill>/SKILL.md` — one skill per folder (frontmatter: name, description = trigger, semver version; body starts with a `Run on` line).
- `agents/*.md` — subagents (frontmatter: model, effort, tools, preloaded skills).
- `templates/project-CLAUDE-bootstrap.md` — section every project's `CLAUDE.md` must carry so remote sessions attach this repo.
- `templates/session-start-hook.sh` — SessionStart hook every project commits; `templates/cloud-setup-script.sh` — cloud environment setup script registering it at user level.
- `templates/release-workflow.yml` — `workflow_dispatch` release workflow (`version`, `dry_run`) a project copies so GitHub creates the tag and release: a remote session cannot push a tag (`product-ownership`, "Without `gh`").
- `scripts/agent-guard.sh` — PreToolUse hook every agent but `github-ops` carries (linked to `~/.claude/hooks/` by `install.sh`): blocks git and GitHub writes, which belong to the main session. Agent and hook changes apply to sessions started after `install.sh`.
- `scripts/careful-guard.sh` — PreToolUse hook (Bash) for the main session, registered in each project's committed `.claude/settings.json` (the entry is in the header of `templates/session-start-hook.sh`; this repo carries it), so it is active from the first session in any container with no user step; the same command string is also in `settings.json` and the cloud setup script, and Claude Code runs an identical handler once: force-push, `reset --hard`, recursive deletes outside build/cache/temp dirs, DB wipes and Docker volume removal answer `ask`, which forces a confirmation prompt even in auto mode; so do commands that skip the git hooks (`--no-verify`, `commit -n`, `core.hooksPath`). `CAREFUL_GUARD_OFF=1` turns it off.
- `scripts/model-guard.sh` — PreToolUse hook (`mcp__claude-code-remote__create_session`) for the main session, registered at user level by `templates/cloud-setup-script.sh` (locally: the entry in `settings.json`): **denies** opening a child session with no `model`, or with a non-opus model unless the prompt carries the line `SESSIONE SENZA CODICE` (`orchestrating-agents`, Code-writing rule). Fails open without python3; off switch `MODEL_GUARD_OFF=1`; extra code-capable models via `MODEL_GUARD_CODE_MODELS` (regex, default `opus`).
- `scripts/prompt-router.sh` — UserPromptSubmit hook for the main session, registered at user level by `templates/cloud-setup-script.sh` (locally: the entry in `settings.json`): a prompt that reads as a new app/project (Italian or English) gets a line telling the session to invoke `project-lifecycle` first; a UI/UX build, redesign or "make it nicer" request gets a line pointing to its "UI/UX work" rule (UX research + at least three drafts), `impeccable` and its detector, `project-lifecycle/anti-generic-checklist.md`, and a `design-critic` pass on the built result. Never blocks; prints nothing when nothing matches. Off switch `PROMPT_ROUTER_OFF=1`.
- `scripts/session-budget.sh` — UserPromptSubmit and PostToolUse hook for the main session: past 200K of context or 100M tokens re-read from cache, the session tells the user at ticket closure to replace it, with a handover.
- Tests (CI runs them all, plus `shellcheck`): `worktree-manager/scripts/worktree_test.sh`, `scripts/agent-guard_test.sh`, `scripts/careful-guard_test.sh`, `scripts/model-guard_test.sh`, `scripts/prompt-router_test.sh`, `scripts/session-budget_test.sh`, `scripts/scripts_test.sh` (install, SessionStart hook, cloud setup, release workflow).
- `project-lifecycle/design-distinct.py` + `design-portfolio.json` — phase 3.5 check that UI drafts differ from each other and from the looks already shipped.
- `scripts/validate.py` — consistency check (CI runs it); `scripts/install.sh` — link into `~/.claude`; `scripts/install-design-skills.sh` — link the external design skills (`impeccable`, a subset of Emil Kowalski's) at pinned commits.
- `CHANGELOG.md` — one line per skill change, same commit as the change.

## Setup

- Local: `scripts/install.sh` (symlinks skills, agents, `CLAUDE.md` into `~/.claude`; never overwrites real files), then `scripts/install-design-skills.sh`. `settings.json` is merged by hand.
- Remote session: paste `templates/project-CLAUDE-bootstrap.md` into the project's `CLAUDE.md`. Each project also commits `.claude/session-start-hook.sh` (from `templates/`), which updates and installs the skills at every session start.
- Cloud environment (once, by the user): paste `templates/cloud-setup-script.sh` into the environment's Setup script (claude.ai → environment menu → Edit). It clones its own copy into `~/.claude-skills-repo` and registers the same hook at user level, so it runs in every session of that environment, with or without claude-skills attached, including multi-repo ones where a project's own `.claude/settings.json` is not loaded, and creates `~/.claude/agents` before the session starts so agents are detected.

## How the workflow runs

1. `autonomous-workflow` holds the stage map: idea → repo & decision log → tools & cost → architecture → design → tickets → CI & preview → implementation → verification → review → manual gate/merge → deploy → launch → close, with the owner skill, agents, models and gate type per stage.
2. Linear work stays direct. Independent work (research per tool, unblocked tickets, panelists) is dispatched in parallel, in one message.
3. High-stakes work goes through `cross-verification`: blind parallel agents (mixed models) → a `critic` compares them on evidence → the orchestrator decides; user-owned decisions go to the user with a recommendation. Caps: 3 panelists, 2 rounds.
4. Every agent report is a claim: the orchestrator verifies it (`orchestrating-agents`) before the next phase; gating claims are re-derived blind by `verifier`.
5. Hard gates that autonomy never skips: user decisions (idea, stack, architecture, design), spend, anything published/sent, push/merge before the manual check, deploy, destructive operations.

## Models and effort

Policy: **opus** where judgment is expensive and no test catches the error (architecture, review, security, critique, positioning); **opus** also for every session or agent that writes code — features, bug fixes, refactors (`implementer`, `quick-debugger`, `refactor-optimizer`); **sonnet** only for code-free work (coordination, playtest, research, verification, docs, pure-data content), and a sonnet session never types code itself: it dispatches `implementer` or stops; **haiku** for mechanical run/locate/git work. The main session decides and owns git, and as orchestrator it runs on **sonnet where its work is coordination** (dispatch, verifying reports, bookkeeping): the coordination skills (`orchestrating-agents`, `autonomous-workflow`, `project-lifecycle`, `subagent-driven-development`, `multi-agent-brainstorm`, `requesting-code-review`) are `main`, so they no longer lift a sonnet session to opus, while the judgment skills keep `model: opus` for their turn. Stack skills and `test-driven-development` are `main` too: new product code is opus per the policy, a bounded fix sonnet. Escalate a sonnet agent to opus when its task turns out to be a judgment call or a second attempt failed. For skills, `Run on: opus` is **enforced** by `model: opus` + `effort` in the frontmatter (Claude Code applies it for the rest of the current turn, then the session model resumes). `sonnet`/`haiku`/`main` rows are deliberately **not** enforced: a downward override would stick for the whole rest of a long autonomous turn, so they only say which agent should do the work or which model to select. For agents, an agent's `model:`/`effort:` frontmatter is applied (the docs say the available effort levels depend on the model and do not say what happens for an unsupported one, so treat `effort` as best effort, notably on the haiku agents), and a dispatch can override the model but not the effort. The table is generated from the files (`python3 scripts/validate.py --write-readme`); the `Run on` line in each skill is the source for skills, frontmatter for agents.

<!-- matrix:begin -->
| Skill | Version | Run on | Effort |
|---|---|---|---|
| `api-design` | 1.0.2 | sonnet | high |
| `architecture-review` | 1.1.1 | opus | high |
| `autonomous-workflow` | 1.14.4 | main | high |
| `brainstorming` | 1.3.1 | opus | high |
| `brand-strategist` | 1.1.2 | opus | medium |
| `cross-verification` | 1.1.5 | opus | high |
| `database-design` | 1.2.0 | opus | high |
| `debugging-workflow` | 1.1.0 | sonnet | high |
| `deploy-readiness` | 1.9.0 | opus | high |
| `device-health` | 1.1.0 | main | low |
| `direct-execution` | 1.4.2 | main | medium |
| `docs-and-specs` | 1.0.2 | sonnet | medium |
| `executing-plans` | 1.0.1 | sonnet | medium |
| `finishing-a-development-branch` | 1.2.0 | sonnet | low |
| `go-backend` | 1.0.3 | main | high |
| `handling-sudo-and-missing-tools` | 1.0.2 | haiku | low |
| `laravel-architecture` | 1.3.3 | main | high |
| `market-analyst` | 1.0.3 | sonnet | medium |
| `multi-agent-brainstorm` | 1.4.0 | main | high |
| `orchestrating-agents` | 2.15.0 | main | high |
| `principal-engineering-core` | 1.2.0 | opus | high |
| `product-marketing-strategist` | 1.2.0 | opus | medium |
| `product-ownership` | 1.29.0 | sonnet | medium |
| `project-lifecycle` | 1.22.1 | main | high |
| `python-backend` | 1.0.3 | main | high |
| `receiving-code-review` | 1.1.0 | opus | medium |
| `refactoring-strategy` | 1.0.1 | sonnet | high |
| `requesting-code-review` | 1.3.0 | main | medium |
| `security-review` | 1.3.0 | opus | high |
| `sql-performance` | 1.0.1 | sonnet | high |
| `subagent-driven-development` | 1.3.0 | main | medium |
| `test-driven-development` | 1.0.3 | main | medium |
| `test-verification` | 1.16.0 | sonnet | medium |
| `ticket-interrogation` | 1.4.2 | opus | high |
| `vue-frontend` | 1.0.4 | main | high |
| `worktree-manager` | 1.7.1 | haiku | low |
| `writing-plans` | 1.2.0 | opus | high |
| `writing-skills` | 1.6.0 | opus | medium |

| Agent | Model | Effort | Preloaded skills | Role |
|---|---|---|---|---|
| `Explore` | haiku | low | — | Read-only search agent for broad fan-out searches |
| `architect` | opus | high | `principal-engineering-core`, `architecture-review` | Read-only design agent |
| `critic` | opus | high | — | Adversarial critic |
| `design-critic` | opus | medium | — | Read-only design critic for built UI |
| `github-ops` | haiku | low | — | Runs mechanical git/GitHub operations |
| `implementer` | opus | medium | `test-driven-development`, `test-verification` | Implements one clearly scoped feature or code change with tests |
| `marketing-strategist` | opus | medium | `product-marketing-strategist`, `brand-strategist` | Drafts and critiques positioning, landing/home copy, launch plans, release notes and SEO titles/meta for a pro |
| `quick-debugger` | opus | medium | `debugging-workflow` | Finds and fixes a localized bug with a clear symptom |
| `refactor-optimizer` | opus | medium | `refactoring-strategy` | Simplifies working code without changing behavior |
| `release-auditor` | sonnet | medium | `security-review` | Read-only pre-deploy auditor |
| `researcher` | sonnet | medium | — | Research agent for gathering facts from documentation, web sources, and the codebase |
| `reviewer` | opus | high | — | Read-only code reviewer |
| `security-auditor` | opus | high | `security-review` | Read-only security reviewer |
| `test-runner` | haiku | low | — | Runs a test suite, linter, or type check and reports only the outcome |
| `verifier` | sonnet | medium | `test-verification` | Independent verifier |
<!-- matrix:end -->

## Changing things

Read `writing-skills`. Short version: edit, bump the version, add the CHANGELOG line, regenerate the matrix, run `python3 scripts/validate.py`.
