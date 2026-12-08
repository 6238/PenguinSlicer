# The last print and the printer's state: design

The backlog entry is
[What the panel shows of a print that ended long ago](../plans/penguin-slicer-plan.md#known-future-work).

Terms: **availability** is what the printer can do now; the **last ending** is how its last
print ended; **news** is whether the last ending is still to be told to this user; the **news
window** is how long after its end an ending can be news; the **badge** is the small sign on
the printer-status icon's glyph that an ending is news; a **printer notice** is a serious
message on the printer's own screen while no print is going. The printer-status icon and the
printer details are [the wizard's guide's](../../wizard/README.md#the-printer-status-icon).

## The model

### Availability

The printer object's `state` says only what the printer can do now: `free`; busy (`sending`,
`starting`, `preparing`, `printing`); `waiting_for_person`; `no_printer`; `not_heard_from` and
`not_understood`, whose words do not change here; and `offline` and `unreachable`, which
[the design for a printer that PenguinSlicer cannot connect to](2026-12-07-printer-unreachable-design.md)
owns. With no print going, the printer is `free`, whatever its last print did. The main state
`FAILED` and every code the ended print left describe the last ending, not the printer now.

**A printer notice** is the field `printer_notice`: a health report of level 1 or 2 that has
stood for at least 30 seconds (*proposed*, a setting) while no print is going, in the form of
[a fault](../../contracts/wizard-front-server.md#a-fault). Otherwise it is `null`. The 30
seconds hide short prompts, such as the one the printer shows during a filament change.

A printer notice is a caution and nothing more. The icon stays Free and Send stays on. Two
things drive this. Every reading of a notice is still believed, and a wrong reading must not
stop a group from printing. And a warning sign in the header for a printer that works is the
exact problem this design removes: on the real printer, a level-3 report stood all day while
it printed normally. If the printer does refuse a start, the print card says so in the
printer's own words.

### The last ending

The field `last_ending`, the same for every user of the group, is how the printer's last print
ended, whoever started it; `null` when nothing is known under the current pairing, or absent.
It has the fields of `last_print` (`ended`, `sender`, `description`, `delivery`, `stopped_by`,
`printer_fault`, `layer`, `total_layers`; the sender, description and delivery `null` for a print
started at the printer, `stopped_by` `null` when the printer does not say who stopped it), and:

| Field | Meaning |
|---|---|
| `id` | Names the ending for "seen": the delivery job's id, or one the relay makes (*proposed*); `null` under rule 3, whose endings are never news |
| `from_penguinslicer` | Whether PenguinSlicer sent the print |
| `ended_at` | When the relay learned of the end; `null` under rule 3 |
| `ended_after` | The last moment the relay heard the print still going; `null` when not known |
| `ended_age_s` | Seconds since `ended_at`, as of this answer |

`last_print` stays as it is: pages of before read it, and it also names a send that never
became a print.

**When it ended.** The printer reports no time for a print's end. When `ended_after` and
`ended_at` are at most 40 seconds apart (the limit at which a print goes quiet), the time is
exact; otherwise it is a span ("between Sat 6:30 pm and 9:00 am"), or with `ended_after` not
known a bound ("before 9:00 am").

**Where the relay takes it from,** the later first:

1. **A delivery job that ended.** A cancel before the start and a send that failed before the
   print are no print.
2. **A print started at the printer whose end the relay saw,** read by a delivery job's rules,
   the 15 seconds' wait for a cancelling code included. A print that ends after its delivery job
   was no longer followed is recognised by its file's name and keeps its sender.
3. **The printer's word alone,** when the relay knows neither, or the printer contradicts it
   (`FAILED` against a known `done`): `FAILED` with a cancelling code in `fail_reason` is
   `stopped`; with another code, `failed` with that fault; with none, `failed` with no fault.
   `FINISH` alone is no last ending.

**Reading the ending.** The cancelling code and the fault are looked for in `print_error`, then
in `fail_reason` (a new row of the relay's reading tables): `print_error` clears after the end,
and `fail_reason` keeps the last code until the next print.

**Where it is kept.** The relay writes the last ending into the paired-printer record, once per
print. So it survives restarts and outlives the delivery job's record, and the printer details
name the last print until the next one. Unpairing removes it.

### News

The browser decides news; the front server holds neither news nor "seen". An ending is
**news** to a user when:

- it is the last ending and no print is going;
- its time is exact and it ended less than the news window ago, counted from `ended_age_s` on
  the page's clock (a wrong clock in the browser changes nothing); a span or a bound is never
  news;
- `ended` is `done`, `failed` or `stopped`;
- for the badge only, the user has not seen it.

**The news window is 12 hours,** one figure for the badge, the ending at the head of the
plate-clear line, the sender's card of the last print and the last-print note. An ending in the
evening still carries the badge at breakfast; nothing from the day before does. The card and
the note already used 12 hours, so the sender sees no change there.

A user has **seen** an ending when its sentence is on the screen while the page is visible and
the user then does something on the page (a click, a key, a step change; opening the printer
details counts). Seeing an ending removes its badge, and nothing else: the Send step and the
printer details keep naming the ending for the rest of the window, because there it tells the
user something about the plate. The browser's storage keeps the ending's `id` for the news
window, so the badge goes in every tab of that browser. Nothing is stored on a server, so a
deploy cannot bring a badge back. The trade-off is that another computer or browser shows the
badge until the window ends.

The rule is the same for the sender, other users of the group and a print started at the
printer. The sender's card of the last print and last-print note record the outcome: they show
a span or a bound too, and go when the news window has passed since `ended_after` (or
`ended_at` when exact). The printer reports nothing of its plate, so clearing it cannot end
news.

## What each surface shows

Times are in the browser's time zone, written relative to the day the user reads them: "3:12 pm"
for that day, "Sat 3:12 pm" for the six days before, "Nov 28, 3:12 pm" for anything older. Dates and times are written the US way whatever
the browser's language: the month before the day, a 12-hour clock with "am" or "pm". Names and
the plate are examples.

| Case | Printer-status icon | Printer details | Send step, before a send |
|---|---|---|---|
| Free, no last ending | Free | "Nothing is printing." | The plate-clear line: **"Check that the plate is clear and PETG is loaded."** "Send starts the print at once." |
| Free, news, another user's print or one started at the printer | Free, with the badge: red "!" for a failure, green tick for a finish, grey square for a stop | "Nothing is printing.", the ending's sentence, what failed (a failure only), then "Check the plate before the next print." | The plate-clear line led by the ending's sentence: **"Alex Chen's print failed at 3:12 pm. Check that the plate is clear and PETG is loaded."** |
| Free, news, the user's own print | Free, with the badge until seen | As above, "Your print…" | The card of the last print first: its head ("Print failed", "Print finished", "Stopped by you"…), when it ended, the layer reached, what failed; then the plate-clear line without the ending |
| Free, in the window and seen by this user | Free | As for news | As for news: the line concerns the plate |
| Free, past the window, or a span or bound | Free | "Nothing is printing.", then one grey line: "Last print failed Sat 3:12 pm (Alex Chen).", with "(you)" or "(started on the printer's screen)", a span or bound for the time, what failed under it in grey | The plate-clear line; the sender, within the window, the card of the last print with the span |
| Free, rule 3 | Free | "Nothing is printing.", then grey: "The printer reports that its last print did not finish. PenguinSlicer does not know when it ended." (or "The printer reports that its last print was stopped. PenguinSlicer does not know when."), what failed under it | The plate-clear line |
| A printer notice | Free | The notice's sentences in amber, above any line of the last ending | The notice's sentences in amber above the plate-clear line; Send on |
| A print going | Preparing, Printing 61%, Sending 40% or Waiting; no badge | The print's rows | The print card |
| Not connected (`offline`, `unreachable`) | As [its design](2026-12-07-printer-unreachable-design.md#the-printer-status-icon) says, with the badge when news | That design's text, then the ending's lines | That design's text |
| A print no longer followed | Its availability; no badge | "PenguinSlicer stopped following Alex Chen's print at 11:40 am. PenguinSlicer does not know how it ended." (or "PenguinSlicer stopped following Alex Chen's print after 24 hours without news. …"), until the next print | The plate-clear line |

**The ending's sentences** (the details add the plate: "Alex Chen's print of 8 instances of
Gusset Plate…"; "Your print…" for the user's own):

- Failed: "Alex Chen's print failed at 3:12 pm, at layer 51 of 74." (no layer when not reported)
- Finished: "Alex Chen's print finished at 3:12 pm."
- Stopped: "Sam Rivera stopped Alex Chen's print at 3:12 pm."; "You stopped…"; "Someone
  stopped Alex Chen's print on the printer's screen at 3:12 pm."
- Started at the printer: "A print someone started on the printer's screen failed at 3:12 pm."
- Not exact: "…failed between Sat 6:30 pm and 9:00 am." or "…failed before 9:00 am."

**What failed**, in amber: `The printer says: "…" (0300-4001)`; "The printer reports 0300-4001
and gives no description of it."; or "The printer gave no reason."; PenguinSlicer's note under
it when there is one.

**A printer notice:** "The printer's screen shows a message for a person.", then
`The printer says: "Please pull the external filament from the extruder." (07FF-2000-0002-0004)`,
then "Do what the printer's screen asks before you send a print."

Every message here calls the paired printer "the printer". The printer details stand under a
heading with its name, as
[How a printer is named](2026-12-07-printer-unreachable-design.md#how-a-printer-is-named) says,
and the sentences follow that design's
[How the messages are written](2026-12-07-printer-unreachable-design.md#how-the-messages-are-written).

The printer-status icon's word and dot always say availability. The badge sits on the glyph,
apart from the word, so that red is never read as the printer's state; a screen reader hears
"Shop H2S is free. Alex Chen's print failed at 3:12 pm." Old news is in the printer details
only.

## The printer's report

From the hosted front server's log of Sat 2026-12-05 22:28 to Sun 2026-12-06 21:59 and
[the record of the first prints](../orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md).
Each row is data in the relay's reading tables, so a calibration run changes a row, not code
([what the H2S sends](../orchestration/printer/h2s-messages.md)).

| What the design rests on | Marked |
|---|---|
| `FINISH` stands while idle: Sun 2026-12-06 10:18 until the connector lost the printer at 14:15 | **seen** |
| `FAILED` stands until the next print: about 18 h 44 min, from the print stopped from the page at Sat 2026-12-05 14:21 to the next print at Sun 2026-12-06 09:05. This was the case reported: a stop, not a failure | **seen** |
| A print is accepted straight from `FAILED` | **seen** Sun 2026-12-06 09:05 |
| After the end `print_error` clears; `fail_reason` keeps the last code until the next print's first `RUNNING` | **seen** for a stop (`0300-400C`); **believed** for a failure |
| A level-3 health report stands on a usable printer (`0500-0200-0003-000A` all day, idle and printing) | **seen** |
| A level 1 or 2 report while idle is a printer notice | **believed**; seen once, for 10 s, Sun 2026-12-06 13:31 (`07FF-2000-0002-0004`) |
| No field gives the time a print ended | **seen**: every key searched |
| Nothing reports what is on the plate | **believed** |
| A print that fails by itself, and whether its health report outlasts it | **unseen** |

**Recorded in real use.** The relay writes `printer_ending` (*proposed*) with each ending (its
rule, the main state, `print_error`, `fail_reason`, every health report, both times) and
`printer_notice` when a notice comes and goes. The page writes one of its lines when it first
draws a badge and when an ending is seen. So what a user was shown can be read from the log.

Three things are not known yet, and these lines are how real use answers them:

- How long users take to come back to a print. The page's lines show whether 12 hours fits.
- How often one user sees the same ending in two browsers. The page's lines carry the ending's
  `id`, so a second badge for the same user shows up.
- Which health reports the printer raises while idle, at which levels, and whether it refuses
  a start under them. `printer_notice` and the next delivery job's end show it.

**The simulated printer** gains `stopped_then_idle` and `idle_prompt`, cut from that log, and
two invented scenarios: `failed_by_itself` (a code in `fail_reason`, `print_error` 0) and
`failed_before_pairing` (the first report already `FAILED`).

## Restarts and deploys

The last ending is in the paired-printer record, "seen" in the browser, and news is reckoned in
the page, so a restart changes none of them. The last time a print was heard going is in memory:
after a restart in a silence the ending is a bound, never news; a restart makes an ending
quieter, never louder. A page of before ignores the new fields; a page of this version reads
`failed` from a front server of before as `free`.

## Tests

At the lowest level; no joined test, since nothing here needs real processes.

- **Printer delivery** (fake clock, store in memory): each table row; the three rules; exact,
  span and bound; the record across a restart; the notice's 30 seconds; the log lines; the
  scenarios played through.
- **Contract:** the examples pass `check_to_be_built.py`, the sentences `check_user_words.py`.
- **Wizard on Node** (fake clock): the window's end, a newer print, span and bound never news;
  seen only when visible and acted on, across tabs, with storage refused; every row and sentence.
- **Wizard in Chromium:** the badge at 320 px, gone once seen; `look-printer` gains the screens.

## Differences from the code as built

Checked against `origin/main` at 6f23b50 (Mon 2026-12-07). Since this design was first written,
`main` has merged a round of reworded sentences and changes to the filament sources. They
reworded the offline, unreachable and not-understood sentences, changed "at the printer's
screen" to "on the printer's screen", and added the spool's filament profile and the material
warnings. None of them touches the state `failed`, rule 9, `last_print` or the last-print
sentences, so every difference below still holds. The offline and unreachable sentences on
`main` are replaced by the sister design, not by this one.

- **[The wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object):**
  `state` loses `failed` and its rule 9, and the paragraph "A printer whose state is `failed`
  is free for a send" goes. The printer object gains `last_ending` and `printer_notice`, under
  "To be built" with examples (news, a finish, a span, rule 3, a notice).
  `printer-failed.json` is retired. [The relay and its caller](../../contracts/relay-caller.md)
  does not change.
- **Printer delivery** ([guide](../../delivery/README.md),
  [details](../../delivery/README-details.md)): the status rules, the last ending in the
  paired-printer record, `fail_reason`, the time a print was last heard going, the notice, the
  log lines, the table rows and the scenarios. The connector does not change.
- **The wizard** ([guide](../../wizard/README.md), [details](../../wizard/README-details.md)):
  the icon (Failed goes, the badge comes), the details' rows, the plate-clear line, the notice,
  "The user's last print" (its 12 hours become the news window), "What the browser keeps" and
  the page's lines. In `printer-sentences.js` the sentences `HEARD.failed`, `FAILED_AT_PRINTER`,
  `LAST_FINISHED`, `LAST_STOPPED`, `STOPPED_FOLLOWING` and `GAVE_UP` give way to the sentences
  above.
- **[The mockup's decision 43](../mockups/print-wizard/DECISIONS.md#the-printer-status-icon)**
  ("Failed (red)") is departed from. The mockup itself is not edited.

## Adversarial review (folded in)

The review read the hosted log: the case reported was a stop, which the first draft would
still have called a failure, so endings are now read from `fail_reason` too. Times learned
after a silence are spans and never news. A "Fault" state became a printer notice shown as a
caution, since a level-3 report stood all day on a usable printer. The last ending moved into
the paired-printer record, and "seen" needs a visible page and an action.
