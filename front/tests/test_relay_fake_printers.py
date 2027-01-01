"""The stand-in relay answers the calls of several printers (contracts/relay-caller.md,
"Several printers and other Bambu Lab models") from the page's examples, each with the status
the contract gives it."""

import json

import pytest

import relay_fake
from relay_fake import Answer, Asker, Relay, RelaySettings, SecretKeys

ASKER = Asker("u-1", "Sam Rivera", "61a9c0d2e4b7f80012345678")
KEY = b"k" * 32


@pytest.fixture
def relay(clock):
    return Relay(store=None, sliced_files=None, clock=clock, log=None,
                 secret_keys=SecretKeys(KEY), settings=RelaySettings())


CALLS = {
    "printers": dict(asker=ASKER),
    "pair_connector": dict(asker=ASKER, code="B6MQDN77", name="Alex's house"),
    "rename_connector": dict(asker=ASKER, connector="d3f8a61c09b27e450", name="Workshop"),
    "move_connector": dict(asker=ASKER, connector="d3f8a61c09b27e450",
                           to="6202bb11c0ffee0098765432", name="Workshop",
                           from_name="6238 (Popcorn Penguins)", to_name="FRC 1678"),
    "remove_connector": dict(asker=ASKER, connector="d3f8a61c09b27e450",
                             pairing="2026-11-28T18:12:30Z"),
    "add_printer": dict(asker=ASKER, connector="d3f8a61c09b27e450", name="Garage H2S",
                        values={"serial": "0938FE000000001", "address": "192.0.2.41",
                                "access_code": "12345678"},
                        addition="c4b8e1d0a93f2c756"),
    "update_printer": dict(asker=ASKER, printer="p0c6f2a8e4d19b735",
                           save="a1b2c3d4e5f6g7h8i9j0", name="Garage H2S"),
    "printer_values": dict(asker=ASKER, printer="p0c6f2a8e4d19b735"),
    "remove_printer": dict(asker=ASKER, printer="p0c6f2a8e4d19b735"),
    "ask_picture": dict(asker=ASKER, printer="p0c6f2a8e4d19b735"),
    "picture": dict(asker=ASKER, printer="p0c6f2a8e4d19b735", picture="i7c1e9a04b6d2f835"),
}
DEFAULTS = {"printers": (200, "printers.json"),
            "pair_connector": (201, "printer-connector-paired.json"),
            "rename_connector": (200, "printer-connector-renamed.json"),
            "move_connector": (200, "printer-connector-moved.json"),
            "remove_connector": (200, "printer-removed.json"),
            "add_printer": (202, "printer-add-accepted.json"),
            "update_printer": (200, "printer-updated.json"),
            "printer_values": (200, "printer-values.json"),
            "remove_printer": (200, "printer-removed.json"),
            "ask_picture": (202, "printer-picture-asked.json"),
            "picture": (200, "printer-picture.json")}


def _example(name):
    return json.loads((relay_fake.EXAMPLES / name).read_text(encoding="utf-8"))


def test_every_new_call_has_its_request_and_a_default_success():
    assert set(relay_fake.STAGE_2_REQUESTS) == set(CALLS) == set(DEFAULTS)


@pytest.mark.parametrize("call", sorted(CALLS))
def test_each_new_call_answers_its_first_success_by_default(relay, call):
    answer = getattr(relay, call)(**CALLS[call])
    status, file = DEFAULTS[call]
    assert answer == Answer(status, _example(file), {})
    assert relay.calls == [(call, {k: v for k, v in CALLS[call].items()}
                            | ({"plate": None} if call == "printers" else {})
                            | ({"nozzles_added": None, "nozzles_removed": None}
                               if call == "update_printer" else {})
                            | ({"kind": "bambu"} if call == "add_printer" else {}))]


@pytest.mark.parametrize("call, file", sorted(relay_fake.STAGE_2_ANSWERS))
def test_every_scripted_answer_is_an_example_with_its_status(relay, call, file):
    relay.answer(call, file)
    others = {"send": dict(asker=ASKER, sliced_file=None), "mine": dict(asker=ASKER)}
    arguments = {**CALLS, **others}[call]
    answer = getattr(relay, call)(**arguments)
    assert answer.status == relay_fake.STAGE_2_ANSWERS[(call, file)]
    assert answer.body == _example(file)
    if answer.status >= 400:
        assert answer.body["code"].startswith("delivery.")


def test_a_send_names_its_printer_only_when_given(relay):
    relay.send(ASKER, None)
    relay.send(ASKER, None, printer="p2179899153f1b1a3")
    assert [arguments.get("printer") for _call, arguments in relay.calls] == \
        [None, "p2179899153f1b1a3"]
    assert "printer" not in relay.calls[0][1]


def test_an_answer_the_contract_does_not_give_a_call_cannot_be_scripted(relay):
    with pytest.raises(AssertionError):
        relay.answer("remove_printer", "printer-values.json")
