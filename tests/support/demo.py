"""The seeded demo, by ID: the organisations, people and projects the tests name
(data/fixtures/demo.json). IDs are stable, so a test can name a row without looking it up."""

from app.catalogue import load_demo, stable_id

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
NIA = stable_id("u", "nia")  # in screening
SAM = stable_id("u", "sam")  # system admin
MO = stable_id("u", "mo")  # moderator
FOOD_BANK = stable_id("p", "food-bank-dashboard")
WINTER = stable_id("p", "winter-outreach")
AUDIT = stable_id("p", "outreach-data-audit")  # submitted, awaiting DataKind UK review
PHISHING = stable_id("p", "phishing-workshop")  # rejected

# A complete suggestion that is not in the fixture, for tests that submit one.
DRAFT = {
    "title": "Allotment Data Map",
    "summary": "Map fictional allotment plots so new growers can find space nearby.",
    "cause_id": "environment",
    "required": ["data-analysis", "gardening"],
    "optional": ["data-visualisation"],
}

_EMAILS = {p["key"]: p["email"] for p in load_demo()["people"]}


def demo_email(key: str) -> str:
    """The sign-in address of a demo person, as data/fixtures/demo.json gives it. Anyone else
    is an account a test signed up itself, at the demo domain."""
    return _EMAILS.get(key, f"{key}@cyberscallywags.uk")
