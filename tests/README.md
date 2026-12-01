# tests/

435 tests, organised first by **type** (what a test needs in order to run) and then by
**component** (the part of the application it is about).

```text
tests/
  conftest.py       fixtures only: settings, web, rt, the seeded data directory
  support/          what tests share that is not a fixture
  unit/             one module, no database, graph or application       46 tests, under a second
  integration/      the whole application in-process                   387 tests, about 90 seconds
    graph/            the Relate adapter, the schema, the projector, the ontology, the graph view
    matching/         the matching rules, the placement sweep and the placement rules
    services/         the domain workflows: organisations, roles, suggestions, onboarding, history
    web/              the server-rendered pages: sign-in, sessions and CSRF, profile, error pages
    api/              the JSON API and its contract with the mobile app
    admin/            the Streamlit console, driven through a stand-in for Streamlit
    agents/           the assistants and their evaluation suites, with scripted stand-in models
    operations/       the CLI, the audit trail, Logfire, the SQLite store and the demo seed
  external/         needs something outside the process                  2 tests, skipped by default
```

## Types

| Type | A test belongs here when | Runs |
|---|---|---|
| `unit/` | it calls one module directly and touches no SQLite database, no Relate store and no application. Files are named after the module: `test_cypher.py` is about `app.graph.cypher` | always |
| `integration/` | it needs the application: a temporary SQLite database and a real Relate store, seeded like the demo, usually through the `web` fixture. Nothing is mocked except the AuraDB driver, the language models and Streamlit | always |
| `external/` | it needs a service outside the process: a development AuraDB instance (`-m aura`) or the running Compose stack (`-m compose`) | only when its environment variables are set |

A file that mixes types is split: the pure tests go to `unit/`, the rest stay with their
component.

## Running

```sh
uv run task test                                   # everything, with coverage
uv run pytest tests/unit --no-cov                  # the unit tests alone
uv run pytest tests/integration/matching --no-cov  # one component
uv run pytest tests/integration -k exclusion --no-cov
COMPOSE_WEB_URL=http://localhost:8080 uv run pytest -m compose --no-cov
```

`--no-cov` skips the coverage report, which only means something for a full run.

## Fixtures (`conftest.py`)

| Fixture | Gives |
|---|---|
| `settings` | settings pointing at a temporary data directory, with the background loop off |
| `web` | the application on a copy of the seeded demo, as a `Web` client for the pages |
| `rt` | that application's runtime: `rt.db` (SQLite) and `rt.graph` (Relate) |
| `seeded_data_dir` | the demo as a first start leaves it, seeded once per run and copied for each test |

No test may reach a real language model: `ALLOW_MODEL_REQUESTS` is switched off for the run.

## Shared helpers (`support/`)

| Module | Holds |
|---|---|
| `demo.py` | the demo's stable IDs (`DK`, `CS`, `IL`, `USERS`, `FOOD_BANK`, `WINTER`, `AUDIT`, ...), `demo_email`, and `DRAFT`, a complete suggestion that is not in the fixture |
| `web.py` | `Web`: the pages as one signed-in person, with cookie session and CSRF |
| `api.py` | `as_(web, "asha")` and `Client`: the JSON API with a bearer token; `bearer_headers`, `full_profile`, `workflow` |
| `state.py` | what the stores hold, read directly: `placement`, `submission_state`, `status_version`, `graph_edges` |
| `actions.py` | actions several components repeat, done as a person would: `save_profile`, `review_form`, `invite`, `accept`, `candidates`, `mine` |
| `agent_models.py` | `Scripted`, `call`, `final`: a stand-in model that takes scripted steps |
| `assistants.py` | scripted assistant runs and answers that more than one component uses |
| `paths.py` | `REPO`, so a test can move without its paths changing |

A helper used by one test file stays in that file. Test files do not import from each other.

## Adding a test

1. Does it need the application? If not, it is a unit test: put it in `unit/test_<module>.py`.
2. Otherwise put it in the `integration/` folder of the component it is about. A new folder
   needs an empty `__init__.py`.
3. Name the test after the behaviour it pins, and reach the application the way a user would
   (a page, an API call) where that is practical.
