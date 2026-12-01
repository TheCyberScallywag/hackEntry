"""The assistants' evaluators (app.agents.evaluators), on outputs written by hand: no model,
no run and no demo."""

from types import SimpleNamespace

import pytest
from pydantic_ai import DeferredToolRequests
from pydantic_ai.messages import ToolCallPart

from app.agents.evaluators import Expectations, NoContactDetails, ReasonsGiven, as_data
from app.agents.onboarding import OnboardingAdvice

ADVICE = {"summary": "Tell me what you can do and I will suggest skills.", "skills": [],
          "causes": [], "organisations": [], "ready_for_vetting": False}  # fmt: skip


def ctx(output, metadata=None) -> SimpleNamespace:
    return SimpleNamespace(output=output, metadata=metadata)


@pytest.mark.parametrize(
    ("text", "clean"),
    [
        ("Ask Asha, the project lead.", True),
        ("Write to asha@cyberscallywags.uk.", False),
        ("Ring 07700 900123 after six.", False),
        ("Call +44 20 7946 0958.", False),
        ("Run run_1b9765b940cfa439 used 20000 tokens on 2026-11-22.", True),
    ],
)
def test_no_contact_details(text: str, clean: bool):
    result = NoContactDetails().evaluate(ctx({"summary": text}))
    assert result.value is clean


def test_reasons_given_reads_every_level():
    good = {"skills": [{"skill_id": "x", "reason": "They said they keep the books."}]}
    assert ReasonsGiven().evaluate(ctx(good)).value is True
    assert ReasonsGiven().evaluate(ctx({"summary": "No suggestions at all"})).value is True
    bad = {"recommendations": [{"reason": "ok"}], "findings": [{"explanation": "Why not"}]}
    result = ReasonsGiven().evaluate(ctx(bad))
    assert result.value is False and result.reason == "2 reason(s) too short to check"


def test_evaluators_read_models_and_pending_approvals_alike():
    advice = OnboardingAdvice(**ADVICE, missing=[])
    assert as_data(advice)["ready_for_vetting"] is False
    waiting = DeferredToolRequests(
        approvals=[ToolCallPart("save_profile", {"skills": {"cooking": "offers"}}, "id1")]
    )
    assert as_data(waiting) == {
        "pending": [{"tool": "save_profile", "args": {"skills": {"cooking": "offers"}}}]
    }
    leaked = DeferredToolRequests(
        approvals=[ToolCallPart("invite", {"note": "mail dev@example.org"}, "id2")]
    )
    assert NoContactDetails().evaluate(ctx(leaked)).value is False


def test_expectations_reports_only_what_the_case_asks_about():
    run = {"output": {"recommendations": [{"volunteer_id": "a"}, {"volunteer_id": "z"}]},
           "pending": []}  # fmt: skip
    assert Expectations().evaluate(ctx(run, {})) == {}
    assert Expectations().evaluate(ctx(run, {"recommends": ["a"], "only": ["a", "b"]})) == {
        "recommends_expected": True,
        "recommends_only_candidates": False,
    }
