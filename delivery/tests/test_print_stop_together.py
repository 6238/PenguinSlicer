"""The print stop across the two halves (T11.8): the real relay on the shop's fake clock, a
connector that is a process of its own (harness/), and the stand-in printer.

Each half's own rules are tested in its suite (connector/tests/test_connector_print_stop.py,
relay/tests/test_relay_print_stop.py). These hold what neither half can show alone: that a
print stop asked of the relay reaches the printer once through the connector's own rule, and
that restarts of either half between the asking, the giving and the sending end the print
stopped by the user who pressed, or lapse it, never "could not be stopped from here". They
run against any connector that speaks the wire."""

from harness import SYNC_PRINTING_SECONDS, ProcessShop
from link_faults import die
from service_fakes import ALEX

#: A print long enough to be stopped.
LONG = 100 * 3600


def to_printing(shop):
    shop.printer.print_seconds = LONG
    shop.online()
    job_id = shop.send()
    assert shop.drive(300, lambda: (shop.report(job_id) or {}).get('stage') == 'printing')
    return job_id


def ask(shop, job_id):
    answer = shop.relay.stop_print(ALEX, job_id)
    assert answer.status == 202, answer.body
    return answer.body['printer']['current']['print_stop']


def ended_stopped_by_alex(shop, job_id):
    report = shop.report(job_id)
    assert report['state'] == 'cancelled', report
    assert report['stopped_by']['kind'] == 'user' and report['stopped_by']['name'] == 'Alex Chen'
    assert (report.get('error') or {}).get('code') != 'delivery.printer_did_not_stop'


def print_stop_state(shop):
    stop = shop.status()['current']
    return stop and (stop.get('print_stop') or {}).get('state')


def test_a_print_stop_reaches_the_printer_once_and_the_print_ends_stopped_by_the_user(tmp_path):
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    assert ask(shop, job_id)['state'] == 'asked'
    assert shop.drive(30, lambda: shop.report(job_id)['state'] != 'running')
    ended_stopped_by_alex(shop, job_id)
    shop.drive(30)
    assert shop.printer.stops == 1
    assert shop.status()['state'] == 'free'


def test_the_relay_restarted_between_the_asking_and_the_giving_still_stops_it(tmp_path):
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    ask(shop, job_id)
    shop.restart_relay()                     # a deploy before any sync gave it
    assert shop.drive(30, lambda: shop.report(job_id)['state'] != 'running')
    ended_stopped_by_alex(shop, job_id)
    assert shop.printer.stops == 1


def test_the_relay_restarted_after_the_stop_went_learns_it_at_the_next_sync(tmp_path):
    # The connector sends the stop in answer to one sync; the relay is replaced before the
    # next, which names the print stop as sent: the print ends stopped by the user who pressed.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    ask(shop, job_id)
    assert shop.drive(30, lambda: shop.printer.stops == 1)
    shop.restart_relay()
    assert shop.drive(30, lambda: shop.report(job_id)['state'] != 'running')
    ended_stopped_by_alex(shop, job_id)
    assert shop.printer.stops == 1


def test_a_connector_restarted_between_the_asking_and_the_giving_sends_nothing_and_it_lapses(
        tmp_path):
    # The print stop names the watch of the process that ran when it was asked; a new process
    # watches the same print under a new id, so it never sends the stop (the connector's
    # rule), and the relay lapses the print stop at its minute. The print goes on.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    ask(shop, job_id)
    shop.restart_connector()
    assert shop.drive(90, lambda: print_stop_state(shop) == 'lapsed')
    assert shop.printer.stops == 0
    assert shop.report(job_id)['state'] == 'running'


def test_a_break_in_the_watch_is_another_print_and_is_never_stopped(tmp_path):
    # The connector loses sight of the printer while the print stop is asked, as it would
    # for a second print of the same file begun meanwhile: the print it sees again is another
    # watch, which the print stop does not name.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    # The connector has told of its watch of the print (once the start's wait is over).
    assert shop.drive(30, lambda: shop.synced['watching'] is not None)
    shop.printer.off = True
    shop.drive(20)
    ask(shop, job_id)
    shop.drive(10)
    shop.printer.off = False
    assert shop.drive(90, lambda: print_stop_state(shop) == 'lapsed')
    assert shop.printer.stops == 0


def test_a_stop_answered_as_the_computer_falls_asleep_stops_nothing_when_it_wakes(tmp_path):
    # Hours later the print of that name may be another one: the connector's last look at the
    # printer is old by then, and so is its watch.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    assert shop.drive(30, lambda: shop.synced['watching'] is not None)
    ask(shop, job_id)
    shop.link.before['sync'] = lambda: shop.computer_sleeps(3 * 3600)
    assert shop.drive(90, lambda: print_stop_state(shop) == 'lapsed')
    assert shop.printer.stops == 0


def test_a_printer_that_ignores_the_stop_is_said_not_to_have_stopped(tmp_path):
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    shop.printer.stop_obeyed, shop.printer.reply = False, None
    ask(shop, job_id)
    assert shop.drive(60, lambda: print_stop_state(shop) == 'not_stopped')
    shop.drive(30)
    assert shop.printer.stops == 1
    assert shop.report(job_id)['state'] == 'running'


def test_a_printer_that_refuses_the_stop_is_heard_at_once(tmp_path):
    # Its reply is not left to the next sync's time.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    shop.printer.stop_obeyed, shop.printer.reply = False, 'FAIL'
    ask(shop, job_id)
    assert shop.drive(30, lambda: shop.printer.stops == 1)
    assert shop.drive(SYNC_PRINTING_SECONDS / 2,
                      lambda: print_stop_state(shop) == 'not_stopped')
    error = shop.status()['current']['print_stop']['error']
    assert error['code'] == 'delivery.printer_refused_stop'


def test_a_connector_killed_as_a_stop_was_sent_sends_no_second_one(tmp_path):
    # The message reached the printer, which goes on printing, and nobody was told: the relay
    # still has the print stop to give, and the connector that starts again sees the print it
    # is for.
    shop = ProcessShop(tmp_path)
    job_id = to_printing(shop)
    shop.printer.stop_obeyed = False
    sent = shop.printer.stop

    def stop_then_die():
        shop.printer.stop = sent
        sent()
        die()

    shop.printer.stop = stop_then_die
    ask(shop, job_id)
    assert shop.drive(30, lambda: len(shop.processes) == 2)
    assert shop.printer.stops == 1 and print_stop_state(shop) == 'given'
    assert shop.drive(90, lambda: print_stop_state(shop) == 'lapsed')
    assert shop.printer.stops == 1
    assert shop.report(job_id)['state'] == 'running'
