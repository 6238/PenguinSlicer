"""The merge's property (`make test-properties`): any split of a whole report into a whole
report plus changes merges back to it (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Tests, by level").

A report is drawn with nested objects and lists of objects with ids, as the AMS's units and
trays are; each of its leaves (a value, a list without ids, an empty object) and each entry of
a list with ids is given to one of the pieces, and each piece is the part of the report that
holds what it was given. The first piece is sent as a whole report (`msg` 0), the rest as
changes (`msg` 1). Entries of one list that arrive in different messages are not kept in the
report's order (an entry first named in a later message is added after the others), so lists
with ids are compared by id."""

import json

import pytest
from hypothesis import HealthCheck, Phase, given, settings
from hypothesis import strategies as st

from penguin_delivery_connector import printer_report

pytestmark = pytest.mark.properties

SETTINGS = settings(deadline=None, derandomize=True, database=None, max_examples=120,
                    report_multiple_bugs=False, phases=(Phase.explicit, Phase.generate),
                    suppress_health_check=[HealthCheck.too_slow])

KEYS = st.sampled_from(['a', 'b', 'c', 'ams', 'tray', 'hms', 'info', 'device', 'temp'])
SCALARS = st.one_of(st.integers(-5, 300), st.text('xyz0', max_size=3), st.booleans(),
                    st.none())


def id_lists(children):
    return st.lists(children, min_size=1, max_size=4).map(
        lambda entries: [{**entry, 'id': str(place)} for place, entry in enumerate(entries)])


OBJECTS = st.recursive(
    st.dictionaries(KEYS, SCALARS, max_size=3),
    lambda children: st.dictionaries(
        KEYS, st.one_of(SCALARS, children, id_lists(children),
                        st.lists(SCALARS, max_size=3)), max_size=4),
    max_leaves=25)


def _with_ids(value):
    return isinstance(value, list) and value and all(
        isinstance(entry, dict) and 'id' in entry for entry in value)


def split(value, choose):
    """The pieces (index -> part) holding `value`'s leaves, each leaf at the piece `choose()`
    names. Every object of `value` is in each piece that holds a leaf of it."""
    pieces = {}
    if not value:
        pieces[choose()] = {}
        return pieces
    for key, child in value.items():
        if isinstance(child, dict) and child:
            for place, part in split(child, choose).items():
                pieces.setdefault(place, {})[key] = part
        elif _with_ids(child):
            for entry in child:
                rest = {k: v for k, v in entry.items() if k != 'id'}
                if not rest:
                    parts = {choose(): {}}
                else:
                    parts = split(rest, choose)
                for place, part in parts.items():
                    pieces.setdefault(place, {}).setdefault(key, []).append(
                        {'id': entry['id'], **part})
        else:
            pieces.setdefault(choose(), {})[key] = child
    return pieces


def canonical(value):
    if isinstance(value, dict):
        return {key: canonical(child) for key, child in value.items()}
    if _with_ids(value):
        return sorted((canonical(entry) for entry in value), key=lambda e: e['id'])
    if isinstance(value, list):
        return [canonical(entry) for entry in value]
    return value


@SETTINGS
@given(report=OBJECTS, places=st.lists(st.integers(0, 3), min_size=1, max_size=200))
def test_any_split_of_a_whole_report_into_a_whole_one_and_changes_merges_back(report, places):
    draws = iter(places * 50)
    pieces = split(report, lambda: next(draws))
    order = sorted(pieces)
    merged = printer_report.Merged()
    for number, place in enumerate([0] + [p for p in order if p != 0]):
        part = pieces.get(place, {})
        msg = printer_report.WHOLE if number == 0 else printer_report.CHANGES
        merged.take(json.dumps({'print': {**part, 'command': 'push_status',
                                          'msg': msg}}).encode())
    got = {key: value for key, value in merged.print.items() if key not in ('command', 'msg')}
    assert canonical(got) == canonical(report)
