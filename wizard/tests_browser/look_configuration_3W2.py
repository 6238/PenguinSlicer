"""Unit 3W2's screens for make -C wizard look-configuration (look_configuration.py says the form):
advanced settings' two tabs, the Filament tab and Save as profile, on the plate outside the area.
The screens to draw are 3W2's rows of config_screens_stage3.py, each (name, the mockup's picture's
name or None, what it shows, reach). The configuration is kept by the fake front server, so that
Save as profile can be saved and refused."""


def advanced(w, width):
    """Advanced settings open over the Settings step on the built-in default (PETG · Structural)."""
    w.server.keep_configuration()
    w.set({"step": "settings"})
    w.until("return document.querySelectorAll('#p-filament ~ .pick-list .pick-item').length > 0;")
    w.page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    w.page.wait_for_selector("#advanced:not([hidden]) .adv-area .adv-row")


def filament_changed(w, width):
    """The Filament tab with a nozzle temperature changed for the High Flow nozzle."""
    advanced(w, width)
    w.page.click("#adv-kind-filament")
    w.page.wait_for_selector("#adv-nozzle_temperature")
    w.page.fill("#adv-nozzle_temperature", "280")
    w.page.press("#adv-nozzle_temperature", "Tab")
    w.page.wait_for_selector("#adv-row-nozzle_temperature.changed")


def save_dialog(w, width):
    filament_changed(w, width)
    w.page.click("#adv-save-as")
    w.page.wait_for_selector("#adv-save-dialog:not([hidden])")


def save_refused(w, width):
    save_dialog(w, width)
    w.page.fill("#adv-save-name", "Warm")
    w.page.fill("#adv-save-purpose", "a warmer nozzle")
    w.server.refuse_configuration("PUT", "/api/configuration", "configuration-invalid.json")
    w.page.click("#adv-save-go")
    w.page.wait_for_selector("#adv-save-dialog .msg.error")


SCREENS = [
    ("adv", "several-adv", "Advanced settings' two tabs, on Print settings", advanced),
    ("adv-filament", None, "The Filament tab: a nozzle temperature changed, its line for the flow and the range note", filament_changed),
    ("adv-save", "several-adv-save", "Save as profile", save_dialog),
    ("save-refused", "several-save-refused", "A save refused by the slice service's check, said as a failure of the service", save_refused),
]
