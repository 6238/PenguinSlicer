"""The command that lists the connectors still to be given a new token, reading the printer
connector records of several printers (contracts/relay-caller.md, "To be built",
`previous_key_connectors()`: `{"group", "connector", "name"}`, the connector's own name), with
the stand-in relay. The test of the command with printer delivery's real relay is
`test_previous_key_command.py`."""

import io
from types import SimpleNamespace

import relay_fake
from front_helpers import Lines
from penguin_front import renewing


def listed(connectors):
    relay = relay_fake.Relay(None, None, None, None, relay_fake.SecretKeys(b"k" * 32), None)
    relay.previous_key = connectors
    stdout, stderr, log = io.StringIO(), io.StringIO(), Lines()
    status = renewing._list(relay, relay_fake, SimpleNamespace(relay_key_previous=b"p" * 32),
                            log, stdout, stderr)
    return status, stdout.getvalue().splitlines(), log


def test_each_connector_is_listed_by_its_group_id_and_own_name():
    status, lines, log = listed([
        {"group": "group-a", "connector": "d" + "a" * 16, "name": "Shop"},
        {"group": "group-b", "connector": "d" + "b" * 16, "name": "Alex's house"}])
    assert status == 0
    assert lines[:3] == ["2 connectors still to be given a new token:",
                         f"  Onshape group group-a  printer connector d{'a' * 16}  named Shop",
                         f"  Onshape group group-b  printer connector d{'b' * 16}  named "
                         "Alex's house"]
    [line] = log.events("previous_key_connectors_listed")
    assert (line["count"], line["previous_key"]) == (2, True)
