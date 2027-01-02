"""Every scenario of the simulated printer, and messages no scenario has, played to the connector's
`PrinterLink`: after each step its picture, the replies, the notes and the report to pass on, whole and
in its order, are those recorded (recorded.py says how a record is written again)."""

import json
import sys
import unittest
from pathlib import Path

import recorded

DELIVERY = Path(__file__).resolve().parents[2]
SCENARIOS = DELIVERY / "simulator" / "scenarios"
NAME = "sample_part-j8f3a2c1.gcode.3mf"
SERIAL, ACCESS_CODE = "MADEUPSERIAL001", "12345678"
H2S = {"standing": "seen", "start_address": "store", "upload_folder": "",
       "whole_report_every_s": 3, "reports": "whole"}
P1 = {"standing": "believed", "start_address": "sdcard", "upload_folder": "",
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


#: What a printer has not been seen to send.
ODD_NAME = "messages-of-no-printer"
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


def shown():
    """What is recorded of a step: the picture, the report to pass on by a digest of each of its keys and one
    of their order, and of the notes those that are new."""
    noted = 0

    def of(said):
        nonlocal noted
        new, noted = said["notes"][noted:], len(said["notes"])
        picture = {**said["picture"], "printer_report": recorded.digest(said["picture"].get("printer_report"))}
        keys = {key: value[:10] for key, value in said["current"]}
        order = recorded.digest([key for key, _ in said["current"]])
        return recorded.short({**said, "picture": picture, "notes": new, "current": keys, "order": order})
    return of


class Pictures(unittest.TestCase):
    def hold(self, name, steps):
        steps = list(steps)
        recorded.hold(self, f"pictures/{name}", steps, recorded.said_by(self, "hears-a-printer", steps), shown())

    def test_each_scenario(self):
        names = sorted(path.stem for path in SCENARIOS.glob("*.json"))
        self.assertGreater(len(names), 50)
        for name in names:
            with self.subTest(name):
                self.hold(name, steps_of(scenario(name)))
        # None is of a scenario that is gone.
        self.assertEqual({path.stem for path in (recorded.FOLDER / "pictures").iterdir()} - {ODD_NAME}, set(names))

    def test_messages_of_no_printer(self):
        self.hold(ODD_NAME, ODD)


if __name__ == "__main__":
    sys.exit(unittest.main())
