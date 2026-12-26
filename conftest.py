"""Shared by every test in the repository."""

import pytest


@pytest.fixture(autouse=True)
def private_sessions(tmp_path_factory, monkeypatch):
    """Tests never read or write the user's own sessions, skills, trust file or keys."""
    monkeypatch.setenv("SHERU_SESSIONS", str(tmp_path_factory.mktemp("sessions") / "sessions.db"))
    monkeypatch.setenv("SHERU_USER_SKILLS", str(tmp_path_factory.mktemp("skills")))
    monkeypatch.setenv("SHERU_TRUST", str(tmp_path_factory.mktemp("trust") / "trusted.json"))
    monkeypatch.setenv("SHERU_AUTH", str(tmp_path_factory.mktemp("auth") / "auth.json"))
