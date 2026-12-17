"""A connection change, the connector's half (connection_change.py, looking.py): each value
tried at once and reported with a result, a value kept only when the printer accepts it, a
`pending` access code tried first when the printer answers, a change for another printer
tried in no part, and the new access code in nothing the connector passes on."""

import json
import os
import secrets
import string

import pytest

from connector_fakes import FakeClock, FakeRelay
from outage_fakes import OTHER_CERTIFICATE, PAIRED_CERTIFICATE, SERIAL, FakeNetwork, make_looking
from penguin_delivery_connector import connection_check, telemetry as telemetry_module
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.log_file import LogFile
from penguin_delivery_connector.printer_messages import PrinterMessages
from penguin_delivery_connector.telling import Telling

CHANGE_ID = 'c4e1a9b07d2f3c681'


def made_up_code():
    """An access code made up at run time, so that a search for it finds only what this run
    wrote."""
    return ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10))


class Session:
    def close(self):
        pass


class Printer:
    """The printer's status port as an access code's own login meets it: `answer` is
    `accept`, `refuse` or `silent`; every login tried is kept, with its address."""

    def __init__(self, answer='accept'):
        self.answer = answer
        self.tried = []

    def login(self, host, port, code, timeout_s, *, context=None):
        assert context is not None and context.expected() == SERIAL   # the serial check
        self.tried.append((host, code))
        if self.answer == 'refuse':
            raise connection_check.LoginRefused(f'Not authorized ({code})')
        if self.answer == 'silent':
            raise TimeoutError('the printer did not answer the login')
        return Session()


def change(values, *, printer=SERIAL, ident=CHANGE_ID):
    return {'id': ident, 'printer': printer, 'values': values}


def looking_for(printer=None, devices=None, **kwargs):
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices=devices if devices is not None
                          else {'192.168.1.40': PAIRED_CERTIFICATE})
    printer = printer or Printer()
    saved = []
    looking, notes = make_looking(clock, network=network, login=printer.login, saved=saved,
                                  **kwargs)
    return looking, notes, printer, saved, clock


def given(looking, values, **kwargs):
    looking.changes.given(change(values, **kwargs))
    report = looking.changes.report()
    for _ in range(3):
        looking.tick()
    return report


CASES = {
    # name: (values, printer's answer, devices, connected first, results, saved, link moves)
    'access code applied, printer connected': (
        {'access_code': 'NEWCODE1'}, 'accept', None, True, {'access_code': 'applied'},
        [('192.168.1.40', 'NEWCODE1')], []),
    'access code applied, printer not connected': (
        {'access_code': 'NEWCODE1'}, 'accept', None, False, {'access_code': 'applied'},
        [('192.168.1.40', 'NEWCODE1')], []),
    'access code rejected': (
        {'access_code': 'NEWCODE1'}, 'refuse', None, False, {'access_code': 'rejected'},
        [], []),
    'access code pending': (
        {'access_code': 'NEWCODE1'}, 'silent', None, False, {'access_code': 'pending'},
        [], []),
    'address applied': (
        {'address': '192.168.1.57'}, 'accept', {'192.168.1.57': PAIRED_CERTIFICATE}, False,
        {'address': 'applied'}, [('192.168.1.57', 'OLDCODE1')], [('192.168.1.57', 'entered')]),
    'address silent': (
        {'address': '192.168.1.57'}, 'accept', {}, False, {'address': 'address_silent'},
        [], []),
    'address of another printer': (
        {'address': '192.168.1.57'}, 'accept', {'192.168.1.57': OTHER_CERTIFICATE}, False,
        {'address': 'address_other_serial'}, [], []),
    'both, address first': (
        {'address': '192.168.1.57', 'access_code': 'NEWCODE1'}, 'accept',
        {'192.168.1.57': PAIRED_CERTIFICATE}, False,
        {'address': 'applied', 'access_code': 'applied'},
        [('192.168.1.57', 'OLDCODE1'), ('192.168.1.57', 'NEWCODE1')],
        [('192.168.1.57', 'entered')]),
}


@pytest.mark.parametrize('name', CASES)
def test_each_result(name):
    values, answer, devices, connected, results, saved_values, moves = CASES[name]
    looking, notes, printer, saved, _clock = looking_for(Printer(answer), devices)
    if connected:
        looking.on_connection('connected')
        looking.heard()
    first = given(looking, values)
    # The first sync after it took the change names it, each result null.
    assert first == {'id': CHANGE_ID, 'results': {k: None for k in values},
                     'other_serial_end': None}
    report = looking.changes.report()
    assert report['results'] == results
    assert report['other_serial_end'] == ('9C31' if 'address_other_serial' in
                                          results.values() else None)
    assert saved == saved_values and looking.link.moves == moves
    if 'access_code' in values and results['access_code'] == 'applied':
        assert looking.link.access_codes == ['NEWCODE1']
        assert printer.tried[-1] == (looking.link.ip, 'NEWCODE1')
    events = [(e['value'], e['result']) for e in notes.events('connection_change')]
    assert events == [(v, 'taken') for v in ('address', 'access_code') if v in values] + [
        (v, results[v]) for v in ('address', 'access_code') if v in values]
    assert all(e['change_id'] == CHANGE_ID for e in notes.events('connection_change'))
    # A result makes a sync due at once; once a sync with every final result was answered,
    # the change is still named, its values forgotten, until its results are kept no more.
    if 'pending' not in results.values():
        looking.changes.synced(report)
        assert looking.changes.report() == report
        assert looking.changes.current.values is None
        _clock.advance(looking.settings.change_kept_s)
        assert looking.changes.report() is None


class ChangingRelay(FakeRelay):
    """A relay that gives a connection change in its sync answers until a sync names it."""

    def __init__(self, given=None):
        super().__init__(token='signed')
        self.given = given
        self.bodies = []

    def sync_answer(self, body, job_progress=None, *, hold=False):
        self.bodies.append(dict(body))
        named = (body.get('connection_changes') or [None])[0]
        if named and self.given and named['id'] == self.given['id']:
            self.given = None
        answer = {'jobs': [], 'holds': False, 'stopping': False}
        if self.given is not None:
            answer['connection_changes'] = [self.given]
        return answer


def test_a_change_from_a_sync_answer_ends_in_a_result_in_the_sync(tmp_path):
    from connector_fakes import FakePrinter
    from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop

    looking, _notes, printer, saved, clock = looking_for()
    relay = ChangingRelay(change({'access_code': 'NEWCODE1'}))
    telemetry = telemetry_module.Telemetry(relay, looking.config, clock=clock,
                                           wall=lambda: 1e9, boot='b71c0e2a',
                                           platform={'os': 'Windows', 'os_version': '10',
                                                     'machine': 'AMD64', 'runtime': 'x'})
    loop = RunLoop(ConnectorConfig(backend_url='https://relay.test', token='signed',
                                   printer_serial=SERIAL), relay,
                   FakePrinter(), clock=clock, sleep=clock.sleep, log=lambda *a: None,
                   executor=InlineExecutor(), download_dir=str(tmp_path),
                   rand=lambda: 0.0, looking=looking, telemetry=telemetry)
    for _ in range(4):
        loop.tick()
        clock.advance(0.1)
    first, second = relay.bodies[0], relay.bodies[1]
    assert first['boot'] == 'b71c0e2a' and first['os'] == 'Windows'
    entry = first['printers'][0]
    assert '192.168.1.40' not in json.dumps(first) and SERIAL not in json.dumps(first)
    assert entry['found_by'] == 'typed' and entry['outage'] is None
    assert first['connection_changes'] == []
    # Taken at the first answer, tried at the next tick; the result is due at once. The
    # printer of before names no id.
    assert second['connection_changes'] == [{'id': CHANGE_ID, 'printer': None, 'results': {
        'access_code': 'applied'}, 'existing': None}]
    assert saved == [('192.168.1.40', 'NEWCODE1')]
    # Once a sync carrying the final result was answered, it is still named while its results
    # are kept (a relay that does not hold it may have answered), and no more after.
    clock.advance(5)
    loop.tick()
    assert len(relay.bodies) == 3 and relay.bodies[-1]['connection_changes'] == \
        second['connection_changes']
    clock.advance(looking.settings.change_kept_s)
    loop.tick()
    assert relay.bodies[-1]['connection_changes'] == []
    assert len(printer.tried) == 1


def test_a_change_taken_twice_is_tried_once():
    looking, notes, printer, _saved, _clock = looking_for()
    given(looking, {'access_code': 'NEWCODE1'})
    given(looking, {'access_code': 'NEWCODE1'})
    assert len(printer.tried) == 1


def test_a_finished_change_given_again_is_named_again_with_its_results():
    """A relay that never heard the results (another relay answered the sync that carried
    them, or a deploy came between) gives the change again under its id: the connector names
    it again with the results it kept, for the whole time again, and tries nothing."""
    looking, notes, printer, _saved, clock = looking_for()
    given(looking, {'access_code': 'NEWCODE1'})
    another = change({'access_code': 'NEWCODE2'}, ident='c00000000000000aa')
    looking.changes.given(another)                  # a later change replaces it
    for _ in range(3):
        looking.tick()
    looking.changes.synced(looking.changes.report())
    clock.advance(looking.settings.change_kept_s - 1)
    looking.changes.given(change({'access_code': 'NEWCODE1'}))
    report = looking.changes.report()
    assert report == {'id': CHANGE_ID, 'results': {'access_code': 'applied'},
                      'other_serial_end': None}
    looking.changes.synced(report)
    clock.advance(looking.settings.change_kept_s - 1)
    assert looking.changes.report() == report
    clock.advance(1)
    assert looking.changes.report() is None
    assert len(printer.tried) == 2
    # Given again once its results are no longer kept: nothing is named or tried.
    looking.changes.given(change({'access_code': 'NEWCODE1'}))
    looking.tick()
    assert looking.changes.report() is None and len(printer.tried) == 2


def test_a_result_makes_a_sync_due_at_once():
    looking, _notes, _printer, _saved, _clock = looking_for()
    before = looking.news()
    looking.changes.given(change({'access_code': 'NEWCODE1'}))
    taken = looking.news()
    assert taken != before
    looking.tick()
    assert looking.news() != taken


def test_pending_is_tried_first_when_the_printer_answers():
    printer = Printer('silent')
    looking, notes, printer, saved, _clock = looking_for(printer)
    looking.on_connection('connected')            # an answer before the change: not counted
    given(looking, {'access_code': 'NEWCODE1'})
    assert looking.changes.report()['results'] == {'access_code': 'pending'}
    looking.tick()
    assert len(printer.tried) == 1
    # Nothing is tried while the printer stays away.
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()
    assert len(printer.tried) == 1
    # It answers (with the old access code rejected, say): the kept one is tried at once.
    printer.answer = 'accept'
    looking.on_connection('failed', reason='access_code', took_ms=200)
    looking.tick()
    assert len(printer.tried) == 2
    assert looking.changes.report()['results'] == {'access_code': 'applied'}
    assert saved == [('192.168.1.40', 'NEWCODE1')]
    results = [e['result'] for e in notes.events('connection_change')]
    assert results == ['taken', 'pending', 'applied']


def test_another_printer_is_not_tried():
    looking, notes, printer, saved, _clock = looking_for()
    report = given(looking, {'access_code': 'NEWCODE1', 'address': '192.168.1.57'},
                   printer='01P00A00009C31')
    assert report['results'] == {'address': 'not_this_printer',
                                 'access_code': 'not_this_printer'}
    assert printer.tried == [] and saved == [] and looking.link.moves == []


def test_a_wrong_value_never_replaces_a_working_one():
    for answer, devices, values in (
            ('refuse', None, {'access_code': 'WRONG001'}),
            ('silent', None, {'access_code': 'WRONG001'}),
            ('accept', {'192.168.1.57': OTHER_CERTIFICATE}, {'address': '192.168.1.57'}),
            ('accept', {}, {'address': '192.168.1.57'})):
        looking, _notes, _printer, saved, _clock = looking_for(Printer(answer), devices)
        given(looking, values)
        assert saved == [] and looking.link.moves == [] and looking.link.access_codes == []
        assert looking.config.access_code == 'OLDCODE1'
        assert looking.config.printer_ip == '192.168.1.40'


@pytest.mark.parametrize('bad', [
    None, 'x', {'id': 'c1', 'printer': SERIAL, 'values': {'access_code': 'NEWCODE1'}},
    change({}), change({'access_code': 'has space'}), change({'access_code': 'abc'}),
    change({'access_code': 'x' * 33}), change({'address': 'a/b'}), change({'other': 1}),
])
def test_a_change_of_another_shape_is_not_taken(bad):
    looking, notes, printer, _saved, _clock = looking_for()
    looking.changes.given(bad)
    looking.tick()
    assert looking.changes.report() is None and printer.tried == []
    assert (bad is None) == (notes.events('note') == [] and
                             not [n for n in notes.notes if n[0] == 'connection_change_unread'])


def test_the_new_access_code_is_in_nothing_the_connector_passes_on(tmp_path):
    """Every place the connector writes to: its screen, its log file, its telemetry reports,
    the printer's messages it passes on, and the sync's report of the change; for a code
    taken, tried, kept `pending` and rejected."""
    code = made_up_code()
    clock = FakeClock(now=0.0)
    wall = lambda: 1_765_065_000.0 + clock()          # noqa: E731
    config = ConnectorConfig(printer_ip='192.168.1.40', printer_serial=SERIAL,
                             access_code='OLDCODE1', connector_id='d3f8a61c09b27e450')
    telemetry = telemetry_module.Telemetry(FakeRelay(token='signed'), config, clock=clock,
                                           wall=wall, boot='b71c0e2a')
    messages = PrinterMessages(access_code=config.access_code, clock=clock)
    messages.told(True)
    screen = []
    log_file = LogFile(str(tmp_path / 'logs'), wall)
    telling = Telling(screen.append, log_file, telemetry, wall)
    printer = Printer('silent')
    from penguin_delivery_connector import looking as looking_module
    from penguin_delivery_connector import outage
    network = FakeNetwork(clock, devices={'192.168.1.40': PAIRED_CERTIFICATE})
    looker = looking_module.Looking(
        config, __import__('outage_fakes').FakeLink(), telling, tools=network.tools(),
        outage=outage.Outage(clock=clock, wall=wall), clock=clock, wall=wall,
        login=printer.login, connector_id=config.connector_id, os_name='Linux',
        add_secret=lambda c: (telemetry.add_secret(c), messages.add_access_code(c)))
    sent = []
    looker.changes.given(change({'access_code': code}))
    sent.append(looker.changes.report())
    looker.tick()                                     # pending
    sent.append(looker.changes.report())
    # The printer sends a message holding the code (it never does, but nothing may pass it).
    messages.arrived(json.dumps({'print': {'note': f'code {code}'}}).encode(), wall())
    messages.arrived(f'raw {code}'.encode(), wall())
    printer.answer = 'refuse'
    looker.on_connection('failed', reason='access_code', took_ms=200)
    looker.tick()                                     # rejected
    sent.append(looker.changes.report())
    telling.say(f'a line that names {code} by accident')
    telling.note('note', f'a note that names {code} by accident', detail=f'and {code}')
    log_file.close()
    assert [r['results'] for r in sent] == [{'access_code': None},
                                           {'access_code': 'pending'},
                                           {'access_code': 'rejected'}]
    everything = {'the sync': json.dumps(sent), 'telemetry': json.dumps(telemetry.pending()),
                  'printer messages': json.dumps(messages.waiting(1 << 20)),
                  'the screen': '\n'.join(screen)}
    for name in os.listdir(tmp_path / 'logs'):
        everything[name] = (tmp_path / 'logs' / name).read_text(encoding='utf-8')
    assert [where for where, text in everything.items() if code in text] == []
    assert '[access code]' in everything['the screen']
    assert len(printer.tried) == 2
