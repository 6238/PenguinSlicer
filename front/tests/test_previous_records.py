"""What the previous front server wrote, the new one reads (README-details.md, "The version,
and old and new versions together", its third rule; phase 3's list).

`previous_release/state/` holds one record of each kind the front server writes to the state
bucket, as the release before this one wrote it, and the files beside them. Until a release
has been made there is no release before, so these are what the first release writes
(format 1 of each kind), written by hand to its form. At each release whose writing of a
record changes, the files of the release before are kept here, in place of these, and the
new front server must still read them: so a change that stops the new front server reading
the old records fails here before it reaches the state bucket.

What waits for a second release: records written by the previous release's own code rather
than to its form; the cookie the previous release sealed (the cookie keys are signing in's);
and the relay's records, which printer delivery's store tests hold.
"""

import io
import json
import shutil
from pathlib import Path

import pytest

from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front.app import create_app
from penguin_front.buckets import FolderBucket
from penguin_front.gathering import CURSOR, CURSOR_KIND
from penguin_front.log import Log
from penguin_front.newest import NAME as NEWEST
from penguin_front.records import FORMATS, read_record
from penguin_front.settings import Settings
from sliced_helpers import ENDED, at

KEPT = Path(__file__).resolve().parent / "previous_release" / "state"
#: Each kind of record the front server writes, and the record of it kept.
RECORDS = {"configuration": "config/dev-group.json",
           # A history entry's head, written by hand to the form the first release with the
           # history writes (contracts/wizard-front-server.md, "The history").
           "configuration_history": "config-history/dev-group/k3v9q2m7x1b8n4c6p0wz.json",
           "sliced_file": "sliced/dev-user/3f9a1c2b.json",
           # Written by hand to the form the first release with it writes.
           "last_printer": "last-printer/dev-user.json",
           # Claude's, written by hand to the form of the Claude design's details, "Records".
           "claude_user": "claude/users/dev-user.json",
           "claude_signin": "claude/signins/cc_0000000000000000.json",
           "claude_code": "claude/codes/"
                          "3e2b28222c3a4c517eac90e03cc8ba5e1226a6f56b458460efde0c02c988a14e.json",
           "claude_code_of": "claude/code-of/dev-user.json",
           "claude_plate": "claude/plates/dev-user/p1/plate.json",
           "claude_upload": "claude/uploads/u1.json",
           "claude_address": "claude/addresses/"
                          "9f7161d3b0d31ea65e17e15dec7c07e877bcfe86cf3184c81481a1e84ebad25e.json",
           "claude_following": "claude/followings/f1.json",
           "log_cursor": CURSOR,
           "newest_front_server": NEWEST}
JOB = "3f9a1c2b"


@pytest.fixture
def state(tmp_path):
    shutil.copytree(KEPT, tmp_path / "state")
    return tmp_path / "state"


@pytest.fixture
def app(tmp_path, clock, standin, state):
    log = Log(clock, io.StringIO(), FolderBucket(tmp_path / "log", clock))
    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=log, version="20261127T221405Z-ab12cd3")
    yield app
    shut(app, standin)


def test_a_record_of_every_kind_the_front_server_writes_is_kept():
    assert set(RECORDS) == set(FORMATS)
    for kind, name in RECORDS.items():
        record = json.loads((KEPT / name).read_text())
        assert isinstance(record["format"], int) and 1 <= record["format"] <= FORMATS[kind]


@pytest.mark.parametrize("kind", sorted(RECORDS))
def test_each_kept_record_is_read_as_a_record_of_its_kind(state, clock, kind):
    log = Lines()
    record, _marker = read_record(FolderBucket(state, clock), RECORDS[kind], kind, log)
    assert record["format"] <= FORMATS[kind] and log.lines == []


def test_the_kept_configuration_is_served_as_the_groups(app):
    client = app.test_client()
    sign_in(client)
    answer = client.get("/api/configuration", headers=DEV_GROUP)
    assert answer.status_code == 200 and answer.get_json()["source"] == "group"
    kept = json.loads((KEPT / RECORDS["configuration"]).read_text())
    assert answer.get_json()["configuration"]["printer"] == kept["printer"]


def test_the_kept_sliced_file_is_answered_and_served(app, clock):
    at(clock, ENDED + 60)
    client = app.test_client()
    sign_in(client)
    asked = client.get(f"/api/slices/{JOB}", headers=DEV_GROUP)
    assert asked.status_code == 200 and asked.get_json()["progress"]["state"] == "done"
    details = client.get(f"/api/slices/{JOB}/summary", headers=DEV_GROUP)
    assert details.status_code == 200
    served = client.get(f"/api/slices/{JOB}/file", headers=DEV_GROUP)
    assert served.status_code == 200
    assert served.data == (KEPT / "sliced" / "dev-user" / f"{JOB}.gcode.3mf").read_bytes()


def test_the_kept_cursor_is_where_the_gathering_goes_on_from(app, standin):
    standin.process = json.loads((KEPT / CURSOR).read_text())["process"]
    app.extensions["penguin_front"]["gatherer"].gather_once()
    asked = [r.query for r in standin.requests if r.path == "/log"]
    assert asked[0] == "after=120"
    assert CURSOR_KIND in FORMATS


def test_the_kept_newest_record_is_replaced_by_a_front_server_starting(app):
    newest = app.extensions["penguin_front"]["newest"]
    assert newest.claim()
    assert newest.may_work("gathering") and not newest.stood_down
