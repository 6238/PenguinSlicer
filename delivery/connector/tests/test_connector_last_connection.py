"""The file of the last connection (last_connection.py): written by `run` at each working
connection and at most once a minute while the printer speaks, written by `pair` when the
printer answers it, and read after a restart, so that the time of the last connection
survives a restart of the connector."""

import json
import os
from unittest import mock

from connector_fakes import FakeClock
from outage_fakes import FakeNetwork, make_looking, tool_output
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import last_connection
from test_connector_cli import BACKEND, FakePrinterLink, PairTestCase, WALL

LINUX = {'ip': lambda argv: {'neigh': tool_output('Linux', 'neighbours'),
                             '-o': tool_output('Linux', 'network'),
                             'route': tool_output('Linux', 'route')}[argv[1]]}


def test_the_time_survives_a_restart_of_the_connector(tmp_path):
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, tool_output=LINUX)
    looking, _notes = make_looking(clock, network=network, home=str(tmp_path))
    looking.on_connection('connected')
    looking.heard()
    looking.tick()
    written = last_connection.load(last_connection.path_in(str(tmp_path)))
    assert written['by'] == 'run' and written['address'] == '192.168.1.23'
    assert written['prefix'] == 24 and written['router_mac'] == '02:00:00:00:00:01'
    # The printer speaks on: the time is written again at most once a minute.
    clock.advance(30)
    looking.heard()
    looking.tick()
    assert last_connection.load(last_connection.path_in(str(tmp_path)))['at'] == written['at']
    clock.advance(31)
    looking.heard()
    looking.tick()
    again = last_connection.load(last_connection.path_in(str(tmp_path)))
    assert again['at'] == written['at'] + 61 and again['prefix'] == 24
    last_at = clock()
    # The connector restarts during an outage: a new process, a new clock, the same file.
    clock.advance(240)
    restarted, _ = make_looking(FakeClock(now=5.0), network=network, home=str(tmp_path),
                                wall=lambda: 1_765_065_000.0 + clock())
    restarted.on_connection('failed', reason='timeout', took_ms=5000)
    report = restarted.outage.report()
    assert report['last_message_from'] == 'file'
    assert report['last_message_age_s'] == int(clock() - last_at) == 240


def test_the_printers_hardware_address_is_kept_on_a_system_whose_table_has_no_standing(tmp_path):
    """macOS's neighbour table says nothing of an entry's standing, so an entry counts only
    when the printer has just answered: at a working connection it has, without a ping."""
    from penguin_delivery_connector import observe

    row = observe.TOOLS['macOS']
    by_argv = {tuple(row.neighbours[:2]): 'neighbours', tuple(row.network[:2]): 'network',
               tuple(row.route[:2]): 'route'}

    def output(argv):
        return tool_output('macOS', by_argv[tuple(argv[:2])])

    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, os_name='macOS', tool_output={
        name: output for name in {row.neighbours[0], row.network[0], row.route[0]}})
    looking, _notes = make_looking(clock, network=network, home=str(tmp_path))
    looking.on_connection('connected')
    looking.heard()
    looking.tick()
    written = last_connection.load(last_connection.path_in(str(tmp_path)))
    assert written['printer_mac'] == '02:00:00:4f:2a:01'
    assert not [look for look in network.looks
                if look[0] == 'tool' and look[1][0] == row.ping[0]], 'no ping'


def test_a_home_of_before(tmp_path):
    """A connector of now whose home has no file: no time of a last connection until the
    printer next connects, and the cases that compare with it do not hold."""
    clock = FakeClock(now=0.0)
    network = FakeNetwork(clock, tool_output={**LINUX, 'ping': tool_output('Linux',
                                                                            'ping_silent')})
    looking, _notes = make_looking(clock, network=network, home=str(tmp_path))
    looking.on_connection('failed', reason='timeout', took_ms=5000)
    looking.tick()
    report = looking.outage.report()
    assert report['last_message_age_s'] is None and report['last_message_from'] is None
    assert report['device'] == 'not_read'
    assert report['computer']['address_then'] is None
    assert report['computer']['same_network'] is None
    assert report['case'] == 'no_answer'


def test_a_damaged_file_is_none(tmp_path):
    path = last_connection.path_in(str(tmp_path))
    for text in ('', '[]', '{"at": "yesterday", "by": "run"}', '{"at": 1, "by": "me"}'):
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(text)
        assert last_connection.load(path) is None
    assert last_connection.save(os.path.join(str(tmp_path), 'no', 'such', 'f.json'),
                                at=1, by='run') is False


class TestPair(PairTestCase):
    def test_pair_writes_the_file(self):
        network = FakeNetwork(self.clock, tool_output=LINUX)
        with mock.patch.object(main_mod, 'network_tools',
                               lambda os_name, clock=None: network.tools()):
            rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        self.assertEqual(rc, 0)
        written = last_connection.load(last_connection.path_in(self.dir))
        self.assertEqual(written['by'], 'pair')
        self.assertEqual(written['at'], WALL + self.clock())
        self.assertEqual(written['printer_address'], '10.0.0.42')
        self.assertEqual(written['address'], '192.168.1.23')
        with open(last_connection.path_in(self.dir), encoding='utf-8') as handle:
            self.assertNotIn('12345678', handle.read())

    def test_a_printer_that_does_not_answer_pair_writes_no_file(self):
        from test_connector_cli import SilentPrinterLink
        self.check.fails = 'ports'
        self.run_pair(['10.0.0.42', '01P00A', '12345678'], link=SilentPrinterLink)
        self.assertFalse(os.path.exists(last_connection.path_in(self.dir)))


def test_the_file_written_by_pair_gives_the_second_last_connected_sentences_source(tmp_path):
    path = last_connection.path_in(str(tmp_path))
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump({'at': 1000.0, 'by': 'pair'}, handle)
    clock = FakeClock(now=0.0)
    looking, _ = make_looking(clock, home=str(tmp_path), wall=lambda: 1300.0)
    assert looking.outage.report()['last_message_from'] == 'pair'
    assert looking.outage.report()['last_message_age_s'] == 300
    assert BACKEND


def test_each_printer_has_its_own_file_and_the_printer_of_before_keeps_the_old_name(tmp_path):
    """The several printers design: the file of the last connection becomes one per printer,
    by printer id; the printer of a home of before (no id yet) keeps the file's old name,
    which `moved` renames once the relay assigns its id."""
    home = str(tmp_path)
    assert last_connection.path_in(home) == os.path.join(home, 'last-connection.json')
    assert last_connection.path_in(home, 'p2179899153f1b1a3') == os.path.join(
        home, 'last-connection-p2179899153f1b1a3.json')
    assert last_connection.path_in(home, '') == last_connection.path_in(home)
    last_connection.save(last_connection.path_in(home), at=5.0, by='run')
    assert last_connection.moved(home, 'p2179899153f1b1a3') is True
    assert last_connection.load(last_connection.path_in(home, 'p2179899153f1b1a3'))['at'] == 5.0
    assert not os.path.exists(last_connection.path_in(home))
    assert last_connection.moved(home, 'p2179899153f1b1a3') is False


def test_a_forgotten_printers_file_is_removed(tmp_path):
    home = str(tmp_path)
    path = last_connection.path_in(home, 'p2179899153f1b1a3')
    last_connection.save(path, at=5.0, by='run')
    assert last_connection.remove(path) is True and not os.path.exists(path)
    assert last_connection.remove(path) is True
