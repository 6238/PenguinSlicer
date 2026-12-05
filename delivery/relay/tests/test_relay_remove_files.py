"""The relay names the printed files a connector is to remove from the printer (PR-12, T12.1;
the design of Thu 2026-12-03, "Files on the printer"; contracts/connector-relay.md, "To be
built": `printer_file`, `remove`, `removed`).

The acknowledgement that the upload is done gives the name the connector wrote on the printer
(`printer_file`), which the relay keeps in the delivery job's record as given, checked only as a
text with no folder. A sync answer to a connector that lists `remove_files` names, oldest first
and at most 20, the files of this pairing's delivery jobs that have ended and whose file was not
yet reported removed; a name the connector reports in `removed` gets `file_removed_at`. The relay
holds no copy of the rule that makes a name. Every step is on the fake clock."""

import pytest

from penguin_delivery_relay import RelaySettings
from penguin_delivery_relay import records as rec
from penguin_delivery_relay.abilities import HEARD

from service_fakes import AGENT, ALEX, IDLE, Bench, running

#: A connector that removes files: every ability the relay hears, `remove_files` included.
REMOVING_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(sorted(HEARD))})
#: A connector of the version before files were removed: every ability but `remove_files`.
NO_REMOVE_AGENT = dict(AGENT, **{'X-PenguinSlicer-Abilities': ','.join(
    sorted(name for name in HEARD if name != 'remove_files'))})
#: A second pairing code, for the same connector paired again.
SECOND_CODE = 'ZZZZ1111'


def file_of(job):
    """The name the connector writes on the printer, as the contract's example."""
    return f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'


@pytest.fixture
def bench():
    # Twenty-one sends in a test: the count of changes a minute is not what is tested here.
    bench = Bench(settings=RelaySettings(changes_per_minute=1000))
    bench.agent = dict(REMOVING_AGENT)
    return bench.paired()


def sync(bench, snapshot=IDLE, *, removed=None):
    body = dict(snapshot)
    if removed is not None:
        body['removed'] = list(removed)
    answer = bench.sync(body)
    assert answer.status_code == 200, answer.get_json()
    return answer.get_json()


def to_remove(bench, **fields):
    """The sync answer's `remove`, `[]` when it is left out (nothing to name)."""
    answer = sync(bench, **fields)
    assert answer.get('remove') != [], 'an empty `remove` is left out'
    return answer.get('remove', [])


def printed(bench, printer_file=None, *, finish=True):
    """A delivery job printed through to its end (or left printing), its acknowledgement
    giving `printer_file` (the connector's name for it unless given). Returns the job's id."""
    job = bench.collected()
    bench.uploading(job)
    assert bench.start(job).get_json()['start'] is True
    assert bench.sync().status_code == 200
    name = file_of(job) if printer_file is None else printer_file
    body = {} if name is False else {'printer_file': name}
    assert bench.ack(job, **body).status_code == 200
    assert bench.sync(running(file_of(job))).status_code == 200
    if finish:
        bench.finish(job)
        assert bench.sync().status_code == 200
        assert bench.record(job)['ended'] == 'done'
    bench.clock.advance(1)
    return job


def failed_after_upload(bench):
    """A delivery job whose upload was done and that ended at once: the connector's
    acknowledgement of a failure, giving the file it wrote."""
    job = bench.collected()
    bench.uploading(job)
    assert bench.ack(job, ok=False, code='delivery.start_failed',
                     printer_file=file_of(job)).status_code == 200
    assert bench.record(job)['ended'] is not None
    bench.clock.advance(1)
    return job


# -- named until reported removed -------------------------------------------------------------

def test_an_ended_jobs_file_is_named_until_it_is_reported_removed(bench):
    job = printed(bench)
    assert bench.record(job)['printer_file'] == file_of(job)
    assert to_remove(bench) == [file_of(job)]
    # Named again at each sync while the connector has not said it is gone.
    assert to_remove(bench) == [file_of(job)]
    assert to_remove(bench, removed=[file_of(job)]) == []
    assert bench.record(job)['file_removed_at'] == rec.stamp(bench.clock.now())
    assert to_remove(bench) == []
    assert bench.log.events('printer_file_removed') == [
        {'group': bench.record(job)['group'], 'connector': bench.record(job)['connector'],
         'delivery': job}]


def test_the_name_sent_is_the_very_text_the_acknowledgement_gave(bench):
    # Not of the connector's form at all: the relay keeps no copy of the rule that makes it.
    name = 'Ünïcode plate (2) .gcode.3mf'
    job = printed(bench, name)
    assert bench.record(job)['printer_file'] == name
    assert to_remove(bench) == [name]


# -- never named ------------------------------------------------------------------------------

def test_a_live_jobs_file_is_never_named(bench):
    job = printed(bench, finish=False)
    assert bench.record(job)['printer_file'] == file_of(job)
    assert to_remove(bench, snapshot=running(file_of(job))) == []


def test_another_pairings_file_is_never_named(bench):
    job = printed(bench)
    assert bench.relay.unpair(ALEX).status == 200
    bench.clock.advance(1)
    # The same connector paired again, with a new code: a new pairing.
    assert bench.offer(code=SECOND_CODE).status_code == 404
    assert bench.relay.pair(ALEX, SECOND_CODE).status == 201
    assert bench.offer(code=SECOND_CODE).status_code == 200
    assert bench.record(job)['printer_file'] == file_of(job)
    assert to_remove(bench) == []
    # Its name reported removed by the new pairing's connector changes nothing either.
    assert to_remove(bench, removed=[file_of(job)]) == []
    assert 'file_removed_at' not in bench.record(job)


def test_a_job_that_ended_before_its_upload_is_never_named(bench):
    job = bench.collected()
    assert bench.ack(job, ok=False, code='delivery.download_failed').status_code == 200
    assert bench.record(job)['ended'] is not None
    assert 'printer_file' not in bench.record(job)
    assert to_remove(bench) == []


def test_a_job_acknowledged_with_no_printer_file_is_never_named(bench):
    job = printed(bench, False)
    assert 'printer_file' not in bench.record(job)
    assert to_remove(bench) == []


@pytest.mark.parametrize('name', [
    'plates/Gusset_Plate-j5b20e7c4.gcode.3mf', 'plates\\Gusset_Plate-j5b20e7c4.gcode.3mf',
    'Gusset\nPlate-j5b20e7c4.gcode.3mf', 'Gusset\x7fPlate.gcode.3mf', 'Gusset\x85.gcode.3mf',
    '', 'x' * 256, 42, ['a.gcode.3mf'], {'name': 'a'}])
def test_a_printer_file_that_is_not_a_plain_name_is_dropped_with_a_line(bench, name):
    job = printed(bench, name)
    assert 'printer_file' not in bench.record(job)
    assert to_remove(bench) == []
    refused = bench.log.events('printer_file_refused')
    assert [line['delivery'] for line in refused] == [job]
    # The line says why, never the text itself.
    assert all(not isinstance(name, str) or not name or name not in str(line)
               for line in refused)


def test_an_acknowledgement_answered_503_keeps_its_name_when_it_is_repeated(bench):
    job = bench.collected()
    bench.uploading(job)
    bench.store.fail_writes = True
    assert bench.ack(job, ok=False, code='delivery.start_failed',
                     printer_file=file_of(job)).status_code == 503
    bench.store.fail_writes = False
    assert bench.ack(job, ok=False, code='delivery.start_failed',
                     printer_file=file_of(job)).status_code == 200
    assert bench.record(job)['printer_file'] == file_of(job)
    assert to_remove(bench) == [file_of(job)]


def test_a_name_of_255_characters_is_kept(bench):
    name = 'x' * 240 + '.gcode.3mf' + 'y' * 5
    assert len(name) == 255
    job = printed(bench, name)
    assert to_remove(bench) == [name]


# -- at most twenty, oldest first -------------------------------------------------------------

def test_at_most_twenty_are_named_oldest_first_and_the_21st_waits(bench):
    jobs = [failed_after_upload(bench) for _ in range(21)]
    named = to_remove(bench)
    assert named == [file_of(job) for job in jobs[:20]]
    assert to_remove(bench, removed=named[:3]) == [file_of(job) for job in jobs[3:21]]


# -- abilities --------------------------------------------------------------------------------

def test_a_connector_without_the_ability_is_given_none_and_its_removed_is_not_read(bench):
    job = printed(bench)
    bench.agent = dict(NO_REMOVE_AGENT)
    assert 'remove' not in sync(bench, removed=[file_of(job)])
    assert 'file_removed_at' not in bench.record(job)
    bench.agent = dict(REMOVING_AGENT)
    assert to_remove(bench) == [file_of(job)]


# -- what `removed` changes -------------------------------------------------------------------

def test_a_removed_name_the_relay_did_not_name_changes_nothing(bench):
    live_one = printed(bench, finish=False)
    answer = sync(bench, running(file_of(live_one)), removed=[
        file_of(live_one), 'Other-j00000000.gcode.3mf', 42, None, '', 'x' * 300])
    assert 'remove' not in answer
    assert 'file_removed_at' not in bench.record(live_one)
    assert not bench.log.events('printer_file_removed')


@pytest.mark.parametrize('removed', [None, 'a.gcode.3mf', {'a': 1}, 7])
def test_a_removed_that_is_not_a_list_is_read_as_none(bench, removed):
    job = printed(bench)
    body = dict(IDLE)
    if removed is not None:
        body['removed'] = removed
    answer = bench.sync(body)
    assert answer.status_code == 200
    assert answer.get_json()['remove'] == [file_of(job)]


def test_a_removal_the_store_did_not_take_is_named_again_and_taken_at_the_next_report(bench):
    job = printed(bench)
    bench.store.fail_writes = True
    answer = bench.sync(dict(IDLE, removed=[file_of(job)]))
    bench.store.fail_writes = False
    # The sync is answered: the connector says it again at each sync while the file is named.
    assert answer.status_code == 200
    assert answer.get_json()['remove'] == [file_of(job)]
    assert 'file_removed_at' not in bench.record(job)
    assert [line['what'] for line in bench.log.events('record_write_failed')
            if line.get('delivery') == job] == ['file removed']
    assert to_remove(bench, removed=[file_of(job)]) == []
    assert bench.record(job)['file_removed_at'] is not None


# -- a record kept a day ----------------------------------------------------------------------

def test_a_file_not_removed_within_the_day_is_never_named_again(bench):
    job = printed(bench)
    assert to_remove(bench) == [file_of(job)]
    bench.clock.advance(bench.relay.settings.record_keep_s + 1)
    bench.relay.tick()
    assert to_remove(bench) == []


# -- across a restart -------------------------------------------------------------------------

def test_the_name_and_its_removal_survive_a_restart(bench):
    job = printed(bench)
    again = bench.restarted()
    assert to_remove(again) == [file_of(job)]
    assert to_remove(again, removed=[file_of(job)]) == []
    assert to_remove(again.restarted()) == []
