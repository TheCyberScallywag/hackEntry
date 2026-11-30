# Devpost submission draft

**Status: draft. Not submitted.** The project owner should check the current hackathon rules
first, add the video and repository links, and submit. The video has not been recorded yet.

- **Theme:** Context, connected
- **Project name:** Volunteer Network
- **Tagline:** One volunteer account for helping several organisations, with a Relate graph that
  decides who fits which project and explains why.

## Inspiration

Skilled volunteers often help more than one organisation. Each organisation keeps its own
spreadsheet of who can do what, so volunteers retype their skills everywhere and coordinators
can't see who might help or what is still missing. We wanted one profile that the volunteer
controls, shared only with the organisations they choose, and matches that explain themselves.

## What it does

- **One account, many organisations.** Sign up once, opt in to the organisations you want to
  help, and switch between them without signing in again. Each organisation sees you only after
  you opt in there.
- **A profile the volunteer controls.** For each skill in a shared catalogue (cooking, van
  driving, active listening, Welsh translation, literacy tutoring, bookkeeping, fundraising,
  carpentry, gardening, data analysis and more), you choose *have*, *offer* or *exclude*. You can
  also prefer or exclude causes such as Homelessness, Education, Food Security and Environment.
- **Verified projects.** Any vetted volunteer can suggest a project to an organisation they
  belong to, as a private draft first if they wish. Only that organisation's reviewers can
  request changes, reject or approve it, and never their own suggestions. An approval records
  who verified which revision and when. Reviewers can also withdraw a project.
- **Explainable matching.** Volunteers see ranked opportunities across their organisations. Each
  shows the skills they match, whether they share the cause, and what is still needed from
  others. Coordinators see eligible candidates for each required skill, and the required skills
  nobody can cover.
- **Vetted onboarding with role-based access.** A moderator screens every new volunteer before
  they can be matched. When Relate finds a vetted volunteer eligible for an active project, they
  join the project lead's ranked candidate list. The lead invites who they want, and the volunteer
  joins the team by saying yes. Projects go through review, scoping and activation, with a notification at
  every step. System admins, moderators, org admins, reviewers, team coordinators and project leads each see only
  what their role allows.
- **Onboarding that each organisation and project shapes.** On top of network-wide vetting, an
  organisation can ask new joiners to work through its own ordered steps, and a project can do
  the same for its team, each step optionally announced by an email.
- **A graph with a past and with neighbours.** Each spell on a team is kept as history, the lead
  rates how it went, and a volunteer chooses which organisations may see a summary of their work
  elsewhere. Skills sit in a small ontology, so coordinators also see who is *close* to a skill
  they lack, and a volunteer can ask where else in the network a skill they offer is needed.
- **One API for every action** (`/api/v1`, 100 endpoints, OpenAPI docs at `/api/docs`). The
  **mobile companion** (Ionic: matches, opportunities, notifications, profile) and the
  **Streamlit admin console** (screening, organisations, onboarding, roles, audit, the graph
  drawn) are both pure API clients.
- **Six optional assistants** (Pydantic AI) that explain and advise through the same services.
  They act only as the signed-in user, every change waits for that user's approval, and the
  graph still decides every match. An audit trail with automatic checks records who did what.

## How we built it: how we use Relate, and why

Relate is the matching engine. Organisations, opaque volunteer IDs, skills, causes, approved
projects and every offer, preference and exclusion are nodes and relationships in one embedded,
single-file `.rl` store: 9 node labels and 25 relationship types. A single Cypher query makes each matching decision by walking:

`Organisation -OWNS_PROJECT-> Project -SERVES_CAUSE-> Cause`
`Project -REQUIRES_SKILL-> Skill <-HAS_SKILL / OFFERS_SKILL- Volunteer -VOLUNTEERS_WITH-> Organisation`

`VOLUNTEERS_WITH` exists only for vetted volunteers, so the graph itself enforces "no matching
before screening". Accepted placements become `Volunteer -ON_TEAM-> Project`. The same query that
explains a match also drives the eligibility notifications.

Exclusions are checked with `NOT EXISTS {}`: an `EXCLUDES_CAUSE` edge to the project's cause, or
an `EXCLUDES_SKILL` edge to any of its required skills. `PREFERS_CAUSE` sets the ranking. The
same query returns the explanation (matched skills, optional skills, remaining needs, preferred
cause), so the explanation can never disagree with the decision.

- **SQLite** stays the transactional source of truth for identity, sessions, roles, profile
  edits and review history. Passwords, emails, sessions and private notes never reach the graph.
- **An outbox projector** reconciles each change into Relate with idempotent upserts and removal
  of stale edges. Results are withheld while a relevant update is pending, so nobody sees a stale
  match, and a restart replays anything left over.
- **The embedded `relate-db` binding** (PEP 249) runs in-process on Python 3.14. A real
  persistent store, `data/demo.rl`, is committed so judges can inspect it with `relate` or
  `uv run task inspect`.
- Further Cypher queries answer the questions around a match: coverage gaps, what a
  volunteer's own exclusions hid, who is close through a related skill, where else a skill is
  needed, what a candidate has done before, and which onboarding step someone has reached.
- An optional, explicitly invoked AuraDB push and parity check runs the same Cypher in the
  cloud. It has not been run against a live instance.

**Stack:** Python 3.14, uv, FastAPI, Jinja2, SQLite, Relate 1.0.1, Pydantic AI and Logfire, Ionic
and Angular, Streamlit and Docker Compose. The docs have a page on [how the application uses Relate](relate.md) and a
full [tooling list](tooling.md).

## Challenges

- Relate locks the store exclusively, including for readers. We open it per unit of work, keep a
  single writer per process, and retry a bounded number of times when another process holds it.
  That lets the `relate` CLI inspect the live store while the app runs.
- Keeping two stores consistent without showing stale matches. The outbox reconciles to the
  current state rather than replaying events, and SQL freshness checks hold results back until
  the graph catches up.
- Agreeing on one precise reading of the rules. An exclusion beats any other matching skill, an
  excluded optional skill only drops out of scoring, and "has but doesn't offer" is not eligible.

## Accomplishments

- An end-to-end slice: signup, organisation selection, suggestion, scoped approval, publication
  and explainable matching. It runs from a clean clone with uv or with Compose.
- 433 automated backend tests against real Relate stores and 39 mobile tests (plus gated AuraDB
  and Compose tests), including forged-ID tenant isolation, stale approvals, exclusion
  precedence and restart/replay.
- A demo that starts with every state the application can reach, built by playing the fixture
  through the application's own services, and a test that fails if a state is missing.
- Changing one exclusion visibly changes the Relate result: a volunteer drops out of a project,
  and the coordinator sees new coverage gaps.

## What we learned

Modelling consent as edges (`VOLUNTEERS_WITH`, `OFFERS_SKILL`, `EXCLUDES_SKILL`) makes privacy
and matching rules easy to see in the query itself. An embedded graph is a good fit for
portable, reproducible demos.

## What's next

Availability and scheduling, reviewer invitations instead of operator-granted roles, the
assistants in the web pages and the mobile app (they are API-only today, and tested with
stand-in models only), and a native build of the companion.

## Reuse and AI disclosure

This entry builds on the owner's own full-stack template and an earlier command-line proof of
concept. Most of the code was written with significant help from an AI coding assistant (Claude,
Anthropic). [Reuse and attribution](reuse-and-attribution.md) lists what was reused and what was
built for this entry.

## Try it

```sh
uv sync --locked && uv run task web        # http://localhost:8080
# demo login: asha@cyberscallywags.uk / demo-password-1 (reviewers: rhiannon@datakind.uk, kofi@cyberscallywags.uk)
# every account and a walkthrough: docs/content/project/demo-guide.md
uv run task inspect                        # inspect the bundled Relate graph
```
