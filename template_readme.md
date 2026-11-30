# Volunteer Network
One volunteer account for helping several organisations, with a Relate graph that decides who fits which project and explains why.

## Use case
Small charities and community groups each keep their own list of volunteers. A volunteer who helps
three organisations fills in three forms, and none of the organisations can see why someone was
suggested for a project, or which skills a project still lacks.

Volunteer Network gives a volunteer one profile and lets them choose which organisations can see
it. A moderator vets each volunteer once, for the whole network. Active volunteers can suggest
projects, an organisation's reviewers approve them, and the project lead gets a ranked list of
candidates to invite. Every match comes with its reasons: which skills matched, whether the
volunteer prefers the cause, and what is still needed from others.

The relationships that matter:

- **Volunteer to organisation** (`VOLUNTEERS_WITH`): exists only while the volunteer has opted in
  and has been vetted, so nobody is matched before then.
- **Volunteer to skill** (`HAS_SKILL`, `OFFERS_SKILL`, `EXCLUDES_SKILL`): having a skill, offering
  it, and refusing to be matched on it are three separate edges. An exclusion on a required skill
  rules the whole project out for that volunteer.
- **Volunteer to cause** (`PREFERS_CAUSE`, `EXCLUDES_CAUSE`): a preference raises a match in the
  ranking, and an exclusion removes it.
- **Organisation to project to skill and cause** (`OWNS_PROJECT`, `REQUIRES_SKILL`,
  `BENEFITS_FROM_SKILL`, `SERVES_CAUSE`): what a project needs, what would help, and what it is for.
- **Volunteer to project** (`ON_TEAM`): who is on the team. A required skill counts as covered
  only when someone who offers it is on the team.

A match is a path: from an organisation, through one of its active projects, to a skill the
volunteer has and offers, with no exclusion edge leading back to that project's cause or required
skills. The same traversal returns the explanation, so a result and its reasons cannot disagree.

## How it uses Relate
- Mode: single file
- Why this mode: the whole graph is one `.rl` file, so the demo graph is committed to the
  repository and anyone who clones it can query it straight away, with no database server and no
  cloud account. The engine (`relate-db==1.0.1`) runs inside the application's process. The file
  persists across restarts, and the app works on its own writable copy, so the committed file
  never changes while the demo runs. Relate locks the file for every opener, so the app opens it
  once per unit of work and acts as the single writer.
- What the graph models: organisations, their projects, a shared catalogue of skills and causes,
  and volunteers (as opaque IDs: the graph holds no names, emails or passwords). There are 9 node
  labels and 25 relationship types:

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

  What Relate answers, all in Cypher (`src/app/graph/cypher.py`):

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

  SQLite holds accounts, sessions, roles and the review history. Each change is written there
  with an outbox row in one transaction, and a projector then rebuilds that part of the graph in
  Relate. Relate makes every matching decision; SQLite is used only to check access and to supply
  display names.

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

The first rows of its output (23 in all):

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

Sign in as `asha@cyberscallywags.uk` with the password `demo-password-1` and open *My matches*.
She volunteers with two organisations, so the organisation menu in the header shows one profile
matched against each. The other demo accounts (moderator, org admins, reviewers, team
coordinators, project leads; 41 in all) use the same password. The repository's `README.md` has
a seven-step walkthrough, and `docs/content/project/demo-guide.md` lists every account and the
state it starts in. All people and accounts are fictional.

Other commands:

| Command | What it does |
|---|---|
| `uv run task reset` | puts the demo back to its starting state |
| `uv run python -m app.cli matches --org datakind-uk --store data/demo.rl` | ranked candidates for one organisation |
| `uv run task test` | the test suite, on temporary SQLite and real Relate stores |
| `docker compose up -d --build --wait` | the full stack: web, mobile app (`:8100`), admin console (`:8501`), docs (`:8200`), mail inbox (`:8025`) |

The six AI assistants are optional and stay off until `AGENT_MODEL` is set. Matching does not
depend on them.

## Where the data lives
- **`data/demo.rl`**: the persistent Relate store, committed read-only. It holds 145 nodes and
  451 relationships: 3 organisations, 16 projects (11 active, 5 completed), 41 volunteers, 15
  skills in 16 skill areas, 5 causes in 3 themes, 36 engagements and 10 onboarding steps.
- `data/fixtures/catalogue.json` and `data/fixtures/demo.json`: the source the store is built
  from. `uv run task bundle` rebuilds `data/demo.rl`, and a test fails if the committed file
  differs from that rebuild.
- `var/graph.rl`: the app's writable copy of the store, created on first start alongside
  `var/dvn.sqlite3`. `var/` is git-ignored. In Docker Compose both live in the `dvn-data` volume
  at `/data`.

With the Relate CLI (1.0.1) installed, the committed file can be queried directly:

```sh
relate --database data/demo.rl --read-only --mode table \
  "MATCH (n) RETURN labels(n)[0] AS label, count(n) AS nodes ORDER BY label"
```
