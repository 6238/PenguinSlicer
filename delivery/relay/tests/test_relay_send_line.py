"""The relay's line `send` says what the plate needed, what the printer offered, what the relay
preselected and what was sent (contracts/relay-caller.md, "The line of a send"; the design of
Sun 2026-12-13, "What the log holds of a send").

The rule that preselects is `plate_fit.choices`, tested alone in test_relay_plate_fit.py; here,
that the send writes its answer with the plate's needs, the printer's sources and nozzle and the
place named, for a send accepted, repeated and refused, and nothing else."""

import dataclasses
import json

import pytest

from penguin_delivery_relay import PlateNeeds

from service_fakes import (ALEX, IDLE, Bench, example, reported, same_shape, sliced_file)

UNIT_0 = [{'kind': 'ams', 'unit': 0, 'slot': n} for n in range(4)]
EXTERNAL = {'kind': 'external'}
#: A Generic PETG plate for the 0.4 mm standard nozzle, as the sliced file's summary gives it.
GENERIC_PETG = PlateNeeds(material='PETG', nozzle_diameter_mm=0.4, nozzle_flow='standard',
                          filament_id='GFG99', filament_profile='Generic PETG')
COLOURS = ('F72323FF', 'FFFFFFFF', 'FFF144FF', 'C1C1C1FF', '161616FF')
#: A spool name planted to show that the line leaves it out.
SPOOL_NAME = 'Polymaker G-Flex'

#: The keys of the line, beside its six about the choice, for each kind of send.
CHOICE = {'needs', 'sources', 'nozzle', 'preselected', 'print_from', 'changed'}
ACCEPTED = {'status', 'group', 'user_key', 'delivery', 'connector', 'printer', 'slice',
            'size_bytes', 'kind'}
REPEATED = {'status', 'group', 'user_key', 'delivery', 'printer', 'slice', 'repeat',
            'kind'}
#: A refusal's code carries its kind beside it (relay-caller.md, "What the front server's
#: Sentry sender reads").
REFUSED = {'status', 'code', 'error_kind', 'group', 'user_key', 'user_name', 'slice',
           'kind'}


def slot(n, colour, info_idx):
    """An AMS slot of a spool without a tag, set to PETG on the printer's screen, in the form
    the H2S sends."""
    return {'id': str(n), 'state': 11, 'tray_type': 'PETG', 'tray_color': colour,
            'cols': [colour], 'tray_info_idx': info_idx, 'tray_sub_brands': SPOOL_NAME,
            'tray_id_name': '', 'tag_uid': '0' * 16, 'tray_uuid': '0' * 32, 'remain': -1}


def sunday_ams():
    """The printer's report of Sun 2026-12-13 at the print of 08:46 PT: an AMS 2 Pro as unit 0,
    slots 1, 3 and 4 (places 0, 2 and 3) PETG with profile id GFG60, slot 2 (place 1) PETG
    with GFG99, nothing loaded; a 0.4 mm standard nozzle. The external spool is as the H2S sent
    it on Sun 2026-12-06."""
    snapshot = reported(IDLE)
    report = dict(snapshot['printer_report'])
    report.update({
        'ams': {'ams': [{'id': '0', 'info': '10941023', 'humidity': '4', 'temp': '24.5',
                         'tray': [slot(0, COLOURS[0], 'GFG60'), slot(1, COLOURS[1], 'GFG99'),
                                  slot(2, COLOURS[2], 'GFG60'), slot(3, COLOURS[3], 'GFG60')]}],
                'ams_exist_bits': '1', 'tray_exist_bits': 'f', 'tray_is_bbl_bits': 'f',
                'tray_now': '255', 'tray_tar': '255'},
        'vir_slot': [dict(slot(255, COLOURS[4], 'GFG60'), remain=0)],
        'device': {'extruder': {'state': 1, 'info': [{'id': 0, 'hnow': 0, 'snow': 0xFFFF}]}},
        'nozzle_diameter': 0.4, 'nozzle_type': 'HS01'})
    return dict(snapshot, printer_report=report)


@pytest.fixture
def bench():
    bench = Bench().paired()
    assert bench.sync(sunday_ams()).status_code == 200
    return bench


def send(bench, print_from, needs=GENERIC_PETG, slice_id='5e2b8c19'):
    sliced = dataclasses.replace(sliced_file(slice_id), needs=needs)
    bench.files.add(sliced)
    return bench.relay.send(ALEX, sliced, print_from=print_from)


def last_send_line(bench):
    return bench.log.events('send')[-1]


def test_a_generic_petg_plate_sent_to_slot_1_on_sundays_ams_reads_changed(bench):
    assert send(bench, UNIT_0[0]).status == 202
    line = last_send_line(bench)
    assert line['needs'] == {'material': 'PETG', 'filament_id': 'GFG99',
                             'nozzle_diameter_mm': 0.4, 'nozzle_flow': 'standard'}
    assert line['nozzle'] == {'diameter_mm': 0.4, 'flow': 'standard'}
    assert line['sources'] == [
        {'place': EXTERNAL, 'material': 'PETG', 'profile_id': 'GFG60', 'identified': False,
         'loaded': False, 'can_choose': True},
        *[{'place': UNIT_0[n], 'material': 'PETG', 'profile_id': profile,
           'identified': False, 'loaded': False, 'can_choose': True}
          for n, profile in enumerate(('GFG60', 'GFG99', 'GFG60', 'GFG60'))]]
    # The plate's own profile is in the slot users call slot 2: the relay's rule takes it.
    assert (line['preselected'], line['print_from'], line['changed']) == (
        UNIT_0[1], UNIT_0[0], True)


def test_a_send_to_the_preselected_slot_reads_unchanged(bench):
    assert send(bench, UNIT_0[1]).status == 202
    line = last_send_line(bench)
    assert (line['preselected'], line['print_from'], line['changed']) == (
        UNIT_0[1], UNIT_0[1], False)


def test_the_accepted_line_holds_exactly_its_keys_and_no_colour_or_spool_name(bench):
    assert send(bench, UNIT_0[0]).status == 202
    line = last_send_line(bench)
    assert set(line) == ACCEPTED | CHOICE
    assert set(line['needs']) == {'material', 'filament_id', 'nozzle_diameter_mm',
                                  'nozzle_flow'}
    assert set(line['nozzle']) == {'diameter_mm', 'flow'}
    for source in line['sources']:
        assert set(source) == {'place', 'material', 'profile_id', 'identified', 'loaded',
                               'can_choose'}
    text = json.dumps(line)
    assert SPOOL_NAME not in text
    assert not any(colour[:6] in text.upper() for colour in COLOURS)
    same_shape(line, dict(example('relay-caller/log-line-send.json')['fields'],
                          printer=bench.printer_id, kind='bambu'), 'line')


def test_a_refused_send_holds_the_choice_too(bench):
    answer = send(bench, {'kind': 'ams', 'unit': 1, 'slot': 0})
    assert (answer.status, answer.body['code']) == (409, 'delivery.filament_source_gone')
    line = last_send_line(bench)
    assert set(line) == REFUSED | CHOICE
    assert line['status'] == 409
    assert (line['preselected'], line['print_from'], line['changed']) == (
        UNIT_0[1], {'kind': 'ams', 'unit': 1, 'slot': 0}, True)
    assert len(line['sources']) == 5


def test_a_repeated_send_holds_the_choice_too(bench):
    assert send(bench, UNIT_0[0]).status == 202
    assert send(bench, UNIT_0[0]).status == 202
    line = last_send_line(bench)
    assert set(line) == REPEATED | CHOICE
    assert (line['repeat'], line['preselected'], line['changed']) == (True, UNIT_0[1], True)


def test_a_connector_without_filament_sources_preselects_only_the_external_spool():
    """A connector that cannot start from a chosen source (one left running across a deploy):
    the AMS slots read `can_choose` false, and the rule preselects the external spool, PETG on
    Sunday's printer, not the slot with the plate's own profile."""
    from service_fakes import AGENT
    bench = Bench()
    bench.agent = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
        name for name in AGENT['X-PenguinSlicer-Abilities'].split(',')
        if name != 'filament_sources')})
    bench.paired()
    assert bench.sync(sunday_ams()).status_code == 200
    assert send(bench, EXTERNAL).status == 202
    line = last_send_line(bench)
    assert [source['can_choose'] for source in line['sources']] == [True] + [False] * 4
    assert (line['preselected'], line['print_from'], line['changed']) == (
        EXTERNAL, EXTERNAL, False)


def test_a_send_naming_no_source_with_none_preselected_is_unchanged():
    """No report from the printer (a connector that passes none on): `sources`, `nozzle` and
    `preselected` null, the send accepted as ever."""
    bench = Bench()
    bench.reports = False
    bench.paired()
    assert send(bench, None).status == 202
    line = last_send_line(bench)
    assert (line['sources'], line['nozzle'], line['preselected'], line['print_from'],
            line['changed']) == (None, None, None, None, False)
    assert line['needs']['filament_id'] == 'GFG99'


def test_a_send_with_no_paired_printer_logs_nulls_and_is_refused_as_ever():
    bench = Bench()
    answer = send(bench, EXTERNAL, needs=None)
    assert (answer.status, answer.body['code']) == (409, 'delivery.not_paired')
    line = last_send_line(bench)
    assert set(line) == REFUSED | CHOICE
    assert (line['needs'], line['sources'], line['nozzle'], line['preselected'],
            line['print_from'], line['changed']) == (None, None, None, None, EXTERNAL, True)


def test_a_fault_in_working_out_the_choice_changes_no_answer(bench, monkeypatch):
    """The line is written without the choice, a line `send_choice_failed` says why, and the
    send is answered as it would have been."""
    from penguin_delivery_relay import plate_fit

    def broken(*args, **kwargs):
        raise RuntimeError('a fault in the choice')

    monkeypatch.setattr(plate_fit, 'send_choice', broken)
    assert send(bench, UNIT_0[0]).status == 202
    line = last_send_line(bench)
    assert all(line[key] is None for key in CHOICE)
    [failed] = bench.log.events('send_choice_failed')
    assert 'RuntimeError' in failed['error'] and 'Traceback' in failed['trace']
