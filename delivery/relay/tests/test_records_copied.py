"""`records.copied`, the relay's copy of what it keeps: equal to `copy.deepcopy`'s for every
kind of record, sharing nothing with what it copies, and `copy.deepcopy` itself for what
`marshal` does not take."""

import copy
import enum
import glob
import json
import os

import pytest

from penguin_delivery_relay import printer_reading, records

from service_fakes import ALEX, EXAMPLES, Bench

#: The contract's example of every record the relay keeps, and of what a sync brings it.
KEPT = sorted(
    path for pattern in ('relay-caller/*record*.json', 'relay-caller/paired-printer*.json',
                         'connector-relay/sync-body*.json')
    for path in glob.glob(os.path.join(EXAMPLES, *pattern.split('/'))))


def same(made, original):
    """Equal in value and in type all the way down, no list or object of it shared."""
    assert type(made) is type(original)
    if isinstance(original, dict):
        assert made is not original and list(made) == list(original)
        for key in original:
            same(made[key], original[key])
    elif isinstance(original, list):
        assert made is not original and len(made) == len(original)
        for one, other in zip(made, original):
            same(one, other)
    else:
        assert made == original


def spoil(document):
    """Change every object and list of it, in place."""
    for value in list(document.values() if isinstance(document, dict) else document):
        if isinstance(value, (dict, list)):
            spoil(value)
    if isinstance(document, dict):
        document.clear()
        document['spoiled'] = True
    else:
        document[:] = ['spoiled']


@pytest.mark.parametrize('path', KEPT, ids=[os.path.basename(path) for path in KEPT])
def test_a_copy_of_each_kind_of_record_equals_a_deep_copy(path):
    with open(path, encoding='utf-8') as handle:
        record = json.load(handle)
    made = records.copied(record)
    same(made, record)
    assert made == copy.deepcopy(record)
    before = json.dumps(record)
    spoil(made)
    assert json.dumps(record) == before


def test_every_kind_of_record_has_an_example():
    names = ' '.join(os.path.basename(path) for path in KEPT)
    for kind in ('connector-record', 'printer-record', 'delivery-record', 'paired-printer-record',
                 'sync-body'):
        assert kind in names


@pytest.mark.parametrize('value', [None, True, 0, 1 << 70, -0.5, 'é \ud800', '', {}, []])
def test_a_copy_of_any_json_value_is_that_value(value):
    same(records.copied({'at': [value]}), {'at': [value]})


class Word(str, enum.Enum):
    GOING = 'going'


def test_what_marshal_does_not_take_is_copied_deeply_all_the_same():
    """An object of the relay's own, and a value of a class built on a plain one, which must
    not come back as the plain one."""
    document = {'marks': printer_reading.Seen(), 'word': Word.GOING, 'at': [1]}
    made = records.copied(document)
    assert type(made['marks']) is printer_reading.Seen
    assert vars(made['marks']) == vars(document['marks'])
    assert made['marks'] is not document['marks'] and made['at'] is not document['at']
    assert made['word'] is Word.GOING


def test_nothing_the_relay_gives_out_can_change_what_it_holds():
    """A caller that changes every answer it was given, during a print and after its end,
    changes neither the relay's records in memory nor its next answers."""
    bench = Bench()
    bench.paired()
    job = bench.printing()
    relay = bench.relay

    def asked():
        given = [relay.printers(ALEX).body, relay.printer(ALEX).body,
                 relay.delivery(ALEX, job).body, relay._fresh_printer(ALEX.group, bench.printer_id),
                 relay._printer_record(ALEX.group, bench.printer_id),
                 relay._paired_view(ALEX.group, bench.printer_id)]
        heard = []
        subscription = relay.subscribe(ALEX, job, heard.append)
        given.append(subscription.first)
        subscription.close()
        return given

    def held():
        group = relay._groups[ALEX.group]
        return json.dumps([group.printers, group.connectors,
                           [relay._deliveries[delivery].record for delivery in sorted(group.deliveries)]],
                          sort_keys=True)

    for _moment in ('printing', 'ended'):
        answers, before = asked(), held()
        kept = copy.deepcopy(answers)
        for answer in answers:
            spoil(answer)
        assert held() == before
        assert asked() == kept
        bench.finish(job)
