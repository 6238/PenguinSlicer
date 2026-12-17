"""Unit 2W2's screens for make -C wizard look-configuration (look_configuration.py says the form):
the Printers section's rows, a printer's screen with its three values, a nozzle being added, the
access code being changed, removing a printer, a printer connector's screen and removing it, and the
two tasks. The printers list is the contract's example, put in the page's state as the printers list
would put it (unit 2W4 fills that list)."""
from tests_browser.fake_front_server import example

LIST = example("to-be-built/wizard-front/printers.json")
VALUES = example("to-be-built/wizard-front/printer-values.json")


def printers(w, width):
    w.run("wizard.store.set({printers: {...arg, answeredAt: Date.now()}});", LIST)
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-conn")


def open_row(w, name):
    w.page.locator("#cfg-body .cfg-row", has_text=name).first.click()


def printer_shown(w, width):
    """The values show only from a fake front server that answers the printer's requests
    (`printer=True`); look_configuration.py starts one without, and the screen then says its printer
    connector did not answer."""
    printers(w, width)
    open_row(w, "Shop H2S")
    w.page.wait_for_selector("#cfg-body .cfg-sec")
    if w.server.printer is not None:
        w.page.wait_for_selector(f"#cfg-body .cfg-whole:text('{VALUES['serial']}')")
    else:
        w.page.wait_for_selector("#cfg-body .cfg-asking:has-text('did not answer')")


def nozzle_add(w, width):
    printer_shown(w, width)
    w.page.locator("#cfg-body .cfg-add", has_text="Add a nozzle").click()
    w.page.wait_for_selector("#cfg-body .cfg-row.new")


def change_code(w, width):
    printer_shown(w, width)
    w.page.locator("#cfg-body .cfg-inlk", has_text="Change").nth(1).click()
    w.page.locator("#cfg-body .cfg-sec-input").fill("87654321")


def remove_printer(w, width):
    printer_shown(w, width)
    w.page.click("#cfg-foot .cfg-rm, #config .cfg-rm")
    w.page.wait_for_selector("#config [data-confirm=yes]")


def connector(w, width):
    printers(w, width)
    # the connectors by name: Alex's house, then Shop
    w.page.locator("#cfg-body .cfg-conn").nth(1).click()
    w.page.wait_for_selector("#cfg-body .cfg-guide")


def remove_connector(w, width):
    connector(w, width)
    w.page.click("#config .cfg-rm")
    w.page.wait_for_selector("#config [data-confirm=yes]")


def pair(w, width):
    printers(w, width)
    w.page.locator("#cfg-body .cfg-add", has_text="Add a printer connector").click()
    w.page.wait_for_selector("#cfg-task-button")


def add(w, width):
    printers(w, width)
    w.page.locator("#cfg-body .cfg-add", has_text="Add a printer to Shop").click()
    w.page.wait_for_selector("#cfg-task-button")


SCREENS = [
    ("printers-rows", "several-printers", "The Printers section's rows: printer connectors, their printers, a printer not supported", printers),
    ("printer-shown", "one-printer-shown", "A printer's screen with its serial number, IP address and access code shown whole", printer_shown),
    ("nozzle-add", "one-nozzle-add", "A nozzle added as a new row with its Size and Flow menus", nozzle_add),
    ("change-code", "one-change-code", "The access code typed in its field", change_code),
    ("remove-printer", "several-remove-printer", "Removing a printer: the question in place of the foot", remove_printer),
    ("connector", "several-connector", "A printer connector's screen", connector),
    ("remove-connector", "several-remove-conn", "Removing a printer connector: the question in place of the foot", remove_connector),
    ("pair", "several-pair", "The task Add a printer connector", pair),
    ("add", "several-add", "The task Add a printer", add),
]
