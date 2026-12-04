"""A relay client that reads the relay's answers as the connector made for the previous version
does (version 1.0.0, released before phase 5): its sync reads the answer's `job` and nothing
else, so the fields a later relay added (`holds`, `stopping`, `token`) never reach the run
loop, which then treats the relay as one that does not hold a sync, never hears that it is
stopping and never takes a new token. It names itself `penguincam-printer/1.0.0`, and reads
a `403 {"error": "outdated"}` as a plain failure, as it knew no such answer.

Only the protocol is the previous version's: the run loop driving it is this one's. What
the standing requirement "Deploys" asks of the relay is that it never removes or changes
what an installed connector reads, and that is what a client dropping the new fields tests."""

from penguin_delivery_connector.relay_client import Outdated, RelayClient, RelayError

PREVIOUS_VERSION = '1.0.0'


class PreviousVersionClient(RelayClient):
    #: No `sync_answer` for the run loop: it falls back on `sync`, as for a relay that does
    #: not hold (`RunLoop._ask_relay`).
    sync_answer = None

    def sync(self, snapshot, job_progress=None):
        # The request and the checks of the client as built, then only the job kept.
        return RelayClient.sync_answer(self, snapshot, job_progress)['job']

    def _check(self, response, what, **kwargs):
        # The previous version knows no `403 outdated` (added with phase 5): it reads it as
        # any 403 it does not know, a plain failure that the run loop backs off from.
        try:
            return RelayClient._check(self, response, what, **kwargs)
        except Outdated:
            raise RelayError(f"{what} answered {response.status_code}") from None

    def _headers(self, *, authorized=True):
        headers = super()._headers(authorized=authorized)
        headers['User-Agent'] = f'penguincam-printer/{PREVIOUS_VERSION}'
        return headers
