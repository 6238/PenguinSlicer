"""The search for several printers (the several printers design, "The printer connector's own
computer": one `Looking` for each printer, and the search looks for each printer's serial in
turn on one pass of the network)."""
from connector_fakes import FakeClock
from outage_fakes import (OTHER_CERTIFICATE, OTHER_SERIAL, PAIRED_CERTIFICATE, SERIAL,
                          FakeLink, FakeNetwork, make_looking)
from penguin_delivery_connector import config as config_module
from penguin_delivery_connector import looking as looking_module
from penguin_delivery_connector import observe
from test_connector_search import LINUX


def test_one_pass_reads_each_certificate_once_for_every_serial():
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={'192.168.1.61': OTHER_CERTIFICATE,
                                          '192.168.1.70': PAIRED_CERTIFICATE},
                          tool_output=LINUX)
    addresses = observe.addresses_to_search('192.168.1.23', 24)
    first, second, third = observe.search_many(network.tools(), addresses,
                                               [SERIAL, OTHER_SERIAL, '01P00A0000AAAA'])
    assert (first.found, second.found, third.found) == ('192.168.1.70', '192.168.1.61', None)
    # The other printer searched for is no stranger: neither is in another's `others`.
    assert first.others == second.others == third.others == []
    looks = [look for look in network.looks if look[0] == 'certificate']
    assert len(looks) == 254, 'one look at each address for all three serials'


def test_a_stranger_is_in_every_search_and_the_pass_ends_once_all_are_found():
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={'192.168.1.2': PAIRED_CERTIFICATE,
                                          '192.168.1.3': OTHER_CERTIFICATE},
                          tool_output=LINUX)
    addresses = observe.addresses_to_search('192.168.1.23', 24)
    (found,) = observe.search_many(network.tools(), addresses, [SERIAL])
    assert found.found == '192.168.1.2' and found.others == [('192.168.1.3', '9C31')]
    assert len([look for look in network.looks if look[0] == 'certificate']) == 50


def out_of_reach(clock, network, searcher, serial, ip):
    config = config_module.ConnectorConfig(printer_ip=ip, printer_serial=serial,
                                           access_code='OLDCODE1',
                                           connector_id='d3f8a61c09b27e450')
    looking, notes = make_looking(clock, network=network, config=config, link=FakeLink(ip))
    looking.config = config.first()
    looking.searcher = searcher
    searcher.register(looking)
    looking.on_connection('lost')
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    return looking, notes


def test_the_looking_whose_search_falls_due_searches_for_every_printer_out_of_reach():
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, devices={'192.168.1.61': OTHER_CERTIFICATE,
                                          '192.168.1.70': PAIRED_CERTIFICATE},
                          tool_output=LINUX)
    searcher = looking_module.Searcher()
    first, first_notes = out_of_reach(clock, network, searcher, SERIAL, '192.168.1.40')
    second, second_notes = out_of_reach(clock, network, searcher, OTHER_SERIAL,
                                        '192.168.1.41')
    first.tick()
    second.tick()                                    # the probes
    clock.advance(60)
    first.tick()                                     # the first's search, for both
    # Two batches of fifty: both found by the address 70, where the pass ends.
    assert len([look for look in network.looks if look[0] == 'certificate']) == 100
    assert first.link.ip == '192.168.1.70' and second.link.ip == '192.168.1.61'
    assert first.config.printer_ip == '192.168.1.70'
    assert second.config.printer_ip == '192.168.1.61'
    assert not second.outage.search_due()
    second.tick()                                    # no second pass
    assert len([look for look in network.looks if look[0] == 'certificate']) == 100
    assert first_notes.events('printer_follow_refused') == []
    assert second_notes.events('printer_follow_refused') == []


def test_a_stopped_looking_is_searched_for_no_more():
    searcher = looking_module.Searcher()
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, tool_output=LINUX)
    looking, _notes = out_of_reach(clock, network, searcher, SERIAL, '192.168.1.40')
    looking.stop()
    assert searcher.lookings == []
