"""Every scenario of the simulated printer, and messages no scenario has, played to the Python
connector's `PrinterLink` and to the Rust one: after each step both give the same picture, the same
replies, the same notes and the same report to pass on, whole and in its order, compared by a digest of
each of its parts. The Python one runs over a library that only merges messages, as bambulabs_api does.
Each expected value is the Python connector's own, so this holds the two together where a list of
examples would not."""

import json
import os
import subprocess
import sys
import types
import unittest
from hashlib import sha256
from pathlib import Path

import connector_python
from programs import EXE, HANG_GUARD_S

DELIVERY = Path(__file__).resolve().parents[2]
SCENARIOS = DELIVERY / "simulator" / "scenarios"
NAME = "sample_part-j8f3a2c1.gcode.3mf"
SERIAL, ACCESS_CODE = "MADEUPSERIAL001", "12345678"
FIRST_SEQUENCE = 100_000_000
H2S = {"standing": "seen", "start_address": "store", "upload_folder": "",
       "whole_report_every_s": 3, "reports": "whole"}
P1 = {"standing": "believed", "start_address": "sdcard", "upload_folder": "sdcard/",
      "whole_report_every_s": 300, "reports": "changes"}


# -- the scenarios as messages -------------------------------------------------------------------

def scenario(name):
    given = json.loads((SCENARIOS / f"{name}.json").read_text(encoding="utf-8"))
    return {**scenario(given["base"]), **given} if given.get("base") else given


#: What the simulated printer writes in place of these.
NAMES = {"{serial}": SERIAL, "{subtask}": NAME.removesuffix(".gcode.3mf"), "{file}": NAME,
         "{other}": "someone_elses_part"}


def steps_of(given):
    """The scenario as a printer plays it: its state, a start, its print, a loss in the middle, a
    stop and a warning answer with a reply to each."""
    def says(message):
        text = json.dumps(message)
        for name, value in NAMES.items():
            text = text.replace(name, value)
        return ["says", text]

    def status(change, whole):
        held.update(change)
        if given.get("reports") == "changes" and not whole:
            return says({"print": {**change, "command": "push_status", "msg": 1}})
        return says({"print": {**held, "command": "push_status", "msg": 0}})

    held = {}
    changes = given.get("reports") == "changes"
    yield ["connect"]
    yield ["connected"]
    yield ["family", P1 if changes else H2S]
    model = given.get("model_answer", "Bambu Lab H2S")
    yield says({"info": {"command": "get_version", "module": [{"name": "ota", "product_name": model}]}})
    yield status(given["idle"], whole=True)
    for entry in given.get("messages_before_start", []):
        yield says(entry["message"])
    yield ["start", NAME]
    after = [says(entry["message"]) for entry in given.get("messages_after_start", [])]
    after += [status(change, whole=False) for change in given.get("print", [])]
    middle = len(after) // 2
    yield from after[:middle]
    yield ["waits", 7.5]
    yield ["lost"]
    yield ["waits", 20]
    yield ["connected"]
    yield from after[middle:]
    yield ["stop"]
    yield says({"print": {"command": "stop", "result": "SUCCESS", "sequence_id": "285"}})
    for entry in given.get("stopped", []):
        yield says(entry["message"])
    yield ["answer"]
    yield says({"print": {"command": "ignore", "result": "FAIL", "err": "1", "reason": ACCESS_CODE}})
    yield ["disconnect"]


#: What a printer has not been seen to send, and each connector must read as the other does.
ODD = [
    ["connected"], ["connect"], ["family", None], ["connected"],
    *(["says", text] for text in (
        "", "not JSON", "[1]", '"print"', "null", '{"print": 5}', '{"print": null}', "{}",
        '{"print": {}}', '{"print": {"mc_percent": 5}}', '{"system": {"a": 1}, "print": {"layer_num": "7"}}',
        '{"system": 1, "print": {"layer_num": 8}}', '{"print": {"layer_num": 9}, "system": 1}',
        '{"print": {"gcode_state": "RUNNING", "mc_percent": "41", "stg_cur": 4.9}}',
        '{"print": {"gcode_state": "running", "mc_percent": true, "stg_cur": " 7 "}}',
        '{"print": {"gcode_state": "O\'K \\n \\\\ \\u0001", "mc_percent": "4.5"}}',
        '{"print": {"gcode_state": "' + "x" * 60 + '", "stg_cur": [1]}}',
        '{"print": {"gcode_state": 0, "subtask_name": 0, "gcode_file": 12}}',
        '{"print": {"gcode_state": false, "subtask_name": true}}',
        '{"print": {"gcode_state": "", "msg": 1}}',
        '{"print": {"gcode_state": "IDLE", "msg": 7, "layer_num": null}}',
        '{"print": {"gcode_state": "PAUSE", "command": "stop", "err": "x"}}',
        '{"print": {"command": "push_status", "msg": 0}}',
        '{"print": {"subtask_name": "\\u00e9\\ud83d\\udc27", "gcode_state": "FINISH"}}',
        '{"print": {"gcode_state": "IDLE", "net": "' + "y" * 60_000 + '", "hms": []}}',
        '{"info": {"command": "get_version", "module": [{"name": "ota", "product_name": " bambulab  P1S "}]}}',
        '{"info": {"command": "get_version", "module": 5}}',
        '{"info": {"command": "get_version", "module": [5, {"name": "ota", "product_name": 5}]}}')),
    ["family", P1], ["family", {"whole_report_every_s": True, "standing": 5}], ["family", {}],
    ["waits", 400], ["disconnect"], ["connect"], ["connected"], ["waits", 1],
]


# -- the Python connector ------------------------------------------------------------------------

class PythonLink:
    """The Python connector's link over a printer library that is fed here."""

    def __init__(self, module):
        self.now, self.asks, self.notes, self.client = 1000.0, 0, [], None
        self.link = module.PrinterLink(
            "192.0.2.5", SERIAL, ACCESS_CODE, printer_factory=lambda *_args: self.library(),
            clock=lambda: self.now, wall_clock=lambda: 0.0)
        self.link._sequence = FIRST_SEQUENCE
        self.link.on_note = lambda kind, text, **fields: self.notes.append([kind, text, fields])
        self.link.on_report_cut = lambda size: self.link._note(
            "printer_report_cut", f"the printer's report is {size} bytes, past the 49152 passed "
            "whole; only the keys of the contract's keep list go to the server", bytes=size)

    def library(self):
        client = self.client = types.SimpleNamespace(
            command_topic="", held={}, on_message_handler=None, on_connect_handler=None,
            on_disconnect_handler=None, connected=False, pushall=self.asked)

        def read(_client, _userdata, message):
            for key, value in json.loads(message.payload).items():
                client.held.setdefault(key, {})
                client.held[key] |= value
            client.on_message_handler(client, None, None, message)

        def publish(_topic, payload, qos):
            if "pushing" in json.loads(payload):
                self.asked()
            return types.SimpleNamespace(rc=0, wait_for_publish=lambda timeout: None,
                                         is_published=lambda: True)

        client._client = types.SimpleNamespace(on_message=read, publish=publish, disconnect=lambda: None)
        return types.SimpleNamespace(
            mqtt_client=client, mqtt_start=lambda: None, mqtt_stop=lambda: None,
            mqtt_client_connected=lambda: client.connected, mqtt_dump=lambda: client.held)

    def asked(self):
        self.asks += 1

    def do(self, what, given=None):
        link, client = self.link, self.client
        if what in ("connect", "disconnect"):
            getattr(link, what)()
            if what == "disconnect":
                self.client = None
        elif what in ("connected", "lost", "says"):
            if client is None:
                return
            if what == "says":
                try:
                    client._client.on_message(None, None, types.SimpleNamespace(payload=given.encode()))
                except Exception:
                    pass  # the MQTT library goes on after a callback's error
                return
            client.connected = what == "connected"
            (client.on_connect_handler if client.connected else client.on_disconnect_handler)()
        elif what == "waits":
            self.now += given
        elif what == "family":
            link.take_family(given)
        elif what == "start":
            link.start(given)
        elif what == "stop":
            link.stop()
        elif what == "answer":
            link.answer_warning("ignore", 1, "0")

    def all(self):
        link = self.link
        return {"picture": link.snapshot(), "current": [
                    [key, sha256(json.dumps(value).encode()).hexdigest()]
                    for key, value in link.current_report().items()],
                "start_answer": link.start_answer("j8f3a2c1"), "stop_answers": list(link.stop_answers()),
                "warning_replies": list(link.warning_replies()),
                "replies_heard": link.stop_answers_heard + link.warning_replies_heard,
                "asks": self.asks, "notes": self.notes}


class PicturesAlike(unittest.TestCase):
    maxDiff = 3000

    def alike(self, steps):
        steps = list(steps)
        program = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("hears-a-printer" + EXE)
        ran = subprocess.run([program], input="".join(json.dumps(step) + "\n" for step in steps).encode(),
                             capture_output=True, timeout=HANG_GUARD_S)
        self.assertEqual(ran.returncode, 0, ran.stderr.decode())
        rust = ran.stdout.decode().splitlines()
        self.assertEqual(len(rust), len(steps))
        python = PythonLink(connector_python.printer())
        for number, (step, said) in enumerate(zip(steps, rust, strict=True)):
            python.do(*step)
            expected, got = python.all(), json.loads(said)
            for field in expected["picture"] | got["picture"]:
                self.assertEqual(got["picture"].get(field, "none"), expected["picture"].get(field, "none"),
                                 f"{field} after step {number}, {str(step)[:300]}")
            self.assertEqual(got, expected, f"after step {number}, {str(step)[:300]}")

    def test_each_scenario(self):
        names = sorted(path.stem for path in SCENARIOS.glob("*.json"))
        self.assertGreater(len(names), 50)
        for name in names:
            with self.subTest(name):
                self.alike(steps_of(scenario(name)))

    def test_messages_of_no_printer(self):
        self.alike(ODD)


if __name__ == "__main__":
    sys.exit(unittest.main())
