"""The three warnings of Fri 2026-12-18 as the H2S reported them (the scenario
`warnings_ignored_at_the_h2s`, cut from the log), through the connector's merge and the relay's
reading: each pause is one that may be answered, no two are the same pause, and none is seen
while the print goes on. It needs both halves, since the merge is the connector's and the
reading the relay's."""

from harness import ProcessShop
from penguin_delivery_relay import pause_warnings
from penguin_delivery_relay import printer_reading as pr
from simulator.printer import load_scenario

WATCHING = {'id': 'w' + '1' * 16, 'job': None}


def test_each_pause_of_that_evening_is_another_question(tmp_path):
    shop = ProcessShop(tmp_path)
    shop.online()
    shop.heard.silent = True
    pauses = []
    for entry in load_scenario('warnings_ignored_at_the_h2s')['messages_before_start']:
        shop.heard.more = [{'message': entry['message']}]
        shop.advance(10)                            # long enough for the next sync
        shop.tick()
        reading = pr.read(shop.synced['printer_report'], '0930SIM00000001', lambda *_: None)
        pause = pause_warnings.pause_of(reading, WATCHING, 'H2S')
        now = pause and (pause['code'], pause_warnings.warning_set(pause['code']), pause['id'])
        if not pauses or pauses[-1] != now:
            pauses.append(now)
    assert [p and p[:2] for p in pauses] == [
        None, ('05008072', 'camera'), None, ('05008072', 'camera'), None,
        ('0500806E', 'bed'), None, ('05008062', 'bed'), None]
    ids = [p[2] for p in pauses if p]
    assert len(set(ids)) == len(ids)
