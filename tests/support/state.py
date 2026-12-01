"""What the stores hold, read directly: a test's check on what an action left behind."""

from tests.support.web import Web


def status_version(web: Web, user_id: str) -> int:
    with web.rt.db.read() as conn:
        return conn.execute("SELECT status_version FROM users WHERE id = ?", (user_id,)).fetchone()[
            0
        ]


def placement(web: Web, project: str, volunteer: str) -> dict | None:
    with web.rt.db.read() as conn:
        row = conn.execute(
            "SELECT * FROM placements WHERE project_id = ? AND volunteer_id = ?",
            (project, volunteer),
        ).fetchone()
    return dict(row) if row else None


def submission_state(web: Web, sid: str) -> dict:
    with web.rt.db.read() as conn:
        return dict(conn.execute("SELECT * FROM submissions WHERE id = ?", (sid,)).fetchone())


def graph_edges(web: Web, user_id: str, rel: str) -> list[str]:
    rows = web.rt.graph.read(
        f"MATCH (:Volunteer {{id: $id}})-[:{rel}]->(t) RETURN t.id AS id ORDER BY id",
        {"id": user_id},
    )
    return [r["id"] for r in rows]
