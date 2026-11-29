"""Tests for bayan.config."""

from bayan.config import ROOT, Settings


def test_settings_load_from_environment(monkeypatch):
    # A fake key, so the test never depends on the real .env
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")

    settings = Settings(_env_file=None)

    assert settings.openai_api_key.get_secret_value() == "sk-test-123"
    assert settings.embedding_model == "BAAI/bge-m3"
    assert settings.seed == 42


def test_api_key_is_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")

    settings = Settings(_env_file=None)

    assert "sk-test-123" not in repr(settings)
    assert "sk-test-123" not in str(settings)


def test_root_is_project_folder():
    assert (ROOT / "pyproject.toml").exists()
