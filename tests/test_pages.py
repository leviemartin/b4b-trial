import re

import pytest

from app import messages, pages


def _texts(tag, html):
    return [t.strip() for t in re.findall(rf"<{tag}\b[^>]*>(.*?)</{tag}>", html, re.S)]


def test_stats_page_heading_says_your_stats(conn):
    html = pages.stats_page("token-anna", conn)
    assert _texts("h1", html) == ["Your stats"]
    assert _texts("title", html) == ["Your stats"]


def test_stats_page_shows_heading_and_own_scores(conn):
    html = pages.stats_page("token-anna", conn)
    assert "<h1>Your stats</h1>" in html
    assert "Mean: 8.0" in html
    assert "Median: 8.0" in html


def test_stats_page_empty_message(conn):
    conn.execute("DELETE FROM results WHERE taken_by = 'bram'")
    assert messages.EMPTY_STATS in pages.stats_page("token-bram", conn)


def test_results_page_empty_message(conn):
    conn.execute("DELETE FROM results WHERE taken_by = 'bram'")
    assert messages.EMPTY_RESULTS in pages.results_page("token-bram", conn)


def test_no_user_sees_another_users_results(conn):
    bram = pages.results_page("token-bram", conn)
    assert "History" in bram
    assert "Algebra" not in bram and "Biology" not in bram
    anna = pages.results_page("token-anna", conn)
    assert "History" not in anna


def test_unknown_token_is_refused(conn):
    with pytest.raises(PermissionError):
        pages.stats_page("token-nobody", conn)
