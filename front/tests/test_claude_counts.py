"""Claude's uploads and submissions are counted apart from the page's, and each says in
its line and its record that it was asked through Claude."""

import json
from pathlib import Path

import pytest

import relay_fake
from claude_helpers import ANNA, browser, claude_front
from front_helpers import Lines, environ, shut
from penguin_front import parts, printer, slices
from penguin_front.acting import Acting, ask
from penguin_front.app import create_app
from penguin_front.settings import Settings

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
PLATE = (EXAMPLES / "plate-configuration-phase-2.json").read_bytes()
BRACKET = (EXAMPLES / "parts" / "bracket.stl").read_bytes()
SPACER = (EXAMPLES / "parts" / "spacer.stl").read_bytes()
GROUP = {"X-PenguinSlicer-Group": "group-1"}
FOR_ANNA = Acting(ANNA, "claude", "cc_0000000000000000")


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, standin, monkeypatch):
    monkeypatch.setattr(parts, "PART_UPLOADS_PER_MINUTE", 2)
    monkeypatch.setattr(slices, "SUBMISSIONS_PER_MINUTE", 1)
    app = claude_front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


def by_claude(app, method, path, body):
    status, _headers, answer = ask(app, FOR_ANNA, method, path, GROUP, body)
    return status, json.loads(answer)


def test_uploads_and_submissions(app, log):
    page = browser(app, ANNA)
    for body in (BRACKET, SPACER):
        assert by_claude(app, "POST", "/api/parts?units=mm", body)[0] == 201
    assert by_claude(app, "POST", "/api/parts?units=mm", SPACER)[0] == 429
    assert by_claude(app, "POST", "/api/slices", PLATE)[0] == 202
    assert by_claude(app, "POST", "/api/slices", PLATE)[0] == 429
    assert page.post("/api/parts?units=mm", data=SPACER, headers=GROUP).status_code == 201
    assert page.post("/api/slices", data=PLATE, headers=GROUP).status_code == 202
    assert [line.get("via") for line in log.events("slice_submitted")] == ["claude", None]
    log.wait_for("slice_accepted")
    assert log.events("slice_accepted")[0]["via"] == "claude"


def test_the_relay_is_told(tmp_path, clock, log):
    env = environ(tmp_path, PENGUIN_CLAUDE_USERS="everyone", PENGUIN_ENGINE="/usr/bin/node")
    app = create_app(Settings.from_environ(env), clock=clock, log=log, relay_package=relay_fake)
    seen = []
    app.view_functions["printers_list"] = lambda: seen.append(printer.asker()) or {}
    ask(app, FOR_ANNA, "GET", "/api/printers", GROUP)
    browser(app, ANNA).get("/api/printers", headers=GROUP)
    assert [(one.user_key, one.group, one.via) for one in seen] == [
        ("person-a", "group-1", "claude"), ("person-a", "group-1", None)]
