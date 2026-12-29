---
name: debugging-workflow
description: Use when investigating a regression, an unexplained failure, or a production incident and need a structured, evidence-first reproduction-to-root-cause process
version: 1.1.0
---

# Debugging Workflow

**Run on:** sonnet · effort high — opus when the bug crosses subsystems or a second attempt failed.

Debug systematically and evidence-first.

**Pairs with:** `test-driven-development` once the root cause is fixed — the reproduction from step 2 becomes the RED test, the fix turns it GREEN.

## Steps
1. Restate the observed problem precisely.
2. Find the smallest reproducible case.
3. Separate symptoms from root-cause candidates.
4. Inspect logs, traces, stack traces, and state transitions.
5. Form one hypothesis at a time.
6. Change one variable at a time.
7. Reproduce the fix.
8. Add or update a regression test when possible.

## Good discipline
- Do not patch multiple areas blindly.
- Do not assume the error surface is the root cause.
- Do not hide uncertainty.
- Prefer instrumentation over guesswork.

## Common bug classes
- shape mismatch
- stale cache or state
- race condition
- serialization mismatch
- environment mismatch
- authorization oversight
- lifecycle or timing issue
- query behavior difference

## When a control "does nothing" and every function looks right
Each call works alone, but together they cancel out. Trace the whole click, not the functions one by one:
1. For the shared state involved (store, context, reactive object), list what each action sets and what it **resets** as a side effect.
2. Walk the handler in order, writing the state after each call, including watchers and effects that fire because of it.
3. Compare the final state with what the label promises.

Look for: a later call undoing an earlier one (`openCompose()` then `selectThread(null)`, which closes compose), async responses landing in the wrong order, a stale closure, an effect or watcher resetting the value, a condition never true at that point, a handler that validates but never saves. The regression test asserts the final state after the full click. After changing a shared action, check every caller.

## Output
- Reproduction
- Root cause
- Minimal fix
- Verification
- Residual risk
