"""The service layer's pure helpers (app.services): skill states and reasons."""

import pytest

from app import services


def test_skill_flags_and_states_round_trip():
    assert services.skill_flags("has") == (1, 0, 0)
    assert services.skill_flags("offers") == (1, 1, 0)
    assert services.skill_flags("exclude") == (0, 0, 1)
    assert services.skill_flags("none") == (0, 0, 0)
    for state in services.SKILL_STATES:
        assert services.skill_state(*services.skill_flags(state)) == state


def test_require_reason_trims_and_bounds():
    assert services.require_reason("  fine  ") == "fine"
    with pytest.raises(
        services.Invalid, match=r"Give the volunteer a reason \(3–1000 characters\)"
    ):
        services.require_reason(" x ")
    with pytest.raises(services.Invalid, match="Give the author a reason"):
        services.require_reason("y" * (services.REASON_MAX + 1), "Give the author a reason")
