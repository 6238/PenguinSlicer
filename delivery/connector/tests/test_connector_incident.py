"""The incident of Sun 2026-12-06, minute by minute, at the connector's level (the reference's
appendix C, "The incident of Sun 2026-12-06, through the cases"; the plan's test
`test_the_incident_minute_by_minute`).

The fake link replays the day's tries on a fake clock: status until 14:15:22 (its last message
at 14:15:37), the close at 14:15:38, six rejections from 14:15:39 to 14:16:42, the first
timeout at 14:17:51, then a timeout every 2 minutes to 21:54, then the printer back on its
network and rejecting the access code. The computer is a Windows one (as that day's was) on
192.168.1.23, the printer at 192.168.1.40 (the design's example values). Each probe and search
moves the clock by what it would take (a silent port 5 seconds, a ping 2, a search 6).

What holds: the case at each minute is the table's (`access_code_rejected`, then `no_answer`
with the rejection kept), the probes and the searches fall when the plan says (a search due
at 1 and 2 minutes waits for the probe that concludes `no_answer`, and runs once, just after
14:17:51), no search finds anything, the page's worked example 1 has every value it needs at
2:20 pm, and the last case is `access_code_rejected`."""

from connector_fakes import FakeClock
from outage_fakes import PAIRED_CERTIFICATE, FakeNetwork, make_looking, tool_output


def at(hour, minute, second=0):
    """Seconds since 14:00:00 Pacific on the day."""
    return (hour - 14) * 3600 + minute * 60 + second


#: 14:00:00 Pacific on Sun 2026-12-06, by the computer's clock (seconds since 1970).
WALL_AT_TWO = 1_765_058_400.0

NEIGHBOURS_ANSWERING = tool_output('Windows', 'neighbours').replace(
    '02-00-00-4f-2a-01  Stale', '02-00-00-4f-2a-01  Reachable')
NEIGHBOURS_SILENT = tool_output('Windows', 'neighbours')


class Day:
    """The day's network: the printer on it until it left, then nothing at its address."""

    def __init__(self, clock):
        self.clock = clock
        self.printer_there = True
        self.network = FakeNetwork(clock, os_name='Windows', tool_output={
            'ping': lambda argv: tool_output('Windows', 'ping_answered'
                                             if self.printer_there else 'ping_silent'),
            'netsh': lambda argv: (NEIGHBOURS_ANSWERING if self.printer_there
                                   else NEIGHBOURS_SILENT),
            'ipconfig': tool_output('Windows', 'network'),
            'route': tool_output('Windows', 'route')})
        self.network.devices = {'192.168.1.40': PAIRED_CERTIFICATE}

    def leaves(self):
        self.printer_there = False
        self.network.devices = {}

    def returns(self):
        self.printer_there = True
        self.network.devices = {'192.168.1.40': PAIRED_CERTIFICATE}


def test_the_incident_minute_by_minute(tmp_path):
    clock = FakeClock(now=at(14, 0))
    day = Day(clock)
    looking, notes = make_looking(clock, network=day.network, home=str(tmp_path),
                                  wall=lambda: WALL_AT_TWO + clock())
    outage = looking.outage

    events = []                     # (moment, what) the fake link plays, in order
    events.append((at(14, 10), 'connected'))
    for second in range(at(14, 10, 1), at(14, 15, 38)):
        events.append((second, 'message'))
    events.append((at(14, 15, 38), 'lost'))
    for moment in (at(14, 15, 39), at(14, 15, 52), at(14, 16, 4), at(14, 16, 17),
                   at(14, 16, 29), at(14, 16, 42)):
        events.append((moment, 'rejected'))
    events.append((at(14, 17), 'leaves'))
    moment = at(14, 17, 51)
    while moment <= at(21, 54):
        events.append((moment, 'timeout'))
        moment += 120
    events.append((at(22, 2), 'returns'))
    events.append((at(22, 2, 1), 'rejected'))

    seen = {}                       # a minute's case, read at each whole minute
    looks = {'probe': [], 'search': []}

    def play(kind):
        if kind == 'connected':
            looking.on_connection('connected')
        elif kind == 'message':
            looking.heard()
        elif kind == 'lost':
            looking.on_connection('lost')
        elif kind == 'rejected':
            looking.on_connection('attempting')
            clock.advance(0.2)
            looking.on_connection('failed', reason='access_code', took_ms=200)
        elif kind == 'timeout':
            looking.on_connection('failed', reason='timeout', took_ms=5000)
        elif kind == 'leaves':
            day.leaves()
        elif kind == 'returns':
            day.returns()

    probes_before = 0
    searches_before = None
    queue = list(events)
    while clock() < at(22, 3):
        while queue and queue[0][0] <= clock():
            play(queue.pop(0)[1])
        looking.tick()
        probes = len(notes.events('printer_probe'))
        if probes != probes_before:
            looks['probe'].append(int(outage.probe_at))
            probes_before = probes
        if outage.search is not None and outage.search_at != searches_before:
            searches_before = outage.search_at
            looks['search'].append(int(outage.search_at))
        minute = int(clock() // 60)
        if minute not in seen and outage.active:
            seen[minute] = outage.report()          # the case as the minute begins
        if clock() >= at(14, 20) and 'example_1' not in looks:
            looks['example_1'] = looking.snapshot_keys({'state': 'unreachable'})
            looks['example_1_at'] = clock()
        clock.advance(1)
    example_1 = looks['example_1']
    assert looks['example_1_at'] < at(14, 20, 1)

    def case_at(hour, minute):
        return seen[at(hour, minute) // 60]['case']

    # The table's cases, minute by minute.
    assert case_at(14, 16) == 'access_code_rejected'
    assert case_at(14, 17) == 'access_code_rejected'
    for minute in range(18, 60):
        assert case_at(14, minute) == 'no_answer', minute
    assert case_at(21, 50) == 'no_answer'
    assert outage.report()['case'] == 'access_code_rejected'
    # The probes: the first failed try, the change of reason, every 10 minutes after; the
    # last at the printer's return, its rejection a change of reason.
    probes = looks['probe']                    # each as it ended
    assert at(14, 15, 39) <= probes[0] <= at(14, 15, 40)    # the ports open: quick
    assert at(14, 17, 51) <= probes[1] <= at(14, 18, 4)     # two silent ports and the ping
    # 10 minutes after the last one ended, and the probe's own 12 seconds; a search running
    # at that moment puts it back by its 6.
    gaps = [b - a for a, b in zip(probes[1:-1], probes[2:-1])]
    assert all(10 * 60 + 12 <= gap <= 10 * 60 + 19 for gap in gaps), sorted(set(gaps))
    assert at(22, 2, 1) <= probes[-1] <= at(22, 2, 3)
    # The searches: none at 1 or 2 minutes (the case was access_code_rejected); once just
    # after the probe of 14:17:51, ending at 2:18 pm; then at 5 and 10 minutes and every 30.
    searches = looks['search']
    assert at(14, 18) <= searches[0] <= at(14, 18, 15)
    assert at(14, 20, 38) <= searches[1] <= at(14, 20, 50)
    assert at(14, 25, 38) <= searches[2] <= at(14, 25, 50)
    assert at(14, 55, 38) <= searches[3] <= at(14, 55, 50)
    assert all(not looking.outage.search.found for _ in searches)
    assert looking.link.moves == []
    # Worked example 1, at 2:20 pm: every value its sentences need.
    two_twenty = example_1['outage']
    assert two_twenty['case'] == 'no_answer'
    assert two_twenty['last_message_age_s'] == at(14, 20) - at(14, 15, 37)
    assert two_twenty['last_message_from'] == 'run'
    # The last rejection, 0.2 seconds into the try of 14:16:42 ("at 2:16 pm").
    assert two_twenty['rejected_age_s'] == at(14, 20) - at(14, 16, 43)
    assert two_twenty['tries'] == 8 and two_twenty['last_reason'] == 'timeout'
    assert two_twenty['last_try_took_s'] == 5
    assert two_twenty['ports'] == {'status_port': 'silent', 'file_port': 'silent'}
    assert two_twenty['ping'] == 'silent' and two_twenty['device'] == 'none'
    assert two_twenty['computer'] == {'address_now': '192.168.1.23',
                                      'address_then': '192.168.1.23',
                                      'same_network': True, 'same_router': True}
    assert two_twenty['search']['addresses'] == 254 and not two_twenty['search']['found']
    search_ended = at(14, 20) - two_twenty['search']['age_s']
    assert at(14, 18) <= search_ended < at(14, 19)              # "Searched ... at 2:18 pm"
    assert example_1['printer']['address'] == '192.168.1.40'
    assert example_1['printer']['found_by'] == 'typed'
    # Worked example 2: back on its network, rejecting the access code.
    back = outage.report()
    assert back['ports'] == {'status_port': 'open', 'file_port': 'open'}
    assert back['rejected_age_s'] is not None and back['tries'] > 200
