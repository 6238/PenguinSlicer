"""Removing a printer and a printer connector (several printers' details, "Adding and removing
across a restart", rules 6 and 9; "When things fail": `delivery.printer_removed`,
`delivery.stop_after_removal`, `delivery.printer_was_removed`): one decision written once, the
rest completed from the record by whichever relay next reads it, each step safe to repeat; never
refused for a print; the gate and the ending of a job, one of them winning.

The contract's Relay on the fakes of service_fakes, its connector driven through
`connector_app`, on the fake clock."""

import pytest

from service_fakes import (ALEX, CONNECTOR, GROUP, IDLE, SAM, Bench, example, running,
                           same_shape, sliced_file)


@pytest.fixture
def bench():
    return Bench().paired()


def remove(bench, asker=SAM):
    return bench.relay.remove_printer(asker, bench.printer_id)


def final(bench, job):
    return bench.relay.delivery(ALEX, job).body['progress']


def test_a_removal_answers_true_once_and_false_after(bench):
    assert remove(bench).body == {'removed': True}
    assert remove(bench).body == {'removed': False}
    assert bench.relay.remove_printer(SAM, 'p' + '0' * 16).body == {'removed': False}
    assert bench.printer_record()['state'] == 'removing'
    assert bench.relay.printers(ALEX).body['removed'] == [
        {'printer': bench.printer_id, 'name': 'Shop H2S', 'by': {'name': 'Sam Rivera',
                                                                'you': False}}]


def test_its_connector_is_told_to_forget_it_until_a_sync_lists_it_no_more(bench):
    remove(bench)
    assert bench.sync().get_json()['forget'] == [bench.printer_id]
    assert bench.sync().get_json()['forget'] == [bench.printer_id]   # the answer was lost
    printer_id, bench.printer_id = bench.printer_id, None
    assert bench.sync().get_json()['forget'] == []
    ended = bench.printer_record(printer_id=printer_id)
    assert ended == {**{key: ended[key] for key in ended}, 'state': 'ended'}
    assert 'serial_end' not in ended and 'last_ending' not in ended


@pytest.mark.parametrize('how, detail, message', [
    ('queued', 'not_started', 'Sam Rivera removed Shop H2S before the print started.'),
    ('granted', 'starting', 'Sam Rivera removed Shop H2S as the print was starting.'),
    ('printing', 'printing',
     'Sam Rivera removed Shop H2S, and PenguinSlicer no longer follows this print.')])
def test_a_removal_ends_each_live_job_by_how_far_it_had_gone(bench, how, detail, message):
    if how == 'queued':
        job = bench.send()
    elif how == 'granted':
        job = bench.collected()
        bench.uploading(job)
        assert bench.start(job).get_json()['start'] is True
    else:
        job = bench.printing()
    assert remove(bench).body == {'removed': True}
    report = final(bench, job)
    assert (report['state'], report['error']['code']) == ('failed', 'delivery.printer_removed')
    assert report['error']['message'] == message
    assert bench.record(job)['printer_removed'] == detail
    # No last ending is written for a removed printer.
    assert bench.printer_record().get('last_ending') is None


def test_the_gate_refuses_a_job_on_a_removed_printer(bench):
    job = bench.collected()
    bench.uploading(job)
    other = bench.restarted()
    other.relay.remove_printer(SAM, bench.printer_id)          # through the other relay
    assert bench.start(job).get_json() == {'start': False, 'outcome': 'refused'}


def test_a_send_after_the_removal_is_refused_naming_the_printer(bench):
    remove(bench)
    bench.files.add(sliced_file())
    answer = bench.relay.send(ALEX, sliced_file(), printer=bench.printer_id)
    assert (answer.status, answer.body['code']) == (404, 'delivery.printer_was_removed')
    assert answer.body['message'] == 'Sam Rivera removed Shop H2S.'
    assert answer.body['where'] == {'printer': bench.printer_id}
    rename = bench.relay.update_printer(ALEX, bench.printer_id, 'a' * 20, name='New name')
    assert (rename.status, rename.body['code']) == (404, 'delivery.printer_was_removed')
    assert rename.body['remedy'] == 'Look at the list of printers again.'


def test_a_print_stop_not_yet_taken_ends_after_the_removal(bench):
    job = bench.printing()
    assert bench.relay.stop_print(SAM, job).status == 202
    remove(bench)
    stop = bench.printer_record()['print_stop']
    assert (stop['state'], stop['after_removal']) == ('lapsed', True)
    # The sender's page reads it on the delivery job's final report, as the contract's
    # example shows it (printer-print-stop-after-removal.json).
    progress = bench.relay.delivery(ALEX, job).body['progress']
    shown = progress['print_stop']
    assert (progress['state'], progress['error']['code']) == ('failed', 'delivery.printer_removed')
    assert (shown['state'], shown['by'], shown['error']['code']) == (
        'lapsed', {'name': 'Sam Rivera', 'you': False}, 'delivery.stop_after_removal')
    assert shown['error']['message'] == \
        'Sam Rivera removed Shop H2S before the stop reached it.'
    assert shown['error']['remedy'] == "Stop the print on the printer's screen."
    shown_there = example('to-be-built/wizard-front/printer-print-stop-after-removal.json')
    same_shape(shown, shown_there['progress']['print_stop'], 'print_stop')
    assert shown['error']['detail'].startswith(f"print stop {stop['id']} of delivery job {job} "
                                               'was not taken by connector ')


def test_a_removal_written_by_a_relay_that_stopped_is_completed_by_the_next(bench):
    job = bench.send()
    other = bench.restarted()
    bench.store.fail_writes = False
    record = bench.printer_record()
    record.update(state='removing', why='removed', removed_by={'user_key': SAM.user_key,
                                                               'name': 'Sam Rivera'},
                  removed_at='2026-11-28T18:12:31Z')
    bench.store.put(f'printer/printers/{GROUP}/{bench.printer_id}.json',
                    __import__('json').dumps(record).encode())
    other.relay._fresh_printer(GROUP, bench.printer_id)
    other.relay.tick()
    assert other.relay.delivery(ALEX, job).body['progress']['error']['code'] == \
        'delivery.printer_removed'


def test_a_removal_is_one_history_entry_written_once():
    written = []

    def history(group, user, entry, lines):
        written.append((entry, lines))
        return True

    bench = Bench()
    bench.relay.history = history
    bench.paired()
    remove(bench)
    remove(bench)
    bench.relay.tick()
    entries = [lines for _entry, lines in written if lines[0]['what'] == 'printer']
    assert entries == [[{'what': 'printer', 'how': 'removed', 'name': 'Shop H2S',
                         'connector_name': 'Shop'}]]
    assert bench.printer_record()['history_due'] is None


def test_a_history_writer_that_fails_is_tried_again_at_the_tick():
    calls = []

    def history(group, user, entry, lines):
        calls.append(entry)
        return len(calls) > 2

    bench = Bench()
    bench.relay.history = history
    bench.connector_paired()                     # the pairing's entry, not yet written
    assert bench.connector_record()['history_due'] is not None
    bench.relay.tick()
    assert bench.connector_record()['history_due'] is not None
    bench.relay.tick()
    assert bench.connector_record()['history_due'] is None
    assert len(set(calls)) == 1


# -- a connector's removal ------------------------------------------------------------------------

def test_a_connectors_removal_ends_its_printers_and_their_jobs(bench):
    job = bench.printing()
    paired_at = bench.connector_record()['paired_at']
    assert bench.relay.remove_connector(SAM, CONNECTOR, paired_at).body == {'removed': True}
    assert bench.printer_record()['state'] == 'ended'
    report = final(bench, job)
    assert report['error']['code'] == 'delivery.printer_removed'
    assert report['error']['message'].startswith(
        'Sam Rivera removed the printer connector Shop, and PenguinSlicer')
    assert bench.relay.printers(ALEX).body['connectors'] == []
    assert bench.relay.remove_connector(SAM, CONNECTOR, paired_at).body == {'removed': False}
    assert bench.relay.remove_connector(SAM, CONNECTOR, 'x').body == {'removed': False}


def test_a_held_sync_of_a_removed_connector_is_refused_with_its_pairing(bench):
    paired_at = bench.connector_record()['paired_at']
    bench.relay.remove_connector(SAM, CONNECTOR, paired_at)
    answer = bench.sync(dict(IDLE, hold=True))
    assert (answer.status_code, answer.get_json()['removed']) == (403, True)


def test_a_report_for_a_printer_not_added_writes_no_record(bench):
    remove(bench)
    before = bench.printer_record()
    bench.sync(running('Bracket.gcode.3mf'))
    assert bench.printer_record() == before
