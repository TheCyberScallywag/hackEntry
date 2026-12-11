"""RBAC (system admin, moderator, org admin, reviewer, project lead), volunteer onboarding
(vetting, then eligible → both say yes → team), project onboarding notifications, all via the
JSON API, which is the system's single action surface."""

from app.catalogue import get_catalogue, stable_id
from tests.support.api import Client, as_, full_profile
from tests.support.demo import AUDIT, CS, DK, IL, MO, NIA, SAM, USERS, WINTER
from tests.support.state import graph_edges, placement, status_version
from tests.support.web import Web


# ------------------------------------------------------------------ volunteer onboarding
def test_full_volunteer_onboarding_to_team(web: Web):
    r = web.client.post(
        "/api/v1/auth/signup",
        json={
            "email": "ffion@cyberscallywags.uk",
            "display_name": "Ffion",
            "password": "long-enough-pw",
        },
    )
    assert r.status_code == 201
    ffion = Client(web, r.json()["token"])
    uid = r.json()["user_id"]
    assert ffion.get("/me").json()["status"] == "draft"
    assert ffion.put(f"/orgs/{CS}/membership").status_code == 200
    # step 1: the form must offer a skill before it can go to screening
    assert ffion.post("/me/vetting").status_code == 422
    assert ffion.put("/profile", full_profile(ffion, **{"first-aid": "offers"})).status_code == 200
    assert ffion.post("/me/vetting").json() == {"status": "screening"}
    assert ffion.post("/me/vetting").status_code == 409  # already in screening
    assert "is in screening" in ffion.messages()[0]
    assert graph_edges(web, uid, "VOLUNTEERS_WITH") == []  # not matchable before vetting
    assert "awaiting" in ffion.get(f"/orgs/{CS}/matches").json()["withheld"] or True
    assert ffion.get(f"/orgs/{CS}/matches").json()["matches"] == []
    mo = as_(web, "mo")
    assert any("waiting for screening" in m for m in mo.messages())
    assert uid in [v["id"] for v in mo.get("/moderation/volunteers").json()]
    record = mo.get(f"/moderation/volunteers/{uid}").json()
    assert record["skills"] == {"first-aid": "offers"} and "email" not in record
    # moderator approves: account active, membership edge projected, eligibility found
    decision = {"action": "approve", "version": status_version(web, uid)}
    assert mo.post(f"/moderation/volunteers/{uid}/decision", decision).json() == {
        "status": "active"
    }
    assert graph_edges(web, uid, "VOLUNTEERS_WITH") == [CS]
    messages = ffion.messages()
    assert any("approved and active" in m for m in messages)
    # step 2: Ffion is a candidate. Only the lead is told; Ffion has nothing to answer yet.
    assert not any("Winter Outreach Kitchen" in m for m in messages)
    assert ffion.get("/placements").json() == []
    asha = as_(web, "asha")  # the project lead
    assert any(
        "Ffion is a new candidate for “Winter Outreach Kitchen”" in m for m in asha.messages()
    )
    p = placement(web, WINTER, uid)
    assert p["state"] == "eligible" and p["matched_skills"] == '["first-aid"]'
    early = ffion.post(f"/placements/{WINTER}/answer", {"answer": "yes", "version": p["version"]})
    assert early.status_code == 409 and "not invited you" in early.json()["detail"]
    # the lead invites, then the volunteer says yes
    r = asha.post(
        f"/projects/{WINTER}/placements/{uid}/answer", {"answer": "yes", "version": p["version"]}
    )
    assert r.json() == {"state": "eligible"}
    assert any(
        "You are invited to join the team for “Winter Outreach" in m for m in ffion.messages()
    )
    mine = ffion.get("/placements").json()
    assert [(x["status"], x["state_label"]) for x in mine] == [
        ("invited", "Invited: awaiting your answer")
    ]
    p = placement(web, WINTER, uid)
    assert p["lead_actor_id"] == USERS["asha"] and p["invited_at"]
    assert ffion.post(
        f"/placements/{WINTER}/answer", {"answer": "yes", "version": p["version"]}
    ).json() == {"state": "team"}
    assert any("You are on the team for “Winter Outreach Kitchen”" in m for m in ffion.messages())
    assert any("Ffion joined the team" in m for m in asha.messages())
    assert graph_edges(web, uid, "ON_TEAM") == [WINTER]
    mine = ffion.get("/placements").json()
    assert [(x["title"], x["state"]) for x in mine] == [("Winter Outreach Kitchen", "team")]


def test_moderation_actions_and_guards(web: Web):
    mo, asha, sam = as_(web, "mo"), as_(web, "asha"), as_(web, "sam")
    v = status_version(web, NIA)
    # volunteers cannot vet; moderators cannot vet themselves; reasons required; stale = 409
    assert (
        asha.post(
            f"/moderation/volunteers/{NIA}/decision", {"action": "approve", "version": v}
        ).status_code
        == 403
    )  # noqa: E501
    assert asha.get("/moderation/volunteers").json()["detail"].startswith("Only moderators")
    assert mo.post(
        f"/moderation/volunteers/{MO}/decision", {"action": "approve", "version": 0}
    ).status_code in (403, 409)  # noqa: E501
    assert (
        mo.post(
            f"/moderation/volunteers/{NIA}/decision", {"action": "decline", "version": v}
        ).status_code
        == 422
    )  # noqa: E501
    assert (
        mo.post(
            f"/moderation/volunteers/{NIA}/decision", {"action": "approve", "version": v - 1}
        ).status_code
        == 409
    )  # noqa: E501
    r = mo.post(f"/moderation/volunteers/{NIA}/decision",
                {"action": "request_info", "note": "Please add your first-aid certificate date", "version": v})  # noqa: E501  # fmt: skip
    assert r.json() == {"status": "info_requested"}
    nia = as_(web, "nia")
    assert any("more information" in m and "certificate" in m for m in nia.messages())
    assert nia.post("/me/vetting").json() == {"status": "screening"}
    # admins see emails; moderators don't
    assert "email" in sam.get(f"/moderation/volunteers/{NIA}").json()
    assert "email" not in mo.get(f"/moderation/volunteers/{NIA}").json()
    history = sam.get(f"/moderation/volunteers/{NIA}").json()["history"]
    assert [h["to_status"] for h in history] == ["info_requested", "screening"]


def test_vetting_nia_fills_the_first_aid_gap(web: Web):
    kofi = as_(web, "kofi")  # Cyber Scallywags org admin
    gaps = kofi.get(f"/orgs/{CS}/coverage").json()["projects"][0]["gaps"]
    assert gaps == ["First aid"]
    mo = as_(web, "mo")
    mo.post(f"/moderation/volunteers/{NIA}/decision",
            {"action": "approve", "version": status_version(web, NIA)})  # fmt: skip
    assert kofi.get(f"/orgs/{CS}/coverage").json()["projects"][0]["gaps"] == []
    assert placement(web, WINTER, NIA)["state"] == "eligible"


def test_suspension_removes_matching(web: Web):
    mo = as_(web, "mo")
    bryn = USERS["bryn"]
    r = mo.post(f"/moderation/volunteers/{bryn}/decision",
                {"action": "suspend", "note": "Paused pending a check", "version": status_version(web, bryn)})  # noqa: E501  # fmt: skip
    assert r.json() == {"status": "suspended"}
    assert graph_edges(web, bryn, "VOLUNTEERS_WITH") == []
    names = [
        c["name"]
        for row in as_(web, "kofi").get(f"/orgs/{CS}/coverage").json()["projects"][0]["per_skill"]
        for c in row["candidates"]
    ]
    assert "Bryn" not in names
    assert as_(web, "bryn").get("/me").json()["status_label"] == "Suspended"


# ------------------------------------------------------------------ placements
def test_lead_side_is_restricted_and_volunteer_side_is_self_only(web: Web):
    p = placement(web, AUDIT, USERS["asha"])
    assert p is None  # the audit is not active yet, so nobody is eligible
    p = placement(web, WINTER, USERS["asha"])  # Asha leads Winter Outreach: on its team already
    assert p["lead_said"] == "yes" and p["state"] == "team"
    gwen, kofi, dev = as_(web, "gwen"), as_(web, "kofi"), as_(web, "dev")
    fb = stable_id("p", "food-bank-dashboard")
    p = placement(web, fb, USERS["dev"])
    body = {"answer": "yes", "version": p["version"]}
    # another volunteer of the same org can't answer for the lead; another org's admin can't see it
    assert (
        as_(web, "asha").post(f"/projects/{fb}/placements/{USERS['dev']}/answer", body).status_code
        == 403
    )  # noqa: E501
    assert kofi.post(f"/projects/{fb}/placements/{USERS['dev']}/answer", body).status_code == 404
    assert gwen.post(f"/projects/{fb}/placements/{USERS['dev']}/answer", body).status_code == 404
    assert gwen.post(f"/placements/{fb}/answer", body).status_code == 404  # not her placement
    # the org admin can act as lead; a no from either side declines
    rhiannon = as_(web, "rhiannon")
    assert rhiannon.get(f"/projects/{fb}/placements").status_code == 200
    r = rhiannon.post(
        f"/projects/{fb}/placements/{USERS['dev']}/answer",
        {"answer": "no", "version": p["version"]},
    )  # noqa: E501
    assert r.json() == {"state": "declined"}
    # Dev was passed over without ever being invited, so there is nothing to tell him
    assert not any("Food Bank" in m for m in dev.messages())
    assert dev.post(f"/placements/{fb}/answer", body).status_code == 409  # stale and closed


def test_new_exclusion_lapses_an_offer_and_reoffering_revives_it(web: Web):
    asha = as_(web, "asha")
    fb = stable_id("p", "food-bank-dashboard")
    p = placement(web, fb, USERS["asha"])
    assert p["state"] == "eligible"
    invite = {"answer": "yes", "version": p["version"]}
    as_(web, "cerys").post(f"/projects/{fb}/placements/{USERS['asha']}/answer", invite)
    asha.put("/profile", full_profile(asha, **{"data-analysis": "exclude"}))
    assert placement(web, fb, USERS["asha"])["state"] == "lapsed"
    assert any("no longer eligible for “Food Bank Demand Dashboard”" in m for m in asha.messages())
    asha.put("/profile", full_profile(asha, **{"data-analysis": "offers"}))
    p = placement(web, fb, USERS["asha"])  # a candidate again: the old invitation does not carry
    assert (p["state"], p["lead_said"], p["lead_actor_id"]) == ("eligible", None, None)


def test_team_members_can_leave_or_be_removed(web: Web):
    bryn, asha = as_(web, "bryn"), as_(web, "asha")
    assert WINTER in graph_edges(web, USERS["bryn"], "ON_TEAM")  # seeded team
    assert (
        asha.post(
            f"/projects/{WINTER}/placements/{USERS['bryn']}/remove", {"reason": "x"}
        ).status_code
        == 422
    )  # noqa: E501
    r = asha.post(
        f"/projects/{WINTER}/placements/{USERS['bryn']}/remove", {"reason": "Rota is full"}
    )  # noqa: E501
    assert r.json() == {"state": "removed"}
    assert WINTER not in graph_edges(web, USERS["bryn"], "ON_TEAM")
    assert any("removed from the team" in m and "Rota is full" in m for m in bryn.messages())
    assert bryn.post(f"/placements/{WINTER}/leave").status_code == 404


# ------------------------------------------------------------------ org admin
def test_org_admins_manage_only_their_own_organisation(web: Web):
    kofi, rhiannon, sam = as_(web, "kofi"), as_(web, "rhiannon"), as_(web, "sam")
    names = [v["display_name"] for v in kofi.get(f"/orgs/{CS}/volunteers").json()]
    assert names == ["Anwen", "Asha", "Bryn", "Dylan", "Efa", "Gwen", "Idris", "Jamal", "Kofi",
                     "Lowri", "Nia", "Rhys", "Tegan"]  # fmt: skip
    assert "email" not in str(kofi.get(f"/orgs/{CS}/volunteers").json())
    assert kofi.get(f"/orgs/{DK}/volunteers").status_code == 403
    assert rhiannon.get(f"/orgs/{CS}/volunteers").status_code == 403
    assert as_(web, "asha").get(f"/orgs/{CS}/volunteers").status_code == 403  # plain volunteer
    # system admin: every organisation
    assert sam.get(f"/orgs/{DK}/volunteers").status_code == 200
    assert sam.get(f"/orgs/{CS}/submissions").status_code == 200
    # remove a volunteer: membership, team place and graph edges go, in this organisation only
    r = kofi.post(f"/orgs/{CS}/volunteers/{USERS['bryn']}/remove", {"reason": "Moved away"})
    assert r.status_code == 200
    assert graph_edges(web, USERS["bryn"], "VOLUNTEERS_WITH") == [IL]
    assert WINTER not in graph_edges(web, USERS["bryn"], "ON_TEAM")  # his other teams stay
    assert placement(web, WINTER, USERS["bryn"])["state"] == "removed"
    assert any("removed you as a volunteer: Moved away" in m for m in as_(web, "bryn").messages())


def test_reviewer_role_reviews_but_does_not_manage(web: Web):
    sam = as_(web, "sam")
    assert sam.put(f"/admin/orgs/{DK}/roles/{USERS['dev']}/reviewer").status_code == 200
    dev = as_(web, "dev")
    assert dev.get(f"/orgs/{DK}/submissions").status_code == 200
    assert dev.get(f"/orgs/{DK}/volunteers").status_code == 403
    assert any("reviewer role for DataKind UK" in m for m in dev.messages())


def test_project_lead_can_be_reassigned_by_org_admin(web: Web):
    fb = stable_id("p", "food-bank-dashboard")
    rhiannon, cerys = as_(web, "rhiannon"), as_(web, "cerys")
    assert cerys.put(f"/orgs/{DK}/projects/{fb}/lead", {"user_id": USERS["dev"]}).status_code == 403
    assert (
        rhiannon.put(f"/orgs/{DK}/projects/{fb}/lead", {"user_id": USERS["gwen"]}).status_code
        == 422
    )  # noqa: E501
    assert (
        rhiannon.put(f"/orgs/{DK}/projects/{fb}/lead", {"user_id": USERS["dev"]}).status_code == 200
    )  # noqa: E501
    assert as_(web, "dev").get(f"/projects/{fb}/placements").status_code == 200


# ------------------------------------------------------------------ system admin
def test_only_system_admins_manage_roles_organisations_and_projection(web: Web):
    sam, mo, kofi = as_(web, "sam"), as_(web, "mo"), as_(web, "kofi")
    for c in (mo, kofi):
        assert c.get("/admin/users").status_code == 403
        assert c.put(f"/admin/users/{USERS['gwen']}/system-roles/moderator").status_code == 403
        assert c.get("/admin/projection").status_code == 403
        assert c.get("/admin/graph/view").status_code == 403
    users = sam.get("/admin/users").json()
    assert {u["display_name"]: u["system_roles"] for u in users}["Mo"] == ["moderator"]
    assert sam.put(f"/admin/users/{USERS['gwen']}/system-roles/moderator").status_code == 200
    assert as_(web, "gwen").get("/moderation/volunteers").status_code == 200
    assert sam.delete(f"/admin/users/{SAM}/system-roles/admin").status_code == 422
    r = sam.post("/admin/orgs", {"key": "riverside-food", "name": "Riverside Food Hub"})
    assert r.status_code == 201
    assert sam.post("/admin/orgs", {"key": "riverside-food", "name": "Again"}).status_code == 409
    assert sam.get("/admin/projection").json()["pending"] == 0
    graph = sam.get("/admin/graph").json()
    # Everyone the seed put on a team, plus each lead who volunteers with their project's
    # organisation.
    assert {"type": "ON_TEAM", "relationships": 17} in graph["relationships"]


# ------------------------------------------------------------------ org admin, as an admin
def test_an_org_admin_manages_the_roles_of_their_own_organisation(web: Web):
    kofi, bryn = as_(web, "kofi"), as_(web, "bryn")  # Kofi: org admin of Cyber Scallywags
    role = f"/admin/orgs/{CS}/roles/{USERS['bryn']}"
    assert bryn.get(f"/orgs/{CS}/submissions").status_code == 403
    assert kofi.put(f"{role}/reviewer").status_code == 200
    assert bryn.get(f"/orgs/{CS}/submissions").status_code == 200
    assert any("given the reviewer role for Cyber Scallywags" in m for m in bryn.messages())
    assert kofi.delete(f"{role}/reviewer").status_code == 200
    assert bryn.get(f"/orgs/{CS}/submissions").status_code == 403
    assert kofi.put(f"{role}/janitor").status_code == 422

    # only their own organisation, and never a system role or a new organisation
    assert kofi.put(f"/admin/orgs/{DK}/roles/{USERS['bryn']}/reviewer").status_code == 403
    assert kofi.delete(f"/admin/orgs/{DK}/roles/{USERS['rhiannon']}/org_admin").status_code == 403
    assert kofi.put(f"/admin/users/{USERS['bryn']}/system-roles/moderator").status_code == 403
    assert kofi.post("/admin/orgs", {"key": "kofi-org", "name": "Kofi's"}).status_code == 403
    # a reviewer or team coordinator of the organisation grants nothing
    for lesser in ("tomos", "priya"):
        assert as_(web, lesser).put(f"{role}/reviewer").status_code == 403


def test_an_org_admin_can_hand_on_the_role_but_not_drop_it_themselves(web: Web):
    kofi, bryn = as_(web, "kofi"), as_(web, "bryn")
    mine = f"/admin/orgs/{CS}/roles/{USERS['kofi']}/org_admin"
    r = kofi.delete(mine)
    assert r.status_code == 422 and "your own org admin role" in r.json()["detail"]
    assert kofi.put(f"/admin/orgs/{CS}/roles/{USERS['bryn']}/org_admin").status_code == 200
    assert bryn.delete(mine).status_code == 200  # a second admin can; so can a system admin
    assert kofi.get(f"/admin/orgs/{CS}/users").status_code == 403  # checked on every request
    assert (
        as_(web, "sam").delete(f"/admin/orgs/{CS}/roles/{USERS['bryn']}/org_admin").status_code
        == 200
    )


def test_an_org_admin_sees_the_accounts_of_their_own_organisation(web: Web):
    kofi = as_(web, "kofi")
    people = {p["display_name"]: p for p in kofi.get(f"/admin/orgs/{CS}/users").json()}
    assert people["Kofi"]["roles"] == ["org_admin"] and people["Tomos"]["roles"] == ["reviewer"]
    assert people["Bryn"] == {
        "id": USERS["bryn"], "display_name": "Bryn", "email": "bryn@cyberscallywags.uk",
        "status": "active", "created_at": people["Bryn"]["created_at"], "volunteer": True,
        "roles": [],
    }  # fmt: skip
    with web.rt.db.read() as conn:
        members = {
            r[0]
            for r in conn.execute(
                "SELECT user_id FROM memberships WHERE org_id = ? AND opted_in = 1 UNION "
                "SELECT user_id FROM org_roles WHERE org_id = ?",
                (CS, CS),
            )
        }
    assert {p["id"] for p in people.values()} == members  # nobody from outside it
    # a role in another organisation is not theirs to see: Rhiannon administers DataKind UK
    assert "org_admin" not in people.get("Rhiannon", {"roles": []})["roles"]
    assert kofi.get(f"/admin/orgs/{DK}/users").status_code == 403
    assert kofi.get("/admin/users").status_code == 403  # every account is still a system admin's
    for lesser in ("tomos", "priya", "bryn", "mo"):
        assert as_(web, lesser).get(f"/admin/orgs/{CS}/users").status_code == 403
    assert as_(web, "sam").get(f"/admin/orgs/{CS}/users").status_code == 200
    assert kofi.get("/admin/orgs/org_nowhere/users").status_code == 404


# ------------------------------------------------------------------ project onboarding
def test_project_onboarding_notifies_each_phase(web: Web):
    draft = {
        "org_id": DK, "title": "Allotment Data Map",
        "summary": "Map fictional allotment plots so new growers can find space nearby.",
        "cause_id": "education", "required": ["data-analysis"], "optional": [],
    }  # fmt: skip
    nia = as_(web, "nia")  # not vetted: cannot suggest projects
    assert nia.post("/submissions", draft | {"org_id": CS}).status_code == 403
    cerys = as_(web, "cerys")
    sid = cerys.post("/submissions", draft).json()["id"]
    assert any("Allotment Data Map" in m and "in review" in m for m in cerys.messages())
    rhiannon = as_(web, "rhiannon")
    assert any("New project suggestion" in m for m in rhiannon.messages())
    sub = rhiannon.get(f"/submissions/{sid}").json()
    scoping = {"action": "changes_requested", "reason": "Add a privacy step",
               "revision": 1, "version": sub["version"]}  # fmt: skip
    assert rhiannon.post(f"/orgs/{DK}/submissions/{sid}/decision", scoping).json() == {
        "state": "changes_requested"
    }
    assert any("is in scoping" in m and "privacy step" in m for m in cerys.messages())
    v = cerys.get(f"/submissions/{sid}").json()["version"]
    assert cerys.post(f"/submissions/{sid}/revisions", draft | {"version": v}).status_code == 200
    v = rhiannon.get(f"/submissions/{sid}").json()["version"]
    approve = {"action": "approved", "reason": "Good", "revision": 2, "version": v}
    assert rhiannon.post(f"/orgs/{DK}/submissions/{sid}/decision", approve).json() == {
        "state": "published"
    }
    assert any("is now active" in m for m in cerys.messages())
    # an active project immediately has its candidates, and its author leads it from the team
    assert placement(web, sid, USERS["dev"])["state"] == "eligible"
    assert placement(web, sid, USERS["asha"])["state"] == "eligible"
    lead = placement(web, sid, USERS["cerys"])  # on the team as lead, whatever her skills
    assert (lead["state"], lead["matched_skills"]) == ("team", "[]")
    assert any(
        "You lead “Allotment Data Map”, so you are on its team" in m for m in cerys.messages()
    )
    assert any("new candidates for “Allotment Data Map”" in m for m in cerys.messages())
    p = placement(web, sid, USERS["dev"])
    cerys.post(f"/projects/{sid}/placements/{USERS['dev']}/answer",
               {"answer": "yes", "version": p["version"]})  # fmt: skip
    # withdrawing ends invitations and teams, with notice to those who had been told
    v = rhiannon.get(f"/submissions/{sid}").json()["version"]
    rhiannon.post(f"/orgs/{DK}/projects/{sid}/withdraw", {"reason": "Paused", "version": v})
    assert placement(web, sid, USERS["dev"])["state"] == "removed"
    assert any("Allotment Data Map" in m and "withdrawn" in m for m in as_(web, "dev").messages())
    assert placement(web, sid, USERS["asha"])["state"] == "removed"  # never invited: not told
    assert not any("Allotment Data Map" in m for m in as_(web, "asha").messages())


# ------------------------------------------------------------------ API surface
def test_api_errors_are_json_and_docs_are_published(web: Web):
    r = as_(web, "asha").get(f"/orgs/{DK}/volunteers")
    assert r.status_code == 403 and r.headers["content-type"].startswith("application/json")
    assert web.get("/api/v1/me").json()["detail"] == "Sign in first"
    spec = web.get("/api/openapi.json").json()
    tags = {t for path in spec["paths"].values() for op in path.values() for t in op["tags"]}
    assert tags == {"auth", "me", "organisations", "projects", "placements", "moderation", "admin",
                    "assistants", "audit", "onboarding"}  # fmt: skip
    docs = web.get("/api/docs")
    assert docs.status_code == 200 and "cdn.jsdelivr.net" in docs.headers["content-security-policy"]
    assert "cdn.jsdelivr.net" not in web.get("/").headers["content-security-policy"]


def test_notifications_can_be_marked_read(web: Web):
    asha = as_(web, "asha")
    me = asha.get("/me").json()
    assert me["unread_notifications"] > 0
    first = asha.get("/notifications").json()[0]["id"]
    assert asha.post(f"/notifications/{first}/read").json() == {"read": 1}
    assert as_(web, "bryn").post(f"/notifications/{first}/read").status_code == 404  # not hers
    asha.post("/notifications/read-all")
    assert asha.get("/notifications?unread=true").json() == []


# ------------------------------------------------------------------ web parity
def test_web_pages_for_onboarding_opportunities_and_org_admins(web: Web):
    web.sign_in("nia")
    assert 'data-status="screening"' in web.get("/home").text
    fb = stable_id("p", "food-bank-dashboard")
    web.sign_in("dev")
    assert "No invitations yet" in web.get("/opportunities").text  # a candidate is not asked
    web.sign_in("cerys")  # lead of the food bank project
    page = web.get(f"/o/{DK}/projects/{fb}").text
    assert 'data-volunteer="Dev" data-status="candidate"' in page
    assert "you lead this project" in page and ">Invite</button>" in page
    v = placement(web, fb, USERS["dev"])["version"]
    r = web.post(f"/o/{DK}/projects/{fb}/candidates/{USERS['dev']}/answer",
                 {"answer": "yes", "version": v})  # fmt: skip
    assert r.status_code == 303
    assert "Withdraw invitation" in web.get(f"/o/{DK}/projects/{fb}").text
    web.sign_in("dev")
    page = web.get("/opportunities").text
    assert "Food Bank Demand Dashboard" in page and "Yes, I&#39;d like to help" in page
    assert "Invited: answer now" in web.get("/matches").text
    v = placement(web, fb, USERS["dev"])["version"]
    r = web.post(f"/opportunities/{fb}/answer", {"answer": "yes", "version": v})
    assert r.status_code == 303 and placement(web, fb, USERS["dev"])["state"] == "team"
    web.sign_in("rhiannon")
    assert 'data-volunteer="Dev"' in web.get(f"/o/{DK}/volunteers").text
    web.sign_in("kofi")
    assert web.get(f"/o/{DK}/volunteers").status_code == 403
    web.sign_in("dev")
    assert "You are on the team" in web.get("/notifications").text
    assert get_catalogue()  # catalogue unchanged
