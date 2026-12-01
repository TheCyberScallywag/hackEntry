"""The JSON API, as one person with a bearer token."""

from app.runtime import DEMO_PASSWORD
from tests.support.demo import CS, demo_email
from tests.support.web import Web


class Client:
    def __init__(self, web: Web, token: str) -> None:
        self.web, self.h = web, {"Authorization": f"Bearer {token}"}

    def get(self, path, **kw):
        return self.web.client.get(f"/api/v1{path}", headers=self.h, **kw)

    def post(self, path, json=None):
        return self.web.client.post(f"/api/v1{path}", json=json or {}, headers=self.h)

    def put(self, path, json=None):
        return self.web.client.put(f"/api/v1{path}", json=json or {}, headers=self.h)

    def delete(self, path):
        return self.web.client.delete(f"/api/v1{path}", headers=self.h)

    def messages(self) -> list[str]:
        return [n["message"] for n in self.get("/notifications").json()]


def as_(web: Web, key: str) -> Client:
    r = web.client.post(
        "/api/v1/session", json={"email": demo_email(key), "password": DEMO_PASSWORD}
    )
    assert r.status_code == 200, r.text
    return Client(web, r.json()["token"])


def bearer_headers(web: Web, key: str) -> dict:
    """The Authorization header of a fresh API session, for a test that calls the client
    itself."""
    r = web.client.post(
        "/api/v1/session", json={"email": demo_email(key), "password": DEMO_PASSWORD}
    )
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def full_profile(c: Client, **skills) -> dict:
    p = c.get("/profile").json()
    return {
        "display_name": p["display_name"],
        "version": p["version"],
        "skills": {s["id"]: s["state"] for s in p["skills"]} | skills,
        "causes": {x["id"]: x["stance"] for x in p["causes"]},
    }


def workflow(admin: Client, org: str = CS) -> dict:
    """An organisation's onboarding workflow, as its admin reads it."""
    r = admin.get(f"/orgs/{org}/onboarding")
    assert r.status_code == 200, r.text
    return r.json()
