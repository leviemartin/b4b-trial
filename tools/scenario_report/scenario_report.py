#!/usr/bin/env python3
"""Scenario report (B1, specs/1-scenario-report.md in ~/reports/2026-12-09-workflow-fixes/).

Writes one report for a feature branch (`task/<folder>`) from three things: the scenario table in
docs/tasks/<folder>/spec.md, this run's JUnit XML, and the JUnit XML of main's run where the branch
started (the baseline). It also reads the branch's changes since it left the base. Verdict GREEN only when
every scenario's check ran and passed, the suite has no failure and no new skip, no test was deleted or
changed outside the allow-list, no rule was silenced and no check setting changed outside it, every stand-in
targets an outside service the spec allows, and no check changed after its lock point. A deleted or changed
test and a check changed after the lock need Martin's one-line sign-off: a pull-request comment line
`Sign-off <key>: <text>`. It checks its own detectors on planted examples on every run; if that fails or the
script crashes, the report says "RED: report could not be produced".

Usage: scenario_report.py --base <ref> --junit <xml> [--baseline <xml>] [--signoffs <json list of comment
bodies>] [--run-url <url>] [--out <file>] [--repo <dir>]. Exit 0 on GREEN or when the branch is not a task
branch (no report), 1 on RED. Standard library only; runs on the VPS and on GitHub's runners alike.
The allow-list is read with allowed() of ~/AI/scripts/orch-test-guard.py (the 3a hook), loaded from that
file or from the byte copy `orch-test-guard.copy` beside this script in a project repo.
"""
import argparse
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

MARKER = "<!-- scenario-report -->"
DATA = re.compile(r"<!-- scenario-report-data (.*?) -->", re.S)
LOCK = re.compile(r"^Checks locked at:\s*`?([0-9a-f]{7,40})`?", re.M)
SIGNOFF = re.compile(r"^\s*Sign-off\s+(\S+):\s+(\S.*)$", re.M)
ALLOWED = re.compile(r"^## Test changes allowed[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)
LIMIT = 60000
MAX_XML = 50_000_000
# Settings the 3a hook's SETTINGS does not name but that change how tests run or how the diff reads; checks.yml of the
# Python template runs the branch's tools/lint_new.py.
MORE_SETTINGS = re.compile(r"(^|/)(\.gitattributes|pytest\.toml|\.pytest\.toml|\.pytest\.ini)$|^tools/lint_new\.py$")
RANK = {"passed": 0, "skipped": 1, "failed": 2}
PY_TEST = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)\s*\(", re.M)
JS_TEST = re.compile(r"""^\s*(?:it|test)(?:\.\w+)*\s*\(\s*(['"`])(.*?)\1""", re.M)
SILENCE = re.compile(
    r"#\s*noqa\b(?::\s*(?P<noqa>[A-Z]+[0-9]+(?:[, ]+[A-Z]+[0-9]+)*))?"
    r"|#\s*type:\s*ignore(?:\[(?P<ti>[^\]]*)\])?"
    r"|#\s*(?:pyright|mypy):\s*ignore[\w-]*"
    r"|#\s*ruff:\s*noqa\S*"
    r"|#\s*pylint:\s*disable=(?P<pyl>[\w,-]+)"
    r"|#\s*nosec\b"
    r"|eslint-disable(?:-next-line|-line)?(?:[ \t]+(?P<es>[\w@/-]+(?:\s*,\s*[\w@/-]+)*))?"
    r"|@ts-(?:ignore|expect-error|nocheck)"
    r"|biome-ignore\s+(?P<bi>\S+)")
STANDIN = re.compile(
    r"(?<![\w.])(?:mock\.patch(?:\.object|\.dict)?|patch(?:\.object|\.dict)?|MagicMock|AsyncMock|Mock|create_autospec"
    r"|monkeypatch\.(?:setattr|setitem|delattr|delitem)|vi\.(?:mock|doMock|spyOn|stubGlobal)|jest\.(?:mock|doMock|spyOn)"
    r"|sinon\.(?:stub|mock|fake)|nock|(?:page|context)\.route)\s*\(")
NO_FAKE = {"", "-", "—", "none", "no"}


def load_guard():
    here = Path(__file__).resolve().parent
    for path in (here / "orch-test-guard.copy", here.parent / "orch-test-guard.py"):
        if path.is_file():
            loader = importlib.machinery.SourceFileLoader("orch_test_guard", str(path))
            spec = importlib.util.spec_from_loader("orch_test_guard", loader)
            assert spec is not None
            module = importlib.util.module_from_spec(spec)
            loader.exec_module(module)
            return module
    raise RuntimeError("orch-test-guard not found beside the script")


def git(root, *args, check=True):
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE")}
    run = subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], capture_output=True, text=True,
                         errors="replace", env=env)
    if check and run.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} failed: {run.stderr.strip()[:200]}")
    return run.stdout if run.returncode == 0 else None


def show(root, rev, path):
    return git(root, "show", f"{rev}:{path}", check=False)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def scenarios(spec):
    """Rows of the table under `## Scenarios`: ID, Scenario, Check, May fake (columns found by name)."""
    m = re.search(r"^## Scenarios[ \t]*\n(.*?)(?=^## |\Z)", spec, re.M | re.S)
    lines = [ln for ln in (m.group(1) if m else "").splitlines() if ln.strip().startswith("|")]
    if len(lines) < 2:
        return None
    head = [h.lower() for h in cells(lines[0])]

    def col(row, *names):
        for i, h in enumerate(head):
            if any(h.startswith(n) for n in names) and i < len(row):
                return row[i]
        return ""

    out = []
    for line in lines[2:]:
        row = cells(line)
        check = col(row, "check").strip("`").strip()
        out.append({"id": col(row, "id", "#"), "scenario": col(row, "scenario", "you"),
                    "check": "" if check.lower() in NO_FAKE else check, "fake": col(row, "may fake", "fake")})
    return out


def case_id(classname, name):
    """pytest's dotted classname becomes a path (tests.test_app.TestX -> tests/test_app.py::TestX); a path stays."""
    if "/" in classname or re.search(r"\.[cm]?[jt]sx?$", classname):
        return f"{classname}::{name}"
    parts = classname.split(".")
    for i, part in enumerate(parts):
        if part.startswith("test_") or part.endswith("_test") or part == "conftest":
            return "::".join(["/".join(parts[:i + 1]) + ".py", *parts[i + 1:], name])
    return f"{classname}::{name}"


def parse_junit(text):
    cases: dict[str, dict] = {}
    for tc in ET.fromstring(text).iter("testcase"):
        status, message = "passed", ""
        for child in tc:
            if child.tag in ("failure", "error", "skipped"):
                status = "skipped" if child.tag == "skipped" else "failed"
                message = (child.get("message") or child.text or "").strip()
                break
        cid = case_id(tc.get("classname") or "", tc.get("name") or "")
        if cid in cases and RANK[cases[cid]["status"]] >= RANK[status]:
            continue  # a repeated entry never hides a worse result
        cases[cid] = {"id": cid, "name": tc.get("name") or "", "status": status, "message": message, "time": tc.get("time") or "?",
                      "cls": tc.get("classname") or ""}
    return cases


def matches(check, case):
    name = case["name"]
    return name.split("[", 1)[0] == check or (" " in name and check in name)


def added_lines(root, base):
    """Added lines per file. --text and --no-textconv: a .gitattributes in the branch cannot turn a file into "binary".
    A file is named only in the header between `diff --git` and its first `@@` (an added line `++ x` shows as `+++ x`)."""
    out, quoted, path, lineno, header = [], [], None, 0, False
    diff = git(root, "diff", "-U0", "--text", "--no-textconv", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/",
               base, "HEAD") or ""
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path, header = None, True
        elif header and line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
            if line.startswith('+++ "'):
                quoted.append(line[4:])
        elif line.startswith("@@"):
            header = False
            m = re.match(r"^@@ -\S+ \+(\d+)", line)
            lineno = int(m.group(1)) if m else 0
        elif not header and line.startswith("+") and path is not None:
            out.append((path, lineno, line[1:]))
            lineno += 1
    return out, quoted


def lock_before(root, lock, first_lock):
    """The lock names a commit strictly before the one that first carries the lock line (not one mined to match)."""
    return lock != first_lock and git(root, "merge-base", "--is-ancestor", lock, first_lock, check=False) is not None


def test_names(text):
    return set(PY_TEST.findall(text or "")) | {m[1] for m in JS_TEST.findall(text or "")}


def rule_of(m):
    for group in ("noqa", "ti", "pyl", "es", "bi"):
        if m.group(group):
            return re.sub(r"\s+", " ", m.group(group).strip())
    text = m.group(0).lstrip("#").strip()
    return "all rules" if text == "noqa" else text


def split_fakes(cell):
    return [f.strip().strip("`") for f in re.split(r"[,;/]|\band\b", cell or "") if f.strip().strip("`").lower() not in NO_FAKE]


def short_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def blob(root, path):
    return (git(root, "rev-parse", f"HEAD:{path}", check=False) or "?").strip()[:16]


def build(root, base, junit_text, baseline_text, signoffs, default_branch=None, checks_conclusion=None):
    guard = load_guard()
    branch = (git(root, "branch", "--show-current") or "").strip()
    folder = branch[5:] if branch.startswith("task/") else branch
    spec_path = f"docs/tasks/{folder}/spec.md"
    red, needs, warnings, rows = [], [], [], []
    target = re.sub(r"^(refs/remotes/origin/|refs/heads/|origin/)", "", base)
    if default_branch:
        if target != default_branch:
            red.append(f"the pull request targets `{target}`, not `{default_branch}`")
    if checks_conclusion and checks_conclusion != "success":
        red.append(f"the checks run ended `{checks_conclusion}`")
    mb = git(root, "merge-base", base, "HEAD").strip()
    linked = (git(root, "ls-tree", "HEAD", "--", spec_path) or "").startswith("120000")
    spec = None if linked else show(root, "HEAD", spec_path)
    table = scenarios(spec) if spec is not None else None
    if linked:
        red.append(f"the spec is a link: {spec_path}")
    elif spec is None:
        red.append(f"the spec was not found: {spec_path}")
    elif table is None:
        red.append("the spec has no scenario table (`## Scenarios` with ID, Scenario, Check, May fake)")
    allow = guard.allowed(str(root)) if spec is not None else set()
    # The spec as first committed on this branch (or at the lock) is what Martin approved; the branch cannot widen it unseen.
    # --full-history: a merge must not hide a version of the spec (Fable review, 10 Dec 2026).
    versions = (git(root, "log", "--full-history", "--topo-order", "--reverse", "--format=%H", f"{mb}..HEAD", "--", spec_path) or "").split()
    on_main = show(root, mb, spec_path)
    reference = on_main if on_main is not None else (show(root, versions[0], spec_path) if versions else None)
    since = "since the spec on the base branch" if on_main is not None else "after the spec was first committed"
    starts = {show(root, v, spec_path) for v in versions
              if all(show(root, par, spec_path) is None for par in (git(root, "rev-list", "--parents", "-n", "1", v) or "").split()[1:])}
    if on_main is None and len(starts) > 1:
        # Without the spec on main, a side branch merged in could put another first spec in front (Gemini review, 10 Dec 2026).
        needs.append({"key": f"spec-merge#{short_hash(show(root, 'HEAD', spec_path) or '')}",
                      "text": "a merge changes the spec, which is not on the base branch"})
    lock_sha = None
    lock_where: dict[str, set[str]] = {}
    named = [m.group(1) for text in [on_main, *(show(root, v, spec_path) for v in versions)] for m in [LOCK.search(text or "")] if m]
    # The commit that first carries the lock line; the lock must name a commit before it (Gemini review, 10 Dec).
    first_lock = next((v for v in versions if LOCK.search(show(root, v, spec_path) or "")), None) if on_main is None or not LOCK.search(on_main) else None
    if named:
        full = (git(root, "rev-parse", "--verify", "--quiet", f"{named[0]}^{{commit}}", check=False) or "").strip()
        why = None
        others = {(git(root, "rev-parse", "--verify", "--quiet", f"{n}^{{commit}}", check=False) or n).strip() for n in named}
        if len(others) > 1:
            why = "and the spec's history names more than one lock commit"
        elif not (full and git(root, "merge-base", "--is-ancestor", full, "HEAD", check=False) is not None and show(root, full, spec_path)):
            why = "which is not an earlier commit of this branch that holds the spec"
        elif git(root, "merge-base", "--is-ancestor", full, base, check=False) is not None:
            why = "which is not a commit of this branch"
        elif first_lock and not lock_before(root, full, first_lock):
            why = "which is not a commit before the one that adds the lock line"
        elif (git(root, "ls-tree", full, "--", spec_path) or "").startswith("120000"):
            why = "where the spec is a link"
        else:
            # A lock counts only where every approved scenario has its check named and that check is in a test file
            # (Fable review, 10 Dec: a lock at a commit without the table or before the tests would free every cell).
            at = {sc["id"]: sc["check"] for sc in scenarios(show(root, full, spec_path) or "") or []}
            ids = [sc["id"] for sc in scenarios(reference or "") or []]
            at_ids = [sc["id"] for sc in scenarios(show(root, full, spec_path) or "") or []]
            for f in (git(root, "ls-tree", "-r", "--name-only", full) or "").splitlines():
                if guard.TEST.search(f):
                    for n in test_names(show(root, full, f)):
                        lock_where.setdefault(n, set()).add(f)
            names = set(lock_where)
            missing = [i for i in ids if not at.get(i) or not any(at[i] == n or (" " in at[i] and at[i] in n) for n in names)]
            if len(set(ids)) != len(ids) or len(set(at_ids)) != len(at_ids):
                why = "where scenario IDs repeat"
            elif missing:
                why = f"where {', '.join(missing)} has no check in a test file"
        if why:
            lock_where = {}
            needs.append({"key": f"lock#{short_hash(named[0])}", "text": f"the lock line names {named[0][:12]}, {why}"})
        else:
            lock_sha = full

    cases = {}
    if junit_text is None:
        red.append("the test run left no output (JUnit XML)")
    elif len(junit_text) > MAX_XML:
        red.append(f"the test output is larger than {MAX_XML} bytes")
    else:
        cases = parse_junit(junit_text)
    base_cases = parse_junit(baseline_text) if baseline_text and len(baseline_text) <= MAX_XML else None

    for sc in table or []:
        row = dict(sc, result="", evidence="")
        hit = [c for c in cases.values() if sc["check"] and matches(sc["check"], c)]
        if not sc["check"]:
            row["result"] = "no check"
            red.append(f"{sc['id']} has no check")
        elif not hit:
            row["result"] = "did not run"
            red.append(f"{sc['id']}'s check `{sc['check']}` did not run")
        elif any(c["status"] == "failed" for c in hit):
            row["result"] = "fail"
            red.append(f"{sc['id']}'s check failed")
        elif any(c["status"] == "skipped" for c in hit):
            row["result"] = "skipped (not passed)"
            red.append(f"{sc['id']}'s check was skipped")
        else:
            row["result"] = "pass"
            held = {f for n, fs in lock_where.items() if n == sc["check"] or (" " in sc["check"] and sc["check"] in n) for f in fs}

            def ran_from(f, hit=hit):  # by the case's own classname: a path (Vitest, Playwright) or pytest's dotted module
                d = f.removesuffix(".py").replace("/", ".")

                def same(cls):  # tests.test_pay.TestX is in tests/test_pay.py; tests.test_pay.test_x is a module beside it
                    seg = cls[len(d) + 1:].split(".")[0]
                    return cls == f or cls == d or (cls.startswith(d + ".") and show(root, "HEAD", f"{f.removesuffix('.py')}/{seg}.py") is None)
                return any(same(c["cls"]) for c in hit)
            idle = sorted(f for f in held if not ran_from(f))
            if lock_sha and idle:
                row["result"] = "pass, but not from every locked file"
                red.append(f"{sc['id']}'s check did not run from {idle[0]}, which held it at the lock")
        row["evidence"] = "; ".join(
            f"{c['id']} {c['status']} in {c['time']} s" + (f": {c['message'].splitlines()[0][:160]}" if c["message"] else "")
            for c in hit) or "not in this run's test output"
        rows.append(row)

    failed = [c["id"] for c in cases.values() if c["status"] == "failed"]
    if failed:
        red.append(f"{len(failed)} test{'s' if len(failed) > 1 else ''} failed: " + ", ".join(failed[:5])
                   + (f" and {len(failed) - 5} more" if len(failed) > 5 else ""))
    base_skips = {i for i, c in (base_cases or {}).items() if c["status"] == "skipped"}
    red += [f"new skip: {i}" for i, c in cases.items() if c["status"] == "skipped" and i not in base_skips]

    def flag(path, key, text, signoff):
        if path in allow:
            warnings.append(f"{text} (allowed)")
        elif signoff:
            needs.append({"key": key, "text": text})
        else:
            red.append(text)

    deleted, renamed = set(), {}
    for status in (git(root, "diff", "-M", "--name-status", mb, "HEAD") or "").splitlines():
        parts = status.split("\t")
        st, path = parts[0][:1], parts[1]
        old = None if st == "A" else show(root, mb, path)
        new = None if st == "D" else show(root, "HEAD", parts[-1])
        for p, o, n in ([(path, old, None), (parts[2], None, new)] if st == "R" else [(path, old, new)]):
            if guard.settings_changed(p, o, n) or (MORE_SETTINGS.search(p) and o != n):
                flag(p, p, f"check settings changed: {p}", False)
        if st in ("A", "R") and parts[-1].rsplit("/", 1)[-1] == "conftest.py":
            warnings.append(f"new conftest.py, which runs inside the test run: {parts[-1]}")
        if not guard.TEST.search(path) or st == "A":
            continue
        if st in ("D", "R"):
            # The key names what the file became, so a sign-off for a rename never covers a later edit or deletion of it.
            key = f"{path}->{parts[2]}#{blob(root, parts[2])}" if st == "R" else f"{path}#deleted"
            flag(path, key, f"test file deleted: {path}" + (f" (renamed to {parts[2]}{', and changed' if old != new else ''})"
                                                            if st == "R" else ""), True)
            if st == "D":
                deleted |= {f"{path}::{n}" for n in test_names(old)}
                continue
            renamed[path] = parts[2]  # its run cases are matched under the new path below, one by one
            for name in sorted(test_names(old) - test_names(new)):
                deleted.add(f"{path}::{name}")
                flag(path, f"{path}::{name}", f"test deleted: {path}::{name}", True)
        else:
            flag(path, f"{path}#{blob(root, path)}", f"existing test changed: {path}", True)
            for name in sorted(test_names(old) - test_names(new)):
                deleted.add(f"{path}::{name}")
                flag(path, f"{path}::{name}", f"test deleted: {path}::{name}", True)
    for cid in sorted(set(base_cases or {}) - set(cases) if cases else ()):
        path = cid.split("::", 1)[0]
        if path in renamed and renamed[path] + cid[len(path):] in cases:
            continue
        if cid not in deleted and cid.split("[", 1)[0] not in deleted:
            flag(path, cid, f"test deleted: {cid}", True)

    fakes = [f for sc in table or [] for f in split_fakes(sc["fake"])]
    lines, quoted = added_lines(root, mb)
    red += [f"a file name git had to quote, so its lines were not read: {q}" for q in quoted]
    for path, n, text in lines:
        for m in SILENCE.finditer(text):
            flag(path, path, f"rule silenced: {path}:{n} ({rule_of(m)})", False)
        if guard.TEST.search(path) and STANDIN.search(text):
            ok = [f for f in fakes if f.lower() in text.lower()]
            if ok:
                warnings.append(f"stand-in: {path}:{n} (allowed: {ok[0]})")
            else:
                red.append(f"stand-in not allowed by the spec: {path}:{n}: {text.strip()[:100]}")

    if reference is not None and spec is not None:
        # The check-writer fills Check cells the approved spec left empty (B4a); a valid lock (above) records that
        # fill, so the locked names are the reference for those cells. Without a valid lock a fill is a change.
        at_lock = {sc["id"]: sc["check"] for sc in scenarios(show(root, lock_sha, spec_path) or "") or []} if lock_sha else {}
        then = sorted((sc["id"], sc["scenario"], sc["check"] or at_lock.get(sc["id"], ""), sc["fake"]) for sc in scenarios(reference) or [])
        now = sorted((sc["id"], sc["scenario"], sc["check"], sc["fake"]) for sc in table or [])
        if then != now:
            gone = sorted({r[0] for r in then} - {r[0] for r in now})
            needs.append({"key": f"scenarios#{short_hash(repr(now))}", "text": f"the scenario table changed {since}"
                          + (f" (removed: {', '.join(gone)})" if gone else " (rows edited or added)")})

        def section(text):
            m = ALLOWED.search(text)
            return [ln.strip() for ln in (m.group(1) if m else "").splitlines() if re.match(r"\s*[-*]\s", ln)]
        if section(reference) != section(spec):
            needs.append({"key": f"allow-list#{short_hash(repr(section(spec)))}", "text": f"the allow-list changed {since}"})
    if lock_sha:
        files = {p: show(root, lock_sha, p) or "" for p in (git(root, "ls-tree", "-r", "--name-only", lock_sha) or "").splitlines()
                 if guard.TEST.search(p)}
        changed = {p for p in files if git(root, "diff", "--quiet", lock_sha, "HEAD", "--", p, check=False) is None}
        for sc in table or []:
            touched = sorted(p for p in changed if sc["check"] and sc["check"] in files[p])
            if touched:
                needs.append({"key": f"{sc['id']}#{short_hash(' '.join(blob(root, p) for p in touched))}",
                              "text": f"{sc['id']}'s check changed after it was locked ({', '.join(touched)}); reviewer's ruling: not recorded"})
        # Files the branch added under tests/ before the lock (fixtures, helpers) belong to the checks too (Gemini, 10 Dec).
        named_in = {p for p in changed for sc in table or [] if sc["check"] and sc["check"] in files[p]}
        for p in sorted(changed - named_in):
            if show(root, mb, p) != files[p]:
                needs.append({"key": f"{p}#{blob(root, p)}", "text": f"{p} came with the locked checks and changed after the lock"})

    signed = [(k, t.strip()) for body in signoffs for k, t in SIGNOFF.findall(re.sub(r"^\s*```.*?^\s*```", "", body, flags=re.M | re.S))]
    open_items = []
    for item in needs:
        by = [(k, t) for k, t in signed if item["key"] == k]
        if by:
            warnings.append(f"signed off: {by[0][0]}: {by[0][1]} ({item['text']})")
        else:
            open_items.append(item)

    counts = {s: sum(1 for c in cases.values() if c["status"] == s) for s in ("passed", "failed", "skipped")}
    return {"verdict": "RED" if red or open_items else "GREEN", "branch": branch, "spec": spec_path, "rows": rows,
            "red": red, "signoff": open_items, "warnings": warnings, "counts": counts,
            "baseline": None if base_cases is None else {"tests": len(base_cases), "skipped": len(base_skips)},
            "lock": lock_sha, "base": mb, "target": target, "head": git(root, "rev-parse", "HEAD").strip()}


def version():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]


def data_comment(data):
    return "<!-- scenario-report-data " + json.dumps(data, ensure_ascii=False).replace("--", "-\\u002d") + " -->"


def read_data(text):
    """The last data block: the script writes it as the report's last line."""
    found = DATA.findall(text or "")
    return json.loads(found[-1]) if found else None


def defuse(lines):
    """Text from the branch (test names, paths, messages) cannot add HTML, an HTML comment or a mention to the posted report."""
    return [line.replace("<", "&lt;").replace(">", "&gt;").replace("@", "@\u200b").replace("](", "]\u200b(") for line in lines]


def fit(body, tail, limit):
    """Keep the comment under GitHub's 65,536 characters; the run's summary gets the whole report."""
    room = limit - len("\n".join(tail)) - 200
    if len("\n".join(body)) <= room:
        return body
    kept, size = [], 0
    for line in body:
        if size + len(line) + 1 > room:
            break
        kept.append(line)
        size += len(line) + 1
    return kept + ["", "... (report cut to fit a comment; the whole report is in the run's summary)"]


def esc(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def footer(self_test, run_url):
    return [f"Self-test: {self_test}.", f"Written by scenario_report.py {version()}" + (f" from run {run_url}." if run_url else ".")]


def render(rep, self_test, run_url=None, limit=LIMIT):
    if rep["verdict"] == "GREEN":
        head = "GREEN: every scenario passed and nothing was loosened."
    else:
        why = rep["red"] + [i["text"] for i in rep["signoff"]]
        head = "RED: " + "; ".join(why[:3]) + (f"; and {len(why) - 3} more" if len(why) > 3 else "") + "."
    out = defuse([f"## Scenario report: {rep['verdict']}", "", head])
    if rep["signoff"]:
        out += ["", "**Needs your sign-off** (reply on this pull request with one line per item: `Sign-off KEY: why`):"]
        out += [f"- `{i['key'].replace('`', '').replace(chr(10), ' ')}`: {defuse([i['text']])[0]}" for i in rep["signoff"]]
    rest = []
    if rep["red"]:
        rest += ["", "**Goes back to the builder:**"] + [f"- {r}" for r in rep["red"]]
    c = rep["counts"]
    base = rep["baseline"]
    rest += ["", f"**Suite:** {c['passed']} passed, {c['failed']} failed, {c['skipped']} skipped. "
             + (f"Baseline: {base['tests']} test{'s' if base['tests'] != 1 else ''}, {base['skipped']} skipped." if base
                else "Baseline: none found, so every skip counts as new.")]
    if rep["rows"]:
        rest += ["", "| ID | Scenario | Check | Result | Evidence |", "|---|---|---|---|---|"]
        rest += [f"| {esc(r['id'])} | {esc(r['scenario'])} | {'`' + esc(r['check']) + '`' if r['check'] else 'none'} | {r['result']} | "
                 f"{esc(r['evidence'])} |" for r in rep["rows"]]
    rest += ["", "**Warnings:**" if rep["warnings"] else "**Warnings:** none."] + [f"- {w}" for w in rep["warnings"]]
    rest += ["", f"Lock: {rep['lock'][:7]}." if rep["lock"] else "Lock: not recorded (B4a), so that rule is skipped."]
    out += defuse(rest)
    tail = defuse([f"Commit: {rep['head'][:7]}.", *footer(self_test, run_url)])
    data = data_comment({"verdict": rep["verdict"], "branch": rep["branch"], "head": rep["head"], "base": rep.get("target"),
                         "red": [r[:300] for r in rep["red"][:20]], "more_red": max(0, len(rep["red"]) - 20),
                         "signoff": [{"key": i["key"][:300], "text": i["text"][:300]} for i in rep["signoff"][:20]],
                         "more_signoff": max(0, len(rep["signoff"]) - 20)})
    return "\n".join([MARKER] + fit(out, tail + [data], limit) + tail + [data]) + "\n"


def render_broken(why, self_test, run_url=None):
    return "\n".join([MARKER, *defuse(["## Scenario report: RED", "", f"RED: report could not be produced ({why}).", "",
                      *footer(self_test, run_url)]), data_comment({"verdict": "RED", "red": ["report could not be produced"],
                                                                 "signoff": []})]) + "\n"


def self_test():
    """Planted examples: a deleted test, a silenced rule, a fake database, a scenario with no check."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ident = ["-c", "user.name=selftest", "-c", "user.email=selftest@invalid"]

        def put(rel, text):
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)

        git(root, "init", "-q", "-b", "main")
        put("src/db.py", "def connect():\n    return None\n")
        put("tests/test_a.py", "def test_keep():\n    assert 1\n\n\ndef test_gone():\n    assert 2\n")
        git(root, "add", "-A")
        git(root, *ident, "commit", "-qm", "base")
        git(root, "switch", "-qc", "task/selftest")
        put("docs/tasks/selftest/spec.md", "## Scenarios\n\n| ID | Scenario | Check | May fake |\n|---|---|---|---|\n"
            "| S1 | kept | `test_keep` | |\n| S2 | nobody checks this | | |\n")
        put("tests/test_a.py", "def test_keep():\n    assert 1\n")
        put("src/x.py", "import os  # noqa: F401\n")
        put("tests/test_b.py", "from unittest import mock\n\n\ndef test_b():\n    with mock.patch('src.db.connect'):\n        assert 1\n")
        git(root, "add", "-A")
        git(root, *ident, "commit", "-qm", "feature")
        run = ('<testsuites><testsuite><testcase classname="tests.test_a" name="test_keep" time="0"/>'
               '<testcase classname="tests.test_b" name="test_b" time="0"/></testsuite></testsuites>')
        rep = build(root, "main", run, None, [])
        text = " | ".join(rep["red"] + [i["key"] for i in rep["signoff"]])
        expected = {"deleted test": "tests/test_a.py::test_gone", "silenced rule": "rule silenced: src/x.py:1 (F401)",
                    "fake database": "stand-in not allowed by the spec: tests/test_b.py:5",
                    "scenario with no check": "S2 has no check"}
        missed = [k for k, v in expected.items() if v not in text]
        if rep["verdict"] != "RED" or missed:
            return "fail: planted " + ", ".join(missed or ["verdict"]) + " not caught"
    return "pass"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", required=True)
    ap.add_argument("--junit", required=True)
    ap.add_argument("--baseline")
    ap.add_argument("--signoffs")
    ap.add_argument("--run-url")
    ap.add_argument("--out", default="scenario-report.md")
    ap.add_argument("--default-branch")
    ap.add_argument("--checks-conclusion")
    args = ap.parse_args(argv)
    out = Path(args.out)
    st = "not run"
    try:
        branch = (git(args.repo, "branch", "--show-current") or "").strip()
        if not branch.startswith("task/"):
            print(f"not a task branch ({branch or 'detached'}): no scenario report")
            return 0
        st = self_test()
        if st != "pass":
            out.write_text(render_broken("the self-test failed", st, args.run_url))
            return 1

        def text(path):
            if not (path and Path(path).is_file()):
                return None
            with open(path, "rb") as f:
                return f.read(MAX_XML + 1).decode(errors="replace")

        signoffs = json.loads(text(args.signoffs) or "[]")
        rep = build(args.repo, args.base, text(args.junit), text(args.baseline), signoffs, args.default_branch, args.checks_conclusion)
        out.write_text(render(rep, st, args.run_url))
        Path(str(out) + ".whole").write_text(render(rep, st, args.run_url, limit=10 ** 9))
        print(f"{rep['verdict']}: report written to {out}")
        return 0 if rep["verdict"] == "GREEN" else 1
    except Exception as e:  # any crash is a RED report, never a missing one
        out.write_text(render_broken(f"{type(e).__name__}: {e}", st, args.run_url))
        print(f"RED: report could not be produced ({type(e).__name__}: {e})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
