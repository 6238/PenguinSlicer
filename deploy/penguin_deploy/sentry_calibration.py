"""`sentry-calibration`: the read-only calls of the calibration run, reduced to shape (the plan,
"The calibration run", ruling 1).

Each answer is saved under deploy/tests/data/sentry/<name>.json as its call (the path with
`<org>`, `<project>` and `<id>` in place of every name and id), its status and its shape: every
value replaced by its type, every list by its length and the shape of its first item, and every
key that is not a plain word, or that equals a value seen in any answer, replaced by `<key>`.
So nothing written or printed holds a DSN, a key, a mail address, a member's name or id, a
token, or the name or id of any organisation or project but the slug `penguinslicer`. The
repository is public: before a recorded file is committed, an agent who did not record it reads
every file and the printed output (the repository's rule for recorded data).
"""

import json
import re
from pathlib import Path

from . import config

FOLDER = Path(__file__).resolve().parents[1] / "tests" / "data" / "sentry"
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_.:\-]{0,63}")
_IDISH = re.compile(r".*[0-9].*")


def calls(sentry_settings, project_id, workflow_id):
    """The read-only calls: `(name, path template, query)`. The template is what is recorded;
    the path asked fills it."""
    listed = [
        ("organisation", "organizations/<org>/", None),
        ("members", "organizations/<org>/members/", None),
        ("projects", "organizations/<org>/projects/", None),
        ("project", "projects/<org>/<project>/", None),
        ("keys", "projects/<org>/<project>/keys/", None),
        ("detectors", "organizations/<org>/detectors/", None),
        ("workflows", "organizations/<org>/workflows/", None),
        ("monitors", "organizations/<org>/monitors/", None),
        ("customer", "customers/<org>/", None),
        ("stats_errors", "organizations/<org>/stats_v2/", {
            "field": "sum(quantity)", "interval": "1d", "category": "error",
            "statsPeriod": "14d", "groupBy": ["project", "outcome"]}),
        ("issues", "organizations/<org>/issues/", {"project": "<id>", "query": "",
                                                   "statsPeriod": "14d"}),
        ("events_errors", "organizations/<org>/events/", {
            "dataset": "errors", "field": ["id", "title", "release", "timestamp"],
            "statsPeriod": "24h", "project": "<id>", "per_page": "5"}),
        ("events_logs", "organizations/<org>/events/", {
            "dataset": "logs", "field": ["timestamp", "severity", "message"],
            "statsPeriod": "24h", "project": "<id>", "per_page": "5",
            "sampling": "HIGHEST_ACCURACY"})]
    if workflow_id:
        listed.append(("workflow_history", f"organizations/<org>/workflows/<workflow>/"
                                           "group-history/", {"statsPeriod": "14d"}))
    return listed


def _fill(text, sentry_settings, project_id, workflow_id):
    return (text.replace("<org>", sentry_settings.org)
            .replace("<project>", sentry_settings.project)
            .replace("<workflow>", str(workflow_id)).replace("<id>", str(project_id)))


def _strings(value, found):
    if isinstance(value, str):
        if len(value) >= 3:
            found.add(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            _strings(v, found)
    elif isinstance(value, list):
        for v in value:
            _strings(v, found)
    elif value is not None and not isinstance(value, bool):
        found.add(str(value))
    return found


def shape(value, seen):
    """`value` reduced to its shape; a key equal to a value in `seen`, of digits, or not a
    plain word, becomes `<key>`."""
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            plain = isinstance(key, str) and _WORD.fullmatch(key) and key not in seen and (
                key == config.SENTRY_PROJECT or not _IDISH.fullmatch(key))
            out[key if plain else "<key>"] = shape(item, seen)
        return out
    if isinstance(value, list):
        return {"items": len(value), **({"first": shape(value[0], seen)} if value else {})}
    if value is None:
        return "null"
    return type(value).__name__


def calibrate(api, sentry_settings, say, folder=FOLDER):
    """Make the read-only calls and save each answer's shape; the status (0 when each call was
    answered)."""
    status, project = api.call("GET", f"projects/{sentry_settings.org}/"
                                      f"{sentry_settings.project}/")
    project_id = project.get("id") if status == 200 and isinstance(project, dict) else "none"
    status, workflows = api.call("GET", f"organizations/{sentry_settings.org}/workflows/")
    workflow_id = next((w.get("id") for w in workflows if isinstance(w, dict) and str(
        w.get("name", "")).startswith(config.SENTRY_SLUG_PREFIX)), None) \
        if status == 200 and isinstance(workflows, list) else None
    answers = []
    for name, template, query in calls(sentry_settings, project_id, workflow_id):
        filled = None if query is None else {
            k: _fill(v, sentry_settings, project_id, workflow_id) if isinstance(v, str) else v
            for k, v in query.items()}
        status, body = api.call("GET", _fill(template, sentry_settings, project_id,
                                             workflow_id), query=filled)
        answers.append((name, template, query, status, body))
    seen = set()
    for *_, body in answers:
        _strings(body, seen)
    seen |= {sentry_settings.org, str(project_id), str(workflow_id)}
    seen.discard(config.SENTRY_PROJECT)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    failed = []
    for name, template, query, status, body in answers:
        record = {"call": f"GET {template}", "query": query, "status": status,
                  "shape": shape(body, seen) if isinstance(body, (dict, list)) else "text"}
        (folder / f"{name}.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n")
        kind = record["shape"]
        size = f"{kind['items']} items" if isinstance(kind, dict) and "items" in kind else (
            f"{len(kind)} keys" if isinstance(kind, dict) else kind)
        say(f"{name}: {status if status is not None else 'nothing answered'}, {size}")
        if status != 200:
            failed.append(name)
    say(f"sentry-calibration: shapes saved in {folder}; before committing them, an agent who "
        "did not record them reads every file")
    return 1 if failed else 0
