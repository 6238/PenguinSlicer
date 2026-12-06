# After first use: the printer connector's retrying

The unit CONNECTOR of the fixes after the first use of the panel in Onshape on Sun
2026-12-06: the retry policy of
[the design of that day](../../../specs/2026-12-06-phase-4-after-first-use-design.md)
("Retrying: one policy") brought to everything in printer delivery that tries a failed
request again. Built on the branch `afu/connector` from `phase-4/after-first-use`. The input
was [the retry audit](retry-audit.md), section "Printer delivery".

## What was built

- **One module of figures,** `delivery/connector/penguin_delivery_connector/retrying.py`:
  `FIRST_WAIT_S` 1 s, `RATIO` the square root of two (1.414), `CEILING_S` 60 s, `SPREAD`
  a tenth either way, `MOST_ATTEMPTS_A_MINUTE` 12, with `next_wait(wait)` and
  `spread(wait, draw)`. It replaces `BACKOFF_START`, `BACKOFF_CAP` and `JITTER`, which
  were held twice (in `run_loop.py` and in `telemetry.py`) and are gone.
- **Every retry of the connector waits by it:** the run loop's requests of the relay (the
  sync, held or not, the pairing offer, progress), a queued acknowledgement, telemetry's
  requests, the download of a sliced file, the upload to the printer and the start gate.
  The first four never end, as before; the download (three answered failures, or ten
  minutes with no answer), the upload (three attempts) and the start gate (ten minutes with
  no answer) keep their ends.
- **`run --retry-seconds`** still replaces the first wait of the run loop's retries, now
  1 s by default; the ratio and the ceiling stay. The joined suite's 0.05 s keeps working.
- **Tests,** written before the code and seen failing: the new module's test at collection,
  before the module existed; and every rewritten test of the loops' waits (24 of them)
  against the connector's code as it stood, the new module put beside it:
  `test_connector_retrying.py` (the sequence 1, 1.414, 2, 2.83, 4, 5.66, 8, 11.3, 16,
  22.6, 32, 45.3, 60, 60 to three figures; the spread at 0, 0.5 and 1 and outside; at most
  12 attempts in any 60 s whatever the draws); the sync's waits to the ceiling and on, a
  failed offer kept at six seconds, `--retry-seconds` (`test_connector_run_loop.py`); the
  acknowledgement's, the download's, the upload's and the start gate's waits
  (`test_connector_job_flow.py`); telemetry's first two waits
  (`test_connector_telemetry.py`); and the relay's limits below
  (`delivery/tests/test_retrying_within_the_relays_limits.py`). Two scenario tests whose
  premise was a fault outlasting a stretch of the old waits were given more faults so the
  premise holds: `test_link_faults.py` (five download timeouts, so the fetch still waits
  at 8 s) and `test_start_decided.py` (seven start-gate timeouts, so the asks span the
  printer's report going stale at 15 s).
- **Documents:** printer delivery's guide (a section "Retrying" in plain words, the table of
  limits, telemetry's limits), its details (a section "Retrying" with the figures, every
  retry with its end, the printer's connection, the relay's limits and the required tests;
  every other mention of the old waits), and [the connector and the relay](../../../../contracts/connector-relay.md)
  (a paragraph "The connector's wait after a failure" under "Every request").

## Decisions the spec left open

- **The ratio is the square root of two, not 1.414 exactly.** The sequence the task asked
  the test to hold (5.66, 8, 11.3, 22.6, 45.3) is the square root of two's; 1.414 itself
  gives 5.65, 7.99, 45.2. Both are "1.414" to four figures. Other languages' constants may
  hold 1.414; the waits differ by under 0.2 % at the ceiling's edge.
- **The spread is symmetric:** a draw of 0 shortens a wait by a tenth, 0.5 leaves it, 1
  lengthens it by a tenth. Before, the draw only shortened, by up to a quarter. Tests that
  give the draw 0 now see the shortest waits (0.9 s first); the tests of the sequence give
  0.5.
- **Telemetry's ten seconds are a rhythm, not a floor.** `EVERY_S` (10 s) still spaces
  requests the relay answered (accepted or refused); a failed request is retried from 1 s,
  where before it waited at least 10 s. That is what the task's "first wait of 1 s" for
  telemetry needs, and the relay's limit still holds (below).
- **A retry's wait never brings forward a rhythm of its own.** A failed pairing offer is
  made again no sooner than its six seconds (`EXCHANGE_INTERVAL`), which keeps an unpaired
  connector inside the relay's ten offers a minute from one address; a failed sync to a
  relay that does not hold waits for its five seconds (`SYNC_INTERVAL`) too. Both were so
  before; a test now holds the offer's.
- **Telemetry's first wait is not a setting.** `--retry-seconds` reaches only the run
  loop's retries, as before; telemetry's waits were never a setting, and at 1 s first no
  joined test waits on them long.
- **No explicit cap of 12 attempts a minute in the code.** The sequence keeps one failing
  request to ten in any minute with the shortest draws, which the module's test holds; a
  counter would add a second rule that can never bite.

## The relay's limits with a connector retrying from 1 s

The relay counts by fixed windows of a minute, laxer than any 60 s, so a count over every
60 s is the stricter one. With every draw at its lowest (the shortest waits: 0.9, 1.27,
1.8, 2.55, 3.6, 5.09, 7.2, 10.2, 14.4, 20.4, 28.8, 40.7, then 54 s), one request that keeps
failing is attempted at 0, 0.9, 2.17, 3.97, 6.52, 10.1, 15.2, 22.4, 32.6, 47.0 and 67.4 s:
ten in the first minute, at most two in any minute at the ceiling.

| The relay's count (`RelaySettings`) | What retries into it | Most in any 60 s |
|---|---|---|
| 120 syncs a minute | The sync | 10 |
| 60 of the start gate, acknowledgement and ping together | An acknowledgement and the start gate failing at once | 20 |
| 30 downloads a minute from one address | The download | 10 |
| 10 offers a minute from one address | The pairing offer, never sooner than 6 s | 10 |
| 12 telemetry requests a minute of one connector | Telemetry, every 10 s while answered, then retried from 1 s | 11 |

Telemetry is the closest: a request accepted, then failures, gives 11 (0, then 10, 10.9,
12.2, … 56.99 within [0, 60)). The test runs the real `Telemetry` with every draw at its
lowest, with 0 to 7 accepted requests before the failures, and feeds the times to the
relay's own `RateLimiter` with its `Limit(12, 60)`: none is refused, and the most in any
60 s is 11 (10 with none accepted first). An answered failure (a `503`) counts toward the
relay's figure as an attempt would; one that never reached it counts toward nothing.

## The printer's connection

Left as it is, the printer library's own: `bambulabs_api` runs paho-mqtt 2.2.0's
`loop_start`, whose reconnect waits start at 1 s (`_reconnect_min_delay`) and double to 120 s
(`_reconnect_max_delay`), the library's defaults, unset by the connector, with no spread and
no end. Read in the installed paho-mqtt source (`paho/mqtt/client.py`, lines 804-805 and
1523-1533), not seen at a printer.

## What is believed of Onshape

Nothing: this unit touches no reading of Onshape and calls nothing outside the container.
The readings of Onshape live in the front server's tables (`front/src/penguin_front/pick_reading.py`,
`picks.py`), the fake's answers in `contracts/examples/onshape-interface/` and the messages in
`onshape/src/onshape-panel.js`, all another unit's.

## Suites run

- `make -C delivery test`: 3101 passed, 147 deselected, 2846 subtests, in about 26 s.
- `make -C delivery test-sim`: 130 passed. `make -C delivery test-together`: 5 passed.
  `make -C delivery test-properties`: 4 passed. `make -C delivery test-uv`: 8 passed.
- The contracts' five check scripts: each ok.

## Not done

- The joined suite (`make -C together test`) was not run: it builds the wizard, which the
  other units change at the same time, and the connector's only change it sees is shorter
  waits after a failure, with `--retry-seconds` as before.
- Corrections elsewhere, for their owners: [the retry audit](retry-audit.md)'s table
  "Printer delivery" describes the waits as built before this change (5, 10, 20, 40, 60 s,
  shortened by up to a quarter; telemetry never under 10 s); it is a dated record and was
  left as it is. The plan's standing requirement "Retrying" is not this unit's.
