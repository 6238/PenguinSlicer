"""Additions, the connector's half (rule 3 of the several printers design's "Adding and
removing across a restart", and the table of an addition's results under "When things fail").

A user adds a printer on the page by its serial number, IP address and access code; the relay
hands the addition to its printer connector in a sync answer's `connection_changes` (`add`
true). The connector checks additions off its sync loop, one at a time, one check per
addition id; lists in every sync body's `checking` each addition collected and neither
reported nor abandoned; writes an addition's printer through the settings file's one writer
only under the token it was collected under and never under an id forgotten in this run; and
reports one result word for it. Each check is a fake printer's answer here; the real check
(the certificate, the login and the first status) is `check_printer`, tested at the end with
fake tools."""
import pytest

from penguin_delivery_connector import additions as additions_module
from penguin_delivery_connector import certificate as certificate_module
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import connection_check
from penguin_delivery_connector.run_loop import InlineExecutor

P1, P2, P3 = 'p2179899153f1b1a3', 'p8e04c6a1d93b257f', 'p4d7a2c90e1f3b685'
C1, C2, C3 = 'c1e6b04a97d2f3c58', 'c5a0e93d17b4f628c', 'c0f2d48b6a1e3c975'
PAIRED = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-12-18T09:12:04Z'}


def addition(ident=C1, printer=P2, serial='01S00C00000002', address='192.168.1.52',
             code='12345678'):
    return {'id': ident, 'printer': printer, 'add': True,
            'values': {'serial': serial, 'address': address, 'access_code': code}}


class FakePrinters:
    """The printers on the network: serial -> result word of a check; every check asked."""

    def __init__(self, **results):
        self.results = results
        self.asked = []
        self.during = None

    def __call__(self, host, ports, serial, access_code):
        self.asked.append((host, ports, serial, access_code))
        if self.during is not None:
            self.during()
        return self.results.get(serial, additions_module.APPLIED)


class Held:
    """An executor that keeps each check until the test runs it."""

    def __init__(self):
        self.pending = []

    def submit(self, fn):
        self.pending.append(fn)

    def run_one(self):
        self.pending.pop(0)()


def make(*held, check=None, executor=None, token='tok-1', hosted=False):
    config = cfg.ConnectorConfig(backend_url='http://192.168.1.5:6238', token=token,
                                 pairing=dict(PAIRED), printers=list(held),
                                 path='/nowhere/config.toml')
    writer = cfg.SettingsWriter(config, save=lambda c: None)
    notes, secrets, added = [], [], []
    taken = additions_module.Additions(
        writer=writer, check=check or FakePrinters(), executor=executor or InlineExecutor(),
        note=lambda kind, text, **f: notes.append((kind, text, f)),
        add_secret=secrets.append, on_added=added.append,
        token=lambda: writer.config.token, ports_allowed=not hosted)
    return taken, writer, notes, secrets, added


def test_an_addition_is_checked_written_and_reported_applied():
    printers = FakePrinters()
    taken, writer, notes, secrets, added = make(check=printers)
    taken.given(addition())
    assert secrets == ['12345678']
    assert taken.checking() == [P2]
    taken.work()
    assert printers.asked == [('192.168.1.52', None, '01S00C00000002', '12345678')]
    entry = writer.entry(P2)
    assert (entry.printer_ip, entry.printer_serial, entry.access_code, entry.pairing,
            entry.printer_found_by) == ('192.168.1.52', '01S00C00000002', '12345678',
                                        PAIRED['paired_at'], 'typed')
    assert added == [entry]
    assert taken.checking() == []
    assert taken.reports() == [{'id': C1, 'printer': P2, 'results': {'add': 'applied'},
                                'existing': None}]
    for _kind, text, fields in notes:
        assert '12345678' not in text and '12345678' not in str(fields)


@pytest.mark.parametrize('result', ['rejected', 'address_silent', 'address_other_serial',
                                    'not_accepting'])
def test_each_failure_is_reported_and_nothing_written(result):
    taken, writer, _notes, _secrets, added = make(
        check=FakePrinters(**{'01S00C00000002': result}))
    taken.given(addition())
    taken.work()
    assert writer.entry(P2) is None and added == []
    assert taken.reports() == [{'id': C1, 'printer': P2, 'results': {'add': result},
                                'existing': None}]


def test_a_report_goes_once_a_sync_carrying_it_was_answered():
    taken, *_ = make()
    taken.given(addition())
    taken.work()
    sent = taken.reports()
    taken.synced(sent)
    assert taken.reports() == []


def test_the_same_addition_handed_out_twice_while_checked_is_checked_once():
    executor = Held()
    printers = FakePrinters()
    taken, *_ = make(check=printers, executor=executor)
    taken.given(addition())
    taken.work()
    taken.given(addition())                 # the other relay hands it out again
    taken.work()
    assert len(executor.pending) == 1
    executor.run_one()
    taken.work()
    assert len(printers.asked) == 1 and executor.pending == []


def test_one_check_at_a_time_in_the_order_collected():
    executor = Held()
    taken, *_ = make(executor=executor)
    taken.given(addition())
    taken.given(addition(C2, P3, serial='01S00C00000003'))
    taken.work()
    assert len(executor.pending) == 1 and taken.checking() == [P2, P3]
    executor.run_one()
    taken.work()
    executor.run_one()
    assert [r['printer'] for r in taken.reports()] == [P2, P3]


def test_an_addition_whose_printer_is_held_with_its_serial_is_applied_at_once():
    held = cfg.PrinterSettings(printer=P2, printer_serial='01S00C00000002',
                               pairing=PAIRED['paired_at'])
    printers = FakePrinters()
    taken, *_ = make(held, check=printers)
    taken.given(addition())
    assert taken.reports() == [{'id': C1, 'printer': P2, 'results': {'add': 'applied'},
                                'existing': None}]
    assert taken.checking() == [] and printers.asked == []


def test_a_serial_held_under_another_id_is_already_added():
    held = cfg.PrinterSettings(printer=P1, printer_serial='01S00C00000002',
                               pairing=PAIRED['paired_at'])
    printers = FakePrinters()
    taken, writer, *_ = make(held, check=printers)
    taken.given(addition())
    taken.work()
    assert taken.reports() == [{'id': C1, 'printer': P2, 'results': {'add': 'already_added'},
                                'existing': P1}]
    assert printers.asked == [] and writer.entry(P2) is None


def test_a_serial_held_as_unknown_is_checked_and_replaced():
    unknown = cfg.PrinterSettings(printer=P1, printer_serial='01S00C00000002', unknown=True)
    taken, writer, *_ = make(unknown)
    taken.given(addition())
    taken.work()
    assert [p.printer for p in writer.config.printers] == [P2]


def test_a_forget_during_the_check_abandons_it_and_writes_nothing():
    printers = FakePrinters()
    taken, writer, *_ = make(check=printers)
    printers.during = lambda: (taken.forget(P2), writer.forget(P2))
    taken.given(addition())
    taken.work()
    assert writer.entry(P2) is None
    assert taken.reports() == [] and taken.checking() == []


def test_a_forget_of_an_addition_waiting_behind_another_abandons_it():
    executor = Held()
    taken, writer, *_ = make(executor=executor)
    taken.given(addition())
    taken.given(addition(C2, P3, serial='01S00C00000003'))
    taken.work()
    taken.forget(P3)
    writer.forget(P3)
    assert taken.checking() == [P2]
    executor.run_one()
    taken.work()
    assert executor.pending == [] and [r['printer'] for r in taken.reports()] == [P2]


def test_a_change_of_token_abandons_every_collected_addition():
    printers = FakePrinters()
    taken, writer, *_ = make(check=printers)
    printers.during = lambda: writer.set_token('tok-2')
    taken.given(addition())
    taken.work()
    assert writer.entry(P2) is None and taken.reports() == [] and taken.checking() == []


def test_abandon_all_drops_the_queue_and_the_check_running():
    executor = Held()
    taken, writer, *_ = make(executor=executor)
    taken.given(addition())
    taken.given(addition(C2, P3, serial='01S00C00000003'))
    taken.work()
    taken.abandon_all()
    assert taken.checking() == []
    executor.run_one()
    taken.work()
    assert writer.config.printers == [] and taken.reports() == []


def test_an_addition_of_another_shape_is_not_taken_and_said():
    taken, _writer, notes, secrets, _added = make()
    for bad in (addition(ident='x'), addition(printer='y'), addition(serial='short'),
                addition(serial='0' * 33), addition(serial='01S00C0000000!'),
                addition(address=''), addition(address='a b'), addition(code='abc'),
                addition(code='with space'), {'id': C1, 'printer': P2, 'add': True}):
        taken.given(bad)
    assert taken.checking() == [] and secrets == []
    # Said once for each shape of keys, never once a sync.
    assert [kind for kind, *_ in notes] == ['addition_unread', 'addition_unread']


def test_the_simulated_printers_ports_travel_in_the_address_from_a_front_server_not_hosted():
    printers = FakePrinters()
    taken, writer, *_ = make(check=printers)
    taken.given(addition(address='127.0.0.1:18883,1990'))
    taken.work()
    assert printers.asked[0][:2] == ('127.0.0.1', {'mqtt': 18883, 'ftps': 1990})
    entry = writer.entry(P2)
    assert (entry.printer_ip, entry.printer_mqtt_port, entry.printer_ftps_port) == (
        '127.0.0.1', 18883, 1990)


@pytest.mark.parametrize('ports', ['1,2,3', 'a,b', '0,990', '8883,70000', '-1,2'])
def test_an_address_whose_ports_are_not_two_ports_is_not_taken(ports):
    """`pair --printer-ports` refused these before the ports moved into the address."""
    assert additions_module.read(addition(address=f"127.0.0.1:{ports}"),
                                ports_allowed=True) is None


def test_a_hosted_front_servers_address_with_ports_uses_the_printers_own():
    printers = FakePrinters()
    taken, *_ = make(check=printers, hosted=True)
    taken.given(addition(address='127.0.0.1:18883,1990'))
    taken.work()
    assert printers.asked[0][:2] == ('127.0.0.1', None)


def test_a_full_settings_file_leaves_the_addition_unwritten_and_unreported():
    held = [cfg.PrinterSettings(printer=f'p{n:016x}', printer_serial=f'09S00C0000{n:04d}',
                                pairing=PAIRED['paired_at']) for n in range(10)]
    taken, writer, notes, *_ = make(*held)
    taken.given(addition())
    taken.work()
    assert writer.entry(P2) is None and taken.reports() == []
    assert 'addition_not_written' in [kind for kind, *_ in notes]


def test_a_check_that_raises_is_not_accepting():
    def broken(*_args):
        raise RuntimeError('the library broke')

    taken, *_ = make(check=broken)
    taken.given(addition())
    taken.work()
    assert taken.reports()[0]['results'] == {'add': 'not_accepting'}


def test_a_result_is_named_again_when_the_relay_hands_the_addition_out_again():
    """A result reported and synced, then the same addition handed out again (its sync answer
    reached the relay that does not hold it): the same word is reported again, never a second
    check."""
    printers = FakePrinters(**{'01S00C00000002': 'rejected'})
    taken, *_ = make(check=printers)
    taken.given(addition())
    taken.work()
    taken.synced(taken.reports())
    taken.given(addition())
    assert taken.reports()[0]['results'] == {'add': 'rejected'} and len(printers.asked) == 1


def test_news_moves_at_each_collection_and_result():
    taken, *_ = make(executor=Held())
    before = taken.news()
    taken.given(addition())
    assert taken.news() != before


# -- the real check, with fake tools ------------------------------------------------------

class _Certificate:
    def __init__(self, common_name):
        self.common_name = common_name
        self.serial_end = (common_name or '')[-4:].upper()


class _Session:
    def __init__(self, heard):
        self.heard = heard
        self.closed = False

    def first_message(self, serial, wait_s):
        self.asked = (serial, wait_s)
        return self.heard

    def close(self):
        self.closed = True


def run_check(certificate=None, *, login=None, read_error=None):
    seen = {}

    def read_certificate(host, port, limit_s):
        seen['read'] = (host, port, limit_s)
        if read_error is not None:
            raise read_error
        return certificate

    def logging_in(host, port, code, limit_s, *, context):
        seen['login'] = (host, port, code, limit_s, isinstance(
            context, certificate_module.CheckedContext))
        if isinstance(login, BaseException):
            raise login
        return login

    check = additions_module.check_printer(read_certificate=read_certificate,
                                           login=logging_in, serial_check_s=15.0,
                                           first_status_s=20.0)
    return check('192.168.1.52', None, '01S00C00000002', '12345678'), seen


def test_the_real_check_applies_on_a_first_status_under_the_serial():
    session = _Session(heard=True)
    result, seen = run_check(_Certificate('01S00C00000002'), login=session)
    assert result == 'applied' and session.closed
    assert seen['read'] == ('192.168.1.52', 8883, 15.0)
    assert seen['login'] == ('192.168.1.52', 8883, '12345678',
                             connection_check.LOGIN_LIMIT_S, True)
    assert session.asked == ('01S00C00000002', 20.0)


def test_the_real_check_gives_each_failure_its_word():
    assert run_check(None)[0] == 'address_silent'
    assert run_check(read_error=OSError('timed out'))[0] == 'address_silent'
    assert run_check(_Certificate(None))[0] == 'address_silent'
    assert run_check(_Certificate('01S00C00000009'))[0] == 'address_other_serial'
    assert run_check(_Certificate('01S00C00000002'),
                     login=connection_check.LoginRefused('no'))[0] == 'rejected'
    assert run_check(_Certificate('01S00C00000002'),
                     login=OSError('refused'))[0] == 'not_accepting'
    assert run_check(_Certificate('01S00C00000002'), login=_Session(heard=False))[0] == \
        'not_accepting'
