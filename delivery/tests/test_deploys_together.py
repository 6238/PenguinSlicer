"""Phase 5's item 13 with both halves together: the plan's standing requirement "Deploys".
The front server is stopped and started again (a deploy) at every moment of a delivery job:
before each request the connector makes, from the send to the print's end. After each, the print
goes on, the connector keeps working, nothing is left in an unknown state, and the page that
followed the delivery job, told `None` at the stop, follows it again on the new relay to its
end. Each deploy is run with the connector made for this version and again with a client that
lists no abilities, as a connector started before the relay's deploy does
(no_abilities_connector.NoAbilitiesClient).

The connector is the real RunLoop and RelayClient, its job's waits ticking the loop as the job
thread and the loop's thread would interleave (as in link_faults.Shop); the relay is the
contract's Relay on the fakes of service_fakes, one store kept across every restart; the
printer is link_faults' CountingPrinter, which finishes a print two minutes after it starts.
Both clocks are fake and move together. No socket, no thread, no waiting."""

import pytest

from penguin_delivery_connector import abilities
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient
from penguin_delivery_connector.run_loop import InlineExecutor, RunLoop

import connector_fakes
from link_faults import BASE, CountingPrinter, FaultyLink
from no_abilities_connector import NoAbilitiesClient
from service_fakes import ALEX, CONNECTOR, GROUP, Bench, sliced_file

#: Long enough for any delivery job here to end: the print is two minutes.
DRIVE_S = 15 * 60
DATA = b'sliced bytes for the deploys' * 20


class DeployingLink(FaultyLink):
    """The link, which also deploys the front server just before a chosen request reaches
    it: `deploy_before` counts the connector's requests from the send on."""

    def __init__(self, shop):
        super().__init__(shop.relay.connector_app, shop)
        self.shop = shop
        self.counted = None             # requests delivered since the send; None before
        self.deploy_before = None
        #: 'restart': the old process stops and the new one answers the request;
        #: 'stop_first': the old process, already asked to stop, answers this one request,
        #: and the new one answers from the next.
        self.how = 'restart'
        self.pending_switch = False
        #: The abilities header of each request delivered, in order (None when absent).
        self.listed = []

    def _deliver(self, method, path, headers, json, base):
        self.listed.append((headers or {}).get(abilities.HEADER))
        if path.startswith('/printer/download/') and self.shop.slow_fetch:
            # The fetch takes three seconds, during which the loop syncs `downloading`.
            self.shop.job_sleep(3)
        if self.pending_switch:
            self.pending_switch = False
            self.shop.start_new_relay()
        if self.counted is not None:
            if self.counted == self.deploy_before:
                self.shop.deploy(self.how, path)
            self.counted += 1
        return super()._deliver(method, path, headers, json, base)


class Page:
    """A page following one delivery job as the front server's stream does: reopened on the
    new relay whenever the old one told it `None`."""

    def __init__(self, shop, delivery):
        self.shop = shop
        self.delivery = delivery
        self.reports = []
        self.streams = []               # the sequences each opened stream carried
        self.nones = 0
        self.subscription = None
        self.follow()

    def follow(self):
        self.subscription = self.shop.relay.subscribe(ALEX, self.delivery, self.listener)
        self.streams.append([])
        self.listener(self.subscription.first)

    def listener(self, report):
        if report is None:
            self.nones += 1
        else:
            self.reports.append(report)
            self.streams[-1].append(report['sequence'])

    def reopen_if_closed(self):
        if self.subscription.closed and self.reports[-1]['state'] not in (
                'done', 'failed', 'cancelled'):
            self.follow()


class DeployShop:
    def __init__(self, tmp_path, client=RelayClient, settings=None):
        self.tmp_path = tmp_path
        self.client_class = client
        self.bench = Bench(settings=settings)
        self.bench.paired()
        self.mono = connector_fakes.FakeClock()
        self.timers = []
        self.deploys = []               # (the stage at the deploy, the request's path, how)
        self.relays = [self.bench]
        self.link = DeployingLink(self)
        self.printer = CountingPrinter(self)
        self.config = ConnectorConfig(backend_url=BASE, token=self.bench.token, connector_id=CONNECTOR,
                                   path=str(tmp_path / 'config.toml'))
        self.logged = []
        self._depth = 0
        self.loop = self.new_connector()
        self.page = None
        self.slow_fetch = False

    # the clocks, as link_faults.Shop's
    def __call__(self):
        return self.bench.clock.now()

    def advance(self, seconds):
        self.bench.clock.advance(seconds)
        self.mono.advance(seconds)
        due = [entry for entry in self.timers if entry[0] <= self()]
        for entry in due:
            self.timers.remove(entry)
            entry[1]()

    def at(self, seconds_from_now, action):
        self.timers.append((self() + seconds_from_now, action))

    def every_stage(self):
        """Make the delivery job pass through each of its stages for a few seconds, so that
        a deploy falls in each: called just after the send, the printer off the network for
        20 s, so that the job arrives to an unreachable printer (`waiting_for_printer`); a
        fetch of three seconds (`downloading`); and an upload of three (`uploading`). The
        start gate and the start command fall in `starting`."""
        printer = self.printer
        printer.outage(self, 0, 20)
        self.slow_fetch = True
        printer.before_upload = lambda: self.job_sleep(3)

    def job_sleep(self, seconds):
        whole = int(seconds)
        for _ in range(whole):
            self.advance(1)
            if self._depth < 3:
                self._depth += 1
                try:
                    self.loop.tick()
                finally:
                    self._depth -= 1
        if seconds - whole:
            self.advance(seconds - whole)

    @property
    def relay(self):
        return self.bench.relay

    def new_connector(self):
        client = self.client_class(BASE, token=self.config.token, session=self.link)

        def save_token(token, path):
            self.config.token = token

        sleep = connector_fakes.SleepBound(self.job_sleep, 'the deploying connector',
                                        seconds=12 * 3600)
        return RunLoop(self.config, client, self.printer, clock=self.mono, sleep=sleep,
                       rand=lambda: 0.5,
                       log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                       executor=InlineExecutor(), download_dir=str(self.tmp_path / 'downloads'),
                       save_token=save_token,
                       start_record_path=str(self.tmp_path / 'start.json'))

    # the deploy
    def stage(self):
        if self.page is None:
            return None
        record = self.bench.record(self.page.delivery)
        if record['ended'] is not None:
            return f'ended {record["ended"]}'
        facts = self.relay.engine.facts(self.page.delivery)
        report = facts['report'] if facts else None
        return report['stage'] if report else 'unknown'

    def deploy(self, how, path):
        """The front server asked to stop (`stop()`, every listener told None, every held
        sync answered), then its replacement started on the same store."""
        self.deploys.append((self.stage(), path, how))
        self.relay.stop()
        if how == 'restart':
            self.start_new_relay()
        else:
            self.link.pending_switch = True

    def start_new_relay(self, settings=None):
        """The replacement, with the same settings unless the deploy brings `settings`."""
        self.bench = self.bench.restarted(settings)
        self.relays.append(self.bench)
        self.link.use_app(self.relay.connector_app)

    # driving
    def send(self):
        sliced = sliced_file(data=DATA)
        self.bench.files.add(sliced, DATA)
        answer = self.relay.send(ALEX, sliced)
        assert answer.status == 202, answer
        delivery = answer.body['delivery']['id']
        self.page = Page(self, delivery)
        self.link.counted = 0
        return delivery

    def drive(self, seconds):
        for _ in range(int(seconds)):
            if self.ended():
                return
            self.advance(1)
            self.loop.tick()
            self.page.reopen_if_closed()

    def ended(self):
        return self.bench.record(self.page.delivery)['ended'] is not None


def one_delivery(tmp_path, deploy_before=None, how='restart', stages=True,
                 client=RelayClient):
    shop = DeployShop(tmp_path, client)
    shop.link.deploy_before = deploy_before
    shop.link.how = how
    for _ in range(3):                                     # the connector syncs idle first
        shop.advance(1)
        shop.loop.tick()
    delivery = shop.send()
    if stages:
        shop.every_stage()
    shop.drive(DRIVE_S)
    return shop, delivery


def check_whole(shop, delivery):
    """What every deploy must leave: the print started once and run to its end, the record
    ended `done` with its moments, nothing of the group's left unended, the connector still the
    group's, and the page told the end."""
    remote = f'Gusset_Plate-20261128-1205-{delivery}.gcode.3mf'
    assert shop.printer.commanded == [remote], shop.printer.commanded
    assert shop.printer.finished_ours
    record = shop.bench.record(delivery)
    assert record['ended'] == 'done', (record['ended'], record['final_report'])
    for moment in ('collected_at', 'start_allowed_at', 'start_sent_at', 'ended_at'):
        assert record[moment] is not None, moment
    live = [name for name in shop.bench.store.list(f'printer/deliveries/{GROUP}/')
            if shop.bench.store.json(name)['ended'] is None]
    assert live == []
    assert shop.bench.paired_record()['connector'] == CONNECTOR
    assert shop.loop.relay.token == shop.bench.token
    assert shop.page.reports[-1]['state'] == 'done'
    assert shop.page.reports[-1]['sliced_file_kept'] is not None
    # Within each stream the page opened, sequences only rise (after a restart the relay
    # goes on from the record's, which may be lower than one the page saw: the contract).
    for sequences in shop.page.streams:
        assert sequences == sorted(set(sequences)), shop.page.streams
    # The printer takes the next send at once.
    shop.advance(11)
    shop.loop.tick()
    assert shop.relay.printer(ALEX).body['printer']['state'] == 'free'


def test_a_delivery_with_no_deploy_is_whole(tmp_path):
    shop, delivery = one_delivery(tmp_path)
    # The number of requests a delivery makes, from the send to its end, which the next
    # tests deploy before each of (read before check_whole, whose own sync is not one).
    assert shop.link.counted == 43, shop.link.counted
    check_whole(shop, delivery)
    assert shop.deploys == []


@pytest.mark.parametrize('how', ['restart', 'stop_first'])
def test_a_deploy_before_any_request_of_a_delivery_leaves_it_whole(tmp_path, how, subtests):
    clean, _ = one_delivery(tmp_path / 'clean')
    stages = set()
    for number in range(clean.link.counted):
        with subtests.test(deploy_before=number, how=how):
            shop, delivery = one_delivery(tmp_path / f'{how}-{number}', number, how)
            assert len(shop.deploys) == 1
            stage, path, _how = shop.deploys[0]
            stages.add(stage)
            check_whole(shop, delivery)
            # The page was told None at the stop, and followed it again to its end. (When
            # the stopping process still answers, a page that reopens on it is told None
            # again at once, and reopens on the new one.)
            assert shop.page.nones == 1 if how == 'restart' else shop.page.nones >= 1
    # The deploys fell at every stage the delivery job passes through.
    assert {'waiting_for_connector', 'waiting_for_printer', 'downloading', 'uploading',
            'starting', 'printing'} <= stages, stages


@pytest.mark.parametrize('how', ['restart', 'stop_first'])
def test_a_connector_that_lists_no_abilities_keeps_working_through_a_deploy(
        tmp_path, how, subtests):
    """The same deploys, before each request of a delivery job, with a connector that lists no
    abilities, as one started before the relay's deploy does
    (no_abilities_connector.NoAbilitiesClient): the relay uses nothing new with it, and it is
    called out of date all along."""
    clean, delivery = one_delivery(tmp_path / 'clean', client=NoAbilitiesClient)
    moments = clean.link.counted        # before check_whole, whose own sync is not one
    # Every request of the delivery listed none (the bench's own pairing sync lists them all).
    assert len(clean.link.listed) >= moments
    assert clean.link.listed[-moments:] == [None] * moments
    check_whole(clean, delivery)
    assert not clean.relay.connector_can(CONNECTOR, 'printer_messages')
    assert clean.relay.printer(ALEX).body['printer']['connector']['outdated'] is True
    for number in range(moments):
        with subtests.test(deploy_before=number, how=how):
            shop, delivery = one_delivery(tmp_path / f'{how}-{number}', number, how,
                                          client=NoAbilitiesClient)
            assert len(shop.deploys) == 1
            check_whole(shop, delivery)
            assert shop.relay.printer(ALEX).body['printer']['connector']['outdated'] is True


def test_two_deploys_in_one_delivery_leave_it_whole(tmp_path):
    shop = DeployShop(tmp_path)
    shop.link.deploy_before = 2
    for _ in range(3):
        shop.advance(1)
        shop.loop.tick()
    delivery = shop.send()
    shop.drive(60)
    shop.link.deploy_before = shop.link.counted + 3
    shop.drive(DRIVE_S)
    assert len(shop.deploys) == 2
    check_whole(shop, delivery)


@pytest.mark.parametrize('before', [1, 5, 25, 30])
def test_a_relay_that_answers_nothing_for_a_while_is_waited_for(tmp_path, before):
    """A deploy whose replacement takes 90 s to answer: the connector waits and tries again,
    and takes the delivery job up from its record once the new relay answers."""
    shop = DeployShop(tmp_path)
    for _ in range(3):
        shop.advance(1)
        shop.loop.tick()
    delivery = shop.send()
    shop.every_stage()

    def gone_for_a_while(how, path, deploy=shop.deploy):
        deploy(how, path)
        shop.link.down_until = shop() + 90

    shop.deploy = gone_for_a_while
    shop.link.deploy_before = before
    shop.drive(DRIVE_S)
    assert len(shop.deploys) == 1
    assert any('retrying in' in line for line in shop.logged)
    check_whole(shop, delivery)


def test_a_deploy_while_the_connector_is_off_leaves_the_delivery_to_its_return(tmp_path):
    """The connector's computer is off across the deploy, during the print: the print goes on
    at the printer, and the connector, back, follows it to its end on the new relay."""
    shop = DeployShop(tmp_path)
    for _ in range(3):
        shop.advance(1)
        shop.loop.tick()
    delivery = shop.send()
    for _ in range(200):
        shop.advance(1)
        shop.loop.tick()
        if shop.printer.commanded:
            break
    shop.loop.stop()
    shop.advance(30)
    shop.deploy('restart', None)
    shop.page.reopen_if_closed()
    assert shop.relay.printer(ALEX).body['printer']['state'] in ('printing', 'not_heard_from')
    shop.advance(30)
    shop.loop = shop.new_connector()                     # switched on again
    shop.drive(DRIVE_S)
    check_whole(shop, delivery)
