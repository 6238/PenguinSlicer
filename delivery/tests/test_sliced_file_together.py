"""Phase 5's item 8 with both halves together: a connector's process (harness/) fetching the
sliced file from the contract's Relay, which reads it through the caller's sliced files,
through an in-process session; the shop is the one of `test_pairing_together.py`."""

import requests

from service_fakes import ALEX
from test_pairing_together import DATA, Shop


class CutOff:
    """A fetch's answer whose body stops after its first piece, as a dropped connection
    does."""

    def __init__(self, response):
        self._response = response
        self.status_code = response.status_code
        self.headers = response.headers
        self.text = ''

    def iter_content(self, chunk_size=8192):
        yield DATA[:4]
        raise requests.ConnectionError('connection reset by peer')

    def close(self):
        self._response.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def cut_the_first_fetch(shop):
    original = shop.session._send
    fetches = []

    def send(method, url, **kwargs):
        response = original(method, url, **kwargs)
        if '/printer/download/' not in url:
            return response
        fetches.append(url)
        return CutOff(response) if len(fetches) == 1 else response

    shop.session._send = send
    return fetches


def test_a_fetch_cut_off_mid_way_is_fetched_again_and_the_delivery_job_goes_on(tmp_path):
    shop = Shop(tmp_path).paired()
    fetches = cut_the_first_fetch(shop)
    answer = shop.send()
    delivery = answer.body['delivery']['id']
    shop.tick(5)                                  # handed out; the job runs inline
    assert len(fetches) == 2 and fetches[0] == fetches[1]
    remote = f'Gusset_Plate-20261128-1205-{delivery}.gcode.3mf'
    assert shop.printer.received == {remote: DATA}
    assert shop.printer.started == [remote]
    assert shop.relay_bench.files.opened and all(r.closed for r in shop.relay_bench.files.opened)
    assert shop.lines('the download failed after 4 bytes')
    shop.tick(10)
    assert shop.printer_object()['state'] == 'printing'


def test_a_sliced_file_gone_from_the_store_at_the_fetch_fails_the_job_unstarted(tmp_path):
    shop = Shop(tmp_path).paired()
    answer = shop.send()
    delivery = answer.body['delivery']['id']
    shop.relay_bench.files.gone.add('5e2b8c19')   # removed after the send was recorded
    shop.tick(5)
    assert shop.printer.received == {} and shop.printer.started == []
    progress = shop.relay.delivery(ALEX, delivery).body['progress']
    assert (progress['state'], progress['error']['code']) == ('failed',
                                                              'delivery.download_failed')
    assert shop.relay_bench.record(delivery)['ended'] == 'failed'
