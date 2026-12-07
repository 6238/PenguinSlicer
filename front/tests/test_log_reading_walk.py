"""The command that reads the log bucket leaves the test identity's lines (the walk after each
deploy, walk_identity.py) out of the reports of who uses the service, saying how many, and
still prints them without a report."""

from penguin_front import walk_identity
from test_log_reading import line, run, write

WALK = {"user_key": walk_identity.USER_ID, "group": walk_identity.GROUP_ID}


def folder_with_a_walk(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:59:00Z",
          line("2026-12-06T00:58:10.000Z", "front", "part_uploaded", user_key="u1", group="g1"),
          line("2026-12-06T00:58:20.000Z", "slice", "slice_ended", state="done", **WALK),
          line("2026-12-06T00:58:21.000Z", "front", "error", code="front.not_signed_in",
               **WALK),
          line("2026-12-06T00:58:22.000Z", "front", "slice_ended", state="done",
               group=walk_identity.GROUP_ID),
          line("2026-12-06T00:58:30.000Z", "front", "error", code="front.slice_unknown",
               user_key="u1", group="g1"))
    return folder


def test_the_reports_of_who_uses_the_service_leave_the_test_identity_out(tmp_path):
    folder = folder_with_a_walk(tmp_path)
    for report in ("active", "groups", "hours", "errors"):
        status, out, _err = run(folder, "--report", report)
        assert status == 0
        assert out[1] == "(3 lines of the test identity, the walk after each deploy, left out)"
        assert not any(walk_identity.USER_ID in text or walk_identity.GROUP_ID in text
                       for text in out[2:]), (report, out)
    _status, out, _err = run(folder, "--report", "active")
    assert out[2:] == ["Sat 2026-12-05  1 users, 1 groups", "    users: u1", "    groups: g1"]
    _status, out, _err = run(folder, "--report", "errors")
    assert out[2].startswith("      1  front error front.slice_unknown  1 user  ")


def test_every_line_is_still_printed_without_a_report_and_found_by_user(tmp_path):
    folder = folder_with_a_walk(tmp_path)
    _status, out, _err = run(folder)
    assert len(out) == 5
    _status, out, _err = run(folder, "--user", walk_identity.USER_ID)
    assert len(out) == 2


def test_a_report_with_no_walk_says_nothing_of_it(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:59:00Z",
          line("2026-12-06T00:58:10.000Z", "front", "part_uploaded", user_key="u1", group="g1"))
    _status, out, _err = run(folder, "--report", "active")
    assert not any("test identity" in text for text in out)
