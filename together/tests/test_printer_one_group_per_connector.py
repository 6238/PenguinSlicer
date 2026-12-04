"""A connector id belongs to one group, joined (delivery/README-details.md, "A connector id
belongs to one group"): the final review's attack, made over HTTP against the real front
server, the real relay inside it and the real connector beside the simulated printer.

A signed-in user of another group who knows a paired connector's id (it is not kept as a
secret) offers a pairing code of her own under that id and types it into her own group.
Neither the offer nor the typing pairs anything: her group has no printer, and the first
group's printer is still its own."""

import re
import subprocess

import httpx

from joined.page import Page
from joined.paths import FRONT_PYTHON
from joined.waits import BACKSTOP_S

from test_printer import paired

OTHER_GROUP = "other-group"
#: A code of her own choosing, in the pairing code's alphabet.
HER_CODE = "X4KZ9QW2"

#: Seals, with the front server's own code, a cookie for a user of `other-group` only; the
#: cookie key comes on standard input, as joined/seal_cookie.py takes it.
SEAL = """
import sys, time
from penguin_front.cookie import CookieKey, Identity
identity = Identity('mallory', 'Mallory Stone', (('other-group', 'Other Group'),), None,
                    int(time.time()))
print(CookieKey(sys.stdin.read()).seal(identity))
"""


def cookie_of_another_group(front):
    done = subprocess.run([FRONT_PYTHON, "-I", "-c", SEAL], input=front.cookie_key,
                          capture_output=True, text=True, timeout=BACKSTOP_S)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def test_a_user_of_another_group_cannot_take_a_paired_connector_by_its_id(
        page, front_server, connector):
    paired(page, front_server, connector)
    connector_id = re.search(r'connector_id = "([^"]+)"', connector.config_text()).group(1)
    other = Page(front_server, group=OTHER_GROUP, cookie=cookie_of_another_group(front_server))
    offer = {"code": HER_CODE, "connector": connector_id, "printer_name": "Not yours",
             "printer_model": "H2S"}
    agent = {"User-Agent": "penguinslicer-connector/1.1.0"}
    try:
        with httpx.Client(base_url=front_server.url, trust_env=False,
                          timeout=BACKSTOP_S) as client:
            mark = front_server.running.mark()
            answer = client.post("/printer/connector/pair", json=offer, headers=agent)
            assert answer.status_code == 404, answer.text
            front_server.running.wait_for_event("connector_request", route="pair", status=404,
                                                code="connector_id_taken", since=mark)
            status, body, _ = other.pair(HER_CODE)
            assert (status, body["code"]) == (404, "delivery.pairing_code_unknown"), body
            answer = client.post("/printer/connector/pair", json=offer, headers=agent)
            assert answer.status_code == 404 and "token" not in answer.json(), answer.text
        status, body, _ = other.printer()
        assert (status, body["printer"]["state"]) == (200, "no_printer"), body
        status, body, _ = page.printer()
        printer = body["printer"]
        assert (printer["state"], printer["pairing"]) == ("free", "complete"), body
        assert printer["name"] != "Not yours"
    finally:
        other.close()
