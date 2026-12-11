# Security and privacy

What protects accounts, tenants and personal data in the application. To report a
vulnerability, see
[SECURITY.md](https://github.com/TheCyberScallywag/hackEntry/blob/main/SECURITY.md).

## Accounts and sessions

- Passwords are hashed with Argon2id (`argon2-cffi`). Emails are normalised and unique. Sign-in
  takes the same time whether or not the email exists.
- Sessions use opaque, random, revocable tokens. Only their SHA-256 is stored. Cookies are
  `HttpOnly` and `SameSite=Lax`, and `Secure` over HTTPS (or when `COOKIE_SECURE=true` is set).
  Sign-in rotates the session. A sign-in lasts `SESSION_TTL_HOURS` (12 by default).
- Every state-changing form carries a CSRF token: per session once signed in, and a
  double-submit cookie for sign-in and sign-up. The JSON API accepts only bearer tokens and
  never reads cookies.
- `SIGNUP_ENABLED=false` closes account creation: the sign-up page and
  `POST /api/v1/auth/signup` answer 403, and existing accounts still sign in.
- Failed sign-ins are audited and a burst of them is an audit check. There is no lock-out of
  an account.
- Changes are rate limited: one account may make `WRITE_LIMIT_PER_HOUR` (20 by default)
  `POST`, `PUT`, `PATCH` and `DELETE` requests in any hour, across the web pages and the JSON
  API together. A request made signed out, which includes every sign-in and sign-up attempt, is
  counted against the client address instead. Past the limit the answer is 429 with a
  `Retry-After` header, and the refusal is audited as `denied`. Reads and signing out are never
  counted. The counts are held in the web process's memory, so a restart clears them. Behind a
  proxy set `TRUST_PROXY_HEADERS=true`, or every signed-out visitor shares the proxy's address
  and one count.

## Roles and tenants

- Roles (system admin, moderator, org admin, reviewer, team coordinator) are granted only by the
  seed, a system admin or, for the reviewer role, `python -m app.cli grant-reviewer`. An org
  admin grants and revokes the three roles of their own organisation and no others; the check
  runs inside the transaction that writes the role. Signup ignores any posted role.
- An org admin has a system admin's access held to their own organisation: its accounts (with
  emails), its roles, its part of the audit trail and its part of the graph. Each of those
  routes names the organisation, and the server checks the caller against it on every request.
  The organisation's graph is read with both ends of every relationship held to its own nodes
  and the shared catalogue, so a volunteer's links to another organisation are not in it.
- New accounts start in `draft`; only vetted (`active`) volunteers can be matched or suggest
  projects.
- Every protected request checks access against the organisation named in the URL or form.
  Unknown or invisible records return 404, and missing roles return 403.
- Reviewers cannot decide on their own suggestions, moderators cannot vet themselves, and nobody
  decides on their own place on a team or rates their own work.
- Stale or replayed forms are refused: profiles, statuses, submissions, placements and
  onboarding workflows carry a version counter, and a mismatch is a 409.

## What the graph holds

- The graph contains no emails, passwords, sessions or private review notes. Volunteers appear
  in it only as opaque IDs.
- Candidate lists show display names and matching evidence, never contact details. Private
  review notes are shown only to that organisation's reviewers.
- A volunteer's history with other organisations is summarised for an organisation only while
  the volunteer has switched sharing on for it, and never names the other organisation or
  project.
- Exclusion explanations ("hidden by your exclusions") are shown only to the volunteer
  concerned.

## Pages and headers

- Responses carry a Content Security Policy without inline scripts, `X-Frame-Options: DENY`,
  `nosniff` and `no-store` on dynamic pages. `/api/docs` alone has a narrow relaxation.
- The Compose stack binds to `127.0.0.1`. The optional Cloudflare Tunnel exposes it; the demo
  accounts share one published password, so anything exposed belongs behind a Cloudflare Access
  policy.

## Production guards

- `APP_ENV=production` disables demo seeding and refuses to start on a database that holds demo
  accounts: every address in the fixture, and anything at `@cyberscallywags.uk`.
- `uv run task reset` refuses to run when `APP_ENV=production`.

## Email

- Onboarding emails are queued by user ID. The address is read only when the message is sent,
  and the list of sent emails shows recipients by name.
- Email addresses are shown to system admins (every account) and to org admins (the volunteers
  and role holders of their own organisation). Reviewers, team coordinators, project leads and
  moderators see names only.
- A template can use placeholders from a fixed list only, so it cannot reach other data.
- With no `SMTP_HOST` nothing is sent. The Compose `mail` sidecar catches every message and
  delivers none.

## Assistants, audit and traces

- The assistants act only as the signed-in user, through the same service functions, and every
  change they propose waits for that user's approval (see
  [the API, assistants and audit](api.md#assistants-pydantic-ai)). Their tools return display
  names, never contact details.
- What a volunteer types to an assistant is sent to the configured model provider.
- The audit trail records actions, not content: no email address, password or form text.
- Logfire traces leave out request headers, bodies and endpoint arguments, and leave prompts
  and model output off the spans in production unless `LOGFIRE_INCLUDE_CONTENT=true`.

## Demo data

All people, projects and accounts in the repository are fictional. The organisation logos and
photographs under `data/orgs/` belong to the organisations named and are not covered by the
repository's licences; `data/orgs/README.md` lists their sources.
