"""A printer that cannot be connected to, across real processes (the design of Mon 2026-12-07;
wizard/README.md and delivery/README.md, "A printer that cannot be connected to"): the real
wizard in Chromium over the real front server running printer delivery's real relay, the real
printer connector as its own process and the simulated printer, each from its own start
command.

What this shows that no faster test can: the real printer connector, logging in with the real
printer library, meets a printer whose access code was changed at its screen (the simulated
printer started again with another) and sends its case through the real relay to the real page,
which shows it; and an access code typed into the printer's screen of the page's Printers
section reaches the real printer
connector through the front server and a held sync, is tried at the printer and taken, with the
access code in no line of the front server's log folder, of the connector's screen or of its
log file.
Each half's rules are held by the fast suites against fakes of the other
(delivery/tests/test_connection_change_together.py joins the two halves in one process, on a
fake printer link).

Every wait is on an event behind the suite's backstop. The intervals it would wait through are
the run's settings set near zero: the page's asks (`PENGUIN_PRINTER_POLL_S`), the relay's held
wait and the connector's rhythms (`joined.printer.CONNECTOR_INTERVALS`). The one real wait is
the printer library's own first reconnection after the simulated printer's restart, a second
at most."""

import json
import secrets
import string

import pytest

from joined.wizard_printer import (close_details, close_printers, open_details, open_printers,
                                   pair_and_add, wait_icon, watch)

#: The simulated printer reporting its nozzle as the H2S does, so that it reads Free.
pytestmark = pytest.mark.scenario("nozzle_new_form")


def made_up_code():
    """An access code made up at run time, so that a search for it finds only what this run
    wrote."""
    return "Z" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(9))


def test_a_printer_whose_access_code_changed_is_shown_and_the_code_typed_in_the_page_reaches_it(
        wizard, wizard_front, wizard_connector, simulated_printer):
    w = wizard()
    watch(w)
    pair_and_add(w, wizard_front, wizard_connector, simulated_printer)
    new_code = made_up_code()
    # The access code changed at the printer's screen: the printer refuses the old one.
    simulated_printer.stop()
    simulated_printer.restart(access_code=new_code)
    wait_icon(w, "t === 'Not connected'", "the icon saying Not connected")
    w.until("const p = wizard.store.get().printerStatus.printer;"
            "return p.outage && p.outage.case === 'access_code_rejected';",
            what="the case access_code_rejected on the page")
    # the printer details list the printers: the printer's row opens its case
    open_details(w)
    w.page.locator("#pstat-pop .pp-row-btn").first.click()
    w.until("return document.querySelector('#pstat-pop').innerText.includes('rejected the access code');",
            what="the case's sentence in the printer's details")
    close_details(w)
    # The change is made on the printer's screen of the Printers section: Change beside the
    # access code (the first of its two values that can be changed), the new one typed, Save.
    open_printers(w)
    w.page.locator("#cfg-body .cfg-row", has_text="Shop H2S").first.click()
    w.page.wait_for_selector("#cfg-body .cfg-sec")
    w.page.locator("#cfg-body .cfg-sec .cfg-inlk", has_text="Change").first.click()
    w.page.locator("#cfg-body input.cfg-sec-input").fill(new_code)
    w.page.click("#cfg-save")
    w.until("const p = (wizard.store.get().printers.printers || [])[0]; const c = p && p.connection_change;"
            "return c && c.results && c.results.access_code === 'applied';",
            what="the change applied, in the printers list")
    close_printers(w)
    wait_icon(w, "t === 'Free'", "the icon Free again")
    assert f'access_code = "{new_code}"' in wizard_connector.config_text()
    # Nothing of the change held the access code but the request that carried it and the
    # settings the printer connector writes it to.
    assert new_code not in w.page.locator("#wizard").inner_text()
    mark = wizard_front.running.mark()
    assert wizard_connector.stop() == 0
    wizard_front.running.wait_for_event("connector_request", since=mark)
    wizard_front.stop()
    lines = wizard_front.gathered()
    events = [(line["component"], line["event"]) for line in lines]
    assert ("relay", "printer_outage") in events, events
    cases = [line["case"] for line in lines if line["event"] == "printer_case"]
    changes = [line for line in lines if (line["component"], line["event"])
               == ("relay", "connection_change")]
    assert "access_code_rejected" in cases or any(
        line.get("case") == "access_code_rejected" for line in lines
        if line["event"] == "printer_outage"), cases
    assert any(line.get("results", {}).get("access_code") == "applied" for line in changes), changes
    texts = [json.dumps(line) for line in lines]
    assert not [text for text in texts if new_code in text], "the access code in the log folder"
    assert not [text for text in wizard_connector.screen() if new_code in text], \
        "the access code on the connector's screen"
    log_file = wizard_connector.home / "logs" / "connector.log"
    assert log_file.is_file() and new_code not in log_file.read_text(), \
        "the access code in the connector's log file"
    assert w.problems == []
