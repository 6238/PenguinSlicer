# Before other Onshape groups: what was built and where it stands

State on Sun 2026-12-20 18:50 PT. This page is the whole picture for the owner in one read:
what a user can now do, what the screens are, how sound the build is, what is not proven,
and what waits on the owner. Everything behind it is linked at the end.

Four terms are used throughout:

- An **Onshape group** is the company or classroom in Onshape whose members share one
  PenguinSlicer configuration.
- A **printer connector** is the small program an Onshape group runs on a computer on the
  same network as its printers. It is the only thing that talks to a printer.
- A **model** is Bambu Lab's name for a printer, such as H2S or P1S.
- A **printer type** is the entry in Orca's catalog that a model is sliced as. The catalog
  holds 9.

## In short

The work that had to exist before a second Onshape group uses PenguinSlicer is built and
live at https://penguinslicer.popcornpenguins.com. It shipped in three stages between
Thu 2026-12-17 and Sun 2026-12-20 04:18 PT. Each stage was reviewed as a whole by a reviewer
who did not write it, and every must-fix was fixed before it shipped.

Nothing blocks a second Onshape group from starting. What is missing is evidence from real
use: no print has been sent since stage 2 shipped, and every model other than the owner's
H2S is supported on belief, not on anything seen.

The owner's printer connector has been restarted since the update, which was the one thing
the update asked of him: the log shows it syncing with its printer at Sun 12-20 18:36 PT.

## What a user can do now that they could not before

| Area | Before | Now |
|---|---|---|
| Printers | One printer for an Onshape group | Up to 10 printers on up to 20 printer connectors; a user picks the printer on the Settings step and again on the Send step |
| Models | The H2S only | Slicing and sending for the X1, P1 and A1 families and the H2S. The P2S is sliced for but cannot be sent to until its reports have been read. Two-nozzle models (H2D) are not offered |
| Nozzles | 0.6 mm High Flow assumed | Each printer lists its nozzles; a slice is made for the nozzle chosen, and a send waits when the printer holds a different one |
| Setting up a printer | Typed into the printer connector's window | All on the web page: add a printer connector by a code, then add, rename and remove printers there. The printer connector's window only pairs |
| Filaments | Three fixed PETG, PLA and G-Flex entries | Any of Orca's 233 filaments for these printers can be added, up to 20 for an Onshape group, each with its own profiles |
| Profiles | Fixed by PenguinSlicer | An Onshape group makes its own: copy one, change advanced settings on a Print settings tab and a Filament tab, or press Save as profile from a plate that printed well |
| Changing the configuration | Not possible from the page | A configuration area behind a gear icon, open to every user of the Onshape group, with a History of every save: Download, Put back, and Put back from a file |
| When someone else changes the configuration | Unnoticed | Parts already sliced keep their sliced file, the page says "The configuration changed after these parts were sliced." and offers Slice again |
| Errors | Read from the log by hand | Sent to Sentry with mail to the owner, shipped Wed 2026-12-16 just before this work |

## The screens

The reference for look, order and words was
[the mockup of before other groups](mockups/before-other-groups/README.md) at its fourth
round, served at http://localhost:6240. The built screens follow it at 320, 480 and
640 px.

- **Settings step.** Four choices in order: Filament, Printer, Nozzle, Profile. A printer
  the filament does not fit is greyed with the reason ("Not for PETG").
- **Send step.** A printer choice with each printer's state. Choosing a printer of another
  printer type slices again for it; one that lacks the nozzle chosen is held with Change
  settings and Go back.
- **Configuration area.** A band with a list on the left: Printers, one section for each
  filament, Add a filament, History. One screen is edited at a time, and leaving it with
  changes asks first.
  [Six navigation rules](specs/2026-12-15-editing-a-groups-configuration-design.md) (where
  Back goes, what the band shows, what happens to unsaved changes) hold on every screen,
  and one test walks all of them.
- **A printer's screen.** The only place a printer's serial number, IP address and access
  code are shown. They are fetched from the printer connector when the screen opens and
  are never stored on the server. Everywhere else a printer is told apart by its name and
  the last four characters of its serial number.
- **A profile's screen.** Layers (Thin, Medium, Thick), "What it changes" in plain words,
  and advanced settings.

Where the build differs from what the specs said, in ways a user would notice:

- Going back at the Send step to a printer type already sliced for slices again. The spec
  reused the kept file.
- Add a filament is off once an Onshape group has 20 filaments and says why only in a
  tooltip, which a touch screen does not show.
- G-Flex PETG slices as Generic PETG with G-Flex's 29 changes. The G-code is the same, but
  the sliced file's summary and the report of sends read "Generic PETG".

The full list of such choices, each with its build record, is in the plan's section
[For the owner when he is back](plans/2026-12-17-before-other-groups-plan.md#for-the-owner-when-he-is-back).

## How it was built

```mermaid
flowchart TB
    S1["Stage 1, Thu 12-17<br/>catalog, configuration's new format"]
    S2["Stage 2, Sat 12-19<br/>several printers, models, configuration area"]
    S3["Stage 3, Sun 12-20<br/>filaments, profiles, History"]
    S1 --> S2 --> S3
```

Each stage shipped alone and left the product whole. Stage 1 put Orca's catalog and the
configuration's new format under the existing screens, which looked the same. Stage 2
brought several printers, the other models, the printer and nozzle choices on the Settings
and Send steps, and the configuration area with its Printers section. Stage 3 added the
screens for filaments, profiles and the History.

The parts of the design a tech lead would ask about:

- **Where secrets live.** A printer's access code, IP address and whole serial number are
  kept only in the printer connector's file on the Onshape group's own computer. The server
  holds the last four characters of the serial number. The log withholds these values by
  field name and by value. One exception, decided by the owner on Sat 2026-12-19: the log
  bucket keeps the printer's own messages whole for calibration runs.
- **Old and new together.** A printer connector from before the update keeps its token and
  its printer and needs only a restart. This was tested by running the released printer
  connector against the new server.
- **Two people saving at once.** Every save of the configuration is conditional. The second
  person is told that another user saved first and chooses what to do; no save is silently
  overwritten.
- **The catalog.** Taken from Orca 2.4.2: 9 printer types, 57 pairs of printer type and
  nozzle, 233 filaments. All 57 pairs were sliced once with the real Orca.

How sound it is:

| Check | Result |
|---|---|
| Tests on the final branch | All pass, about 15,900 tests ([the table of suites](orchestration/before-other-teams/build/3X-review-fixes.md)) |
| [Review of stage 1](orchestration/before-other-teams/reviews/stage-1-whole-build-review.md) | One must-fix, fixed. Of 41 faults planted by hand the tests caught 35 |
| [Review of stage 2](orchestration/before-other-teams/reviews/stage-2-whole-build-review.md) | One must-fix and 19 smaller findings, all fixed but one part of one, sent to the backlog. Of 23 planted faults the tests caught 17; tests were added where a protection had none |
| [Review of stage 3](orchestration/before-other-teams/reviews/stage-3-whole-build-review.md) | Two must-fixes, both real bugs a user would have met (a profile added to G-Flex PETG could be saved and then never sliced; a nozzle warning shown where untrue), both fixed. Of 20 planted faults the tests caught 19 |
| Deploys | Stage 1's first deploy could not slice and was put back within minutes; the cause was fixed and the slice service now slices once at its start before it calls itself healthy. The deploys of stages 2 and 3 each passed the deploy check and the walk (a slice through the hosted service after each deploy) |
| Sentry since the stage 3 deploy | One error, read from Sentry and the log on Sun 12-20: Cloudflare's storage answered "unavailable" twice at Sun 12-20 13:47 PT and recovered within the minute. No fault of PenguinSlicer's |

One thing is below the owner's standard: the whole of the tests takes about 445 seconds, of
which the browser tests are 230. The standard is a few minutes.
[The backlog entry](plans/penguin-slicer-plan.md#the-suites-past-a-few-minutes) holds the
measured figures.

## What is not proven

Everything below was built against fakes and the simulated printer. Each row says what
will show it.

| Not proven | What will show it |
|---|---|
| The H2S through the new printer connector | The first send. None has been made since stage 2 shipped |
| Any X1, P1 or A1 printer | Its first report sends the Sentry mail "model not yet seen"; then [First prints on a new model](user/pages/printer-models.md#first-prints-on-a-new-model) |
| Sending to a P2S | Not offered yet. A P2S's reports must reach the log and be read before sending is turned on |
| A print with a profile an Onshape group made, G-Flex PETG's in particular | The first such print. It was sliced with the real Orca and never sent |
| Download and Put back from a file inside Onshape's panel | Each press writes a line to the log. If the file chooser does not open in the panel, a browser tab does the same job |
| The new screens in Firefox and Safari | The first use in either. Tests run in Chromium only |
| The first conversion of a saved configuration in production | A line in the log at each Onshape group's first read, written only if the conversion left an entry out |
| Which of Orca's print settings each Layers takes on models other than the H2S | Prints on those models. The table was worked out by rule |

A session at the H2S would show the first and fourth rows:
[its checklist](guides/session-at-the-h2s.md#several-printers-and-the-new-nozzles) lists
what to try.

## What waits on the owner

None of these blocks use. The first two are choices, each with what is known. The rest are
smaller things with the action each needs.

The plan's list of open points also names the profile's choice **Layers** (Thin, Medium,
Thick) as a rename of "Quality" for the owner to overrule. That is not an open point: the
specs and the mockup already said Layers before the build, renamed because "Quality" had
the values Draft and Standard, which are also names of profiles.

### The 0.8 mm nozzle on the H2S

A user can now choose a printer's 0.8 mm nozzle. Every built-in profile then fails at the
Preview step, because each turns supports on and Orca refuses their supports at that nozzle
size ([backlog entry](plans/penguin-slicer-plan.md#profiles-for-the-real-printer)).

- **Leave it (as built).** The user sees "The slicer cannot use these print settings
  together on this printer." and must pick another nozzle or make a profile with supports
  off. Orca's own reason is in the log, not on the page.
- **Grey the nozzle for profiles that cannot use it.** The Settings step already greys a
  printer the filament does not fit. Nothing in Orca's printer settings bounds this case,
  so PenguinSlicer cannot work it out: each built-in profile would have to list the nozzles
  it is known to slice on. A profile an Onshape group made with supports on would still be
  refused at the Preview step.
- **Ship profiles made for 0.8 mm.** Needs test prints at the H2S to choose their values.

Recommendation: grey the nozzle for the built-in profiles, since it costs no test prints
and removes the dead end a new user would meet first. Not known: whether any Onshape group
prints with 0.8 mm at all.

### Putting the slice service back after a failed deploy

After every deploy the deploy command runs the walk. When the walk fails, as built the
command reports the failure and stops; a person or an agent then deploys the previous
commit. On Thu 2026-12-17 that was done within minutes, during which no slice worked.

- **As built.** Nothing more to build. A failed deploy at a moment nobody is watching
  leaves slicing broken until someone looks.
- **The deploy command puts the previous commit back by itself.** A failed walk is followed
  by a deploy of the commit that was live, then the walk again. Users lose slicing for the
  length of two deploys at most.

Recommendation: build it. Since Thu 2026-12-17 the slice service also slices once at its
start before it calls itself healthy, so a release that cannot slice no longer takes over
from the old one; the put-back covers failures only the walk can see. Not known: how often
those are, since one has happened once.

### Smaller things

- **Fault descriptions for the X1, P1 and A1.** When a printer reports a fault,
  PenguinSlicer shows Bambu Lab's sentence for its code. For these three families the
  sentences come from Bambu Lab's server and were not fetched. Three things are needed
  first: the server's address and answer format, read from Orca's source; a reading of
  Bambu Lab's terms for whether the sentences may sit in a public repository; and, if not,
  where they are kept instead. Until then a fault on such a printer shows its code alone
  ([backlog entry](plans/penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1)).
  The owner's part: say whether an agent should do the reading, and decide if the terms
  turn out to forbid it.
- **Two Sentry issues left open.** PENGUINSLICER-4 (one failed read of the front server's
  own record in storage, Wed 2026-12-16 05:17 PT) and PENGUINSLICER-7 (one failed write of
  the same record, Sun 2026-12-20 13:47 PT, when Cloudflare's storage answered
  "unavailable"). Each happened once and nothing a user does depends on that record in the
  moment. The owner's part: none, unless they repeat; they can be resolved in Sentry.
- **The statbotics mirror's mail rule.** It also sends mail for PenguinSlicer's issues,
  which have a rule of their own. The owner's part: say whether the other project's rule
  should be narrowed, since it is that project's to change.

Already decided and waiting on a printer, not on the owner: one nozzle of a two-nozzle
printer (H2D), which needs an Onshape group with an H2D
([backlog entry](plans/penguin-slicer-plan.md#one-nozzle-of-a-two-nozzle-printer)).

## Where to read more

| Document | Holds |
|---|---|
| [The front door of the designs](plans/2026-12-15-before-other-groups.md) | The five designs and what each is for |
| [The build plan](plans/2026-12-17-before-other-groups-plan.md) | The three stages, their units, every choice made while building |
| [Review of stage 2](orchestration/before-other-teams/reviews/stage-2-whole-build-review.md) and [its fixes](orchestration/before-other-teams/build/2X-review-fixes.md) | Every finding and what was done |
| [Review of stage 3](orchestration/before-other-teams/reviews/stage-3-whole-build-review.md) and [its fixes](orchestration/before-other-teams/build/3X-review-fixes.md) | Every finding and what was done |
| [The owner's decisions](orchestration/before-other-teams/owner-feedback.md) | What the owner decided, in order, with dates |
| [The backlog](plans/penguin-slicer-plan.md#known-future-work) | Everything deferred |
| [Keep the printer connector running](user/pages/run-the-printer-connector.md), a documentation page | What an administrator reads to keep a printer connector running |
