"""The printer connector's frames and class (docs/specs/2026-12-15-sentry-design-details.md,
"The printer connector's frames and class"): the packing reads the connector's code with
`ast`; a frame is kept only when its `module:function` is the connector's and its line a whole
number under 100,000, else dropped and counted; a class neither Python's nor the connector's is
`other`; the title is built from what is kept alone."""

from dataclasses import replace

import penguin_delivery_relay

from front_helpers import environ, make_connector
from penguin_front import connector_files
from penguin_front.settings import Settings
from sentry_helpers import routed

SYNC = '''
class PrinterGone(Exception):
    pass


def run_sync(x):
    return x


class Loop:
    def tick(self):
        pass
'''


def _packed(tmp_path):
    folder = make_connector(tmp_path / "connector")
    (folder / "penguin_delivery_connector" / "sync.py").write_text(SYNC)
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_CONNECTOR_DIR=str(folder)))
    return connector_files.pack(penguin_delivery_relay, settings, bucket=None, log=None)


def test_the_packing_reads_the_connectors_functions_and_classes(tmp_path):
    served = _packed(tmp_path)
    assert {"penguin_delivery_connector.sync:run_sync",
            "penguin_delivery_connector.sync:tick"} <= served.known_functions
    assert "PrinterGone" in served.known_classes and "Loop" in served.known_classes


def test_frames_not_the_connectors_and_lines_out_of_form_are_dropped_and_counted(
        tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock, connector=_packed(tmp_path))
    trace = " > ".join(["…", "PLANTED-PART-7f3a:run:12",
                        "penguin_delivery_connector.sync:Bracket7f3a:3",
                        "bambulabs_api.client:connect:40",
                        "penguin_delivery_connector.sync:run_sync:100000",
                        "penguin_delivery_connector.sync:run_sync:x1",
                        "penguin_delivery_connector.sync:tick:7",
                        "penguin_delivery_connector.sync:run_sync:12"])
    log.write_as("connector", "error", verified=True, connector="c1", level="error",
                 kind="PrinterGone", trace=trace, message="lost", doing="sync")
    [event] = sentry_sent
    frames = event["extra"]["frames"]
    assert frames == [{"file": "penguin_delivery_connector.sync", "line": 7,
                       "function": "tick"},
                      {"file": "penguin_delivery_connector.sync", "line": 12,
                       "function": "run_sync"}]
    assert event["extra"]["frames_dropped"] == 5           # the mark of a cut trace is not one
    assert event["message"] == "Printer connector failed: PrinterGone in run_sync " \
                               "(printer connector)"
    assert event["fingerprint"] == ["connector", "error", "PrinterGone",
                                    "penguin_delivery_connector.sync:run_sync"]
    assert "trace" not in event["extra"] and "kind" not in event["extra"]
    assert "PLANTED" not in repr(event) and "Bracket7f3a" not in repr(event)


def test_the_rust_connectors_place_is_kept_for_a_module_of_its_own(tmp_path, clock, sentry_sent):
    served = replace(_packed(tmp_path), known_functions=frozenset({"run_loop:sync"}),
                     known_classes=frozenset({"Panic"}))
    _sender, log, _said = routed(tmp_path, clock, connector=served)
    for trace in ("run_loop:1330", "run_loop:7", "PLANTED:7", "run_loop:unknown:x"):
        log.write_as("connector", "error", verified=True, connector="c1", level="error",
                     kind="Panic", trace=trace, message="m")
        clock.advance(8 * 86400)
    assert [(event["message"], event["fingerprint"][-1]) for event in sentry_sent] == [
        ("Printer connector failed: Panic in run_loop line 1330 (printer connector)",
         "run_loop:1330"),
        ("Printer connector failed: Panic in run_loop line 7 (printer connector)", "run_loop:7"),
        *[("Printer connector failed: Panic in unknown (printer connector)", "unknown:unknown")] * 2]
    assert sentry_sent[0]["extra"]["frames"] == [
        {"file": "run_loop", "line": 1330, "function": "unknown"}]


def test_a_class_neither_pythons_nor_the_connectors_is_other(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock, connector=_packed(tmp_path))
    for kind in ("PLANTED-PART-7f3a", "ValueError", "Loop"):
        log.write_as("connector", "error", verified=True, connector="c1", level="error",
                     kind=kind, trace="penguin_delivery_connector.sync:run_sync:1",
                     message="m")
        clock.advance(8 * 86400)                       # each a new fault, not a repeat
    assert [event["extra"]["exception_class"] for event in sentry_sent] == \
        ["other", "ValueError", "Loop"]
    assert "PLANTED" not in repr(sentry_sent)
