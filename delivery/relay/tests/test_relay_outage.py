"""A printer that cannot be connected to, the relay's half (README-details.md, "A printer
that cannot be connected to: the relay's half"): what the relay keeps of an outage a connector
reports, in memory and in the paired-printer record, the time of the last connection for each
kind of connector and across a restart, the printer object's new fields, and the lines
`printer_outage`, `printer_case` and `printer_connected`.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock. The connector's snapshots are written here as the contract
gives them, and its examples are read from contracts/examples/."""

import copy
import json
import os
from datetime import datetime, timezone

import pytest

from penguin_delivery_relay import outage as og
from penguin_delivery_relay import records as rec

from service_fakes import ALEX, CONNECTOR, GROUP, IDLE, SAM, Bench, Clock

EXAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                        'contracts', 'examples')
#: The contract folder of each example these tests read.
EXAMPLE_FOLDERS = ('connector-relay', 'relay-caller', 'wizard-front')
#: The example values of the design: the printer whose serial number ends in 4F2A at
#: 192.168.1.40, the computer at 192.168.1.23.
SERIAL = '01P00A00004F2A'
H2S_SERIAL = '09300A00004F2A'
BOOT = 'b71c0e2a'
OTHER_BOOT = 'c82d1f3b'
#: Sun 2026-12-06 22:10:00 UTC, 2:10 pm Pacific: five minutes before the incident.
INCIDENT = datetime(2026, 12, 6, 22, 10, 0, tzinfo=timezone.utc).timestamp()


def fixture(name):
    """The contract's example of that name, from whichever of its folders holds it."""
    [path] = [os.path.join(EXAMPLES, folder, name) for folder in EXAMPLE_FOLDERS
              if os.path.exists(os.path.join(EXAMPLES, folder, name))]
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def at(stamp):
    """Seconds since the epoch of an RFC 3339 time in UTC."""
    return rec.seconds_of(stamp)


def printer_part(**changes):
    part = {'model': 'H2S', 'name': None, 'serial': SERIAL, 'address': '192.168.1.40',
            'found_by': 'typed', 'found_age_s': None}
    part.update(changes)
    return part


def connected(boot=BOOT, **changes):
    """A connector of now's snapshot of a connected, idle printer."""
    snapshot = dict(IDLE, printer=printer_part(), boot=boot, os='Windows', outage=None,
                    followed=None, report_age_s=1)
    snapshot.update(changes)
    return snapshot


def outage(case='no_answer', **changes):
    """An outage as a connector of now sends it, every key present."""
    kept = {'case': case, 'case_age_s': 0, 'last_message_age_s': 16,
            'last_message_from': 'run', 'tries': 1, 'last_try_age_s': 0,
            'last_try_took_s': 5, 'last_reason': 'timeout', 'rejected_age_s': None,
            'ports': {'status_port': 'silent', 'file_port': 'silent'}, 'ping': 'silent',
            'ping_ms': None, 'device': 'none',
            'computer': {'address_now': '192.168.1.23', 'address_then': '192.168.1.23',
                         'same_network': True, 'same_router': True},
            'other_serial_end': None, 'search': None}
    kept.update(changes)
    return kept


def unreachable(case='no_answer', boot=BOOT, **changes):
    """A connector of now's snapshot of a printer it cannot connect to."""
    return dict(IDLE, state='unreachable', printer=printer_part(), boot=boot, os='Windows',
                outage=outage(case, **changes), followed=None, report_age_s=16)


def of_before(state='unreachable', report_age_s=30):
    """A connector of before's snapshot: no `outage`, `boot`, `os` or `followed`, and its
    printer without an address."""
    return dict(IDLE, state=state, report_age_s=report_age_s,
                printer={'model': 'H2S', 'name': None, 'serial': SERIAL})


def new_bench(now=INCIDENT, **kwargs):
    bench = Bench(clock=Clock(now=now), **kwargs)
    bench.reports = False                # the snapshots here carry no printer's report
    return bench


def paired(bench, *, name=None, model='H2S', snapshot=None):
    """The printer connector paired, its token collected, its printer added (named `name`,
    "Shop H2S" by default) and the connector synced connected."""
    bench.connector_paired(ALEX)
    bench.printer_added(ALEX, name=name or 'Shop H2S', model=f'Bambu Lab {model}')
    assert bench.sync(snapshot if snapshot is not None else connected()).status_code == 200
    return bench


def printer(bench, asker=ALEX):
    return bench.relay.printer(asker).body['printer']


def telemetry(bench, boot):
    """A telemetry request of the paired connector naming its run `boot`."""
    body = {'connector': CONNECTOR, 'boot': boot,
            'platform': {'os': 'Windows', 'os_version': '10.0.19045', 'machine': 'AMD64',
                         'runtime': 'CPython 3.12.7'},
            'reports': [{'n': 1, 'at': '2026-12-06T22:10:00.000Z', 'event': 'computer_slept',
                         'level': 'info', 'fields': {'slept_s': 1}}]}
    answer = bench.client.post('/printer/connector/telemetry', json=body,
                               headers=bench.headers())
    assert answer.status_code == 200, answer.get_json()


@pytest.fixture
def bench():
    return paired(new_bench())


# -- what the relay keeps of a snapshot ------------------------------------------------------

def test_an_ip_address_that_is_not_private_is_kept_as_the_word_public():
    assert og.address('192.168.1.40') == '192.168.1.40'
    assert og.address('10.0.0.57') == '10.0.0.57'
    assert og.address('172.31.0.1') == '172.31.0.1'
    assert og.address('169.254.3.4') == '169.254.3.4'
    assert og.address('127.0.0.1') == '127.0.0.1'
    assert og.address('fe80::1') == 'fe80::1'
    assert og.address('fd00::5') == 'fd00::5'
    assert og.address('::1') == '::1'
    for public in ('8.8.8.8', '172.32.0.1', '100.64.0.1', '2001:db8::1'):
        assert og.address(public) == 'public', public
    assert og.address('public') == 'public'
    assert og.address('shop-h2s.local') == 'shop-h2s.local'
    assert og.address('a' * 300) == 'a' * og.MAX_ADDRESS_CHARS
    assert og.address('192.168.1.40‮') == '192.168.1.40'
    for nothing in (None, 5, '', '  ', ['192.168.1.40']):
        assert og.address(nothing) is None


def test_an_outage_is_kept_only_in_the_contracts_forms():
    kept = og.read_outage({
        'case': 'the printer is haunted', 'case_age_s': -1, 'last_message_age_s': True,
        'last_message_from': 'dream', 'tries': 2.5, 'last_try_age_s': 10 ** 12,
        'last_try_took_s': '5', 'last_reason': 'gremlins', 'rejected_age_s': 3,
        'ports': {'status_port': 'ajar', 'file_port': 'open', 'extra': 'x'},
        'ping': 'answered', 'ping_ms': 3, 'device': 'toaster',
        'computer': {'address_now': '8.8.4.4', 'address_then': '192.168.1.23',
                     'same_network': 'yes', 'same_router': False, 'name': 'Alex-PC'},
        'other_serial_end': '01P00A00009C31', 'search': {'age_s': 1, 'addresses': 254,
                                                         'found': 'no'},
        'access_code': 'planted'})
    assert kept == {
        'case': 'not_known', 'case_age_s': None, 'last_message_age_s': None,
        'last_message_from': None, 'tries': None, 'last_try_age_s': None,
        'last_try_took_s': None, 'last_reason': None, 'rejected_age_s': 3,
        'ports': {'status_port': 'not_read', 'file_port': 'open'}, 'ping': 'answered',
        'ping_ms': 3, 'device': None,
        # No address and no character of another serial number is kept (several printers).
        'computer': {'address_now': None, 'address_then': None,
                     'same_network': None, 'same_router': False},
        'other_serial_end': None, 'search': {'age_s': 1, 'addresses': 254, 'found': None}}
    assert og.read_outage('no_answer') is None
    assert og.read_outage({'ping': 'silent', 'ping_ms': 4})['ping_ms'] is None


def test_the_snapshot_keeps_the_new_keys_and_nothing_else_of_them(bench):
    body = unreachable(other='x')
    body['printer']['found_by'] = 'by magic'
    body['outage']['access_code'] = 'planted'
    body['followed'] = {'from': '192.168.1.40', 'to': '203.0.113.9', 'age_s': 5, 'x': 1}
    bench.sync(body)
    snapshot, _at = bench.relay.engine.printer_status((GROUP, bench.printer_id))
    assert snapshot['boot'] == BOOT and snapshot['os'] == 'Windows'
    # No serial and no address travels in a sync of several printers, and none is kept.
    assert snapshot['printer'] == {'model': 'H2S', 'name': None, 'serial': None,
                                   'address': None, 'found_by': None, 'found_age_s': None}
    assert 'access_code' not in snapshot['outage'] and 'other' not in snapshot
    assert snapshot['followed'] == {'from': None, 'to': None, 'age_s': 5}


def test_a_connector_without_several_printers_keeps_no_snapshot():
    bench = paired(new_bench())
    bench.agent = dict(bench.agent, **{'X-PenguinSlicer-Abilities': 'fault_codes'})
    before, _at = bench.relay.engine.printer_status((GROUP, bench.printer_id))
    assert bench.sync(of_before('unreachable')).status_code == 200
    after, _at = bench.relay.engine.printer_status((GROUP, bench.printer_id))
    assert after == before
    assert printer(bench)['outage']['case'] == 'connector_needs_restart'


# -- the printer object ------------------------------------------------------------------------

def test_the_printer_objects_new_fields_of_a_connected_printer(bench):
    shown = printer(bench, SAM)
    assert shown['state'] == 'free'
    record = bench.paired_record()
    assert shown['id'] == og.printer_id(GROUP, CONNECTOR, record['paired_at'])
    assert shown['id'].startswith('p') and len(shown['id']) == 17
    assert shown['serial_end'] == bench.printer_record()['serial_end']
    assert shown['address'] is None               # shown only on the printer's own screen
    assert shown['address_source'] == {'found_by': 'typed', 'age_s': None, 'by': None}
    assert shown['connector_os'] == 'Windows'
    assert shown['paired'] == {'by': {'name': 'Alex Chen', 'you': False},
                               'at': record['paired_at']}
    assert printer(bench)['paired']['by']['you'] is True
    assert (shown['outage'], shown['followed'], shown['connection_change']) == (None,) * 3


def test_with_no_printer_every_new_field_is_null():
    shown = printer(new_bench())
    assert shown['state'] == 'no_printer'
    for key in ('id', 'serial_end', 'address', 'address_source', 'connector_os', 'paired',
                'outage', 'followed', 'connection_change'):
        assert key in shown and shown[key] is None, key


def test_the_printers_id_is_the_records(bench):
    first = printer(bench)['id']
    assert first == bench.printer_id
    again = bench.restarted()
    assert printer(again)['id'] == first                 # another relay, the same id


def test_every_age_moves_on_to_the_moment_of_the_answer(bench):
    body = unreachable(case_age_s=10, last_try_age_s=3, rejected_age_s=40,
                       search={'age_s': 20, 'addresses': 254, 'found': False})
    body['printer'] = printer_part(found_by='searched', found_age_s=7)
    body['followed'] = {'from': '192.168.1.40', 'to': '192.168.1.57', 'age_s': 7}
    bench.sync(body)
    bench.clock.advance(30)
    shown = printer(bench)
    assert (shown['outage']['case_age_s'], shown['outage']['last_try_age_s'],
            shown['outage']['rejected_age_s'], shown['outage']['search']['age_s']) == \
        (40, 33, 70, 50)
    assert shown['address_source'] == {'found_by': 'searched', 'age_s': 37, 'by': None}
    assert shown['followed'] == {'from': None, 'to': None, 'age_s': 37}


def test_a_followed_printers_notice_lasts_24_hours(bench):
    body = connected()
    body['followed'] = {'from': '192.168.1.40', 'to': '192.168.1.57', 'age_s': 86_000}
    bench.sync(body)
    assert printer(bench)['followed']['age_s'] == 86_000
    bench.clock.advance(399)
    assert printer(bench)['followed']['age_s'] == 86_399
    bench.clock.advance(1)
    assert printer(bench)['followed'] is None


def test_outage_is_null_in_every_state_but_offline_and_unreachable(bench):
    assert printer(bench)['outage'] is None
    job = bench.send()
    bench.sync(unreachable())                     # its delivery job waits for the printer
    shown = printer(bench)
    assert (shown['state'], shown['outage']) == ('sending', None)
    assert bench.ack(job, ok=False, error='unreachable',
                     code='delivery.printer_unreachable_at_start').status_code == 200
    bench.sync(unreachable())
    assert printer(bench)['outage']['case'] == 'no_answer'


def test_offline_is_connector_offline_whatever_the_connector_sent_last(bench):
    bench.sync(unreachable('access_code_rejected', last_message_age_s=2))
    lost_at = printer(bench)['outage']['lost_at']
    bench.clock.advance(121)
    shown = printer(bench)
    assert shown['state'] == 'offline'
    assert shown['outage'] == dict(og.offline_object(lost_at, False))
    assert shown['outage']['case'] == 'connector_offline'
    assert [k for k, v in shown['outage'].items() if v is not None] == \
        ['case', 'lost_at', 'lost_at_least']
    # A connector that last sent a connected printer: offline, with no time of a loss.
    other = paired(new_bench())
    other.clock.advance(121)
    assert printer(other)['outage'] == og.offline_object(None, None)


def test_the_connector_going_offline_with_an_outage_held_is_a_printer_case_line(bench):
    bench.sync(unreachable('no_answer'))
    bench.clock.advance(121)
    bench.relay.tick()
    [line] = bench.log.events('printer_case')
    assert (line['case'], line['previous']) == ('connector_offline', 'no_answer')
    bench.sync(unreachable('no_answer', last_message_age_s=16 + 121))
    lines = bench.log.events('printer_case')
    assert [(l['case'], l['previous']) for l in lines] == [
        ('connector_offline', 'no_answer'), ('no_answer', 'connector_offline')]


def test_no_printer_case_line_when_the_connector_goes_offline_with_no_outage(bench):
    bench.clock.advance(121)
    bench.relay.tick()
    assert bench.log.events('connector_offline') and not bench.log.events('printer_case')


# -- the paired-printer record ------------------------------------------------------------------

def test_the_records_keep_the_model_and_the_system_and_no_serial_or_address():
    bench = paired(new_bench())
    record = bench.printer_record()
    assert record['model'] == 'Bambu Lab H2S' and record['name'] == 'Shop H2S'
    assert bench.connector_record()['connector_os'] == 'Windows'
    writes = len(bench.store.writes)
    bench.sync(connected())                        # nothing differs: nothing written
    assert len(bench.store.writes) == writes
    body = connected()
    body['printer'] = printer_part(name='Other name', model='H2D')
    bench.sync(body)                               # the group's name stays; the model moves
    assert bench.printer_record()['name'] == 'Shop H2S'
    assert bench.printer_record()['model'] == 'Bambu Lab H2D'
    text = json.dumps([bench.printer_record(), bench.connector_record()])
    assert SERIAL not in text and '192.168.1.40' not in text


def test_the_name_stays_after_a_restart():
    bench = paired(new_bench())
    again = bench.restarted()
    assert printer(again)['name'] == 'Shop H2S'                # before any sync


def test_the_time_of_loss_survives_a_restart_of_the_relay(bench):
    bench.sync(unreachable(last_message_age_s=16))
    lost_at = printer(bench)['outage']['lost_at']
    assert lost_at == rec.stamp(INCIDENT - 16)
    assert bench.paired_record()['printer_lost_at'] == lost_at
    again = bench.restarted()
    again.clock.advance(200)
    shown = printer(again)
    assert shown['state'] == 'offline'
    assert (shown['outage']['lost_at'], shown['outage']['lost_at_least']) == (lost_at, False)
    # The connector restarted too: its file of the last connection gives another age, and
    # the record's time, written once, stays.
    again.sync(unreachable(boot=OTHER_BOOT, last_message_age_s=999, last_message_from='file'))
    shown = printer(again)
    assert shown['outage']['lost_at'] == lost_at
    assert shown['outage']['last_message_from'] == 'file'


def test_a_later_loss_measured_in_the_run_moves_the_time_of_loss(bench):
    """The printer was connected again while the connector could not reach PenguinSlicer,
    then lost again: the connector's own measure (`run`) of a later loss moves the time; a
    measure that moves it less than a minute, or from the file, does not."""
    bench.sync(unreachable(last_message_age_s=16))
    first = bench.paired_record()['printer_lost_at']
    bench.clock.advance(30)
    bench.sync(unreachable(last_message_age_s=30))      # 16 s later, within the minute: kept
    assert bench.paired_record()['printer_lost_at'] == first
    bench.clock.advance(3600)
    bench.sync(unreachable(last_message_age_s=999, last_message_from='file'))
    assert bench.paired_record()['printer_lost_at'] == first
    bench.sync(unreachable(last_message_age_s=20))
    assert bench.paired_record()['printer_lost_at'] == rec.stamp(bench.clock.now() - 20)
    assert printer(bench)['outage']['lost_at'] == rec.stamp(bench.clock.now() - 20)


def test_the_time_of_loss_is_never_before_the_pairing():
    bench = paired(new_bench())
    paired_at = bench.paired_record()['paired_at']
    bench.sync(unreachable(last_message_age_s=10 ** 9, last_message_from='file'))
    assert rec.seconds_of(bench.paired_record()['printer_lost_at']) == rec.seconds_of(paired_at)


@pytest.mark.parametrize('kind', ['outage', 'outage without a last message'])
def test_the_time_of_loss_for_each_kind_of_outage(kind):
    bench = paired(new_bench())
    bench.clock.advance(60)
    age = None if kind == 'outage without a last message' else 16
    bench.sync(unreachable(last_message_age_s=age,
                           last_message_from=None if age is None else 'run'))
    now = bench.clock.now()
    expected = {'outage': (now - 16, False), 'outage without a last message': (now, True)}[kind]
    shown = printer(bench)['outage']
    assert (shown['lost_at'], shown['lost_at_least']) == (rec.stamp(expected[0]), expected[1])
    record = bench.paired_record()
    assert record['printer_lost_at'] == rec.stamp(expected[0])
    assert record.get('printer_lost_at_least', False) is expected[1]
    [line] = bench.log.events('printer_outage')
    assert (line['lost_at'], line['lost_at_least']) == (rec.stamp(expected[0]), expected[1])


def test_the_time_of_loss_is_cleared_when_the_printer_is_connected_again(bench):
    bench.sync(unreachable(last_message_age_s=16))
    bench.clock.advance(100)
    bench.sync(connected())
    record = bench.paired_record()
    assert 'printer_lost_at' not in record and 'printer_lost_at_least' not in record
    [line] = bench.log.events('printer_connected')
    assert (line['lost_at'], line['out_s'], line['found_by'], line['followed']) == \
        (rec.stamp(INCIDENT - 16), 116, 'typed', False)


def test_a_record_write_refused_is_a_line_and_the_next_sync_writes_it(bench):
    bench.store.fail_writes = True
    assert bench.sync(unreachable(last_message_age_s=16)).status_code == 200
    [line] = bench.log.events('record_write_failed')
    assert line['what'] == 'printer'
    assert printer(bench)['outage']['lost_at'] == rec.stamp(INCIDENT - 16)
    assert not bench.log.events('printer_outage')
    bench.store.fail_writes = False
    bench.clock.advance(10)
    bench.sync(unreachable(last_message_age_s=26))
    assert bench.paired_record()['printer_lost_at'] == rec.stamp(INCIDENT - 16)
    assert len(bench.log.events('printer_outage')) == 1


def test_the_printer_record_keeps_the_time_of_loss(bench):
    bench.sync(unreachable())
    record = bench.printer_record()
    assert record['format'] == 1
    assert record['printer_lost_at'] is not None and not record.get('printer_lost_at_least')


def test_a_removed_printer_keeps_none_of_its_outage(bench):
    bench.sync(unreachable())
    assert bench.relay.remove_printer(ALEX, bench.printer_id).body == {'removed': True}
    bench.sync(connected())                         # it no longer lists it: settled
    bench.printer_id = None
    bench.sync(connected())
    ended = bench.store.json(f'printer/printers/{GROUP}/'
                             f'{og.printer_id(GROUP, CONNECTOR, bench.connector_record()["paired_at"])}.json')
    assert ended['state'] == 'ended' and 'printer_lost_at' not in ended


# -- an outage with no case named -----------------------------------------------------------------

def test_an_unreachable_snapshot_with_no_outage_is_not_known():
    """`unreachable` without an `outage` is `not_known`, with the time of loss at least
    now."""
    bench = paired(new_bench())
    bench.sync(of_before('unreachable'))
    shown = printer(bench)
    assert shown['state'] == 'unreachable'
    assert shown['outage'] == og.unreachable_object(None, 0, rec.stamp(bench.clock.now()), True)
    assert shown['address'] is None
    [line] = bench.log.events('printer_outage')
    assert (line['case'], line.get('last_message_from')) == ('not_known', None)


# -- the incident of Sun 2026-12-06 ---------------------------------------------------------------

def compared(shown):
    """The fields of the printer object the incident's examples fix and a bench can give:
    not its id, who paired and when, its last print or the connector's code; and not the
    address, the end of the serial number or another serial's end, which no sync of several
    printers carries (`GET /api/printer` keeps their keys, null)."""
    kept = copy.deepcopy({key: shown[key] for key in (
        'state', 'name', 'pairing', 'address_source', 'connector_os', 'outage', 'followed',
        'connection_change')})
    if kept['outage'] is not None:
        kept['outage']['other_serial_end'] = None
        if kept['outage'].get('computer'):
            kept['outage']['computer'].update(address_now=None, address_then=None)
    if kept['followed'] is not None:
        kept['followed'].update({'from': None, 'to': None})
    return kept


def test_the_incidents_snapshots():
    """The incident's snapshots in order give `lost_at` 14:15:37 (22:15:37 UTC), one
    `printer_outage` line, a `printer_case` line at each change of the case, and the printer
    objects of the design's worked examples 1 and 2."""
    bench = new_bench()
    paired(bench, name='Bambu Lab H2S', model='H2S')
    bench.clock.advance(5 * 60 + 22)                         # 14:15:22: the last status
    bench.sync(connected())
    sync_body = fixture('sync-body-unreachable.json')
    syncs = [
        # 14:15:39: the connection closed at 14:15:38; the first rejection.
        (17, unreachable('access_code_rejected', last_message_age_s=2, tries=1,
                         last_try_took_s=0, last_reason='access_code', rejected_age_s=0,
                         ports={'status_port': 'open', 'file_port': 'open'},
                         ping='not_read', device='not_read', computer=None)),
        # 14:16:42: the sixth.
        (63, unreachable('access_code_rejected', last_message_age_s=65, tries=6,
                         last_try_took_s=0, last_reason='access_code', rejected_age_s=0,
                         ports={'status_port': 'open', 'file_port': 'open'},
                         ping='not_read', device='not_read', computer=None)),
        # 14:17:56: the first try that timed out, and its probe.
        (74, unreachable('no_answer', last_message_age_s=139, tries=7, rejected_age_s=74)),
    ]
    for step, body in syncs:
        bench.clock.advance(step)
        assert bench.sync(body).status_code == 200
    # 14:20:30: the design's worked example 1.
    bench.clock.advance(154)
    assert bench.sync(sync_body).status_code == 200
    example_1 = fixture('printer-unreachable-no-answer.json')['printer']
    assert compared(printer(bench)) == compared(example_1)
    assert printer(bench)['outage']['lost_at'] == '2026-12-06T22:15:37Z'
    # 10:02 pm: the printer back on its network, rejecting the access code.
    bench.clock.advance(at('2026-12-07T06:02:45Z') - bench.clock.now())
    back = copy.deepcopy(sync_body)
    back['outage'] = outage('access_code_rejected', case_age_s=25, last_message_age_s=None,
                            tries=229, last_try_age_s=20, last_try_took_s=0,
                            last_reason='access_code', rejected_age_s=20,
                            ports={'status_port': 'open', 'file_port': 'open'},
                            ping='not_read', device='not_read',
                            computer={'address_now': None, 'address_then': None,
                                      'same_network': None, 'same_router': None},
                            search={'age_s': 1650, 'addresses': 254, 'found': False})
    back['outage']['last_message_age_s'] = 28028         # 06:02:45 less 22:15:37
    assert bench.sync(back).status_code == 200
    example_2 = fixture('printer-unreachable-access-code-rejected.json')['printer']
    assert compared(printer(bench)) == compared(example_2)
    [began] = bench.log.events('printer_outage')
    assert (began['case'], began['lost_at'], began['lost_at_least'],
            began['last_message_from']) == \
        ('access_code_rejected', '2026-12-06T22:15:37Z', False, 'run')
    cases = bench.log.events('printer_case')
    assert [(line['case'], line['previous']) for line in cases] == [
        ('no_answer', 'access_code_rejected'), ('access_code_rejected', 'no_answer')]
    # The line's form is the contract's example's.
    expected = fixture('log-line-printer-case.json')['fields']
    assert set(cases[0]) == set(expected) | {'printer'}
    assert {key: cases[0][key] for key in ('case', 'previous', 'tries', 'last_reason')} == \
        {'case': 'no_answer', 'previous': 'access_code_rejected', 'tries': 7,
         'last_reason': 'timeout'}
