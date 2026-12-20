"""Unit 3W5's screens for make -C wizard look-configuration (look_configuration.py says the form):
the Send step with the line "The configuration changed after these parts were sliced." and Slice
again, beside the mockup's send-config-changed, of which no picture was drawn, and the Preview
step's result with the same line (unit 3J). Each row (name, the mockup's picture's name or None,
what it shows, reach)."""
from tests_browser.fake_front_server import built_in_default_answer
from tests_browser.test_preview_step import open_preview
from tests_browser.test_result_send import sliced_stream


def sliced_then_changed(w, width, step):
    server = w.server
    sliced_stream(server)
    # (the Preview step's own wizard, on the same page, the parts chosen and laid out)
    v = open_preview(w.page, server, width=width)
    v.until("return wizard.slicing.model().kind === 'done';")
    if step == "send":
        v.page.click("#btn-next")
        v.until("return wizard.store.get().step === 'send';")
    edited = {**built_in_default_answer(), "revision": "r-2"}
    for filament in edited["configuration"]["filaments"]:
        for profile in filament["profiles"]:
            profile["overrides"] = {**(profile.get("overrides") or {}), "wall_loops": "5"}
    server.configuration_new = edited
    v.run("await wizard.panel.reloadConfiguration();")
    where = "#send-printer" if step == "send" else "#preview-stats"
    v.until(f"return document.querySelector('{where} .config-changed') !== null;")


def send_config_changed(w, width):
    sliced_then_changed(w, width, "send")


def preview_config_changed(w, width):
    sliced_then_changed(w, width, "preview")


SCREENS = [
    ("send-config-changed", None, "the Send step with the line of a configuration changed after the slice, and Slice again",
     send_config_changed),
    ("preview-config-changed", None, "the Preview step's result with the same line under its figures, and Slice again",
     preview_config_changed),
]
