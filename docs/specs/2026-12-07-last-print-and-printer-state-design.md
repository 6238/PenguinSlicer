# The last print and the printer's state: design

The printer-status icon reads the printer's own report of its last job as the printer's
state, however old that job is. So a print that failed a day ago, or one PenguinSlicer never
sent, turns the icon "Failed", and a user takes it to mean the printer cannot be used. The
backlog entry is
[What the panel shows of a print that ended long ago](../plans/penguin-slicer-plan.md#known-future-work).

This design separates what the printer can do now from how its last print ended, and decides
for each user whether that ending is still news. The header and the Send step both tell a
fresh ending; neither highlights an old one; an old one stays in the printer details, in grey.

Terms used throughout: **availability** is what the printer can do now; the **last ending** is
how the printer's last print ended; **news** is whether the last ending is still to be told to
this user; the **news window** is how long after its end an ending can be news; a **fault
now** is a fault the printer reports while no print is going. The **header chip** is the
printer-status icon in the panel's header; the **printer details** are the joined box that
opens from it ([the wizard's guide](../../wizard/README.md#the-printer-status-icon)); the
**mark** is the small sign on the header chip's printer glyph that an ending is news.

## The model

### Availability

The printer object's `state` says only what the printer can do now. The states are those of
[the printer object](../../contracts/wizard-front-server.md#the-printer-object) with one
change: `failed` is gone, and `fault` takes its place in the order of the rules.

| Availability | `state` | Send |
|---|---|---|
| Free | `free` | On |
| Busy | `sending`, `starting`, `preparing`, `printing` | Off; nothing queues |
| A print waits for a person | `waiting_for_person` | Off |
| A fault now | `fault` | On, with a caution ([choice 3](#owners-choice-3-whether-a-fault-now-holds-send)) |
| Cannot be reached or not understood | `offline`, `unreachable`, `not_heard_from`, `not_understood` | Off |
| No printer | `no_printer` | Download only |

Rule 9 of `state` becomes: **`fault`** when no print is going and the printer reports a
serious health report (level 1 or 2) standing now. The printer's main state `FAILED`, and an
error of the print (`print_error`) left from the print that ended, are never availability:
they belong to the last ending. A printer whose last print failed and that reports no fault
now is `free`.

### The last ending

A new field of the printer object, `last_ending`, the same for every user of the group, is
how the printer's last print ended, whoever started it. It is `null` when the relay knows of
no ended print under the pairing that holds now.

| Field | Meaning |
|---|---|
| `id` | Names the ending, for "seen": the delivery job's id, or for a print started at the printer an id the relay makes (*proposed*: `e` and the end's time in seconds) |
| `ended` | `done`, `failed`, `stopped`, `stopped_following` or `given_up`, the words of `last_print.ended` |
| `from_penguinslicer` | Whether PenguinSlicer sent the print |
| `sender`, `description`, `delivery` | As in `last_print`; `null` for a print started at the printer |
| `stopped_by` | With `stopped`: a user, or the printer's screen |
| `ended_at`, `ended_age_s` | When it ended, and the seconds since then as of this answer; both `null` when the relay did not see the end |
| `printer_fault` | With `failed`, what failed: [a fault](../../contracts/wizard-front-server.md#a-fault), or `null` when the printer gave none |
| `layer`, `total_layers` | The last layer reported, and the count |

Where the relay takes it from, the later first:

1. **A delivery job that ended**, from its stored record (kept a day after its end). A
   cancel before the start, and a send that failed before the print, are no print and are
   never the last ending.
2. **A print started at the printer whose end the relay saw** (the printer's report going
   from a print to `FINISH`, `FAILED` or idle while the connector was heard), read by the
   same rules as a delivery job's end, the 15 seconds' wait for a cancelling code included.
   Kept in the relay's memory only, until the next print.
3. **The printer's word alone:** when the relay knows neither, or what it knows disagrees
   with the printer (the printer reports `FAILED` and the known ending is `done`), and the
   printer reports `FAILED` with no cancelling code: `ended` `failed`, `ended_at` `null`,
   `printer_fault` the error of the print it still reports. A `FINISH` the relay did not see
   is no last ending: a free printer says enough.

### News

The browser decides news, from the last ending and two things of its own; the front server
holds no news and no "seen".

An ending is **news** to a user when all of these hold:

- it is the last ending (a newer print has not started; a print going now hides it);
- its `ended_at` is known, and it ended less than the news window ago, counted from
  `ended_age_s` at the answer's arrival on the page's clock, so a wrong clock in the browser
  changes nothing;
- `ended` is `done`, `failed` or `stopped` (a print no longer followed has no known ending
  to tell);
- the user has not seen it, for the header chip only
  ([choice 2](#owners-choice-2-whether-seeing-an-ending-ends-its-news)).

A user has **seen** an ending once its full sentence has been on the user's screen: the
printer details opened while telling it, the Send step showing it, or the last-print note
showing it. The ending's `id` is then kept in the browser's storage for the news window, and
the header chip's mark goes in every tab of that browser.

The same rule holds for the sender, for other users of the group and for a print started at
the printer. The sender alone also has the card of the last print and the last-print note,
as today, with the news window as their limit. Clearing the plate cannot end news: the
printer reports nothing of what is on its plate, so the plate-clear line stays the user's
check.

## What each surface shows

Times are in the browser's time zone: "3:12 pm" on the day of the ending, "Sat 3:12 pm"
after it. "Shop H2S", "Alex Chen", "Sam Rivera" and the plate are examples.

| Case | Header chip | Printer details | Send step, before a send |
|---|---|---|---|
| Free, no last ending | Free | "Nothing is printing." | The plate-clear line as today |
| Free, another user's print failed, news | Free, with a red "!" on the printer | The news lines of a failure (below) | The plate-clear line led by the ending: **"Alex Chen's print failed at 3:12 pm. Check that the plate is clear and PETG is loaded."** "Send starts the print at once." |
| Free, the user's own print failed, news | Free, with the red "!" until seen | The news lines, "Your print…" | The card of the last print first, as today ("Print failed", the printer's sentence in amber); the plate-clear line as today |
| Free, a print finished, news | Free, with a green tick on the printer | "Alex Chen's print of 8 instances of Gusset Plate finished at 3:12 pm. Check the plate before the next print." | The plate-clear line led by "Alex Chen's print finished at 3:12 pm." (the sender: the card of the last print) |
| Free, a print stopped, news | Free, with a grey square on the printer | "Alex Chen's print of 8 instances of Gusset Plate was stopped by Sam Rivera at 3:12 pm. Check the plate before the next print." ("was stopped at the printer at 3:12 pm") | The plate-clear line led by "Alex Chen's print was stopped at 3:12 pm." |
| Free, a print started at the printer failed, news | Free, with the red "!" | "The print started at the printer failed at 3:12 pm." then the printer's sentence and "Check the plate before the next print." | The plate-clear line led by "The print started at the printer failed at 3:12 pm." |
| Free, an ending in the window that this user has seen | Free | The news lines, as above | As above: the plate-clear line is about the plate, and seen does not end it |
| Free, an ending past the news window | Free | "Nothing is printing." and one grey line: "Last print failed Sat 3:12 pm (Alex Chen).", the printer's sentence under it in grey | The plate-clear line as today |
| Free, the printer reports its last print failed and the relay did not see when | Free | "Nothing is printing." and grey: "The printer's last print did not finish. When it ended is not known.", the printer's sentence under it when it gives one | The plate-clear line as today |
| A fault now | **Fault** (red) | "Shop H2S reports a fault that needs a person.", the printer's sentence in amber, then "See to it at the printer's screen. A print sent now may not start until it is fixed." Any line of the last ending under it | An amber message, the same three sentences, above the plate-clear line; Send stays on |
| A fault now, and a failure that is news | Fault, with the red "!" | The fault's lines, then the failure's news lines | The fault's message, then the plate-clear line led by the ending |
| A newer print going | Preparing, Printing… as today, no mark | The print's rows as today | The print card as today |
| Offline after an ending that is news | Offline, with the ending's mark | "Not heard from for 7 minutes.", then the ending's news lines | The offline message as today |
| A print no longer followed | As its availability, no mark | The line of today ("Stopped following Alex Chen's print at 11:40 am. How it ended is not known."), while the relay keeps the delivery job, a day | As today |

**The news lines of a failure**, in the printer details, in order:

1. "Alex Chen's print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74."
   ("Your print of…" for the user's own; the layer left out when not reported.)
2. In amber, what failed: `The printer says: "…" (0300-4001)`, or the code with
   "The printer reports 0300-4001 and gives no description of it.", or "The printer gave no
   reason."; with PenguinSlicer's note under it when there is one, as today.
3. "Check the plate before the next print."

**The header chip** keeps one word, and that word is always availability: no ending ever
changes the word or the dot. A fresh ending adds a small mark on the printer glyph: a red
"!" for a failure, a green tick for a finish, a grey square for a stop. The mark goes when
the ending stops being news. A screen reader hears the two in one sentence: "Shop H2S is free.
Alex Chen's print failed at 3:12 pm."; "Shop H2S reports a fault that needs a person." for
`fault`.

**Old news is in the printer details only**, one grey line, for as long as the relay knows
the ending: a day for a delivery job, until the next print for a print started at the
printer, and as long as the printer reports it for an ending whose time is not known.
Nothing else in the panel names an old ending.

## The printer's report: a fault now against a print that failed earlier

| What the reading rests on | Mark |
|---|---|
| The H2S keeps its main state at the last job's ending while idle: `FINISH` on every idle report | **seen** Sat 2026-12-05 ([what the H2S sends](../orchestration/printer/h2s-messages.md#the-idle-report-read-on-sat-2026-12-05)) |
| It keeps `FAILED` the same way, for hours, until the next print | **seen** by its effect, the chip reading "Failed" about 20 hours after a failure on Sun 2026-12-06; the printer's messages of that stretch are not yet read |
| A printer in `FAILED` takes a new print with nothing cleared at its screen | **seen** once: the third print of Sat 2026-12-05 started an hour after a print ended `FAILED` ([the record](../orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md)); that the main state still read `FAILED` at that start is believed |
| An error of the print (`print_error`) still set after the end is the ending's fault, not a fault now | **believed**; `0300400C` was seen set after a stop and `fail_reason` seen to keep the last fault |
| A fault now is a health report (`hms`) of level 1 or 2 standing while no print is going, and it clears when fixed | **believed** (Orca's source); only level-3 reports were seen standing ("The front door is open.", and `0500-0200-0003-000A`), which are not faults now |
| The printer reports no time for a print's end and nothing of what is on its plate | **believed**: no such field is known |

The relay keeps each row as data in its reading tables, marked as above, so a calibration run
changes a row, not code. To correct them from real use, the relay writes one line when it
records an ending (`printer_ending`: how it ended, the main state, every code standing, the
ending's source of the three) and one when availability turns `fault` or back
(`printer_fault_now`: the codes and their levels). With the printer's messages already in the
log, a reported "Fault" or a wrong ending is read against what the printer sent. The session at
the H2S adds two cases to [its checklist](../guides/session-at-the-h2s.md): a print that fails
by itself, then the printer left idle for an hour; and a fault raised while idle (the door
opened is level 3, so a level-2 fault is needed, such as a filament run-out with no print, if the
printer reports one).

**The simulated printer** gains four invented scenarios, each with its `believed` list
([the scenarios](../../delivery/simulator/scenarios/README.md)): `failed_by_itself` (a print
ends `FAILED` with an error of the print, then idle reports holding `FAILED` and that error);
`failed_before_pairing` (its `idle` document is `FAILED` with an error, so the relay never sees
the end); `fault_while_idle` (`FINISH`, then a level-2 health report standing, then cleared);
and `failed_with_fault_standing` (a failure whose health report stays after the end). The
level-3 reports of `first_print_at_the_h2s`, from the log, hold that a standing report of
level 3 leaves the printer free.

## Restarts and deploys

Nothing here adds a stored record. A delivery job's ending is in its record and survives any
restart. "Seen" is in the browser and is untouched by the front server. News is reckoned in the
page from `ended_age_s`, so a restart moves no window. An ending of a print started at the
printer lives in the relay's memory; after a restart the relay falls back to the printer's word
(rule 3 of the last ending), which has no time and so is never news. A restart can therefore
make an ending quieter, never louder: the cost is that a print started at the printer that
failed minutes before a deploy loses its mark, and its line in the printer details says the time
is not known. If a print started at the printer failed after a delivery job that also failed,
and the front server restarted in between, the details name the delivery job's failure as the
last; this is accepted as rare.

A page of before this change meets `fault` as a state it does not know and shows the grey dot
until it reloads for the new version, as it did with `preparing`; it never sees `failed` again.
A page of this version against a front server of before reads `failed` as `free`.

## Tests

Each at the lowest level that shows it; no joined test is added, since no part of this needs
real processes to show it: the relay's answer is tested against its store and the simulated
printer, and the page against the contract's examples.

| Level | What it holds |
|---|---|
| Relay, reading tables | `FAILED` with no serious health report gives `free`; a level-1 or 2 health report while no print is going gives `fault` with that report; level 3 gives `free`; each row's mark is present |
| Relay, last ending (fake clock, store in memory) | A delivery job's end gives `last_ending` with `ended_age_s`; a print at the printer ending `FINISH`, `FAILED`, and `FAILED` with a cancelling code within 15 s give `done`, `failed`, `stopped`; a printer first heard in `FAILED` gives `failed` with no time; a known `done` against a reported `FAILED` gives the printer's word; a cancel and a failure before the print are never the last ending; a new pairing empties it; a restart keeps a delivery job's ending and drops one at the printer |
| Relay, the log | `printer_ending` and `printer_fault_now` written once per event, with the codes and no identifying value |
| Simulated printer | The four scenarios load and play to their end with no real wait (`test-sim`) |
| Contract | New examples ([below](#differences-from-the-code-as-built)) pass `check_to_be_built.py`; every new sentence passes `check_user_words.py` |
| Wizard, Node, fake clock | News: at exactly the news window's end it stops; a newer print hides it; `ended_at` `null` is never news; a print no longer followed is never news; seen clears the mark only, and in every tab through the storage event; a damaged or refused storage falls back to time alone. Header chip: the word and dot never move with the ending; each mark and each sentence. Details: every row of the table above from the contract's examples. Send step: the plate-clear line led by an ending of another user's print or one at the printer, never for the user's own card; the fault's message with Send on |
| Wizard, Chromium | One test: the mark drawn on the icon at 320 px, the details opening on a news ending, and the mark gone after; `look-printer` gains the new states |

## Owner's choice 1: how long an ending stays news

**What it is.** The news window: how long after its end an ending can still be marked on the
header chip and named on the Send step.

**What the code does today.** The `failed` state lasts until the next print, with no limit:
the case reported, about 20 hours. The card of the last print, the last-print note and the
printer details' "Last print finished…" line go 12 hours after the end (decision 60). The relay
keeps a delivery job's record a day after its end.

| Option | What a user sees |
|---|---|
| 2 hours | A failure is marked while its sender is likely still near. A user who comes back after lunch or the next morning sees nothing marked; the details hold it |
| 12 hours | One figure for every surface, as the card and the note have today. An evening failure is marked at breakfast; anything from the day before is not |
| Until the end of the day of the ending | Matches "today's news", but a print ending at 11:50 pm is news for ten minutes |

**Recommendation: 12 hours,** one figure for the mark, the Send step, the card of the last
print and the last-print note. The reported case of 20 hours is then old news.

**Not known:** how long real users take to come back to a print; the log of real use will show
when users first open the panel after an ending.

## Owner's choice 2: whether seeing an ending ends its news

**What it is.** Whether the mark on the header chip goes once the user has read the ending, and
where that knowledge lives.

**What the code does today.** Nothing is "seen": every surface follows time and the next send
only.

| Option | What a user sees | What it costs |
|---|---|---|
| Time only | The mark stays for the whole news window, also after the user has read it | Nothing stored anywhere |
| Seen, in the browser's storage | The mark goes once read, in every tab of that browser; another computer or browser still shows it until the window ends | A small entry per ending, dropped with the window; no server record; untouched by deploys |
| Seen, recorded by the relay for each user | The mark goes once read, on every computer | A new stored record per user and ending, a write at each reading, and a new request |

**Recommendation: seen, in the browser's storage,** ending the mark only. The Send step and the
details keep telling the ending within the window, since there it is about the plate, not about
being new.

**Not known:** how many users move between computers within a window; whether a mark left up
after reading annoys in practice.

## Owner's choice 3: whether a fault now holds Send

**What it is.** Whether Send is turned off while the printer reports a fault now.

**What the code does today.** A serious health report while idle makes the state `failed`, and
a printer `failed` is free for a send; the printer's own refusal or pause then shows as a failure
before the print or as waiting for a person.

| Option | What a user sees |
|---|---|
| Send stays on, with the amber caution | The user may send; if the printer will not start, the card says so in the printer's words. A wrongly read level never blocks a print |
| Send waits until the fault clears | Nobody sends onto a printer that needs a person. If a level is read wrongly, the group cannot send at all until the reading table is corrected |

**Recommendation: Send stays on.** Every reading of a fault now is believed, and a believed
reading should not be able to stop a group from printing; the log of each `fault` lets a
calibration move to holding Send once the levels are seen.

**Not known:** which health reports the H2S raises while idle, at which levels, and whether it
refuses a start under them.

## Differences from the code as built

- **[The wizard and the front server](../../contracts/wizard-front-server.md#the-printer-object):**
  `state` loses `failed` and gains `fault` (rule 9); the paragraph "A printer whose state is
  `failed` is free for a send" goes; the printer object gains `last_ending`. Written under "To
  be built" until built, with examples in `contracts/examples/to-be-built/`: free after a
  failure that is news, free after a finish, free with an ending whose time is not known, and
  `fault`; `printer-failed.json` is retired. `last_print` and `GET /api/printer/mine` are
  unchanged. [The relay and its caller](../../contracts/relay-caller.md) is unchanged: the relay
  answers the printer object whole.
- **Printer delivery** ([its guide](../../delivery/README.md) and details): the relay's status
  rules (rule 9) and the last ending, its in-memory ending of a print started at the printer,
  the two log lines, the reading table rows marked as above, the four scenarios; "What the
  printer's status documents mean" and "What only the session at the H2S can settle" updated.
  The connector is unchanged: `FAILED` stays its class "ended badly", free for a send.
- **The wizard** ([its guide](../../wizard/README.md) and details): the header chip's table
  (Failed goes, Fault comes, the mark), the printer details' rows, the Send step's plate-clear
  line and the fault's message, "The user's last print" (its 12 hours become the news window),
  "After a print is no longer followed" (its line lasts while the relay keeps the delivery job,
  not "until the next print"), "What the browser keeps" (the seen entries). In code:
  `printer-model.js` (`iconOf`, `detailsOf`, a news function), `printer-sentences.js`,
  `panel/printer-icon.js`, the Send step's plate-clear line, `page-constants.js`
  (`LAST_PRINT_NOTE_H` becomes the news window).
- **The mockup's decision 43** ("Failed (red)") is departed from, as the guide records; the
  mockup itself is not edited.
- **The plan's backlog entry** is taken up by this design and leaves "Known future work" when it
  is built.
