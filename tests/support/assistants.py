"""Scripted assistant runs, and the answers a stand-in model gives, that more than one area
of the suite uses. The stand-in models themselves are in tests/support/agent_models.py."""

from tests.support.agent_models import Scripted
from tests.support.api import Client
from tests.support.demo import IL
from tests.support.web import Web

# A valid, empty answer from the volunteer onboarding assistant.
ADVICE = {"summary": "Here is where your onboarding stands.", "skills": [], "causes": [],
          "organisations": [], "missing": [], "ready_for_vetting": False}  # fmt: skip


def assistant(web: Web, who: Client, *steps) -> tuple[dict, Scripted]:
    """Run the volunteer onboarding assistant as `who`, with a model that takes `steps`."""
    model = Scripted(*steps)
    web.rt.agent_model = model
    r = who.post("/agents/volunteer-onboarding", {"message": "Where am I with onboarding?"})
    assert r.status_code == 200, r.text
    return r.json(), model


def finding(check_id: str | None, severity: str) -> dict:
    """One finding as the audit assistant's model would word it."""
    return {"check_id": check_id, "severity": severity, "title": "A finding",
            "explanation": "This matters because access depends on it.",
            "recommendation": "Grant the role to a second person."}  # fmt: skip


# The two checks the seeded demo raises, and a report that covers them.
NO_ADMIN = f"org-without-admin:{IL}"
BOTH = [finding("single-system-admin", "medium"), finding(NO_ADMIN, "medium")]
REPORT = {"overall": "healthy", "summary": "Two things need attention.", "usage_notes": []}
