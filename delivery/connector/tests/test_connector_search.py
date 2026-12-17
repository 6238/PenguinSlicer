"""The search and following (observe.py, looking.py): the search sends nothing but the
handshake, a device with another serial number is never followed, an announcement alone moves
nothing, and the printer found at a new address is followed, written to the settings and
reported."""

import pytest

from connector_fakes import FakeClock
from outage_fakes import (OTHER_CERTIFICATE, PAIRED_CERTIFICATE, SERIAL, FakeNetwork,
                          make_looking, tool_output)
from penguin_delivery_connector import certificate, observe
from test_connector_serial_check import FakeSecureSocket
from outage_fakes import certificate_der

LINUX = {'ping': tool_output('Linux', 'ping_silent'),
         'ip': lambda argv: {'neigh': '', '-o': tool_output('Linux', 'network'),
                             'route': tool_output('Linux', 'route')}[argv[1]]}


def searching(devices, **kwargs):
    """A looking in an outage whose case calls for a search, the search due."""
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices=devices, tool_output=LINUX)
    looking, notes = make_looking(clock, network=network, **kwargs)
    looking.on_connection('lost')
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()                                   # the probe: no_answer
    assert looking.outage.case == 'no_answer'
    clock.advance(60)
    looking.tick()                                   # the search at one minute
    return looking, notes, network, clock


def test_the_search_sends_nothing_but_the_handshake(monkeypatch):
    looking, _notes, network, _clock = searching({})
    looks = [look for look in network.looks if look[0] == 'certificate']
    assert len(looks) == 254 and {port for _, _, port in looks} == {8883}
    assert network.logins() == []
    # The real reading of a certificate: the handshake, the certificate, the close.
    secure = FakeSecureSocket(certificate_der('serial-9c31'))

    class Raw:
        closed = False

        def close(self):
            self.closed = True

    raw = Raw()

    class Context:
        def wrap_socket(self, sock):
            assert sock is raw
            return secure

    monkeypatch.setattr(observe.socket, 'create_connection', lambda *a, **k: raw)
    monkeypatch.setattr(certificate, 'unverified_context', Context)
    found = observe.read_certificate('192.168.1.61', 8883, 1.0)
    assert found.serial_end == '9C31'
    assert secure.sent == b'' and secure.closed and raw.closed


def test_the_search_takes_its_batches_of_fifty_at_one_second_each():
    looking, _notes, _network, clock = searching({})
    search = looking.outage.search
    assert search.addresses == 254 and search.found is None
    # Six batches of 50 at once, the last of 3: about 6 seconds, as the reference says.
    assert search.took_ms == 6000


def test_no_network_larger_than_1022_addresses_is_searched():
    assert len(observe.addresses_to_search('10.0.0.5', 22)) == 1022
    assert observe.addresses_to_search('10.0.0.5', 21) == []
    assert observe.addresses_to_search('10.0.0.5', None) == []
    assert observe.addresses_to_search(None, 24) == []


def test_a_search_with_no_address_to_look_at_is_not_reported():
    """The network not read (or too large, or public): the search falls due and looks
    nowhere, so no search is reported ("Searched 0 addresses" would say nothing true)."""
    unread = dict(LINUX, ip=lambda argv: {'neigh': '', '-o': '',
                                          'route': tool_output('Linux', 'route')}[argv[1]])
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={}, tool_output=unread)
    looking, notes = make_looking(clock, network=network)
    looking.on_connection('lost')
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()
    clock.advance(60)
    looking.tick()
    assert looking.outage.search is None
    assert not looking.outage.search_due(), 'not waiting to look nowhere again'
    assert all('search_addresses' not in e for e in notes.events('printer_probe'))
    assert looking.outage.report().get('search') is None


def test_only_a_private_network_is_searched():
    """A computer whose own address is public (some campuses hand them out) would otherwise
    open the status port at other people's addresses."""
    for own in ('10.0.0.5', '172.16.4.5', '192.168.1.23'):
        assert len(observe.addresses_to_search(own, 24)) == 254, own
    for own in ('8.8.4.23', '100.64.0.5', '169.254.1.5', '127.0.0.5'):
        assert observe.addresses_to_search(own, 24) == [], own


def test_another_serial_is_never_followed():
    looking, notes, network, _clock = searching({'192.168.1.61': OTHER_CERTIFICATE})
    assert looking.link.ip == '192.168.1.40' and looking.link.moves == []
    assert notes.events('printer_followed') == []
    assert notes.events('printer_follow_refused') == [
        {'address': '192.168.1.61', 'found_by': 'searched', 'other_serial_end': '9C31'}]
    assert looking.outage.search.found is None


def announced(looking, ip, serial=SERIAL, name='Shop H2S'):
    looking.announced({'serial': serial, 'model': 'H2S', 'name': name, 'ip': ip})
    looking.tick()


def test_an_announcement_alone_moves_nothing():
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={'192.168.1.57': OTHER_CERTIFICATE},
                          tool_output=LINUX)
    saved = []
    looking, notes = make_looking(clock, network=network, saved=saved)
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()
    for ip in ('192.168.1.57', '192.168.1.58'):      # another serial, and nothing there
        announced(looking, ip)
    assert looking.link.moves == [] and saved == []
    assert notes.events('printer_follow_refused') == [
        {'address': '192.168.1.57', 'found_by': 'discovered', 'other_serial_end': '9C31'},
        {'address': '192.168.1.58', 'found_by': 'discovered', 'other_serial_end': None}]
    # Another printer's announcement is not about this printer at all.
    announced(looking, '192.168.1.57', serial='01P00A00009C31')
    assert len(notes.events('printer_follow_refused')) == 2
    # An announcement whose address fails the serial check names nothing: any device that
    # knows the serial number could otherwise rename the printer.
    assert looking.link.name is None and looking.link.model is None
    # At the address in use, where the paired printer is, its name is taken.
    network.devices['192.168.1.40'] = PAIRED_CERTIFICATE
    announced(looking, '192.168.1.40', name='Shop H2S')
    assert looking.link.name == 'Shop H2S' and looking.link.model == 'H2S'
    # Taken once: the same name again makes no new handshake.
    looks = len(network.looks)
    announced(looking, '192.168.1.40', name='Shop H2S')
    assert len(network.looks) == looks


def test_an_announcement_where_the_serial_check_passes_is_followed():
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={'192.168.1.57': PAIRED_CERTIFICATE},
                          tool_output=LINUX)
    looking, notes = make_looking(clock, network=network)
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()
    announced(looking, '192.168.1.57')
    assert looking.link.moves == [('192.168.1.57', 'discovered')]
    assert looking.link.name == 'Shop H2S'
    assert notes.events('printer_followed') == [
        {'from': '192.168.1.40', 'to': '192.168.1.57', 'found_by': 'discovered'}]


def test_the_printer_is_followed():
    saved = []
    looking, notes, network, clock = searching({'192.168.1.61': OTHER_CERTIFICATE,
                                                '192.168.1.57': PAIRED_CERTIFICATE},
                                               saved=saved)
    assert looking.link.moves == [('192.168.1.57', 'searched')]
    assert saved == [('192.168.1.57', 'OLDCODE1')]
    assert looking.config.printer_found_by == 'searched'
    assert notes.events('printer_followed') == [
        {'from': '192.168.1.40', 'to': '192.168.1.57', 'found_by': 'searched'}]
    [line] = notes.screen
    assert line.startswith("The printer's IP address changed from 192.168.1.40 to "
                           "192.168.1.57 at ") and line.endswith(
        'PenguinSlicer found the printer by its serial number and reconnected.')
    # The connection is made again there, and the printer speaks: the outage ends.
    looking.heard()
    clock.advance(254)
    keys = looking.snapshot_keys({'state': 'idle', 'printer': {'model': 'H2S', 'name': None,
                                                              'serial': SERIAL}})
    # The printer's entry in the sync body (several printers): how it was found and when,
    # never its address nor any character of its serial.
    assert (keys['found_by'], keys['found_age_s']) == ('searched', 254)
    assert 'printer' not in keys and '192.168.1.57' not in str(keys)
    assert keys['followed'] == {'age_s': 254}
    assert keys['outage'] is None and keys['connection_change'] is None
    # For 24 hours.
    clock.advance(24 * 3600)
    assert looking.snapshot_keys({'state': 'idle'})['followed'] is None


@pytest.mark.parametrize('state, outage', [('unreachable', True), ('idle', False)])
def test_the_outage_travels_only_while_the_printer_is_unreachable(state, outage):
    looking, _notes, _network, _clock = searching({})
    keys = looking.snapshot_keys({'state': state})
    assert (keys['outage'] is not None) is outage
    if outage:
        assert keys['outage']['search'] == {'age_s': 0, 'addresses': 254, 'found': False}
