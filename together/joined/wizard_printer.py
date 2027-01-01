"""The wizard's printer half in Chromium, as a user drives it (wizard/README.md, "The
printer-status icon", "Pairing a printer", "The Send step", "After Send"): the icon in the
header and its printer details, the configuration area's Printers section (Add a printer
connector, Add a printer), Send, the print card and its buttons. A test acts through what a user
sees and reads the wizard's state only to know when something has settled; every wait is on the
page reaching a state, asked on each animation frame.

What the page showed along the way is kept by the page itself, so that a test can say the icon
and the print card followed a delivery job through every stage without having been looking at
the moment each was drawn: `watch(w)` puts an observer on the icon's word and a listener on the
print card's model, and `seen(w)` gives both lists.
"""


def watch(w):
    """Keep every word the icon shows, and every (kind, head, pct) the print card shows."""
    w.run("""
        if (window.__seen) return;
        window.__seen = { icon: [], card: [] };
        const word = () => document.querySelector('#pstat .ptext').textContent;
        const keep = (list, value) => { if (list.at(-1) !== value) list.push(value); };
        keep(window.__seen.icon, word());
        new MutationObserver(() => keep(window.__seen.icon, word()))
          .observe(document.querySelector('#pstat'), { subtree: true, childList: true, characterData: true });
        wizard.printing.subscribe(() => {
          const c = wizard.printing.model().card;
          keep(window.__seen.card, c ? `${c.kind}|${c.head}|${c.pct}` : 'none');
        });
    """)


def seen(w):
    return w.run("return window.__seen;")


def wait_icon(w, test, what):
    """Wait until the icon's word passes `test`, a JavaScript expression of `t`."""
    w.until(f"const t = document.querySelector('#pstat .ptext').textContent; return {test};",
            what=what)


def open_details(w):
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")


def close_details(w):
    w.page.keyboard.press("Escape")
    w.page.wait_for_selector("#pstat-pop", state="hidden")


def open_printers(w):
    """The configuration area opened with the gear, on its Printers section."""
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-add")


def close_printers(w):
    w.page.click("#cfg-close")
    w.page.wait_for_selector("#config", state="hidden")


def pair_in_the_printers_section(w, front, connector, name="Shop", configuration=None):
    """Pairing as an administrator does it: `pair` on the connector's computer shows a code,
    `run` offers it (the front server's log shows the offer refused until the code is typed),
    the code and a name are typed into Add a printer connector of the Printers section, and the
    connector's next offer collects its token. `configuration`: the name chosen first in the area's
    menu; the one the area opens on otherwise, Only me with no printer. Ends back on the section's
    rows, the printer connector listed; gives the green line the section said."""
    code = connector.pair()
    mark = front.running.mark()
    connector.start()
    front.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    open_printers(w)
    if configuration:
        w.page.click("#cfg-conf-btn")
        w.page.locator("#cfg-conf-menu button", has_text=configuration).click()
        w.until("return document.querySelector('.cfg-conf-name').textContent === arg;",
                arg=configuration, what=f"the configuration {configuration} shown")
    w.page.locator("#cfg-body .cfg-add", has_text="Add a printer connector").click()
    w.page.wait_for_selector("#cfg-task-button")
    inputs = w.page.locator("#cfg-body input")
    inputs.nth(0).fill(code.lower().replace("-", " "))
    inputs.nth(1).fill(name)
    w.page.click("#cfg-task-button")
    front.running.wait_for_event("token_collected", since=mark)
    connector.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
    w.until("return [...document.querySelectorAll('#cfg-body .cfg-conn')].some((e) => e.textContent.includes(arg));",
            arg=name, what=f"the printer connector {name} listed")
    return w.page.locator("#config [role=status]").all_inner_texts()


def add_in_the_printers_section(w, front, connector_name, printer, name, prusa=None):
    """Add a printer, as an administrator does it, on the printer connector `connector_name`:
    its name, and the serial number, IP address and access code read from the printer's screen
    (the simulated printer's, its address with its two ports), typed into the task's fields; the
    printer connector checks them at the printer and the relay lists it. `prusa`: the model of a
    Prusa, as the menu Model names it, chosen first with the maker, its fields given by
    `printer.fields()`; a Bambu Lab printer otherwise. Ends back on the rows, the printer listed;
    gives its id."""
    mark = front.running.mark()
    w.page.locator("#cfg-body .cfg-add", has_text=f"Add a printer to {connector_name}").click()
    w.page.wait_for_selector("#cfg-task-button")
    if prusa:
        w.page.select_option("#cfg-body select[aria-label='Kind of printer']", label="Prusa")
        w.page.select_option("#cfg-body select[aria-label='Model']", label=prusa)
    inputs = w.page.locator("#cfg-body input")
    for n, value in enumerate((name, *printer.fields())):
        inputs.nth(n).fill(value)
    w.page.click("#cfg-task-button")
    added = front.running.wait_for_event("printer_addition", result="applied", since=mark)
    w.until("return [...document.querySelectorAll('#cfg-body .cfg-row')].some((e) => e.textContent.includes(arg));",
            arg=name, what=f"the printer {name} listed")
    return added["printer"]


def pair_and_add(w, front, connector, printer, name="Shop H2S"):
    """A printer connector paired and one printer added from the Printers section; the area
    closed again, the icon showing the printer free. Gives the printer's name and id."""
    pair_in_the_printers_section(w, front, connector)
    printer_id = add_in_the_printers_section(w, front, "Shop", printer, name)
    close_printers(w)
    # The icon follows the printers list at the page's next ask (every 0.2 s in the run,
    # `PENGUIN_PRINTER_POLL_S`).
    wait_icon(w, "t === 'Free'", "the icon saying Free")
    return name, printer_id


def sliced_to_send(w, paths):
    """Parts added, laid out and sliced, and the Send step entered; gives the sliced file's
    details."""
    w.to_preview(paths)
    details = w.sliced()
    w.next("send")
    return details


def press_send(w):
    """Press Send on the Send step (the button names the printer) and wait for the print card."""
    w.until("const b = document.querySelector('#btn-do'); return b && !b.disabled;",
            what=f"Send on: {w.run('const m = wizard.sending.model(); return JSON.stringify({button: m.button, view: m.view && m.view.kind, choice: m.printerChoice && {chosen: m.printerChoice.chosen, lines: m.printerChoice.lines, sendOff: m.printerChoice.sendOff}});')}")
    w.page.click("#btn-do")
    w.until("return wizard.printing.model().card !== null;", what="the print card")
    return w.run("return wizard.printing.model().card.id;")


def wait_card(w, test, what):
    """Wait until the print card's model `c` (null when there is none) passes `test`."""
    w.until(f"const c = wizard.printing.model().card; return {test};", what=what)


#: The steps the simulated printer's whole print has left (simulator/scenarios/whole_print.json):
#: before the first, when the printer does not show the print yet, and after the first.
NOT_SHOWN, FIRST_SHOWN = 10, 9


def follow_to_printing(w, printer):
    """Lets the print go on a stage at a time, each once the card shows the one before, and holds
    its end: Starting, Preparing, then Printing with a percent. Held with `hold_print(NOT_SHOWN)`
    before the send."""
    wait_card(w, "c && c.kind === 'starting'", "the card saying the print is starting")
    printer.hold_print(FIRST_SHOWN)
    wait_card(w, "c && c.kind === 'preparing'", "the card saying the printer prepares")
    printer.hold_end()
    wait_card(w, "c && c.kind === 'printing' && c.pct !== ''", "the card printing, with a percent")


def last_print_note(w):
    """How the user's print ended, once the card of the last print stands at the top of the Send
    step: the one line the page says of it ("Your print finished at …")."""
    w.until("const c = document.querySelector('#send-ended .print-card'); return c && c.textContent;",
            what="the card of the last print")
    return w.run("return wizard.printing.model().note;")
