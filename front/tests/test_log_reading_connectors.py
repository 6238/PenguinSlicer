"""The log's report `connectors`: which printer connectors are the Rust one and which the Python
one, by the `runtime` of each one's newest telemetry line."""

import io
import json
from datetime import datetime, timezone

from penguin_front import log_reading
from penguin_front.buckets import FolderBucket

#: Wed 2026-12-23 09:00:00 PT.
NOW = datetime(2026, 12, 23, 17, 0, 0, tzinfo=timezone.utc).timestamp()


class Clock:
    def now(self):
        return NOW


def line(time, connector, runtime, **fields):
    return {"time": f"2026-12-23T{time}Z", "component": "connector", "event": "note",
            "verified": True, "connector": connector, "group": "g1", "runtime": runtime,
            "os": "macOS", "os_version": "15.2", "machine": "arm64", "code_of": "0123456789ab",
            **fields}


def run(folder, *lines):
    if lines:
        FolderBucket(folder, Clock()).put(
            "2026/12/23/165900-0a1b2c3d.jsonl",
            "\n".join(json.dumps(each) for each in lines).encode())
    out = io.StringIO()
    status = log_reading.main(["--folder", str(folder), "--report", "connectors"],
                              environ={}, stdout=out, stderr=io.StringIO(), clock=Clock())
    assert status == 0
    return out.getvalue().splitlines()[1:]


def test_each_printer_connector_is_told_by_its_newest_line(tmp_path):
    assert run(tmp_path / "log",
               line("16:00:00", "c1", "CPython 3.12.3"),
               line("16:20:00", "c1", "Rust 1.92.0", code_of="ba9876543210"),
               line("16:10:00", "c2", "CPython 3.13.1", os="Windows", os_version="",
                    code_of=None),
               # Anyone can send a report with no token.
               line("16:30:00", "c3", "Rust 1.92.0", verified=False),
               {"time": "2026-12-23T16:40:00Z", "component": "front", "event": "start"}) == [
        "c1: Rust, last heard Wed 12-23 08:20:00.000 PT; Rust 1.92.0, code ba9876543210, "
        "on macOS 15.2 arm64; Onshape group g1",
        "c2: Python, last heard Wed 12-23 08:10:00.000 PT; CPython 3.13.1, code not known, "
        "on Windows arm64; Onshape group g1",
        "2 printer connectors: 1 Rust, 1 Python"]


def test_no_printer_connector_is_said(tmp_path):
    assert run(tmp_path / "log") == ["No printer connector in this time."]
