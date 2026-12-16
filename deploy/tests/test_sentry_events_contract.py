"""The deploy command's kinds and attributes against contracts/examples/sentry-events.json, both
ways (the plan, "The contract tests compare both ways"). The names are read from what the
sender builds and what the read commands ask for, never typed again here."""

import io
import json
import re

from fakes import FakeSentry, filled_settings
from penguin_deploy import config, sentry, sentry_send
from penguin_deploy.__main__ import main

EXAMPLE = json.loads((config.REPOSITORY / "contracts" / "examples" / "sentry-events.json")
                     .read_text())
SETTINGS = filled_settings()
#: Sentry's own fields of a row, not PenguinSlicer's attributes.
SENTRYS_OWN = {"timestamp", "message", "severity", "project", "id", "title", "release"}


def sent_by_the_deploy():
    """Every kind and attribute the deploy command's sender writes: a run with a progress
    line, a failed step and a finish, and the test error and line."""
    fake = FakeSentry(project=True)
    clock = {"now": 0.0}
    send = sentry_send.Sender(fake.dsn, "1" * 40, redactor=sentry.Redactor(), opener=fake,
                              now=lambda: fake.now, say=lambda text: None)
    run = sentry_send.DeployRun(send, clock=lambda: clock["now"], say=lambda text: None)
    run.start(["penguinslicer-slice"], {"penguinslicer-slice": "1" * 40})
    with run.step("check") as step:
        clock["now"] += 61
        run.tick()
        step.exit_code = 1
    run.finish("failed", month_errors=12)
    send.test("0a1b2c3d4e5f")
    written = {}
    for kind, data, _ in fake.received:
        if kind == "event":
            written.setdefault("error", set()).update(data["extra"])
            written.setdefault("_tags", set()).update(data["tags"])
        else:
            for line in data["items"]:
                names = {n for n in line["attributes"] if not n.startswith("sentry.")}
                written.setdefault("run" if "work" in names else "_test_line", set()).update(names)
                written.setdefault("_events", set()).add(line["attributes"].get(
                    "event", {}).get("value"))
                written.setdefault("_outcomes", set()).add(line["attributes"].get(
                    "outcome", {}).get("value"))
    return written


def test_the_kinds_the_deploy_sends_are_the_examples_for_deploy():
    written = sent_by_the_deploy()
    assert {k for k in written if not k.startswith("_")} == set(EXAMPLE["senders"]["deploy"]
                                                               ["kinds"])


def test_each_attribute_the_deploy_writes_is_named_by_the_example():
    written = sent_by_the_deploy()
    common = set(EXAMPLE["common"])
    assert written["error"] <= common | set(EXAMPLE["error_only"]) | set(EXAMPLE["kinds"]["error"])
    assert written["run"] <= common | set(EXAMPLE["line_only"]) | set(EXAMPLE["kinds"]["run"]) \
        | set(EXAMPLE["run_figures"]["deploy"])
    assert "kind" in written["run"]                  # every log line names its kind
    # The test line carries the common attributes alone.
    assert written["_test_line"] <= common
    assert written["_tags"] <= set(EXAMPLE["tags"])
    assert written["_events"] - {None} <= set(EXAMPLE["run_events"])
    assert written["_outcomes"] - {None} <= set(EXAMPLE["outcomes"])


def test_every_figure_the_example_gives_a_deploy_is_written():
    written = sent_by_the_deploy()
    assert set(EXAMPLE["run_figures"]["deploy"]) <= written["run"]
    # And the run kind's own attributes, but `job`, which is a slice job's alone.
    assert set(EXAMPLE["kinds"]["run"]) - {"job"} <= written["run"]
    assert "deploy" in EXAMPLE["work"] and "deploy" in EXAMPLE["components"]


def names_read():
    """Every attribute the read commands ask Sentry for, by field or by search term."""
    fake = FakeSentry(project=True)
    for argv in (["sentry-usage"], ["sentry-recent", "--minutes", "60"],
                 ["sentry-logs", "--minutes", "60"], ["sentry-repeating", "--hours", "1"],
                 ["runs", "--hours", "1"], ["requests", "--hours", "1"],
                 ["failures", "--hours", "1"]):
        assert main(argv, environ={"SENTRY_AUTH_TOKEN": "made-up-token"}, out=io.StringIO(),
                    settings=SETTINGS, sentry_opener=fake, now=lambda: fake.now) == 0
    names = set()
    for query in fake.queries:
        if query.get("dataset") not in (["logs"], ["errors"]):
            continue
        for field in query.get("field", []):
            number = re.fullmatch(r"tags\[(.+),number\]", field)
            names.add(number.group(1) if number else field)
        for term in query.get("query", [""])[0].split():
            names.add(term.split(":", 1)[1] if term.startswith(("has:", "!has:")) else
                      term.split(":", 1)[0])
        number = re.fullmatch(r"-?tags\[(.+),number\]", query.get("sort", [""])[0])
        if number:
            names.add(number.group(1))
    return names - SENTRYS_OWN


def test_each_attribute_the_read_commands_read_is_named_by_the_example():
    every = set(EXAMPLE["common"]) | set(EXAMPLE["error_only"]) | set(EXAMPLE["line_only"])
    every |= {n for names in EXAMPLE["kinds"].values() for n in names}
    every |= {n for names in EXAMPLE["run_figures"].values() for n in names}
    read = names_read()
    assert read and read <= every, read - every
    # The readers tell each kind they report on by its `kind`, and read its own attributes.
    assert {"kind", "fingerprint", "b_inf", "duration_s", "work", "event", "outcome",
            "code"} <= read
    asked = {term for query in names_read_queries() for term in query.split()
             if term.startswith("kind:")}
    assert asked == {"kind:repeat", "kind:run", "kind:summary", "kind:slow",
                     "kind:user_failure"}


def names_read_queries():
    fake = FakeSentry(project=True)
    for argv in (["sentry-recent", "--minutes", "60"], ["sentry-repeating", "--hours", "1"],
                 ["runs", "--hours", "1"], ["requests", "--hours", "1"],
                 ["failures", "--hours", "1"]):
        main(argv, environ={"SENTRY_AUTH_TOKEN": "made-up-token"}, out=io.StringIO(),
             settings=SETTINGS, sentry_opener=fake, now=lambda: fake.now)
    return [query.get("query", [""])[0] for query in fake.queries]
