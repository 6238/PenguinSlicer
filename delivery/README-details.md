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

- **The relay** runs on the server, as the contract's `Relay`. It holds each daemon's
  delivery jobs and the printer's last status in memory, with what must outlast a restart
  in the records of a store its caller supplies; it pairs with a daemon and answers the
  caller's calls.
- **The daemon** runs on **the daemon's computer** (the computer next to the printer, on
  the printer's network, that runs the daemon). It connects outward to the relay, downloads the sliced file, uploads it to the printer and starts
  it. It opens no port. It is a plain Python program for Windows, macOS or Linux; it has
  never yet been run on Windows.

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

**Built and tested** (on `main` after pull request 5): the relay and the daemon, their
pairing, delivery jobs with progress reports through the whole delivery and the print,
cancellation up to the start command, the rules for deciding a start, the hold after a
start command, restarts of either half, the log lines, and `make upgrade-printer-library`
with the upstream check. They are tested by the fast suite, by the property tests' random
sequences of faults on both links, and against the simulated printer over real sockets.
Since phase 5's first item, no test of any suite sleeps or waits a number of seconds, and
a check fails any test that sleeps or reads one of `time`'s wall clocks (by its full name
or by a name a test file imported from `time`), and any read of the
time of day in the source outside three stamps for people; timed waits on an event or a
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
Since items 4 to 6, pairing, sending and unpairing are built on both halves: the daemon
keeps a daemon id for good, offers the printer's name with a pairing code used once and
renewed every fifteen minutes, kept in its own file until the token is collected, says
on its screen when it has been unpaired, and reconnects after any time off with its saved
token ([Pairing, sending and unpairing in phase 5](#pairing-sending-and-unpairing-in-phase-5)).
Since items 7 to 10, the contract's `Relay` holds an idle daemon's sync for up to 55 s and
answers it the moment a delivery job arrives; the daemon, with a relay that holds, syncs
each second while it takes a delivery job, every 10 s while the printer prints, keeps one
held sync out while it is idle, and waits up to 10 s at random after a deploy; a print
goes stale past 40 s; and the time a daemon went silent is written once to the
paired-printer record and cleared at its next sync
([The rhythms, the sliced file and the printer's status in phase 5](#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5)).
Since items 11 to 14, a daemon whose token was signed with the relay's previous secret key
is handed a new one at its sync and saves it; the limits are counted for each user and
each daemon, an offer for its address before the whole relay; a stop and a restart of the
front server before any request of a delivery job leaves the print whole, tested at each,
and a fetch waits up to ten minutes for a relay that does not answer; every daemon line
carries the daemon's version, and a refusal below an oldest version is built and set to
refuse nothing; every error a user is shown is logged with the user's name and every
exception with its stack trace, and a guard fails any test whose relay hands its log a
line holding a secret
([Keys, limits, stopping and the log in phase 5](#keys-limits-stopping-and-the-log-in-phase-5)).
Since items 15 and 16, each daemon reports what happens to it (its start and stop, each
attempt to reach its printer, each stage of a delivery job, the relay out of reach, its
computer asleep or late, every error and exception) to the relay, which proves each report
by the daemon's token, keeps it within its limits and writes it in the log as the daemon's;
and no sentence, name or line of printer delivery says "student", "mentor" or "team"
([Daemon telemetry and the words in phase 5](#daemon-telemetry-and-the-words-in-phase-5)).

**Not done:**

- **Never run against the real printer by this code.** Every status sequence the
  simulated printer plays is invented from the one status document the first hardware
  test saved, at 0 percent. The timed rule after a start command rests on two limits that
  only the H2S can settle ([Two limits that wait for the real printer](#two-limits-that-wait-for-the-real-printer)),
  and everything in
  [Before trusting it at the H2S](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)
  is unconfirmed.
- **Never run on Windows.** Tests fake each platform-dependent choice.
- **Daemon telemetry has never been sent from another machine** nor heard a real
  printer's connection: its tests play the printer library's callbacks on a fake, and the
  joined suite's real daemon sends its reports through the real front server on the same
  machine, about the simulated printer
  (`together/tests/test_printer.py::test_the_daemons_telemetry_reaches_the_log_folder_and_tells_its_story_with_no_secret`).
- **Never reached from another machine.** Nothing is hosted yet, so no held wait has
  passed through Cloudflare and Railway.
- Not handled, by design: stopping a print that is already running (it is stopped at the
  printer) and checking the printer's certificate (the daemon accepts any).

**What the phases still need from it.** Phases 1 to 4 need nothing from it. Phase 5 (the
real printer) needs the session at the H2S and a relay the daemon can reach from the
daemon's computer: the front server hosted (phase 3), or started by hand with `--host` on
another computer of the printer's network, which has not been tried (the stand-in caller
binds 127.0.0.1 only, see
[What the session needs beyond `record`](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)).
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
object, a delivery job's progress report with its nine stages and their labels, and every
error code a page meets, among them the new `delivery.pairing_code_unknown`,
`delivery.already_paired` and `delivery.unpair_while_printing`), and
[the relay and its caller](../contracts/relay-caller.md) (the `Relay` and its calls, what the
front server supplies, the paired-printer record and the delivery job's record with their
field names and format numbers, the components `relay` and `daemon` of the log lines, and
that every path under `/printer/` is the relay's). A name marked *proposed* (a setting, a
constant, an error code no contract names, a test) is this file's suggestion, which the
builder settles while building. The daemon's own requests to the relay under `/printer/`,
the offer of a pairing code and daemon telemetry's request among them, are printer
delivery's alone and in no contract; this file fixes them for both halves of printer
delivery.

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

**Terms used here.** A **group** is the users who share one configuration and one
printer (one Onshape company or classroom, or one user alone); a user's **current
group** is the one whose printer the user is using now. The **front server** is
everything behind PenguinSlicer's address and, from phase 5, runs the relay; it is the
relay's caller ([its guide](../front/README.md)). The **wizard** is the code in the
browser. The **state bucket** is the object store that holds what must outlast a restart
of the front server; on one machine a folder stands in for it. The **user key** is the
signed-in user's Onshape id. A **paired-printer record** is one small document per group
in the state bucket holding the id of the group's daemon, the printer's name as the daemon
sent it, who paired it and when, which of the relay's secret keys signed the token the
daemon is known to use (`token_key`: set at the collection, and moved to the current key
at the daemon's first request with a token under it, not when the token is issued:
[Replacing the relay's secret key](#replacing-the-relays-secret-key)), the time of the
daemon's last sync written when the daemon goes
offline, and, until the daemon has its token, a hash of the pairing code. A **daemon id**
is a random id a daemon makes for itself when its `pair` command is run, and keeps; it
names the daemon in its token, in the paired-printer record and in the relay's memory.
**The printer's name** is the name the printer itself reports, which the daemon reads and
sends when it offers its pairing code; nobody types it. A **send** is the request by which
a user's page asks for a sliced file to be printed; it creates a delivery job. A **sync**
is the request a daemon posts to the relay with the printer's status and its delivery
job's progress; the answer tells the daemon what to do. The **held wait** is the time, up
to 55 seconds, for which the relay holds back its answer to an idle daemon's sync. A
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
   clock, the log and the secret keys its caller supplies, `daemon_app` serving every path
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
4. **Built:** pairing with a code used once, the daemon id, the printer's name and the
   paired-printer record, on both halves; its text is in the body, under
   [Pairing](#pairing) ([the guide](README.md#how-a-group-and-a-daemon-are-paired);
   [`POST /api/printer/pairing`](../contracts/wizard-front-server.md#post-apiprinterpairing--pair)).
5. **Built:** sending, unpairing and the daemon refused after an unpairing, with the
   daemon's own words; its text is in the body, under
   [Sending and unpairing](#sending-and-unpairing)
   ([the guide](README.md#when-a-send-is-accepted);
   [`POST /api/printer/deliveries`](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send),
   [`DELETE /api/printer/pairing`](../contracts/wizard-front-server.md#delete-apiprinterpairing--unpair)).
6. **Built:** a daemon that was off reconnecting with no pairing again; its text is in the
   body, under [A daemon that was off](#a-daemon-that-was-off)
   ([the guide](README.md#a-daemon-that-was-switched-off)).
7. **Built:** the held wait and the rhythms; the printer not yet heard from; the random
   wait after a restart, on both halves; its text is in the body, under
   [How often a daemon talks to the relay](#how-often-a-daemon-talks-to-the-relay)
   ([the guide](README.md#the-rhythms)).
8. **Built:** the sliced file read from the store; its text is in the body, under
   [The sliced file](#the-sliced-file) ([the guide](README.md#the-sliced-file)).
9. **Built:** Stop following from the sender only, and what the printer's status and the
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
12. **Built:** limits counted for each user and each daemon; its text is in the body,
    under [Limits on the rate of requests](#limits-on-the-rate-of-requests)
    ([the guide](README.md#limits-on-the-rate-of-requests)).
13. **Built:** stopping for a deploy, tested at every request of a delivery job, and
    daemon versions; its text is in the body, under [Stopping](#stopping)
    ([the guide](README.md#when-the-daemon-the-relay-or-the-printer-goes-away)).
14. **Built:** the log lines in the whole service's form, handed to the caller's `log`, with
    no secret in any line of any test; its text is in the body, under [The log](#the-log)
    ([the guide](README.md#the-log-and-daemon-telemetry)).
15. **Built:** daemon telemetry, on both halves; its text is in the body, under
    [Daemon telemetry](#daemon-telemetry) ([the guide](README.md#daemon-telemetry)).
16. **Built:** the words of printer delivery's sentences, the daemon's screen and its names,
    without "student", "mentor" or "team"; its text is in the body, under
    [The words](#the-words).
17. **Not built:** the session at the H2S, and recordings in place of invented scenarios;
    it is in [To be built](#to-be-built). Everything before it is built and tested against
    the simulated printer only. Its preparation is built: the written walk the owner follows
    at the printer, [The session at the H2S: a walk](../docs/guides/session-at-the-h2s.md),
    tried against the simulated printer, with a test that every daemon command it names is
    one the daemon accepts (`daemon/tests/test_session_walk_commands.py`).

### The relay inside the front server

The front server runs the relay in its own process, with pairing, the syncs and the held
wait, the records of delivery jobs in the state bucket, replacing the relay's secret key,
and daemon telemetry ([the plan](../docs/plans/penguin-slicer-plan.md)). The front server
spends one thread on every idle daemon; set to 100 threads, it has room for about fifty
idle daemons beside users' requests and progress streams
([the front server](../front/README.md)). The held wait is plain HTTP and keeps nothing on
the connection, so a small asynchronous server can later take over that one request; that
is decided when the number of daemons calls for it. The daemon's routes and the bodies of
its requests are printer delivery's own: the daemon routes of the code as built, under
`/printer/daemon/` and `/printer/download/`, are kept, with fields added and none removed,
so that an installed daemon keeps working; daemon telemetry added one,
`POST /printer/daemon/telemetry` ([Daemon telemetry](#daemon-telemetry)). The front server
hands every path under `/printer/` to `daemon_app` unchanged
([the contract](../contracts/relay-caller.md#the-daemons-requests)), so a new daemon route
needs nothing of the front server.

**Built meanwhile:** [Capacity](README.md#capacity): 100 threads and the figure of about
fifty idle daemons, unmeasured; the front server's memory with fifty held syncs is measured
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
from the status requests, should the hosts hold events back. The daemon opens no port and only calls out to the relay, so nothing on the internet can call
the computer beside the printer ([the architecture](../docs/architecture.md)). An
installed daemon, which may be much older than the relay, keeps working: a change to the
relay may add to what it sends a daemon, and may not remove or change what an installed
daemon relies on ([the architecture](../docs/architecture.md)).

#### To confirm

Whether Cloudflare's protection against automated clients ever challenges a daemon's
requests is not checked (the daemon already names a challenge when it meets one,
`ChallengeDetected` in `relay_client.py`). The daemon as built fetches a sliced file again
when the connection drops mid-way, up to three attempts (see
[The sliced file](#the-sliced-file)).

Each of these waits for a measurement, in the guide. What is built until it is made is
the guide's present figures and rules, each figure a setting, and the measurement changes the value
("Built meanwhile" below):

- **Built meanwhile:** [Whether Cloudflare challenges a daemon](README.md#whether-cloudflare-challenges-a-daemon):
  no exception at Cloudflare; the daemon names a challenge (`ChallengeDetected`) and reports
  it as `relay_unreachable` with `last_reason` `challenge`. Checked with a daemon on another
  machine once the front server is hosted.
- **Built meanwhile:** [The two timed limits on a start](README.md#the-two-timed-limits-on-a-start)
  and [Every timing that concerns the printer](README.md#every-timing-that-concerns-the-printer):
  the timed rule and [the settings](#the-settings) of the start as built. Telemetry's
  `first_status_after_start` gathers the timing from every printer.
- **Built meanwhile:** [The printer's required mode](README.md#the-printers-required-mode):
  the requirement and the advice as built.
- **Built meanwhile:** [Windows](README.md#windows): the daemon as built, its choices for
  each platform faked in the tests; telemetry's `daemon_started` reports the system and its
  version from the first daemon on Windows.
- **Built meanwhile:** [Capacity](README.md#capacity): 100 threads; three attempts at the
  fetch and at the upload and the 15 minutes to the start gate
  (`JOB_HANDED_OUT_TIMEOUT_SECONDS`), until the front server's memory with fifty held syncs
  and the times of the fetch and the upload of a 14 MB and a 50 MB sliced file on a real link
  and a real H2S are measured; telemetry's `fetch_done` and `upload_done` carry those times.

Not an item of the guide, and a matter for the session's preparation only: whether
`record` and `run` can be connected to the printer at the same time is not known (see
[What the session needs beyond `record`](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)).

The session at the H2S, or the hosted front server, settles them
([What only the session at the H2S can settle](README.md#what-only-the-session-at-the-h2s-can-settle)).

## To be built

Everything in this section is not code yet.

- **Item 17, the session at the H2S**, and recordings in place of invented scenarios
  ([the guide](README.md#what-only-the-session-at-the-h2s-can-settle)); its checklist is
  [Before trusting it at the H2S](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).
  Not buildable by an agent: it needs the owner, the H2S and the daemon's computer
  together, and a relay the daemon reaches from the daemon's computer. The owner follows
  [the walk for the session at the H2S](../docs/guides/session-at-the-h2s.md), built and
  tried against the simulated printer.
- **What waits for the hosted front server** (phase 3): a daemon reaching the relay from
  another machine; the held wait and progress streams through Cloudflare and Railway;
  [Whether Cloudflare challenges a daemon](README.md#whether-cloudflare-challenges-a-daemon);
  the client's address as Cloudflare reports it, for which offers and telemetry without a
  token are counted (on one machine the connection's own); and the front server's memory
  with fifty held syncs ([Capacity](README.md#capacity)). Each is a measurement or the
  front server's work; nothing of printer delivery's code is known to need changing for it.

## Layout

| Path | What it is |
|---|---|
| `relay/` | The relay: the `penguin-delivery-relay` project, package `penguin_delivery_relay`, and its tests |
| `daemon/` | The daemon: the `penguin-delivery-daemon` project (its `pyproject.toml` is the one pin of its dependencies), package `penguin_delivery_daemon`, its tests and fixtures |
| `simulator/` | The simulated printer: an H2S played over loopback sockets, its scenarios and its suite |
| `together/` | The together run: the contract's `Relay` behind the stand-in caller, the daemon and a stand-in printer in one process, on one clock (sped-up real time by hand, a fake one in its tests); `caller.py`, the stand-in caller (the front server's part for one machine); `relay_server.py`, the relay on its own behind it for [Try it on one machine](#try-it-on-one-machine) |
| `tests/` | Tests that need both halves at once, the fault-injecting link among them |
| `scripts/` | `upgrade_printer_library.py`, behind `make upgrade-printer-library` |
| `conftest.py` | Bounds every sleep a test injects into the daemon, and fails any test that sleeps on or reads the wall clock, within the limits [No test waits on the wall clock](#no-test-waits-on-the-wall-clock) names |
| `pyproject.toml` | The uv workspace that holds both projects and the dev tools |

**Why two projects in one workspace.** The daemon must install alone with only its three
pinned dependencies (`bambulabs_api`, `requests`, `tomli-w`), and must never pull in
Flask. The relay needs Flask and nothing of the daemon's. So each half is its own project
with its own dependencies, and the workspace root (not a package itself) installs both
into one development environment, with pytest, Hypothesis and coverage. A test checks that
the daemon imports nothing but itself, the standard library and its pins; another that
the relay state module imports no Flask.

## Running the daemon

On the daemon's computer (Windows, macOS or Linux, on the printer's network):

1. Install Python 3.11 or newer from python.org (on Windows, tick "Add python.exe to
   PATH").
2. Install the daemon. The one command a user types, the one
   [How to pair a printer](../docs/guides/how-to-pair-a-printer.md) gives, fetches `main`
   as GitHub's zip archive and needs no git:
   `python -m pip install "https://github.com/6238/PenguinSlicer/archive/refs/heads/main.zip#subdirectory=delivery/daemon"`
   (tried on Linux into a fresh Python 3.12 environment on Wed 2026-12-02; untried on
   Windows); adding `--force-reinstall` brings an installed daemon up to date. Otherwise
   download the repository, or `make -C delivery daemon-tarball` and copy
   `dist/penguinslicer-daemon.tar.gz` across and unpack it, then
   `python -m pip install ./penguinslicer-daemon` (or `./delivery/daemon`). Each also
   installs the command `penguinslicer-daemon`.
3. Pair, then run, with the same commands everywhere. `pair` needs PenguinSlicer's
   address the first time, the one the group opens PenguinSlicer at; there is no default:

   ```
   python -m penguin_delivery_daemon pair --backend https://penguinslicer.popcornpenguins.com
                                               # finds the printer, shows the pairing code
   python -m penguin_delivery_daemon run       # the daemon; leave it running
   python -m penguin_delivery_daemon status    # what it sees, without disturbing it
   python -m penguin_delivery_daemon pair --fresh   # pair a paired daemon again
   ```

The daemon names itself after PenguinSlicer on its screen, in its `User-Agent`
(`penguinslicer-daemon/<version>`; the relay still reads a daemon of the first attempt's
`penguincam-printer/<version>`) and in its archive. Its screen says once when the printer
stops answering, or does not answer at the start, and once when it answers again
(`telemetry.PrinterWatch(say=)`). `status` says `not paired yet` with the waiting code
when there is no token, and otherwise what PenguinSlicer sees in plain words (whether it
hears this program, the printer online or offline, a pairing it no longer accepts, an
unpairing).

Everything the daemon keeps is in one directory, its **home**: `--home DIR` on any
command, else `%LOCALAPPDATA%\PenguinDelivery` on Windows and `~/.penguin-delivery`
elsewhere (`daemon/penguin_delivery_daemon/paths.py` decides). It holds `config.toml`
(the relay's address, the daemon id, the printer's address, access code, name and model,
the token), `pairing-code.json` (the pairing code being offered, until the token is
collected; [Pairing](#pairing)), `downloads/`, `recordings/`, `running` (whether the last
run stopped on purpose, for [daemon telemetry](#daemon-telemetry)) and, while a start
command's outcome is not yet known, `start.json` (see [How a start is decided](#how-a-start-is-decided)).

**Recording a real print**, for the simulated printer:
`python -m penguin_delivery_daemon record` saves every status document the printer sends,
one JSON line each, in `recordings/`, until Ctrl-C (`--seconds N` stops it sooner; `--out
FILE` names the file). Run it while a print goes from start to finish.

The daemon is started by hand. Not in this version: running it as a service or at
start-up, and protection of the stored token and access code by the operating system.

## Try it on one machine

The whole chain by hand, on one computer, with no printer and no server: the simulated
printer, the contract's `Relay` behind the stand-in caller (`together/caller.py`,
`StandInCaller`), the daemon, and `curl` as the page. Four terminals, each started in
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
`relay.daemon_app` unchanged.

1. **The simulated printer.** It prints the serial and the access code to give `pair`:

   ```
   uv run python -m simulator --scenario whole_print
   ```

   It listens on MQTT 18883 and FTPS 18990 (`--mqtt-port`, `--ftps-port` change them),
   and once a start command arrives it plays the scenario's print, one status document
   every 3 s (`--step-seconds`). Any scenario in `simulator/scenarios/` can be named.
2. **Pair the daemon** against a relay that is not running yet (pairing only writes the
   configuration and the pairing code's own file). Answer `127.0.0.1`, `SIM00H2S0001` and
   `12345678`:

   ```
   uv run python -m penguin_delivery_daemon pair --home /tmp/pd-home --backend http://127.0.0.1:8787 --dev --printer-ports 18883,18990
   ```

   It connects to the simulated printer and prints a pairing code such as `B6MQ-DN77`.
   `--printer-ports` is for the simulated printer only; a real printer uses its own.
3. **The relay**, behind the stand-in caller (development mode, plain HTTP; never for a
   real shop). Its records go to a scratch folder removed at the stop (`--state DIR` keeps
   them in a folder of your choosing):

   ```
   uv run python -m together.relay_server
   ```

4. **Run the daemon**, back in the second terminal:

   ```
   uv run python -m penguin_delivery_daemon run --home /tmp/pd-home
   ```

   It shows the pairing code and offers it to the relay every 30 s
   (`EXCHANGE_INTERVAL`); the relay's lines show each offer answered `404` until the code
   is typed. **Type the code**, in the fourth terminal, as the printer details would:

   ```
   curl -s -X POST -H 'Content-Type: application/json' -d '{"code": "B6MQ-DN77"}' http://127.0.0.1:8787/api/printer/pairing
   ```

   The answer is `201` with the printer object (`"pairing": "complete"`). Within 30 s the
   daemon's next offer collects its token: it says `paired with PenguinSlicer`, then that it
   is idle, and from then on keeps one held sync out, answered by the relay after 55 s
   (`held_wait_s`) when nothing happens. `curl -s http://127.0.0.1:8787/api/printer`
   shows the printer `free`.
5. **Send the sample sliced file and watch it.** The send answers `202` with the delivery
   job; its stream gives every progress report until the final one:

   ```
   curl -s -X POST -H 'Content-Type: application/json' -d '{"slice": "sample"}' http://127.0.0.1:8787/api/printer/deliveries
   curl -sN http://127.0.0.1:8787/api/printer/deliveries/<delivery>/events
   ```

   The held sync is answered the moment the send arrives, so the daemon takes the
   delivery job at once. The reports go from `waiting_for_daemon` through `starting` and
   `printing` (with the printer's stage and percent: heating the bed, levelling it, 25 and
   75 percent) to `done` within about thirty seconds; the simulated printer shows the
   upload, the start command and each status document. The stages between are not on the
   stream: the daemon sends its stage at most once a second (`PROGRESS_SYNC_SECONDS`), and
   on one machine the download and upload of the sample's 323 bytes end within that
   second, so the next report the relay records is `starting`, which it sets itself when
   the daemon asks its start gate. `downloading` and `uploading` show only for a file large
   or slow enough to take longer than a second, and `waiting_for_printer` only when the
   daemon has no fresh report from the printer and waits for one (step 7 shows it).
6. **Cancel one at once.** Stop the daemon (Ctrl-C), so that the delivery job waits for it,
   send again and cancel: the answer is `200` with the progress report `cancelled`. Start
   the daemon again (step 4's `run`) before the next step:

   ```
   DELIVERY=$(curl -s -X POST -H 'Content-Type: application/json' -d '{"slice": "sample"}' http://127.0.0.1:8787/api/printer/deliveries | python3 -c 'import sys, json; print(json.load(sys.stdin)["delivery"]["id"])'); curl -s -X POST http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY/cancel
   curl -s http://127.0.0.1:8787/api/printer/deliveries/$DELIVERY
   ```

7. **Cancel one the daemon holds.** On one machine the daemon takes a job at its next sync
   and sends the start command within the same second, too quickly to cancel by hand in
   between. So give it a printer that refuses every upload: stop the simulated printer
   (Ctrl-C in the first terminal) and start it again with that scenario. The daemon keeps
   running and reconnects on its own within a few seconds:

   ```
   uv run python -m simulator --scenario upload_refused
   ```

   The daemon now tries the upload three times, waiting between the tries, for about
   fifteen seconds. Send, wait five seconds (the daemon has taken the delivery job), then
   cancel. The answer is `202` with the progress report still `running`; a few seconds
   later the delivery job's report says `cancelled` (its stage `waiting_for_printer` or
   `uploading`), and the daemon's log says the file was not on the printer (the printer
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
times faster than real time (`--speed`): the page types the daemon's code (again every 7 s,
`RETYPE_SECONDS`, until the daemon's first offer is in, within the ten wrong codes a
minute), the daemon collects its token at its next offer 30 s on, the page sends the
sample, follows the delivery job once a second (`POLL_SECONDS`) to `printing`, ends the
stand-in's print and follows it to `done`. It prints `PASS` when the stand-in printer
received the very bytes, started them once and the delivery job ended `done`. Each line it
prints carries that clock's seconds since the start; the relay's lines for the page's own
asking are left out (`QUIET_EVENTS`). The run gives its daemon no runner for a held sync and
starts no thread of the relay's: the page does the relay's round (`tick`) at each of its
polls, and the relay's clock (`RunClock`) never sleeps.

## The pairing code

The **pairing code** is eight symbols of Crockford base32 without I, L, O and U (forty
random bits), shown as `7K3M-Q9XW`. The daemon's `pair` command makes it, and a user types
it into the printer details; how the relay pairs is
[Pairing, sending and unpairing in phase 5](#pairing-sending-and-unpairing-in-phase-5).
Everywhere a code is read it is normalised first (upper case, no dash or spaces, O read
as 0, I and L as 1: `relay.normalize_code`). A second daemon with a copied configuration
and a copied token can sync, but the start gate (below) lets only one daemon process ever
start a given file.

## Delivery jobs

A **delivery job** is one sliced file's way from the caller's send to the end of its
print. Its progress reports follow
[contracts/progress-report.md](../contracts/progress-report.md).

### States and stages

| State | Final | Meaning |
|---|---|---|
| `queued` | no | Sent; the daemon has not collected it |
| `running` | no | The daemon has it, or the printer is printing it |
| `done` | yes | The printer reported the print finished |
| `failed` | yes | It ended without a finished print, or (`delivery.outcome_unknown`) it was past the start gate and nobody could hear the printer any more, so the relay stopped following it: by the caller's decision, or after a day with no fresh word (`OUTCOME_UNKNOWN_AFTER_SECONDS`). `error` is the error report |
| `cancelled` | yes | The caller cancelled it, and it was never started |

| Stage, in order | State | Comes from | Extra fields |
|---|---|---|---|
| `waiting_for_daemon` | queued, then running once handed out | the send | |
| `waiting_for_printer` | running | the daemon: the printer is off or unreachable, has sent no report in the last 15 s (`FRESH_REPORT_SECONDS`), or has not reported its main state since the daemon connected, and the daemon waits for a whole, fresh picture that shows it free; always before the start gate, so a cancel still ends it here | |
| `waiting_for_earlier_print` | running | the daemon: the printer answers, but a start command sent for an earlier delivery job has not settled yet (see [How a start is decided](#how-a-start-is-decided)); before the gate, so a cancel still ends it here | |
| `downloading` | running | the daemon fetching the sliced file | `bytes_sent`, `bytes_total` |
| `uploading` | running | the daemon sending it to the printer | `bytes_sent`, `bytes_total`; `fraction` from bytes sent |
| `starting` | running | the daemon asking the start gate, then, past it, the start command and the wait for the printer to show the print | |
| `start_not_shown` | running | the daemon: the start command went 60 s (`START_SLOW_SECONDS`) ago and the printer has the file but has not shown the print yet; for a daemon restarted since, that cannot know whether the command went, the time counts from the start gate | `waited_s`, the seconds since the command (or the gate) |
| `printing` | running, then done or failed | the printer's own reports | `printer_stage`, `printer_stage_label`, `percent`, `layer`, `total_layers`, `remaining_min`, `expected_s`; `unrecognised` when the printer reported a value the daemon does not know |
| `waiting_for_person` | running | the printer's own reports: the print is under way but the printer waits for someone (a pause, an error code set while paused or running, a door open, filament run out, a serious fault). Never an end: back to `printing` when it resumes | as `printing`, plus `waiting_for` (a stable name), `waiting_label`, `at_the_printer` (what to do there), `printer_error` (the printer's code) and `printer_error_meaning` (where known) |

`printer_stage` is the printer's `stg_cur` mapped to a name (`heating_bed`,
`leveling_bed`, `cleaning_nozzle`, `printing`, `paused_by_user` and the rest of
`PRINTER_STAGES` in `daemon/penguin_delivery_daemon/printer.py`); an unknown code is
`stage_<n>`, "Busy (stage n)". `fraction` is for the whole delivery job: the stages
before the print take the first tenth (download 0 to 0.02, upload 0.02 to 0.08, starting
0.08 to 0.10, a convention rather than a measurement), and the print's `percent` the
rest. It is left out when it cannot be known. A figure the printer reports going
backwards or jumping is passed on as it was reported, never smoothed.

Two more figures, defined by [the page's contract](../contracts/wizard-front-server.md#the-printer-from-phase-5),
come from these reports. **`current.sent_percent`** of the printer object (`Relay._sent_percent`
in `service.py`) is the share sent while the group's delivery job uploads: `bytes_sent * 100 //
bytes_total` of its report of the stage `uploading`, `null` in every other stage (also once the
upload has ended and the daemon waits for the printer or the start gate), on a final report, when
either figure is missing or `bytes_total` is 0, and for a print started at the printer; the same
for every user of the group. The daemon reports the upload's bytes at its progress syncs, once a
second (`PROGRESS_SYNC_SECONDS`); nothing estimates the time the rest of it will take.
**`failure_details`** of a final `failed` report (`errors.failure_details`, set in
`Delivery.print_report`) is present only on `delivery.print_failed`: "The printer reported error
0300 4002." (the code as a person reads it, `printer_code_shown`: `PRINT_ERROR_03004002` as
`0300 4002`, `HMS_0300_0100_0001_0007` as `0300-0100-0001-0007`, any other as given, cut to 120
characters; PROVISIONAL until the session at the H2S shows how its screen writes them), or "The
printer reported the fault without an error code.", then "The printer's screen shows the fault
and its own help for it." It names no cause or check: the printer's own help is the only source
of what to check. It is kept on the record's `final_report` (`relay/tests/test_relay_service.py`:
`test_a_print_failed_at_the_printer_carries_its_details_for_the_user`,
`test_a_failure_the_printer_did_not_report_carries_no_details`).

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

**Stale.** A running report whose daemon has not been heard for more than 40 s
(`STALE_AFTER_SECONDS`), or, from the start gate on, whose printer is unreachable (at
once), reports a main state this version does not know (at once; `unrecognised` names the
value) or has sent no status document for 60 s (`PRINTER_QUIET_SECONDS`),
carries `stale: true` and `stale_age_s`, the age of the last word, instead of repeating
old figures as if fresh. So does a followed print whose printer's own reports stop showing
it after this process has seen them show it (at once, for the two minutes of
`PRINT_VANISH_SECONDS` that end it unless it shows again; `Delivery.last_shown_at`): its
figures are those of the last report that showed it, and `stale_age_s` counts from that
report. A print started that this process has not yet seen under way has no figures of the
printer's to call old, and stays fresh while the printer's reports do not show it. The printer's age is measured by the daemon from the last
document the printer actually sent, and survives a reconnect: old figures that come back
after one keep their old age. Becoming stale and recovering are each a new report (a new
`sequence`); the age grows on the same report, and a sync from a daemon that still cannot
reach the printer is not a new report.

**Only evidence that the print has ended ends a delivery job; silence never does, and
neither does a printer waiting for a person.** A delivery job reaches a final state only
on the printer's own report that the print ended (finished; its state for a failed or
stopped print; idle with an error code set; or two minutes (`PRINT_VANISH_SECONDS`) of
reports that show the print not under way: another file, no file, or idle with our file
still named, which is
`delivery.print_vanished`), on the daemon's acknowledgement, or on a start gate that was
never passed. A pause, an error code set while the print is paused or running, a door
open, filament run out, a serious fault: each is the stage `waiting_for_person`, with the
printer's code, its meaning where known and what to do at the printer, and the job goes
on (see [What the printer's report means](#what-the-printers-report-means)). A link or
printer that "seems down, then recovers" gives a stale report and a job still in
progress, which goes on from the first word that comes back:

- the daemon waits for a free printer before the start gate, where a cancel still ends
  the job; past the gate there is one look and no wait, and a printer not free at that
  look gets no start command and the job fails saying it was not started;
- after the start command the printer is held (see
  [How a start is decided](#how-a-start-is-decided)): five minutes
  (`START_SETTLE_SECONDS`) of whole, fresh pictures without the print is
  `delivery.start_timeout`, after one minute (`START_SLOW_SECONDS`) the stage is
  `start_not_shown`, and time the printer is unreachable or quiet is not counted (the
  daemon asks it for a whole report);
- the relay's 15-minute deadline (`JOB_HANDED_OUT_TIMEOUT_SECONDS`) applies only to a job
  whose start was never granted; its
  gate is shut from then on, so the file can never be started. A job past the gate keeps
  its slot until the daemon acknowledges it or the printer's report shows its file going
  (`PREPARE`, `RUNNING`, `PAUSE`), which moves it to `printing` even before the
  acknowledgement arrives. An end naming the file before that is not taken from the
  report: it may be the previous print's, left over, and only the daemon can tell;
- a daemon's start-stage failure that arrives after the printer's report named the file is
  outranked by that report, and the job goes on following the print;
- past the start gate, a job nobody can hear can be given up, honestly. The caller may
  **stop following** it (`Relay.stop_following`) while its report is
  stale: it ends `failed` with `delivery.outcome_unknown`, which says contact was lost
  after the print was handed over to be started and the print may be running, finished
  or never started, and to check the printer. It frees the job slot. A daemon still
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

**The job slot.** Underneath, the engine holds at most one job per printer (its daemon id)
that has not started yet: `pending` until a sync hands it out, `handed_out` until
the daemon acknowledges the start. The deadlines are lazy, applied on the next read: 3 min
(`JOB_PENDING_TIMEOUT_SECONDS`) to be picked up, and 15 min
(`JOB_HANDED_OUT_TIMEOUT_SECONDS`) to reach the start gate. Every read uses the relay's
own clock,
never the daemon's. A delivery job that ends by any route (the printer's report, stop
following, the day without word) frees its slot at once, so the printer's queue never
waits on an acknowledgement that may never arrive; the daemon's late acknowledgement then
answers `404`, which is final for it.

**One relay process, and two at a deploy.** The engine's memory is one process's (run the
front server as one worker; threads are fine). What must outlast that process is in the
delivery job's record, and two processes at once, an old one stopping while its
replacement starts, are kept apart by the store's markers
([Two processes at once](#the-records-of-delivery-jobs)).

**Everything stays small.** An error report's `detail` is cut to 2,000 characters, and a
daemon's one line of reason to 300, where the reports are built on the daemon and on the
relay. The relay reads no request body over 65,536 bytes (`MAX_REQUEST_BYTES`, `64 * 1024`;
`delivery.request_too_large`, before it
is read); of a daemon's snapshot it keeps only the fields it uses, each string with its
control, format and direction characters removed (`snapshot_text`: these texts reach every
user of the group inside sentences) and cut to 200 characters, and each number kept only
when plain and finite and at most 10⁹; so is each figure of a sync's `job_progress`
(`deliveries._number`: JSON as Flask reads it takes `Infinity`, `NaN` and `1e400`, which
are dropped, never a `500`); the daemon's failure code is
cut to 80 characters and its process name at the start gate to 64; every value in a log
line is cut to 200. Nothing in a report, a status answer, a stream event or a log line
grows with what a daemon or a caller sends.

The page's requests reach the relay as the Relay's calls, made by the front server for the
signed-in user ([The front server's requests](#the-front-servers-requests)); the relay
serves no page itself.

### Cancellation

A delivery job can be cancelled at any point before the printer is told to start it:
while queued, waiting for the printer, downloading or uploading. A queued job is
cancelled at once. A job the daemon holds is marked; the next sync tells the daemon, which
stops the download or the upload (both check between blocks), removes a partly uploaded
file from the printer, and acknowledges `delivery.cancelled`. A job the caller cancelled
that then fails before the start is reported as cancelled too.

**Cancel while the daemon is unreachable.** The daemon starts a file only after the
relay's **start gate** (`POST /printer/daemon/jobs/<id>/start`) says yes, and the relay
says yes only to a job not cancelled. So a daemon that cannot reach the relay cannot start
the file, and learns of the cancel when it returns. A cancel the daemon never answers ends
as cancelled at the 15-minute deadline (`JOB_HANDED_OUT_TIMEOUT_SECONDS`).

Every wait of the daemon comes before the gate, so a job that waits for the printer can
always be cancelled. From the gate on, a cancel is refused: with
`delivery.start_being_sent` ("may already have sent the start command", and what to do:
stop the print on the printer's screen if it starts, otherwise wait for the job's report
to end before sending again) until the daemon says the command went, with
`delivery.cancel_too_late` ("has already been sent to the printer") after; neither says
the print started. The daemon sends the command right after the gate, with no wait in
between, so the first refusal is seen in that instant, when the daemon's word was lost on
the way, or after a daemon died between the gate and its word: a restarted daemon that
cannot know whether the command went never says it did, so the relay keeps answering
`delivery.start_being_sent` until the job ends.

## The daemon's side of a delivery job

1. The printer already shows the file going (its `subtask_name` is the uploaded name
   without `.gcode.3mf`): acknowledge it, never upload it again.
2. The relay says the start was already granted (to this daemon before a restart, or to
   another daemon), or the note in the daemon's home (`start.json`) names this job: never
   start it again; rebuild the hold on the printer from the gate's age
   (`start_granted_age_s`) and wait for the evidence, as in step 7.
3. Wait for **a free printer**: a whole, fresh picture (a report younger than 15 s,
   `FRESH_REPORT_SECONDS`, with the main state reported since the daemon connected) that
   shows no print going on (idle, or its last print ended, well or badly), and no earlier
   start command holding the printer. Without one (the printer unreachable, its status
   stream quiet, only partial documents) the daemon asks the printer for a whole report
   every 10 s (`REPORT_REQUEST_SECONDS`) and waits in `waiting_for_printer` (held by an
   earlier start, in `waiting_for_earlier_print`), where a cancel still ends the job;
   after ten minutes (`PRINTER_WAIT_SECONDS`) the job ends, never started:
   `delivery.earlier_start_unsettled` when an earlier start still held the printer and the
   printer answered at all meanwhile, else `delivery.printer_unreachable_at_start`. A
   fresh report of a print going on (printing, paused, mid-calibration,
   door open, out of filament) ends it at once with `delivery.printer_busy_at_start`, and
   one of a main state this version does not know with
   `delivery.printer_state_unrecognised_at_start` (the value in `detail` and in the
   daemon's log).
4. Download, checked against the size and SHA-256 the relay sends with the job. Three
   attempts (`DOWNLOAD_ATTEMPTS`) with backoff, counting only fetches the relay answered
   or that broke mid-way; a fetch that met no answer from the relay itself (no connection,
   a timeout before an answer, a `5xx`: `RelayUnreachable`), most often a deploy of the
   front server, counts as no attempt and is asked again with the same backoff for up to
   ten minutes (`GATE_WAIT_SECONDS`, as the start gate), then fails
   `delivery.download_failed` ([Stopping](#stopping)). The ten minutes run from the first
   unanswered fetch since the last answered one: an answered fetch between two outages
   starts them again, and the three answered attempts bound the whole.
5. Upload, judged by the size the printer lists for the file afterwards, not by the FTP
   reply. Three attempts (`UPLOAD_ATTEMPTS`) with backoff, waiting for the printer between
   them; a failed upload's file is removed from the printer. A removal always sends the
   delete for the name uploaded, and the log line comes from the printer's answer to it,
   never from a listing: "removed" when it confirmed the delete, "was not on the printer"
   when it answered that there is no such file, and otherwise a warning that the removal
   could not be confirmed, with the answer ("it answered: …"), or, when the printer gave
   no answer, with what happened ("no answer: timed out", "no connection: …").
6. Wait for a free printer once more, as in step 3 (still cancellable), ask the printer
   for a whole report, and ask the start gate; before every further ask of the gate the
   wait is made again, and after ten minutes (`GATE_WAIT_SECONDS`) of a gate that cannot
   be reached the job ends unstarted (`delivery.job_failed`). On the gate's yes, look
   once, without waiting: on a free printer write the note of the start (`start.json` in
   the daemon's home, below) and send the start command, once; otherwise send nothing,
   remove the file and acknowledge the failure. A start command is never sent on a
   picture older than 15 s (`FRESH_REPORT_SECONDS`), one without the main state, one that
   shows a print going on, or while an earlier start holds the printer, and never without
   its note on the disk (`delivery.start_not_recorded`). A start command that raises is
   never sent again: the printer's report decides.
7. Hold the printer and wait for the evidence of what became of the command (see
   [How a start is decided](#how-a-start-is-decided)): seen going is success; a proven end
   of ours is success (finished) or `delivery.printer_error_at_start`; five minutes
   (`START_SETTLE_SECONDS`) of whole, fresh pictures without our print is
   `delivery.start_timeout` (or `delivery.start_other_file`). Time the printer is
   unreachable, quiet, without its main state or in a state this version does not know is
   not counted: the daemon waits, asks it for a whole report every 10 s
   (`REPORT_REQUEST_SECONDS`), and the relay shows the job stale meanwhile. Every 30 s
   (`HOLD_CHECK_SECONDS`) the daemon asks the start gate whether the relay still holds
   the job; on `unknown`
   (the caller stopped following it, or the relay dropped it) it leaves the wait, leaves
   the file on the printer (it may be printing) and is free for the next delivery job,
   which waits for the hold to settle before its own start command.

### How a start is decided

The moment a print starts is one design: what counts as a free printer, when the start
command goes, what holds the printer after it, and what counts as the end of *this* print.

**A whole, fresh picture.** The printer library merges each status document into the
last (a printer may send only the fields that changed). The daemon's picture is **whole**
only once a document carrying the main state (`gcode_state`) has arrived since the
current connection to the printer began; partial documents are merged onto it for the
fields they carry. It is **fresh** while the last document of any kind is at most
`FRESH_REPORT_SECONDS` old. A picture with no main state says nothing about whether a
print is going on: its snapshot reads `unrecognised` ("no main state reported yet"), it
is never free, and the daemon treats it as it treats an old one: it asks the printer for
a whole report every `REPORT_REQUEST_SECONDS` and waits.

**The printer is free** only on a whole, fresh picture whose main state positively means
no print: `IDLE`, or the previous print's end (`FINISH`, `FAILED`, `IDLE` with an error
code), and only when no earlier start command still holds the printer (below).

**Before the gate, the wait; after it, no wait.** The daemon waits for a free printer when
the job arrives and again after the upload, in `waiting_for_printer`, where a cancel still
ends the job and its sentence says it was never started. Only then does it ask the
relay's start gate. On the gate's yes it looks once more, at once and without waiting: on
a free printer it sends the start command; otherwise it does not send it, removes the file
and acknowledges the failure (`delivery.printer_busy_at_start`,
`delivery.printer_unreachable_at_start` or `delivery.printer_state_unrecognised_at_start`),
which is true, because nothing was started. Between the gate and the daemon's word that the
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
outlives the daemon and the relay, alone or together:

- **The note in the daemon's home.** Before it sends a start command the daemon writes
  `start.json` in its home (`start_record.py`): the printer's serial, the job id, the
  file's name on the printer, and `sending`; once the command has gone (or raised on its
  way) it rewrites it as `sent`; when the evidence settles the hold it removes it. Each
  write goes whole to a temporary file, is flushed to the disk and renamed over the old
  note, so a crash mid-write leaves the old note or none, never half of one. A daemon that
  starts and finds a note holds the printer, with no help from the relay, until the
  evidence settles it; its time counts from the first picture it watches after the
  restart (never from the note's own clock time, because the daemon's computer's clock may be
  wrong), unless the relay gives the gate's age. A note that is there but cannot be read
  or understood holds the printer too, until `START_SETTLE_SECONDS` of whole, fresh
  pictures show no print going on, or a print going settles it, unless the relay names
  the start (below). A note about another printer (the daemon was paired again since) is
  set aside. A note that cannot be written means no start command: the file is removed
  and the job ends `delivery.start_not_recorded`.
- **The relay.** Every job document names the printer's last start granted
  (`previous_start`: its job id, file name and age; or the job itself, offered again with
  `start_granted` and `start_granted_age_s`), so a daemon restarted while the relay ran
  rebuilds the hold from it, its time counted from the gate. A note is written only after
  its own grant, so the relay's last start is the note's or a later one, and a later one
  was granted only once the note's had settled. So when the note cannot be read, or names
  an earlier job than the relay's last start, the hold becomes the relay's last start: the
  printer stays held, by the start the relay names, and that start's own evidence settles
  it (seen going, a proven end, or the settle time counted from its gate) and removes the
  note. A whole note naming the relay's last start is that start, and keeps the printer
  held as above. With both restarted, the relay names nothing and the note alone decides.
  When the relay followed that last start's print to the printer's own report of its end
  (its delivery job `done`), `previous_start` carries `ended: true`, and the daemon holds
  nothing for it, dropping a hold its note rebuilt, so that a daemon restarted during a
  print that then finished does not hold the next send for minutes.

While a job waits for an earlier start, its stage is `waiting_for_earlier_print`, "Waiting
for the printer to show that no earlier print is about to start": true of a start known to
have gone, of one that may have gone, and of the start an unreadable note stood for. It
stays in that stage while the printer's last whole, fresh picture is at most
`HELD_WORD_SECONDS` (*proposed*: 60 s) old, so that a printer reporting every twenty
seconds does not flip it to `waiting_for_printer` and back; quieter than that, the stage is
`waiting_for_printer`.

A daemon that died between the gate and the command cannot know whether the command went:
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
  the daemon's last picture before the command had another main state, or one of its
  pictures since did, so the end arrived after the start, not before it;
- the daemon could not watch continuously since the command, so it cannot tell a
  left-over from a real end: it did not send the command (a restarted daemon; the relay
  sends `start_granted_age_s`, the gate's age) or it had no whole, fresh picture for
  `LEFTOVER_END_SECONDS` after it. Then the end counts once the command is
  `START_SETTLE_SECONDS` old, the same time after which a printer that has not shown the
  print is taken not to have started it: a real end is found, never waited on for ever.

Otherwise it is the previous print's end with our name already on it: "not showing our
print yet", counted towards `START_SETTLE_SECONDS` like any other picture without our
print. The relay holds to the same rule: it moves a job to `printing` on its own only when
the printer's report names the file under a going state; an end is taken from the
daemon's acknowledgement.

#### Two limits that wait for the real printer

Both rules above use time to decide something the printer's pictures do not show. The
timed rule is the rule: it stays as built. It fails in one case for each limit below, and
whether that case can happen depends on how the real H2S behaves, which the session at the
real printer measures.

1. **A daemon that could not watch takes a left-over end, shown long enough, for this
   print's end.** A daemon restarted just after the start command, or one that had no
   whole, fresh picture for 2 minutes (`LEFTOVER_END_SECONDS`) after it, cannot tell the
   previous print's `FINISH` (or `FAILED`) under our file's name from our own print's end:
   the fields it reads are the same. It takes such an end once the command is 5 minutes
   (`START_SETTLE_SECONDS`) old. If the printer keeps the previous print's end under the
   new name for longer than that and only then starts the file, the job ends `done` (or
   `delivery.printer_error_at_start`) for a print that has not begun, the printer counts as
   free, and a resend sends a second start command while the first is pending.
2. **A printer slower than 5 minutes (`START_SETTLE_SECONDS`) to show a print it accepted
   is taken not to have started it.** The job ends `delivery.start_timeout` (whose remedy
   says to look at the printer first, because the part may be printing), the printer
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
| `LEFTOVER_END_SECONDS` | 2 min | How old a start command must be before an end naming our file, never seen going, can count at all; and how long without a whole, fresh picture makes the daemon one that could not watch |
| `START_POLL_SECONDS` | 2 s | How often the wait after the start command looks at the printer |
| `HOLD_CHECK_SECONDS` | 30 s | How often that wait asks the relay whether it still holds the job |

Every figure is a guess until the real H2S is timed; the
[hardware checklist](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm)
asks for the measurements that set them. Every other time limit of printer delivery:

| Setting | Where | Default | What it bounds |
|---|---|---|---|
| `SYNC_INTERVAL` | `run_loop.py` | 5 s | The daemon's sync when nothing changes, with a relay that does not say it holds, and for an idle daemon with no runner for a held sync |
| `PROGRESS_SYNC_SECONDS` | `run_loop.py` | 1 s | With a relay that does not hold, the quickest sync while a job's progress moves |
| `SYNC_TAKING_SECONDS` | `run_loop.py` | 1 s | With a relay that holds, the sync while the daemon takes a delivery job |
| `SYNC_PRINTING_SECONDS` | `run_loop.py` | 10 s | With a relay that holds, the sync while the printer prints or holds a paused print |
| `RESTART_JITTER_SECONDS` | `run_loop.py` | 10 s | The longest random wait before the next sync after a relay answered that it is stopping |
| `RelayClient.HELD_SYNC_TIMEOUT` | `relay_client.py` | 75 s | How long a held sync waits for its answer |
| `RelaySettings.held_wait_s` | `contract.py` | 55 s | How long the relay holds an idle daemon's sync that asks to be held |
| `EXCHANGE_INTERVAL` | `run_loop.py` | 30 s | How often the daemon asks to trade its pairing code for a token; `run --pairing-offer-seconds SECONDS` (at least 1) replaces it for one run, a setting for tests on one machine (the joined suite gives 6 s), the default unchanged |
| `BACKOFF_START`, `BACKOFF_CAP` | `run_loop.py` | 5 s, 60 s | The first and the longest wait after a failure |
| `LOG_EVERY`, `IDLE_LOG_EVERY` | `run_loop.py` | 1 min, 10 min | How often the daemon repeats a waiting line, and its idle line |
| `STALE_AFTER_SECONDS` | `deliveries.py` | 40 s | A daemon not heard for longer than this makes the report stale |
| `PRINTER_QUIET_SECONDS` | `deliveries.py` | 60 s | A printer silent this long, past the gate, makes the report stale |
| `PRINT_VANISH_SECONDS` | `deliveries.py` | 2 min | Reports of the print not under way, before `delivery.print_vanished` |
| `RESTORED_VANISH_SECONDS` | `deliveries.py` | 5 min | The same, for a print taken up from its record after a restart, its start command said sent, until this process has seen it under way: the printer has the daemon's `START_SETTLE_SECONDS` to show a print whose command went just before the restart |
| `OUTCOME_UNKNOWN_AFTER_SECONDS` | `deliveries.py` | 24 h | Continuous staleness past the gate, before `delivery.outcome_unknown` |
| `FINAL_TTL_SECONDS` | `deliveries.py` | 24 h | How long the engine keeps a final report in memory (the record keeps it a day after the end, `record_keep_s`) |
| `STATUS_ONLINE_SECONDS` | `relay.py` | 2 min | A printer status older than this refuses a send in the engine (the Relay says `delivery.daemon_silent` from `online_s` first) |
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
and the printer say. The first interrupt stops the daemon and any more are ignored, so
Ctrl-C pressed several times, or sent at once to the daemon and to whatever started it,
ends its log with `stopping` all the same.

Every wait after a failure doubles from 5 s (`BACKOFF_START`) to a cap of 60 s
(`BACKOFF_CAP`), shortened by up to a quarter (`JITTER`) drawn from an injected random
source (the tests use a fixed one), so daemons that lost the
relay together do not return in step. An acknowledgement the relay did not receive is
queued and sent again with the same backoff until the relay answers. A `404` is final only
when it is the relay's own answer (JSON, `{"error": "unknown job"}`); a `404` from anything
else (a hosting platform's "application not found" page, a proxy) is a link fault and is
retried, at the acknowledgement, the start gate and the pairing exchange alike.

## What the printer's report means

The daemon reads four things in each status document: the printer's state
(`gcode_state`), its stage (`stg_cur`), its error code (`print_error`) and the severity of
each `hms` entry. `PRINTER_VALUES` in `daemon/penguin_delivery_daemon/printer.py` is the
one table that says what each value means for a print; a test checks that this copy
agrees with it. The classes, and how the snapshot's `state` reads each: **going**
(`running`), **waiting for a person** (`paused`; the delivery job's stage
`waiting_for_person`), **ended well** (`finished`), **ended badly** (`error`), **no print**
(`idle`), **unrecognised as a whole** (`unrecognised`).

**The printer's main state (`gcode_state`) decides whether a print is going on; the stage
code (`stg_cur`) only describes what a going print is doing.** They combine in this order:
a main state this version does not know, or the library's own `UNKNOWN`, is unrecognised
as a whole, whatever else the document says; then the printer's own end (`FINISH`,
`FAILED`); then `IDLE`, which is no print whatever the stage code says (with an error code
or a fatal or serious HMS entry set, it is how the last print ended badly); then, under a
going state (`PREPARE`, `RUNNING`, `PAUSE`), a stage that waits for a person, then an error
code or a fatal or serious HMS entry (waiting for a person), then a pause, else the print
is going; a stage code the table does not know is then "going, unrecognised stage". A
picture with no main state at all says nothing about whether a print is going on, whatever
its stage code, figures or file name: it is unrecognised as a whole, never free, and the
daemon asks for a whole report and waits (see
[How a start is decided](#how-a-start-is-decided)). An error code of 0 leaves the class to the
other fields. In every case a value the table does not know is kept, raw, in the
snapshot's `unrecognised`. PROVISIONAL: no pause or fault of the H2S
has been recorded yet, so what it reports while it waits is on the
[hardware checklist](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).

| Field | Value | Means | Name | What to do at the printer |
|---|---|---|---|---|
| `gcode_state` | `IDLE` | no print | `idle` |  |
| `gcode_state` | `PREPARE` | going | `preparing` |  |
| `gcode_state` | `RUNNING` | going | `printing` |  |
| `gcode_state` | `PAUSE` | waiting for a person | `paused` | Resume the print on the printer's screen, or stop it there. |
| `gcode_state` | `FINISH` | ended well | `finished` |  |
| `gcode_state` | `FAILED` | ended badly | `failed` |  |
| `gcode_state` | `UNKNOWN` | unrecognised as a whole | `unknown` |  |
| `stg_cur` | `0` | going | `printing` |  |
| `stg_cur` | `1` | going | `leveling_bed` |  |
| `stg_cur` | `2` | going | `heating_bed` |  |
| `stg_cur` | `3` | going | `sweeping` |  |
| `stg_cur` | `4` | going | `changing_filament` |  |
| `stg_cur` | `5` | waiting for a person | `paused` | Check the print, then resume the print on the printer's screen. |
| `stg_cur` | `6` | waiting for a person | `paused_filament_runout` | Load new filament, then resume the print on the printer's screen. |
| `stg_cur` | `7` | going | `heating_nozzle` |  |
| `stg_cur` | `8` | going | `calibrating_extrusion` |  |
| `stg_cur` | `9` | going | `scanning_bed` |  |
| `stg_cur` | `10` | going | `inspecting_first_layer` |  |
| `stg_cur` | `11` | going | `identifying_plate` |  |
| `stg_cur` | `12` | going | `calibrating_lidar` |  |
| `stg_cur` | `13` | going | `homing` |  |
| `stg_cur` | `14` | going | `cleaning_nozzle` |  |
| `stg_cur` | `15` | going | `checking_temperature` |  |
| `stg_cur` | `16` | waiting for a person | `paused_by_user` | Resume the print on the printer's screen, or stop it there. |
| `stg_cur` | `17` | waiting for a person | `paused_cover_open` | Close the front cover, then resume the print on the printer's screen. |
| `stg_cur` | `18` | going | `calibrating_lidar` |  |
| `stg_cur` | `19` | going | `calibrating_flow` |  |
| `stg_cur` | `20` | waiting for a person | `paused_nozzle_temperature` | Check the nozzle heater, then resume the print on the printer's screen. |
| `stg_cur` | `21` | waiting for a person | `paused_bed_temperature` | Check the heated bed, then resume the print on the printer's screen. |
| `stg_cur` | `22` | going | `unloading_filament` |  |
| `stg_cur` | `23` | waiting for a person | `paused_skipped_step` | Check that nothing blocks the print head, then resume the print on the printer's screen. |
| `stg_cur` | `24` | going | `loading_filament` |  |
| `stg_cur` | `25` | going | `calibrating_motor_noise` |  |
| `stg_cur` | `26` | waiting for a person | `paused_ams_lost` | Check the AMS connection, then resume the print on the printer's screen. |
| `stg_cur` | `27` | waiting for a person | `paused_fan` | Check the hotend fan, then resume the print on the printer's screen. |
| `stg_cur` | `28` | waiting for a person | `paused_chamber_temperature` | Check the chamber temperature, then resume the print on the printer's screen. |
| `stg_cur` | `29` | going | `cooling_chamber` |  |
| `stg_cur` | `30` | waiting for a person | `paused_by_gcode` | Do what the print file paused for, then resume the print on the printer's screen. |
| `stg_cur` | `31` | going | `motor_noise_showoff` |  |
| `stg_cur` | `32` | waiting for a person | `paused_nozzle_covered` | Clear the filament from around the nozzle, then resume the print on the printer's screen. |
| `stg_cur` | `33` | waiting for a person | `paused_cutter` | Check the filament cutter, then resume the print on the printer's screen. |
| `stg_cur` | `34` | waiting for a person | `paused_first_layer` | Look at the first layer, then resume the print on the printer's screen. |
| `stg_cur` | `35` | waiting for a person | `paused_nozzle_clog` | Check the nozzle for a clog, then resume the print on the printer's screen. |
| `stg_cur` | `255` | no print | `idle` |  |
| `print_error` | `0` | going | `none` |  |
| `print_error` | `any other` | waiting for a person | `printer_error` | Deal with what the printer's screen shows, then resume the print on the printer's screen. |
| `hms severity` | `1` | waiting for a person | `printer_error` | Deal with what the printer's screen shows, then resume the print on the printer's screen. |
| `hms severity` | `2` | waiting for a person | `printer_error` | Deal with what the printer's screen shows, then resume the print on the printer's screen. |
| `hms severity` | `3` | going | `notice` |  |
| `hms severity` | `4` | going | `notice` |  |
| `gcode_state` | a value not listed | unrecognised as a whole (the raw value is kept in `unrecognised`) | | |
| `gcode_state` | missing, `null` or empty | unrecognised as a whole, whatever else the document says: it says nothing about whether a print is going on (`unrecognised` says "no main state (gcode_state) reported yet") | | |
| `stg_cur` | a value not listed | under a going state: going, unrecognised stage; under `IDLE`: no print (the raw value is kept in `unrecognised`) | | |
| `hms` severity | a value not listed | changes nothing (the raw value is kept in `unrecognised`) | | |

**What each class means for a send.** A printer with no print, or whose last print ended
(well or badly), is **free**: the relay accepts a send, and the daemon starts it on a
fresh report (step 3 above). A printer that is going or waiting for a person is busy: the
relay refuses a send (`delivery.printer_busy`, `delivery.printer_paused`), and a daemon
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

## Restarts and cleanup

**A restarted daemon** has nothing in memory. The relay re-offers the job it holds, with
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
([The records of delivery jobs](#the-records-of-delivery-jobs)); a daemon's token still
verifies and its next sync brings the printer's status back; a print already started
goes on.

**Records.** A printer's engine record goes a day (`RECORD_TTL_SECONDS`) after anything
last touched it, and a final delivery job's report leaves the engine's memory 24 hours
(`FINAL_TTL_SECONDS`) after it ended; a sweep, at most once a minute
(`SWEEP_EVERY_SECONDS`, from the Relay's `tick`), applies both. A live delivery job whose
printer's engine record goes is ended then, not dropped (see the 24-hour rule above). The
delivery job's record in the store is removed a day after its end (`record_keep_s`).

## Supportable from the server

The relay's lines are names and values handed to the caller's `log`, one for every
request of a page or a daemon, every refusal and every change of a delivery job's state
or stage ([The log](#the-log)); no line holds a pairing code, a token, a download address
or an access code.

The daemon's own log says what it is doing and what it is waiting for, and nothing in it
looks like an error unless something failed. The printer library's log is taken over
(see `printer.py`): its lines during an upload become the upload's evidence (the H2S's
harmless `426` among them), and its warnings elsewhere become one plain line. Network
failures are named in plain words ("PenguinSlicer closed the connection before answering (it
may be restarting)"), and an idle daemon says so every ten minutes (`IDLE_LOG_EVERY`).

## Error reports

Every failure the caller can meet is an [error report](../contracts/error-report.md): a
refused call of the Relay's as its answer's body, a failed delivery job as `error` in the
progress report and in the printer object's `last_print`. The daemon reports each failure
by its code with the evidence in `detail`; the engine's own refusals of a send are one
line of text (`PrinterRelay._refusal`), which `errors.error_report` reads as its code. A
code the relay does not know (from a newer daemon) is reported as `delivery.job_failed`
with the code kept in `detail`. Each code has a test that produces it on purpose
(`relay/tests/test_relay_errors.py`, `test_relay_service.py`, `test_relay_deliveries.py`).

| Code | Comes from | Retryable |
|---|---|---|
| `delivery.not_paired` | The asker's group has no paired-printer record | no |
| `delivery.daemon_never_reported` | The daemon has not synced since its token was collected or since the relay started | yes |
| `delivery.no_printer_status` | The engine's record has no snapshot yet (the Relay refuses with `delivery.daemon_never_reported` first whenever the daemon has not synced) | yes |
| `delivery.daemon_silent` | The daemon was last heard more than two minutes (`STATUS_ONLINE_SECONDS`) ago (the minutes are stated) | yes |
| `delivery.printer_busy` | The printer is printing another file (named, with its percent when known) | yes |
| `delivery.printer_paused` | The printer has a paused print (named) | yes |
| `delivery.printer_unreachable` | The daemon cannot reach the printer | yes |
| `delivery.printer_state_unrecognised` | The printer's main state is one this version does not know (the raw value in `detail`) | yes |
| `delivery.job_in_flight` | A job is already waiting to start | yes |
| `delivery.rate_limited` | Over one of the page's limits (`429`, with `Retry-After`) | yes |
| `delivery.cancel_too_late` | Cancel after the daemon said the start command went to the printer, or after the printer showed the print | no |
| `delivery.start_being_sent` | Cancel after the start gate passed and before the daemon said the command went: it may already have gone (also for as long as a daemon restarted in between cannot know whether it did). The remedy says to stop the print on the printer's screen if it starts, else to wait for the job's report to end before sending again | no |
| `delivery.already_finished` | Cancel or stop-following after a final state | no |
| `delivery.still_reporting` | Stop-following while the printer still reports the print (it is running, or waiting for a person): only the printer can stop it | no |
| `delivery.start_not_shown_yet` | Stop-following past the gate while the printer answers but has not shown the print yet: the daemon is still watching for it | no |
| `delivery.not_started` | Stop-following before the start gate (`action`: `cancel`) | no |
| `delivery.pairing_code_unknown` | `pair`: a typed code that no daemon offers now, of another group's record, already used, mistyped or not a code; the same answer for each (`404`) | yes |
| `delivery.already_paired` | `pair`: a code typed for a group that already has a paired-printer record, naming its printer (`409`) | no |
| `delivery.unpair_while_printing` | `unpair` while a delivery job of the group has not ended, naming the printer (`409`) | yes |
| `delivery.request_too_large` | A request body over 65,536 bytes, from a daemon or a caller; the one failure of the service among these codes, so its sentence and remedy are exactly [the service's words](../contracts/error-report.md#the-services-words) | no |
| `delivery.job_not_picked_up` | Not collected within 3 min (`JOB_PENDING_TIMEOUT_SECONDS`) | yes |
| `delivery.job_not_confirmed` | Collected, but the start gate was not asked within 15 min (`JOB_HANDED_OUT_TIMEOUT_SECONDS`); the gate is then shut, so it never started | yes |
| `delivery.cancelled` | Cancelled before the start | yes |
| `delivery.printer_unreachable_at_start` | No whole, fresh picture from the printer at all for ten minutes (`PRINTER_WAIT_SECONDS`) while the daemon waited to go on (the printer unreachable, its status stream quiet, or no main state reported), or none at the one look after the start gate; never started | yes |
| `delivery.printer_busy_at_start` | A fresh report showed a print going on when the job arrived, after the upload, or at the one look after the start gate (someone started another print before ours) | yes |
| `delivery.printer_state_unrecognised_at_start` | A fresh report showed a main state this version does not know when the job arrived, after the upload or at the look after the gate; never started (the value in `detail`) | yes |
| `delivery.earlier_start_unsettled` | An earlier start command still held the printer (it had not shown what became of it) for ten minutes (`PRINTER_WAIT_SECONDS`) while this job waited and the printer answered at least once, or at the look after the gate; never started. `detail` gives the seconds of whole, fresh reports the hold has counted and needs, and how long the printer answered during the wait | yes |
| `delivery.start_not_recorded` | Past the gate, the daemon could not write its note of the start command (`start.json` in its home) to the disk, so it did not send the command; the file is removed from the printer | yes |
| `delivery.printer_error_at_start` | After the start command, the printer named our file in an error state that is an end of this print (see [How a start is decided](#how-a-start-is-decided)) before it was seen going | yes |
| `delivery.start_without_instance` | A start gate request that named no daemon process (only a daemon not of this version can send one): refused, nothing granted | no |
| `delivery.download_failed` | Three downloads failed, or the relay could not be reached for ten minutes (`GATE_WAIT_SECONDS`) of fetching | yes |
| `delivery.download_corrupt` | Three downloads arrived with the wrong length or checksum | yes |
| `delivery.upload_failed` | Three uploads did not leave the whole file on the printer | yes |
| `delivery.start_refused` | The printer refused the start command | yes |
| `delivery.start_timeout` | Five minutes (`START_SETTLE_SECONDS`) of whole, fresh pictures after the start command never showed our print (time it was unreachable or quiet is not counted; an end left over from the previous print does not count as ours) | no |
| `delivery.start_other_file` | The same, and the printer was printing a different file (named) | no |
| `delivery.job_failed` | Anything unexpected on the daemon, the gate unreachable for ten minutes (`GATE_WAIT_SECONDS`), or an unknown code | yes |
| `delivery.print_failed` | The printer's own report says the print ended badly (`FAILED`, or idle with an error code); its code in `detail`, its meaning in the message when known. An error code while the print is paused or running is not this: it is the stage `waiting_for_person` | yes |
| `delivery.print_stopped` | The print was stopped at the printer | yes |
| `delivery.print_vanished` | For two minutes (`PRINT_VANISH_SECONDS`) the printer's reports showed the print not under way (another file, none, or idle with ours named) without a finish; five (`RESTORED_VANISH_SECONDS`) for a print taken up from its record after a restart until it is seen under way | no |
| `delivery.outcome_unknown` | Past the start gate, the relay stopped following the job: the caller's stop-following of a stale job, or 24 hours (`OUTCOME_UNKNOWN_AFTER_SECONDS`) of continuous staleness. The print may be running, finished or never started; check the printer (`detail` says which, and for how long nothing fresh was heard) | no |

`delivery.job_expired` (nothing heard for six hours) is gone: silence alone ends a
delivery job only after a day (`OUTCOME_UNKNOWN_AFTER_SECONDS`) past the gate, as
`delivery.outcome_unknown`.

The printer error meanings (`PRINTER_ERROR_MEANINGS` in `errors.py`) and the stop code
(`PRINT_ERROR_0300400C`) are PROVISIONAL, from Bambu's published tables, not from the H2S.

## The contract's Relay

Built in phase 5, items 2 and 3 of [By phase](#by-phase). `penguin_delivery_relay.Relay`
is the relay of [the relay and its caller](../contracts/relay-caller.md), made with the
store, the sliced files, the clock, the log and the secret keys its caller supplies, with
`start`, `stop`, `tick`, `daemon_app`, `slice_use`, `previous_key_daemons`, `started_at`
and a call for each of the page's printer requests. The front server's command runs it
([the front server's details](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer));
printer delivery's own suites and [Try it on one machine](#try-it-on-one-machine) run it
behind the stand-in caller (`together/caller.py`). It is printer delivery's only relay.

| Module (`relay/penguin_delivery_relay/`) | What it holds |
|---|---|
| `service.py` | `Relay` and `Subscription`: the calls, the records, the log and the listeners |
| `daemon_app.py` | `relay.daemon_app`, the Flask application for every path under `/printer/` |
| `records.py` | The records' names, their times (RFC 3339 in UTC, to the second), `FORMAT` and the reading of a record with its format checked |
| `contract.py` | `RelaySettings`, `SecretKeys`, `Asker`, `SlicedFile`, `Answer`, `SliceUse` and the five exceptions |
| `store.py` | `FolderStore`, the store over a folder, and `check_name` |
| `testing.py` | `store_tests`, the tests any store must pass: a dict of name to a function of one new empty store, which the front server runs against its own store |

**Its working memory is the engine** (`relay.py`, `deliveries.py`). `PrinterRelay` and
`Delivery` hold each printer's last snapshot, each job slot and each delivery job's
reports, keyed by the group and the daemon id together (`PrinterRelay(key=printer_key)`,
the key `(group, daemon)`): a daemon id is chosen by the daemon, the group by the relay's
own signature on the token, so a record planted or left over never shares a job slot with
another group's. The relay's other memory of a printer is keyed the same way: the last
syncs (`_heard`), the held syncs (`_holds`), the daemon's limits (`daemon:<group>/<daemon>`)
and verified telemetry. The `Relay` uses the
engine's `claim_job(published=False)` with `publish_job` and `forget_job` (a send holds
the printer's slot while its record is written, and is handed to no daemon before),
`store_status`, `hand_out`, `note_daemon`, `grant_start`, `peek_start`, `finish_job`,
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
`tick_failed` and the thread goes on. `stop()` tells every listener `None`, sets the
thread's stop event, calls `clock.wake()` and joins the thread, raising `RuntimeError` when
it has not ended within 10 s (`STOP_CEILING_S`); a subscription made after the stop is told
`None` at once. `stop()` also answers every held sync at once, and no sync is held after it
([How often a daemon talks to the relay](#how-often-a-daemon-talks-to-the-relay)).

**`RelaySettings`**, every figure a field with its default: `dev` (False), `held_wait_s`
(55), `status_per_minute` (120), `progress_per_minute` (120),
`changes_per_minute` (10), `wrong_codes_per_minute` (10), `syncs_per_minute` (120),
`daemon_requests_per_minute` (60), `offers_per_minute` (60),
`offers_per_address_per_minute` (10), `downloads_per_address_per_minute` (30),
`online_s` (120), `offer_fresh_s` (90), `code_life_s` (900), `token_collection_s` (900), `record_keep_s`
(86,400), `tick_s` (5), `current_daemon_version` (`1.1.0`) and `oldest_daemon_version`
(`None`, refusing no daemon; [Stopping](#stopping)).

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
| `GET /api/printer` | `printer(asker)` | The printer object, its `state` by the contract's ten rules in order ([What the wizard needs](#what-the-wizard-needs)) |
| `POST /api/printer/pairing` | `pair(asker, code)` | The contract's four steps in order: the same code again before collection is `201` with nothing written; no fresh offer, or the hash in any group's record, is `404` `delivery.pairing_code_unknown`; a group with a record is `409` `delivery.already_paired`; else the record is written (`if_absent`) and the answer is `201` |
| `DELETE /api/printer/pairing` | `unpair(asker)` | Removes the record, `200` `no_printer` (the same with none), or `409` `delivery.unpair_while_printing` while a delivery job of the group has not ended |
| `POST /api/printer/deliveries` | `send(asker, SlicedFile(...))` | The repeat first, then the limit of sends, then the refusals from `delivery.not_paired` to `delivery.job_in_flight`; else `202` |
| `GET /api/printer/deliveries/<delivery>` | `delivery(asker, id)` | The delivery job's current progress report |
| `GET /api/printer/deliveries/<delivery>/events` | `subscribe(asker, id, listener)` | `Subscription.first`, then each new report to the listener |
| `POST /api/printer/deliveries/<delivery>/cancel` | `cancel(asker, id)` | `cancel_asked_at` written first, then the cancel |
| `POST /api/printer/deliveries/<delivery>/stop-following` | `stop_following(asker, id)` | Stop following, from the sender only |
| `GET /api/printer/mine` | `mine(asker)` | The user's live delivery job and last one in the current group |

Each call hands back an `Answer(status, body, headers)`, the page's whole answer, which
the front server passes on as it is; `headers` is empty but for `Retry-After` on a `429`.
The relay itself makes what the page's contract requires around a delivery job:

- `UnknownDelivery` from `delivery`, `cancel`, `stop_following` and `subscribe` for a
  delivery job of another user, of another group, not known, or an id that is not one,
  alike, with a `delivery_unknown` line; the front server answers it with its own
  `front.delivery_unknown`.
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
  together (`status`, 120); `delivery` (`progress`, 120); a send that is not a repeat,
  `cancel`, `stop_following` and `unpair` together (`changes`, 10); and wrong pairing
  codes (`wrong_code`, 10, counted before each `pair` and given back when the answer was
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

**The printer object** is built by `_printer_object` from the paired-printer record, the
`Relay`'s memory of each daemon (`_Heard`: the time of any request since the start, of the
last sync, and the version from the `User-Agent`), the engine's last snapshot and the
group's delivery job that has not ended. `daemon` is `null` until the daemon has collected
its token in this process or sent a request with it since (its offers before that are a
stranger's); `outdated` is true below `current_daemon_version` and for `unknown`. With no
sync since the later of the token's collection and the start: `not_heard_from` for two
minutes, then `offline` with `silent_for_s` from the record's `silent_since` when it holds
one (`silent_at_least` false), else from the start when the token was collected before it
(`silent_at_least` true), else from the collection. A printer that reports no name is named
by its model (`Bambu Lab H2S`), and one that sent neither `Bambu Lab printer`.
`current.stale` follows the report's `stale`, which the engine sets past 40 s of silence, and
at once for a printer unreachable or for a print the printer's reports stop showing
([States and stages](#states-and-stages) above). `last_print` is the group's latest
record with `ended_at` within a day among those sent under the pairing that holds now (its
`sent_at` at or after the paired-printer record's `paired_at`; `null` with no printer
paired), with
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
display name told apart by user key; `UnknownDelivery` for another user's, another
group's and an unknown delivery job from every call that names one; the cancels and the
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
bucket hosted, a folder on one machine), because a daemon told that the relay no longer
knows its delivery job treats it as finished and drops it. Their names in the store,
`printer/deliveries/<group>/<delivery>.json` and `printer/paired/<group>.json`, and their
fields are fixed by [the relay and its caller](../contracts/relay-caller.md#the-relays-records),
with examples. A group's id is used as it is in a name when it is made of letters, digits,
`-` and `_` (at most 200), else as `g` and the SHA-256 of its text (`records.group_part`),
so that every name is one the store takes; the record holds the id as given.

**When each moment is written**, with `sequence` (the report's) at every write:

| Moment | Written | Before the answer? |
|---|---|---|
| The whole record | At the send, with `if_absent`, while the job holds the printer's slot unpublished; a failure takes the job back (`forget_job`) and raises `StoreUnavailable` | Yes |
| `collected_at` | At the sync that hands the job out | Yes: a failed write is a `record_write_failed` line and the sync's `503 {"error": "store unavailable"}`; the daemon's repeat is handed the same job and writes it |
| `cancel_asked_at` | Before the engine is told of the cancel; a record that already shows the start allowed makes it `delivery.start_being_sent` or `delivery.cancel_too_late` | Yes |
| `start_allowed_at`, `start_allowed_to` | Before the gate answers yes; a store that fails gives `503`, and no yes | Yes |
| `start_sent_at` | When the daemon said the command went, or the printer showed the print | Yes: a failed write is the ack's or the sync's `503`; the repeated ack (`Relay.ack_unwritten`) writes it and is `200 {"ok": true}` |
| `ended`, `ended_at`, `final_report` | When the delivery job reaches a final state | Yes for the ending a sync, an ack or `stop_following` brings (`503`, or `StoreUnavailable` from `stop_following`, whose repeat writes it); a cancel's end follows its written `cancel_asked_at`; an end no request brings (a deadline, the day without word) and the end at a fetch that met `SlicedFileGone` are written as they happen |

Every moment the store refused is written again at each `tick` (`_settle` of every delivery
job whose record has not ended). A sync settles every delivery job of its daemon whose
record has not ended (`Relay.live_of_daemon`), so that its repeat writes a moment the engine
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
and the daemon is answered `503 {"error": "store unavailable"}`; its repeated sync is handed
`{"job": null}`, its repeated ack is answered `404`, and the printer takes a new send. A
round of `tick` settles without raising.

`ended` is `done`, `cancelled`, `failed`, `stopped_following` (a `delivery.outcome_unknown`
end by its sender's call) or `given_up` (the same end by the day without word, or by its
printer's record expiring).

**Read back.** The relay reads a group's records the first time a call or a daemon's
request needs them (`_group`) and keeps them in memory; the store stays the record of
truth. Its first round after a start reads every group's records too
(`_read_every_group`: the names under `printer/paired/` and `printer/deliveries/`, one
record of each group's folder for its id), so that its sweeps (a delivery job's record a
day after it ended, a pairing whose token was not collected in fifteen minutes) reach the
groups nobody asks about after a restart; a store that fails is a `records_unread` line,
and the next round tries again. Once every group is read, the relay's memory stays whole,
since it is the store's only writer. A delivery job that has not ended is rebuilt in the engine (`restore`): its slot
held again while the start command is not said sent, pending until `collected_at` and
counted from `sent_at` (3 minutes), handed out from `collected_at` (15 minutes), the yes
of the gate kept for the process it named, its stage `waiting_for_daemon`, `starting` or
`printing` with no figures of the print, and its reports going on from the record's
`sequence` plus one. A print taken up as `printing` (its start command said sent) may not
have been shown by the printer yet, which the record cannot say: until this process sees
it under way, it vanishes only after five minutes of reports without it
(`RESTORED_VANISH_SECONDS`, the daemon's `START_SETTLE_SECONDS`), not two. A record whose cancel was written before the restart and whose job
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
`{start: false, outcome: 'cancelled'}` and writes no yes.

A sync, an ack or a stop-following settles every delivery job the engine has touched
since the last settle, not only the one it names: one whose write fails, or finds its
record gone, makes that request `503` (or raise) though its own delivery job was written.
The repeat is answered, since the touched set no longer names the failed one, and the
relay's round writes that one again (or has forgotten it, its record gone).

The live figures of a print (percent, layer, minutes left) and the printer's status are
never in the record: they stay in the engine's memory and are back from the daemon's next
sync. Nothing in either record is enough to start a print or pose as a daemon.

*Tests:* a waiting delivery job reaches the daemon from its record after a restart; a print
goes on from its record, its `sequence` one more, its figures `null` until the next sync;
a print said sent and not yet shown, taken up after a restart, does not vanish in four
minutes of an idle printer and ends done once shown, vanishes after five that never show
it, and has the usual two minutes once seen (`test_relay_deliveries.TestAfterARestart`);
a restart between the gate's yes and the command gives no second yes to another process; a
cancel written before a restart ends the waiting job; the 3 minutes count from `sent_at`
across a restart; a store that fails the write of the grant gets no yes; a record of
format 2, one with an `ended` outside the five endings, or one that cannot be read is
refused with its line; the records written are in
the shape of the example records; a record is kept a day and removed after; two processes
at the gate give one yes; a start that meets a cancel the other process wrote is refused
`cancelled`; a record gone under a write is `StoreUnavailable`, and a listener
of a delivery job whose record has gone is told `None` once, the daemon's next sync is
handed nothing and a new send is taken; a sync, an ack or a stop-following whose write finds
the record gone raises or answers `503`, and its repeat finds the delivery job unknown; a collection, a start sent
and an end are each written before the sync or ack that brought them is answered (`503`
on a failing store, then written by the repeat), and a stop-following's end before it is
answered; a call that raises `StoreUnavailable` (`send`, `cancel`, `unpair`,
`stop_following`, `delivery`, `printer`, `mine`) past its limit's count is not counted,
and changed nothing.

### The daemon's requests to the contract's Relay

`relay.daemon_app` is a Flask application; the front server hands it every path under
`/printer/`. Its routes are listed under
[The interface the relay offers its caller](#the-interface-the-relay-offers-its-caller); the
token names the daemon id and the group (`{"daemon", "group"}`, salt
`penguinslicer-daemon-token`):

- A token that verifies under neither key is `401 {"error": "repair"}`; one that verifies
  but whose group's paired-printer record does not name this daemon with its token
  collected is `403 {"error": "unpaired"}`; a store that fails is
  `503 {"error": "store unavailable"}`, which the daemon tries again after its wait.
- `POST /printer/daemon/pair` takes `{"code"}` and, beside it, `daemon`, `printer_name`
  and `printer_model` (each kept without its control, format and direction characters, a
  line break or a right-to-left override among them, trimmed, and cut to 64 characters,
  `_printer_text`; a name with nothing left is no name). A daemon that sends no daemon id (one
  of an earlier version, whose code lasted) is given one made from its code. The offer is kept in
  memory, on offer for 90 s after its last repeat (`offer_fresh_s`) and fifteen minutes
  after its first (`code_life_s`, [Pairing](#pairing)), and answered with a token once a paired-printer
  record names this daemon and holds the code's hash; the code's hash is then kept in
  memory as used, and an offer of it again is not on offer. Every other answer is
  `404 {"error": "not paired"}`. Offers are limited to 60 a minute for the relay and 10
  for one address.
- The sync, the ack, the start gate and the ping are counted for the daemon id (120 syncs,
  60 others a minute); a sync's line carries the daemon's `stage` cut to 80 characters,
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
- `POST /printer/daemon/telemetry`, with the token or without it, is daemon telemetry
  ([Daemon telemetry and the words in phase 5](#daemon-telemetry-and-the-words-in-phase-5)).
- A sync's `job_progress.stage` that is not a string is ignored like an unknown stage.
- A body over 65,536 bytes is `413` with `delivery.request_too_large` before anything else
  is looked at; an unknown path is `404 {"error": "not found"}`; an exception that
  escapes is the relay's own `500` with an error report.

**The log.** The relay hands every line to the caller's `log("relay", event, fields)`,
leaving out fields that are `None`: one for each page's call (event the call's name, with
`status`, `code` on a refusal, `group` and `user_key`), one for each daemon request
(`daemon_request`, with `route`, `status`, `daemon` and `group`), `delivery_stage` for each
change of a delivery job's state or stage, `delivery_ended` with `to_printer_s`,
`printed_s`, `ended`, `code` and `size_bytes`, and `relay_started`, `relay_stopped`,
`token_collected`, `delivery_restored`, `delivery_unknown`, `pairing_undone`,
`record_unreadable`, `record_write_failed`, `record_gone`, `record_removed`,
`record_remove_failed`, `listener_closed` and `tick_failed`, with `previous_key_used` and
`token_key_moved` since item 11, and `telemetry_unknown` and `telemetry_day_full` since
item 15, beside one line of component `daemon` for each telemetry report kept; what each
line carries since item 14, and the guard that
finds a secret in any line of any test, are under [The log](#the-log). No line holds a
pairing code, a token or a download address.

*Tests:* the fetch through the caller's sliced files, the reader closed; a sliced file
gone at the fetch fails the job; the sliced file of a cancelled and of a done delivery job
not fetched; a name with a double quote, a CR LF or a letter beyond ASCII fetched with a
header that parses back to it; a sync whose stage is not a string; an old token of a
daemon paired again `unpaired` until it collects its new one; a fetch after a restart; `repair`, `unpaired` and plain
HTTP refused outside `dev`; a token under the previous key accepted, and
`previous_key_daemons` naming its daemon; a body too large; offers past ten from one
address while another address passes; the line that ends a delivery job with its figures;
`start()` running the round on the clock and `stop()` ending it.

### What the contract's Relay leaves to the later items

Built with items 2 and 3 on the relay's side, because the page's answers needed them:
pairing with a typed code, the paired-printer record, a record whose token is not
collected in fifteen minutes removed by `tick` (item 4); unpairing and the daemon refused
after it (item 5); the sliced file read through the caller's sliced files at the
daemon's fetch, with the unguessable part of its address in the record (item 8); stop
following from the sender only, and what the printer's status and
the user's own work carry (item 9); `silent_for_s` and `silent_at_least`, read from the
record's `silent_since` (item 10); a token under the previous key accepted, and
`previous_key_daemons` (item 11); the limits counted for each user and each daemon
(item 12); listeners told `None` at a stop (item 13); the lines handed to the caller's
`log` (item 14). The daemon's side of items 4 to 6 and the code's fifteen minutes counted
by the relay are built since, under
[Pairing, sending and unpairing in phase 5](#pairing-sending-and-unpairing-in-phase-5);
the held wait and the rhythms, staleness at 40 s, and writing and clearing `silent_since`
(items 7 and 10), with the tests items 8 and 9 still needed, under
[The rhythms, the sliced file and the printer's status in phase 5](#the-rhythms-the-sliced-file-and-the-printers-status-in-phase-5).
Items 11 to 14 are built since, under
[Keys, limits, stopping and the log in phase 5](#keys-limits-stopping-and-the-log-in-phase-5).
Daemon telemetry (item 15) and the words (item 16) are built since, under
[Daemon telemetry and the words in phase 5](#daemon-telemetry-and-the-words-in-phase-5).

## Pairing, sending and unpairing in phase 5

Built in phase 5, items 4, 5 and 6 of [By phase](#by-phase), on both halves, and tested
against the contract's `Relay` with the stand-in printer and with the simulated printer.
The relay's half of the page's calls is under [The front server's requests](#the-front-servers-requests);
this section is the whole of pairing, sending, unpairing and a daemon that was off, the
daemon's side with it.

| Module | What it holds |
|---|---|
| `daemon/penguin_delivery_daemon/pairing.py` | The daemon id (`new_daemon_id`, `is_daemon_id`), the pairing code (`generate_pairing_code`, `format_pairing_code`, `is_pairing_code`, `PAIRING_CODE_SECONDS`), the printer's name and model as offered (`printer_text`), and the pairing code's file (`load_code`, `save_code`, `clear_code`) |
| `daemon/penguin_delivery_daemon/run_loop.py` | `RunLoop._pairing` (the offers, the new code after fifteen minutes), `_current_code` (a code `pair` writes taken up at once, a used one never offered), `_exchange`, `_on_unpaired` (the answer to `Unpaired` from the sync, an acknowledgement and the start gate), and the answer to `TokenRejected` in `_sync` |
| `daemon/penguin_delivery_daemon/__main__.py` | `pair` (with `--fresh`), `wait_for_paired_config`, `_settle_daemon_id`, and `status` showing the daemon id and the waiting code |
| `daemon/penguin_delivery_daemon/relay_client.py` | `exchange(code, daemon=, printer_name=, printer_model=)` and `Unpaired` |
| `relay/penguin_delivery_relay/service.py` | `Relay.offer`, `pair`, `unpair`, `send`, `_Offer` with the code's fifteen minutes (`RelaySettings.code_life_s`) |

### Pairing

Implements [How a group and a daemon are paired](README.md#how-a-group-and-a-daemon-are-paired) and
[`POST /api/printer/pairing`](../contracts/wizard-front-server.md#post-apiprinterpairing--pair).
Pairing links a group to the daemon beside its printer, and the pairing code is used
once. Pairing needs the code on the daemon's screen.

1. **The daemon makes the code and its daemon id, and reads the printer's name.** The
   `pair` command finds the printer, asks for its access code, and makes a pairing code
   (eight letters and digits shown as two groups of four, `B6MQ-DN77`, forty random bits,
   the easily misread letters left out: Crockford base32 without I, L, O and U) and,
   unless the settings file already holds one, a daemon id (`d` and sixteen lowercase
   hexadecimal digits, `secrets.token_hex(8)`), kept for good. The printer's name and
   model are the ones the printer announced on the network (`discover`); a printer found
   by its typed address has neither, and nobody types them. `pair` needs PenguinSlicer's
   address (`--backend`): the daemon has no address of its own, `pair` without one on a
   daemon never paired says so in plain words (`config.NO_ADDRESS`) and writes nothing,
   and on a daemon paired before it takes the address of its settings file. `run` with a
   settings file that holds no address says so and stops (exit 2). `pair` writes the
   settings file (`config.toml`: the relay's address, the daemon id, the printer's address,
   serial, access code, name and model, an empty token) and the pairing code's own file
   (`pairing-code.json` in the daemon's home, `{"format": 1, "code"}`, mode 600), and
   shows the code with the words to type it into PenguinSlicer within fifteen minutes.
   The code is never written to the settings file.
2. **`run` offers it.** While it has no token, the run loop reads the pairing code's file
   at each round, so that a code `pair` writes while `run` is running is taken up at once,
   and shows the code on its screen. It offers `POST /printer/daemon/pair`
   `{"code", "daemon", "printer_name", "printer_model"}` (each of the last two left out
   when unknown, at most 64 characters) every thirty seconds (`EXCHANGE_INTERVAL`). Fifteen
   minutes after its first offer of a code (`PAIRING_CODE_SECONDS`, on the monotonic
   clock), a daemon still unpaired makes a new code, writes it to the file, and shows it
   with the words that the old one ran out. A daemon with neither a token nor a code
   offers nothing, and says every ten minutes (`IDLE_LOG_EVERY`) to run `pair`; so does
   `run` started with neither, while it waits (`wait_for_paired_config`). A code whose
   token was collected is never offered again, even when its file could not be removed
   then: the run loop remembers it (`RunLoop.used_code`) and removes the file when it
   finds it again.
3. **The relay remembers the offers in its memory only**, keyed by daemon id and code
   hash (`_Offer`), so that a stranger offering a code of her own under a daemon's id
   never displaces the daemon's offer; a new code from the same daemon id and the same
   address replaces its earlier ones, as the daemon shows only its newest. Each offer
   keeps its proof (`_Offer.proof`): the group and `paired_at` of the paired-printer
   record naming its daemon id that it was proven against by `_may_offer` (its token of
   that pairing, or the code whose hash the record holds), or none when no record named
   the daemon id. A code typed into a group ends another group's pairing
   (`_end_pairing_elsewhere`) only when its offer's proof is that group's current
   record; any other is answered `404 delivery.pairing_code_unknown` and counted as a
   wrong code, so a stranger's offer stored before a group paired the daemon, or one
   proven against an earlier pairing, never takes the daemon. It keeps
   which daemon offers which code's hash, with the printer's name and model, the address,
   the time of the last offer and of the first offer of that code by that daemon
   (`_first_offers`,
   kept for each daemon and code apart, so that other codes offered under the same daemon
   id in between never restart a code's count). An offer is on offer while its last
   repeat is at most 90 s old (`offer_fresh_s`) and its first offer at most fifteen
   minutes old (`code_life_s`); the relay forgets an offer, and the first offer of a
   code, once it has not been repeated for fifteen minutes, so that a code repeated past
   its fifteen minutes stays refused (at sixty offers a minute for the relay, at most some
   nine hundred of each in memory).
   Nothing about an offer is written to the store. **A daemon id belongs to one group at
   any moment.** An offer under a daemon id that a group's paired-printer record names is
   on offer only when it is that daemon's own: it carries, as its bearer, the token of that
   pairing (the daemon's former token, which `pair --fresh` keeps in `former_token` until
   the new token is saved), or, before that record's token is collected, it offers the
   code whose hash the record holds (`Relay._may_offer`). Any other offer under that id is
   not registered, and is answered `404 {"error": "not paired"}` like every refused offer,
   with `code` `daemon_id_taken` in its `daemon_request` line. Which group's record names
   each daemon id is read from the store once (`Relay._index`, with the code hashes) and
   kept by the relay's own writes; two records naming one daemon id, which this relay
   never writes, are a `daemon_in_two_groups` line.
4. **A signed-in user types the code into PenguinSlicer**, once: any signed-in user of
   the group, from any computer, in the pairing form of the printer details. The page
   sends `POST /api/printer/pairing` `{"code": "b6mq dn77"}`; the front server passes the
   code as typed to `pair(asker, code)`, and the relay normalises it (upper case, no
   hyphen or spaces, O read as 0, I and L as 1). If a daemon is offering that code, the
   relay writes the paired-printer record for the current group to the store, naming that
   daemon and holding the printer's name and a hash of the code, and answers `201`
   `{"printer": …}` with `state` `not_heard_from` and `pairing` `awaiting_daemon`. If none
   is, or two daemons offer the same code (then neither is chosen: whoever only saw the
   code on a screen could otherwise offer it too), the answer is `404` with the one
   wrong-code report, at once. If another group's record names the offering daemon, that
   first pairing ends: its record is removed before the new one is written, so that no
   moment has two records naming one daemon, its held sync is answered, and a
   `pairing_ended` line names both groups; its users see no printer paired, and the
   daemon's former token is refused `403 unpaired` from then on. A delivery job of the
   first group that has not ended keeps the daemon there (as an unpairing would be
   refused): the code is then refused as a wrong one, not counted toward the user's
   wrong codes, its line's `detail` saying why. A new record the store does not take puts
   the first one back (`_restore_ended_pairing`), so that the call changes nothing.
5. **The daemon's next offer is answered with its token**, provided the code it offers
   matches the hash in the record and the record is under fifteen minutes old (one past
   them is never collected, whether or not the relay's round has reached it yet). The
   token names the pairing as well as the daemon and the group (its `paired_at`), so that
   a token of an earlier pairing of the same daemon into the same group never works again
   once it is unpaired; a token issued before tokens named their pairing is accepted for
   the record's pairing and replaced at the next sync (`token_reissued`). The hash is then
   removed from the record, `pairing`
   becomes `complete`, and the code is dead: the relay keeps its hash in memory as used,
   and the daemon saves the token to the settings file (`save_token`), removes the pairing
   code's file and forgets the code. The hash is in the store only from the typing until
   the daemon collects its token, normally under half a minute; the code is kept nowhere
   else (not in the configuration, not in the daemon's settings, not in the log).

The daemon's token names the daemon (its daemon id) and its group, and is signed with the
relay's secret key, so nothing read from the store lets anyone start a print or, once the
daemon has its token, pose as a daemon ([the architecture](../docs/architecture.md) holds
the security case). A wrong pairing code gets the same answer whatever was wrong with it
(no such offer, an expired code, a code already used), and wrong attempts are limited for
each signed-in user: each typing is counted before it is looked at and given back when it
was not a wrong code, so that typings in flight together cannot pass the limit. The offer
of a pairing code is the one request with neither a user nor a daemon: it is limited to
sixty a minute for the whole relay and ten a minute for the address it came from ([The daemon's requests to the contract's Relay](#the-daemons-requests-to-the-contracts-relay)).
Every refused offer is `404 {"error": "not paired"}`. Six addresses offering without
pause, or thirty unpaired daemons at their own thirty seconds, use up the whole relay's
sixty: pairing then waits until the minute has passed, for everybody. That is accepted in
phase 5 ([The rate limits](README.md#the-rate-limits)).

A settings file written by a daemon of an earlier version holds a lasting `pairing_code`
and no daemon id. `load_config` reads that code into `DaemonConfig.pairing_code`, in memory;
`run` gives the daemon an id (`_settle_daemon_id`) and writes the settings file without
the code. Only a daemon with no token moves the code to the pairing code's file and offers
it like any other code; a daemon that already holds a token drops it, so that an
unpairing later never offers a lasting, widely known code again. The
relay gives a daemon that offers no daemon id one made from its code
(`daemon_id_for_code`). A copied settings file is still refused the start of a second
print by the start gate.

*Error report:* a typed code that no daemon is offering, or any other wrong code (never
offered, run out, already used, typed in the half minute after a restart), gets the same
answer: `404` `delivery.pairing_code_unknown`, `retryable` true, telling the user that no
computer beside a printer is showing that code and to try again in a moment, identical
whatever was wrong ([its example](../contracts/examples/wizard-front/printer-pairing-code-unknown.json)).
Wrong attempts past the user's ten a minute are `429` `delivery.rate_limited`, whose sentence
names the wait. A code typed for a group that already has a paired-printer record is `409`
`delivery.already_paired`, `retryable` false, naming the printer and saying to unpair it
first; the same code typed again by the group before the daemon collected its token is a
repeat, answered `201` with nothing written (the order of the checks is the contract's,
[`POST /api/printer/pairing`](../contracts/wizard-front-server.md#post-apiprinterpairing--pair)).

**Pairing again**, built on the guide's recommendations
([Pairing again: three cases](README.md#pairing-again-three-cases)):

1. A code typed while the group has a record is refused, `delivery.already_paired`, as above.
2. `pair` run on a paired daemon (one whose settings file holds a token) says that the
   daemon is already paired, names the relay and the printer, asks nothing and changes
   nothing. `pair --fresh` starts afresh: it finds the printer again, keeps the daemon id,
   blanks the token, keeps it as `former_token` (offered as the bearer of each offer, the
   proof that the daemon id is its own, and dropped once the new token is saved) and shows
   a new pairing code; its screen says to unpair the printer in PenguinSlicer first. A
   group that did not unpair loses the printer when the new code is typed into another
   group (step 4); typed into the same group it is `delivery.already_paired`.
3. A record whose token is not collected within fifteen minutes of the typing
   (`token_collected_at` still `null` at `paired_at` plus fifteen minutes) is removed by the
   relay's tick, with a `pairing_undone` line; until then the printer object reads
   `not_heard_from` with `pairing` `awaiting_daemon`, and after it `no_printer`.

**Built meanwhile:** [Pairing again: three cases](README.md#pairing-again-three-cases): the
three rules above.
**Built meanwhile:** [Which printers are supported](README.md#which-printers-are-supported):
the H2S only; `pair` reads the model from the printer's announcement and, for a model
whose text does not contain `H2S` (`SUPPORTED_MODEL`), says that only the Bambu Lab H2S is
supported so far and pairs all the same, sending the model with its offer
(`printer_model` in the paired-printer record). The text the H2S announces as its model
is unconfirmed until the session at the H2S.
**Built meanwhile:** [The printer's required mode](README.md#the-printers-required-mode):
the advice `pair` gives (LAN-only mode with Developer Mode on), unconfirmed until the
session at the H2S.
**Built meanwhile:** ten wrong pairing codes a minute for each user
([The rate limits](README.md#the-rate-limits)).

*Tests* (`daemon/tests/test_daemon_pairing.py`, `daemon/tests/test_daemon_cli.py`,
`relay/tests/test_relay_service.py`, `tests/test_pairing_together.py`, and against the
simulated printer `simulator/tests/test_simulated_pairing.py`): a typed code a daemon is
offering writes the record for the current group, with the printer's name and the hash,
and answers `201` with `not_heard_from` and `awaiting_daemon`; the next offer gets a token
naming the daemon id and the group, the hash is then gone, `pairing` reads `complete`, the
pairing code's file is removed and the settings file holds the token and never the code,
and the same code offered or typed again is refused; a code typed when no daemon offers it
is refused at once with the wrong-code report, and every kind of wrong code gets an answer
identical in status and body; a code typed in any of `b6mq dn77`, `B6MQ-DN77` and
` B6MQDN77 ` matches; a code first offered more than fifteen minutes ago is refused by the
relay however often it was repeated, an offer gone stale between two rounds keeps the time
of its first offer, a code offered in turn with another code under the same daemon id for
twenty minutes is refused, and the daemon shows a new code at fifteen minutes (not at 14
min 59 s) which alone then pairs; a code `pair` writes while `run` offers another is the
next offer, with fifteen minutes of its own, and pairs; `run` on a settings file of an
earlier version moves its code to the pairing code's file and writes the settings without it, and a
second `run` from the files offers the same code; a used code left in its file is never
offered again; a printer's name with control and direction characters reaches the record
without them; wrong attempts past the user's limit are refused with
`delivery.rate_limited` for that user only; nothing read from the store (a record with or
without its hash) is enough to obtain a token; no log line holds the code; a restart of
the front server just after a code is typed loses nothing, and a code typed in the half
minute after a restart, before the daemon offers again, gets the wrong-code answer; a
pairing repeated because its answer was lost gets the wrong-code answer and
`GET /api/printer` then shows the printer paired; a code typed for a group with a record
is `delivery.already_paired` and leaves the record unchanged; the same code typed twice
before collection answers `201` twice and writes once; `pair` on a paired daemon changes
nothing and asks nothing, and `pair --fresh` keeps the daemon id; a record whose token is
not collected after fifteen minutes on a fake clock is removed and the printer reads
`no_printer`, and at 14 minutes 59 seconds it is still `awaiting_daemon`; `pair` with a
model other than the H2S says so and pairs; the printer's name and model reach the record
from the daemon's settings, and a printer found by its typed address is named by the relay.
One daemon id in two groups (`relay/tests/test_relay_one_group_per_daemon.py`, and joined,
`together/tests/test_printer_one_group_per_daemon.py`): a stranger offering her own code
under a paired daemon's id, with no token or with a token of another group, is never on
offer, and typing it pairs nothing; a stranger's offer made before a group paired the
daemon, typed into her own group after that pairing (its token collected or not), pairs
nothing, ends nothing and leaves the daemon's own offer to collect the first group's
token, and an offer proven against an earlier pairing of the daemon ends no later one; a
record of another group naming the daemon, planted
in the store, shares no job slot, no progress, no start gate and no printer status with
the first group; the honest `pair --fresh` typed into a second group ends the first
pairing (no printer, `pairing_ended`, the former token `403 unpaired`) and collects the
second group's token, and without its former token is not on offer until the first group
unpairs; a daemon printing for its group is not paired into another; a code two daemons
offer pairs neither; a stranger's code does not displace a daemon's offer, while a
daemon's newer code from its own address does; the first pairing is put back when the new
record cannot be written. `pair` without an address writes nothing and says so; `pair
--fresh` keeps the former token and `run` offers it until the new token is saved
(`daemon/tests/test_daemon_review_fixes.py`).

### Sending and unpairing

Implements [When a send is accepted](README.md#when-a-send-is-accepted), unpairing under
[How a group and a daemon are paired](README.md#how-a-group-and-a-daemon-are-paired),
[`POST /api/printer/deliveries`](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send)
and [`DELETE /api/printer/pairing`](../contracts/wizard-front-server.md#delete-apiprinterpairing--unpair).

The page sends `POST /api/printer/deliveries` `{"slice": "<slice job id>"}`. The front
server first checks that the slice job's sliced file is the signed-in user's, by user key,
and was submitted under the current group (`404` `front.slice_unknown` otherwise, alike for
another user's, another group's and one not known), that its slice has finished and its file
is stored (`409` `front.sliced_file_not_ready`), and that it is not expired or gone (`410`
`front.sliced_file_expired`, the plate must be sliced again); unless `slice_use` found the
sliced file in use by a live delivery job (a repeat, for which it writes nothing), it stores
the sliced file afresh, which restarts the backstop's three days at Cloudflare R2; then it calls
`send(asker, SlicedFile(slice, user_key, file, size_bytes, sha256, description))`, with the
one-line description the front server wrote from the plate configuration at the submission
([the rule](../contracts/wizard-front-server.md#the-one-line-description-of-a-plate)). The
relay cannot tell whose a sliced file is; the front server, not the relay, keeps one user
from sending another user's or another group's sliced file. An accepted send is `202`
`{"delivery": <the delivery job object>}` ([its example](../contracts/examples/wizard-front/printer-send-accepted.json)),
its `progress` the first report.

The relay accepts a send only when it can see that the print could start now; nothing
queues. A send is accepted when the current group has a paired-printer record, and its
delivery job goes to the daemon that record names. A daemon holds one delivery job at a
time. Each refusal is an error report, `409`, whose sentence says what is in the way; the
page shows it in place of Send and never retries it. After the repeat (below), they are
tried in this order, and the first that holds is the answer:

| What is in the way | Code | Send again unchanged? |
|---|---|---|
| Too many sends from this user | `429` `delivery.rate_limited` | yes |
| The current group has no paired-printer record | `delivery.not_paired` | no |
| Paired, and no sync since the token was collected or since the front server started | `delivery.daemon_never_reported` | yes |
| The daemon's last sync is more than two minutes old | `delivery.daemon_silent` with the minutes | yes |
| A sync, and no status of the printer yet | `delivery.no_printer_status` | yes |
| The daemon cannot reach the printer | `delivery.printer_unreachable` | yes |
| A main state this version does not know | `delivery.printer_state_unrecognised` | yes |
| The printer is printing, or has a paused print (whoever started it) | `delivery.printer_busy`, `delivery.printer_paused` | yes |
| Another delivery job of the group has not ended, and this is not a repeat | `delivery.job_in_flight` | yes |

A printer is free for a send when it reports no print, or reports that its last print
ended, well or badly; the `state` `failed` of
[`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status)
is a free printer for a send.

**A send repeated while its delivery job is live** is answered `202` with that delivery job
and starts nothing: a send of the same slice job by the same user, while the delivery job
of that slice job's earlier send has not ended, is checked first, before the user's limit
and before the refusals of the table, and is not counted toward the limit of sends; it is
counted with the user's status requests (`printer` and `mine`, 120 a minute), and past them
is `429`. So the relay's order is the repeat (`202`, or `429` past the status requests'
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

Unpairing removes the paired-printer record: the page sends `DELETE /api/printer/pairing`
and the answer is `200` `{"printer": <the printer object>}` with `state` `no_printer`;
unpairing a group with no record answers the same `200`. It is offered in the printer
details only, and any user of the group may unpair; there are no permissions inside a
group. While a delivery job of the group has not ended, the relay refuses it, `409`
`delivery.unpair_while_printing`, `retryable` true, naming the printer and saying to unpair
when the print has ended; the wizard withholds the link meanwhile too. **Built meanwhile:**
the relay's refusal, the guide's recommendation
([Unpairing while a delivery job has not ended](README.md#unpairing-while-a-delivery-job-has-not-ended)).

**The daemon after an unpairing.** A token that verifies but whose group's
paired-printer record does not name the daemon with its token collected is answered
`403 {"error": "unpaired"}` on the sync, the ack, the start gate and the ping; the
daemon's client raises `Unpaired` for that body only (another `403`, such as
`{"error": "HTTPS required"}`, is a plain failure, tried again after the wait). On
`Unpaired`, whichever of the sync, an acknowledgement or the start gate it answered
(`RunLoop._on_unpaired`), the run loop blanks the token in memory and in the settings
file, forgets any code and drops every queued acknowledgement, and writes one line on its
screen: that the daemon has been unpaired in PenguinSlicer and sends nothing more to the
relay, and that to pair it again `pair` is run on its computer and the code it shows
typed into PenguinSlicer. An acknowledgement so answered is not queued again; a delivery
job so answered at the start gate is never started, its file is removed from the printer,
and the job ends there. The start gate asked while a start settles, so answered, is taken
as the relay no longer holding the job: the wait ends with no acknowledgement, and the
file, which may be printing, stays on the printer. Its line that it is not paired first
comes ten minutes after that one. It then sends nothing (no sync, no offer, no
acknowledgement) until a pairing code is in its file, which `pair` writes; it offers that
code, and once typed the same daemon id is paired again. The daemon counts as paired again
only when that code's token is collected, not when it takes the code up: a `403 unpaired`
that arrives in between answers a request of the old pairing and changes nothing, and the
first `403 unpaired` after the token is collected unpairs the new pairing with all the
first unpairing did (the token blanked, the line written, nothing sent), however many
times the daemon has been paired and unpaired since `run` started. Acknowledgements queued
before an unpairing are never sent under the new pairing: collecting a token drops any
that are queued.
The one thing an unpaired daemon sends is its telemetry, without a token, as unproven: its
`daemon_unpaired` report among them ([Daemon telemetry](#daemon-telemetry)).

**A token that verifies under neither key** is `401 {"error": "repair"}`
(`TokenRejected`): the daemon blanks its token, makes a new code at once, writes it to
the pairing code's file and shows it, saying that the relay no longer accepts its token
and to unpair the printer in PenguinSlicer and type the new code there. The relay's record
still names the daemon, so the group must unpair before the new code can be typed. The
loop's sync and a held sync sent with the same token can both be refused: the first
refusal, under the run loop's lock, makes the code before it blanks the token
(`test_a_refused_token_has_its_new_code_before_the_token_is_blanked`), and a refusal that
finds the token already blank does nothing, so one new code is made
(`test_a_token_rejected_on_both_threads_makes_one_new_code`). A refusal of a token that is
no longer the daemon's, because the user paired again while a held sync sent with the old
one was out, does nothing either and keeps the new token
(`test_a_refusal_of_the_old_token_keeps_the_new_one`).

*Error report:* the refusals of the table above and `delivery.unpair_while_printing`, each
produced on purpose by a test. The unpaired daemon's answer is not an error report to a
user but the daemon's line on its own screen (its log).

*Tests:* a send with a record goes to the daemon it names and no other, and answers `202`
with the delivery job's id, its slice job and its first report; a send without a record is
refused with the no-printer report; each other refusal of the table is produced on
purpose (a daemon never heard, one silent 121 s on a fake clock, a printer unreachable,
busy, paused, in an unknown state, another delivery job on its way, a user past the limit);
a printer whose last print finished or failed accepts a send; a second send while the
daemon holds a delivery job is refused with `delivery.job_in_flight`, unless it is the same
user's send of the same slice job, which answers `202` with the same delivery job; the
sliced file is started once through the whole delivery (`tests/test_pairing_together.py`);
an unpairing while a delivery job of the group has not ended is
`delivery.unpair_while_printing`, leaves the record and the daemon goes on; after
unpairing, the answer is `200` with `no_printer`, a second unpairing answers the same, the
daemon's next sync is refused `403`, its screen says once that it was unpaired and what to
run, its settings file loses the token, and it sends nothing over an hour of fake time
until `pair` writes a new code, which pairs the same daemon id again; any user of the
group can unpair; `Unpaired` is raised on every route with a token, and another `403` is
not an unpairing; `Unpaired` answered to an acknowledgement unpairs and queues nothing,
and answered at the start gate unpairs and starts nothing; answered to the start gate
asked while a start settles, it ends the wait with no acknowledgement and leaves the file
on the printer; the line that the daemon is not paired first comes ten minutes after the
line that it was unpaired; a daemon unpaired, paired again with a code `pair` wrote (or
one kept in memory only) and unpaired a second time blanks its token again, writes the
line again, syncs nothing over an hour and pairs a third time; a `403 unpaired` that
arrives after a new code is taken up and before its token is collected neither forgets
the code nor writes the line again; an acknowledgement queued before an unpairing is never
sent after pairing again; a `401` shows a new code at once. The printer's name and model
are cut to 64 characters by the daemon (`printer_text`, and the offer's body) and by the
relay (the paired-printer record and the printer object), each tested with longer ones.
The front server's own checks
(`front.slice_unknown`, `front.sliced_file_expired`) are the front server's tests.

### A daemon that was off

Implements [A daemon that was switched off](README.md#a-daemon-that-was-switched-off). A
daemon whose computer was restarted, or switched off for any length of time, reconnects
and works once started again, with no pairing again.

- Everything the daemon needs to reconnect is in one settings file on its computer
  (`config.toml`, `config.py`): the relay's address (`backend_url`), its daemon id and
  token, and the printer's address, serial number, access code, name and model, written
  whole with mode 600, readable only by the daemon's own user.
- The daemon's token has no end date (`issue_token` sets none; it names the pairing's
  `paired_at`, so it ends with its pairing): the relay accepts it by
  its signature and the paired-printer record however long the daemon was silent, except
  after a replacement of the relay's secret key while the daemon was off for more than a
  week (see [Replacing the relay's secret key](#replacing-the-relays-secret-key)).
- While the daemon is silent the printer's `state` is `offline` (the printer-status icon
  shows Offline), the printer details say how long it has not been heard from
  (`silent_for_s`, see [How long a printer has been silent](#how-long-a-printer-has-been-silent)),
  and a send is refused `delivery.daemon_silent`; the daemon's first sync puts all three
  back.
- A print running when the computer went off goes on at the printer; the note of the
  print the daemon started (`start.json` beside the settings file, see
  [How a start is decided](#how-a-start-is-decided)) lets it follow that print when
  started again and never start it a second time.
- Starting the daemon, at boot or after it stops, is the job of whoever runs that
  computer, not of PenguinSlicer: it is started by hand. A daemon that is a single file
  installing itself to start at boot is possible later work that this design does not
  include or depend on ([the plan](../docs/plans/penguin-slicer-plan.md)).

*Tests:* a daemon stopped for a simulated week and started again from its files syncs with
its saved token at its first request and reads `free` again, with no pairing (with the
stand-in printer, and against the simulated printer), and takes a send that is printed
(with the stand-in printer; against the simulated printer a whole delivery is tested
through the contract's `Relay`, `TestAWholeDeliveryThroughTheContractsRelay`, not after the
week off); the same with the stand-in printer after a restart
of the front server in between, its first request a sync with the saved token; while it is off the printer reads
`offline` with `silent_for_s` of at least the week and a send is `delivery.daemon_silent`;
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
| `relay/penguin_delivery_relay/daemon_app.py` | The sync's `hold`, the held wait (`held_wait` inside `make_daemon_app`), the answer's `holds` and `stopping`, the line's `held_s` |
| `relay/penguin_delivery_relay/service.py` | `Relay.hold_begin`, `hold_end`, `_wake_holds` and `may_hold`; `_note_silences` (in `tick`) and `clear_silence` |
| `relay/penguin_delivery_relay/relay.py` | `PrinterRelay.hand_out`, the job a held sync is answered with |
| `relay/penguin_delivery_relay/deliveries.py` | `STALE_AFTER_SECONDS`, 40 |
| `daemon/penguin_delivery_daemon/run_loop.py` | `RunLoop._sync_due`, `_begin_held`, `_post_sync`, `HeldThread`, `SYNC_TAKING_SECONDS`, `SYNC_PRINTING_SECONDS`, `RESTART_JITTER_SECONDS` |
| `daemon/penguin_delivery_daemon/relay_client.py` | `RelayClient.sync_answer` and `HELD_SYNC_TIMEOUT` |

### How often a daemon talks to the relay

Implements [The rhythms](README.md#the-rhythms). The daemon opens no
port; everything passes through the sync, which carries the printer's latest status and
the progress of the delivery job the daemon holds, and whose answer carries a delivery
job to fetch, a cancel, or nothing. How often the daemon syncs depends on what the printer
is doing:

| The printer is | The daemon syncs | What that gives |
|---|---|---|
| Idle | Once for each held wait, and again at once when it is answered | A send reaches the daemon immediately; the idle printer's information is at most about a minute old; about one request a minute |
| Taking a delivery job (fetching the file, uploading it to the printer, starting it) | Each second (`SYNC_TAKING_SECONDS`) | The Send step moves smoothly, and a cancel reaches the daemon within a second |
| Printing, whoever started the print (`running` or `paused`) | Every 10 seconds (`SYNC_PRINTING_SECONDS`) | The percentage and time left are at most 10 seconds old; six requests a minute |
| Changing state (idle, printing, paused, failed, finished, offline) | At once, whatever else is going on | The printer-status icon never waits to show a change |

**Which relay holds.** Every answer of the contract's `Relay` to a sync is
`{"job", "holds": true, "stopping"}`, with `token` beside them for a daemon whose token
was signed with the previous secret key ([Replacing the relay's secret key](#replacing-the-relays-secret-key)).
The daemon reads both flags from each answer (`RelayClient.sync_answer`; anything but
`true` is false, a relay of an earlier version answering `{"job"}` alone among them) and
follows the table only while the last answer said `holds`. Otherwise it keeps a sync
every 5 s when nothing changes (`SYNC_INTERVAL`), at most once a second while a delivery
job's progress moves (`PROGRESS_SYNC_SECONDS`), and at once when the snapshot's `state`
changes. A daemon of an earlier version sends no `hold`, so the `Relay` answers each of its
syncs at once and it goes on working at its 5 s, its client's 20 s time limit never
reached.

**The held wait.** A daemon asks for it with `"hold": true` beside the snapshot (only
`true` asks; the field is never kept as part of the printer's status). The relay holds the
sync when it is not stopping, has no job to hand the daemon, the sync carries no
`job_progress`, the daemon has no delivery job whose record has not ended
(`live_of_daemon`), and the snapshot's `state` is neither `running` nor `paused`
(`Relay.may_hold`). It then waits on the clock for up to `RelaySettings.held_wait_s` (55 s,
inside the 125 seconds Cloudflare and the five minutes Railway allow a request without
data) on an event of the sync's own (`hold_begin`), which three things set at once
(`_wake_holds`, then `clock.wake()`): a send to that daemon, once its delivery job is
published; an unpairing of its group, whose next sync is then refused `unpaired`; and
`stop()`, which sets every one. The relay looks for a job once more after it has
registered the event, so a send that lands between the sync's first look and the wait is
never missed. When the wait ends it hands out the job then waiting (`PrinterRelay.hand_out`,
which stores no snapshot, so a newer one the daemon posted during the wait stands), writes
the collection before it answers as any sync does (`503 {"error": "store unavailable"}` on
a failing store, the repeat handed the same job), and writes `held_s`, the whole seconds
it held, on the sync's `daemon_request` line. The relay's `heard` time of a held sync is
its arrival: a healthy idle daemon is never silent for much more than 55 s. A daemon has
one held sync at a time on the relay: a new held sync of the same daemon ends the earlier
one at once (answered with the job then waiting, or none), so a daemon re-posting after a
proxy cut its connection, or one token used twice, holds one request thread and never one
per sync.

**The daemon's side.** `run` gives the run loop a runner for the held sync (`HeldThread`,
each held sync on a daemon thread of its own; `RunLoop(held_executor=...)`). Idle, the
daemon keeps one held sync out at a time (`held_in_flight`) and posts the next at the
loop's next tick (one second, `TICK_SECONDS`) once it is answered. While a held sync is
out the loop goes on watching the printer, and a change of the snapshot's `state` posts a
further sync at once, unheld, without waiting for the held one. While the daemon takes a
delivery job it syncs each second, progress or not, so that a cancel reaches it within a
second; while the printer prints or holds a paused print, every 10 s. Taking a delivery job
outranks printing: while the job waits for a free printer during someone else's print, or
waits for evidence after its start, the printer reads `running` and the daemon still syncs
each second (`RunLoop._sync_due` asks about the job before the printer's state). The
rhythm follows the last answer: once an answer comes without `holds` (a relay rolled back
to an earlier version), the daemon is back on the 5 s rhythm from its next sync. A held sync waits up
to 75 s for its answer (`RelayClient.HELD_SYNC_TIMEOUT`, the relay's 55 s and 20 s more);
every other request keeps the client's 20 s. A held sync that fails is a failure like any
sync's: the wait that doubles from 5 s, shortened by up to a quarter. A job a held sync's
answer brings is handed on under the run loop's `_hand_lock`, since it arrives on the held
sync's thread while the loop's own sync may bring the same job. A run loop made without a
runner (the tests, except those of the held sync) keeps an idle daemon on `SYNC_INTERVAL`
with every request on the loop's thread.

**Nothing is held during a print.** The relay refuses a send to a printer that is
printing, whether PenguinSlicer sent the print or someone started it at the printer's
screen, so it has nothing to tell that daemon that cannot wait ten seconds.

**What the relay concludes from silence.** A daemon is online if its last sync was within
2 minutes (`RelaySettings.online_s`); past that the printer-status icon shows Offline and
Send is disabled (a healthy idle daemon is never silent for much more than a minute, so two
minutes is two missed rounds). A running delivery job's report is fresh while the daemon's
last sync is at most 40 seconds old (`STALE_AFTER_SECONDS`); past that it is marked stale,
and that is how long a daemon that died during a print goes unnoticed (four missed syncs
at ten seconds); `current.stale` and `current.stale_age_s` of `GET /api/printer`, and
`stale` and `stale_age_s` of the progress report, say so. Silence never ends a delivery job. A stale delivery job past the start gate
may be given up by its sender ([Stop following](README.md#stop-following)), which lets the
relay accept the next send once the daemon is back and the printer is free.

**A printer not yet heard from.** A paired daemon from which the relay has had no sync
since its token was collected, or since the front server started, is neither online nor
offline: the printer's `state` is `not_heard_from` (the wizard's grey dot and "…"), and a
send is refused `delivery.daemon_never_reported`, saying that PenguinSlicer is waiting to
hear from the printer. Two minutes with no sync make it `offline`.

**After a restart of the front server** every held sync closes at the same moment: the
relay asked to stop answers each at once with `stopping: true`, and every sync after the
stop the same, held or not. The daemon then sends no sync for a random time of up to 10 s
(`RESTART_JITTER_SECONDS` times the injected `rand()`, `quiet_until`), and logs the wait,
but for a change of the printer's state, which the table syncs at once whatever else is
going on: it is posted at the loop's next tick and ends the wait (`RunLoop._sync`). So
daemons whose held syncs closed together reach the new
front server spread over ten seconds. A sync that fails because the old process has gone
is a failure like any other, with its wait from 5 s shortened by up to a quarter
(`JITTER`).

*Tests (all on fake clocks):* on the relay (`relay/tests/test_relay_rhythms.py`): an idle
daemon's held sync is answered at 55 s with no job and `held_s` 55; a send at 54 s answers
it at once with the job, its collection written first; a send published after the sync's
first look and before the hold's event is registered (the test wraps `hold_begin`) is
handed out at once, `held_s` 0, the clock never moved; a print started at the printer's
screen during a held sync, posted by an unheld sync, still reads `printing` when the held
sync ends at 55 s; a new held sync of a daemon ends its earlier one at once, `held_s` 0;
a send to another group's printer
leaves it held its whole 55 s; a job already waiting is handed out with no hold; no sync is
held while the printer prints or is paused, while the daemon holds a delivery job, while
the sync carries `job_progress` though no delivery job of the daemon is live, or
without `"hold": true` (and `hold` is never kept in the status); `stop()` answers the held
syncs of two daemons at once with `stopping` and holds none after; an unpairing answers a held sync and
the next sync is `403`; the wait is the setting; a held sync whose collection the store
refuses is `503` and its repeat has the job; a print silent 40 s is fresh and 41 s stale;
a daemon silent 120 s is online and 121 s offline; a daemon paired and not yet heard from
refuses a send with `delivery.daemon_never_reported` and reads `offline` after two
minutes. On the daemon (`daemon/tests/test_daemon_rhythms.py`, the held sync's runner a
stand-in the test answers): one held sync at a time, none posted while it is out over 54 s,
the next at once when it is answered; a held answer's job started; a change of state
during a held sync posts a further unheld sync, whether to a print or from idle to
`unreachable`, `error` or `finished`, and only once; without a runner, and with a relay that
does not say it holds, a sync every 5 s; a relay that said it holds and then answers without
`holds`, a sync every 5 s again with no `hold`; while taking a delivery job a sync each
second, and a cancel within one, also while someone else's print runs; while printing, or paused, every 10 s and not at 9; after `stopping`,
no sync for `rand()` of 10 s, but a change of state synced at once, 2 s into a wait of 9,
ending the wait; a sync at once when the wait ends, a printing daemon's included, not 10 s after the last; twenty daemons whose held syncs
close together, with a fixed random source, sync again spread over at least 5 s at 15 or
more different moments; an idle daemon makes 60 to 70 requests over an hour; a held sync
that fails backs off; `HeldThread` runs each on a daemon thread; the client asks with
`"hold": true` and a time limit of at least 70 s, and reads `holds` and `stopping` only when
`true`; `run` gives its loop a `HeldThread` (`daemon/tests/test_daemon_cli.py`). Both halves
together (`tests/test_rhythms_together.py`, the real client and the contract's `Relay`
through an in-process session, the held sync on a thread): the daemon learns from its first
sync that the relay holds; a send during a held sync reaches the daemon at once; an idle
held sync is answered after 55 s and posted again; a deploy answers it and the daemon waits
its random time.

### The sliced file

Implements [The sliced file](README.md#the-sliced-file) and
[the sliced file's contract](../contracts/sliced-file.md). The state bucket's copy of a
sliced file is the only one ([the front server](../front/README.md#how-long-a-sliced-file-lives)
owns where it is stored and when it is deleted). On a send the relay records in the
delivery job's record which sliced file the delivery job uses (the slice job's id); it
reads the sliced file from the store when the daemon fetches it and passes it on, and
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
(`front.sliced_file_too_large`), so the relay and the daemon never meet a larger file. The
daemon checks the fetched file against the length and SHA-256 sent with the delivery job
and fetches again from the start a sliced file whose fetch was cut off, up to three
attempts (`DOWNLOAD_ATTEMPTS`, `_download` in `run_loop.py`), leaving no partial file
(`RelayClient.download`). It uploads the file under its own name with the delivery job's
id added; the sliced file's contract guarantees that its name never already ends in such a
suffix ([Name](../contracts/sliced-file.md#name)).

**Built meanwhile:** [How the daemon's fetch of the sliced file is authorised](README.md#how-the-daemons-fetch-of-the-sliced-file-is-authorised):
the guide's recommendation, the unguessable address and the count for each network address.
The address's unguessable part is the delivery job's record's `download`, so that it
survives a restart (`GET /printer/download/<delivery>/<download>`, 30 a minute for an
address); `SlicedFileGone` at the fetch is `404`, and fails the delivery job unstarted.
**Built meanwhile:** [Printed files left on the printer](README.md#printed-files-left-on-the-printer):
the guide's recommendation is to decide the removal after the session at the H2S, so phase 5
removes no printed file. What it builds now is the one part the guide asks for whatever is
chosen: a failed upload's sentence (`delivery.upload_failed`) adds that the printer's storage
may be full.

*Error report:* a send of a sliced file no longer kept, or gone from the state bucket, is
the front server's `410` `front.sliced_file_expired`. A sliced file that the store no
longer holds when the daemon fetches it fails the delivery job, unstarted, with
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

- `state`, rules 1 to 4, from the paired-printer record (`code_hash`, `token_collected_at`),
  the relay's memory of the daemon's last sync and `started_at`; rule 5, from the group's
  delivery job that has not ended, by its stage, the contract's table following the
  wizard's track ([After Send](../wizard/README.md#after-send)); rules 6 to 10, from the
  daemon's last snapshot: `unreachable` is `unreachable`; `unrecognised`, or a main state
  this relay does not know, is `not_understood`; `running` and `paused` are a print going on
  (`paused` is `waiting_for_person`, `running` is `heating` under `heating_bed` or
  `heating_nozzle` and `printing` otherwise); `error` is `failed`; `idle` and `finished`
  are `free`. A delivery job that ends `stopped_following` or `given_up` never makes it
  `failed`: the state follows the daemon's next snapshot.
- `name` and `pairing` from the record; `silent_for_s` and `silent_at_least` as
  [How long a printer has been silent](#how-long-a-printer-has-been-silent) says; `daemon`
  from the version in the daemon's `User-Agent`.
- `current` from the group's delivery job that has not ended (its record, and its latest
  report's figures, which are `null` after a restart until the daemon's next sync), or, for a
  print started at the printer's own screen, from the snapshot, which has no sender, no
  description and no delivery job; `you` true when the record's sender's user key is the
  asker's; `delivery` and `sent_at` from the record, `delivery` to the sender only;
  `waiting_label` and `at_the_printer` from the report's own fields; `stale` and
  `stale_age_s` from the report: past 40 seconds of silence, and at once for a printer
  unreachable or a print the printer's reports stop showing, aged from the last report that
  showed it.
- `last_print` from the group's latest record with `ended_at` among those sent under the
  pairing that holds now (`sent_at` at or after the paired-printer record's `paired_at`), kept
  a day after it ended (`record_keep_s`, after which `tick` removes the record); a print sent
  under an earlier pairing is never named, and with no printer paired `last_print` is
  `null`: `ended` is the record's, `error`
  the final report's, `layer` and `total_layers` the final report's last figures. The wizard
  shows it for 12 hours or until another plate is sent, which the day covers.

Users of one group see each other's names and plate descriptions; that is intended, and
nobody outside the group sees either.

**The user's own work.** `mine(asker)` answers the signed-in user's delivery job in the
current group that has not ended, and their latest ended one sent under the pairing that
holds now, kept a day after it ended (`null` with no printer paired), each as the contract's delivery job object, found by the sender's user key in the delivery
job's record, never by display name. A delivery job's own calls are its sender's only: for
any other asker they raise `UnknownDelivery`, the same as for a delivery job not known.

**Stop following, from the sender only.** The relay accepts Stop following only from the
user its record names as the sender, for a delivery job past the start gate whose report
is stale; for any other user `stop_following` raises `UnknownDelivery`, which the front
server answers `404` `front.delivery_unknown`. The delivery job ends
`failed` with `delivery.outcome_unknown`, recorded `stopped_following`; the refusals are
`delivery.still_reporting`, `delivery.start_not_shown_yet`, `delivery.not_started` and
`delivery.already_finished`. It does not lift the daemon's hold on the printer: within 30 s
(`HOLD_CHECK_SECONDS`) the daemon learns that the relay has let go and takes the next
delivery job, which waits, cancellable, until the evidence settles the earlier start. The
relay ends a delivery job past the gate in the same way by itself after a day of unbroken
staleness (`OUTCOME_UNKNOWN_AFTER_SECONDS`), recorded `given_up`; a fresh report within the
day starts the day again. So when the sender is away, a stale print holds the printer for
the whole group until the daemon reports again or the day has passed.

**Built meanwhile:** [Who writes the one-line description of a plate](README.md#what-the-wizards-guide-asks-of-printer-delivery):
the front server, from the plate configuration, handed to the relay in the send's
`SlicedFile.description`; the relay keeps it in the record and never takes one from a page.
**Built meanwhile:** [A print that is no longer followed](README.md#what-the-wizards-guide-asks-of-printer-delivery):
the ending reported apart from a failure at the printer, as `last_print.ended`
`stopped_following` (by its sender) or `given_up` (after a day), with
`delivery.outcome_unknown` as its error, and `state` never `failed` for it.

*Tests* (`relay/tests/test_relay_service.py` and `test_relay_wizard_needs.py`, and the
engine's in `test_relay_deliveries.py`): the status of a busy printer names the sender and
the description, and `you` is true for the sender only, even when two users share a display
name; each stage of a delivery job reads the `state` of the mapping above; a print started
at the printer's screen reads `from_penguinslicer` false with no sender, no description and
no `delivery`; `delivery` appears for the sender and for nobody else; a stale print reads
`stale` with its age; `last_print` carries `ended_at`, `ended` and, for a failed one,
`error`, `layer` and `total_layers`, and is there for a day after it ended and gone a second
after (fake clock), and is never one sent under an earlier pairing, in the printer object or
in `mine` (`test_a_last_print_belongs_to_the_pairing_it_was_sent_under`); a user asking `mine` gets their own live delivery job and last print and
never another user's, found by user key and never by display name; Stop following from the
sender of a stale print past the gate ends it with `delivery.outcome_unknown` and
`last_print.ended` `stopped_following`, and a day of staleness ends one with `given_up`,
the state then following the snapshot (`free` after an idle one) and never `failed`; a
printer unreachable reads `unreachable` and one in an unknown main state `not_understood`;
a delivery job of one user asked for by another raises `UnknownDelivery` exactly as one not
known; Stop following from another user of the group raises `UnknownDelivery`, on a stale
print past the gate; before the gate it is `delivery.not_started`, while the printer
reports the print `delivery.still_reporting`, and while it answers without having shown it
`delivery.start_not_shown_yet`; after Stop following the next send waits, cancellable,
until the earlier start settles (`tests/test_start_decided.py`); a day of unbroken
staleness ends the delivery job by itself, and a fresh report within the day starts the
day again.

### How long a printer has been silent

Implements [How long a printer has been silent](README.md#how-long-a-printer-has-been-silent)
and `silent_for_s` and `silent_at_least` of
[`GET /api/printer`](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status).
The printer details say "Not heard from for 7 minutes." When a daemon this process has
heard sync goes offline (no sync within 2 minutes), the relay's round (`tick`,
`_note_silences`) writes the time of the daemon's last sync to the group's paired-printer
record as `silent_since`, one write at that moment and not one a minute, with a
`daemon_offline` line (`group`, `daemon`, `silent_since`); a record that already holds that
time is left alone, however long the daemon stays off. The line is written only by the
process whose write stored the time: during a deploy, a process that finds the time
already written by the other one, on its conditional write's retry, writes neither the
record nor the line. `GET /api/printer` answers
`silent_for_s`, the seconds since that sync as the front server reckons it at the answer,
so the wizard can say how long a printer has been silent even after a restart of the front
server, whose memory alone would lose it. A daemon that goes silent just before a restart of
the front server has no time written, since the relay's memory of its last sync is lost:
after a restart, a paired daemon not heard from within two minutes, for which the record
holds no time, is shown as silent "for at least" the time since the front server started:
`silent_at_least` true, and `silent_for_s` the seconds since the front server started.
Nothing is written for it. A recorded time that survives a restart is used as it is, with
`silent_at_least` false. A store that refuses the write leaves the printer `offline` (its
memory still has the last sync), writes `record_write_failed` with `what` `silent_since`,
and is tried again at the next round. **Built meanwhile:**
[Clearing the recorded time of silence](README.md#clearing-the-recorded-time-of-silence):
the guide's recommendation; the daemon's next sync clears `silent_since` to `null`
(`clear_silence`, before the sync is answered and whatever the clearing's outcome), and a
clearing write that the store refuses is written in the log and tried again at each
following sync until it succeeds, the record in memory still holding the time. A second
outage writes its own time.

*Tests* (`relay/tests/test_relay_rhythms.py`): a daemon that goes offline writes the time
of its last sync once, with its line, and stays at one write over an hour of rounds (fake
clock), nothing written while it is still online at two minutes; after a restart of the
front server `silent_for_s` is counted from the same time, with `silent_at_least` false,
and nothing more is written; a daemon silent from just before a restart is shown, two
and a half minutes after the restart, as silent for at least the time since the restart,
with `silent_at_least` true and nothing written; a store that fails the write leaves the
printer `offline` and the failure in the log, and the next round writes it; the daemon's
next sync puts the printer back online and clears the recorded time, once; a clearing
write that fails in a fake store is tried again at the next sync; a second outage writes its
own time; a time another process wrote first is left alone, with no `daemon_offline` line;
the relay's own thread (`start()`) writes it with no call made.

## Keys, limits, stopping and the log in phase 5

Built in phase 5, items 11 to 14 of [By phase](#by-phase). Their relay's half was begun
with the contract's `Relay` ([What the contract's Relay leaves to the later items](#what-the-contracts-relay-leaves-to-the-later-items));
this section is the whole of the four, on both halves, with the tests that hold each.

| Module | What it holds |
|---|---|
| `relay/penguin_delivery_relay/service.py` | `Relay.read_token_and_key`, `key_used` (the new token, `previous_key_used`, `token_key_moved`), `previous_key_daemons`; `_refused` and `_limited` (the lines of every refusal); `trace_text` |
| `relay/penguin_delivery_relay/daemon_app.py` | The gate of every route with a token (limit, HTTPS, version, token, record), the offer's two limits in their order, the sync answer's `token`, `outdated_refused`, the `daemon_version` of every line |
| `relay/penguin_delivery_relay/contract.py` | `RelaySettings.oldest_daemon_version` |
| `daemon/penguin_delivery_daemon/relay_client.py` | `Outdated`, `RelayUnreachable`, the `token` of `sync_answer` |
| `daemon/penguin_delivery_daemon/run_loop.py` | `RunLoop._take_new_token`; `_download`'s wait for a relay that does not answer |
| `tests/secret_guard.py`, `conftest.py` | The guard that finds a secret in any line of any test (`no_secret_in_a_line`) |

### Replacing the relay's secret key

Implements [Replacing the relay's secret key](README.md#replacing-the-relays-secret-key)
and "Replacing a secret" under [Security](../docs/architecture.md#security) in the
architecture. The relay accepts a token signed with either of its two secret keys,
`SecretKeys(current, previous)`, the current one tried first (`read_token_and_key`, which
names the key that verified it). Each paired-printer record notes, in `token_key`, the
first sixteen hexadecimal digits of the SHA-256 (`records.key_fingerprint`) of the key
that signed the token its daemon is known to use: the key of the token collected at
pairing, moved to the current key when the daemon first uses a token under it (below), as
[the contract](../contracts/relay-caller.md) defines the field: the key of the token the
daemon is known to use.

- **A token under the previous key** passes the gate of every route with a token, as one
  under the current key does, and each use writes one line `previous_key_used`
  (`daemon`, `group`, `route`). The sync's answer carries, beside `job`, `holds` and
  `stopping`, a `token`: a new token for the same daemon and group, signed with the current
  key. Only the sync hands it out, since every daemon syncs; the ack, the start gate and
  the ping answer as before. A daemon of an earlier version ignores the field and goes on
  with its old token until the previous key is removed.
- **The daemon saves it first** (`RunLoop._take_new_token`): the new token is written to
  its settings file by `save_token`, then used for every later request, with one line on
  its screen, "PenguinSlicer's secret key was replaced: saved the new token it gave this
  daemon". A token it cannot save (an `OSError`, or a `ValueError` from a settings file
  that no longer parses, which `save_token` reads back) is not used: the daemon goes on with the
  old one, which the relay still accepts, says so, and is handed the token again at its
  next sync; so it never runs on a token its next start would not read. Decided under the
  loop's lock: the loop's sync and a held sync may both carry it, and a token the user
  replaced meanwhile by pairing again is kept.
- **The record moves when the daemon uses the new token.** A request whose token verifies
  under the current key, from a daemon whose record shows another `token_key`, writes the
  current key's fingerprint there, with one line `token_key_moved` (`daemon`, `group`,
  `was`, `token_key`). The move waits for that request, not for the issue, because the
  record is what says whether the previous key may be removed early: a daemon that was
  handed a token and lost it still shows the previous key. A store that refuses the write
  is a `record_write_failed` line with `what` `token_key`; the request is answered as
  usual, and the next one tries again. A token collected by pairing is always issued under
  the current key, and its record shows it from the collection.
- **The daemons still to be given a new token** are `previous_key_daemons()`: each record
  whose `token_key` is the previous key's, `{"group", "daemon", "printer_name"}`, read from
  every paired-printer record at each call. It is the call the contract names for the
  front server's command that lists them, `python -m penguin_front previous-key-daemons`
  ([the front server's details](../front/README-details.md#running-the-relay-from-phase-5)).
- **A token under a removed key** is `401 {"error": "repair"}`, on which a daemon of phase
  5, whose pairing code was used once, blanks its token, makes a new code and says on its
  screen: "PenguinSlicer no longer accepts this daemon's token (its secret key was replaced
  while the daemon was off). Unpair the printer in PenguinSlicer, then type the new
  pairing code there:", with the code.

**The procedure.** A planned replacement, which interrupts no daemon that syncs within a
week:

1. Make a new key: 64 hexadecimal digits from a source of randomness
   (`python -c "import secrets; print(secrets.token_hex(32))"`).
2. In the front server's settings, set `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` to the value of
   `PENGUIN_RELAY_SECRET_KEY`, then `PENGUIN_RELAY_SECRET_KEY` to the new key. The front
   server restarts, as at any deploy.
3. Each daemon's next sync is handed its new token; its next request moves its record. The
   daemons still to be given a new token are those `previous_key_daemons()` lists, which
   `python -m penguin_front previous-key-daemons`, run with the front server's settings,
   prints; the `previous_key_used` lines of the log say the same from the other side.
4. A week after step 2, or as soon as the command lists none if that is sooner, remove
   `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`. A daemon still on the previous
   key then (switched off for the whole week) must be paired again.

An emergency replacement, when a key has leaked: make a new key, set it as
`PENGUIN_RELAY_SECRET_KEY` and remove `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` (the leaked key
is not kept). Every token is then refused, every daemon says on its screen that it must be
paired again, and an administrator of each group unpairs the printer and types the code the
daemon shows.

*Tests* (`relay/tests/test_relay_keys.py`, `daemon/tests/test_daemon_keys.py`,
`tests/test_keys_together.py`): the record shows the key its token was issued under; a
token under the previous key is accepted and answered with a new one that verifies under
the current key alone, the record still showing the previous key until the daemon uses it,
then moved with its line, and `previous_key_daemons` empty; a token under the current key
is answered with none and writes no line; each use of the previous key writes a line,
syncs and a ping alike; the previous key is accepted on the ack, the start gate and the
ping, which hand out no token; a token under a removed key is `repair`; an emergency
replacement refuses every token; `previous_key_daemons` lists exactly the daemons not yet
renewed; a renewed token verifies across a restart of the front server; a store that fails
the move answers the sync and the next sync moves it; an unpairing meanwhile is refused and
writes nothing; a daemon paired after the replacement collects a token under the current
key; no line holds either key or either token; the hosted relay hands the new token only
over HTTPS; a record that names another daemon by the time the move is written is not
moved. In the daemon: the new token is saved and used from then on, saved once; one
that cannot be saved is not used and is taken at the next sync; a settings file that no
longer parses leaves the old token in use; a token the user replaced by pairing again
between the sync's send and its answer is kept; a token that is not a
string is ignored; the client hands the answer's token on without switching. Together,
with the daemon started from its files: a planned replacement renews the token in the
settings file, moves the record, and after the previous key is removed the daemon still
syncs and a send is printed, with no pairing again; a daemon restarted after the renewal
starts with the new token; two replacements in a row leave a daemon that synced between
them paired; after an emergency replacement the daemon says it must be paired again, and
unpairing and typing its new code pairs it under the new key; a daemon with the client of
the previous version goes on with its old token while the previous key is kept, a send is
printed, it stays listed by `previous_key_daemons`, and once the previous key is removed it
is refused `repair`.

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
| A user | `send` that is not a repeat, `cancel`, `stop_following` and `unpair` together, whether answered or refused | 10 | `changes_per_minute` |
| A user | `pair` answered with a wrong code (counted only on a wrong answer, and looked at before each `pair`) | 10 | `wrong_codes_per_minute` |
| A daemon, by the daemon id in its token | syncs (`/printer/daemon/sync`) | 120 | `syncs_per_minute` |
| A daemon, by the daemon id in its token | every other daemon route with a token (ack, start, ping) | 60 | `daemon_requests_per_minute` |
| An address, for a token that does not verify | the same two counts, keyed by the request's `REMOTE_ADDR` | 120 and 60 | the same |
| The whole relay | offers of a pairing code | 60 | `offers_per_minute` |
| An address | offers of a pairing code | 10, which leaves room for five unpaired daemons behind one school's address | `offers_per_address_per_minute` |
| An address | fetches of a sliced file | 30 | `downloads_per_address_per_minute` |

The address is the caller's `REMOTE_ADDR` ([the contract](../contracts/relay-caller.md#the-daemons-requests)),
and the relay applies no proxy rule of its own. **An offer is counted for its address
first,** and only an offer its address allows is counted toward the whole relay's sixty;
an offer the whole relay refuses is given back to its address. So one stranger offering
without pause from one address is refused after ten a minute and uses up nothing of the
other addresses' offers; only six addresses at their ten each fill the relay. Daemon
telemetry's limits are its own ([Daemon telemetry](#daemon-telemetry)).

**Built meanwhile:** those figures, the guide's recommendations
([The rate limits](README.md#the-rate-limits)); and the progress
requests counted apart from the status requests, the guide's recommendation under
[Progress streams through Cloudflare and Railway](README.md#progress-streams-through-cloudflare-and-railway).

*Error report:* `429` `delivery.rate_limited` on every request of the page's that the
contract limits, with `Retry-After` in whole seconds from 1 to 60, its `remedy` "Wait N
seconds, then try again." up to 30 and "Wait a minute, then try again." from 31, and its
message naming what was limited: "Too many questions about the printer.", "Too many questions
about your print.", "Too many wrong codes." or "Too many sends and other changes to the
printer.". A daemon's route answers `429` `{"error": "Too Many Requests: N per 1 minute"}`
with `Retry-After`, with a `daemon_request` line whose `code` is `rate_limited`.

*Tests* (`relay/tests/test_relay_limits.py`, and those of
[The front server's requests](#the-front-servers-requests)): for the status, progress and
changes counts, two users of one group each have their own allowance, the refusal names
what was limited and the wait, and the limit lifts when the minute has passed and only
then; sends, cancels, stop-followings and unpairings share one allowance, a refused one
counted; wrong codes past a user's limit are refused for that user only, and lift; a wait
of up to half a minute is named in seconds; two daemons each have their own allowance of
syncs and of other requests, each lifting after its minute; a daemon's syncs and its other
requests are counted apart; a token that does not verify is counted for its address, not a
daemon's; one address past its offers does not use up the whole relay's; the whole relay
stops at sixty offers a minute and lifts after it; an address past its ten is refused
while another passes; an offer the whole relay refuses is given back to its address, which
has its ten once the relay's minute lifts; the figures are the guide's.

### Stopping

Implements "A deploy" under
[When the daemon, the relay or the printer goes away](README.md#when-the-daemon-the-relay-or-the-printer-goes-away),
the plan's standing requirement "Deploys", and [Restarts and deploys](../front/README.md#restarts-and-deploys)
in the front server's guide. The front server, asked to stop, takes no new requests and
lets the uploads and downloads in progress finish
([Restarts and deploys](../front/README.md#restarts-and-deploys)); that half is the front
server's, and is not exercised by printer delivery's tests. The caller calls `stop()` when
it is asked to stop
([the contract](../contracts/relay-caller.md#start-restart-and-stop)): every held sync is
answered at once with no delivery job and `stopping` true, every subscription's listener is
called with `None`, the relay's thread ends, and from then on no sync is held and every
sync's answer says `stopping`. The daemon then waits up to ten seconds at random before
its next sync ([How often a daemon talks to the relay](#how-often-a-daemon-talks-to-the-relay)),
and a page reopens its stream on the front server that replaces it. Everything a delivery
job needs after the restart is in its record, written before the request that brought it
was answered ([The records of delivery jobs](#the-records-of-delivery-jobs)): so a stop at
any moment leaves the print going on, never started twice, and the delivery job followed
to its end.

**The daemon waits for a relay that does not answer.** Every request of the daemon's is
tried again after its backoff (5 to 60 s, shortened by up to a quarter at random) when the
relay does not answer: the sync for ever, a queued acknowledgement until it is answered,
the start gate for up to ten minutes (`GATE_WAIT_SECONDS`), and the fetch of the sliced
file for the same ten minutes. A fetch that met no answer from the relay itself
(`RelayUnreachable`: no connection, a timeout before an answer, a `5xx` from the relay or a
proxy in front of it) counts as none of its three attempts; only a fetch the relay
answered (a `404`, a body cut off mid-way, the wrong bytes) counts, so that a deploy in the
middle of a fetch never fails the delivery job.

**An installed daemon keeps working.** A change to the relay may add to what it sends a
daemon and never remove or change what an installed daemon relies on: the sync's answer
gained `holds`, `stopping` and `token`, each read by a daemon of phase 5 only when present
and ignored by a daemon of an earlier version. The deploy tests run every deploy again with
`tests/previous_daemon.PreviousVersionClient`, a client that reads the sync's answer as the
daemon made for the previous version (1.0.0) does, its `job` only, and names itself
`penguincam-printer/1.0.0`, and that reads a `403 {"error": "outdated"}` as a plain
failure, as that version knew no such answer; the run loop driving it is this version's,
since what the rule asks of the relay is that it never removes or changes what an
installed daemon reads. The daemon built in phase 5 is version 1.1.0
(`penguin_delivery_daemon.VERSION` and `daemon/pyproject.toml`), the version the relay names
as current, so that the relay tells the two apart.

**Daemon versions,** built on the guide's recommendation
([Daemon versions](README.md#daemon-versions)): the relay reads the daemon's version from
the `User-Agent` of each daemon request (`penguinslicer-daemon/<version>`, or
`penguincam-printer/<version>` from a daemon installed under the first attempt's name),
keeps it in
memory for each daemon, writes it as `daemon_version` on every `daemon_request` line
(`unknown` when the `User-Agent` names none), and answers it in the printer object's
`daemon` `{"version", "outdated"}`, `outdated` true below
`RelaySettings.current_daemon_version` (`1.1.0`) and for `unknown`. A daemon below
`RelaySettings.oldest_daemon_version` is refused on every route with a token and on the
offer of a pairing code, after the limits and the check of HTTPS and before the token:
`403 {"error": "outdated", "version", "oldest"}`, with a `daemon_request` line whose `code`
is `outdated`; a version that cannot be read is never refused, since a proxy may rewrite
the `User-Agent`; versions are compared as up to four numbers, a missing one counting as
0. The fetch of a sliced file (`/printer/download/<delivery>/<download>`) is not refused
for the version: it carries no token, its address is its whole authority, a daemon refused
at the sync is handed no delivery job to fetch, and one that holds a delivery job from
before the setting was raised fetches it rather than failing a print already sent. The
setting is `None`, refusing nothing; a value that is not a version refuses nothing either. A daemon of phase 5 names the refusal on its screen as "outdated: PenguinSlicer
accepts this daemon from version Y on, and this one is X: install the new version of the
daemon on this computer", backs off and tries again, keeping its token; a daemon of an
earlier version reads it as a plain failure and tries again. Self-updating is left to the design of the
single executable.

*Tests* (`tests/test_deploys_together.py`, `tests/test_versions_together.py`,
`relay/tests/test_relay_versions.py`,
`daemon/tests/test_daemon_versions.py`, `daemon/tests/test_daemon_job_flow.py`, and those
of the held wait in `relay/tests/test_relay_rhythms.py` and `tests/test_rhythms_together.py`):
with the daemon's real client and run loop, the stand-in printer and the contract's
`Relay`, a delivery job with no deploy is whole; then the front server is stopped and a new
one started on the same store before each request the daemon makes from the send to the
print's end (43 moments, a printer off for 20 s when the job arrives, a fetch and an
upload of three seconds each, falling in `waiting_for_daemon`, `waiting_for_printer`,
`downloading`, `uploading`, `starting` and `printing`), and again with the stopping
process answering that one request before the new one takes over: each time the print is
started once and runs to its end, the record ends `done` with its moments, no record of the
group is left unended, the daemon keeps its token, the page told `None` follows the
delivery job again to `done` with `sliced_file_kept`, its sequences rising within each
stream, and the printer takes the next send; the same deploys, both ways, with the client
of the previous version, each as whole, every request of its delivery naming version
1.0.0; two deploys in one delivery job; a
replacement that answers nothing for 90 s, at four moments, waited for; a deploy while the
daemon's computer is off during the print, the daemon following it to its end once back.
On the daemon: a relay that does not answer the fetch is waited for and counts no attempt;
a `5xx` on the fetch or a sync is `RelayUnreachable` (`test_daemon_relay_client.py`); one
unreachable for ten minutes fails the fetch with `delivery.download_failed` at the 14th
fetch, before ten minutes and one capped wait; an answered fetch between two outages
starts the ten minutes again. Versions:
every daemon line carries the version; by default no daemon is refused; a daemon below the
oldest version is refused on each route with its line, and changes nothing; its fetch
of a sliced file is answered; one at or above
it, or naming none, passes; an oldest version that is not one refuses nothing; the printer
object names the version and `outdated`; the daemon's client names the refusal on each
route, another `403` stays a plain failure, and the run loop says to install the new
version and tries again. Together: this daemon's `User-Agent` names the current version
and is not shown outdated, while `penguincam-printer/1.0.0` is; with the oldest version set
to the current one, the previous daemon is refused and this one passes; and the client of
the previous version, refused for ten minutes, reads a plain `403`, backs off to the cap
(15 syncs, not 120), keeps its token, and goes on after a deploy that lowers the setting.

### The log

Implements [The log, and daemon telemetry](README.md#the-log-and-daemon-telemetry) and
[Reading what happened](../docs/architecture.md#reading-what-happened). The relay keeps no
log of its own: it opens no file and writes nothing to its output or to Python's `logging`.
It hands each line to the caller's `log(component, event, fields)`, which adds the time
and writes it with every other component's lines into one file each minute in the log
bucket, kept ninety days ([the front server](../front/README.md#the-log),
[the contract](../contracts/relay-caller.md#the-log)): `component` `"relay"` for the
relay's lines (and `"daemon"` for daemon telemetry, [below](#daemon-telemetry)), `event`
the line's name, and `fields` plain JSON (strings, numbers, booleans, lists and objects),
never `time`, `component` or `event`, and with no field whose value is `None` but where a
line says `null` on purpose (a telemetry line's `group` for an unproven report, and the
`daemon` of a `telemetry_day_full` line for an address or the whole relay). A line carries whichever
of `group`, `user_key`, `delivery`, `daemon` and `slice` it concerns, under those names.

- One line for each page's call, event the call's name, with `status`, `group` and
  `user_key`; each refusal adds `code` and the user's display name, `user_name`, and the
  delivery job when there is one, so that every error a user is shown is logged with its
  code, the user key and name, the group and the job.
- One `daemon_request` line for each daemon request, with `route`, `status`,
  `daemon_version`, and `daemon` and `group` once the token is read; each refusal adds its
  `code` (`rate_limited`, `https_required`, `outdated`, `token_invalid`, `unpaired`,
  `not_paired`, `file_unknown`, `sliced_file_gone`).
- `delivery_stage` for each change of a delivery job's state or stage, and the line that
  ends it, `delivery_ended`, with `to_printer_s` (from the send to the start command),
  `printed_s` (from the start command to the end), `ended`, `code` and `size_bytes`
  ([its example](../contracts/examples/relay-caller/log-line-delivery-ended.json)); every
  line about a send carries the user key and the group.
- `delivery_quiet` when a delivery job's report turns stale (the page's "No news from the
  printer since …"), with `stage` and `stale_age_s`, and `delivery_heard_again` when word
  comes back, each with the group, the delivery job, the daemon and the sender's user key,
  so that the change is readable from the log alone, a daemon whose computer slept
  included.
- `pairing_ended` when a daemon another group's record named is paired into a new group
  (`group` the first, `by_group` the new, the daemon and the user key);
  `daemon_in_two_groups` for two records naming one daemon id; `token_reissued` for a
  token that named no pairing, replaced at the next sync; `records_unread` for a first
  round that could not read every group.
- An exception that escapes a daemon route (`daemon_request_failed`) or the relay's round
  (`tick_failed`) carries `error` and its stack trace, `trace`, cut to its last 4,000
  characters (`MAX_TRACE_CHARS`), which name frames and never values. Its `path`, like the
  `path` of a body too large (`too_large`), has any download address cut out
  (`errors.redact`).
- No line holds a pairing code, a token, a download address, a secret key or the printer's
  access code; a line names a printer by its daemon id and group.

The daemon goes on writing its own plain lines on its own screen.

**No secret in any line of any test.** `tests/secret_guard.py`, installed by the conftest
around every test of every suite (`no_secret_in_a_line`), notes every line the contract's
`Relay` hands its caller's `log`, and every secret that passes through printer delivery in
that test: the secret keys given to `Relay` (as given and in hexadecimal), every token it
issues, every pairing code offered or typed (normalised, in its display form and in lower
case), every unguessable part of a download address, and every access code, pairing code
and token a daemon's settings hold, at their creation or set afterwards. At the test's end
it fails the test when a line holds any of them whole. It notes too every line a daemon's
`RunLoop` writes through its `log` (a property while the guard is installed), and fails a
test when one holds any of them but a pairing code, which the screen shows on purpose; a
secret shorter than eight
characters is not looked for, and neither is a part of one. The examples' group id holds the
digits `12345678`, so the tests that pass a daemon's settings through the relay use another
access code.

*Tests* (`relay/tests/test_relay_log.py`, `tests/test_secret_guard.py`): every line of a
whole delivery with a refusal, a cancel and a failure in it is a component, an event and
plain JSON fields without the caller's own; the relay opens no file and writes no output or
log of its own; a send's lines carry the user key and the group; every error a user is
shown is logged with its code, the user key and name and the group, and a refusal about a
delivery job names it; an exception on a daemon route and in the relay's round is logged
with its stack trace; a long stack trace keeps its last 4,000 characters, the exception
at its end; a daemon's request lines name the daemon, the group and the version;
the key lines are plain JSON; a print going on writes one line per sync and no stage line;
the line that ends a delivery job carries its figures (in `test_relay_service.py`). The
guard sees every line of a whole delivery, and finds a token, a pairing code in each of
its forms, a code typed wrong, a download address, a secret key raw and in hexadecimal and
an access code, and an access code or a token set in a daemon's settings after their
creation, each planted on purpose, and nothing in a line without one.

## Daemon telemetry and the words in phase 5

Items 15 and 16 of [By phase](#by-phase): daemon telemetry on both halves, and the words of
printer delivery's sentences. The guide's sections are
[Daemon telemetry](README.md#daemon-telemetry) and
[The log, and daemon telemetry](README.md#the-log-and-daemon-telemetry).

### Daemon telemetry

The daemon notes **reports** about itself as things happen
(`penguin_delivery_daemon/telemetry.py`) and sends them to the relay in a request of their
own; the relay (`penguin_delivery_relay/telemetry.py`) checks each against a fixed list of
events and fields, keeps only those, and hands each to the caller's `log` as one line of
component `daemon`. Modelled on the wizard's reports about itself
([the page's reports](../contracts/wizard-front-server.md#the-pages-reports-about-itself)):
only named fields, cut to their lengths; a size limit; a limit on how many a minute; a report
that is refused is not sent again in a loop. Everything here is printer delivery's alone,
both halves, and in no contract; the front server only routes the request
([the daemon's requests](../contracts/relay-caller.md#the-daemons-requests)) and writes the
lines.

**The request.** `POST /printer/daemon/telemetry`, JSON, with `User-Agent:
penguinslicer-daemon/<version>` as every daemon request, and `Authorization: Bearer <token>`
when the daemon has a token it may use (`RelayClient.telemetry`, ten seconds to answer at
most). The body, at most 32,768 bytes (`MAX_BODY_BYTES`, both halves), measured by the
daemon as the relay client sends it (JSON with its default spaces and every character
outside ASCII escaped, so a message in another language counts six bytes or twelve for
each of its characters): the daemon puts in a request as many of its oldest reports as keep
the whole body within that, and the rest wait for the next request:

```json
{
  "daemon": "d3f8a61c09b27e450",
  "boot": "b71c0e2a",
  "version": "1.1.0",
  "platform": {"os": "Windows", "os_version": "10.0.19045", "machine": "AMD64", "runtime": "CPython 3.12.7"},
  "reports": [
    {"n": 17, "at": "2026-11-28T18:02:09.880Z", "event": "printer_connect_failed", "level": "warning",
     "fields": {"attempt": 3, "reason": "timeout", "took_ms": 10002, "next_try_s": 20,
                "detail": "no answer from the printer's status channel within 10 s"}}
  ]
}
```

| Field | Meaning |
|---|---|
| `daemon` | The daemon id, `d` and sixteen lowercase hexadecimal digits, made at the first `pair` and kept (a daemon with none yet makes it at its first start) |
| `boot` | Eight lowercase hexadecimal digits the daemon makes at each start of its process |
| `version` | The daemon's version, a string of at most 32 characters |
| `platform` | `os` (`Windows`, `macOS`, `Linux` or the system's own name), `os_version`, `machine` (the processor's kind as the system names it) and `runtime` (the language and its version, `CPython 3.12.7`); each a string of at most 64 characters (`platform_facts`) |
| `reports` | 1 to 50 reports, in rising `n` |
| `reports[].n` | The report's number in this `boot`, from 1: each report the daemon notes takes the next, but for a `reports_dropped`, which takes the number of the first report it counts when the relay cannot have taken it (below, under the memory of unsent reports). So the numbers rise through a request, but a `reports_dropped` may carry a lower `n` than reports noted before it, and an `at` later than that of the report after it |
| `reports[].at` | When the daemon noted it, by the daemon's own wall clock, UTC, RFC 3339 to the millisecond |
| `reports[].event` | One of the events below |
| `reports[].level` | `info`, `warning` or `error`, as the event's row gives it |
| `reports[].fields` | That event's fields, and only those |

The relay cuts `version` to 32 characters and each `platform` field to 64, and replaces in
these five any character outside printable ASCII by `?`, so that each of them is at most as
many bytes as characters in the line; a missing one is written `unknown`.

**The answers.**

| Status | Body | The daemon |
|---|---|---|
| `200` | `{"accepted_through": 17}`: every report up to that `n` of this `boot` is taken (kept, or dropped by the relay's rules) | Forgets those reports; sends the rest at the next request |
| `401` | `{"error": "repair"}`, a token that does not verify, or one that names another daemon than the body's `daemon` | Sends its reports from then on without that token, as unproven, at once; its sync's own rules apply to the token |
| `403` | `{"error": "unpaired"}`, a token whose daemon no paired-printer record names | The same |
| `503` | `{"error": "store unavailable"}`, the store failing while the token is proven | Keeps its reports and tries again with the backoff, as for any answer below |
| `400` | `{"error": "…"}`, a body that is not this shape (the text names what is wrong: among them an `n` that does not rise or is past 10¹², and JSON nested deeper than the parser reads, which is "the body is not a JSON object"), or `{"error": "request too large"}` for one over 32,768 bytes | Drops that request's reports, counting them in a `reports_dropped` (`why` `refused`), so that one bad report never blocks the rest |
| `429` | `{"error": "rate limited"}`, with `Retry-After` | Waits that long (at least ten seconds, at most 300) and sends again; keeps its reports |
| anything else, or no answer | | Keeps its reports and tries again with the sync's backoff (5 to 60 s, doubling, shortened by up to a quarter at random, never sooner than ten seconds) |

A telemetry request is not refused for a daemon below `oldest_daemon_version`: telemetry is
what shows why an old daemon fails. It is refused over plain HTTP outside `dev`, as every
daemon route is. Each answer writes one relay line `daemon_request` with `route`
`telemetry`, its `status`, the daemon and its group when proven, and on a `200` `verified`,
`reports` and `accepted_through`. The `200` of an unproven request carries the daemon id the
body claims beside `verified` false and `group` `null`, as its report lines do, so that an
unpaired daemon's story is read by its id like any other; every other answer to an unproven
request writes no daemon id.

A repeat is harmless: the relay remembers, in memory, the highest `n` it took for each key
and skips a report it took already. The key of a verified request is the token's daemon and
the body's `boot`; the key of an unverified request is the request's address with the body's
`daemon` and `boot`, kept apart from every verified key, so that an unverified request
claiming a real daemon's id and `boot` with a high `n` changes nothing of what the relay
takes from that daemon with its token. After a restart of the front server a report may be
written twice, and the reader tells the two apart by `boot` and `n`.

This memory is bounded (`Intake`). For a verified daemon the relay keeps the key of its
latest `boot` only, since a daemon runs one process at a time: a request of another `boot`
than the one kept replaces it. Unverified keys are kept at most 2,000
(`RelaySettings.telemetry_unverified_keys`), the one used longest ago forgotten first, and
each is forgotten an hour after its last request (`telemetry_unverified_key_s`). A forgotten
key only lets a resent unverified request be written twice, marked `verified` false like
the first; so a stranger who varies `boot` grows the memory to at most 2,000 keys (well
under a megabyte) and no further.

**What proves a report comes from a paired daemon.** The daemon's token: one that verifies
with either secret key, names the body's `daemon`, and is named by its group's paired-printer
record. Its reports are written with `verified` true and the token's `group`. A request with
no token is taken too, since a daemon that cannot pair is when telemetry is most needed: its
reports are written with `verified` false and `group` `null`, whatever daemon id the body
claims, and only the events marked "before pairing" below are kept from it; the others are
taken and dropped. A request whose token fails is answered as above and its reports are not
written.

**What a report never holds.** The printer's access code, the token, a pairing code, the
contents of any file, the settings file's text, an environment variable, or a path on the
daemon's computer. The daemon builds every text field through one function (`clean`, and
`clean_trace` for a trace) that replaces each of the secrets it holds (the access code, its
token and any token the relay refused, the pairing code in each of its forms), wherever it
appears and in any case, by `<secret>`, the daemon's home folder and the user's home by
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
(UTF-8). The daemon fits a report to that before it queues it (`fit`): it drops the
outermost frames of `trace`, then shortens `detail`, then `message`, each ending in `…`, so
that an error is never lost for its size; a report that still does not fit, which the first
set of events cannot make, is dropped and counted (`why` `too_large`). The relay does not
trust that fit, since a report without a token can come from anyone: after cutting each
text to its length it fits the report's own fields to 2,048 bytes as the log writes them
(`MAX_REPORT_BYTES`, `fit_fields`; JSON with every character outside ASCII escaped, so
never fewer bytes than the same JSON in UTF-8), in the daemon's order: the outermost frames
of `trace` first, its newest frame kept, then `detail`, then `message`, then each other text
the longest first (of texts of equal length `kind` last, so that the exception's class is
the last to go), and last the newest frame itself, each cut marked by `…`. No event of the
first set has both `detail` and `message`, so which of the two goes first is never seen. A report the
daemon fitted is never cut again by the relay, its wrapping (`n`, `at`, `event`, `level`)
being larger than the spaces the log's JSON adds; a text outside ASCII may be, since its
escaped form is longer than its UTF-8. A field of a fixed
set of words with a word outside it is written `other` when the set has it, and dropped
otherwise; a field of the wrong kind is dropped.

**The events, first set.** "Before pairing" marks the events a daemon with no token may send.

| Event | Level | When | Fields | Before pairing |
|---|---|---|---|---|
| `daemon_started` | info | The process starts (`run`) | `paired` (bool), `previous_run` (`clean`, `cut_off`, `first`), `relay_host` (the relay's host name only), `printer_model` | yes |
| `daemon_stopping` | info | The process stops on purpose | `why` (`keyboard`, `signal`, `unpaired`, `error`), `ran_s` | yes |
| `daemon_unpaired` | warning | A request is answered that the daemon is unpaired (once) | | yes |
| `pairing_offered` | info | The first offer of a new pairing code (never the code) | `code_valid_s` | yes |
| `printer_connecting` | info | Each attempt to connect to the printer | `attempt`, `printer_address` (the printer's address on its own network), `found_by` (`typed`, `discovered`) | yes |
| `printer_connected` | info | An attempt succeeds | `attempt`, `took_ms`, `tls_version` | yes |
| `printer_connect_failed` | warning | An attempt fails | `attempt`, `reason` (`timeout`, `refused`, `tls`, `access_code`, `no_route`, `name`, `other`), `took_ms`, `next_try_s`, `detail` | yes |
| `printer_connection_lost` | warning | A connection that was up drops | `connected_s`, `reason`, `last_document_age_s`, `detail` | yes |
| `printer_reconnected` | info | The first connection after a loss | `out_of_reach_s`, `attempts` | yes |
| `relay_unreachable` | warning | The relay answers again after one or more failed requests | `for_s`, `failures`, `last_reason` (`timeout`, `refused`, `tls`, `name`, `challenge`, `http_5xx`, `other`), `detail` | yes |
| `computer_slept` | info | The wall clock moved more than 30 s further than the daemon's own clock over one wait of the loop | `slept_s` | yes |
| `daemon_late` | warning | A wait of the loop took more than 5 s longer than asked; at most one in ten minutes | `asked_s`, `took_s`, `doing` | yes |
| `reports_dropped` | warning | Reports were dropped (the memory full, a refused request, a report too large) | `count`, `why` (`memory_full`, `refused`, `too_large`), `since` | yes |
| `job_received` | info | A sync's answer hands it a delivery job | `delivery`, `size_bytes` | no |
| `fetch_done` | info | The sliced file fetched and checked | `delivery`, `took_ms`, `bytes`, `attempts` | no |
| `fetch_failed` | warning | One attempt at the fetch fails, answered or not | `delivery`, `attempt`, `reason`, `detail` | no |
| `upload_done` | info | The file uploaded and its size seen on the printer | `delivery`, `took_ms`, `bytes`, `attempts`, `tls_version` | no |
| `upload_failed` | warning | One attempt at the upload fails | `delivery`, `attempt`, `reason`, `detail` | no |
| `gate_answered` | info | The start gate answers, or cannot be reached (`unreachable`) | `delivery`, `outcome` (`start`, `cancelled`, `refused`, `unknown`, `unreachable`), `took_ms` | no |
| `start_sent` | info | The start command is sent | `delivery`, `after_gate_ms` | no |
| `first_status_after_start` | info | The first whole, fresh status document the printer sent after this process's start command | `delivery`, `after_ms`, `printer_state`, `shows_print` (bool), `stage_code` | no |
| `job_ended` | info | The daemon's own part of the delivery job is over, at its first acknowledgement: the print started (`ok` true, sent at the start's acknowledgement, seconds after the start and long before the print ends) or the job ended unstarted. The print's own end is the relay's `delivery_ended` line, not a report of the daemon's | `delivery`, `ok` (bool), `code`, `stage` | no |
| `error` | error | An exception the daemon catches, and an error it reports (a token it cannot save, a note of a start it cannot write) | `doing` (`starting`, `pairing`, `syncing`, `connecting_printer`, `fetching`, `uploading`, `starting_print`, `watching_print`, `saving_settings`, `telemetry`, `other`), `kind` (the exception's class), `message`, `where` (the innermost frame inside the daemon, `module:function:line`), `trace` (the frames inside the daemon and the printer library, `module:function:line`, newest last, joined by ` > `, no values), `delivery` when one is concerned | yes |

The table is `EVENTS` in both halves, and the fixture file `events.json` (below) holds the two
to the same list. The fetch and the upload each start with no report of their own; their
`took_ms` says how long they took, and the `fetch_failed` and `upload_failed` of each attempt
say what went wrong. An event not in this list, or a field not in its row, is dropped by the
relay and counted in one relay line `telemetry_unknown` (`daemon`, `event`, `count`) at most
once a minute for each daemon, written at the daemon's next request or the relay's next
round. The `tls_version` of an upload is the version of the upload's own data connection
(`PrinterLink.upload_tls_version`): `PrinterLink.upload` wraps `ntransfercmd` on the
printer library's `ftps` object for that one upload, the call ftplib's transfer opens the
data connection through, reads the connection's `version()` there and takes the wrapper off
again; a plain connection, or an upload refused before its data connection opened, names
none, and the field is then left out. The upstream check pins that the library's
`storbinary` opens its connection through the object's `ntransfercmd`
(`test_the_upload_opens_its_data_connection_through_ntransfercmd_of_its_object`), and the
suite against the simulated printer reads `TLSv1.2` and `TLSv1.3` from its two scenarios.

**Where the daemon notes each.** The printer's connection: `PrinterLink` hands what the
printer library underneath says (paho's `on_pre_connect` for each attempt, `on_connect_fail`
inside the handler of the error, so that the error gives the reason; the connect hook's
reason code, 4, 5, 134 or 135 being the access code refused; the disconnect hook) to
`on_connection`, which is `PrinterWatch`; the wait before the next attempt is the library's
doubling delay, from one second to 120. The relay out of reach: `RelayWatch`, fed by every
failed and answered request of the run loop and of telemetry itself, the reason read from the
words `RelayClient` gives each failure. The computer asleep and the daemon late: `LoopWatch`,
around each one-second wait of the loop. The rest: the run loop (`_note`, `_note_error`) and
`run` (`daemon_started`, `daemon_stopping`, an error while starting). `found_by` is
`discovered` when the settings hold the printer's name, which only the printer's own
announcement gives, and `typed` otherwise.

**The daemon's memory of unsent reports.** At most 500 reports (`QUEUE_REPORTS`), in memory
only. Past it the oldest is dropped and counted (never a `reports_dropped` waiting to be
sent); the next request notes a `reports_dropped` for each reason with the count and the
time of the first drop (`since`). It takes the `n` of the first report it counts, which
that report's drop left free (`_say_dropped`), and so stands where that report stood: for a
full memory and for a refused request, whose reports are the oldest, at the head of the
next request, so that `n` still rises through the request. When the relay may have taken
that `n` already (the report was in a request in flight, or the relay's `accepted_through`
has passed it), the report takes a new `n` and goes in its turn, since the relay skips any
`n` it took. Holding it in a full memory drops one more, said in the next. The daemon sends one request when it has a report and ten
seconds have passed since its last request (`EVERY_S`), at once for the first report after a
start; never more than one request is in flight (`send_due`); a held sync never delays it,
since the run loop sends it at the start of each tick, apart from the sync and its backoff,
while the held sync waits on a thread of its own. At a stop, `run` notes `daemon_stopping`
and makes one last request (`flush`); what it cannot send is lost with the process. As
built, `why` is `keyboard` for Ctrl-C, `error` for a start that failed, and `signal` when the
loop returns of itself; a termination signal (`SIGTERM`, a service manager's stop) is not
caught, so it sends no `daemon_stopping` and the next start says `cut_off`; and `unpaired`
is never written, since an unpaired daemon does not stop but waits to be paired again. Whether
the previous run was cut off is known from a marker file in the daemon's home (`running`,
`paths.DaemonHome.running`), written `running` at start and `stopped` at a stop on purpose,
so that a daemon with no marker is `first`; it holds no secret.

**The relay's limits.** For a verified daemon: 12 requests a minute (`429` past them;
`telemetry_requests_per_minute`), twice an honest daemon's six, so that a window that counts
seven and the request sent at once after a start are never refused; 60 reports kept a minute
(`telemetry_reports_per_minute`; the rest of a request answered by an `accepted_through` that
stops before them, so the daemon sends them later); 5,000 reports a day
(`telemetry_reports_per_day`; past them the relay takes and drops the rest of the day's).
Unverified, counted for the request's address: 60 requests a minute
(`telemetry_unverified_requests_per_minute`), twice the thirty that five unpaired daemons
behind one address make at six each, 30 reports kept a minute and 1,000 a day
(`telemetry_unverified_reports_per_minute`, `telemetry_unverified_reports_per_day`); and for
the whole relay, 300 unverified reports a minute and 10,000 a day
(`telemetry_relay_unverified_reports_per_minute`, `telemetry_relay_unverified_reports_per_day`),
past which the relay keeps no unverified report until the minute or the day is out; a paired
daemon is not touched. A day is the UTC day of the front server's clock; when it ends (at the
relay's next round or next telemetry request) the relay writes one line
`telemetry_day_full` (`daemon`, `scope`, `count`, `day`) for each count that dropped reports:
`scope` `daemon` with the daemon's id, `address` or `relay` with `daemon` `null` (no address
is written in a line). The minute's counts are the rate limiter's fixed windows, as every
other limit of the relay.

**What the limits allow into the log.** A line is at most about 2,750 bytes, in either of
its JSON forms: the report's own fields, which the relay holds to 2,048 bytes as the log
writes them, and at most about 700 of the fields the relay and the front server put before
them (the ids, the version of at most 32 characters, the four platform fields of at most 64,
the two times, the component and the event, with their names). The largest line the relay
writes for any event of the first set, with every text of four-byte characters and every
field at its longest, is 2,748 bytes as the front server's log writes it (measured on Sun
2026-11-29). So one paired daemon writes at most about 14 MB a day (5,000 lines); one
address without a token at most about 2.75 MB a day (1,000 lines); and all unverified
reports together, from however many addresses, at most about 27.5 MB a day (10,000 lines),
which is the most a stranger can add. The log bucket keeps ninety days.

**The line each report becomes.** The relay calls `log("daemon", <event>, fields)` with, in
this order: `daemon`, `group`, `verified`, `daemon_version`, `os`, `os_version`, `machine`,
`runtime`, `boot`, `n`, `daemon_time` (the report's `at`), `level`, then the event's own
fields in the order of its row; the front server adds `time`, its own clock, so that the two
clocks sit side by side ([the example](../contracts/examples/relay-caller/log-line-telemetry.json)).
The relay's own lines about the same daemon carry the same `daemon`, so that one daemon's
story is every line with that `daemon`, read in order of `time`, and within one `boot` of
`n`.

**Carrying it to another language.** What a daemon in Rust or Go must keep: this request,
these answers and what the daemon does on each; the daemon id and `boot` and `n`; the events
and fields of the table with their types and lengths; the cleaning of every text; the
memory of 500; one request at a time, every ten seconds at most, waiting on `Retry-After`.
The protocol is kept in files a daemon of any language can be checked against, in
`delivery/relay/tests/fixtures/telemetry/`: `events.json`, an example report of each event
with exactly its fields, its level and whether it may be sent before pairing, which the
relay's tests send and both halves' tables are checked against; `exchanges.json`, example
requests with the relay's answer to each (accepted with the token and without it, a token
that does not verify, an unpaired daemon's token, two bodies not of the shape); and
`scripted-run.json`, the reports of one scripted run (a cut-off previous run, two refused
connections, pairing, a connection lost and back, one delivery job, one exception in the
printer library at the upload), which `tests/test_telemetry_together.py` compares with what
the daemon sent, field by field, ignoring only the fields that measure time and an error's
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
pairing"; a bad token is `401`, a token naming another daemon `401`, an unpaired daemon's
token `403`, and nothing is written; a store that fails while a token is proven is `503`
and the daemon's reports are taken at its next request; plain HTTP outside `dev` is `403`;
a daemon below the oldest version is not refused its telemetry; a body of exactly 32,768 bytes is taken and one of
32,769 is `400`, as is one of 51 reports and one that is not JSON, and each other body not
of the shape is `400` naming what is wrong (with or without a token), JSON nested 15,000
deep and an `n` past 10¹² among them; a number past 10¹² is dropped; a missing version or
platform field is written `unknown`; a verified daemon sending
every ten seconds, with its request at once after a start, is never refused, and the
thirteenth request in a minute is `429` with `Retry-After`; 61 reports in a minute answer
`accepted_through` the sixtieth; the 5,001st of a day is dropped and the day's line written
when the day ends; unverified reports past 30 from one address wait while another address
still passes; unverified requests past 60 a minute from one address are `429`; the whole
relay keeps at most 300 unverified reports a minute and a paired daemon still passes, and
a report the full relay refuses is not counted against its address; the
10,001st unverified report of a day is dropped with its one line; one address past 1,000
unverified reports a day is dropped while another passes; a repeated request is written
once, unverified and verified apart; an unverified request naming a verified daemon's id and
`boot` with `n` 10,000 is written as unverified, and that daemon's next verified reports,
from `n` 18, are still written; unverified requests of 2,001 different `boot`s keep 2,000
keys, the first forgotten, and keys unused for an hour are forgotten; a verified daemon's
request of a new `boot` leaves one key for it; each answer writes its request line. In the
daemon (`daemon/tests/test_daemon_telemetry.py`, on fake clocks and a fake relay): the
daemon's table is the fixture file's; a report carries exactly its event's fields, its level,
`n` from 1 and the wall clock to the millisecond; no report holds the access code, the
token, a pairing code in any form, whichever field it was put in, nor a home folder or the
downloads folder; texts are cut, an error's report is fitted to 2,048 bytes outermost frames
first, an exception names its kind, message, `where` and trace with no path; each situation
of the table notes its report (refused, timed-out, TLS, name, no-route connections and the
access code refused, a connection lost and the reconnection, a cut-off previous run, a clock
that jumps, a wait that runs late, a wait 40 s late on both clocks noting `daemon_late` and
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
relay client sends it, and a body the daemon filled to exactly 32,768 bytes is 32,768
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
reports its start and its stop and writes the marker (`test_daemon_cli.py`), and the next run
says whether the previous one was cut off. The upstream check pins the printer library's
hooks PrinterLink reads (`test_upstream_printer_library.py`). Both halves together
(`tests/test_telemetry_together.py`): one daemon's story end to end, read from the log alone,
compared with `scripted-run.json`; and a full memory's `reports_dropped` the first line the
relay writes of the next request. And the guard of every test of the suite
(`tests/secret_guard.py`) searches every report any daemon's telemetry keeps for the secrets,
pairing codes, folders and file contents that passed through the test.

### The words

No sentence of printer delivery that a user or an administrator reads says "student",
"mentor" or "team": every `message` and `remedy` of `CODES` in `errors.py`, every
`stage_label`, every printer stage's words, the text the daemon prints (its screen and its
`pair` command), the log lines and the names in the code. The daemon's computer is "the computer beside the
printer" in a sentence a user reads, and the service is "PenguinSlicer". The relay, in a
sentence of the daemon an administrator reads (its screen, its `--help`, its failure reasons
and the `error` and `detail` of its acknowledgements), is "PenguinSlicer" too, never "the
relay": `tests/test_words.py`'s `test_no_sentence_of_the_daemon_names_the_relay` reads every
string of the daemon's code but its docstrings for the word. The sentences of
the codes the page's example files carry are those of
[the contract](../contracts/wizard-front-server.md#the-codes-of-the-printer-requests) and its
[examples](../contracts/examples/wizard-front/README.md); the rest are written in the same
words, each saying what is in the way and what to do, as the standing requirement "Errors"
asks. The engine's one-line refusal texts (`PrinterRelay._refusal`, read as codes through
`RULES`, "The daemon's computer has not reported since the service started; check the
setup guide.") reach no page: a page reads the code's own sentence.

*Tests* (`tests/test_words.py`, and the guard): no string written in printer delivery's code
(the two halves, the together run, the simulated printer and the scripts), docstrings
apart but for a module's docstring that its `--help` prints (a file naming `__doc__`), says
any of the three words in any case, and the scan finds one planted on purpose, in a string
and in such a docstring;
no code's sentence or remedy, stage label, printer stage's words or printer error's meaning
says them; each code's sentence and remedy that an example file carries matches the code's
own, its figures and optional parts aside (a rate limit's, which the contract's `Relay`
builds for each request, is compared whole in `test_relay_service.py`); and every line a
daemon's run loop writes to its screen in any test of the suite is searched for them at the
test's end.

## The interface the relay offers its caller

The relay offers its caller the contract's `Relay`, its calls and what the caller supplies
([The contract's Relay](#the-contracts-relay)); and, under `/printer/`, the daemon's routes,
which `relay.daemon_app` (`daemon_app.py`) serves and the caller hands every such path to
unchanged ([The daemon's requests to the contract's Relay](#the-daemons-requests-to-the-contracts-relay)
says how each is checked and counted):

| Daemon route | Answers |
|---|---|
| `POST /printer/daemon/pair` `{code, daemon, printer_name, printer_model}`, with the former token as `Authorization: Bearer` after `pair --fresh` | `{token}` once a user has typed the code, else `404` (an offer under a daemon id a group's record names, without that daemon's token, is never on offer) |
| `POST /printer/daemon/sync` | The snapshot, with the job's progress as `job_progress` and `hold`; answers `{job, holds, stopping}` (and `token` for a daemon on the previous key); the job: `id`, `download_path`, `filename`, `created_at`, `size`, `sha256`, `cancel`, `start_granted`, with `start_granted_age_s` and `previous_start` when known |
| `POST /printer/daemon/jobs/<id>/start` `{instance}` | The start gate: `{start, outcome}` with `start`, `cancelled` or `refused`; `404` unknown; `400 delivery.start_without_instance` |
| `POST /printer/daemon/jobs/<id>/ack` `{ok, error, code, detail, fields}` | `{ok: true}`, or `404` (final for the daemon) |
| `POST /printer/daemon/telemetry` | [Daemon telemetry](#daemon-telemetry) |
| `GET /printer/daemon/ping` | `{ok, waiting, online}`. Stores nothing |
| `GET /printer/download/<delivery>/<download>` | The sliced file while the delivery job has not ended and its start command has not gone |

A relay without the telemetry route (one of an earlier version) answers `404` to the
daemon's telemetry requests: the daemon keeps its reports (at most 500) and tries again
with the backoff, which costs it nothing else, since an answered `404` is the relay within
reach and never counts toward a `relay_unreachable`.

## The simulated printer

`simulator/printer.py` plays a Bambu H2S to the daemon over real loopback sockets: MQTT
3.1.1 over TLS for status and commands, implicit FTPS for the upload, as much of each as
the printer library uses, on ports the system picks, with a throwaway certificate made
by `openssl`. Scenario files in `simulator/scenarios/` script it (see
[the scenarios' README](simulator/scenarios/README.md)): a whole print, the 426 upload,
a cut, a short and a refused upload, a start ignored, another file started, an error mid
print, a pause, resume and stop at the printer, and the whole print over TLS 1.2
(`tls12`) and over TLS 1.3 (`tls13`). Four play the printer waiting for a person and the
print going on to its finish, each followed through the relay to `done`: a pause and
resume (`pause_resume`), an error code and a serious HMS entry that appear and clear
(`error_clears`), the filament running out (`filament_runout`) and the front cover opened
(`cover_open`); `error_mid_print` is the error that ends the print. Three play the readings
of round 3: an idle printer reporting stage -1 (`idle_stage_minus_one`) or a stage left
over from its last print (`idle_stage_left_over`) takes the print; and a printer whose
status stream went quiet while someone started a print at it (`quiet_while_busy`) is asked
for a whole report before anything is started, and the answer refuses the job. Three play
the start of review 4: documents with no main state during someone else's print
(`no_main_state`: nothing is started), the previous print's FINISH with our name put on it
after the start command (`left_over_finish`: the job waits for the print, and a left-over
that stays ends `delivery.start_timeout`, never `done`), and a printer that shows the print
90 s after accepting it (`slow_start`: the stage `start_not_shown`, then the print is
followed). `python -m simulator` runs it on its own for a hand-run daemon (see
[Try it on one machine](#try-it-on-one-machine)). `drop_mqtt()` cuts the MQTT connection mid-print,
and `answer_pushall` decides whether the reconnecting library hears anything. A test
plays the print's status documents one at a time; every wait is on the library's own
message callback, which `PrinterLink` hands on through `on_document`, and the library
reconnects after a drop only when the test lets it
([The fakes for threads and the network](#the-fakes-for-threads-and-the-network)).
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

**Every sequence is invented**, from the one real status document recorded (its fields
in the hardware test notes; the fixture `running_as_reported_by_h2s`) and what the notes
say the H2S reports. Replace them with recordings from `record`: the scenarios' README
says how.

`make test-sim` runs the daemon (the real `PrinterLink` and the real pinned library)
against it. One test of it, `test_paired_sent_through_every_stage_to_a_finished_print`,
is the whole delivery through the contract's `Relay`, behind the stand-in caller and
reached through an in-process session: the daemon offers its pairing code, it is typed
through the relay's `pair`, the token is collected, the sample is sent with `send`, and a
subscription follows the delivery job through `waiting_for_daemon`, its collection,
`downloading`, `uploading`, `starting` and `printing` with each of `whole_print`'s printer
stages (levelling the bed,
cleaning the nozzle, printing at 25, 50 and 75 percent) to `done` with `sliced_file_kept`,
the printer free again and the delivery job the user's last print. The job runs inside the
loop's tick (`InlineExecutor`), so the fetch and the upload are each given one second of
both clocks, in which the loop ticks once as its own thread would and syncs the job's
stage; without that second both end within the tick, as on one machine by hand. The suite found two
things the fakes could not: a deadlock in the daemon's
handling of the library's log, and that the library's upload loses the end of the file
when the printer speaks TLS 1.3 (the client closes the data connection with the
printer's session tickets unread, and the reset discards what the printer had not yet
read). `printer.py` now sets the library's own `unwrap` option, which closes the data
connection with a TLS shutdown first; under TLS 1.3 the whole file arrives at the first
attempt. The size check stays the guard either way. The simulator speaks TLS 1.2 unless a
scenario says `"tls": "1.3"`; which the H2S speaks is on the
[hardware checklist](#before-trusting-it-at-the-h2s-what-the-session-at-the-h2s-must-confirm).

Most of the suite's time is the library's MQTT client connecting and its certificate being
made. `PrinterLink.disconnect` sends the MQTT DISCONNECT before stopping the library's
network thread, which otherwise sat out its one-second poll in every test.

## Tests

```
make -C delivery install          # uv sync
make -C delivery test             # the fast suite: no socket, no real waiting
make -C delivery test-parallel    # on two workers, the most a shared machine should run
make -C delivery test-repeat      # ten runs in a row, each in a new random order
make -C delivery coverage         # branch coverage per module
make -C delivery test-properties  # the random sequences: before a commit, and by reviewers
make -C delivery test-sim         # the daemon against the simulated printer
make -C delivery test-upstream    # the upstream check (the library, and test-sim)
make -C delivery test-together    # the together run on real threads and a fake clock
```

The fast suite opens no socket and never waits on the clock: the relay takes a `clock`
and the daemon's run loop a `clock`, a `sleep`, a `rand` and a `stopping` event. The
relay is called through its calls and `daemon_app`'s test client or, for the daemon's
real `RelayClient`, through an in-process session. `tests/link_faults.py` is that session
with faults, its shop (`Shop`) the contract's `Relay` of a `service_fakes.Bench` (its
round every five seconds of the shop's clock, the page's own limits out of the way) with
the daemon pairing as the contract says: every exchange (pairing, sync, download,
acknowledgement, start gate) meets each of timeouts, late answers, resets, DNS and TLS
failures, 5xx, 429 with and without a hint, web pages, truncated and wrongly shaped JSON,
duplicates, slow answers, broken downloads, outages of seconds to hours, flapping, and
restarts of the relay (a deploy: `Bench.restarted`, a new `Relay` on the same store) or of
the daemon between any two exchanges; Hypothesis runs random sequences of faults on both
links. A report's `sequence` is checked to rise within each relay process; across a
restart the relay goes on from the record's, which the contract allows to be lower.
`tests/test_start_decided.py` plays [How a start is decided](#how-a-start-is-decided) on
the same path: the reviewer's sequences one by one, a restart of the daemon, of the relay
and of both at each point between the gate and the settling, then random sequences; it
scales the settings of that section down so each sequence runs in milliseconds.

**The property tests are not in the fast suite.** The three of them (the two random ones
of `test_start_decided.py` and the random faults of `test_link_faults.py`, marker
`properties`) run 260 random sequences in about 5 s, more than the rest of the fast suite
together, so `make -C delivery test-properties` runs them, before a commit and in every
review. The fast suite keeps, in `tests/test_fixed_sequences.py`, one sequence written out by
hand for each of nine known faults (its docstring names them), run through the same
functions with the same invariants. Seven of the nine (G2, G9, G12, G13, N1, N3, N7) are
caught by the random sequences as well. Two are caught only by the fixed sequences: G4
(no wait for a free printer before the start gate is asked) and N2 (the note written only
after the start command): the random sequences no longer reach them, so with either fault
put back `make -C delivery test-properties` passes and only the fast suite fails.

**A real bug fails the properties target within about a minute.** A failing sequence is
reported as it was found, never shrunk (`PROPERTY_SETTINGS` in `tests/link_faults.py`):
Hypothesis takes pytest-timeout's failure for a failing example too, and shrinking it could
run for five minutes past the limit. So each property test ends within the per-test limit
of 30 s (`timeout` in `pyproject.toml`) plus one more run of the sequence that failed, a
few seconds at most, and the target, three tests on two workers, within about a minute.

The three property tests hear the printer through the real `PrinterLink`, over
`ShopLibrary` in `tests/link_faults.py`: a stand-in for the printer library that merges
status documents, keeps the last connection's picture over a reconnect and sends only
partial documents until the printer's whole one arrives. Their faults: a printer slow to
show the print or never showing it, left-over ends with our name, reconnects, quiet
streams, outages, someone starting a print at the printer while it is off the network,
link faults, stop-following, a cancel, a resend, a daemon dying anywhere or on the way to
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

**No test can hang.** Three layers. First, a hard limit per test from outside the test:
pytest-timeout (a dev dependency) fails any test of the fast suite, the simulated-printer
suite, the upstream check or the together run that runs past 30 s (`timeout` in
`pyproject.toml`). Second, every sleep a test injects into the daemon (the run loop's, the
configuration wait's, each command's) is bounded by `conftest.py` with
`daemon_fakes.SleepBound`: past two days of simulated time (`SLEEP_LIMIT_SECONDS`) or
100,000 calls (`SLEEP_LIMIT_CALLS`) the test fails
with `SimulatedTimeExceeded`, which names the function that was sleeping. The run loop's
`sleep` is a property under the tests, so a sleep a test assigns after the loop is made is
bounded too. Third, the fake clocks of both halves count their steps and fail past
1,000,000 (`CLOCK_STEP_LIMIT`), so a loop that moves simulated time cannot grow without limit (the daemon's
clock keeps every sleep in `slept`, which is then at most that long). The shop of
`tests/link_faults.py` bounds its daemons' job threads to twelve simulated hours
(`JOB_SLEEP_LIMIT_SECONDS`), and every wait on a real thread or
event has a timeout far above the time it should take, so a wait that is not woken fails
rather than passes. A start path that waits for ever fails in under a second.

When running a regression or anything that might hang by hand, bound the process that
would hang, not a wrapper around it: run pytest straight from the project's environment
under a time and a memory limit, for example
`timeout -s KILL 120 prlimit --as=2000000000 delivery/.venv/bin/python -m pytest ...`.
A timeout on `uv run` stops `uv` and can leave pytest running.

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
printed lines (`simulator/__main__.py`, `say`), the relay's by hand
(`together/relay_server.py`, `log`) and the name of a recordings file (`cmd_record`). An
entry whose call has gone fails `test_each_listed_stamp_for_people_still_exists`.

`tests/test_wall_clock_guard.py` makes each kind of call on purpose and takes the record
back. What the guard cannot see is a wait on a real event, condition or socket with a
timeout (`Event.wait(10)`, `Condition.wait_for(..., 10)`, `join(10)`, a socket's timeout,
`select.select(..., 0.2)`, asyncio's timers other than `asyncio.sleep`), code outside
`delivery/`, and what a thread does after the session's last check. Each such wait in the
suites is meant as a ceiling, ended by its event long before. The ceilings of the fakes
and of the runs fail when they are reached: `ThreadClock` (`FakeClockStuck`),
`ReconnectGate.wait_for_pending` and `Arrivals.wait_until` raise in the test; a client
that waits at `ReconnectGate` past its ceiling raises on paho's thread and is kept in
`ReconnectGate.failures`, which the suite's `reconnects` fixture turns into the test's
failure (`test_the_fixture_fails_a_test_whose_client_reached_the_ceiling`, in a pytest of
its own on `simulator/tests/gate_cases/`, whose one case passes in its body while a client
reaches the ceiling on a thread of its own: the run must show `1 passed, 1 warning, 1
error`); `together.__main__.joined` fails the together run when the daemon's loop or the
loopback server (`Serving.stop`, `STOP_CEILING`, 5 s) is still running at its ceiling; and
`SimulatedPrinter.stop` fails when one of its threads is (`stop_ceiling`, 5 s), naming how
many; leaving a `with SimulatedPrinter(...)` on an exception, a failed stop is added to
that exception as a note (`and then: ...`) rather than hiding it. Each is
reached on purpose by a fast-suite test. A test's own ceilings
(`thread.join(CEILING)`, `assert ready.wait(10)`) are followed by an assertion of what the
event should have done, kept so by review. But a timed wait used as a sleep, on an event
that nothing sets (`threading.Event().wait(0.3)`), passes the guard: that rule is kept by
review too.

### The fakes for threads and the network

Most of the suite runs on one thread with `FakeClock` (`daemon/tests/daemon_fakes.py`),
whose sleeps move it, and the shop of faults (`tests/link_faults.py`). For code on real
threads:

- **`ThreadClock`** (`daemon_fakes.py`) is a monotonic clock that moves only when a test
  moves it. `sleep(s)` blocks the calling thread until the clock reaches its deadline;
  `event()` makes a `FakeEvent` (`set`, `clear`, `is_set`, `wait`) whose `wait(s)` ends
  when the event is set or the clock reaches the deadline. Given as a run loop's `clock`
  and `stopping`, `stop()` ends the job thread's wait at once with the fake clock never
  moved. By hand, `advance(s)` wakes every thread then due before it returns, and
  `wait_for_waiters(n)` waits for the event "n threads have reached their wait". In turns
  (`in_turns=True`), the threads that `join()` (and `leave()` when they end) move it
  themselves: when every one of them waits on it, the clock jumps to the earliest
  deadline, so a thread busy in a socket holds time still. Every wait has a ceiling of
  real time, `THREAD_CLOCK_CEILING` (10 s), past which the test fails with
  `FakeClockStuck`. `daemon/tests/test_daemon_fakes.py` tests it.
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
| Fast | `TestStoppingWithAJobInFlight`'s two tests (`test_daemon_run_loop.py`) | The job thread runs on a real worker thread with the loop's default sleep on a `ThreadClock` event; the test waits for it to reach its wait, then calls `stop()`, and checks the fake clock never moved |
| `test-sim` | `test_a_reconnect_with_no_new_document_keeps_the_old_age` | Drop, wait for the client at the gate, five minutes on the fake clock, release one reconnect, then the printer hears the pushall and answers nothing |
| `test-sim` | `test_the_simulated_printer_runs_on_its_own_and_plays_a_print` | `simulator.__main__.run` takes a `clock`; each round the test waits for the simulator to reach its wait, moves the clock a step (3 s), and waits for that round's document to arrive |
| `test-together` | The two tests of the together run, marker `threads` | `together.__main__.run` takes one `clock` for the relay (through `RunClock`), the daemon and the page: `RealTime(speed)` by hand, a `ThreadClock` in turns in the tests, with the daemon's job thread taking part through `TakingPart` and the daemon's loop sleeping on its own `stopping` event of that clock; the loopback server stops on an event (`Serving`), not on socketserver's half-second poll, and `test_the_loopback_server_stops_at_once_when_woken` pins the wake. A third test reaches the run's deadline on the fake clock. A fourth, `test_a_job_thread_busy_on_the_printer_holds_the_run_still`, holds the job thread in an upload on an event it controls and checks that the caller and the daemon's loop both wait, that three threads take part (`ThreadClock.taking_part()`) and that the clock has not moved; and that none takes part once the run ends. It fails when any of the three parties does not join or the job thread does not leave |

Each of the six still fails when what it pins is broken by hand: a `stop()` that does not
set its event (the two fast-suite tests fail at the fake clock's ceiling), a reconnect that
makes the old report fresh (the age reads 0, not 300), a simulator that never steps
("the print never finished").

`daemon/tests/hardware_smoke.py` starts a real print on a real printer and is never
collected (`make hardware-smoke`).

## Before trusting it at the H2S: what the session at the H2S must confirm

Every printer sequence here is invented from one recorded document. A session at the real
H2S, with `record` running, settles these:

- [ ] `record` through one whole print, one print stopped on the screen, and one paused
      by hand; put the files in `simulator/scenarios/` as its README says and run
      `make test-sim`.
- [ ] **Whether the H2S sets `print_error` while a print is paused** (filament run out,
      door open, paused by hand), and whether it sets it for a moment while it keeps
      printing. The daemon reads either as waiting for a person, never as an end; if the
      H2S instead goes to `FAILED` for something a person can clear, the job ends `failed`.
- [ ] **What an idle H2S reports for `stg_cur`** (255, -1, or the last print's stage) at
      power-on, after a finished print and after a stopped one, and what it reports in the
      first seconds after a start command (the port read `IDLE` with a heating stage as a
      print beginning; now `IDLE` is no print whatever the stage, so the start wait simply
      goes on until `PREPARE` or `RUNNING` arrives). Any `gcode_state` it sends that the
      table does not list refuses every send (`delivery.printer_state_unrecognised`) and
      must be added to `PRINTER_VALUES`.
- [ ] **That the H2S accepts a start from its finished and failed states without anything
      being cleared at the printer first**, and how long `gcode_state: FAILED` and
      `print_error` stay after a print is stopped on the screen. A printer whose last print
      ended is treated as free; if the H2S refuses a start until its screen is cleared, the
      remedy sentences of `delivery.print_stopped` and `delivery.print_failed` change to
      say so.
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
- [ ] The codes for a stop on the screen (assumed `PRINT_ERROR_0300400C`), for filament
      run out (assumed `PRINT_ERROR_07008011`) and for an open door (assumed
      `PRINT_ERROR_0500400E`).
- [ ] The TLS version on port 990, and whether a whole file arrives. The daemon gathers the
      version itself: `upload_done`'s `tls_version` is the upload's data connection's, and
      `printer_connected`'s that of the status channel, so the relay's log of the session
      holds both.
- [ ] The format of the `LIST` lines and the size listed for an uploaded file.
- [ ] The H2S's answer to a delete for a file it does not have. The daemon takes a `550`
      that says there is no such file ("No such file", "not found", "does not exist") as
      that answer and logs that the file was not on the printer; any other answer, such as
      `550 Delete operation failed.`, is logged as a warning that the removal could not be
      confirmed, with the answer.
- [ ] A print shows its stages in order and `remaining_min` is minutes.
- [ ] A cancel during the upload removes the partial file from the printer's list.

**What the session needs beyond `record`.** `record` captures prints started some other
way (from the printer's screen, or from Bambu's own slicer), which is what the simulated
printer needs. The lines above about what the H2S reports after a start command need a
print started by the daemon, and that needs a relay the daemon can reach, the daemon's
`run` command and a sliced file to send. `pair` needs the address with `--backend`; the
daemon has none of its own. Two relays can be
started by hand. The local one of [Try it on one machine](#try-it-on-one-machine)
(`uv run python -m together.relay_server`), the contract's `Relay` behind the stand-in
caller, binds 127.0.0.1 only, over plain HTTP, and signs every request in as one user, so
it is for tests on one machine only, with the relay and the daemon on the same computer;
it must never be given a network address, since anyone who reached it could start a
print. The other is the front server, which runs the relay behind its own sign-in (on one
machine, its development identity, which signs in a made-up user)
([the front server's details](../front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)):
the joined suite runs it with the daemon on the same machine. A daemon reaching it from
another computer, with the front server started with `--host` on the printer's network
and the daemon paired with `--backend` and `--dev`, has not been tried; hosted, it is
phase 3's. For the session,
[the walk for the session at the H2S](../docs/guides/session-at-the-h2s.md) runs the front
server on the daemon's computer, listening on 127.0.0.1 (its Setup A), or on a Mac the
daemon's Windows computer reaches through an SSH tunnel to that Mac's 127.0.0.1 (Setup B).
The front server started with `--host` on the printer's network (Setup C) needs no tunnel,
but with the development identity it signs in whoever opens its address, so anyone on that
network could pair, send and unpair while it runs: the walk leaves it to the owner, for a
network with nobody else on it, and does not recommend it. Whether `record` and `run` can be
connected to the printer at the same time is not known (the simulated printer takes both).
So the session has two parts: recording prints started at the printer, and a print started
by the daemon with recording, written as the walk and tried against the simulated printer
(batch printer-h2s-session-walk,
[its record](../docs/orchestration/printer/records/printer-h2s-session-walk.md)). Two
things the walk found: the record command saves the printer's status as the printer library
merges it, sampled twice a second and only when it changed, so it cannot show whether the
H2S sends whole documents or changed fields, nor how often it repeats an unchanged one; and a
recording becomes a working scenario only once its print's name is replaced by `{subtask}`
([the scenarios' README](simulator/scenarios/README.md)).

**On the daemon's computer.** Nothing here has run on Windows, the likely daemon's
computer for the session at the H2S; on Windows the commands take `py` in place of `python`.
This list comes from the builder of the hardening and was not checked by a review:

- [ ] `py -m pip install .\delivery\daemon` works in a fresh Python 3.11 or newer.
- [ ] `py -m penguin_delivery_daemon pair` writes
      `%LOCALAPPDATA%\PenguinDelivery\config.toml` and prints the run command.
- [ ] `py -m penguin_delivery_daemon run` connects, logs "paired with PenguinSlicer" and the
      idle line, and Ctrl-C stops it cleanly.
- [ ] `status` and `record --seconds 10` run.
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
| `bambulabs_api` | daemon | `daemon/pyproject.toml` | MQTT over TLS to the printer, the FTPS upload, listing and deleting, the start command, the status document |
| `paho-mqtt`, Pillow | the printer library | `daemon/pyproject.toml`, moved with it | Its MQTT client (which `printer.py` reaches into), and an import it makes |
| `requests` | daemon | `daemon/pyproject.toml` | HTTPS to the relay |
| `tomli-w` | daemon | `daemon/pyproject.toml` | Writing the configuration file |
| Flask, itsdangerous | relay | `relay/pyproject.toml` (ranges) | The routes, and signing the daemon's token |

A test fails if any other file of the daemon's source names one of the pinned versions.

**The seam.** Every call into `bambulabs_api` is in
`daemon/penguin_delivery_daemon/printer.py`; a test fails if any other module imports it.

**The upstream check**, `make test-upstream`, runs
`daemon/tests/upstream/test_upstream_printer_library.py` against the installed library
(each test's first line says what it protects: the calls and their arguments, the ports,
the merged status document, the GcodeState and PrintStatus tables, the start command's
payload, the upload's replies and what it swallows, the listing, the message hook the
report's age is measured from and the last document kept across a disconnect, `pushall`,
the paho client's `disconnect`, the FTPS `unwrap` option) and the simulated
printer's suite, which drives the same library over sockets.

**Patches.** None. Two gaps were closed from outside, in `printer.py`: the library's
misleading log lines are taken over, and paho's callback exceptions (a status document
that is not JSON would otherwise end the library's network thread) are suppressed on the
library's client. The daemon accepts any certificate the printer presents, on MQTT and on
FTPS alike.

### Taking a new upstream version

1. `make -C delivery upgrade-printer-library VERSION=x.y.z`. It moves the library's pin in
   `daemon/pyproject.toml`, frees the pins of what the library pulls in (`paho-mqtt`,
   Pillow), re-locks, pins those two to what the lock resolved (pip on the daemon's computer
   reads `pyproject.toml`, not `uv.lock`, so it installs exactly the set the check runs
   on), installs, prints what changed in `uv.lock`, stops if any patch is kept, and runs
   the upstream check.
2. Read the diff of `daemon/pyproject.toml` and `uv.lock` for a new dependency the
   daemon's computer would have to install.
3. When the check fails, the first line of each failing test names the assumption. Fix
   it in `printer.py` alone, bring `FakeBambuPrinter` in `daemon/tests/daemon_fakes.py`
   and the fixtures in line, and run `make test`. If the library now reports an error or
   progress in a way `printer.py` cannot work around, a small patch is allowed: kept as a
   file against the named version in `daemon/patches/bambulabs_api/<version>/` with a
   note, plus the step in the upgrade command that applies it.
4. Confirm at the printer with `make hardware-smoke`.
5. To go back, run the command with the old version.

**Patches.** None is kept, and none is needed: the one gap found (uploads losing their end
under TLS 1.3) is closed by the library's own `unwrap` option, set in `printer.py`.
Applying patches is therefore not built; the command stops with a message if a patch
appears under `daemon/patches/bambulabs_api/`, so the first patch must come with the step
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
  tests), and `daemon/pyproject.toml` and `uv.lock` came out byte for byte as they were.

For the relay's Flask and itsdangerous, widen the range in `relay/pyproject.toml` and run
`uv lock --project delivery --upgrade-package <name>` and `make test`.
