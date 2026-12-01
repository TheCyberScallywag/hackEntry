"""The demo seed starts with every state the application can reach, in every organisation."""

import re

from app import sqlstore
from tests.support.demo import CS, DK, IL
from tests.support.web import Web


def _allowed(table: str, column: str) -> set[str]:
    """The values the schema's CHECK allows for a column."""
    body = sqlstore.SCHEMA.split(f"CREATE TABLE IF NOT EXISTS {table} (")[1]
    check = re.search(rf"CHECK \({column} IN \(([^)]*)\)\)", body)
    assert check, f"no CHECK for {table}.{column}"
    return set(re.findall(r"'([a-z_]+)'", check.group(1)))


def _seen(web: Web, sql: str, *params) -> set:
    with web.rt.db.read() as conn:
        rows = conn.execute(sql, params).fetchall()
    return {r[0] if len(r) == 1 else tuple(r) for r in rows}


def test_every_account_status_is_seeded(web: Web):
    assert _seen(web, "SELECT DISTINCT status FROM users") == _allowed("users", "status")


def test_every_suggestion_state_is_seeded_in_every_organisation(web: Web):
    # 'approved' lasts only until the projection publishes the project, so none is at rest.
    states = _allowed("submissions", "state") - {"approved"}
    for org in (DK, CS, IL):
        seen = _seen(web, "SELECT DISTINCT state FROM submissions WHERE org_id = ?", org)
        # InterLinkRCT has no org admin, and a suggestion waiting there is a high audit finding.
        assert seen == states - ({"submitted"} if org == IL else set()), org
    revised = _seen(web, "SELECT id FROM submissions WHERE state = 'submitted' "
                         "AND current_revision = 2")  # fmt: skip
    assert len(revised) == 1  # back in review after changes were requested


def test_every_placement_state_is_seeded(web: Web):
    seen = _seen(web, "SELECT DISTINCT state FROM placements")
    assert seen == _allowed("placements", "state")
    invitations = _seen(
        web,
        "SELECT reminded_at IS NOT NULL FROM placements "
        "WHERE state = 'eligible' AND lead_said = 'yes'",
    )
    assert invitations == {0, 1}  # an invitation just sent, and one already chased
    candidates = _seen(web, "SELECT count(*) FROM placements WHERE state = 'eligible' "
                            "AND lead_said IS NULL")  # fmt: skip
    assert candidates != {0}
    # A no from either side: the volunteer's, a candidate passed over, an invitation withdrawn.
    events = _seen(web, "SELECT DISTINCT event FROM placement_events")
    assert {"declined", "passed_over", "invitation_withdrawn", "suspended", "left", "removed",
            "accepted", "onboarding_started", "project_withdrawn"} <= events  # fmt: skip
    for org in (DK, CS, IL):  # every organisation has teams and open candidates or invitations
        in_org = _seen(
            web,
            "SELECT DISTINCT p.state FROM placements p JOIN submissions s ON s.id = p.project_id "
            "WHERE s.org_id = ?",
            org,
        )
        assert {"team", "eligible", "completed"} <= in_org, org


def test_onboarding_runs_and_history_are_seeded_in_every_state(web: Web):
    runs = _seen(web, "SELECT DISTINCT state, project_id != '' FROM onboarding_runs")
    assert {("in_progress", 0), ("completed", 0), ("cancelled", 0)} <= runs  # an organisation's
    assert {("in_progress", 1), ("completed", 1)} <= runs  # a project's own
    outcomes = _seen(web, "SELECT DISTINCT outcome FROM engagements")
    assert outcomes == _allowed("engagements", "outcome") | {None}  # None: on a team now
    rated = _seen(web, "SELECT DISTINCT readiness IS NOT NULL FROM engagements "
                       "WHERE outcome = 'completed'")  # fmt: skip
    assert rated == {0, 1}  # some rated, some left for the lead side to rate


def test_every_organisation_has_its_roles_volunteers_and_no_stray_work(web: Web):
    for org in (DK, CS, IL):
        roles = _seen(web, "SELECT DISTINCT role FROM org_roles WHERE org_id = ?", org)
        assert {"reviewer", "team_coordinator"} <= roles, org
        volunteers = _seen(
            web, "SELECT count(*) FROM memberships WHERE org_id = ? AND opted_in = 1", org
        )
        assert min(volunteers) >= 8, org
    assert _seen(web, "SELECT count(*) FROM memberships WHERE opted_in = 0") == {1}  # one left
    assert _seen(web, "SELECT count(*) FROM email_outbox") == {0}  # the seed sends nothing
    assert web.rt.projector.status().pending == 0
