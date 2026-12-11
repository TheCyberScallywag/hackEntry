"""Shared fixtures: every test gets its own temporary SQLite database and real Relate store,
seeded from data/fixtures/demo.json through the same code path as the demo.

The demo is seeded once per run, by the application's own first start, and each test works on
its own copy of that data directory: seeding it afresh for every test took several seconds."""

import os
import re
import shutil
from collections.abc import Iterator
from pathlib import Path

import logfire
import pytest
from fastapi.testclient import TestClient
from pydantic_ai import models

from app import observability
from app.catalogue import load_demo, stable_id
from app.config import Settings
from app.runtime import DEMO_PASSWORD, Runtime, bootstrap, build_runtime
from app.web.main import create_app

models.ALLOW_MODEL_REQUESTS = False  # no test may reach a real model
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')

DK = stable_id("org", "datakind-uk")
CS = stable_id("org", "cyber-scallywags")
IL = stable_id("org", "interlinkrct")
USERS = {
    k: stable_id("u", k)
    for k in (
        "asha",
        "bryn",
        "cerys",
        "dev",
        "gwen",
        "farah",
        "kofi",
        "rhiannon",
        "nicole",
        "zoe",
        "ella",
    )  # fmt: skip
}
FOOD_BANK = stable_id("p", "food-bank-dashboard")
WINTER = stable_id("p", "winter-outreach")
AUDIT = stable_id("p", "outreach-data-audit")  # submitted, awaiting DataKind UK review
PHISHING = stable_id("p", "phishing-workshop")  # rejected

_EMAILS = {p["key"]: p["email"] for p in load_demo()["people"]}


def demo_email(key: str) -> str:
    """The sign-in address of a demo person, as data/fixtures/demo.json gives it. Anyone else
    is an account a test signed up itself, at the demo domain."""
    return _EMAILS.get(key, f"{key}@cyberscallywags.uk")


@pytest.fixture(scope="session", autouse=True)
def _observability() -> None:
    """Logfire configured once for the run, sending nothing. The app's own `configure` then
    does nothing, so a test's `capfire` fixture keeps hold of the spans."""
    logfire.configure(send_to_logfire=False, console=False, inspect_arguments=False)
    logfire.instrument_pydantic_ai()
    observability.mark_configured()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    # No write limit: one test makes more changes as one person than an hour allows.
    return Settings(
        data_dir=tmp_path / "var",
        projector_interval_seconds=3600,
        write_limit_per_hour=0,
        _env_file=None,
    )


class Web:
    """A TestClient plus helpers to act as one signed-in person at a time."""

    def __init__(self, client: TestClient) -> None:
        self.client = client

    @property
    def rt(self) -> Runtime:
        return self.client.app.state.rt

    def csrf(self, path: str = "/signin") -> str:
        match = CSRF_RE.search(self.client.get(path).text)
        assert match, f"no CSRF token on {path}"
        return match.group(1)

    def sign_in(self, key: str, password: str = DEMO_PASSWORD) -> Web:
        self.client.cookies.clear()
        token = self.csrf("/signin")
        r = self.client.post(
            "/signin",
            data={"email": demo_email(key), "password": password, "csrf_token": token},
            follow_redirects=False,
        )
        assert r.status_code == 303, r.text
        return self

    def post(self, path: str, data: dict | None = None, *, csrf_from: str = "/home", **kw):
        payload = {"csrf_token": self.csrf(csrf_from), **(data or {})}
        return self.client.post(path, data=payload, follow_redirects=False, **kw)

    def get(self, path: str, **kw):
        return self.client.get(path, **kw)


@pytest.fixture(scope="session")
def seeded_data_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A data directory as the application's first start leaves it. Never used in place."""
    data_dir = tmp_path_factory.mktemp("seeded") / "var"
    bootstrap(build_runtime(Settings(data_dir=data_dir, _env_file=None)))
    return data_dir


@pytest.fixture
def web(settings: Settings, seeded_data_dir: Path) -> Iterator[Web]:
    # The first start of an empty data directory seeds the demo: start from a copy of one that
    # already did. Settings that would seed something else, or nothing, are left to do so.
    if (
        not settings.data_dir.exists()
        and settings.seed_demo_on_start
        and settings.demo_allowed
        and not settings.org_names
    ):
        shutil.copytree(seeded_data_dir, settings.data_dir)
    with TestClient(create_app(settings, background=False)) as client:
        yield Web(client)


@pytest.fixture
def rt(web: Web) -> Runtime:
    return web.rt
