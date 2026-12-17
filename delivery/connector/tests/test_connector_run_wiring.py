"""How `run` puts the looking together (__main__.py), the outage's settings its help does not
show, and the question for the printer's model (printer.py)."""

import argparse
import json

import pytest

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import looking as looking_module
from penguin_delivery_connector import outage
from penguin_delivery_connector import printer as pr
from test_connector_cli import RunTestCase

OPTIONS = ('--probe-seconds', '--search-after-seconds', '--search-every-seconds',
           '--no-status-seconds', '--last-connection-seconds', '--port-seconds',
           '--search-port-seconds', '--address-try-seconds')


def run_parser():
    parser = main_mod.build_parser()
    return parser, next(action for action in parser._actions
                        if isinstance(action, argparse._SubParsersAction)).choices['run']


def test_the_help_a_person_reads_shows_none_of_the_outages_settings():
    parser, run = run_parser()
    helped = parser.format_help() + run.format_help()
    for option in OPTIONS:
        assert option not in helped


def test_the_outages_settings_are_the_designs_figures_unless_a_test_gives_others():
    args = main_mod.build_parser().parse_args(['run'])
    assert main_mod._outage_settings(args) == outage.OutageSettings(
        probe_every_s=600.0, search_after_s=(60.0, 120.0, 300.0, 600.0),
        search_every_s=1800.0, no_status_s=10.0, last_connection_every_s=60.0,
        address_try_s=15.0, port_limit_s=5.0, search_limit_s=1.0)
    given = main_mod.build_parser().parse_args(
        ['run', '--probe-seconds', '0.05', '--search-after-seconds', '0.01,0.02',
         '--search-every-seconds', '0.05', '--no-status-seconds', '0.01',
         '--last-connection-seconds', '0.01', '--port-seconds', '0.2',
         '--search-port-seconds', '0.1', '--address-try-seconds', '0.3'])
    settings = main_mod._outage_settings(given)
    assert settings.search_after_s == (0.01, 0.02) and settings.probe_every_s == 0.05
    assert settings.address_try_s == 0.3


@pytest.mark.parametrize('bad', ['0', '-1', 'soon', '2,1', ''])
def test_a_search_schedule_that_is_not_rising_seconds_is_refused(bad):
    with pytest.raises(SystemExit):
        main_mod.build_parser().parse_args(['run', '--search-after-seconds', bad])


class TestRunPutsTheLookingTogether(RunTestCase):
    def test_run_gives_its_loop_the_looking_and_the_printer_its_hooks(self):
        self.write_config()
        self.run_run()
        loop = self.loops[-1]
        self.assertIsInstance(loop.looking, looking_module.Looking)
        printer = loop.printer
        self.assertIsInstance(printer.on_connection, main_mod.Both)
        self.assertEqual(printer.on_document, loop.looking.heard)
        self.assertEqual(loop.looking.found_by, 'typed')
        self.assertIsInstance(loop.looking.listener, main_mod.announcement_listener)

    def test_an_address_entered_on_the_page_is_still_entered_after_a_restart(self):
        # The run's wall clock reads 1_789_300_000 + its own clock's 1000 at the start.
        self.write_config(printer_found_by='entered', printer_found_at=1_789_300_700.0)
        self.run_run()
        looking = self.loops[-1].looking
        self.assertEqual(looking.found_by, 'entered')
        keys = looking.snapshot_keys({'state': 'idle'})
        self.assertEqual(keys['printer']['found_by'], 'entered')
        self.assertEqual(keys['printer']['found_age_s'], 300)


def a_link():
    clock = FakeClock()

    class Printer(FakeBambuPrinter):
        def __init__(self, *args):
            super().__init__(*args)
            self.mqtt_client = FakeMqtt()

    link = pr.PrinterLink('192.168.1.40', '01P00A00004F2A', '12345678',
                          printer_factory=Printer, clock=clock)
    printer = link.connect()
    return link, printer


def test_the_printer_is_asked_its_model_at_each_connection_and_its_answer_read():
    link, printer = a_link()
    mqtt = printer.mqtt_client
    mqtt.attempt_connects()
    # The model question, then the connection's request for a whole report (through the
    # gate on whole reports, test_connector_whole_report_gate.py).
    [(topic, payload, _qos), (_, request, _)] = mqtt._client.published
    assert topic == mqtt.command_topic and json.loads(payload) == pr.MODEL_QUESTION
    assert json.loads(request) == pr.PUSHALL_MESSAGE
    mqtt.delivers(json.dumps({'info': {'command': 'get_version', 'module': [
        {'name': 'mc', 'product_name': 'nothing'},
        {'name': 'ota', 'product_name': 'Bambu Lab H2S', 'sw_ver': '01.00.00.00'}]}}).encode())
    assert link.model == 'H2S' and link.identity['model'] == 'H2S'


@pytest.mark.parametrize('answer', [
    {'info': {'command': 'get_version'}},
    {'info': {'command': 'get_version', 'module': [{'name': 'ota'}]}},
    {'info': {'command': 'other', 'module': [{'name': 'ota', 'product_name': 'X1C'}]}},
    {'print': {'command': 'get_version'}}, [], 'H2S',
])
def test_an_answer_that_names_no_model_changes_nothing(answer):
    assert pr.model_in_answer(answer) is None


def test_the_link_moves_and_logs_in_again_with_another_access_code():
    link, printer = a_link()
    told = []

    class Told:
        def __call__(self, kind, **facts):
            pass

        def moved(self, ip, found_by):
            told.append((ip, found_by))

    link.on_connection = Told()
    link.move_to('192.168.1.57', found_by='searched')
    assert link.ip == '192.168.1.57' and told == [('192.168.1.57', 'searched')]
    assert link._printer.ip_address == '192.168.1.57'
    link.use_access_code('NEWCODE1')
    assert link._printer.access_code == 'NEWCODE1'
