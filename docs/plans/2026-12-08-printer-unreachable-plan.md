# A printer that PenguinSlicer cannot connect to: build plan

Written Tue 2026-12-08, Pacific time. It gives no time estimates and no priorities.

**What gets built.** When PenguinSlicer cannot connect to the paired printer, the printer
details say what was observed, when the printer was last connected and what to do. The
printer connector finds a printer whose IP address changed and reconnects by itself. A user
changes the access code or the IP address from the page.

**Read first:** [the design](../specs/2026-12-07-printer-unreachable-design.md), which holds
every word a user reads, and [its reference](../specs/2026-12-07-printer-unreachable-reference.md),
which holds the mechanisms. Then the four contract sections headed "To be built: a printer
that cannot be connected to", moved at integration into their contracts' bodies as "A printer
that cannot be connected to": in [the connector and the relay](../../contracts/connector-relay.md#a-printer-that-cannot-be-connected-to),
[the relay and its caller](../../contracts/relay-caller.md#a-printer-that-cannot-be-connected-to),
[the wizard and the front server](../../contracts/wizard-front-server.md#a-printer-that-cannot-be-connected-to)
and [the error report](../../contracts/error-report.md#printer-deliverys).
Then the repository's `CLAUDE.md`, and the `README-details.md` of the component you change.

Every name that passes between two components is already in those contract sections: the
routes, the fields, the abilities, the states, the results, the events, the log lines and
the error codes. You do not choose any of them. If one turns out to be wrong or missing,
stop and say so in your report rather than inventing a second name; the contracts are
changed once, at integration, never by one unit alone.

## Contents

- [The four units](#the-four-units)
- [What cannot be used twice at once](#what-cannot-be-used-twice-at-once)
- [Shared files](#shared-files)
- [Decisions this plan takes](#decisions-this-plan-takes)
- [Integration](#integration)
- [Verification](#verification)
- [What stays believed after the build](#what-stays-believed-after-the-build)

## The four units

Each unit is built on its own branch off `build/printer-unreachable`, in its own worktree,
by one builder. Each unit's fast suite passes on its own, against fakes of the other units
made from the contract sections. No unit reads an example under
`contracts/examples/to-be-built/` from a test: copy what you need into your own test
fixtures, and integration swaps them for the moved examples.

### Unit A: the printer connector

**Owns:** `delivery/connector/` (code and tests), `delivery/simulator/` (code, scenarios and
tests), and three files of the relay's folder that hold the connector's list of telemetry
events: `delivery/relay/tests/fixtures/telemetry/events.json`,
`delivery/relay/penguin_delivery_relay/telemetry.py` (its table `EVENTS` only) and
`delivery/relay/tests/test_relay_telemetry.py`.

**Builds:** the probe; the file of the last connection, written by `pair` and by `run`; the
eight cases and their order; the search and its rhythm; listening for the announcement
during `run`; the serial check on the status port and the file port; following; asking the
printer its model; taking a connection change and reporting its results; the snapshot's new
keys (`boot`, `os`, `outage`, `followed`, `connection_change`, and the printer's `address`,
`found_by`, `found_age_s`); the three abilities on the connector's side; the five telemetry
events; every new interval as a hidden setting of `run`. The simulated printer gains a
rejected login, closed ports, a status port that opens late, a certificate with another
serial number, a new access code accepted, and a second address.

Why the telemetry table sits with this unit: the connector's suite holds its own `EVENTS`
equal to `events.json`, row for row, and so does the relay's. The five new events are the
connector's. If unit B also edited that file, the two suites would disagree until
integration.

### Unit B: the relay and the front server

**Owns:** `delivery/relay/` but for the three files above, and `front/` (code, tests,
`README.md`, `README-details.md`), but for the guide page's file that unit D adds.

**Builds:** the relay's side of the three abilities; reading the snapshot's new keys; the
outage in memory and the paired-printer record's new fields (`printer_serial`,
`connector_os`, `printer_lost_at`, `printer_lost_at_least`, `address_entered`, and the model
and the name written from syncs); the time of loss for each kind of connector; the printer's
`id`; the printer object's new fields and the new rule for `name`; the call
`connection_change` and the change's life in the relay's memory (`sending`, `collected`,
`done`, `not_collected`, `forgotten`, `too_old`); the sync answer's `connection_change` and
the fifth cause that answers a held sync; the relay's lines `printer_outage`,
`printer_case`, `printer_connected`, `connection_change`,
`connection_change_result_dropped`; the four error codes. In the front server: the route
`POST /api/printer/connection-change` and its `front.bad_request` checks; the report
`printer_case_shown` with its field `printer_case`; the rule that no line holds `values`.

### Unit C: the wizard

**Owns:** `wizard/` (code, tests, browser tests, `README.md`, `README-details.md`). It does not
need `onshape/`: the page's line for a case goes through `POST /api/reports/failure`, which
both homes of the page already use.

**Builds:** every text and step of every case, with each value present and absent; the
heading and its second line; the last-connected sentence in its three forms; the line about
the computer; "Not connected" on the icon, fitting the header at 320 px beside the badge;
the Send step's four lines; the troubleshooting details; the followed printer's notice for
24 hours; the two fields with their labels, their lines under the field and the tab's
memory (send again, forget, replaced); the page's line when it first shows a case; the
links to the guide page. The wizard's fake front server gains the route and the fields.

### Unit D: the guide page for the printer connector

**Owns:** `docs/guides/printer-connector.md` (new, from a draft that unit D removed once the
guide replaced it; it is in the repository's history),
`front/src/penguin_front/guide_pages/printer-connector.html` (new, made by
`python3 front/scripts/render_guide.py docs/guides/printer-connector.md`),
[How to pair a printer](../guides/how-to-pair-a-printer.md) (a section on a changed access
code or IP address, which no longer needs a visit to the computer) and
[the session at the H2S](../guides/session-at-the-h2s.md) (every
row the design and the reference mark believed, to be looked at in the next session at the
H2S).

**Builds:** the guide page at `/guides/printer-connector`, whose headings give the two
anchors the contract fixes, `#check-that-it-is-running` and `#restart-it`. The guide is
written for a person at the computer running the printer connector, by the rules for guides
in `CLAUDE.md`. `render_guide.py` needs the owner's document viewer on the machine; if it is
not there, unit D commits the Markdown and says so, and the page is rendered at integration
on a machine that has it. The front server's suite fails while a page and its guide disagree,
so the Markdown and the page are committed together or not at all.

## What cannot be used twice at once

- **The joined suite** (`make -C together test`) runs once, at integration, on the joined
  branch. No unit runs it: nothing in this build needs real processes together, and a run
  from four worktrees at once would fight over the machine's memory and its loopback ports.
- **The real-Orca lock.** No unit runs a real-Orca suite. Nothing here slices.
- **Fixed ports.** The fast suites use none. If a builder starts a server to look at a
  screen, use a free port of 6230 to 6249 (the ones the Mac reaches), and never 6238, which
  the owner's development server holds.
- **The browser's pictures** (`make -C wizard look-printer` and the like) start their own
  servers on free ports, so unit C may run them; the Playwright browsers are shared read-only
  (`PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`).
- **Each worktree needs its own environments:** `make -C delivery install`,
  `make -C front install`, `make -C wizard install` as the unit needs them. A `front/`
  environment made before the relay changed must be made again.

## Shared files

| File or folder | Belongs to |
|---|---|
| `contracts/` (all of it, the examples included) | Frozen for the units; integration moves the "To be built" text into each contract's body and each example over the as-built one |
| `delivery/README.md`, `delivery/README-details.md` | Integration. Units A and B each write the text for their own sections (the connector's half, the relay's half, the events, the error codes and their sentences) in their report, and integration puts it in. Neither unit edits these two files |
| `delivery/tests/` (the tests of both halves together) | Integration. The tests named there under [Verification](#verification) are written at integration, once A and B are both in |
| `delivery/relay/tests/fixtures/telemetry/events.json`, `delivery/relay/penguin_delivery_relay/telemetry.py` (`EVENTS`), `delivery/relay/tests/test_relay_telemetry.py` | Unit A |
| `front/src/penguin_front/guide_pages/printer-connector.html` | Unit D; every other file under `front/` is unit B's |
| `docs/architecture.md` (the table of state, the security section), the row of `delivery/` and `wizard/` in `CLAUDE.md`'s table | Integration |
| `docs/plans/penguin-slicer-plan.md` (the entry "Several printers for a group": the connection change as the route for adding a printer) | Integration, and only when the owner says so |
| `docs/specs/2026-12-07-printer-unreachable-*.md`, `docs/mockups/`, dated records under `docs/` | Nobody: never edited by a unit |

## Decisions this plan takes

Where the design and the reference left something open or disagreed, the contracts settle it
as follows. Each is in a contract section; this list is so that a builder knows it was a
choice and not a slip.

- **The figures marked proposed are taken as written:** a probe every 10 minutes; a search
  of 50 addresses at a time, 1 second each, never on a network of more than 1,022 addresses;
  an access code of 4 to 32 printable ASCII characters with no space.
- **A search that falls due while the case calls for none waits.** The reference says the
  search runs only in four cases and also that it runs at 1, 2, 5 and 10 minutes. In the
  incident the case was `access_code_rejected` at minutes 1 and 2. So a search due in another
  case waits and runs right after the next probe that concludes one of the four, once. In the
  incident that is just after the probe of 14:17:51, ending about 14:18:11, which matches the
  design's worked example ("Searched 254 addresses at 2:18 pm").
- **`rejected_age_s` counts from the printer's last rejection in the outage, not its first.**
  The design's sentence reads "Just before it stopped responding, at 2:16 pm, the printer
  rejected the access code", and 2:16 pm is the last of the six rejections (14:16:42); the
  first was at 14:15:39.
- **The printer's address and how it was found are on the snapshot's `printer`, in every
  state,** not inside `outage`. The heading shows the IP address in every state, and a
  change's result ("The printer is connected at 192.168.1.57.") needs it after the outage
  ends.
- **The computer's system is the printer object's `connector_os`,** taken from the
  paired-printer record, not `connector.os`: `connector` is `null` until the relay hears
  from the connector after a restart, which is exactly when `connector_offline` needs the
  line about the computer.
- **A public IP address travels as the word `public`,** in every field that holds an IP
  address, so the page can say "a public IP address" without ever being sent one.
- **`outage` is in the printer object only in the states `offline` and `unreachable`.** A
  delivery job that waits for an unreachable printer shows the state `sending`, as built.
- **The sync body gains `boot`,** so the relay can tell that the connector restarted before it
  tried a change (`forgotten`). For a connector of before, the relay uses the `boot` of its
  latest telemetry.
- **A change sent again carries `entered_age_s`,** so the relay's 10 minutes count from the
  user's Save and the access code is outside the connector for at most 10 minutes in all.
- **When two tabs race,** the relay holds a resent change only when it holds that change or
  none. Otherwise its `202` names the other user's change, and the tab shows the line for a
  replaced change. No error code is needed.
- **The page's line for a case** goes through `POST /api/reports/failure` with the `what`
  `printer_case_shown`, because a tab, unlike the Onshape panel, has no route for lines.
- **The certificate is read with the standard library** (a small reader of its DER form in the
  connector), so the connector gains no dependency and `connector.py`'s list stays as it is.
- **Four lines no section of the design gave** were added to the design under "How the
  messages are written": the two value checks, a printer unpaired in another tab, and a change
  naming another printer than the connector's.

## Integration

After the four units, one integrator, on `build/printer-unreachable`:

1. Merges the four branches. No two touched the same file, so there is nothing to resolve.
2. Moves each contract's "To be built" text into its body and each example over its as-built
   path, deleting it from `contracts/examples/to-be-built/` with its row; swaps the units' own
   fixtures for the moved examples.
3. Writes the tests of both halves together named under Verification, in `delivery/tests/`.
4. Puts units A's and B's text into printer delivery's two README files, and updates
   `docs/architecture.md` and the rows of `CLAUDE.md`'s table.
5. Runs every fast suite, the three contract checks, and the joined suite once.

## Verification

### Commands

| Command | What it runs |
|---|---|
| `make -C delivery test` | Printer delivery's fast suite: the connector, the relay, the simulated printer, both halves together |
| `make -C delivery test-sim` | The connector against the simulated printer |
| `make -C front test` | The front server's fast suite |
| `make -C wizard test` | The page's tests on Node |
| `make -C wizard test-browser` | The page in Chromium |
| `python3 contracts/scripts/check_to_be_built.py`, `check_user_words.py`, `check_no_old_name.py` | The examples' shapes and words; the old name nowhere |
| `make -C together test` | The joined suite, once, at integration: nothing new in it, it shows that the rest still runs together |

Every test below is at the lowest level that can show its guarantee, on the fake clock and
the fakes that order events. None sleeps; every new interval is a setting the suite sets near
zero. The test names are fixed here so that a reviewer finds each guarantee's test by
searching for its name.

### Each guarantee, and its test

**Each case is decided from its observations, in the stated order.**

| Guarantee | Test | Command |
|---|---|---|
| Each of the eight cases from exactly the observations of its row of the design's table, and no other | `delivery/connector/tests/test_connector_cases.py::test_each_case_from_its_own_observations` (parametrised over the rows of appendix B) | `make -C delivery test` |
| The order: the first case that holds decides, `access_code_rejected` and `connected_no_status` before the computer, `connector_computer_moved` before `other_device` | `test_connector_cases.py::test_the_first_case_that_holds_decides`, `::test_a_moved_computer_is_told_before_another_printer_at_the_address` | same |
| A case whose observation is not read does not hold | `test_connector_cases.py::test_a_case_needing_an_observation_not_read_does_not_hold` | same |
| The case is decided from the last try and the last probe, never an earlier one; the rejection is kept as `rejected_age_s` | `test_connector_cases.py::test_a_rejection_then_silence_is_no_answer_with_the_rejection_kept` | same |
| The probe runs at the first failed try, at a change of reason and every 10 minutes; the search at 1, 2, 5, 10 minutes and every 30, waiting while the case calls for none | `delivery/connector/tests/test_connector_probe.py::test_the_probes_rhythm`, `::test_the_searchs_rhythm_and_its_wait` | same |
| Each tool's output read on each system, a stale neighbour entry never read as the printer | `test_connector_probe.py::test_each_systems_tool_output` (on recorded output, which is believed until a calibration run, below) | same |
| `connector_offline` is the relay's, whenever the state is `offline` | `delivery/relay/tests/test_relay_outage.py::test_offline_is_connector_offline_whatever_the_connector_sent_last` | same |

**Each sentence is shown for its case, with only values that exist.**

| Guarantee | Test | Command |
|---|---|---|
| Every text and step of every case, word for word from the design | `wizard/tests/printer-cases.test.js`: "each case shows the design's text and steps" | `make -C wizard test` |
| Each sentence with each value present and absent: the heading's lines, the three last-connected sentences, the line about the computer and its first sentence left out, the earlier rejection's sentence, both forms of `other_device`, `printer_not_accepting` and `connector_computer_moved`, each troubleshooting line | `printer-cases.test.js`: "each value present and absent" (parametrised over appendix A) | same |
| The design's worked examples 1, 2 and 3, line for line | `printer-cases.test.js`: "the worked examples" | same |
| The Send step's four lines in all nine cases | `wizard/tests/sending.test.js`: "Send is off in every case, with the four lines" | same |
| "Not connected" fits the header at 320 px beside the badge | `wizard/tests_browser/test_printer_icon.py::test_not_connected_fits_at_320_px_beside_the_badge` | `make -C wizard test-browser` |
| The followed notice for 24 hours, then gone | `wizard/tests/printer-cases.test.js`: "the followed notice" | `make -C wizard test` |
| The page's line once per case and page | `wizard/tests/reports.test.js`: "printer_case_shown once a case" | same |
| The words of the new error codes and lines | `python3 contracts/scripts/check_user_words.py`; `wizard/tests/user-words.test.js` | both |

**The time of the last connection survives a restart of each half.**

| Guarantee | Test | Command |
|---|---|---|
| The front server restarts: `printer_lost_at` is read from the record, and `lost_at` is the same before and after | `delivery/relay/tests/test_relay_outage.py::test_the_time_of_loss_survives_a_restart_of_the_relay` | `make -C delivery test` |
| The connector restarts: the file of the last connection gives `last_message_from` `file`, and the same time | `delivery/connector/tests/test_connector_last_connection.py::test_the_time_survives_a_restart_of_the_connector` | same |
| `pair` writes the file when the printer answers it, marked `pair` | `test_connector_last_connection.py::test_pair_writes_the_file` | same |
| The time of loss for each kind of connector: with `outage`; without, same `boot`; without, another `boot` (at least) | `test_relay_outage.py::test_the_time_of_loss_for_each_kind_of_connector` | same |
| The name and the model stay across a restart of the front server | `test_relay_outage.py::test_the_name_stays_after_a_restart` | same |

**The search and following are guarded by the serial check.**

| Guarantee | Test | Command |
|---|---|---|
| No access code is sent on either port before the serial check passed | `delivery/connector/tests/test_connector_serial_check.py::test_no_access_code_before_the_serial_check_on_the_status_port`, `::…_on_the_file_port` | `make -C delivery test` |
| The check cannot be skipped by the library's swallowed exceptions | `test_connector_serial_check.py::test_a_failing_check_closes_the_socket_before_the_login` | same |
| The search sends no login and no access code | `delivery/connector/tests/test_connector_search.py::test_the_search_sends_nothing_but_the_handshake` | same |
| A device with another serial number is never followed; an announcement alone moves nothing | `test_connector_search.py::test_another_serial_is_never_followed`, `::test_an_announcement_alone_moves_nothing` | same |
| The printer found at a new address is followed, logged in with the access code it has, written to the settings and reported | `test_connector_search.py::test_the_printer_is_followed` | same |
| Against the simulated printer: a second address, a late status port, another serial number | `delivery/simulator/tests/test_simulated_outage.py::test_following_to_a_second_address_after_a_late_start` | `make -C delivery test-sim` |

**A connection change ends in a result in every path.**

| Path | Test | Command |
|---|---|---|
| Applied: an access code, the printer connected and not; an address | `delivery/connector/tests/test_connector_connection_change.py::test_each_result` (parametrised) | `make -C delivery test` |
| Rejected: the access code the printer refused; nothing changes | same test | same |
| Not tried: the status port closed (`pending`, then tried first when the printer answers); a change naming another printer (`not_this_printer`) | `test_connector_connection_change.py::test_pending_is_tried_first_when_the_printer_answers`, `::test_another_printer_is_not_tried` | same |
| A wrong value never replaces one that works | `test_connector_connection_change.py::test_a_wrong_value_never_replaces_a_working_one` | same |
| The connector offline for 10 minutes: `not_collected` | `delivery/relay/tests/test_relay_connection_change.py::test_each_state_of_a_change` (parametrised over the six states) | same |
| The connector restarts before it tries: `forgotten` | same test | same |
| A connector of before: `409` when heard, `too_old` when waited for | `test_relay_connection_change.py::test_a_connector_of_before` | same |
| A held sync is answered at once when a change arrives | `test_relay_connection_change.py::test_a_held_sync_is_answered_for_a_change` | same |
| A deploy in between: the tab sends again after two answers without a change, with `id` and `entered_age_s`, once, within 10 minutes | `wizard/tests/printer-connection-change.test.js`: "sends again after a deploy" | `make -C wizard test` |
| Two relays during a deploy, the old one without the change | `delivery/tests/test_connection_change_together.py::test_a_change_across_two_relays` (integration) | `make -C delivery test` |
| Two users: the later change replaces the earlier; a resend of the earlier changes nothing; the earlier tab forgets and shows the replaced line | `test_relay_connection_change.py::test_two_users`; `printer-connection-change.test.js`: "another user's change replaces mine" | both |
| The whole path, the real connector and the real relay on one fake clock | `delivery/tests/test_connection_change_together.py::test_each_result_reaches_the_printer_object` (integration) | `make -C delivery test` |
| The front server: the route reaches the call, a body of another shape is `400` without it | `front/tests/test_printer_connection_change.py::test_the_route_reaches_the_relay`, `::test_each_bad_body` | `make -C front test` |
| Each of the four codes, produced on purpose | `test_relay_connection_change.py::test_each_refusal` | `make -C delivery test` |

**The access code is in no log, telemetry, record or answer.** Each test makes up an access
code at run time and searches everything the code under test wrote for it.

| Where | Test | Command |
|---|---|---|
| The connector's log file, screen, telemetry and printer messages, for a code taken, tried, kept `pending` and rejected | `delivery/connector/tests/test_connector_connection_change.py::test_the_new_access_code_is_in_nothing_the_connector_passes_on` | `make -C delivery test` |
| The relay's lines, records, answers to the page and the store, in every state of a change | `delivery/relay/tests/test_relay_connection_change.py::test_the_access_code_is_in_no_line_record_or_answer` | same |
| The front server's lines, error reports and answers, a bad body included | `front/tests/test_printer_connection_change.py::test_the_access_code_is_in_no_line_and_no_answer` | `make -C front test` |
| The page: not in the browser's storage, not in a report, not in a field after the result | `wizard/tests/printer-connection-change.test.js`: "the access code is kept in memory only, and forgotten" | `make -C wizard test` |
| Both halves together | `delivery/tests/test_connection_change_together.py::test_no_access_code_anywhere` (integration, with `delivery/tests/secret_guard.py`) | `make -C delivery test` |

**No limit of PenguinSlicer's own on rejected access codes.**

| Guarantee | Test | Command |
|---|---|---|
| Twenty rejected changes in a row, ten a minute, each held and given; the eleventh in a minute refused only by the limit every change has | `delivery/relay/tests/test_relay_connection_change.py::test_no_count_of_rejections` | `make -C delivery test` |
| Each try is in the log with who, when, the printer and the result | same test | same |

**Old and new versions together.**

| Pairing | Test | Command |
|---|---|---|
| A connector of before, a relay of now: `not_known`, the time by the rule, the change refused | `delivery/relay/tests/test_relay_outage.py::test_a_connector_of_before` (the as-built `sync-body.json`) | `make -C delivery test` |
| A connector of now, a relay of before: the relay drops the keys, gives no change, the connector asks for nothing | `delivery/tests/test_abilities_together.py::test_a_connector_of_now_with_a_relay_that_lists_none_of_the_three` (integration) | same |
| A connector of now, a home of before: no file of the last connection | `test_connector_last_connection.py::test_a_home_of_before` | same |
| A page of before, a front server of now | `wizard/tests/printer-status.test.js`: "a printer object with fields it does not know" | `make -C wizard test` |
| A page of now, a front server of before: `not_known`, no time, no fields to change | `wizard/tests/printer-cases.test.js`: "a front server of before" | same |
| Two front servers during a deploy: no flicker | `printer-cases.test.js`: "an answer without an outage between two with one" | same |

**The incident of Sun 2026-12-06, minute by minute.** Appendix C's table as three tests, one
at each level that owns a part of it.

| Level | Test | What it holds | Command |
|---|---|---|---|
| The connector | `delivery/connector/tests/test_connector_incident.py::test_the_incident_minute_by_minute` | The fake link replays the day's tries: status until 14:15:22, the close at 14:15:38, six rejections from 14:15:39 to 14:16:42, the timeout at 14:17:51, then a timeout every 2 minutes to 21:54, then the printer back and rejecting. At each minute the case is the table's (`access_code_rejected`, then `no_answer` with the rejection kept), the probes and searches fall when this plan says, no search finds anything, and the last case is `access_code_rejected` | `make -C delivery test` |
| The relay | `delivery/relay/tests/test_relay_outage.py::test_the_incidents_snapshots` | The connector test's snapshots, in order, give `lost_at` 14:15:37, one `printer_outage` line, a `printer_case` line at each change, and the printer objects of the worked examples 1 and 2 | same |
| The page | `wizard/tests/printer-cases.test.js`: "the incident" | Those printer objects give the design's worked examples 1 and 2, line for line | `make -C wizard test` |

## What stays believed after the build

The build runs against fakes. These stay believed until real use shows them, and for each,
what must be recorded to settle it. The log already keeps it in every case: the connector's
`printer_probe`, `printer_certificate`, `printer_followed`, `printer_follow_refused` and
`connection_change` events, and the relay's `printer_outage`, `printer_case`,
`printer_connected` and `connection_change` lines.
[The session at the H2S](../guides/session-at-the-h2s.md) (unit D) lists the ones a person
can provoke.

| Believed | What settles it |
|---|---|
| The certificate's common name is the serial number on every printer, not only the H2S seen once | `printer_certificate` lines from each printer model that connects: `serial_end` equal to the record's serial number's end |
| Whether the issuer and the key stay the same across a restart, a firmware update and a changed access code | `printer_certificate` lines for one printer before and after each, `issuer` and `key_digest` compared. Until then the check demands the serial number only |
| The H2S tells its model when asked; its own name can be read without the announcement | The snapshot's `printer.model` and `printer.name` in the first sync after the build at the H2S |
| The announcement on UDP 2021 is heard from the H2S | A `printer_followed` with `found_by` `discovered`, or its absence over weeks of `printer_probe` lines |
| Each system's tool output for ping, the neighbour table, the route and the network's size (Windows, macOS, Linux) | A calibration run on each system: the tools' output recorded into the connector's fixtures. Until then `test_each_systems_tool_output` runs on output written by hand |
| Whether macOS's block also fails the UDP socket that reads the computer's own address | `printer_probe` with `address_now` `null` beside a `blocked_on_computer` case on a Mac |
| How long the H2S takes to start, so whether the searches at 1, 2, 5 and 10 minutes catch it | `printer_followed` lines and the `search` ages before them, after a restart at the H2S |
| How a managed network (a school's, a company's) reacts to a search of up to 1,022 addresses | Reports from such a network; nothing in the log can show it |
| The places on the H2S's screen marked believed: Settings, then WLAN; a firmware update's screen | The session at the H2S |
| LAN Only Mode or Developer Mode turned off gives `printer_not_accepting` or `connected_no_status`; a guest network that passes pings gives `printer_not_accepting` | `printer_probe` lines during the session at the H2S with each switched off, and on a guest network |
| Whether the printer slows repeated wrong logins | `connection_change` lines with `rejected` results close together, and the tries' `took_ms` |
| How often a connector is offline when an access code changes | `connection_change` lines ending `not_collected` |
| A printer that rejects logins briefly while it starts, as against a changed access code | `printer_case` lines: `access_code_rejected` that ends by itself, without a `connection_change`, within minutes |
