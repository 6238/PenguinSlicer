"""Stand-ins for what the front server supplies the contract's Relay (contracts/relay-caller.md,
"What the front server supplies"): a store in memory that can be made to fail, sliced files
in memory, a clock the test moves, and a list as the log. Plus a bench that drives a relay
through its calls and its connector routes, and the check that an answer has the shape of the
page's example file.

Nothing here touches a socket, a file outside pytest's tmp_path, or the real clock.
"""

import dataclasses
import hashlib
import json
import os
import threading
from datetime import datetime, timezone

from penguin_delivery_relay import (Asker, ConditionFailed, NotFound, Relay, RelaySettings,
                                    SecretKeys, SlicedFile, SlicedFileGone, StoreUnavailable)
from penguin_delivery_relay import outage, printer_records
from penguin_delivery_relay.abilities import RELAYS
from penguin_delivery_relay.printer_reading import STAGES
from penguin_delivery_relay.store import check_name, marker_of

EXAMPLES = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..',
                                         'contracts', 'examples'))

#: The ids of the examples' story: the group 6238 (Popcorn Penguins), its printer Shop H2S,
#: Alex Chen and Sam Rivera.
GROUP = '61a9c0d2e4b7f80012345678'
OTHER_GROUP = '72b0d1e3f5c8a90123456789'
#: The examples' connector id: `d` and sixteen hexadecimal digits, as the contract says.
CONNECTOR = 'd3f8a61c09b27e450'
EXAMPLES_CONNECTOR = CONNECTOR
OTHER_CONNECTOR = 'd0000000000000a1'
ALEX = Asker('5f0c2a9e1b7d4c3a8e6f1234', 'Alex Chen', GROUP)
SAM = Asker('6a1d3b0f2c8e5d4b9f7a2345', 'Sam Rivera', GROUP)
ALEX_ELSEWHERE = Asker(ALEX.user_key, ALEX.user_name, OTHER_GROUP)
CODE = 'B6MQDN77'
KEY = b'k' * 32
OLD_KEY = b'o' * 32
#: The code id and build time the bench's connector names in its User-Agent.
CODE_OF = 'fd9f31483dc2'
BUILD_TIME = '2026-12-05T22:03:11Z'
#: The bench's connector names its code and lists every ability the relay lists, as a
#: connector of the current code does; a test of a connector lacking them sends its own headers.
AGENT = {'User-Agent': f'penguinslicer-connector/{CODE_OF} (built {BUILD_TIME})',
         'X-PenguinSlicer-Abilities': ','.join(sorted(RELAYS))}
#: A connector of before the print stop: every ability but `print_stop`.
NO_STOP_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
    sorted(name for name in RELAYS if name != 'print_stop'))})
#: 2026-11-28T18:12:30Z, the moment of the examples' send.
START = datetime(2026, 11, 28, 18, 12, 30, tzinfo=timezone.utc).timestamp()

IDLE = {'state': 'idle', 'file': '', 'percent': None, 'remaining_min': None,
        'layer': 0, 'layers': 0, 'error': None,
        'printer': {'model': 'H2S', 'name': 'Shop H2S', 'serial': '01P00A'}}


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as handle:
        return json.load(handle)


def with_ending(printer, ended, *, you=False, layer=None, total_layers=None, fault=None,
                stopped_by=None, ended_at=None, ended_after=None, age=0, delivery=None):
    """`printer` (a printer object of an example) with the `last_ending` of its `last_print`,
    a delivery job's, as the relay gives it."""
    last = printer['last_print']
    job = delivery or last['delivery']
    printer = dict(printer)
    printer['last_ending'] = {
        'id': job, 'ended': ended, 'from_penguinslicer': True,
        'sender': {'name': last['sender']['name'], 'you': you},
        'description': last['description'], 'delivery': job, 'stopped_by': stopped_by,
        'printer_fault': fault, 'layer': layer, 'total_layers': total_layers,
        'ended_at': ended_at or last['ended_at'], 'ended_after': ended_after,
        'ended_age_s': age}
    return printer


def running(file, percent=38, *, layer=76, layers=200, remaining=33, stage='printing'):
    return dict(IDLE, state='running', file=file, job_name=file, percent=percent,
                remaining_min=remaining, layer=layer, layers=layers, stage=stage,
                stage_label='Printing')


#: The printer's main state behind each of the connector's states, and a serial number whose
#: first three characters name the H2S's fault table (the rest invented).
MAIN_STATES = {'idle': 'IDLE', 'running': 'RUNNING', 'paused': 'PAUSE', 'finished': 'FINISH',
               'error': 'FAILED'}
H2S_SERIAL = '0930000A0000001'
_STAGE_NUMBERS = {}
for _number, _row in sorted(STAGES.items(), reverse=True):
    _STAGE_NUMBERS[_row.name] = _number


def reported(snapshot):
    """A snapshot written as the connector of this version sends it: with the printer's
    report (`printer_report`) that its fields come from, as a connector that lists
    `fault_codes` passes it on. A snapshot that already carries a report is left as it is.
    The error text of the previous form becomes the error of the print or a health report."""
    if 'printer_report' in snapshot or not snapshot:
        return snapshot
    report = {'gcode_state': MAIN_STATES.get(snapshot.get('state'), 'IDLE'),
              'print_error': 0, 'hms': []}
    for key, field_name in (('percent', 'mc_percent'), ('layer', 'layer_num'),
                            ('layers', 'total_layer_num'), ('remaining_min', 'mc_remaining_time')):
        if snapshot.get(key) is not None:
            report[field_name] = snapshot[key]
    if snapshot.get('stage') in _STAGE_NUMBERS:
        report['stg_cur'] = _STAGE_NUMBERS[snapshot['stage']]
    if snapshot.get('job_name') or snapshot.get('file'):
        report['subtask_name'] = snapshot.get('job_name') or snapshot.get('file')
    error = snapshot.get('error') or ''
    if error.startswith('PRINT_ERROR_'):
        report['print_error'] = int(error[len('PRINT_ERROR_'):], 16)
    elif error.startswith('HMS_'):
        parts = error[len('HMS_'):].split('_')
        report['hms'] = [{'attr': int(parts[0] + parts[1], 16),
                          'code': int(parts[2] + parts[3], 16)}]
    printer = dict(snapshot.get('printer') or IDLE['printer'], serial=H2S_SERIAL)
    return dict(snapshot, printer=printer, printer_report=report, printer_report_cut=False)


def printers_body(snapshot, printer_id, progress=None, *, reports=True):
    """A snapshot as the one printer's entry of a sync body of `several_printers`: the
    connector's `boot`, `os`, `hold` and `connection_change` (as an entry of
    `connection_changes`) taken to the top level, the descriptive `printer` flattened into
    `model`, `found_by` and `found_age_s`, and the printer's id (`printers` empty while there
    is none). `reports` writes the printer's report in, as a connector of this version passes
    it on (`reported`). Anything that is not an object is sent as it is."""
    if not isinstance(snapshot, dict):
        return snapshot
    entry = dict(reported(snapshot) if reports else snapshot)
    body = {key: entry.pop(key) for key in ('boot', 'os', 'hold') if key in entry}
    change = entry.pop('connection_change', None)
    body['connection_changes'] = [] if change is None else [
        dict(change, printer=printer_id, existing=None) if isinstance(change, dict)
        else change]
    body['checking'] = []
    named = entry.pop('printer', None)
    if isinstance(named, dict):
        for key in ('model', 'found_by', 'found_age_s'):
            if key in named:
                entry[key] = named[key]
    if progress is not None:
        entry['job_progress'] = progress
    entry['printer'] = printer_id
    body['printers'] = [entry] if printer_id is not None else []
    return body


def sliced_file(slice_id='5e2b8c19', *, user=ALEX, name='Gusset_Plate-20261128-1205.gcode.3mf',
                data=b'sliced file bytes', description='8 instances of Gusset Plate'):
    return SlicedFile(slice=slice_id, user_key=user.user_key, file=name,
                      size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                      description=description)


def same_shape(actual, expected, where='answer'):
    """The same keys at every level, and the same kind of value wherever both are not null
    (a number for a number). Raises AssertionError naming the first difference."""
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f'{where}: {actual!r:.80} is not an object'
        assert set(actual) == set(expected), (
            f'{where}: keys differ: missing {sorted(set(expected) - set(actual))}, '
            f'extra {sorted(set(actual) - set(expected))}')
        for key in expected:
            same_shape(actual[key], expected[key], f'{where}.{key}')
        return
    if actual is None or expected is None:
        return
    if isinstance(expected, bool) or isinstance(actual, bool):
        assert isinstance(actual, bool) and isinstance(expected, bool), \
            f'{where}: {actual!r} against {expected!r}'
        return
    if isinstance(expected, (int, float)):
        assert isinstance(actual, (int, float)), f'{where}: {actual!r} is not a number'
        return
    assert type(actual) is type(expected), f'{where}: {actual!r:.60} against {expected!r:.60}'


class Clock:
    """The front server's clock, moved by the test: `now()`, `sleep(seconds, stop)` and
    `wake()`. A sleeper waits for the test to move the clock past its deadline, or for its
    stop event; the real wait has a ceiling that fails the test when it is reached."""

    CEILING_S = 10.0

    def __init__(self, now=START):
        self._now = now
        self._changed = threading.Condition()
        self.sleepers = 0
        self.calls = 0

    def now(self):
        return self._now

    def advance(self, seconds):
        with self._changed:
            self._now += seconds
            self._changed.notify_all()

    def wake(self):
        with self._changed:
            self._changed.notify_all()

    def round(self, seconds):
        """Move the clock and wait until a sleeper has slept again: one round of a loop
        that sleeps on this clock has run."""
        with self._changed:
            calls = self.calls
            self._now += seconds
            self._changed.notify_all()
            if not self._changed.wait_for(lambda: self.calls > calls, self.CEILING_S):
                raise AssertionError('no sleeper slept again after the clock moved')

    def sleep(self, seconds, stop):
        with self._changed:
            deadline = self._now + seconds
            self.calls += 1
            self.sleepers += 1
            self._changed.notify_all()
            try:
                if not self._changed.wait_for(
                        lambda: stop.is_set() or self._now >= deadline, self.CEILING_S):
                    raise AssertionError('a sleeper on the fake clock reached its ceiling')
            finally:
                self.sleepers -= 1
                self._changed.notify_all()
            return stop.is_set()

    def wait_for_sleepers(self, count):
        with self._changed:
            if not self._changed.wait_for(lambda: self.sleepers >= count, self.CEILING_S):
                raise AssertionError(f'{count} sleepers never came')


class MemoryStore:
    """A store in memory that meets the contract's table. `failing` makes every method
    raise StoreUnavailable; `fail_writes` only `put` and `delete`."""

    def __init__(self):
        self.records = {}
        self.failing = False
        self.fail_writes = False
        self.writes = []
        self._lock = threading.Lock()

    def _check(self, write=False):
        if self.failing or (write and self.fail_writes):
            raise StoreUnavailable('the fake store is failing')

    def get(self, name):
        check_name(name)
        self._check()
        with self._lock:
            if name not in self.records:
                raise NotFound(name)
            data = self.records[name]
        return data, marker_of(data)

    def put(self, name, data, *, if_marker=None, if_absent=False):
        check_name(name)
        self._check(write=True)
        data = bytes(data)
        with self._lock:
            current = self.records.get(name)
            if if_absent and current is not None:
                raise ConditionFailed(name)
            if if_marker is not None and (current is None or marker_of(current) != if_marker):
                raise ConditionFailed(name)
            self.records[name] = data
            self.writes.append(name)
        return marker_of(data)

    def delete(self, name):
        check_name(name)
        self._check(write=True)
        with self._lock:
            self.records.pop(name, None)

    def list(self, prefix):
        self._check()
        with self._lock:
            return sorted(n for n in self.records if n.startswith(prefix))

    def json(self, name):
        return json.loads(self.records[name])


class Reader:
    def __init__(self, data):
        self.data = data
        self.size_bytes = len(data)
        self.closed = False

    def chunks(self):
        for start in range(0, len(self.data), 4):
            yield self.data[start:start + 4]

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class SlicedFiles:
    """The caller's sliced files: `files[(user_key, slice)] = bytes`; each slice ended at
    `slice_ended[slice]` (START by default); kept two hours after the later of its slice's
    end and its last print's end, never while a print of it is live."""

    KEEP_S = 7200

    def __init__(self, clock):
        self.clock = clock
        self.files = {}
        self.slice_ended = {}
        self.gone = set()
        self.failing = False
        self.opened = []
        self.expiry_calls = []

    def add(self, sliced, data=b'sliced file bytes'):
        self.files[(sliced.user_key, sliced.slice)] = data

    def open(self, user_key, slice_id):
        if self.failing:
            raise StoreUnavailable('the fake sliced files are failing')
        if slice_id in self.gone or (user_key, slice_id) not in self.files:
            raise SlicedFileGone(slice_id)
        reader = Reader(self.files[(user_key, slice_id)])
        self.opened.append(reader)
        return reader

    def expiry(self, user_key, slice_id, *, print_live, last_print_ended_at):
        self.expiry_calls.append((user_key, slice_id, print_live, last_print_ended_at))
        if self.failing:
            raise StoreUnavailable('the fake sliced files are failing')
        if print_live:
            return {'slice': slice_id, 'expires_at': None, 'expires_in_s': None}
        base = max(self.slice_ended.get(slice_id, START), last_print_ended_at or 0)
        due = base + self.KEEP_S
        now = self.clock.now()
        if due <= now:
            return None
        stamp = datetime.fromtimestamp(int(due), tz=timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        return {'slice': slice_id, 'expires_at': stamp, 'expires_in_s': int(due - now)}


class Log(list):
    """The caller's log function. `once(event, action)` runs `action` the next time the
    relay writes that event's line, at the moment it writes it: a test puts something
    between two steps of the relay without threads."""

    def __init__(self):
        super().__init__()
        self._once = {}

    def once(self, event, action):
        self._once[event] = action

    def __call__(self, component, event, fields):
        self.append((component, event, dict(fields)))
        action = self._once.pop(event, None)
        if action is not None:
            action()

    def events(self, event):
        return [fields for _component, name, fields in self if name == event]


class Bench:
    """One relay on fakes, and its connector driven through `connector_app`. With no
    settings given, an end with no sign of a stop is read at once (`end_settle_s` 0): its
    hold is tested on its own (test_relay_end_settle.py), where the settle's time passes; and
    Unless `overlap` is given, there is no overlap after the start (`overlap_s` 0, whatever
    the settings say): the relay holds what it read, as the store's only writer, and the
    overlap is tested on its own (test_relay_two_relays.py)."""

    def __init__(self, *, store=None, clock=None, files=None, keys=None, settings=None,
                 start=True, overlap=False):
        self.clock = clock or Clock()
        self.store = store if store is not None else MemoryStore()
        self.files = files or SlicedFiles(self.clock)
        self.log = Log()
        self.keys = keys or SecretKeys(current=KEY)
        self.overlap = overlap
        settings = settings or RelaySettings(end_settle_s=0.0)
        if not overlap:
            settings = dataclasses.replace(settings, overlap_s=0.0)
        self.relay = Relay(store=self.store, sliced_files=self.files, clock=self.clock,
                           log=self.log, secret_keys=self.keys, settings=settings)
        self.client = self.relay.connector_app.test_client()
        self.token = None
        #: The id of the bench's one printer once it is added.
        self.printer_id = None
        #: Whether the connector passes on the printer's report, as a connector of this
        #: version does (`reported`); False plays one of the previous version.
        self.reports = True
        self.instance = 'shop-pc-4182-1732816300'
        #: The headers the connector names itself with: AGENT, or another list of abilities.
        self.agent = dict(AGENT)
        if start:
            # The relay's start without its thread: `tick` is called by the tests.
            self.relay._started_at = self.clock.now()

    def restarted(self, settings=None):
        """A new relay on the same store, clock and sliced files: a restart of the front
        server. It keeps this relay's settings unless the deploy brings others
        (`settings`), as a deploy that changes a setting does."""
        bench = Bench(store=self.store, clock=self.clock, files=self.files, keys=self.keys,
                      settings=settings or self.relay.settings, overlap=self.overlap)
        bench.token = self.token
        bench.printer_id = self.printer_id
        bench.reports = self.reports
        bench.agent = dict(self.agent)
        return bench

    # -- the connector --------------------------------------------------------------------

    def offer(self, code=CODE, connector=CONNECTOR, name=None, model=None, pairing=None):
        """The connector's offer of its pairing code (`name` and `model` are retired from the
        offer; kept as arguments so that a test of before reads the same)."""
        body = {'code': code}
        if connector is not None:
            body['connector'] = connector
        if pairing is not None:
            body['pairing'] = pairing
        answer = self.client.post('/printer/connector/pair', json=body, headers=AGENT)
        if answer.status_code == 200:
            self.token = answer.get_json()['token']
        return answer

    def headers(self, token=None):
        return dict(self.agent, Authorization=f'Bearer {token or self.token}')

    def body(self, snapshot=IDLE, progress=None):
        """A snapshot as the one printer's entry of a sync body of `several_printers`: the
        connector's `boot`, `os`, `hold` and `connection_change` (as an entry of
        `connection_changes`) taken to the top level, the descriptive `printer` flattened
        into `model`, `found_by` and `found_age_s`, and the printer's id. Anything that is
        not an object is sent as it is."""
        return printers_body(snapshot, self.printer_id, progress, reports=self.reports)

    def sync(self, snapshot=IDLE, progress=None, token=None):
        return Answered(self.client.post('/printer/connector/sync',
                                         json=self.body(snapshot, progress),
                                         headers=self.headers(token)))

    def sync_body(self, body, token=None):
        """A sync with a whole body as given."""
        return self.client.post('/printer/connector/sync', json=body,
                                headers=self.headers(token))

    def start(self, job, instance=None):
        return self.client.post(f'/printer/connector/jobs/{job}/start',
                                json={'instance': instance or self.instance},
                                headers=self.headers())

    def ack(self, job, ok=True, **body):
        return self.client.post(f'/printer/connector/jobs/{job}/ack', json=dict(body, ok=ok),
                                headers=self.headers())

    def fetch(self, path):
        return self.client.get(path)

    # -- the steps of a whole delivery ---------------------------------------------------

    def paired(self, asker=ALEX, snapshot=IDLE):
        """The printer connector Shop paired with the group, its token collected, its printer
        Shop H2S added and the connector synced idle (`connector_paired`, `printer_added`)."""
        self.connector_paired(asker)
        self.printer_added(asker)
        assert self.sync(snapshot).status_code == 200
        return self

    def connector_paired(self, asker=ALEX, name='Shop'):
        """The printer connector paired through the page's call and its offer."""
        assert self.offer().status_code == 404
        assert self.relay.pair_connector(asker, 'b6mq dn77', name).status == 201
        assert self.offer().status_code == 200
        return self

    def printer_added(self, asker=ALEX, name='Shop H2S', model='Bambu Lab H2S',
                      connector=CONNECTOR):
        """The connector's printer `added`, as a printer of the upgrade is: its id by the rule
        as built (the group, the connector and the pairing's `paired_at`), which the
        contract's examples carry. Written into the store and read into the relay's memory."""
        record_of = self.relay._fresh_connector(asker.group, connector)
        printer_id = outage.printer_id(asker.group, connector, record_of['paired_at'])
        record = {
            'format': 1, 'group': asker.group, 'printer': printer_id, 'addition': None,
            'connector': connector, 'name': name, 'state': 'added', 'why': None,
            'result': None, 'result_at': None, 'asked_at': None, 'revision': 1,
            'added_by': {'user_key': asker.user_key, 'name': asker.user_name},
            'added_at': record_of['paired_at'], 'renamed_by': None, 'renamed_at': None,
            'removed_by': None, 'removed_at': None, 'history_due': None,
            'serial_end': '0001', 'model': model, 'nozzle': None, 'nozzles': [],
            'changed_by': None, 'changed_at': None, 'last_ending': None, 'print_stop': None,
            'printer_lost_at': None, 'printer_lost_at_least': None, 'address_entered': None}
        self.store.put(printer_records.printer_name(asker.group, printer_id),
                       json.dumps(record).encode())
        self.relay._fresh_printer(asker.group, printer_id)
        self.printer_id = printer_id
        return printer_id

    def send(self, asker=ALEX, sliced=None):
        sliced = sliced or sliced_file(user=asker)
        self.files.add(sliced)
        answer = self.relay.send(asker, sliced)
        assert answer.status == 202, answer
        return answer.body['delivery']['id']

    def collected(self, asker=ALEX, sliced=None):
        job = self.send(asker, sliced)
        assert self.sync().get_json()['job']['id'] == job
        return job

    def uploading(self, job, sent=3145728, total=9437184):
        return self.sync(progress={'id': job, 'stage': 'uploading', 'bytes_sent': sent,
                                   'bytes_total': total})

    def printing(self, asker=ALEX, sliced=None, percent=38):
        job = self.collected(asker, sliced)
        self.uploading(job)
        assert self.start(job).get_json()['start'] is True
        # The printer's report at the start, before it shows the print: the first figures,
        # from which the print's own are told apart.
        assert self.sync().status_code == 200
        assert self.ack(job).status_code == 200
        file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
        assert self.sync(running(file, percent)).status_code == 200
        return job

    def finish(self, job, *, layers=48):
        file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
        snapshot = dict(running(file, 100, layer=layers, layers=layers, remaining=0),
                        state='finished')
        assert self.sync(snapshot).status_code == 200

    def record(self, job, group=GROUP):
        return self.store.json(f'printer/deliveries/{group}/{job}.json')

    def connector_record(self, group=GROUP, connector=CONNECTOR):
        return self.store.json(printer_records.connector_name(group, connector))

    def printer_record(self, group=GROUP, printer_id=None):
        return self.store.json(printer_records.printer_name(group, printer_id or self.printer_id))

    def paired_record(self, group=GROUP):
        """What the paired-printer record of before held, as its two records hold it now:
        the printer connector record's pairing joined with the printer record."""
        joined = self.connector_record(group)
        if self.printer_id is not None:
            joined.update(self.printer_record(group))
        # A field moved from the paired-printer record is left out while unset, as there.
        for key in printer_records.MOVED:
            if joined.get(key) is None:
                joined.pop(key, None)
        return joined


class Answered:
    """A sync's answer, read as the tests of one printer read it: its JSON with the one
    printer's job, print stop and connection change also under the single names `job`,
    `print_stop` and `connection_change` (the answer of before), each without `printer`, and
    `remove` as the names it gives (the answer's own shape is tested in
    test_relay_printers_sync.py)."""

    def __init__(self, response):
        self._response = response

    def __getattr__(self, name):
        return getattr(self._response, name)

    def get_json(self, *args, **kwargs):
        answer = self._response.get_json(*args, **kwargs)
        if not isinstance(answer, dict) or 'jobs' not in answer:
            return answer
        answer = dict(answer)

        def one(items):
            items = [dict(item) for item in items or []
                     if isinstance(item, dict) and not item.get('add')]
            for item in items:
                item.pop('printer', None)
                item.pop('add', None)
            return items[0] if items else None

        answer['job'] = one(answer.get('jobs'))
        if answer.get('print_stops'):
            answer['print_stop'] = one(answer['print_stops'])
        if answer.get('warning_answers'):
            answer['warning_answer'] = one(answer['warning_answers'])
        if answer.get('remove'):
            answer['remove'] = [item['file'] for item in answer['remove']]
        change = one(answer.get('connection_changes'))
        if change is not None:
            answer['connection_change'] = change
        return answer
