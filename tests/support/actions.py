"""Actions several areas of the suite repeat, each done the way a person would do it: through
the profile form, the review form or the placements API."""

from app import matching, services
from app.catalogue import get_catalogue
from tests.support.api import as_
from tests.support.demo import DK, USERS
from tests.support.state import placement, submission_state
from tests.support.web import Web


def save_profile(web: Web, key: str, *, skills: dict | None = None, causes: dict | None = None):
    """Post the full profile form for `key`, changing only the given entries."""
    web.sign_in(key)
    current = services.get_profile(web.rt.db, USERS[key])
    form = {"display_name": current.display_name, "version": current.version}
    for s in get_catalogue().skills:
        form[f"skill:{s.id}"] = (skills or {}).get(s.id, current.skills.get(s.id, "none"))
    for c in get_catalogue().causes:
        form[f"cause:{c.id}"] = (causes or {}).get(c.id, current.causes.get(c.id, "neutral"))
    r = web.post("/profile", form)
    assert r.status_code == 303, r.text


def candidates(web: Web, org: str, project: str) -> list[dict]:
    reviewer = USERS["rhiannon" if org == DK else "kofi"]
    cov = matching.project_coverage(web.rt.db, web.rt.graph, reviewer, org, project)
    assert cov.withheld is None
    return cov.projects[0]["candidates"] if cov.projects else []


def mine(web: Web, key: str, orgs: list[str], **kw) -> matching.VolunteerMatches:
    return matching.volunteer_matches(web.rt.db, web.rt.graph, USERS[key], orgs, **kw)


def review_form(web: Web, org: str, sid: str, action: str, **overrides):
    """Post the review form as whoever is signed in, on the suggestion's current revision."""
    s = submission_state(web, sid)
    data = {
        "action": action,
        "reason": f"{action} because reasons",
        "private_note": "reviewer-only note",
        "revision": s["current_revision"],
        "version": s["version"],
        **overrides,
    }
    return web.post(f"/o/{org}/review/{sid}", data)


def invite(web: Web, who: str, project: str, volunteer: str, **extra) -> dict:
    version = placement(web, project, volunteer)["version"]
    r = as_(web, who).post(
        f"/projects/{project}/placements/{volunteer}/answer",
        {"answer": "yes", "version": version} | extra,
    )
    assert r.status_code == 200, r.text
    return r.json()


def accept(web: Web, who: str, project: str) -> dict:
    version = placement(web, project, USERS[who])["version"]
    r = as_(web, who).post(f"/placements/{project}/answer", {"answer": "yes", "version": version})
    assert r.status_code == 200, r.text
    return r.json()
