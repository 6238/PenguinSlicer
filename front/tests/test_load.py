"""The once-a-minute line on how full the front server is (README-details.md, "The log" and
"Threads"): the memory it holds, the slice jobs running and waiting, the connections it
holds open and the threads in use."""

from pathlib import Path

from penguin_front import load as loading
from penguin_front.load import Load
from sliced_helpers import (GROUP, USER, Told, app, bucket, client, context, log,  # noqa: F401
                            queued, running)


def test_the_line_counts_the_followings_and_streams_held_and_the_threads_in_use(
        app, standin, log):
    ctx = context(app)
    follower = ctx["follower"]
    standin.add_job("j1", USER, "p", "s", queued("j1"))
    standin.add_job("j2", USER, "p", "s", running("j2", 3))
    for job in ("j1", "j2"):
        follower.follow(USER, job, GROUP)
        told = Told()
        if follower.subscribe(USER, job, told).latest is None:
            told.wait_for(lambda: told.items, f"{job}'s first report")
    streams = [ctx["streams"].open(USER, "j1") for _ in range(3)]
    assert None not in streams
    line = Load(follower=follower, streams=ctx["streams"], threads=100, busy=lambda: 4,
                log=log)
    line.write()
    [written] = log.events("load")
    assert {k: v for k, v in written.items() if k != "memory_bytes"} == {
        "event": "load", "slices_followed": 2, "slices_running": 1, "slices_waiting": 1,
        "streams_open": 3, "connections_open": 5, "threads": 100, "threads_in_use": 6}
    assert isinstance(written["memory_bytes"], int) and written["memory_bytes"] > 0


def test_the_memory_is_the_processs_resident_size(tmp_path):
    status = tmp_path / "status"
    status.write_text("Name:\tpython\nVmHWM:\t  9000 kB\nVmRSS:\t  1234 kB\n")
    assert loading.memory_bytes(status) == 1234 * 1024


def test_a_memory_that_cannot_be_read_is_none(tmp_path):
    assert loading.memory_bytes(tmp_path / "none") is None
    (tmp_path / "status").write_text("Name:\tpython\n")
    assert loading.memory_bytes(tmp_path / "status") is None


def test_the_line_is_written_once_a_minute():
    assert loading.LOAD_LINE_S == 60
    assert Path("/proc/self/status") == loading.STATUS


# The early warning `memory-high` (the Sentry design's details, "Early warnings").

class _Nothing:
    def states(self):
        return []

    def count(self):
        return 0


def _load(tmp_path, log, rss_kb, limit):
    status = tmp_path / "status"
    status.write_text(f"Name:\tpython\nVmRSS:\t  {rss_kb} kB\n")
    memory_max = tmp_path / "memory.max"
    if limit is not None:
        memory_max.write_text(f"{limit}\n")
    return Load(follower=_Nothing(), streams=_Nothing(), threads=8, busy=lambda: 0, log=log,
                status=status, memory_max=memory_max)


def test_the_limit_is_the_cgroups(tmp_path):
    assert loading.MEMORY_MAX == Path("/sys/fs/cgroup/memory.max")
    assert loading.MEMORY_HIGH_SHARE == 0.75
    (tmp_path / "memory.max").write_text("1073741824\n")
    assert loading.memory_limit_bytes(tmp_path / "memory.max") == 1073741824
    (tmp_path / "memory.max").write_text("max\n")
    assert loading.memory_limit_bytes(tmp_path / "memory.max") is None
    assert loading.memory_limit_bytes(tmp_path / "missing") is None
    (tmp_path / "memory.max").write_text("lots\n")
    assert loading.memory_limit_bytes(tmp_path / "memory.max") is None


def test_memory_at_three_quarters_of_the_limit_warns_once_while_it_stands(tmp_path, log):
    line = _load(tmp_path, log, 768, 1024 * 1024)
    line.write()
    assert log.events("early_warning") == [
        {"event": "early_warning", "warning": "memory-high", "subject": "front", "share": 0.75,
         "limit": 1024 * 1024, "memory_bytes": 768 * 1024}]
    line.write()
    assert len(log.events("early_warning")) == 1
    (tmp_path / "status").write_text("Name:\tpython\nVmRSS:\t  700 kB\n")
    line.write()
    (tmp_path / "status").write_text("Name:\tpython\nVmRSS:\t  800 kB\n")
    line.write()
    assert len(log.events("early_warning")) == 2


def test_memory_under_three_quarters_or_with_no_limit_to_read_warns_nothing(tmp_path, log):
    for name in ("under", "none", "max"):
        (tmp_path / name).mkdir()
    _load(tmp_path / "under", log, 767, 1024 * 1024).write()
    _load(tmp_path / "none", log, 10_000, None).write()
    _load(tmp_path / "max", log, 10_000, "max").write()
    assert log.events("early_warning") == []
