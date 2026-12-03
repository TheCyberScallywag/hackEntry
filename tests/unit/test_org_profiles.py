"""Organisation profiles (app.org_profiles): a profile belongs to the organisation's name."""


def test_a_renamed_organisation_loses_its_branding():
    from app.org_profiles import profile_for

    org = {"key": "datakind-uk", "name": "DataKind UK", "description": "Fallback."}
    assert profile_for(org)["logo"] == "/org-assets/datakind-uk/logo.png"
    renamed = profile_for({**org, "name": "Organisation A"})
    assert (renamed["logo"], renamed["hero"], renamed["about"]) == (None, None, "Fallback.")
    assert renamed["initials"] == "OA" and not renamed["tagline"]
