# Why the global rules exist

Incident history moved out of `CLAUDE.md`, which every session loads.

## Where a new rule/lesson goes: skill → CLAUDE.md → project memory

- rules learned on subsplit tickets first landed in project memory, were then promoted wholesale here, and only on review turned out to belong in the skills that govern those phases. On 2026-10-15 this file was cut from ~25 KB to its cross-cutting core for the same reason; the moved detail lives in the skills named below.

## Every project's CLAUDE.md must bootstrap this skills repo

- on subsplit #24 a remote session implemented a whole ticket with no skills reachable — no `## Test info` comment, and a project `CLAUDE.md` that re-derived conventions the skills already owned.

## A project's committed `.mcp.json` must not break remote sessions

- on ps-plus-catalog a Docker-based server named `github` left the first cloud session with no GitHub tools at all, and it read as a permission problem.

## Orchestration: direct execution by default

- mix-splash, 29 Oct-4 Nov 2026: 20+ opus child sessions hit the weekly limit's warning in six days.

## Always enter through `project-lifecycle` for a new application/project

- each phase gate — the design gate included — only fires if the skill that owns it was loaded; on a prior project tickets went straight from idea to code and no gate ever had a chance.

## Show UI changes before they ship: always a preview, never prose

- my-home-library, 18 Dec 2026: the cover-wall redesign and its critic fixes were merged to production without the user having seen the built screens, and the price sticker was chosen from a text description; the user asked why no prototype was shown.

## Times in messages: the user's local time

- the Claude apps show message timestamps in each device's zone, but times inside the text are written by the model; mixing UTC and local time across phone and laptop confused the user.

## English for app names and everything written to tools

- asked by the user on 2026-12-09 (BillNest), when the phase-1 Notion page and first commit had been written in Italian.

## A deploy must be visible at once: no stale cached assets

- portfolio #2, 8 Dec 2026: the deploy succeeded, but GitHub Pages serves `max-age=600` and the page loaded an unversioned `content.js`, so the user's phone kept showing the removed projects.

## Never wipe shared DB data while another ticket is in progress

- one agent's fixture reset can corrupt another agent's test mid-flight on the same DB, even though neither touched the other's code.

## Invoke `product-ownership` itself at ticket pickup, not only `worktree-manager`

- on subsplit #32 only `worktree-manager` was invoked, so `product-ownership`'s `## Test info` convention never entered context and the manual-verification handoff was improvised in chat.
