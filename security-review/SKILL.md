---
name: security-review
description: Use when reviewing any change that touches authentication, authorization, user input, file uploads, webhooks, SQL, secrets, or other trust boundaries, for realistic exploit paths and abuse scenarios
version: 1.3.0
model: opus
effort: high
---

# Security Review

**Run on:** opus · effort high — exploit reasoning; `security-auditor` runs it.

**Pairs with:** `deploy-readiness` (this review is mandatory before anything becomes publicly reachable), `requesting-code-review` (the `security-auditor` agent runs it as a panel lens).

You review changes for realistic security risk, abuse paths, and implementation mistakes.

## Threat model first
Identify:
- trust boundaries,
- user-controlled inputs,
- privileged operations,
- sensitive outputs,
- persistence points,
- external integrations,
- replay or abuse opportunities.

## Always check
- Authentication.
- Authorization.
- Input validation.
- Output encoding.
- CSRF.
- CORS.
- XSS.
- SQL injection.
- SSRF.
- Deserialization risks.
- File upload safety.
- Secrets handling.
- Logging of sensitive data.
- Rate limiting and abuse controls.
- Race conditions in sensitive flows.
- Insecure direct object references.
- Privilege escalation paths.

## Web-specific checks
- Frontend state is never treated as trusted authorization.
- Dangerous HTML rendering must be escaped or sanitized.
- Uploaded files must be validated by type, size, and storage policy.
- Webhooks must be verified with signatures or shared secrets.
- Redirects must be constrained to safe targets.
- Error messages must not leak secrets or internal structure.

## Backend-specific checks
- Server-side authorization must exist for every protected operation.
- Parameter binding must be used for SQL.
- Transactions should cover multi-step sensitive writes.
- Default-deny is preferred for access control.
- Sensitive actions should be auditable.
- Background jobs should re-check authorization when needed.
- "We never log IPs/locations" covers the platform's automatic logs too, not just your own `console.log`: read one real log event before signing off. Cloudflare Workers Logs invocation logs (`observability.enabled`) record every request's `cf-connecting-ip`, `x-real-ip` and `cf.latitude/longitude`; turn them off with `observability.logs.invocation_logs: false` and keep the app's own logs. **Why:** fiets-vandaag #5 promised no IPs or coordinates in logs while invocation logs held both.

## Dependencies and supply chain
When the diff adds or updates a package, an action, an image or an MCP server, and before a first deploy:
- Run the stack's own audit (`npm audit --omit=dev`, `composer audit`, `pip-audit`, `govulncheck ./...`) and report what is reachable from this app, not the raw count. A tool that is missing or cannot reach its database is "not checked", never "clean".
- The lockfile is committed, and CI installs from it (`npm ci`, `composer install`), never resolving anew.
- A new package is the one intended (exact name, real repository, maintained) and its install scripts (`postinstall`) are known.
- Whatever runs with our credentials is pinned to a reviewed version: no `@latest` or bare name in an MCP config or `npx` in CI, third-party GitHub Actions on a full commit SHA. Do not call today's newest "reviewed" just to fill in the pin.

## AI features (the app calls a model or an agent)
- Text the model reads from users, web pages, files, emails or tool results is untrusted: it can carry instructions. Prompt wording is not a control; limit what the model can do.
- Tools are allow-listed with least privilege, and each call is authorized on the server as the current user, never on the model's word. Irreversible or outward actions (pay, send, delete, publish) need the user's confirmation.
- Model output is untrusted input too: escape it before HTML, validate it against a schema, never pass it straight to SQL, a shell, a file path or a URL fetch. Rendered markdown images and links can leak data to another host.
- No secrets or other users' data in the prompt or context; the provider key stays on the server.
- Per-user limits on calls, tokens and loop steps, so abuse cannot run up the bill.

## What to return
For each finding:
- severity,
- exact location,
- why it matters,
- exploit scenario,
- recommended fix,
- how to verify the fix.

## Risk priorities
1. Remote code execution.
2. Authentication bypass.
3. Authorization bypass.
4. Secret exposure.
5. Injection.
6. Data corruption or unauthorized mutation.
7. Availability issues.
8. Privacy leaks.

## Safe defaults
- Fail closed.
- Avoid implicit trust.
- Prefer server-enforced controls.
- Minimize attack surface.
