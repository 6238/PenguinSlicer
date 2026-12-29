"""The connector bucket's files, read and written for the deploy command
(penguin_front/connector_bucket.py), against the fake of R2."""

import io
import json

import pytest

from penguin_front import connector_bucket
from r2_fake import FakeR2
from test_connector_versions import CODE, FILES, make_version

BUCKET, KEY, SECRET = "penguinslicer-connector", "made-up-key-id", "made-up-secret-value"
ENVIRON = {"PENGUIN_R2_ENDPOINT": "https://account.r2.example", "PENGUIN_R2_ACCESS_KEY_ID": KEY,
           "PENGUIN_R2_SECRET_ACCESS_KEY": SECRET, "PENGUIN_CONNECTOR_BUCKET": BUCKET}
STORED = [f"versions/{CODE}/{name}" for name in sorted([*FILES, "version.json"])]


@pytest.fixture
def r2(clock):
    return FakeR2(clock, {KEY: SECRET}, buckets=(BUCKET, "penguinslicer-state"))


def run(r2, *argv, environ=ENVIRON):
    out, err = io.StringIO(), io.StringIO()
    status = connector_bucket.main([str(word) for word in argv], environ=environ, stdout=out,
                                   stderr=err, clock=r2.clock, transport=r2.transport())
    assert SECRET not in out.getvalue() + err.getvalue()
    return status, [json.loads(line) for line in out.getvalue().splitlines()], err.getvalue()


def puts(r2):
    return [path.rpartition("/")[2] for method, path, *_ in r2.requests if method == "PUT"]


def test_a_connector_version_is_stored_report_last_listed_and_read_back(r2, tmp_path, clock):
    assert run(r2, "put", CODE, make_version(tmp_path / "given"))[0] == 0
    assert sorted(r2.keys(BUCKET)) == STORED and puts(r2)[-1] == "version.json"
    assert run(r2, "list")[1] == [{"code": CODE, "stored_at": pytest.approx(clock.now(), abs=1),
                                   "whole": True}]
    (tmp_path / "taken").mkdir()
    assert run(r2, "get", CODE, tmp_path / "taken")[0] == 0
    assert {p.name: p.read_bytes() for p in (tmp_path / "taken").iterdir()} == {
        p.name: p.read_bytes() for p in (tmp_path / "given").iterdir() if p.name != "README.md"}


def test_a_stored_connector_version_is_never_written_again(r2, tmp_path):
    run(r2, "put", CODE, make_version(tmp_path / "first"))
    before = len(puts(r2))
    other = make_version(tmp_path / "second", {**FILES, "linux": b"\x7fELF built again"})
    assert run(r2, "put", CODE, other)[0] == 0
    assert len(puts(r2)) == before


def test_half_a_connector_version_counts_as_absent_and_can_be_completed(r2, tmp_path):
    given = make_version(tmp_path / "given")
    run(r2, "put", CODE, given)
    del r2.buckets[BUCKET][f"versions/{CODE}/version.json"]
    assert run(r2, "list")[1][0]["whole"] is False
    (tmp_path / "taken").mkdir()
    assert run(r2, "get", CODE, tmp_path / "taken")[0] == 3
    assert run(r2, "put", CODE, given)[0] == 0
    assert run(r2, "get", CODE, tmp_path / "taken")[0] == 0


def test_a_connector_version_with_a_file_lost_or_changed_is_refused_naming_it(r2, tmp_path):
    run(r2, "put", CODE, make_version(tmp_path / "given"))
    (tmp_path / "taken").mkdir()
    r2.buckets[BUCKET][f"versions/{CODE}/linux"].body = b"\x7fELF other"
    status, _, said = run(r2, "get", CODE, tmp_path / "taken")
    assert status == 1 and "linux is not the file version.json names" in said
    del r2.buckets[BUCKET][f"versions/{CODE}/linux"]
    status, _, said = run(r2, "get", CODE, tmp_path / "taken")
    assert status == 1 and "has lost a file" in said


def test_a_folder_not_holding_the_whole_version_asked_for_is_never_stored(r2, tmp_path):
    given = make_version(tmp_path / "given")
    assert run(r2, "put", "f" * 12, given)[0] == 1
    (given / "mac").write_bytes(b"changed")
    assert run(r2, "put", CODE, given)[0] == 1
    # One with the Mac's program of an earlier code would keep the whole one out for good.
    make_version(given, earlier={"mac": {"code": "f" * 12, "built": "2026-12-20T16:00:00Z"}})
    assert run(r2, "put", CODE, given)[0] == 1
    assert puts(r2) == []


def test_two_deploys_storing_at_the_same_moment_leave_the_first_and_say_so(r2, tmp_path):
    given = make_version(tmp_path / "given")
    r2.conflict_next()
    status, _, said = run(r2, "put", CODE, given)
    assert status == 1 and "at the same moment" in said


def test_deleting_takes_the_report_first_and_leaves_other_names(r2, tmp_path):
    run(r2, "put", CODE, make_version(tmp_path / "given"))
    r2.buckets[BUCKET]["versions/notes.txt"] = r2.buckets[BUCKET][STORED[0]]
    assert run(r2, "delete", CODE)[0] == 0
    deleted = [path.rpartition("/")[2] for method, path, *_ in r2.requests if method == "DELETE"]
    assert deleted[0] == "version.json" and r2.keys(BUCKET) == ["versions/notes.txt"]
    assert run(r2, "list")[1] == []


@pytest.mark.parametrize("argv, environ", [
    (["list"], {**ENVIRON, "PENGUIN_CONNECTOR_BUCKET": "penguinslicer-state"}),
    (["list"], {k: v for k, v in ENVIRON.items() if k != "PENGUIN_R2_ENDPOINT"}),
    (["get", "../state", "x"], ENVIRON), (["get", CODE], ENVIRON), (["empty"], ENVIRON),
    ([], ENVIRON)])
def test_another_bucket_a_setting_missing_and_other_words_are_refused_unasked(r2, argv, environ):
    status, _, said = run(r2, *argv, environ=environ)
    assert status == 2 and said.startswith("connector-bucket: ") and r2.requests == []


def test_r2_failing_is_said(r2):
    r2.fail_next(500)
    assert run(r2, "list")[::2] == (1, "connector-bucket: listing 'versions/': R2 answered 500 "
                                       "InternalError\n")


def test_it_is_a_command_of_the_front_servers(monkeypatch):
    from penguin_front.__main__ import main

    seen = []
    monkeypatch.setattr(connector_bucket, "main", lambda argv, **kwargs: seen.append(argv) or 0)
    assert main(["connector-bucket", "list"], environ={}, stdout=io.StringIO()) == 0
    assert seen == [["list"]]
