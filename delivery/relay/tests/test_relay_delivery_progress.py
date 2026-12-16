"""A delivery job's progress lines (contracts/relay-caller.md, "What the front server's Sentry
sender reads"): `delivery_progress` from the relay's round, every
`delivery_transfer_progress_s` (60) while the sliced file is fetched or uploaded, with
`bytes` and `share`, every `delivery_print_progress_s` (600) while it prints, with
`stage_class`, `layer` and `percent`, and one line marked `restored` after a restart. A field
that does not apply is null. On the fake clock: no real second passes."""

from penguin_delivery_relay import RelaySettings

from service_fakes import ALEX, CONNECTOR, GROUP, Bench, running

#: The fields of the line beyond the ones it carries for every line of a delivery job.
FIGURES = ('stage_class', 'bytes', 'share', 'layer', 'percent', 'restored')


def progress(bench):
    return bench.log.events('delivery_progress')


def figures(line):
    return {key: line[key] for key in FIGURES}


def ticks(bench, seconds, every=5):
    """The relay's rounds over `seconds` on the fake clock, one every `every` seconds."""
    for _ in range(int(seconds // every)):
        bench.clock.advance(every)
        bench.relay.tick()


def test_while_the_file_is_uploaded_a_line_every_60_seconds_with_its_bytes_and_share():
    bench = Bench().paired()
    job = bench.collected()
    bench.uploading(job, sent=3145728, total=9437184)
    bench.relay.tick()
    ticks(bench, 55)
    assert progress(bench) == []
    ticks(bench, 5)
    [line] = progress(bench)
    assert (line['delivery'], line['connector'], line['group'], line['user_key']) == (
        job, CONNECTOR, GROUP, ALEX.user_key)
    assert figures(line) == {'stage_class': None, 'bytes': 3145728, 'share': 0.3333,
                             'layer': None, 'percent': None, 'restored': False}
    bench.uploading(job, sent=6291456, total=9437184)
    ticks(bench, 60)
    assert [figures(line)['bytes'] for line in progress(bench)] == [3145728, 6291456]


def test_while_it_prints_a_line_every_600_seconds_with_its_stage_class_layer_and_percent():
    bench = Bench().paired()
    job = bench.printing(percent=38)
    bench.relay.tick()
    ticks(bench, 595)
    assert progress(bench) == []                    # not at the transfer's 60 seconds
    ticks(bench, 5)
    [line] = progress(bench)
    assert line['delivery'] == job
    assert figures(line) == {'stage_class': 'printing', 'bytes': None, 'share': None,
                             'layer': 76, 'percent': 38, 'restored': False}
    file = f'Gusset_Plate-20261128-1205-{job}.gcode.3mf'
    assert bench.sync(running(file, 61, layer=122)).status_code == 200
    ticks(bench, 600)
    assert [(l['layer'], l['percent']) for l in progress(bench)] == [(76, 38), (122, 61)]


def test_a_delivery_job_that_waits_or_has_ended_writes_none():
    bench = Bench().paired()
    job = bench.collected()
    bench.sync(progress={'id': job, 'stage': 'waiting_for_printer'})
    bench.relay.tick()
    ticks(bench, 600)
    assert progress(bench) == []
    second = Bench().paired()
    done = second.printing()
    second.finish(done)
    second.relay.tick()
    ticks(second, 1200)
    assert progress(second) == []


def test_after_a_restart_one_line_comes_marked_restored_then_every_600_seconds():
    bench = Bench().paired()
    job = bench.printing()
    bench.relay.tick()
    after = bench.restarted()
    after.relay.tick()
    [line] = progress(after)
    assert line['delivery'] == job
    assert figures(line) == {'stage_class': 'printing', 'bytes': None, 'share': None,
                             'layer': None, 'percent': None, 'restored': True}
    ticks(after, 595)
    assert len(progress(after)) == 1
    ticks(after, 5)
    assert [l['restored'] for l in progress(after)] == [True, False]


def test_the_two_intervals_are_settings():
    assert (RelaySettings().delivery_transfer_progress_s,
            RelaySettings().delivery_print_progress_s) == (60.0, 600.0)
    settings = RelaySettings(end_settle_s=0.0, delivery_transfer_progress_s=10.0,
                             delivery_print_progress_s=20.0)
    bench = Bench(settings=settings).paired()
    job = bench.collected()
    bench.uploading(job)
    bench.relay.tick()
    ticks(bench, 10)
    assert len(progress(bench)) == 1
    assert bench.start(job).get_json()['start'] is True
    assert bench.ack(job).status_code == 200
    bench.sync(running(f'Gusset_Plate-20261128-1205-{job}.gcode.3mf', 40))
    bench.relay.tick()
    ticks(bench, 20)
    assert len(progress(bench)) == 2 and progress(bench)[-1]['stage_class'] == 'printing'


def test_a_relay_stood_down_writes_none():
    bench = Bench().paired()
    bench.printing()
    bench.relay.tick()
    bench.relay.stand_down()
    ticks(bench, 1200)
    assert progress(bench) == []
