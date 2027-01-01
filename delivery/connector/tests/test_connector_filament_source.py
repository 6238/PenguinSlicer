"""The connector starts from the chosen filament source (printer.py `start_fields` and
`slot_look`, run_loop.py `_run_job` and `_start`): the job's `print_from` becomes the start
command's `use_ams` and `ams_mapping`, a place the start cannot name is refused before the
upload, and the one look after the gate ends the send with nothing started when the chosen
slot is found to hold no spool, and starts the print when the slot is not known.

Why this is the connector's and not the relay's: the mapping is the start command's own wire
form, made by the connector's code from the relay's data; and the look for a spool must be the
connector's, at the moment before the command, when what the relay last read may be seconds
old. It is kept to one path (`ams.ams[].tray[]`) and one question (a `tray_type` or none), and
whatever it cannot answer it leaves to the printer.

Believed, not yet seen at the H2S: that a print starts from the slot the start command names
(`use_ams` true, `ams_mapping` the slot's number), from the external spool when it names
none, that an empty slot's tray carries no `tray_type`, and that an AMS HT unit's one tray is
numbered 0."""

import json
import os
import shutil
import tempfile
import unittest

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig

from connector_fakes import (IDLE, JOB, SUFFIXED, FakeBambuPrinter, FakeClock, FakePrinter,
                             FakeRelay)

CONTRACTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                         'contracts', 'examples')


def places():
    """The contract's places a start can name."""
    path = os.path.join(CONTRACTS, 'connector-relay', 'filament-source-places.json')
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)['places']


def ams(*units):
    """A merged printer's report holding these AMS units, each (id, [trays])."""
    return {'gcode_state': 'IDLE',
            'ams': {'ams': [{'id': str(unit), 'tray': trays} for unit, trays in units]}}


PETG = {'id': '3', 'tray_type': 'PETG', 'tray_color': '000000FF'}
EMPTY = {'id': '3'}
UNIT_1_SLOT_3 = {'kind': 'ams', 'unit': 1, 'slot': 3}


class TestStartFields(unittest.TestCase):
    def test_each_place_of_the_contract_is_its_use_ams_and_ams_mapping(self):
        listed = places()
        assert len(listed) == 1 + 16 + 8
        for place in listed:
            assert pr.start_fields(place['print_from']) == {
                'use_ams': place['use_ams'], 'ams_mapping': place['ams_mapping']}, place

    def test_the_four_the_plan_names(self):
        assert pr.start_fields({'kind': 'external'}) == {'use_ams': False, 'ams_mapping': [0]}
        assert pr.start_fields({'kind': 'ams', 'unit': 0, 'slot': 0}) == \
            {'use_ams': True, 'ams_mapping': [0]}
        assert pr.start_fields(UNIT_1_SLOT_3) == {'use_ams': True, 'ams_mapping': [7]}
        assert pr.start_fields({'kind': 'ams', 'unit': 128, 'slot': 0}) == \
            {'use_ams': True, 'ams_mapping': [128]}

    def test_a_place_of_another_shape_or_number_is_refused(self):
        for source in (None, [], 'external', {}, {'kind': 'external', 'unit': 0},
                       {'kind': 'ams', 'unit': 4, 'slot': 0},
                       {'kind': 'ams', 'unit': 0, 'slot': 4},
                       {'kind': 'ams', 'unit': -1, 'slot': 0},
                       {'kind': 'ams', 'unit': 127, 'slot': 0},
                       {'kind': 'ams', 'unit': 136, 'slot': 0},
                       {'kind': 'ams', 'unit': 128, 'slot': 1},
                       {'kind': 'ams', 'unit': True, 'slot': 0},
                       {'kind': 'ams', 'unit': 0, 'slot': False},
                       {'kind': 'ams', 'unit': '0', 'slot': 0},
                       {'kind': 'ams', 'unit': 0.0, 'slot': 0},
                       {'kind': 'ams', 'unit': 0},
                       {'kind': 'ams', 'unit': 0, 'slot': 0, 'tray': 0},
                       {'kind': 'vt', 'unit': 0, 'slot': 0}):
            with pytest.raises(pr.Unnamable):
                pr.start_fields(source)

    def test_the_link_passes_them_to_the_printer_library(self):
        link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', model='H2S',
                              name='Shop H2S', printer_factory=FakeBambuPrinter,
                              clock=FakeClock())
        link.connect()
        assert link.start(SUFFIXED, UNIT_1_SLOT_3)
        assert link._printer.started == {'filename': SUFFIXED, 'plate_number': 1,
                                         'use_ams': True, 'ams_mapping': [7],
                                         'flow_calibration': True}
        assert link.start(SUFFIXED)                 # none: the external spool, as before
        assert (link._printer.started['use_ams'], link._printer.started['ams_mapping']) == \
            (False, [0])


class TestTheLook(unittest.TestCase):
    def test_a_slot_with_a_material_holds_a_spool_and_one_without_is_empty(self):
        assert pr.slot_look(ams((1, [PETG])), UNIT_1_SLOT_3) == (pr.SLOT_HOLDS, None)
        assert pr.slot_look(ams((1, [EMPTY])), UNIT_1_SLOT_3) == (pr.SLOT_EMPTY, None)
        assert pr.slot_look(ams((1, [dict(PETG, tray_type='')])), UNIT_1_SLOT_3) == \
            (pr.SLOT_EMPTY, None)

    def test_units_and_slots_are_matched_by_their_ids_as_text_or_number(self):
        report = {'ams': {'ams': [{'id': 1, 'tray': [dict(PETG, id=3)]}]}}
        assert pr.slot_look(report, UNIT_1_SLOT_3) == (pr.SLOT_HOLDS, None)

    def test_what_is_not_found_is_not_known(self):
        for report, why in ((None, 'no_units'), ({}, 'no_units'),
                            ({'ams': {'ams': 'x'}}, 'no_units'),
                            ({'device': {'ams': [{'id': 1, 'tray': [PETG]}]}}, 'no_units'),
                            (ams((0, [PETG])), 'unit_not_listed'),
                            (ams((1, [dict(PETG, id='2')])), 'slot_not_listed'),
                            ({'ams': {'ams': [{'id': '1'}]}}, 'slot_not_listed')):
            assert pr.slot_look(report, UNIT_1_SLOT_3) == (pr.SLOT_NOT_KNOWN, why), report

    def test_an_ams_ht_trays_material_is_enough_whatever_any_bit_field_says(self):
        report = {'ams': {'ams': [{'id': '128', 'tray': [{'id': '0', 'tray_type': 'PETG'}]}],
                          'tray_exist_bits': '0', 'tray_is_bbl_bits': '0'}}
        assert pr.slot_look(report, {'kind': 'ams', 'unit': 128, 'slot': 0}) == \
            (pr.SLOT_HOLDS, None)


class SourcePrinter(FakePrinter):
    """A FakePrinter whose start takes the source, and whose snapshot carries the merged
    printer's report a test sets (`report`)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sources = []
        self.build_plates = []
        self.report = None

    def snapshot(self):
        snapshot = super().snapshot()
        snapshot['printer_report'] = self.report
        return snapshot

    def start(self, remote_name, source=None, build_plate=None):
        self.sources.append(source)
        self.build_plates.append(build_plate)
        return super().start(remote_name)


class TestTheJob(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.logged = []
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        config = ConnectorConfig(backend_url='https://example.test', pairing_code='7K3MQ9XW',
                                 token='signed', path=os.path.join(self.tmp, 'c.toml'))
        self.relay = FakeRelay(token='signed')
        self.printer = SourcePrinter(starts_running=True)
        self.printer.set(dict(IDLE))
        self.loop = rl.RunLoop(config, self.relay, self.printer, clock=self.clock,
                               sleep=self.clock.sleep,
                               log=lambda *a: self.logged.append(' '.join(map(str, a))),
                               executor=rl.InlineExecutor(), download_dir=self.tmp,
                               rand=lambda: 0.0, instance='connector-a',
                               save_token=lambda token, path: None)

    def run_job(self, print_from, **more):
        job = dict(JOB, **more) if print_from is ... else dict(JOB, print_from=print_from)
        self.relay.sync_job = job
        self.loop.tick()

    def outcome(self):
        [(_job, ok, _reason)] = self.relay.acks
        return ok, self.relay.ack_codes[0]

    def lines(self, needle):
        return [line for line in self.logged if needle in line]

    def test_a_job_naming_a_slot_starts_from_it(self):
        self.printer.report = ams((1, [PETG]))
        self.run_job(UNIT_1_SLOT_3)
        assert self.printer.sources == [UNIT_1_SLOT_3]
        assert self.outcome() == (True, None)
        assert not self.lines('filament_source_not_seen')

    def test_a_job_naming_none_starts_as_before(self):
        self.run_job(...)
        assert self.printer.sources == [None]           # start(remote_name) alone
        assert self.printer.build_plates == [None]
        assert self.outcome() == (True, None)

    def test_a_job_naming_its_build_plate_starts_on_it(self):
        self.run_job(..., build_plate='hot_plate')
        assert (self.printer.sources, self.printer.build_plates) == ([None], ['hot_plate'])

    def test_a_source_of_another_shape_is_refused_with_no_upload(self):
        for print_from in (None, {'kind': 'ams', 'unit': 4, 'slot': 0}, {'kind': 'spool'}):
            with self.subTest(print_from=print_from):
                self.setUp()
                self.run_job(print_from)
                assert self.relay.downloads == [] and self.printer.uploads == []
                assert self.printer.starts == []
                assert self.outcome() == (False, 'delivery.filament_source_unnamable')

    def test_a_slot_found_empty_at_the_start_starts_nothing_and_removes_the_file(self):
        self.printer.report = ams((1, [EMPTY]))
        self.run_job(UNIT_1_SLOT_3)
        assert self.printer.starts == []
        assert self.printer.deleted == [SUFFIXED]
        assert self.outcome() == (False, 'delivery.filament_source_empty_at_start')
        assert self.relay.gates                         # the gate was asked as ever

    def test_a_report_with_no_units_starts_the_print_and_says_the_slot_was_not_seen(self):
        self.printer.report = {'gcode_state': 'IDLE'}
        self.run_job(UNIT_1_SLOT_3)
        assert self.printer.sources == [UNIT_1_SLOT_3]
        assert self.outcome() == (True, None)
        assert self.lines('filament_source_not_seen')

    def test_sources_only_in_a_third_form_start_the_print_and_say_so(self):
        self.printer.report = {'gcode_state': 'IDLE',
                               'device': {'ams': [{'id': 1, 'tray': [EMPTY]}]}}
        self.run_job(UNIT_1_SLOT_3)
        assert self.printer.sources == [UNIT_1_SLOT_3]
        assert self.outcome() == (True, None)
        assert self.lines('filament_source_not_seen')

    def test_an_ams_ht_unit_with_a_material_starts(self):
        self.printer.report = {'gcode_state': 'IDLE', 'ams': {
            'ams': [{'id': '128', 'tray': [{'id': '0', 'tray_type': 'PETG',
                                            'state': 0}]}], 'tray_exist_bits': '0'}}
        source = {'kind': 'ams', 'unit': 128, 'slot': 0}
        self.run_job(source)
        assert self.printer.sources == [source]
        assert self.outcome() == (True, None)

    def test_the_external_spool_is_never_looked_for(self):
        self.printer.report = {'gcode_state': 'IDLE'}
        self.run_job({'kind': 'external'})
        assert self.printer.sources == [{'kind': 'external'}]
        assert self.outcome() == (True, None)
        assert not self.lines('filament_source_not_seen')
