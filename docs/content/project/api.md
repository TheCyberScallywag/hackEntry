# The API, assistants and audit

## The JSON API

**Every action in the system is an endpoint under `/api/v1`**: 100 of them. Interactive docs are
at `/api/docs` and the OpenAPI document at `/api/openapi.json`
(`uv run python -m app.cli openapi --out PATH` writes it to a file). The mobile app and the
Streamlit admin console use nothing else: neither touches SQLite or Relate directly. The
server-rendered web pages call the same service functions in-process, so roles, states and
version checks are enforced in one place (`src/app/services/`, `src/app/placements.py`).

| Group | Endpoints |
|---|---|
| auth | `POST /auth/signup`, `POST /session`, `DELETE /session` |
| me | `GET /me`, `PUT /me/active-org`, `GET/PUT /profile`, `POST /me/vetting`, `GET /me/history`, `GET /me/learning`, `GET /me/needed`, `PUT /orgs/{org}/history-sharing`, `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` |
| organisations | `GET /orgs`, `PUT/DELETE /orgs/{org}/membership`, `GET /orgs/{org}/matches`, `GET /orgs/{org}/projects`, `GET /orgs/{org}/coverage`, `GET /orgs/{org}/volunteers`, `POST /orgs/{org}/volunteers/{user}/remove` |
| projects | `GET/POST /submissions`, `POST /submissions/drafts`, `PUT /submissions/{id}/draft`, `POST /submissions/{id}/submit`, `GET/DELETE /submissions/{id}`, `POST /submissions/{id}/revisions`, `GET /orgs/{org}/submissions`, `POST /orgs/{org}/submissions/{id}/decision`, `POST /orgs/{org}/projects/{id}/withdraw`, `PUT /orgs/{org}/projects/{id}/lead`, `POST /orgs/{org}/projects/{id}/complete`, `GET /orgs/{org}/history`, `POST /engagements/{engagement}/rating` |
| placements | `GET /placements`, `POST /placements/{project}/answer`, `POST /placements/{project}/leave`, `GET /projects/{project}/placements`, and under `/projects/{project}/placements/{volunteer}`: `POST /answer`, `/reopen`, `/accept`, `/suspend`, `/reinstate`, `/remove` |
| moderation | `GET /moderation/volunteers?status=`, `GET /moderation/volunteers/{user}`, `POST /moderation/volunteers/{user}/decision` |
| onboarding | `GET /me/onboarding`, `POST /orgs/{org}/onboarding/steps/{step}/complete`, `GET/PUT /orgs/{org}/onboarding`, `POST /orgs/{org}/onboarding/steps`, `PUT/DELETE /orgs/{org}/onboarding/steps/{step}`, `POST /orgs/{org}/onboarding/steps/{step}/move`, `POST /orgs/{org}/onboarding/templates`, `PUT/DELETE /orgs/{org}/onboarding/templates/{template}`, `POST /orgs/{org}/onboarding/templates/preview`, `POST /orgs/{org}/onboarding/templates/{template}/test`, `GET /orgs/{org}/onboarding/volunteers`, `POST /orgs/{org}/onboarding/volunteers/{user}/steps/{step}/complete`, `GET /orgs/{org}/onboarding/emails`; and for a project's team onboarding, under `/orgs/{org}/projects/{project}/onboarding`: `GET/PUT` on it, `POST /steps`, `PUT/DELETE /steps/{step}`, `POST /steps/{step}/move`, `POST /steps/{step}/complete`, `GET /volunteers`, `POST /volunteers/{user}/steps/{step}/complete` |
| assistants | `GET /agents`, `POST /agents/volunteer-onboarding`, `POST /agents/project-scoping`, `POST /agents/project-review`, `POST /agents/match-shortlist`, `POST /agents/match-explainer`, `POST /agents/audit`, `POST /agents/runs/{run}/approval`, `GET /agents/runs`, `GET /agents/runs/{run}` |
| audit | `GET /admin/audit/events`, `GET /admin/audit/rbac`, `GET /admin/audit/usage`, `GET /admin/audit/checks`; for an organisation's admins, the same four under `/admin/orgs/{org}/audit/` |
| admin | `GET /admin/users`, `PUT/DELETE /admin/users/{user}/system-roles/{role}`, `PUT/DELETE /admin/orgs/{org}/roles/{user}/{role}`, `POST /admin/orgs`, `GET /admin/projection`, `POST /admin/projection/replay`, `GET /admin/graph`, `GET /admin/graph/view`; for an organisation's admins, `GET /admin/orgs/{org}/users`, `GET /admin/orgs/{org}/graph`, `GET /admin/orgs/{org}/graph/view` (and the role routes for their own organisation) |

```sh
TOKEN=$(curl -s -X POST localhost:8080/api/v1/session -H 'content-type: application/json' \
  -d '{"email":"mo@cyberscallywags.uk","password":"demo-password-1"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:8080/api/v1/moderation/volunteers -H "Authorization: Bearer $TOKEN"
```

Errors are JSON: 401 signed out, 403 role missing, 404 unknown or not visible to you, 409 stale
`version` or wrong state, 422 invalid input, 429 too many changes in the last hour (see below),
503 the matching graph is busy. The assistants add
429 (daily quota used), 502 (the model failed or a limit stopped the run) and 503 (no model
configured).

Changes are rate limited. One account may make 20 `POST`, `PUT`, `PATCH` and `DELETE` requests
in any hour (`WRITE_LIMIT_PER_HOUR`), counted together with the changes it makes on the web
pages; signed out, the count is per client address. The next change answers 429 with a
`Retry-After` header giving the seconds to wait. `GET` requests and `DELETE /session` are never
counted.

A test asserts that every route declares a response model and answers in that shape, and that
the mobile app's TypeScript types match the OpenAPI document (`tests/test_api_contract.py`).

## Assistants (Pydantic AI)

Six [Pydantic AI](https://ai.pydantic.dev/) agents sit on top of the same services as the pages
and the API (`src/app/agents/`). They are **off until `AGENT_MODEL` is set** (for example
`AGENT_MODEL=anthropic:claude-sonnet-5-5` with `ANTHROPIC_API_KEY`); without it their endpoints
answer 503 and nothing else changes. The Relate graph still decides every match: the assistants
explain and advise, and never decide who is eligible.

| Assistant | Who can run it | What it does | Can it change anything? |
|---|---|---|---|
| `volunteer-onboarding` | any signed-in volunteer, own profile only | maps "what I can do" to catalogue skills and causes, with a reason for each | saves the profile; submits for vetting; ticks off the volunteer's current step in an organisation's onboarding workflow, or in a project's team onboarding, both of which it reads from the Relate graph. Each waits for approval. It cannot accept anyone onto a team |
| `project-scoping` | active volunteers, for an organisation they belong to | drafts title, summary, cause and skills; flags overlap with active projects | saves a private draft, after approval. Never submits for review |
| `project-review` | the organisation's reviewers and admins, on a suggestion awaiting review | checks clarity, fit, skills and overlap; recommends a decision with a reason for the author | no. The reviewer decides |
| `match-shortlist` | the project's lead, or an admin of its organisation | recommends which of the graph's candidates to invite to cover the uncovered skills; names any gap left | sends an invitation, after approval |
| `match-explainer` | a volunteer, for an organisation they volunteer with | explains why each project matches, what their own exclusions rule out, and where else in the network a skill they offer is needed | no |
| `audit` | system admins; org admins for their own organisation (`org_id`) | explains the automatic access and usage checks in order of severity | no |

What holds for all of them, in code and not in a prompt:

- **Who is acting comes from the session.** No tool takes a user ID for "me", so a prompt cannot
  point an assistant at someone else's data.
- **Every tool calls the same service function as the API**, with the caller's ID, so each role
  check runs again inside the tool. A run is also authorised before a model is asked anything.
- **Writes wait for approval.** A tool that changes something validates its arguments, then
  stops the run (`ApprovalRequired`). The API answers `awaiting_approval` with exactly what
  would be done; `POST /agents/runs/{run}/approval` continues or refuses it. Only whoever
  started a run can answer it, once.
- **Outputs are checked against the data** by output validators: every skill, cause, person and
  project must be one the application returned; an exclusion cannot be changed; a shortlist's
  remaining gaps and the audit's overall verdict are computed, not taken from the model.
- **Runs are limited**: requests, tool calls, tokens and wall-clock time per run, and runs per
  account per day (`AGENT_*`; see [Tooling](tooling.md#11-configuration)).
- **The audit assistant is a pipeline** (`pydantic_graph`): three plain-code steps gather the
  roles, the usage figures and the checks; only the last step asks the model.

```sh
TOKEN=...   # asha@cyberscallywags.uk, as above
curl -s -X POST localhost:8080/api/v1/agents/volunteer-onboarding \
  -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' \
  -d '{"message":"I do bookkeeping for a small charity and would like to help with fundraising."}'
# -> {"status":"awaiting_approval","pending":[{"tool":"save_profile","summary":"Save to your profile: ..."}]}
curl -s -X POST localhost:8080/api/v1/agents/runs/$RUN/approval \
  -H "Authorization: Bearer $TOKEN" -H 'content-type: application/json' -d '{"approve":true}'
```

The assistants are available over the JSON API and, for the audit assistant, in the admin
console. The server-rendered pages and the mobile app do not call them yet. They have been
tested with scripted stand-in models only; no run against a real model is recorded.

## Audit trail

`src/app/audit.py`, table `audit_log`. Role grants and removals are written in the transaction
that makes them. Every request that changes something, and every request that is refused, is
recorded with the acting account, the route as declared (never the IDs or anything typed) and
the outcome. Sign-ins and assistant runs, approvals and refused tool calls are recorded too.

System admins read it in the console's **Audit** section or under `/admin/audit/*`: the trail,
who holds which role, usage by action and by assistant (runs, failures, tokens), and the
**checks**: a suspended account that still holds a role, an organisation with no admin, a single
system admin, repeated refusals, bursts of failed sign-ins, self-granted roles, an assistant
that keeps failing. `uv run python -m app.cli audit` prints the checks and exits 1 if any is
high. Rows older than `AUDIT_RETENTION_DAYS` (400 by default) are pruned.

An org admin reads their own organisation's part of all of this, in the same console section or
under `/admin/orgs/{org}/audit/*`: the rows filed under the organisation (its role changes,
requests to its routes including refused ones, assistant runs about it), who holds its roles,
and the checks about it. Sign-ins and system roles belong to no organisation and are not shown.
A request is filed under the organisation its URL names, when there is one with that ID.

## Logfire

`src/app/observability.py`. Set `LOGFIRE_TOKEN` and each request is one trace: the HTTP span,
the assistant run, each model request and tool call with token counts, and the placement sweep.
Counters cover audit events and assistant runs. Each run's row keeps its trace ID. With no token
everything still runs and is sent nowhere. Request headers, bodies and endpoint arguments are
not recorded, and prompts and model output are left off the spans when `APP_ENV=production`
unless `LOGFIRE_INCLUDE_CONTENT=true`.

## Evals

`src/app/agents/evaluators.py` and `evals.py`.

- *Online*: two deterministic evaluators run in the background on every live run and send their
  result to Logfire on the run's own trace: `NoContactDetails` (no email or phone number in an
  output) and `ReasonsGiven` (every suggestion says why).
- *Offline*: `uv run python -m app.cli evals [--agent NAME] [--judge]` runs each assistant's
  dataset against a disposable copy of the demo with the configured model, scores it (expected
  skills, recommendation, approval behaviour, request and tool-call limits; `--judge` adds an
  LLM judge for tone), and exits 1 if an assertion fails. With `LOGFIRE_TOKEN` set each dataset
  is an experiment in Logfire.
