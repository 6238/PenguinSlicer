"""The probe (observe.py) and the rhythm of the probe and the search (outage.py), on a fake
clock: each system's tool output read by its row of TOOLS (recorded output, BELIEVED until a
calibration run, tests/fixtures/tools/README.md), and when a probe and a search fall due."""

import pytest

from connector_fakes import FakeClock
from outage_fakes import PAIRED_CERTIFICATE, FakeNetwork, tool_output
from penguin_delivery_connector import observe, outage
from penguin_delivery_connector.observe import Probe

SYSTEMS = ('Linux', 'macOS', 'Windows')
PRINTER, ROUTER, OWN = '192.168.1.40', '192.168.1.1', '192.168.1.23'


@pytest.mark.parametrize('system', SYSTEMS)
def test_each_systems_tool_output(system):
    row = observe.TOOLS[system]
    assert row.believed
    assert observe.read_ping(row, tool_output(system, 'ping_answered')) == ('answered', 3)
    # Windows' ping says "Reply from" for an unreachable host too: only TTL= counts.
    assert observe.read_ping(row, tool_output(system, 'ping_silent')) == ('silent', None)
    assert observe.read_ping(row, None) == ('not_read', None)
    neighbours = tool_output(system, 'neighbours')
    # The router's entry counts; the printer's, stale or refreshed by no ping, never does.
    assert observe.read_neighbour(row, neighbours, ROUTER, 'answered') == '02:00:00:00:00:01'
    assert observe.read_neighbour(row, neighbours, PRINTER, 'silent') == ''
    if not row.reachable:
        # A table with no standing (macOS's arp): the entry counts once the ping answered.
        assert observe.read_neighbour(row, neighbours, PRINTER, 'answered') \
            == '02:00:00:4f:2a:01'
    else:
        assert observe.read_neighbour(row, neighbours, PRINTER, 'answered') == ''
    assert observe.read_neighbour(row, None, PRINTER, 'answered') is None
    assert observe.read_network(row, tool_output(system, 'network'), OWN) == 24
    assert observe.read_network(row, tool_output(system, 'network'), '10.0.0.57') is None
    assert observe.read_router(row, tool_output(system, 'route')) == ROUTER


@pytest.mark.parametrize('system', SYSTEMS)
def test_the_network_facts_run_each_systems_own_tools(system):
    row = observe.TOOLS[system]
    by_argv = {tuple(row.neighbours[:2]): 'neighbours', tuple(row.network[:2]): 'network',
               tuple(row.route[:2]): 'route', tuple(row.ping[:2]): 'ping_answered'}

    def output(argv):
        return tool_output(system, by_argv[tuple(argv[:2])])

    network = FakeNetwork(FakeClock(), os_name=system,
                          tool_output={name: output for name in
                                       {row.ping[0], row.neighbours[0], row.network[0],
                                        row.route[0]}})
    facts = observe.network_facts(network.tools(), PRINTER)
    assert (facts.address, facts.prefix, facts.ping, facts.ping_ms) == (OWN, 24, 'answered', 3)
    assert facts.router_mac == '02:00:00:00:00:01'
    ran = [look[1] for look in network.looks if look[0] == 'tool']
    assert ran[0] == tuple(observe._argv(row.ping, PRINTER))


def test_a_system_with_no_row_reads_only_the_computers_own_address():
    network = FakeNetwork(FakeClock(), os_name='Plan 9')
    facts = observe.network_facts(network.tools(), PRINTER)
    assert facts.address == OWN and facts.prefix is None and facts.ping == 'not_read'
    assert not [look for look in network.looks if look[0] == 'tool']


def test_the_probe_compares_with_the_file_of_the_last_connection():
    outputs = {'ping': tool_output('Linux', 'ping_silent'),
               'ip': lambda argv: {'neigh': tool_output('Linux', 'neighbours'),
                                   '-o': tool_output('Linux', 'network'),
                                   'route': tool_output('Linux', 'route')}[argv[1]]}
    network = FakeNetwork(FakeClock(), tool_output=outputs)
    then = {'address': OWN, 'prefix': 24, 'router_mac': '02:00:00:00:00:01',
            'printer_mac': '02:00:00:4f:2a:01'}
    seen = observe.probe(network.tools(), PRINTER, then, last_reason='timeout')
    assert (seen.status_port, seen.file_port, seen.ping) == ('silent', 'silent', 'silent')
    assert (seen.same_network, seen.same_router, seen.device) == (True, True, 'none')
    assert seen.status_port_ms == 5000
    # A computer on another network: the network differs.
    network.own = '10.0.0.57'
    networks = {'-o': '3: wlan0    inet 10.0.0.57/24 brd 10.0.0.255 scope global wlan0',
                'neigh': '', 'route': 'default via 10.0.0.1 dev wlan0'}
    network.outputs['ip'] = lambda argv: networks[argv[1]]
    moved = observe.probe(network.tools(), PRINTER, then)
    assert moved.same_network is False and moved.address_now == '10.0.0.57'
    # A network whose size was not read is not compared.
    network.outputs['ip'] = lambda argv: ''
    assert observe.probe(network.tools(), PRINTER, then).same_network is None


def test_another_serial_number_at_the_address_is_read_without_a_login():
    network = FakeNetwork(FakeClock(), devices={PRINTER: PAIRED_CERTIFICATE})
    seen = observe.probe(network.tools(), PRINTER, None, serial='01P00A00009C31')
    assert seen.status_port == 'open' and seen.other_serial_end == '4F2A'
    assert network.logins() == []


def test_macos_is_asked_only_for_a_no_route_at_once():
    network = FakeNetwork(FakeClock(), os_name='macOS', devices={PRINTER: 'no_route'},
                          system_opens=True)
    tools = network.tools()
    assert observe.probe(tools, PRINTER, None, last_reason='no_route',
                         last_try_took_s=0).blocked is True
    assert observe.probe(tools, PRINTER, None, last_reason='no_route',
                         last_try_took_s=5).blocked is False
    assert observe.probe(tools, PRINTER, None, last_reason='timeout').blocked is None
    network.os_name = 'Windows'
    assert observe.probe(network.tools(), PRINTER, None, last_reason='no_route',
                         last_try_took_s=0).blocked is None


SILENT = Probe(status_port='silent', file_port='silent', ping='silent', device='none',
               same_network=True, same_router=True)


def watch(clock, **settings):
    return outage.Outage(clock=clock, wall=lambda: clock(),
                         settings=outage.OutageSettings(**settings))


def test_the_probes_rhythm():
    clock = FakeClock(now=0.0)
    looked = watch(clock)
    looked.lost()
    assert not looked.probe_due()                 # a closed connection is no failed try
    looked.failed('timeout', 5)
    assert looked.probe_due()                     # the outage's first failed try
    looked.take_probe(SILENT)
    looked.failed('timeout', 5)
    assert not looked.probe_due()                 # the same reason again
    clock.advance(599)
    assert not looked.probe_due()
    clock.advance(1)
    assert looked.probe_due()                     # every 10 minutes
    looked.take_probe(SILENT)
    looked.failed('refused', 0)
    assert looked.probe_due()                     # a change of reason


def test_the_probes_rhythm_is_a_setting():
    clock = FakeClock(now=0.0)
    looked = watch(clock, probe_every_s=0.05)
    looked.failed('timeout', 5)
    looked.take_probe(SILENT)
    clock.advance(0.05)
    assert looked.probe_due()


def search_times(looked, clock, until, step=1.0):
    """The moments a search fell due up to `until`, each taken as it falls due."""
    due = []
    while clock() < until:
        clock.advance(step)
        looked.tick()
        if looked.search_due():
            due.append(clock())
            looked.take_search(observe.Search(addresses=254))
    return due


def test_the_searchs_rhythm_and_its_wait():
    clock = FakeClock(now=0.0)
    looked = watch(clock)
    looked.lost()
    looked.failed('access_code', 0.2)
    # At 1 and 2 minutes the case is access_code_rejected: the searches wait.
    assert search_times(looked, clock, 130) == []
    looked.failed('timeout', 5)
    assert not looked.search_due()                # waits for the probe the reason calls
    looked.take_probe(SILENT)
    assert looked.search_due()                    # once, however many came due meanwhile
    looked.take_search(observe.Search(addresses=254))
    assert not looked.search_due()
    # Then at 5 and 10 minutes, and every 30 minutes after.
    assert search_times(looked, clock, 3 * 3600) == [300, 600, 2400, 4200, 6000, 7800,
                                                    9600]


def test_the_search_waits_in_a_case_that_calls_for_none():
    clock = FakeClock(now=0.0)
    looked = watch(clock)
    looked.failed('timeout', 5)
    looked.take_probe(Probe(status_port='silent', file_port='silent', ping='not_read'))
    assert looked.report()['case'] == 'not_known'
    assert search_times(looked, clock, 700) == []


def test_the_searchs_rhythm_is_a_setting():
    clock = FakeClock(now=0.0)
    looked = watch(clock, search_after_s=(0.01, 0.02), search_every_s=0.05)
    looked.failed('timeout', 5)
    looked.take_probe(SILENT)
    assert search_times(looked, clock, 0.2, step=0.01) == pytest.approx(
        [0.01, 0.02, 0.07, 0.12, 0.17], abs=0.011)
