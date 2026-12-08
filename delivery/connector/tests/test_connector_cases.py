"""The case of an outage (outage.py): each from exactly its own observations, the first that
holds deciding, and none from an observation that was not read. The rows are the design's
table of cases and the reference's appendix B."""

import pytest

from connector_fakes import FakeClock
from penguin_delivery_connector import observe, outage
from penguin_delivery_connector.observe import Probe

#: A computer that has not moved: its network and router read, the same as at the last
#: connection.
SAME = dict(address_now='192.168.1.23', address_then='192.168.1.23', same_network=True,
            same_router=True)
#: Silent: every port silent, no ping answered, no hardware address answering.
SILENT = dict(status_port='silent', file_port='silent', ping='silent', device='none', **SAME)


def probe(**values):
    return Probe(**{**SILENT, **values})


#: Each case, and the observations of its row: (last try's reason, the login, the probe, a
#: serial number read by the standing connection).
ROWS = {
    'access_code_rejected': ('access_code', None, probe(status_port='open', file_port='open',
                                                        ping='answered', device='printer'),
                             None),
    'connected_no_status': (None, outage.ACCEPTED_NO_STATUS, None, None),
    'connector_computer_moved': ('timeout', None, probe(address_now='10.0.0.57',
                                                        same_network=False), None),
    'other_device': ('tls', None, probe(status_port='open', file_port='open',
                                        ping='answered'), '9C31'),
    'blocked_on_computer': ('no_route', None, probe(status_port='no_route',
                                                    file_port='no_route', ping='not_read',
                                                    device='not_read', blocked=True), None),
    'printer_not_accepting': ('timeout', None, probe(ping='answered', ping_ms=3), None),
    'no_answer': ('timeout', None, probe(), None),
    'not_known': ('other', None, probe(ping='not_read'), None),
}


def decided(reason, login, seen, other):
    return outage.decide(last_reason=reason, login=login, probe=seen, other_serial_end=other)


@pytest.mark.parametrize('case', outage.CASES)
def test_each_case_from_its_own_observations(case):
    assert decided(*ROWS[case]) == case


@pytest.mark.parametrize('form', [
    dict(device='other'),                                   # another hardware address
    dict(status_port='open', other_serial_end='9C31'),      # another serial in a probe
])
def test_other_device_in_both_its_forms(form):
    assert decided('timeout', None, probe(**form), None) == 'other_device'


@pytest.mark.parametrize('form', [
    dict(device='printer'),                                 # the printer's own address
    dict(status_port='refused', file_port='refused'),       # a port refuses
    dict(status_port='open', file_port='open'),             # opens, the login unanswered
])
def test_printer_not_accepting_in_each_of_its_forms(form):
    assert decided('timeout', None, probe(**form), None) == 'printer_not_accepting'


def test_the_router_alone_moves_the_computer():
    assert decided('timeout', None, probe(same_router=False), None) \
        == 'connector_computer_moved'


def test_the_first_case_that_holds_decides():
    moved = dict(same_network=False)
    # A rejection: the paired printer answered, so the computer's network is beside the point.
    assert decided('access_code', None, probe(**moved), '9C31') == 'access_code_rejected'
    assert decided(None, outage.ACCEPTED_NO_STATUS, probe(**moved), None) \
        == 'connected_no_status'
    assert decided('no_route', None, probe(device='other', blocked=True), None) \
        == 'other_device'
    assert decided('no_route', None, probe(ping='answered', blocked=True), None) \
        == 'blocked_on_computer'
    assert decided('timeout', None, probe(ping='answered', status_port='silent'), None) \
        == 'printer_not_accepting'


def test_a_moved_computer_is_told_before_another_printer_at_the_address():
    seen = probe(same_network=False, status_port='open', other_serial_end='9C31')
    assert decided('tls', None, seen, '9C31') == 'connector_computer_moved'


@pytest.mark.parametrize('case, not_read, instead', [
    # no_answer needs the ping and the ports read.
    ('no_answer', dict(ping='not_read'), 'not_known'),
    ('no_answer', dict(status_port='not_read'), 'not_known'),
    # a computer whose network was not read has not moved, and a printer silent there is
    # no_answer (appendix C: "the router is not read ... no_answer").
    ('no_answer', dict(same_network=None, same_router=None), 'no_answer'),
    ('connector_computer_moved', dict(same_network=None), 'no_answer'),
    # without the file of the last connection there is no device to compare.
    ('other_device', dict(device='not_read'), 'no_answer'),
    ('printer_not_accepting', dict(ping='not_read', device='not_read'), 'not_known'),
    # blocked_on_computer is asked only on macOS: elsewhere it is not read.
    ('blocked_on_computer', dict(blocked=None, ping='silent', device='none'), 'no_answer'),
])
def test_a_case_needing_an_observation_not_read_does_not_hold(case, not_read, instead):
    reason = {'blocked_on_computer': 'no_route'}.get(case, 'timeout')
    base = {'connector_computer_moved': dict(same_network=False),
            'other_device': dict(device='other'),
            'printer_not_accepting': dict(ping='answered'),
            'blocked_on_computer': dict(status_port='no_route', file_port='no_route',
                                        blocked=True)}.get(case, {})
    assert decided(reason, None, probe(**base), None) == case
    assert decided(reason, None, probe(**{**base, **not_read}), None) == instead


def test_no_probe_is_not_known_but_for_the_two_cases_a_try_alone_shows():
    assert decided('timeout', None, None, None) == 'not_known'
    assert decided('access_code', None, None, None) == 'access_code_rejected'


def test_a_rejection_then_silence_is_no_answer_with_the_rejection_kept():
    clock = FakeClock(now=0.0)
    watch = outage.Outage(clock=clock, wall=lambda: 1e9 + clock())
    watch.heard()
    clock.advance(1)
    watch.lost()
    for _ in range(3):
        clock.advance(10)
        watch.failed('access_code', 0.2)
    assert watch.report()['case'] == 'access_code_rejected'
    rejected_at = clock()
    clock.advance(60)
    watch.failed('timeout', 5)
    # The case waits for the probe the new reason calls: never the old probe with a new try.
    assert watch.probe_due() and watch.report()['case'] == 'access_code_rejected'
    watch.take_probe(probe())
    report = watch.report()
    assert report['case'] == 'no_answer'
    assert report['rejected_age_s'] == int(clock() - rejected_at) == 60
    assert report['tries'] == 4 and report['last_reason'] == 'timeout'
    assert report['last_try_took_s'] == 5


def test_a_message_ends_the_outage_and_a_later_one_starts_afresh():
    clock = FakeClock(now=0.0)
    watch = outage.Outage(clock=clock, wall=lambda: clock())
    watch.failed('access_code', 0.1)
    watch.heard()
    assert not watch.active
    clock.advance(5)
    watch.failed('timeout', 5)
    report = watch.report()
    assert report['tries'] == 1 and report['rejected_age_s'] is None
    assert report['last_message_age_s'] == 5 and report['last_message_from'] == 'run'


def test_a_login_with_no_status_for_its_setting_is_connected_no_status():
    clock = FakeClock(now=0.0)
    watch = outage.Outage(clock=clock, wall=lambda: clock(),
                          settings=outage.OutageSettings(no_status_s=10))
    watch.connected()
    clock.advance(9.9)
    watch.tick()
    assert not watch.active
    clock.advance(0.2)
    watch.tick()
    assert watch.active and watch.report()['case'] == 'connected_no_status'
    watch.heard()
    assert not watch.active


def test_the_reports_values_when_nothing_was_read():
    clock = FakeClock(now=0.0)
    report = outage.Outage(clock=clock, wall=lambda: clock()).report()
    assert report == {
        'case': 'not_known', 'case_age_s': 0, 'last_message_age_s': None,
        'last_message_from': None, 'tries': 0, 'last_try_age_s': None,
        'last_try_took_s': None, 'last_reason': None, 'rejected_age_s': None,
        'ports': {'status_port': 'not_read', 'file_port': 'not_read'}, 'ping': 'not_read',
        'ping_ms': None, 'device': 'not_read',
        'computer': {'address_now': None, 'address_then': None, 'same_network': None,
                     'same_router': None},
        'other_serial_end': None, 'search': None}


def test_a_public_address_travels_as_the_word_public():
    assert observe.travelling('192.168.1.40') == '192.168.1.40'
    assert observe.travelling('10.0.0.57') == '10.0.0.57'
    assert observe.travelling('203.0.113.7') == 'public'
    assert observe.travelling('2001:db8::1') == 'public'
    assert observe.travelling('fe80::1') == 'fe80::1'
    assert observe.travelling('printer.local') == 'printer.local'
    assert observe.travelling(None) is None
