# Examples: the connector and the relay

Each file here is one example of a body fixed by
[the connector and the relay](../../connector-relay.md), complete, with values that break
none of its rules, taken from what the code sends. Printer delivery's fast suite holds the code
to each (`delivery/tests/test_connector_relay_contract.py`).

| File | What it is |
|---|---|
| [offer.json](offer.json) | The body of an offer of a pairing code, the connector id and the printer's name and model beside it |
| [sync-body.json](sync-body.json) | The body of a sync just after the start command went: the printer's snapshot, and the connector's word on the delivery job it holds (`job_progress`) |
| [sync-answer-job.json](sync-answer-job.json) | The relay's answer to a sync that hands the connector a delivery job, before the start gate's yes |
| [sync-answer-idle.json](sync-answer-idle.json) | The relay's answer to a sync with no delivery job to act on |
| [ack.json](ack.json) | The body of the acknowledgement that the print started |
| [start-gate-answer.json](start-gate-answer.json) | The start gate's yes |
| [telemetry-request.json](telemetry-request.json) | The body of a telemetry request carrying one telemetry report, a failed attempt to connect to the printer |

The ids, names and times are those of the printer's files in
[wizard-front/](../wizard-front/README.md) and [relay-caller/](../relay-caller/README.md): the
connector `d3f8a61c09b27e450`, its printer Shop H2S, and Alex Chen's delivery job `j5b20e7c4`
sent at 18:12:30 UTC on Sat 2026-11-28. The pairing code is the examples' own, and a SHA-256
here is the hash of no real file.
