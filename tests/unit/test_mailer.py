"""Email templates (app.mailer): how placeholders are filled."""

from app import mailer


def test_values_are_inserted_as_text_and_never_read_as_placeholders():
    values = {"volunteer_name": "{{ organisation_name }}", "organisation_name": "Org"}
    assert mailer.render("Hi {{ volunteer_name }} at {{organisation_name}}", values) == (
        "Hi {{ organisation_name }} at Org"
    )
    assert mailer.render("{{ steps_done }}", {}) == ""
