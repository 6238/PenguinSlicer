"""The log's gathering of the slice service's lines (README-details.md, "The log";
contracts/slice-http-interface.md, "`GET /log?after=<n>`").

The stand-in for the slice service holds the lines a test gives it (`log_line`) and answers
`GET /log` as the contract says. A gathering is run by the test (`gather_once`); the minute's
file is written by the test flushing the log. Nothing waits a number of seconds."""

import io
import json

import pytest

from front_fakes import BACKSTOP_S
from front_helpers import Lines, nobody_listens
from penguin_front import gathering
from penguin_front.buckets import FolderBucket
from penguin_front.gathering import Gatherer
from penguin_front.log import Log
from penguin_front.records import read_record, write_record
from penguin_front.slice_client import SliceClient
from sliced_helpers import Failing, write_submitted

USER, OTHER = "dev-user", "another-user"


class Followed:
    """The following, as the gathering asks it: the group noted beside each slice job it
    follows."""

    def __init__(self, groups=None):
        self.groups = groups or {}

    def group_of(self, user_key, job):
        if (user_key, job) in self.groups:
            return True, self.groups[(user_key, job)]
        return False, None


class Kept(Log):
    """The log, as built, on a folder; `gathered` is every line kept from another
    component, as written."""

    def __init__(self, clock, root):
        self.out = io.StringIO()
        super().__init__(clock, self.out, FolderBucket(root, clock))
        self.gathered = []

    def gather(self, lines):
        self.gathered.extend(json.loads(json.dumps(line)) for line in lines)
        super().gather(lines)

    def own(self, event):
        return [json.loads(text) for text in self.out.getvalue().splitlines()
                if json.loads(text)["event"] == event]


@pytest.fixture
def state(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


@pytest.fixture
def log(tmp_path, clock):
    return Kept(clock, tmp_path / "log")


@pytest.fixture
def client(standin):
    client = SliceClient(standin.url)
    yield client
    client.close()


def gatherer(clock, client, state, log, followed=None):
    return Gatherer(clock=clock, slice_client=client, bucket=state,
                    follower=followed or Followed(), log=log)


def asked(standin):
    return [r.query for r in standin.requests if r.path == "/log"]


def test_the_lines_are_fetched_in_order_with_the_last_number_passed_back_none_twice(
        clock, client, state, log, standin):
    for n in range(3):
        standin.log_line("slice_job", state="queued", job=f"j{n}", user_key=USER)
    found = gatherer(clock, client, state, log)
    found.gather_once()
    standin.log_line("slice_job", state="running", job="j0", user_key=USER)
    found.gather_once()
    found.gather_once()
    assert asked(standin) == ["after=0", "after=3", "after=4"]
    assert [line["n"] for line in log.gathered] == [1, 2, 3, 4]
    assert all(line["component"] == "slice" for line in log.gathered)


def test_the_lines_gain_the_group_of_their_slice_job(clock, client, state, log, standin):
    write_submitted(state, "jrec", "2026-11-27T22:00:00Z", group="group-of-rec")
    write_submitted(state, "jrec", "2026-11-27T22:00:00Z", user=OTHER, group="other-group")
    followed = Followed({(USER, "jfol"): "group-of-fol"})
    standin.log_line("slice_job", state="queued", job="jrec", user_key=USER)
    standin.log_line("slice_job", state="queued", job="jfol", user_key=USER)
    standin.log_line("slice_job", state="queued", job="jrec", user_key=OTHER)
    standin.log_line("slice_job", state="queued", job="jnone", user_key=USER)
    standin.log_line("part_stored", user_key=USER, sha256="9f2c")
    standin.log_line("start", version="x", group="a group the slice service wrote")
    standin.log_line("slice_job", job="j/../../x", user_key=USER)
    standin.log_line("slice_job", job="jrec", user_key="a/b")
    standin.log_line("slice_job", job="jrec", user_key="u\udc80")  # no name can hold it
    gatherer(clock, client, state, log, followed).gather_once()
    groups = [line.get("group") for line in log.gathered]
    assert groups == ["group-of-rec", "group-of-fol", "other-group", None, None, None, None,
                      None, None]
    assert "group" not in log.gathered[5]


def test_a_group_found_once_is_not_read_again(clock, client, state, log, standin):
    write_submitted(state, "jrec", "2026-11-27T22:00:00Z", group="group-of-rec")
    found = gatherer(clock, client, state, log)
    standin.log_line("slice_job", state="queued", job="jrec", user_key=USER)
    found.gather_once()
    state.refuse_reads = True  # the cursor is read once, and the group is remembered
    standin.log_line("slice_job", state="running", job="jrec", user_key=USER)
    found.gather_once()
    assert [line["group"] for line in log.gathered] == ["group-of-rec"] * 2


def test_a_record_that_cannot_be_read_leaves_the_line_without_a_group(clock, client, state,
                                                                       log, standin):
    write_submitted(state, "jrec", "2026-11-27T22:00:00Z", group="group-of-rec")
    found = gatherer(clock, client, state, log)
    found.gather_once()  # the cursor read while the state bucket answers
    state.refuse_reads = True
    standin.log_line("slice_job", state="queued", job="jrec", user_key=USER)
    found.gather_once()
    state.refuse_reads = False
    standin.log_line("slice_job", state="running", job="jrec", user_key=USER)
    found.gather_once()
    assert [line.get("group") for line in log.gathered] == [None, "group-of-rec"]


def test_an_answer_with_more_is_followed_at_once(clock, client, state, log, standin):
    standin.log_page = 2
    for n in range(5):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0", "after=2", "after=4"]
    assert [line["n"] for line in log.gathered] == [1, 2, 3, 4, 5]


def test_a_changed_process_starts_again_from_zero(clock, client, state, log, standin):
    for n in range(3):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    found = gatherer(clock, client, state, log)
    found.gather_once()
    first = standin.process
    standin.restart()
    standin.log_line("start", version="new")
    standin.log_line("slice_job", job="jnew", user_key=USER)
    found.gather_once()
    assert asked(standin) == ["after=0", "after=3", "after=0"]
    assert [line["event"] for line in log.gathered] == ["slice_job"] * 3 + \
        ["start", "slice_job"]
    [changed] = log.own("slice_log_process_changed")
    assert (changed["previous"], changed["process"], changed["after"]) == \
        (first, standin.process, 3)


def test_a_changed_process_before_any_line_takes_the_answer_as_it_is(clock, client, state,
                                                                     log, standin):
    found = gatherer(clock, client, state, log)
    found.gather_once()
    standin.restart()
    standin.log_line("start", version="new")
    found.gather_once()
    assert asked(standin) == ["after=0", "after=0"]
    assert [line["n"] for line in log.gathered] == [1]
    assert log.own("slice_log_process_changed")[0]["after"] == 0


class TwoProcesses:
    """The slice service as seen across a deploy, through the client: each answer of
    `GET /log` comes from the process the test names next (`answer_from`), the old one on a
    connection still open, the new one by the name. Each process holds its own lines."""

    def __init__(self):
        self.lines = {"old": [], "new": []}
        self.next = []
        self.asked = []

    def add(self, process, count):
        held = self.lines[process]
        base = len(held)
        held.extend([{"n": base + k + 1, "event": "slice_job", "job": f"{process}{base + k}"}
                     for k in range(count)])

    def send(self, method, path, *, again, params=None, **_kwargs):
        from penguin_front.slice_client import Raw
        process = self.next.pop(0)
        after = int(params["after"])
        self.asked.append((process, after))
        lines = [line for line in self.lines[process] if line["n"] > after]
        body = json.dumps({"process": process, "lines": lines, "dropped": 0, "more": False,
                           "stopping": False}).encode()
        return Raw(200, {}, body)


def test_a_process_met_before_goes_on_from_where_its_gathering_stopped(clock, state, log):
    """At a deploy the gathering can reach the old slice service process and the new one in
    turn (spec review S1d): each is followed from its own last line, never from 0 again."""
    service = TwoProcesses()
    found = gatherer(clock, service, state, log)
    service.add("old", 3)
    service.next = ["old"]
    found.gather_once()                       # old: 1 to 3
    service.add("new", 2)
    service.next = ["new", "new"]
    found.gather_once()                       # new, not met: asked again from 0
    service.add("old", 1)
    service.next = ["old", "old"]
    found.gather_once()                       # old again: from 3, not 0
    service.add("new", 1)
    service.next = ["new", "new"]
    found.gather_once()                       # new again: from 2
    assert service.asked == [("old", 0), ("new", 3), ("new", 0), ("old", 2), ("old", 3),
                             ("new", 4), ("new", 2)]
    assert [line["job"] for line in log.gathered] == ["old0", "old1", "old2", "new0", "new1",
                                                      "old3", "new2"]
    assert [(c["previous"], c["process"], c["goes_on_from"])
            for c in log.own("slice_log_process_changed")] == \
        [("old", "new", 0), ("new", "old", 3), ("old", "new", 2)]


def test_the_processes_met_are_bounded_the_oldest_forgotten(clock, state, log):
    service = TwoProcesses()
    found = gatherer(clock, service, state, log)
    service.lines = {f"p{k}": [] for k in range(gathering.PROCESSES_KEPT + 2)}
    for name in service.lines:
        service.next = [name]
        found.gather_once()
    assert len(found._met) == gathering.PROCESSES_KEPT
    assert "p0" not in found._met and "p1" in found._met


def test_a_slice_job_with_no_record_is_looked_for_once_in_a_gathering(clock, client, log,
                                                                      standin, tmp_path):
    class Counting(Failing):
        def __init__(self, root, clock):
            super().__init__(root, clock)
            self.opened = []

        def open(self, name):
            self.opened.append(name)
            return super().open(name)

    state = Counting(tmp_path / "counted", clock)
    for state_name in ("queued", "running", "done"):
        standin.log_line("slice_job", state=state_name, job="jnone", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    assert [line.get("group") for line in log.gathered] == [None] * 3
    assert state.opened.count("sliced/dev-user/jnone.json") == 1


def test_the_groups_remembered_are_bounded_the_oldest_forgotten(clock, client, state, log,
                                                                 standin, monkeypatch):
    monkeypatch.setattr(gathering, "GROUPS_KEPT", 1)
    write_submitted(state, "ja", "2026-11-27T22:00:00Z", group="group-a")
    write_submitted(state, "jb", "2026-11-27T22:00:00Z", group="group-b")
    found = gatherer(clock, client, state, log)
    standin.log_line("slice_job", job="ja", user_key=USER)
    standin.log_line("slice_job", job="jb", user_key=USER)
    found.gather_once()
    assert list(found._groups) == [(USER, "jb")]


def test_a_dropped_count_is_written_as_a_line(clock, client, state, log, standin):
    standin.log_capacity = 2
    for n in range(5):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    [dropped] = log.own("slice_log_lines_dropped")
    assert (dropped["dropped"], dropped["after"], dropped["process"]) == \
        (3, 0, standin.process)
    assert [line["n"] for line in log.gathered] == [4, 5]


def test_a_restarted_front_server_goes_on_from_where_the_last_one_stopped(
        clock, client, state, log, standin):
    for n in range(3):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    standin.log_line("slice_job", job="j3", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0", "after=3"]
    assert [line["n"] for line in log.gathered] == [1, 2, 3, 4]
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert record == {"format": 1, "process": standin.process, "after": 4}


def test_the_first_gathering_that_reaches_the_log_after_a_start_says_where_it_went_on_from(
        clock, state, log, standin):
    # One line for each start, not for each minute: where the gathering went on from, which
    # is also what tells a watcher that the front server has asked the slice service.
    for n in range(3):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    gatherer(clock, SliceClient(standin.url), state, log).gather_once()
    standin.log_line("slice_job", job="j3", user_key=USER)
    found = gatherer(clock, SliceClient(nobody_listens()), state, log)
    found.gather_once()
    found._slice = SliceClient(standin.url)
    found.gather_once()
    standin.log_line("slice_job", job="j4", user_key=USER)
    found.gather_once()
    resumed = log.own("slice_log_resumed")
    assert [(line["process"], line["after"], line["lines"]) for line in resumed] == \
        [(standin.process, 0, 3), (standin.process, 3, 1)]


def test_a_restarted_front_server_beside_a_new_slice_service_starts_from_zero(
        clock, client, state, log, standin):
    standin.log_line("slice_job", job="j0", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    standin.restart()
    standin.log_line("start", version="new")
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0", "after=1", "after=0"]
    assert [line["event"] for line in log.gathered] == ["slice_job", "start"]


@pytest.mark.parametrize("cursor", [
    {"process": 7, "after": 1}, {"process": "p1", "after": -1}, {"process": "p1"},
    {"process": "p1", "after": True},
])
def test_a_cursor_of_another_form_is_taken_as_none(clock, client, state, log, standin,
                                                   cursor):
    write_record(state, gathering.CURSOR, gathering.CURSOR_KIND, cursor)
    standin.log_line("slice_job", job="j0", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0"]


def test_a_cursor_of_a_newer_format_is_taken_as_none(clock, client, state, log, standin):
    state.put(gathering.CURSOR, json.dumps({"format": 99, "process": standin.process,
                                            "after": 1}).encode())
    standin.log_line("slice_job", job="j0", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0"] and len(log.gathered) == 1


def test_a_cursor_that_cannot_be_read_waits_for_the_next_minute(clock, client, state, log,
                                                                standin):
    standin.log_line("slice_job", job="j0", user_key=USER)
    found = gatherer(clock, client, state, log)
    state.refuse_reads = True
    found.gather_once()
    assert asked(standin) == []
    assert log.own("slice_log_cursor_unreadable")
    state.refuse_reads = False
    found.gather_once()
    assert asked(standin) == ["after=0"]


def test_a_cursor_that_cannot_be_written_is_kept_in_memory(clock, client, state, log,
                                                          standin):
    standin.log_line("slice_job", job="j0", user_key=USER)
    found = gatherer(clock, client, state, log)
    state.refuse_writes = True
    found.gather_once()
    standin.log_line("slice_job", job="j1", user_key=USER)
    found.gather_once()
    assert asked(standin) == ["after=0", "after=1"]
    assert len(log.own("slice_log_cursor_unwritten")) == 2
    # Not refused by another front server: the lines are kept, the position in memory.
    assert [line["n"] for line in log.gathered] == [1, 2]
    state.refuse_writes = False
    found.gather_once()
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert record["after"] == 2


def test_nothing_new_writes_no_cursor_again(clock, client, state, log, standin):
    standin.log_line("slice_job", job="j0", user_key=USER)
    found = gatherer(clock, client, state, log)
    found.gather_once()
    state.refuse_writes = True
    found.gather_once()
    assert not log.own("slice_log_cursor_unwritten")


def test_a_slice_service_that_does_not_answer_is_said_once_until_it_answers(
        clock, state, log, standin):
    client = SliceClient(nobody_listens())
    found = gatherer(clock, client, state, log)
    found.gather_once()
    found.gather_once()
    assert len(log.own("slice_log_unavailable")) == 1
    client.close()
    client = SliceClient(standin.url)
    found._slice = client
    found.gather_once()
    found._slice = SliceClient(nobody_listens())
    found.gather_once()
    assert len(log.own("slice_log_unavailable")) == 2
    client.close()


@pytest.mark.parametrize("status, body, why", [
    (404, {"code": "slice.bad_request"}, "answered 404"),
    (200, {"process": "", "lines": [], "dropped": 0, "more": False}, "not the log"),
    (200, {"process": "p1", "lines": {}, "dropped": 0, "more": False}, "not the log"),
    (200, {"process": "p1", "lines": [], "dropped": -1, "more": False}, "not the log"),
    (200, {"process": "p1", "lines": [], "dropped": True, "more": False}, "not the log"),
    (200, {"process": "p1", "lines": [], "dropped": 0, "more": 1}, "not the log"),
    (200, ["not an object"], "not the log"),
])
def test_an_answer_that_is_not_the_log_is_said_and_gathers_nothing(clock, client, state,
                                                                    log, standin, status,
                                                                    body, why):
    standin.answer_next("GET", "/log", status, body)
    gatherer(clock, client, state, log).gather_once()
    [line] = log.own("slice_log_unavailable")
    assert why in line["why"]
    assert log.gathered == []


def test_lines_of_another_form_are_dropped_and_counted(clock, client, state, log, standin):
    lines = [{"n": 1, "event": "a", "component": "slice"}, "not an object",
             {"event": "no number"}, {"n": True, "event": "b"}, {"n": 1, "event": "again"},
             {"n": 2, "event": "c", "component": "slice"}]
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": lines, "dropped": 0,
                                             "more": False})
    gatherer(clock, client, state, log).gather_once()
    assert [line["event"] for line in log.gathered] == ["a", "c"]
    [line] = log.own("slice_log_lines_unreadable")
    assert (line["count"], line["process"]) == (4, "p1")


def test_a_number_past_what_the_answer_can_hold_is_dropped_and_the_cursor_kept(
        clock, client, state, log, standin):
    # After 0 with 1 dropped and three lines, the highest number the answer can carry is 4.
    lines = [{"n": 10**30, "event": "absurd", "component": "slice"},
             {"n": 3, "event": "c", "component": "slice"},
             {"n": 5, "event": "past", "component": "slice"}]
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": lines, "dropped": 1,
                                             "more": False})
    found = gatherer(clock, client, state, log)
    found.gather_once()
    assert [line["event"] for line in log.gathered] == ["c"]
    assert log.own("slice_log_lines_unreadable")[0]["count"] == 2
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert record["after"] == 3


def test_a_gathered_line_is_the_slice_services_whatever_component_it_names(
        clock, client, state, log, standin):
    lines = [{"n": 1, "event": "a", "component": "front"}, {"n": 2, "event": "b"}]
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": lines, "dropped": 0,
                                             "more": False})
    gatherer(clock, client, state, log).gather_once()
    assert [line["component"] for line in log.gathered] == ["slice", "slice"]


def test_a_gathering_that_breaks_off_still_saves_where_it_stopped(clock, client, state,
                                                                 tmp_path, standin):
    class Breaking(Followed):
        def __init__(self):
            super().__init__()
            self.asked = 0

        def group_of(self, user_key, job):
            self.asked += 1
            if self.asked == 3:
                raise RuntimeError("the second page's first line could not be placed")
            return super().group_of(user_key, job)

    log = Kept(clock, tmp_path / "broken-log")
    standin.log_page = 2
    for n in range(5):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    with pytest.raises(RuntimeError):
        gatherer(clock, client, state, log, Breaking()).gather_once()
    # A front server started later does not gather the first page again, and its lines reach
    # the log once their position is written.
    record, _ = read_record(state, gathering.CURSOR, gathering.CURSOR_KIND, Lines())
    assert record["after"] == 2
    assert [line["n"] for line in log.gathered] == [1, 2]


def test_an_answer_saying_more_with_no_lines_ends_the_gathering(clock, client, state, log,
                                                                standin):
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": [], "dropped": 0,
                                             "more": True})
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0"]


def test_an_answer_saying_more_whose_lines_are_all_unreadable_ends_the_gathering(
        clock, client, state, log, standin):
    # Asked again with the same `after`, it would answer the same: one line, not a hundred.
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": ["x", {"n": "y"}],
                                             "dropped": 0, "more": True})
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0"]
    assert len(log.own("slice_log_lines_unreadable")) == 1


def test_one_gathering_asks_at_most_its_bound(clock, client, state, log, standin,
                                              monkeypatch):
    monkeypatch.setattr(gathering, "MAX_ASKS", 3)
    standin.log_page = 1
    for n in range(5):
        standin.log_line("slice_job", job=f"j{n}", user_key=USER)
    found = gatherer(clock, client, state, log)
    found.gather_once()
    assert asked(standin) == ["after=0", "after=1", "after=2"]
    found.gather_once()
    assert [line["n"] for line in log.gathered] == [1, 2, 3, 4, 5]


def test_a_minutes_lines_of_every_component_are_one_file_and_none_is_printed_again(
        tmp_path, clock, client, state, log, standin):
    write_submitted(state, "jrec", "2026-11-27T22:00:00Z", group="group-of-rec")
    standin.log_line("slice_job", state="queued", job="jrec", user_key=USER)
    log.write("sign_in", user_key=USER)
    log.write_as("wizard", "failure_report", user_key=USER)
    gatherer(clock, client, state, log).gather_once()
    name = log.flush()
    [path] = list((tmp_path / "log").rglob("*.jsonl"))
    assert str(path.relative_to(tmp_path / "log")) == name
    written = [json.loads(text) for text in path.read_text().splitlines()]
    # The gathered line is kept once its position is written, after the gathering's own line.
    assert [(line["component"], line["event"]) for line in written] == [
        ("front", "sign_in"), ("wizard", "failure_report"), ("front", "slice_log_resumed"),
        ("slice", "slice_job")]
    assert written[3]["group"] == "group-of-rec"
    assert '"slice_job"' not in log.out.getvalue()


def test_the_lines_are_gathered_every_5_seconds():
    assert gathering.LOG_GATHER_S == 5


# A stopping slice service (contracts/slice-http-interface.md, "Gathered before it exits").

def test_an_answer_saying_stopping_with_lines_is_followed_at_once_by_its_receipt(
        clock, client, state, log, standin):
    standin.log_line("slice_job", state="done", job="j1", user_key=USER)
    standin.ask_to_stop()
    gatherer(clock, client, state, log).gather_once()
    # The second asking passes back the last line received: the receipt.
    assert asked(standin) == ["after=0", "after=2"]
    assert [line["n"] for line in log.gathered] == [1, 2]


def test_a_stopping_slice_service_exits_on_the_receipt_with_every_line_gathered(
        clock, client, state, log, standin):
    found = gatherer(clock, client, state, log)
    found.gather_once()
    standin.log_line("slice_job", state="done", job="j1", user_key=USER)
    standin.ask_to_stop()
    standin.drained()
    found.gather_once()
    standin.changes.wait_for(lambda: standin.exited, "the slice service exiting")
    assert standin.exit_reason == "receipt"
    assert [line["event"] for line in log.gathered] == [
        "slice_job", "slice_service_stopping", "slice_service_stopped"]
    assert asked(standin) == ["after=0", "after=0", "after=3"]


def test_an_answer_saying_stopping_with_no_line_is_not_asked_again(clock, client, state, log,
                                                                  standin):
    standin.ask_to_stop()
    found = gatherer(clock, client, state, log)
    found.gather_once()
    found.gather_once()
    assert asked(standin) == ["after=0", "after=1", "after=1"]


def test_an_answer_of_the_previous_version_without_stopping_is_read_as_before(
        clock, client, state, log, standin):
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": [
        {"n": 1, "time": "2026-11-27T22:14:05.000Z", "component": "slice", "event": "e"}],
        "dropped": 0, "more": False})
    gatherer(clock, client, state, log).gather_once()
    assert asked(standin) == ["after=0"] and [line["n"] for line in log.gathered] == [1]


def test_an_answer_whose_stopping_is_not_a_boolean_is_not_the_log(clock, client, state, log,
                                                                  standin):
    standin.answer_next("GET", "/log", 200, {"process": "p1", "lines": [], "dropped": 0,
                                             "more": False, "stopping": "yes"})
    gatherer(clock, client, state, log).gather_once()
    [line] = log.own("slice_log_unavailable")
    assert "not the log" in line["why"]


def test_at_a_deploy_the_loop_gathers_every_line_before_the_slice_service_exits(
        clock, client, state, log, standin):
    # The loop on the clock: a slice service drained between two gatherings is gathered at
    # the next, five seconds on at most, and exits on its receipt, inside its ten seconds.
    found = gatherer(clock, client, state, log)
    found.start()
    try:
        found.loop.wait_for_runs(1)
        standin.log_line("slice_job", state="done", job="j1", user_key=USER)
        standin.ask_to_stop()
        standin.drained()
        clock.wait_for_sleepers(2)   # the loop and the slice service's bound
        clock.advance(gathering.LOG_GATHER_S)
        standin.changes.wait_for(lambda: standin.exited, "the slice service exiting")
    finally:
        found.stop()
    assert standin.exit_reason == "receipt"
    assert [line["event"] for line in log.gathered][-1] == "slice_service_stopped"


def test_a_slice_service_nobody_gathers_exits_at_its_bound_of_ten_seconds(clock, standin):
    standin.ask_to_stop()
    standin.drained()
    clock.wait_for_sleepers(1)
    clock.advance(10)
    standin.changes.wait_for(lambda: standin.exited, "the slice service exiting")
    assert standin.exit_reason == "bound"


def test_the_loop_gathers_every_5_seconds_on_the_clock(clock, client, state, log, standin):
    found = gatherer(clock, client, state, log)
    found.start()
    try:
        found.loop.wait_for_runs(1)
        standin.log_line("slice_job", job="j0", user_key=USER)
        clock.wait_for_sleepers(1)
        clock.advance(gathering.LOG_GATHER_S)
        found.loop.wait_for_runs(2, BACKSTOP_S)
    finally:
        found.stop()
    assert asked(standin) == ["after=0", "after=0"]
    assert [line["n"] for line in log.gathered] == [1]


def test_the_following_tells_the_group_noted_beside_a_slice_job(tmp_path, clock, standin):
    from front_helpers import shut
    from sliced_helpers import queued

    from penguin_front.app import create_app
    from penguin_front.settings import Settings
    from front_helpers import environ

    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url)),
                     clock=clock, log=Lines())
    try:
        follower = app.extensions["penguin_front"]["follower"]
        standin.add_job("j1", USER, "p", "s", queued("j1"))
        follower.follow(USER, "j1", "dev-group")
        assert follower.group_of(USER, "j1") == (True, "dev-group")
        assert follower.group_of(OTHER, "j1") == (False, None)
        assert follower.group_of(USER, "j2") == (False, None)
        assert isinstance(app.extensions["penguin_front"]["gatherer"], Gatherer)
        assert app.extensions["penguin_front"]["gatherer"].loop.seconds == gathering.LOG_GATHER_S
    finally:
        shut(app, standin)


def test_the_loop_gathers_at_the_setting_penguin_log_gather_s(tmp_path, clock, standin):
    from front_helpers import environ, shut

    from penguin_front.app import create_app
    from penguin_front.settings import Settings

    app = create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url,
                                                   PENGUIN_LOG_GATHER_S="0.05")),
                     clock=clock, log=Lines())
    try:
        found = app.extensions["penguin_front"]["gatherer"]
        assert found.loop.seconds == 0.05
        found.start()
        found.loop.wait_for_runs(1)
        clock.wait_for_sleepers(1)
        clock.advance(0.05)
        found.loop.wait_for_runs(2, BACKSTOP_S)
        found.stop()
    finally:
        shut(app, standin)
