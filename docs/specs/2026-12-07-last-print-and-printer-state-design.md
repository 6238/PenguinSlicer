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
`starting`, `preparing`, `printing`); `waiting_for_person`; `no_printer`; and the states of a
printer that cannot be reached or is not understood, which
[the design for a printer the connector cannot reach](2026-12-07-printer-unreachable-design.md)
defines. With no print going, the printer is `free`, whatever its last print did: the main
state `FAILED` and every code the ended print left belong to the last ending.

**A printer notice**, the field `printer_notice`, is a health report of level 1 or 2 standing
for at least 30 seconds (*proposed*, a setting) while no print is going, in the form of
[a fault](../../contracts/wizard-front-server.md#a-fault); else `null`. It is a caution, never a
state: the printer stays `free` and Send stays on
([choice 3](#owners-choice-3-what-a-printer-notice-does)). The 30 seconds hide a prompt of a few
seconds, such as one during a filament change at the printer's screen.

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
exact; otherwise it is a span ("between 6:30 pm and 9:00 am"), or with `ended_after` not known a
bound ("by 9:00 am").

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
- for the badge only, the user has not seen it
  ([choice 2](#owners-choice-2-whether-seeing-an-ending-ends-its-news)).

A user has **seen** an ending when its sentence is on the screen while the page is visible and
the user then acts on the page (a click, a key, a step change; opening the printer details
counts). Its `id` is kept in the browser's storage for the news window, and the badge goes in
every tab of that browser.

The rule is the same for the sender, other users of the group and a print started at the
printer. The sender's card of the last print and last-print note record the outcome: they show
a span or a bound too, and go when the news window has passed since `ended_after` (or
`ended_at` when exact). The printer reports nothing of its plate, so clearing it cannot end
news.

## What each surface shows

Times are in the browser's time zone: "3:12 pm" on the day of the ending; "Sat 3:12 pm" within
six days; "Nov 28, 3:12 pm" before that. Dates and times are written the US way whatever
the browser's language: the month before the day, a 12-hour clock with "am" or "pm". Names and
the plate are examples.

| Case | Printer-status icon | Printer details | Send step, before a send |
|---|---|---|---|
| Free, no last ending | Free | "Nothing is printing." | The plate-clear line: **"Check that the plate is clear and PETG is loaded."** "Send starts the print at once." |
| Free, news, another user's print or one started at the printer | Free, with the badge: red "!" for a failure, green tick for a finish, grey square for a stop | "Nothing is printing.", the ending's sentence, what failed (a failure only), then "Check the plate before the next print." | The plate-clear line led by the ending's sentence: **"Alex Chen's print failed at 3:12 pm. Check that the plate is clear and PETG is loaded."** |
| Free, news, the user's own print | Free, with the badge until seen | As above, "Your print…" | The card of the last print first: its head ("Print failed", "Print finished", "Stopped by you"…), when it ended, the layer reached, what failed; then the plate-clear line without the ending |
| Free, in the window and seen by this user | Free | As for news | As for news: the line concerns the plate |
| Free, past the window, or a span or bound | Free | "Nothing is printing.", then one grey line: "Last print failed Sat 3:12 pm (Alex Chen).", with "(you)" or "(started at the printer)", a span or bound for the time, what failed under it in grey | The plate-clear line; the sender, within the window, the card of the last print with the span |
| Free, rule 3 | Free | "Nothing is printing.", then grey: "The printer reports that its last print did not finish. When it ended is not known." ("…was stopped."), what failed under it | The plate-clear line |
| A printer notice | Free | The notice's sentences in amber, above any line of the last ending | The notice's sentences in amber above the plate-clear line; Send on |
| A print going | Preparing, Printing 61%, Sending 40% or Waiting; no badge | The print's rows | The print card |
| Cannot be reached | As [its design](2026-12-07-printer-unreachable-design.md) says, with the badge when news | That design's lines, then the ending's | That design's message |
| A print no longer followed | Its availability; no badge | "Stopped following Alex Chen's print at 11:40 am. How it ended is not known." ("Gave up following…after 24 hours without news."), until the next print | The plate-clear line |

**The ending's sentences** (the details add the plate: "Alex Chen's print of 8 instances of
Gusset Plate…"; "Your print…" for the user's own):

- Failed: "Alex Chen's print failed at 3:12 pm, at layer 51 of 74." (no layer when not reported)
- Finished: "Alex Chen's print finished at 3:12 pm."
- Stopped: "Sam Rivera stopped Alex Chen's print at 3:12 pm."; "You stopped…"; "Alex Chen's
  print was stopped at the printer's screen at 3:12 pm."
- Started at the printer: "A print that was started at the printer's screen failed at 3:12 pm."
- Not exact: "…failed between 6:30 pm and 9:00 am." or "…failed by 9:00 am."

**What failed**, in amber: `The printer says: "…" (0300-4001)`; "The printer reports 0300-4001
and gives no description of it."; or "The printer gave no reason."; PenguinSlicer's note under
it when there is one.

**A printer notice:** "The printer's screen shows a message that needs a person: "Please pull
the external filament from the extruder." (07FF-2000-0002-0004)" and "Follow the message on the
printer's screen before sending."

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

## Owner's choice 1: how long an ending stays news

**What it is.** How long after its end an ending may carry the badge and lead the plate-clear
line, and how long the sender's card of the last print and last-print note stay.

**What the code does today.** `failed` lasts until the next print: 18 h 44 min in the case
reported. The card, the note and "Last print finished…" go after 12 hours
([decision 60](../mockups/print-wizard/DECISIONS.md#the-users-last-print-version-7)).

| Option | What a user sees |
|---|---|
| 2 hours | The badge while the sender is likely near; nothing marked after lunch or overnight |
| 12 hours | One figure everywhere; an evening ending is marked at breakfast, nothing from the day before |
| Until midnight | "Today's news", but a print ending at 11:50 pm is news for ten minutes |

Each costs the same: one figure.

**Recommendation: 12 hours.** The case reported is then old news.

**Not known:** how long users take to come back to a print; the page's lines will show it.

## Owner's choice 2: whether seeing an ending ends its news

**What it is.** Whether the badge goes once the user has read the ending, and where that is
kept.

**What the code does today.** Nothing is "seen"; surfaces follow time and the next send.

| Option | What a user sees | What it costs |
|---|---|---|
| Time only | The badge stays the whole window, read or not | Nothing stored |
| Seen, in the browser's storage | The badge goes once read, in every tab of that browser; another browser shows it until the window ends | A small entry per ending; no server record; untouched by deploys |
| Seen, recorded by the relay per user | The badge goes once read, on every computer | A stored record per user and ending, and a new request |

**Recommendation: the browser's storage,** ending the badge only; the Send step and the printer
details keep naming the ending within the window, since there it concerns the plate.

**Not known:** how often users change computers within a window.

## Owner's choice 3: what a printer notice does

**What it is.** What the panel does while the printer shows a serious message on its screen
with no print going.

**What the code does today.** The icon reads "Failed" in red for `FAILED` alone, for any error
of the print while idle, and for a serious health report while idle; Send stays on. On the real
printer a level-3 report stood all day while it printed normally, and a level-2 one stood 10
seconds during what looks like a filament change.

| Option | What a user sees | What it costs |
|---|---|---|
| A caution only | Free; the printer's message in amber in the details and on the Send step; Send on. If the printer will not start, the print card says so in its words | The field, drawn in two places |
| The icon turns amber, "Check printer" | A sign on every step; a usable printer may read as unusable while a message outlasts its cause | One more icon state |
| Send waits until it clears | Nobody sends onto a printer showing a message; a level read wrongly stops the group printing until the table is corrected | A refusal of the send |

**Recommendation: a caution only.** Every reading here is believed, and a sign in the header
would repeat the problem this design removes: a usable printer shown as unusable.

**Not known:** which reports the printer raises while idle, at which levels, and whether it
refuses a start under them.

## Differences from the code as built

- **[The wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object):**
  `state` loses `failed` and its rule 9; the paragraph "A printer whose state is `failed` is
  free for a send" goes; the printer object gains `last_ending` and `printer_notice`, under "To
  be built" with examples (news, a finish, a span, rule 3, a notice); `printer-failed.json` is
  retired. [The relay and its caller](../../contracts/relay-caller.md) is unchanged.
- **Printer delivery** ([guide](../../delivery/README.md),
  [details](../../delivery/README-details.md)): the status rules, the last ending in the
  paired-printer record, `fail_reason`, the time last heard, the notice, the log lines, the
  table rows and the scenarios. The connector is unchanged.
- **The wizard** ([guide](../../wizard/README.md), [details](../../wizard/README-details.md)):
  the icon (Failed goes, the badge comes), the details' rows, the plate-clear line, the notice,
  "The user's last print" (12 hours become the news window), "What the browser keeps" and the
  page's lines.
- **[The mockup's decision 43](../mockups/print-wizard/DECISIONS.md#the-printer-status-icon)**
  ("Failed (red)") is departed from; the mockup itself is not edited.

## Adversarial review (folded in)

The review read the hosted log: the case reported was a stop, which the first draft would
still have called a failure, so endings are now read from `fail_reason` too. Times learned
after a silence are spans and never news. A "Fault" state became a printer notice shown as a
caution, since a level-3 report stood all day on a usable printer. The last ending moved into
the paired-printer record, and "seen" needs a visible page and an action.
