# Printer delivery

This is the builder's document, for someone building or changing printer delivery: it
holds the code-level names (routes, settings, error codes, constants, tests) a builder
needs. The guide beside it, [README.md](README.md), is what the owner reads and decides
from. Where the two differ, the guide is right and this file is to be corrected. Every
name and shape that passes between components is fixed by [the contracts](../contracts/README.md),
above all [the wizard's requests and the front server's answers](../contracts/wizard-front-server.md#the-printer-from-phase-5);
where this file and a contract differ on a name or a shape, the contract is right.
Everything outside the section [To be built](#to-be-built) is true of the code as built;
when an item of "To be built" is built, its text moves into the body and the guide is
updated to match.

Printer delivery takes a sliced file (`.gcode.3mf`) and gets it printed on a Bambu Lab printer, reporting how the print goes. It has two halves:

- **The relay** runs on the server, as the contract's `Relay`. It holds each printer's
  delivery jobs and last status in memory, with what must outlast a restart
  in the records of a store its caller supplies; it pairs printer connectors with Onshape
  groups, adds and removes printers, and answers the caller's calls.
- **The connector** (the printer connector) runs on **the connector's computer** (the
  computer the connector runs on, on the same network as its printers). It serves up to ten
  printers, each added on the page. It connects outward to the relay, downloads the sliced
  file, uploads it to the printer and starts it. It opens no port. It is a plain Python
  program for Windows, macOS or Linux; it was first run on Windows on Sat 2026-12-05.

The **caller** is the application that runs the relay and asks it to deliver sliced files
(in PenguinSlicer, the front server, from phase 5 of
[the plan](../docs/plans/penguin-slicer-plan.md)): it signs its users in, names the asking
user and their current group on each call, supplies the store and the sliced files, and
writes the relay's log lines ([the relay and its caller](../contracts/relay-caller.md)).
Printer delivery knows nothing of slicing or of how the caller signs anyone in. The front
server runs the relay in its own process; printer delivery's own tests, the together run
and [Try it on one machine](#try-it-on-one-machine) run it behind the stand-in caller
(`together/caller.py`).

The two faults the first hardware test found are fixed (see
[The two faults of the first hardware test](#the-two-faults-of-the-first-hardware-test)).

## Where it stands

The phases named here are those of [the plan](../docs/plans/penguin-slicer-plan.md).

**Built and tested** (on `main` after pull request 5): the relay and the connector, their
pairing, delivery jobs with progress reports through the whole delivery and the print,
cancellation up to the start command, the rules for deciding a start, the hold after a
start command, restarts of either half, the log lines, and `make upgrade-printer-library`
with the upstream check. They are tested by the fast suite, by the property tests' random
sequences of faults on both links, and against the simulated printer over real sockets.
Since phase 5's first item, no test of any suite sleeps or waits a number of seconds, and
a check fails any test that sleeps or reads one of `time`'s wall clocks (by its full name
or by a name a test file imported from `time`), and any read of the
time of day in the source outside two stamps for people; timed waits on an event or a
socket are outside the check
([No test waits on the wall clock](#no-test-waits-on-the-wall-clock)).
Since phase 5's items 2 and 3, the relay is also the contract's `Relay`, with its records
in a store its caller supplies and a call for each of the page's printer requests
([The contract's Relay](#the-contracts-relay)), which the front server's command runs
(the front server's item 10, joined in batches printer-join-1 and printer-join-2, against
the simulated printer only). Try it on one machine, the together run and a whole delivery
against the simulated printer in printer delivery's own suites run it behind the stand-in
caller (`together/caller.py`), and the shop of faults (`tests/link_faults.py`) drives it
through `service_fakes.Bench`. It is the only relay.
Since items 4 to 6, pairing and sending are built on both halves: the connector
keeps a connector id for good, offers a pairing code used once and
renewed every fifteen minutes, kept in its own file until the token is collected, says
on its screen when it has been removed, and reconnects after any time off with its saved
token ([Printer connectors, printers and sending](#printer-connectors-printers-and-sending)).
Since stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
(units 2A, 2R, 2V, 2M, 2C, 2N and 2J1, built Thu 2026-12-17 and joined in printer delivery's
suite, shipped Sat 2026-12-19): several printers, an Onshape group pairing up to 20 printer
connectors and each serving up to 10 printers, added, renamed and removed from the page
across restarts and a deploy's overlap, with two records in place of the paired-printer
record and the upgrade from it
([Printer connectors, printers and sending](#printer-connectors-printers-and-sending));
a printer's three values passing through the relay's memory only
([The three values](#the-three-values)); the day's ceiling on printer messages per printer
([Printer messages](#printer-messages)); other Bambu Lab models, by a family table with
each cell marked, a standing for each model and the refusals at Send
([Other Bambu Lab models](#other-bambu-lab-models)); and one reading of the printer's
report for every model on the connector's side
([One reading for every model](#one-reading-for-every-model)). A printer connector as
released keeps its token and its printer but must be restarted
([A printer connector as released, meeting this relay](#a-printer-connector-as-released-meeting-this-relay)).
Every family's cell but the H2S's is believed.
Since items 7 to 10, the contract's `Relay` holds an idle connector's sync for up to 55 s and
answers it the moment a delivery job arrives; the connector, with a relay that holds, syncs
each second while it takes a delivery job, every 10 s while the printer prints, keeps one
held sync out while it is idle, and waits up to 10 s at random after a deploy; a print
goes stale past 40 s; and the time a connector went silent is written once to the
printer connector record and cleared at its next sync
([The rhythms, the sliced file and the printer's status in phase 5](#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5)).
Since items 11 to 14, a connector whose token was signed with the relay's previous secret key
is handed a new one at its sync and saves it; the limits are counted for each user and
each connector, an offer for its address before the whole relay; a stop and a restart of the
front server before any request of a delivery job leaves the print whole, tested at each,
and a fetch waits up to ten minutes for a relay that does not answer; every connector line
carries the connector's code id and build time (once its version, until Sat 2026-12-05),
and no connector is refused for them; every error a user is shown is logged with the user's name and every
exception with its stack trace, and a guard fails any test whose relay hands its log a
line holding a secret
([Keys, limits, stopping and the log in phase 5](#keys-limits-stopping-and-the-log-in-phase-5)).
Since items 15 and 16, each connector reports what happens to it (its start and stop, each
attempt to reach its printer, each stage of a delivery job, the relay out of reach, its
computer asleep or late, every error and exception) to the relay, which proves each report
by the connector's token, keeps it within its limits and writes it in the log as the connector's;
and no sentence, name or line of printer delivery says "student", "mentor" or "team"
([Connector telemetry and the words in phase 5](#connector-telemetry-and-the-words-in-phase-5)).
Since [the Sentry plan](../docs/plans/2026-12-16-sentry-plan.md) (unit R, built
Wed 2026-12-16), the relay's lines and object carry what the front server's Sentry sender
reads: `error_kind` beside every code of the error report's, the exception's fields on every
line written from an exception, `delivery_progress` lines, the line
`printer_messages_near_ceiling`, `values_in_hand()` and `last_tick_at`. The relay itself
loads no Sentry library and talks to no outside service: the front server sends for it, and
for the connector, which sends nothing to Sentry either
([What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads)).
Nothing has been sent to real Sentry yet.

**Not done:**

- **Never run against the real printer by this code.** Every status sequence the
  simulated printer plays is invented from the one status document the first hardware
  test saved, at 0 percent. The timed rule after a start command rests on two limits that
  only the H2S can settle ([Two limits that wait for the real printer](#two-limits-that-wait-for-the-real-printer)),
  and everything in
  [Before trusting it at the H2S](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)
  is unconfirmed.
- **Run on Windows once**, at the first prints on Sat 2026-12-05; the tests fake each
  platform-dependent choice, the run lock's among them.
- **Never run with two printers at once** at real printers, nor sent to any model but the
  H2S: every other model's standing and family facts are believed
  ([Other Bambu Lab models](#other-bambu-lab-models)).
- **Connector telemetry has never been sent from another machine** nor heard a real
  printer's connection: its tests play the printer library's callbacks on a fake, and the
  joined suite's real connector sends its reports through the real front server on the same
  machine, about the simulated printer
  (`together/tests/test_printer.py::test_the_connectors_story_of_a_print_reaches_the_log_folder_with_no_secret`).
- **Never reached from another machine.** Nothing is hosted yet, so no held wait has
  passed through Cloudflare and Railway.
- Not handled, by design: stopping a print that is already running (it is stopped at the
  printer) and checking the printer's certificate (the connector accepts any).

**What the phases still need from it.** Phases 1 to 4 need nothing from it. Phase 5 (the
real printer) needs the session at the H2S and a relay the connector can reach from the
connector's computer: the front server hosted (phase 3), or started by hand with `--host` on
another computer of the printer's network, which has not been tried (the stand-in caller
binds 127.0.0.1 only, see
[What a print started by the connector needs](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)).
What the wizard's Send step and
printer-status icon need (who sent the print going on, the end time of the last print, and
a way for a page that has lost its state to find its user's delivery job, listed in the
mockup's [DECISIONS.md](../docs/mockups/print-wizard/DECISIONS.md)) the contract's `Relay`
gives.

## The items of phase 5

Phase 5 was built item by item, in the order of [By phase](#by-phase); every item but
the session at the H2S is built, and its text is in the body of this file, true of the
code as built. What is left is in [To be built](#to-be-built). This section gives the
rules for the names of the phase, how its open items are built, the terms this file uses,
and where each item's text now is.

**Names.** A name fixed by a contract is written here without a mark and is not the
builder's to change. Two contracts fix printer delivery's names from phase 5:
[the page's printer requests](../contracts/wizard-front-server.md#the-printer-from-phase-5)
(the front server's requests under `/api/printer`, the printer object, the delivery job
object, a delivery job's progress report with its stages (nine then, ten with `preparing`
since Sat 2026-12-05) and their labels, and every
error code a page meets, among them the new `delivery.pairing_code_unknown`,
`delivery.already_paired` and `delivery.unpair_while_printing`), and
[the relay and its caller](../contracts/relay-caller.md) (the `Relay` and its calls, what the
front server supplies, the printer connector record, the printer record and the delivery job's record with their
field names and format numbers, the components `relay` and `connector` of the log lines, and
that every path under `/printer/` is the relay's). A name marked *proposed* (a setting, a
constant, an error code no contract names, a test) is this file's suggestion, which the
builder settles while building. The connector's own requests to the relay under `/printer/`,
the offer of a pairing code and connector telemetry's request among them, and the relay's
answers, are fixed by [the connector and the relay](../contracts/connector-relay.md), since
the two halves deploy at different moments; this file holds the rules each half follows
around them.

**The open items.** Every item of the guide's
[What is undecided or unmeasured](README.md#what-is-undecided-or-unmeasured) that bears on
phase 5 is built on its recommendation until the owner rules, as the contracts fix it; each
line below that names one says **Built meanwhile:** and what is built. The items that wait
for a measurement are built on the guide's present figures, each a setting, so that the measurement
changes a value and not the code.

**Tests.** The tests listed under each "*Tests:*" are derived from the guide; the guide
itself requires a test that reaches every refusal, limit and deadline
and one that produces every error report on purpose
([How it is tested](README.md#how-it-is-tested)). Every test follows the standing rule: it
never sleeps and never waits a number of seconds; time passes through a fake clock the
test moves, a test waits on an event and never on a duration, and events over a network
are put in an exact order by fakes. Every failure a caller can see is an
[error report](../contracts/error-report.md) with a test that produces it on purpose.

A line beginning **Built meanwhile:** names a question the guide leaves undecided or
unmeasured, with a link to the item in the guide, and says what is built until it is
settled there.

**Terms used here.** An **Onshape group** (`group` in the code's names, and "group" for
short in this file's sections of phase 5) is the users who share one configuration and its printers (one Onshape company or
classroom, or one user alone); a user's **current group** is the Onshape group the user
works in now. The **front server** is
everything behind PenguinSlicer's address and, from phase 5, runs the relay; it is the
relay's caller ([its guide](../front/README.md)). The **wizard** is the code in the
browser. The **state bucket** is the object store that holds what must outlast a restart
of the front server; on one machine a folder stands in for it. The **user key** is the
signed-in user's Onshape id. A **printer connector record** is one small document for each
printer connector of an Onshape group in the state bucket, holding its name, who paired it
and when, which of the relay's secret keys signed the token the
connector is known to use (`token_key`: set at the collection, and moved to the current key
at the connector's first request with a token under it, not when the token is issued:
[Replacing the relay's secret key](#replacing-the-relays-secret-key)), the time of the
connector's last sync written when the connector goes
offline, and, until the connector has its token, a hash of the pairing code. A **printer
record** is one for each printer, holding its name, its printer connector, its state, its
model, its list of nozzles and the fields of its history (its last ending, its print stop,
its time of loss) ([The two records](#the-two-records)). The **paired-printer record** is the
one record of an Onshape group's one printer that the records replace; the relay reads it
only to upgrade it ([The upgrade of the paired-printer record](#the-upgrade-of-the-paired-printer-record)).
A **connector id** is a random id a connector makes for itself, and keeps; it names the
connector in its token, in its record and in the relay's memory. A **printer id** names a
printer in its record, in the connector's settings file and on the wire. **A printer's
name** is the one a user typed when adding it; **a printer connector's name** the one typed
when pairing it. A **send** is the request by which
a user's page asks for a sliced file to be printed; it creates a delivery job. A **sync**
is the request a connector posts to the relay with the printer's status and its delivery
job's progress; the answer tells the connector what to do. The **held wait** is the time, up
to 55 seconds, for which the relay holds back its answer to an idle connector's sync. A
**progress stream** is the server-sent event connection on which a page follows a
delivery job.

### By phase

**Phase 2** (one machine, no printer) builds nothing of printer delivery. The wizard's Send
step exists from phase 2 with the download of the sliced file as its one button
([the guide](README.md#printer-delivery)); the download is the front server's
[`GET /api/slices/<slice>/file`](../contracts/wizard-front-server.md#get-apislicesslicefile),
not printer delivery's. The front server of phase 2 neither runs nor imports the relay,
and no `/api/printer` request exists before phase 5. Nothing under `delivery/` changes in
phase 2, except that its suites go on passing.

**Phases 3 and 4** build nothing of printer delivery either. One measurement of phase 3
bears on it: whether progress streams pass through Cloudflare and Railway unheld
(**Built meanwhile:** streams, with asking every two seconds counted apart from the status
requests; [Progress streams through Cloudflare and Railway](README.md#progress-streams-through-cloudflare-and-railway)).

**Phase 5** (the real printer) is built in this order. Each later item is built on the
fakes of the first. Printer delivery's relay is built against
[the relay and its caller](../contracts/relay-caller.md) with a stand-in caller of its own,
and the front server against the same contract with a stand-in relay; the two are joined
in the front server's item 10 (records printer-join-1-real-relay and
printer-join-2-wizard-browser), against the simulated printer only.

1. **Built:** the six tests that waited on the real clock, rewritten on fakes, with the
   check that fails any test that sleeps on or reads the wall clock (with the limits that
   section names); its text is in the
   body, under [Tests](#tests) ([No test waits on the wall clock](#no-test-waits-on-the-wall-clock),
   [The fakes for threads and the network](#the-fakes-for-threads-and-the-network)), and in
   [the guide](README.md#no-test-waits-on-the-wall-clock).
2. **Built:** the relay as the contract's `Relay`, with the store, the sliced files, the
   clock, the log and the secret keys its caller supplies, `connector_app` serving every path
   under `/printer/`, `start`, `stop` and `tick`, and the delivery job's record in the
   store; its text is in the body, under [The contract's Relay](#the-contracts-relay)
   ([The records of delivery jobs](#the-records-of-delivery-jobs)), and in
   [the guide](README.md#records-in-a-store-the-front-server-supplies).
3. **Built:** the calls for the page's requests, each answering the bodies of the page's
   contract, checked against its example files; its text is in the body, under
   [The front server's requests](#the-front-servers-requests). What of items 4 to 14 they
   needed is built with them, the relay's side only;
   [What the contract's Relay leaves to the later items](#what-the-contracts-relay-leaves-to-the-later-items)
   says what of each is left.
4. **Built:** pairing with a code used once and the connector id, on both halves, made a
   pairing of a printer connector by stage 2; its text is in the body, under
   [Pairing](#pairing) ([the guide](README.md#how-a-group-and-a-connector-are-paired)).
5. **Built:** sending, and the connector refused after a removal, with the
   connector's own words; its text is in the body, under [Sending](#sending) and
   [Removing a printer connector](#removing-a-printer-connector)
   ([the guide](README.md#when-a-send-is-accepted);
   [`POST /api/printer/deliveries`](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send)).
6. **Built:** a connector that was off reconnecting with no pairing again; its text is in the
   body, under [A connector that was off](#a-connector-that-was-off)
   ([the guide](README.md#a-connector-that-was-switched-off)).
7. **Built:** the held wait and the rhythms; the printer not yet heard from; the random
   wait after a restart, on both halves; its text is in the body, under
   [How often a connector talks to the relay](#how-often-a-connector-talks-to-the-relay)
   ([the guide](README.md#the-rhythms)).
8. **Built:** the sliced file read from the store; its text is in the body, under
   [The sliced file](#the-sliced-file) ([the guide](README.md#the-sliced-file)).
9. **Built:** Stop following (from the sender only; from any user of the group since PR-10), and what the printer's status and the
   user's own work carry; its text is in the body, under
   [What the wizard needs](#what-the-wizard-needs)
   ([the guide](README.md#stop-following);
   [`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status),
   [`GET /api/printer/mine`](../contracts/wizard-front-server.md#get-apiprintermine)).
10. **Built:** how long a printer has been silent; its text is in the body, under
    [How long a printer has been silent](#how-long-a-printer-has-been-silent)
    ([the guide](README.md#how-long-a-printer-has-been-silent)).
11. **Built:** two secret keys, and replacing the relay's secret key, on both halves; its
    text is in the body, under [Replacing the relay's secret key](#replacing-the-relays-secret-key)
    ([the guide](README.md#replacing-the-relays-secret-key)).
12. **Built:** limits counted for each user and each connector; its text is in the body,
    under [Limits on the rate of requests](#limits-on-the-rate-of-requests)
    ([the guide](README.md#limits-on-the-rate-of-requests)).
13. **Built:** stopping for a deploy, tested at every request of a delivery job, and
    connector versions; its text is in the body, under [Stopping](#stopping)
    ([the guide](README.md#when-the-connector-the-relay-or-the-printer-goes-away)).
14. **Built:** the log lines in the whole service's form, handed to the caller's `log`, with
    no secret in any line of any test; its text is in the body, under [The log](#the-log)
    ([the guide](README.md#the-log-and-connector-telemetry)).
15. **Built:** connector telemetry, on both halves; its text is in the body, under
    [Connector telemetry](#connector-telemetry) ([the guide](README.md#connector-telemetry)).
16. **Built:** the words of printer delivery's sentences, the connector's screen and its names,
    without "student", "mentor" or "team"; its text is in the body, under
    [The words](#the-words).
17. **Not done:** the session at the H2S, and real sequences in place of invented
    scenarios; it is in [To be built](#to-be-built). Everything before it is built and
    tested against the simulated printer only. What the printer really sends now reaches
    the front server's log folder whole, from any running connector
    ([Printer messages](#printer-messages)), so the session is the owner's checklist of
    cases to make at the printer,
    [The session at the H2S](../docs/guides/session-at-the-h2s.md), which supersedes the
    written walk of before.

### The relay inside the front server

The front server runs the relay in its own process, with pairing, the syncs and the held
wait, the records of delivery jobs in the state bucket, replacing the relay's secret key,
and connector telemetry ([the plan](../docs/plans/penguin-slicer-plan.md)). The front server
spends one thread on every idle connector; set to 100 threads, it has room for about fifty
idle connectors beside users' requests and progress streams
([the front server](../front/README.md)). The held wait is plain HTTP and keeps nothing on
the connection, so a small asynchronous server can later take over that one request; that
is decided when the number of connectors calls for it. The connector's routes and the bodies of
its requests are fixed by [the connector and the relay](../contracts/connector-relay.md): the
connector routes of the code as built, under `/printer/connector/` and `/printer/download/`,
are kept, with fields added and none removed, so that an installed connector keeps working;
connector telemetry added one, `POST /printer/connector/telemetry`
([Connector telemetry](#connector-telemetry)). The front server
hands every path under `/printer/` to `connector_app` unchanged
([the contract](../contracts/relay-caller.md#the-connectors-requests)), so a new connector route
needs nothing of the front server.

**Built meanwhile:** [Capacity](README.md#capacity): 100 threads and the figure of about
fifty idle connectors, unmeasured; the front server's memory with fifty held syncs is measured
on the hosted front server before the figure is relied on.

#### Already built, kept as they are

Every progress stream sends a comment line at least every fifteen seconds while it has
nothing to report, and one that connects late gets the latest progress report at once:
the caller's stream sends the comment lines (the stand-in caller's `HEARTBEAT_S`), and
`Relay.subscribe` hands it the latest report at once (`Subscription.first`);
[the architecture](../docs/architecture.md#progress-streams)
and [the contract](../contracts/wizard-front-server.md#progress-streams) own the rule.
Progress streams are kept for following a print; the front server limits a user to four,
slices and prints together. **Built meanwhile:**
[Progress streams through Cloudflare and Railway](README.md#progress-streams-through-cloudflare-and-railway):
streams, and asking `GET /api/printer/deliveries/<delivery>` every two seconds counted apart
from the status requests, should the hosts hold events back. The connector opens no port and only calls out to the relay, so nothing on the internet can call
the computer running the printer connector ([the architecture](../docs/architecture.md)). An
installed connector, which may be much older than the relay, keeps working: a change to the
relay may add to what it sends a connector, and may not remove or change what an installed
connector relies on ([the architecture](../docs/architecture.md)).

#### To confirm

Whether Cloudflare's protection against automated clients ever challenges a connector's
requests is not checked (the connector already names a challenge when it meets one,
`ChallengeDetected` in `relay_client.py`). The connector as built fetches a sliced file again
when the connection drops mid-way, up to three attempts (see
[The sliced file](#the-sliced-file)).

Each of these waits for a measurement, in the guide. What is built until it is made is
the guide's present figures and rules, each figure a setting, and the measurement changes the value
("Built meanwhile" below):

- **Built meanwhile:** [Whether Cloudflare challenges a connector](README.md#whether-cloudflare-challenges-a-connector):
  no exception at Cloudflare; the connector names a challenge (`ChallengeDetected`) and reports
  it as `relay_unreachable` with `last_reason` `challenge`. Checked with a connector on another
  machine once the front server is hosted.
- **Built meanwhile:** [The two timed limits on a start](README.md#the-two-timed-limits-on-a-start)
  and [Every timing that concerns the printer](README.md#every-timing-that-concerns-the-printer):
  the timed rule and [the settings](#the-settings) of the start as built. Telemetry's
  `first_status_after_start` gathers the timing from every printer.
- **Built meanwhile:** [The printer's required mode](README.md#the-printers-required-mode):
  the requirement (LAN Only Mode and Developer Mode), said by the page's Add a printer and
  [the documentation page on printer models](../docs/user/pages/printer-models.md), the addition's result
  `not_accepting`, and `delivery.start_refused_unverified` and
  `delivery.signed_commands_possible` ([Other Bambu Lab models](#other-bambu-lab-models)).
- **Built meanwhile:** [Windows](README.md#windows): the connector as built, its choices for
  each platform faked in the tests; telemetry's `connector_started` reports the system and its
  version from the first connector on Windows.
- **Built meanwhile:** [Capacity](README.md#capacity): 100 threads; three attempts at the
  fetch and at the upload and the 15 minutes to the start gate
  (`JOB_HANDED_OUT_TIMEOUT_SECONDS`), until the front server's memory with fifty held syncs
  and the times of the fetch and the upload of a 14 MB and a 50 MB sliced file on a real link
  and a real H2S are measured; telemetry's `fetch_done` and `upload_done` carry those times.

The session at the H2S, or the hosted front server, settles them
([What only the session at the H2S can settle](README.md#what-only-the-session-at-the-h2s-can-settle)).

## To be built

Everything in this section is not code yet.

- **Item 17, the session at the H2S**, and real sequences in place of invented scenarios
  ([the guide](README.md#what-only-the-session-at-the-h2s-can-settle)); its checklist is
  [Before trusting it at the H2S](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).
  Not buildable by an agent: it needs the owner, the H2S and the connector's computer
  together, and a relay the connector reaches from the connector's computer. The owner makes
  the cases of the list "After PR-3 is deployed"
  ([Only the owner, at the H2S](../docs/plans/2026-12-04-printer-after-first-prints-plan.md#only-the-owner-at-the-h2s))
  with a connector running, and an agent reads them from the log folder
  ([Supportable from the server](#supportable-from-the-server)).
- **What waits for the hosted front server** (phase 3): a connector reaching the relay from
  another machine; the held wait and progress streams through Cloudflare and Railway;
  [Whether Cloudflare challenges a connector](README.md#whether-cloudflare-challenges-a-connector);
  the client's address as Railway's edge reports it, for which offers and telemetry without a
  token are counted (on one machine the connection's own; Cloudflare's header is never read); and the front server's memory
  with fifty held syncs ([Capacity](README.md#capacity)). Each is a measurement or the
  front server's work; nothing of printer delivery's code is known to need changing for it.
- **Printer delivery after the first prints at the H2S**:
  [the design](../docs/specs/2026-12-03-printer-after-first-prints-design.md) and
  [its implementation plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md).
  PR-1 (the rename to the printer connector), PR-2 (the contracts, the words a user
  reads and a stage's label) and PR-3 (printer messages in telemetry, with the raised
  limits and the day's ceiling, the relay saying at each sync whether to send them, the
  connector's abilities, the connector's log file, the tool that reads the printer
  messages in a log folder, and no `record` command; its text is in the body, under
  [Printer messages](#printer-messages), [Running the connector](#running-the-connector),
  [Supportable from the server](#supportable-from-the-server) and
  [Stopping](#stopping)) are built, and so are PR-4 to PR-7: `connector.py` served by the
  front server with the connector's code fetched at each start, any address with no
  redirect followed, the relay taking plain HTTP, an offer every six seconds
  ([Running the connector](#running-the-connector)); the connection check
  ([The connection check](#the-connection-check)); the connector's screen
  ([The connector's screen and its log file](#the-connectors-screen-and-its-log-file)); and
  from the log to a test ([Supportable from the server](#supportable-from-the-server),
  [The simulated printer](#the-simulated-printer)). PR-8 to PR-11 are built too: the
  printers' fault tables taken from Orca and their lookup ([Upstream](#upstream)); the
  connector passing on the printer's report and reading only its main state, and the
  relay's reading of it, with only this print's figures and the wait for a person
  ([What the printer's report means](#what-the-printers-report-means),
  [The relay's reading of the printer's report](#the-relays-reading-of-the-printers-report));
  a delivery job being its group's, and how a print ended
  ([How a print ended](#how-a-print-ended)); and the print stop
  ([The print stop](#the-print-stop)). PR-12 to PR-15 are built too: printed files
  removed from the printer
  ([the relay's half](#printed-files-removed-from-the-printer-the-relays-half),
  [the connector's half](#printed-files-removed-from-the-printer-the-connectors-half));
  the nozzle and the filament sources in the printer's status, what the plate needs, a
  send refused for the nozzle, and choosing the filament source and starting from it
  ([the relay's reading](#the-nozzle-and-the-filament-sources-the-relays-reading),
  [the relay's half](#what-the-plate-needs-and-the-filament-source-the-relays-half),
  [the connector's half](#starting-from-the-chosen-filament-source-the-connectors-half));
  and the closing, with the owner's checklist at the H2S
  ([the session at the H2S](../docs/guides/session-at-the-h2s.md)). Every reading of the
  printer's messages they rest on is *believed*: the log of the copy the owner's connector
  talks to held no printer message when they were built
  ([the record of what the H2S sends](../docs/orchestration/printer/h2s-messages.md)); the
  owner's calibration run at the H2S turns each into seen, in data, not code. Nothing of
  the design is left under "To be built" in the contracts.

  A printer that cannot be connected to
  ([the design of Mon 2026-12-07](../docs/specs/2026-12-07-printer-unreachable-design.md),
  [its build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md)) is built too:
  [the relay's half](#a-printer-that-cannot-be-connected-to-the-relays-half) and
  [the connector's half](#a-printer-that-cannot-be-connected-to-the-connectors-half), joined
  in the fast suite; every reading of a system's tools, of the printer's certificate and of
  its model answer is believed until the session at the H2S and a calibration run on each
  system.

  The last print's ending and the printer's state
  ([the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md),
  [its build plan](../docs/plans/2026-12-08-last-print-ending-plan.md)) is built too, the
  relay's part ([The last print's ending and the printer notice](#the-last-prints-ending-and-the-printer-notice)),
  against fakes and four scenarios of the simulated printer, and joined with the real front
  server, connector and page against the simulated printer. `stopped_then_idle` and `idle_prompt` are
  written by hand from the design's values, to be cut from the hosted log at its next reading
  ([Supportable from the server](#supportable-from-the-server)); a print that fails by
  itself, and whether its health report outlasts it, are still unseen.

  The joined test of a connector of the previous version, with its `PreviousConnector`,
  was retired with the rename, since the names on the wire changed with no old form kept.
  The printer connector as released is run against the relay by
  `tests/test_previous_connector.py`
  ([A printer connector as released, meeting this relay](#a-printer-connector-as-released-meeting-this-relay)).
- **Left of stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)**,
  whose items are otherwise in the body: the fault tables of the X1, P1 and A1 families
  ([the backlog entry](../docs/plans/penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1));
  the link "How to check" beside the step about LAN Only Mode and Developer Mode on the print
  card of a failed upload or a start the printer did not show (the step itself is in the
  remedies of `delivery.upload_failed` and `delivery.start_timeout`, the design's
  `upload_refused` and `start_not_shown`; [the backlog entry](../docs/plans/penguin-slicer-plan.md#how-to-check-on-the-print-card));
  and every believed
  reading of [Other Bambu Lab models](#other-bambu-lab-models) turned into seen by the first
  prints of each model.

## Layout

| Path | What it is |
|---|---|
| `relay/` | The relay: the `penguin-delivery-relay` project, package `penguin_delivery_relay`, and its tests |
| `connector/` | The connector: the `penguin-delivery-connector` project (its `pyproject.toml` is the one pin of its dependencies), package `penguin_delivery_connector`, the template `connector.py` the front server hands out, its tests and fixtures |
| `simulator/` | The simulated printer: an H2S played over loopback sockets, its scenarios and its suite |
| `together/` | The together run: the contract's `Relay` behind the stand-in caller, the connector and a stand-in printer in one process, on one clock (sped-up real time by hand, a fake one in its tests); `caller.py`, the stand-in caller (the front server's part for one machine); `relay_server.py`, the relay on its own behind it for [Try it on one machine](#try-it-on-one-machine) |
| `tests/` | Tests that need both halves at once, the fault-injecting link among them |
| `scripts/` | `upgrade_printer_library.py`, behind `make upgrade-printer-library`; `printer_messages.py`, behind `make printer-messages` and `make scenario-from-log` ([Supportable from the server](#supportable-from-the-server)) |
| `conftest.py` | Bounds every sleep a test injects into the connector, and fails any test that sleeps on or reads the wall clock, within the limits [No test waits on the wall clock](#no-test-waits-on-the-wall-clock) names |
| `pyproject.toml` | The uv workspace that holds both projects and the dev tools |

**Why two projects in one workspace.** The connector must install alone with only its five
pinned dependencies (`bambulabs_api`, `paho-mqtt`, `pillow`, `requests`, `tomli-w`), and must never pull in
Flask. The relay needs Flask and nothing of the connector's. So each half is its own project
with its own dependencies, and the workspace root (not a package itself) installs both
into one development environment, with pytest, Hypothesis and coverage. A test checks that
the connector imports nothing but itself, the standard library and its pins; another that
the relay state module imports no Flask.

## Running the connector

People install the Rust printer connector
([Set up a printer](../docs/user/pages/set-up-a-printer.md)). This section is for whoever maintains the
Python one, whose code the front server still serves and the suites still run.

From the checkout, for development and the suites, its commands `run`, `status` and `pair` are
`python -m penguin_delivery_connector <command> --home <folder>`, and `pair` takes the
address as `--backend <address>`; neither option is shown by `--help` or named by any
sentence, since `connector.py` gives both itself. `run` also takes its intervals as
options for the suites, which wait on no real time and give figures near zero
(`--pairing-offer-seconds`, `--tick-seconds`, `--sync-taking-seconds`,
`--sync-printing-seconds`, `--start-poll-seconds`, `--restart-jitter-seconds`,
`--retry-seconds`; [the table of intervals](#how-often-a-connector-talks-to-the-relay) has
each default; the outage's, [A printer that cannot be connected to: the connector's
half](#a-printer-that-cannot-be-connected-to-the-connectors-half); an addition's
`--serial-check-seconds` (15) and `--first-status-seconds` (20),
[Adding a printer](#adding-a-printer); and `--whole-report-seconds` (300), the gate's gap
until the printer's family is named, [One reading for every model](#one-reading-for-every-model)).
`--help` shows none of them, and every person's connector runs at the
defaults (`test_the_help_a_person_reads_shows_no_option_for_any_rhythm`).

**Any address.** An address of PenguinSlicer is `http` or `https`, a host of letters,
digits, dots and hyphens or a bracketed IPv6 literal, an optional port, and nothing else: no
path, since PenguinSlicer is served at the root of its address (`config.check_backend_url`,
which takes no option; a trailing `/` is dropped). `http://` is taken as readily as `https://`,
with no option and no warning. The settings no longer hold `dev`: a file that still does is
read without error, and the next write drops the key. Every request is made with
`allow_redirects=False`: an answer of `300` to `399` is `RelayRedirected`, a `RelayError` of its
own whose line names the method and the route (a download's as `/printer/download/<token>`)
and never the place it pointed to, so the token and a download's secret are never asked of
another host (`test_connector_relay_client.py`, `TestRedirects`).

**Started from `connector.py`.** `connector.py` calls `entry.run(address=, script=, home=,
fetched=, fetch_error=, argv=)`, the call frozen by the contract
([the connector and the relay](../contracts/connector-relay.md#the-connectors-code-as-served)).
Before anything else it imports every module of the package and `bambulabs_api`
(`entry.MODULES`, held equal to the package's files by a test), so that a `pair` or a `status`
that reinstalls the package beside a running `run` changes no code `run` goes on to use; no
module of the package imports inside a function (`test_connector_entry.py` scans their syntax
trees and finds a planted one). It sets the screen's streams to `errors="backslashreplace"`,
so a printer's name outside the console's code page is written escaped and never stops a line,
and calls `__main__.main(argv, address=, home=, commands=, fetch=)`. `pair` writes the address
the entry gives and asks for none; `run` with settings paired to another address (compared
but for a trailing `/` and case, `config.same_address`) says so, names `pair` and
exits `2` before anything is opened, so a token is never pointed at another server; `pair`
to another address keeps only the connector id. A settings folder that cannot be made or written is a sentence
("the settings folder … cannot be made or written to …. Put connector.py in a folder you can
write to, and start it from there."), never a traceback, from `pair` and from `run`.
`connector_started` carries `fetched`, `fetch_error` and `code_of`
([Connector telemetry](#connector-telemetry)).

**`connector.py`, the file a person downloads** (`connector/connector.py`, the template;
standard library only; every line of it is frozen in each copy downloaded). Its first line is
`#!/usr/bin/env -S uv run --quiet --script`; its PEP 723 block asks for Python
`>=3.11,<3.15`, one dependency, `penguin-delivery-connector @
__PENGUINSLICER_ADDRESS__/connector/penguin_delivery_connector-1.1.0-py3-none-any.whl`, and
`[tool.uv]` `required-version = ">=0.8.14"`, the only `uv` its behaviour was seen at; an older
`uv` stops with its own sentence naming the version. `ADDRESS_PLACEHOLDER` stands twice,
each time inside double quotes (the block's TOML string and `ADDRESS = "…"`), so the front
server writes the address there as it is: an address of the strict form holds no quote and
no backslash. Its one function, `main(run_child=subprocess.run,
importer=importlib.import_module, wall=time.time, out=sys.stderr)`, takes the settings
folder `printer-connector` beside the file (from `os.path.abspath(__file__)`, whatever the
working folder), runs `[$UV or "uv", "sync", "--quiet", "--script", <itself>,
"--reinstall-package", "penguin-delivery-connector"]` with `UV_HTTP_TIMEOUT=10` and
`UV_HTTP_RETRIES=1`, its output captured and nothing read from the keyboard, and then
returns `entry.run(address=, script=, home=, fetched=, fetch_error=, argv=sys.argv[1:])`.
When the fetch fails or `uv` cannot be started it writes one dated line, "Could not fetch
the printer connector's latest code; running the copy on this computer." (naming no
culprit: the fetch asks PenguinSlicer for the wheel and the package index for its pins),
keeps the last five lines of `uv`'s error, at most 2,000 characters, as `fetch_error`, and
goes on. Ctrl-C during the fetch, or while the code is loaded, ends with `130`, nothing
written and no traceback. With no copy on the computer as well, it says so in a second dated
line naming the address and the package index, prints `uv`'s lines and exits `1`. It names
no command: the command is what was typed after the file's name
(`connector/tests/test_connector_file.py`, the template filled, loaded and called with the
child process, the clock, the import and the screen injected).

**`connector.py` with the real `uv`** (`make test-uv`, marker `uv`, a target of its own
beside the fast suite as `test-sim` is, since each test starts real processes over loopback;
`connector/tests/uv/test_connector_file_with_uv.py`). They run the real `uv` for what a fake
of it cannot show: how the installed `uv` reads the file's metadata block, fetches a wheel
named by its address again at each start and keeps the script's environment between starts.
A toy package of the same name and
version (`connector/tests/uv/toy/`, one dependency `toydep==1.0`), packed by `pack_connector`
with the real template, is served with the filled template from a loopback server on a port
the system picks (with `Cache-Control: no-store`, as the front server serves it); a folder of
the test's holding `toydep`'s and `toyextra`'s wheels is `uv`'s only place to find packages
(`UV_NO_INDEX`, `UV_FIND_LINKS`), standing for the package index; `UV_CACHE_DIR` is in the
test's folder, `UV_PYTHON` the test's interpreter, `UV_PYTHON_DOWNLOADS=never`. It checks the
first fetch and run; a changed code picked up at the next start, under the same wheel name
and placeholder version, the toy's entry printing the new code id; the fallback line and the
last code with the server stopped; the fallback line and a `fetch_error` with the server
answering and the packages' folder gone; a new wheel that adds a dependency; a file asking
for `uv` `>=99` stopping with `uv`'s own sentence; `uv run connector.py` and `./connector.py`
(the second skipped on Windows); and a folder with a space inside another project, whose
`pyproject.toml` and folder are left as they were. Fri 2026-12-04 with `uv` 0.8.14 on an
aarch64 Linux machine: 8 passed in 3 to 4 s, nothing but loopback reached. Each test is under
half a second but one: with the server stopped, `uv` itself waits before its one more try
(about a second), which no setting of the connector's shortens; it is kept as the one test of
the real `uv` falling back to the copy. A later `uv` may keep a script's environment
otherwise; this target, run with whatever `uv` is installed, is the only check of it.

**The commands in each system's form** (`commands.Commands(script, platform, executable)`,
`.pair`, `.run`, `.status`, `.say(*words)`), from the file's own name as saved: on Windows
`uv run connector.py pair`, and `uv run "connector (1).py" pair` for a name of anything but
letters, digits, dots, hyphens and underscores (double quotes, which `cmd.exe` and PowerShell
both take); elsewhere `./connector.py pair` and `./'connector (1).py' pair` when the file has
its execute bit, and `uv run connector.py pair` and `uv run 'connector (1).py' pair` when it
has not, as a browser saves it. A name holding `"`, `'`, `$`, a backquote, `%` or a character
that is not printable is not printed: the command names `connector.py`, followed by "(rename
this file to connector.py first)". Every sentence that names a command takes it from here;
started by `python -m`, it is the form every system takes, `uv run connector.py pair`
(`commands.DEFAULT`). No sentence names `python -m` or `--backend`, and `--help` shows neither
`--backend`, `--home` nor `--config`, which stay for the suites. The package installs no
command of its own.

**The connector's code as one wheel** (the relay's `connector_files.py`, which the front
server calls at its start): `pack_connector(folder, run=subprocess.run)` gives
`ConnectorFiles(script_template, wheel_name, wheel, code_of, build_time)` from
`delivery/connector/`, or raises `ConnectorUnusable` naming the folder and what is wrong (no
package, no `__init__.py`, no `pyproject.toml` or one that cannot be read or names another
version than the placeholder `WHEEL_VERSION`, 1.1.0, no `connector.py`, one that is not UTF-8
or holds no `ADDRESS_PLACEHOLDER`, `__PENGUINSLICER_ADDRESS__`). The wheel,
`WHEEL_NAME` = `penguin_delivery_connector-1.1.0-py3-none-any.whl`, is written with
`zipfile`: every `.py` of the package in sorted order, `penguin_delivery_connector/_code_of.py`
(`CODE_OF = "<code id>"` and `BUILD_TIME = "<build time>"` or `BUILD_TIME = None`, written by
the packing and in no folder; one left in the folder is replaced), then
`penguin_delivery_connector-1.1.0.dist-info/` with `METADATA` (`Metadata-Version: 2.1`, the
name, the placeholder version, `Requires-Python` and one `Requires-Dist` for each pin of
`pyproject.toml`, in its order), `WHEEL` (`py3-none-any`, purelib) and `RECORD` (the SHA-256
and size of each file, last). Every entry carries the time 1980-01-01 00:00, so two packings
of one folder at one commit are the same bytes. No tests, no caches and not `connector.py`.

The connector has no version number. The **code id**, `code_of`, is the first twelve
hexadecimal digits of the SHA-256 over the package's files in sorted order, each name and
its bytes with their lengths: the template and the tests change it not. The **build time**,
`build_time_of(folder, run=)`, is the committer time in UTC (`%Y-%m-%dT%H:%M:%SZ`) of the
last commit that changed `:(glob)penguin_delivery_connector/*.py` (`git log -1 --format=%ct`),
run in the folder with a bound of 10 s (`GIT_BOUND_S`, a hang guard); it is `None` when git
cannot be started or fails, when `git rev-parse --is-shallow-repository` says anything but
`false` (no repository, or a shallow clone, whose last commit would be the clone's and not
the code's), when `git status --porcelain --untracked-files=all --ignored` lists any of
those files (the code packed is not the commit's, a file an ignore rule hides included), or when the time read is not ASCII digits. So it
changes only when the packed code does, and is the same on every machine packing that
commit, with no step by hand. A deploy that packs a folder with no git history serves no
build time, and the code id alone tells its code apart. The `1.1.0` in the wheel's name and
metadata is a placeholder, never shown or compared, fixed because every `connector.py` names
the wheel's file; a new deploy's code still reaches each connector at its next start, since
the wheel's bytes differ whenever the code does (`test-uv`). Run from the checkout, which
holds no `_code_of.py`, `CODE_OF` and `BUILD_TIME` are `None` and `connector_started` carries
no `code_of` (`relay/tests/test_relay_connector_files.py`: the build time from a real
repository made in the test's folder, a commit that changes nothing packed, a changed or
new module uncommitted, and git missing, timing out, shallow or answering what is not a
time, through a stand-in for `subprocess.run`).

The connector calls itself "the printer connector" on its screen and in its `--help`
("The printer connector (code fd9f31483dc2, built Sat 2026-12-05 14:03 PST)" at the head of
`status`, "The printer connector (code …, built …) is running for PenguinSlicer at ..." when
`run` starts), the words from `penguin_delivery_connector.code_words()`: the build time in
the computer's own time zone, its name or else its offset from UTC, "build time not known"
without one, and "code not packed, run from a checkout" without a code id. It is named after
PenguinSlicer in its `User-Agent`, `penguin_delivery_connector.user_agent()`:
`penguinslicer-connector/<code id> (built <build time>)`, the parenthesis left out without a
build time, and `penguinslicer-connector/unpacked` without a code id. Its code id and build
time decide nothing (abilities do); the telemetry body's `version` is retired, never sent.
Every request it sends, the fetch of a sliced file and telemetry included, lists its
abilities in `X-PenguinSlicer-Abilities` (`abilities.OURS`: `camera_picture`, `connection_change`,
`connection_value_access_code`, `connection_value_address`, `fault_codes`,
`filament_sources`, `print_stop`, `printer_messages`, `printer_values`, `remove_files` and
`several_printers`, the Rust connector's also `prusa_link`, written by
`abilities.write`, alphabetical and joined by commas), and `RelayClient` reads the relay's
list from every answer, whatever its status (`abilities.parse`: a name not in `abilities.OURS`
dropped, 512 characters read, no header meaning none), into `RelayClient.relays_abilities`,
each answer replacing the last; `relay_can(name)` is false until an answer has been read. The
connector uses a new thing only when the relay listed it, and knows no refusal for its
code: a `403` other than `unpaired` is a plain failure, backed off from and tried again
(`connector/tests/test_connector_abilities.py`, `test_connector_code_id.py`). `status` runs
[the connection check](#the-connection-check) for each printer in turn. `status`
says `not paired yet` with the waiting code when there is no token, and otherwise what
PenguinSlicer sees in plain words (whether it hears the printer connector, each printer online
or offline, a pairing it no longer accepts, a removal). What `run` says on its screen is
[The connector's screen and its log file](#the-connectors-screen-and-its-log-file).

Everything the connector keeps is in one directory, its **home**: started from
`connector.py`, the folder `printer-connector` beside the file; by `python -m`, `--home DIR`
on any command, else `%LOCALAPPDATA%\PenguinDelivery` on Windows and `~/.penguin-delivery`
elsewhere (`connector/penguin_delivery_connector/paths.py` decides). It holds `config.toml`
(the relay's address, the connector id, the token and its pairing, and for each printer its
id, address, serial number, access code, name and model:
[The printer connector's own computer](#the-printer-connectors-own-computer)),
`pairing-code.json` (the pairing code being offered, until the token is
collected; [Pairing](#pairing)), `run.lock` (held while `run` runs), `downloads/`, `logs/`
(the log file, below), `running` (whether the last
run stopped on purpose, for [connector telemetry](#connector-telemetry)), one file of the last
connection for each printer (`last-connection-<printer id>.json`) and, while a start
command's outcome is not yet known, a start note for each printer (`start-<printer id>.json`,
`start.json` for the printer of a home of before until `assign` moves it; see
[How a start is decided](#how-a-start-is-decided)).

The connector is started by hand. Not in this version: running it as a service or at
start-up, and protection of the stored token and access code by the operating system.

## The debug mode (temporary)

For the camera's calibration only
([the design](../docs/specs/2026-12-22-printer-camera-design.md#the-debug-mode)), and taken out
when it ends. `run --debug-mode`, which the help does not show, makes a `debug_mode.DebugMode`
on a thread of its own; without the option none is made and no code that runs a sent script is
reached. It asks `POST /printer/connector/debug` every `ASK_EVERY_S` (5 s) and ends after
`LASTS_S` (24 h) by whichever of the two clocks gets there first. A script runs only when its
signature holds (`debug_signature.py`), in a child process (`debug_child.py`), one at a time,
for at most 300 s, 100,000 bytes of output and 4 MB of files, and never begins while a delivery
job is on its way to a printer (`running_job_id`). The relay's half is its own `debug_mode.py`; the
front server's, `connector_debug.py`, derives the key; the scripts are in `scripts/camera/`; the
simulated camera is `simulator/camera.py`, which stays.

**To take it out:** delete those files but the simulated camera, their tests
(`test_connector_debug_mode.py`, `test_relay_debug_mode.py`, the front server's and the hosting
commands' `test_connector_debug.py`), and every place marked `TEMPORARY` (`grep -rn TEMPORARY`),
the contract's two routes among them.

## The connection check

What `pair` and `status` run to find the first thing that keeps the printer connector from
the printer, and say that one thing (`connection_check.py`; PR-5). Six steps, in order; the
check stops at the first that fails and marks the rest `not_reached`:

| Step | What it does | Its code when it fails | The sentence on the screen |
|---|---|---|---|
| `ports` | Opens the printer's two ports, 8883 and 990, each within `PORT_LIMIT_S` (5 s) | `delivery.check_unreachable` | "This computer cannot reach the printer at that address: the printer is off, the address is wrong or has changed, or this computer is on a network other than the printer's (<what failed>)." |
| `system` | Asked only when `ports` failed: is something on this computer in the way (`system_check.py`, below) | `delivery.check_system_in_the_way` | The system's own sentence, below |
| `tls` | The secure connection on the status port | `delivery.check_secure_connection` | "The secure connection to the printer failed: <what failed>." |
| `login` | The login on the status port, user `bblp` and the access code, within `LOGIN_LIMIT_S` (10 s) | `delivery.check_access_code` | Reason `access_code` (the printer answered with one of the refused-login codes of `printer.ACCESS_REFUSED`, 4, 5, 134 and 135, the one table both use): "The printer refused the access code. Read the access code on the printer's touchscreen. Then, in PenguinSlicer, open the printer's screen in the configuration area, press Change beside Access code and type it there." (`pair` asks for no access code, so the sentence names the one place it is changed.) Any other reason (no answer, a dropped connection, another failed answer, which `login_failure` makes a `ConnectionError`): "The printer did not complete the login (<what failed>). Run `<status>` again; if it goes on, turn the printer off and on." (`status` runs the connection check again; `pair` asks nothing and runs no check.) |
| `first_message` | Subscribes under the serial and asks for a whole report; one message must come within `FIRST_MESSAGE_WAIT_S` (10 s) | `delivery.check_no_message` | "The printer accepted the access code and sent nothing under this serial number: check the serial number, then that the printer is in LAN-only mode with Developer Mode on." |
| `file_port` | The secure connection and the same login on the file port, and one listing | `delivery.check_file_port` | "The printer's file port refused the same login: a send would fail at the upload (<what failed>)." |

When `ports` fails and the system finds something, `system` is the failure and its sentence
is said; when it finds nothing, `system` is `ok` and the failure stays `ports`. An address
the system's name lookup refuses before sending anything (`192.168.1..5`, a `UnicodeError`,
which is a `ValueError`) is `ports` failed with reason `name`, and the system is not asked
(`not_reached`). A `ValueError` from the first message (the printer library refuses a
serial holding `#` or `+`) is `first_message` failed with reason `other`. No step's
failure is said in another's words. The real network pieces are plain sockets, paho for the
login and the first message, and a small `ftplib` class for the file port's implicit FTPS;
their waits are a fixed number of turns of paho's loop (`POLL_S`, 0.2 s), never a read of
the clock. Each is an argument of `check`, so the fast suite orders each step with a fake
(`connector/tests/test_connector_connection_check.py`); against the simulated printer, made
to fail each step on purpose, `simulator/tests/test_simulated_connection_check.py` runs the
real pieces through `status`. The six codes are never sent to a page: they are the
connector's own screen's ([the error report](../contracts/error-report.md#printer-deliverys)).
Why this is the connector's and not the relay's: the relay cannot reach the printer.

**Is something on this computer in the way** (`system_check.in_the_way(platform, failure,
host, port, run_tool)`). One table, `SYSTEMS`, keyed by `sys.platform`; a system is added by
adding a row. A row blames its system only on evidence, never because a connection merely
failed. The rows are what has been seen:

| System | The failure that may be its doing | Its evidence | The sentence |
|---|---|---|---|
| macOS (`darwin`) | `EHOSTUNREACH`, by its `errno` name | `/usr/bin/nc -z -G 3 <host> <port>`, the system's own tool, which macOS lets reach the local network, opens the same port | "macOS is keeping the printer connector from reaching the printer. In System Settings, Privacy & Security, Local Network, allow the app this window belongs to (Terminal or the one you use). If this window belongs to a session (tmux, screen) that was started before you allowed it, run the printer connector from a new window." |
| Windows (`win32`) | Not known; filled in from the first run on Windows | None: finds nothing | |
| Linux | None known | None: finds nothing | |

A tool that is missing, does not open the port or takes past `TOOL_LIMIT_S` (5 s) finds
nothing. Telemetry names the system `macos`, `windows`, `linux` or `other`
(`system_name`). Tests: `connector/tests/test_connector_system_check.py`.

**`pair` and `status`.** `pair` runs the first two steps on a typed address before it asks
for the serial; when they fail it says that step's sentence (the system's first), writes
nothing and exits `1`. When the printer then sends nothing it runs the whole check and says
the failing step's sentence, or, when every step passed, that the printer sent no report in
time. `status` always runs the whole check, says each step's outcome and then the failing
sentence or "all six steps of the connection check passed". Each step is a
`connection_checked` report ([Connector telemetry](#connector-telemetry)), sent once at the
end with no token, even by a paired connector (`__main__._WithoutToken`), so a `status`
beside a running `run` never proves itself as that connector; a first two steps that pass
send none, the whole check telling them later. Tests: `connector/tests/test_connector_cli.py`
(the check faked by `connector_fakes.FakeCheck` in place of `__main__.run_check`), and
joined, `together/tests/test_printer.py::test_a_pair_that_fails_at_the_login_is_read_from_the_log_folder`.

## The connector's screen and its log file

Everything the connector says goes through one object, `telling.Telling(screen, log_file,
telemetry, wall)` (PR-6):

- `say(text)` writes a line on the screen, dated `YYYY-MM-DD HH:MM:SS` by that computer's
  clock, and the same line in the log file;
- `note(kind, text, **fields)` writes the line in the log file only, and sends a telemetry
  report: the event `kind` when connector telemetry has one of that name, else the event
  `note` with `kind` and the fields; the line's text never travels;
- `note_error(doing, error)` writes the whole traceback in the log file only, and sends the
  `error` report;
- `lasting(key, began, ended)` says one line when a condition begins and one when it ends,
  with how long it lasted ("after 12 minutes", "after 40 seconds").

**On the screen, and nothing else:** that it started, with PenguinSlicer's address and the
printer; the pairing code; paired ("The printer connector is paired with PenguinSlicer.");
unpaired, once; the token refused after a key replacement; "PenguinSlicer has not answered
since 8:51 pm." and "PenguinSlicer is answering again, after N minutes."; the same pair for
the printer; "A print arrived from PenguinSlicer."; "The print could not be sent to the
printer: <step>." (`run_loop.FAILED_STEP_WORDS`, by the acknowledgement's code); for a print
this connector sent, "The print started.", then "The print finished.", "The print ended at
the printer." or "The printer connector lost sight of the print." (`print_sighting.py`, a
print being ours when its name carries a delivery job's id); and that it is stopping.
Everything else (each try, each wait, each step of a delivery job, the idle line every ten
minutes, which is not written while a print this connector sent is going, tracebacks and the
printer library's warnings) goes to the log file and, as a `note`, to the server. A screen
line names no route, no delivery job's id and no print's file name. Tests:
`connector/tests/test_connector_screen.py`, `test_connector_telling.py`,
`test_connector_print_sighting.py`; joined, `together/tests/test_printer.py`
(`test_every_line_of_a_real_runs_screen_is_dated_and_holds_no_route_id_or_file_name`,
`test_across_a_restart_of_the_front_server_the_screen_has_one_line_for_the_silence_and_one_for_its_end`).

**The guards read both writers.** `connector/tests/secret_guard.py` hooks the Telling's
screen and log file: a secret in either fails the test that wrote it (the pairing code is
allowed in both). `connector/tests/conftest.py` fails a test whose screen line has no date,
or holds a route, a delivery job's id or a print's file name, or whose `note` produced no
telemetry report (`tests/test_secret_guard.py` plants each fault).

**The log file.** `run`, and only `run`, writes every line it says or notes to
`logs/connector.log` in the home, as `YYYY-MM-DD HH:MM:SS <line>` in that computer's
time (`connector/penguin_delivery_connector/log_file.py`, `LogFile`). It is five files of
2 MB, `connector.log` and `connector.log.1` to `.4`, the oldest removed as a new one begins.
A failure to write or to rotate is counted and never stops the connector. The file is closed
before each rotation, since on Windows an open file cannot be renamed; after a rotation that
failed, lines are written until the file is twice its size, then dropped and counted until a
rotation succeeds. Since the screen's lines include the pairing code being offered, the files
are made mode 600 and their folder 700, as the code's own file is (`LogFile._open`; the modes
are ignored on Windows). Printer messages are never written to it. `pair` and `status` write no
log file (`connector/tests/test_connector_log_file.py`).

## Try it on one machine

The whole chain by hand, on one computer, with no printer and no server: the simulated
printer, the contract's `Relay` behind the stand-in caller (`together/caller.py`,
`StandInCaller`), the connector, and `curl` as the page. Four terminals, each started in
`delivery/` after `make install` (`uv` must be installed). Everything listens on 127.0.0.1
only. The home directory below is a scratch folder; any empty one will do.

The stand-in caller is the front server's part cut down to one machine: every request is
signed in as one user of one group (`USER`), the slice `sample` (`SLICE`) names the sliced
file, the relay's records are kept in a folder (`FolderStore`), and the relay's lines are
printed. It answers the page's printer requests under `/api/printer` with the relay's calls,
as [the page's contract](../contracts/wizard-front-server.md#the-printer-from-phase-5) has
them, with the front server's own refusals as their error reports (`front.bad_request`,
`front.slice_unknown`, `front.delivery_unknown`, `front.state_bucket_unreachable`, each with
a test in `tests/test_stand_in_caller.py`), a progress stream as server-sent events with a
comment line every 15 s (`HEARTBEAT_S`), and hands every path under `/printer/` to
`relay.connector_app` unchanged.

1. **The simulated printer.** It prints its serial number, its access code and the IP
   address to type on the page, `127.0.0.1:18883,18990` (the address with its two ports):

   ```
   uv run python -m simulator --scenario whole_print
   ```

   It listens on MQTT 18883 and FTPS 18990 (`--mqtt-port`, `--ftps-port` change them),
   and once a start command arrives it plays the scenario's print, one status document
   every 3 s (`--step-seconds`). Any scenario in `simulator/scenarios/` can be named. Its
   serial number is `0930SIM00000001` unless `--serial` names another (8 to 32 capital
   letters and digits), so that a second simulated printer, on other ports, can be added
   to the same printer connector.
2. **The relay**, behind the stand-in caller (plain HTTP; never for a real shop). Its records go to a scratch folder removed at the stop (`--state DIR` keeps
   them in a folder of your choosing):

   ```
   uv run python -m together.relay_server
   ```

3. **Run the connector** with PenguinSlicer's address; with no token it makes a pairing code,
   such as `B6MQ-DN77`, and shows it:

   ```
   uv run python -m penguin_delivery_connector pair --home /tmp/pd-home --backend http://127.0.0.1:8787
   uv run python -m penguin_delivery_connector run --home /tmp/pd-home
   ```

   It offers the code to the relay every 6 s (`EXCHANGE_INTERVAL`); the relay's lines show
   each offer answered `404` until the code is typed. **Type the code**, in the fourth
   terminal, as Add a printer connector would:

   ```
   curl -s -X POST -H 'Content-Type: application/json' -d '{"code": "B6MQ-DN77", "name": "Bench"}' http://127.0.0.1:8787/api/printer/connectors
   ```

   The answer is `201` with the printer connector's id. Within 6 s the connector's next offer
   collects its token: its screen says `The printer connector is paired with PenguinSlicer as
   Bench.`, and from then on it keeps one held sync out, answered by the relay after 55 s
   (`held_wait_s`) when nothing happens.
4. **Add the printer**, as Add a printer would, with the connector's id from the answer and an
   addition id of your own (`c` and 16 hexadecimal digits):

   ```
   curl -s -X POST -H 'Content-Type: application/json' -d '{"connector": "<connector>", "name": "Bench H2S", "addition": "c0123456789abcdef", "values": {"serial": "0930SIM00000001", "address": "127.0.0.1:18883,18990", "access_code": "12345678"}}' http://127.0.0.1:8787/api/printer/printers
   ```

   The connector collects the addition at its next sync, checks the simulated printer and
   says `Bench H2S is added.`; `curl -s http://127.0.0.1:8787/api/printers` then lists the
   printer `free`. The ports are taken only because PenguinSlicer's address is not `https`.
5. **Send the sample sliced file and watch it.** The send answers `202` with the delivery
   job; its stream gives every progress report until the final one:

   ```
   curl -s -X POST -H 'Content-Type: application/json' -d '{"slice": "sample"}' http://127.0.0.1:8787/api/printer/deliveries
   curl -sN http://127.0.0.1:8787/api/printer/deliveries/<delivery>/events
   ```

   The held sync is answered the moment the send arrives, so the connector takes the
   delivery job at once. The reports go from `waiting_for_connector` through `starting`,
   `preparing` (with the printer's stage: preparing the chamber, homing, cleaning the
   nozzle, levelling the bed, the figures from the first of them) and `printing` (27, 50 and
   75 percent) to `done` within about thirty seconds; the simulated printer shows the
   upload, the start command and each status document. The stages between are not on the
   stream: the connector sends its stage at most once a second (`PROGRESS_SYNC_SECONDS`), and
   on one machine the download and upload of the sample's 323 bytes end within that
   second, so the next report the relay records is `starting`, which it sets itself when
   the connector asks its start gate. `downloading` and `uploading` show only for a file large
   or slow enough to take longer than a second, and `waiting_for_printer` only when the
   connector has no fresh report from the printer and waits for one (step 7 shows it).
6. **Cancel one at once.** Stop the connector (Ctrl-C), so that the delivery job waits for it,
   send again and cancel: the answer is `200` with the progress report `cancelled`. Start
   the connector again (step 4's `run`) before the next step:

   ```
   DELIVERY=$(curl -s -X POST -H 'Content-Type: application/json' -d '{"slice": "sample"}' http://127.0.0.1:8787/api/printer/deliveries | python3 -c 'import sys, json; print(json.load(sys.stdin)["delivery"]["id"])'); curl -s -X POST http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY/cancel
   curl -s http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY
   ```

7. **Cancel one the connector holds.** On one machine the connector takes a job at its next sync
   and sends the start command within the same second, too quickly to cancel by hand in
   between. So give it a printer that refuses every upload: stop the simulated printer
   (Ctrl-C in the first terminal) and start it again with that scenario. The connector keeps
   running and reconnects on its own within a few seconds:

   ```
   uv run python -m simulator --scenario upload_refused
   ```

   The connector now tries the upload three times, waiting between the tries, for about
   fifteen seconds. Send, wait five seconds (the connector has taken the delivery job), then
   cancel. The answer is `202` with the progress report still `running`; a few seconds
   later the delivery job's report says `cancelled` (its stage `waiting_for_printer` or
   `uploading`), and the connector's log file says the file was not on the printer (the printer
   answered the delete that there is no such file) and that it was never started:

   ```
   DELIVERY=$(curl -s -X POST -H 'Content-Type: application/json' -d '{"slice": "sample"}' http://127.0.0.1:8787/api/printer/deliveries | python3 -c 'import sys, json; print(json.load(sys.stdin)["delivery"]["id"])'); sleep 5; curl -s -X POST http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY/cancel
   curl -s http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY
   ```

8. **Too late to cancel.** Stop the simulated printer again and start it with
   `--scenario whole_print`, as in step 1. Send, wait ten seconds (the report says
   `printing`), then cancel: the answer is `409` with `delivery.cancel_too_late`, "The
   start command for this print has already been sent to the printer, so it can no longer
   be cancelled from here", and the print goes on to `done`.

Ctrl-C stops each program. `make together` runs the same chain in one process, with the
stand-in printer instead of the simulated one, and checks it end to end, on a clock twenty
times faster than real time (`--speed`): the page types the connector's code (again every 7 s,
`RETYPE_SECONDS`, until the connector's first offer is in, within the ten wrong codes a
minute), the connector collects its token at its next offer 6 s on, the page sends the
sample, follows the delivery job once a second (`POLL_SECONDS`) to `printing`, ends the
stand-in's print and follows it to `done`. It prints `PASS` when the stand-in printer
received the very bytes, started them once and the delivery job ended `done`. Each line it
prints carries that clock's seconds since the start; the relay's lines for the page's own
asking are left out (`QUIET_EVENTS`). The run gives its connector no runner for a held sync and
starts no thread of the relay's: the page does the relay's round (`tick`) at each of its
polls, and the relay's clock (`RunClock`) never sleeps.

## The pairing code

The **pairing code** is eight symbols of Crockford base32 without I, L, O and U (forty
random bits), shown as `7K3M-Q9XW`. The connector's `run` (with no token) or `pair` command
makes it, and a user types it under Add a printer connector in the Printers section; how the
relay pairs is [Pairing](#pairing).
Everywhere a code is read it is normalised first (upper case, no dash or spaces, O read
as 0, I and L as 1: `relay.normalize_code`). A second connector with a copied configuration
and a copied token can sync, but the start gate (below) lets only one connector process ever
start a given file.

## Delivery jobs

A **delivery job** is one sliced file's way from the caller's send to the end of its
print. Its progress reports follow
[contracts/progress-report.md](../contracts/progress-report.md).

### States and stages

| State | Final | Meaning |
|---|---|---|
| `queued` | no | Sent; the connector has not collected it |
| `running` | no | The connector has it, or the printer is printing it |
| `done` | yes | The printer reported the print finished |
| `failed` | yes | It ended without a finished print, or (`delivery.outcome_unknown`) it was past the start gate and nobody could hear the printer any more, so the relay stopped following it: by the caller's decision, or after a day with no fresh word (`OUTCOME_UNKNOWN_AFTER_SECONDS`). `error` is the error report |
| `cancelled` | yes | The caller cancelled it, and it was never started |

| Stage, in order | State | Comes from | Extra fields |
|---|---|---|---|
| `waiting_for_connector` | queued, then running once handed out | the send | |
| `waiting_for_printer` | running | the connector: the printer is off or unreachable, has sent no report in the last 15 s (`FRESH_REPORT_SECONDS`), or has not reported its main state since the connector connected, and the connector waits for a whole, fresh picture that shows it free; always before the start gate, so a cancel still ends it here | |
| `waiting_for_earlier_print` | running | the connector: the printer answers, but a start command sent for an earlier delivery job has not settled yet (see [How a start is decided](#how-a-start-is-decided)); before the gate, so a cancel still ends it here | |
| `downloading` | running | the connector fetching the sliced file | `bytes_sent`, `bytes_total` |
| `uploading` | running | the connector sending it to the printer | `bytes_sent`, `bytes_total`; `fraction` from bytes sent |
| `starting` | running | the connector asking the start gate, then, past it, the start command and the wait for the printer to show the print | |
| `start_not_shown` | running | the connector: the start command went 60 s (`START_SLOW_SECONDS`) ago and the printer has the file but has not shown the print yet; for a connector restarted since, that cannot know whether the command went, the time counts from the start gate | `waited_s`, the seconds since the command (or the gate) |
| `preparing` | running, then failed or cancelled | the start's acknowledgement (or the printer showing the print), then the printer's own reports while it is in a stage of the class `preparing` or in no stage, until it says it prints ([Preparing or printing](#the-relays-reading-of-the-printers-report)) | as `printing`; `fraction` 0.10 throughout |
| `printing` | running, then done or failed | the printer's own reports, once it says it prints | `printer_stage`, `printer_stage_label`, `printer_stages_seen`, and once they are this print's `percent`, `layer`, `total_layers`, `remaining_min`, `expected_s`; `unrecognised` when the printer reported a value the connector does not know; on a final `failed` report, `printer_fault` |
| `waiting_for_person` | running | the printer's own reports: the print is under way but the printer waits for someone (its main state a pause, or a waiting stage). Never an end: back to `preparing` or `printing` when it resumes | as `printing` without `expected_s`, plus `printer_fault` (the printer's fault, below) and `at_the_printer` (`errors.AT_THE_PRINTER`, the relay's one sentence) |

`printer_stage` is the printer's `stg_cur` read by the relay's table (`STAGES` in
`relay/penguin_delivery_relay/printer_reading.py`, [The relay's reading of the printer's
report](#the-relays-reading-of-the-printers-report)); a value of `NO_STAGE` (-1, seen from
the H2S; 255, believed) gives no `printer_stage` and no line, and a stage neither table holds gives no
`printer_stage` and a `printer_report_unread` line. A connector that passes on no printer's
report (one of the previous version) is shown as it reports: its figures, no stage, and its
`error` text as a code alone. `fraction` is for the whole delivery job: the stages
before the print take the first tenth (download 0 to 0.02, upload 0.02 to 0.08, starting
0.08 to 0.10, a convention rather than a measurement), and the print's `percent` the
rest. It is left out when it cannot be known. A figure the printer reports going
backwards or jumping is passed on as it was reported, never smoothed.

Two more figures, defined by [the page's contract](../contracts/wizard-front-server.md#the-printer-from-phase-5),
come from these reports. **`current.sent_percent`** of the printer object (`Relay._sent_percent`
in `service.py`) is the share sent while the group's delivery job uploads: `bytes_sent * 100 //
bytes_total` of its report of the stage `uploading`, `null` in every other stage (also once the
upload has ended and the connector waits for the printer or the start gate), on a final report, when
either figure is missing or `bytes_total` is 0, and for a print started at the printer; the same
for every user of the group. The connector reports the upload's bytes at its progress syncs, once a
second (`PROGRESS_SYNC_SECONDS`); nothing estimates the time the rest of it will take.
**`printer_fault`** of a final `failed` report (`delivery.print_failed`, set in
`Delivery.print_report`) is the printer's fault at the end, `{"code", "message", "kind"}` as in
a wait, when the printer reported one; it is kept on the record's `final_report`
(`relay/tests/test_relay_service.py`:
`test_a_print_failed_at_the_printer_carries_the_printers_fault`).

```mermaid
stateDiagram-v2
    [*] --> queued: Relay.send
    queued --> running: a sync hands it out
    queued --> failed: not collected in time
    queued --> cancelled: cancel
    running --> running: the stages, printing, waiting for a person
    running --> cancelled: cancel, before the start gate
    running --> failed: the print ended badly, or the outcome unknown
    running --> done: the printer reports FINISH
    done --> [*]
    failed --> [*]
    cancelled --> [*]
```

**Stale.** A running report whose connector has not been heard for more than 40 s
(`STALE_AFTER_SECONDS`), or, from the start gate on, whose printer is unreachable (at
once), reports a main state this version does not know (at once; `unrecognised` names the
value) or has sent no status document for 60 s (`PRINTER_QUIET_SECONDS`),
carries `stale: true` and `stale_age_s`, the age of the last word, instead of repeating
old figures as if fresh. So does a followed print whose printer's own reports stop showing
it after this process has seen them show it (at once, for the two minutes of
`PRINT_VANISH_SECONDS` that end it unless it shows again; `Delivery.last_shown_at`): its
figures are those of the last report that showed it, and `stale_age_s` counts from that
report. A print started that this process has not yet seen under way has no figures of the
printer's to call old, and stays fresh while the printer's reports do not show it. The printer's age is measured by the connector from the last
document the printer actually sent, and survives a reconnect: old figures that come back
after one keep their old age. Becoming stale and recovering are each a new report (a new
`sequence`); the age grows on the same report, and a sync from a connector that still cannot
reach the printer is not a new report.

**Only evidence that the print has ended ends a delivery job; silence never does, and
neither does a printer waiting for a person.** A delivery job reaches a final state only
on the printer's own report that the print ended (finished; its state for a failed or
stopped print; idle with an error code set; or two minutes (`PRINT_VANISH_SECONDS`) of
reports that show the print not under way: another file, no file, or idle with our file
still named, which is
`delivery.print_vanished`; but a finish that names no file, after the print was seen going,
is its finish, [How a print ended](#how-a-print-ended)), on the connector's acknowledgement, or on a start gate that was
never passed. A pause, an error code set while the print is paused or running, a door
open, filament run out, a serious fault: each is the stage `waiting_for_person`, with the
printer's code, its meaning where known and what to do at the printer, and the job goes
on (see [What the printer's report means](#what-the-printers-report-means)). A link or
printer that "seems down, then recovers" gives a stale report and a job still in
progress, which goes on from the first word that comes back:

- the connector waits for a free printer before the start gate, where a cancel still ends
  the job; past the gate there is one look and no wait, and a printer not free at that
  look gets no start command and the job fails saying it was not started;
- after the start command the printer is held (see
  [How a start is decided](#how-a-start-is-decided)): five minutes
  (`START_SETTLE_SECONDS`) of whole, fresh pictures without the print is
  `delivery.start_timeout`, after one minute (`START_SLOW_SECONDS`) the stage is
  `start_not_shown`, and time the printer is unreachable or quiet is not counted (the
  connector asks it for a whole report);
- the relay's 15-minute deadline (`JOB_HANDED_OUT_TIMEOUT_SECONDS`) applies only to a job
  whose start was never granted; its
  gate is shut from then on, so the file can never be started. A job past the gate keeps
  its slot until the connector acknowledges it or the printer's report shows its file going
  (`PREPARE`, `RUNNING`, `PAUSE`), which moves it to `printing` even before the
  acknowledgement arrives. An end naming the file before that is not taken from the
  report: it may be the previous print's, left over, and only the connector can tell;
- a connector's start-stage failure that arrives after the printer's report named the file is
  outranked by that report, and the job goes on following the print;
- past the start gate, a job nobody can hear can be given up, honestly. The caller may
  **stop following** it (`Relay.stop_following`) while its report is
  stale: it ends `failed` with `delivery.outcome_unknown`, which says contact was lost
  after the print was handed over to be started and the print may be running, finished
  or never started, and to check the printer. It frees the job slot. A connector still
  waiting for that job's print to show leaves the wait within 30 s (`HOLD_CHECK_SECONDS`;
  it asks the start gate, which answers `unknown`), so the next delivery job is taken up;
  but the first
  start command still holds the printer until the evidence settles it (see
  [How a start is decided](#how-a-start-is-decided)), so the next job waits in
  `waiting_for_earlier_print` or `waiting_for_printer`; a first print that then shows
  refuses it as `delivery.printer_busy_at_start`, and a printer that stays quiet ends it
  unstarted after ten minutes (`PRINTER_WAIT_SECONDS`). While the printer still reports
  the print, stop-following
  is refused with `delivery.still_reporting` (the print can only be stopped at the
  printer); while it answers but has not shown the print yet, with
  `delivery.start_not_shown_yet`; before the gate, with `delivery.not_started` (cancel
  instead);
- the relay does the same by itself after **24 hours of continuous staleness**
  (`OUTCOME_UNKNOWN_AFTER_SECONDS`) past the gate, whether or not anyone polls, so no
  record lives for ever. This is the one place
  where time ends a delivery job, and its sentence says the outcome is unknown, never that
  the print failed. Any fresh word in between starts the day again;
- a live job whose printer's record went (a day after anyone last touched it,
  `RECORD_TTL_SECONDS`) is not dropped: past the gate it ends `delivery.outcome_unknown`,
  before it `delivery.job_not_confirmed` (or `delivery.job_not_picked_up` if it was never
  collected), and like every final job its record keeps its final report for a day
  (`record_keep_s`), so a page that asks only for the delivery job (`Relay.delivery`),
  however slowly, learns how it ended.

**The job slot.** Underneath, the engine holds at most one job per printer (its connector id)
that has not started yet: `pending` until a sync hands it out, `handed_out` until
the connector acknowledges the start. The deadlines are lazy, applied on the next read: 3 min
(`JOB_PENDING_TIMEOUT_SECONDS`) to be picked up, and 15 min
(`JOB_HANDED_OUT_TIMEOUT_SECONDS`) to reach the start gate. Every read uses the relay's
own clock,
never the connector's. A delivery job that ends by any route (the printer's report, stop
following, the day without word) frees its slot at once, so the printer's queue never
waits on an acknowledgement that may never arrive; the connector's late acknowledgement then
answers `404`, which is final for it.

**One relay process, and two at a deploy.** The engine's memory is one process's (run the
front server as one worker; threads are fine). What must outlast that process is in the
delivery job's record, and two processes at once, an old one stopping while its
replacement starts, are kept apart by the store's markers
([Two processes at once](#the-records-of-delivery-jobs)).

**Everything stays small.** An error report's `detail` is cut to 2,000 characters, and a
connector's one line of reason to 300, where the reports are built on the connector and on the
relay. The relay reads no request body over 65,536 bytes (`MAX_REQUEST_BYTES`, `64 * 1024`;
`delivery.request_too_large`, before it
is read); of a connector's snapshot it keeps only the fields it uses, each string with its
control, format and direction characters removed (`snapshot_text`: these texts reach every
user of the group inside sentences) and cut to 200 characters, and each number kept only
when plain and finite and at most 10⁹; so is each figure of a sync's `job_progress`
(`deliveries._number`: JSON as Flask reads it takes `Infinity`, `NaN` and `1e400`, which
are dropped, never a `500`); the connector's failure code is
cut to 80 characters and its process name at the start gate to 64; every value in a log
line is cut to 200. Nothing in a report, a status answer, a stream event or a log line
grows with what a connector or a caller sends.

The page's requests reach the relay as the Relay's calls, made by the front server for the
signed-in user ([The front server's requests](#the-front-servers-requests)); the relay
serves no page itself.

### Cancellation

After the start is allowed a print is stopped instead, by a print stop
([The print stop](#the-print-stop)). A delivery job can be cancelled at any point before the
printer is told to start it:
while queued, waiting for the printer, downloading or uploading. A queued job is
cancelled at once. A job the connector holds is marked; the next sync tells the connector, which
stops the download or the upload (both check between blocks), removes a partly uploaded
file from the printer, and acknowledges `delivery.cancelled`. A job the caller cancelled
that then fails before the start is reported as cancelled too.

**Cancel while the connector is unreachable.** The connector starts a file only after the
relay's **start gate** (`POST /printer/connector/jobs/<id>/start`) says yes, and the relay
says yes only to a job not cancelled. So a connector that cannot reach the relay cannot start
the file, and learns of the cancel when it returns. A cancel the connector never answers ends
as cancelled at the 15-minute deadline (`JOB_HANDED_OUT_TIMEOUT_SECONDS`).

Every wait of the connector comes before the gate, so a job that waits for the printer can
always be cancelled. From the gate on, a cancel is refused: with
`delivery.start_being_sent` ("may already have told the printer to start this print", and
what to do: press Stop print or stop it on the printer's screen if it starts, otherwise send it
again once PenguinSlicer shows how this print ended) until the connector says the command went, with
`delivery.cancel_too_late` ("has already been sent to the printer") after; neither says
the print started. The connector sends the command right after the gate, with no wait in
between, so the first refusal is seen in that instant, when the connector's word was lost on
the way, or after a connector died between the gate and its word: a restarted connector that
cannot know whether the command went never says it did, so the relay keeps answering
`delivery.start_being_sent` until the job ends.

## The connector's side of a delivery job

1. The printer already shows the file going (its `subtask_name` is the uploaded name
   without `.gcode.3mf`): acknowledge it, never upload it again.
2. The relay says the start was already granted (to this connector before a restart, or to
   another connector), or the note in the connector's home (`start.json`) names this job: never
   start it again; rebuild the hold on the printer from the gate's age
   (`start_granted_age_s`) and wait for the evidence, as in step 7.
3. Wait for **a free printer**: a whole, fresh picture (a report younger than 15 s,
   `FRESH_REPORT_SECONDS`, with the main state reported since the connector connected) that
   shows no print going on (idle, or its last print ended, well or badly), and no earlier
   start command holding the printer. Without one (the printer unreachable, its status
   stream quiet, only partial documents) the connector asks the printer for a whole report
   every 10 s (`REPORT_REQUEST_SECONDS`) and waits in `waiting_for_printer` (held by an
   earlier start, in `waiting_for_earlier_print`), where a cancel still ends the job;
   after ten minutes (`PRINTER_WAIT_SECONDS`) the job ends, never started:
   `delivery.earlier_start_unsettled` when an earlier start still held the printer and the
   printer answered at all meanwhile, else `delivery.printer_unreachable_at_start`. A
   fresh report of a print going on (printing, paused, mid-calibration,
   door open, out of filament) ends it at once with `delivery.printer_busy_at_start`, and
   one of a main state this version does not know with
   `delivery.printer_state_unrecognised_at_start` (the value in `detail` and in the
   connector's log).
4. Download, checked against the size and SHA-256 the relay sends with the job. Three
   attempts (`DOWNLOAD_ATTEMPTS`) with the waits of [Retrying](#retrying), counting only fetches the relay answered
   or that broke mid-way; a fetch that met no answer from the relay itself (no connection,
   a timeout before an answer, a `5xx`: `RelayUnreachable`), most often a deploy of the
   front server, counts as no attempt and is asked again with the same waits for up to
   ten minutes (`GATE_WAIT_SECONDS`, as the start gate), then fails
   `delivery.download_failed` ([Stopping](#stopping)). The ten minutes run from the first
   unanswered fetch since the last answered one: an answered fetch between two outages
   starts them again, and the three answered attempts bound the whole.
5. Upload, judged by the size the printer lists for the file afterwards, not by the FTP
   reply. Three attempts (`UPLOAD_ATTEMPTS`) with the waits of [Retrying](#retrying), waiting for the printer between
   them; a failed upload's file is removed from the printer. A removal always sends the
   delete for the name uploaded, and the log line comes from the printer's answer to it:
   "removed" when it confirmed the delete, "was not on the printer" when it answered that
   there is no such file, or answered 550 in other words and its listing shows so
   ([A 550 in other words](#printed-files-removed-from-the-printer-the-connectors-half)), and otherwise a warning that the removal
   could not be confirmed, with the answer ("it answered: …"), or, when the printer gave
   no answer, with what happened ("no answer: timed out", "no connection: …").
6. Wait for a free printer once more, as in step 3 (still cancellable), ask the printer
   for a whole report, and ask the start gate; before every further ask of the gate the
   wait is made again, and after ten minutes (`GATE_WAIT_SECONDS`) of a gate that cannot
   be reached the job ends unstarted (`delivery.job_failed`). On the gate's yes, look
   once, without waiting: on a free printer write the note of the start (`start.json` in
   the connector's home, below) and send the start command, once; otherwise send nothing,
   remove the file and acknowledge the failure. A start command is never sent on a
   picture older than 15 s (`FRESH_REPORT_SECONDS`), one without the main state, one that
   shows a print going on, or while an earlier start holds the printer, and never without
   its note on the disk (`delivery.start_not_recorded`). A start command that raises is
   never sent again: the printer's report decides. Nor is one sent when, right before it,
   the gate was asked more than 60 s ago (`GATE_YES_SECONDS`) or the picture is older than
   15 s, a sleep of the computer included
   (`delivery.printer_unreachable_at_start`; [below](#how-a-start-is-decided)).
7. Hold the printer and wait for the evidence of what became of the command (see
   [How a start is decided](#how-a-start-is-decided)): seen going is success; a proven end
   of ours is success (finished) or `delivery.printer_error_at_start`; five minutes
   (`START_SETTLE_SECONDS`) of whole, fresh pictures without our print is
   `delivery.start_timeout` (or `delivery.start_other_file`). Time the printer is
   unreachable, quiet, without its main state or in a state this version does not know is
   not counted: the connector waits, asks it for a whole report every 10 s
   (`REPORT_REQUEST_SECONDS`), and the relay shows the job stale meanwhile. Every 30 s
   (`HOLD_CHECK_SECONDS`) the connector asks the start gate whether the relay still holds
   the job; on `unknown`
   (the caller stopped following it, or the relay dropped it) it leaves the wait, leaves
   the file on the printer (it may be printing) and is free for the next delivery job,
   which waits for the hold to settle before its own start command.

### How a start is decided

The moment a print starts is one design: what counts as a free printer, when the start
command goes, what holds the printer after it, and what counts as the end of *this* print.

**A whole, fresh picture.** The printer library merges each status document into the
last (a printer may send only the fields that changed). The connector's picture is **whole**
only once a document carrying the main state (`gcode_state`) has arrived since the
current connection to the printer began; partial documents are merged onto it for the
fields they carry. It is **fresh** while the last document of any kind is at most
`FRESH_REPORT_SECONDS` old. A picture with no main state says nothing about whether a
print is going on: its snapshot reads `unrecognised` ("no main state reported yet"), it
is never free, and the connector treats it as it treats an old one: it asks the printer for
a whole report every `REPORT_REQUEST_SECONDS` and waits.

**A sleep of the computer counts.** `time.monotonic`, on which the connector measures its
waits, stands still while a computer that runs Linux or macOS sleeps, so a report from before
the sleep would read as seconds old hours later. The ages a start or a print stop rests on are
therefore measured by `real_time.RealTime`, the longest that any of three clocks shows:

| Clock | In a sleep (by the systems' documentation) |
|---|---|
| The connector's own, `time.monotonic` | Linux and macOS: stands still. Windows: goes on |
| The one that counts sleep, `real_time.counts_sleep()` | Linux, `CLOCK_BOOTTIME`, and macOS, `CLOCK_MONOTONIC`: goes on. Windows: none, and none needed |
| The wall clock | Goes on, and anyone may set it: it counts only when it is more than `WALL_STEP_S` (5 s) ahead of the connector's own, so a time server's small correction ages nothing, and one put back makes nothing younger |

Measured so: the printer's report (`report_age_s`, for every whole, fresh picture); the start
gate's yes, and the report once more, right before the start command; the main loop's last look
at the printer, on which a print stop rests (`print_sighting.SIGHT_SECONDS`, 15 s), and the
watch a print stop names, broken by two minutes with no look (`WATCH_GAP_SECONDS`); and the
start wait's last look: a gap of two minutes there means that the connector could not watch, so
an end of our print found after the sleep counts as below. The times that only settle a hold
stay on the connector's own clock: a sleep makes those waits longer, never shorter. Tests:
`connector/tests/test_connector_computer_sleep.py`.

**The printer is free** only on a whole, fresh picture whose main state positively means
no print: `IDLE`, or the previous print's end (`FINISH`, `FAILED`, `IDLE` with an error
code), and only when no earlier start command still holds the printer (below).

**Before the gate, the wait; after it, no wait.** The connector waits for a free printer when
the job arrives and again after the upload, in `waiting_for_printer`, where a cancel still
ends the job and its sentence says it was never started. Only then does it ask the
relay's start gate. On the gate's yes it looks once more, at once and without waiting: on
a free printer it sends the start command; otherwise it does not send it, removes the file
and acknowledges the failure (`delivery.printer_busy_at_start`,
`delivery.printer_unreachable_at_start` or `delivery.printer_state_unrecognised_at_start`),
which is true, because nothing was started. Between the gate and the connector's word that the
command went, the relay refuses a cancel with `delivery.start_being_sent` ("may already
have sent the start command"), never with a sentence that says the command went or the
print started.

**After the start command, the printer is held.** No other start command goes to that
printer until the evidence settles what became of the first:

- the print is **seen going**: a whole, fresh picture names our file under a going or
  waiting state (`PREPARE`, `RUNNING`, `PAUSE`). The delivery job is acknowledged and
  followed;
- or `START_SETTLE_SECONDS` of whole, fresh pictures after the command show no print of
  ours (idle, another file, or an end that is not ours by the rule below). The job ends
  `delivery.start_timeout` ("the printer did not show the print as started"), or
  `delivery.start_other_file` when the printer was printing another file;
- or a proven end of ours (below).

Time without a whole, fresh picture is not counted, and neither is time nobody watched
the printer: a hold counts the time between two looks only when they are at most
`FRESH_REPORT_SECONDS` apart, so the gap between one delivery job that stopped waiting
(its caller stopped following it) and the next is never counted, whatever the printer
did meanwhile. The time the start wait spends asking the relay whether it still holds
the job (every `HOLD_CHECK_SECONDS`, up to the relay client's 20 s timeout) is watched
time: it is left out of that 15 s limit, so a slow relay does not slow the count. A
printer that is slow to show the
print gets, after `START_SLOW_SECONDS`, the non-final stage `start_not_shown` ("The
printer has the file and has not shown the print yet") with `waited_s`. A delivery job
that arrives while an earlier start still holds the printer waits in
`waiting_for_earlier_print`; if the hold has not settled within `PRINTER_WAIT_SECONDS`
it ends unstarted with `delivery.earlier_start_unsettled` (or, when the printer did not
answer at all in that time, `delivery.printer_unreachable_at_start`). The hold outlives the
job that made it (a caller that stopped following it, a relay that dropped it), and it
outlives the connector and the relay, alone or together:

- **The note in the connector's home.** Before it sends a start command the connector writes
  `start.json` in its home (`start_record.py`): the printer's serial, the job id, the
  file's name on the printer, and `sending`; once the command has gone (or raised on its
  way) it rewrites it as `sent`; when the evidence settles the hold it removes it. Each
  write goes whole to a temporary file, is flushed to the disk and renamed over the old
  note, so a crash mid-write leaves the old note or none, never half of one. A connector that
  starts and finds a note holds the printer, with no help from the relay, until the
  evidence settles it; its time counts from the first picture it watches after the
  restart (never from the note's own clock time, because the connector's computer's clock may be
  wrong), unless the relay gives the gate's age. A note that is there but cannot be read
  or understood holds the printer too, until `START_SETTLE_SECONDS` of whole, fresh
  pictures show no print going on, or a print going settles it, unless the relay names
  the start (below). A note about another printer (the connector was paired again since) is
  set aside. A note that cannot be written means no start command: the file is removed
  and the job ends `delivery.start_not_recorded`. A fault of the connector's own between the
  command and the hold (`handle_job`) takes the hold from the note, as a restart does.
- **The relay.** Every job document names the printer's last start granted
  (`previous_start`: its job id, file name and age; or the job itself, offered again with
  `start_granted` and `start_granted_age_s`), so a connector restarted while the relay ran
  rebuilds the hold from it, its time counted from the gate. A note is written only after
  its own grant, so the relay's last start is the note's or a later one, and a later one
  was granted only once the note's had settled. So when the note cannot be read, or names
  an earlier job than the relay's last start, the hold becomes the relay's last start: the
  printer stays held, by the start the relay names, and that start's own evidence settles
  it (seen going, a proven end, or the settle time counted from its gate) and removes the
  note. A whole note naming the relay's last start is that start, and keeps the printer
  held as above. With both restarted, the relay names nothing and the note alone decides.
  When the relay followed that last start's print to the printer's own report of its end
  (its delivery job `done`), `previous_start` carries `ended: true`, and the connector holds
  nothing for it, dropping a hold its note rebuilt, so that a connector restarted during a
  print that then finished does not hold the next send for minutes. That is so once the start
  is `START_SETTLE_SECONDS` old. A younger one holds the printer whatever the relay says, since
  the end it read may have been left over from the print before. A print that truly ended
  sooner than that, with the connector restarted since, therefore keeps the next send in
  `waiting_for_earlier_print` until its start is five minutes old; a cancel still ends it.

While a job waits for an earlier start, its stage is `waiting_for_earlier_print`, "Waiting
for the printer to show that no earlier print is about to start": true of a start known to
have gone, of one that may have gone, and of the start an unreadable note stood for. It
stays in that stage while the printer's last whole, fresh picture is at most
`HELD_WORD_SECONDS` (*proposed*: 60 s) old, so that a printer reporting every twenty
seconds does not flip it to `waiting_for_printer` and back; quieter than that, the stage is
`waiting_for_printer`.

A connector that died between the gate and the command cannot know whether the command went:
the note says `sending`, or there is none (it died before writing it) and only the relay's
grant remains. Its stage then never says the command went (`start_sent` false), so the
relay goes on refusing a cancel with `delivery.start_being_sent` rather than
`delivery.cancel_too_late`, and a job that ends `delivery.start_timeout` says in `detail`
that this process cannot know whether the command was sent.

**An end counts only if it is the end of this print.** A whole, fresh picture that names
our file under `FINISH`, `FAILED` or `IDLE` with an error code ends the delivery job only
when one of these is true:

- the print was seen going after the start command (then the relay follows it, and the
  end comes from the printer's report as usual);
- the command is at least `LEFTOVER_END_SECONDS` old (no print ends sooner, and a
  left-over is seen in the first moments) and the main state changed after the command:
  the connector's last picture before the command had another main state, or one of its
  pictures since did, so the end arrived after the start, not before it;
- the connector could not watch continuously since the command, so it cannot tell a
  left-over from a real end: it did not send the command (a restarted connector; the relay
  sends `start_granted_age_s`, the gate's age) or it had no whole, fresh picture for
  `LEFTOVER_END_SECONDS` after it. Then the end counts once the command is
  `START_SETTLE_SECONDS` old, the same time after which a printer that has not shown the
  print is taken not to have started it: a real end is found, never waited on for ever.

Otherwise it is the previous print's end with our name already on it: "not showing our
print yet", counted towards `START_SETTLE_SECONDS` like any other picture without our
print. The relay holds to the same rule: it moves a job to `printing` on its own only when
the printer's report names the file under a going state; an end is taken from the
connector's acknowledgement. A delivery job the relay took up after a restart, its start
command said sent and its print never seen, has no such acknowledgement to come: there an
end counts once the gate's yes is `RESTORED_VANISH_SECONDS` old (the same five minutes).
Taken sooner, a left-over end would tell a restarted connector that the start had ended, and
let a second start command go.

#### Two limits that wait for the real printer

Both rules above use time to decide something the printer's pictures do not show. The
timed rule is the rule: it stays as built. It fails in one case for each limit below, and
whether that case can happen depends on how the real H2S behaves, which the session at the
real printer measures.

1. **A connector that could not watch takes a left-over end, shown long enough, for this
   print's end.** A connector restarted just after the start command, or one that had no
   whole, fresh picture for 2 minutes (`LEFTOVER_END_SECONDS`) after it, cannot tell the
   previous print's `FINISH` (or `FAILED`) under our file's name from our own print's end:
   the fields it reads are the same. It takes such an end once the command is 5 minutes
   (`START_SETTLE_SECONDS`) old. If the printer keeps the previous print's end under the
   new name for longer than that and only then starts the file, the job ends `done` (or
   `delivery.printer_error_at_start`) for a print that has not begun, the printer counts as
   free, and a resend sends a second start command while the first is pending.
2. **A printer slower than 5 minutes (`START_SETTLE_SECONDS`) to show a print it accepted
   is taken not to have started it.** The job ends `delivery.start_timeout` (whose remedy
   says to look at the printer first, because the part may be printing, and if it is not,
   to check that LAN Only Mode and Developer Mode are on), the printer
   counts as free, and a resend sends a second start command while the first is pending.

The session at the H2S measures, through the hardware checklist's lines, the
documents between the start command and the first `PREPARE` or `RUNNING`, and the seconds
from the command to the first document naming the file. If the H2S shows a print within
seconds and drops the previous end at once, neither case can happen at these settings.
Only if the measurements show the H2S slow to show a print, or keeping an old end under
the new name, would a rule that needs no timing be considered: ending such a delivery job
as outcome unknown and keeping the printer held until a picture or a person shows it is
clear.

#### The settings

| Setting (`run_loop.py`) | Default | What it bounds |
|---|---|---|
| `FRESH_REPORT_SECONDS` | 15 s | The oldest picture that counts as the printer's word |
| `REPORT_REQUEST_SECONDS` | 10 s | How often the printer is asked for a whole report while the picture is not whole and fresh |
| `PRINTER_WAIT_SECONDS` | 10 min | The wait for a free printer, before the gate, before the job ends unstarted |
| `PRINTER_POLL_SECONDS` | 5 s | How often that wait looks at the printer again |
| `GATE_WAIT_SECONDS` | 10 min | How long a start gate that cannot be reached is asked again before the job ends unstarted |
| `START_SLOW_SECONDS` | 60 s | After the command, when the stage becomes `start_not_shown` |
| `START_SETTLE_SECONDS` | 5 min | Whole, fresh pictures without our print after the command, before "did not start" and before the printer is free for another start |
| `LEFTOVER_END_SECONDS` | 2 min | How old a start command must be before an end naming our file, never seen going, can count at all; and how long without a whole, fresh picture makes the connector one that could not watch |
| `START_POLL_SECONDS` | 2 s | How often the wait after the start command looks at the printer; `run --start-poll-seconds SECONDS` (above zero) replaces it for one run, a setting for tests on one machine (the joined suite gives 0.02 s), the default unchanged |
| `HOLD_CHECK_SECONDS` | 30 s | How often that wait asks the relay whether it still holds the job |

Every figure is a guess until the real H2S is timed; the
[hardware checklist](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)
asks for the measurements that set them. Every other time limit of printer delivery:

| Setting | Where | Default | What it bounds |
|---|---|---|---|
| `SYNC_INTERVAL` | `run_loop.py` | 5 s | The connector's sync when nothing changes, with a relay that does not say it holds, and for an idle connector with no runner for a held sync |
| `PROGRESS_SYNC_SECONDS` | `run_loop.py` | 1 s | With a relay that does not hold, the quickest sync while a job's progress moves |
| `SYNC_TAKING_SECONDS` | `run_loop.py` | 1 s | With a relay that holds, the sync while the connector takes a delivery job; `run --sync-taking-seconds SECONDS` (above zero) replaces it for one run, a setting for tests on one machine (the joined suite gives 0.05 s), the default unchanged |
| `SYNC_PRINTING_SECONDS` | `run_loop.py` | 10 s | With a relay that holds, the sync while the printer prints or holds a paused print; `run --sync-printing-seconds SECONDS` (above zero) replaces it for one run, a setting for tests on one machine (the joined suite gives 0.05 s), the default unchanged |
| `RESTART_JITTER_SECONDS` | `run_loop.py` | 10 s | The longest random wait before the next sync after a relay answered that it is stopping; `run --restart-jitter-seconds SECONDS` (zero or more) replaces it for one run, a setting for tests on one machine (the joined suite gives 0.05 s), the default unchanged |
| `TICK_SECONDS` | `run_loop.py` | 1 s | The run loop's sleep between two looks at the printer and at the relay's answers, and the longest piece of a delivery job's wait; `run --tick-seconds SECONDS` (above zero) replaces it for one run, a setting for tests on one machine (the joined suite gives 0.02 s), the default unchanged |
| `RelayClient.HELD_SYNC_TIMEOUT` | `relay_client.py` | 75 s | How long a held sync waits for its answer |
| `RelaySettings.held_wait_s` | `contract.py` | 55 s | How long the relay holds an idle connector's sync that asks to be held |
| `EXCHANGE_INTERVAL` | `run_loop.py` | 6 s | How often the connector asks to trade its pairing code for a token, the fastest the relay's ten offers a minute from one address allows; a `429` is waited out for its `Retry-After`. Every person's connector offers every six seconds: `run --pairing-offer-seconds SECONDS` (above zero) replaces it for one run, a setting for tests on one machine that `--help` does not show (the joined suite gives 0.05 s, with the relay's ten offers a minute from one address raised by the front server's `PENGUIN_RELAY_RATE_LIMITS`) |
| `FIRST_WAIT_S`, `RATIO`, `CEILING_S`, `SPREAD` | `retrying.py` | 1 s, 1.414, 60 s, a tenth | The first wait after a failure, the growth of each wait after it, the longest wait and each wait's random spread either way ([Retrying](#retrying)); `run --retry-seconds SECONDS` (above zero) replaces the first wait of the run loop's retries for one run, a setting for tests on one machine (the joined suite gives 0.05 s), the default, the ratio and the ceiling unchanged |
| `LOG_EVERY`, `IDLE_LOG_EVERY` | `run_loop.py` | 1 min, 10 min | How often the connector repeats a waiting line, and its idle line |
| `STALE_AFTER_SECONDS` | `deliveries.py` | 40 s | A connector not heard for longer than this makes the report stale; the default of `RelaySettings.stale_after_s`, which the front server sets only when its `PENGUIN_RELAY_STALE_AFTER_S` is given |
| `PRINTER_QUIET_SECONDS` | `deliveries.py` | 60 s | A printer silent this long, past the gate, makes the report stale |
| `END_SETTLE_SECONDS` | `deliveries.py` | 15 s | A print shown ended other than finished, with no sign of a stop, is held this long for a cancelling code that comes after the end ([How a print ended](#how-a-print-ended)); the default of `RelaySettings.end_settle_s`, which the front server never sets |
| `PRINT_VANISH_SECONDS` | `deliveries.py` | 2 min | Reports of the print not under way, before `delivery.print_vanished` |
| `RESTORED_VANISH_SECONDS` | `deliveries.py` | 5 min | The same, for a print taken up from its record after a restart, its start command said sent, until this process has seen it under way: the printer has the connector's `START_SETTLE_SECONDS` to show a print whose command went just before the restart |
| `OUTCOME_UNKNOWN_AFTER_SECONDS` | `deliveries.py` | 24 h | Continuous staleness past the gate, before `delivery.outcome_unknown` |
| `FINAL_TTL_SECONDS` | `deliveries.py` | 24 h | How long the engine keeps a final report in memory (the record keeps it a day after the end, `record_keep_s`) |
| `STATUS_ONLINE_SECONDS` | `relay.py` | 2 min | A printer status older than this refuses a send in the engine (the Relay says `delivery.connector_silent` from `online_s` first) |
| `JOB_PENDING_TIMEOUT_SECONDS` | `relay.py` | 3 min | A job not collected, before `delivery.job_not_picked_up` |
| `JOB_HANDED_OUT_TIMEOUT_SECONDS` | `relay.py` | 15 min | A collected job that has not reached the start gate, before `delivery.job_not_confirmed` |
| `RECORD_TTL_SECONDS`, `STATUS_TTL_SECONDS` | `relay.py` | 24 h | A printer's engine record, and its status, untouched this long go |
| `SWEEP_EVERY_SECONDS` | `relay.py` | 1 min | The most often the engine's sweep of old records runs (from the Relay's `tick`) |

The Relay's own times and rate limits are `RelaySettings`' fields (`contract.py`): its
round every 5 s (`tick_s`), online within 2 min (`online_s`), the records kept a day after
the end (`record_keep_s`), and the limits of [Limits on the rate of requests](#limits-on-the-rate-of-requests).

**Stopping.** Ctrl-C ends every wait of the run loop and of the job thread at once. A job
in flight ends at its next wait, unacknowledged, and its file is never started by that
run: a partial upload is removed, and the next run takes the job up from what the relay
and the printer say. The first interrupt stops the connector and any more are ignored, so
Ctrl-C pressed several times, or sent at once to the connector and to whatever started it,
ends its log with `stopping` all the same.

### Retrying

The design of Sun 2026-12-06 sets one policy for retrying in every part of PenguinSlicer
([its section "Retrying: one policy"](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy)).
A **retry** is a request made again because it failed; a poll of a healthy thing on a timer
(a tick, a sync on its rhythm, the pairing offer) is not one. The connector's figures are in
one module, `retrying.py`, and nowhere else:

| Name | Value | What it is |
|---|---|---|
| `FIRST_WAIT_S` | 1 s | The wait after a request's first failure |
| `RATIO` | 1.414 (the square root of two) | Each wait is the one before it times this, so the waits double every second failure |
| `CEILING_S` | 60 s | The longest wait; from there a retry every 60 s |
| `SPREAD` | 0.1 | Each wait lengthened or shortened by up to this share of itself, at a draw from the injected random source (`spread(wait, draw)`: a draw of 0 shortens by a tenth, 0.5 leaves the wait as it is, 1 lengthens by a tenth) |
| `MOST_ATTEMPTS_A_MINUTE` | 12 | The most attempts one failing request may make in any 60 s |

`next_wait(wait)` gives the wait after the next failure, so the waits are 1, 1.414, 2, 2.83,
4, 5.66, 8, 11.3, 16, 22.6, 32, 45.3, then 60 s for ever. One failing request makes at most
ten attempts in any 60 s, with every draw at its shortest; at the ceiling, two at most.

| Retry | Where | Ends |
|---|---|---|
| The run loop's requests of the relay: the sync (held or not), the pairing offer, progress (`_fail`, `backoff`, `backoff_until`) | `run_loop.py` | Never; a success starts the waits again from the first |
| An acknowledgement the relay did not receive (`pending_acks`, its `wait` and `due`) | `run_loop.py` | When the relay answers, or the connector is unpaired |
| Telemetry's requests (`_wait_after_failure`) | `telemetry.py` | Never; an accepted request starts the waits again from `FIRST_WAIT_S` and the next request is `EVERY_S` (10 s) later |
| The download of the sliced file (`_fetch_wait`) | `run_loop.py` | Three answered failures (`DOWNLOAD_ATTEMPTS`), or ten minutes with no answer (`GATE_WAIT_SECONDS`) |
| The upload to the printer | `run_loop.py` | Three attempts (`UPLOAD_ATTEMPTS`) |
| The start gate (`_gate`) | `run_loop.py` | Ten minutes with no answer (`GATE_WAIT_SECONDS`) |

The run loop's retries start from `retry_seconds` (`run --retry-seconds`, `FIRST_WAIT_S` by
default); telemetry's from `FIRST_WAIT_S` always. A retry's wait never brings forward what
keeps a rhythm of its own: the pairing offer is made at most every `EXCHANGE_INTERVAL`
(6 s), and a relay that does not hold is synced at most every `SYNC_INTERVAL` (5 s) when
nothing changes. A `429` is waited out for its `Retry-After` and grows no wait.

The printer's connection is not one of these: the printer library's MQTT client (paho-mqtt
2.2.0) reconnects by itself, from a wait of 1 s doubling to 120 s, its defaults
(`_reconnect_min_delay`, `_reconnect_max_delay`, unset here), with no spread and no end;
`printer.py` only reads that delay to report it.

**The relay's limits hold.** One failing request makes at most ten attempts in any minute:
under the 120 syncs, the 60 of the start gate, the acknowledgement and the ping together
(both of those failing side by side make twenty), and the 30 downloads from one address.
The pairing offer stays at one every six seconds, ten a minute, the relay's count for one
address. Telemetry, sent every 10 s while accepted and retried from 1 s once it fails,
makes at most eleven requests in any minute, under the relay's twelve for one connector;
the test runs the real `Telemetry` against the relay's own `RateLimiter` and none is
refused (`tests/test_retrying_within_the_relays_limits.py`).

Required tests: the sequence to 60 and on, the spread at its two ends and its middle, and at
most 12 attempts in any 60 s whatever the draws (`test_connector_retrying.py`); the sync's
waits to the ceiling with no end, a success starting them again, the offer kept at six
seconds, `--retry-seconds` replacing the first wait (`test_connector_run_loop.py`); the
acknowledgement's waits to the ceiling with no end, the download's, the upload's and the
start gate's waits (`test_connector_job_flow.py`); telemetry's first two waits
(`test_connector_telemetry.py`); and the relay's limits above.

An acknowledgement the relay did not receive is queued and sent again with these waits
until the relay answers. A `404` is final only
when it is the relay's own answer (JSON, `{"error": "unknown job"}`); a `404` from anything
else (a hosting platform's "application not found" page, a proxy) is a link fault and is
retried, at the acknowledgement, the start gate and the pairing exchange alike.

## What the printer's report means

**The connector reads of the printer's report only its main state** (`gcode_state`), for
its own three rules: the start gate (whether a print is going when a job arrives and just
before its start), the hold of a start ([How a start is decided](#how-a-start-is-decided))
and whether the printer is free for a send. `PRINTER_VALUES` in
`connector/penguin_delivery_connector/printer.py` is the one table, from each main state to
its class; a test checks that the table below names each. Nothing else moves a class: not
the stage (`stg_cur`), not an error of the print (`print_error`), not a health report
(`hms`) of any level. An idle printer is idle whatever stands on its screen, and a paused
print is paused whatever paused it. What a fault weighs, whether a print waits for a
person, the stage's name and every word about the printer are meaning, and meaning is the
relay's: it reads them from the printer's report, which the connector passes on as
reported ([The printer's report](#the-printers-report)). The snapshot still carries the
stage's number and the figures as numbers (`stage_code`, `percent`, `remaining_min`,
`layer`, `layers`) for a relay that lists no ability.

| Main state | `state` | Class |
|---|---|---|
| `IDLE` | `idle` | no print |
| `PREPARE` | `running` | going (a print in its first seconds) |
| `RUNNING` | `running` | going |
| `PAUSE` | `paused` | waiting (never an end) |
| `FINISH` | `finished` | ended well |
| `FAILED` | `error` | ended badly |
| `UNKNOWN` | `unrecognised` | unrecognised as a whole (the library's own placeholder) |
| a value not listed | `unrecognised` | unrecognised as a whole (the raw value is kept in `unrecognised`) |
| missing, `null` or empty | `unrecognised` | unrecognised as a whole, whatever else the document says (`unrecognised` says "no main state (gcode_state) reported yet"); never free, and the connector asks for a whole report and waits |

The main state is read in any case (`running` is `RUNNING`). The stage's names and labels,
what to do at the printer and the weight of a fault are tables of the relay's.

**What each class means for a send.** A printer with no print, or whose last print ended
(well or badly), is **free**: the relay accepts a send, and the connector starts it on a
fresh report (step 3 above). A printer that is going or paused is busy: the
relay refuses a send (`delivery.printer_busy`, `delivery.printer_paused`), and a connector
that finds it so fails the job with `delivery.printer_busy_at_start`. An unrecognised main
state refuses a send with `delivery.printer_state_unrecognised` (the raw value in
`detail`; retryable) and fails a job that arrives with
`delivery.printer_state_unrecognised_at_start`. A followed print under an unrecognised main
state is never ended by it: its report keeps its last figures, names the value in
`unrecognised` and is marked stale, so the caller can stop following it. The relay refuses
a send for any snapshot `state` it does not know, too.

No sentence built from the printer's figures ever shows a figure that is missing: a part
of a message that names one (a percent, a name, minutes, seconds) is left out when it is
not known (`fill` in `errors.py`; a test renders every message with no figures).

The name a printer gives a print it was not sent from PenguinSlicer reaches no sentence: a
refused send names the print only when the printer's file name carries the id of a delivery
job of this printer (`PrinterRelay._own_print_name`), and `delivery.printer_busy_at_start`
and `delivery.start_other_file` name no print (`relay/tests/test_relay_errors.py`:
`test_the_printers_own_name_for_a_print_reaches_no_sentence`). The connector's `detail`,
evidence for support, may still hold it.

### The printer's report

The connector passes on the printer's `print` object in every sync as `printer_report`,
merged from the printer's messages by its own merge (`printer_report.Merged`, in
`connector/penguin_delivery_connector/printer_report.py`): each message's `print` object
merged in, objects key by key at every depth, lists replaced whole, anything that is not a
JSON object with an object `print` passed over, NaN and the infinities kept as `null`, and
the merge started again at each connection to the printer. The merge is the connector's
because the relay sees only what a sync carries and the printer's messages can be turned
off, and because the printer library merges one level deep, which loses the list of AMS
units when a message carries part of `ams`. *Believed, not yet seen from the H2S:* that a
message carries part of `ams` (only `tray_now`, say), the spec's table "What is not yet
seen from the H2S"; the merge keeps whatever arrives, so either form needs no change here.
Seen Sun 2026-12-13: every status report of an AMS print carried `ams` whole; a partial `ams`
still believed.

The report is passed whole up to `printer_report.LIMIT`, 49,152 bytes as the relay client
sends it, with `printer_report_cut: false`; past it, only the contract's keep list
(`printer_report.KEEP`), with `printer_report_cut: true`, and a kept key that alone would
take the report past the bound, or that cannot be written as JSON, is left out too, so the
sync always goes. A cut is said once in the log file and in telemetry
(`printer_report_cut`, with the whole report's size in `bytes`), and again only after a
report has fitted. With no word from the printer (`state` `unreachable`) the report is
`null`. A library with no message hook (a stand-in) passes on the library's own report.
*Believed:* how large the H2S's merged report is; T9.0 of the plan writes it down from the
log. The connector lists the ability `fault_codes`.

The connector reads the printer's main state (`gcode_state`) alone, to know whether a print
is going, finished or failed; what a fault weighs, the stage's name and whether a print
waits for a person are read by the relay from this report.

### The relay's reading of the printer's report

A sync that carries `printer_report` (a connector that lists `fault_codes` always sends it,
`null` before the printer's first message) is read by `printer_reading.read` in
`relay/penguin_delivery_relay/printer_reading.py`; a sync without the key is a connector of the
previous version, shown as it reports. The relay keeps the report up to 49,152 bytes as compact
JSON (`MAX_PRINTER_REPORT_BYTES`), never shows it and never logs it.

**Every reading is a table in that one module, and every row is believed but those marked
seen** (the spec's table "What is not yet seen from the H2S"; the log of the H2S held no
printer message when this was built, and the first idle log, of Sat 2026-12-05, showed the
rows marked seen), so a calibration from the log corrects data, not code:

| Table | Reads | Believed from |
|---|---|---|
| `STAGES` (rows of `Stage`: `name`, `words`, `kind`, `mark`), `STAGE_CLASSES`, `WAITING_STAGES`, `stage_class`, `class_of_name` | `stg_cur`: a stable name and words, the stage's class (`preparing`, `printing` or `waiting_for_person`; `WAITING_STAGES` is the last class's numbers) and its mark | 0 to 35 the printer library's stage table, the connector's table before PR-9 word for word but 29, now `preparing_chamber` "Preparing the chamber" (a guard test holds them); 29, 13, 4, 8, 14, 1, 3 and 0 seen Sat 2026-12-05 on the H2S's first real print; 36 to 77 believed from Orca and Bambu Studio, 82 from ha-bambulab ([the research](../docs/research/2026-12-05-bambu-printer-messages.md)) |
| `NO_STAGE` | `stg_cur` values that are no stage, in any main state: -1 and 255 | -1 seen Sat 2026-12-05 (idle in `FINISH`, the first 8 s of a print in `PREPARE` and `RUNNING`, its last report in `RUNNING` and its `FINISH`); 255 believed (the P1 and A1 idle, ha-bambulab) |
| `UNCHANGED_IGNORED`, `PASS_ON_EVERY_S` | not a reading of a report but the connector's filter of the printer's messages ([Printer messages](#printer-messages)): the paths whose change alone leaves a message out, and the interval | seven temperatures seen Sat 2026-12-05; `print.wifi_signal` believed |
| `MAIN_STATES` (each with its mark), `PAUSED_MAIN_STATES` | `gcode_state`, for the wait only | `PREPARE`, `RUNNING` and `FINISH` seen Sat 2026-12-05; `IDLE` seen Sun 2026-12-13, in an idle printer before a send; the rest Orca's source |
| `FAULT_FIELDS` | the fields looked up as an error of the print: `print_error` | 0 seen through a print and at its end, Sat 2026-12-05; a fault believed from Orca's source |
| `END_FAULT_FIELDS` (each with its form and mark), `end_fault`, `fail_reason_key` | the fields an ending's code is looked for in, in order, read only for how a print ended: `print_error`, then `fail_reason`, a text of decimal digits (`"0"` none, `"50348044"` 0300-400C); never for a print's fault while it goes, never for a printer notice | `fail_reason` seen for a stop (0300-400C, standing after `print_error` cleared, about 18 h 44 min, in the hosted log of Sat 2026-12-05 to Sun 2026-12-06); believed for a failure, never seen at the real printer |
| `SERIOUS_LEVELS` | the levels of a health report (`hms`, `{attr, code}`) that count: 1 and 2; standing while no print goes, the printer notice ([The last print's ending](#the-last-prints-ending-and-the-printer-notice)) | the connector's levels before PR-9; a level 3 report seen standing all day on a usable printer (0500-0200-0003-000A, Sun 2026-12-06) and never a notice; a level 2 seen once while idle, for 10 s (07FF-2000-0002-0004, Sun 2026-12-06 13:31 PT), a notice believed |
| `FIGURES` (each with its mark) | `mc_percent`, `layer_num`, `total_layer_num`, `mc_remaining_time`, each an integer in its range; a layer count of 0 is not known | seen Sat 2026-12-05 |
| `MODEL_IDS`, `SERIAL_PREFIXES`, `model_name` | not the report but the sync's `printer.model` and `printer.serial`: the model's name, by its model id, else by the serial number's first three characters | believed, every row: Orca's model ids; `093` the H2S by Orca's fault table, the others community lists |

**Preparing or printing.** The delivery job's stage after the start's acknowledgement is
`preparing` (`Delivery.started`) until `Seen.printing_begun` holds: a stage of the class
`printing` among `printer_stages_seen`, or a layer of at least 1 among figures given; then
`printing` for the rest of the print, a stage of the class `preparing` between layers or no
stage at the end included. A wait returns to whichever it was. A connector that passes on no
report goes to `printing` from its first report. `preparing` keeps `fraction` 0.10 (the
printer's percent while it prepares is the slicer's estimate of time behind it, 27 at layer 0
on the H2S) and gives `expected_s`. A finished print ends `done` with stage `printing`. After
a restart the job is `printing` when its record's marks hold a stage of the class `printing`,
else `preparing`. The printer object's `state` is `preparing` for a delivery job's
`preparing`, and for a print at the printer while `printing_begun` does not hold; `heating`
is no longer sent.

A value or a form the tables do not know reads as not known and writes one
`printer_report_unread` line, with `group`, `connector`, `path` (`print.stg_cur`, `print.hms`,
`print.hms[]`, …) and `value` cut to 60 characters, at most once an hour for each printer and
path (`Unread`).

**The fault** (`printer_fault`, `{"code", "message", "kind"}`) is the error of the print when
set, else the most serious health report; its words come from the fault tables (`faults.py`)
by the serial number's first three characters, `null` when no table holds them. A print waits for a person when its main state is a pause or its stage a waiting
stage; then it carries the fault and `errors.AT_THE_PRINTER`, and no `expected_s`. An idle
printer is `free` whatever its reading; a health report of level 1 or 2 standing on it is the
printer notice, a caution, and a send is never refused for it
([The last print's ending and the printer notice](#the-last-prints-ending-and-the-printer-notice)).
`Reading` also carries `end_fault` (the ending's code, from `END_FAULT_FIELDS`), `health`
(every health report standing, as `Fault`s with their levels) and `given` (`gcode_state`,
`print_error` and `fail_reason` as the report gave them, for the `printer_ending` line).

**Only this print's figures.** The relay keeps the first percent and layer it reads after the
start was allowed (`figures_first`, each at the first reading that holds it, so a report still
being merged that holds only one leaves the other to come), and gives the figures once the
printer, showing this print, reports a stage of the class `preparing` at layer 0 or none (a
layer above 0 beside it may be the previous print's) (`Seen.take`: the print
file's `M73 P0 R<minutes>` stands at its head, before the start instructions claim a stage;
seen Sat 2026-12-05, where the figures were the print's own 8 s before its first stage), or
once the percent is above zero and differs from its first value, or the layer is at least 1,
below the layer count and differs from its first value (`this_prints`, one function; a figure
whose first value is not yet read is not compared); from then on for the rest of
the print (`figures_given`), each figure as the printer sends it, 0 included. A stage is
marked in `printer_stages_seen` once the printer shows this print in it, stages of the class
`waiting_for_person` and no stage aside. The three marks are written to the delivery
job's record, so a restart loses none; for a print not sent from PenguinSlicer they are in the
relay's memory, begun again at a new print (another file, or going after not going) and after a
restart. Every `delivery_stage` line of a wait, a stop or a failure, and every `delivery_ended`
line but a print that finished, carries `printer_codes`, the printer's codes at its last report.

When a print ends badly at its start, the connector's acknowledgement names the printer's
fault fields as it reported them (`printer error: print_error 117473297; hms [...]`, the
same text in the field `error`), and the log's detail of a picture names them as
`faults ...`.

### The nozzle and the filament sources: the relay's reading

Built in PR-13 (T13.2). Two more readers in `printer_reading.py`, read at each sync into
`Reading.nozzle` and `Reading.sources`. **Every row of their tables was believed when built**
(from Orca's source, which does not say which form the H2S sends; the log held no printer
message then), and each reader takes both believed forms: a form it does not know reads
as nothing, with a `printer_report_unread` line, never a failure. The column "Believed"
below says which rows the H2S has since shown; the calibration run with an AMS 2 Pro of Sun
2026-12-06 is in [what the H2S sends](../docs/orchestration/printer/h2s-messages.md#an-ams-2-pro-read-on-sun-2026-12-06).

| Table | Reads | Believed |
|---|---|---|
| `PLAIN_DIAMETER`, `PLAIN_TYPE` | the plain form: `nozzle_diameter`, `nozzle_type` | Orca's source |
| `NESTED_DIAMETER`, `NESTED_TYPE`, `EXTRUDER_STATE_SHIFT`, `EXTRUDER_STATE_MASK` | the nested form, which wins when present: the current extruder (bits 4 to 7 of `device.extruder.state`, else the first) and its nozzle now (`hnow`) in `device.nozzle.info` | Orca's source |
| `FLOW_LETTERS`, `FLOW_TYPE_CHARS`, `FLOW_LETTER_AT` | the flow from a four-character type's second character (`S`, `A`, `X` standard; `H`, `E`, `U`, `B` high flow); a plain name such as `hardened_steel` gives no flow | Orca's source |
| `FLAG3_HIGH_FLOW` | `flag3` bits 10 to 12: set says high flow; clear says nothing, never standard | Orca's source |
| `UNIT_KINDS` | each kind of AMS unit: its `info` kind, unit numbers, slots, where a slot's presence bit is (`tray_exist_bits` from bit `unit * 4 + slot`; for an AMS HT unit, 128 to 135, `tray_exist_bits` from bit 16, `ams_exist_bits` saying only whether the unit is there) and whether a start can name it (held to the contract's `filament-source-places.json` by a test) | Orca's source (`DevFilaSystem.cpp`, v2.4.2 and main); `ams_2_pro` seen Sun 2026-12-06 on the H2S (`info` hexadecimal text, low four bits 3; unit 0; four slots; `tray_exist_bits` hexadecimal text from bit 0), and a start naming unit 0 slot 0 (`use_ams` true, `ams_mapping` `[0]`) seen Sun 2026-12-13; other slots and units believed |
| `TRAY_NOW_*`, `SNOW_*` | the loaded source: the current extruder's `snow` (unit in bits 8 to 15, 254 and 255 the external spool, 0xFFFF nothing) when the report holds it, else `ams.tray_now` (255 nothing, 254 the external spool, 128 to 135 that unit, else unit `n >> 2` and slot `n & 3`) | `snow` before `tray_now` seen Sat 2026-12-05: the H2S with no AMS sends `snow` 0xFF00 beside `tray_now` `"0"`; Orca lets `snow` win. Seen Sun 2026-12-06 with the AMS: `snow` 0xFFFF and `tray_now` `"255"` with nothing loaded, `snow` 0 to 3 for unit 0's slots while it fed them, and `tray_now` `"0"` beside `snow` 0xFF00 with the AMS fitted and the external spool loaded. `tray_now` 254 and the AMS HT's values still believed; a print's own loading seen Sun 2026-12-13: `tray_tar` and `star`, then `snow`, then `tray_now` naming the slot in the change of filament, and all back to nothing in the last layer |
| `MATERIAL_FIELD`, `COLOUR_FIELD`, `SPOOL_NAME_FIELD`, `IDENTIFIED_FIELDS` | a slot's `tray_type`, `tray_color`, `tray_sub_brands`, and whether `tray_uuid` or `tag_uid` says its tag was read | Orca's source. Seen Sat 2026-12-05 for the external spool (`vir_slot[0]`) and Sun 2026-12-06 for AMS slots, spools without a tag: `tray_type` as set on the printer's screen (the printer fills `PLA` by itself when it first feeds one), `tray_color` RRGGBBAA with alpha `FF`, `tray_sub_brands` `""`, `tag_uid` and `tray_uuid` all zeros. A material set on the screen is read as a tag's is: `identified` only says whether a tag was read. A tagged spool, its name and a colour of "none" still believed |
| `PROFILE_ID_FIELD` | a slot's `tray_info_idx`, the id of the filament profile the printer reports for the spool | Seen Sun 2026-12-06 for spools without a tag: `GFG60` once PETG was set on the screen, `GFL99` for PLA the printer filled by itself, `GFA05` for a slot set earlier; `GFG99` for a slot set on the screen to Generic PETG (Sun 2026-12-13). A tagged spool's believed to be its own profile's |

An AMS slot that sends only its `id` and `state` (an empty slot, `state` 0 and its presence bit
clear; or a spool in whose material is not yet set, `state` 9 and its bit set) is read as
empty: seen Sun 2026-12-06. The colour of a spool without a tag is the printer's colour for
its slot or one set on the printer's screen, and the report holds nothing that tells the two
apart, nor from the PLA the printer fills by itself; the page marks a spool not
`identified` as not read from the spool. `tray_info_idx` (`PROFILE_ID_FIELD`), the id of the filament profile the
printer reports for the spool, is read as `Source.profile_id`, cut to 16 characters: seen
`GFG60` for the spools set to PETG on the screen (PolyLite PETG in the table of filament
profile names; Generic PETG is `GFG99`), `GFL99` where the printer filled PLA by itself. A
spool's other fields the reading does not take (`tray_id_name`; `remain`, -1 without a tag;
`state`; the unit's `humidity`, `humidity_raw`, `temp` and its drying fields) are recorded in
the same place.

The diameter is read from a number or a text that is wholly a number, rounded to 0.01 mm
(`0.6000000238418579` is 0.6); `"0.6mm"` is not read. The external spool comes from
`vir_slot` when present, else `vt_tray`, and is never empty. An AMS slot is empty when it has
no `tray_type`, or its presence bit is reported and unset; a slot the report does not hold
(the list of units not yet received after a reconnection) is not listed, and never read as
empty. A unit of a kind `UNIT_KINDS` does not list is kept with no kind, and cannot be
chosen. Material is cut to 16 characters and the name to 40, cleaned as a snapshot's text;
the colour is `#RRGGBB` from six or eight hexadecimal digits, else `null`.

The printer object's `nozzle` and `filament_sources` are filled only while the connector is
online and has sent a printer's report; offline, both are `null`. A **calibration run** (the
owner's prints at the H2S, read from the log) corrects these rows, never code.

*Tests:* `relay/tests/test_relay_printer_reading.py`.

### What the plate needs, and the filament source: the relay's half

Built in PR-13 (T13.3) and PR-14 (T14.1), in `plate_fit.py`, one function for each rule, so
that the status's verdict and the send's refusal are the same answer.

- *The nozzle,* `nozzle_refusal(needs, nozzle)`: refused `delivery.nozzle_mismatch` when the
  printer reports a diameter and the plate needs another (both rounded to 0.01 mm), or
  reports a flow and the plate needs another; what either side lacks is not checked. The
  sentence names both: "This plate was sliced for a 0.6 mm high-flow nozzle; the printer
  reports a 0.6 mm standard nozzle." Checked at the send after `delivery.job_in_flight`.
- *The choice,* `choices(needs, sources, can_choose=)`: preselected, among the sources that
  can be chosen, the loaded one of the plate's material, else the first AMS slot of it, else
  the external spool of it, else none. Materials match equal after trimming and
  upper-casing, and nothing looser: the plate's material is its filament profile's
  `filament_type` and the printer's is `tray_type`, the same vocabulary of filament types,
  so `PETG` matches `petg` but not `PETG-CF` (a type of its own in the profiles). Bambu's
  PETG HF profile says `PETG`; that the printer's `tray_type` for it is `PETG` too, the "HF"
  only in the spool's name, is believed (the simulated printer's scenarios assume it). A
  material set on the printer's screen counts as a tag's: `identified` plays no part in the
  choice or the warnings. A choosable source gets a warning, what is wrong and then what to
  do, only when its material is not the plate's ("The printer reports this spool as PLA,
  but the plate was sliced for PETG. Load PETG, or correct the material on the printer's
  screen.") or none is reported ("The printer reports no material for this spool. The plate
  was sliced for PETG. Set the spool's material on the printer's screen."); the same for the
  external spool and an AMS slot, with a tag or without. A source of the plate's material is
  a match whatever its filament profile (the owner, Mon 2026-12-07: profiles of one material
  are interchangeable here; the H2S's spools set to PETG report PolyLite PETG, `GFG60`, beside
  the default's Generic PETG, `GFG99`). Polymaker G-Flex PETG (`PMPE20`) is the one case
  where they are not: its plates print at 245 °C where Generic PETG's print at 255 °C, and the H2S's list of
  filaments has no entry for it, so its spool is set on the printer's screen to some PETG
  entry. Nothing is built for it and the rule stays as it is
  ([the design of Sun 2026-12-13](../docs/specs/2026-12-13-g-flex-petg-filament-design.md#the-send-step-and-the-g-flex-spool)):
  a G-Flex slot set to Generic PETG (`GFG99`) would be preselected first for every ordinary
  Generic PETG plate, as the only source of that plate's own profile, and printed at 255 °C,
  15 °C over Polymaker's range; so the G-Flex slot is set to a PETG entry that no
  configuration profile uses (any but Generic PETG). Set so, it is one PETG source among the
  others. After a print from the AMS the H2S unloads the slot in the last layer, so nothing
  stays loaded (seen Sun 2026-12-13,
  [what the H2S sends](../docs/orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)):
  an ordinary PETG plate preselects the first PETG slot in order, and the G-Flex slot only when
  it comes first or is loaded by hand; a G-Flex plate, whose `PMPE20` no source reports,
  preselects by the same order. While G-Flex PETG is in the AMS, the user checks the preselected source at
  every send; the line `send` ([the line of a send](#the-line-of-a-send)) shows how often the
  preselection was changed. The material comparison still tells a filled PETG
  from a plain one: every carbon- or glass-filled PETG profile of the catalog reports a
  material of its own (`PETG-CF` for Bambu PETG-CF and Generic PETG-CF; the catalog holds no
  glass-filled PETG), held by the slice service's
  `test_every_filled_petg_profile_reports_a_material_other_than_petg`. The profile only
  orders the preselection (`_same_profile`: the plate's `PlateNeeds.filament_id` equal to the
  source's `profile_id` after trimming and upper-casing): the order above is taken first among
  the sources of the plate's own profile, then among every source of its material. Each
  source object's `profile` is `profile_name(source)`, the source's id looked up in
  `PROFILE_NAMES`, `null` for an empty slot or an id the table does not hold.
  `PROFILE_NAMES` is read from `filament_profile_names.json` beside `plate_fit.py`, a copy
  of the contract's
  [table of filament profile names](../contracts/sliced-file.md#filament-profile-names)
  that `test_the_relays_table_of_profile_names_is_the_contracts` holds to it; copy the
  contract's file over it when the slice service rewrites it. A warning never refuses and
  the page never turns Send off for one: a user may know a slot's label or colour is wrong. A source
  can be chosen when it is not empty and its unit's kind is one a start can name; with a
  connector that does not list `filament_sources`, only the external spool can be, every
  other source's `reason` being "The printer connector cannot start a print from this unit.".
- *The send,* `send(asker, sliced_file, print_from=None)`: after the nozzle,
  `source_refusal` refuses, in the contract's order, `delivery.filament_source_gone` (the
  printer does not report it), `delivery.filament_source_empty` and
  `delivery.filament_source_unnamable`; naming the external spool is never refused. A
  warning never refuses. The delivery job and its record carry `print_from` and `needs`,
  each left out when unset, and a restart restores `print_from`. `wire_job` gives the job's
  `print_from` only to a connector that lists `filament_sources`.
- *The build plate* ([the design](../docs/specs/2027-01-01-build-plate-design.md)), built Fri 2027-01-01: `plate_fit.build_plate_refusal(needs, can_name=,
  connector_name=)`, after the nozzle and before the source, in the send and in `for_plate`. A plate sliced for
  another build plate than Textured PEI (`other_build_plate`) is refused `delivery.connector_needs_restart`, its
  variant `build_plate`, for a connector heard from that does not list `build_plate`. The word goes into the job
  (`claim_job`) and into the record's `needs`, from which a restart restores it, and `wire_job` gives it only to a
  connector that lists the ability. Textured PEI is named in none of them, so any connector prints it. Each connector writes the word as the start's
  `bed_type` (`printer.start_message`; `printer_values.rs`, `TEXTURED_PEI` when the job names none). Tests: `test_relay_build_plate.py`,
  `test_start_message.py`, `test_connector_filament_source.py`, and the Rust `run_loop/tests/jobs.rs`.
- *A printer that draws from another source,* `source_used`: once the start was sent and the
  printer's stage is `printing` or a layer is printed, the loaded source the report shows is
  compared with the one named; when they differ, one `filament_source_not_used` line
  (`delivery`, `connector`, `named`, `loaded`), at most once for a delivery job in a
  process. Nothing a user sees changes. The H2S drew from the slot named, unit 0 slot 0, on
  Sun 2026-12-13; other slots believed; this line is how the log tells.

*Tests:* `relay/tests/test_relay_plate_fit.py`, `test_relay_filament_sources.py`,
`test_relay_service.py`.

#### The line of a send

Every `send` line (accepted, repeated, or refused with 409) names six more fields,
`Relay.SEND_CHOICE_FIELDS`, each `null` where it has nothing to say
([the contract's table](../contracts/relay-caller.md#the-line-of-a-send)): `needs` (the
record's `needs_object` with `filament_id`), `sources` (each source of the reading's
`sources` as `place`, `material`, `profile_id`, `identified`, `loaded` and `can_choose`, the
last `_why_not(...) is None`), `nozzle` (`nozzle_object`), `preselected`, `print_from` and
`changed`. `plate_fit.send_choice` makes them; `preselected` is `choices(...).print_from`,
the one rule the printer object's `for_plate` uses, from the same reading
(`Relay._reading`: the paired connector's last report and whether it lists
`filament_sources`). It is worked out once, before the refusals, after the limit on
changes; a repeat works it out too. The reading is the last report whether or not the
connector is still online, which is what the send's own `source_refusal` reads; the printer
object shows no sources while offline, so a send refused `delivery.connector_silent` may log
sources the page did not show. `print_from` is `place_of(print_from)`: a value of another
shape (refused `delivery.filament_source_unnamable`) reads `null`. Places count from 0 as the
printer's report does: unit 0 slot 1 is the slot users call slot 2. No colour and no
spool name are written. `Relay._send_choice` never raises: a fault writes the six `null` and
a `send_choice_failed` line (`group`, `user_key`, `slice`, `error`, `trace`) and the send is
answered as it would have been. The line is written by `_log_send` through `log_fields`, so
its six nulls stay while its other unset fields are left out as in every line; a `429` line
(`_limited`) carries none of the six.

*Tests* (`relay/tests/test_relay_send_line.py`): the AMS of Sun 2026-12-13 (unit 0: places 0,
2 and 3 PETG `GFG60`, place 1 PETG `GFG99`, nothing loaded, a 0.4 mm standard nozzle) with a
Generic PETG plate (`GFG99`) sent to place 0 reads `preselected` place 1 and `changed` true,
and sent to place 1 `changed` false; the accepted, repeated and refused lines hold exactly
their keys, the shape of `contracts/examples/relay-caller/log-line-send.json` and no colour
or spool name; a connector that passes on no report gives `sources`, `nozzle` and
`preselected` null and the send accepted; a send with no paired printer is refused as ever
with nulls; a fault in `send_choice` changes no answer.

### Printed files removed from the printer: the relay's half

Built in PR-12 (T12.1). The acknowledgement's `printer_file` is checked by
`connector_app.printer_file_refusal` (a text of 1 to 255 characters with no `/`, `\` or
control character) and kept as given in the delivery job's record (`Relay.keep_printer_file`,
written with the acknowledgement's moment, so a repeated acknowledgement after a `503` keeps
it); a refused name is dropped with a `printer_file_refused` line giving the reason and never
the text. The relay has no copy of the rule that makes a name.

At each sync of a connector that lists `remove_files`, the relay first reads `removed`: each
name it names to that connector gets `file_removed_at` and a `printer_file_removed` line (a
write the store refuses is `record_write_failed` with `what` `file removed`, taken at the next
sync). Then `remove` names the files still to remove (`_files_named`): this connector's
delivery jobs on a printer `added`, in its configuration and in each of its record's
`moved_from`, that have ended, have a `printer_file` and no
`file_removed_at`, at most 20 (`MAX_FILES_TO_REMOVE`), oldest end first; left out when there
is none. A record is removed a day after its job ended, so a file not removed within that day
is never named again. A store failure while naming answers `503`.

*Tests:* `relay/tests/test_relay_remove_files.py`, and across the halves
`tests/test_plate_and_files_together.py`.

## Other Bambu Lab models

Built in stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
(unit 2M, Thu 2026-12-17, shipped Sat 2026-12-19), from
[sending to other Bambu Lab models' details](../docs/specs/2026-12-15-other-bambu-models-design-details.md).
Implements [Which printers are supported](README.md#which-printers-are-supported). The
relay's seam is `relay/penguin_delivery_relay/model_families.py`, called by the relay's
service; its reading of a report is in `printer_reading.py`. *Tests:*
`relay/tests/test_model_families.py`, `relay/tests/test_relay_model_calls.py`, and across the
halves `tests/test_model_refused_together.py` (a printer reporting no model, and one reporting
an unlisted model, each paired through the real connector, its send refused and nothing
uploaded or started).

### The family table

One table, `MODEL_FAMILIES`, keyed by family. Each family lists its models, each with its
own standing and the mark of that standing, and the family's nine facts (`FAMILY_FIELDS`),
each a `Fact(value, mark)`. A calibration run on one model corrects the family's facts and
that model's standing, as data, never the code around them. Marks: **seen** (at a real
printer, with when; the H2S but where another is named), **src** (Orca 2.4.2's files, believed for the printer), **post** (Bambu Lab's
blog of Mon 2025-01-20 naming Developer Mode for the X1, P1, A1 and A1 Mini), **guide** (a
third-party guide), **claim** (a community library or report).

| Fact | X1 | P1 | A1 | P2S | H2 |
|---|---|---|---|---|---|
| models and standing | X1 Carbon, X1, X1E: `believed` (post; X1E: Orca's profile only) | P1P, P1S: `believed` (post; a P1P's connection, login, reports and file port listing seen Thu 2026-12-31; a print sent to it that finished, its report then naming no file, seen Fri 2027-01-01) | A1, A1 mini: `believed` (post) | P2S: `slicing_only` (guide) | H2S: `seen` (Sat 2026-12-05 and Sun 2026-12-13) |
| `reports` | `whole` (claim) | `changes` (claim) | `changes` (claim) | not known | `whole` (seen) |
| `idle_stage` | -1 (claim) | 255 (claim) | 255 (claim) | not known | -1 (seen) |
| `needs_storage_card` | false (src) | true (src) | true (src) | false (src) | false (seen) |
| `start_address` | `store` (weakly believed: src, posts disagree) | `sdcard` (claim) | `sdcard` (claim) | not known | `store` (seen) |
| `upload_folder` | root (src) | root (claim; seen Thu 2026-12-31 at a P1P: no upload to `sdcard/` arrived) | root (claim) | not known | root (seen) |
| `whole_report_every_s` | 3 (src) | 300 (claim) | 300 (claim) | 300 (the safe figure) | 3 (src) |
| `screen_place` | "Settings, then LAN Mode" (guide) | "Settings, then WLAN" (guide) | "Settings, then WLAN, then LAN-only Mode" (guide) | "Settings, then LAN Mode" (guide) | "Settings, then LAN Only" (seen) |
| `fault_prefixes` | none (src) | none (src) | none (src) | 22E (claim, not opened) | 093 (believed) |
| `answers_model_question` | yes (claim) | yes (claim) | yes (claim) | not known | yes (seen Sun 2026-12-13) |

**The upload's folder and the start's address name one file.** On a P1 or an A1 the root of the
file port is the storage card, which the printer itself calls `/sdcard`: the file is put at the
root as `<name>` and started as `file:///sdcard/<name>`. Three programs used with these printers,
read Fri 2027-01-01, agree that the file goes to the root: bambuddy, bambu-printer-manager and
ha-bambulab. The last two start it with `file:///sdcard/`, bambuddy with `ftp://`. Orca's
`ftp_folder` `sdcard/` is the start's name for the card, not a folder of the file port.

**Every cell but the H2S's is believed**, except what its mark says was seen. `idle_stage` and `reports` are documentation:
`printer_reading.NO_STAGE` reads -1 and 255 as no stage for every model, and the connector's
merge takes both forms. The models with two nozzles have no family row:
`TWO_NOZZLE_MODELS` lists the H2D, H2D Pro and X2D, standing `two_nozzles`, neither read
for a send nor sent to ([the backlog entry](../docs/plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)).
What a record of real use shows for each believed reading is the table under "What a record
of real use would show" of [2M's build record](../docs/orchestration/before-other-teams/build/2M.md#what-a-record-of-real-use-would-show-for-each-believed-reading);
[First prints on a new model](../docs/user/pages/printer-models.md#first-prints-on-a-new-model),
a section of the documentation page on printer models, is what a person at such a printer
follows.

`printer_family(model)` gives the sync answer's `printer_family` for each printer,
`{"standing", "start_address", "upload_folder", "whole_report_every_s", "reports"}`, or
`null` for a model not known, two-nozzle or listed outside the catalog; a cell not known is
`null` (the P2S's `start_address`, `upload_folder` and `reports`). The connector holds no
family table of its own.

### The model's identity and its standing

A model is named in any form `printer_reading.MODEL_IDS` reads: its model id ("O1S"), its
short form ("H2S", the connector's) or the one form ("Bambu Lab H2S", the printer record's
and the printer object's; `MAKER` is "Bambu Lab "). The relay writes the record's `model` in
the one form for a listed model, and "Bambu Lab " before the text as the connector sent it,
cut to the record's bound, for any other (`_printer_heard`).

**The identity** (`printer_reading.model_identity(answer, serial)`, `ModelIdentity`): the
printer's answer to the model question first; the serial's first three characters
(`SERIAL_PREFIXES`, each row believed from community lists: `093` H2S, `094` H2D, `00M` X1
Carbon, `00W` X1, `03W` X1E, `01S` P1P, `01P` P1S, `030` A1 mini, `039` A1) only with no
answer. Both known and different: no model, and `disagrees`. An answer no table lists is
`unlisted`, cleaned and cut to 40 characters (`MAX_UNLISTED_CHARS`), and the prefix is not
read in its place. `model_marks()` gives the sync answer's `model_marks`, each prefix to its
short form, from which the connector names a model when the printer does not answer.

**The standing** (`model_standing(model, serial=None)`) is worked out from the printer
record's `model` alone at every answer, so a restart changes nothing; the serial is read only
when the record keeps no model (a paired-printer record of before, for a printer paired by
its address). It is the model's row's for a listed model (`seen`, `believed`,
`slicing_only`); `two_nozzles` for a model of `TWO_NOZZLE_MODELS`; `not_in_catalog` for a
model `MODEL_IDS` names but no family lists (the H2C, the A2L) and for a name no table
lists; `model_not_known` when no model is known or the answer and the prefix disagree. The
printer object's `model_standing` is never `null` (`printer_fields`: `model_not_known` with
no printer). A send is allowed for `seen` and `believed` only (`SENDABLE`).

**A sentence names the model** in the one form for a listed model, and for a model no table
lists as the record holds it: the relay wrote "Bambu Lab " before the connector's text, so a
printer reporting "Stand-in" is named "a Bambu Lab Stand-in" ("PenguinSlicer does not slice
for a Bambu Lab Stand-in yet."). The plate's model is compared in the one form, an unlisted
one by its text after "Bambu Lab ", case aside (`_same_model`).

### Refusals at Send

`send_refusal(printer, plate, reading=None)`, called by the send after `delivery.job_in_flight`
and before the nozzle's refusal, and by `for_plate` (`plate_fit.for_plate(...,
model_refusal=)`), refuses in this order:

1. **The model** (`model_refusal`): a standing not in `SENDABLE` is
   `409 delivery.model_cannot_be_sent_to` in the variant that says why
   (`errors.VARIANTS`): `model_not_known` "<name> has not told PenguinSlicer which Bambu Lab
   model it is.", `model_disagrees` "PenguinSlicer cannot tell which Bambu Lab model <name>
   is.", `two_nozzles` "PenguinSlicer cannot slice for or send to a printer with two nozzles
   yet.", `slicing_only` "PenguinSlicer cannot send to a <model> yet.", `not_in_catalog`
   "PenguinSlicer does not slice for a <model> yet.", each with "Choose another printer."
2. **The plate's printer type**: the plate's `printer_model` (`PlateNeeds.printer_model`, the
   sliced file's summary's, passed by the front server) and the printer's model both known
   and different is `409 delivery.plate_for_another_model`. A sliced file of before has no
   `printer_model` and is refused nothing on its account.
3. **The storage card**, only for a family whose `needs_storage_card` is true and a reading of
   the printer's report: the card's state read 0 is `409 delivery.storage_card_missing`, 2 or
   3 `409 delivery.storage_card_problem`; a state not given, or 1, refuses nothing (the
   upload's own failure then speaks).

**The storage card's state** (`printer_reading.card`, `CARD_STATES` 0 none, 1 normal, 2
abnormal, 3 read only): `aux` bits 12 and 13 when `aux` is present, else `home_flag` bits 8
and 9 (`CARD_FIELDS`), a signed 32-bit `home_flag` (as the H2S sends it) read as unsigned.
**The signing bits** (`printer_reading.signed_only`): `fun`, read as hexadecimal, with
`FUN_SIGNED_BIT` (0x20000000) set, or `fun` absent or empty and `flag3` with
`FLAG3_SIGNED_BIT` (0x10) set, puts `delivery.signed_commands_possible` in the printer
object's `printer_warnings` as a whole error report (`printer_fields`), never a refusal; a
`fun` of another form is a `printer_report_unread` line and no warning. `fun` is clear on the
H2S (seen Sat 2026-12-05); the bits are a claim. `Reading` carries `card`, `card_field`,
`signed_only` and `signed_field`. **`_loaded`**: a `snow` or `tray_now` naming a unit and slot
that the report's sources did not list reads as nothing loaded, with no line (the X1 Carbon's
`snow` 0xFF, claim).

**The start's answer** (`start_refusal(answer)`): the connector's acknowledgement carries the
printer's answer to the start (`start_answer`, `{"command": "project_file", "result",
"reason"}`); a `result` of `failed` or `fail`, case aside, with a `reason` holding `verif`
(`FAILED_RESULTS`, `VERIFICATION_WORD`, a claim from community posts; the H2S has never
refused a start) ends the delivery job with `delivery.start_refused_unverified` in place of the
acknowledgement's own code, `detail` the acknowledgement's.

### A model not yet seen, and the fault tables' key

`model_seen(printer_id, model, write_line, *, group, connector, printer_name, serial)`, at a
printer's report, writes at most once for each printer id in a relay's life (the marks
belong to the relay that writes the line, held by a weak reference; a line whose writer
raises is not marked written):

- `printer_model_not_yet_seen` (`group`, `connector`, `printer`, `printer_name`, `model` in
  the one form, `family` the family's key, left out for a two-nozzle model) while the
  model's standing is `believed`, `slicing_only` or `two_nozzles` (`NOT_YET_SEEN`); the front
  server sends it to Sentry as its error "model not yet seen", once a model;
- for a name no table lists, `printer_model_unlisted` (`model`, the name cut to 40
  characters), then `printer_model_not_yet_seen` with `model` `unlisted`; a model the table
  lists outside the catalog (H2C, A2L) writes nothing;
- `printer_model_disagrees` (`answer`, `prefix_model`, never the serial) when the answer and
  the prefix disagree, which only a sync that names the serial can show: a connector with
  `several_printers` names none, so from it this line is never written.

`table_key(model, serial)` keys the fault and reading tables: a model a family lists gives its
family's first fault prefix (`093` for the H2S, `22E` for the P2S), or `None` for the X1, P1
and A1, whose tables are not fetched, so a fault there shows its code with no sentence
([the backlog entry](../docs/plans/penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1));
any other model, or none, falls back to the serial's first three characters, upper case.
`make -C delivery fault-tables` fetches no X1, P1 or A1 table.

### One reading for every model

The connector's half (unit 2N, Thu 2026-12-17, shipped Sat 2026-12-19;
[the details](../docs/specs/2026-12-15-other-bambu-models-design-details.md#one-reading-for-every-model-the-connector)).
*Tests:* `connector/tests/test_connector_merge_by_model.py`,
`test_connector_merge_properties.py` (marked `properties`),
`test_connector_whole_report_gate.py`, `test_connector_before_start.py`,
`test_start_message.py`, and against the simulated printer
`simulator/tests/test_simulated_other_models.py`.

**The merge** (`printer_report.Merged.take`):

1. `push_status` with `msg` 0 replaces the held report.
2. `push_status` with `msg` 1 is merged: objects key by key at every depth; a list whose
   every entry, old and new, is an object with an `id` merges by `id`; any other list
   replaces whole (`hms` among them).
3. No `msg`: replaces when it carries the main state; otherwise merged as in 2.
4. A `msg` 1 with no whole report since the connection began is merged, and a whole report
   is asked for (`ask_whole`).
5. A command's answer merges as before; a `msg` of another value is merged and noted once a
   connection (the note `printer_report_form`).

The report cut's keep list (`printer_report.KEEP`) holds `fun`, `home_flag` and `aux` after
`reason`, for the relay's card and signing readings.

**The gate** (`printer.WholeReportGate`): every request for the printer's whole report
(`pushall`) goes through one gate per printer: the run loop's waits (`request_report`,
`whole_report`), the connection's own request, rule 4's ask, the connection check's, and the
printer library's own request, whose `pushall` is replaced on its client by a held request
(its `pushall_aggressive` set off). The gap is `--whole-report-seconds` (300,
`WHOLE_REPORT_SECONDS`, hidden from `--help`) until a sync answer names the printer's family,
then the smaller of the family's `whole_report_every_s` and that setting, so the joined
suite's small value holds for every family; a family named `null` returns it to the setting
(`PrinterLink.take_family`, called at each answer naming the printer). A held request is
never dropped; many become one. Requests from the library's thread are published without
waiting; the library's own is sent at the connector's next tick. The connection check, run by
`status` in a process of its own, has a gate of its own that lets its one request go at once.
One request does not wait for the gap: the one before a start, below. It goes at once, the gap
begins anew at it, and a held request is taken as this one.

**Before the start** (`PrinterLink.before_start(job)`, asked once by the run loop after the
upload and before the start gate, in the stage `waiting_for_printer`): for a printer whose
family reports `changes`, or is named `null`, one whole report is asked, once and at once
whatever the time since the last (with no connection, as soon as there is one), and the job waits, looking every second, at most `BEFORE_START_WAIT_SECONDS` (600, equal to
`PRINTER_WAIT_SECONDS`), for a report with the main state that arrived after the request. None:
the job ends unstarted with `delivery.printer_unreachable_at_start` (without minutes). The
chosen source is checked against it (`printer.source_refusal`): a slot shown empty is
`delivery.filament_source_empty`, a slot not listed `delivery.filament_source_gone`. A refusal
removes the file and ends the job unstarted. A link never told its family (a relay without
`several_printers`, or the H2S's family) is ready at once. A cancel, or a stop of the
connector, ends the wait at its next look: the file is removed, and the job ends cancelled or,
at a stop, is left for the next run.

**The start** is the connector's own message on the library's command topic, as the stop is
(`printer.start_message`): field for field the start the H2S took on Sat 2026-12-05 (its echo
in the scenario `first_print_at_the_h2s`), `sequence_id` `START_SEQUENCE_ID` ("10000000"),
but `url`, `ftp:///<name>` for `start_address` `store` (seen) and `file:///sdcard/<name>` for
`sdcard` (claim). It is published at QoS 0; one not sent within 5 s raises, and the printer's
report then decides. Its answer is kept for the job whose name it carried, only string
`result` and `reason`, each cut to 80 characters, and passed on in the acknowledgement as
`start_answer`.

**The upload folder** is the family's `upload_folder`, normalised to `models/` form, empty for the
root of the file port; it is taken from every sync answer, so a corrected one needs no restart; a
folder holding `..`, `\` or `:` is not followed. The upload, the listing that checks it and
the removal of printed files all use it.

**The notes for a believed model** (the family's standing `believed`), each a `note` report at
level `info`, never `warning` or `error`, so Sentry's routing sends none, sent through
`PrinterLink.on_note`: `believed_model_answer` (the model question's answer whole, held until
the family says `believed`, once for each answer), `believed_model_start` (the start as
published, with its `url`), `believed_model_start_answer`, and `believed_model_listing` (of the
listing after the upload, only the line of the file just sent). The access code is replaced by
`[access code]` in every text. The model question's answer whole holds a serial number for each
module on the H2S; these notes are written to the log bucket's files only and never printed
([the front server's log](../front/README-details.md#the-log)).

**Believed, open.** Every family's cell but the H2S's. The scenario `ams_slot_empty` sends an
emptied tray as `{"id": "1"}` with no `msg` and no main state, and the merge by `id` keeps
that tray's old `tray_type` in the connector's picture: whether a change never removes an
entry, or an emptied slot sends no `tray_type`, is for a calibration run at the H2S with an
AMS slot emptied (the checklist's "a slot run out"); no test shows a defect. The connector
reports the answer's model even when it and the serial's marks disagree, and no several-printers
sync names the serial, so a disagreement reaches no page and no line.

## A Prusa printer

Built Tue 2026-12-29 from [its design's details](../docs/specs/2026-12-29-prusa-printers-design-details.md).
Implements [A Prusa printer](README.md#a-prusa-printer). Contracts: "Prusa printers" in
[the connector and the relay](../contracts/connector-relay.md) and in
[the relay and its caller](../contracts/relay-caller.md). The Python connector has none of it.

- **`relay/penguin_delivery_relay/kinds.py`**: the kind of a printer's record (`kind`, left out for a
  Bambu Lab one), the abilities `prusa_link` and `prusa_models` and which of them a model needs (`needs`), the word of `adds` (`adds_word`) and the report
  `delivery.connector_lacks_kind` (`lacks_kind`). What a restart would bring is asked of the caller
  (`program_abilities`), which reads it from the connector version it serves.
- **`relay/penguin_delivery_relay/prusalink_reading.py`**: PrusaLink's answers read by one table,
  `STATES`, into the same `Reading` as a Bambu Lab printer's, each row with its mark. A calibration
  run changes a row.
- **The connector's half** is in [connector-rust/](connector-rust/README.md#a-prusa-printer).
- **`tests/fixtures/prusalink-answers.json`** holds PrusaLink's answers once, for the relay's tests,
  the connector's and the simulated PrusaLink.
- **The simulated PrusaLink**: `python -m simulator.prusalink --scenario whole_print --port 18080`,
  its behaviours and their marks at the top of `simulator/prusalink.py`.
  `--model MK4S` (or another of `MODELS`) gives the PrusaLink of a printer's own firmware.
- **The model a person chose stands** in the record; what the printer says of itself (`stated`, by the table `STATED`)
  is the printer object's `stated_model` and the line `prusa_stated`
  ([the design](../docs/specs/2026-12-29-prusa-filaments-and-models-models.md)).
- **Two connectors as released**: `tests/test_released_rust_connector.py` runs the one of commit
  `3717e64c`, which knows no Prusa, and the one of `4be4975b`, which knows the MK3S+ alone, against the relay of
  now. Each is built once in a checkout, `make -C delivery released-connector COMMIT=3717e64c`.

*Tests:* `relay/tests/test_relay_prusa.py`, `simulator/tests/test_prusalink.py`,
`tests/test_released_rust_connector.py`, and joined, `together/tests/test_browser_prusa.py`.

## Restarts and cleanup

**A restarted connector** has nothing in memory. The relay re-offers the job it holds, with
`start_granted` and `cancel` as they stand (and `start_granted_age_s`, the gate's age, and
`previous_start`, the printer's last start granted to another job), and the printer's
report says whether it prints: so the new process acknowledges a job already printing,
never starts one whose start was granted, rebuilds the hold on the printer, and does the
whole of one that had not started. The note of an unsettled start command in its home
(`start.json`) holds the printer even when the relay restarted too (see
[How a start is decided](#how-a-start-is-decided)). Downloads left by the
process before are removed at start (only names a delivery job writes).

**A restarted relay** (a restart of the front server) has nothing in its engine's memory.
It reads each group's records the first time it needs them and takes up every delivery
job that has not ended, its moments as the record has them
([The records of delivery jobs](#the-records-of-delivery-jobs)); a connector's token still
verifies and its next sync brings the printer's status back; a print already started
goes on.

**Records.** A printer's engine record goes a day (`RECORD_TTL_SECONDS`) after anything
last touched it, and a final delivery job's report leaves the engine's memory 24 hours
(`FINAL_TTL_SECONDS`) after it ended; a sweep, at most once a minute
(`SWEEP_EVERY_SECONDS`, from the Relay's `tick`), applies both. A live delivery job whose
printer's engine record goes is ended then, not dropped (see the 24-hour rule above). The
delivery job's record in the store is removed a day after its end (`record_keep_s`).

## Two relays at once

At a deploy of the front server at Railway the new front server, and its relay, start while
the old one still answers; the old one is told to stop up to three seconds after the new one
serves and lives on for the draining time (45 seconds). So two relays answer requests on one
store for close to a minute (the spec's
[The front service](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-front-service)).
A send, a pairing or a token's collection made through the old relay after the new one read
the group is in the store and not in the new relay's memory. As built (`service.Relay`):

- **The overlap after a start.** For `RelaySettings.overlap_s` (120 s: the draining time and
  the three seconds, with room) after `start()` or after `take_up()`, and all the while it
  is stood down
  (`_others_may_write`), every need of a group the relay holds reads it again
  (`_read_group_again`): its printer connector and printer records, each taken when its
  marker is not the one held
  (made, changed or removed there; the index of code hashes and connector ids kept to it, and
  a print stop the record says was sent told to the engine), and every delivery job's record
  not held (a send made there), taken up as after a restart (`restore`), with a
  `record_found` line for each. A delivery job the relay is making itself (its engine holds
  it before its record is written) is left to that call. A pairing code offered and not
  found reads the index afresh. A store that fails is a `records_unread` line, and the call
  goes on from what is held.
- **After the overlap.** The first round once the overlap is over reads every group held
  again and drops the index, read afresh at its next need (`_read_held_groups_again`); a
  group the store fails to give is tried again at the next round. From then on the relay is
  the store's only writer and its memory stays whole. With `overlap_s` 0 there is no
  overlap and no such round.
- **Before an answer of "not known", always.** A page's delivery job of the form of an id that
  is not held is read from the store before it is answered `UnknownDelivery`
  (`_of_askers_group`), and a connector's token whose pairing the memory does not show,
  before the answer `unpaired` (`moving.Moving.place`): the old relay may have made the send, or
  collected the token, after the overlap's reads.
- **A pairing not collected in time** is undone only after its record is read again, within
  the overlap: the token may have been collected through the other relay.
- **Standing down.** The front server calls `stand_down()` when it finds a newer front server
  on the store ([the relay and its caller](../contracts/relay-caller.md#threads)); the relay
  writes `relay_stood_down` once, and from then on its rounds (`tick`) write nothing to the
  store (no deadline's moment, no record removed, no silence written, no pairing undone, no
  print stop's step) and only write the connectors' telemetry's counts to the log; it goes on
  answering every request it receives, reading the store for what it does not know. A
  second `stand_down()` changes nothing.
- **Taking up again.** The front server calls `take_up()` when it takes its background
  work up again: the newer front server's record went unchanged for six of its rounds
  (it died after its claim, or never got its traffic). The relay writes `relay_took_up`
  once, its rounds write again, the overlap starts again from that moment (`_overlap_from`;
  every need of a group held reads it again for 120 s), and the first round after it reads
  every group held again (`_reread_after_overlap` set false), for what the other relay wrote
  meanwhile. Called on a relay not stood down (at every claim of the front server), it
  changes nothing. Tests: `relay/tests/test_relay_two_relays.py`
  (`test_a_relay_taken_up_again_writes_in_its_rounds_after_reading_what_the_other_wrote`,
  `test_a_relay_never_stood_down_takes_nothing_up`).
- **What both may write is harmless twice:** every write of a record is conditional on the
  marker last read ([Two processes at once](#the-records-of-delivery-jobs)), so of two gates
  only one gives the yes.

Tests: `relay/tests/test_relay_two_relays.py`, two relays on one store (`Bench` and
`bench.restarted()`, with `overlap=True`; every other test's `Bench` has no overlap): a send
through the old relay reaches the connector through the new one, and is known to the new one
when a page asks after the overlap; a pairing made through the old relay collects its token
through the new one; a token collected through the old one is taken by the new one; the
round after the overlap reads every group again, and is tried again when the store fails;
a removal, an ended delivery job, a print stop and the index followed; a pairing not
collected anywhere is undone and one collected through the other relay is not; a relay stood
down writes nothing in its rounds and reads the store for what it does not know; the new
relay's own send is not taken twice.

### A reading that was overtaken

A record is read from the store, or written to it, some time before the outcome is held in memory, and
another thread may hold a later one in between. The store's markers say that two contents
differ, never which is later. So a record in memory counts its changes (`_Group.moves`, `_Delivery.moves`):
whoever reads or writes notes the count first and holds the outcome only when the count has not moved since
(`_take`, `_take_delivery`). Overtaken, a reading is made again (`_read_held`, `_read_delivery`, at most
`READ_TRIES`, 5, times in one call), and a write that was overtaken reads the record once more
(`_written`). Every change of a printer connector record or printer record in memory goes through `_hold`,
which also keeps the index of code hashes. The index counts how often it was dropped
(`_drop_index`), and a reading of it begun before a drop is made again.

What each part guarantees:

- **The store.** A write names the marker it was worked out from (`if_marker`) or that there is no record
  (`if_absent`), and the store takes it or refuses it as one step. So the writes of one record, by
  either of two relays, stand in one line, and none is lost in the store. A `get` after a finished `put` gives
  that write or a later one (believed for R2, which documents strong consistency). **A `delete` has no
  condition**: a record written between a relay's last look and its delete goes with it.
- **This relay's own writes.** Memory never goes back behind a write this relay has finished and held.
- **The other relay's writes.** Memory never goes back behind one this relay has held. One written after
  the last reading is found at the next: at each need within the overlap, and in the first round after it.

Sound without it: a group's first reading (nothing can write the group here before it is held, and a second
first reading gives way to the one held); the delivery jobs found in a reading again (one held is never
replaced, and one deleted meanwhile is a day past its end and is deleted again next round); the paired-printer
record of before (held again after its removal, it is removed again next round). The front server keeps no
configuration in memory: it reads it at each request and writes it on the marker the page's save was based on.

*Tests* (`relay/tests/test_relay_read_again.py`): each orders the reading and the write on one thread.

## Supportable from the server

The relay's lines are names and values handed to the caller's `log`, one for every
request of a page or a connector, every refusal and every change of a delivery job's state
or stage ([The log](#the-log)); no line holds a pairing code, a token, a download address
or an access code. The front server sends the relay's failures, its delivery jobs' start,
progress and finish, and a paired connector's errors and warnings to Sentry from those lines
([What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads)),
so the owner is told of a fault there and reads the whole story in the log bucket.

The connector's own log file says what it is doing and what it is waiting for, and nothing in
it looks like an error unless something failed; every line of it that no event names reaches
the server as a `note` report, so the server's log folder tells a connector's story without
its log file ([The connector's screen and its log file](#the-connectors-screen-and-its-log-file)).
The printer library's log is taken over
(see `printer.py`): its lines during an upload become the upload's evidence (the H2S's
harmless `426` among them), and its warnings elsewhere become one plain line. Network
failures are named in plain words ("PenguinSlicer closed the connection before answering (it
may be restarting)"), and an idle connector notes so every ten minutes (`IDLE_LOG_EVERY`).
Each `pair` and `status` sends the connection check's steps as `connection_checked` reports,
with no token, so a pairing that fails is read from the log folder alone, the step that
failed and the system named ([The connection check](#the-connection-check)).

**Reading the printer messages in a log folder** (PR-3, T3.13): `scripts/printer_messages.py`,
standard library only, tested in `tests/test_printer_messages_tool.py`.
`make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]` prints, per
connector, the count, first and last time and bytes, every key path seen
(`print.ams.ams[].tray[].tray_type`) with its count and an example cut to 60 characters,
the total the connector left out as unchanged (the sum of the lines' `unchanged_left_out`),
every distinct value of the fields in its table `WATCHED` (`print.gcode_state`,
`print.stg_cur`, `print.print_error`), the messages and bytes of each UTC hour (an hour is
idle when the last known `print.gcode_state` was `IDLE` or `FINISH` at every message in it,
carried forward from earlier messages), the most in one second, the largest and each gap
in `seq` within a `boot`; times are the connector's `connector_time`.

Nothing outside the connector needs or looks for the printer's access code. The access
code is the password the connector presents; the printer does not send it back. The
connector, which holds it, replaces it by `[access code]` in every message before passing
it on and marks that message `access_code_found` ([Printer messages](#printer-messages));
in the 9,621 messages the H2S sent on Sat 2026-12-05 it found the code in none. A reader of
the log reports the connector's flag and mark; it never takes the code to search for it.

**From the log to a test** (PR-7, T7.2): `make scenario-from-log LOG=<folder>
CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file> [SERIAL=<serial>]`, the
same script's command `scenario`, cuts a stretch of one connector's printer messages into a
scenario of the simulated printer ([Scenarios of whole messages](simulator/scenarios/README.md)).
It takes the messages from `FROM` (included) to `TO` (left out) by `connector_time`, in
order, each `boot` and `seq` once; splits them at that connector's `start_sent` report into
`messages_before_start` and `messages_after_start` (no start: all before; two starts stop
it); and writes each as `{after_s, message}`, `after_s` the seconds since the message
before it in the same list, the first after the start counted from `start_sent`. Its tables
at the top of the script, each belief and correctable, replace by their place in the
message: the printer's serial, found where the printer gives its own (`SERIAL_PATHS`,
`print.upgrade_state.sn`, seen from the H2S; and the `sn` of the `ota` module in
`info.module[]`), by `{serial}` wherever it stands in a text value, together with
`SERIAL=` when given; each other unit's `sn` (`N/A` and empty left as they are) and each
spool's `tag_uid` and `tray_uuid`, `print.vir_slot[]`'s included, by a fixed made-up value,
the same for the same real one (a tag of all zeros, no tag, left as it is); each print id
(`task_id`, `subtask_id`, `job_id`, `project_id`, `profile_id`, `lan_task_id`, `model_id`,
`design_id`; `""` and `"0"` left) by a made-up one of the same length, the same for the
same real one; the uploaded file's name (the first print name after the start, a
`subtask_name` or the last part of a `file`, `gcode_file` or `url` ending `.gcode.3mf` or
`.3mf`, as the start's `project_file` echo gives it) by `{subtask}` and `{file}`, every
other print's name by `{other}`, wherever they stand; the host of the address under any key
ending `url` (`rtsp_url`, `upload.oss_url`) by `192.0.2.1`, its query left out; a name
someone gave (`NAME_KEYS`: `ssid` and `wifi_name` by `Wi-Fi`, `dev_name` and `device_name`
by `Printer`, `hostname` and `host_name` by `host`; all believed, none seen from the H2S);
an account's id (`ACCOUNT_ID_KEYS`: `user_id`, `uid`, `dev_id`, `account_id`, believed) by
a made-up one of the same length; every dotted IPv4 address by `192.0.2.1`, and a number
under the key `ip` (seen), `gw`, `gateway` or `dns` (believed) by that address written low
byte first, as the H2S is believed to write it (dotted text with a leading zero, a firmware
version, is no address); a network mask (`mask`, seen as a number in `print.net.info[]`;
`netmask`) by 255.255.255.0, as a number written low byte first or as text, 0 left; each
value whose meaning nobody knows and that could be tied to one printer (`UNSURE_PATHS`, by
key path, each with its reason: `print.upgrade_state.idx2`, `print.care[].info`,
`print.2D.bs.bi[].tool_info.id`, all seen) by a made-up one of the same length; and, in any
text, a hardware (MAC) address by `02:00:00:00:00:01` and on, an e-mail address by
`someone@example.com`, and a date, with its time of day or not, by a made-up one on
2000-01-01, a second apart for each distinct value, in the same separators (a time-lapse
video on the H2S's USB stick is named by when it was recorded, seen). Every made-up value is
the same for the same real one within a scenario. Literal braces are doubled; a message
that is not JSON is left out and listed. The serial still in the scenario as a key stops it
(exit 2), nothing written. It needs no access code and looks for none. It prints whether any
message carries the connector's flag `access_code_found` or its mark `[access code]`, with
the file, line and key paths of each (information, not a refusal); whether the serial was
found at its places; every key path it replaced, with how many values and what they became
(never the real value); and every value it left as it was, number or text, with how many
times (more than 12 distinct numbers at one path as their lowest and highest), but at a key
path of known harmless figures (`HARMLESS`, shell-style patterns with a reason each:
temperatures, shares done, speeds, states, stages, fault codes, counts of commands, sizes,
versions, filament trays, kinds) or one whose every value is empty or a whole number from
-1 to 255, which it only counts. **Before a scenario cut from the log is committed, an agent
who did not cut it reads that output and the scenario** and confirms that nothing in it
identifies a person, says anything about the network, or identifies one of the owner's
machines ([the scenarios' README](simulator/scenarios/README.md#replacing-an-invented-sequence-with-one-from-the-log),
step 3, with what each of the three covers); where it is unsure whether a value identifies,
the tool's tables gain its key and the scenario is cut again. The owner is not a step. Each
failure exits 2 with its message (`tests/test_printer_messages_tool.py`, which also plays a
cut scenario through the simulated printer's own player).

## A printer that cannot be connected to: the relay's half

Built from [the design](../docs/specs/2026-12-07-printer-unreachable-design.md), its
[reference](../docs/specs/2026-12-07-printer-unreachable-reference.md) and the contract
sections "A printer that cannot be connected to" of
[the connector and the relay](../contracts/connector-relay.md#a-printer-that-cannot-be-connected-to),
[the relay and its caller](../contracts/relay-caller.md#a-printer-that-cannot-be-connected-to)
and [the wizard and the front server](../contracts/wizard-front-server.md#a-printer-that-cannot-be-connected-to).
The connector's half is [its own section](#a-printer-that-cannot-be-connected-to-the-connectors-half);
the two halves together are tested in `tests/` (below). The relay's tests read the
contracts' examples (`test_relay_outage.fixture`), and every printer example of
`contracts/examples/wizard-front/` carries the nine new fields.

**Abilities.** `abilities.RELAYS` lists `connection_change`, `connection_value_access_code`
and `connection_value_address` (`abilities.CONNECTION_CHANGE`,
`abilities.CONNECTION_VALUES`). A connector listing none of them is out of date, by the rule of
abilities, and keeps working.

**What a sync's snapshot keeps** (`relay.bounded_snapshot`, readers in `outage.py`): `boot`
(eight lowercase hexadecimal digits, `relay.BOOT_RE`), `os` (`outage.system`, at most 64
characters), `outage` (`outage.read_outage`: every key present, a case off the list
`not_known`, a port off its list `not_read`, any other value off its form `null`, `ping_ms`
only with `answered`), `followed` (`outage.read_followed`) and the printer's `address`,
`found_by` and `found_age_s` (`outage.read_printer`; `found_age_s` only for `entered` and
`searched`). Each is kept only when the sync sends it, so a connector of before keeps the
snapshot of before. Every address (`outage.address`) is a private IP address
(`outage.PRIVATE`: the contract's ranges, not Python's `is_private`), the word `public` for any
other IP address, or a host name cut to 253 characters; control and direction characters are
removed. The sync body's `connection_change` is read apart from the snapshot
(`connection_change.read_report`) and never kept in it.

**The connector's run** (`Relay.sync_boot`): the sync body's `boot`, else
`Intake.boot_of(group, connector)`, the `boot` of its latest telemetry request whose token
verified. `_Heard.boot` holds the run of the last sync; `_Heard.connected_boot` the run in
which the relay last saw the printer connected (a sync in a state other than `unreachable`).

**The record and the lines** (`Relay.outage_heard`, after each sync's snapshot is stored).
The printer record holds, each `null` while unset, `printer_lost_at`,
`printer_lost_at_least` (only when true) and `address_entered` (`{"by": {"user_key",
"name"}, "at"}`), and the printer connector record `connector_os`; `model`, `nozzle` and an
empty list of nozzles are written from syncs too (`Relay._printer_heard`). Each is written
only when the sync names a value that differs from the record's, in one conditional write; a
store that refuses it is a `record_write_failed` line with `what` `printer`, and the next
sync tries again. No record holds a serial number or an IP address. The printer's name is
the one a user typed, never written from a sync.

- `printer_lost_at`, at the first sync of state `unreachable` while the record holds none:
  the relay's time less `outage.last_message_age_s` when given; from a connector that sends
  no `outage`, the relay's time less `report_age_s` only when `_Heard.connected_boot` is this
  sync's run; else the relay's time, with `printer_lost_at_least` true. Removed with
  `printer_lost_at_least` at the first sync in any other state. Kept through restarts of
  either half, but for two corrections: a `last_message_from` `run` whose time is more than
  `LOST_AT_MOVES_S` (60) after the record's moves it later (the printer was connected again
  while the connector could not reach PenguinSlicer, then lost again;
  `test_a_later_loss_measured_in_the_run_moves_the_time_of_loss`), and a time from `file` or
  `pair` (two readings of the computer's wall clock) is never written earlier than the
  record's `paired_at` (`test_the_time_of_loss_is_never_before_the_pairing`).
- `address_entered`: written when an address's result is `applied`
  (`Relay._address_entered`); removed when the snapshot's `printer.found_by` is given and is
  not `entered`.
- `printer_outage` (`case`, `lost_at`, `lost_at_least`, `last_message_from`): written by the
  process whose write put `printer_lost_at` in the record, once an outage.
  `printer_connected` (`lost_at`, `out_s`, `found_by`, `followed`): by the process whose write
  removed it. `printer_case` (`case`, `previous`, `tries`, `last_reason`, `rejected_age_s`):
  at each change of the case the process saw (`Relay._cases`, memory only: after a restart
  the first case seen is taken without a line), and from `_note_silences` when the connector
  goes offline with an outage held (`connector_offline`, from the process that wrote
  `silent_since`).

**The printer object** (`Relay._unreachable_fields`, after the fields as built,
`_printer_object_as_built`): `id` (`outage.printer_id`: `p` and the first 16 hexadecimal
digits of the SHA-256 of the record's `group`, `connector` and `paired_at` joined by single
spaces), `serial_end` (the record's `printer_serial`, else the snapshot's), `address` and
`address_source` (the snapshot's; `by` from `address_entered` for `entered`), `connector_os`
(the record's, else the snapshot's `os`), `paired` (`paired_by` and `paired_at`, `you` by user
key), `outage` (`outage.offline_object` with `offline`, `outage.unreachable_object` with
`unreachable`, `null` in every other state; `lost_at` from the record, else the same rule
from the sync held), `followed` (`outage.followed_object`, `null` from 24 hours,
`FOLLOWED_FOR_S`) and `connection_change`. Every age is moved on by the whole seconds since
the sync that brought it. Each is `null` with `no_printer`. The `name`
(`Relay._shown_name`): the record's `printer_name` unless empty or "Bambu Lab printer"; else
"Bambu Lab" and `printer_reading.model_name` of the record's (else the snapshot's) model and
serial number; else "Bambu Lab printer".

### A connection change

`Relay.connection_change(asker, printer, values, change=None, entered_age_s=0)` for
`POST /api/printer/connection-change`, in the contract's order: the user's limit of changes
(`changes_per_minute`, `429` `delivery.rate_limited`); `404` `delivery.printer_unknown`;
`422` `delivery.access_code_invalid`, then `422` `delivery.address_invalid`
(`connection_change.access_code_refusal`, `address_refusal`); `409`
`delivery.connection_change_unavailable` for a connector heard since the start without the
abilities (`Relay._lists_change`); then the change held (a new `c` and 16 hexadecimal digits,
replacing any; or, sent again with its `change`, held under that id when the relay holds it
or none, or an ended change entered before it, else nothing changed); `202` with the printer
object, its `connection_change` the change held. Each refusal is a `connection_change` line
with `status` and `code` (`Relay._refused`). Nothing is written to the store.

The change (`connection_change.Change`) is held in `Relay._changes`, one for each group,
never in a record, a line or an answer to a page; its `values` are set to `None` when a sync
names its id and when it ends. Its life, `Relay._change_step` applied at each call, sync,
status and round:

| `state` | When |
|---|---|
| `sending` | From the call until a sync names its `id`; given in every sync answer meanwhile (`Relay.change_for_sync`), and no sync is held while it waits (`Relay.change_waiting` in `may_hold`); a held sync is answered at once (`_wake_holds`) |
| `collected` | A sync named the `id` (`Relay.change_heard`); the values forgotten |
| `done` | Every value has a final result (`pending` is not final). A final result is never replaced |
| `not_collected` | No sync named the `id` within `RelaySettings.connection_change_hold_s` (600) of `asked_at`, the relay's time less `entered_age_s` |
| `forgotten` | The first sync of a new `boot` names no `id` while the change is `collected` and the run that collected it was another |
| `too_old` | A sync of a connector that does not list the abilities while it is `sending` |

An ended change is kept, without values, for `RelaySettings.connection_change_kept_s` (3,600)
after it ended, then forgotten; one for a pairing other than the record's is forgotten at
once, and a removal of its printer forgets it. The front server sets neither figure; the
suite sets them near zero (`test_the_figures_are_settings`). A result for an `id` the relay
does not hold is one `connection_change_result_dropped` line (`change_id`, `results`) for each
distinct set of results (at most `MAX_DROPPED` remembered), and dropped. An address
`applied` writes `address_entered`. The `connection_change` line (`change_id`, `user_key`,
`values` as names, `state`, `results`, `connector_abilities`) is written at each change of
state and each result.

**Tests:** `relay/tests/test_relay_outage.py` (the snapshot's forms, the printer object,
`test_offline_is_connector_offline_whatever_the_connector_sent_last`,
`test_the_time_of_loss_survives_a_restart_of_the_relay`,
`test_the_time_of_loss_for_each_kind_of_connector`, `test_the_name_stays_after_a_restart`,
`test_a_connector_of_before`, `test_the_incidents_snapshots`) and
`relay/tests/test_relay_connection_change.py` (`test_each_state_of_a_change`,
`test_a_connector_of_before`, `test_a_held_sync_is_answered_for_a_change`,
`test_two_users`, `test_each_refusal`, `test_a_second_relay_that_never_held_the_change`,
`test_no_count_of_rejections`, `test_the_access_code_is_in_no_line_record_or_answer`).

**Both halves together** (`tests/`): `test_connection_change_together.py` runs the
connector's real `RunLoop` and `Looking` (on `outage_fakes.FakeNetwork`, its login a fake
status port) against the contract's `Relay` on one fake clock (`ChangeShop`):
`test_each_result_reaches_the_printer_object` (each result of each value, the `pending`
access code tried once the printer answers), `test_a_change_across_two_relays` (a deploy
between Save and the next sync; the tab's resend with `id` and `entered_age_s` reaches the
printer under the first id), `test_a_result_answered_by_a_relay_that_does_not_hold_the_change`
(two relays at once: the result reaches the relay that gave the change),
`test_a_deploy_between_the_result_and_the_pages_next_question` (the tab's resend to a new
relay is answered with the kept result, nothing tried again) and
`test_no_access_code_anywhere` (made-up access codes in no
relay line, store record, page answer, sync body or connector line; only in the sync answers
that carried them). `test_abilities_together.py::test_a_connector_of_now_with_a_relay_that_lists_none_of_the_three`
holds a connector of now against a relay without the three abilities, and
`test_connector_relay_contract.py` the connector's sync bodies, the relay's sync answer and
the five events to the contract's examples. `tests/secret_guard.py` notes the access code of
every change, as the page's call hands it to the relay and as a sync answer hands it to a
connector, so every test of the suite fails on a line that holds one.

## Error reports

Every failure the caller can meet is an [error report](../contracts/error-report.md): a
refused call of the Relay's as its answer's body, a failed delivery job as `error` in the
progress report and in the printer object's `last_print`. The connector reports each failure
by its code with the evidence in `detail`; the engine's own refusals of a send are one
line of text (`PrinterRelay._refusal`), which `errors.error_report` reads as its code. A
code the relay does not know (from a newer connector) is reported as `delivery.job_failed`
with the code kept in `detail`. Each code has a test that produces it on purpose
(`relay/tests/test_relay_errors.py`, `test_relay_service.py`, `test_relay_deliveries.py`).

| Code | Comes from | Retryable |
|---|---|---|
| `delivery.not_paired` | A send when the asker's Onshape group has no printer `added` ("The configuration has no printer yet.") | no |
| `delivery.connector_never_reported` | The connector has not synced since its token was collected or since the relay started | yes |
| `delivery.no_printer_status` | The engine's record has no snapshot yet (the Relay refuses with `delivery.connector_never_reported` first whenever the connector has not synced) | yes |
| `delivery.connector_silent` | The connector was last heard more than two minutes (`STATUS_ONLINE_SECONDS`) ago (the minutes are stated) | yes |
| `delivery.printer_busy` | The printer is printing another file (named, with its percent when known) | yes |
| `delivery.printer_paused` | The printer has a paused print (named) | yes |
| `delivery.printer_unreachable` | The connector cannot reach the printer | yes |
| `delivery.printer_state_unrecognised` | The printer's main state is one this version does not know (the raw value in `detail`) | yes |
| `delivery.job_in_flight` | A job of this printer is already waiting to start | yes |
| `delivery.nozzle_mismatch` | The printer reports a nozzle whose diameter or flow differs from the one the plate needs (`plate_fit.nozzle_refusal`), the sentence naming both; whatever either side does not say is not checked. The same report is the printer object's `for_plate.refusal` (PR-13) | no |
| `delivery.filament_source_gone` | A send's `print_from` names an AMS slot the printer's last report does not list (`plate_fit.source_refusal`; PR-14) | no |
| `delivery.filament_source_empty` | A send's `print_from` names a slot that holds no spool (PR-14) | yes |
| `delivery.filament_source_unnamable` | A send's `print_from` is of neither form, names a unit of a kind the start command cannot name (`UNIT_KINDS`), or names any source but the external spool to a connector that does not list `filament_sources`; also the connector's acknowledgement of a place it cannot name, before the upload (PR-14) | no |
| `delivery.filament_source_empty_at_start` | The connector's acknowledgement at the stage `starting`: the chosen slot held no spool at its one look after the start gate, so it started nothing and removed the file (PR-14) | yes |
| `delivery.rate_limited` | Over one of the page's limits (`429`, with `Retry-After`) | yes |
| `delivery.cancel_too_late` | Cancel after the connector said the start command went to the printer, or after the printer showed the print | no |
| `delivery.start_being_sent` | Cancel after the start gate passed and before the connector said the command went: it may already have gone (also for as long as a connector restarted in between cannot know whether it did). The remedy says to press Stop print or stop the print on the printer's screen if it starts, else to wait for the job's report to end before sending again | no |
| `delivery.already_finished` | Cancel, stop-following or a print stop after a final state ("…nothing to cancel, stop or stop following.") | no |
| `delivery.nothing_printing` | A print stop (`stop_print`) naming a watch's id while the relay holds no watch of the printer, or another watch (`409`) | no |
| `delivery.print_stop_unavailable` | A print stop while the paired connector did not list `print_stop` in its last request (`409`) | no |
| `delivery.print_stop_lapsed` | In `current.print_stop.error` (and a delivery job's report's `print_stop`): the connector did not say it sent the print stop within a minute of the asking | yes |
| `delivery.printer_did_not_stop` | In the same place: the print still went or waited thirty seconds after the connector said it sent the print stop | yes |
| `delivery.warning_gone` | A warning answer (`answer_warning`) for a pause the printer has left, or that cannot be answered now (`409`; [The warning answer](#the-warning-answer)) | no |
| `delivery.warning_answer_lapsed` | In `current.pause_warning.answer.error`: the connector said that it held the answer, or did not say it sent it within a minute of the asking | yes |
| `delivery.warning_closed` | There too: the pause takes no other answer, since a message for it went or may have gone, or a stop was sent | no |
| `delivery.printer_refused_answer` | In the same place: the printer replied with a `result` other than `SUCCESS`; its `result` and `reason` in `detail` | no |
| `delivery.printer_ignored_answer` | In the same place: the same pause still stood thirty seconds after the connector sent the answer | no |
| `delivery.still_reporting` | Stop-following while the printer still reports the print (it is running, or waiting for a person): only the printer can stop it | no |
| `delivery.start_not_shown_yet` | Stop-following past the gate while the printer answers but has not shown the print yet: the connector is still watching for it | no |
| `delivery.not_started` | Stop-following or a print stop before the start gate (`action`: `cancel`; "…so it can still be cancelled.") | no |
| `delivery.pairing_code_unknown` | `pair_connector`: a typed code that no connector offers now, offered by two, held in a record, already used, mistyped or not a code; the same answer for each (`404`) | yes |
| `delivery.already_paired` | Raised by no call: retired with the pairing routes of one printer (`pair`), kept in `errors.CODES` | no |
| `delivery.unpair_while_printing` | Raised by no call: retired with `unpair`, kept in `errors.CODES` | yes |
| `delivery.printer_unknown` | `connection_change`, `send`, `update_printer` and `printer_values`: the `printer` named is no printer `added` of the Onshape group (no record, or one not `added` and not removed by a user; `404`). "This printer is no longer in the configuration.", "Choose another printer." | no |
| `delivery.connection_change_unavailable` | `connection_change`: the connector, heard since the relay started, did not list `connection_change` and the ability of every value given in its last request (`409`); `detail` names what it listed and what the change needs. "This printer connector is too old to take changes from this page.", "Restart it on its computer, then enter the change again." | no |
| `delivery.access_code_invalid` | `connection_change` and `add_printer`: an access code that is not 4 to 32 characters, each `!` to `~` (`422`); `detail` names the rule, never the value or its length. "That is not an access code.", "Read the access code on the printer's screen under Settings, then LAN Only, and enter it again." | no |
| `delivery.username_invalid` | `connection_change` and `add_printer` of a Prusa: a username that is not 3 to 256 characters with no colon and no quotation mark (`422`); `detail` is one word (`too_short`, `too_long`, `character`). "That is not a username PrusaLink can have.", "Type the username that opens the PrusaLink page of the printer." | no |
| `delivery.password_invalid` | `connection_change` and `add_printer` of a Prusa: an empty password, or one over 256 characters (`422`); `detail` is one word (`empty`, `too_long`). "That is not a password PrusaLink can have.", "Type the password that opens the PrusaLink page of the printer." | no |
| `delivery.address_invalid` | `connection_change` and `add_printer`: an address that is neither an IPv4 address in dotted form, an IPv6 address without a zone (`%`, which the connector does not read), a host name of 1 to 253 letters, digits, dots and hyphens (a text of digits and dots only is an IPv4 address or nothing), nor such a host followed by `:mqtt,ftps`, each port 1 to 65535 (`422`); `detail` names the rule. "That is not an IP address.", "Read the IP address on the printer's screen under Settings, then LAN Only, and enter it again." | no |
| `delivery.connector_name_taken` | `pair_connector`, `rename_connector`: a name another printer connector `paired` of the Onshape group has, compared trimmed and case folded (`409`). "The configuration already has a printer connector named <name>.", "Choose another name." | no |
| `delivery.printer_name_taken` | `add_printer`, `update_printer`: a name another printer `adding` or `added` of the Onshape group has (`409`). "The configuration already has a printer named <name>.", "Choose another name." | no |
| `delivery.name_invalid` | `pair_connector`, `add_printer` and the renames: a name of no characters after trimming, of more than 40, or holding a control, format or direction character (`422`); its sentence by the rule broken (`errors.VARIANTS`: `too_long` "A name has 1 to 40 characters.", `empty` "A name cannot be empty.", `character` "A name cannot hold that character.") | no |
| `delivery.serial_invalid` | `add_printer`: a serial number that is not 8 to 32 ASCII letters and digits, or an addition without its three values (`422`); nothing names the value. "A serial number has 8 to 32 letters and digits.", "Copy it again from the printer's screen." | no |
| `delivery.connector_unknown` | `add_printer`, `rename_connector`: a printer connector the Onshape group has no record `paired` of (`404`). "This printer connector is no longer in the configuration.", "Look at the list of printers again." | no |
| `delivery.connector_offline` | `add_printer` and `printer_values`: the printer connector has not synced within `online_s` (120 s), or not since this relay started (`409`). "The printer connector <name> is offline.", "Start it, then press Add printer again." | yes |
| `delivery.nozzles_invalid` | `update_printer`: a list of nozzles that would be empty, longer than 8, or hold a size other than 0.2, 0.25, 0.3, 0.4, 0.5, 0.6 or 0.8 mm or a High Flow 0.2 mm nozzle (`422`) | no |
| `delivery.values_no_answer` | `printer_values`: no answer within `values_wait_s` (15 s), the connector's `missing`, or an answer not of the contract's form (`504`). "<name> did not answer.", "Try again in a moment." | yes |
| `delivery.camera_none` | `ask_picture`: the printer's last report names no camera the relay can read, or there is no report (`409`). "PenguinSlicer cannot show the camera of <name>.", "Check the printer in person." ([Camera pictures](#camera-pictures)) | no |
| `delivery.camera_off` | `ask_picture`, and `picture` when the printer refused the connection to its camera: LAN Only Liveview is off (`409`). "<name> is not sharing its camera.", "On the printer's touchscreen, turn on LAN Only Liveview." | no |
| `delivery.picture_unknown` | `picture`: this relay holds no such picture for this user (`404`): already handed over, too old, or lost with a restart. "This picture is no longer kept.", "Take a new picture." | yes |
| `delivery.picture_failed` | `picture`: the connector answered with another reason, or not within `picture_wait_s` (`502`); `detail` has the reason. "The printer connector could not get a picture from <name>.", "Try again in a moment." | yes |
| `delivery.picture_format` | `picture`: the camera's video is not H.264 (`502`). "The camera of <name> sends pictures PenguinSlicer cannot show yet.", "Check the printer in person." | no |
| `delivery.printer_removed` | The final report of a live delivery job whose printer, or whose printer's connector, was removed; recorded `ended` `failed`; its sentence by how far the job had gone, `detail` naming which (`errors.VARIANTS`: `not_started`, `starting`, `printing`) | no |
| `delivery.printer_moved` | The final report of a live delivery job whose printer's connector was moved to another configuration; recorded `ended` `failed`; its sentence and `detail` as `delivery.printer_removed`'s ([Moving a printer connector](#moving-a-printer-connector)) | no |
| `delivery.stop_after_removal` | A print stop the connector had not taken when its printer was removed: on the delivery job's final report, its `print_stop` in state `lapsed` with this code. "<remover> removed <name> before the stop reached it.", "Stop the print on the printer's screen." | no |
| `delivery.printer_was_removed` | `send`, `update_printer`, a repeat of `add_printer`: a printer a user removed (`404`), carrying its id in `where.printer` (`errors.VARIANTS`: `send`, `list`) | no |
| `delivery.too_many_printers` | `add_printer`: past the 10 printers `adding` or `added` of a printer connector (`409`) | no |
| `delivery.too_many_connectors` | `pair_connector`: past the 20 printer connectors `paired` of an Onshape group (`409`) | no |
| `delivery.printer_not_named` | `send` without `printer` while the Onshape group has several printers `added` (`409`) | no |
| `delivery.connector_lacks_kind` | A Prusa and a printer connector that does not list the abilities its model needs, `prusa_link` and, for any but the MK3S+, `prusa_models` (`409`): `add_printer`, `send`, `connection_change`, `stop_print` and `printer_values`, and the final report of a delivery job not yet past the start gate. Its sentence is chosen by what was asked and by the word of `adds` (`kinds.py`); the default: "The printer connector Shop cannot use a Prusa printer yet.", "Restart it on its computer. If that does not help, the printer connector that can is not out yet for that computer." | no |
| `delivery.connector_needs_restart` | The final report of a delivery job not yet past the start gate whose connector syncs without `several_printers`, and a send to such a connector's printer (`409`). "The print did not start, because the printer connector needs a restart to take PenguinSlicer's update.", "Restart the printer connector on its computer, then send again."; and, variant `values`, `printer_values` at once for a connector without `printer_values` (`409`, its line's `outcome` `needs_restart`): "The printer connector Shop needs a restart to take PenguinSlicer's update.", "Restart it on its computer, then try again." | no |
| `delivery.model_cannot_be_sent_to` | `send` and `for_plate`: a printer whose model's standing is not `seen` or `believed` (`409`); its sentence by why (`errors.VARIANTS`: `model_not_known`, `model_disagrees`, `two_nozzles`, `slicing_only`, `not_in_catalog`) ([Refusals at Send](#refusals-at-send)) | no |
| `delivery.plate_for_another_model` | `send` and `for_plate`: the plate's `printer_model` and the printer's model both known and different, compared in the one form (`409`) | no |
| `delivery.storage_card_missing` | `send` and `for_plate`: a model whose family needs a storage card reports the card state 0 (`409`) | no |
| `delivery.storage_card_problem` | `send` and `for_plate`: a model whose family needs a storage card reports the card state 2 or 3 (`409`) | no |
| `delivery.start_refused_unverified` | A delivery job's final report: the printer answered the start (`project_file`) with `result` failed and a `reason` naming verification (`model_families.start_refusal`, read from the ack's `start_answer`) | no |
| `delivery.signed_commands_possible` | A warning in the printer object's `printer_warnings`, never a refusal: the printer's report sets the signing bit of `fun`, or of `flag3` when `fun` is empty | no |
| `delivery.request_too_large` | A request body over 65,536 bytes (`MAX_REQUEST_BYTES`; a sync's over 65,536 and 53,248 for each printer beyond the first, at most 544,768, `MAX_SYNC_BYTES`), from a connector or a caller; the one failure of the service among these codes, so its sentence and remedy are exactly [the service's words](../contracts/error-report.md#the-services-words) | no |
| `delivery.job_not_picked_up` | Not collected within 3 min (`JOB_PENDING_TIMEOUT_SECONDS`) | yes |
| `delivery.job_not_confirmed` | Collected, but the start gate was not asked within 15 min (`JOB_HANDED_OUT_TIMEOUT_SECONDS`); the gate is then shut, so it never started | yes |
| `delivery.cancelled` | Cancelled before the start | yes |
| `delivery.printer_unreachable_at_start` | No whole, fresh picture from the printer at all for ten minutes (`PRINTER_WAIT_SECONDS`) while the connector waited to go on (the printer unreachable, its status stream quiet, or no main state reported), or none at the one look after the start gate; never started | yes |
| `delivery.printer_busy_at_start` | A fresh report showed a print going on when the job arrived, after the upload, or at the one look after the start gate (someone started another print before ours) | yes |
| `delivery.printer_state_unrecognised_at_start` | A fresh report showed a main state this version does not know when the job arrived, after the upload or at the look after the gate; never started (the value in `detail`) | yes |
| `delivery.earlier_start_unsettled` | An earlier start command still held the printer (it had not shown what became of it) for ten minutes (`PRINTER_WAIT_SECONDS`) while this job waited and the printer answered at least once, or at the look after the gate; never started. `detail` gives the seconds of whole, fresh reports the hold has counted and needs, and how long the printer answered during the wait | yes |
| `delivery.start_not_recorded` | Past the gate, the connector could not write its note of the start command (`start.json` in its home) to the disk, so it did not send the command; the file is removed from the printer | yes |
| `delivery.printer_error_at_start` | After the start command, the printer named our file in an error state that is an end of this print (see [How a start is decided](#how-a-start-is-decided)) before it was seen going | yes |
| `delivery.start_without_instance` | A start gate request that named no connector process (only a connector not of this version can send one): refused, nothing granted | no |
| `delivery.download_failed` | Three downloads failed, or the relay could not be reached for ten minutes (`GATE_WAIT_SECONDS`) of fetching | yes |
| `delivery.download_corrupt` | Three downloads arrived with the wrong length or checksum | yes |
| `delivery.upload_failed` | Three uploads did not leave the whole file on the printer; the sentence says the printer's storage may be full, the remedy to check that it has room and that LAN Only Mode and Developer Mode are on. By the printer's own answer in the `detail` (`model_families.failure_variant`): `storage_full` for 452, 552 or "no space left"; `storage_card` for 451, 550 or 553 of a model that prints only from a storage card | yes |
| `delivery.start_refused` | The printer refused the start command | yes |
| `delivery.start_timeout` | Five minutes (`START_SETTLE_SECONDS`) of whole, fresh pictures after the start command never showed our print (time it was unreachable or quiet is not counted; an end left over from the previous print does not count as ours) | no |
| `delivery.start_other_file` | The same, and the printer was printing a different file (named) | no |
| `delivery.job_failed` | Anything unexpected on the connector, the gate unreachable for ten minutes (`GATE_WAIT_SECONDS`), or an unknown code | yes |
| `delivery.printer_refused_stop` | "The printer refused to stop the print.", "The print can be stopped on the printer's screen.": in a print stop's `error`, when the printer answered the stop message with a `result` other than `SUCCESS` ([The print stop](#the-print-stop)); the printer's `result` and `reason` in `detail` | yes |
| `delivery.print_failed` | "The print failed.": the printer's own report says the print ended (`FAILED`) with no cancelling code, and it was not waiting for a person with a fault; its codes in `detail`, the fault in the final report's `printer_fault` (null when none). An error code while the print is paused or running is not this: it is the stage `waiting_for_person` | yes |
| `delivery.print_ended_while_waiting` | "The print ended while the printer was waiting for someone.": the print ended while it waited for a person with a fault, and with no cancelling code (`where.stage` `waiting_for_person`); the fault in `printer_fault`. A print that ends with a cancelling code is no failure: it ends `cancelled` with `stopped_by` `{"kind": "printer"}` ([How a print ended](#how-a-print-ended)) | yes |
| `delivery.print_vanished` | For two minutes (`PRINT_VANISH_SECONDS`) the printer's reports showed the print not under way (another file, none, or idle with ours named) without a finish (one that names no file counts for a print seen going, [How a print ended](#how-a-print-ended)); five (`RESTORED_VANISH_SECONDS`) for a print taken up from its record after a restart until it is seen under way | no |
| `delivery.outcome_unknown` | Past the start gate, the relay stopped following the job: the caller's stop-following of a stale job, or 24 hours (`OUTCOME_UNKNOWN_AFTER_SECONDS`) of continuous staleness. The print may be running, finished or never started; check the printer (`detail` says which, and for how long nothing fresh was heard) | no |

`delivery.job_expired` (nothing heard for six hours) is gone: silence alone ends a
delivery job only after a day (`OUTCOME_UNKNOWN_AFTER_SECONDS`) past the gate, as
`delivery.outcome_unknown`.

The six codes of the connection check (`delivery.check_unreachable`,
`delivery.check_system_in_the_way`, `delivery.check_secure_connection`,
`delivery.check_access_code`, `delivery.check_no_message`, `delivery.check_file_port`) are
the connector's own and never reach a page; their sentences are in
[The connection check](#the-connection-check), and each has a test that produces it on
purpose (`connector/tests/test_connector_connection_check.py`, and against the simulated
printer `simulator/tests/test_simulated_connection_check.py`).

No error report carries a meaning of the printer's code: the printer's own words for it are
`printer_fault.message`, from the fault tables, and PenguinSlicer's own words beside them
are `printer_fault.hint`, from the relay's table of hints (below). Of the codes of a stop at
the printer (`faults.STOP_KEYS`, `0300400C` and `0500400E`), `0300400C` was seen on Sat
2026-12-05; `0500400E` is believed, from Orca's table.

**PenguinSlicer's hints beside a fault.** `faults.HINTS` maps a fault's key to words of ours
and the date they were seen to apply; `faults.hint(key)` reads it, and
`printer_reading.Fault.as_object()` adds `hint` to the contract's `printer_fault` when the
table holds one. One row: `05008086` ("Toolhead Camera is dirty…" in the tables), "This can
also mean that something is still on the plate.", seen Sat 2026-12-05, when the H2S paused
with that code while a part of the print before was still on the plate. A hint is data, as
the fault tables are; the page shows it under the printer's sentence and apart from it.
*Tests:* `test_each_hint_is_ours_dated_and_for_a_key_the_tables_hold`
(`relay/tests/test_relay_faults.py`),
`test_the_contracts_check_refuses_a_planted_word_in_a_hint_and_the_relays_hint_is_the_examples`
(`tests/test_words.py`), and the replay of that print (`relay/tests/test_relay_end_settle.py`).

### How a print ended

Built in PR-10, and the relay's part of the print stop from PenguinSlicer in PR-11
([The print stop](#the-print-stop)). When the printer's
report ends a print the relay follows (`FINISH`, the connector's `finished`, or `FAILED`,
its `error`), one function decides how, `deliveries.ending(finished, fault, was_waiting,
print_stop)`, where `fault` is the relay's reading of the printer's fault at the end and
`was_waiting` whether the delivery job stood at `waiting_for_person`:

| What the relay sees | The record | The final report | `last_print.ended` |
|---|---|---|---|
| The printer reports the print finished | `ended` `done` | `done` | `done` |
| A print stop the connector sent, then the print ended other than finished, or the printer no longer shows it | `ended` `cancelled`, `stopped_by` `{"kind": "user", "user_key", "name"}` | `cancelled`, `stopped_by` `{"kind": "user", "name", "you"}`, `printer_fault` null | `stopped` |
| The print ended and its fault is an error of the print whose key is in `STOP_KEYS`, with the end or within `end_settle_s` after it (below) | `ended` `cancelled`, `stopped_by` `{"kind": "printer"}` | `cancelled`, `stopped_by` `{"kind": "printer"}`, `printer_fault` null | `stopped` |
| The print ended while it waited for a person with a fault, and no sign of a stop | `ended` `failed` | `failed`, `delivery.print_ended_while_waiting`, `printer_fault` | `failed` |
| Any other bad ending | `ended` `failed` | `failed`, `delivery.print_failed`, `printer_fault` (null when none) | `failed` |

**A finish that names no file.** A P1P's report names no file after a finish (seen Fri
2027-01-01), and a Prusa's has no name when its printer connector started again after the
print. `Delivery.finished_without_a_name` takes such a report as this print's finish, at once
and by the same rule as one with its name, when it says `finished` and 100 percent, the
printer's reports showed this print going, and none since named another file or showed a
print going without this one's name (`Delivery.last_seen_going`). After a restart the record
says the print was seen going: a stage of it marked, or, for a printer that reports no
stage (a Prusa), its figures (`figures_given`) beside the acknowledgement (`printer_file`).
That another print was seen is in memory only. A finish with no name before the print was
seen going may be the previous print's, and one below 100 percent or an end that is no finish
(`FAILED`) with no name says nothing of this print: the two minutes of
`delivery.print_vanished` decide, but for a print stop sent and an end already held (below).
*Tests:* `test_relay_deliveries.py` (`test_a_finish_with_no_file_named_ends_a_print_seen_going`,
`test_no_other_report_without_our_name_is_our_finish` and the two of a left-over finish with
no file named), `test_relay_last_ending.py::test_a_print_that_finished_in_a_silence_at_a_printer_that_then_names_no_file`,
`test_relay_prusa.py::test_a_finish_heard_by_a_connector_started_again_names_no_file_and_is_the_prints`.

Every final report carries `printer_fault`, null when the printer set none, for a stopped
print and for a delivery job that ended before the print. A stopped print keeps `ended`
`cancelled` in its record, with `stopped_by` beside it, so a relay of the previous deploy
reads it as cancelled and refuses no group during or after a deploy
(`test_a_record_of_a_stopped_print_is_read_by_the_previous_code_as_cancelled` holds a copy
of that deploy's check). `last_print` gains `stopped_by` (`{"kind": "printer"}`, or for a
user `{"kind": "user", "name", "you"}`) and `printer_fault` (null with `stopped`); its
`error` is null with `stopped`. The `delivery_ended` line carries `stopped_by` (`printer` or
`user`) beside `ended` `cancelled`. After any ending the printer's `state` is `free`: with no
delivery job going, a printer whose main state is `error`, `idle` or `finished` reads `free`,
whoever started the print and however it ended. A cancel of a stopped print is
`delivery.already_finished`, not a cancel.

**The ending's code is looked for in `print_error`, then in `fail_reason`**
(`printer_reading.END_FAULT_FIELDS`, `Reading.end_fault`): at an end, `Delivery.print_report`
hands `ending` the code `end_fault` holds, else the fault as read (a health report). Seen on
Sat 2026-12-05 after a stop from the page: `print_error` cleared after the end while
`fail_reason` kept `"50348044"` (0300-400C) until the next print, so a stop read after a
restart, or late, is still a stop; read at once, never held for a cancelling code.

**The cancelling code after the end.** Seen on Sat 2026-12-05: a stop at the H2S's screen
went `FAILED` with `print_error` 0 and the stage unchanged, the stage -1 a second later, and
`0300400C` came 4.6 s after `FAILED`. So an end other than finished with no sign of a stop
(the rule's verdict `failed`) is held: `Delivery.held_end` keeps when it was first shown and
the rule's verdict, taken again from a later report that says more of the fault (a fault
where there was none, an error of the print where there was a health report alone,
`_says_more`), so a fault that comes after the end is kept and one that clears is not lost;
the delivery job stays as it stood (its stage, its fault)
until a cancelling code arrives, which ends it stopped at the printer, or until
`end_settle_s` (`RelaySettings`, `deliveries.END_SETTLE_SECONDS`, 15 s) have passed, when the
held verdict stands, at the next report or round (`refresh`). A report that shows the print
going again drops the hold. A cancelling code in a report that no longer names the print,
while an end is held, is still the sign of its stop. While held the delivery job is live, so
`may_hold` holds no sync of its connector and the next report comes within the connector's
tick. The hold is in memory only: after a restart the next report that shows the end holds it
again. The fast suites' benches set `end_settle_s` 0 but in the tests of the hold. Both
the codes and the field are data (`faults.STOP_KEYS`, `printer_reading.FAULT_FIELDS`), so a
calibration from the log changes a table, not code. A printer that ends a stopped print
without any cancelling code ends it as the rows below the stop say, by its fault.

*Tests of the hold:* `relay/tests/test_relay_end_settle.py`, with the replay of the second
real print of Sat 2026-12-05, its values only (a pause on `0500-8086` while homing, a resume
at the printer, a second pause on `0500-808C`, `FAILED` then `0300400C` 4.6 s later: stopped
at the printer), and one test for each case: decided at 15 s and not at 14.9, decided by a
later report past it, a code with the end read at once, a code in a report that no longer
names the print, a print going again, and a finish never held.

*Tests:* `TestTheEndingRule` in `relay/tests/test_relay_deliveries.py`, one for each row;
in `relay/tests/test_relay_service.py`, the record, the final report and `last_print` of
each row (`test_a_print_the_printer_reports_finished_ends_done`,
`test_a_print_ended_with_a_cancelling_code_is_stopped_at_the_printer`,
`test_a_print_that_ended_while_it_waited_with_a_fault_ended_while_waiting`,
`test_a_print_failed_at_the_printer_carries_the_printers_fault`),
`test_the_icon_reads_free_after_a_stop_at_the_printer`,
`test_a_record_of_a_stopped_print_is_read_by_the_previous_code_as_cancelled` and
`test_an_upload_that_failed_says_the_printers_storage_may_be_full`.

### The last print's ending and the printer notice

Built Tue 2026-12-08 from [the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)
and [its build plan](../docs/plans/2026-12-08-last-print-ending-plan.md), against fakes and
the simulated printer's scenarios, not yet seen at the H2S. The shapes are the contracts'
([the relay's](../contracts/relay-caller.md#the-last-prints-ending),
[the page's](../contracts/wizard-front-server.md#the-last-prints-ending-and-the-printers-state)).
The rules, the record's form and the page's object are `endings.py`; when each is read and
written is `service.py` (`printer_seen`, `_delivery_ending`, `_end_at_printer`,
`_printer_word`, `_write_ending`, `_notice_step`, `_ending_round`).

**`state` says only what the printer can do now.** With no print going it is `free`, whatever
the main state (`FREE_STATES`: `idle`, `finished`, `error`) and however the last print ended.
Seen in the hosted log of Sat 2026-12-05 22:28 to Sun 2026-12-06 21:59 (Pacific): `FAILED`
stood about 18 h 44 min after a print stopped from the page, `FINISH` stood until the
connection was lost, and the printer took the next print straight from `FAILED`.

**Where the last ending is taken from**, the latest winning whichever rule gave it
(`endings.replaces`; an ending held whose `ended_at` lies after the relay's clock, from a
clock stepped back or a damaged record, is replaced by the next, so that it cannot hold back
every later one):

| Rule (`rule`) | When | Read by |
|---|---|---|
| `delivery_job` | A delivery job of the pairing that holds now (its connector the record's, sent at or after `paired_at`) ends as a print: `done`; `cancelled` with `stopped_by` (`stopped`); `failed` with `start_sent_at`; `stopped_following`; `given_up`. A cancel before the start and a send that failed before it are no print | `_write_moments`, once a process, through `_delivery_ending` and `endings.from_delivery`; the id is the delivery job's |
| `seen_at_printer` | A print the relay saw going (`running`, `paused`) whose name carries the id of no live delivery job of the group, then shown ended: `FINISH` `done` at once; a print stop sent for its watch (in the record, or once dropped in `_stopped_here`), `stopped` by that user; a cancelling code (`print_error`, then `fail_reason`), `stopped` `{"kind": "printer"}`; `FAILED` with neither, held `end_settle_s` (15 s) from the first end read, then `failed` with the fault that says most (`_says_more`); `IDLE` with neither ends nothing (believed). A print whose name carries a delivery job of the group that ended `stopped_following` or `given_up` keeps its sender, description and delivery | `printer_seen` at each sync, `_ending_round` at each round for a held end; while held, `may_hold` holds no sync |
| `printer_word` | `FAILED` (`error`), no delivery job going and no print seen ending, and the record knows no ending or one the printer contradicts (`done`, `stopped_following`, `given_up`): a cancelling code `stopped`, another `failed` with it, none `failed` with no fault. `FINISH` alone is none | `printer_seen`; written once for the print: again only for another `ended` or fault |

**The id.** A delivery job's id for `delivery_job`; for `seen_at_printer`, `e` and sixteen
lowercase hexadecimal digits, `endings.new_id`, the SHA-256 of the group, the connector, the
pairing's `paired_at`, the print's name and the id of the ending the record held when the
print was first seen going (*proposed*): each print gets a new one, and two relays that saw
the same print give it the same one; `null` for `printer_word`.

**The times.** `ended_at` is when the relay first read the end (`Delivery.end_read_at`, the
start of its wait for a cancelling code; for `seen_at_printer`, the held end's `first_at`);
for `stopped_following` and `given_up`, and a print stop whose print the printer no longer
shows, when the delivery job ended. `ended_after` is the last sync that showed the print
going (`Delivery.going_at`; `_Heard.going['at']`), in memory only: after a restart it is
`null` until the print is seen going again, so an ending learned after a restart in a silence
is a bound, never news. `null` both for `printer_word`. `ended_age_s` is whole seconds since
`ended_at` at each answer.

**The record.** `last_ending` in the printer record (`rule` and the page's keys but
`ended_age_s`, `sender` and a user's `stopped_by` with their `user_key`, `printer_fault`
`{code, message, kind}` without the hint), left out until the first ending, `format` still 1.
`_write_ending` writes it by a conditional write when `endings.replaces` says it takes the
held one's place (another id; for `printer_word` another `ended` or fault; never one that ended
before the one held), so two relays write one ending once, and writes `printer_ending` once,
in the process that wrote it. A store that refuses it is `record_write_failed` with `what`
`last_ending`, written again at the next round (`_endings_due`). A relay of before rewrites the
whole record and keeps the key; a record of before has none. Unpairing removes the record and
the ending with it, and `_remove_paired` drops what memory held toward one. The printer object's
`last_ending` (`endings.for_page`) gives `you` by user key, the hint afresh from
`faults.HINTS`, and `ended_age_s`; one the relay cannot read is `null`.

**The printer notice.** `_Heard.standing` keeps when each health report of level 1 or 2
(`SERIOUS_LEVELS`) was first read in the current stretch with no print going; a report gone
from the printer's report, or a print going, ends its stretch. One that has stood
`RelaySettings.printer_notice_after_s` (30.0) is a notice; the printer object's
`printer_notice` is the most serious (the lowest level, the first read of equals) as a fault
(`{code, message, kind: "health"}`, `hint` when the relay's table holds one), with `state`
`free` only, `null` otherwise. Counted on the clock at each sync, answer and round, so it comes
with no new report. In memory only: after a restart the 30 seconds count again. A level 3 or 4
report is never a notice and never moves `state`. A send is never refused for a notice.

**The lines.**

| Event | When | Fields |
|---|---|---|
| `printer_ending` | Each ending written to the record, once, by the process that wrote it (`log_fields`: its nulls kept) | `group`, `connector`, `ending_id`, `rule`, `ended`, `from_penguinslicer`, `delivery`, `stopped_by` (its `kind`), `printer_fault` (its `code`), `ended_at`, `ended_after`, and from the printer's last report `main_state`, `print_error`, `fail_reason` as given, and `health` `[{code, level}]` |
| `printer_notice` | A health report of level 1 or 2 reaches its 30 seconds (`notice` `came`), and one that came goes (`went`) | `group`, `connector`, `notice`, `code`, `level`, `stood_s` |

**Every reading is a row**, seen or believed: `END_FAULT_FIELDS` and `SERIOUS_LEVELS` above;
the rest of the design's table in [The relay's reading of the printer's report](#the-relays-reading-of-the-printers-report).
A print that fails by itself has never been seen at the real printer: `failed_by_itself` is
invented. A report cut for size (`printer_report_cut`, over 49,152 bytes) keeps no
`fail_reason`, so its ending is read from `print_error` alone.

*Tests:* `relay/tests/test_relay_last_ending.py` (each rule and its rows, the later first, no
print no ending, a print no longer followed keeping its sender, exact, span and bound, a
restart in a silence, a stop from the page read from `fail_reason` after a restart,
`fail_reason` never a print's fault or a notice, the record across a restart, a record of
before, a relay of before, unpairing, a write the store refused, the `printer_ending` line,
and the four scenarios played into the relay); `test_relay_printer_notice.py` (30 seconds,
the most serious, a short prompt, a print going, the lines, a restart);
`test_relay_state.py::test_free_whatever_the_last_print_did` and
`::test_a_level_3_report_on_a_usable_printer_raises_nothing`;
`test_relay_printer_reading.py::test_the_fail_reason_row_is_marked_and_read`;
`test_relay_two_relays.py::test_two_relays_write_one_ending`.

### The print stop

Built in PR-11, both halves, with the front server's request (`POST /api/printer/print-stop`,
[the front server's details](../front/README-details.md)) and the wizard's Stop print. Any
user of the group may stop any print the printer is running, whoever sent it and wherever it
was started.

**Asking.** `Relay.stop_print(asker, print_id)` takes the printer object's `current.print`:
a delivery job's id, or the id of the connector's watch of a print not sent from
PenguinSlicer (`w` and sixteen hexadecimal digits, the sync body's `watching.id`). It is
counted in the user's ten changes a minute (`429` past them), then answers `409` in this
order: `delivery.already_finished` (the delivery job has ended), `delivery.nothing_printing`
(a watch's id other than the watch the relay holds, or none), `delivery.not_started`
(`action` `cancel`: the start was not yet allowed), `delivery.print_stop_unavailable` (the
connector did not list `print_stop` in its last request). Any other id, and a delivery job
of another group, raise `UnknownDelivery`. Otherwise the print stop is written to the
printer record's `print_stop` (`{"id", "print", "watch", "job", "asked_by",
"asked_at", "given_at", "sent_at", "state"}`, `id` `s` and sixteen hexadecimal digits)
before the answer, `202` with the printer object; a store that fails raises
`StoreUnavailable`, changes nothing and counts nothing. One print stop for a printer: a
press for a print whose print stop is `asked`, `given` or `sent` answers `202` with that one
and writes nothing, also from another front server process (the record's conditional write
reads it again). `watch` is the watch the relay holds for that print when asked, null when
none (a print stop pressed before the printer shows the print); `job` the delivery job's id,
or the watch's `job` only while that delivery job of the group's current pairing has not
ended (`_going_delivery`): a reprint at the printer's screen of a file sent earlier names an
ended or forgotten delivery job, and its print stop names the watch alone (`job` null), judged
from the printer's state as any print started at the printer.

**Giving and learning.** At each sync of a connector that lists `print_stop`, the sync's
answer carries `print_stop` `{"id", "watch", "job"}` while it is `asked`, `given` or
`sent` (after `sent`, so that a connector whose word was lost says it again), but never while
the connector watches a print other than the watch the print stop names. The first giving
writes `given` and `given_at`. A sync's `print_stops_sent` (the first twenty ids read) that
names the print stop makes it `sent` with `sent_at`, once; an id named again changes
nothing. It is read before the sync's snapshot, so that a print that ended in the same
report ends stopped, and a relay restarted after the connector sent learns it at the next
sync. From then the delivery job's print (`Delivery.print_stop_by`, also set from a record
read after a restart) that ends other than finished, or that the printer shows no more, ends
`cancelled` with `stopped_by` the user who asked ([How a print ended](#how-a-print-ended)).

**Its minute and its thirty seconds** (`RelaySettings.print_stop_lapse_s`, 60, and
`printer_not_stopped_s`, 30), applied at each sync, each round (`tick`) and each status
request, so a status request between two rounds sees them: `asked` or `given` 60 s after
`asked_at` (across a restart) becomes `lapsed`; `sent` 30 s after `sent_at`, while the
print still goes or waits, becomes `not_stopped`. Neither is given again; the page then shows
`delivery.print_stop_lapsed` or `delivery.printer_did_not_stop` and offers Stop print again,
which makes a new print stop.

**The printer's answer.** A sync's `print_stop_answers` (`{"id", "sequence_id", "answers"}`,
the printer's answers to the stop message, passed on by the connector as heard) is read by
`Relay.print_stop_answered` just after `print_stop_heard`, so that a stop sent and answered
in one sync is known sent. `read_stop_answers` keeps the first five answers (`MAX_STOP_ANSWERS`),
each `result` upper-cased, `reason` cut to 80 characters (`MAX_ANSWER_TEXT`), any
`sequence_id` given kept as text and cut the same (one of another form is still a sequence
id, never the case of none), `is_from_mqtt` when a yes or no. `answers_our_stop(answer, sequence)` is
the one rule for which answer is to the connector's own message: it carries that message's
`sequence_id`, or carries none and `is_from_mqtt` `true` (the H2S's answer to the plain form
on Sat 2026-12-05); a stop at the printer's screen is echoed with a `sequence_id` of its own
(`"285"` was seen) and is not ours. The first of ours decides, once, for a print stop
`asked`, `given`, `sent` or `lapsed` of this connector: a `result` other than `SUCCESS` makes
it `not_stopped` at once with `refused` `{"result", "reason", "at"}` in the record, the line
`print_stop_refused` (`result`, `reason`) and the stop withdrawn from the print's end; the
page shows `delivery.printer_refused_stop`, "The printer refused to stop the print." and "The
print can be stopped on the printer's screen.", with the printer's `result` and `reason` in
`detail`, and offers Stop print again. A `SUCCESS` writes `accepted_at` and the line
`print_stop_accepted`; the print's end decides the rest, and a refusal read after it (the
success having left the connector's last five answers) changes nothing. An answer repeated
at a later sync changes nothing; an answer not ours, or naming another print stop, changes nothing.
*Tests* (`relay/tests/test_relay_print_stop.py`):
`test_a_refusal_by_the_printer_ends_the_print_stop_at_once_with_its_reason`,
`test_an_answer_is_to_the_connectors_stop_by_its_sequence_id_or_over_mqtt_with_none`,
`test_an_answer_not_to_the_connectors_stop_or_to_another_print_stop_changes_nothing`,
`test_a_success_is_a_line_once_and_the_print_ends_stopped_by_that_user`,
`test_answers_of_another_shape_are_read_as_none`,
`test_only_the_first_five_answers_are_read_and_their_texts_are_cut` and
`test_the_contracts_example_of_a_refusal_is_read_as_one`. A print stop that is `not_stopped`, or that a print stop of
another print replaced, no longer decides how its print ends (`PrinterRelay.print_stop_withdrawn`,
the reverse of `print_stop_sent`, applied wherever the record is read as `not_stopped`, so every
front server process and a restarted relay agree): a later failure ends `failed` with its fault,
and a cancelling code ends stopped at the printer. When the print ends, however it ends, the print stop is removed
from the record: a print that finished first ends `done`. A print ended after the stop was
sent leaves the printer reading `free`, its main state `error` or `idle` included, until it
shows a print again.

**What the page reads.** `current` gains `print` (the delivery job's id; for a print started
at the printer the watch's id, null while the connector names none), `stop_offered` (the
connector listed `print_stop` and the start was allowed, or a watch is named) and
`print_stop` (`{"state", "by": {"name", "you"}, "asked_at", "error"}`, the group's print stop
of this print). A delivery job's report carries the same `print_stop` while it goes on, and
`stopped_by` `{"kind": "user", "name", "you"}`, `you` by user key for each answer, a
stream's included. `at_the_printer` gains "To stop the print instead, press Stop print."
when the connector can stop a print.

**Lines**, each with `user_key` and `user_name` of who asked, `group`, `connector`,
`print_stop`, `print`, `delivery` and `watch` when set: `print_stop_asked`,
`print_stop_given`, `print_stop_sent`, `print_stop_lapsed`, `print_stop_not_stopped`,
`print_stop_refused` and `print_stop_accepted` (each with the printer's `result` and
`reason`), `print_stop_dropped` (`why`: the print finished first, the print ended, or a print
stop of another print replaced it), and `stop_print` for the request.

**Abilities.** Both halves list the same five, `fault_codes`, `filament_sources`,
`print_stop`, `printer_messages` and `remove_files` (`abilities.RELAYS` and the connector's
`abilities.OURS`, held equal by `tests/test_abilities_together.py`); the relay gives a print
stop only to a connector that listed `print_stop` in its last request.

**The connector's part** (`print_sighting.py`, `print_stop.py`, `printer.py`,
`run_loop.py`). Each reason is the connector's because only it sees the printer:

- *Each unbroken watch has an id.* `Watch.id` is `w` and sixteen hexadecimal digits
  (`secrets.token_hex`), new for each watch, so the same file printed again is another
  watch; `Watch.job` is the delivery job's id its name carries. `started_by_us` maps a
  delivery job this process sent the start command of to the first watch that showed it (the
  last 50, in memory only: a restarted connector has none). To a relay that lists
  `print_stop`, every sync body carries `watching` (`{"id", "job"}`, null when no print is
  going or waiting, or what is known is not whole and fresh) and `print_stops_sent`.
- *The one message that stops a print.* `PrinterLink.stop()` publishes
  `printer.stop_message(STOP_FORM, …)` on the library's command topic through its paho
  client, waits up to `STOP_PUBLISH_LIMIT_S` (5 s) for it to leave, returns whether it was
  published, and never raises. `STOP_FORM` is `"orca"`: `{"print": {"command": "stop",
  "param": "", "sequence_id": "<n>"}}` at QoS 1, `n` a count from a random start between
  `STOP_SEQUENCE_FROM` (10⁸) and twice it, so that it is never the small count of a stop at
  the printer's screen; `last_stop_sequence` keeps the last one sent. *Seen* on Sat
  2026-12-05: the H2S answered the printer library's plain form (`"library"`,
  `{"print": {"command": "stop"}}` at QoS 0) with `{"command": "stop", "is_from_mqtt": true,
  "reason": "ERROR COMMAND", "result": "FAIL"}` and went on waiting, while every command it
  accepted carried a `sequence_id`. *Seen* later that day: the H2S stopped a print that was
  printing on Orca's form and answered `result` "SUCCESS". Changing the form is that constant and that function;
  the upstream check pins the library's own payload and command topic. The connector sends
  no other command of its own: the start and the request for the whole report are the
  library's (the start, `project_file`, was accepted with a `sequence_id` the library sets).
- *The printer's answer.* From the moment a stop message is published, `PrinterLink` keeps
  each message on the report topic whose `print.command` is `"stop"` with a `result`
  (`stop_answer`: `result`, `reason`, `err_code`, `sequence_id`, `is_from_mqtt`, each plain,
  a text cut to `ANSWER_TEXT_LIMIT`, 80), the last `STOP_ANSWERS_KEPT` (5), until the next
  stop message; `stop_answers()` gives them with the `sequence_id` sent, and
  `stop_answers_heard` counts them. To a relay that lists `print_stop`, every sync carries
  `print_stop_answers` `{"id", "sequence_id", "answers"}` for the print stop the relay last
  gave, when this process published its message, else null; a new answer makes a sync due at
  once (`_answer_unsynced`), not at the sync's rhythm. The connector judges nothing: which
  answer is its own and what it means are the relay's.
- *The rule, in one function,* `print_stop.may_stop(stop, watch, whole, fresh, acted,
  started_by_us)`: not acted on yet; what is known whole and fresh; a watch current; and
  the print stop names that watch, or names none and this process started its delivery job
  under that watch. Then the id is claimed in `Acted` (`claim`, one step under its lock, since
  the loop's sync and the held sync may be answered with the same print stop on two threads),
  `stop()` once, and the id kept (the last 50) with whether it was published, the telemetry event `print_stop_sent` and the screen line "Stopping the
  print, as asked in PenguinSlicer.". Held back, nothing is sent and nothing said to the
  relay but `print_stop_held` (`why`: `not_known`, `no_print`, `another_watch`,
  `not_started_here`), once for each print stop and reason; the relay lapses it at its
  minute. A sync answer's `print_stop` of another shape is dropped with a `note`, never
  acted on (`print_stop.read`).
- *Telling the relay.* `print_stops_sent` names the id the relay gave in its last answer
  when its message was published here, at every sync while the relay still gives it, so a
  sync lost to a deploy, a restart of the relay or the network loses nothing. Nothing is
  kept on disk.

One window remains, by design: a print begun at the printer's screen between the
connector's last whole, fresh look and the printer reading the stop would be stopped, since
the printer's stop message names no print.

Believed, not seen from the H2S: whether a stopped print ends `FAILED` or `IDLE`; both end
the delivery job stopped by the user once the stop was sent.

*Tests:* `relay/tests/test_relay_print_stop.py` (each row of the design's table "What
happens to a print stop", the minute and the thirty seconds, the store, restarts, two users
at once, each refusal, the connector without the ability, hostile `watching` and
`print_stops_sent`), `test_each_step_is_a_line_with_the_user` in
`relay/tests/test_relay_log.py`.

### The warning answer

A user's answer to the warning a paused print waits on
([design](../docs/specs/2026-12-22-printer-warnings-design.md)). The shapes are in
[the wizard and the front server](../contracts/wizard-front-server.md#answering-a-warning) and
[the connector and the relay](../contracts/connector-relay.md#a-warning-answer).

| Module | Holds |
|---|---|
| `relay/…/pause_warnings.py` | The three sets of codes (`ANSWERABLE`), with the day each was seen passed at the H2S or None for one only believed; what each set may be answered with, and what the connector is given for it (`ANSWERS`); the relay's words; the models whose warnings may be answered (`ANSWERABLE_MODELS`), with the evidence that adds one; `pause_of`, which reads a pause from a report |
| `relay/…/warning_answers.py` | `WarningAnswers`: the answer in the printer record, its states, what a sync is given, what the page reads |
| `relay/…/camera_pictures.py` | `relay.pictures`, [the camera](#camera-pictures), asked one thing, `can_take(group, printer)`: whether to offer a picture beside the warning |
| `connector/…/warning_answer.py` | The connector's own look before it sends (`why_held`), and which pause a report shows or shows left; the run loop sends or holds (`_settle_warning_answer`) |

**To add or remove a code,** change `ANSWERABLE`. No new connector is needed.

**To add a model,** find in the log, from a printer of that model, what `ANSWERABLE_MODELS` asks for: whole
reports with `gcode_state`, `print_error` and `err` together, another `err` at each of two pauses of one
print, and `ignore` taken. A printer that reports only what changed can show, for one message, a new
warning under the mark of the last one.

**A recent report.** The connector sends only on a report younger than `WARNING_REPORT_SECONDS` (3; the H2S
reports about every 1.1 seconds). With an older one it asks for a whole report and waits
`WARNING_REPORT_WAIT_SECONDS` (5), then holds the answer for good. In both a sleep of the computer counts
([How a start is decided](#how-a-start-is-decided)), so no answer from before one goes after it.

**One pause, one message.** Three things keep it. The connector remembers the pause it last sent for until a
report, taken under the lock that keeps two sync answers apart, shows it left. The relay writes `given` before it hands an answer out, so that after a connector's
restart it knows a message may have gone (`never_sent`) and closes the pause. And a second press on a
lapsed answer keeps that knowledge (`earlier`). What remains possible: a message sent on a report up to 3
seconds old, or held up in a stalled connection, arrives after somebody answered at the screen. Whether
the printer then compares its `err` with the warning it shows is not known
([the session's step](../docs/guides/session-at-the-h2s.md#an-ignore-that-names-another-warning)).

**Why a pause has a mark.** The H2S gives the same code for the same warning raised twice, and nothing
else in its report tells the two pauses apart but `err`. An answer without that check could pass a
warning nobody has seen. A report with no `err` of that form therefore offers no buttons.

**A `bed` warning** is answered like a `camera` one: the relay asks nothing about a picture, and the question
is the page's. `pause_warning.picture` is `offered` for every set while `pictures.can_take` says so.

**A `failing` warning** is the printer's own detection of a failing print, `0300-8003`. Orca's and Bambu
Studio's table for the H2S gives it the buttons 3, "Resume (defects acceptable)", and 5, "Stop Printing", and
a button 1 neither program knows. Button 3 sends `resume`. So the page offers **Ignore and continue** alone,
and the connector is given `try_again`, which it sends as `resume`. All of it is believed: no such pause was seen.

Left for a person at the printer, though they stand near it: filament piled up in the waste chute (`0300-800A`,
`0C00-8005`), a nozzle clogged, covered or clumped with filament (`0300-8016`, `0300-8014`, `0C00-8043`),
filament that does not come out as it should (`0300-800D`, `0300-801A`, `0300-801C`, `0300-801E`, `0700-8016` and
the same code of other units), and a skipped step of a motor (`0300-800C`). `0C00-C004`, "Possible spaghetti failure
was detected.", is not listed either: no table gives it a button, so nothing says that it pauses a print.

**Settings** (`RelaySettings`): `warning_answer_lapse_s` 60, `warning_not_answered_s` 30.

**Lines**, each with who pressed, the printer, the fault, the mark and the watch: `warning_answer_asked`,
`_given`, `_sent`, `_accepted` and `_refused` (each with the printer's `result`, `reason` and `err_code`),
`_worked`, `_lapsed` and `_closed` (`why`, when the connector held it), `_no_effect`, `_dropped` (`why`), and `answer_warning` for the request. The connector
writes `warning_answer_sent` and `warning_answer_held` (`why`). The printer's whole reply is a printer
message in the log like any other. Whether the H2S takes these commands from the network is not yet
seen: the first `warning_answer_accepted` or `warning_answer_refused` line settles it.

### Printed files removed from the printer: the connector's half

Built in PR-12 (T12.2). The relay names the files to remove (the sync answer's `remove`, read
by `relay_client.read_remove`: its first 20 texts, anything but a list none), each a name the
connector gave it as the acknowledgement's `printer_file`. The connector sends `printer_file`,
to a relay that lists `remove_files`, on every acknowledgement of a delivery job from the
moment its upload began (and for a job it finds printing, or with its start granted), the
very name `_run_job` wrote; a job that ended before its upload names none.

- *The rule, in one function,* `file_removal.may_remove(name, snapshot, whole, fresh, hold,
  running_job, start_note)`: the name is exactly of the form the connector writes
  (`own_name`: `suffixed_name(safe_file_name(<name>), <job id>)`, no folder, ending
  `-j<the job's id>.gcode.3mf`); what is known is whole and fresh; the printer's main state is
  `idle`, `finished` or `error` (no print going or waiting, and not unrecognised); no start is
  unsettled (`RunLoop.hold`); no delivery job runs in this process (the upload and the removal
  share the printer library's one file connection); and the name is not the one the note of a
  start names (a note that cannot be read removes nothing).
- *The main loop,* `RunLoop._remove_named_file`, after each tick's sync: at most one removal a
  tick. A name not of the connector's form is refused and said once while named
  (`file_removed`, `outcome` `refused_name`). The printer's answer to the delete decides,
  with its listing after a 550 that does not say that the file is missing (next point):
  `removed` and `not_on_printer` are named in the sync body's `removed`, to a relay that lists
  `remove_files`, at every sync while the relay still names the file, so a sync lost to a
  deploy loses nothing. `unconfirmed` is not, and the file is tried again at a free moment
  after the wait of the retry policy (`retrying.py`, up to 60 s), each file by itself; a file
  not tried yet goes before one that failed. A file its own job removed (the last 50,
  `MOST_GONE`) is named in `removed` once the relay names it, and not asked about again.
  Nothing else is removed that no sync answer named, and nothing is kept on disk.
- *A 550 in other words* (seen from a P1P on Fri 2027-01-01, for a file already removed): the
  connector lists the upload folder, and the file is `not_on_printer` when the listing came
  whole and no line could be it (`printer._is_not_listed`). It stays `unconfirmed` when a line
  holds the job's id in any spelling, a name that is the beginning of the file's, or a short
  name of DOS; when a line cannot be read, the listing is empty or did not come; and when the
  file's name is not plain ASCII. `detail` is the printer's answer with the file's name
  written `[file]`, then what the listing showed.
- *Nothing waits for a removal* but a job that comes while one is under way, which starts at
  its end. The Rust connector's update when idle does not wait for files still named.

Why this is the connector's: "a file is never removed while it prints" is one of the three
rules the design keeps in the connector; the relay chooses the names, the connector checks for
itself that removing is safe now and that the name is one of its own, and the rule that makes
the name stays in one place.

Believed, not seen from the H2S: that the printer lets a file be removed just after its print
and loses nothing by it. So a removal that fails is only tried again.

*Tests:* `connector/tests/test_connector_remove_files.py`.

### Starting from the chosen filament source: the connector's half

Built in PR-14 (T14.2). A job's `print_from`, given to a connector that lists
`filament_sources`, is `{"kind": "external"}` or `{"kind": "ams", "unit": <int>, "slot":
<int>}`; left out, the start command is sent as built (the external spool).

- *The start's fields,* `printer.start_fields(source)`: the external spool is `use_ams`
  false and `ams_mapping` `[0]`, the one form that has run on the H2S; an AMS unit 0 to 3 with
  its slot 0 to 3 is `use_ams` true and `[unit * 4 + slot]`; an AMS HT unit 128 to 135 with its
  one slot, 0, is `[unit]`. Any other shape or number (an extra key, a `bool`, a text, `null`)
  raises `printer.Unnamable`, and `_run_job` acknowledges the job
  `delivery.filament_source_unnamable` before anything is fetched or uploaded. The places are
  the contract's `filament-source-places.json`, which `test_connector_filament_source.py` reads.
  `PrinterLink.start(remote_name, source)` passes them to the printer library's `start_print`,
  which adds no `ams_mapping2` (the upstream suite holds that).
- *The one look after the gate,* `RunLoop._slot_empty` in `_start`, in the same picture as the
  free printer's check, after the start gate and before the note of a start: for an AMS slot,
  `printer.slot_look` reads one path of the merged printer's report, `ams.ams[].tray[]`, units
  and trays matched by their `id` as text or number. Only when the tray is there with no
  `tray_type` is nothing started: the file is removed and the job acknowledged
  `delivery.filament_source_empty_at_start`. When the tray is not there (`no_units`,
  `unit_not_listed`, `slot_not_listed`: a merge after a reconnection, or sources in a form the
  connector does not know), the print is started and a `note` `filament_source_not_seen`
  (`delivery`, `why`, `unit`, `slot`) says so. No presence bit and no material is read, so a
  third form the relay's tables learn needs no change here. The external spool is not looked
  for. The start gate and the note of a start are unchanged.

Why this is the connector's: the mapping is the start command's own wire form, made by the
connector's code from the relay's data; the look must be the connector's because it is the
moment before the command, when what the relay last read may be seconds old.

Believed, not seen from the H2S: that a print starts from the slot the start command names
(seen Sun 2026-12-13 for unit 0 slot 0) and from the external spool when it names none; that an empty slot's tray carries no
`tray_type`; that an AMS HT unit's one tray is numbered 0.

*Tests:* `connector/tests/test_connector_filament_source.py`, and
`test_start_print_passes_use_ams_and_ams_mapping_through_and_sends_no_ams_mapping2` in the
upstream suite.

## The contract's Relay

Built in phase 5, items 2 and 3 of [By phase](#by-phase). `penguin_delivery_relay.Relay`
is the relay of [the relay and its caller](../contracts/relay-caller.md), made with the
store, the sliced files, the clock, the log and the secret keys its caller supplies, with
`start`, `stop`, `tick`, `connector_app`, `slice_use`, `previous_key_connectors`, `started_at`
and a call for each of the page's printer requests. The front server's command runs it
([the front server's details](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer));
printer delivery's own suites and [Try it on one machine](#try-it-on-one-machine) run it
behind the stand-in caller (`together/caller.py`). It is printer delivery's only relay.

| Module (`relay/penguin_delivery_relay/`) | What it holds |
|---|---|
| `service.py` | `Relay` and `Subscription`: the calls, the records, the log and the listeners |
| `connector_app.py` | `relay.connector_app`, the Flask application for every path under `/printer/` |
| `records.py` | The records' names, their times (RFC 3339 in UTC, to the second), `FORMAT` and the reading of a record with its format checked |
| `contract.py` | `RelaySettings`, `SecretKeys`, `Asker`, `SlicedFile`, `Answer`, `SliceUse` and the five exceptions |
| `store.py` | `FolderStore`, the store over a folder, and `check_name` |
| `testing.py` | `store_tests`, the tests any store must pass: a dict of name to a function of one new empty store, which the front server runs against its own store |

**Its working memory is the engine** (`relay.py`, `deliveries.py`). `PrinterRelay` and
`Delivery` hold each printer's last snapshot, each job slot and each delivery job's
reports, keyed by the Onshape group and the printer id together (`PrinterRelay(key=printer_key)`,
the key `(group, printer)`): the group comes from the relay's own signature on the token,
so a record planted or left over never shares a job slot with another Onshape group's. A
printer's other memory is keyed the same way: its outage case, its printer notice, its
watch, its snapshot, its connection change and its endings due. What belongs to a printer
connector is keyed `(group, connector)`: the last syncs (`_heard`), the held syncs
(`_holds`), its abilities, the connector's limits (`connector:<group>/<connector>`) and
verified telemetry. The `Relay` uses the
engine's `claim_job(published=False)` with `publish_job` and `forget_job` (a send holds
the printer's slot while its record is written, and is handed to no connector before),
`store_status`, `hand_out`, `note_connector`, `grant_start`, `peek_start`, `finish_job`,
`cancel`, `stop_following`, `delivery_report`, `facts`, `printer_status`, `refusal_for`,
`ping`, `restore` (a delivery job rebuilt from its record), `tick`, `drain_touched` and
`drain_transitions`; nothing else of the engine is kept. The `Relay`'s own
lock guards its memory only and is never held while it calls the store, the sliced files,
the log or a listener; two writers of one record are kept apart by the store's markers
(`_update` reads the record again on `ConditionFailed` and works its change out again, up
to three times, then raises `StoreUnavailable`).

**Making it.** `Relay(...)` raises `ValueError` for a current or previous key shorter than
32 bytes, reads nothing and starts no thread. It may be made more than once in a process
(the front server's fast suite makes one with each application). `start()` notes
`started_at` and starts the thread `relay-tick`, which does `tick()` every
`RelaySettings.tick_s` (5 s) on the clock's `sleep`; a round that raises writes
`tick_failed` and the thread goes on. A round that ends without an exception sets
`last_tick_at` to the clock's moment, which the front server's failure check reads. `stop()` tells every listener `None`, sets the
thread's stop event, calls `clock.wake()` and joins the thread, raising `RuntimeError` when
it has not ended within 10 s (`STOP_CEILING_S`); a subscription made after the stop is told
`None` at once. `stop()` also answers every held sync at once, and no sync is held after it
([How often a connector talks to the relay](#how-often-a-connector-talks-to-the-relay)).
`stand_down()` is called by the front server when a newer front server holds the store: the
relay's rounds write nothing from then on, until `take_up()`, called when the front server
takes the work up again ([Two relays at once](#two-relays-at-once)).

**`RelaySettings`**, every figure a field with its default (the relay takes the
connector's requests over plain HTTP as over HTTPS, always, and no field changes that):
`held_wait_s` (55), `status_per_minute` (120), `progress_per_minute` (120),
`changes_per_minute` (10), `wrong_codes_per_minute` (10), `syncs_per_minute` (120),
`connector_requests_per_minute` (60), `offers_per_minute` (60),
`offers_per_address_per_minute` (10), `downloads_per_address_per_minute` (30),
`online_s` (120), `offer_fresh_s` (90), `code_life_s` (900), `token_collection_s` (900), `record_keep_s`
(86,400), `tick_s` (5), `delivery_transfer_progress_s` (60) and `delivery_print_progress_s`
(600, [What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads)),
`overlap_s` (120, [Two relays at once](#two-relays-at-once)),
`connection_change_hold_s` (600, a connection change's or an addition's values held, and an
addition's expiry), `values_wait_s` (15, [The three values](#the-three-values)), `pictures_per_minute`
(20), `picture_hold_s` (10), `picture_wait_s` (45) and `picture_kept_s` (120)
([Camera pictures](#camera-pictures)) and
`stale_after_s` (40, `STALE_AFTER_SECONDS`), among others. No setting names a connector's code: no connector is refused
for its code id or build time, and whether it is out of date is decided by its abilities
(`abilities.RELAYS`).

### The front server's requests

Implements [The printer, from phase 5](../contracts/wizard-front-server.md#the-printer-from-phase-5)
in the contract. The page never reaches the relay's routes: the front server answers each
`/api/printer` request by calling the relay in its own process, with the signed-in user's
user key and display name and the current group, already checked against the cookie; the
relay never sees the cookie ([the front server](../front/README.md#running-the-relay-from-phase-5)).
Printer delivery's refusals reach the page unchanged, as error reports with `delivery.*`
codes and the status the relay gives.

| The contract's request | The relay's call | What it does |
|---|---|---|
| `GET /api/printers` | `printers(asker, plate=None, configurations=None)` | With `configurations` (the ids the front server takes from the cookie, in its order), the same over each in turn, each item with `configuration`, one count and one line. `200 {"printers", "connectors", "additions", "removed"}`: the Onshape group's printers `added`, its printer connectors `paired`, the additions `adding` or with a result written within 10 minutes, and the printers removed ([Printer connectors, printers and sending](#printer-connectors-printers-and-sending)) |
| `GET /api/printer` | `printer(asker)` | Kept for pages of before: the printer object of the Onshape group's first printer by name whose `model_standing` is `seen` or `believed`, or `no_printer`; its `state` by the contract's ten rules in order ([What the wizard needs](#what-the-wizard-needs)) |
| `POST /api/printer/connectors` | `pair_connector(asker, code, name)` | [Pairing](#pairing) |
| `PATCH /api/printer/connectors/<id>` | `rename_connector(asker, connector, name)` | Last write wins ([Names](#names-limits-and-the-history)) |
| the same, with another `configuration` | `move_connector(asker, connector, to, name=None, from_name=, to_name=)` | [Moving a printer connector](#moving-a-printer-connector) |
| `DELETE /api/printer/connectors/<id>?pairing=<paired.at>` | `remove_connector(asker, connector, pairing)` | [Removing a printer connector](#removing-a-printer-connector) |
| `POST /api/printer/printers` | `add_printer(asker, connector, name, values, addition)` | [Adding a printer](#adding-a-printer) |
| `PATCH /api/printer/printers/<id>` | `update_printer(asker, printer, save, name=None, nozzles_added=None, nozzles_removed=None)` | A rename and the list of nozzles ([Names](#names-limits-and-the-history)) |
| `GET /api/printer/printers/<id>/values` | `printer_values(asker, printer)` | [The three values](#the-three-values) |
| `DELETE /api/printer/printers/<id>` | `remove_printer(asker, printer)` | [Removing a printer](#removing-a-printer) |
| `POST /api/printer/deliveries` | `send(asker, SlicedFile(...), print_from=None, printer=None)` | The printer named first, then the repeat, then the limit of sends, then the refusals from `delivery.not_paired` on ([Sending](#sending)); else `202` |
| `GET /api/printer/deliveries/<delivery>` | `delivery(asker, id)` | The delivery job's current progress report |
| `GET /api/printer/deliveries/<delivery>/events` | `subscribe(asker, id, listener)` | `Subscription.first`, then each new report to the listener |
| `POST /api/printer/deliveries/<delivery>/cancel` | `cancel(asker, id)` | `cancel_asked_at` written first, then the cancel |
| `POST /api/printer/deliveries/<delivery>/stop-following` | `stop_following(asker, id)` | Stop following, from any user of the group |
| `GET /api/printer/mine` | `mine(asker, configurations=None)` | The user's live delivery jobs and last one in the current group, or over `configurations`, each job with `configuration`: `live` the latest sent and `last_print` the last ended of them all |

Each call hands back an `Answer(status, body, headers)`, the page's whole answer, which
the front server passes on as it is; `headers` is empty but for `Retry-After` on a `429`.
The relay itself makes what the page's contract requires around a delivery job:

- `UnknownDelivery` from `delivery`, `cancel`, `stop_following` and `subscribe` for a
  delivery job of another group, not known, or an id that is not one, alike, with a
  `delivery_unknown` line; the front server answers it with its own
  `front.delivery_unknown`. A delivery job is its group's (PR-10): any user of the group
  may read, follow, cancel and stop following it, there being no permissions inside a
  group.
- Every final report carries `sliced_file_kept`, from `sliced_files.expiry(sender's user
  key, slice, print_live=, last_print_ended_at=)`, `print_live` true when another delivery
  job of the group that uses the slice has not ended and `last_print_ended_at` the latest
  `ended_at` of the group's records for it. A record's `final_report` is kept without it.
- A cancel of a delivery job already cancelled answers `200` with its final report, and
  one already marked `202` with its report unchanged (no new `sequence`), never
  `delivery.already_finished`; a stop-following repeated after it was accepted answers
  `200` with the same final report.
- A refusal of a send carries no `where`: no delivery job exists, and a send is no stage
  (the contract's busy example). The codes' own sentences are those of `CODES`, which item
  16 rewrites in the contract's words.
- Every limit of the page's contract, counted for `asker.user_key` on the relay's
  `RateLimiter` (a fixed window of a minute): `printer`, `mine` and a repeated send
  together (`status`, 120, which `printers` and `printer_values` also count); `delivery`
  (`progress`, 120); a send that is not a repeat, `cancel`, `stop_following`, a pairing with
  a right code, each rename, removal, addition and change of a printer's form together
  (`changes`, 10); and wrong pairing
  codes (`wrong_code`, 10, counted before each `pair_connector` and given back when the answer was
  not a wrong code, so that typings in flight together cannot pass it). Each refusal is `429`
  `delivery.rate_limited` with `Retry-After` in whole seconds from 1 to 60, its `remedy`
  "Wait N seconds, then try again." up to 30 and "Wait a minute, then try again." from 31,
  and its message naming what was limited: "Too many questions about the printer.", "Too
  many questions about your print.", "Too many wrong codes." or "Too many sends and other
  changes to the printer.". `subscribe` counts toward no limit, as the contract says
  ([Following a delivery job](../contracts/relay-caller.md#following-a-delivery-job)); the
  `delivery_unknown` line of a refused id cuts it to 64 characters (`MAX_ID_CHARS`), as
  the front server cuts its own.

A delivery job's id stays `j` and eight hexadecimal digits (`new_job_id`, drawn again
when it names a delivery job the relay already holds), and its
download address `download_path` is `/printer/download/<delivery>/<download>`, with
`<download>` the record's 32 hexadecimal digits.

**The printer object** is built by `_printer_object` from the printer record and its
printer connector record (the view `_paired_view` joins), the
`Relay`'s memory of each connector (`_Heard`: the time of any request since the start, of the
last sync, the code id and build time from the `User-Agent` (`code_from_agent`), kept for
the printer object, and
`abilities`, the names the relay lists that the connector's last request heard listed in
`X-PenguinSlicer-Abilities`), the engine's last snapshot and the
group's delivery job that has not ended. `connector` is `null` until the connector has collected
its token in this process or sent a request with it since (its offers before that are a
stranger's); `outdated` is true when the relay lists an ability (`abilities.RELAYS`) that the
connector's last request heard did not list in `X-PenguinSlicer-Abilities`; the code id
and build time decide nothing. With no
sync since the later of the token's collection and the start: `not_heard_from` for two
minutes, then `offline` with `silent_for_s` from the record's `silent_since` when it holds
one (`silent_at_least` false), else from the start when the token was collected before it
(`silent_at_least` true), else from the collection. A printer that reports no name is named
by its model (`Bambu Lab H2S`, the model id turned into its name by `printer_reading.MODEL_IDS`
when the table lists it), and one that sent neither `Bambu Lab printer` in its record; the
printer object then names it by the model of the last sync's `printer` (`model_name`: its
model id, else the first three characters of its serial number, `093` the H2S), keeping
`Bambu Lab printer` when neither names a model the tables list (`Service._shown_name`).
`current.stale` follows the report's `stale`, which the engine sets past 40 s of silence, and
at once for a printer unreachable or for a print the printer's reports stop showing
([States and stages](#states-and-stages) above). `last_print` is the group's latest
record with `ended_at` within a day among those sent under the pairing that holds now (its
`sent_at` at or after the printer connector record's `paired_at`; `null` with no printer),
with
`error` taken from its final report for every ending but `done` and `cancelled`, and its
`layer` and `total_layers` from the final report, which now keeps the figures of the
printer's report that failed it.

*Tests* (`relay/tests/test_relay_service.py`): each answer against the page's example file,
whole where the story allows (`printer-no-printer.json`, `printer-paired.json`,
`printer-pairing-code-unknown.json`, `printer-already-paired.json`,
`printer-pairing-rate-limited.json`, `printer-rate-limited.json`,
`printer-unpaired.json`, `printer-busy-at-the-printer.json`,
`printer-offline-at-least.json`, `printer-mine-nothing.json`,
`printer-delivery-rate-limited.json`, `printer-cancel-too-late.json`,
`printer-stop-following-refused.json`, `printer-send-accepted.json` but for the random id),
and in shape (`same_shape`: the same keys at every level and the same kind of each value
not null) for the rest, `printer-free.json` among them; `Subscription.first` and each
report handed to the listener against the reports of `printer-delivery-events.txt`, stage
by stage, `fraction` and `expected_s` allowed to be left out when they cannot be known
(the progress report's rule); `print_live` true for the final report of a delivery job
while another of its slice is live; every wrong code alike; the four forms of a typed code; the limits
reached on the fake clock and lifted; the repeat of a send past the ten sends; the same
slice sent by another user is no repeat; a report made between `Subscription.first` and
the subscription's joining the list (made by a sync run from the log function as the relay
writes its `subscribe` line, which it writes at that moment) handed to the listener, a
running report and a final one with `sliced_file_kept` alike; every
`state` of the printer's own report and of a delivery job's stage; two users of one
display name told apart by user key; `UnknownDelivery` for another group's and an unknown
delivery job from every call that names one, and another user of the group answered as the
sender; the cancels and the
stop-followings, repeated; a failing store raising `StoreUnavailable` from every call with
nothing changed; a print ended under one pairing named by neither `last_print` once the
printer is unpaired, nor after it is paired again, while one sent under the new pairing is
(`relay/tests/test_relay_wizard_needs.py`,
`test_a_last_print_belongs_to_the_pairing_it_was_sent_under`); a print the printer's reports
stop showing reported stale at once, its figures and its age from the last report that showed
it, and a started print not yet seen under way not called stale by the printer's idle
(`relay/tests/test_relay_deliveries.py`,
`test_a_print_the_printer_stops_showing_is_stale_at_once_aged_from_its_last_showing` and
`test_a_started_print_not_yet_seen_is_not_called_stale_by_the_printers_idle`).

### The records of delivery jobs

Implements [Records in a store the front server supplies](README.md#records-in-a-store-the-front-server-supplies)
and the start gate's record under
[How a start is decided](README.md#how-a-start-is-decided-so-that-a-print-is-never-started-twice).
The records of delivery jobs are kept in the store the relay's caller supplies (the state
bucket hosted, a folder on one machine), because a connector told that the relay no longer
knows its delivery job treats it as finished and drops it. Their names in the store,
`printer/deliveries/<group>/<delivery>.json`, `printer/connectors/<group>/<connector>.json`
and `printer/printers/<group>/<printer>.json` (the paired-printer record
`printer/paired/<group>.json` is read only by the upgrade, [The upgrade of the
paired-printer record](#the-upgrade-of-the-paired-printer-record)), and their
fields are fixed by [the relay and its caller](../contracts/relay-caller.md#the-relays-records),
with examples. A group's id is used as it is in a name when it is made of letters, digits,
`-` and `_` (at most 200), else as `g` and the SHA-256 of its text (`records.group_part`),
so that every name is one the store takes; the record holds the id as given.

**When each moment is written**, with `sequence` (the report's) at every write:

| Moment | Written | Before the answer? |
|---|---|---|
| The whole record | At the send, with `if_absent`, while the job holds the printer's slot unpublished; a failure takes the job back (`forget_job`) and raises `StoreUnavailable` | Yes |
| `collected_at` | At the sync that hands the job out | Yes: a failed write is a `record_write_failed` line and the sync's `503 {"error": "store unavailable"}`; the connector's repeat is handed the same job and writes it |
| `cancel_asked_at` | Before the engine is told of the cancel; a record that already shows the start allowed makes it `delivery.start_being_sent` or `delivery.cancel_too_late` | Yes |
| `start_allowed_at`, `start_allowed_to` | Before the gate answers yes; a store that fails gives `503`, and no yes | Yes |
| `start_sent_at` | When the connector said the command went, or the printer showed the print | Yes: a failed write is the ack's or the sync's `503`; the repeated ack (`Relay.ack_unwritten`) writes it and is `200 {"ok": true}` |
| `ended`, `ended_at`, `final_report` | When the delivery job reaches a final state | Yes for the ending a sync, an ack or `stop_following` brings (`503`, or `StoreUnavailable` from `stop_following`, whose repeat writes it); a cancel's end follows its written `cancel_asked_at`; an end no request brings (a deadline, the day without word) and the end at a fetch that met `SlicedFileGone` are written as they happen |

Every moment the store refused is written again at each `tick` (`_settle` of every delivery
job whose record has not ended). A sync settles every delivery job of its connector whose
record has not ended (`Relay.live_of_connector`), so that its repeat writes a moment the engine
no longer counts as a change. A call that raises `StoreUnavailable` has changed nothing,
its count toward a limit included: each count `_hit` made during it is taken back
(`RateLimiter.give_back`). When a write finds the delivery job's record gone (another
process removed it a day after it ended, or it was removed by hand), `_record_gone` forgets
the delivery job in the relay and the engine (`forget_job`), writes a `record_gone` line and
tells each listener `None` once; the call that wrote raises `StoreUnavailable` (`RecordGone`),
and a later call naming the delivery job raises `UnknownDelivery`. That holds for every
write made before an answer: `_update`'s own callers (`send`, `cancel`, the gate) raise it
directly, and a strict `_settle` (`stop_following`, a sync, an ack) raises `RecordGone` once
the rest is settled, so that a stop-following gives no report of a forgotten delivery job
and the connector is answered `503 {"error": "store unavailable"}`; its repeated sync is handed
`{"job": null}`, its repeated ack is answered `404`, and the printer takes a new send. A
round of `tick` settles without raising.

`ended` is `done`, `cancelled`, `failed`, `stopped_following` (a `delivery.outcome_unknown`
end by its sender's call) or `given_up` (the same end by the day without word, or by its
printer's record expiring).

**Read back.** The relay reads a group's records the first time a call or a connector's
request needs them (`_group`) and keeps them in memory; the store stays the record of
truth. Its first round after a start reads every group's records too
(`_read_every_group`: the names under `printer/paired/` and `printer/deliveries/`, one
record of each group's folder for its id), so that its sweeps (a delivery job's record a
day after it ended, a pairing whose token was not collected in fifteen minutes) reach the
groups nobody asks about after a restart; a store that fails is a `records_unread` line,
and the next round tries again. Once every group is read and the overlap after the start is
over, the relay's memory stays whole, since it is then the store's only writer
([Two relays at once](#two-relays-at-once)). A delivery job that has not ended is rebuilt in the engine (`restore`): its slot
held again while the start command is not said sent, pending until `collected_at` and
counted from `sent_at` (3 minutes), handed out from `collected_at` (15 minutes), the yes
of the gate kept for the process it named, its stage `waiting_for_connector`, `starting` or
`printing` with no figures of the print, and its reports going on from the record's
`sequence` plus one. A print taken up as `printing` (its start command said sent) may not
have been shown by the printer yet, which the record cannot say: until this process sees
it under way, it vanishes only after five minutes of reports without it
(`RESTORED_VANISH_SECONDS`, the connector's `START_SETTLE_SECONDS`), not two. Until its start
is five minutes old, counted from the gate's yes, an end that names its file is not taken for
this print's, since it may be the previous print's with our name already on it
([How a start is decided](#how-a-start-is-decided)), unless the record says the print was
seen: a stage of it marked, or the connector's acknowledgement (`printer_file`).
A record whose cancel was written before the restart and whose job
was not collected ends `cancelled` at once. A record that is not a JSON object, has no
`format`, is of a format above `records.FORMAT` (1), lacks a field the relay reads, or
holds a time it cannot read is refused: a `record_unreadable` line, and `StoreUnavailable`
from the call that needed it. A fetch of the sliced file after a restart finds its
delivery job by listing `printer/deliveries/` (`find_download`).

**Kept for a day.** `tick` removes a record a day after its `ended_at`
(`record_keep_s`), with a `record_removed` line; a store that fails writes
`record_remove_failed` and is tried again at the next round.

**Two processes at once** (an old front server stopping while its replacement starts):
each writes with `if_marker` on the marker it last read, so of two gates only the one
whose write holds gives the yes, and the other, reading the record again, answers
`refused`; a cancel that meets a yes the other process wrote answers
`delivery.start_being_sent`; and a start that meets a cancel the other process wrote
(`cancel_asked_at` in the record, unheard by this process's engine) answers
`{start: false, outcome: 'cancelled'}` and writes no yes. What the other process made, the
relay reads from the store before it answers that it does not know it
([Two relays at once](#two-relays-at-once)).

A sync, an ack or a stop-following settles every delivery job the engine has touched
since the last settle, not only the one it names: one whose write fails, or finds its
record gone, makes that request `503` (or raise) though its own delivery job was written.
The repeat is answered, since the touched set no longer names the failed one, and the
relay's round writes that one again (or has forgotten it, its record gone).

The live figures of a print (percent, layer, minutes left) and the printer's status are
never in the record: they stay in the engine's memory and are back from the connector's next
sync. Nothing in either record is enough to start a print or pose as a connector.

*Tests:* a waiting delivery job reaches the connector from its record after a restart; a print
goes on from its record, its `sequence` one more, its figures `null` until the next sync;
a print said sent and not yet shown, taken up after a restart, does not vanish in four
minutes of an idle printer and ends done once shown, vanishes after five that never show
it, and has the usual two minutes once seen; a left-over end with its name does not end it
in the start's first five minutes, one that stays longer does, and a print the record says
was seen ends at once
(`test_relay_deliveries.TestAfterARestart`), so that no second start goes when the connector
restarts too (`test_start_decided.py`);
a restart between the gate's yes and the command gives no second yes to another process; a
cancel written before a restart ends the waiting job; the 3 minutes count from `sent_at`
across a restart; a store that fails the write of the grant gets no yes; a record of
format 2, one with an `ended` outside the five endings, or one that cannot be read is
refused with its line; a delivery job's record or a paired-printer record written before
the rename, under the connector id's old key at format 1, is refused the same way and raises nothing
else, a paired-printer record waiting for its token included
(`test_a_record_with_the_key_of_before_the_rename_is_unreadable_and_raises_nothing_else`);
the records written are in
the shape of the example records; a record is kept a day and removed after; two processes
at the gate give one yes; a start that meets a cancel the other process wrote is refused
`cancelled`; a record gone under a write is `StoreUnavailable`, and a listener
of a delivery job whose record has gone is told `None` once, the connector's next sync is
handed nothing and a new send is taken; a sync, an ack or a stop-following whose write finds
the record gone raises or answers `503`, and its repeat finds the delivery job unknown; a collection, a start sent
and an end are each written before the sync or ack that brought them is answered (`503`
on a failing store, then written by the repeat), and a stop-following's end before it is
answered; a call that raises `StoreUnavailable` (`send`, `cancel`, `unpair`,
`stop_following`, `delivery`, `printer`, `mine`) past its limit's count is not counted,
and changed nothing.

### The connector's requests to the contract's Relay

`relay.connector_app` is a Flask application; the front server hands it every path under
`/printer/`. Its routes, each request's body and each answer's are fixed by
[the connector and the relay](../contracts/connector-relay.md), with examples; this section
holds how the relay checks and counts them. The token names the connector id and the group
(`{"connector", "group"}`, salt `penguinslicer-connector-token`):

- A token that verifies under neither key is `401 {"error": "repair"}`; one whose printer
  connector record is `removed` with the token's pairing as `removed_pairing` is
  `403 {"error": "unpaired", "removed": true, "pairing": <removed_pairing>}`; one that
  verifies but names no pairing the record holds now with its token collected (another
  earlier pairing, a lost record) is a bare `403 {"error": "unpaired"}`; one whose record is
  `moved` is followed to the configuration the connector is in, where all of this is asked
  ([Moving a printer connector](#moving-a-printer-connector)); a store that fails
  is `503 {"error": "store unavailable"}`, which the connector tries again after its wait.
- `POST /printer/connector/pair` takes `{"code", "connector", "pairing"}` (`pairing` the
  connector's earlier `{group, paired_at}`, or none). A connector that sends no connector id (one
  of an earlier version, whose code lasted) is given one made from its code. The offer is kept in
  memory, on offer for 90 s after its last repeat (`offer_fresh_s`) and fifteen minutes
  after its first (`code_life_s`, [Pairing](#pairing)), and answered with a token, the
  connector's name, `kept` and `earlier_removed` once a printer connector record names this
  connector and holds the code's hash; the code's hash is then kept in
  memory as used, and an offer of it again is not on offer. Every other answer is
  `404 {"error": "not paired"}`. Offers are limited to 60 a minute for the relay and 10
  for one address.
- The sync, the ack, the start gate and the ping are counted for the connector id (120 syncs,
  60 others a minute); a sync's line carries the connector's `stage` cut to 80 characters,
  as a failure code is. The start gate writes its yes first
  ([The records of delivery jobs](#the-records-of-delivery-jobs)).
- `GET /printer/download/<delivery>/<download>` streams the sliced file through
  `sliced_files.open(sender's user key, slice)`, its pieces passed on as they come and
  the reader closed at the end, with `Content-Length` from `reader.size_bytes`; 30 a
  minute for an address, and `Content-Disposition: attachment` with the sliced file's
  name quoted by Werkzeug (`filename*` beside it for a name beyond ASCII) and its control
  characters left out. A wrong `<download>` or an ended delivery job (cancelled, done or
  failed) is `404 {"error": "File not found or expired"}`; `SlicedFileGone` is the same
  `404` and fails the delivery job unstarted with `delivery.download_failed`.
- `POST /printer/connector/telemetry`, with the token or without it, is connector telemetry
  ([Connector telemetry and the words in phase 5](#connector-telemetry-and-the-words-in-phase-5)).
- A sync's `job_progress.stage` that is not a string is ignored like an unknown stage.
- The start gate is passed once: once the relay knows the start was allowed
  (`Delivery.gate_passed`), a sync's `waiting_for_printer`, `waiting_for_earlier_print`,
  `downloading` or `uploading` is ignored (`Delivery.connector_progress`). A sync whose
  progress the connector's main loop copied before its job thread asked the gate can reach
  the relay after the yes, and would otherwise take a delivery job's stage back from
  Starting to Sending. `starting` and `start_not_shown` are taken whether or not this relay
  gave the yes, since at a deploy another relay may have. The mark is per relay process: it
  is set by a yes the relay gave, by `start_allowed_to` in the record it restored the
  delivery job from, and by the start acknowledged or seen at the printer; a relay that
  already holds the delivery job does not read another relay's yes from the store, so during
  the overlap of a deploy a late sync from before the gate can still take that relay's stage
  back to Sending until the connector's next sync.
- A known limit: if the gate's yes is given but its answer is lost and the printer's report
  is then not fresh, the card says Starting until the connector gives up, and the delivery
  job then ends failed, not stuck.
- A body over 65,536 bytes (a sync's over `MAX_SYNC_BYTES`, 544,768) is `413` with `delivery.request_too_large` before anything else
  is looked at; an unknown path is `404 {"error": "not found"}`; an exception that
  escapes is the relay's own `500` with an error report.

**The log.** The relay hands every line to the caller's `log("relay", event, fields)`,
leaving out fields that are `None`: one for each page's call (event the call's name, with
`status`, `code` on a refusal, `group` and `user_key`), one for each connector request
(`connector_request`, with `route`, `status`, `connector` and `group`), `delivery_stage` for each
change of a delivery job's state or stage, `delivery_ended` with `to_printer_s`,
`printed_s`, `ended`, `code` and `size_bytes`, and `relay_started`, `relay_stopped`,
`token_collected`, `delivery_restored`, `delivery_unknown`, `pairing_undone`,
`record_unreadable`, `record_write_failed`, `record_gone`, `record_removed`,
`record_remove_failed`, `listener_closed` and `tick_failed`, with `previous_key_used` and
`token_key_moved` since item 11, and `telemetry_unknown` and `telemetry_day_full` since
item 15, beside one line of component `connector` for each telemetry report kept; what each
line carries since item 14, and the guard that
finds a secret in any line of any test, are under [The log](#the-log). No line holds a
pairing code, a token or a download address.

*Tests:* the fetch through the caller's sliced files, the reader closed; a sliced file
gone at the fetch fails the job; the sliced file of a cancelled and of a done delivery job
not fetched; a name with a double quote, a CR LF or a letter beyond ASCII fetched with a
header that parses back to it; a sync whose stage is not a string; an old token of a
connector paired again `unpaired` until it collects its new one; a fetch after a restart; `repair` and `unpaired`; a valid
token over plain HTTP served on every route with a token; a token under the previous key accepted, and
`previous_key_connectors` naming its connector; a body too large; offers past ten from one
address while another address passes; the line that ends a delivery job with its figures;
`start()` running the round on the clock and `stop()` ending it.

### What the contract's Relay leaves to the later items

Built with items 2 and 3 on the relay's side, because the page's answers needed them:
pairing with a typed code, the record of a pairing, a pairing whose token is not
collected in fifteen minutes undone by `tick` (item 4); the connector refused
after a removal (item 5); the sliced file read through the caller's sliced files at the
connector's fetch, with the unguessable part of its address in the record (item 8); stop
following from the sender only, and what the printer's status and
the user's own work carry (item 9); `silent_for_s` and `silent_at_least`, read from the
record's `silent_since` (item 10); a token under the previous key accepted, and
`previous_key_connectors` (item 11); the limits counted for each user and each connector
(item 12); listeners told `None` at a stop (item 13); the lines handed to the caller's
`log` (item 14). The connector's side of items 4 to 6 and the code's fifteen minutes counted
by the relay are built since, under
[Printer connectors, printers and sending](#printer-connectors-printers-and-sending);
the held wait and the rhythms, staleness at 40 s, and writing and clearing `silent_since`
(items 7 and 10), with the tests items 8 and 9 still needed, under
[The rhythms, the sliced file and the printer's status in phase 5](#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5).
Items 11 to 14 are built since, under
[Keys, limits, stopping and the log in phase 5](#keys-limits-stopping-and-the-log-in-phase-5).
Connector telemetry (item 15) and the words (item 16) are built since, under
[Connector telemetry and the words in phase 5](#connector-telemetry-and-the-words-in-phase-5).

## Printer connectors, printers and sending

Built in phase 5, items 4, 5 and 6 of [By phase](#by-phase), for one printer, and for
several printers and printer connectors in stage 2 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
(units 2R, 2V, 2C and 2J1, built Thu 2026-12-17, shipped Sat 2026-12-19), from
[several printers' details](../docs/specs/2026-12-15-several-printers-design-details.md), on
both halves. It is tested against fakes of the other half, and the two halves together on
one fake clock with the store in memory shared by two relays (`delivery/tests/orderings.py`,
the table of required orderings: `test_orderings_additions.py`, `test_orderings_removals.py`,
`test_orderings_connectors.py`, `test_orderings_values.py`, `test_orderings_forms.py`), with
the stand-in printer and with the simulated printer. The relay's half of the page's calls is
under [The front server's requests](#the-front-servers-requests); the shapes on the wire are
[the connector and the relay](../contracts/connector-relay.md) and
[the relay and its caller](../contracts/relay-caller.md). This section is the whole of
pairing, adding, sending, removing and a connector that was off, the connector's side with
it.

An **Onshape group** (the users who share one configuration and its printers) pairs up to
20 printer connectors; a **printer connector** (the connector of this file, on one computer)
serves up to 10 printers of the Onshape group; a **printer** is added to one printer
connector by its serial number, IP address and access code, typed on the page. Two printers
of one printer connector print at once: each printer holds its own delivery job.

| Module | What it holds |
|---|---|
| `relay/penguin_delivery_relay/printer_records.py` | The two records' paths (`CONNECTORS_PREFIX`, `PRINTERS_PREFIX`), the ids (`printer_id_for`, `new_entry_id`, `PRINTER_ID_RE`, `ADDITION_ID_RE`, `ENTRY_ID_RE`), the checks of what a page types (`name_refusal`, `name_key`, `serial_refusal`, `nozzles_refusal`), the ended record (`ended`, `ENDED_KEYS`), the history entry due (`add_due`) and the limits (`MAX_CONNECTORS`, `MAX_PRINTERS`, `MAX_ADDITIONS`, `ENDED_KEEP_S`, `RESULT_LISTED_S`, `MAX_NAME_CHARS`, `MAX_NOZZLES`, `NOZZLE_DIAMETERS`) |
| `relay/penguin_delivery_relay/service.py` | `Relay.offer`, `printers`, `pair_connector`, `rename_connector`, `remove_connector`, `add_printer`, `update_printer`, `printer_values`, `remove_printer`, `send`, `sync_records` (what a sync says of the records), `connector_synced`, `_upgrade` and `_end_of_overlap`, `_Offer` with the code's fifteen minutes (`RelaySettings.code_life_s`) |
| `relay/penguin_delivery_relay/moving.py` | `Moving`, as `Relay.moving`: [Moving a printer connector](#moving-a-printer-connector) and reading a token (`place`) |
| `relay/penguin_delivery_relay/printer_values.py` | [The three values](#the-three-values) |
| `connector/penguin_delivery_connector/pairing.py` | The connector id (`new_connector_id`, `is_connector_id`), the pairing code (`generate_pairing_code`, `format_pairing_code`, `is_pairing_code`, `PAIRING_CODE_SECONDS`), the pairing code's file (`load_code`, `save_code`, `clear_code`), the run lock (`RunLock`, `lock_path`, `LOCK_NAME`) and the pairing a token names (`token_pairing`) |
| `connector/penguin_delivery_connector/config.py` | The settings file: `ConnectorConfig`, one `PrinterSettings` for each `[[printers]]` table, and `SettingsWriter`, its one writer |
| `connector/penguin_delivery_connector/additions.py` | `Additions` (the additions collected, checked one at a time off the loop) and `check_printer` |
| `connector/penguin_delivery_connector/run_loop.py` | `RunLoop`, the printer connector (pairing, one sync for every printer, the held wait, the acknowledgements' queue, `forget`, `assign`, names, families, model marks, the asks for three values, additions), and `PrinterRun`, one printer (its link, its looking, its delivery jobs on an executor of its own, the start hold and note, sightings, print stops, files to remove) |
| `connector/penguin_delivery_connector/__main__.py` | `pair`, `run` (with `wait_for_paired_config` and `_settle_connector_id`) and `status` |
| `connector/penguin_delivery_connector/relay_client.py` | The pair offer and its answer (`last_paired`), `sync_answer`, `Removed` (`403` naming a removed pairing) told from `Unpaired` (a bare `403`), `TokenRejected` (`401`), and `printer_values` |

### The two records

The relay keeps two records of its own beside the delivery jobs' in its caller's store, each
`format` 1, their fields fixed by [the relay and its caller](../contracts/relay-caller.md):

- **The printer connector record**, `printer/connectors/<group>/<connector>.json`: `group`,
  `connector`, `name`, `state` (`paired`, `removed` or `moved`), `revision`, `paired_by`,
  `paired_at`, `code_hash`, `token_collected_at`, `token_key`, `silent_since`,
  `connector_os`, `upgraded_printer`, `renamed_by`, `renamed_at`, once removed
  `removed_pairing`, `removed_by` and `removed_at`, and `history_due`. While a new pairing's
  token is not collected it also keeps the pairing it replaced (`before_pairing`), and after
  the collection, until the first sync, the printers it kept (`kept_check`). Once moved, both
  records also have `moves` and `moved_from`, and the one left `moved`
  ([Moving a printer connector](#moving-a-printer-connector)).
- **The printer record**, `printer/printers/<group>/<printer>.json`: `group`, `printer`,
  `addition`, `connector`, `name`, `state` (`adding`, `added`, `removing` or `ended`), `why`,
  `result`, `result_at`, `asked_at`, `revision`, `added_by`, `added_at`, `renamed_by`,
  `renamed_at`, `removed_by`, `removed_at`, `history_due`, `serial_end` (the last four
  characters of the serial number, upper case), `model` (the one form, "Bambu Lab H2S"),
  `nozzle` (the nozzle reported, written when it differs), `nozzles` (the list of nozzles),
  `changed_by`, `changed_at`, and the fields a printer's history keeps: `last_ending`,
  `print_stop`, `printer_lost_at`, `printer_lost_at_least` and `address_entered` (who and
  when, never the address). No record holds a whole serial number, an IP address or an access
  code.

A delivery job's record gains `printer`. The store is the one truth both relays of a
deploy's overlap share: every check that decides a write, a hand-out, a start or a refusal
reads the record from the store at that moment (`_fresh_connector`, `_fresh_printer`),
whichever relay acts, and every change of `state` is a write conditional on the record's
marker, so that of two transitions decided at once exactly one wins. The relay's memory holds
only the typed values passing through (an addition's until collected, a connection change's,
the three values while they pass).

**The ids.** A printer's id is `p` and the first 16 hexadecimal digits of the SHA-256 of
`<group> <addition>` (`printer_id_for`), made from the page's addition id (`c` and 16
lowercase hexadecimal digits, which the front server checks), so that every repeat of one
press names one record; the printer of the upgrade keeps the id of the rule of one printer
(`outage.printer_id`, the SHA-256 of `group connector paired_at`). A connector id is
unchanged: `d` and 16 lowercase hexadecimal digits, made by the connector and kept for good.

### Names, limits and the history

- **Names** are 1 to 40 characters after trimming, none a control, format or direction
  character (Unicode category C), unique among the Onshape group's printer connectors
  `paired` (for a printer connector) or printers `adding` or `added` (for a printer),
  compared trimmed, in NFC and case folded (`name_key`); a record `removing`, `ended` or
  `removed` holds no name. A name refused is `422 delivery.name_invalid` in the variant of the
  rule broken (`errors.VARIANTS`: `too_long`, `empty`, `character`); a name taken is
  `409 delivery.connector_name_taken` or `delivery.printer_name_taken`. Each relay checks
  against the records it holds: two relays of a deploy's overlap can each accept one name,
  and nothing repairs it (the id is the identifier). **A rename is last write wins**
  (`rename_connector`, `update_printer` with `name`): never refused because the record
  changed, `renamed_by` and `renamed_at` kept, one history entry for each rename that changed
  the name.
- **A printer's list of nozzles** holds 1 to 8 nozzles (`MAX_NOZZLES`), each of 0.2, 0.25, 0.3, 0.4,
  0.5, 0.6 or 0.8 mm, standard or High Flow, a 0.2 mm nozzle standard only; the relay checks only
  that (which flows a printer type has is the page's, from the catalog). `update_printer`
  applies `nozzles_removed` and then `nozzles_added` to the list as the record holds it at
  that write: a nozzle added that the list holds, or removed that it no longer holds, changes
  nothing and writes no history line, so two users adding at once both keep theirs. A list
  that would be empty, longer than 8 or hold a nozzle of another size is
  `422 delivery.nozzles_invalid`. A repeated `save` (20 characters of `[a-z0-9]`) answers as
  the first and writes nothing. The first report's nozzle is written into an empty list,
  a nozzle reported with no flow as standard.
- **The limits**, constants of `printer_records.py`, each tested on the fake clock: 20 printer
  connectors `paired` in an Onshape group (`MAX_CONNECTORS`; the 21st pairing is
  `409 delivery.too_many_connectors`); 10 printers `adding` or `added` on a printer connector
  (`MAX_PRINTERS`; `409 delivery.too_many_printers`); 5 additions waiting on a printer
  connector at once (`MAX_ADDITIONS`; a sixth is `429 delivery.rate_limited`); an `ended`
  record deleted 24 hours after it was removed (`ENDED_KEEP_S`, line
  `printer_record_removed`); an addition's result listed in `GET /api/printers`'s `additions`
  for 10 minutes from `result_at` (`RESULT_LISTED_S`).
- **The history.** A pairing, a rename, a removal of a printer connector or a printer, an
  addition reaching `added` and each nozzle added or removed is an entry in the Onshape
  group's configuration history, written through the caller's `history` callable. The write
  that makes the change stores the entry in the record (`history_due`: `{"entry", "user",
  "lines"}`, `entry` 20 characters of `[a-z0-9]` from a cryptographic generator,
  `new_entry_id`); a second entry due while one is unwritten waits in `history_waiting`. The
  relay calls the writer at once, at any repeat of the change and at every tick until it
  answered, then clears the field; the writer recognises an entry already written, so a
  restart in between loses nothing and two relays write one entry. A failure to write is a
  `configuration_history_failed` line and fails nothing. Removing a printer connector is one
  entry, a line for it and one for each of its printers; a printer ended by its connector's
  removal, by expiry or by a failed result has no entry of its own.

### Pairing

Implements [How a group and a connector are paired](README.md#how-a-group-and-a-connector-are-paired) and
`POST /api/printer/connectors` ([the page's contract](../contracts/wizard-front-server.md)).
Pairing links an Onshape group to a printer connector, and the pairing code is used
once. Pairing needs the code on the connector's screen.

1. **The connector makes the code and its connector id.** `run` with no token makes a
   pairing code itself, and `pair` makes a new one (eight letters and digits shown as two
   groups of four, `B6MQ-DN77`, forty random bits, the easily misread letters left out:
   Crockford base32 without I, L, O and U) and, unless the settings file already holds one, a
   connector id (`d` and sixteen lowercase hexadecimal digits, `secrets.token_hex(8)`), kept
   for good. `pair` asks nothing and clears no printer: it forgets the token, keeps the
   earlier pairing and every printer, writes the code's file and shows the code with the
   words to type it into PenguinSlicer, under Add a printer connector, within fifteen
   minutes; the answer to the pairing decides which printers stay (rule 9, [Pairing
   again](#pairing-again)). It refuses to start while `run` runs in the same home ("The
   printer connector is running in another window. Stop it there first, then run … again.",
   `PAIR_WHILE_RUNNING`). PenguinSlicer's address is the one `connector.py` came from
   (`--backend` under `python -m`, else the settings' own); `pair` to another address keeps
   only the connector id. `run` with no settings file and the address `connector.py` came
   from writes one (a new connector id, that address, no printer), so a new computer needs no
   `pair` first; `run` with no address says so in plain words (`config.NO_ADDRESS`) and
   waits. The pairing code's own file is `pairing-code.json` in the connector's home
   (`{"format": 1, "code"}`, mode 600); the code is never written to the settings file.
2. **`run` offers it.** While it has no token, the run loop reads the pairing code's file
   at each round, so that a code `pair` writes is taken up at once, and shows the code on its
   screen ("Pairing code: … Type it into PenguinSlicer, under Add a printer connector, within
   15 minutes."). It offers `POST /printer/connector/pair` `{"code", "connector", "pairing"}`
   (`pairing` the Onshape group and `paired_at` of the pairing it held before, read from its
   settings file, or none) every six seconds (`EXCHANGE_INTERVAL`), so one
   unpaired connector uses the whole of its address's ten offers a minute and a second one
   behind the same address waits its `Retry-After`; once it has its token it syncs at its next
   pass, within a second (`TICK_SECONDS`). Fifteen
   minutes after its first offer of a code (`PAIRING_CODE_SECONDS`, on the monotonic
   clock), a connector still unpaired makes a new code, writes it to the file, and shows it
   with the words that the old one ran out. A connector with no token and no code makes
   one (`RunLoop._pairing`); a `run` waiting for a settings file that is missing or
   unreadable (started by `python -m` with no address) says why once
   on the screen, again when the reason changes, and once a minute in its log file only
   (`config.wait_for_config`, `repeat`). A code whose
   token was collected is never offered again, even when its file could not be removed
   then: the run loop remembers it (`RunLoop.used_code`) and removes the file when it
   finds it again.
3. **The relay remembers the offers in its memory only**, keyed by connector id and code
   hash (`_Offer`), so that a stranger offering a code of her own under a connector's id
   never displaces the connector's offer; a new code from the same connector id and the same
   address replaces its earlier ones, as the connector shows only its newest. Each offer
   keeps the earlier pairing the connector sent (`_Offer.pairing`). It keeps
   which connector offers which code's hash, the address,
   the time of the last offer and of the first offer of that code by that connector
   (`_first_offers`,
   kept for each connector and code apart, so that other codes offered under the same connector
   id in between never restart a code's count). An offer is on offer while its last
   repeat is at most 90 s old (`offer_fresh_s`) and its first offer at most fifteen
   minutes old (`code_life_s`); the relay forgets an offer, and the first offer of a
   code, once it has not been repeated for fifteen minutes, so that a code repeated past
   its fifteen minutes stays refused (at sixty offers a minute for the relay, at most some
   nine hundred of each in memory).
   Nothing about an offer is written to the store. The offer carries no token. Which
   Onshape group's record holds each code hash is read from the store once (`Relay._index`)
   and kept by the relay's own writes, and read afresh while another relay may write (a
   deploy's overlap).
4. **A signed-in user types the code into PenguinSlicer**, once: any signed-in user of
   the Onshape group, from any computer, under Add a printer connector in the Printers
   section, with a name for the printer connector. The page sends
   `POST /api/printer/connectors` `{"code": "b6mq dn77", "name": "Shop"}`; the front server
   passes both as typed to `pair_connector(asker, code, name)`, and the relay normalises the
   code (upper case, no hyphen or spaces, O read as 0, I and L as 1). In order: the same code
   typed again by the Onshape group before the connector collected its token is a repeat,
   `201 {"connector"}` with nothing written; no connector offering that code, two connectors
   offering it (then neither is chosen: whoever only saw the code on a screen could
   otherwise offer it too), or its hash in a record, is the one wrong-code report, `404`, at
   once; the user's changes a minute; the name (`422 delivery.name_invalid`,
   `409 delivery.connector_name_taken`); the 20 printer connectors
   (`409 delivery.too_many_connectors`). Then the relay writes the printer connector record
   `paired`, naming the code's hash, `paired_by` and `paired_at` and a history entry
   ("printer_connector", "added"): `if_absent` for a connector id with no record in the
   Onshape group, else a new pairing over the record `paired` or `removed` it finds, which
   keeps its printers and keeps the pairing it replaced in `before_pairing`. It answers
   `201 {"connector"}`. A pairing is never refused for a record of this id, in this Onshape
   group or another.
5. **The connector's next offer is answered with its token**, provided the code it offers
   matches the hash in the record and the record is under fifteen minutes old
   (`token_collection_s`; one past them is never collected, whether or not the relay's
   round has reached it yet). The answer is `{"token", "connector_name", "kept",
   "earlier_removed"}` ([Pairing again](#pairing-again)). The token's claims are
   `{connector, group, paired}`: it names the pairing as well as the connector and the
   Onshape group, so that a token of an earlier pairing of the same connector never works
   again; a token issued before tokens named their pairing is accepted for the record's
   pairing and replaced at the next sync (`token_reissued`). The connector reads its pairing
   from its token's payload (`pairing.token_pairing`: the relay's tokens are itsdangerous'
   URL-safe form, JSON compressed behind a leading dot; the signature is never checked
   there) and writes it as the settings file's `pairing`. The hash is then removed from the
   record, `token_collected_at` and `token_key` written, and the code is dead: the relay
   keeps its hash in memory as used, and the connector saves the token, removes the pairing
   code's file and forgets the code; its screen says "The printer connector is paired with
   PenguinSlicer as <name>." The hash is in the store only from the typing until the
   connector collects its token, normally under half a minute; the code is kept nowhere else
   (not in the configuration, not in the connector's settings, not in the log). A record
   whose token is not collected within fifteen minutes is undone by the relay's round
   (`pairing_undone`): the pairing it replaced is put back from `before_pairing`, or a record
   new with this pairing is deleted.

The connector's token names the connector (its connector id) and its group, and is signed with the
relay's secret key, so nothing read from the store lets anyone start a print or, once the
connector has its token, pose as a connector ([the architecture](../docs/architecture.md) holds
the security case). A wrong pairing code gets the same answer whatever was wrong with it
(no such offer, an expired code, a code already used), and wrong attempts are limited for
each signed-in user: each typing is counted before it is looked at and given back when it
was not a wrong code, so that typings in flight together cannot pass the limit. The offer
of a pairing code is the one request with neither a user nor a connector: it is limited to
sixty a minute for the whole relay and ten a minute for the address it came from ([The connector's requests to the contract's Relay](#the-connectors-requests-to-the-contracts-relay)).
Every refused offer is `404 {"error": "not paired"}`. Six addresses offering without
pause, or six unpaired connectors at their own six seconds, use up the whole relay's
sixty: pairing then waits until the minute has passed, for everybody. That is accepted in
phase 5 ([The rate limits](README.md#the-rate-limits)).

A settings file written by a connector of an earlier version holds a lasting `pairing_code`
and no connector id. `load_config` reads that code into `ConnectorConfig.pairing_code`, in memory;
`run` gives the connector an id (`_settle_connector_id`) and writes the settings file without
the code. Only a connector with no token moves the code to the pairing code's file and offers
it like any other code; a connector that already holds a token drops it, so that a
removal later never offers a lasting, widely known code again. The
relay gives a connector that offers no connector id one made from its code
(`connector_id_for_code`). A copied settings file is still refused the start of a second
print by the start gate.

*Error report:* a typed code that no connector is offering, or any other wrong code (never
offered, run out, already used, typed in the half minute after a restart), gets the same
answer: `404` `delivery.pairing_code_unknown`, `retryable` true, telling the user that no
printer connector is showing that code and to try again in a moment, identical
whatever was wrong ([its example](../contracts/examples/wizard-front/printer-pairing-code-unknown.json)).
Wrong attempts past the user's ten a minute are `429` `delivery.rate_limited`, whose sentence
names the wait. The same code typed again by the Onshape group before the connector
collected its token is a repeat, answered `201` with nothing written.

### Pairing again

Rule 9 of [several printers' details](../docs/specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart).
The offer carries the connector's earlier pairing; the answer that gives the token says
what of it stands:

- **This id's record in this Onshape group was `paired`** (a key change, a `401`, `pair`
  run at a healthy computer): the new pairing replaced it, its printers' records stay
  `added` under this connector, and the answer names them in `kept`; the connector keeps
  them (their `pairing` updated), and the old token is refused after it by its `paired`
  claim.
- **The earlier pairing's record is `removed` with that pairing** (`removed_pairing`), in
  this Onshape group or another: `earlier_removed` is true; the connector abandons every
  collected addition, clears every printer of that earlier pairing and starts empty.
- **Neither** (no record of the earlier pairing, as after a lost record or a restored state
  bucket, or the earlier pairing in another Onshape group still `paired` there): the
  connector keeps the printers `kept` does not name as unknown to PenguinSlicer
  (`unknown = true`, [The printer connector's own computer](#the-printer-connectors-own-computer)).
  A record still `paired` in another Onshape group stays, offline there.
- **At the first sync of the new pairing**, each printer `added` that `kept` named and the
  sync neither lists nor names in `checking` (its settings file lost or replaced) is written
  `ended` with `why` `not_on_connector` (line `printer_not_on_connector`), its live delivery
  jobs ended, so that no printer stays on the page that is in no settings file
  (`kept_check`).

An answer that says nothing of the printers (no `kept`: a stand-in or a relay of before)
keeps every printer: when in doubt, the connector keeps.

**Built meanwhile:** ten wrong pairing codes a minute for each user
([The rate limits](README.md#the-rate-limits)).

*Tests* (`connector/tests/test_connector_pairing.py`, `connector/tests/test_connector_cli.py`,
`connector/tests/test_pairing_again.py`, `connector/tests/test_connector_run_lock.py`,
`relay/tests/test_relay_printers.py`, `relay/tests/test_relay_one_group_per_connector.py`,
`tests/test_pairing_together.py`, `tests/test_orderings_connectors.py`, and against the
simulated printer `simulator/tests/test_simulated_pairing.py`): a typed code a connector is
offering writes the printer connector record for the current Onshape group, with its name
and the hash, and answers `201`; the next offer gets a token naming the connector id, the
Onshape group and the pairing, with the connector's name, the hash is then gone, the
pairing code's file is removed and the settings file holds the token and its pairing and
never the code, and the same code offered or typed again is refused; `pair` refused while
`run` runs and a second `run` refused; `pair` keeps every printer and the connector id;
paired again into the same Onshape group (both printers kept, `kept` names them), into
another (kept as unknown there, still listed in the first as offline), after a removal
(`earlier_removed`: printers cleared), after the state bucket lost its record (kept as
unknown, the page shows none) and with the settings file lost (`not_on_connector`); a code typed when no connector offers it
is refused at once with the wrong-code report, and every kind of wrong code gets an answer
identical in status and body; a code typed in any of `b6mq dn77`, `B6MQ-DN77` and
` B6MQDN77 ` matches; a code first offered more than fifteen minutes ago is refused by the
relay however often it was repeated, an offer gone stale between two rounds keeps the time
of its first offer, a code offered in turn with another code under the same connector id for
twenty minutes is refused, and the connector shows a new code at fifteen minutes (not at 14
min 59 s) which alone then pairs; a code `pair` writes while `run` offers another is the
next offer, with fifteen minutes of its own, and pairs; `run` on a settings file of an
earlier version moves its code to the pairing code's file and writes the settings without it, and a
second `run` from the files offers the same code; a used code left in its file is never
offered again; wrong attempts past the user's limit are refused with
`delivery.rate_limited` for that user only; nothing read from the store (a record with or
without its hash) is enough to obtain a token; no log line holds the code; a restart of
the front server just after a code is typed loses nothing, and a code typed in the half
minute after a restart, before the connector offers again, gets the wrong-code answer; the
same code typed twice before collection answers `201` twice and writes once; a pairing whose
token is not collected after fifteen minutes on a fake clock is undone, the pairing it
replaced put back; a name taken, invalid, and a 21st printer connector refused. One
connector id in two Onshape groups (`relay/tests/test_relay_one_group_per_connector.py`,
and through the front server's cookie and routing, `front/tests/test_real_relay.py`): one
Onshape group's sends never reach the other's token or printer; a stranger offering a
paired connector's id never obtains its Onshape group's token; a code two connectors offer
pairs neither; a stranger's code does not displace a connector's offer, while a
connector's newer code from its own address does.

### Adding a printer

Rule 1 to 5 of [several printers' details](../docs/specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart).
The page sends `POST /api/printer/printers` `{"connector", "name", "values": {"serial",
"address", "access_code"}, "addition"}`; the front server checks the addition id's form and calls
`add_printer(asker, connector, name, values, addition)`. The typed values are in hand
(`values_in_hand()`) while the call passes.

1. **The record first.** The printer's id is `printer_id_for(group, addition)`, and the
   relay reads that record from the store first; when it exists, the answer comes from it
   alone (the request's name and connector ignored): `adding` holds the values if none are
   held and answers `202` with the same ids, `asked_at` unmoved; `added` answers `202` with
   `result` `applied`, holding nothing; `removing` or `ended` answers with the record's
   result, or `404 delivery.printer_was_removed` when a user removed it.
2. **Only when it is absent**, in order: the user's changes a minute; the printer connector
   record `paired` (else `404 delivery.connector_unknown`) and online, a sync within
   `online_s` (120 s; else `409 delivery.connector_offline`); the name; the three values
   (`422 delivery.serial_invalid` for a serial that is not 8 to 32 ASCII letters and digits,
   `delivery.access_code_invalid`, `delivery.address_invalid`; no refusal, `detail` or line
   names any part of a value, its length or its characters); the name free among the Onshape
   group's printers; the 10 printers of the connector; the 5 additions waiting. Then the
   record `adding` is written `if_absent` (`addition`, `added_by`, `name`, `connector`,
   `serial_end` from the typed serial, `asked_at` once), the values are held in the relay's
   memory (`_additions`), the connector's held sync is answered, and the answer is
   `202 {"addition", "printer"}`. A refused write is `StoreUnavailable` and holds nothing.
3. **Handing out.** A relay puts an addition in a sync answer's `connection_changes` (`add`
   with its three values) only while it holds the values and the record, read from the store
   for that answer, is `adding` and names that connector, and never without every `forget`
   pending for that connector (`additions_for`). It drops the values once a sync names the
   printer in `checking` (collected) or after `connection_change_hold_s` (600 s).
4. **The connector's check** (`additions.Additions`, `check_printer`): one check for each
   addition id, one at a time, off the sync loop; the same addition handed out again is
   ignored while collected. Each collected addition is tagged with the token it was
   collected under, and every sync body lists in `checking` each addition collected and
   neither reported nor abandoned. The check reads the printer's certificate at the typed
   address within 15 s (`SERIAL_CHECK_SECONDS`, `run --serial-check-seconds`, hidden from
   `--help`) and compares its common name with the typed serial, then logs in and waits for a
   first status within 20 s (`FIRST_STATUS_SECONDS`, `--first-status-seconds`, hidden).
   Results: no certificate or one with no common name, `address_silent`; another serial,
   `address_other_serial`; the login refused, `rejected`; the port refused, no answer, no
   first status, or a check that raises, `not_accepting`; the serial already held under
   another printer id, `already_added` with `existing`; the same id with the same serial,
   `applied` at once. On success the settings file's one writer writes the printer, only when
   its id is not among those forgotten in this run and its token is the one held now, and then
   the connector reports `applied`; an addition whose serial matches a printer kept as unknown
   to PenguinSlicer replaces it. A settings file already holding ten printers writes nothing
   and reports nothing. A `forget` naming it, a removal word for the connector's pairing, or
   any change of token abandons it and every other collected addition: nothing written, no
   result. The screen says "<name> is added. This printer connector now sends prints to it."
   Results are reported in the sync body's `connection_changes[].results.add` until a sync
   carrying them is answered.
5. **Completion** (`sync_records`): a sync of the record's own connector that lists the
   printer id in `printers`, or reports `applied`, writes the record `adding` to `added`
   (`added_at`, `result` `applied`, a history entry), whichever relay hears it and whether or
   not it holds the addition; an `applied` is never settled by the sync that reports it. A
   listing by another connector of the Onshape group changes nothing
   (`printer_listed_by_other_connector`). Every other result is written into the record
   (`result`, `result_at`, `why`, and `existing` for `already_added`) and the record goes to
   `removing`, so the connector is told to forget anything under that id. Each result is a
   `printer_addition` line.
6. **Expiry.** At its round, a relay that reads a record `adding` 600 s past `asked_at`
   (`connection_change_hold_s`) writes it `removing` with `why` and `result` `not_added`. Expiry
   and completion are both conditional writes on one marker, so exactly one wins; when expiry
   wins over a printer the connector did add, the `forget` that follows makes the connector
   drop it.

`GET /api/printers` lists the record in `additions` while it is `adding` and for 10 minutes
from `result_at` whatever its state, so a reload within that time shows the result. The
results' sentences are the page's ([several printers'
details](../docs/specs/2026-12-15-several-printers-design-details.md#when-things-fail-error-codes-and-results)).

**An address with ports.** The simulated printer's ports travel in an addition's address,
and a connection change's, as `host:mqtt,ftps`. The relay accepts that form from any front
server, each port 1 to 65535 (`connection_change.WITH_PORTS_RE`, in `address_refusal`): it
does not know whether it is hosted. The connector takes the ports only when PenguinSlicer's
address is not `https`; from a hosted one it uses the host alone.

*Tests* (`relay/tests/test_relay_additions.py`, `connector/tests/test_connector_additions.py`,
`connector/tests/test_connector_settings_file.py`, `tests/test_orderings_additions.py`): each
refusal on purpose with no part of a value in any answer or line; a repeat of one press (the
request lost, the answer lost, after `applied` with the connector offline, at minute nine,
with another name or connector, at the other relay) naming one record; each result of the
check; a deploy, a restart, and both, at each moment of an addition; the network lost after
collection and back after 10 minutes and after 2; the store refusing `adding`; expiry against
completion in both orders; one addition handed out by two relays, one check; `rejected` heard
by the relay that does not hold it.

### Removing a printer

Rule 6. `DELETE /api/printer/printers/<id>` calls `remove_printer(asker, printer)`: never
refused for what the printer or its connector is doing. A record that is not `adding` or
`added`, or none, answers `200 {"removed": false}` and completes what is due. Otherwise one
write, conditional on the marker: the record `removing` with `removed_by`, `removed_at`,
`result` `removed` when it was `adding`, and the history entry; then `200 {"removed": true}`.
Everything that follows is completed from the record by whichever relay next reads it (that
relay at once, a repeat, every round, every sync of its connector), each step safe to repeat
(`_complete_printer`):

- each live delivery job of the printer ends with the final report `delivery.printer_removed`
  (recorded as `ended` `failed`, no last ending written for the printer), its sentence and
  `detail` by how far the job had gone, read from the job's record at the ending's own write
  (`not_started`: no start granted at the gate; `starting`: a start granted and the print not
  yet seen; `printing`: the print seen). The ending and the gate's grant are both writes
  conditional on the job record's marker: a grant that loses sends no start, an ending that
  loses reads the job again and ends it `starting`;
- a print stop not yet taken by the connector is kept in the job's record
  (`print_stop_after_removal`, with who removed which printer and when) and shown on the
  final report as the delivery job's `print_stop` in state `lapsed` with
  `delivery.stop_after_removal` (`_shown_report`, `_print_stop_shown(..., removal=)`), the
  one case in which a final report carries `print_stop`;
- the history entry is written;
- every sync answer to its connector carries `forget: [<printer>]` while the record is
  `removing`, read from the store; a held sync is answered at once when its own relay writes
  the removal.

**Settling.** The first sync of the record's connector that neither lists the printer nor
names it in `checking` writes it `ended` (keeping `ENDED_KEYS` only; `serial_end` and every
other field cleared; line `printer_settled`) and drops the relay's list of files to remove
from it. An `ended` record is deleted 24 hours later. From the removal on, a send, a rename or
an addition naming the printer is `404 delivery.printer_was_removed` (carrying the printer's
id in `where`), and the start gate, which reads the printer record from the store at each ask,
refuses any job on a printer whose record is not `added`. A snapshot, an ending or a print
seen reported for a printer not `added` writes no record; its printer messages are still
written to the log folder, counted under the connector's own key.

**The connector on `forget`** (applied before anything else of the answer): the id joins
those forgotten in this run, a check of it is abandoned, the writer removes it from the
settings file, its file of the last connection and its note of a start go, its link ends, and
its job is dropped unacknowledged (`job_dropped`), its start never sent, a yes from the gate in
hand or not. Only a start already sent goes on, unfollowed. The screen says "<name> was
removed in PenguinSlicer. This printer connector no longer keeps its access code." An answer
that leaves a printer out forgets nothing.

*Tests* (`relay/tests/test_relay_removals.py`, `connector/tests/test_forgetting.py`,
`tests/test_orderings_removals.py`): each live job's ending by how far it had gone; the gate
against the ending in both orders on two relays; a front server stopped between the write and
the endings, completed by a repeat or a round; the connector offline across one and two
deploys; `forget` or the next sync lost; the removal asked twice, and on two relays; a send at
the other relay refused; a print stop not yet taken ending `delivery.stop_after_removal`; one
history entry each time.

### Removing a printer connector

Rule 9. `DELETE /api/printer/connectors/<id>?pairing=<paired.at>` calls
`remove_connector(asker, connector, pairing)`, `pairing` the `paired.at` the page listed. A
record not `paired`, or a `pairing` other than the record's current one, answers
`200 {"removed": false}` and changes nothing, so a late repeat never removes a later pairing.
Otherwise one write: the record `removed` (`removed_pairing`, `removed_by`, `removed_at`, the
pairing's hash, collection and key cleared, a history entry with a line for it and one for each
of its printers), and `200 {"removed": true}`. Completed from that record by whichever relay
next reads it (`_complete_connector`): each printer record naming it and not `ended` is
written `ended` with `why` `connector_removed` (an addition `adding` gets `result` `removed`),
each live job on those printers ended as above, the history entry written.

From the write on, every route that takes a token of that removed pairing (the sync, the
acknowledgement, the start gate, telemetry, the ping, a job's download) answers
`403 {"error": "unpaired", "removed": true, "pairing": <removed_pairing>}` at either relay, read
from the store (`removed_pairing`); a held sync is answered so at the end of its hold, never
`200` with a job. A token of any other earlier pairing gets a bare `403 {"error": "unpaired"}`.
The record stays `removed` until a new pairing of the same id in that Onshape group replaces
it.

**The connector** (rule 8) acts only on the relay's own JSON body, never on a page from a
proxy or a challenge, and when in doubt it keeps:

- **`403 removed` naming its own pairing**, answering a request made with the token it holds
  now (`relay_client.Removed`): it abandons every collected addition, forgets every printer of
  that pairing and its token, says "Someone removed this printer connector in PenguinSlicer.
  It no longer keeps the access codes of the printers it served there.", and shows a new
  pairing code. Printers it keeps as unknown from earlier pairings stay. A `403 removed`
  naming another pairing changes nothing.
- **A bare `403`** (`Unpaired`): it keeps its token and every printer, says "PenguinSlicer did
  not recognise this printer connector's pairing. It keeps trying. If this goes on, run …
  on this computer to pair it again.", and tries again by the one retry policy; telemetry
  meeting a bare `403` keeps the token and waits the same wait.
- **`401 {"error": "repair"}`** (`TokenRejected`, a token that verifies under neither of the
  relay's keys): it forgets its token, keeps every printer, makes a new code at once and says
  "PenguinSlicer no longer accepts this printer connector's pairing. Type the new pairing code
  into PenguinSlicer to pair it again. Its printers stay." The loop's sync and a held sync
  sent with the same token can both be refused: the first refusal, under the run loop's lock,
  makes the code before it blanks the token, and a refusal that finds the token already blank,
  or of a token that is no longer the connector's, does nothing.
- **Any other refusal, a `5xx`, a timeout:** nothing is forgotten.

*Tests* (`relay/tests/test_relay_removals.py`, `relay/tests/test_relay_one_group_per_connector.py`,
`connector/tests/test_forgetting.py`, `tests/test_orderings_connectors.py`): removed online,
offline and across a deploy; the acknowledgement, the gate and telemetry with the removed token
at the other relay, each `403`; a late repeat naming the earlier pairing; the old token after a
new pairing (bare `403`, nothing forgotten); refusals that are not a removal (bare `403`, `401`,
a `403` not of the relay's JSON, a `403 removed` naming another pairing), each doing what its
row says.

### Moving a printer connector

Fixed by [Moving a printer connector](../contracts/relay-caller.md#moving-a-printer-connector) and
[A token of a printer connector that was moved](../contracts/connector-relay.md#a-token-of-a-printer-connector-that-was-moved);
`moving.Moving` (`Relay.moving`) holds all of it.

`move` checks, then makes one conditional write on the record left: `state` `moved`, `moves` one
more than the higher count of the two records, and `moved` `{to, name, from_name, to_name, by,
at, entry_out, entry_in, finished}`. That write is the move. `finish` then makes the six steps of
the contract, every one safe to repeat:

1. the record there, `paired` with the same pairing, `moves` and `moved_from`
   (`prc.connector_arriving`), written when there is none or one `moved` or `removed` with a
   lower `moves`, whose own `history_due` it keeps;
2. each printer record not `ended`, there (`prc.printer_arriving`), while the record of step 1
   is `paired` with this move's count;
3. each of them left `ended` with `why` `moved` (`prc.printer_left`), its own history entries
   written first; its values and its connection change dropped from memory;
4. each live delivery job of the connector left behind ended with `delivery.printer_moved`
   (`_end_removed_jobs`, which also ends a removal's);
5. the two history lines, by the entry ids of the record;
6. `finished` true, the code's hash and `before_pairing` cleared.

It runs in the call, in a repeat of the call and at every tick (`_printers_round`, by `due`,
which is also true while a printer record not `ended` still names the connector there). A store
that fails after the one write leaves the answer `200` and is a `record_write_failed` line with
`what` `move`. `finish_before` finishes the unfinished move of a record before another move or a
pairing of it, which is `503` while it cannot.

**A token** is read by `place(connector, group, paired_at)`: from the record of the
configuration it names, through each `moved` one, to the first that is not;
first in memory, then, before a no, each read again from the store. An unfinished move on the
way has its first three steps made (`first_steps=True`); a store that does not take them is
`503`, never `403`. A `moved` record that leads back to one already read is a move back; that one is
then read once more, since the first steps just made may have written it `paired`, and it is the
last one read. Every route then acts in the configuration reached. A token that names
another configuration than that one is answered, at the sync, with a new one (`key_used`, line
`token_reissued`).

**The sync being answered.** The move wakes the held sync of the configuration left. As every
sync is answered it asks `place` again (`connector_app.moved_meanwhile`), and after a move the
whole answer, its token included, is the other configuration's.

**The code's hash** of a `moved` record is in no index (`prc.waiting_code`): a pairing not yet
collected is collected, or undone, where it went.

The lines are `move_connector` (the call) and `connector_moved` (finished).

*Tests* (`relay/tests/test_relay_move_connector.py`, `relay/tests/test_relay_two_relays.py`,
`tests/test_move_together.py`, `tests/test_released_rust_connector.py`,
`tests/test_previous_connector.py`): the relay stopped after each write of a move in turn, each
ending as an uncut one; each refusal; printers being added and removed; a job by how far it had
gone; moved twice, back, while the connector is off, removed and paired again after it; a sync
held during it; and the connector in Python, the Rust one as released and the Python one of
before several printers, each going on with nothing done at its computer.

### Sending

Implements [When a send is accepted](README.md#when-a-send-is-accepted) and
[`POST /api/printer/deliveries`](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send).

The page sends `POST /api/printer/deliveries` `{"slice": "<slice job id>", "printer":
"<printer id>"}`, with `print_from` when it names a filament source. The front
server first checks that the slice job's sliced file is the signed-in user's, by user key,
and was submitted under the current group (`404` `front.slice_unknown` otherwise, alike for
another user's, another group's and one not known), that its slice has finished and its file
is stored (`409` `front.sliced_file_not_ready`), and that it is not expired or gone (`410`
`front.sliced_file_expired`, the plate must be sliced again); unless `slice_use` found the
sliced file in use by a live delivery job (a repeat, for which it writes nothing), it stores
the sliced file afresh, which restarts the backstop's three days at Cloudflare R2; then it calls
`send(asker, SlicedFile(slice, user_key, file, size_bytes, sha256, description, needs),
print_from, printer)`, `needs` what the plate needs (`PlateNeeds`, read from the sliced
file's summary: the material, the nozzle's diameter and flow, and `printer_model`, the
printer type sliced for in the one form, at most 64 characters, `None` when not given), with the
one-line description the front server wrote from the plate configuration at the submission
([the rule](../contracts/wizard-front-server.md#the-one-line-description-of-a-plate)). The
relay cannot tell whose a sliced file is; the front server, not the relay, keeps one user
from sending another user's or another group's sliced file. An accepted send is `202`
`{"delivery": <the delivery job object>}` ([its example](../contracts/examples/wizard-front/printer-send-accepted.json)),
its `progress` the first report.

The relay accepts a send only when it can see that the print could start now; nothing
queues. The send names its printer (`printer`); left out, it goes to the Onshape group's one
printer `added`. Its delivery job goes to the printer connector that printer's record names.
Each printer holds one delivery job at a time, so two printers of one printer connector
print at once. The printer named is checked first, read from the store so that one removed
through the other relay of a deploy is refused (`_send_printer`): a printer removed is
`404 delivery.printer_was_removed`, one the Onshape group has no record of `added` is
`404 delivery.printer_unknown`, and none named while the Onshape group has several printers is
`409 delivery.printer_not_named`. Then comes the repeat (below). Each other refusal is an error
report, `409`, whose sentence says what is in the way; the page shows it in place of Send and
never retries it. They are tried in this order, and the first that holds is the answer:

| What is in the way | Code | Send again unchanged? |
|---|---|---|
| Too many sends from this user | `429` `delivery.rate_limited` | yes |
| The Onshape group has no printer | `delivery.not_paired` | no |
| The printer's connector synced without `several_printers` ([A printer connector as released](#a-printer-connector-as-released-meeting-this-relay)) | `delivery.connector_needs_restart` | no |
| Paired, and no sync since the token was collected or since the front server started | `delivery.connector_never_reported` | yes |
| The connector's last sync is more than two minutes old | `delivery.connector_silent` with the minutes | yes |
| A sync, and no status of the printer yet | `delivery.no_printer_status` | yes |
| The connector cannot reach the printer | `delivery.printer_unreachable` | yes |
| A main state this version does not know | `delivery.printer_state_unrecognised` | yes |
| The printer is printing, or has a paused print (whoever started it) | `delivery.printer_busy`, `delivery.printer_paused` | yes |
| Another delivery job of this printer has not ended, and this is not a repeat | `delivery.job_in_flight` | yes |
| The printer's model is not sent to, the plate was sliced for another printer type, or a model that needs a storage card reports none or a problem with it ([Refusals at Send](#refusals-at-send)) | `delivery.model_cannot_be_sent_to`, `delivery.plate_for_another_model`, `delivery.storage_card_missing`, `delivery.storage_card_problem` | no |
| The printer reports a nozzle of another diameter or flow than the plate needs (PR-13) | `delivery.nozzle_mismatch` | no |
| The plate was sliced for another build plate than Textured PEI and the connector does not list `build_plate` | `delivery.connector_needs_restart` (`build_plate`) | no |
| `print_from` names an AMS slot the printer's last report does not list (PR-14) | `delivery.filament_source_gone` | no |
| `print_from` names a slot that holds no spool (PR-14) | `delivery.filament_source_empty` | yes |
| `print_from` is of neither form, names a unit the start command cannot name, or names any source but the external spool to a connector without `filament_sources` (PR-14) | `delivery.filament_source_unnamable` | no |

A printer is free for a send when it reports no print, or reports that its last print
ended, well or badly; its `state` in
[`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status)
is then `free` (the state `failed` is retired), and a printer notice beside it refuses
nothing.

`printers(asker, plate)` and `printer(asker, plate)` give each printer's `for_plate`, the
relay's verdict on sending that plate to it, by the same refusals: a model that cannot be
sent to makes `send_allowed` false with its error report as `refusal`, before the nozzle's.

**A send repeated while its delivery job is live** is answered `202` with that delivery job
and starts nothing: a send of the same slice job by the same user, while the delivery job
of that slice job's earlier send to that printer has not ended, is checked after the
printer named and before the user's limit and the refusals of the table, and is not
counted toward the limit of sends; it is
counted with the user's status requests (`printer` and `mine`, 120 a minute), and past them
is `429`. So the relay's order is the printer named, the repeat (`202`, or `429` past the status requests'
limit), then the limit of sends (`429`), then the table from `delivery.not_paired` down
([the contract's order](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send)).
The front server stores nothing for a repeat, so a repeat costs one read of the sliced
file's record and the relay's look-up, never a write to the store.
*Tests:* a repeat while the user's own delivery job prints answers `202` with it, not
`delivery.printer_busy` or `delivery.job_in_flight`; a repeat after the user's tenth send of
the minute answers `202`, not `429`; a repeat after the user's 120th status request of the
minute answers `429`, and the 121st repeat in a minute with no status request does too.
**Built meanwhile:** that answer, the guide's recommendation
([A send repeated while its delivery job is live](README.md#a-send-repeated-while-its-delivery-job-is-live)).

*Error report:* the refusals of the table above, each produced on purpose by a test. A
removed printer connector's answer is not an error report to a user but the connector's
line on its own screen (its log); it sends its `connector_unpaired` report
([Connector telemetry](#connector-telemetry)).

*Tests:* a send naming a printer goes to that printer's connector and no other, and answers
`202` with the delivery job's id, its slice job and its first report; a send without a
printer in an Onshape group with one printer goes to it, and with several is
`delivery.printer_not_named`; a send with no printer is refused with the no-printer report;
each other refusal of the table is produced on purpose (a connector never heard, one silent
121 s on a fake clock, a printer unreachable, busy, paused, in an unknown state, another
delivery job of the printer on its way, a model not sent to, a plate for another model, a
storage card missing, a user past the limit); a printer whose last print finished or failed
accepts a send; two printers of one connector each take a send and print at once; a second
send to a printer while it holds a delivery job is refused with `delivery.job_in_flight`,
unless it is the same user's send of the same slice job, which answers `202` with the same
delivery job; the sliced file is started once through the whole delivery
(`tests/test_pairing_together.py`). The front server's own checks
(`front.slice_unknown`, `front.sliced_file_expired`) are the front server's tests.

### The printer connector's own computer

**The settings file** (`config.toml`, mode 600): top level `backend_url`, `connector_id`,
`token` and `pairing` (`group` and `paired_at` of the pairing it holds, read from its token);
one `[[printers]]` table for each printer it holds (`PrinterSettings`): `printer` (the id),
`pairing` (the `paired_at` it was added or kept under), `unknown` (true for a printer unknown
to PenguinSlicer), `name` (the Onshape group's name for it, from the sync answer),
`printer_ip`, `printer_serial`, `access_code`, `printer_model`, `printer_found_by` and
`printer_found_at` (`typed`, `discovered`, `entered` or `searched`), and
`printer_mqtt_port` and `printer_ftps_port` (only for the simulated printer). At most ten
printers (`config.MAX_PRINTERS`). A home of before (flat `printer_*` fields) is read as one
entry with no id and written in the new form at the first write; its id comes from the relay's
`assign`. A `former_token` in a file of before is dropped. A `printers` that is not a list of
tables (`[printers]` typed for `[[printers]]`) is refused as a file that cannot be parsed is
(`config.PrintersNotAList`, a sentence naming no value): `run` waits and says why, so that no
write drops every printer's values
(`connector/tests/test_connector_settings_file.py::test_printers_written_as_one_table_are_refused_and_the_file_never_rewritten`).

**One writer** (`config.SettingsWriter`: `set_token`, `paired`, `removed`, `add`, `forget`,
`update`, `save_entry`) owns the printers list and writes the file whole after each change:
an addition (only under the token held now, never an id forgotten in this run), a `forget`,
a followed IP address, a change of access code, a new token or pairing, a name or model heard
in an answer. No other code writes the file. **The run lock** (`run.lock` in the home, an
operating system lock: `fcntl.flock`, or `msvcrt` on Windows; a crash lets it go) is held by
`run`; `pair` and a second `run` in the same home refuse to start while it is held.

**One run for each printer.** `RunLoop` is the printer connector: one sync for every
printer, the held wait, telemetry and the acknowledgements' queue. `PrinterRun` is one
printer: its `PrinterLink`, its `Looking` (probe, search, following), its printer messages'
filter, its delivery jobs on an executor of its own, its start note and its file of the last
connection (`last-connection-<printer id>.json`, moved at `assign`, removed at `forget`).
The search looks for every printer out of reach, in a case that calls for one, on one pass of
the network (`looking.Searcher`, `observe.search_many`). `status` runs the connection check for
each printer in turn and prints for each the lines it printed for one.

**The sync body** is `{boot, os, connection_changes, checking, printers}`; each entry of
`printers` is the printer's snapshot with `printer` (its id, `null` for the printer of a home
of before), `model`, `found_by`, `found_age_s`, `job_progress`, `outage` and `followed`, and
no name, serial number or IP address (a connection change's entry keeps its
`other_serial_end`, four characters). **The model** is the relay's short form ("H2S"): the
printer's answer to the model question, else the serial's first three characters looked up
in the sync answer's `model_marks` (`printer_reading.model_marks()`, from
`SERIAL_PREFIXES`), else the settings file's `printer_model` (`PrinterRun.model`). The relay
adds "Bambu Lab " when it writes the printer record's `model`. **The sync answer** to a
connector with `several_printers` always carries `printers` (each printer `added` on it, with
its `name` and `printer_family`), `jobs`, `forget`, `connection_changes` (additions among
them), `connector_name` and `model_marks`; `remove`, `print_stops` and `values_asked` are left
out when empty, and `assign` is given only for a printer of before. The connector applies
`forget` first. Names heard in answers are written through the writer, so the screen and a restart
name each printer the Onshape group's way; while it serves several printers the screen's
lines name the printer ("A print for <name> arrived …", "Stopping the print on <name> …").

**A printer unknown to PenguinSlicer** (rule 11): one the connector holds whose id the relay
has no record of. It has no run and no link; it is listed in the sync body by its id with the
unreachable snapshot, so the relay hears of it and writes `printer_unknown_to_relay` once in
a process, and the screen says "PenguinSlicer has no record of the printer <name>. Add it
again on the page, or delete this printer connector's folder to remove its access code."
The page shows nothing for it. Adding the same serial again replaces it.

*Tests* (`connector/tests/test_connector_settings_file.py`, `test_connector_run_lock.py`,
`test_connector_relay_client_printers.py`, `test_connector_several_printers.py`,
`test_connector_search_several.py`, `test_connector_printer_messages_by_printer.py`): the file
of before read and written anew; one writer losing and restoring no printer across a followed
address, a `forget` and an addition; the lock; one sync body for several printers with no
serial character in it; one search pass for two printers.

### The three values

The three values of a printer (its serial number, IP address and access code), shown on its
screen in the Printers section, are kept only in its printer connector's settings file and
pass through the relay's memory only (unit 2V, `printer_values.py`). The page asks
`GET /api/printer/printers/<id>/values`; the relay's call `printer_values(asker, printer)`
counts the user's status requests, checks the printer record is `added` in the asker's
Onshape group (else `404 delivery.printer_unknown`) and calls `printer_values.fetch`:

- **Offline** (no sync within `online_s`, or none heard since this relay started, "has not
  synced since the front server started" in `detail`) answers `409 delivery.connector_offline`
  at once.
- Otherwise the relay makes an ask id (`v` and 16 lowercase hexadecimal digits), puts the ask
  only for a connector that lists `printer_values`, ends any held sync of that connector at
  once, and gives `{"ask", "printer"}` in `values_asked` at every sync answer until it is
  answered or its request ends, so a lost answer does not lose it. No sync is held while an
  ask waits.
- The connector answers once each ask, one a tick, on
  `POST /printer/connector/printer-values` with `{"ask", "printer", "values": {"serial",
  "address", "access_code"}}` from its settings file (an address with ports in the addition's
  form), or `{"ask", "printer", "missing": true}` for a printer it does not hold; a failed or
  refused answer is not sent again (the page offers Try again). It writes the event
  `printer_values_given` (`printer`, `ask`), with no value in its log file or on its screen.
- The relay hands the values to the waiting request: `200 {"serial", "address",
  "access_code"}`. A `missing`, or an answer not of the contract's form, ends the request at
  once as `504 delivery.values_no_answer` with `detail` saying which. With no answer within
  `RelaySettings.values_wait_s` (15 s) on the relay's clock, the request ends
  `504 delivery.values_no_answer`. A connector without `printer_values` (started before the
  update) is never asked: the request ends at once `409 delivery.connector_needs_restart`,
  variant `values`, its line's `outcome` `needs_restart`.
- Every ask belongs to the relay that made it (found as the line writer's owner, or `relay=`):
  an answer reaching another relay, a relay started since, or a request already gone is `404
  {"error": "unknown ask"}` with the line `printer_values_dropped` (`group`, `connector`, and
  `printer` and `ask` only when each has its id's form, `why` `no_ask`), never a value.
- The line `printer_values_asked` (`group`, `printer`, `connector`, `user_key`, `user_name`,
  `outcome`: `shown`, `not_connected` or `no_answer`) is written for each request, never with
  a value. Neither the relay nor the front server retries the request.
- **Never kept.** `values_in_hand()` holds the values only while they pass (the fetched ones
  and an addition's or a connection change's typed ones), for the Sentry gate to replace in
  any free text. A fault while they pass leaves `printer_values.py` as `ValuesFault`, each value
  in its message replaced by `<withheld>` and no chained exception, so no line or trace holds
  one.

*Tests* (`relay/tests/test_printer_values.py`, `relay/tests/test_relay_printer_values_calls.py`,
`connector/tests/test_printer_values_answer.py`, `tests/test_orderings_values.py`):
`test_planted_values_never_kept` plants made-up values in the connector's answer and in an
addition (through `add_printer`), has an exception raised while they pass, and searches the
store, every line, the printed output and the Sentry stand-in; the request on one relay with
the sync on the other; the answer reaching the other relay; an answer after the 15 s; Try
again after each.

### Camera pictures

One picture from a printer's camera, taken when a user asks: the shapes are
[the connector and the relay's](../contracts/connector-relay.md#a-camera-picture) and
[the relay and its caller's](../contracts/relay-caller.md#camera-pictures), the reasons
[the design's](../docs/specs/2026-12-22-printer-camera-design.md). Built Wed 2026-12-23 against the
simulated printer. The calibration run of the same day read the H2S's camera and switched its light with
scripts of their own; no picture has passed through this code from a real H2S yet, and none has shown the build plate.

**The relay** (`camera_pictures.py`, held as `Relay.pictures`). `ask` makes a picture's record or
joins the one being taken of the same printer; `asks_for` puts it in each sync answer to a
connector that lists `camera_picture`, and no sync is held while one waits; `answer` takes the
connector's request; `fetch` hands the picture to each user who asked. `picture_wait_s` bounds the
whole of it. A picture is held in memory only, `picture_kept_s` at most, 24 at once for all Onshape
groups (`MAX_HELD`, held as each picture comes: the one that came first goes, never an ask still waited
for), and goes once everyone who asked has it. `can_take` says whether one can be
asked for now, which [the warning answer](#the-warning-answer) asks. `_now` reads the clock for all of it and, when
the time of day was set back by more than `SET_BACK_S` (0.5), moves every moment held back with it. The camera's form, port and path are
read from `ipcam.rtsp_url` by `printer_reading.camera`, a table row like every other reading.

**The connector** (three modules, all of them given their clock):

- `camera_reader.py` reads one complete H.264 picture over RTSP inside TLS with the standard library.
  It sends `DESCRIBE`, `SETUP`, `PLAY` and `TEARDOWN`, and the access code only after the
  certificate named the serial number. One deadline holds the whole of it: the time left is read
  before every wait, for the connection, the handshake, each arrival and each request, so a camera that drips gains nothing.
  `cancel` ends any of those waits at once (the wait to connect within `LOOK_S`, 0.25). `USER`, `FORMAT` and `PICTURE_WAIT_S` (15) held at the
  H2S on Wed 2026-12-23.
- `chamber_light.py` turns on the chamber lights the printer reports `off` and puts those same ones
  back. The lights it owes are written to `light-<printer id>.json` in the home before the first
  command goes, so that the next start can put them back. With no way to write that note it
  switches nothing. The note holds the time of day too: a debt older than `OWED_S` (300), one tried
  `TRIES` (8) times, or a note with no time is dropped, the light left as it is (`gave_up`, line
  `light_left_on`). `light_message`, `LIGHTS`, `LIGHT_ON_S` (4) and `SETTLE_S` (1) held at the H2S on
  Wed 2026-12-23.
- `camera_pictures.py` takes each ask once, on one thread for each printer, and sends the answer
  with a relay client of its own, three times at most. The run loop only hands asks over
  (`CameraPictures.asked`) and lets it look for a light still owed (`tick`), so no sync, print or
  print stop waits for it. A stop ends the reading and puts the light back before the printers'
  links end.

Its lines in the log file are `picture_taken`, `picture_not_taken`, `light_not_put_back`,
`light_left_on`, `picture_not_sent` and `picture_fault`; none holds the picture, an address or a value of the printer.

**What a calibration run changes.** What was seen at the H2S on Wed 2026-12-23, and what is still believed, is in
[the design](../docs/specs/2026-12-22-printer-camera-design.md#what-is-known-about-the-camera). For another model: the values above, the row of `printer_reading.py`, and the
simulated camera ([The simulated camera](#the-simulated-camera)), together.

*Tests* (`relay/tests/test_relay_camera_pictures.py`, `connector/tests/test_connector_camera_pictures.py`).
That a browser can show what the connector sends is the joined suite's
(`together/tests/test_browser_camera.py`).

### The upgrade of the paired-printer record

At the moment this ships, an Onshape group's paired-printer record
(`printer/paired/<group>.json`, one printer for each Onshape group) becomes the two records
(`_upgrade`, at an Onshape group's first reading: `start()`, `take_up()` or any call). For a
paired-printer record with no printer connector record for its connector, the relay writes,
each `if_absent`, the printer connector record (named "<paired_by.name>'s <system>
computer", or "<paired_by.name>'s computer" when the system is not known, the pairing's fields
copied, `upgraded_printer` the printer's id) and the printer record (`added`, the id of the
rule of one printer, `outage.printer_id`, named "Bambu Lab <model>" or "Bambu Lab printer",
`model`, `serial_end`, and the moved fields `last_ending`, `print_stop`, `printer_lost_at`,
`printer_lost_at_least` and `address_entered`), and writes `printer` into each delivery job
record of that Onshape group; line `printer_record_upgraded`. A refused write is tried again at
each round; meanwhile a delivery job record without `printer` is read as the connector
record's `upgraded_printer`. **At the end of the overlap** (`RelaySettings.overlap_s`, 120 s)
the moved fields are copied again when the paired-printer record changed since the first copy
(written by the previous front server), and the paired-printer record, which holds the whole
serial number, is removed (`_end_of_overlap`, line `paired_printer_record_removed`, a refused
removal tried again at each round). Until then the previous front server's relay may take the
work up again (`take_up`) if the deploy fails.

The printer connector's first start with the new code sends its printer of before with
`printer` `null`; the relay answers `assign` `{"printer": <upgraded_printer>}`, and the
connector writes the id, the current pairing, and moves its file of the last connection and its
start note to the id's names. With no record yet the relay sends no `assign` and the connector
keeps the printer.

*Tests* (`relay/tests/test_relay_upgrade.py`): the upgrade with its first write refused; the
copy again at the end of the overlap; the removal refused once.

### A printer connector as released, meeting this relay

The one ability `several_printers` stands for the whole release: these sync shapes, the
merged reports, the start command and `printer_family`. **A connector without it**
(`connector_synced`): the relay answers its sync `200` with no job and no change, keeps
nothing of its snapshot, gives its printers the outage case `connector_needs_restart`
(`outage.needs_restart_object`), and ends each live delivery job of its printers not yet past
the start gate with the final report `delivery.connector_needs_restart`; a job whose start was
granted stays live. A send to its printer is refused `delivery.connector_needs_restart`.

`delivery/tests/test_previous_connector.py` runs the copy of the printer connector of `main`
at 6f717fb5 (`delivery/tests/previous_connector/`, made by `make -C delivery
previous-connector COMMIT=<commit>`, taken with git from that commit) on a home paired before
the deploy (the paired-printer record in the store, a delivery job sent and not collected, a
print going at the printer whose job was started before the deploy), against this relay, past
the overlap and for a fake day, then the current code on the same home. What each route
answers it:

| Route | What it answers the printer connector as released | What that connector does |
|---|---|---|
| `POST /printer/connector/sync` | `200 {"job": null, "jobs": [], "holds": true, "stopping": false}` every time | Reads no job; goes on syncing at its own rhythm (at most twelve a minute idle, no `429`) |
| `POST /printer/connector/telemetry` | `200`, taken | Goes on |
| `GET /printer/connector/ping` | `200 {"ok": true, "online": false, "waiting": true}` | Nothing (only `status` asks it) |
| `POST /printer/connector/jobs/<the job not collected>/start` | `404 {"error": "unknown job"}` (the job is ended) | No start |
| `POST /printer/connector/jobs/<the going print's job>/ack` | `404` | Reads the job as no longer held |

- **It keeps its token** (its settings file unchanged; the token the relay of before issued
  still verifies, its claims unchanged) and its printer, and sends the printer nothing: no
  start, no file, no stop, no delete. It meets no rate limit and trips no loop guard.
- The job not yet collected ends `failed` `delivery.connector_needs_restart`; the printer reads
  the case `connector_needs_restart` on `GET /api/printers`. The going print's job stays
  `running`. The paired-printer record is removed at the end of the overlap.
- Its screen says nothing of it: the code as released has no words for a restart; the page is
  where it shows.
- **What brings it back: a restart of the printer connector** (it fetches the new code at its
  start). No pairing again: started on the same home with the same token, the current code is
  given its printer's id by `assign` at its first sync and writes it into the settings file;
  the printer is listed `free`, the going print's job ends `done` from the printer's own word
  (the print ended before the restart), and a send goes through. One that restarts only after
  the print ended shows that ending; one that never restarts leaves the job `running` (nothing
  ends it until the printer's word arrives).

Believed, not shown: the owner's printer connector runs across the deploy with the print's
start in its memory, where the test starts the copy afresh after the deploy; its requests are
the same routes. A home of before paired into a new Onshape group that never had its printer
keeps the printer of before with no id; not built or tested.

### A connector that was off

Implements [A connector that was switched off](README.md#a-connector-that-was-switched-off). A
connector whose computer was restarted, or switched off for any length of time, reconnects
and works once started again, with no pairing again.

- Everything the connector needs to reconnect is in one settings file on its computer
  (`config.toml`, `config.py`): the relay's address (`backend_url`), its connector id,
  token and pairing, and for each printer its id, address, serial number, access code, name
  and model, written whole with mode 600, readable only by the connector's own user.
- The connector's token has no end date (`issue_token` sets none; it names the pairing's
  `paired_at`, so it ends with its pairing): the relay accepts it by
  its signature and the printer connector record however long the connector was silent, except
  after a replacement of the relay's secret key while the connector was off for more than a
  week (see [Replacing the relay's secret key](#replacing-the-relays-secret-key)).
- While the connector is silent the printer's `state` is `offline` (the printer-status icon
  shows Offline), the printer details say how long there has been no news from the printer
  connector (`silent_for_s`, see [How long a printer has been silent](#how-long-a-printer-has-been-silent)),
  and a send is refused `delivery.connector_silent`; the connector's first sync puts all three
  back.
- A print running when the computer went off goes on at the printer; the note of the
  print the connector started (`start.json` beside the settings file, see
  [How a start is decided](#how-a-start-is-decided)) lets it follow that print when
  started again and never start it a second time.
- Starting the connector, at boot or after it stops, is the job of whoever runs that
  computer, not of PenguinSlicer: it is started by hand. A connector that is a single file
  installing itself to start at boot is possible later work that this design does not
  include or depend on ([the plan](../docs/plans/penguin-slicer-plan.md)).

*Tests:* a connector stopped for a simulated week and started again from its files syncs with
its saved token at its first request and reads `free` again, with no pairing (with the
stand-in printer, and against the simulated printer), and takes a send that is printed
(with the stand-in printer; against the simulated printer a whole delivery is tested
through the contract's `Relay`, `TestAWholeDeliveryThroughTheContractsRelay`, not after the
week off); the same with the stand-in printer after a restart
of the front server in between, its first request a sync with the saved token; while it is off the printer reads
`offline` with `silent_for_s` of at least the week and a send is `delivery.connector_silent`;
one stopped in the middle of a print follows the print to its end and sends no second
start command (the restart tests of [Tests](#tests) cover the note); the settings file and
the pairing code's file are readable by their owner only.

## The rhythms, the sliced file and the printer's status in phase 5

Built in phase 5, items 7 to 10 of [By phase](#by-phase). The relay's half of items 8, 9
and 10 (reading `silent_since`) was built with the contract's `Relay`
([The front server's requests](#the-front-servers-requests)); items 7 and 10 (writing and
clearing `silent_since`) are new, on both halves; this section is the whole of the four,
with the tests that hold each.

| Module | What it holds |
|---|---|
| `relay/penguin_delivery_relay/connector_app.py` | The sync's `hold`, the held wait (`held_wait` inside `make_connector_app`), the answer's `holds` and `stopping`, the line's `held_s` |
| `relay/penguin_delivery_relay/service.py` | `Relay.hold_begin`, `hold_end`, `_wake_holds` and `may_hold`; `_note_silences` (in `tick`) and `clear_silence` |
| `relay/penguin_delivery_relay/relay.py` | `PrinterRelay.hand_out`, the job a held sync is answered with |
| `relay/penguin_delivery_relay/deliveries.py` | `STALE_AFTER_SECONDS`, 40 |
| `connector/penguin_delivery_connector/run_loop.py` | `RunLoop._sync_due`, `_begin_held`, `_post_sync`, `HeldThread`, `SYNC_TAKING_SECONDS`, `SYNC_PRINTING_SECONDS`, `RESTART_JITTER_SECONDS` |
| `connector/penguin_delivery_connector/relay_client.py` | `RelayClient.sync_answer` and `HELD_SYNC_TIMEOUT` |

### How often a connector talks to the relay

Implements [The rhythms](README.md#the-rhythms). The connector opens no
port; everything passes through the sync, which carries the printer's latest status and
the progress of the delivery job the connector holds, and whose answer carries a delivery
job to fetch, a cancel, or nothing. How often the connector syncs depends on what the printer
is doing:

| The printer is | The connector syncs | What that gives |
|---|---|---|
| Idle | Once for each held wait, and again at once when it is answered | A send reaches the connector immediately; the idle printer's information is at most about a minute old; about one request a minute |
| Taking a delivery job (fetching the file, uploading it to the printer, starting it) | Each second (`SYNC_TAKING_SECONDS`) | The Send step moves smoothly, and a cancel reaches the connector within a second |
| Printing, whoever started the print (`running` or `paused`) | Every 10 seconds (`SYNC_PRINTING_SECONDS`) | The percentage and time left are at most 10 seconds old; six requests a minute |
| Changing state (idle, printing, paused, failed, finished, offline) | At once, whatever else is going on | The printer-status icon never waits to show a change |

**Which relay holds.** Every answer of the contract's `Relay` to a sync is
`{"job", "holds": true, "stopping"}`, with `token` beside them for a connector whose token
was signed with the previous secret key ([Replacing the relay's secret key](#replacing-the-relays-secret-key)).
The connector reads both flags from each answer (`RelayClient.sync_answer`; anything but
`true` is false, a relay of an earlier version answering `{"job"}` alone among them) and
follows the table only while the last answer said `holds`. Otherwise it keeps a sync
every 5 s when nothing changes (`SYNC_INTERVAL`), at most once a second while a delivery
job's progress moves (`PROGRESS_SYNC_SECONDS`), and at once when the snapshot's `state`
changes. A connector of an earlier version sends no `hold`, so the `Relay` answers each of its
syncs at once and it goes on working at its 5 s, its client's 20 s time limit never
reached.

**The held wait.** A connector asks for it with `"hold": true` beside the snapshot (only
`true` asks; the field is never kept as part of the printer's status). The relay holds the
sync when it is not stopping, has no job to hand the connector, the sync carries no
`job_progress`, the connector has no delivery job whose record has not ended
(`live_of_connector`), and the snapshot's `state` is neither `running` nor `paused`
(`Relay.may_hold`). It then waits on the clock for up to `RelaySettings.held_wait_s` (55 s,
inside the 125 seconds Cloudflare and the five minutes Railway allow a request without
data) on an event of the sync's own (`hold_begin`), which three things set at once
(`_wake_holds`, then `clock.wake()`): a send to that connector, once its delivery job is
published; an unpairing of its group, whose next sync is then refused `unpaired`; and
`stop()`, which sets every one. The relay looks for a job once more after it has
registered the event, so a send that lands between the sync's first look and the wait is
never missed. When the wait ends it hands out the job then waiting (`PrinterRelay.hand_out`,
which stores no snapshot, so a newer one the connector posted during the wait stands), writes
the collection before it answers as any sync does (`503 {"error": "store unavailable"}` on
a failing store, the repeat handed the same job), and writes `held_s`, the whole seconds
it held, on the sync's `connector_request` line. The relay's `heard` time of a held sync is
its arrival: a healthy idle connector is never silent for much more than 55 s. A connector has
one held sync at a time on the relay: a new held sync of the same connector ends the earlier
one at once (answered with the job then waiting, or none), so a connector re-posting after a
proxy cut its connection, or one token used twice, holds one request thread and never one
per sync.

**The connector's side.** `run` gives the run loop a runner for the held sync (`HeldThread`,
each held sync on a background thread of its own; `RunLoop(held_executor=...)`). Idle, the
connector keeps one held sync out at a time (`held_in_flight`) and posts the next at the
loop's next tick (one second, `TICK_SECONDS`) once it is answered. While a held sync is
out the loop goes on watching the printer, and a change of the snapshot's `state` posts a
further sync at once, unheld, without waiting for the held one. While the connector takes a
delivery job it syncs each second, progress or not, so that a cancel reaches it within a
second; while the printer prints or holds a paused print, every 10 s. Taking a delivery job
outranks printing: while the job waits for a free printer during someone else's print, or
waits for evidence after its start, the printer reads `running` and the connector still syncs
each second (`RunLoop._sync_due` asks about the job before the printer's state). The
rhythm follows the last answer: once an answer comes without `holds` (a relay rolled back
to an earlier version), the connector is back on the 5 s rhythm from its next sync. A held sync waits up
to 75 s for its answer (`RelayClient.HELD_SYNC_TIMEOUT`, the relay's 55 s and 20 s more);
every other request keeps the client's 20 s. A held sync that fails is a failure like any
sync's: the waits of [Retrying](#retrying), from 1 s. A job a held sync's
answer brings is handed on under the run loop's `_hand_lock`, since it arrives on the held
sync's thread while the loop's own sync may bring the same job. A run loop made without a
runner (the tests, except those of the held sync) keeps an idle connector on `SYNC_INTERVAL`
with every request on the loop's thread.

**Nothing is held during a print.** The relay refuses a send to a printer that is
printing, whether PenguinSlicer sent the print or someone started it at the printer's
screen, so it has nothing to tell that connector that cannot wait ten seconds.

**What the relay concludes from silence.** A connector is online if its last sync was within
2 minutes (`RelaySettings.online_s`); past that the printer-status icon shows Not connected and
Send is disabled (a healthy idle connector is never silent for much more than a minute, so two
minutes is two missed rounds). A running delivery job's report is fresh while the connector's
last sync is at most 40 seconds old (`STALE_AFTER_SECONDS`); past that it is marked stale,
and that is how long a connector that died during a print goes unnoticed (four missed syncs
at ten seconds); `current.stale` and `current.stale_age_s` of `GET /api/printer`, and
`stale` and `stale_age_s` of the progress report, say so. Silence never ends a delivery job. A stale delivery job past the start gate
may be given up by its sender ([Stop following](README.md#stop-following)), which lets the
relay accept the next send once the connector is back and the printer is free.

**A printer not yet heard from.** A paired connector from which the relay has had no sync
since its token was collected, or since the front server started, is neither online nor
offline: the printer's `state` is `not_heard_from` (the wizard's grey dot and "…"), and a
send is refused `delivery.connector_never_reported`, saying that PenguinSlicer is waiting to
hear from the printer. Two minutes with no sync make it `offline`.

**After a restart of the front server** every held sync closes at the same moment: the
relay asked to stop answers each at once with `stopping: true`, and every sync after the
stop the same, held or not. The connector then sends no sync for a random time of up to 10 s
(`RESTART_JITTER_SECONDS` times the injected `rand()`, `quiet_until`), and logs the wait,
but for a change of the printer's state, which the table syncs at once whatever else is
going on: it is posted at the loop's next tick and ends the wait (`RunLoop._sync`). So
connectors whose held syncs closed together reach the new
front server spread over ten seconds. A sync that fails because the old process has gone
is a failure like any other, with the waits of [Retrying](#retrying), from 1 s.

*Tests (all on fake clocks):* on the relay (`relay/tests/test_relay_rhythms.py`): an idle
connector's held sync is answered at 55 s with no job and `held_s` 55; a send at 54 s answers
it at once with the job, its collection written first; a send published after the sync's
first look and before the hold's event is registered (the test wraps `hold_begin`) is
handed out at once, `held_s` 0, the clock never moved; a print started at the printer's
screen during a held sync, posted by an unheld sync, still reads `printing` when the held
sync ends at 55 s; a new held sync of a connector ends its earlier one at once, `held_s` 0;
a send to another group's printer
leaves it held its whole 55 s; a job already waiting is handed out with no hold; no sync is
held while the printer prints or is paused, while the connector holds a delivery job, while
the sync carries `job_progress` though no delivery job of the connector is live, or
without `"hold": true` (and `hold` is never kept in the status); `stop()` answers the held
syncs of two connectors at once with `stopping` and holds none after; an unpairing answers a held sync and
the next sync is `403`; the wait is the setting; a held sync whose collection the store
refuses is `503` and its repeat has the job; a print silent 40 s is fresh and 41 s stale;
a connector silent 120 s is online and 121 s offline; a connector paired and not yet heard from
refuses a send with `delivery.connector_never_reported` and reads `offline` after two
minutes. On the connector (`connector/tests/test_connector_rhythms.py`, the held sync's runner a
stand-in the test answers): one held sync at a time, none posted while it is out over 54 s,
the next at once when it is answered; a held answer's job started; a change of state
during a held sync posts a further unheld sync, whether to a print or from idle to
`unreachable`, `error` or `finished`, and only once; without a runner, and with a relay that
does not say it holds, a sync every 5 s; a relay that said it holds and then answers without
`holds`, a sync every 5 s again with no `hold`; while taking a delivery job a sync each
second, and a cancel within one, also while someone else's print runs; while printing, or paused, every 10 s and not at 9; after `stopping`,
no sync for `rand()` of 10 s, but a change of state synced at once, 2 s into a wait of 9,
ending the wait; a sync at once when the wait ends, a printing connector's included, not 10 s after the last; twenty connectors whose held syncs
close together, with a fixed random source, sync again spread over at least 5 s at 15 or
more different moments; an idle connector makes 60 to 70 requests over an hour; a held sync
that fails backs off; `HeldThread` runs each on a background thread; the client asks with
`"hold": true` and a time limit of at least 70 s, and reads `holds` and `stopping` only when
`true`; `run` gives its loop a `HeldThread` (`connector/tests/test_connector_cli.py`). Both halves
together (`tests/test_rhythms_together.py`, the real client and the contract's `Relay`
through an in-process session, the held sync on a thread): the connector learns from its first
sync that the relay holds; a send during a held sync reaches the connector at once; an idle
held sync is answered after 55 s and posted again; a deploy answers it and the connector waits
its random time.

### The sliced file

Implements [The sliced file](README.md#the-sliced-file) and
[the sliced file's contract](../contracts/sliced-file.md). The state bucket's copy of a
sliced file is the only one ([the front server](../front/README.md#how-long-a-sliced-file-lives)
owns where it is stored and when it is deleted). On a send the relay records in the
delivery job's record which sliced file the delivery job uses (the slice job's id); it
reads the sliced file from the store when the connector fetches it and passes it on, and
keeps no copy of its own, so a printer only ever receives a file the slice service made.
The fetch reads the sliced file through the caller's
`sliced_files.open(sender's user key, slice)` at each fetch, passing its pieces on without
holding the file whole, and never asks how long the file is kept (`open` refuses only a
file already removed): a plate sliced 1 h 55 min before its send and fetched at 2 h 05 min
is fetched. A sliced file is kept until two hours after its slice ended or two hours after
its last print ended, whichever is later; its last print ended when the latest delivery
job that used it ended ([the front server](../front/README-details.md#two-hours-the-sweep-and-the-backstop)).
Printer delivery's part of that rule is to tell the front server, for a slice job, whether
a delivery job that uses it has not ended (the front server then gives `expires_at`
`null`) and when the last one ended: `slice_use(group, slice)`, with the group the sliced
file was submitted under, which is always the delivery jobs' group since the front server
refuses a send of another group's sliced file, of
[the relay and its caller](../contracts/relay-caller.md#what-the-front-server-asks-of-the-relay-for-itself).
A sliced file may therefore be sent while it is kept, so Send works again for the same
sliced plate after a print of any length. A send stores the sliced file afresh, which
restarts the count of the three-day backstop rule at Cloudflare R2, so the backstop runs
from the last send. A send whose sliced file has gone is answered `410`
`front.sliced_file_expired`, that the sliced file has expired and the plate must be sliced
again, with slicing again as the one action. A sliced file is at most 50 MB: the slice
service ends a slice whose file would be larger and the front server refuses to store one
(`front.sliced_file_too_large`), so the relay and the connector never meet a larger file. The
connector checks the fetched file against the length and SHA-256 sent with the delivery job
and fetches again from the start a sliced file whose fetch was cut off, up to three
attempts (`DOWNLOAD_ATTEMPTS`, `_download` in `run_loop.py`), leaving no partial file
(`RelayClient.download`). It uploads the file under its own name with the delivery job's
id added; the sliced file's contract guarantees that its name never already ends in such a
suffix ([Name](../contracts/sliced-file.md#name)).

**Built meanwhile:** [How the connector's fetch of the sliced file is authorised](README.md#how-the-connectors-fetch-of-the-sliced-file-is-authorised):
the guide's recommendation, the unguessable address and the count for each network address.
The address's unguessable part is the delivery job's record's `download`, so that it
survives a restart (`GET /printer/download/<delivery>/<download>`, 30 a minute for an
address); `SlicedFileGone` at the fetch is `404`, and fails the delivery job unstarted.
A failed upload's sentence (`delivery.upload_failed`) adds that the printer's storage may be
full; a printed file is removed once its print has ended
([Printed files are removed](README.md#printed-files-are-removed)).

*Error report:* a send of a sliced file no longer kept, or gone from the state bucket, is
the front server's `410` `front.sliced_file_expired`. A sliced file that the store no
longer holds when the connector fetches it fails the delivery job, unstarted, with
`delivery.download_failed` and the store's answer in `detail` (the same end as the race of a
sweep with a send, [the relay and its caller](../contracts/relay-caller.md#the-calls-for-a-pages-requests));
a fetch that fails three times is `delivery.download_failed`, and three that arrive damaged
`delivery.download_corrupt`.

*Tests:* on the relay (`relay/tests/test_relay_wizard_needs.py` and
`test_relay_service.py`): a whole delivery on a `FolderStore` leaves nothing on disk but
the two records; the fetch of a live delivery job's sliced file 2 h 05 min after its slice
is answered, with no call to `expiry`; each fetch opens the file afresh and closes it;
`slice_use` is live while a delivery job uses the slice and gives the end of a five-hour
print after it; the fetch through the caller's sliced files, the reader closed; a sliced
file gone at the fetch fails the delivery job unstarted. Both halves together
(`tests/test_sliced_file_together.py`): a fetch cut off after four bytes is fetched again
from the start and the delivery job goes on to the print, started once; a sliced file gone
from the store at the fetch fails the delivery job unstarted with `delivery.download_failed`
and nothing reaches the printer. The front server's own checks (the two hours, `410`, a send
storing the file afresh) are the front server's tests.

### What the wizard needs

Implements the four needs under
[Records in a store the front server supplies](README.md#records-in-a-store-the-front-server-supplies),
[Stop following](README.md#stop-following),
[`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status),
[`POST /api/printer/deliveries/<delivery>/stop-following`](../contracts/wizard-front-server.md#post-apiprinterdeliveriesdeliverystop-following--stop-following)
and [`GET /api/printer/mine`](../contracts/wizard-front-server.md#get-apiprintermine).

**The printer's status.** `printer(asker)` answers `{"printer": <the printer object>}`,
whose fields, their presence and the order of the rules that decide `state` are
[the contract's](../contracts/wizard-front-server.md#the-printer-object), with an example
file for each kind of answer (`_printer_object` in `service.py`). What the relay reads each
from:

- `state`, rules 1 to 4, from the printer connector record (`code_hash`, `token_collected_at`),
  the relay's memory of the connector's last sync and `started_at`; rule 5, from the group's
  delivery job that has not ended, by its stage, the contract's table following the
  wizard's track ([After Send](../wizard/README.md#after-send)); rules 6 to 10, from the
  connector's last snapshot: `unreachable` is `unreachable`; `unrecognised`, or a main state
  this relay does not know, is `not_understood`; `running` and `paused` are a print going on
  (`paused` is `waiting_for_person`, `running` is `preparing` until `Seen.printing_begun`
  holds for the print and `printing` after); `error`, `idle` and `finished` are `free`
  (`FREE_STATES`), whatever the last print did: rule 9 (`failed`) is retired. A delivery job
  that ends `stopped_following` or `given_up` leaves the state to the connector's next
  snapshot.
- `last_ending` from the printer record's `last_ending`, in every state but
  `no_printer`, and `printer_notice` from the relay's memory, with `state` `free` only
  ([The last print's ending and the printer notice](#the-last-prints-ending-and-the-printer-notice)).
- `name` and `pairing` from the record; `silent_for_s` and `silent_at_least` as
  [How long a printer has been silent](#how-long-a-printer-has-been-silent) says; `connector`
  `{code_of, build_time, outdated}`, the first two from the connector's `User-Agent`.
- `current` from the group's delivery job that has not ended (its record, and its latest
  report's figures, which are `null` after a restart until the connector's next sync), or, for a
  print started at the printer's own screen, from the snapshot, which has no sender, no
  description and no delivery job; `you` true when the record's sender's user key is the
  asker's; `delivery` and `sent_at` from the record, `delivery` to every user of the group;
  `printer_stages_seen`, `printer_fault` and `at_the_printer` from the report (for a print
  started at the printer, from the relay's reading and its marks in memory); `stale` and
  `stale_age_s` from the report: past 40 seconds of silence, and at once for a printer
  unreachable or a print the printer's reports stop showing, aged from the last report that
  showed it.
- `last_print` from the group's latest record with `ended_at` among those sent under the
  pairing that holds now (`sent_at` at or after the printer connector record's `paired_at`), kept
  a day after it ended (`record_keep_s`, after which `tick` removes the record); a print sent
  under an earlier pairing is never named, and with no printer paired `last_print` is
  `null`: `ended` is the record's (`stopped` for a record `cancelled` with `stopped_by`),
  `stopped_by`, `error` and `printer_fault` as [How a print ended](#how-a-print-ended)
  says, `delivery` the id for every user of the group, `layer` and `total_layers` the final
  report's last figures. The wizard
  shows it for 12 hours or until another plate is sent, which the day covers.

Users of one group see each other's names and plate descriptions; that is intended, and
nobody outside the group sees either.

**The user's own work.** `mine(asker)` answers the signed-in user's delivery job in the
current group that has not ended, and their latest ended one sent under the pairing that
holds now, kept a day after it ended (`null` with no printer paired), each as the contract's delivery job object, found by the sender's user key in the delivery
job's record, never by display name; `mine` stays the user's own. A delivery job's own
calls answer any user of its group, and raise `UnknownDelivery` for another group's, the
same as for a delivery job not known.

**Stop following, from any user of the group.** The relay accepts Stop following from any
user of the delivery job's group, for a delivery job past the start gate whose report is
stale; for a user of another group `stop_following` raises `UnknownDelivery`, which the
front server answers `404` `front.delivery_unknown`. The delivery job ends
`failed` with `delivery.outcome_unknown`, recorded `stopped_following`; the refusals are
`delivery.still_reporting`, `delivery.start_not_shown_yet`, `delivery.not_started` and
`delivery.already_finished`. It does not lift the connector's hold on the printer: within 30 s
(`HOLD_CHECK_SECONDS`) the connector learns that the relay has let go and takes the next
delivery job, which waits, cancellable, until the evidence settles the earlier start. The
relay ends a delivery job past the gate in the same way by itself after a day of unbroken
staleness (`OUTCOME_UNKNOWN_AFTER_SECONDS`), recorded `given_up`; a fresh report within the
day starts the day again. So when the sender is away, a stale print holds the printer for
the whole group until the connector reports again or the day has passed.

**Built meanwhile:** [Who writes the one-line description of a plate](README.md#what-the-wizards-guide-asks-of-printer-delivery):
the front server, from the plate configuration, handed to the relay in the send's
`SlicedFile.description`; the relay keeps it in the record and never takes one from a page.
**Built meanwhile:** [A print that is no longer followed](README.md#what-the-wizards-guide-asks-of-printer-delivery):
the ending reported apart from a failure at the printer, as `last_print.ended`
`stopped_following` (by a user of the group) or `given_up` (after a day), with
`delivery.outcome_unknown` as its error, and `state` following the connector's snapshot.

*Tests* (`relay/tests/test_relay_service.py` and `test_relay_wizard_needs.py`, and the
engine's in `test_relay_deliveries.py`): the status of a busy printer names the sender and
the description, and `you` is true for the sender only, even when two users share a display
name; each stage of a delivery job reads the `state` of the mapping above; a print started
at the printer's screen reads `from_penguinslicer` false with no sender, no description and
no `delivery`; `delivery` appears for every user of the group; a stale print reads
`stale` with its age; `last_print` carries `ended_at`, `ended` and, for a failed one,
`error`, `layer` and `total_layers`, and is there for a day after it ended and gone a second
after (fake clock), and is never one sent under an earlier pairing, in the printer object or
in `mine` (`test_a_last_print_belongs_to_the_pairing_it_was_sent_under`); a user asking `mine` gets their own live delivery job and last print and
never another user's, found by user key and never by display name; Stop following from any
user of the group of a stale print past the gate ends it with `delivery.outcome_unknown` and
`last_print.ended` `stopped_following`, and a day of staleness ends one with `given_up`,
the state then following the snapshot (`free` after an idle one); a
printer unreachable reads `unreachable` and one in an unknown main state `not_understood`;
a delivery job of another group raises `UnknownDelivery` exactly as one not known, and
another user of the group reads, follows, cancels and stops following it
(`test_any_user_of_the_group_reads_follows_cancels_and_stops_following_a_delivery_job`,
`test_another_groups_delivery_job_is_unknown_as_one_not_known`,
`test_mine_is_still_the_users_own`); before the gate it is `delivery.not_started`, while the printer
reports the print `delivery.still_reporting`, and while it answers without having shown it
`delivery.start_not_shown_yet`; after Stop following the next send waits, cancellable,
until the earlier start settles (`tests/test_start_decided.py`); a day of unbroken
staleness ends the delivery job by itself, and a fresh report within the day starts the
day again.

### How long a printer has been silent

Implements [How long a printer has been silent](README.md#how-long-a-printer-has-been-silent)
and `silent_for_s` and `silent_at_least` of
[`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status).
The printer details say "The printer connector has been offline for 7 minutes." When a connector this process has
heard sync goes offline (no sync within 2 minutes), the relay's round (`tick`,
`_note_silences`) writes the time of the connector's last sync to the group's paired-printer
record as `silent_since`, one write at that moment and not one a minute, with a
`connector_offline` line (`group`, `connector`, `silent_since`); a record that already holds that
time is left alone, however long the connector stays off. The line is written only by the
process whose write stored the time: during a deploy, a process that finds the time
already written by the other one, on its conditional write's retry, writes neither the
record nor the line. `GET /api/printer` answers
`silent_for_s`, the seconds since that sync as the front server reckons it at the answer,
so the wizard can say how long a printer has been silent even after a restart of the front
server, whose memory alone would lose it. A connector that goes silent just before a restart of
the front server has no time written, since the relay's memory of its last sync is lost:
after a restart, a paired connector not heard from within two minutes, for which the record
holds no time, is shown as silent "for at least" the time since the front server started:
`silent_at_least` true, and `silent_for_s` the seconds since the front server started.
Nothing is written for it. A recorded time that survives a restart is used as it is, with
`silent_at_least` false. A store that refuses the write leaves the printer `offline` (its
memory still has the last sync), writes `record_write_failed` with `what` `silent_since`,
and is tried again at the next round. **Built meanwhile:**
[Clearing the recorded time of silence](README.md#clearing-the-recorded-time-of-silence):
the guide's recommendation; the connector's next sync clears `silent_since` to `null`
(`clear_silence`, before the sync is answered and whatever the clearing's outcome), and a
clearing write that the store refuses is written in the log and tried again at each
following sync until it succeeds, the record in memory still holding the time. A second
outage writes its own time.

*Tests* (`relay/tests/test_relay_rhythms.py`): a connector that goes offline writes the time
of its last sync once, with its line, and stays at one write over an hour of rounds (fake
clock), nothing written while it is still online at two minutes; after a restart of the
front server `silent_for_s` is counted from the same time, with `silent_at_least` false,
and nothing more is written; a connector silent from just before a restart is shown, two
and a half minutes after the restart, as silent for at least the time since the restart,
with `silent_at_least` true and nothing written; a store that fails the write leaves the
printer `offline` and the failure in the log, and the next round writes it; the connector's
next sync puts the printer back online and clears the recorded time, once; a clearing
write that fails in a fake store is tried again at the next sync; a second outage writes its
own time; a time another process wrote first is left alone, with no `connector_offline` line;
the relay's own thread (`start()`) writes it with no call made.

## Keys, limits, stopping and the log in phase 5

Built in phase 5, items 11 to 14 of [By phase](#by-phase). Their relay's half was begun
with the contract's `Relay` ([What the contract's Relay leaves to the later items](#what-the-contracts-relay-leaves-to-the-later-items));
this section is the whole of the four, on both halves, with the tests that hold each.

| Module | What it holds |
|---|---|
| `relay/penguin_delivery_relay/service.py` | `Relay.read_token_and_key`, `key_used` (the new token, `previous_key_used`, `token_key_moved`), `previous_key_connectors`; `_refused` and `_limited` (the lines of every refusal); `trace_text` |
| `relay/penguin_delivery_relay/connector_app.py` | The gate of every route with a token (limit, HTTPS, token, record), the offer's two limits in their order, the sync answer's `token`, the `code_of` and `build_time` of every line |
| `connector/penguin_delivery_connector/relay_client.py` | `RelayUnreachable`, the `token` of `sync_answer` |
| `connector/penguin_delivery_connector/run_loop.py` | `RunLoop._take_new_token`; `_download`'s wait for a relay that does not answer |
| `tests/secret_guard.py`, `conftest.py` | The guard that finds a secret in any line of any test (`no_secret_in_a_line`) |

### Replacing the relay's secret key

Implements [Replacing the relay's secret key](README.md#replacing-the-relays-secret-key)
and "Replacing a secret" under [Security](../docs/architecture.md#security) in the
architecture. The relay accepts a token signed with either of its two secret keys,
`SecretKeys(current, previous)`, the current one tried first (`read_token_and_key`, which
names the key that verified it). Each printer connector record notes, in `token_key`, the
first sixteen hexadecimal digits of the SHA-256 (`records.key_fingerprint`) of the key
that signed the token its connector is known to use: the key of the token collected at
pairing, moved to the current key when the connector first uses a token under it (below), as
[the contract](../contracts/relay-caller.md) defines the field: the key of the token the
connector is known to use.

- **A token under the previous key** passes the gate of every route with a token, as one
  under the current key does, and each use writes one line `previous_key_used`
  (`connector`, `group`, `route`). The sync's answer carries, beside `job`, `holds` and
  `stopping`, a `token`: a new token for the same connector and group, signed with the current
  key. Only the sync hands it out, since every connector syncs; the ack, the start gate and
  the ping answer as before. A connector of an earlier version ignores the field and goes on
  with its old token until the previous key is removed.
- **The connector saves it first** (`RunLoop._take_new_token`): the new token is written to
  its settings file by `save_token`, then used for every later request, with one line on
  its screen, "PenguinSlicer's secret key was replaced: saved the new token it gave this
  connector". A token it cannot save (an `OSError`, or a `ValueError` from a settings file
  that no longer parses, which `save_token` reads back) is not used: the connector goes on with the
  old one, which the relay still accepts, says so, and is handed the token again at its
  next sync; so it never runs on a token its next start would not read. Decided under the
  loop's lock: the loop's sync and a held sync may both carry it, and a token the user
  replaced meanwhile by pairing again is kept.
- **The record moves when the connector uses the new token.** A request whose token verifies
  under the current key, from a connector whose record shows another `token_key`, writes the
  current key's fingerprint there, with one line `token_key_moved` (`connector`, `group`,
  `was`, `token_key`). The move waits for that request, not for the issue, because the
  record is what says whether the previous key may be removed early: a connector that was
  handed a token and lost it still shows the previous key. A store that refuses the write
  is a `record_write_failed` line with `what` `token_key`; the request is answered as
  usual, and the next one tries again. A token collected by pairing is always issued under
  the current key, and its record shows it from the collection.
- **The connectors still to be given a new token** are `previous_key_connectors()`: each record
  whose `token_key` is the previous key's, `{"group", "connector", "name"}` (the printer
  connector's name), read from every printer connector record at each call. It is the call the contract names for the
  front server's command that lists them, `python -m penguin_front previous-key-connectors`
  ([the front server's details](../front/README-details.md#running-the-relay-from-phase-5)).
- **A token under a removed key** is `401 {"error": "repair"}`, on which a connector of phase
  5, whose pairing code was used once, blanks its token, makes a new code and says on its
  screen: "PenguinSlicer no longer accepts this printer connector's pairing. Unpair the
  printer in PenguinSlicer, then type the new pairing code there:", with the code.

**The procedure.** A planned replacement, which interrupts no connector that syncs within a
week:

1. Make a new key: 64 hexadecimal digits from a source of randomness
   (`python -c "import secrets; print(secrets.token_hex(32))"`).
2. In the front server's settings, set `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` to the value of
   `PENGUIN_RELAY_SECRET_KEY`, then `PENGUIN_RELAY_SECRET_KEY` to the new key. The front
   server restarts, as at any deploy.
3. Each connector's next sync is handed its new token; its next request moves its record. The
   connectors still to be given a new token are those `previous_key_connectors()` lists, which
   `python -m penguin_front previous-key-connectors`, run with the front server's settings,
   prints; the `previous_key_used` lines of the log say the same from the other side.
4. A week after step 2, or as soon as the command lists none if that is sooner, remove
   `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`. A connector still on the previous
   key then (switched off for the whole week) must be paired again.

An emergency replacement, when a key has leaked: make a new key, set it as
`PENGUIN_RELAY_SECRET_KEY` and remove `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` (the leaked key
is not kept). Every token is then refused (`401`), every connector shows a new pairing code
and keeps its printers, and an administrator of each Onshape group types the code under Add
a printer connector; the pairing again keeps the printers ([Pairing again](#pairing-again)).

*Tests* (`relay/tests/test_relay_keys.py`, `connector/tests/test_connector_keys.py`,
`tests/test_keys_together.py`): the record shows the key its token was issued under; a
token under the previous key is accepted and answered with a new one that verifies under
the current key alone, the record still showing the previous key until the connector uses it,
then moved with its line, and `previous_key_connectors` empty; a token under the current key
is answered with none and writes no line; each use of the previous key writes a line,
syncs and a ping alike; the previous key is accepted on the ack, the start gate and the
ping, which hand out no token; a token under a removed key is `repair`; an emergency
replacement refuses every token; `previous_key_connectors` lists exactly the connectors not yet
renewed; a renewed token verifies across a restart of the front server; a store that fails
the move answers the sync and the next sync moves it; an unpairing meanwhile is refused and
writes nothing; a connector paired after the replacement collects a token under the current
key; no line holds either key or either token; the relay hands the new token back over the
connection the sync came by, HTTPS or plain HTTP; a record that names another connector by the time the move is written is not
moved. In the connector: the new token is saved and used from then on, saved once; one
that cannot be saved is not used and is taken at the next sync; a settings file that no
longer parses leaves the old token in use; a token the user replaced by pairing again
between the sync's send and its answer is kept; a token that is not a
string is ignored; the client hands the answer's token on without switching. Together,
with the connector started from its files: a planned replacement renews the token in the
settings file, moves the record, and after the previous key is removed the connector still
syncs and a send is printed, with no pairing again; a connector restarted after the renewal
starts with the new token; two replacements in a row leave a connector that synced between
them paired; after an emergency replacement the connector says it must be paired again, and
unpairing and typing its new code pairs it under the new key; a connector that lists no
abilities (`tests/no_abilities_connector.NoAbilitiesSession`) keeps its old token, stays
listed by `previous_key_connectors`, and is given the new token once it is started again with
its abilities.

### Limits on the rate of requests

Implements [Limits on the rate of requests](README.md#limits-on-the-rate-of-requests).
Every limit is counted on the relay's `RateLimiter`, a fixed window of a minute per key
opened at the key's first request, on the caller's clock; a restart forgets every count.
Each figure is a field of `RelaySettings`, so that a ruling changes a value and not the
code. The page's are fixed by
[the contract](../contracts/wizard-front-server.md#rules-for-every-printer-request); the
relay counts them for the asker's user key, and the front server counts none of them:

| Counted for | Requests | Each minute | `RelaySettings` |
|---|---|---|---|
| A user | `printer` and `mine` together (`GET /api/printer`, `GET /api/printer/mine`), and a `send` that is a repeat of a live send | 120 | `status_per_minute` |
| A user | `delivery` (`GET /api/printer/deliveries/<delivery>`), apart from the status requests, since a page that cannot have a stream asks every two seconds | 120 | `progress_per_minute` |
| A user | `send` that is not a repeat, `cancel`, `stop_following`, `stop_print`, `connection_change`, a pairing with a right code, and each rename, removal, addition and change of a printer's form together, whether answered or refused | 10 | `changes_per_minute` |
| A user | `pair_connector` answered with a wrong code (counted only on a wrong answer, and looked at before each `pair_connector`) | 10 | `wrong_codes_per_minute` |
| A connector, by the connector id in its token | syncs (`/printer/connector/sync`) | 120 | `syncs_per_minute` |
| A connector, by the connector id in its token | every other connector route with a token (ack, start, ping) | 60 | `connector_requests_per_minute` |
| An address, for a token that does not verify | the same two counts, keyed by the request's `REMOTE_ADDR` | 120 and 60 | the same |
| The whole relay | offers of a pairing code | 60 | `offers_per_minute` |
| An address | offers of a pairing code | 10, which leaves room for five unpaired connectors behind one school's address | `offers_per_address_per_minute` |
| An address | fetches of a sliced file | 30 | `downloads_per_address_per_minute` |

The address is the caller's `REMOTE_ADDR` ([the contract](../contracts/relay-caller.md#the-connectors-requests)),
and the relay applies no proxy rule of its own. **An offer is counted for its address
first,** and only an offer its address allows is counted toward the whole relay's sixty;
an offer the whole relay refuses is given back to its address. So one stranger offering
without pause from one address is refused after ten a minute and uses up nothing of the
other addresses' offers; only six addresses at their ten each fill the relay. Connector
telemetry's limits are its own ([Connector telemetry](#connector-telemetry)).

**Built meanwhile:** those figures, the guide's recommendations
([The rate limits](README.md#the-rate-limits)); and the progress
requests counted apart from the status requests, the guide's recommendation under
[Progress streams through Cloudflare and Railway](README.md#progress-streams-through-cloudflare-and-railway).

*Error report:* `429` `delivery.rate_limited` on every request of the page's that the
contract limits, with `Retry-After` in whole seconds from 1 to 60, its `remedy` "Wait N
seconds, then try again." up to 30 and "Wait a minute, then try again." from 31, and its
message naming what was limited: "Too many questions about the printer.", "Too many questions
about your print.", "Too many wrong codes." or "Too many sends and other changes to the
printer.". A connector's route answers `429` `{"error": "Too Many Requests: N per 1 minute"}`
with `Retry-After`, with a `connector_request` line whose `code` is `rate_limited`.

*Tests* (`relay/tests/test_relay_limits.py`, and those of
[The front server's requests](#the-front-servers-requests)): for the status, progress and
changes counts, two users of one group each have their own allowance, the refusal names
what was limited and the wait, and the limit lifts when the minute has passed and only
then; sends, cancels, stop-followings and unpairings share one allowance, a refused one
counted; wrong codes past a user's limit are refused for that user only, and lift; a wait
of up to half a minute is named in seconds; two connectors each have their own allowance of
syncs and of other requests, each lifting after its minute; a connector's syncs and its other
requests are counted apart; a token that does not verify is counted for its address, not a
connector's; one address past its offers does not use up the whole relay's; the whole relay
stops at sixty offers a minute and lifts after it; an address past its ten is refused
while another passes; an offer the whole relay refuses is given back to its address, which
has its ten once the relay's minute lifts; the figures are the guide's.

### Stopping

Implements "A deploy" under
[When the connector, the relay or the printer goes away](README.md#when-the-connector-the-relay-or-the-printer-goes-away),
the plan's standing requirement "Deploys", and [Restarts and deploys](../front/README.md#restarts-and-deploys)
in the front server's guide. The front server, asked to stop, takes no new requests and
lets the uploads and downloads in progress finish
([Restarts and deploys](../front/README.md#restarts-and-deploys)); that half is the front
server's, and is not exercised by printer delivery's tests. The caller calls `stop()` when
it is asked to stop
([the contract](../contracts/relay-caller.md#start-restart-and-stop)): every held sync is
answered at once with no delivery job and `stopping` true, every subscription's listener is
called with `None`, the relay's thread ends, and from then on no sync is held and every
sync's answer says `stopping`. The connector then waits up to ten seconds at random before
its next sync ([How often a connector talks to the relay](#how-often-a-connector-talks-to-the-relay)),
and a page reopens its stream on the front server that replaces it. Everything a delivery
job needs after the restart is in its record, written before the request that brought it
was answered ([The records of delivery jobs](#the-records-of-delivery-jobs)): so a stop at
any moment leaves the print going on, never started twice, and the delivery job followed
to its end.

**The connector waits for a relay that does not answer.** Every request of the connector's is
tried again after the waits of [Retrying](#retrying) (1 s growing to 60 s, each spread by up
to a tenth either way at random) when the
relay does not answer: the sync for ever, a queued acknowledgement until it is answered,
the start gate for up to ten minutes (`GATE_WAIT_SECONDS`), and the fetch of the sliced
file for the same ten minutes. A fetch that met no answer from the relay itself
(`RelayUnreachable`: no connection, a timeout before an answer, a `5xx` from the relay or a
proxy in front of it) counts as none of its three attempts; only a fetch the relay
answered (a `404`, a body cut off mid-way, the wrong bytes) counts, so that a deploy in the
middle of a fetch never fails the delivery job.

**An installed connector keeps working.** A change to the relay may add to what it sends a
connector and never remove or change what an installed connector relies on: the sync's answer
gained `holds`, `stopping` and `token`, each read by a connector of phase 5 only when present
and ignored by a connector of an earlier version. Each new thing since has its name among the
abilities ([the contract](../contracts/connector-relay.md#every-request)), and each side
uses it only once the other has listed it, so a connector left running across a deploy keeps
working with the abilities it has. In `tests/test_abilities_together.py`
and `tests/test_keys_together.py` a connector whose requests go through
`tests/no_abilities_connector.NoAbilitiesSession`, which takes the header
`X-PenguinSlicer-Abilities` off each request and each answer, stands for one started before
the relay's deploy. Its main loop is this
version's, since what the rule asks of the relay is that a connector keeps working with the
abilities it has.

**Connector code ids and abilities.** The connector has no version number. The relay reads
the connector's code id and build time from the `User-Agent` of each connector request
(`service.code_from_agent`: `penguinslicer-connector/<code id> (built <build time>)`, the
code id exactly twelve lowercase hexadecimal digits, the build time exactly
`YYYY-MM-DDTHH:MM:SSZ` and a real moment, the whole header of that form and nothing more;
anything else, `penguinslicer-connector/1.1.0` from a connector of before code ids and
`penguinslicer-connector/unpacked` from one run from a checkout among them, is neither
known, and a build time that names no real moment is not known while the code id is kept),
keeps them in memory for each connector, writes them as `code_of` and `build_time` on every
`connector_request` line (left out when not known) and on every telemetry line (`null` when
not known), and answers them in the printer object's `connector`
`{"code_of", "build_time", "outdated"}`. They decide nothing: no connector is refused for
them, and `outdated` is true while the relay lists an ability the connector did not list in
its last request heard (`abilities.RELAYS` against `_Heard`'s `abilities`). Self-updating is
left to the design of the single executable.

*Tests* (`tests/test_deploys_together.py`, `tests/test_abilities_together.py`,
`tests/test_keys_together.py`, `relay/tests/test_relay_code_id.py`,
`relay/tests/test_relay_abilities.py`, `connector/tests/test_connector_code_id.py`,
`connector/tests/test_connector_abilities.py`, `connector/tests/test_connector_job_flow.py`,
and those
of the held wait in `relay/tests/test_relay_rhythms.py` and `tests/test_rhythms_together.py`):
with the connector's process, the stand-in printer and the contract's
`Relay`, a delivery job with no deploy is whole; then the front server is stopped and a new
one started on the same store before each request the connector makes from the send to the
print's end (26 moments, a printer off for 8 s when the job arrives, a fetch and an
upload of three seconds each, falling in `waiting_for_connector`, `waiting_for_printer`,
`downloading`, `uploading`, `starting` and `printing`), and again with the stopping
process answering that one request before the new one takes over: each time the print is
started once and runs to its end, the record ends `done` with its moments, no record of the
group is left unended, the connector keeps its token, the page told `None` follows the
delivery job again to `done` with `sliced_file_kept`, its sequences rising within each
stream, and the printer takes the next send; two deploys in one delivery job; a
replacement that answers nothing for 90 s, at four moments, waited for; a deploy while the
connector's computer is off during the print, the connector following it to its end once back.
On the connector: a relay that does not answer the fetch is waited for and counts no attempt;
a `5xx` on the fetch or a sync is `RelayUnreachable` (`test_connector_relay_client.py`); one
unreachable for ten minutes fails the fetch with `delivery.download_failed` at the 14th
fetch, before ten minutes and one capped wait; an answered fetch between two outages
starts the ten minutes again. Code ids and abilities: every connector line carries the code
id and build time its `User-Agent` names; a `User-Agent` not of the exact form (upper case,
eleven or thirteen digits, digits other than ASCII, a space or text more, an unclosed
parenthesis, a line break, 100,000 characters, a connector of before code ids) names
neither, and a build time of no real moment is not known while the code id is kept; a
connector of before code ids is refused nothing; the printer object names the code id and
build time, and `outdated` follows the abilities alone; the connector's `User-Agent` names its
code id and build time, `code_words` says them in the computer's own time zone, its client
knows no refusal for its code, and any `403` but `unpaired` is a plain failure it backs off
from. The abilities of each side
are tested in its own suite ([Running the connector](#running-the-connector) and the relay's
`test_relay_abilities.py`). Together (`tests/test_abilities_together.py`): a connector of
now and the relay each hear the other's list on every request and answer, the code id and
build time its `User-Agent` names reach the printer object, and the connector is not out of
date; a connector that lists none pairs, prints to `done`, sends the
header on no request while every answer lists the relay's, is held to no ability by the
relay, is called out of date, and uses nothing the relay lists;
started again with its abilities, it is no longer out of date at its next request. Through
the front server (`front/tests/test_connector_routes.py`): the header passes both ways
unchanged, names neither half knows included, and with the real relay behind the front
server the connector's list reaches the relay and the relay's reaches the connector, on a
refusal too.

### The log

Implements [The log, and connector telemetry](README.md#the-log-and-connector-telemetry) and
[Reading what happened](../docs/architecture.md#reading-what-happened). The relay keeps no
log of its own: it opens no file and writes nothing to its output or to Python's `logging`.
It hands each line to the caller's `log(component, event, fields)`, which adds the time
and writes it with every other component's lines into one file each minute in the log
bucket, kept ninety days ([the front server](../front/README.md#the-log),
[the contract](../contracts/relay-caller.md#the-log)): `component` `"relay"` for the
relay's lines (and `"connector"` for connector telemetry, [below](#connector-telemetry)), `event`
the line's name, and `fields` plain JSON (strings, numbers, booleans, lists and objects),
never `time`, `component` or `event`, and with no field whose value is `None` but where a
line says `null` on purpose (a telemetry line's `group` for an unproven report, the
`connector` of a `telemetry_day_full` line for an address or the whole relay, every field
of a `printer_ending` line the ending or the printer's report leaves empty, and the six fields
about the choice of source of a `send` line). A line carries whichever
of `group`, `user_key`, `delivery`, `connector` and `slice` it concerns, under those names.

- One line for each page's call, event the call's name, with `status`, `group` and
  `user_key`; each refusal adds `code` and the user's display name, `user_name`, and the
  delivery job when there is one, so that every error a user is shown is logged with its
  code, the user key and name, the group and the job.
- One `connector_request` line for each connector request, with `route`, `status`,
  `code_of` and `build_time` when the `User-Agent` names them, and `connector` and `group`
  once the token is read; each refusal adds its
  `code` (`rate_limited`, `outdated`, `token_invalid`, `unpaired`,
  `not_paired`, `file_unknown`, `sliced_file_gone`).
- `delivery_stage` for each change of a delivery job's state or stage, and the line that
  ends it, `delivery_ended`, with `to_printer_s` (from the send to the start command),
  `printed_s` (from the start command to the end), `ended`, `code`, `detail` (of a failed one, what
  the printer answered, its answer to the start included) and `size_bytes`
  ([its example](../contracts/examples/relay-caller/log-line-delivery-ended.json)); every
  line about a send carries the user key and the group.
- `delivery_quiet` when a delivery job's report turns stale (the page's "No news from the
  printer since …"), with `stage` and `stale_age_s`, and `delivery_heard_again` when word
  comes back, each with the group, the delivery job, the connector and the sender's user key,
  so that the change is readable from the log alone, a connector whose computer slept
  included.
- `pairing_ended` when a connector another group's record named is paired into a new group
  (`group` the first, `by_group` the new, the connector and the user key);
  `connector_in_two_groups` for two records naming one connector id; `token_reissued` for a
  token that named no pairing, replaced at the next sync; `records_unread` for a first
  round that could not read every group.
- Files on the printer: `printer_file_refused` (an acknowledgement's `printer_file` dropped,
  with `why` and never the text), `printer_file_removed` (the connector reported a named file
  removed or not on the printer), and `record_write_failed` with `what` `file removed`
  ([the relay's half](#printed-files-removed-from-the-printer-the-relays-half)).
- The filament source: each `send` line's `needs`, `sources`, `nozzle`, `preselected`,
  `print_from` and `changed` ([the line of a send](#the-line-of-a-send)), read with the front
  server's `make -C front log ARGS="--report sends"`; `send_choice_failed` when working
  those out failed; and `filament_source_not_used` (the printer drew from another source than
  the one named, with `named` and `loaded`, once a delivery job;
  [the relay's half](#what-the-plate-needs-and-the-filament-source-the-relays-half)).
- The last print's ending and the printer notice: `printer_ending` for each ending written to
  the printer record, once, and `printer_notice` when a notice comes and goes
  ([its section](#the-last-prints-ending-and-the-printer-notice)).
- An exception that escapes a connector route (`connector_request_failed`) or the relay's round
  (`tick_failed`) carries `error` and its stack trace, `trace`, cut to its last 4,000
  characters (`MAX_TRACE_CHARS`), which name frames and never values, and beside them the
  exception's fields (`exception_class`, `exception_message`, `frames`), as every line
  written from an exception does ([What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads)).
  Its `path`, like the `path` of a body too large (`too_large`, which carries `code`
  `delivery.request_too_large`), has any download address cut out (`errors.redact`).
- Every line that carries a code of the error report's carries `error_kind` beside it;
  `delivery_progress` reports a delivery job's progress while it transfers or prints; and
  `printer_messages_near_ceiling` says a connector's printer messages passed 80 percent of
  the day's bytes (the same section).
- No line holds a pairing code, a token, a download address, a secret key or the printer's
  access code; a line names a printer by its connector id and group.

The connector goes on writing its own plain lines on its own screen.

**No secret in any line of any test.** `tests/secret_guard.py`, installed by the conftest
around every test of every suite (`no_secret_in_a_line`), notes every line the contract's
`Relay` hands its caller's `log`, and every secret that passes through printer delivery in
that test: the secret keys given to `Relay` (as given and in hexadecimal), every token it
issues, every pairing code offered or typed (normalised, in its display form and in lower
case), every unguessable part of a download address, and every access code, pairing code
and token a connector's settings hold, at their creation or set afterwards. At the test's end
it fails the test when a line holds any of them whole. It notes too every line a connector's
`RunLoop` writes through its `log` (a property while the guard is installed), and fails a
test when one holds any of them but a pairing code, which the screen shows on purpose; a
secret shorter than eight
characters is not looked for, and neither is a part of one. The examples' group id holds the
digits `12345678`, so the tests that pass a connector's settings through the relay use another
access code.

*Tests* (`relay/tests/test_relay_log.py`, `tests/test_secret_guard.py`): every line of a
whole delivery with a refusal, a cancel and a failure in it is a component, an event and
plain JSON fields without the caller's own, and no field `null` but where a line says so on
purpose; the relay opens no file and writes no output or
log of its own; a send's lines carry the user key and the group; every error a user is
shown is logged with its code, the user key and name and the group, and a refusal about a
delivery job names it; an exception on a connector route and in the relay's round is logged
with its stack trace; a long stack trace keeps its last 4,000 characters, the exception
at its end; a connector's request lines name the connector, the group, the code id and the
build time;
the key lines are plain JSON; a print going on writes one line per sync and no stage line;
the line that ends a delivery job carries its figures (in `test_relay_service.py`). The
guard sees every line of a whole delivery, and finds a token, a pairing code in each of
its forms, a code typed wrong, a download address, a secret key raw and in hexadecimal and
an access code, and an access code or a token set in a connector's settings after their
creation, each planted on purpose, and nothing in a line without one.

### What the front server's Sentry sender reads

Built Wed 2026-12-16, unit R of [the Sentry plan](../docs/plans/2026-12-16-sentry-plan.md);
the shapes are [the contract's](../contracts/relay-caller.md#what-the-front-servers-sentry-sender-reads),
and the kinds and attributes Sentry gets are [Sentry's kinds and attributes](../contracts/sentry-events.md).
The front server sends the relay's failures, its delivery jobs and its warnings to Sentry,
from the lines the relay hands its `log`, with no table of the relay's typed in the front
server. **The relay itself loads no Sentry library** (`sentry_sdk` is imported only by the
front server's `sentry.py` and the slice service's) and talks to no outside service; **the
connector sends nothing to Sentry** and loads no Sentry library either, which the front
server's `tests/test_sentry_imports.py` holds by reading `delivery/connector/`. The relay
adds, to its lines and its object:

- **`error_kind`** beside every code of the error report's on a line (the relay's lines name
  it `code`): `errors.kind_of(code)` gives `service` for a `delivery.*` code whose sentence
  is the service's words (`delivery.request_too_large`, now on the `too_large` line too) and
  `user` for every other `delivery.*` code; a line whose `code` is not the error report's (a
  connector request's refusal word such as `rate_limited`) carries none. `Relay.log` and
  `Relay.log_fields` add it (`_for_sentry`), so no writer of a line can forget it. The front
  server's own `error` line of a report the relay answered, which never passes the relay's
  `log`, is routed by the same table: the front server asks `kind_of` rather than keep one
  of its own.
- **The exception's fields** on every line of `errors.EXCEPTION_EVENTS` (`tick_failed`,
  `connector_request_failed`, `send_choice_failed`, `record_write_failed`,
  `records_unread`, `record_unreadable`, `record_remove_failed`; a later line written from an
  exception joins the set) written while its exception is handled (each is written in its
  `except`, read with `sys.exc_info`), beside its `error` and `trace` text:
  `exception_class`, `exception_message` (cut of any download token or bearer credential by
  `errors.redact`) and `frames`, oldest first, each `{"file", "line", "function"}`, at most
  the innermost `errors.FRAMES_KEPT` (50), the file named from its package's folder on
  (`penguin_delivery_relay/service.py`), never by the machine's path
  (`errors.exception_fields`). Such a line written with no exception in hand, and a line of
  another event written inside an `except`, carries none. The front server never parses
  `trace`.
- **`delivery_progress`**, `{delivery, connector, group, user_key, slice, stage_class, bytes,
  share, layer, percent, restored}`, written from the relay's round (`_progress_lines`, from
  `PrinterRelay.progress_due` and `Delivery.progress_due`): every
  `RelaySettings.delivery_transfer_progress_s` (60 s) while the sliced file is fetched or
  uploaded (the stages `downloading` and `uploading`), with `bytes` (`bytes_sent`) and
  `share` (the stage's fraction, 0 to 1); every `delivery_print_progress_s` (600 s) while the
  print is followed (`preparing`, `printing`, `waiting_for_person`), with `stage_class` (the
  class of the printer's stage, else the delivery job's stage), `layer` and `percent`; and at
  the first round after a delivery job is taken up from its record at a restart, one line
  with `restored` true. A phase's interval counts from the round that first saw it, so a
  transfer shorter than 60 s writes none, and a field that does not apply is `null`. None is
  written for a delivery job that waits or has ended, or by a relay stood down. The
  progress state is in memory only.
- **`printer_messages_near_ceiling`**, `{connector, group, bytes_today, limit, share}`, and
  `printer` when it counts an added printer's messages: once a UTC day for a key whose
  printer messages pass 80 percent (`telemetry.NEAR_CEILING_SHARE`) of the day's bytes
  (`telemetry_printer_message_day_bytes`, 1,073,741,824), counted in the relay's memory beside
  that ceiling, per printer ([Printer messages](#printer-messages)).
- **`values_in_hand()`**, a frozen set of the texts the relay holds at that moment that are
  serial numbers, addresses or access codes: only what passes through memory, nothing from
  the store, which holds none: the values of the connection changes and the additions held
  for their connectors; while a connection change's or an addition's call passes, refused or
  not, the values the user typed (`Relay.hold_values`); and the three values of a printer
  while they pass (`printer_values.values_in_hand`, [The three values](#the-three-values)). A text shorter than four characters (`relay.MIN_VALUE_CHARS`) and the word
  `public` are left out. It reads memory only and never raises: a fault part way gives what
  was gathered before it. The front server's Sentry gate reads it at each event and replaces
  each value in every string it sends. A record read from the store after a restart is in
  hand once its group is read, not before.
- **`last_tick_at`**, an attribute of the relay object: the clock's moment (`clock.now()`)
  at which the relay's last round finished without an exception, `None` before the first;
  a round that raises leaves it where it was, and a round of a relay stood down counts as
  finished.

**What the front server makes of them** (its routing, [the front server's details](../front/README-details.md#the-log)):
each line of `EXCEPTION_EVENTS` and `connector_in_two_groups` is a Sentry error under the
repeating rule, titled `Relay work failed: <event> (relay)`, its exception's fields and every
text after the gate's replacement with the relay's values in hand; a
`printer_report_unread` is one error for each model and field, within the connector's limit
of 5 errors a day; the delivery job's start line comes from the relay's `send` line (`202`,
not a repeat), its progress lines from `delivery_stage`, `delivery_restored` and
`delivery_progress`, and its finish line from `delivery_ended` with `to_printer_s`,
`printed_s`, `size_bytes`, `ended` and its `code` as `error_code`; the `delivery` line (a
page asking a delivery job's progress) sends nothing; `delivery_quiet`, `connector_offline`
and `printer_outage` are quiet `printer_event` lines; and `printer_messages_near_ceiling` is
the early warning `printer-messages-high`, once while it stands. Its failure check judges the
relay's rounds late when `last_tick_at` is more than 60 s old, and never failing: a round
that keeps failing finishes none and so turns late after 60 s, and each failed round is
already its own Sentry error (`tick_failed`). Judging it failing too needs the relay to say
whether its last round failed, a stated limit recorded in
[the plan's backlog](../docs/plans/penguin-slicer-plan.md#known-future-work).

**`RelaySettings`** gains `delivery_transfer_progress_s` (60.0) and
`delivery_print_progress_s` (600.0), which the tests set to move a fake clock past.

*Tests* (`make -C delivery test`): `relay/tests/test_relay_log.py`
(`test_every_relay_line_with_a_delivery_code_carries_its_kind`,
`test_the_kind_of_every_code_is_the_error_reports`,
`test_the_exception_lines_are_the_contracts`, and a test for each line of
`EXCEPTION_EVENTS` written from a planted exception, one written with no exception, and
another event's line inside an `except`); `relay/tests/test_relay_delivery_progress.py` (on a
moved clock: a line every 60 s while uploading with its bytes and share, every 600 s while
printing with its stage class, layer and percent, none for a delivery job that waits or has
ended, one marked `restored` after a restart then every 600 s, the two intervals as
settings, none from a relay stood down); `relay/tests/test_relay_telemetry.py` (the near
ceiling's line once a day); `relay/tests/test_relay_values_in_hand.py` (a paired printer and
its last sync, every address a kept snapshot names, a record read after a restart, a sync
being answered held and let go, a connection change's values until collected and while its
call passes, nothing once unpaired, short values and the word left out, never raising); and
`relay/tests/test_relay_ticks.py` (none before the first tick, each finished tick moves it,
a tick that raises leaves it, a stood-down round counts, the relay's own thread). In the
front server's suite, the join tests J1 (`front/tests/test_sentry_planted_relay.py`: the
planted-values test on every relay path, with the real relay's `values_in_hand()` and its
exception fields) and J5 (`front/tests/test_sentry_relay_ticks.py`: the real relay's
`last_tick_at` left past its limit gives `background_work_late` for the relay's rounds).

## Connector telemetry and the words in phase 5

Items 15 and 16 of [By phase](#by-phase): connector telemetry on both halves, and the words of
printer delivery's sentences. The guide's sections are
[Connector telemetry](README.md#connector-telemetry) and
[The log, and connector telemetry](README.md#the-log-and-connector-telemetry).

### Connector telemetry

The connector notes **reports** about itself as things happen
(`penguin_delivery_connector/telemetry.py`) and sends them to the relay in a request of their
own; the relay (`penguin_delivery_relay/telemetry.py`) checks each against a fixed list of
events and fields, keeps only those, and hands each to the caller's `log` as one line of
component `connector`. Modelled on the wizard's reports about itself
([the page's reports](../contracts/wizard-front-server.md#the-pages-reports-about-itself)):
only named fields, cut to their lengths; a size limit; a limit on how many a minute; a report
that is refused is not sent again in a loop. The request, its fields, the answers and the
limits are fixed by
[the connector and the relay](../contracts/connector-relay.md#post-printerconnectortelemetry),
with [an example](../contracts/examples/connector-relay/telemetry-request.json); the events and
their fields, below, are printer delivery's own list, which the relay reads by its rule that an
unknown event or field is dropped. The front server only routes the request
([the connector's requests](../contracts/relay-caller.md#the-connectors-requests)) and writes the
lines.

**The request.** `RelayClient.telemetry` sends it, with the token when the connector has one it
may use, and waits ten seconds for its answer at most. The body's 32,768 bytes
(`MAX_BODY_BYTES`, both halves: the whole body of a request that carries no printer
messages, and the telemetry reports of one that does, [Printer messages](#printer-messages))
are measured by the connector as the relay client sends it
(JSON with its default spaces and every character outside ASCII escaped, so a message in
another language counts six bytes or twelve for each of its characters): the connector puts
in a request as many of its oldest reports as keep the whole body within that, and the rest
wait for the next request. The connector id is made at the first `pair` and kept (a connector
with none yet makes it at its first start); `platform` is `platform_facts`. Each report the
connector notes takes the next `n`, but for a `reports_dropped`, which takes the number of the
first report it counts when the relay cannot have taken it (below, under the memory of unsent
reports). So the numbers rise through a request, but a `reports_dropped` may carry a lower `n`
than reports noted before it, and an `at` later than that of the report after it.

The relay cuts each `platform` field to 64 characters, and replaces in these four any
character outside printable ASCII by `?`, so that each of them is at most as many bytes as
characters in the line; a missing one is written `unknown`. The code id and build time come
from the `User-Agent`, only in their exact forms (twelve and twenty ASCII characters).

**The answers.**

| Status | Body | The connector |
|---|---|---|
| `200` | `{"accepted_through": 17}`: every report up to that `n` of this `boot` is taken (kept, or dropped by the relay's rules) | Forgets those reports; sends the rest at the next request |
| `401` | `{"error": "repair"}`, a token that does not verify, or one that names another connector than the body's `connector` | Sends its reports from then on without that token, as unproven, at once; its sync's own rules apply to the token |
| `403` | `{"error": "unpaired"}`, with `removed` and `pairing` for a removed pairing, a token whose pairing no printer connector record holds now | A bare `403` keeps the token and waits the retry policy's wait; a `403` naming its own removed pairing, as `401` |
| `503` | `{"error": "store unavailable"}`, the store failing while the token is proven | Keeps its reports and tries again with the waits of [Retrying](#retrying), as for any answer below |
| `400` | `{"error": "…"}`, a body that is not this shape (the text names what is wrong: among them an `n` that does not rise or is past 10¹², and JSON nested deeper than the parser reads, which is "the body is not a JSON object"), or `{"error": "request too large"}` for one over 32,768 bytes (1,048,576 with a token that verifies) | Drops that request's reports, counting them in a `reports_dropped` (`why` `refused`), so that one bad report never blocks the rest; forgets no printer message |
| `429` | `{"error": "rate limited"}`, with `Retry-After` | Waits that long (at least ten seconds, at most 300) and sends again; keeps its reports |
| anything else, or no answer | | Keeps its reports and tries again with the waits of [Retrying](#retrying) (1 s growing to 60 s, each spread by up to a tenth either way at random), with no end; `EVERY_S` (10 s) is the rhythm of accepted requests and no floor under these waits |

A telemetry request is refused for no version of the connector, and is taken over plain
HTTP as over HTTPS, as every connector route is. Each answer writes one relay line
`connector_request` with `route` `telemetry`, its `status`, the connector and its group when
proven, and on a `200` `verified`, `reports`, `accepted_through`, `printer_messages` (how
many entries the request's list held; `null` for a request with no list) and
`printer_messages_through`. The `200` of an unproven request carries the connector id the
body claims beside `verified` false and `group` `null`, as its report lines do, so that an
unpaired connector's story is read by its id like any other; every other answer to an unproven
request writes no connector id.

A repeat is harmless: the relay remembers, in memory, the highest `n` it took for each key
and skips a report it took already. The key of a verified request is the token's connector and
the body's `boot`; the key of an unverified request is the request's address with the body's
`connector` and `boot`, kept apart from every verified key, so that an unverified request
claiming a real connector's id and `boot` with a high `n` changes nothing of what the relay
takes from that connector with its token. After a restart of the front server a report may be
written twice, and the reader tells the two apart by `boot` and `n`.

This memory is bounded (`Intake`). For a verified connector the relay keeps the key of its
latest `boot` only, since a connector runs one process at a time: a request of another `boot`
than the one kept replaces it. Unverified keys are kept at most 2,000
(`RelaySettings.telemetry_unverified_keys`), the one used longest ago forgotten first, and
each is forgotten an hour after its last request (`telemetry_unverified_key_s`). A forgotten
key only lets a resent unverified request be written twice, marked `verified` false like
the first; so a stranger who varies `boot` grows the memory to at most 2,000 keys (well
under a megabyte) and no further.

**What proves a report comes from a paired connector.** The connector's token: one that verifies
with either secret key, names the body's `connector`, and is named by its group's paired-printer
record. Its reports are written with `verified` true and the token's `group`. A request with
no token is taken too, since a connector that cannot pair is when telemetry is most needed: its
reports are written with `verified` false and `group` `null`, whatever connector id the body
claims, and only the events marked "before pairing" below are kept from it; the others are
taken and dropped. A request whose token fails is answered as above and its reports are not
written.

**What a report never holds.** The printer's access code, the token, a pairing code, the
contents of any file, the settings file's text, an environment variable, or a path on the
connector's computer. The connector builds every text field through one function (`clean`, and
`clean_trace` for a trace) that replaces each of the secrets it holds (the access code, its
token and any token the relay refused, the pairing code in each of its forms), wherever it
appears and in any case, by `<secret>`, the connector's home folder and the user's home by
`<home>` and its other folders (its downloads, the system's temporary folder) by
`<folder>`, the longest first, and cuts the text to its length. The relay cuts again,
removes anything that looks like a pairing code in the display form (eight of the code's
symbols in two groups of four, with a dash or a space, in any case) as `<code>`, cuts out
a download address's secret part and a bearer token as every line of the relay does, and
anything of a token's own form, bare (two runs of URL-safe base64 of at least twenty
characters joined by a dot, `TOKEN_RE`), as `<token>`. Only
the fields listed for an event are written; any other is dropped.

**Lengths.** A text field at most 300 characters; `detail` at most 1,000; `trace` at most
2,000, kept from its newest end; a number kept only when plain and finite and at most 10¹²
in size, a whole number where the field is one; one report at most 2,048 bytes as JSON
(UTF-8). The connector fits a report to that before it queues it (`fit`): it drops the
outermost frames of `trace`, then shortens `detail`, then `message`, each ending in `…`, so
that an error is never lost for its size; a report that still does not fit, which the first
set of events cannot make, is dropped and counted (`why` `too_large`). The relay does not
trust that fit, since a report without a token can come from anyone: after cutting each
text to its length it fits the report's own fields to 2,048 bytes as the log writes them
(`MAX_REPORT_BYTES`, `fit_fields`; JSON with every character outside ASCII escaped, so
never fewer bytes than the same JSON in UTF-8), in the connector's order: the outermost frames
of `trace` first, its newest frame kept, then `detail`, then `message`, then each other text
the longest first (of texts of equal length `kind` last, so that the exception's class is
the last to go), and last the newest frame itself, each cut marked by `…`. No event of the
first set has both `detail` and `message`, so which of the two goes first is never seen. A report the
connector fitted is never cut again by the relay, its wrapping (`n`, `at`, `event`, `level`)
being larger than the spaces the log's JSON adds; a text outside ASCII may be, since its
escaped form is longer than its UTF-8. A field of a fixed
set of words with a word outside it is written `other` when the set has it, and dropped
otherwise; a field of the wrong kind is dropped.

**The events, first set.** "Before pairing" marks the events a connector with no token may send.

| Event | Level | When | Fields | Before pairing |
|---|---|---|---|---|
| `connector_started` | info | The process starts (`run`) | `paired` (bool), `previous_run` (`clean`, `cut_off`, `first`), `relay_host` (the relay's host name only), `printer_model`, `fetched` (bool: whether this start's fetch of the code succeeded), `fetch_error` (the last lines of `uv`'s error when it did not, at most 400 characters, `MAX_FETCH_ERROR_CHARS`, cleaned as every text is), `code_of` (the code id, the twelve hexadecimal digits of the wheel's `CODE_OF`, kept so that a relay of before code ids, which reads none from the `User-Agent`, still shows it); the last three only when started from `connector.py` (`entry.run`), and `code_of` only from the wheel. Its text names the code as the start line does | yes |
| `connector_stopping` | info | The process stops on purpose | `why` (`keyboard`, `signal`, `unpaired`, `error`), `ran_s` | yes |
| `connector_unpaired` | warning | A request is answered that the connector's pairing was removed (once) | | yes |
| `pairing_offered` | info | The first offer of a new pairing code (never the code) | `code_valid_s` | yes |
| `printer_connecting` | info | Each attempt to connect to the printer | `attempt`, `printer_address` (the printer's address on its own network), `found_by` (`typed`, `discovered`) | yes |
| `printer_connected` | info | An attempt succeeds | `attempt`, `took_ms`, `tls_version` | yes |
| `printer_connect_failed` | warning | An attempt fails | `attempt`, `reason` (`timeout`, `refused`, `tls`, `access_code`, `no_route`, `name`, `other`), `took_ms`, `next_try_s`, `detail` | yes |
| `printer_connection_lost` | warning | A connection that was up drops | `connected_s`, `reason`, `last_document_age_s`, `detail` | yes |
| `printer_reconnected` | info | The first connection after a loss | `out_of_reach_s`, `attempts` | yes |
| `relay_unreachable` | warning | The relay answers again after one or more failed requests | `for_s`, `failures`, `last_reason` (`timeout`, `refused`, `tls`, `name`, `challenge`, `http_5xx`, `other`), `detail` | yes |
| `computer_slept` | info | The wall clock moved more than 30 s further than the connector's own clock over one wait of the loop | `slept_s` | yes |
| `connector_late` | warning | A wait of the loop took more than 5 s longer than asked; at most one in ten minutes | `asked_s`, `took_s`, `doing` | yes |
| `reports_dropped` | warning | Reports were dropped (the memory full, a refused request, a report too large) | `count`, `why` (`memory_full`, `refused`, `too_large`), `since` | yes |
| `printer_messages_dropped` | warning | Printer messages were dropped by the connector, one report for each reason ([Printer messages](#printer-messages)) | `count`, `bytes` (as the printer sent them), `reason` (`memory`, `too_large`) | yes |
| `printer_report_cut` | warning | The printer's report passed the bound of a sync and only the contract's keep list was sent; once, and again only after a report has fitted ([The printer's report](#the-printers-report)) | `bytes` (the whole report's size) | yes |
| `connection_checked` | warning | One step of the connection check, sent by `pair` and `status` without the token even when the connector is paired, so that a `status` beside a running `run` does not replace the relay's telemetry key for that connector ([The connection check](#the-connection-check)); a refused login's `reason` is `access_code`, the others' are `printer_connect_failed`'s words | `step` (`ports`, `system`, `tls`, `login`, `first_message`, `file_port`), `outcome` (`ok`, `failed`, `not_reached`), `reason` (a word), `took_ms`, `system` (`macos`, `windows`, `linux`, `other`), `command` (`pair`, `status`) | yes |
| `job_received` | info | A sync's answer hands it a delivery job | `delivery`, `size_bytes` | no |
| `fetch_done` | info | The sliced file fetched and checked | `delivery`, `took_ms`, `bytes`, `attempts` | no |
| `fetch_failed` | warning | One attempt at the fetch fails, answered or not | `delivery`, `attempt`, `reason`, `detail` | no |
| `upload_done` | info | The file uploaded and its size seen on the printer | `delivery`, `took_ms`, `bytes`, `attempts`, `tls_version`, and of that attempt `send_ms`, `close_ms`, `answer_ms`, `listing_ms` | no |
| `upload_failed` | warning | One attempt at the upload fails | `delivery`, `attempt`, `reason`, `detail`, `send_ms`, `close_ms`, `answer_ms`, `listing_ms` | no |
| `gate_answered` | info | The start gate answers, or cannot be reached (`unreachable`) | `delivery`, `outcome` (`start`, `cancelled`, `refused`, `unknown`, `unreachable`), `took_ms` | no |
| `start_sent` | info | The start command is sent | `delivery`, `after_gate_ms` | no |
| `first_status_after_start` | info | The first whole, fresh status document the printer sent after this process's start command | `delivery`, `after_ms`, `printer_state`, `shows_print` (bool), `stage_code` | no |
| `job_ended` | info | The connector's own part of the delivery job is over, at its first acknowledgement: the print started (`ok` true, sent at the start's acknowledgement, seconds after the start and long before the print ends) or the job ended unstarted. The print's own end is the relay's `delivery_ended` line, not a report of the connector's | `delivery`, `ok` (bool), `code`, `stage` | no |
| `print_stop_sent` | info | The connector acted on a print stop: its stop message sent to the printer, once ([The print stop](#the-print-stop)) | `print_stop`, `watch`, `delivery`, `published` (bool: whether the message left within the limit) | no |
| `print_stop_held` | info | A print stop the relay gave was held back by the connector's rule; once for each print stop and reason | `print_stop`, `why` (`not_known`, `no_print`, `another_watch`, `not_started_here`), `delivery` | no |
| `file_removed` | info | A file on the printer removed, found not there, or not confirmed removed: a delivery job's own file when it ends unstarted, or a file the relay named; or a name the relay named refused, not being of the connector's form ([Printed files removed from the printer](#printed-files-removed-from-the-printer-the-connectors-half)) | `delivery`, `outcome` (`removed`, `not_on_printer`, `unconfirmed`, `refused_name`), `detail` (the printer's answer); the relay adds `tries` and `earlier_tries` ("A removal tried again", below) | no |
| `note` | info | A line of the log file that no other event names ([The connector's screen and its log file](#the-connectors-screen-and-its-log-file)): each try, wait and step | `kind` (a word, the line's own name) and up to eight fields of the line's own, each a text, a number or a yes or no; a `delivery` must be a delivery job's id, anything else counted unknown | yes |
| `error` | error | An exception the connector catches, and an error it reports (a token it cannot save, a note of a start it cannot write) | `doing` (`starting`, `pairing`, `syncing`, `connecting_printer`, `fetching`, `uploading`, `starting_print`, `watching_print`, `saving_settings`, `telemetry`, `other`), `kind` (the exception's class), `message`, `where` (the innermost frame inside the connector, `module:function:line`), `trace` (the frames inside the connector and the printer library, `module:function:line`, newest last, joined by ` > `, no values), `delivery` when one is concerned | yes |

**A removal tried again:** the connector tries a file again by the retry policy while a sync names it. The
relay (`Intake._removal_said`) writes a `file_removed` line the first time an answer comes for a
delivery job and at its 10th, 100th, … try, with `tries`; another answer is written at once, with
`earlier_tries`, how often the one before it came. The counts are in memory, for the last 500
delivery jobs (`MAX_REMOVALS`), so a restart of the front server starts them again.

The table is `EVENTS` in both halves, and the fixture file `events.json` (below) holds the two
to the same list. The fetch and the upload each start with no report of their own; their
`took_ms` says how long they took, and the `fetch_failed` and `upload_failed` of each attempt
say what went wrong. An upload's four other times say where its attempt went: sending, to the
last byte handed over; ending the data connection's sending side; waiting for the printer's
answer; and the listing. A part not come to is left out, and a Prusa's upload has none.
An event not in this list, or a field not in its row, is dropped by the
relay and counted in one relay line `telemetry_unknown` (`connector`, `event`, `count`) at most
once a minute for each connector, written at the connector's next request or the relay's next
round. The `tls_version` of an upload is the version of the upload's own data connection
(`PrinterLink.upload_tls_version`): `PrinterLink.upload` wraps `ntransfercmd` on the
printer library's `ftps` object for that one upload, the call ftplib's transfer opens the
data connection through, reads the connection's `version()` there and takes the wrapper off
again; a plain connection, or an upload refused before its data connection opened, names
none, and the field is then left out. The upstream check pins that the library's
`storbinary` opens its connection through the object's `ntransfercmd`
(`test_the_upload_opens_its_data_connection_through_ntransfercmd_of_its_object`), and the
suite against the simulated printer reads `TLSv1.2` and `TLSv1.3` from its two scenarios.

**Where the connector notes each.** The printer's connection: `PrinterLink` hands what the
printer library underneath says (paho's `on_pre_connect` for each attempt, `on_connect_fail`
inside the handler of the error, so that the error gives the reason; the connect hook's
reason code, 4, 5, 134 or 135 being the access code refused; the disconnect hook) to
`on_connection`, which is `PrinterWatch`; the wait before the next attempt is the library's
doubling delay, from one second to 120 ([Retrying](#retrying)). The relay out of reach: `RelayWatch`, fed by every
failed and answered request of the run loop and of telemetry itself, the reason read from the
words `RelayClient` gives each failure. The computer asleep and the connector late: `LoopWatch`,
around each one-second wait of the loop. The rest: the run loop (`_note`, `_note_error`) and
`run` (`connector_started`, `connector_stopping`, an error while starting). `found_by` is
`discovered` when the settings hold the printer's name, which only the printer's own
announcement gives, and `typed` otherwise.

**The connector's memory of unsent reports.** At most 500 reports (`QUEUE_REPORTS`), in memory
only. Past it the oldest is dropped and counted (never a `reports_dropped` waiting to be
sent); the next request notes a `reports_dropped` for each reason with the count and the
time of the first drop (`since`). It takes the `n` of the first report it counts, which
that report's drop left free (`_say_dropped`), and so stands where that report stood: for a
full memory and for a refused request, whose reports are the oldest, at the head of the
next request, so that `n` still rises through the request. When the relay may have taken
that `n` already (the report was in a request in flight, or the relay's `accepted_through`
has passed it), the report takes a new `n` and goes in its turn, since the relay skips any
`n` it took. Holding it in a full memory drops one more, said in the next. The connector sends one request when it has a report and ten
seconds have passed since its last accepted or refused request (`EVERY_S`), at once for the
first report after a start, and after a request that failed when the wait of
[Retrying](#retrying) has passed; never more than one request is in flight (`send_due`); a held sync never delays it,
since the run loop sends it at the start of each tick, apart from the sync and its backoff,
while the held sync waits on a thread of its own. At a stop, `run` notes `connector_stopping`
and makes one last request (`flush`); what it cannot send is lost with the process. As
built, `why` is `keyboard` for Ctrl-C, `error` for a start that failed, and `signal` when the
loop returns of itself; a termination signal (`SIGTERM`, a service manager's stop) is not
caught, so it sends no `connector_stopping` and the next start says `cut_off`; and `unpaired`
is never written, since an unpaired connector does not stop but waits to be paired again. Whether
the previous run was cut off is known from a marker file in the connector's home (`running`,
`paths.ConnectorHome.running`), written `running` at start and `stopped` at a stop on purpose,
so that a connector with no marker is `first`; it holds no secret.

**The relay's limits.** For a verified connector: 12 requests a minute (`429` past them;
`telemetry_requests_per_minute`), twice an honest connector's six, so that a window that counts
seven and the request sent at once after a start are never refused; 60 reports kept a minute
(`telemetry_reports_per_minute`; the rest of a request answered by an `accepted_through` that
stops before them, so the connector sends them later); 5,000 reports a day
(`telemetry_reports_per_day`; past them the relay takes and drops the rest of the day's).
Unverified, counted for the request's address: 60 requests a minute
(`telemetry_unverified_requests_per_minute`), twice the thirty that five unpaired connectors
behind one address make at six each, 30 reports kept a minute and 1,000 a day
(`telemetry_unverified_reports_per_minute`, `telemetry_unverified_reports_per_day`); and for
the whole relay, 300 unverified reports a minute and 10,000 a day
(`telemetry_relay_unverified_reports_per_minute`, `telemetry_relay_unverified_reports_per_day`),
past which the relay keeps no unverified report until the minute or the day is out; a paired
connector is not touched. A day is the UTC day of the front server's clock; when it ends (at the
relay's next round or next telemetry request) the relay writes one line
`telemetry_day_full` (`connector`, `scope`, `count`, `day`) for each count that dropped reports:
`scope` `connector` with the connector's id, `address` or `relay` with `connector` `null` (no address
is written in a line). The minute's counts are the rate limiter's fixed windows, as every
other limit of the relay.

**What the limits allow into the log.** A line is at most about 2,750 bytes, in either of
its JSON forms: the report's own fields, which the relay holds to 2,048 bytes as the log
writes them, and at most about 700 of the fields the relay and the front server put before
them (the ids, the code id and build time of 12 and 20 characters, the four platform fields
of at most 64,
the two times, the component and the event, with their names). The largest line the relay
writes for any event of the first set, with every text of four-byte characters and every
field at its longest, is 2,757 bytes as the front server's log writes it (2,748 measured on
Sun 2026-11-29 with a version of 32 characters where the code id and build time now stand,
which add 9). So one paired connector writes at most about 14 MB a day (5,000 lines); one
address without a token at most about 2.75 MB a day (1,000 lines); and all unverified
reports together, from however many addresses, at most about 27.5 MB a day (10,000 lines),
which is the most a stranger can add. The log bucket keeps ninety days.

**The line each report becomes.** The relay calls `log("connector", <event>, fields)` with, in
this order: `connector`, `group`, `verified`, `code_of`, `build_time` (the request's
`User-Agent`'s, each `null` when not known; the body's `version`, retired, is read from no
one), `os`, `os_version`, `machine`, `runtime`, `boot`, `n`, `connector_time` (the report's
`at`), `level`, then the event's own fields in the order of its row. No report's own field
replaces one of those the relay puts first (a note's own `verified`, `group`, `connector`,
`code_of` or the like is dropped), but for `connector_started`'s own `code_of`, which stands
only when the `User-Agent` named no code id and only when it is twelve lowercase hexadecimal
digits: a connector of before code ids says its code there (`_code_id_in_place`); the front server adds `time`, its own clock, so that the two
clocks sit side by side ([the example](../contracts/examples/relay-caller/log-line-telemetry.json)).
The relay's own lines about the same connector carry the same `connector`, so that one connector's
story is every line with that `connector`, read in order of `time`, and within one `boot` of
`n`.

**In Sentry** (built Wed 2026-12-16, [the Sentry plan](../docs/plans/2026-12-16-sentry-plan.md)).
The connector sends nothing to Sentry and loads no Sentry library: the front server sends
for it, from these lines, with nothing changed in the connector or in the request. Only a
paired connector's reports count (`verified` true); an unproven report sends nothing. An
`error` report is a Sentry error, `Printer connector failed: <class> in <function> (printer
connector)`, fingerprint `[connector, error, <class>, <module>:<function>]`, its `message`
and `detail` attributes after the gate's replacement, never in the title. The front server
keeps a frame of `trace` (`module:function:line`) only when the connector's own code defines
that function, and the class only when Python or the connector's code defines it, else
`other`, so nothing the connector sends as text reaches a title. Every error made from one
connector's reports, and the relay's `printer_report_unread` from its printer, counts toward
that connector's limit of 5 a UTC day, past which they are lines. A report at `warning` level
is the early warning `connector-warning`, by connector, printer and event, once while it
stands. Reports at `info` (every `note` among them) send nothing, and neither does
`connection_checked`, which is always sent without the token. The front server's
routing and its tests are [its details'](../front/README-details.md#the-log).

**Carrying it to another language.** What a connector in Rust or Go must keep: this request,
these answers and what the connector does on each; the connector id and `boot` and `n`; the events
and fields of the table with their types and lengths; the cleaning of every text; the
memory of 500; one request at a time, every ten seconds at most, waiting on `Retry-After`.
The protocol is kept in files a connector of any language can be checked against, in
`delivery/relay/tests/fixtures/telemetry/`: `events.json`, an example report of each event
with exactly its fields, its level and whether it may be sent before pairing, which the
relay's tests send and both halves' tables are checked against; `exchanges.json`, example
requests with the relay's answer to each (accepted with the token and without it, a token
that does not verify, an unpaired connector's token, two bodies not of the shape); and
`scripted-run.json`, the reports of one scripted run (a cut-off previous run, two refused
connections, pairing, a connection lost and back, one delivery job, one exception in the
printer library at the upload), which `tests/test_telemetry_together.py` compares with what
the connector sent, field by field, ignoring only the fields that measure time and an error's
`where` and `trace`, whose line numbers move with the code.

*Tests:* in the relay (`relay/tests/test_relay_telemetry.py`, on a fake clock and a list as
its log): each event of the table, sent with exactly its fields, becomes one line with the
fields in their order, and the contract's example line is written as it stands; the
fixture files' exchanges answer as written; a field not in its row and an event not in the
list are dropped and counted, at most one `telemetry_unknown` a minute; a text over its
length is cut, a trace kept from its newest end; an error sent without a token with every
text at its length in four-byte characters (about 35 kB as the log writes it) is written
with its own fields at most 2,048 bytes and the newest frame of its trace kept; an ASCII
error with a 300-character message and a 2,000-character trace of frames loses outermost
frames only, its kind, message and `where` whole; with a trace of one frame, once the
message is cut away the longer of `where` and `kind` is cut and the shorter kept whole, and
of the two at equal length `kind` is kept; a
report within 2,048 bytes is written whole; a value of the wrong kind is dropped and a word out of its set is `other`; a
pairing code in the display form in a `message` is written with it removed; a version of
40 characters is written cut to 32, and a non-ASCII character in a platform field as `?`; no
token writes `verified` false with `group` `null` and drops the events not marked "before
pairing"; a bad token is `401`, a token naming another connector `401`, an unpaired connector's
token `403`, and nothing is written; a store that fails while a token is proven is `503`
and the connector's reports are taken at its next request; a body of exactly 32,768 bytes is taken and one of
32,769 without a token is `400`, as is one of 51 reports and one that is not JSON, and each other body not
of the shape is `400` naming what is wrong (with or without a token), JSON nested 15,000
deep and an `n` past 10¹² among them; a number past 10¹² is dropped; a missing version or
platform field is written `unknown`; a verified connector sending
every ten seconds, with its request at once after a start, is never refused, and the
thirteenth request in a minute is `429` with `Retry-After`; 61 reports in a minute answer
`accepted_through` the sixtieth; the 5,001st of a day is dropped and the day's line written
when the day ends; unverified reports past 30 from one address wait while another address
still passes; unverified requests past 60 a minute from one address are `429`; the whole
relay keeps at most 300 unverified reports a minute and a paired connector still passes, and
a report the full relay refuses is not counted against its address; the
10,001st unverified report of a day is dropped with its one line; one address past 1,000
unverified reports a day is dropped while another passes; a repeated request is written
once, unverified and verified apart; an unverified request naming a verified connector's id and
`boot` with `n` 10,000 is written as unverified, and that connector's next verified reports,
from `n` 18, are still written; unverified requests of 2,001 different `boot`s keep 2,000
keys, the first forgotten, and keys unused for an hour are forgotten; a verified connector's
request of a new `boot` leaves one key for it; each answer writes its request line. In the
connector (`connector/tests/test_connector_telemetry.py`, on fake clocks and a fake relay): the
connector's table is the fixture file's; a report carries exactly its event's fields, its level,
`n` from 1 and the wall clock to the millisecond; no report holds the access code, the
token, a pairing code in any form, whichever field it was put in, nor a home folder or the
downloads folder; texts are cut, an error's report is fitted to 2,048 bytes outermost frames
first, an exception names its kind, message, `where` and trace with no path; each situation
of the table notes its report (refused, timed-out, TLS, name, no-route connections and the
access code refused, a connection lost and the reconnection, a cut-off previous run, a clock
that jumps, a wait that runs late, a wait 40 s late on both clocks noting `connector_late` and
no `computer_slept`, a fetch and an upload failing then passing, each answer of
the gate, an exception in each stage of a job, while pairing and while saving the settings,
an unpairing, the relay out of reach and back); a printer that shows the print only after
several fresh status documents notes one `first_status_after_start`, and a fresh document
sent before the start command is not it (the next, sent 1.5 s after the command, is, with
`after_ms` 1500); an acknowledgement sent again after a failure, and one of the oldest job
within the latest 200, notes no second `job_ended`, while the job just past the 200 is
forgotten and its end said again; a secret and a home folder are found in any case; a report too large is dropped
and said as `too_large`, and `since` is the time of the first drop; a relay's answered
`404` (one without the route) is not the relay out of reach, and a page in front of the relay answering telemetry is; the
first report goes at once and then one request in ten seconds, 50 reports at most, and a
body of twenty errors of about two kilobytes each stays within 32,768 bytes, the rest going
in the next request, and so does one of twenty errors whose message is in Japanese, as the
relay client sends it, and a body the connector filled to exactly 32,768 bytes is 32,768
bytes as `requests` puts it on the wire; `accepted_through` forgets only what it names;
the 501st report drops the oldest and a `reports_dropped` in the dropped report's `n` begins
the next request, as does the drop of a refused request, while a drop the relay may have
taken past (in flight, or after an `accepted_through` beyond it) takes a new `n`, and so
does the drop of the very `n` the relay took through; a `429` frees the numbers of its
request, so a drop after it begins the next request in its own `n`; a `429` waits its
`Retry-After`; a `400` drops its reports and counts them; a relay out of reach keeps the
reports and waits the backoff; a refused token sends the reports again without it; no
request is in flight twice; a held sync does not delay a report; a note never raises; the
relay client reads each answer; the platform names macOS, Windows and the runtime. `run`
reports its start and its stop and writes the marker (`test_connector_cli.py`), and the next run
says whether the previous one was cut off. The upstream check pins the printer library's
hooks PrinterLink reads (`test_upstream_printer_library.py`). Both halves together
(`tests/test_telemetry_together.py`): one connector's story end to end, read from the log alone,
compared with `scripted-run.json`; and a full memory's `reports_dropped` the first line the
relay writes of the next request. And the guard of every test of the suite
(`tests/secret_guard.py`) searches every report any connector's telemetry keeps for the secrets,
pairing codes, folders and file contents that passed through the test.

### Printer messages

PR-3 of [the plan for printer delivery after the first prints](../docs/plans/2026-12-04-printer-after-first-prints-plan.md).
The guide's text is under [Connector telemetry](README.md#connector-telemetry), "The
printer's own messages". Every message the printer sends the connector travels to the
relay in the telemetry request's second list and becomes one line of the front server's
log, so that what a real printer says is read from the server, with nothing saved on the
connector's computer; but for the messages the relay's filter has the connector leave out
as unchanged ("Leaving out what has not changed", below). The shapes are fixed by
[the connector and the relay](../contracts/connector-relay.md#post-printerconnectortelemetry)
and [the relay and its caller](../contracts/relay-caller.md#the-log-1), with
[the request](../contracts/examples/connector-relay/telemetry-printer-messages.json),
[its answer](../contracts/examples/connector-relay/telemetry-answer-printer-messages.json)
and [the line](../contracts/examples/relay-caller/log-line-printer-message.json).

**Hearing them.** `PrinterLink._listen` wraps paho's `on_message` on the library's client:
the wrapper calls `on_printer_message(payload, at)` inside a guard, with the payload as the
printer sent it and the time on `wall_clock`, and then the library's own callback. So a
payload the library cannot read (not JSON, or JSON that is not an object) is still heard,
and a fault of the hook never reaches paho's thread or the library. The upstream check pins
that paho's `on_message` is the library's bound method until the connector wraps it.

**Holding them** (`penguin_delivery_connector/printer_messages.py`, `PrinterMessages`).
`arrived` gives each message the next `seq`, from 1 for this run, and makes its entry:
`message` when the payload is a JSON object, else `raw_base64`. An object holding `NaN`,
`Infinity` or a number past a double's range (`1e999`), which no request body may hold, and
one nested deeper than 63 levels, the object itself counted (`MAX_MESSAGE_DEPTH`; the front
server's log writes a value whole to 64 levels, the line being the first), travel as
`raw_base64` too, so that every message reaches the log folder whole. Before that the
access code is replaced by `[access code]` and `access_code_found` set: in an object,
wherever its characters are in a text or a key, or a number, integer or not, equals it; in
any other payload, wherever its UTF-8 bytes are. An entry over 262,144 bytes as the relay client sends it (`MAX_ENTRY_BYTES`) is
dropped (`too_large`); held entries over 8,388,608 bytes (`MAX_HELD_BYTES`) drop the oldest
(`memory`). Each reason dropped for is said in one `printer_messages_dropped` telemetry
report, with the count and the bytes as the printer sent them, made only as a request is
about to be sent (`Telemetry._send`; `due` only asks `has_dropped`), so a full store makes at
most one report per reason per request and never pushes the reports of a long silence out
of the memory. The store has three states,
set by each sync answer's `printer_messages` (`told`, called by the run loop): not yet told
(the state at start: messages are held), told yes (held and offered for sending), told no
(what is held is discarded, and each message as it arrives, uncounted). An unpaired
connector holds as one not yet told does. **Why this is the connector's and not the
relay's:** the store is where the messages are while the server cannot be reached, and the
access code is known only on the connector's computer. The connector reads nothing in a
message and decides nothing by one of its own accord; whether to send, and which to leave
out as unchanged, is the relay's word.

**Leaving out what has not changed.** The H2S sends its whole status report about once a
second, idle or not; of its idle reports of Sat 2026-12-05, four in five were identical to
the one before and the rest differed only in a temperature moving a degree
([what the H2S sends](../docs/orchestration/printer/h2s-messages.md#the-idle-report-read-on-sat-2026-12-05)).
So the sync answer that says yes also carries `printer_messages_filter`: the paths to leave
out of a comparison and an interval, both data from the relay's table
`printer_reading.UNCHANGED_IGNORED` and `printer_reading.PASS_ON_EVERY_S` (60), each row
marked seen or believed beside the relay's other readings of the printer, built by
`printer_reading.message_filter()` and given in `connector_app.py` only with
`printer_messages` `true`. The rows: `print.nozzle_temper`,
`print.device.extruder.info[].temp`, `print.info.temp`, `print.device.ctc.info.temp`,
`print.device.bed.info.temp`, `print.bed_temper` and `print.device.bed_temp`, seen moving a
degree while idle on Sat 2026-12-05; and `print.wifi_signal`, believed to jitter (constant
in that log). The connector holds no list of its own. `told(yes, message_filter)` reads it
(`read_filter`: at most 64 paths (`MAX_IGNORED_PATHS`), each at most 200 characters
(`MAX_IGNORED_PATH_CHARS`), each key one or more characters with no `.`, `[` or `]` and
`[]` after it for each list it goes into, the interval a number from 1 to 3,600 s
(`MIN_PASS_ON_EVERY_S`, `MAX_PASS_ON_EVERY_S`)); a filter not of that shape is no filter,
and `told` returns what is wrong only when the filter given differs from the last one given,
which the run loop says once as the `note` of kind `printer_messages_filter_unread` with
`reason`. A filter that differs from the last starts the comparisons again, as does an
entry dropped for `memory`, and a no forgets the count. At most 64 kinds are remembered
(`MAX_KINDS`); a message of a further kind is always passed on. In `arrived`, a message that is a JSON object is compared by its kind
(its top-level keys, each with its `command`) with the last of that kind passed on: the
canonical JSON (sorted keys, so `true` is not `1`) of a copy with the ignored paths
removed. Equal, and passed on less than the interval ago by the connector's clock (the
store's `clock`, the run's own; read only when a filter compares), it is left out and
counted; otherwise it takes the next `seq` and its entry carries the count as
`unchanged_left_out` (left out when 0). An entry dropped as too large carries its count on
to the next. A message that is not a JSON object is always passed on. Left-out messages are
not dropped: no `printer_messages_dropped` counts them. The link's own reading of the main
state (`PrinterLink`) sees every message, as before.

**Sending them.** Telemetry's request carries the list only when the relay's last answer
listed the ability `printer_messages`, the connector has a token it may use, and the store
was told yes. `_body` fills `reports` as before, within 32,768 bytes and 50, then adds as
many of the oldest waiting entries as keep the whole body within 1,048,576 bytes
(`MAX_PROVEN_BODY_BYTES`). Waiting entries alone make a request due, at telemetry's one
request in ten seconds. Only an accepted answer's `printer_messages_through`
(`RelayClient.printer_messages_through`) makes the store forget, and only at or below it
(`acknowledged`); a `400`, a `429`, a failure or a lost answer forgets none, and the same
entries go again under the same `seq`. A relay that lists no abilities is sent a request of
the earlier shape and size, with no list. At a stop the last request (`flush`) carries what
waits and fits; the rest is lost with the process.

**The relay taking them** (`penguin_delivery_relay/telemetry.py`). The telemetry route
reads the token before the body: with a token that verifies it reads up to 1,048,576 bytes
(`MAX_PROVEN_BODY_BYTES`), else 32,768 (`MAX_BODY_BYTES`); a body stated longer is refused
unread, and one with no stated length is read to one byte past its limit at most. Every
other route refuses a body over 65,536 bytes (`MAX_REQUEST_BYTES`, `413`). `parse` checks
the list: `seq` whole numbers rising from above 0, each entry with a `bytes` and exactly
one of `message` (an object) and `raw_base64` (a text), and at most 262,144 bytes as its
compact JSON in UTF-8 (`MAX_PRINTER_MESSAGE_BYTES`; the smallest of the usual ways to
serialise it, so that an entry within the connector's measure is never refused); a fault is
a `400` naming it. The `reports` part is held to 32,768 bytes by the same measure, and may
be empty when the list is not. `Intake.take` keeps, beside each key's highest `n`, its
highest `seq` (`_Key.printed`): an entry at or below it is passed over, and every other
moves the mark, whether it is then written or dropped. An entry is written only for a
verified connector; it is dropped while `RelaySettings.printer_messages` is off, counted in
one relay line `printer_messages_refused` (`connector`, `count`) a minute at most, and past
`telemetry_printer_message_day_bytes` (1,073,741,824 bytes of compact JSON in one UTC day
for one key, counted in the relay's memory, so the count starts again with the
relay and two relays of a deploy's overlap count apart), counted in the day's
`telemetry_day_full` line with `scope` `printer_messages`. **The day's ceiling counts per
printer**: each entry names its `printer`, and the key is `(group, printer)` for a printer the
relay says is `added` (`Intake.printer_added`, from the printer records in memory); messages
under any other id (no record, a record `adding`, `removing` or `ended`, an id the connector
made up) and without one (a printer of before until `assign`) count under the connector's own
key, so one printer connector stays bounded however many ids it sends. **The line
`printer_messages_day`** (`group`, `connector`, `printer`, `null` for the connector's own key,
`bytes_today`, `ceiling`, `capped`, `counted_since`, the later of this relay's start and the
UTC day's start, in the form `2026-12-18T08:00:03Z`) is written at each new UTC hour (from the
relay's round or the next telemetry request) for each key that took a message or reached the
ceiling in the hour that ended, before a new day's counts begin, so the last hour of a day
carries that day's count; and once when a key reaches the ceiling, with `capped` true. It is
read with `make -C front log ARGS="--event printer_messages_day"`.
Past 80 percent of that ceiling (`NEAR_CEILING_SHARE`) the relay writes one
`printer_messages_near_ceiling` line for the key that day (`bytes_today`, `limit`,
`share`, and `printer` when it counts an added printer's messages, as `telemetry_day_full`
does), which the front server sends to Sentry as an early warning
([What the front server's Sentry sender reads](#what-the-front-servers-sentry-sender-reads)).
Telemetry's `printer` is the relay's own field of the line, as `connector` is, read on each
printer message and on the printer events of `telemetry.PRINTER_EVENTS` (`printer_probe`,
`printer_certificate`, `printer_connecting`, `printer_followed`, `printer_follow_refused`,
`connection_change` and `printer_values_given`), kept only as a printer id and never counted
as an unknown field. *Tests* (`relay/tests/test_relay_messages_day.py`): one printer's day
filled to its ceiling while a second printer's on the same connector, and a printer's on
another connector, are still written; messages under an id with no record counted under the
connector's key; a count after a new relay starts beginning at nothing with its new
`counted_since`.
Printer messages count toward no limit on telemetry reports, and reports held back by the
minute's limit hold back none. The answer carries `printer_messages_through` only when the
request held the list. The mark is in memory: after a restart of the front server it is 0,
the connector sends what it was not told was taken, and an entry whose answer was lost in
the restart is written twice; a reader tells the two by `boot` and `seq`.

**The line.** `log("connector", "printer_message", fields)` with `connector`, `group`,
`printer` (when the entry names a printer id), `boot`, `seq`, `connector_time` (the entry's `at`), `bytes`, `unchanged_left_out` when the
entry gives a whole number from 1 to 10¹² (any other value is left off), then `message` or
`raw_base64`, and `access_code_found` when set: neither cut nor cleaned by the relay. What
the front server's log does with it (kept for its files, not printed, and what it
withholds inside `message`) is
[the front server's](../front/README-details.md#the-log).

**Whether to send.** The sync answer carries `printer_messages`
(`RelaySettings.printer_messages`, true unless the front server's setting turns it off)
only to a connector whose sync lists the ability, read from that request's own header in
`connector_app.py`, and with a yes `printer_messages_filter`. The filter needs no ability
of its own (the contract's "Old and new together").

*Tests:* the relay's, in `relay/tests/test_relay_telemetry.py` (the sizes with and without
a token, each fault of the list's shape, the mark and a repeat, an unverified request's
entries written nowhere, the setting off with its one line a minute, the day's ceiling and
its line, reports held back holding back no message, the contract's example line, the
count left out written only as a whole number from 1) and
`test_relay_abilities.py` (the sync answer's word and filter to a connector that lists the
ability, to one that does not, and with the setting off; the filter's table, its seen rows
and its believed one); the per-route 65,536 bytes in
`test_relay_deliveries.py`. The connector's, in
`connector/tests/test_connector_printer_messages.py` (the entry's shape from the contract's
example, the three states, the pairing, each outcome of a request forgetting none or only
through the mark, twenty messages a second for a minute with none dropped, the largest
entry and one byte more, a long silence dropping the oldest and saying so, the access code
in a text, a key, a number and raw bytes, the two sizes of a request; and the filter: a
message changed only at an ignored path left out and counted on the next, a change elsewhere
passed on, another kind in between hiding no repeat, one of each kind at least every
interval on the fake clock, no filter passing on everything, a new filter or a no starting
afresh, `true` not `1`, lists of lists, the count carried past an entry too large, a
memory drop starting afresh, kinds past 64 passed on, a filter at its bounds, each malformed filter as no
filter named once and said once as a `note`, the relay client handing the filter on) and
`test_connector_printer.py` (the hook hears what the library cannot read, and a hook that
raises harms nothing). Both halves together, in `tests/test_telemetry_together.py`:
telemetry reports and printer messages made in one interleaved order arrive whole, each in
its own order, none twice, some heard before the pairing and with a `429` in the middle;
and the real relay's filter, given at a real sync, leaving out the real connector's
unchanged messages, with the count on the next line.
The suite's guard (`tests/secret_guard.py`) reads every printer message offered for
sending, raw bytes decoded, for the access code. Across a restart of the front server,
`tests/test_telemetry_together.py::test_across_a_restart_of_the_front_server_no_printer_message_is_lost_or_kept_twice`:
the relay restarted after the first, second or third request that carried messages, each
`seq` written once, in the printer's order, under one `boot`. Joined across the real
processes, in `together/tests/test_printer.py`, only that the simulated printer's messages
reach the log folder at all, in the connector's story.

### The words

No sentence of printer delivery that a user or an administrator reads says "student",
"mentor" or "team": every `message` and `remedy` of `CODES` in `errors.py`, every
`stage_label`, every printer stage's words, the text the connector prints (its screen and its
`pair` command), the log lines and the names in the code. Nor does one say the words of
before the connector's rename, the list `NOT_THE_CONNECTORS_WORDS` of
`contracts/scripts/check_user_words.py` (the connector's old name, "the PenguinSlicer
program", "PenguinSlicer's printer program", "computer beside", "beside it", and the
computer or the connector placed by its distance from the printer: "beside", "next to",
"near", "close to" a printer or printers, and after the computer also "by" or "at" one),
nor name a kind of network ("shop network"): the connector is "the printer connector" and
its computer "the computer running the printer connector" in a sentence a user reads, a
printer is "connected to the same network as the computer running the printer connector",
and the service is "PenguinSlicer". The relay, in a
sentence of the connector an administrator reads (its screen, its `--help`, its failure reasons
and the `error` and `detail` of its acknowledgements), is "PenguinSlicer" too, never "the
relay": `tests/test_words.py`'s `test_no_sentence_of_the_connector_names_the_relay` reads every
string of the connector's code but its docstrings for the word. The sentences of
the codes the page's example files carry are those of
[the contract](../contracts/wizard-front-server.md#the-codes-of-the-printer-requests) and its
[examples](../contracts/examples/wizard-front/README.md); the rest are written in the same
words, each saying what is in the way and what to do, as the standing requirement "Errors"
asks. The engine's one-line refusal texts (`PrinterRelay._refusal`, read as codes through
`RULES`, "The connector's computer has not reported since the service started; check the
setup guide.") reach no page: a page reads the code's own sentence.

*Tests* (`tests/test_words.py`, and the guard): no string written in printer delivery's code
(the two halves, the together run, the simulated printer and the scripts), docstrings
apart but for a module's docstring that its `--help` prints (a file naming `__doc__`), says
any of the three words or the words of before the rename in any case, and the scan finds one
planted on purpose, in a string and in such a docstring, and leaves Python's thread flag,
which is code and no string, alone; no string of the connector's code, docstrings apart,
says "program" or a kind of network ("School networks", "shop network"):
the connector's screen and its `--help` say "the printer connector"
(`test_no_string_of_the_connector_says_program_or_a_kind_of_network`), and the connector's
own tests (`test_connector_cli.py`) hold its `pair`, `run` and `status` lines and its
`--help` to those words, the help with no bare "connector";
no code's sentence or remedy, stage label, printer stage's words or printer error's meaning
says them, and no code's sentence or remedy names a kind of network
(`test_no_code_sentence_or_remedy_names_a_kind_of_network`); each code's sentence and remedy that an example file carries matches the code's
own, its figures and optional parts aside (a rate limit's, which the contract's `Relay`
builds for each request, is compared whole in `test_relay_service.py`); and every line a
connector's run loop writes to its screen in any test of the suite is searched for them at the
test's end.

Beyond the sentences, the connector's old name is in no tracked file of the repository, in
its text or its name, in any letter case: `contracts/scripts/check_no_old_name.py`, which
the front server's fast suite runs (`front/tests/test_words.py`,
`test_no_tracked_file_holds_the_connectors_name_of_before_the_rename`, and its
`--self-test` in `test_the_check_of_the_old_name_fails_on_each_name_it_plants`). It passes over the dated records under `docs/`, the words tests that
spell the old name in their patterns, `relay/tests/records_before_the_rename.py` and
Python's thread flag ([contracts/README.md](../contracts/README.md#rules)).

## The interface the relay offers its caller

The relay offers its caller the contract's `Relay`, its calls and what the caller supplies
([The contract's Relay](#the-contracts-relay)); `FILAMENT_PROFILE_NAMES`, `plate_fit.PROFILE_NAMES`
under the contract's name, for the front server's log reader; and, under `/printer/`, the connector's routes,
which `relay.connector_app` (`connector_app.py`) serves and the caller hands every such path to
unchanged. The routes, their bodies and their answers are
[the connector and the relay](../contracts/connector-relay.md#the-routes):
`POST /printer/connector/pair`, `POST /printer/connector/sync`,
`POST /printer/connector/jobs/<id>/start`, `POST /printer/connector/jobs/<id>/ack`,
`POST /printer/connector/telemetry`, `GET /printer/connector/ping` and
`GET /printer/download/<delivery>/<download>`, and no other
(`tests/test_connector_relay_contract.py` holds the relay's routes and both halves' bodies to
it). [The connector's requests to the contract's Relay](#the-connectors-requests-to-the-contracts-relay)
says how each is checked and counted. An offer under a connector id a group's record names,
without that connector's token, is never on offer.

A relay without the telemetry route (one of an earlier version) answers `404` to the
connector's telemetry requests: the connector keeps its reports (at most 500) and tries again
with the backoff, which costs it nothing else, since an answered `404` is the relay within
reach and never counts toward a `relay_unreachable`.

## The simulated printer

`simulator/printer.py` plays a Bambu H2S to the connector over real loopback sockets: MQTT
3.1.1 over TLS for status and commands, implicit FTPS for the upload, as much of each as
the printer library uses, on ports the system picks, with a throwaway certificate made
by `openssl`. Scenario files in `simulator/scenarios/` script it (see
[the scenarios' README](simulator/scenarios/README.md)): a whole print, the 426 upload,
a cut, a short and a refused upload, a start ignored, another file started, an error mid
print, a pause, resume and stop at the printer, and the whole print over TLS 1.2
(`tls12`) and over TLS 1.3 (`tls13`). Five play the printer waiting for a person or
reporting a fault, and the print going on to its finish, each followed through the relay to
`done`: a pause and resume (`pause_resume`), an error code and a serious HMS entry that
appear and clear (`error_clears`), the filament running out (`filament_runout`), the front
door opened (`cover_open`, 0x03008042) and the plate not in place (`plate_not_in_place`,
homing then a pause with 0x05008061); `error_mid_print` is the error that ends the print.
`left_over_figures` starts a print from the finished state of the one before, the
printer's answer to the start still carrying that print's layer 59 of 59, 0 minutes and
stage -1. The simulated printer's suite holds of these only what the printer sends and the
real library carries to the connector (each field as sent, the class from the main state,
the end the relay follows); what a stage or a code means is the relay's reading, tested in
the relay's suite. Every code is BELIEVED, from Orca's table for the H2S, and the scenarios'
descriptions and [their README](simulator/scenarios/README.md) say what was seen and what
is believed. Three play the readings
of round 3: an idle printer reporting stage -1 (`idle_stage_minus_one`) or a stage left
over from its last print (`idle_stage_left_over`) takes the print; and a printer whose
status stream went quiet while someone started a print at it (`quiet_while_busy`) is asked
for a whole report before anything is started, and the answer refuses the job. Three play
the start of review 4: documents with no main state during someone else's print
(`no_main_state`: nothing is started), the previous print's FINISH with our name put on it
after the start command (`left_over_finish`: the job waits for the print, and a left-over
that stays ends `delivery.start_timeout`, never `done`), and a printer that shows the print
90 s after accepting it (`slow_start`: the stage `start_not_shown`, then the print is
followed). One plays the whole print as a printer that sends its whole status once at each
connection and only the changed keys after (`changes_only`), which the joined suite uses
to show that the first printer message kept is the whole report. `python -m simulator` runs it on its own for a hand-run connector (see
[Try it on one machine](#try-it-on-one-machine)). `drop_mqtt()` cuts the MQTT connection mid-print,
and `answer_pushall` decides whether the reconnecting library hears anything. A test
plays the print's status documents one at a time; every wait is on the library's own
message callback, which `PrinterLink` hands on through `on_document`, and the library
reconnects after a drop only when the test lets it
([The fakes for threads and the network](#the-fakes-for-threads-and-the-network)).
The simulated printer sends whole messages: `publish_message(message)` sends a dict with any
top-level keys as its JSON, or bytes as they are, and merges a dict's `print` part into the
status a `pushall` is answered with; `published` keeps every message sent, whole. A
scenario's `reports` says how a status document goes out: `whole` (the default) as the
whole status, `changes` as the whole status only in answer to a `pushall` and after that
only the keys that changed, so a test shows the whole report heard at the connection is
kept. `python -m simulator` prints each message as the JSON it sent (`message: {...}`).
`python -m simulator` plays a document every `--step-seconds` once started, measured on the
`clock` its `run` is given; with `--keep-files DIR` it also writes each file it receives,
whole, into `DIR`, and writes it again when the same name is received again (a retry after a
short upload), so the kept file is the last received (`newly_received`); the joined suite
compares it with the sliced file sent
([The printer on one machine](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).
With `--upload-bytes-per-second BYTES` it reads an upload no faster than that (`_paced`, on the
`clock` and `wait` the `SimulatedPrinter` is given, by default the monotonic clock and a wait on
its own stop; none by default), so that an upload over loopback lasts long enough for its share
sent (`current.sent_percent`) to be seen; the upload's file must be larger than the kernel's
buffers on loopback hold for the share to rise rather than jump to 100
(`simulator/tests/test_upload_pace.py`; the joined suite pads its sliced file to 8 MB).
`python -m simulator` prints the IP address to type on the page with its two ports
(`127.0.0.1:<mqtt>,<ftps>`, the addition's form for the simulated printer) beside its serial
number and access code. With `--serial SERIAL` (8 to 32 capital letters and digits; one
starting `093` reads as an H2S's, as the default `0930SIM00000001` does) it has that serial
number, as `SimulatedPrinter(serial=)` does, so that two simulated printers can be added to
one printer connector (`simulator/tests/test_simulator_serial.py`). Its certificate is
self-signed, so its issuer is its own serial number, which the connector's
`printer_certificate` line tells reduced to its last four characters; the H2S's issuer is
believed to be "BBL CA". The six scenarios of other models and their keys are under
[One reading for every model](#one-reading-for-every-model) and
[the scenarios' README](simulator/scenarios/README.md).

**A print stop.** The printer records every `print` command it receives (`commands`) and
answers `stop` in both forms, the printer library's `{"print": {"command": "stop"}}` and
Orca's with `param` and `sequence_id`; a command at QoS 1 is acknowledged with its packet id
before it is acted on, so that a client's wait for its publish ends. The scenario key `stop`
(`STOP_ANSWERS`; any other value is a `ValueError`) is `obey` (the default), `refuse` or
`ignore`. `obey` answers as the H2S was seen to on Sat 2026-12-05: a stop with no
`sequence_id` (the plain form) is refused with `STOP_REFUSED`, `{"command": "stop",
"is_from_mqtt": true, "reason": "ERROR COMMAND", "result": "FAIL"}`, and nothing changes; a
stop with one is taken with the SUCCESS echo (`stop_taken(sequence_id)`: `err_code` 0,
`reason` and `result` `SUCCESS`, its `sequence_id`, `is_from_mqtt` true, the last believed)
and, while a print is going or waiting (`PREPARE`, `SLICING`, `RUNNING`, `PAUSE`), what was
left of the print is dropped for the scenario's `stopped` messages, the first at once after
the echo; left out, `STOPPED_SEEN`, the end of a stop at the screen as seen that day:
`FAILED` with `print_error` 0, the stage -1 1.2 s later, then 0x0300400C 3.4 s after that.
`refuse` answers every stop with `STOP_REFUSED`; `ignore` answers nothing and plays on. Each
stop is kept in `stops` with its command, its QoS and whether it ended a print (`stop_obeyed`,
`stop_refused`, `stop_ignored`). An answer to a command (a `print.command` other than
`push_status`) is sent but never merged into the status a request for the whole report gets,
as a printer's answers are no part of its status. `paused_while_preparing` plays the second
print of Sat 2026-12-05 written by hand with that print's values: a pause on 0x05008086 while
homing with the stage unchanged, `fail_reason` a message behind, a resume at the screen
echoed, a second pause on 0x0500808C, a stop at the screen echoed with its own
`sequence_id`, `FAILED`, then 0x0300400C. Four scenarios of the last print's ending
([its section](#the-last-prints-ending-and-the-printer-notice)), each played into the relay by
`test_relay_last_ending.py::test_each_scenario_played_through`: `stopped_then_idle` (a stop
from PenguinSlicer, `FAILED` with `print_error` 0x0300400C then cleared, `fail_reason`
`"50348044"` standing for hours) and `idle_prompt` (07FF-2000-0002-0004 for 10 s beside a
standing level-3 report while idle), both written by hand from the hosted log's values and to
be cut from it; `failed_by_itself` (`FAILED` with `print_error` 0 and 0x03004006 in
`fail_reason` alone) and `failed_before_pairing` (`idle` already `FAILED`, no code), both
invented. `start_at_screen(name)`
plays the scenario's print under `name` from its beginning with no command and no file, as
someone starting it at the printer's screen; the same name again is a new print.

**Files removed, the nozzle and the filament sources (PR-12 to PR-14, the simulated
printer's part).** A `DELE` on the file port goes through `remove(name)`, kept in `removals`
as `removed`, `refused` or `not_on_printer`; the scenario key `remove` is `obey` (the
default) or `refuse_while_printing`, which answers `REMOVE_REFUSED` (450) while a print is
going or waiting, read by the connector as unconfirmed (`remove_refused_while_printing`).
`python -m simulator` prints `removed <name>`, `remove refused <name>` and `remove <name>:
not on the printer`. A message's `print` part merges into the printer's status key by key
at every depth (`_merge`), so a message carrying only `ams.tray_now` keeps the list of units
for the next `pushall`. A start (`_draw_from`) loads the source its `use_ams` and
`ams_mapping` name, by the numbers of the contract's `filament-source-places.json`:
`ams.tray_now` becomes `ams_mapping[0]` (254 with `use_ams` false), and in the new form the
first extruder's `snow` follows (`snow_of`), sent as a message of its own before the print's
first document; the scenario key `start_from_slot` `ignore` leaves the loaded source as it
was. A printer whose status has no `ams`, and a scenario from the log, adds no such
message. The scenarios `nozzle_plain_fields`, `nozzle_new_form`, `nozzle_standard_0_6`,
`nozzle_not_reported`, `ams_whole`, `ams_in_parts`, `ams_slot_empty` and `ams_ht_unit`
report the nozzle and the sources in each form the relay reads. **Every field name and form
in them, the `snow` numbering, the refusal's reply and a start drawing from the named source
are BELIEVED**, from Orca's source or from nothing (the spec's table "What is not yet seen
from the H2S"): the log held no printer message when they were written. Each such scenario
lists what is believed under `believed` (`test_every_scenario_reporting_a_nozzle_or_sources_says_what_in_it_is_believed`),
so a calibration from the log replaces its data, not code. The tests are
`simulator/tests/test_simulated_files_and_sources.py`.

**The connection check's failures, each on purpose.** The serial is `0930SIM00000001` by
default, beginning `093` as an H2S's does. The printer keeps the topics each MQTT connection
subscribed to (`subscriptions`, every one) and sends its messages only to a connection
subscribed to `device/<serial>/report`; a command published to another serial's
`device/<other>/request`, `pushall` included, is not answered. Three scenario keys fail a
step (`FAILURES` in `printer.py`; any other value is a `ValueError` at construction):
`listen` `both` (the default), `status_only` or `files_only`, the other port held bound and
never listening so that a connection to it is refused (`listen_status_only`,
`listen_files_only`); `tls` `fail` beside `1.2` and `1.3`, both ports offering only ciphers no
client offers, so the handshake ends in the printer's `handshake_failure` alert (`tls_fail`);
`file_login` `refuse`, the file port answering `530` to the access code the status port takes
(`file_login_refused`). `simulator/tests/test_simulated_printer.py` holds each
(`test_a_connector_subscribed_under_another_serial_hears_nothing`, `test_one_port_only_listens`,
`test_a_failed_handshake_is_a_tls_failure_to_the_client`,
`test_the_file_port_refuses_a_login_the_status_port_takes`). A printer that takes the login and
sends nothing is the `pushall` `ignore` of `quiet_while_busy`, or `silent`.

**Scenarios made of whole messages.** Every scenario's own file says `source`, `invented` or
`from the log` (`test_every_scenario_says_whether_it_is_invented_or_from_the_log`; not taken
from its `base`). Beside `idle`, a scenario cut from the log has `messages_before_start` and
`messages_after_start` in place of `print`, each a list of `{"after_s": number, "message":
{...}}`, `after_s` the seconds since the message before it in its list (the first list's first
since the simulated printer's start, the second list's first since the start command). They
are played through `publish_message`: before a start, `step()` plays the next of the first
list; a start replaces what is left with the second list and plays its first at once, the
printer's answer to the start; each `step()` after plays the next. `next_after_s()` says the
`after_s` of what plays next. `{serial}`, `{subtask}`, `{file}` and `{other}` are filled in every
value, never in keys; before a start `{subtask}` and `{file}` name the last file received, or
are empty; a literal brace is doubled in the file. A scenario with both `print` and
`messages_after_start`, a `source` of another value, or an entry without a number `after_s`
not below 0 or without an object `message` is a `ValueError`. `python -m simulator` plays each
one every `--step-seconds`, or with `--as-recorded` each at its own `after_s`.

**Every sequence is invented**, from the one real status document recorded (its fields
in the hardware test notes; the fixture `running_as_reported_by_h2s`) and what the notes
say the H2S reports. Replace them with the printer messages the front server's log folder
holds: the scenarios' README says how.

`make test-sim` runs the connector (the real `PrinterLink` and the real pinned library)
against it. One test of it, `test_paired_sent_through_every_stage_to_a_finished_print`,
is the whole delivery through the contract's `Relay`, behind the stand-in caller and
reached through an in-process session: the connector offers its pairing code, it is typed
through the relay's `pair`, the token is collected, the sample is sent with `send`, and a
subscription follows the delivery job through `waiting_for_connector`, its collection,
`downloading`, `uploading`, `starting`, `preparing` with each of `whole_print`'s stages of
the preparation (preparing the chamber, homing, cleaning the nozzle, levelling the bed; the
figures from the first, at 0 percent) and `printing` at 27, 50 and 75 percent, to `done`
with `sliced_file_kept`,
the printer free again and the delivery job the user's last print. The job runs inside the
loop's tick (`InlineExecutor`), so the fetch and the upload are each given one second of
both clocks, in which the loop ticks once as its own thread would and syncs the job's
stage; without that second both end within the tick, as on one machine by hand. The suite found two
things the fakes could not: a deadlock in the connector's
handling of the library's log, and that the library's upload loses the end of the file
when the printer speaks TLS 1.3 (the client closes the data connection with the
printer's session tickets unread, and the reset discards what the printer had not yet
read). `printer.py` sets the library's own `unwrap` option, which says the TLS close before
the connection is closed; under TLS 1.3 the whole file arrives at the first
attempt. The library's `unwrap` also waits for the printer's own TLS close, which a P1P is
believed to give only once the connection ends (Fri 2027-01-01: about 60 s, the whole limit of
a silence). So `printer._DataConnection` says the TLS close, ends the sending side alone, and
closes the connection only after the printer's answer, as `Secure::finish` in the Rust
connector does. The size check stays the guard either way. The simulator speaks TLS 1.2 unless a
scenario says `"tls": "1.3"`; which the H2S speaks is on the
[hardware checklist](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).

Most of the suite's time is the library's MQTT client connecting and its certificate being
made. `PrinterLink.disconnect` sends the MQTT DISCONNECT before stopping the library's
network thread, which otherwise sat out its one-second poll in every test.

### The simulated camera

`simulator/camera.py` serves RTSP over TLS on a port the system picks. `SimulatedPrinter(camera={})`, or
`python -m simulator --camera`, opens one beside the printer: its report then holds `ipcam.rtsp_url`
and `lights_report` with both chamber lights off, and `ledctrl` switches them. Its key picture,
`simulator/camera_picture.h264`, is a drawn plate of the H2S's size that a browser can show;
`simulator/draw_camera_picture.py` draws it. `login` is `digest` or `basic`, `listening` false is
LAN Only Liveview off, `serial` another printer's certificate, and `video` one of `pictures`, `described` (its
parameter sets in the description only), `silent`,
`changes`, `late` (a key picture after 1,000 others), `slow` (every byte on its own), `endless` (no key
picture, until the reader leaves), `large` and `other_format`. None of them waits: a test's clock says how
long each arrival took. The module's opening text says which of this was seen at the H2S.

## A printer that cannot be connected to: the connector's half

The connector's half of [the design](../docs/specs/2026-12-07-printer-unreachable-design.md)
and [its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md), built by
[the build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md)'s unit A. The shapes
are the contract's section
[A printer that cannot be connected to](../contracts/connector-relay.md#a-printer-that-cannot-be-connected-to);
the relay's half is [its own section](#a-printer-that-cannot-be-connected-to-the-relays-half),
with the tests of both halves together. Built and tested against fakes and the
simulated printer; every reading of a system tool, of the certificate and of the printer's
answers is believed until the session at the H2S and a calibration run on each system.

### The modules

| Module | What it holds |
|---|---|
| `outage.py` | `Outage`: the outage's facts, fed by the printer library's thread (`attempting`, `failed`, `connected`, `lost`, `heard`, `other_serial`), the run loop (`tick`) and the looking thread (`take_probe`, `take_search`, `followed_to`); `decide`, the case; `report`, the sync's `outage`; `followed`; `OutageSettings`, every interval |
| `observe.py` | `TOOLS`, each system's tools as a believed table; `probe`, the observations of appendix B; `network_facts`; `search` and `addresses_to_search` (a network within `SEARCHED`, 10/8, 172.16/12 and 192.168/16, or `Tools.searched`, which only the simulated printer's tests set to the loopback, of at most 1,022 host addresses; else none); `travelling`, the rule of addresses; `digest`, a hardware address as the log holds it; `Tools`, every network piece as an argument |
| `last_connection.py` | the file of the last connection, `last-connection.json` in the connector's home: `load`, `save`, `refreshed` |
| `certificate.py` | `read`, a reader of a certificate's DER form (the subject's and the issuer's common names, the SHA-256 of the public key); `CheckedContext`, the serial check; `OtherSerial`, an `ssl.SSLError` |
| `connection_change.py` | `read` (the sync answer's `connection_change` checked against the contract), `Changes` (the change held, its results, the access code kept `pending`) |
| `looking.py` | `Looking`, which ties them together and runs the work on its own thread (`LookingThread`): the file of the last connection, the announcement, the probe and the search, following, a change; `snapshot_keys`, the sync body's keys; `Listener`, the announcement on UDP 2021 while an outage lasts |

`run` (`__main__._run_logged`) makes one `Looking` and hands it to the `RunLoop`
(`looking=`); `Both` tells the printer library's facts to `PrinterWatch` and to the looking
alike. The run loop calls `Looking.tick()` at each of its ticks, before the sync's backoff,
and adds the new keys to every sync body (`RunLoop._with_new_keys`): `boot` and `os` from
telemetry, and `printer.address`, `printer.found_by`, `printer.found_age_s`, `outage` (only
while `state` is `unreachable`), `followed` and `connection_change` from the looking. A
change of `Looking.news()` (a case, a following, a result) makes a sync due at once, held
sync or not. They go to every relay, whatever it lists: a relay of before drops the keys it
does not know.

### The case

`outage.decide(last_reason, login, probe, other_serial_end)`, in the order of
`outage.CASES`. `failed('access_code')` decides at once; any other reason waits for the probe
it calls, so a case is never decided from a try and an earlier probe. Two readings of the
design are this module's: "the computer's network is unchanged" (`other_device`,
`no_answer`) holds unless the probe read a change, since `connector_computer_moved` takes
every probe that did and appendix C gives `no_answer` where the router is not read; and
`other_device` by another serial number needs no file of the last connection, while by
another hardware address it does. `connected_no_status` is a login the printer accepted
with no message for `no_status_s`. `rejected_age_s` counts from the last rejection of the
outage, as the plan decided.

### The rhythm

| Setting of `run` (help hidden) | `OutageSettings` | Default |
|---|---|---|
| `--probe-seconds` | `probe_every_s` | 600 |
| `--search-after-seconds` | `search_after_s` | `60,120,300,600` |
| `--search-every-seconds` | `search_every_s` | 1800 |
| `--no-status-seconds` | `no_status_s` | 10 |
| `--last-connection-seconds` | `last_connection_every_s` | 60 |
| `--port-seconds` | `port_limit_s` | 5 |
| `--search-port-seconds` | `search_limit_s` | 1 |
| `--address-try-seconds` | `address_try_s` | 15 |

A probe falls due at the outage's first failed try, at a change of reason and every
`probe_every_s` after the last one ended. A search falls due at each of `search_after_s`
into the outage, then every `search_every_s`; one that falls due while the case is not in
`outage.SEARCHED_IN` waits, and runs once when a probe concludes one that is. One with no
address to look at (`addresses_to_search` empty) is passed by and reported nowhere
(`Outage.take_search(None)`): the last search stays the one reported. The followed
printer's notice lasts `followed_for_s`, 24 hours. The outage begins at the connection's loss
or at the first failed try, and ends at the printer's next message.

### The tools of each system

`observe.TOOLS[os]`, `os` as telemetry names it (`Windows`, `macOS`, `Linux`): `ping` (one
echo, 2 s; Windows counts only `TTL=`), `neighbours` (Linux `ip neigh show`, Windows `netsh
interface ipv4 show neighbors`, both read only in a reachable standing; macOS `arp -n`, which
has no standing, read only when the ping was answered or, for the file of the last
connection, written at a working connection and at `pair` without a ping, when the printer has
just answered: `network_facts(..., printer_answered=True)`), `network` (`ip -o -4 addr show`,
`ipconfig`, `ifconfig`) and `route` (`ip route show default`, `route print -4`, `netstat
-rn -f inet`). Every row is believed; its recorded output is
`connector/tests/fixtures/tools/<os>/`, written by hand
([its README](connector/tests/fixtures/tools/README.md)). A calibration run on each system
replaces the fixtures with what the tools printed and corrects the row, never the code. The
computer's own address is a UDP socket connected toward the printer (nothing sent). macOS's
block is asked of `system_check` only for a `no_route` that came at once (under a second).

### The serial check

`certificate.CheckedContext` wraps every SSL context that carries the access code: the
printer library's MQTT client (`paho._ssl_context`) and its file-port client
(`ftps.context`), replaced in `PrinterLink._check_serial`; an access code's own login
(`connection_check.mqtt_login(context=)`); and the connection check's `tls`, `login` and
`file_port` steps when the serial number is known (a failure is the `tls` step with reason
`serial`, and its own sentence). Its `wrap_socket` finishes the handshake and checks the
certificate's common name against the serial number before handing the socket back; a
mismatch closes the socket and raises `OtherSerial`, inside the library's own connect, so no
byte after the handshake is sent and paho's swallowed callbacks cannot skip it. Each check
that passes is `printer_certificate` (`Looking.certificate`), its `issuer` passed through
`certificate.reduced_issuer`: every place the issuer's name holds the configured serial number
or the certificate's common name (5 characters or more, any case) becomes `<serial ending
XXXX>` and the connector's own log line adds "(reduced: it held the serial number)", so a
self-signed certificate never sends a whole serial number
(`connector/tests/test_connector_certificate_line.py`, with the simulated printer's own
certificate); one that fails at the standing connection feeds
`Outage.other_serial`. `observe.read_certificate` is the search's: the handshake, the
certificate, the close.

### Following

`Looking._follow(address, found_by)`: the settings' `printer_ip`, `printer_found_by` and
`printer_found_at` written (`config.save_config`), `PrinterLink.move_to` (the connection made
again there, `PrinterWatch.moved` naming the new address), `printer_followed`, and the
screen's line, the design's sentence word for word: "The printer's IP address changed from
192.168.1.40 to 192.168.1.57 at 2:16 pm. PenguinSlicer found the printer by its serial number
and reconnected." `printer_found_by` (`entered`, `searched`) survives a restart in the
settings, so `found_by` and `found_age_s` do too.

### A connection change

`Changes.given(answer['connection_change'])` from every sync answer (`RunLoop._take_change`):
a change of another shape is not taken (a `note` `connection_change_unread`, once); an `id`
seen in this run is not taken again; the access code is added before anything else to
`Telling.add_secret` (screen and log file, as `[access code]`), `Telemetry.add_secret` and
`PrinterMessages.add_access_code`. A change naming another serial number is
`not_this_printer` for each value. The address is tried first
(`observe.read_certificate` for `address_try_s`), then the access code, at `PrinterLink.ip`
(`connection_check.mqtt_login` with `CheckedContext`): `LoginRefused` is `rejected`, any
`OSError` (no port, no answer, another serial) `pending`. A `pending` code is tried again
when `Outage.take_answered()` says the printer answered (a rejected or accepted login, a
message). `Changes.report()` is the sync's `connection_change` until `Changes.synced` sees a
sync answered `200` with every result final, and in any case for
`OutageSettings.change_kept_s` (`connection_change.KEPT_S`, 600, the relay's
`connection_change_hold_s`) after the last result became final: during a deploy that sync
may be answered by a relay that does not hold the change. Once every result is final the
change's values are forgotten (`Changes._finished`) and its results kept in `Changes._kept`
for that time; a change given again under a seen `id` in that time is named again with them,
the time starting again, and never tried again (`Changes._given_again`). Each step is the
event `connection_change`.

### Events

The five events of the contract, in the connector's `telemetry.EVENTS`, the relay's
`telemetry.EVENTS` and `relay/tests/fixtures/telemetry/events.json`, each kept from a paired
connector only: `printer_probe`, `printer_certificate`, `printer_followed`,
`printer_follow_refused`, `connection_change`; and beside them `printer_values_given`
(`info`, not before pairing, field `ask`, a text: the connector answered an ask for a
printer's three values, [The three values](#the-three-values)), an event of both halves'
tables. Each of the six, and `printer_connecting`, carries `printer` beside its fields when
the connector names one (`PRINTER_EVENTS` of each half). `printer_connecting`'s `found_by` gains
`entered` and `searched` on the relay's table. The three abilities `connection_change`,
`connection_value_access_code` and `connection_value_address` are in `abilities.OURS`.

### The printer's model

At each connection `PrinterLink` publishes `printer.MODEL_QUESTION` (`get_version`) and reads
the answer by `printer.MODEL_ANSWER` (the `ota` module's `product_name`, "Bambu Lab "
dropped): believed for every model but the H2S, from OpenBambuAPI's account; a calibration
run changes the two tables. The answer was seen once on the H2S, Sun 2026-12-13, in the hosted
log (module `ota`, `product_name` "Bambu Lab H2S"). The snapshot's `printer.model` is then that
model, and the sync entry's `model` the short form ([The printer connector's own
computer](#the-printer-connectors-own-computer)); the listener's announcement is taken only
when the certificate at the announced address passes the serial check (`Looking._announcement`,
`test_an_announcement_alone_moves_nothing`), a handshake made only when the model
would change or the address would be followed. The printer's name on the page is the one a
user typed, never an announcement's.

### The simulated printer

`SimulatedPrinter` gains `certificate_serial` (its certificate's common name, its own serial
number by default, as the connector's serial check needs), `host` (127.0.0.2 stands for a
second address), `status_port_late` with `open_status_port()`, `move_to(host)`,
`set_access_code(code)` and `announce(port)`. A silent port cannot be made on the loopback;
refused ports stand for it there, and the fast suite's fakes (`outage_fakes.FakeNetwork`)
play silence.

### The tests

| Test | What it holds |
|---|---|
| `connector/tests/test_connector_cases.py` | each case from its own observations, the order, an observation not read, a rejection then silence |
| `connector/tests/test_connector_probe.py` | each system's tool output, the probe against the file, the probe's and the search's rhythm |
| `connector/tests/test_connector_last_connection.py` | the time across a restart, `pair` writing the file, a home of before |
| `connector/tests/test_connector_serial_check.py` | no access code before the check on either port, the socket closed, the certificate's reading |
| `connector/tests/test_connector_search.py` | the search sends only the handshake, another serial never followed, an announcement alone moves nothing, following |
| `connector/tests/test_connector_connection_change.py` | each result, `pending` tried first, another printer not tried, a wrong value never kept, the access code in nothing passed on, the path through a sync |
| `connector/tests/test_connector_incident.py` | the incident of Sun 2026-12-06 minute by minute |
| `connector/tests/test_connector_run_wiring.py` | `run`'s wiring, the hidden settings, the model asked |
| `simulator/tests/test_simulated_outage.py` (`make test-sim`) | following to a second address after a late start, a new access code, a login with no status, the announcement |

`connector/tests/conftest.py` gives every connector test tools that read nothing and a
listener that binds nothing, unless the test gives its own.

## Tests

```
make -C delivery install          # uv sync
make -C delivery test             # the fast suite: no socket, no real waiting; on half the
                                  # machine's processors, or WORKERS=<n> (test-parallel is the same)
make -C delivery test-repeat      # ten runs in a row, each in a new random order
make -C delivery coverage         # branch coverage per module
make -C delivery test-properties  # the random sequences: before a commit, and by reviewers
make -C delivery test-sim         # the connector against the simulated printer
make -C delivery test-upstream    # the upstream check (the library, and test-sim)
make -C delivery test-together    # the together run on real threads and a fake clock
make -C delivery test-uv          # connector.py with the installed uv, over loopback
```

The fast suite opens no socket and never waits on the clock: the relay takes a `clock`
and the connector's run loop a `clock`, a `sleep`, a `rand` and a `stopping` event. The
relay is called through its calls and `connector_app`'s test client or, for the connector's
real `RelayClient`, through an in-process session. `tests/link_faults.py` is that session
with faults, its shop (`Shop`) the contract's `Relay` of a `service_fakes.Bench` (its
round every five seconds of the shop's clock, the page's own limits out of the way) with
the connector pairing as the contract says: every exchange (pairing, sync, download,
acknowledgement, start gate) meets each of timeouts, late answers, resets, DNS and TLS
failures, 5xx, 429 with and without a hint, web pages, truncated and wrongly shaped JSON,
duplicates, slow answers, broken downloads, outages of seconds to hours, flapping, and
restarts of the relay (a deploy: `Bench.restarted`, a new `Relay` on the same store) or of
the connector between any two exchanges; Hypothesis runs random sequences of faults on both
links. Its connector is a process of its own ([The harness](#the-harness)), as it is in every
test of both halves here but that of the connector as released and, with the Python connector,
the random sequences. A report's `sequence` is checked to rise within each relay process; across a
restart the relay goes on from the record's, which the contract allows to be lower.
`tests/test_start_decided.py` plays [How a start is decided](#how-a-start-is-decided) on
the same path: the reviewer's sequences one by one, a restart of the connector, of the relay
and of both at each point between the gate and the settling, then random sequences; it
scales the settings of that section down so each sequence runs in a fraction of a second.
`tests/test_connector_relay_contract.py` holds both halves to
[the connector and the relay](../contracts/connector-relay.md) on the same path: a shop's
connector, a process, pairs and prints one delivery
job while every exchange is recorded, and its offers, syncs, start gate's ask and
acknowledgement, and the relay's answers, have the keys of the contract's examples; the
reports a connector's process sends have the examples' shapes, as has a request of the Python
connector's `Telemetry` with every event of the examples; and the relay takes the example as it stands; and the routes headed in the contract are the
relay's url map, and no other.

**The property tests are not in the fast suite.** The three of them (the two random ones
of `test_start_decided.py` and the random faults of `test_link_faults.py`, marker
`properties`) run 260 random sequences, each test in about 25 s on a busy machine (Wed
2026-12-23), so `make -C delivery test-properties` runs them, each in a worker of its own, before a
commit and in every review. The fast suite keeps, in `tests/test_fixed_sequences.py`, one sequence written out by
hand for each of nine known faults (its docstring names them), run through the same
functions with the same invariants. Eight of the nine (G2, G4, G9, G12, G13, N1, N2, N7) are
caught by the random sequences as well, as seen on Wed 2026-12-23 with each fault put back.
The fast suite alone catches the other: N3 (a hold rebuilt from a `sending` note claims the
command went), so with it put back `make -C delivery test-properties` passes. Which sequences are
drawn follows from the text of the property tests, so a change to one can change this list.

**A real bug fails the properties target within about a minute** on a machine that is not
busy. A failing sequence is reported as it was found, never shrunk (`PROPERTY_SETTINGS` in
`tests/link_faults.py`). The target, three tests on three workers, has no limit of time: on a
busy machine it takes longer and says the same.

**What the random sequences cost** is the relay's answers: each sequence plays some seventy to
a hundred and fifty syncs, one for each second a delivery job is being taken, against the real relay. Three
things keep them cheap. The Python connector runs in the test's own process
(`tests/harness/in_process.py`, chosen by `tests/conftest.py`); the Rust one is a process here too.
The relay copies its records with `records.copied`, not `copy.deepcopy`, about forty times a sync.
And each sequence runs `on_one_chunk` (`tests/harness/python_build.py`): CPython maps and unmaps a
piece of its stack at every call made at the edge of one, which had been a third of the time.

The three property tests hear the printer through the connector's own `PrinterLink`, over
`ShopLibrary` in `tests/link_faults.py`: a stand-in for the printer library that merges
status documents, keeps the last connection's picture over a reconnect and sends only
partial documents until the printer's whole one arrives. Their faults: a printer slow to
show the print or never showing it, left-over ends with our name, reconnects, quiet
streams, outages, someone starting a print at the printer while it is off the network,
link faults, stop-following, a cancel, a resend, a connector dying anywhere or on the way to
the start command, a damaged note, a start command that raises, a relay restart.
`check_start_path` in `tests/link_faults.py` holds their invariants, read from the
printer's own truth and from what each party was told: one start command per file, none
while a print is going on or an earlier start command is unsettled, across restarts of
either half or both; every start command and every ask of the start gate on a whole,
fresh picture of a free printer; no final state without evidence (`done` only for a print
shown, "not started" only for a file never sent a start command, "refused" only for one
the printer did not take, "did not start" only for one it never printed); no sentence
claiming a start that did not happen (`printing` and `delivery.cancel_too_late` only after
a start command); no hold past `START_SETTLE_SECONDS` of whole, fresh pictures after the
gate; nothing after a final state. Each test gets its own app, temporary directory and
fake clocks; pytest-randomly shuffles the order.

**No test passes or fails by how long it took, and none can hang.** The machine's load changes
how long a run takes and nothing else. A test over `slow_test_s` (`pyproject.toml`, 5 s) passes
and is named at the end of the run, on a line that begins `SLOW:`. A test that is stuck is ended
by three layers, none of which times it. First, from outside the test,
`test_support/slow_and_stuck.py` watches each test of every target that runs pytest and fails the
one in which, for 60 s, nothing could run, neither in the test's process nor in one it started, or
which has used 900 s of processor time; the failure says what the test waited for and shows every
thread. Waiting for a processor is not counted, so a busy machine brings neither nearer. Second, every sleep a test injects into the connector (the run loop's, the
configuration wait's, each command's) is bounded by `conftest.py` with
`connector_fakes.SleepBound`: past two days of simulated time (`SLEEP_LIMIT_SECONDS`) or
100,000 calls (`SLEEP_LIMIT_CALLS`) the test fails
with `SimulatedTimeExceeded`, which names the function that was sleeping. The run loop's
`sleep` is a property under the tests, so a sleep a test assigns after the loop is made is
bounded too. Third, the fake clocks of both halves count their steps and fail past
1,000,000 (`CLOCK_STEP_LIMIT`), so a loop that moves simulated time cannot grow without limit (the connector's
clock keeps every sleep in `slept`, which is then at most that long). The shop of
`tests/link_faults.py` bounds its connectors' job threads to twelve simulated hours
(`JOB_SLEEP_LIMIT_SECONDS`). A wait on a real thread or event has no limit of its own
(`event.wait()`, never `event.wait(10)`), and the limits printer delivery itself puts on a real
wait, a socket's, the printer library's, a thread's end at a stop, are out in the suites
(`test_support/no_real_limits.py`): what a test waits for comes, however late, and a limit is
tested by the clock a test moves or by a limit of 0. A start path that waits for ever fails in
under a second.

A new test with threads or processes in it is tried by `make -C delivery test-late TESTS=<files>`:
three runs, each with the threads late in another way
([test_support/late_threads.py](../test_support/late_threads.py)): a new thread begins late, whoever
started it goes on late, and each hand-over between two threads takes a random moment. A test that
reads something before it is done fails there at once, on any machine. Without `TESTS` it runs the
whole fast suite and the simulator's tests so.

When running a regression or anything that might hang by hand, bound the process that
would hang, not a wrapper around it: run pytest straight from the project's environment
under a memory limit, for example
`prlimit --as=2000000000 delivery/.venv/bin/python -m pytest ...`. A test that hangs is ended
by the plugin.

### No test waits on the wall clock

A test never sleeps and never waits a number of seconds; time passes through a fake clock
the test moves, and a test waits on an event, never on a duration
([the plan's standing requirement "Tests"](../docs/plans/penguin-slicer-plan.md#standing-requirements)).
[The audit](../docs/orchestration/guides/sleep-audit.md) of Fri 2026-11-27 found six tests
that broke the rule; all six now run on the fakes below.

`tests/wall_clock.py`'s `GUARD`, installed by `conftest.py` as pytest loads it (before
any test module is imported, so a name a test file imports from `time` at its top, `from
time import sleep`, is the stand-in too; a call made while the tests are collected fails
the first test) and checked after every test of every suite (the fast suite, `test-properties`, `test-sim`,
`test-upstream`, `test-together`), fails a test with `This test waited on or read the wall
clock`, naming each call, the line of printer delivery that made it, the test's own line
that led to it and the thread:

- `time.sleep` and `time`'s clocks (`monotonic`, `time`, `perf_counter`, `clock_gettime`
  and the `_ns` form of each) are replaced by stand-ins; the CPU clocks (`process_time`,
  `thread_time`) count work, not the wall clock, and are not. A call from
  printer delivery's code or its tests (any file under `delivery/` outside `.venv`) is
  recorded, on any thread; such a sleep returns at once rather than waiting. A default
  argument bound to a real clock when its module was imported (`clock=time.monotonic`,
  `wall=time.time`, `sleep=time.sleep`), positional or keyword-only, is swapped for the
  stand-in too, so a test that leaves the clock out is caught; a module imported after
  the guard already binds the stand-in, which `GUARD.uninstall` puts back to the real
  function all the same.
- A `time.sleep` of more than nothing made by a third-party library a test drove (paho's
  own reconnect delay, say) is recorded too, and slept, so the library runs as written. The
  standard library's sleeps (`subprocess` polling a child's exit) and the test tools' own
  (pytest, xdist, Hypothesis, coverage) are left alone.
- A run loop that sleeps on a real `threading.Event` (its default sleep, `stopping.wait`)
  is recorded at each sleep.
- One read of the wall clock is a stamp for people and decides nothing (`STAMPS`): the
  start note's `written_at` (`start_record.save`). It is left alone.
- `asyncio.sleep` (and `asyncio.tasks.sleep`, the same function under its module's
  name) of more than nothing, called from printer delivery's files, is recorded
  and only yields to the event loop (`Guard._asyncio_sleep`); `asyncio.sleep(0)` is a
  yield, not a wait, and is left alone. As built, no code of printer delivery uses asyncio.
- What a thread left running records after its test's check fails the next test's start
  (`GUARD.start`, from the `no_wall_clock` fixture) with `A thread left running after
  <the earlier test> ended waited on or read the wall clock`; what one records after the
  last test fails the session's teardown the same way, checked before the guard is taken
  out. What the test modules record while they are imported fails the first test's start
  with `While the tests were collected, a test module or what it imported waited on or
  read the wall clock`. Both are tested in a pytest of their own
  (`test_the_collection_and_the_end_of_the_session_are_checked`, on the case files in
  `tests/guard_cases/`, whose names match neither `test_*.py` nor `*_test.py`, so the
  suites never collect them). Past `MAX_KEPT` (100) calls in one test only a count is kept
  (`test_a_loop_on_the_real_clock_keeps_only_the_first_calls`).

The time of day is read through methods of built-in types (`datetime.now`, `utcnow`,
`today`, `date.today`) that no stand-in can replace, and through `time.localtime()`,
`gmtime()`, `ctime()`, `asctime()` and `strftime(format)` given no time. So the source is
checked instead: `wall_clock.time_of_day_reads` parses every `.py` file under `delivery/`
(outside `.venv`, `__pycache__`, `dist` and `build`), and
`test_printer_delivery_reads_the_time_of_day_only_in_its_stamps_for_people`, in the fast
suite, fails on any such call that is not in `TIME_OF_DAY_STAMPS`: the simulated printer's
printed lines (`simulator/__main__.py`, `say`) and the relay's by hand
(`together/relay_server.py`, `log`). An
entry whose call has gone fails `test_each_listed_stamp_for_people_still_exists`.

`tests/test_wall_clock_guard.py` makes each kind of call on purpose and takes the record
back. What the guard cannot see is a wait on a real event, condition or socket with a
timeout (`Event.wait(10)`, `Condition.wait_for(..., 10)`, `join(10)`, a socket's timeout,
`select.select(..., 0.2)`, asyncio's timers other than `asyncio.sleep`), code outside
`delivery/`, and what a thread does after the session's last check. Such a wait has no limit
of its own (`event.wait()`, `thread.join()`): one whose event never comes is a stuck test, and
the plugin ends it ([test_support/slow_and_stuck.py](../test_support/slow_and_stuck.py)). The
limits the product puts on such waits are taken out for the suites by
[test_support/no_real_limits.py](../test_support/no_real_limits.py): `STOP_CEILING` of the
together run, `SimulatedPrinter.STOP_CEILING_S` and `WAIT_S` among them. The fakes take a
`ceiling`, none by default, for the fast-suite tests that show what they do when an event never
comes, with a ceiling of 0: `ReconnectGate.wait_for_pending` and `Arrivals.wait_until` raise in
the test; a client left at `ReconnectGate` raises on paho's thread and is kept in
`ReconnectGate.failures`, which the suite's `reconnects` fixture turns into the test's failure;
`together.__main__.joined`, `Serving.stop` and `SimulatedPrinter.stop` fail, naming what still
runs, and leaving a `with SimulatedPrinter(...)` on an exception adds a failed stop to it as a
note (`and then: ...`). But a timed wait used as a sleep, on an event
that nothing sets (`threading.Event().wait(0.3)`), passes the guard: that rule is kept by
review too.

### The fakes for threads and the network

Most of the suite runs on one thread with `FakeClock` (`connector/tests/connector_fakes.py`),
whose sleeps move it, and the shop of faults (`tests/link_faults.py`). For code on real
threads:

- **`ThreadClock`** (`connector_fakes.py`) is a monotonic clock that moves only when a test
  moves it. `sleep(s)` blocks the calling thread until the clock reaches its deadline;
  `event()` makes a `FakeEvent` (`set`, `clear`, `is_set`, `wait`) whose `wait(s)` ends
  when the event is set or the clock reaches the deadline. Given as a run loop's `clock`
  and `stopping`, `stop()` ends the job thread's wait at once with the fake clock never
  moved. By hand, `advance(s)` wakes every thread then due before it returns, and
  `wait_for_waiters(n)` waits for the event "n threads have reached their wait". In turns
  (`in_turns=True`), the threads that `join()` (and `leave()` when they end) move it
  themselves: when every one of them waits on it, the clock jumps to the earliest
  deadline, so a thread busy in a socket holds time still. No wait has a limit of
  real time; a `ceiling` (`FakeClockStuck`) is for the tests of this clock alone.
  `connector/tests/test_connector_fakes.py` tests it.
- **`ReconnectGate`** (`simulator/tests/network_fakes.py`) takes over paho's reconnect
  delay for every test of the suite against the simulated printer (its `conftest.py`): an
  MQTT client that lost its connection waits until the test calls `release()`;
  `wait_for_pending(n)` waits for the event "the library noticed the drop". One `release()`
  lets exactly one reconnect through, whenever the client comes. A client being stopped
  (`_thread_terminate`) or disconnected (`_state` `MQTT_CS_DISCONNECTING` or
  `MQTT_CS_DISCONNECTED`) leaves the gate at once, without a reconnect and without using
  up a release: at its arrival when it is stopped already, and otherwise only on the wake
  (`_wake`) that the gate's own `loop_stop` and `disconnect` give it. A client still
  waiting at the ceiling (`CEILING`, 10 s) fails the test, whatever its state by then (one
  found stopped with no wake since it came among them), and never goes on as after paho's
  own delay. **`Arrivals`** waits on the printer
  library's message callback (PrinterLink's `on_document`): only a wake from the callback
  counts. With `drop_mqtt()` and `step()` of the simulated printer, a test writes down
  messages, drops and reconnects in the order it wants. The gate replaces paho internals
  (`Client._reconnect_wait`, `loop_stop`, `disconnect`, and reads `_thread_terminate`,
  `_state` and `_ConnectionState`); `ReconnectGate.check_paho()`, run by `install()`, fails
  with a `RuntimeError` naming each one a paho release no longer has.
  `simulator/tests/test_network_fakes.py`, in the fast suite, tests the gate's check, its
  rules on a stand-in for paho's client (one release gives exactly one reconnect; each of
  the three conditions of being stopped lets a client leave at once; a client stopped
  while it waits leaves on the wake; one stopped with no wake fails at the ceiling; the
  ceiling fails), the installed `disconnect` and `loop_stop` each waking a real paho
  client that waits at the gate, the simulated printer's failing stop, and
  `Arrivals`' rule that a predicate turning true with no callback does not count.

The six rewritten tests:

| Suite | Test | Now |
|---|---|---|
| Fast | `TestStoppingWithAJobInFlight`'s two tests (`test_connector_run_loop.py`) | The job thread runs on a real worker thread with the loop's default sleep on a `ThreadClock` event; the test waits for it to reach its wait, then calls `stop()`, and checks the fake clock never moved |
| `test-sim` | `test_a_reconnect_with_no_new_document_keeps_the_old_age` | Drop, wait for the client at the gate, five minutes on the fake clock, release one reconnect, then the printer hears the pushall and answers nothing |
| `test-sim` | `test_the_simulated_printer_runs_on_its_own_and_plays_a_print` | `simulator.__main__.run` takes a `clock`; each round the test waits for the simulator to reach its wait, moves the clock a step (3 s), and waits for that round's document to arrive |
| `test-together` | The two tests of the together run, marker `threads` | `together.__main__.run` takes one `clock` for the relay (through `RunClock`), the connector and the page: `RealTime(speed)` by hand, a `ThreadClock` in turns in the tests, with the connector's job thread taking part through `TakingPart` and the connector's loop sleeping on its own `stopping` event of that clock; the loopback server stops on an event (`Serving`), not on socketserver's half-second poll, and `test_the_loopback_server_stops_at_once_when_woken` pins the wake. A third test reaches the run's deadline on the fake clock. A fourth, `test_a_job_thread_busy_on_the_printer_holds_the_run_still`, holds the job thread in an upload on an event it controls and checks that the caller and the connector's loop both wait, that three threads take part (`ThreadClock.taking_part()`) and that the clock has not moved; and that none takes part once the run ends. It fails when any of the three parties does not join or the job thread does not leave |

Each of the six still fails when what it pins is broken by hand: a `stop()` that does not
set its event (the two fast-suite tests fail at the fake clock's ceiling), a reconnect that
makes the old report fresh (the age reads 0, not 300), a simulator that never steps
("the print never finished").

`connector/tests/hardware_smoke.py` starts a real print on a real printer and is never
collected (`make hardware-smoke`).

### The harness

`tests/harness/` runs a connector as a process of its own and plays the clock, the relay's
transport and the printer to it, so that one set of tests holds the Python connector and the
Rust one. The process says and hears one JSON object a line on its standard output and input:
the wire, fixed in
[the plan of the Rust connector](../docs/plans/2026-12-23-rust-connector-plan.md#the-wire).
Such a test shows what a test of the run loop in pytest's own process cannot: a connector that
is killed leaves only its files behind, and whatever it does is seen only from outside.

| File | Holds |
|---|---|
| `wire.py` | The harness's end of the wire, on Python's standard library alone, since the Rust project's tests use it too: `Process`, which starts a connector, sends it commands and answers its questions, the guard that ends a silent one after `guard_s`, which has no limit unless a test gives one, and `last_words`, which `tests/conftest.py` adds to a failed test: how each of its connectors stood, their last 40 lines both ways, and the machine's load |
| `python_build.py` | The Python test build: the real run loop, relay client, settings file, note of a start and `PrinterLink`, over the wire |
| `connector.py` | `Connector`, one such process started from its settings folder, with the session its requests go through and its answers to the printer's questions; `Messages`, the printer's side of its connection |
| `network.py` | `Network`, what the connector finds on its network when a test turns the looking on |
| `in_process.py` | `InProcess`, a `Connector` with no process: the Python test build called where the wire would carry a line, for the random sequences only. A death unwinds its code instead of ending it. `test_harness.py` runs one sequence of each kind through both and compares every request, look at the printer and word of the relay |
| `process_shop.py` | `ProcessShop`, a `Shop` whose connector is a `Connector` |
| `recording.py`, `examples/` | Whole recorded exchanges, and what records and plays them |

**Which connector runs** is `PENGUIN_TEST_CONNECTOR`: `python`, the default, or the path of a Rust
test build.

**A test** makes a `ProcessShop(tmp_path)` and uses it as a `Shop`. The connector dies when
anything the harness runs for it raises `ConnectorDied`: the process is killed there, its question
unanswered, and the shop starts another in the same folder. `points=` names the kill points
to stop at and `at_point(point, action)` what to do at one; `seconds=` scales the settings of
time; `save_note` leaves a note as an earlier process would have. A test reads the connector's
state in its folder, on the relay, at the printer, or in what it last told the relay (`synced`).
There is no way to look inside it. `second_connector()` starts another with the same pairing.

**The other tests of both halves** each start a `Connector` in a world of their own: the
orderings, and the files `tests/test_*_together.py`. A test reads what the connector knows in its settings
(`settings`), its last sync (`synced`), and the answers that reached it (`answer('sync')`, `answer('pair')`). Three
things are off unless a test asks for them when it makes the `Connector`:

| Asked for by | Turns on |
|---|---|
| `held_sync=True` | An idle connector's held sync, sent at the command `held` |
| `reports={…}` | The connector's reports and the printer's messages it passes on |
| `network={'os': 'Linux'}`, with `answers=Network(…).answers()` | The looking at the network, and connection changes |

A test plays the steps of a connection to the printer through `Messages.more`: a try, its failure, a loss
with its reason, a message as its bytes. With `silent` the printer says nothing else.

**The guard that looks for secrets** ([`tests/secret_guard.py`](tests/secret_guard.py)) reads every line a process writes, every
report it sends and every message of the printer's it passes on.

**The printer's replies.** The stand-in printer replies to a stop and to a warning answer with the
`result` in `shop.printer.reply` (`SUCCESS`; None for no reply), as a message of its report a moment
later, in the form the H2S was seen to use. What the printer does about a warning answer is the test's
to say (`Warned` in `tests/test_warning_answer_together.py`).

**What it costs.** One Python with the connector imported starts at the first process of a test
run and forks each connector from itself: about 0.1 s once, then 2 to 4 ms for each connector and
0.05 ms for each question or command. The tests of `test_start_decided.py` take about 1.7 times
as long as with the run loop in pytest's process (8.8 s against 5.1 s on a quiet machine), and the
orderings and the together tests about 1.6 times (22 s against 14 s on a busy one). That Python and every process it forked end
with the test run, and `tests/conftest.py` ends the ones a test left.

**When the wire changes, or what a connector asks changes,** `test_harness.py` fails at the
recorded exchange that differs. Read the difference, and when it is meant, record the exchanges
again with `.venv/bin/python tests/harness/recording.py` in `delivery/`. The ids and times of the relay's
answers change with each recording.

**The Rust test build** passes the same tests as the Python one.
`delivery/connector-rust/scripts/harness.sh` builds it and runs `tests/` with it, as the build workflow
does on a Mac and on Linux; `PENGUIN_TEST_CONNECTOR=<its path>` in front of any test command here does
the same. `test_moving_by_hand.py` runs only then: one settings folder used by one connector, then the other,
then the first again, each making a print, at rest and with a start whose outcome is not known at each
change. `test_words.py` reads the sentences in the Rust connector's source with either.

**Planted faults.** `chosen_connector('skip-the-note')` is the connector without the note written
before the start command. The wire's section
[Planted faults](../docs/plans/2026-12-23-rust-connector-plan.md#planted-faults) lists them all;
`CAUGHT_BY` in `test_harness.py` names the tests that must fail with each, and runs them. A rule of
starts, stops or warning answers that gets its test here gets its fault there too.

## Before trusting it at the H2S: what the session at the H2S must confirm

Every printer sequence here is invented from one recorded document. A session at the real
H2S, with a paired connector running so that every message the printer sends reaches the
front server's log folder but those left out as unchanged
([Printer messages](#printer-messages)), settles these. The
owner's side of it is the checklist [The session at the H2S](../docs/guides/session-at-the-h2s.md);
this list is what an agent reads from the log folder afterwards, each a calibration run:

- [ ] **The nozzle and the filament sources** (PR-13, PR-14): which of the two believed forms
      the H2S sends for its nozzle (`nozzle_diameter` and `nozzle_type`, or
      `device.nozzle.info` with the extruder's `hnow`), the exact value of its diameter, and
      whether its type names the flow; whether it sends the AMS whole or in parts, its
      `tray_now` after a start from a slot and from the external spool with the AMS loaded,
      and which of `tray_exist_bits` and `ams_exist_bits` moves when a spool is taken out;
      `vt_tray` or `vir_slot`. Each finding corrects a row of
      [the relay's reading](#the-nozzle-and-the-filament-sources-the-relays-reading).
- [ ] **That a print starts from the slot the start command names**, and from the external
      spool when it names none: a `filament_source_not_used` line in the log says it did not.
- [ ] **That a file can be removed just after its print** (PR-12), and what the printer
      answers: `file_removed` reports with `outcome` `removed`.

- [ ] One whole print, one print stopped on the screen, and one paused by hand, each read
      from the log folder (`make printer-messages`); make scenarios of them in
      `simulator/scenarios/` as its README says and run `make test-sim`.
- [ ] **Whether the H2S sets `print_error` while a print is paused** (filament run out,
      door open, paused by hand), and whether it sets it for a moment while it keeps
      printing. The connector reads either as waiting for a person, never as an end; if the
      H2S instead goes to `FAILED` for something a person can clear, the job ends `failed`.
- [ ] **What an idle H2S reports for `stg_cur`** (255, -1, or the last print's stage) at
      power-on and after a stopped print (after a finished one it was -1, with `FINISH`,
      seen Sat 2026-12-05, read as no stage), and what it reports in the
      first seconds after a start command (the port read `IDLE` with a heating stage as a
      print beginning; now `IDLE` is no print whatever the stage, so the start wait simply
      goes on until `PREPARE` or `RUNNING` arrives). Any `gcode_state` it sends that the
      table does not list refuses every send (`delivery.printer_state_unrecognised`) and
      must be added to `PRINTER_VALUES`.
- [ ] **That the H2S accepts a start from its finished and failed states without anything
      being cleared at the printer first**, and how long `gcode_state: FAILED` and
      `print_error` stay after a print is stopped on the screen. A printer whose last print
      ended is treated as free; if the H2S refuses a start until its screen is cleared, the
      remedy sentences of `delivery.print_failed` and `delivery.print_ended_while_waiting`
      change to say so; and whether the stop sets one of the cancelling codes
      (`faults.STOP_KEYS`), as [How a print ended](#how-a-print-ended) believes.
- [ ] Whether a paused H2S keeps sending status documents (if not, a paused print shows
      stale after 60 s, `PRINTER_QUIET_SECONDS`), and what it does with a start command
      while it is printing.
- [ ] **The first documents after a start command, one by one** (after a finished print,
      after a print stopped on the screen, from power-on): does `subtask_name` change in
      the same document as `gcode_state`, or before it, and how long does the previous
      end stay? Do `print_error` and the HMS entries of the last print clear, and when?
      This sets `LEFTOVER_END_SECONDS` (2 min) and checks the end rule of
      [How a start is decided](#how-a-start-is-decided).
- [ ] **How long the H2S takes to show the print after the start command**, for a small
      file and the largest the Popcorn Penguins print. It sets `START_SLOW_SECONDS` (60 s, when the
      stage becomes `start_not_shown`) and `START_SETTLE_SECONDS` (5 min of fresh reports
      without the print before "did not start" and before another start can go), which
      must stay well above it.
- [ ] **Whether the H2S sends whole status documents or only the fields that changed**,
      what the first document after a connect is, and how long its answer to a request
      for a whole report takes. A picture without the main state waits for a whole one.
- [ ] How often an idle H2S sends status documents on its own, and that it answers a
      request for a whole report every 10 s (`REPORT_REQUEST_SECONDS`) for ten minutes
      (`PRINTER_WAIT_SECONDS`) without complaint; and how old its last report may be
      (`FRESH_REPORT_SECONDS`, 15 s).
- [ ] Unplug the printer's network between the end of the upload and the start for two
      minutes, then plug it back: the page shows `waiting_for_printer` and a cancel works.
- [ ] What the H2S reports after it is switched off mid-print and on again (if it offers
      to resume, the job is already `failed`, `delivery.print_vanished`, after two minutes
      (`PRINT_VANISH_SECONDS`) of idle reports).
- [ ] The codes for filament run out (believed `07008011`) and for an open door while
      printing (believed `03008042`; idle, the door was seen as the health report
      0300-9600-0003-0001 on Sat 2026-12-05), and the field that carries each (believed
      `print_error`, `printer_reading.FAULT_FIELDS`). A stop on the screen was seen that day:
      `FAILED` with `print_error` 0, then `0300400C` 4.6 s later ([How a print
      ended](#how-a-print-ended)); `0500400E` is still believed. Each is a table of the
      relay's: a reading of the log corrects data, not code ([the record of what the H2S
      sends](../docs/orchestration/printer/h2s-messages.md)).
- [x] That the H2S stops a print on Orca's form of the stop message (`printer.STOP_FORM`),
      and what it answers: seen on Sat 2026-12-05 while it printed (`result` `SUCCESS`); a
      stop while it prepares or waits for a person is still to be seen. The plain form was
      seen refused the same day (`result` `FAIL`, `reason` `ERROR COMMAND`), and the relay
      reads the answer
      ([The print stop](#the-print-stop)).
- [ ] The TLS version on port 990, and whether a whole file arrives. The connector gathers the
      version itself: `upload_done`'s `tls_version` is the upload's data connection's, and
      `printer_connected`'s that of the status channel, so the relay's log of the session
      holds both.
- [ ] The format of the `LIST` lines and the size listed for an uploaded file.
- [ ] The H2S's answer to a delete for a file it does not have. The connector takes a `550`
      that says there is no such file ("No such file", "not found", "does not exist") as
      that answer and logs that the file was not on the printer; any other answer, such as
      `550 Delete operation failed.`, is logged as a warning that the removal could not be
      confirmed, with the answer.
- [ ] A print shows its stages in order and `remaining_min` is minutes.
- [ ] A cancel during the upload removes the partial file from the printer's list.

**What a print started by the connector needs.** A running connector passes on the
messages of every print, also one started some other way (from the printer's screen, or
from Bambu's own slicer), which is what the simulated printer needs. The lines above about
what the H2S reports after a start command need a print started by the connector, and
every line needs a relay the connector can reach, the connector's `run` command and, for
that print, a sliced file to send. `pair` needs the address with `--backend`; the
connector has none of its own. Two relays can be
started by hand. The local one of [Try it on one machine](#try-it-on-one-machine)
(`uv run python -m together.relay_server`), the contract's `Relay` behind the stand-in
caller, binds 127.0.0.1 only, over plain HTTP, and signs every request in as one user, so
it is for tests on one machine only, with the relay and the connector on the same computer;
it must never be given a network address, since anyone who reached it could start a
print. The other is the front server, which runs the relay behind its own sign-in (on one
machine, its development identity, which signs in a made-up user)
([the front server's details](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)):
the joined suite runs it with the connector on the same machine. A connector reaching it from
another computer, with the front server started with `--host` on the printer's network
and the connector paired with `--backend`, has not been tried; hosted, it is
phase 3's. For the session the front server runs on the connector's computer, listening on
127.0.0.1, or on a Mac the connector's Windows computer reaches through an SSH tunnel to
that Mac's 127.0.0.1. The front server started with `--host` on the printer's network
needs no tunnel, but with the development identity it signs in whoever opens its address,
so anyone on that network could pair, send and unpair while it runs: that is left to the
owner, for a network with nobody else on it, and is not recommended. The three ways were
written as a walk for the session at the H2S, now replaced by
[the owner's checklist](../docs/guides/session-at-the-h2s.md),
and tried against the simulated printer (batch printer-h2s-session-walk,
[its record](../docs/orchestration/printer/records/printer-h2s-session-walk.md)); the
walk's steps are superseded, since it was written around a command that saved the printer's
status on the connector's computer, which is gone. The printer messages show what that
command could not: whether the H2S sends whole documents or changed fields, and how often
it repeats an unchanged one. A sequence of them becomes a working scenario only once its
print's name is replaced by `{subtask}`
([the scenarios' README](simulator/scenarios/README.md)).

**On the connector's computer.** Nothing here has run on Windows, the likely connector's
computer for the session at the H2S:

- [ ] `status` runs the connection check, and `run` writes
      `printer-connector\logs\connector.log`.
- [ ] A connection check that fails on Windows: which step, and what the system was doing,
      for the Windows row of [Is something on this computer in the way](#the-connection-check).
- [ ] Discovery of the printer (UDP port 2021) under the Windows firewall: allowed, or the
      typed address used instead.
- [ ] A delivery job whose file name holds `:` or `?` uploads under a safe name.

## The two faults of the first hardware test

Both fixed, with tests that pin the H2S's real report:

1. **The start check read the wrong field.** It now matches the uploaded name without
   its extension against the printer's `subtask_name` (the snapshot's `job_name`), never
   against `gcode_file`, which on the H2S is the G-code path inside the archive.
2. **The upload result was not checked.** The library swallows a failure during the
   transfer and returns None, and the H2S answers `426` even when the whole file arrived.
   Success is now judged by the size the printer lists for the file.

## Upstream

| Upstream | Used by | Pinned in | What it does for printer delivery |
|---|---|---|---|
| `bambulabs_api` | connector | `connector/pyproject.toml` | MQTT over TLS to the printer, the FTPS upload, listing and deleting, the start command, the status document |
| `paho-mqtt`, Pillow | the printer library | `connector/pyproject.toml`, moved with it | Its MQTT client (which `printer.py` reaches into), and an import it makes |
| `requests` | connector | `connector/pyproject.toml` | HTTPS to the relay |
| `tomli-w` | connector | `connector/pyproject.toml` | Writing the configuration file |
| Flask, itsdangerous | relay | `relay/pyproject.toml` (ranges) | The routes, and signing the connector's token |
| Orca's fault tables (`resources/hms/hms_en_<prefix>.json` of `OrcaSlicer/OrcaSlicer`) | relay | `relay/pyproject.toml`, `[tool.penguin-delivery] orca-fault-tables` (`v2.5.3`), not the slice service's Orca version | The printer's own message for each fault code, by model: `make fault-tables` (`scripts/take_fault_tables.py`, standard library only) fetches the English tables at that tag and writes `relay/penguin_delivery_relay/fault_tables/<prefix>.json` (seven models), keeping each code and its message and nothing else of Orca's; the owner decided on Thu 2026-12-03 that they are copied in. A failed fetch leaves the tables in place. `faults.py` is the lookup |

A test fails if any other file of the connector's source names one of the pinned versions.

**The seam.** Every call into `bambulabs_api` is in
`connector/penguin_delivery_connector/printer.py`; a test fails if any other module imports it.

**The upstream check**, `make test-upstream`, runs
`connector/tests/upstream/test_upstream_printer_library.py` against the installed library
(each test's first line says what it protects: the calls and their arguments, the ports,
the merged status document, the GcodeState and PrintStatus tables, the start command's
payload, the upload's replies and what it swallows, the listing, the message hook the
report's age is measured from and the last document kept across a disconnect, `pushall`,
the paho client's `disconnect`, the FTPS `unwrap` option) and the simulated
printer's suite, which drives the same library over sockets.

**Patches.** None. Two gaps were closed from outside, in `printer.py`: the library's
misleading log lines are taken over, and paho's callback exceptions (a status document
that is not JSON would otherwise end the library's network thread) are suppressed on the
library's client. The connector accepts any certificate the printer presents, on MQTT and on
FTPS alike.

### Taking a new upstream version

1. `make -C delivery upgrade-printer-library VERSION=x.y.z`. It moves the library's pin in
   `connector/pyproject.toml`, frees the pins of what the library pulls in (`paho-mqtt`,
   Pillow), re-locks, pins those two to what the lock resolved (`uv` on the connector's
   computer reads the wheel's metadata, written from `pyproject.toml`, not `uv.lock`, so it
   installs exactly the set the check runs on), installs, prints what changed in `uv.lock`, stops if any patch is kept, and runs
   the upstream check.
2. Read the diff of `connector/pyproject.toml` and `uv.lock` for a new dependency the
   connector's computer would have to install.
3. When the check fails, the first line of each failing test names the assumption. Fix
   it in `printer.py` alone, bring `FakeBambuPrinter` in `connector/tests/connector_fakes.py`
   and the fixtures in line, and run `make test`. If the library now reports an error or
   progress in a way `printer.py` cannot work around, a small patch is allowed: kept as a
   file against the named version in `connector/patches/bambulabs_api/<version>/` with a
   note, plus the step in the upgrade command that applies it.
4. Confirm at the printer with `make hardware-smoke`.
5. To go back, run the command with the old version.

**Patches.** None is kept, and none is needed: the one gap found (uploads losing their end
under TLS 1.3) is closed by the library's own `unwrap` option, set in `printer.py`, with the
connection's `unwrap` and `close` replaced there by ones that do not wait for the printer.
Applying patches is therefore not built; the command stops with a message if a patch
appears under `connector/patches/bambulabs_api/`, so the first patch must come with the step
that applies it.

**Proved once, Fri 11-20.** In a scratch copy of `delivery/` (with `contracts/` beside
it), from 2.6.6 to 2.6.5 and back:

- to 2.6.5: the pin moved, `uv.lock` changed only `bambulabs-api 2.6.6 -> 2.6.5`
  (paho-mqtt 2.2.0 and Pillow 13.0.0 stayed), and the upstream check **failed** on two
  tests, both naming the same assumption: 2.6.5's FTPS client has no `unwrap` option
  (`test_the_ftps_client_has_the_unwrap_option_and_uses_it_in_storbinary`), and without
  it the TLS 1.3 scenario's upload lost its end and was refused by the size check
  (`TestTls13`). 37 other tests passed. So 2.6.5 is not a version to go back to;
- back to 2.6.6: `uv.lock: bambulabs-api 2.6.5 -> 2.6.6`, upstream check passed (39
  tests), and `connector/pyproject.toml` and `uv.lock` came out byte for byte as they were.

For the relay's Flask and itsdangerous, widen the range in `relay/pyproject.toml` and run
`uv lock --project delivery --upgrade-package <name>` and `make test`.
