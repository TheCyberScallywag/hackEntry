"""Settings (app.config), and what is built straight from them: defaults when Compose passes
empty variables, what stays off a trace in production, the AuraDB credentials and the
assistants' model."""

import pytest

from app.config import Settings
from app.graph import aura


def test_empty_compose_variables_mean_defaults(monkeypatch, tmp_path):
    for name in ("ORG_NAMES", "COOKIE_SECURE", "SESSION_TTL_HOURS", "AURA_URI"):
        monkeypatch.setenv(name, "")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    settings = Settings(_env_file=None)
    assert settings.org_names == {} and settings.cookie_secure is None
    assert settings.session_ttl_hours == 12


def test_prompts_stay_off_the_trace_in_production():
    assert Settings(_env_file=None).include_agent_content is True
    assert Settings(app_env="production", _env_file=None).include_agent_content is False
    kept = Settings(app_env="production", logfire_include_content=True, _env_file=None)
    assert kept.include_agent_content is True


def test_aura_needs_explicit_credentials():
    with pytest.raises(aura.AuraNotConfigured):
        aura._driver(Settings(aura_uri="", _env_file=None))
    with pytest.raises(aura.AuraNotConfigured):
        aura._driver(Settings(aura_uri="bolt://localhost", aura_password="x", _env_file=None))


def test_the_model_comes_from_settings(tmp_path):
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.models.fallback import FallbackModel
    from pydantic_ai.models.test import TestModel

    from app.agents.deps import build_model

    def settings(**kw) -> Settings:
        return Settings(data_dir=tmp_path, _env_file=None, **kw)

    assert build_model(settings()) is None  # off by default
    assert isinstance(build_model(settings(agent_model="test")), TestModel)
    keyed = build_model(settings(agent_model="anthropic:claude-sonnet-5-5",
                                 anthropic_api_key="sk-not-a-real-key"))  # fmt: skip
    assert isinstance(keyed, AnthropicModel) and keyed.model_name == "claude-sonnet-5-5"
    both = build_model(settings(agent_model="test", agent_fallback_model="test"))
    assert isinstance(both, FallbackModel)
