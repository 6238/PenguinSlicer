"""The wizard's printer half in Chromium, as a user drives it (wizard/README.md, "The
printer-status icon", "Pairing a printer", "The Send step", "After Send"): the icon in the
header and its printer details, the pairing form, Send, the print card and its buttons. A test
acts through what a user sees and reads the wizard's state only to know when something has
settled; every wait is on the page reaching a state, asked on each animation frame, behind the
suite's backstop.

What the page showed along the way is kept by the page itself, so that a test can say the icon
and the print card followed a delivery job through every stage without having been looking at
the moment each was drawn: `watch(w)` puts an observer on the icon's word and a listener on the
print card's model, and `seen(w)` gives both lists.
"""

import re

from .waits import BACKSTOP_S

PAIRED = re.compile(r"^Paired with (.+)\. Everyone in (.+) can now send to it\.$")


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


def icon(w):
    """The icon's word, as a user reads it."""
    return w.page.locator("#pstat .ptext").inner_text()


def wait_icon(w, test, what, backstop_ms=None):
    """Wait until the icon's word passes `test`, a JavaScript expression of `t`."""
    w.until(f"const t = document.querySelector('#pstat .ptext').textContent; return {test};",
            what=what, **({"backstop_ms": backstop_ms} if backstop_ms else {}))


def open_details(w):
    w.page.click("#pstat")
    w.page.wait_for_selector("#pstat-pop:not([hidden])")


def close_details(w):
    w.page.keyboard.press("Escape")
    w.page.wait_for_selector("#pstat-pop", state="hidden")


def pair_in_the_details(w, front, connector):
    """Pairing as an administrator does it: `pair` on the computer beside the printer shows a
    code, `run` offers it (the front server's log shows the offer refused until the code is
    typed), the code is typed into the printer details' pairing form, and the connector's next
    offer collects its token. Waits until the icon shows the printer free; gives the printer's
    name and the notification."""
    code = connector.pair()
    mark = front.running.mark()
    connector.start()
    front.running.wait_for_event("connector_request", route="pair", status=404, since=mark)
    open_details(w)
    w.page.fill("#pp-code", code.lower().replace("-", " "))
    w.page.press("#pp-code", "Enter")
    w.until("return document.querySelector('#notices .n-what') !== null;", what="the pairing's notification")
    said = w.page.locator("#notices .n-what").inner_text()
    front.running.wait_for_event("token_collected", since=mark)
    connector.wait_for(r"paired with PenguinSlicer", "the connector's word that it is paired")
    # The icon shows the grey dot and "…" until the connector's first sync, then Free at the
    # page's next ask (every 10 s).
    wait_icon(w, "t === 'Free'", "the icon saying Free")
    close_details(w)
    name = w.run("return wizard.store.get().printerStatus.printer.name;")
    return name, said


def sliced_to_send(w, paths):
    """Parts added, laid out and sliced, and the Send step entered; gives the sliced file's
    details."""
    w.to_preview(paths)
    details = w.sliced()
    w.next("send")
    return details


def press_send(w):
    """Press Send on the Send step (the button names the printer) and wait for the print card."""
    w.page.click("#btn-do")
    w.until("return wizard.printing.model().card !== null;", what="the print card")
    return w.run("return wizard.printing.model().card.id;")


def card(w):
    return w.run("return wizard.printing.model().card;")


def wait_card(w, test, what, backstop_ms=None):
    """Wait until the print card's model `c` (null when there is none) passes `test`."""
    w.until(f"const c = wizard.printing.model().card; return {test};", what=what,
            **({"backstop_ms": backstop_ms} if backstop_ms else {}))


def last_print_note(w):
    """The last-print note at the top of the step, once the user's print has finished."""
    w.until("const n = document.querySelector('#last-print'); return n && !n.hidden && n.textContent;",
            what="the last-print note")
    return w.page.locator("#last-print").inner_text()


def notices(w):
    return w.page.locator("#notices .n-what").all_inner_texts()


#: A wait longer than the suite's backstop, for a real timer of the relay's that a test waits
#: through as an event: a print gone quiet 40 s after the connector's last word.
QUIET_BACKSTOP_MS = (BACKSTOP_S + 30) * 1000
