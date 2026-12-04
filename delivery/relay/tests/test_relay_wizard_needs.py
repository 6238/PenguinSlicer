"""Phase 5's items 8 and 9 on the contract's Relay, beside the tests of
`test_relay_service.py` that the relay's calls were built with:

- the sliced file read from the store at the connector's fetch, with no copy of the relay's
  own, and opened for a delivery job that has not ended however old its slice is;
- what the printer's status and the user's own work carry over a day: the last print
  there for a day after it ended and gone after, Stop following from the sender only, and
  the day of unbroken staleness that a fresh report starts again."""

import os

import pytest

from penguin_delivery_relay import Asker, FolderStore

from service_fakes import ALEX, GROUP, IDLE, SAM, Bench, running

DAY = 24 * 60 * 60


@pytest.fixture
def bench():
    return Bench()


# -- item 8: the sliced file read from the store ------------------------------------------

def test_a_whole_delivery_leaves_nothing_on_disk_but_the_records(tmp_path):
    store = FolderStore(tmp_path / 'records')
    bench = Bench(store=store)
    bench.paired()
    job = bench.collected()
    path = bench.sync().get_json()['job']['download_path']
    assert bench.fetch(path).data == b'sliced file bytes'
    bench.uploading(job)
    bench.start(job)
    bench.ack(job)
    bench.finish(job)
    written = sorted(os.path.relpath(os.path.join(root, name), tmp_path)
                     for root, _dirs, names in os.walk(tmp_path) for name in names)
    assert written == [f'records/printer/deliveries/{GROUP}/{job}.json',
                       f'records/printer/paired/{GROUP}.json']


def test_the_fetch_opens_the_sliced_file_of_a_live_job_past_two_hours_after_its_slice(bench):
    # The contract's case: a plate sliced 1 h 55 min before its send and fetched at
    # 2 h 05 min, after the connector waited ten minutes for the printer.
    bench.files.slice_ended['5e2b8c19'] = bench.clock.now() - (60 + 55) * 60
    bench.paired()
    job = bench.collected()
    path = bench.sync().get_json()['job']['download_path']
    bench.clock.advance(10 * 60)
    bench.sync(progress={'id': job, 'stage': 'waiting_for_printer'})
    answer = bench.fetch(path)
    assert answer.status_code == 200 and answer.data == b'sliced file bytes'
    # The relay never asks how long the file is kept before it opens it: `open` alone,
    # whose only refusal is a file already removed.
    assert bench.files.expiry_calls == []


def test_the_fetch_reads_the_store_each_time_and_keeps_nothing(bench):
    bench.paired()
    bench.collected()
    path = bench.sync().get_json()['job']['download_path']
    assert bench.fetch(path).status_code == 200
    assert bench.fetch(path).status_code == 200   # a fetch tried again, from the start
    assert len(bench.files.opened) == 2 and all(r.closed for r in bench.files.opened)


def test_slice_use_says_live_while_a_job_uses_the_slice_and_when_the_last_ended(bench):
    bench.paired()
    assert bench.relay.slice_use(GROUP, '5e2b8c19').live is False
    job = bench.printing()
    assert bench.relay.slice_use(GROUP, '5e2b8c19').live is True
    bench.clock.advance(5 * 60 * 60)              # a five-hour print
    bench.finish(job)
    use = bench.relay.slice_use(GROUP, '5e2b8c19')
    assert (use.live, use.last_ended_at) == (False, bench.clock.now())


# -- item 9: what the printer's status and the user's own work carry -----------------------

def test_the_last_print_is_there_for_a_day_after_it_ended_and_gone_after(bench):
    bench.paired()
    job = bench.printing()
    bench.finish(job)
    ended_at = bench.clock.now()
    bench.clock.advance(DAY)
    bench.relay.tick()
    last = bench.relay.printer(ALEX).body['printer']['last_print']
    assert last['delivery'] == job and last['ended'] == 'done'
    assert bench.relay.mine(ALEX).body['last_print']['id'] == job
    bench.clock.advance(1)
    bench.relay.tick()
    assert bench.relay.printer(ALEX).body['printer']['last_print'] is None
    assert bench.relay.mine(ALEX).body['last_print'] is None
    assert bench.clock.now() - ended_at == DAY + 1


def test_a_last_print_belongs_to_the_pairing_it_was_sent_under(bench):
    """The final review's finding 5 on the wizard: a page opened only after a new pairing
    showed the earlier pairing's last print. The printer object's `last_print` and the
    user's own, `GET /api/printer/mine`'s, name only a delivery job sent under the pairing
    that holds now; none while the group has no printer."""
    bench.paired()
    job = bench.printing()
    bench.finish(job)
    assert bench.relay.printer(ALEX).body['printer']['last_print']['delivery'] == job
    assert bench.relay.mine(ALEX).body['last_print']['id'] == job
    bench.clock.advance(60)
    assert bench.relay.unpair(ALEX).status == 200
    assert bench.relay.mine(ALEX).body['last_print'] is None
    bench.clock.advance(60)
    assert bench.offer(code='ZZZZ2222').status_code == 404
    assert bench.relay.pair(ALEX, 'ZZZZ2222').status == 201
    assert bench.offer(code='ZZZZ2222').status_code == 200
    assert bench.sync().status_code == 200
    assert bench.relay.printer(ALEX).body['printer']['last_print'] is None
    assert bench.relay.mine(ALEX).body['last_print'] is None
    bench.clock.advance(60)
    second = bench.printing()
    bench.finish(second)
    assert bench.relay.printer(ALEX).body['printer']['last_print']['delivery'] == second
    assert bench.relay.mine(ALEX).body['last_print']['id'] == second


def test_stop_following_from_another_user_of_the_group_is_answered_as_the_senders(bench):
    bench.paired()
    job = bench.printing()
    bench.clock.advance(41)                       # stale, past the gate
    answer = bench.relay.stop_following(SAM, job)
    assert answer.status == 200
    assert bench.record(job)['ended'] == 'stopped_following'
    assert bench.relay.stop_following(ALEX, job) == answer


def test_a_fresh_report_within_the_day_starts_the_day_again(bench):
    bench.paired()
    job = bench.printing()
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    bench.clock.advance(DAY - 60)
    bench.relay.tick()
    assert bench.record(job)['ended'] is None
    bench.sync(running(file, 70))                 # the connector is back: fresh word
    bench.clock.advance(DAY - 60)
    bench.relay.tick()
    assert bench.record(job)['ended'] is None
    bench.clock.advance(61)
    bench.relay.tick()
    assert bench.record(job)['ended'] == 'given_up'


def test_after_a_print_given_up_the_state_follows_the_printers_next_report(bench):
    bench.paired()
    bench.printing()
    bench.clock.advance(DAY + 1)
    bench.relay.tick()
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'offline' and printer['last_print']['ended'] == 'given_up'
    bench.sync(IDLE)
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['state'] == 'free'
    assert printer['last_print']['error']['code'] == 'delivery.outcome_unknown'


def test_the_users_own_work_is_found_by_user_key_never_by_name(bench):
    twin = Asker('7b2e4c1a3d9f6e5c0a8b3456', ALEX.user_name, GROUP)
    bench.paired()
    job = bench.printing()
    assert bench.relay.mine(ALEX).body['live']['id'] == job
    assert bench.relay.mine(twin).body == {'live': None, 'last_print': None}
    # Following is the group's (PR-10); whose print it is, is still told by user key.
    current = bench.relay.printer(twin).body['printer']['current']
    assert current['sender'] == {'name': ALEX.user_name, 'you': False}
