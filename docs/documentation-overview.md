# The user documentation: what was built and where it stands

State on Mon 2026-12-21 16:30 PT. The user documentation is built, reviewed and live. This
page says what a reader gets, how it was made and checked, what is not proven, and what
waits on the owner.

## In short

PenguinSlicer now has documentation in two places:

- **The documentation site**, open to anyone without signing in:
  https://penguinslicer.popcornpenguins.com/docs
- **A help icon** in PenguinSlicer's header, inside Onshape and in a browser tab. It opens the help overlay:
  about a screenful of help for the screen the user is on, ending in one link to the page of
  the documentation site that goes deeper.

It shipped on Mon 2026-12-21 at 16:17 PT (pull request 178). The check after the deploy and
the walk (a slice through the hosted service) passed, every page answers, and Sentry showed
no error in the 20 minutes after.

The documentation is written for someone who has 3D printed before and knows Onshape, and
is learning how PenguinSlicer works and how it handles problems. No page mentions a school,
a robot or a competition.

## The documentation site

The site has two kinds of page. A **how-to page** is built around something the reader
wants to get done, and the seven of them read in order as one story. A **reference page**
covers one screen or subject completely, so a reader can look up one fact.

### How-to pages, in reading order

| Page | What the reader gets done |
|---|---|
| [1. Getting started](https://penguinslicer.popcornpenguins.com/docs/getting-started) | Opens PenguinSlicer, signs in, finds their way around |
| [2. Set up a printer](https://penguinslicer.popcornpenguins.com/docs/set-up-a-printer) | Readies a Bambu Lab printer, runs the printer connector, adds the printer and its nozzles |
| [3. Print parts from Onshape](https://penguinslicer.popcornpenguins.com/docs/print-parts) | Takes parts through the five steps to a print |
| [4. Watch a print and stop it](https://penguinslicer.popcornpenguins.com/docs/watch-a-print) | Follows a print, stops it, reads how it ended |
| [5. Keep the printer connector running](https://penguinslicer.popcornpenguins.com/docs/run-the-printer-connector) | Starts it at login, updates it, moves it to another computer |
| [6. Add a filament and make your own profile](https://penguinslicer.popcornpenguins.com/docs/filaments-and-profiles) | Adds a filament, makes and saves a profile, undoes a change with the History |
| [7. When something goes wrong](https://penguinslicer.popcornpenguins.com/docs/when-something-goes-wrong) | Reads a message, recovers, reports a problem |

### Reference pages

| Group | Pages |
|---|---|
| Using PenguinSlicer | [Signing in](https://penguinslicer.popcornpenguins.com/docs/signing-in) |
| The five steps | [Parts](https://penguinslicer.popcornpenguins.com/docs/parts-step), [Settings](https://penguinslicer.popcornpenguins.com/docs/settings-step), [Advanced settings](https://penguinslicer.popcornpenguins.com/docs/advanced-settings), [Layout](https://penguinslicer.popcornpenguins.com/docs/layout-step), [Preview](https://penguinslicer.popcornpenguins.com/docs/preview-step), [Send and the print card](https://penguinslicer.popcornpenguins.com/docs/send-step), [Printer status](https://penguinslicer.popcornpenguins.com/docs/printer-status) |
| The configuration area | [The configuration area and the History](https://penguinslicer.popcornpenguins.com/docs/configuration-area), [Printers, printer connectors and nozzles](https://penguinslicer.popcornpenguins.com/docs/printers-section), [Filaments and profiles](https://penguinslicer.popcornpenguins.com/docs/filaments-section) |
| Printers | [The printer connector](https://penguinslicer.popcornpenguins.com/docs/printer-connector), [Printer models and nozzles](https://penguinslicer.popcornpenguins.com/docs/printer-models), [The built-in profiles](https://penguinslicer.popcornpenguins.com/docs/built-in-profiles) |
| Looking something up | [Errors and warnings](https://penguinslicer.popcornpenguins.com/docs/errors), [Limits and figures](https://penguinslicer.popcornpenguins.com/docs/limits), [Glossary](https://penguinslicer.popcornpenguins.com/docs/glossary) |

The pages hold about 74,000 words and 41 pictures. Every picture is taken by a command from
the real screens running on made-up data: the Onshape group in them is "Quillmont Makers",
and no picture shows a real person, document, serial number or network address.

The four old guide pages under `/guides/` now send the reader to their new pages, so links
already printed by a running printer connector keep working.

## The help icon

The help icon is a question mark at the right of the "PenguinSlicer" line, beside the
printer-status icon. It is there on each of the five steps, in advanced settings and on
every screen of the configuration area: 18 screens, each with its own help text of at most
140 words.

A help text says what the screen is for, what to do there, and the two or three things
people get stuck on. It closes with Escape, its close control or a click outside it. Its
one link opens the matching documentation page in a new browser tab.

The owner first used it inside Onshape's panel on Tue 2026-12-22: the log shows help opened on
three screens and its link opening two documentation pages in a new tab. Since that day the
help overlay takes two thirds of the panel's width when the panel is wide (420 px at least,
800 px at most).

## How the documentation stays true

A check runs with the fast tests in about half a second and fails the build when the
documentation and the product disagree:

- Every sentence the documentation quotes, and every control name it puts in bold, must
  exist in the product's own text.
- The errors page must cover every error a user can see: 146 of them.
- Limits and the table of settings are read from the code, not typed by hand.
- A rendered page that differs from its source fails, and so does a help text paired with
  the wrong screen.
- The words "student", "mentor", "team" and "FRC" fail anywhere.

A second command retakes the pictures and names any that changed, so a picture that has
gone stale after a screen changed is noticed.

## How it was reviewed

| Review | What it found |
|---|---|
| The design, before any code | 5 must-fix and 19 smaller findings, all folded in. Among them: test data that would have put real names in pictures |
| Voice and audience, on the finished pages | Well above the usual standard, with 4 must-fixes. One page had robotics framing throughout and was a third too long; both fixed |
| A cold reader, given only the rendered pages | First read: 5 blocking findings, mostly one word used for two things. After the fixes, a second cold reader found 1, since fixed. Its verdict on the whole: the seven how-to pages read as one story and no page needs a later one |
| The whole build, before merging | Ship after two must-fixes, both fixed. Every hostile request to the public pages was refused. 22 of 26 faults planted by hand were caught; tests now catch the other four. 2 of 37 factual claims sampled against the code were wrong; both corrected |

## What else changed in the product

The work turned up six defects in PenguinSlicer itself. Four are fixed and shipped with the
documentation; two are recorded in the backlog.

- **The nozzle chosen before the printer reports.** A plate set up before the printer had
  reported its nozzle took the smallest nozzle and kept it, so the slice was for the wrong
  nozzle and Send stayed off. A nozzle the user has not picked now follows the printer's
  report. A nozzle the user picked is never changed by the printer's report; it stays until
  the user chooses another printer. This was also why the tests that run real processes
  failed about two runs in three; they have passed every run since.
- **Two sentences of the printer connector** told the user to run `pair` to type an access
  code again. `pair` asks nothing. They now point to the right place.
- **Three slice refusals** offered Slice again where only a change of settings helps. They
  now offer Back to Settings.
- **One browser test** failed about one run in ten on a busy machine. Its setup moved the
  page's clock while a report was still on its way.
- **Not fixed: a filament's 21st profile.** Add a profile is not turned off at the limit of
  20, so the save fails with "Something went wrong inside PenguinSlicer."
  ([backlog](plans/penguin-slicer-plan.md#known-future-work)).
- **Not fixed: two pictures.** The pictures of the Preview step's result and of a changed
  configuration say "3 instances" over a layer preview that shows one ring. Retaking them
  needs one slice with the real slicer
  ([backlog](plans/penguin-slicer-plan.md#known-future-work)).

Some smaller review findings were declined or left, each with its reason in
[the fixes after the final reviews](orchestration/documentation/build/review-fixes.md).

## What is not proven

| Not proven | What will show it |
|---|---|
| The documentation's steps on a real printer other than the H2S | The pages say plainly which models nobody has tried |
| The built-in profiles' advice on choosing Layers | A test print; nothing recorded says the profiles were printed since they were chosen, and the pages say so |

## What waits on the owner

None of these blocks use.

### How a reader reaches the developers

PenguinSlicer's own message for an unexpected failure says "Tell PenguinSlicer developers
what you were doing when it happened." and gives no way to do it. The first cold reader was
stopped by this.

- **As shipped.** The page "When something goes wrong" has a section "Reporting a problem".
  It says what to send (what you were doing, the time, the exact message, the printer's
  name) and to send it to whoever gave you access to PenguinSlicer.
- **An email address.** One line in that section. Anyone on the internet can read it.
- **The public repository's issues page.** Reports arrive where the work is tracked. A
  reader needs a GitHub account, and a report there is public.

Recommendation: an address made for this purpose, so that a reader outside the owner's own
circle has somewhere to write. Not known: who beyond the owner's circle will use
PenguinSlicer first.

### Two consequences of the nozzle fix

- When someone swaps the nozzle after a plate was sliced, a plate whose nozzle the user
  never picked follows the swap and is sliced again. The Send step's line "Fit the … nozzle"
  now shows only for a nozzle the user picked or one kept from before the fix.
- A plate stored before the fix does not follow the printer. One already on the wrong nozzle
  stays there until the user picks a nozzle.

Both follow from the rule that the printer's report never changes a picked nozzle. They are
the owner's to overrule.

### The look of the pages

After the owner's feedback of Tue 2026-12-22 every page carries the site's navigation (every
page on the left, the page's sections on the right), tables are laid out from what their cells
hold, every quoted message is set the same way, and the site and the panel share one type
scale: seven text sizes each with its line height, two weights and eight spacing steps. The
stylesheet uses three window widths as media queries, which the house style for documents
avoids; without them a public site cannot serve both a desktop and a phone.

Built as the design recommended: light, matching PenguinSlicer's own screens. The other
option is the dark house style the old guide pages had. The backing is in
[the design's section on the owner's choices](specs/2026-12-21-documentation-design.md#the-owners-choices).

### Search engines

Decided by the owner on Fri 2026-12-25: the landing page and the documentation are open to search
engines and AI agents. PenguinSlicer's robots file closes only the app, its interface and the
sign-in.

Cloudflare puts its own managed block first in that file for the whole `popcornpenguins.com`
zone. That block lets search engines in, asks the crawlers that collect text to train AI models
to stay out, and Cloudflare answers those `403` whatever PenguinSlicer's file says (read live on
Fri 2026-12-25). An AI assistant that opens a page for somebody is let in. The zone serves other
sites and its settings are not PenguinSlicer's to change
([the backlog entry](plans/penguin-slicer-plan.md#the-documentation-open-to-search-engines)).

### Test time

The tests other than the slice service's took about 420 seconds at a load of 1.5 to 5 on a
shared machine, of which the browser tests were 248; the slice service's take about 40
more. The owner's standard is a few minutes. The documentation added one joined test, three
browser tests and about 230 fast tests, a few seconds in all; the rest was there before. A
figure from a quiet machine is still owed.
[The backlog entry](plans/penguin-slicer-plan.md#the-suites-past-a-few-minutes) has the
figures.

## Where to read more

| Document | Holds |
|---|---|
| [The design](specs/2026-12-21-documentation-design.md) | What the documentation is and how it is kept true |
| [The build plan](plans/2026-12-21-documentation-plan.md) | The units and the test that holds each guarantee |
| [How the sources work](user/README.md) | How to change a page, render it and retake the pictures |
| [The rulings on the content reviews](orchestration/documentation/reviews/content-review-rulings.md) | The wording rules every page follows |
| [The review of the whole build](orchestration/documentation/reviews/whole-build-review.md) | Every finding, the hostile requests tried, the claims sampled |
| [The second cold read](orchestration/documentation/reviews/cold-reader-review-2.md) | What a newcomer made of the pages |
| [The fixes after the final reviews](orchestration/documentation/build/review-fixes.md) | What was done about each finding, and what was declined |
| [The backlog](plans/penguin-slicer-plan.md#known-future-work) | Everything deferred |
