"""The Cypher text itself (app.graph.cypher): what is generated from the schema, and that
every read that can return many rows is bounded. Nothing is run."""

from app.graph import cypher


def test_reconcile_statements_are_generated_for_every_schema_entry():
    assert set(cypher.VOLUNTEER_EDGE_PRUNE) == set(cypher.VOLUNTEER_EDGE_MERGE)
    assert set(cypher.VOLUNTEER_EDGE_MERGE) == set(cypher.VOLUNTEER_RELS)
    assert set(cypher.PROJECT_EDGE_PRUNE) == set(cypher.PROJECT_EDGE_MERGE)
    assert set(cypher.PROJECT_EDGE_MERGE) == set(cypher.PROJECT_RELS)
    assert "-[r:HAS_SKILL]->(t:Skill)" in cypher.VOLUNTEER_EDGE_PRUNE["HAS_SKILL"]
    assert "MERGE (n)-[:SERVES_CAUSE]->(t)" in cypher.PROJECT_EDGE_MERGE["SERVES_CAUSE"]


def test_every_multi_row_read_statement_is_bounded():
    bounded = (
        "MATCH_CANDIDATES", "COVERAGE_GAPS", "EXCLUDED_FOR_VOLUNTEER", "OPTIONAL_SKILLS_EXCLUDED",
        "BROWSE_PROJECTS", "INSPECT", "ALL_NODES", "ALL_RELATIONSHIPS",
    )  # fmt: skip
    for name in bounded:
        assert getattr(cypher, name).rstrip().endswith("LIMIT $limit"), name
