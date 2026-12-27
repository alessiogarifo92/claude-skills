# Anti-generic checklist

A short rubric for UI drafts and built screens, so the result does not look like the interface a model produces by default. Used by phase 3.5 step 3 (scoring each draft before the user sees it) and by the `design-critic` agent (scoring the built result). It judges; it never picks the direction — `DESIGN.md` and the user's pick do.

## 1. Run the detector first (deterministic, free)
Run `impeccable detect <file or url>` on every draft's HTML and on the running app (the launcher is `~/.claude/skills/impeccable/scripts/impeccable`; `npx impeccable detect` runs the same engine). Exit 0 = no primary findings, 2 = findings, 1 = a target could not be scanned. Report every finding: fixed, or disclosed with the reason it stays. A clean run is evidence, not proof: it does not replace looking at the screen at phone and desktop width. If the CLI is unavailable, say so; never report it as run.

## 2. Score four criteria, 1-5
From Anthropic's harness-design post, which grades frontend output on these four and weights design quality and originality above craft and functionality, because models already do well on the last two by default.

| Criterion | Weight | 1 | 5 |
|---|---|---|---|
| Design quality | x2 | parts that do not add up to one mood or identity | colors, type, layout and imagery read as one coherent whole |
| Originality | x2 | template layout, library defaults, the usual AI patterns | deliberate choices a designer would recognise as made for this product |
| Craft | x1 | broken hierarchy, spacing, contrast or alignment | type scale, spacing rhythm and contrast all hold up |
| Functionality | x1 | the user cannot find or finish the main task | the primary action is obvious and every state works |

Weighted score out of 30. In phase 3.5 a draft that scores **under 3 on originality** is redrawn once before the user sees it. Write the scores under each draft or in the critic's report, one line of reason per criterion.

## 3. Hard bans: not repeated here
The hard floor (its "Verify" checks and its "Refuse" list of page scaffolds and surface habits) lives in impeccable's `reference/craft-floor.md` (`~/.claude/skills/impeccable/reference/craft-floor.md`). Read it there; do not copy it, so it cannot drift.

## 4. Extra tells: pass/fail
Widely reported in community write-ups and design threads, not from a controlled study: treat each as a question to answer, not a law. A draft fails a tell when it shows the pattern without a reason the brief gives.
- [ ] The default purple/blue gradient on a white page.
- [ ] One typeface for everything (no display/body pairing, no weight contrast).
- [ ] Uniform rounded cards in a symmetric 3-column grid.
- [ ] Emoji or stock icons as decoration rather than meaning.
- [ ] Cards with a colored left-border accent.
- [ ] Lorem ipsum or generic copy ("Welcome to your dashboard", "Unlock your potential").
- [ ] No real imagery: no product photos, covers, avatars or illustrations where the content has them.
- [ ] The big-number hero metric template.
- [ ] The second-generation default: cream or "paper" ground, high-contrast serif display, terracotta or signal-red accent. Also near-black with one neon accent, and hairline broadsheet with tracked mono labels (impeccable `reference/new-work.md`).
- [ ] The default app skeleton with no reason for it: title bar, list of rounded cards, one full-width button or FAB, bottom tabs, bottom sheet.
- [ ] Looks like an app already in `design-portfolio.json`.

## 5. Name the signature and the reference
Every draft states, in one line each: its **single signature element** (the one thing someone would remember it by) and the **real-world reference it learns from** (a named product, publication, place or object, with a link or screenshot), plus what it takes from it. A draft that cannot name both has not decided anything yet.

## 6. Two warnings from the sources
- **Blocking one default produces another.** Telling a model to avoid one overused choice tends to make it converge on the next one; a list of bans narrows the space but does not create a direction. The direction comes from the research, the reference and the signature element.
- **Criteria wording pulls the look.** Words like "museum quality" in the brief or the rubric pushed every output toward one particular look. Keep the rubric neutral and put the aesthetic in the brief, specific to this product.

## Sources
- Anthropic blog, improving frontend design through skills: https://claude.com/blog/improving-frontend-design-through-skills
- Anthropic Engineering, harness design for long-running apps: https://www.anthropic.com/engineering/harness-design-long-running-apps
- impeccable (pbakaus/impeccable), detector and craft floor: https://github.com/pbakaus/impeccable
