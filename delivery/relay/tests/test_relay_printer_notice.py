"""The printer notice (contracts/wizard-front-server.md and contracts/relay-caller.md, "The
last print's ending"; the design of Mon 2026-12-07, "Availability"): a health report of level 1 or 2 that
has stood `printer_notice_after_s` (30 s) while no print is going, shown with the state free
only, the most serious first; held in memory, so a restart counts its 30 seconds again; and
its `printer_notice` lines when it comes and goes. Every step is on the fake clock."""

import pytest

from penguin_delivery_relay import RelaySettings

from service_fakes import ALEX, CONNECTOR, GROUP, H2S_SERIAL, IDLE, Bench

AFTER = 30
#: 0500-0200-0003-000A, level 3: stood all day on Sun 2026-12-06 on a usable printer.
STANDING = {'attr': 83886592, 'code': 196618}
#: 07FF-2000-0002-0004, level 2: "Please pull the external filament from the extruder."
PROMPT = {'attr': 134160384, 'code': 131076}
#: 0300-0100-0001-0001, level 1.
FATAL = {'attr': 0x03000100, 'code': 0x00010001}
STATES = {'RUNNING': 'running', 'FINISH': 'finished', 'FAILED': 'error', 'IDLE': 'idle'}


@pytest.fixture
def bench():
    settings = RelaySettings(status_per_minute=10 ** 6, syncs_per_minute=10 ** 6,
                             end_settle_s=0.0)
    assert settings.printer_notice_after_s == AFTER
    return Bench(settings=settings).paired()


def report(bench, hms, main='FINISH', file=''):
    printer_report = {'gcode_state': main, 'stg_cur': -1, 'print_error': 0, 'fail_reason': '0',
                      'hms': hms, 'subtask_name': file}
    snapshot = dict(IDLE, state=STATES[main], file=file, job_name=file,
                    printer=dict(IDLE['printer'], serial=H2S_SERIAL),
                    printer_report=printer_report, printer_report_cut=False)
    assert bench.sync(snapshot).status_code == 200


def printer(bench):
    return bench.relay.printer(ALEX).body['printer']


def notice(bench):
    return printer(bench)['printer_notice']


def test_a_notice_after_30_seconds_while_idle(bench):
    report(bench, [STANDING, PROMPT])
    bench.clock.advance(AFTER - 1)
    assert notice(bench) is None
    bench.clock.advance(1)
    # Counted on the clock: no new report is needed for it to come.
    assert notice(bench) == {'code': '07FF-2000-0002-0004', 'kind': 'health',
                             'message': 'Please pull the external filament from the extruder.'}
    # A caution: the printer is free and takes a send.
    assert printer(bench)['state'] == 'free'
    bench.send()


def test_the_most_serious_is_the_notice(bench):
    report(bench, [PROMPT, FATAL])
    bench.clock.advance(AFTER)
    assert notice(bench)['code'] == '0300-0100-0001-0001'


def test_a_short_prompt_is_no_notice(bench):
    report(bench, [STANDING, PROMPT])
    bench.clock.advance(10)
    report(bench, [STANDING])
    bench.clock.advance(AFTER)
    report(bench, [STANDING])
    assert notice(bench) is None
    assert bench.log.events('printer_notice') == []


def test_no_notice_while_a_print_is_going(bench):
    report(bench, [PROMPT], main='RUNNING', file='Bracket')
    bench.clock.advance(AFTER * 2)
    report(bench, [PROMPT], main='RUNNING', file='Bracket')
    assert (printer(bench)['state'], notice(bench)) == ('preparing', None)
    # A print going ends the stretch: the 30 seconds count from its end.
    report(bench, [PROMPT])
    bench.clock.advance(AFTER - 1)
    assert notice(bench) is None


def test_the_notice_lines_came_and_went(bench):
    report(bench, [STANDING, PROMPT])
    bench.clock.advance(AFTER)
    bench.relay.tick()
    bench.clock.advance(12)
    report(bench, [STANDING])
    assert bench.log.events('printer_notice') == [
        {'group': GROUP, 'connector': CONNECTOR, 'printer': bench.printer_id, 'notice': 'came',
         'code': '07FF-2000-0002-0004', 'level': 2, 'stood_s': AFTER},
        {'group': GROUP, 'connector': CONNECTOR, 'printer': bench.printer_id, 'notice': 'went',
         'code': '07FF-2000-0002-0004', 'level': 2, 'stood_s': AFTER + 12}]
    assert notice(bench) is None


def test_a_restart_counts_the_30_seconds_again(bench):
    report(bench, [PROMPT])
    bench.clock.advance(AFTER)
    assert notice(bench) is not None
    later = bench.restarted()
    report(later, [PROMPT])
    assert notice(later) is None
    later.clock.advance(AFTER)
    assert notice(later)['code'] == '07FF-2000-0002-0004'
