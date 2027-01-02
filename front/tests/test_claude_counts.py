"""Claude's uploads, submissions and saves are counted apart from the page's, and each says in
its line and its record that it was asked through Claude."""

import json
from pathlib import Path

import pytest

import relay_fake
from claude_helpers import ANNA, browser, claude_front, context_of
from front_helpers import Lines, environ, shut
from penguin_front import configuration, parts, printer, relaying, slices
from penguin_front.acting import Acting, ask
from penguin_front.app import create_app
from penguin_front.settings import Settings
from test_configuration_save import LAYERS, RENAME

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
    monkeypatch.setattr(configuration, "SAVES_PER_MINUTE", 1)
    app = claude_front(tmp_path, clock, log, PENGUIN_SLICE_URL=standin.url)
    yield app
    shut(app, standin)


def by_claude(app, method, path, body):
    status, _headers, answer = ask(app, FOR_ANNA, method, path, GROUP, body)
    return status, json.loads(answer)


def saving(differences, based_on, save):
    return json.dumps({"differences": differences, "based_on": based_on, "save": save}).encode()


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


def test_saves(app, log):
    page = browser(app, ANNA)
    status, saved = by_claude(app, "PUT", "/api/configuration", saving(RENAME, None, "a" * 20))
    assert status == 200
    again = saving(LAYERS, saved["revision"], "b" * 20)
    assert by_claude(app, "PUT", "/api/configuration", again)[0] == 429
    assert page.put("/api/configuration", data=again, headers=GROUP,
                    content_type="application/json").status_code == 200
    assert [line.get("via") for line in log.events("configuration_edited")] == ["claude", None]
    entries = page.get("/api/configuration/history", headers=GROUP).get_json()["entries"]
    assert {one["entry"][0]: one["by"] for one in entries if one["kind"] == "save"} == {
        "a": {"name": "Person A", "via": "claude"}, "b": {"name": "Person A"}}
    # The file of an entry names who alone: a front server of before reads it back.
    file = page.get(f"/api/configuration/history/{'a' * 20}/file", headers=GROUP).get_json()
    assert file["by"] == {"name": "Person A"}


def test_the_relay_is_told_and_its_history_entry_says_so(tmp_path, clock, log):
    env = environ(tmp_path, PENGUIN_CLAUDE_USERS="everyone", PENGUIN_ENGINE="/usr/bin/node")
    app = create_app(Settings.from_environ(env), clock=clock, log=log, relay_package=relay_fake)
    seen = []
    app.view_functions["printers_list"] = lambda: seen.append(printer.asker()) or {}
    ask(app, FOR_ANNA, "GET", "/api/printers", GROUP)
    browser(app, ANNA).get("/api/printers", headers=GROUP)
    assert [(one.user_key, one.group, one.via) for one in seen] == [
        ("person-a", "group-1", "claude"), ("person-a", "group-1", None)]
    write = relaying.history_writer(context_of(app)["state_bucket"], log)
    line = [{"what": "printer", "how": "renamed", "name": "Shop"}]
    assert write("group-1", {"user_key": "person-a", "name": "Person A", "via": "claude"},
                 "c" * 20, line) is True
    [entry] = [one for one in browser(app, ANNA).get(
        "/api/configuration/history", headers=GROUP).get_json()["entries"]
        if one["entry"] == "c" * 20]
    assert entry["by"] == {"name": "Person A", "via": "claude"}
    assert log.events("configuration_history_failed") == []
