"""The catalogue file (app.catalogue): a two-level skills ontology, and the rules a catalogue
must keep to be loaded at all."""

import json

import pytest

from app.catalogue import get_catalogue, load_catalogue, text_query
from app.config import FIXTURES_DIR


def _broken(tmp_path, change) -> None:
    raw = json.loads((FIXTURES_DIR / "catalogue.json").read_text(encoding="utf-8"))
    change(raw)
    path = tmp_path / "catalogue.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    load_catalogue(path)


def test_the_catalogue_is_a_two_level_ontology():
    cat = get_catalogue()
    areas = {a.id: a for a in cat.areas}
    tops = {a.id for a in cat.areas if a.parent is None}
    assert len(tops) == 4 and all(areas[a.parent].parent is None for a in cat.areas if a.parent)
    assert all(
        areas[s.area].parent in tops and s.category == areas[s.area].name for s in cat.skills
    )
    assert {c.theme for c in cat.causes} == {t.id for t in cat.themes}
    assert cat.related_to("python") == ("data-analysis", "web-development")  # read both ways
    assert cat.related_to("welsh-translation") == ()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda raw: raw["skills"][0].update(area="nowhere"), "unknown area"),
        (lambda raw: raw["skills"][0].update(area="digital-and-data"), "second-level"),
        (lambda raw: raw["skills"][0].update(kind="magic"), "unknown kind"),
        (lambda raw: raw["causes"][0].update(theme="nowhere"), "unknown theme"),
        (lambda raw: raw["related"].append(["python", "juggling"]), "unknown skill"),
        (lambda raw: raw["related"].append(["python", "cooking"]), "alphabetical"),
        (lambda raw: raw["related"].append(list(raw["related"][0])), "listed twice"),
        (lambda raw: raw["areas"].append({"id": "deep", "name": "Deep", "parent": "data"}), "two"),
    ],
)
def test_a_catalogue_with_a_broken_reference_is_refused(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        _broken(tmp_path, change)


def test_text_query_keeps_only_plain_words():
    assert text_query("Excel AND (phishing) OR ~name:*") == "excel OR phishing OR name"
    assert text_query(" -- ") == ""
    assert len(text_query(" ".join(f"w{i}" for i in range(40))).split(" OR ")) == 12
