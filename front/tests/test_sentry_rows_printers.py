"""The rows of the events several printers and other Bambu Lab models add
(docs/specs/2026-12-15-sentry-design-details.md, "The front server's rows", and its "Model not
yet seen"): one line written by hand for each, through a real log and the fake sender. Events
the design gives no row of their own go nowhere: the log keeps them."""

import pytest

from penguin_front import sentry
from sentry_helpers import routed

SIGNED = {"user_key": "u-1"}


def _kinds(sent, lines):
    out = [("error", tuple(event["fingerprint"])) for event in sent]
    out += [("line", line["attributes"]["kind"]) for line in lines]
    return out


ROWS = [
    ("relay", "printer_unknown_to_relay", {"group": "g", "connector": "c1", "printer": "p1"},
     [("error", ("relay", "printer_unknown_to_relay", "p1"))]),
    ("relay", "printer_model_not_yet_seen", {"group": "g", "connector": "c1",
                                             "printer": "p1", "printer_name": "Shop P1S",
                                             "model": "Bambu Lab P1S", "family": "P1"},
     [("error", ("relay", "model_not_yet_seen", "Bambu Lab P1S"))]),
    ("relay", "printer_record_upgraded", {"group": "g", "connector": "c1", "printer": "p1"},
     [("line", "container")]),
    *[("relay", event, {"group": "g", "connector": "c1", "printer": "p1"}, [])
      for event in ("printer_values_asked", "printer_values_dropped",
                    "printer_listed_by_other_connector", "printer_model_disagrees",
                    "printer_model_unlisted", "paired_printer_record_removed",
                    "printer_messages_day", "ask_picture", "picture", "picture_asked",
                    "picture_ended", "picture_given", "picture_dropped")],
    *[("wizard", "failure_report", {"what": what, "step": "send", **SIGNED}, [])
      for what in ("printer_chosen", "catalog_lost_shown", "printer_type_none")],
]


@pytest.mark.parametrize("component,event,fields,expected", ROWS,
                         ids=[f"{r[0]}-{r[1]}-{i}" for i, r in enumerate(ROWS)])
def test_each_new_row_routes_as_the_table_says(tmp_path, clock, sentry_sent, sentry_lines,
                                               component, event, fields, expected):
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as(component, event, **fields)
    assert sorted(_kinds(sentry_sent, sentry_lines)) == sorted(expected)


def test_a_model_not_yet_seen_is_one_error_for_each_model(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    for printer in ("p1", "p2"):
        log.write_as("relay", "printer_model_not_yet_seen", group="g", connector="c1",
                     printer=printer, printer_name="Shop P1S", model="Bambu Lab P1S",
                     family="P1")
    log.write_as("relay", "printer_model_not_yet_seen", group="g", connector="c1",
                 printer="p3", printer_name="Garage A1", model="Bambu Lab A1", family="A1")
    assert [tuple(e["fingerprint"]) for e in sentry_sent] == [
        ("relay", "model_not_yet_seen", "Bambu Lab P1S"),
        ("relay", "model_not_yet_seen", "Bambu Lab A1")]


def test_a_model_not_yet_seen_title_names_the_model_and_the_printer(tmp_path, clock,
                                                                    sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as("relay", "printer_model_not_yet_seen", group="g", connector="c1",
                 printer="p1", printer_name="Shop P1S", model="Bambu Lab P1S", family="P1")
    [event] = sentry_sent
    title = event.get("title") or event.get("message") or str(event)
    assert "Bambu Lab P1S" in str(title) and "Shop P1S" in str(title)


def test_an_unreadable_model_is_fingerprinted_as_unreadable(tmp_path, clock, sentry_sent):
    _sender, log, _said = routed(tmp_path, clock)
    log.write_as("relay", "printer_model_not_yet_seen", group="g", connector="c1",
                 printer="p1", printer_name="x", model="Bambu\nLab <script>", family=None)
    assert [tuple(e["fingerprint"]) for e in sentry_sent] == [
        ("relay", "model_not_yet_seen", "unreadable")]


def test_every_new_event_has_a_row():
    for event in ("printer_unknown_to_relay", "printer_model_not_yet_seen",
                  "printer_record_upgraded", "printer_values_asked", "printer_values_dropped",
                  "printer_listed_by_other_connector", "printer_model_disagrees",
                  "printer_model_unlisted", "paired_printer_record_removed",
                  "printer_messages_day"):
        assert sentry.row_of("relay", event) is not None, event
