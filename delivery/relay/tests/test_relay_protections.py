"""The relay's protections that hold only when two writers cross (the stage 2 review's F4 to F7):
the first write of a record (`if_absent`), a removal's conditional write against a removal or an
expiry that came first, a job handed only to the printer's own printer connector, and each half
of the start gate against a removed printer, across the two relays of a deploy.

Two relays share one store (`Bench.restarted`, as during a deploy's overlap). A store that runs
the other relay's call at the moment one relay is about to write (`Crossing`) puts the events in
the exact order each protection exists for, with no thread and no real time."""

import json

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import printer_records as prc

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, SAM, Bench, MemoryStore

ADDITION = 'c' + '0123456789abcdef'
VALUES = {'serial': '0938TESTPRINTR7', 'address': '192.168.1.52', 'access_code': '73915820'}
SECOND = 'd' + '1' * 16
SETTINGS = RelaySettings(end_settle_s=0.0, changes_per_minute=1000)


class Crossing(MemoryStore):
    """A store that, at the first write `when(name, if_marker, if_absent)` holds true, first
    runs `then()` (another relay's call), once, and only then makes the write asked."""

    def __init__(self):
        super().__init__()
        self.when = self.then = None
        self.crossed = False

    def cross(self, when, then):
        self.when, self.then, self.crossed = when, then, False

    def put(self, name, data, *, if_marker=None, if_absent=False):
        if self.when is not None and self.when(name, if_marker, if_absent):
            then, self.when, self.then = self.then, None, None
            then()
            self.crossed = True
        return super().put(name, data, if_marker=if_marker, if_absent=if_absent)


def two_relays():
    """Relay `a` paired with its printer and synced; relay `b` on the same store, heard from
    the same printer connector (as during a deploy's overlap); both writing history."""
    store = Crossing()
    a = Bench(store=store, settings=SETTINGS).paired()
    b = a.restarted()
    assert b.sync().status_code == 200
    histories = {'a': [], 'b': []}
    for key, bench in (('a', a), ('b', b)):
        bench.relay.history = lambda group, user, entry, lines, key=key: \
            histories[key].append((user, entry, lines)) or True
    return store, a, b, histories


def printer_path(printer_id):
    return prc.printer_name(GROUP, printer_id)


# -- F4: the first write of a record ----------------------------------------------------------

def test_an_addition_made_twice_at_once_through_two_relays_keeps_the_first_record_written():
    store, a, b, _ = two_relays()
    printer_id = prc.printer_id_for(GROUP, ADDITION)
    winner = []

    def b_adds_first():
        winner.append(b.relay.add_printer(SAM, CONNECTOR, 'Bench H2S', VALUES, ADDITION))

    # Relay a has read no record of the addition; relay b's write lands before a's own.
    store.cross(lambda name, _m, absent: absent and name == printer_path(printer_id), b_adds_first)
    loser = a.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', VALUES, ADDITION)
    assert store.crossed and winner[0].status == 202
    assert loser.status == 202 and loser.body['printer'] == printer_id
    record = store.json(printer_path(printer_id))
    assert (record['name'], record['added_by']['name']) == ('Bench H2S', SAM.user_name)
    assert store.list(prc.printers_prefix(GROUP)).count(printer_path(printer_id)) == 1


# -- F5: a removal's conditional write -----------------------------------------------------------

def test_two_removals_of_one_printer_through_two_relays_keep_the_first_remover_and_one_history_line():
    store, a, b, histories = two_relays()
    printer_id = a.printer_id
    first = []

    def b_removes_first():
        first.append(b.relay.remove_printer(SAM, printer_id))

    # Relay a read the record `added`; relay b's whole removal lands before a's write.
    store.cross(lambda name, marker, _a: marker is not None and name == printer_path(printer_id),
                b_removes_first)
    second = a.relay.remove_printer(ALEX, printer_id)
    assert store.crossed and first[0].body == {'removed': True}
    assert second.body == {'removed': False}
    record = store.json(printer_path(printer_id))
    assert record['removed_by']['name'] == SAM.user_name
    entries = histories['a'] + histories['b']
    assert len(entries) == 1 and entries[0][0]['name'] == SAM.user_name, entries


def test_a_removal_crossing_an_additions_expiry_leaves_the_addition_not_added():
    store, a, _b, _ = two_relays()
    answer = a.relay.add_printer(ALEX, CONNECTOR, 'Garage H2S', VALUES, ADDITION)
    printer_id = answer.body['printer']
    assert store.json(printer_path(printer_id))['state'] == 'adding'

    def expired_first():
        # The addition's 10 minutes pass with no result, and the relay's round ends it
        # between the removal's read of the record and its write.
        a.clock.advance(a.relay.settings.connection_change_hold_s + 1)
        a.relay.tick()
        assert store.json(printer_path(printer_id))['result'] == 'not_added'

    store.cross(lambda name, marker, _a: marker is not None and name == printer_path(printer_id),
                expired_first)
    removed = a.relay.remove_printer(ALEX, printer_id)
    assert store.crossed and removed.body == {'removed': False}
    record = store.json(printer_path(printer_id))
    assert record['result'] == 'not_added' and record['removed_by'] is None, record


# -- F6: a job only from the printer's own printer connector ---------------------------------------

def test_a_second_printer_connector_listing_the_firsts_printer_is_handed_no_job():
    bench = Bench(settings=SETTINGS).paired()
    first_token = bench.token
    job = bench.send()
    assert bench.offer(code='C7NRE0H8', connector=SECOND).status_code == 404
    assert bench.relay.pair_connector(ALEX, 'C7NRE0H8', 'Garage').status == 201
    assert bench.offer(code='C7NRE0H8', connector=SECOND).status_code == 200
    second_token = bench.token
    # The second printer connector lists the first's printer, free, under its own token.
    answer = bench.sync(IDLE, token=second_token)
    assert answer.status_code == 200 and answer.get_json().get('job') is None
    [line] = bench.log.events('printer_listed_by_other_connector')
    assert (line['connector'], line['printer']) == (SECOND, bench.printer_id)
    assert bench.sync(IDLE, token=first_token).get_json()['job']['id'] == job


# -- F7: each half of the start gate against a removed printer ------------------------------------

def collected_on(bench):
    """A delivery job sent and collected by the printer connector, its file uploaded."""
    job = bench.collected()
    bench.uploading(job)
    return job


def test_the_gate_of_the_other_relay_refuses_once_the_printer_record_says_removing():
    """Relay a wrote the printer record `removing` and has not yet ended its jobs; the start
    gate is asked of relay b in that window: its read of the printer record refuses."""
    store, a, _b, _ = two_relays()
    job = collected_on(a)
    b = a.restarted()                       # the deploy's new relay, reading the job anew
    record = store.json(printer_path(a.printer_id))
    record.update(state='removing', why='removed', removed_by=prc.user(SAM))
    MemoryStore.put(store, printer_path(a.printer_id), json.dumps(record).encode())
    assert b.start(job).get_json()['start'] is False
    assert a.record(job).get('start_allowed_to') is None


def test_a_grant_racing_the_jobs_ending_by_a_removal_is_refused_at_its_conditional_write():
    """The start gate of relay b found the printer `added`; relay a's removal ends the job
    between b's read of the job's record and its write: b's write fails, and the record read
    again says the job was ended by the removal, so no start is granted."""
    store, a, _b, _ = two_relays()
    job = collected_on(a)
    b = a.restarted()                       # the deploy's new relay, reading the job anew
    jobs = f'printer/deliveries/{GROUP}/{job}.json'
    store.cross(lambda name, marker, _a: marker is not None and name == jobs,
                lambda: a.relay.remove_printer(SAM, a.printer_id))
    answer = b.start(job).get_json()
    assert store.crossed and answer['start'] is False
    record = a.record(job)
    assert record.get('printer_removed') and record.get('start_allowed_to') is None, record


def test_the_crossing_store_runs_its_call_once():
    store = Crossing()
    seen = []
    store.cross(lambda name, _m, _a: name == 'printer/x.json', lambda: seen.append(1))
    store.put('printer/x.json', b'{}')
    store.put('printer/x.json', b'{}')
    assert seen == [1] and store.crossed
