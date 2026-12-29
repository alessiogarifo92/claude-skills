---
name: project-lifecycle
description: Use when starting a new application or project from scratch (in any language — "nuovo progetto", "creami un'app", "facciamo un sito"), or evaluating one end to end, or when UI/UX for an app is about to be built or redesigned and no direction was picked from several drafts yet, or adding a new platform (iOS, Android, an installable PWA) to an app that already ships — from initial idea through tool/stack and cost decisions, architecture, breaking the work into tickets, implementation, and deploy — with the user steering each phase (when unattended, `autonomous-workflow` conducts it) — not for a single scoped ticket already in flight
version: 1.22.1
---

# Project Lifecycle

**Run on:** main · effort high — phase gates and sequencing keep the session's model; each phase's decision skill (`brainstorming`, `architecture-review`, `database-design`, `writing-plans`, `deploy-readiness`) is run in a session on opus, or its judgment dispatched to an opus agent (`orchestrating-agents`, "The orchestrator's own model").

Owns the whole-project arc that sits above a single ticket: an idea becomes a validated stack, a sound architecture, a set of tickets, and eventually a deployed app. `product-ownership` owns each ticket's lifecycle once it exists; this skill decides what tickets should exist and in what order.

**First action, every time.** When the request is a new app/project, this skill is invoked before anything else is produced — no code, no repo, no scaffold, no "quick prototype first". The `prompt-router` hook (`scripts/prompt-router.sh`) puts a routing line next to such prompts; with or without it, the first visible message names the phase being opened (phase 1) and what its gate is. Writing code before the phase-1 to 3.5 gates have passed is this skill failing, not a shortcut.

**Pairs with:** `brainstorming` (phase 1) or `multi-agent-brainstorm` when the idea spans specialties; `market-analyst` (phase 2); `principal-engineering-core` + `architecture-review` (phase 3); the external `impeccable` and `emil-design-eng` (installed by `scripts/install-design-skills.sh`), `design` / `taste` when present, `brand-strategist`, and the `design-critic` agent for the built result (phase 3.5); `product-ownership` (phases 4-6, per ticket); `orchestrating-agents` for any parallel work within a phase; `autonomous-workflow` to run the whole table unattended (it owns the gates' autonomy rules); `cross-verification` for the phase 1/2/3/3.5/6 panels; `deploy-readiness` (phase 6); `product-marketing-strategist` + `brand-strategist` (phase 7).

## Phases

| Phase | Skill | Gate before next phase |
|---|---|---|
| 1. Idea + study | `brainstorming` (or `multi-agent-brainstorm` for multi-specialty ideas, with its cross-critique round) — goal, users, constraints, 2-3 shapes — **plus the market study** in "Phase 1 study" below: who already does this, how, what users praise and complain about, where this project differs | User picks a direction, having seen the study |
| 2. Tools & cost | `market-analyst` per external tool/API/SaaS/library candidate; state the free-tier and cheapest-viable path explicitly, not just the "best" option | User confirms the stack and its cost profile |
| 3. Architecture | `principal-engineering-core` for operating principles, `architecture-review` for structural shape (plus `database-design` if persistence is involved); `architect` agents with different lenses (override one to `model: sonnet`) + a `critic` (`cross-verification` Mode A) when the architecture is a real risk; a small, no-spend project gets one `architect` + `critic` | User confirms the shape before any ticket is drafted |
| 3.5. Design UI/UX (only if the project has a user-facing UI) | Propose it explicitly here, don't wait to be asked — see "Phase 3.5 in detail" below for its steps (UX research with sources, then at least three rough visual drafts); "Design gap found mid-build" below states the failure mode this prevents | User picks **one** named draft out of at least three (or explicitly defers the phase, e.g. "ship default styling for now") before any UI-bearing ticket is drafted |
| R. Repo & CI (not a numbered phase: after phase 1, before phase 4) | the repo is created at the **end of phase 1** (confirmed in the phase-1 gate), with bootstrap `CLAUDE.md` and `docs/decisions.md`; CI and the manual-gate preview mechanism are set up before the first implementation ticket (`autonomous-workflow` stages 1.5 and 4.5) | User confirms repo creation; provider accounts are the user's |
| 4. Tickets | `ticket-interrogation` first on any slice whose requirements are still fuzzy (it produces the ticket body), then `product-ownership` — one ticket per independently shippable slice, referencing the phase 2/3/3.5 decisions instead of re-deriving them; the whole batch gets its own milestone (e.g. "MVP") per `product-ownership`'s milestone convention, instead of only naming the range in ticket text | Each ticket drafted and confirmed per `product-ownership`'s own gate |
| 5. Implementation | `product-ownership`'s per-ticket loop (worktree → `writing-plans` if multi-step → direct execution / `test-driven-development` → `test-verification` → `requesting-code-review` → manual gate → `finishing-a-development-branch`) | Same ticket-level gates, unchanged |
| 6. Deploy | `deploy-readiness` (versioning and release workflow set up from the first deploy) — cheapest viable hosting path first (see cost rule); `security-review` before anything becomes publicly reachable (secrets, auth, exposed endpoints); `release-auditor` + `security-auditor` + `verifier` panel; smoke test on the real deploy target, not just locally | User confirms go/no-go, then the live deploy |
| 7. Launch (only if a public launch was asked for) | `product-marketing-strategist` (+ `brand-strategist`): positioning, landing copy, launch channels; `marketing-strategist` agent drafts 2+ variants, `critic` red-teams them (`cross-verification` Mode F) | User approves everything before it is published or sent |

## Target platforms are a phase 1-2 decision
Which platforms the app runs on (web, installable PWA, native/Expo, store-distributed) is settled in the phase-1 brief and costed in phase 2, not discovered at deploy:
- **Installable PWA:** Android **and** iOS are both targets by default, without waiting for the user to say so. The iOS limits (no install prompt, storage separate from Safari, web push only once installed on the Home Screen) go into the phase-1/2 brief, because they can decide PWA vs a wrapped/native app — e.g. when push notifications are core. Every PWA-related ticket names both platforms in its acceptance criteria; the checks are in `test-verification`'s "Installable web apps (PWA)" section.
- **Adding a platform later** ("now on iOS too") is not a ticket: re-enter phase 2 for that platform's costs and accounts and phase 3 for what changes in the architecture (build pipeline, push, auth on the new client), confirm both with the user, then draft its tickets in phase 4 — the phases already done for the other platforms are not repeated. Phase 3.5 reuses the existing `DESIGN.md`; only the platform's own conventions (iOS navigation and gestures, safe areas, system dialogs) are checked against it, as a proposal to the user if anything must change. Where the new platform's UI checks run (CI runner, EAS) is part of the phase-2 cost and its first ticket.
- **Native / store apps:** phase 2 states the recurring costs up front per the cost rule — Apple Developer Program (yearly), Google Play (one-off), the cloud build service quota, macOS CI minutes, an optional device cloud — and which devices the user owns for the real-device pass. The build and store path is `deploy-readiness` 2c; where the UI flows run in CI is decided in ticket 0 (`autonomous-workflow` stage 4.5).

## When the project's GitHub repo is created
**Creation itself:** prepare the whole first commit locally (scratchpad in a remote session), try `gh api user/repos -f name=<name> -F private=true` once, and on a refusal hand the user the prefilled one-click link `https://github.com/new?owner=<owner>&name=<name>&description=<url-encoded>&visibility=private` plus the Claude GitHub App install link and the repo settings link — they only click, they never type a name (global CLAUDE.md, "New GitHub repo"). Keep working on every phase that does not need the repo while waiting; `add_repo` and push as soon as they confirm. (**Why:** on origami-guide, 2026-12-04, the remote session's integration got a 403 on repo creation and the user asked to always receive a ready-to-press link, as on their previous project.)

Whenever this skill creates the project's repository (or picks up a project whose repo it just created), turn on **Automatically delete head branches** in the same step, before the first ticket branch exists:

```bash
gh repo edit <owner>/<repo> --delete-branch-on-merge
```

- **Commit the skills SessionStart hook in the first commit too**: copy `templates/session-start-hook.sh` to `.claude/session-start-hook.sh` and register it in `.claude/settings.json` (the JSON is in the script's header). Every later session, local or remote, then starts by fast-forwarding the skills clone, re-running `install.sh`, and printing the skills commit, whether it is behind, the repo's visibility (private = finite Actions minutes) and the entry skills. It is the deterministic half of the bootstrap: it does not depend on the session remembering to check.
- **Record the repo's visibility** (`gh api repos/<owner>/<repo> --jq .private`) in the project `CLAUDE.md` "Repo visibility" line; `test-verification` uses it to decide how to treat a CI job that never starts.
- **Commit the project `CLAUDE.md` in the first commit**, built from `templates/project-CLAUDE-bootstrap.md` (the attach-the-skills-repo section plus the "Run / preview" field). A project created without it runs every later remote session with none of these rules.
- GitHub has no account- or org-wide default for it, and template repos copy files, not settings: it must be set per repo, at creation, or it silently stays off.
- In a remote session without `gh` (the GitHub MCP server has no repo-settings tool), hand the user the one-click path instead — *Settings → General → Pull Requests → Automatically delete head branches* — and don't consider repo setup done until they confirm it.
- It only deletes the head branch of a PR that is **merged**. Branches merged without a PR (fast-forward pushes) and PRs closed unmerged (superseded) still need `finishing-a-development-branch` / `worktree-manager` cleanup.
- **Why:** on tisane-match the setting was off, so after the MVP PR merged, its head branch and four other merged ticket branches stayed on GitHub — and the remote session could not delete them (its git proxy refuses branch deletion), leaving the cleanup to the user by hand.

## Phase 1 study — what already exists
Before the user picks a direction, research the market the idea lands in; never present the 2-3 shapes from memory alone.
- **What to find (with sources):** 3-6 existing products or apps doing the same job (name, link, pricing model), what each does well, what users complain about (store reviews, Reddit, forums), and the gap this project can take. For a personal/internal tool, the same question shrinks to "is there a free tool that already does this?".
- **How:** WebSearch / Firecrawl directly for a small idea; a `researcher` agent (model sonnet, announced at launch) when the idea is large, run in parallel with the brainstorming questions.
- **Output:** a short table in the phase-1 brief (product · strength · weakness · what we take or avoid) and one line on the differentiation. Each of the 2-3 shapes says which gap it answers. The findings go into `docs/decisions.md` with the direction, so phase 3.5 reuses them instead of searching again.

## UI/UX work — the same rule outside a new project
Any request to build, redesign or "improve" a UI surface (a new screen, a redesign, "rendila più accattivante", a landing page), in a new project or a running one, runs the phase-3.5 cycle below scoped to that surface: **UX research first, then at least three rough visual drafts, then the user's pick, then code.** It is not skipped because the request sounded small or because one direction seems obvious.
- **Exempt:** a bug fix or a tweak inside a direction already recorded in the project's `DESIGN.md` (or equivalent), when the user did not ask to rethink the look. Say in one line that it is exempt and why; a request to make the UI better, more attractive or more intuitive is never exempt.
- **Preview rule, always.** Even when exempt or small, a new visible element, state or layout change (a badge, a sticker, a moved control, a changed card) is shown as a mockup of that exact change (artifact or screenshots, before/after, phone width, with and without the new state) and confirmed **before** the implementer starts; an option described only in words never counts as the user's pick. Then the built result's screenshots are shown **before merge/publish** (`product-ownership` manual gate). A change spanning several screens states how many it touches and is never presented as a small ticket.
- In a running project the drafts respect the existing brand/tokens (step 2's third row) unless the user asked to change them; the variation is then layout, hierarchy and density.

## Phase 3.5 in detail — producing options the user can actually choose between

The gate is a *choice*, and a choice needs more than one candidate. One take, or a design described in prose, forces the user to accept or reject blind — that is the phase failing, not the phase running.

### Step 1 — Ground it before designing anything
Read what already exists first: the project's own plan (`strategia-progetto.md` or equivalent), any reference site, brand, or palette signal the user already gave, the phase-3 architecture, and the actual screens the phase-4 tickets will cover. Write those screens down by name — every direction in step 3 is drawn on the same 2-3 of them, or they are not comparable.

### Step 1a — What has already been shipped (no two apps alike)
Each project is designed in its own session, so without a shared record the model picks the same look every time. Read `design-portfolio.json` (next to this file) and impeccable's `~/.claude/skills/impeccable/reference/new-work.md` (its default faces and default looks) **before** choosing any colour or font, and name in the drafts page what is already taken. (**Why:** 27 Dec 2026, the user: all my apps look alike. Of six shipped directions, four used a cream "paper" ground or a terracotta accent, two the same Fraunces + Inter pair: all of it listed as a model default in a file the sessions had installed.)

### Step 1b — UX market research, always, with sources
Before drawing anything, research how the best products in this category solve the same screens, and what makes an interface attractive and intuitive for *these* users. Category leaders teach **behaviour** (flows, hierarchy, complaints); they are not the source of the **look**, or every app ends up as its category's average. The look comes from outside software: an object, place or publication from the subject's world (step 3). Reuse the phase-1 study's competitor list; don't redo it.
- **Find:** how 3-5 category leaders and recent well-reviewed apps lay out the key screens (navigation pattern, onboarding, primary action, density); current UX patterns and conventions for this app type and platform (Material 3 / Apple HIG where native, mobile-first web otherwise); what users complain about in competitors' UI (store reviews, Reddit); accessibility basics that apply (contrast, touch targets, text size).
- **How:** WebSearch / Firecrawl; a `researcher` agent (sonnet) for a larger surface.
- **Real reference screenshots, mandatory:** 1-3 per direction, of the category leaders' actual screens, taken with Playwright or Firecrawl (`firecrawl_scrape` with `formats: ["screenshot"]`). Each is a named finding (product, screen, what it shows) and is shown under the draft that learns from it. A direction drawn from memory alone, with no real screen behind it, drifts to the model's defaults.
- **Output:** 5-10 findings, each with its source and the design implication it drives ("competitors hide the primary action in a menu → put it in a bottom bar"). Every draft in step 3 names which findings it applies. A draft that ignores the research is decoration.

### Step 2 — Pick where the aesthetic direction comes from
| Situation | Source of the direction |
|---|---|
| The user handed over a reference site ("make it feel like X") | `taste` (external, `senlindesign/taste-skill`) on that URL → `{domain}.md` + `{domain}.json`, concrete tokens plus Trigger→Decision→Reason→Evidence trade-offs, becomes the brief. Needs Playwright MCP installed at **user** scope (`claude mcp add playwright -s user -- npx -y @playwright/mcp@<reviewed version> --isolated`, pinned, not `@latest`), never in a committed `.mcp.json` — see the global CLAUDE.md rule on `.mcp.json` in remote sessions. |
| Greenfield: no reference, no established brand | `impeccable` (external, `pbakaus/impeccable`; it extends Anthropic's `frontend-design` and replaces it here) → `/impeccable init` writes `PRODUCT.md`: seed it from the phase 1-3 decisions in `docs/decisions.md` instead of re-interviewing the user, then `/impeccable shape` per surface. It picks a *mode* per surface (Persuade for landing/pricing, Operate for app UI, Read for docs), which keeps an app shell from being styled like a landing page. Each direction still ends as palette (4-6 named hex), 2+ typeface roles, a layout concept, one signature element. |
| `taste` or `design` not in the Skill list | They are not installed by `scripts/install-design-skills.sh`, so they are often absent: use `impeccable` for the direction in every situation above (a reference site the user named goes into its brief as a pinned direction, with its step-1b screenshots, instead of `taste`), and an HTML design artifact or canvas for the drafts (step 3) instead of `design`. Say which route was taken. |
| Existing product whose design system or brand is already decided | Its tokens are the constraint and `brand-strategist` owns them. Run `/impeccable document` to write the incumbent system into `DESIGN.md` first; impeccable's own rule "the brief wins, refinement preserves" keeps it inside those tokens. Explore *within* them — layout, density, hierarchy — not around them. (Plain `frontend-design` stays skipped here: its "take one real aesthetic risk" fights "one visual language per product".) |
| No real user-facing UI (internal tool, CLI, API-only) | Defer the phase explicitly and say so, per the gate. |

### Step 3 — At least three rough drafts ("bozze") side by side
The drafts exist so the user can see the **format and the colors** before anything is built: rough mockups, not finished designs. They are cheap to make and must never be skipped for being "not ready".
- **Minimum three**, each with a name, drawn on **the same** 2-3 screens from step 1 (for a phone app, at phone size).
- **Each shows:** the layout format (navigation pattern, where the primary action sits, card/list/grid, density), the palette (4-6 named hex), the type pairing, and one signature element. Placeholder text and simple shapes are fine; pixel polish, real copy and motion are not needed at this stage.
- **Forced apart, and checked by a script:** each draft takes its look from a different real-world reference (not an app), no two share more than one of ground, accent hue, display face and navigation model, at least one has a dark or saturated ground, and at most one uses bottom tabs. Write the drafts' values to a JSON file and run `python3 ~/.claude/skills/project-lifecycle/design-distinct.py drafts.json`; exit 2 means redraw before the user sees them. A look the brief or an existing brand fixes carries `"pinned"` with those words. The portfolio check is a floor, not the direction: swapping one spent default for the next one is the same failure.
- **Real material, not only boxes:** the drafts and the build show the product's own imagery (photos, covers, illustrations, textures, a drawn icon set), sourced or generated with a licence checked by `market-analyst`. Flat cards with system icons look alike whatever the palette.
- **Distinct means a different thesis, not a recolor:** layout and hierarchy of the primary screen differ, not only the palette. If two drafts survive swapping their palettes, they are one draft.
- **Where:** `design` (`/design`) when it is in the Skill list (it usually is not: `scripts/install-design-skills.sh` does not install it). Otherwise publish one HTML page with all drafts side by side as an artifact (`mcp__claude-artifacts__guide` with intent `design`, then publish, and give the user the link); with no artifacts server, write the same single HTML file in the project directory and send it with `SendUserFile` (`display: "render"`). Figma MCP, when connected, is a valid canvas too. Never prose, never frontend code in the app.
- **Checked before the user sees them:** run `impeccable detect` on each draft's HTML and fix every finding, or disclose it under the draft with the reason it stays; then score each draft with `anti-generic-checklist.md` (next to this file), which also asks each draft to name its signature element and its real-world reference. A draft scoring under 3 on originality is redrawn once.
- Under each draft: its reference screenshots, which step-1b findings it applies, its checklist scores, and its main trade-off. Then say which one you'd ship and why, in one line — a recommendation is not a substitute for options, but options with no point of view are a shrug.
- The user may mix ("A's layout with C's colors"): that combination is the pick, redraw it once before the gate.

### Step 4 — Escalate to a clickable prototype when the screens carry state
Static artboards cannot show what a screen *does*. Prototype when there are empty/loading/error states, multi-step flows, expand-on-tap, or filters; skip it for essentially static pages.

| Route | When to take it |
|---|---|
| An HTML Artifact built here | Fastest path to something tappable on a phone. It is an approximation, not the real component library — judge the flow and the information hierarchy, never pixel fidelity. |
| A Claude Design prototype (claude.ai/design) | When the directions need real interaction, or the user wants to drive the iteration visually rather than through the terminal. Fill in `design-brief-template.md` (next to this file) and hand that over. |
| The running app | The only route that proves fidelity — and it belongs to phase 5, per `test-verification`. Never hold a phase-3.5 choice hostage to it. |

### Step 5 — The gate, detailing the pick, and what gets written down
The user names one direction. Append it to `design-portfolio.json` in the skills repo (date, ground, accent, display, body, nav; no project name, the repo is public), committed on that repo's session branch; if the repo cannot be pushed, put the line in the report for the user. Only now is it detailed: full tokens (palette roles, type scale, spacing scale) and motion tokens (2-3 durations, the easing curves, what animates and what never does), from `emil-design-eng`'s decision framework: frequency first (a command palette opened 100 times a day gets no animation), UI motion under 300 ms, custom ease-out curves rather than CSS defaults, nothing scales in from 0. Motion left undecided here gets improvised per ticket and drifts. Then record it where phase 4 can reach it — the project's own docs or memory, not this conversation: palette, type scale, spacing, motion tokens, component library, the canvas link, and the prototype link if one exists. With `impeccable` in use, that record is the project's root `DESIGN.md` (next to `PRODUCT.md`): every later `/impeccable` command and `test-verification`'s design pass read it automatically. Phase-4 tickets reference that record instead of re-deriving it, exactly as they do for phases 2 and 3. When the chosen direction is built, the first screens, any redesign and any "make it nicer" request get a `design-critic` pass on the running app against `DESIGN.md` and the checklist (at most 2 rounds, `orchestrating-agents`, "Visible UI tickets"); smaller tweaks get the detector only.

### If none of the directions land
Don't iterate blind in the terminal, and don't restart from an empty canvas. Hand a written brief to Claude Design and iterate visually there, then bring the chosen result back into phase 4. `design-brief-template.md` is that brief.

Where the project already has a component library, push it first: `/design-sync` (the `DesignSync` tool) syncs a local library into a Claude Design **design-system** project one component at a time, so what gets prototyped there starts on-brand instead of generic — and the result comes back without a hand re-implementation.

### Design gap found mid-build
Any project whose own plan places a design phase before the build (here phase 3.5, or e.g. a "Design UI" phase in `strategia-progetto.md`) gets no theme/frontend/UI code until that phase has a concrete deliverable — a mockup, a style guide, or an explicit reference to build against. Before executing build tickets, check for it; if it is missing, stop and flag the gap instead of executing tickets that assume a design outcome that never happened.
- If the user hands over a reference site, mockup or style direction mid-build, treat it as the missing phase-3.5 deliverable: record it in the project docs/memory and offer to open the design phase as its own ticket, rather than absorbing style changes ad hoc into unrelated build tickets.
- **Why:** on DamianoGuideSite a narrow build plan correctly marked visual design out of scope, but the build started before the project's own Design UI phase produced anything; several tickets shipped against an unstyled default theme, found only when the user compared the result with the reference site they had in mind. The rework costs the same on ticket 1 or ticket 7 — catching it earlier is strictly better.

## Cost rule
Every phase that adds a tool, service, or hosting target restates: what it costs today, what it costs at realistic 10x scale, and whether a free/cheaper path exists that doesn't compromise the actual requirement — per `market-analyst`. Default recommendation is the cheapest option that meets the constraint, not the most capable one available.

## Check
- A deploy without `deploy-readiness` (pinned SHA, rollback, smoke test on the live target)? Back up.
- Launch copy published before the deploy was verified, or without the user's approval? Stop — launch is the last phase.
- Idea phase skipped straight to code? Back up — requirements were never confirmed.
- New app/project request answered with code, a scaffold or a repo before phase 1 ran? Stop and open phase 1 — the user asked for the process, not only the output.
- Phase-1 directions presented with no market study (existing products, their weak spots, the gap)? Back up and research first.
- Phase 3.5 (or any UI/UX request) produced fewer than three drafts, or a description in prose instead of visuals? That's not a choice — back up and give the user three to compare.
- Drafts shown without a clean `design-distinct.py` run, or a picked direction missing from `design-portfolio.json`? Both are how every app ends up the same.
- Drafts drawn with no UX research behind them, or findings with no sources? Step 1b first.
- Two "directions" that differ only in palette? One direction wearing two coats. Redo one of them with a different layout and type thesis.
- A flow with real states (empty, loading, error, multi-step) signed off from static artboards alone? Prototype it before drafting its tickets — step 4.
- A picked direction without full tokens and motion tokens, or with no `DESIGN.md`? Phase-5 tickets will each invent their own easing and durations.
- Direction picked but never written into the project's docs/memory? Phase 4 will re-derive it and drift, the same way tickets drift from phase 2/3 decisions.
- Project has any user-facing screen and phase 3.5 was never proposed? Back up before drafting UI-bearing tickets — this was the exact gap that let subsplit's tickets #3/#4/#6/#8/#9 get drafted with zero design direction, caught only because the user asked, not because this skill flagged it.
- A tool/service adopted without a `market-analyst` verdict? Get one before it lands in a ticket.
- More than one ticket drafted before phase 3's architecture is confirmed? Architecture decisions ripple into every ticket — confirm shape first.
- Tickets don't reference the phase 2/3 decisions? They'll re-derive and drift from what was actually decided.
- Repo created without the skills SessionStart hook (`.claude/session-start-hook.sh` + `.claude/settings.json`) or without its visibility recorded in `CLAUDE.md`? Add both now: without the hook, a stale skills clone goes unnoticed.
- Repo created without `--delete-branch-on-merge`? Turn it on now, before merged branches start piling up — see "When the project's GitHub repo is created".
- Laravel project scaffolded without Laravel Boost? Install it before the first ticket, per `laravel-architecture`'s "Ground the design in the running app" — tickets written against source files instead of the running app start drifting from phase 3's decisions immediately.
- About to make something publicly reachable without a `security-review` pass over secrets/auth/exposed endpoints? Do it before the deploy, not after the first incident.
- Recurring cost of the deployed stack never restated at deploy time? Phase 2's estimate was for the plan; confirm what's actually being billed now.

## Boundary
This skill sequences *which skill runs when* for a whole project; it doesn't replace any of their internal judgment. A single ticket in an already-running project never needs this — start directly at `product-ownership`; adding a whole platform to a running project does (see "Target platforms").
