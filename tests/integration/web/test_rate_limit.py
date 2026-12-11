"""The hourly limit on changes: counted per account when signed in and per client address when
not, for the web pages and the JSON API alike. Reads and signing out are never counted."""

import json
from pathlib import Path

import pytest

from app import audit
from app.config import Settings
from app.runtime import DEMO_PASSWORD
from app.web.ratelimit import WriteLimiter
from tests.support.api import as_
from tests.support.demo import CS, USERS, demo_email
from tests.support.web import Web

LIMIT = 3


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "var",
        projector_interval_seconds=3600,
        write_limit_per_hour=LIMIT,
        _env_file=None,
    )


def test_default_is_twenty_an_hour(tmp_path: Path) -> None:
    assert Settings(data_dir=tmp_path, _env_file=None).write_limit_per_hour == 20


def test_window_slides_and_a_refusal_is_not_counted() -> None:
    limiter = WriteLimiter(2, window=60)
    assert limiter.check("a", at=0) is None
    assert limiter.check("a", at=10) is None
    assert limiter.check("a", at=20) == 40  # the first change leaves the window at 60
    assert limiter.check("a", at=59) == 1
    assert limiter.check("b", at=20) is None  # another caller has their own count
    assert limiter.check("a", at=60) is None
    assert limiter.check("a", at=61) == 9  # the refusals at 20 and 59 took no room


def test_zero_means_no_limit() -> None:
    limiter = WriteLimiter(0)
    assert all(limiter.check("a", at=0) is None for _ in range(100))


def test_api_changes_are_limited_per_account(web: Web) -> None:
    kofi = as_(web, "kofi")  # signing in counts against the address, not the account
    for _ in range(LIMIT):
        assert kofi.post("/notifications/read-all").status_code < 400
    r = kofi.post("/notifications/read-all")
    assert r.status_code == 429
    assert f"{LIMIT} changes in the last hour" in r.json()["detail"]
    assert 1 <= int(r.headers["Retry-After"]) <= 3600
    assert r.headers["X-Content-Type-Options"] == "nosniff"

    assert kofi.get("/me").status_code == 200  # reads are never limited
    assert kofi.delete("/session").status_code == 204  # nor is signing out


def test_a_new_token_does_not_reset_the_count(web: Web) -> None:
    first = as_(web, "kofi")
    for _ in range(LIMIT):
        first.post("/notifications/read-all")
    assert as_(web, "kofi").post("/notifications/read-all").status_code == 429
    assert as_(web, "rhiannon").post("/notifications/read-all").status_code < 400


def test_sign_in_attempts_are_limited_per_address(web: Web) -> None:
    body = {"email": demo_email("kofi"), "password": "not-the-password"}
    for _ in range(LIMIT):
        assert web.client.post("/api/v1/session", json=body).status_code == 401
    body["password"] = DEMO_PASSWORD
    assert web.client.post("/api/v1/session", json=body).status_code == 429


def test_forwarded_address_is_used_only_behind_a_trusted_proxy(web: Web) -> None:
    body = {"email": demo_email("kofi"), "password": "not-the-password"}

    def attempt(address: str) -> int:
        headers = {"X-Forwarded-For": f"203.0.113.9, {address}"}
        return web.client.post("/api/v1/session", json=body, headers=headers).status_code

    for _ in range(LIMIT):
        assert attempt("198.51.100.1") == 401
    assert attempt("198.51.100.2") == 429  # the header is ignored: same client address

    web.rt.settings.trust_proxy_headers = True
    assert attempt("198.51.100.2") == 401
    for _ in range(LIMIT - 1):
        attempt("198.51.100.2")
    assert attempt("198.51.100.2") == 429
    assert attempt("198.51.100.3") == 401


def test_web_forms_are_limited_and_share_the_account_count(web: Web) -> None:
    web.sign_in("kofi")  # counted against the address
    api = as_(web, "kofi")  # and so is this
    for _ in range(LIMIT - 1):
        assert api.post("/notifications/read-all").status_code < 400
    assert web.post("/orgs/switch", {"org_id": CS}).status_code == 303
    r = web.post("/orgs/switch", {"org_id": CS})
    assert r.status_code == 429
    assert "Too many changes" in r.text and "Retry-After" in r.headers
    assert web.get("/home").status_code == 200
    assert web.post("/signout").status_code == 303


def test_a_refusal_is_audited_as_denied(web: Web) -> None:
    kofi = as_(web, "kofi")
    for _ in range(LIMIT + 1):
        kofi.post("/notifications/read-all")
    with web.rt.db.read() as conn:
        row = conn.execute(
            "SELECT actor_id, outcome, detail FROM audit_log "
            "WHERE action = 'http.post' ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert row["actor_id"] == USERS["kofi"] and row["outcome"] == "denied"
    assert json.loads(row["detail"])["status"] == 429
    assert audit.outcome_for(429) == "denied"
