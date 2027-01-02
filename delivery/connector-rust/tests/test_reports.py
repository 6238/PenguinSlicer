"""Things told, heard and answered, played to the connector's teller, its reports and its store of the
printer's messages: after each step the requests it sent, byte for byte, and the lines it wrote on the
screen and in the log file are those recorded (recorded.py says how a record is written again)."""

import json
import random
import sys
import unittest
from pathlib import Path

import recorded

EVENTS = Path(__file__).resolve().parents[2] / "relay" / "tests" / "fixtures" / "telemetry" / "events.json"
TOKEN, CODE = "signed-0123456789", "40917253"
CAN = {"X-PenguinSlicer-Abilities": "print_stop,printer_messages"}


# -- what is played ------------------------------------------------------------------------------

def accepted(through, messages=None):
    return ["answers", 200, {"accepted_through": through, "printer_messages_through": messages}, CAN]


def each_event():
    """Each event of the shared table, one request each."""
    rows = json.loads(EVENTS.read_text(encoding="utf-8"))["reports"]
    for number, row in enumerate(rows, 1):
        yield ["note", row["event"], f"line {number}", {**row["fields"], "printer": "p0123456789abcdef"}]
        yield accepted(number)
        yield ["sends"]
        yield ["waits", 10]


TEXTS = [
    "é" * 1200, "x" * 1500, "\U0001f427" * 700, f"the token {TOKEN} and {CODE}.", f"{TOKEN.upper()}!",
    "/home/alex/downloads/a.3mf and /HOME/ALEX/b", r"C:\Users\Alex\x and c:/users/alex/y", 'a "quote" \\ and \t\x7f',
    "two\nlines", "\u2028", "", "<secret>",
]
VALUES = [0, -5, 2.0, 1.23456, 0.0625, 1e16, 1e-9, 12345678901, True, False, None]
MESSAGES = [
    '{"print": {"command": "push_status", "nozzle": 0.6000000238418579, "wifi": "-40dBm"}}',
    '{"print": {"command": "push_status", "nozzle": 0.6000000238418579, "wifi": "-41dBm"}}',
    '{"print": {"command": "push_status", "ams": [{"tray": [[{"n": 1, "t": 1e22}]]}], "é": "\\ud83d\\udc27"}}',
    '{"print": {"command": "push_status", "ams": [{"tray": [[{"n": 2, "t": 1e22}]]}], "é": "\\ud83d\\udc27"}}',
    '{"a": 1, "a": 2, "b": [-0.0, 1E5, 1e-7, 18446744073709551615, -9223372036854775808]}',
    f'{{"{CODE}": ["x{CODE}y", {CODE}, {CODE}.0, {CODE}1]}}', f"not JSON {CODE}", "[1]", '{"a": NaN}',
    '{"a": 1e999}', '{"a":' * 70 + "1" + "}" * 70, '{"info": {"command": "get_version"}}', "{}", " {} ",
    '{"a": "\\u0000\\u007f/\\/"}', json.dumps({"a": "é" * 3000}),
]
LARGE = [json.dumps({"a": "é" * 60_000}), json.dumps({"a": "y" * 250_000})]
FILTERS = [
    None, {"ignored_paths": ["print.wifi", "print.ams[].tray[][].n"], "pass_on_every_s": 60},
    {"ignored_paths": ["a..b"], "pass_on_every_s": 60}, {"ignored_paths": [], "pass_on_every_s": 0},
]


#: The events drawn from: a new one is among `each_event`, and changes no record of the drawn steps.
DRAWN = (
    "connector_started", "connector_stopping", "connector_unpaired", "pairing_offered", "printer_connecting",
    "printer_connected", "printer_connect_failed", "printer_connection_lost", "printer_reconnected",
    "relay_unreachable", "computer_slept", "connector_late", "reports_dropped", "printer_messages_dropped",
    "printer_report_cut", "connection_checked", "job_received", "fetch_done", "fetch_failed", "upload_done",
    "upload_failed", "gate_answered", "start_sent", "first_status_after_start", "job_ended", "print_stop_sent",
    "print_stop_held", "warning_answer_sent", "warning_answer_held", "file_removed", "printer_probe",
    "printer_certificate", "printer_followed", "printer_follow_refused", "connection_change",
    "printer_values_given", "error", "note",
)


def at_random(seed, steps):
    """Anything in any order, the answers too."""
    draw = random.Random(seed)
    names = ["reason", "detail", "delivery", "took_ms", "for_s", "more", "kind", "message", "printer", "count"]
    # What PenguinSlicer has is at most what was noted, which only the reports themselves say. So
    # `accepted_through` is drawn low or past them all.
    through = 0
    for number in range(steps):
        what = draw.choices(["note", "say", "error", "waits", "sends", "answers", "hears", "told", "printer", "sleeps"],
                            [30, 2, 3, 12, 20, 12, 25, 2, 5, 2])[0]
        if what == "note":
            fields = {name: draw.choice(TEXTS + VALUES) for name in draw.sample(names, draw.randint(0, 6))}
            fields = {name: value for name, value in fields.items() if name != "kind"}
            yield [what, draw.choice([*DRAWN, "printer_sleeps", "Not a word"]), draw.choice(TEXTS), fields]
        elif what == "say":
            yield [what, f"line {number} with {CODE}"]
        elif what == "error":
            yield [what, "uploading", draw.choice(TEXTS[4:9])]
        elif what == "waits":
            yield [what, draw.choice([0.5, 1, 10, 61, 300])]
        elif what == "sleeps":
            yield [what, draw.choice([1, 7.5]), draw.choice([0, 31, 3600])]
        elif what == "answers":
            through += draw.randint(0, 12)
            yield draw.choice([
                accepted(through, draw.randint(0, number)), accepted(through), accepted(10**6, 10**6),
                [what, None], [what, 400, {}, CAN], [what, 429, {}, {**CAN, "Retry-After": "42"}],
                [what, 200, {"accepted_through": 0}, {}]])
        elif what == "hears":
            yield [what, draw.choice(MESSAGES), draw.choice(["", "p0123456789abcdef"])]
        elif what == "told":
            yield draw.choice([[what, True, given] for given in FILTERS] * 2 + [[what, False]])
        elif what == "printer":
            yield [what, draw.choice(["attempting", "failed", "connected", "lost"])]
        else:
            yield [what]


def a_long_silence():
    """More reports and messages than are kept, and then an answer."""
    yield ["told", True, None]
    yield ["answers", None]
    for number in range(620):
        yield ["note", "job_received", "", {"delivery": f"j{number}"}]
        if number % 10 == 0:
            yield ["hears", LARGE[number % 20 // 10], ""]
        yield ["waits", 1]
        if number % 7 == 0:
            yield ["sends"]
    yield accepted(300, 0)
    for _ in range(40):
        yield ["waits", 100]
        yield ["sends"]
        yield accepted(10**6, 10**6)
    yield ["answers", 401, {"error": "repair"}, CAN]
    yield ["note", "job_received", "", {}]
    yield ["waits", 100]
    yield ["sends"]
    yield accepted(10**6)
    yield ["sends"]


class Reports(unittest.TestCase):
    def hold(self, name, steps, shown=recorded.short):
        """Hold them, and say how many requests were sent."""
        steps = list(steps)
        said = recorded.said_by(self, "sends-its-reports", steps)
        recorded.hold(self, f"reports/{name}", steps, said, shown)
        return sum(len(one["sent"]) for one in said)

    def test_each_event(self):
        self.assertGreater(self.hold("each-event", each_event(), lambda said: said), 30)

    def test_anything_in_any_order(self):
        for seed in range(3):
            with self.subTest(seed):
                self.assertGreater(self.hold(f"drawn-{seed}", at_random(seed, 800)), 30)

    def test_a_long_silence(self):
        self.assertGreater(self.hold("long-silence", a_long_silence()), 20)


if __name__ == "__main__":
    sys.exit(unittest.main())
