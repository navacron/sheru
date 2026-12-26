"""Shared by every test in the repository."""

import pytest


@pytest.fixture(autouse=True)
def private_sessions(tmp_path_factory, monkeypatch):
    """Tests never write to the user's own session file."""
    monkeypatch.setenv("SHERU_SESSIONS", str(tmp_path_factory.mktemp("sessions") / "sessions.db"))
