"""The printer connector's frames and class (docs/specs/2026-12-15-sentry-design-details.md,
"The printer connector's frames and class"): a frame is kept only when its module is one of the
served connector version's `names.json` and its line a whole number under 100,000, else dropped
and counted; a kind `names.json` does not name is `other`; the title is built from what is kept
alone."""

from types import SimpleNamespace

from sentry_helpers import routed

SERVED = SimpleNamespace(known_functions=frozenset({"run_loop:sync"}),
                         known_classes=frozenset({"Panic", "RelayError"}))


def test_a_connectors_place_is_kept_for_a_module_of_its_own(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock, connector=SERVED)
    for trace in ("run_loop:1330", "run_loop:7", "PLANTED:7", "run_loop:100000",
                  "run_loop:sync:12 > run_loop:sync:13"):
        log.write_as("connector", "error", verified=True, connector="c1", level="error",
                     kind="Panic", trace=trace, message="m")
        clock.advance(8 * 86400)                       # each a new fault, not a repeat
    assert [(event["message"], event["fingerprint"][-1]) for event in sentry_sent] == [
        ("Printer connector failed: Panic in run_loop line 1330 (printer connector)",
         "run_loop:1330"),
        ("Printer connector failed: Panic in run_loop line 7 (printer connector)", "run_loop:7"),
        *[("Printer connector failed: Panic in unknown (printer connector)", "unknown:unknown")] * 3]
    assert sentry_sent[0]["extra"]["frames"] == [
        {"file": "run_loop", "line": 1330, "function": "unknown"}]
    assert [event["extra"]["frames_dropped"] for event in sentry_sent] == [0, 0, 1, 1, 1]
    assert all("trace" not in event["extra"] and "kind" not in event["extra"]
               for event in sentry_sent)
    assert "PLANTED" not in repr(sentry_sent)


def test_a_kind_the_connectors_code_does_not_name_is_other(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock, connector=SERVED)
    for kind in ("PLANTED-PART-7f3a", "RelayError"):
        log.write_as("connector", "error", verified=True, connector="c1", level="error",
                     kind=kind, trace="run_loop:1", message="m")
        clock.advance(8 * 86400)
    assert [event["extra"]["exception_class"] for event in sentry_sent] == ["other", "RelayError"]
    assert "PLANTED" not in repr(sentry_sent)


def test_with_no_connector_version_served_nothing_a_connector_says_is_kept(
        tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock, connector=None)
    log.write_as("connector", "error", verified=True, connector="c1", level="error",
                 kind="Panic", trace="run_loop:1", message="m")
    assert [event["message"] for event in sentry_sent] == [
        "Printer connector failed: other in unknown (printer connector)"]
