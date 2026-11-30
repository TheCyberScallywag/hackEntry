<!-- Title: PREFIX: what changed (ADDED, FIXED, TASK, DOCS or REFACTOR) -->

Closes #

## What and why

<!-- What changed, and why. -->

## Checklist

- [ ] Meets the issue's acceptance criteria or definition of done
- [ ] Tests added or updated; `uv run task lint` and `uv run task test` pass locally
- [ ] `uv run task bundle` has been run if anything in `data/fixtures/` changed
- [ ] Docs match the change: `README.md` and the pages in `docs/content/project/`; `uv run task docs` builds without warnings
- [ ] An architecture decision is added to the table in `docs/content/project/solution-architecture.md` if this changes how the application is structured
- [ ] `uv run task sync` has been run if anything in `brand/` changed
