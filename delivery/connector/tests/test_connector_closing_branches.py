"""Branches of the connector's package that no other test reached once printer delivery's final
fixes had merged (batch printer-closing-leftovers: branch coverage of the package had fallen
from 98.2% at 0df33aa). Each test is a case the connector can meet on a computer that reaches
a real printer, and asserts what the connector then does."""

import errno
import os

import pytest

from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import Outdated, RelayError

from connector_fakes import FakeClock, FakePrinter, FakeRelay
from test_connector_telemetry import CONNECTOR, Connector


@pytest.fixture
def connector(tmp_path):
    return Connector(tmp_path)


# -- what connector telemetry writes --------------------------------------------------------------

def test_a_reason_that_is_not_text_is_written_as_text():
    assert tm.clean(4017) == '4017'
    assert tm.clean(None) == 'None'


def test_a_pairing_code_not_of_eight_characters_is_looked_for_as_it_is():
    """Only a code of the connector's own eight is also looked for in its two shown forms."""
    assert tm.pairing_code_forms('B6MQDN7') == ['B6MQDN7']
    assert tm.pairing_code_forms('B6MQDN77') == ['B6MQDN77', 'B6MQ-DN77', 'B6MQ DN77']


def test_a_trace_frame_in_a_package_folder_itself_is_named_by_the_package():
    assert tm._module_of('/opt/site-packages/penguin_delivery_connector') == \
        'penguin_delivery_connector'
    assert tm._module_of('C:\\py\\bambulabs_api\\client.py') == 'bambulabs_api.client'
    assert tm._module_of('/usr/lib/python3/socket.py') is None


class _Failed(Exception):
    """A failure that names only its errno, as some of the printer library's wrappers do."""

    def __init__(self, number):
        super().__init__(os.strerror(number))
        self.errno = number


def test_a_connection_failure_known_only_by_its_number_is_named():
    assert tm.connect_reason(_Failed(errno.ECONNREFUSED)) == 'refused'
    assert tm.connect_reason(_Failed(errno.ETIMEDOUT)) == 'timeout'
    assert tm.connect_reason(_Failed(errno.EHOSTUNREACH)) == 'no_route'
    assert tm.connect_reason(_Failed(errno.EPERM)) == 'other'


def test_a_marker_of_the_last_run_that_cannot_be_read_says_it_was_cut_off(tmp_path):
    marker = tmp_path / 'running'
    marker.mkdir()                                     # a folder where the file should be
    assert tm.previous_run(str(marker)) == 'cut_off'
    assert tm.previous_run(str(tmp_path / 'never')) == 'first'


def test_an_answer_to_telemetry_outside_the_protocol_waits_as_after_a_failure(connector):
    connector.telemetry.note('connector_started', paired=True, previous_run='first',
                          relay_host='relay.test', printer_model='H2S')
    connector.relay.telemetry_answers = [('something_new', None)]
    assert connector.telemetry.send_due()
    assert connector.telemetry.pending(), 'kept, to go again'
    assert not connector.telemetry.due(), 'not again at once: it waits as after a failure'


def test_an_acceptance_that_names_no_report_forgets_none(connector):
    connector.telemetry.note('connector_started', paired=True, previous_run='first',
                          relay_host='relay.test', printer_model='H2S')
    connector.relay.telemetry_answers = [('accepted', None)]
    assert connector.telemetry.send_due()
    assert [r['event'] for r in connector.telemetry.pending()] == ['connector_started']


def test_a_failed_request_with_nobody_watching_the_link_is_kept(connector):
    connector.telemetry.watch = None
    connector.telemetry.note('connector_started', paired=True, previous_run='first',
                          relay_host='relay.test', printer_model='H2S')
    connector.relay.telemetry_answers = [RelayError('telemetry answered 404')]
    assert connector.telemetry.send_due()
    assert connector.telemetry.last_answer[0] == 'failed'
    assert connector.telemetry.pending()


def make_loop(tmp_path, *, token='', printer=None, pairing_code='', **kwargs):
    clock = FakeClock()
    config = ConnectorConfig(backend_url='https://relay.test', token=token, connector_id=CONNECTOR,
                          pairing_code=pairing_code, path=str(tmp_path / 'config.toml'))
    logged = []
    relay = FakeRelay(token=token or None)
    loop = rl.RunLoop(config, relay, printer or FakePrinter(), clock=clock, sleep=clock.sleep,
                      log=lambda *a: logged.append(' '.join(str(x) for x in a)),
                      executor=rl.InlineExecutor(), download_dir=str(tmp_path),
                      rand=lambda: 0.0, **kwargs)
    return loop, relay, logged


def test_a_new_pairing_code_that_cannot_be_written_is_kept_in_memory_and_said(tmp_path):
    folder = tmp_path / 'pairing-code'
    folder.mkdir()                                     # a folder where the file should be
    loop, _relay, logged = make_loop(tmp_path, pairing_code_path=str(folder),
                                     new_code=lambda: 'K9M2T4PQ')
    loop._make_new_code()
    assert any('could not write' in line and 'kept in memory only' in line for line in logged)
    assert loop.config.pairing_code == 'K9M2T4PQ'


def test_an_offer_answered_outdated_says_to_install_the_new_version(tmp_path):
    loop, relay, logged = make_loop(tmp_path, pairing_code='K9M2T4PQ')
    relay.exchange_error = Outdated('1.0.0', '1.1.0')
    loop.tick()
    assert any(line.startswith('outdated: PenguinSlicer accepts the printer connector from version '
                               '1.1.0 on') for line in logged), logged
    assert relay.token is None


class _NoDelete:
    """A printer link of the version before the connector removed files from the printer."""


def test_a_printer_link_that_cannot_delete_leaves_the_printers_files_alone(tmp_path):
    """A link that can delete is asked to, and its answer is a line on the screen; one of the
    version before deleting existed is never asked, and the connector says nothing of a removal
    it did not make."""
    name = 'Gusset_Plate-j8f3a2c1.gcode.3mf'
    can = FakePrinter()
    loop, _relay, logged = make_loop(tmp_path, printer=can)
    loop._remove_from_printer('j8f3a2c1', name)
    assert logged == [f'job j8f3a2c1: removed {name} from the printer']
    assert can.deleted == [name]
    loop, _relay, logged = make_loop(tmp_path, printer=_NoDelete())
    assert loop._remove_from_printer('j8f3a2c1', name) is None
    assert logged == []


def test_the_size_of_a_file_already_gone_is_unknown(tmp_path):
    assert rl.RunLoop._size_of(str(tmp_path / 'gone.3mf')) is None
    (tmp_path / 'here.3mf').write_bytes(b'12345')
    assert rl.RunLoop._size_of(str(tmp_path / 'here.3mf')) == 5


def test_the_printer_librarys_word_of_an_unknown_kind_is_ignored_on_its_thread(connector):
    watch = tm.PrinterWatch(connector.telemetry, connector.clock, address='192.168.1.40',
                            found_by='typed')
    watch('something_the_library_says_later', detail='x')      # raises nothing
    watch('attempting')
    assert watch.attempt == 1
