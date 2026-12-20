"""Unit 2W1's screens for make -C wizard look-configuration (look_configuration.py says the form):
the gear in the header, the area on Printers with For download, the menu of sections below 480 px,
the question when leaving a form or a task, the task Add a printer type for download, removing one,
another user's save first, and a save refused. The question's screens are drawn over the made-up
section of test_config_area_navigation.py, as the Printers section's own screens are unit 2W2's."""
from tests_browser.fake_front_server import error_report, example
from tests_browser.test_config_area_navigation import A1, MADE_UP, open_area, with_downloads


def gear(w, width):
    w.page.wait_for_selector("#config-open")


def printers(w, width):
    w.server.configuration_new = with_downloads([A1, {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}])
    open_area(w)


def menu(w, width):
    w.run(MADE_UP, 3)
    open_area(w)
    if width < 480:
        w.page.click("#cfg-menu-btn")


def made_up_item(w, width, leave):
    w.run(MADE_UP, 3)
    open_area(w)
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-section=made_up]")
    else:
        w.page.click("#cfg-nav [data-section=made_up]")
    w.page.click("#made_up-item")
    w.page.fill("#made-up-name", "Two")
    w.page.click(leave(width))
    w.page.wait_for_selector("#cfg-body .cfg-ask")


def leave_back(w, width):
    made_up_item(w, width, lambda wd: "#cfg-head .cfg-back" if wd >= 480 else "#cfg-line .cfg-back")


def leave_close(w, width):
    made_up_item(w, width, lambda wd: "#cfg-close")


def leave_task(w, width):
    w.run(MADE_UP, 0)
    open_area(w)
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-section=made_up]")
    else:
        w.page.click("#cfg-nav [data-section=made_up]")
    w.page.click("#made_up-task")
    w.page.fill("#made-up-typed", "Shop")
    w.page.click("#cfg-close")
    w.page.wait_for_selector("#cfg-body .cfg-ask")


def download_add(w, width):
    open_area(w)
    w.page.click("#cfg-add-download")
    w.page.wait_for_selector("#cfg-task-button")


def download_remove(w, width):
    w.server.configuration_new = with_downloads([{"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}])
    open_area(w)
    w.page.click("#cfg-body .cfg-dl-row .cfg-rowlk")


def download_added(w, width):
    open_area(w)
    w.page.click("#cfg-add-download")
    w.server.script("PUT", "/api/configuration", (200, example("wizard-front/configuration-saved.json")))
    w.server.configuration_new = with_downloads([A1])
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .msg.ok")


def conflict(w, width):
    open_area(w)
    w.page.click("#cfg-add-download")
    theirs = with_downloads([{"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}], revision="r9")
    theirs["differences"]["saved"] = {"save": "q7m2c9xk4h8d1v6tz3pa", "by": {"name": "Alex Chen"}, "at": "2026-11-28T20:05:00Z"}
    w.server.script("PUT", "/api/configuration", (409, error_report("front.configuration_changed")))
    w.server.configuration_new = theirs
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .cfg-said .msg.warn")


def refused(w, width):
    open_area(w)
    w.page.click("#cfg-add-download")
    w.server.script("PUT", "/api/configuration", (422, example("wizard-front/configuration-invalid.json")))
    w.page.click("#cfg-task-button")
    w.page.wait_for_selector("#cfg-body .cfg-said .msg.error")


SCREENS = [
    ("gear", None, "The header's configuration line with the gear", gear),
    ("printers", "several-printers", "The area on Printers: the Printers section's own rows are unit 2W2's; For download after them", printers),
    ("area-menu", "several-area-menu", "The sections: the band's menu below 480 px, the list from 480 px", menu),
    ("leave-back", "several-leave-back", "Leaving a form with changes not saved by its back button (a made-up item)", leave_back),
    ("leave-close", "several-leave-close", "Leaving a form with changes not saved by Close (a made-up item)", leave_close),
    ("leave-task", "several-leave-task", "Leaving a task once something was typed, by Close (a made-up task)", leave_task),
    ("download-add", "several-download-add", "The task Add a printer type for download", download_add),
    ("download-added", None, "Printers after Add, with the green message", download_added),
    ("download-remove", "several-download-remove", "Removing a printer type for download: the question in its row", download_remove),
    ("conflict-other", "one-conflict-same", "Another user saved first: the task's message with Save again and Revert", conflict),
    ("save-refused", "several-save-refused", "A save refused by a rule: a failure of the service with Details", refused),
]
