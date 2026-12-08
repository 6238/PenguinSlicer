# The last print's ending and the printer's state: build plan

Written Tue 2026-12-08, Pacific time. It gives no time estimates and no priorities.

**What gets built.** The printer-status icon stops reading Failed for a printer that is idle
and usable. The icon says only what the printer can do now. How the last print ended is told
apart from that, with a small badge on the icon while the ending is news (12 hours, until
this user has seen it). A serious message on the printer's own screen shows as a caution,
and Send stays on.

Why it matters: the H2S reports `FAILED` from the moment a print ends badly, or is stopped,
until the next print starts. On Sat 2026-12-05 that was 18 h 44 min after a print stopped
from the page, and a user took the red Failed to mean the printer could not be used.

**Read first:** [the design](../specs/2026-12-07-last-print-and-printer-state-design.md),
which holds every sentence a user reads. Then the two contract sections headed "To be built":
[the page's](../../contracts/wizard-front-server.md#to-be-built-the-last-prints-ending-and-the-printers-state)
and [the relay's](../../contracts/relay-caller.md#to-be-built-the-last-prints-ending). Then
[the design for a printer that cannot be connected to](../specs/2026-12-07-printer-unreachable-design.md),
built on Tue 2026-12-08: it owns the offline and unreachable text, the word "Not connected",
the time forms and how a printer is named. Reuse its code (`moment()` in
`wizard/src/outage-model.js` for "3:12 pm", "Sat 3:12 pm", "Nov 28, 3:12 pm") and change none
of its sentences. Then the repository's `CLAUDE.md` and the `README-details.md` of the
component you change.

Every name that passes between the two units is in those contract sections. You do not choose
any of them. If one is wrong or missing, stop and say so in your report; the contracts change
once, at integration.

## Contents

- [The two units](#the-two-units)
- [Shared files](#shared-files)
- [Decisions this plan takes](#decisions-this-plan-takes)
- [Sentences the design did not give](#sentences-the-design-did-not-give)
- [Integration](#integration)
- [Verification](#verification)
- [What stays believed after the build](#what-stays-believed-after-the-build)

## The two units

Each unit is built on its own branch off `build/last-print`, in its own worktree, by one
builder. Neither edits a file the other owns, so both can run at once. Each unit's suite passes
on its own against fakes made from the contract sections. No test reads a file under
`contracts/examples/to-be-built/`: copy what you need into your own fixtures, and integration
swaps them for the moved examples.

### Unit A: the relay and the front server

**Owns:** `delivery/` (the relay, its tests, `delivery/simulator/` with its scenarios and their
README, `delivery/README.md`, `delivery/README-details.md`) and `front/` (code, tests,
`README.md`, `README-details.md`). The printer connector's code (`delivery/connector/`) does not
change. If you find you need it to, stop and report it.

**Builds:**

- `state` without `failed`: rule 9 goes; an idle printer is `free` whatever its main state.
  The code today says `failed` for `error` without a cancelling code, and for `idle` with a
  serious health report (`service.py`, `_printer_object_as_built`). Both become `free`.
- The last ending: the three rules (`delivery_job`, `seen_at_printer`, `printer_word`), the
  times, the record's `last_ending`, and the printer object's `last_ending` with
  `ended_age_s`. `ended_after` lives in memory only.
- `fail_reason` as a new row of the reading tables in `printer_reading.py`, marked seen for a
  stop and believed for a failure. It is read only for an ending. In the next print's `PREPARE`
  it still holds the previous print's code, so it must never reach `current.printer_fault` or
  a notice.
- The printer notice: the 30 seconds as `RelaySettings.printer_notice_after_s`, held in
  memory.
- The relay's lines `printer_ending` and `printer_notice`.
- The front server: the two new `what`s (`last_ending_badge_shown`, `last_ending_seen`) and
  their fields `ending_id` and `ended` in `front/src/penguin_front/reports.py`. The printer
  object passes through as the relay gives it.
- Four scenarios of the simulated printer: `stopped_then_idle`, `idle_prompt`,
  `failed_by_itself` and `failed_before_pairing`. The first two are to be cut from the hosted
  log of Sat 22:28 to Sun 21:59, but that log is in the log bucket at Cloudflare, which this
  build does not reach. Write them by hand from the values the design and
  [what the H2S sends](../orchestration/printer/h2s-messages.md) record, as
  `paused_while_preparing` was, and say so in each scenario's description. Use no serial
  number, name or address from the log.

### Unit B: the wizard

**Owns:** `wizard/` (code, tests, browser tests, `README.md`, `README-details.md`), including
`wizard/tests/fakes/printer-cases.json` and the wizard's fake front server.

**Builds:**

- The icon: Failed goes; the badge comes (red "!" for a failure, green tick for a finish, grey
  square for a stop), on the glyph and apart from the word. It fits the header at 320 px beside
  every word, "Not connected" included.
- News, decided in the page: exact time, under 12 hours on the page's clock, `done`, `failed`
  or `stopped`, no print going. The badge also needs "not seen".
- Seen: the ending's sentence on the screen while the page is visible, then a click, a key or
  a step change. It clears the badge only. Store the seen ids in the browser's storage for the
  news window, as a record of the storage module (`seen_endings`, the id and when it was seen),
  so every tab of that browser drops the badge. With storage refused, seen holds for the tab
  only.
- The printer details' rows, the plate-clear line led by the ending, the notice in amber, the
  grey line of old news, the sender's card of the last print and the last-print note on the
  news window, and the page's two lines.
- In `printer-sentences.js`, `HEARD.failed`, `FAILED_AT_PRINTER`, `LAST_FINISHED`,
  `LAST_STOPPED`, `STOPPED_FOLLOWING` and `GAVE_UP` give way to the design's sentences.
  `LAST_PRINT_NOTE_H` becomes the news window, one constant for every surface.

## Shared files

| File or folder | Belongs to |
|---|---|
| `contracts/` (all of it, examples included) | Frozen for both units. Integration moves the two "To be built" sections into their contracts' bodies |
| `contracts/examples/wizard-front/printer-*.json` | Integration: each gains `last_ending` and `printer_notice` as the relay gives them; `printer-failed.json` is deleted with its README row |
| `delivery/tests/` (the tests of the connector and relay together) | Nobody: nothing here needs both halves of printer delivery |
| `docs/architecture.md`, the rows of `delivery/` and `wizard/` in `CLAUDE.md`'s table | Integration |
| [The session at the H2S](../guides/session-at-the-h2s.md) | Integration: a row for each believed item below that a person can provoke |
| `docs/specs/`, `docs/mockups/`, dated records under `docs/`, `docs/plans/penguin-slicer-plan.md` | Nobody. The plan's backlog entry is closed by the owner, not by a unit |

Each unit runs only its own suites. Use no fixed port; a server started to look at a screen
takes a free port of 6230 to 6249 and never 6238. The Playwright browsers are shared read-only
(`PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`). Each worktree needs its own
environments (`make -C delivery install`, `make -C front install`, `make -C wizard install`).

## Decisions this plan takes

Where the design left a name open or disagreed with the code, the contracts settle it. Each
choice is listed here so a builder knows it was a choice, not a slip.

- **The ending's id.** The delivery job's id for `delivery_job`; a new `e` and sixteen
  hexadecimal digits for each `seen_at_printer` ending, a print no longer followed included,
  so an ending the user already saw never hides a new one; `null` for `printer_word`.
- **`ended` keeps `stopped_following` and `given_up`.** The design's row "A print no longer
  followed" lasts until the next print, and `last_print` lasts a day. So the last ending
  carries them, and they are never news.
- **`printer_word` is written to the record** once for the print, so the details still tell
  it while the printer connector is offline. It replaces a known `done`, `stopped_following` or
  `given_up` only, the contradictions the design names. Its `from_penguinslicer` is `null`.
- **`ended_at` is when the relay first read the end,** not when the 15 seconds' wait for a
  cancelling code ran out. Otherwise every exact time would be 15 seconds late and near the
  40-second limit.
- **The 40 seconds of "exact" are a figure of the contract**, held by the page as a constant.
  The relay's setting for a quiet print stays the relay's.
- **The relay and its caller does change, a little.** The design says it does not, but the
  paired-printer record and the relay's lines are written there. No call changes.
- **The printer connector does not change.** It already passes `fail_reason` in the
  printer's report. Only a report cut for size (over 49,152 bytes; the H2S's is about 14 kB)
  drops it, and then the ending is read from `print_error` alone, as today.
- **The error report does not change.** No new code.
- **The page's two lines go through `POST /api/reports/failure`,** as the sister design's line
  does. The sister contract says a front server of before drops a `what` it does not know;
  the code as built answers `400` `front.bad_request`. So the page sends each line once and
  never again after any refusal.
- **The grey line of old news ends with a period** ("Last print failed Sat 3:12 pm (Alex
  Chen)."), as this design writes it. The sister design's worked example shows today's line
  without one; this design owns the last print.

## Sentences the design did not give

The design gives a pattern for each ending but three cases of a stop. These follow the rules
of [How the messages are written](../specs/2026-12-07-printer-unreachable-design.md#how-the-messages-are-written):
the actor named, two short sentences rather than one joined.

- A user stopped a print started on the printer's screen: "Sam Rivera stopped a print at
  3:12 pm. Someone had started it on the printer's screen." ("You stopped a print…" for the
  user's own stop.)
- A print started on the printer's screen and stopped there: "Someone stopped a print on the
  printer's screen at 3:12 pm."
- A print PenguinSlicer sent, stopped, the printer not saying who (`stopped_by` `null`):
  "Someone stopped Alex Chen's print at 3:12 pm." ("Someone stopped your print…")

The forms for a span and a bound replace "at 3:12 pm" as the design shows ("…between Sat
6:30 pm and 9:00 am.", "…before 9:00 am."). A notice whose code has no message reads as "What
failed" does: "The printer reports 07FF-2000-0002-0004 and gives no description of it."

## Integration

One integrator, on `build/last-print`:

1. Merges the two branches. No file is touched by both.
2. Moves the two "To be built" sections into their contracts' bodies, each example over its
   as-built path, and deletes them from `contracts/examples/to-be-built/` with their rows.
   Adds the two fields to every printer example and deletes `printer-failed.json`. Swaps the
   units' fixtures for the moved examples.
3. Updates `docs/architecture.md`, the session at the H2S and the two rows of `CLAUDE.md`'s
   table.
4. Runs every fast suite, the three contract checks, and the joined suite once. Nothing new
   is in the joined suite; the run shows that the rest still works together.

## Verification

### Commands

| Command | What it runs |
|---|---|
| `make -C delivery test` | The relay, the simulated printer and its scenarios |
| `make -C front test` | The front server |
| `make -C wizard test` | The page on Node |
| `make -C wizard test-browser` | The page in Chromium |
| `make -C wizard look-printer` | The icon's and the details' pictures, with the new screens |
| `python3 contracts/scripts/check_to_be_built.py`, `check_user_words.py`, `check_no_old_name.py` | The examples' shapes and words; the old name nowhere |

Every test runs on the fake clock and fakes that order events. None sleeps. The 30 seconds of a
notice, the 15 seconds' wait and the 12 hours are moved by the test's clock, never waited out.
The names are fixed here so a reviewer finds each guarantee's test by searching for it.

### Each guarantee, and its test

The relay's tests are in `delivery/relay/tests/`; the page's in `wizard/tests/`.

| Guarantee | Test | Command |
|---|---|---|
| The icon never reads Failed for a print that has ended: the relay never sends `failed` | `test_relay_state.py::test_free_whatever_the_last_print_did` (parametrised: `FAILED` with and without a code, `FINISH`, `IDLE` with a serious health report) | `make -C delivery test` |
| …and the page never draws it | `printer-last-ending.test.js`: "the icon never reads Failed" | `make -C wizard test` |
| A failed or stopped last print never reads as a printer that cannot be used, and Send stays on | `printer-last-ending.test.js`: "a failed or stopped last print leaves Send on" | same |
| A fresh ending is shown on both the header and the Send step | `printer-last-ending.test.js`: "a fresh ending on the icon and on the Send step" | same |
| An ending stops being news after 12 hours | `printer-news.test.js`: "news ends at 12 hours" | same |
| …and when seen, per browser: seen only when visible and acted on, across tabs, with storage refused | `printer-news.test.js`: "seen only when visible and acted on", "seen in one tab clears the badge in the others", "storage refused: seen in this tab only" | same |
| Seeing clears the badge only: the Send step and the details keep the ending for the window | `printer-news.test.js`: "seen keeps the Send step and the details" | same |
| A newer print ends the news of the one before | `printer-news.test.js`: "a newer print ends news" | same |
| A wrong clock in the browser changes nothing | `printer-news.test.js`: "a wrong browser clock changes nothing" | same |
| Old news stays findable in the printer details only | `printer-last-ending.test.js`: "old news in the printer details only" | same |
| An ending learned after silence shows its honest time form | relay: `test_relay_last_ending.py::test_exact_span_and_bound`; page: `printer-last-ending.test.js`: "exact, span and bound" | both |
| …and is never marked fresh | `printer-news.test.js`: "a span or a bound is never news" | `make -C wizard test` |
| A restart in a silence gives a bound, never news | `test_relay_last_ending.py::test_a_restart_in_a_silence_gives_a_bound` | `make -C delivery test` |
| A print stopped from the page reads as stopped, not failed, from `fail_reason` | `test_relay_last_ending.py::test_a_stop_from_the_page_reads_stopped_from_fail_reason` (`print_error` already cleared, the relay restarted between) | same |
| `fail_reason` never reaches a print's fault or a notice | `test_relay_last_ending.py::test_fail_reason_is_read_only_for_an_ending` | same |
| The three rules, each table row, the later first | `test_relay_last_ending.py::test_a_delivery_job_ending`, `::test_no_print_is_no_ending`, `::test_a_print_seen_at_the_printer`, `::test_a_print_no_longer_followed_keeps_its_sender`, `::test_the_printers_word_alone` (parametrised: a cancelling code, another code, none, `FINISH` alone, `FAILED` against a known `done`) | same |
| The `fail_reason` row marked seen for a stop and believed for a failure, and read as decimal digits (`"0"` none) | `test_relay_printer_reading.py::test_the_fail_reason_row_is_marked_and_read` (new) | same |
| A print PenguinSlicer did not send is told as such | relay: `test_relay_last_ending.py::test_a_print_seen_at_the_printer`; page: `printer-last-ending.test.js`: "a print started on the printer's screen" | both |
| The caution for a message on the printer's screen, Send left on | relay: `test_relay_printer_notice.py::test_a_notice_after_30_seconds_while_idle`, `::test_a_short_prompt_is_no_notice`, `::test_no_notice_while_a_print_is_going`; page: `printer-last-ending.test.js`: "the notice: a caution with Send on" | both |
| A standing level-3 health report on a usable printer raises no fault | `test_relay_state.py::test_a_level_3_report_on_a_usable_printer_raises_nothing` (`0500-0200-0003-000A` idle and printing) | `make -C delivery test` |
| The relay's lines | `test_relay_last_ending.py::test_the_printer_ending_line`; `test_relay_printer_notice.py::test_the_notice_lines_came_and_went` | same |
| The four scenarios played through the relay | `test_relay_last_ending.py::test_each_scenario_played_through` (replayed as `test_relay_end_settle.py` replays `paused_while_preparing`) | same |
| The page's lines, once per ending, and none again after a refusal | page: `reports.test.js`: "last ending lines once an ending"; front: `front/tests/test_reports.py::test_the_last_ending_lines`, `::test_a_last_ending_line_without_its_fields` | both |
| The sentences pass the words check | `python3 contracts/scripts/check_user_words.py`; `user-words.test.js` | both |
| The badge fits at 320 px beside every word, and goes once seen | `wizard/tests_browser/test_printer_icon.py::test_the_badge_at_320_px_beside_each_word`, `::test_the_badge_goes_once_seen` | `make -C wizard test-browser` |

### Restarts, deploys, old pages and old records

| Situation | Test | Command |
|---|---|---|
| The ending survives a restart of the front server | `test_relay_last_ending.py::test_the_ending_survives_a_restart` | `make -C delivery test` |
| The notice's 30 seconds count again after a restart | `test_relay_printer_notice.py::test_a_restart_counts_the_30_seconds_again` | same |
| Two front servers alive at once write one ending once | `test_relay_two_relays.py::test_two_relays_write_one_ending` | same |
| A record of before (no `last_ending`); a relay of before rewriting a record that holds one | `test_relay_last_ending.py::test_a_record_of_before`, `::test_a_relay_of_before_keeps_the_ending` | same |
| Unpairing removes the ending | `test_relay_last_ending.py::test_unpairing_removes_the_ending` | same |
| The front server passes the new fields through | `front/tests/test_printer_requests.py::test_the_last_ending_passes_through` | `make -C front test` |
| A page of before, a front server of now: unknown fields ignored, no `failed` | `printer-status.test.js`: "a printer object with fields it does not know" (as built, rerun on the new examples) | `make -C wizard test` |
| A page of now, a front server of before: `failed` read as `free`, no `last_ending`, no badge | `printer-status.test.js`: "a front server of before the last ending" | same |
| Two front servers during a deploy: no flicker of the badge | `printer-status.test.js`: "an answer without last_ending between two with one" | same |

### The design's cases on each surface

One parametrised test, `printer-last-ending.test.js`: "each case on the icon, the details and
the Send step", with one row per case of the design's table. Each row checks the three
surfaces at once against the design's text.

| Case | Example the row starts from |
|---|---|
| Free, no last ending | `printer-free.json` with `last_ending` `null` |
| Free, news, another user's print or one started at the printer | `printer-free-news-failed.json`, `printer-free-at-printer-news.json` |
| Free, news, the user's own print | `printer-free-news-finished-yours.json` |
| Free, in the window and seen by this user | `printer-free-news-failed.json`, its id seen |
| Free, past the window, or a span or bound | `printer-free-news-failed.json` 13 hours on; `printer-free-span.json`; `printer-free-bound.json` |
| Free, rule 3 | `printer-free-printer-word.json` |
| A printer notice | `printer-free-notice.json`, and with `printer-free-news-failed.json`'s ending beside it |
| A print going | `printer-printing-anothers.json` with an ending in its record |
| Not connected (`offline`, `unreachable`) | `printer-unreachable-no-answer.json` with `printer-free-news-failed.json`'s ending |
| A print no longer followed | `printer-free-not-followed.json` |

## What stays believed after the build

The build runs against fakes. These stay believed until real use shows them. The log keeps
what settles each: the relay's `printer_ending` and `printer_notice` lines and the page's
`last_ending_badge_shown` and `last_ending_seen` lines.

| Believed | What settles it |
|---|---|
| A print that fails by itself: `print_error` clears and `fail_reason` keeps the code, as after a stop. `failed_by_itself` is invented | A `printer_ending` line with `ended` `failed` and its `print_error` and `fail_reason` |
| Whether a failure's health report outlasts the print, and so becomes a notice | A `printer_notice` line `came` within a minute of a `printer_ending` with `failed` |
| Which level 1 or 2 reports the printer raises while idle, and whether it refuses a start under them | `printer_notice` lines, and the next delivery job's end after one |
| The 30 seconds hide short prompts (seen once: a 10-second prompt) | `printer_notice` lines whose `went` comes soon after `came` |
| `stopped_then_idle` and `idle_prompt` are written by hand, not cut from the log | Cut them with `make -C delivery scenario-from-log` at the next reading of the log, with the second agent's check of what was cut |
| 12 hours fits how long users take to come back | The gap from `ended_at` to the page's `last_ending_seen` lines |
| How often one user meets the same ending in two browsers | Two `last_ending_badge_shown` lines with one `ending_id` and one `user_key` from two pages |
| An exact time needs the gap from the last sync while printing to the end to stay under 40 seconds | `ended_at` less `ended_after` across `printer_ending` lines of `delivery_job` and `seen_at_printer` |
| A printer whose report is cut for size loses `fail_reason` | `printer_ending` lines beside `printer_report_cut` `true` |
| A stop while the printer prepares, or waits for a person, reads `stopped` | `printer_ending` lines after a print stop in those stages |
| Nothing reports what is on the plate | Nothing in the log can show it |
