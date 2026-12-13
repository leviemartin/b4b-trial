"""Screen checks S2 and S3, drafted (not locked). They move to tests/test_page_style.py after Martin approves the
rendered result. Run as a draft, from the repo root: python3 -m pytest -q docs/tasks/2026-12-11-stats-heading-styling/drafts/page_style_checks.py

The heading's style is worked out the way a browser would from the stylesheet the page links: every rule whose
selector matches the <h1>, highest specificity wins, later rule wins a tie; colour is inherited when the h1 sets none.
Pages render from the repo's made-up database (read only), as scripts/preview.py does; the style does not
depend on the rows.
"""
import re
from html.parser import HTMLParser
from pathlib import Path

from app import pages

ROOT = Path(pages.__file__).resolve().parent.parent
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
COMPOUND = re.compile(r"(\*|[a-zA-Z][\w-]*)?((?:[.#][\w-]+)*)")


class _Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.h1, self.sheets = [], None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "stylesheet":
            self.sheets.append(a["href"])
        el = {"tag": tag, "id": a.get("id"), "classes": set((a.get("class") or "").split()), "style": a.get("style") or ""}
        if tag == "h1" and self.h1 is None:
            self.h1 = [*self.stack, el]
        if tag not in VOID:
            self.stack.append(el)

    def handle_endtag(self, tag):
        if tag not in VOID and self.stack and self.stack[-1]["tag"] == tag:
            self.stack.pop()


def _declarations(text):
    out = []
    for part in text.split(";"):
        if ":" in part:
            prop, value = part.split(":", 1)
            important = "!important" in value
            out.append((prop.strip().lower(), value.replace("!important", "").strip().lower(), important))
    return out


def _compound_matches(compound, el):
    m = COMPOUND.fullmatch(compound)
    assert m, f"the check cannot read the selector part {compound!r}"
    tag, rest = m.group(1), m.group(2)
    if tag and tag != "*" and tag != el["tag"]:
        return False
    for kind, name in re.findall(r"([.#])([\w-]+)", rest):
        if (kind == "." and name not in el["classes"]) or (kind == "#" and name != el["id"]):
            return False
    return True


def _selector_matches(parts, chain):
    """parts: compounds joined by ' ' or '>' (as separate items); chain: ancestors ... element."""
    *before, last = parts
    if not chain or not _compound_matches(last, chain[-1]):
        return False
    if not before:
        return True
    combinator, rest = before[-1], before[:-1]
    if combinator == ">":
        return _selector_matches(rest, chain[:-1])
    return any(_selector_matches(rest, chain[:i]) for i in range(len(chain) - 1, 0, -1))


def _specificity(parts):
    ids = classes = tags = 0
    for p in parts:
        if p in (">", " "):
            continue
        m = COMPOUND.fullmatch(p)
        tags += 1 if m.group(1) and m.group(1) != "*" else 0
        ids += m.group(2).count("#")
        classes += m.group(2).count(".")
    return (ids, classes, tags)


def _parts(selector):
    tokens = re.sub(r"\s*>\s*", " > ", selector.strip()).split()
    assert all(t == ">" or COMPOUND.fullmatch(t) for t in tokens), f"the check cannot read the selector {selector!r}"
    parts = []
    for t in tokens:
        if parts and t != ">" and parts[-1] != ">":
            parts.append(" ")
        parts.append(t)
    return parts


def _style_of(chain, css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    won = {}
    for order, (selectors, body) in enumerate(re.findall(r"([^{}]+)\{([^}]*)\}", css)):
        for selector in selectors.split(","):
            parts = _parts(selector)
            if _selector_matches(parts, chain):
                for prop, value, important in _declarations(body):
                    key = (important, _specificity(parts), order)
                    if prop not in won or key >= won[prop][0]:
                        won[prop] = (key, value)
    for prop, value, important in _declarations(chain[-1]["style"]):
        key = (important, (1000, 0, 0), 10**6)
        if prop not in won or key >= won[prop][0]:
            won[prop] = (key, value)
    return {prop: value for prop, (_, value) in won.items()}


def _hex(colour):
    c = colour.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", c):
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c


def heading_style(html):
    page = _Page()
    page.feed(html)
    assert page.h1, "the page has no <h1>"
    css = "\n".join((ROOT / href.lstrip("/")).read_text() for href in page.sheets)
    style = _style_of(page.h1, css)
    if "color" not in style:
        for i in range(len(page.h1) - 1, 0, -1):
            inherited = _style_of(page.h1[:i], css).get("color")
            if inherited:
                style["color"] = inherited
                break
    return {"font-size": style.get("font-size"), "color": _hex(style.get("color", "")), "font-weight": style.get("font-weight")}


def test_stats_heading_is_bigger_and_blue():
    style = heading_style(pages.stats_page("token-anna"))
    assert style["font-size"] == "2.25rem"
    assert style["color"] == "#1565c0"
    assert style["font-weight"] in ("600", "700", "bold")


def test_results_heading_is_unchanged():
    html = pages.results_page("token-anna")
    assert [t.strip() for t in re.findall(r"<h1\b[^>]*>(.*?)</h1>", html, re.S)] == ["Results"]
    assert heading_style(html) == {"font-size": "1.5rem", "color": "#222222", "font-weight": "600"}
