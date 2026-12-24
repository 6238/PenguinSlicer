"""The log folder's lines are read in the order they were written, whatever the machine's clock did."""

import json

from joined.servers import in_order_written


def line(event, time):
    return json.dumps({"time": time, "event": event})


def test_a_clock_that_steps_back_changes_no_order():
    kind, units = line("kind", "10.080"), line("units", "10.002")
    message, kept = line("printer_message", "09.000"), line("printer_messages_kept", "09.500")
    files = [f"{kept}\n{message}\n", f"{kind}\n{units}\n"]           # the later file found first
    printed = ["listening", kind, units, kept]
    assert [read["event"] for read in in_order_written(files, printed)] == [
        "kind", "units", "printer_messages_kept", "printer_message"]
