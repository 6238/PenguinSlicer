"""Unit 3W4's screens for make -C wizard look-configuration (look_configuration.py says the form):
the History, Download, Put back and Put back from a file, 3W4's rows of config_screens_stage3.py,
each (name, the mockup's picture's name or None, what it shows, reach). Each reach keeps the Onshape
group's configuration in the fake front server, with saves of three users and a printer's entry, and
opens the History by the list from 480 px and by the band's menu below; the
navigation test (test_config_area_navigation.py) runs every reach, and looks at each screen at every
width."""
import json

from tests_browser.fake_front_server import example

PETG = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "name": "Black PETG"}]}}
GREY = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "name": "Grey PETG"}]}}
ME = example("wizard-front/me.json")
GROUP = ME["groups"][0]["id"]
#: the kept configuration's first save (fake_configuration.py), which Put back is offered on
FIRST = "k0start0000000000000"
OWN_FILE = {**example("configuration-file.json"), "group": GROUP}


def keep_saves(w, printer=False):
    """Two saves kept, Sam Rivera's then Jordan Lee's; with `printer`, a printer's entry between."""
    kept = w.server.keep_configuration(PETG)
    if printer:
        kept.add_entry({"entry": "p" * 20, "at": "2026-12-16T22:40:30Z", "by": {"name": "Alex Chen"}, "kind": "printers",
                        "lines": [{"what": "printer", "how": "added", "name": "Shop H2S", "connector_name": "Shop"}]})
    w.server.save_first(GREY, by="Jordan Lee")


def open_history(w, width):
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-download")
    if width >= 480:
        w.page.click("#cfg-nav [data-section=history]")
    else:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-section=history]")
    w.page.wait_for_selector("#cfg-body .cfg-file-top")


def history(w, width):
    keep_saves(w)
    open_history(w, width)
    w.page.wait_for_selector("#cfg-body .cfg-entry")


def history_one(w, width):
    keep_saves(w, printer=True)
    open_history(w, width)
    w.page.wait_for_selector("#cfg-body .cfg-entry")


def history_empty(w, width):
    w.server.keep_configuration(None)
    open_history(w, width)
    w.page.wait_for_selector("#cfg-body .cfg-empty")


def history_download(w, width):
    history(w, width)
    with w.page.expect_download():
        w.page.click(f"#cfg-body [data-entry={FIRST}] [data-act=download]")
    w.page.wait_for_selector("#cfg-body .cfg-saved")


def history_put_back(w, width):
    history(w, width)
    w.page.click(f"#cfg-body [data-entry={FIRST}] [data-act=put-back]")
    w.page.wait_for_selector(f"#cfg-body [data-entry={FIRST}] .cfg-put-back [data-act=yes]")


def choose_file(w, name, body):
    """A press of Put back from a file, and the file given to the browser's file chooser it opens."""
    with w.page.expect_file_chooser() as chooser:
        w.page.click("#cfg-file-open")
    chooser.value.set_files([{"name": name, "mimeType": "application/json", "buffer": body}])


def history_file(w, width):
    history(w, width)
    choose_file(w, "penguinslicer-6238-2026-12-15.json", json.dumps(OWN_FILE).encode())
    w.page.wait_for_selector("#cfg-body .cfg-fromfile [data-act=yes]")


def history_file_done(w, width):
    history_file(w, width)
    w.page.click("#cfg-body .cfg-fromfile [data-act=yes]")
    w.page.wait_for_selector("#cfg-body .cfg-top .msg")
    w.page.wait_for_selector("#cfg-body .cfg-entry >> text=from the file")


def history_file_refused(w, width):
    history(w, width)
    choose_file(w, "robot-parts.csv", b"name,count\nBracket,4\n")
    w.page.wait_for_selector("#cfg-body .cfg-file-box .msg")


SCREENS = [
    ("history", "several-history", "Put back from a file, the entries newest first with Download and Put back", history),
    ("history-one", "one-history", "the History with one printer", history_one),
    ("history-empty", "none-history-empty", "No changes yet.", history_empty),
    ("history-download", "several-history-download", "Saved <file> to this computer.", history_download),
    ("history-put-back", None, "Put back's question in place under the entry", history_put_back),
    ("history-file", "several-history-file", "the file's question, Put back or Replace", history_file),
    ("history-file-done", "several-history-file-done", "the entry Put back from a file made", history_file_done),
    ("history-file-refused", "several-history-file-refused", "a file that is not a PenguinSlicer configuration", history_file_refused),
]
