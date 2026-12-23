"""The same things told, heard and answered, played to the Python connector's telling, reports and store
of the printer's messages and to the Rust ones: after each step both sent the same request, byte for
byte, and wrote the same lines on the screen and in the log file. Each expected value is the Python
connector's own.

What the Rust connector does on purpose otherwise has tests of its own there, and is not played here:
the forms of a secret that the Python one does not find, a secret in a line, a number too long to be read, and an error's
trace, which is one place in the Rust one."""

import json
import os
import random
import re
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import closing
from pathlib import Path

import connector_python
from programs import EXE, HANG_GUARD_S

EVENTS = Path(__file__).resolve().parents[2] / "relay" / "tests" / "fixtures" / "telemetry" / "events.json"
TOKEN, CODE = "signed-0123456789", "40917253"
CAN = {"X-PenguinSlicer-Abilities": "print_stop,printer_messages"}
STARTS_AT = (1000.0, 1_766_500_000.0)


class PythonReports:
    """The Python connector's parts, put together as its `__main__` does."""

    def __init__(self, folder):
        telemetry, telling, printer_messages, self.client = connector_python.reports()
        from penguin_delivery_connector.log_file import LogFile
        self.now, self.wall = STARTS_AT
        self.answer, self.sent, self.screen = [None], [], []
        config = types.SimpleNamespace(connector_id="d0123456789abcdef", token=TOKEN, access_code=CODE,
                                       printers=[], pairing_code=None)
        relay = self.relay = self.client.RelayClient.__new__(self.client.RelayClient)
        relay.token, relay.relays_abilities = TOKEN, frozenset()
        relay.telemetry = self.telemetry_request
        self.store = printer_messages.PrinterMessages(access_code=CODE, clock=lambda: self.now)
        self.telemetry = telemetry.Telemetry(
            relay, config, clock=lambda: self.now, wall=lambda: self.wall, rand=lambda: 0.0, boot="b71c0e2a",
            platform={"os": "Linux", "os_version": "6.1", "machine": "arm64", "runtime": "one"},
            homes=("/home/alex", r"C:\Users\Alex"), folders=("/home/alex/downloads",),
            printer_messages=self.store)
        self.log_file, self.log = LogFile(folder, wall=lambda: self.wall), Path(folder) / "connector.log"
        self.log.touch()
        self.written = self.log.open(encoding="utf-8", newline="\n")
        self.telling = telling.Telling(self.screen.append, self.log_file, self.telemetry, lambda: self.wall)
        self.watch = self.telemetry.watch = telemetry.RelayWatch(self.telling, lambda: self.now)
        self.printer = telemetry.PrinterWatch(
            telemetry.PrinterTelling(self.telling, "p0123456789abcdef"), lambda: self.now,
            address="192.0.2.5", found_by="typed", name="The H2S")
        self.loop = telemetry.LoopWatch(self.telemetry, lambda: self.now, lambda: self.wall)

    def telemetry_request(self, body, token=None):
        """What `RelayClient.telemetry` makes of the answer set."""
        self.sent.append(json.dumps(body))
        status, *rest = self.answer
        if status is None:
            raise self.client.RelayUnreachable(
                "POST /printer/connector/telemetry failed: PenguinSlicer did not answer in time")
        answer, headers = rest
        self.relay.relays_abilities = frozenset(filter(None, headers.get("X-PenguinSlicer-Abilities", "").split(",")))
        self.relay.printer_messages_through = answer.get("printer_messages_through")
        if status == 200:
            return "accepted", answer["accepted_through"]
        if status == 429:
            return "rate_limited", float(headers["Retry-After"])
        if status == 401:
            return "repair", None
        return "refused", None

    def do(self, what, *given):
        if what == "say":
            self.telling.say(*given)
        elif what == "note":
            kind, text, fields = given
            self.telling.note(kind, text, **fields)
        elif what == "error":
            # The Rust connector's trace is the one place it knows.
            doing, message = given
            self.telling.note("error", f"{doing}: OSError: {message} (a:1)", doing=doing, kind="OSError",
                              message=message.splitlines()[0], where="a:1", trace="a:1",
                              delivery="j8f3a2c1")
        elif what == "waits":
            self.now, self.wall = self.now + given[0], self.wall + given[0]
        elif what == "sleeps":
            look = self.loop.before()
            self.now, self.wall = self.now + given[0], self.wall + given[0] + given[1]
            self.loop.after(look, 1.0, "waiting")
        elif what == "answers":
            self.answer = list(given)
        elif what == "sends":
            self.telemetry.send_due()
        elif what == "hears":
            self.store.arrived(given[0].encode(), self.wall, given[1] or None)
        elif what == "told":
            wrong = self.store.told(given[0], *given[1:])
            if wrong:
                self.telling.note("filter", wrong, wrong=wrong)
        elif what == "printer":
            facts = {"failed": {"reason": "refused", "detail": f"refused with {CODE}", "next_try_s": 2},
                     "connected": {"tls_version": "TLSv1.2"},
                     "lost": {"detail": "the connection to the printer closed", "last_document_age_s": 2}}
            self.printer(given[0], **facts.get(given[0], {}))

    def close(self):
        self.written.close()
        self.log_file.close()

    def all(self):
        new = self.written.read().split("\n")[:-1]
        # The Rust connector takes the secrets out of its lines too, as its own tests show.
        new, screen = ([re.sub(TOKEN, "<secret>", line, flags=re.IGNORECASE).replace(CODE, "[access code]")
                        for line in written] for written in (new, self.screen))
        sent = self.sent[:]
        self.sent.clear()
        self.screen.clear()
        return {"sent": sent, "log": new, "screen": screen}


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


def at_random(seed, steps):
    """Anything in any order, the answers too."""
    draw = random.Random(seed)
    kinds = [row["event"] for row in json.loads(EVENTS.read_text(encoding="utf-8"))["reports"]]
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
            yield [what, draw.choice([*kinds, "printer_sleeps", "Not a word"]), draw.choice(TEXTS), fields]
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


class ReportsAlike(unittest.TestCase):
    maxDiff = 2000

    def alike(self, steps):
        steps = list(steps)
        program = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("sends-its-reports" + EXE)
        ran = subprocess.run([program], input="".join(json.dumps(step) + "\n" for step in steps).encode(),
                             capture_output=True, timeout=HANG_GUARD_S)
        self.assertEqual(ran.returncode, 0, ran.stderr.decode()[-2000:])
        # Not `splitlines`: a line holds what Python takes for a line's end.
        rust = [json.loads(line) for line in ran.stdout.decode().split("\n")[:-1]]
        self.assertEqual(len(rust), len(steps))
        requests = 0
        with tempfile.TemporaryDirectory() as folder, closing(PythonReports(folder)) as python:
            for number, (step, got) in enumerate(zip(steps, rust, strict=True)):
                python.do(*step)
                expected = python.all()
                if step[0] == "sleeps":
                    # The Python connector writes no line of it.
                    got["log"] = []
                where = f"after step {number}, {str(step)[:200]}"
                for name in ("log", "screen"):
                    self.assertEqual(got[name], expected[name], where)
                self.assertEqual(len(got["sent"]), len(expected["sent"]), where)
                for own, other in zip(got["sent"], expected["sent"], strict=True):
                    requests += 1
                    if own != other:
                        at = next((at for at, pair in enumerate(zip(own, other)) if pair[0] != pair[1]), -1)
                        self.fail(f"{where}: Rust …{own[at - 150:at + 150]}\nPython …{other[at - 150:at + 150]}")
        return requests

    def test_each_event(self):
        self.assertGreater(self.alike(each_event()), 30)

    def test_anything_in_any_order(self):
        for seed in range(3):
            with self.subTest(seed):
                self.assertGreater(self.alike(at_random(seed, 800)), 30)

    def test_a_long_silence(self):
        self.assertGreater(self.alike(a_long_silence()), 20)


if __name__ == "__main__":
    sys.exit(unittest.main())
