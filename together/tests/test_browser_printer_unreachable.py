"""A printer that cannot be connected to, across real processes (the design of Mon 2026-12-07;
wizard/README.md and delivery/README.md, "A printer that cannot be connected to"): the real
wizard in Chromium over the real front server running printer delivery's real relay, the real
printer connector as its own process and the simulated printer, each from its own start
command.

What this shows that no faster test can: the real printer connector, logging in with the real
printer library, meets a printer whose access code was changed at its screen (the simulated
printer started again with another) and sends its case through the real relay to the real page,
which shows it; and an access code typed into that page's field reaches the real printer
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

from joined.wizard_printer import open_details, pair_in_the_details, wait_icon, watch


def made_up_code():
    """An access code made up at run time, so that a search for it finds only what this run
    wrote."""
    return "Z" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(9))


def test_a_printer_whose_access_code_changed_is_shown_and_the_code_typed_in_the_page_reaches_it(
        wizard, wizard_front, wizard_connector, simulated_printer):
    w = wizard()
    watch(w)
    pair_in_the_details(w, wizard_front, wizard_connector)
    new_code = made_up_code()
    # The access code changed at the printer's screen: the printer refuses the old one.
    simulated_printer.stop()
    simulated_printer.restart(access_code=new_code)
    wait_icon(w, "t === 'Not connected'", "the icon saying Not connected")
    w.until("const p = wizard.store.get().printerStatus.printer;"
            "return p.outage && p.outage.case === 'access_code_rejected';",
            what="the case access_code_rejected on the page")
    open_details(w)
    pop = w.page.locator("#pstat-pop")
    assert "rejected the access code" in pop.inner_text()
    # The printer rejected the access code: its field is open from the start.
    form = pop.locator(".pp-field-access_code .pp-change-form")
    assert form.is_visible()
    form.locator("input").fill(new_code)
    form.locator("button[type=submit]").click()
    w.until("const c = wizard.store.get().printerStatus.printer.connection_change;"
            "return c && c.results && c.results.access_code === 'applied';",
            what="the change applied, in the printer object")
    wait_icon(w, "t === 'Free'", "the icon Free again")
    assert f'access_code = "{new_code}"' in wizard_connector.config_text()
    # Nothing of the change held the access code but the request that carried it and the
    # settings the printer connector writes it to.
    assert new_code not in w.page.locator("#pstat-pop").inner_text()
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
