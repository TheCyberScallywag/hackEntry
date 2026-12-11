"""GET /admin/graph/view: the graph as nodes and relationships, for the admin console to draw."""

from tests.support.api import as_
from tests.support.demo import CS, DK, IL, USERS
from tests.support.web import Web


def test_the_view_is_the_whole_graph_with_names_for_the_admin(web: Web):
    view = as_(web, "sam").get("/admin/graph/view").json()
    assert view["too_large"] is False and view["max_rows"] == 500
    assert len(view["nodes"]) == sum(row["nodes"] for row in view["labels"]) == 145
    assert len(view["edges"]) == sum(e["relationships"] for e in view["model"]) == 451
    keys = {n["key"] for n in view["nodes"]}
    assert len(keys) == 145  # a key is unique where an id alone need not be
    assert all(e["source"] in keys and e["target"] in keys for e in view["edges"])
    captions = {n["key"]: n["caption"] for n in view["nodes"]}
    assert captions[f"Volunteer:{USERS['asha']}"] == "Asha"  # the graph itself holds only the ID
    assert captions[f"Organisation:{DK}"] == "DataKind UK"
    assert "lead · completed" in {n["caption"] for n in view["nodes"] if n["label"] == "Engagement"}
    level = next(e for e in view["edges"] if e["type"] == "HAS_SKILL"
                 and e["source"] == f"Volunteer:{USERS['asha']}")  # fmt: skip
    assert level["props"]["level"] in (1, 2, 3, 4)
    assert "@" not in str(view)  # no addresses reach the drawing


def test_the_view_can_be_narrowed_to_some_labels(web: Web):
    sam = as_(web, "sam")
    view = sam.get("/admin/graph/view?label=Skill&label=SkillArea").json()
    assert view["shown"] == ["Skill", "SkillArea"]
    assert {n["label"] for n in view["nodes"]} == {"Skill", "SkillArea"}
    assert {e["type"] for e in view["edges"]} == {"IN_AREA", "BROADER", "RELATED_TO"}
    assert len(view["model"]) == 25  # the model is always the whole graph's
    r = sam.get("/admin/graph/view?label=Nonsense")
    assert r.status_code == 422 and "Unknown label: Nonsense" in r.text


def test_a_view_past_the_row_bound_is_reported_not_cut_short(web: Web):
    web.rt.graph.max_rows = 100
    sam = as_(web, "sam")
    view = sam.get("/admin/graph/view").json()
    assert view["too_large"] is True and view["nodes"] == [] and view["edges"] == []
    assert view["max_rows"] == 100 and len(view["model"]) == 25
    narrowed = sam.get("/admin/graph/view?label=Organisation&label=Project").json()
    assert narrowed["too_large"] is False and len(narrowed["nodes"]) == 19


def test_only_a_system_admin_sees_the_view(web: Web):
    for key in ("mo", "kofi", "asha"):
        assert as_(web, key).get("/admin/graph/view").status_code == 403
    assert web.client.get("/api/v1/admin/graph/view").status_code == 401


# ------------------------------------------------------------------ one organisation's part
def test_an_org_admin_sees_their_own_organisations_part_of_the_graph(web: Web):
    view = as_(web, "kofi").get(f"/admin/orgs/{CS}/graph/view").json()
    assert view["too_large"] is False
    counts = {row["label"]: row["nodes"] for row in view["labels"]}
    assert counts["Organisation"] == 1 and counts["Project"] == 5 and counts["Volunteer"] == 11
    assert len(view["nodes"]) == sum(counts.values())
    assert len(view["edges"]) == sum(e["relationships"] for e in view["model"])
    keys = {n["key"] for n in view["nodes"]}
    assert all(e["source"] in keys and e["target"] in keys for e in view["edges"])
    assert f"Organisation:{CS}" in keys and not {f"Organisation:{DK}", f"Organisation:{IL}"} & keys

    with web.rt.db.read() as conn:
        members = {
            r[0]
            for r in conn.execute(
                "SELECT m.user_id FROM memberships m JOIN users u ON u.id = m.user_id "
                "WHERE m.org_id = ? AND m.opted_in = 1 AND u.status = 'active'",
                (CS,),
            )
        }
        projects = {
            r[0]
            for r in conn.execute(
                "SELECT s.id FROM submissions s WHERE s.org_id != ? AND s.state = 'published'",
                (CS,),
            )
        }
    assert {n["id"] for n in view["nodes"] if n["label"] == "Volunteer"} == members
    assert projects and not projects & {n["id"] for n in view["nodes"]}  # nobody else's projects
    # Bryn volunteers with InterLinkRCT too: here he is joined to this organisation only.
    assert [e["target"] for e in view["edges"] if e["type"] == "VOLUNTEERS_WITH"
            and e["source"] == f"Volunteer:{USERS['bryn']}"] == [f"Organisation:{CS}"]  # fmt: skip
    assert "Bryn" in {n["caption"] for n in view["nodes"]} and "@" not in str(view)

    whole = as_(web, "sam").get("/admin/graph/view").json()
    assert len(view["nodes"]) < len(whole["nodes"]) and len(view["edges"]) < len(whole["edges"])
    catalogue = {n["key"] for n in whole["nodes"] if n["label"] in ("Skill", "Cause")}
    assert catalogue <= keys  # the catalogue is everyone's


def test_an_organisations_view_can_be_narrowed_and_reports_its_own_size(web: Web):
    kofi = as_(web, "kofi")
    view = kofi.get(f"/admin/orgs/{CS}/graph/view?label=Organisation&label=Project").json()
    assert view["shown"] == ["Organisation", "Project"] and len(view["nodes"]) == 6
    assert {e["type"] for e in view["edges"]} == {"OWNS_PROJECT"}
    assert kofi.get(f"/admin/orgs/{CS}/graph/view?label=Nonsense").status_code == 422
    web.rt.graph.max_rows = 10  # fewer than the organisation's volunteers
    view = kofi.get(f"/admin/orgs/{CS}/graph/view").json()
    assert view["too_large"] is True and view["nodes"] == [] and view["max_rows"] == 10


def test_an_organisations_overview_counts_and_inspects_that_organisation(web: Web):
    graph = as_(web, "kofi").get(f"/admin/orgs/{CS}/graph").json()
    assert {"label": "Organisation", "nodes": 1} in graph["labels"]
    assert {"type": "OWNS_PROJECT", "relationships": 5} in graph["relationships"]
    assert {"type": "VOLUNTEERS_WITH", "relationships": 11} in graph["relationships"]
    assert {row["organisation"] for row in graph["inspect"]} == {"Cyber Scallywags"}
    whole = as_(web, "sam").get("/admin/graph").json()
    mine = [row for row in whole["inspect"] if row["organisation"] == "Cyber Scallywags"]
    assert graph["inspect"] == mine


def test_an_organisations_graph_is_for_its_admins(web: Web):
    for path in ("graph", "graph/view"):
        for who, org in (("kofi", DK), ("tomos", CS), ("priya", CS), ("mo", CS), ("asha", CS)):
            assert as_(web, who).get(f"/admin/orgs/{org}/{path}").status_code == 403, who
        assert as_(web, "kofi").get(f"/admin/{path}").status_code == 403  # the whole graph
        assert as_(web, "sam").get(f"/admin/orgs/{CS}/{path}").status_code == 200
        assert web.client.get(f"/api/v1/admin/orgs/{CS}/{path}").status_code == 401
