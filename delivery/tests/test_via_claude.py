"""What a user asks through Claude (docs/specs/2027-01-01-claude-prints-design-details.md,
"Acting for a person", "Records"): counted apart from the page's, and `via` with the value
`claude` beside the user in the records, in what a page is shown and in the lines, and nowhere
for what is asked on the page."""

import json
from dataclasses import replace

import pytest

from penguin_delivery_relay import RelaySettings

from service_fakes import ALEX, CONNECTOR, IDLE, SAM, Bench, running, sliced_file
from test_relay_print_stop import STOPPING, W1, current, file_of, going, sync
from test_relay_warning_answers import paused
from test_relay_warning_answers import sync as warned_sync

CLAUDE = replace(ALEX, via='claude')
BY_CLAUDE = {'name': 'Alex Chen', 'you': True, 'via': 'claude'}


@pytest.fixture
def bench():
    bench = Bench()
    bench.agent = dict(STOPPING)
    return bench.paired()


def lines(bench, event):
    return [(fields.get('status'), fields.get('via')) for fields in bench.log.events(event)]


def test_a_send_and_its_ending_say_so(bench):
    job = bench.printing(CLAUDE)
    assert bench.record(job)['sender'] == {
        'user_key': ALEX.user_key, 'name': ALEX.user_name, 'via': 'claude'}
    assert current(bench)['sender'] == BY_CLAUDE
    assert current(bench, SAM)['sender'] == dict(BY_CLAUDE, you=False)
    bench.finish(job)
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['last_ending']['sender'] == printer['last_print']['sender'] == BY_CLAUDE
    assert lines(bench, 'send') == [(202, 'claude')]
    assert lines(bench, 'delivery_ended') == [(None, 'claude')]


def test_a_print_stop_says_who_asked_it_and_how_through_to_the_ending(bench):
    job = bench.printing(ALEX)
    going(bench, job)
    answer = bench.relay.stop_print(CLAUDE, job)
    assert answer.body['printer']['current']['print_stop']['by'] == BY_CLAUDE
    assert 'via' not in answer.body['printer']['current']['sender']
    stop = bench.paired_record()['print_stop']['id']
    going(bench, job, sent=[stop])
    sync(bench, dict(running(file_of(job)), state='error'), watch=W1, job=job)
    bench.relay.tick()
    bench.clock.advance(60)
    sync(bench, IDLE)
    bench.relay.tick()
    stopped_by = dict(BY_CLAUDE, kind='user')
    printer = bench.relay.printer(ALEX).body['printer']
    assert printer['last_ending']['stopped_by'] == stopped_by
    assert printer['last_print']['stopped_by'] == stopped_by
    assert bench.record(job)['stopped_by']['via'] == 'claude'
    assert bench.relay.delivery(ALEX, job).body['progress']['stopped_by'] == stopped_by
    assert lines(bench, 'stop_print') == [(202, 'claude')]


def test_an_answer_to_a_warning_says_so(bench):
    job = bench.printing(ALEX)
    warned_sync(bench, paused(job), job=job)
    warning = current(bench)['pause_warning']['id']
    answer = bench.relay.answer_warning(CLAUDE, job, warning, 'ignore')
    assert answer.body['printer']['current']['pause_warning']['answer']['by'] == BY_CLAUDE
    assert bench.paired_record()['warning_answer']['asked_by']['via'] == 'claude'
    assert lines(bench, 'answer_warning') == [(202, 'claude')]


def test_a_history_entry_says_so(bench):
    written = []
    bench.relay.history = lambda group, user, entry, entry_lines: written.append(user) or True
    for asker in (CLAUDE, ALEX):
        bench.relay.rename_connector(asker, CONNECTOR, f'Shop {asker.via}')
    page = {'user_key': ALEX.user_key, 'name': ALEX.user_name}
    assert written[-2:] == [dict(page, via='claude'), page]   # the pairing's came first


def test_what_is_asked_on_the_page_holds_no_via(bench):
    job = bench.printing(ALEX)
    going(bench, job)
    bench.relay.stop_print(ALEX, job)
    shown = json.dumps([bench.record(job), bench.paired_record(), bench.relay.printer(ALEX).body])
    assert '"via"' not in shown
    assert not any('via' in fields for _component, _event, fields in bench.log)


def test_claude_uses_up_its_own_counts_and_never_the_pages():
    bench = Bench(settings=RelaySettings(changes_per_minute=2, status_per_minute=3,
                                         wrong_codes_per_minute=1)).paired()
    bench.clock.advance(60)
    for call, count in ((lambda who: bench.relay.printer(who), 3),
                        (lambda who: bench.relay.rename_connector(who, CONNECTOR, 'Shop'), 2),
                        (lambda who: bench.relay.pair_connector(who, 'AAAAAAAA', 'Shop'), 1)):
        assert [call(CLAUDE).status == 429 for _ in range(count + 1)] == [False] * count + [True]
        assert call(ALEX).status != 429
        assert call(replace(SAM, via='claude')).status != 429


def test_a_start_repeated_through_claude_makes_one_print(bench):
    """An answer lost on its way: the same call finds the print that is going."""
    first, again = (bench.relay.send(CLAUDE, sliced_file()) for _ in range(2))
    assert (first.status, again.status) == (202, 202)
    assert first.body['delivery']['id'] == again.body['delivery']['id']
    assert lines(bench, 'send') == [(202, 'claude')] * 2
