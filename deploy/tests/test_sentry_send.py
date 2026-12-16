"""The deploy command's sender (penguin_deploy/sentry_send.py) against FakeSentry's ingest, on a
fake clock: run lines, the error of a failed step, the replacement, Sentry down."""

import json
import re

import pytest

from fakes import DSN_KEY, FakeSentry
from penguin_deploy import sentry, sentry_send

RELEASE = "1" * 40
TOKEN = "PLANTEDTOKEN7f3a"
OWNER = "PLANTEDKEY7f3a"
ADDRESSES = ("192.0.2.77", "2001:db8::77")


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def sender(fake, said, *, dsn="fake", values=()):
    redactor = sentry.Redactor([TOKEN, OWNER, *values])
    dsn = fake.dsn if dsn == "fake" else dsn
    if dsn:
        redactor.add(dsn)
    return sentry_send.Sender(dsn, RELEASE, redactor=redactor, opener=fake,
                              now=lambda: fake.now, say=said.append)


def a_run(fake, said, clock, **kwargs):
    return sentry_send.DeployRun(sender(fake, said, **kwargs), clock=clock, say=said.append)


def lines(fake):
    return [data for kind, data, _ in fake.received if kind == "log"]


def items(fake):
    return [line for data in lines(fake) for line in data["items"]]


def attrs(line):
    return {k: v["value"] for k, v in line["attributes"].items()}


def events(fake):
    return [data for kind, data, _ in fake.received if kind == "event"]


def test_a_deploy_sends_start_progress_every_60_s_and_finish_with_one_trace_id():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock)
    run.start(["penguinslicer-slice", "penguinslicer-front"], {"penguinslicer-slice": RELEASE})
    with run.step("deploy penguinslicer-slice") as step:
        for _ in range(13):          # the wait's asks, every 10 s
            clock.now += 10
            run.tick()
        step.exit_code = 0
    run.finish("ok", check="passed", walk="passed", month_errors=1234)
    sent = [attrs(line) for line in items(fake)]
    assert [a["event"] for a in sent] == ["start", "progress", "progress", "finish"]
    assert len({line["trace_id"] for line in items(fake)}) == 1
    assert re.fullmatch(r"[0-9a-f]{32}", items(fake)[0]["trace_id"])
    assert all(re.fullmatch(r"[0-9a-f]{12}", a["run"]) for a in sent)
    assert {a["work"] for a in sent} == {"deploy"} and {a["component"] for a in sent} == {"deploy"}
    assert [a["step"] for a in sent if a["event"] == "progress"] == \
        ["deploy penguinslicer-slice"] * 2
    assert sent[1]["outcome"] == "running"
    finish = sent[-1]
    assert finish["outcome"] == "ok" and finish["month_errors"] == 1234
    assert (finish["check"], finish["walk"]) == ("passed", "passed")
    assert json.loads(finish["steps"])["deploy penguinslicer-slice"] == {
        "outcome": "ok", "seconds": 130.0}
    assert json.loads(sent[0]["services"]) == ["penguinslicer-slice", "penguinslicer-front"]
    assert fake.dropped == [] and events(fake) == []
    assert all(line["attributes"]["sentry.release"]["value"] == RELEASE for line in items(fake))


def test_a_failed_step_sends_one_error_with_its_name_exit_code_time_and_line_but_no_output():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock)
    run.start(["penguinslicer-front"], {"penguinslicer-front": RELEASE})
    run.say("penguinslicer-front: deploying")
    with run.step("check") as step:
        # The step's output holds every planted value; none of it may reach Sentry.
        for value in (TOKEN, OWNER, *ADDRESSES, "PLANTED-PART-7f3a", "0938PLANTEDSNQZXW"):
            run.say(f"the check printed {value}")
        clock.now += 7
        step.exit_code = 3
    run.finish("failed", check="failed", walk="not run", month_errors=None)
    [event] = events(fake)
    assert event["logentry"]["formatted"].splitlines()[0] == "Deploy failed: check, exit 3 (deploy)"
    assert event["fingerprint"] == ["deploy", "deploy_step_failed", "check"]
    assert event["tags"]["component"] == "deploy" and event["tags"]["subject"] == "check"
    assert re.fullmatch(r"[0-9a-f]{12}", event["tags"]["incident"])
    assert event["extra"]["step_name"] == "check" and event["extra"]["exit_code"] == 3
    assert "ran 7 s" in event["logentry"]["formatted"]
    assert "line 8 of the deploy's printed log" in event["logentry"]["formatted"]
    text = json.dumps([data for _, data, _ in fake.received])
    for value in (TOKEN, OWNER, *ADDRESSES, "PLANTED-PART-7f3a", "0938PLANTEDSNQZXW"):
        assert value not in text
    finish = attrs(items(fake)[-1])
    assert finish["outcome"] == "failed" and finish["errors_sent"] == 1
    assert "month_errors" not in finish


def test_an_exception_in_a_step_is_a_failed_step_and_is_passed_on():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock)
    run.start([], {})
    with pytest.raises(RuntimeError):
        with run.step("deploy penguinslicer-slice"):
            raise RuntimeError("Railway marked it FAILED")
    [event] = events(fake)
    assert event["extra"]["exit_code"] == 1
    assert "Railway marked" not in json.dumps(event)


def test_an_interrupt_is_a_stopped_step_and_sends_no_error():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock)
    run.start([], {})
    with pytest.raises(KeyboardInterrupt):
        with run.step("walk"):
            raise KeyboardInterrupt
    run.finish("stopped")
    assert events(fake) == []
    assert json.loads(attrs(items(fake)[-1])["steps"])["walk"]["outcome"] == "stopped"


def test_every_string_the_sender_builds_has_the_secrets_and_addresses_replaced():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock)
    planted = f"{TOKEN} {OWNER} {fake.dsn} {DSN_KEY} {ADDRESSES[0]} {ADDRESSES[1]}"
    run.start([planted], {"penguinslicer-front": planted})
    with run.step(f"walk {planted}") as step:
        clock.now += 61
        run.tick()
        step.exit_code = 1
    run.finish("failed", check=planted, walk=planted, month_errors=0)
    text = json.dumps([data for _, data, _ in fake.received])
    for value in (TOKEN, OWNER, fake.dsn, DSN_KEY, *ADDRESSES):
        assert value not in text
    assert "[removed]" in text and "[address]" in text
    [event] = events(fake)
    assert event["tags"]["subject"] == "other"
    assert len(event["logentry"]["formatted"].splitlines()[0]) < 100


@pytest.mark.parametrize("break_it, reason", [
    (lambda fake: setattr(fake, "down", True), "URLError"),
    (lambda fake: setattr(fake, "ingest_status", 429), "HTTP 429"),
    (lambda fake: setattr(fake, "ingest_status", 500), "HTTP 500")])
def test_sentry_down_never_stops_a_deploy_nor_changes_a_steps_status(break_it, reason):
    fake, said, clock = FakeSentry(project=True), [], Clock()
    break_it(fake)
    run = a_run(fake, said, clock)
    run.start(["penguinslicer-front"], {})
    with run.step("check") as step:
        step.exit_code = 1
    assert step.exit_code == 1
    run.finish("failed")
    assert any(text.startswith("sentry: not sent: ") and reason in text for text in said)
    assert run.sender.drops == 3


def test_without_a_dsn_it_says_so_once_and_sends_nothing():
    fake, said, clock = FakeSentry(project=True), [], Clock()
    run = a_run(fake, said, clock, dsn=None)
    run.start(["penguinslicer-front"], {})
    with run.step("check") as step:
        step.exit_code = 1
    run.finish("failed")
    assert said.count("sentry: not sent: no DSN") == 1
    assert fake.received == []


def test_a_title_stays_under_100_characters():
    assert len(sentry_send.step_title("x" * 300, 255)) < 100
    assert sentry_send.step_title("check", 1) == "Deploy failed: check, exit 1 (deploy)"


def test_a_value_is_typed_as_sentrys_log_attributes_are():
    typed = sentry_send.typed({"a": "s", "b": 3, "c": 0.5, "d": True, "e": ["x"], "f": None})
    assert typed == {"a": {"value": "s", "type": "string"}, "b": {"value": 3, "type": "integer"},
                     "c": {"value": 0.5, "type": "double"},
                     "d": {"value": True, "type": "boolean"},
                     "e": {"value": '["x"]', "type": "string"}}


def test_the_test_error_and_line_end_in_the_mark_and_group_as_one_issue():
    fake, said = FakeSentry(project=True), []
    send = sender(fake, said)
    assert send.test("0a1b2c3d4e5f") is True
    [event] = events(fake)
    assert event["fingerprint"] == ["deploy", "test"]
    assert event["logentry"]["formatted"].endswith("0a1b2c3d4e5f")
    [line] = items(fake)
    assert line["body"].endswith("0a1b2c3d4e5f")
    fake.ingest_status = 500
    assert send.test("0a1b2c3d4e5f") is False
