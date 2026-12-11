from html import escape
from pathlib import Path

from app import messages, results, stats
from app.auth import session

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def _render(name, body):
    return (TEMPLATES / name).read_text().format(body=body)


def _user(token):
    user_id = session.current_user(token)
    if user_id is None:
        raise PermissionError("not logged in")
    return user_id


def stats_page(token, conn=None):
    scores = [score for _, score, _ in results.results_for(_user(token), conn)]
    if not scores:
        return _render("stats.html", f"<p>{escape(messages.EMPTY_STATS)}</p>")
    body = f"<p>Mean: {stats.mean(scores):.1f}</p>\n  <p>Median: {stats.median(scores):.1f}</p>"
    return _render("stats.html", body)


def results_page(token, conn=None):
    rows = results.results_for(_user(token), conn)
    if not rows:
        return _render("results.html", f"<p>{escape(messages.EMPTY_RESULTS)}</p>")
    items = "\n".join(
        f"    <li>{escape(subject)}: {score:g} ({escape(taken_on)})</li>" for subject, score, taken_on in rows
    )
    return _render("results.html", f"<ul>\n{items}\n  </ul>")
