"""Clearing up after Claude, each thing by its own time, on a clock the test moves."""

import pytest

from claude_case import Case, document
from claude_helpers import ANNA, BEN, browser, connect_path, new_code
from claude_standin import SignInNeeded
from penguin_front import claude_files, claude_sweep
from penguin_front.buckets import BucketUnavailable
from penguin_front.every import Every


@pytest.fixture
def case(tmp_path):
    made = Case(tmp_path)
    yield made
    made.close()


def names(case, prefix="claude/"):
    return sorted(entry.name for entry in case.ctx["state_bucket"].list(prefix))


def sweep(case):
    return {what: n for what, n in case.ctx["claude_sweep"].sweep().items() if n}


def test_it_runs_every_ten_minutes_with_the_other_loops(case):
    assert [loop for loop in case.ctx["loops"] if isinstance(loop, Every)
            and loop.name == "claude_sweep"]
    assert claude_sweep.EVERY_S == 600


def test_a_code_goes_once_it_is_past_its_time(case):
    new_code(browser(case.app, ANNA))
    case.clock.advance(14 * 60)
    assert sweep(case) == {}
    case.clock.advance(60)
    assert sweep(case) == {"codes": 2}
    assert names(case) == []


def test_uploads_and_addresses_go_an_hour_later_and_one_nothing_came_to_says_so(case):
    claude = case.connected()
    claude.add_file("a.stl", b"solid")
    lost, _address, _until = case.ctx["claude_files"].make("person-a", "b.stl")
    case.ctx["claude_files"].make_download("person-a", "j1", "group-1")
    case.clock.advance(claude_files.DOWNLOAD_S)
    sweep(case)
    assert len(names(case, claude_files.UPLOADS)) == 3
    case.clock.advance(claude_files.KEPT_S)
    sweep(case)
    assert names(case, claude_files.UPLOADS) == names(case, claude_files.ADDRESSES) == []
    [line] = [line for line in case.log.events("claude_file") if line["what"] == "never_arrived"]
    assert (line["upload"], line["route"]) == (lost, "address")


def test_a_following_goes_after_eight_days(case):
    case.ctx["claude_followings"].begin("person-a", "d1", {})
    case.clock.advance(claude_sweep.FOLLOWING_KEPT_S - 1)
    assert sweep(case) == {}
    case.clock.advance(1)
    assert sweep(case) == {"followings": 1}


def test_connections_go_by_their_state_and_the_record_with_the_last(case):
    anna, ben = case.connected(), case.connected(BEN)
    page = browser(case.app, ANNA)
    # one begun on the connecting page and never exchanged
    answer = page.post(connect_path(), data={"code": new_code(page)}, headers={"Origin": case.base})
    assert answer.status_code == 303
    case.clock.advance(15 * 60)
    assert sweep(case)["connections"] == 1
    # anna's ends when a token of two renewals ago is used once more
    first = anna.tokens
    anna.renew()
    anna.renew()
    anna.tokens = first
    with pytest.raises(SignInNeeded):
        anna.renew()
    case.clock.advance(claude_sweep.ENDED_KEPT_S - 1)
    assert sweep(case) == {}
    case.clock.advance(1)
    assert sweep(case) == {"connections": 1}
    [left] = names(case, claude_sweep.USERS)
    assert left.endswith("person-b.json")
    ben.renew()


def test_plates_unused_for_a_week_and_past_the_twenty_last_used_go_with_their_parts(case):
    plates = case.ctx["claude_plates"]
    for n in range(22):
        plates.save("person-a", f"p{n}", document(f"p{n}"), [("ab" * 32, "mm", b"part")])
        case.clock.advance(3600)
    plates.save("person-b", "q", document("q"))
    plates.open("person-a", "p0")                    # used again
    assert sweep(case) == {"plates": 2}
    assert {p.plate for p in plates.listing("person-a")} == {"p0", *(f"p{n}" for n in range(3, 22))}
    assert len(names(case, "claude/plates/")) == 2 * 20 + 1
    case.clock.advance(claude_sweep.PLATE_UNUSED_S)
    assert sweep(case) == {"plates": 21}
    assert names(case, "claude/plates/") == []


def test_parts_whose_plate_was_never_written_go_after_an_hour(case):
    case.ctx["claude_plates"].save("person-a", "p1", document(), [("ab" * 32, "mm", b"part")])
    case.ctx["state_bucket"].delete("claude/plates/person-a/p1/plate.json")
    assert sweep(case) == {}
    case.clock.advance(claude_sweep.PART_ALONE_S)
    assert sweep(case) == {"plates": 1}


def test_an_older_front_server_sweeps_nothing(case, monkeypatch):
    monkeypatch.setattr(case.ctx["newest"], "may_work", lambda _what: False)
    assert case.ctx["claude_sweep"].sweep() is None


def test_what_cannot_be_cleared_is_said_and_the_rest_is_cleared(case, monkeypatch):
    bucket = case.ctx["state_bucket"]
    case.ctx["claude_followings"].begin("person-a", "d1", {})
    case.ctx["claude_files"].make("person-a", "b.stl")
    case.clock.advance(claude_sweep.FOLLOWING_KEPT_S)
    real = bucket.delete

    def delete(name):
        if name.startswith(claude_files.UPLOADS):
            raise BucketUnavailable("down")
        real(name)

    monkeypatch.setattr(bucket, "delete", delete)
    assert sweep(case) == {"followings": 1, "addresses": 1}
    assert case.last("claude_sweep_failed")["what"] == "uploads"
