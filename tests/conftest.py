import socket
import sqlite3

import pytest

from app import db


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """The test suite never reaches the internet (see CLAUDE.md)."""
    def refuse(*args, **kwargs):
        raise OSError("network is off in tests")
    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def conn():
    """A fresh in-memory database with the migrations and made-up rows for both users."""
    c = sqlite3.connect(":memory:")
    db.migrate(c)
    c.executemany(
        "INSERT INTO results (taken_by, subject, score, taken_on) VALUES (?, ?, ?, ?)",
        [
            ("anna", "Algebra", 7.0, "2026-11-02"),
            ("anna", "Biology", 9.0, "2026-11-09"),
            ("bram", "History", 4.0, "2026-11-10"),
        ],
    )
    c.commit()
    yield c
    c.close()
