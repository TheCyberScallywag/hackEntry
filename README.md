<p align="center">
  <img src="brand/images/hero.svg" alt="Volunteer Network: connect people, skills and causes. Built with Relate by Neo4j for Hackathon 2026 by Cyber Scallywags">
</p>

# Volunteer Network

**One volunteer account for helping several organisations, with a Relate graph that decides who
fits which project and explains why.**

> All people, projects and accounts in this repository are fictional. *DataKind UK*,
> *Cyber Scallywags* and *InterLinkRCT* are used as illustrative organisations only. Their use
> implies no endorsement or live partnership. The names can be changed with `ORG_NAMES`, which
> also removes their logos and photographs (see [`data/orgs/`](data/orgs/README.md)) from the
> `/showcase` page.

- [Use case](#use-case)
- [How it uses Relate](#how-it-uses-relate)
- [Setup and run](#setup-and-run)
- [Where the data lives](#where-the-data-lives)
- [Try the demo](#try-the-demo)
- [What is in the repository](#what-is-in-the-repository)
- [Matching rules](#matching-rules)
- [Documentation](#documentation)
- [Tests](#tests)
- [Optional AuraDB](#optional-auradb)
- [Reuse, AI assistance and licences](#reuse-ai-assistance-and-licences)

## Use case

Small charities and community groups each keep their own list of volunteers. A volunteer who
helps three organisations fills in three forms, and none of the organisations can see why
someone was suggested for a project, or which skills a project still lacks.

Volunteer Network gives a volunteer one profile and lets them choose which organisations can see
it. They say which skills they have, which they offer and which they never want to be matched
on, and they can prefer or exclude causes. A moderator vets each volunteer once, for the whole
network. Active volunteers can suggest projects, an organisation's reviewers approve them, and
the project lead gets a ranked list of candidates to invite. Every match comes with its reasons:
which skills matched, whether the volunteer prefers the cause, and what is still needed from
others.

The relationships that matter:

- **Volunteer to organisation** (`VOLUNTEERS_WITH`): exists only while the volunteer has opted in
  and has been vetted, so nobody is matched before then.
- **Volunteer to skill** (`HAS_SKILL`, `OFFERS_SKILL`, `EXCLUDES_SKILL`): having a skill, offering
  it, and refusing to be matched on it are three separate edges. An exclusion on a required skill
  rules the whole project out for that volunteer.
- **Volunteer to cause** (`PREFERS_CAUSE`, `EXCLUDES_CAUSE`): a preference raises a match in the
  ranking, and an exclusion removes it.
- **Organisation to project to skill and cause** (`OWNS_PROJECT`, `REQUIRES_SKILL`,
  `BENEFITS_FROM_SKILL`, `SERVES_CAUSE`): what a project needs, what would help, and what it is
  for.
- **Volunteer to project** (`ON_TEAM`): who is on the team. A required skill counts as covered
  only when someone who offers it is on the team.

A match is a path: from an organisation, through one of its active projects, to a skill the
volunteer has and offers, with no exclusion edge leading back to that project's cause or required
skills. The same traversal returns the explanation, so a result and its reasons cannot disagree.

## How it uses Relate

[Relate](https://relatedb.ai/docs/) is an embedded graph database queried in Cypher, published
by Neo4j Labs as an experimental project (not a supported Neo4j product). This section is the
summary; [docs/content/project/relate.md](docs/content/project/relate.md) is the full account.

- **Mode: single file.** The whole graph is one `.rl` file, so the demo graph is committed to
  the repository and anyone who clones it can query it straight away, with no database server
  and no cloud account. The engine (`relate-db==1.0.1`) runs inside the application's process.
  The file persists across restarts, and the app works on its own writable copy, so the
  committed file never changes while the demo runs.
- **Relate is the matching engine.** One Cypher query (`MATCH_CANDIDATES` in
  [src/app/graph/cypher.py](src/app/graph/cypher.py)) decides every match and returns its
  explanation. No application code re-implements the rules.
- **SQLite is the source of truth.** It holds accounts, sessions, roles and the review history.
  Each change is written there with an outbox row in one transaction, and a projector then
  rebuilds that part of the graph in Relate. SQLite is consulted around a graph read only to
  check access and freshness and to supply display names.
- **The graph holds no personal data.** Volunteers are opaque IDs: no names, emails or
  passwords.
- **Single writer.** Relate locks the file for every opener, so the app opens it once per unit
  of work (about 0.2 ms on the demo graph) and retries a bounded number of times if another
  process holds it. That is why the `relate` CLI can read the live store while the app runs.

The graph models organisations, their projects, a shared catalogue of skills and causes,
volunteers, their history and the onboarding steps, in 9 node labels and 25 relationship types:

```text
(:Organisation)-[:OWNS_PROJECT]->(:Project)-[:SERVES_CAUSE]->(:Cause)-[:IN_THEME]->(:CauseTheme)
(:Project)-[:REQUIRES_SKILL|BENEFITS_FROM_SKILL]->(:Skill)
(:Skill)-[:IN_AREA]->(:SkillArea)-[:BROADER]->(:SkillArea)      (:Skill)-[:RELATED_TO]->(:Skill)
(:Volunteer)-[:VOLUNTEERS_WITH|SHARES_HISTORY_WITH]->(:Organisation)
(:Volunteer)-[:HAS_SKILL|OFFERS_SKILL|EXCLUDES_SKILL|WANTS_TO_LEARN]->(:Skill)
(:Volunteer)-[:PREFERS_CAUSE|EXCLUDES_CAUSE]->(:Cause)
(:Volunteer)-[:ON_TEAM]->(:Project)
(:Volunteer)-[:HAD_ENGAGEMENT]->(:Engagement)-[:ON_PROJECT]->(:Project)
(:Engagement)-[:DEMONSTRATED]->(:Skill)
(:Organisation)-[:HAS_ONBOARDING_STEP]->(:OnboardingStep)-[:NEXT_STEP]->(:OnboardingStep)
(:Project)-[:HAS_TEAM_STEP]->(:OnboardingStep)
(:Volunteer)-[:AT_STEP|COMPLETED_STEP]->(:OnboardingStep)
```

What Relate answers, all in Cypher:

| Question | Query |
|---|---|
| Who is eligible for which project, ranked, and why? | `MATCH_CANDIDATES` |
| Which required skills have nobody, in the organisation or on the team? | `COVERAGE_GAPS`, `TEAM_COVERAGE` |
| What did this volunteer's own exclusions rule out? | `EXCLUDED_FOR_VOLUNTEER` |
| Where else is this volunteer needed, across organisations? | `NEEDED_ELSEWHERE` |
| Who is close, through an adjacent skill in the ontology? | `CLOSE_CANDIDATES` |
| Which projects would teach a skill the volunteer wants to learn? | `LEARNING_OPPORTUNITIES` |
| What has a candidate done before, where they agreed to share it? | `CANDIDATE_EXPERIENCE` |
| Which onboarding step has a volunteer reached, and who completes it? | `ONBOARDING_FOR_VOLUNTEER` |

**Why a graph, and why Relate.** The question has the shape of a path, so it is a short `MATCH`
with `NOT EXISTS {}` and not a set of join tables plus application code that has to agree with
them. The fields that justify a match come from the same traversal that made it. The store is
one file that judges can clone and inspect. And the Cypher is in the Neo4j 5 dialect, so the
optional AuraDB parity check runs the same query text on a cloud instance.

## Setup and run

Prerequisites: [uv](https://docs.astral.sh/uv/). uv installs Python 3.14 if it is missing, and
the Relate engine comes from the locked `relate-db` wheel, so nothing else needs installing.

```sh
git clone https://github.com/TheCyberScallywag/hackEntry.git && cd hackEntry
uv sync --locked
```

First result, straight from the bundled graph (no server needed):

```sh
uv run task inspect
```

The first rows of its output (23 in all; volunteer IDs are opaque in the graph, and the CLI
labels the known demo IDs):

```text
organisation     | project                            | cause             | skill                         | eligible_volunteers
-----------------+------------------------------------+-------------------+-------------------------------+---------------------------------------------
Cyber Scallywags | Winter Outreach Kitchen            | Homelessness      | Active listening              | Asha (u_8d06f6350514542f)
Cyber Scallywags | Winter Outreach Kitchen            | Homelessness      | Community cooking             | Asha (u_8d06f6350514542f)
Cyber Scallywags | Winter Outreach Kitchen            | Homelessness      | First aid                     | — coverage gap —
Cyber Scallywags | Winter Outreach Kitchen            | Homelessness      | Van driving                   | Bryn (u_b2fc33a819a557b1)
...
DataKind UK      | Food Bank Demand Dashboard         | Food Security     | Bookkeeping                   | Cerys (u_8e53893c6dce5e79), Dev (u_9d1d1a6fd5d559ae)
DataKind UK      | Food Bank Demand Dashboard         | Food Security     | Spreadsheet and data analysis | Asha (u_8d06f6350514542f), Dev (u_9d1d1a6fd5d559ae)
...
InterLinkRCT     | Community Garden Raised Beds       | Environment       | Carpentry                     | Bryn (u_b2fc33a819a557b1)
InterLinkRCT     | Community Garden Raised Beds       | Environment       | Gardening                     | — coverage gap —
```

Then run the app:

```sh
uv run task web          # http://localhost:8080 (seeds the demo on first start)
```

Sign in as `asha@cyberscallywags.uk` with the password `demo-password-1`. She volunteers with
two organisations, so one profile is matched against each.

On its first start, `task web` seeds the demo if `var/` is empty. `uv run task reset` puts the
demo back to its starting state whenever you want. It deletes only `var/dvn.sqlite3` and
`var/graph.rl`, and it refuses to run when `APP_ENV=production`.

### The other services

```sh
uv sync --locked --group admin && uv run task admin        # admin console, http://localhost:8501
uv sync --locked --group docs  && uv run task docs_serve   # docs portal and manual, http://localhost:8200
```

Sign in to the admin console as Sam (system admin), Mo (moderator), Kofi or Rhiannon (org
admins); their addresses are [below](#try-the-demo).

### The whole stack with Docker Compose

```sh
docker compose up -d --build --wait     # or: uv run task up
# web http://localhost:8080 · mobile http://localhost:8100 · admin http://localhost:8501
# docs http://localhost:8200 · mail inbox http://localhost:8025
docker compose exec web python -m app.cli inspect
docker compose down -v                  # removes the demo volume
```

If those ports are already in use, run
`WEB_PORT=18080 ADMIN_PORT=18501 MOBILE_PORT=18100 DOCS_PORT=18200 MAIL_PORT=18025 docker compose up -d --build --wait`.
The web container copies the bundled `data/demo.rl` into the `dvn-data` volume on its first start
and seeds the demo accounts. The admin container shares that volume. The mobile image runs the
Ionic lint and unit tests while it builds. Its nginx then proxies `/api/` to the web app.

The stack binds to `127.0.0.1` only. To reach it from outside, put a Cloudflare Tunnel token in
`.env` as `CLOUDFLARE_TUNNEL_TOKEN` (see `.env.example`) and start the opt-in `tunnel` profile:

```sh
docker compose --profile tunnel up -d --build --wait     # or: uv run task tunnel
docker compose logs tunnel                               # "Registered tunnel connection" when up
```

The `tunnel` service runs `cloudflared` on the Compose network, so the tunnel's public hostnames
(Cloudflare Zero Trust > Networks > Tunnels) point at service names: `http://web:8080`,
`http://mobile:8080`, `http://admin:8501` or `http://docs:8080`. The demo accounts share one
published password, so put anything you expose behind a Cloudflare Access policy.

### Other commands

| Command | What it does |
|---|---|
| `uv run task reset` | puts the demo back to its starting state |
| `uv run python -m app.cli matches --org datakind-uk --store data/demo.rl` | ranked candidates for one organisation, straight from Relate |
| `uv run python -m app.cli schema --store data/demo.rl` | the graph's constraints and indexes |
| `uv run python -m app.cli status` / `drain` | the projection outbox: what is pending; project it now |
| `uv run python -m app.cli audit` | the automatic access and usage checks |
| `uv run task test` / `lint` | the test suite, on temporary SQLite and real Relate stores; Ruff |
| `uv run task --list` | every task |

The six AI assistants are optional and stay off until `AGENT_MODEL` is set. Matching does not
depend on them. [Tooling](docs/content/project/tooling.md) lists every task, command and
setting.

## Where the data lives

- **`data/demo.rl`**: the persistent Relate store, committed read-only. It holds 145 nodes and
  451 relationships: 3 organisations, 16 projects (11 active, 5 completed), 41 volunteer IDs,
  15 skills in 16 skill areas, 5 causes in 3 themes, 36 engagements and 10 onboarding steps.
  Seventeen of the relationships are `ON_TEAM`.
- **`data/fixtures/catalogue.json`** and **`data/fixtures/demo.json`**: the source the store is
  built from. `uv run task bundle` rebuilds `data/demo.rl`, and a test fails if the committed
  file differs from that rebuild.
- **`var/graph.rl`**: the app's writable copy of the store, created on first start alongside
  `var/dvn.sqlite3`. `var/` is git-ignored. In Docker Compose both live in the `dvn-data` volume
  at `/data`.
- **`data/orgs/`**: logos, photographs and short profiles of the illustrative organisations.
  They are not covered by the repository's licences; see [its README](data/orgs/README.md).

With the [Relate CLI](https://relatedb.ai/docs/get-started/install/) (1.0.1) installed, the
committed file can be queried directly, and so can the live store while the app is running:

```sh
relate --database data/demo.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS nodes ORDER BY label"
relate --database data/demo.rl --read-only --mode table \
  "MATCH (o:Organisation)-[:OWNS_PROJECT]->(p:Project)-[:REQUIRES_SKILL]->(s:Skill)
   RETURN o.name AS organisation, p.title AS project, collect(s.name) AS required ORDER BY organisation"
```

## Try the demo

Every demo account uses the password **`demo-password-1`**. The demo starts with 41 fictional
people and 26 project suggestions, arranged so that every state the application can reach is
there to look at from the first sign-in. These are the accounts the walkthrough uses; the
[demo guide](docs/content/project/demo-guide.md) lists the whole cast and what each starts with.

| Email | Role | Shows |
|---|---|---|
| `asha@cyberscallywags.uk` | volunteer in DataKind UK and Cyber Scallywags; lead of Winter Outreach Kitchen | one profile across two organisations; a suggestion in review and a private draft |
| `rhiannon@datakind.uk` | **org admin**, DataKind UK | the right reviewer for Asha's suggestion |
| `zoe@datakind.uk`, `ella@datakind.uk` | **team coordinator** and **reviewer**, DataKind UK | what each role can and cannot do |
| `kofi@cyberscallywags.uk` | **org admin**, Cyber Scallywags | a system admin's console sections (users and roles, audit, graph) for his own organisation; no standing in DataKind UK |
| `mo@cyberscallywags.uk` | **moderator** | the volunteer screening queue |
| `nia@cyberscallywags.uk` | volunteer, **in screening** | not matchable until vetted; her first aid fills a gap |
| `gwen@cyberscallywags.uk` | volunteer | a hard exclusion: offers cooking but excludes *active listening* |
| `sam@cyberscallywags.uk` | **system admin** | users and roles, projection, the graph drawn, the audit trail |

1. Sign in as **Asha**. Open the organisation menu in the header and switch between Cyber
   Scallywags and DataKind UK. Switching does not sign her in again, and it is a separate action
   from joining.
2. *My suggestions* shows **Outreach Data Audit** as *In review* and **Password Manager Clinic**
   as a *Draft* that only she can see.
3. Sign in as **Kofi**. The DataKind UK review queue gives him a 403 and the suggestion a 404.
4. Sign in as **Rhiannon**, open the suggestion from the *Review queue* and choose *Approve and
   activate*. The approval records her name, the revision and the time, and the project becomes
   active once it has been projected to Relate.
5. As Rhiannon, open the published project. Asha, its author, is its lead and on its team; Dev
   is a candidate for *Spreadsheet and data analysis*; there are no gaps. **Zoe** sees the same
   candidates but gets a 403 on the review queue; **Ella** sees the queue and the coverage but
   not the candidates.
6. As **Asha**, open *Profile* and set *Active listening* to **Exclude**. Her matches page now
   lists Winter Outreach Kitchen and Outreach Data Audit under *Hidden by your exclusions*. In
   Rhiannon's view, *Active listening* is now a coverage gap.
7. In the admin console, sign in as **Mo** and approve **Nia** from *Volunteer screening*. Relate
   now finds her eligible for Winter Outreach Kitchen, so she becomes a candidate for *First
   aid*. Asha invites her, Nia says yes on *Opportunities*, and she is on the team, stored in
   Relate as `(:Volunteer)-[:ON_TEAM]->(:Project)`.

## What is in the repository

| Surface | Tech | Local URL |
|---|---|---|
| JSON API: every action in the system (100 endpoints) | FastAPI, bearer tokens, OpenAPI docs | http://localhost:8080/api/docs |
| Web app (volunteers, project leads, reviewers, org admins) | FastAPI + Jinja2, server-rendered forms, responsive | http://localhost:8080 |
| Mobile companion (matches, opportunities, notifications, profile, suggestion status) | Ionic + Angular, JSON API only | http://localhost:8100 (Compose) |
| Admin console (screening, organisations, onboarding, users and roles, audit, projection, graph) | Streamlit, JSON API only | http://localhost:8501 |
| Six optional assistants (onboarding, scoping, review, shortlist, explainer, audit) | Pydantic AI; off until `AGENT_MODEL` is set | `/api/v1/agents` |
| Docs portal and reference manual | Zensical (portal) + Sphinx/Furo (manual at `/manual/`) | http://localhost:8200 |
| Mail sidecar (onboarding emails; catches everything, delivers nothing) | Mailpit, SMTP on `mail:1025` | http://localhost:8025 (Compose) |
| Matching graph | Relate 1.0.1, embedded single-file `.rl` store | `data/demo.rl` (bundled, read-only) |
| Transactional store | SQLite (WAL) | `var/dvn.sqlite3` (runtime, ignored) |

```mermaid
flowchart LR
  subgraph Clients
    W[Web pages + forms]
    M[Ionic companion]
    ADMIN[Streamlit console]
  end
  W -- cookie session + CSRF --> APP[FastAPI app]
  M -- bearer token --> APP
  ADMIN -- bearer token --> APP
  APP -- authoritative writes + outbox, one transaction --> SQL[(SQLite)]
  APP -- match / browse queries --> REL[(Relate .rl)]
  PROJ[Projector] -- reads outbox + current state --> SQL
  PROJ -- idempotent upserts, stale-edge removal --> REL
  CLI[app.cli aura-push / aura-parity] -. explicit, off request path .-> AURA[(AuraDB dev)]
```

Code map:

| Path | Purpose |
|---|---|
| `src/app/web/api.py`, `onboarding_api.py`, `agents_api.py` | the JSON API: every action, under `/api/v1` |
| `src/app/web/main.py`, `web/pages/`, `templates/` | the app factory and the server-rendered pages |
| `src/app/web/schemas.py` | the API contract: every request body and response model |
| `src/app/services/` | domain operations with server-side authorisation: access, roles, vetting, organisations, profiles, submissions, teams, onboarding, engagements |
| `src/app/placements.py` | candidate sweep from Relate matches, invitations, teams, reminders and expiry |
| `src/app/matching.py` | access and freshness checks around Relate queries |
| `src/app/graph/` | Relate adapter, Cypher, projector and AuraDB |
| `src/app/agents/` | the six assistants, their runner, evaluators and offline suites |
| `src/app/audit.py`, `observability.py` | the audit trail and its checks; Logfire traces |
| `src/app/notify.py`, `mailer.py` | in-app notifications; the email outbox and SMTP delivery |
| `src/app/auth.py` | Argon2id hashing and opaque sessions |
| `src/app/sqlstore.py` | SQLite schema |
| `src/app/runtime.py` | wiring and the demo seed |
| `src/app/cli.py` | operator commands |
| `src/app/admin/main.py` | Streamlit admin console (an API client) |
| `src/app/brandkit.py`, `brand/` | the brand kit every surface takes its name, colours and images from ([brand/README.md](brand/README.md)) |
| `mobile/` | Ionic app |

## Matching rules

Matching follows one interpretation, and the UI, these docs and
[tests/test_matching.py](tests/test_matching.py) all use it:

| Condition | Result |
|---|---|
| Volunteer opted in to the project's organisation, and the project is verified and published | The project is considered for matching |
| Project serves a cause the volunteer excluded, or requires a skill the volunteer excluded | The volunteer–project pair is excluded, even when another skill matches |
| Volunteer has **and** offers at least one required skill | They are a candidate for each eligible skill |
| Volunteer prefers the project's cause | Ranked ahead of otherwise comparable eligible matches |
| Volunteer has no cause preference | Skills-based matches are allowed for every cause they have not excluded |
| Volunteer excludes an optional skill | That skill is left out of explanations and scoring, and the pair is not excluded |
| A required skill has no eligible volunteer in that organisation | A coverage gap is shown |

Ranking is deterministic: preferred cause first, then the number of required skills covered, then
the number of optional skills offered, then stable IDs. A partial match is presented as a
contribution opportunity, with the skills still needed from others. Volunteers can turn on a
*Preferred causes only* filter. Exclusion explanations are visible only to the volunteer
concerned. Reviewers see eligible candidates and gaps.

Beside the candidates, the coverage page lists volunteers who are *close*: they lack a required
skill but offer a related one. Close never means eligible, and the rules above are unchanged by
it.

## Documentation

The pages live in [docs/content](docs/content) and are served by `uv run task docs_serve` (or
the Compose `docs` service) as a portal, with a Sphinx reference manual at `/manual/`.

| Page | What it covers |
|---|---|
| [Demo accounts and walkthrough](docs/content/project/demo-guide.md) | the whole cast, the states the seed covers, the walkthrough, more to try |
| [Roles and onboarding](docs/content/project/roles-and-onboarding.md) | who can do what; vetting, candidates and teams; organisation and team onboarding; history and ratings |
| [The API, assistants and audit](docs/content/project/api.md) | every endpoint, the six assistants and their controls, the audit trail, Logfire and evals |
| [Security and privacy](docs/content/project/security.md) | sessions, CSRF, tenant isolation, what the graph holds, production guards |
| [Solution architecture](docs/content/project/solution-architecture.md) | components, data model, RBAC, workflows as diagrams, decisions and limitations |
| [Relate in this application](docs/content/project/relate.md) | the store files, the adapter, the projector, every query and the screens it serves, the matching query line by line |
| [Tooling](docs/content/project/tooling.md) | every tool with its version, every task, CLI command and setting |
| [Verification record](docs/content/project/verification.md) | what was run, when, and what was not |
| [Demo video script](docs/content/project/demo-script.md), [Devpost draft](docs/content/project/devpost.md) | the submission materials |
| [Reuse and attribution](docs/content/project/reuse-and-attribution.md) | what was reused, what is new, the AI-assistance disclosure, licences |

The Markdown files at the repository root whose names end in `_REVIEW`, `_PROPOSAL` or
`_RECOMMENDATIONS` are dated review notes kept as a record. They describe the code as it was
when each was written and are not maintained. The architecture
[PDF](docs/content/project/solution-architecture.pdf) is likewise an earlier snapshot of that
page.

To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md); to report a vulnerability,
[SECURITY.md](SECURITY.md).

## Tests

```sh
uv run task test                # pytest: temporary SQLite + real Relate stores per test
uv run task lint
uv run task hooks               # every pre-commit hook on every file
docker build -f docker/mobile.Dockerfile --target test .     # Ionic lint + unit tests
COMPOSE_WEB_URL=http://localhost:8080 COMPOSE_MOBILE_URL=http://localhost:8100 \
  COMPOSE_ADMIN_URL=http://localhost:8501 uv run pytest -m compose --no-cov
```

There are 435 backend tests (433 run locally; the AuraDB and Compose tests are gated) and 39
mobile tests. No test reaches a real language model, and nothing is mocked except the AuraDB
driver, the models and Streamlit. The suite covers:

- one login across organisations, role and tenant isolation, and forged IDs
- suggestions from private draft to withdrawal, including stale, repeated and self-approval
  attempts
- every row of the matching-rules table, and profile edits propagating to Relate
- projection failure, withheld results, restart and replay, and persistence across restarts
- volunteer onboarding end to end, invitations, reminders and expiry, team onboarding,
  suspension and removal
- organisation onboarding workflows, email templates and delivery
- participation history, ratings, history sharing, learning goals, the skills ontology and
  "where am I needed"
- the demo seed: every state the schema allows is present, in every organisation
- the bundled store matching a fresh build, the graph schema, and the AuraDB push and parity
  check against a stand-in driver
- the API contract, the admin console for each role, and the operator CLI
- each assistant: what it may read, what waits for approval, what each output validator sends
  back, run limits and quotas
- the audit trail and its checks, Logfire traces captured in memory, and the evaluators

Latest results are in
[docs/content/project/verification.md](docs/content/project/verification.md).

## Optional AuraDB

Local signup, approval and matching never need Aura credentials. AuraDB is an explicit, opt-in
destination for the synthetic graph plus a match-parity check. It uses the Neo4j Python driver
and never runs on the request path. Use a designated **dev** instance:

```sh
cp .env.example .env            # fill AURA_URI=neo4j+s://..., AURA_PASSWORD=...
uv sync --locked --group aura
uv run --env-file .env python -m app.cli aura-push     # nodes get dvn_scope="dvn-demo-v1"
uv run --env-file .env python -m app.cli aura-parity   # same MATCH_CANDIDATES text on both engines
uv run --env-file .env pytest -m aura --no-cov
```

`aura-push` deletes only nodes whose `dvn_scope` is `dvn-demo-v1`, then copies every node and
relationship from the writable Relate store. `aura-parity` compares normalised result rows for
each organisation and exits with a non-zero status on any difference. **Status: not yet run
against a live instance.** No dev instance or credentials were available while this was built;
both commands are tested against a stand-in driver.

## Reuse, AI assistance and licences

See [docs/content/project/reuse-and-attribution.md](docs/content/project/reuse-and-attribution.md)
for what came from the earlier template and the earlier PoC, what was built for this entry, the
AI-assistance disclosure, and the licences of dependencies. The code is MIT ([LICENSE](LICENSE)).
`brand/` is the project's brand kit, under CC0 ([TRADEMARKS.md](TRADEMARKS.md)). Relate is
distributed by its authors under Apache-2.0 (binary).
