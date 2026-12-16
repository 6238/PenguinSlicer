# Errors, the log of the running service and long work, in Sentry: design

The backlog entry is "Errors to Sentry" under
[Known future work](../plans/penguin-slicer-plan.md#known-future-work), and the design is the
sixth of [what is left before other Onshape groups](../plans/2026-12-15-before-other-groups.md#errors-logs-and-background-work-in-sentry).
It follows the statbotics mirror, the owner's other hosted project, where Sentry is built and
live ([the patterns](../orchestration/before-other-teams/sentry-brief.md);
[the two newer conventions](../orchestration/before-other-teams/sentry-conventions-brief.md)).
A claim about Sentry's own behaviour is marked **observed** (at the mirror, against the real
Sentry) or **believed**. What the builders need is in
[the details](2026-12-15-sentry-design-details.md), not needed for approval.

**Terms.** An **Onshape group** is the Onshape company or classroom whose users share one
configuration and its printers. **Sentry** is the hosted service that keeps errors and log
lines and mails the owner. A **Sentry error** is one report Sentry counts against the
organisation's 5,000 a month (observed) and can mail about. A **Sentry log line** is a line in
Sentry's log, counted against 5 GB a month and never mailed (both believed). The **log bucket**
is the R2 bucket where the front server keeps every component's lines for 90 days, as today. A
**repeating failure** is the same fault met again and again. An **early warning** is a Sentry
log line about something not yet failing ([Early warnings](#early-warnings)). A printer's model
is **not yet seen** until a calibration run at a printer of that model has shown a whole print
([other Bambu Lab models](2026-12-15-other-bambu-models-design.md#terms)). **Long work** is a
slice job, a delivery job, a sweep or a deploy, each sending start, progress and finish lines;
**background work** is what the front server runs by itself (the sweep, the minute's log file,
the gathering of the slice service's lines, the relay's rounds), which the failure check judges.

## The problem

PenguinSlicer keeps a complete record but tells nobody anything: every failure has a stable
code and every line reaches the log bucket, yet nothing mails the owner when the service
breaks, and the reader's report of errors is an error system PenguinSlicer maintains itself.
Other Onshape groups will meet faults nobody saw at FRC Team 6238.

## What the work does

- **Sentry tells, the log bucket remembers.** Every line still goes to the log bucket, whole.
  Sentry gets a chosen part, built field by field: errors, the lines of long work, slow
  requests, early warnings and failures a user could act on.
- **The front server is the only sender** for every component, as it is already the only
  writer of the log bucket; the page and the printer connector never talk to Sentry. The
  deploy command, on an agent's machine, sends its own lines. This is the recommendation of
  the owner's choice below.
- **A new fault mails the owner once,** and a fault back after its fix mails again. Limits in
  PenguinSlicer's code, in one stated order, bound a day's Sentry errors.
- **Part names, serial numbers, IP addresses, access codes and free text never reach Sentry,**
  by construction and by a test that plants them.
- **Sentry failing never fails the work. A user sees nothing new.**

## Where each stream goes

Every line goes to the log bucket whole. Every line also has a row in the details' table, and
a test fails on a line with none. Where a reader might guess otherwise:

| What PenguinSlicer writes | Sentry |
|---|---|
| A failure of the service, an unexpected failure, a failure of background work | A Sentry error, within the limits below |
| A failure a user can act on, or a refusal, for a signed-in user | A Sentry log line |
| A failure or refusal for a client that is not signed in | Nothing, but a broken sign-in and an unexpected failure |
| A front server started in its reduced form, or after a crash | A Sentry error |
| The first report of a printer whose model is not yet seen | A Sentry error, once for each model |
| Slice jobs, delivery jobs, sweeps and deploys | Start, progress and finish lines |
| The page's notes, drawing summaries, the story of a page in Onshape's panel | Nothing |
| The printer connector's errors and warnings, from a paired printer connector | Errors and lines, fixed fields only |
| The printer's own messages | Nothing: up to 1 GB a day for each printer stays in the log bucket |

## Which failures are Sentry errors

The error report's contract gives every code a kind, and the rule follows from it:

- **A failure of the service is a Sentry error;** so is an unexpected failure anywhere in
  PenguinSlicer's code, a failure in background work (the log bucket refusing files, a record
  that cannot be written, the slice service not answering, a saved configuration the front
  server cannot use), and background work the failure check finds late.
- **A failure a user can act on is a Sentry log line** at warning, with its code, the user's
  name and the Onshape group. The regular look reads these for sentences a user misread.
- **A request from a client that is not signed in** makes no Sentry error unless it raised an
  exception in PenguinSlicer's code. In the week before the first regular look, 99 of the
  log's 103 error lines were of this kind: probes for secrets, requests for a favicon, uploads
  without the page's mark. This work serves a favicon and the file that tells crawlers to
  stay away, as the ledger of looks planned. The week would have sent no Sentry error and two
  Sentry log lines.

**A broken sign-in reaches Sentry, though nobody is signed in.** A sign-in that fails for
everyone stops every Onshape group at the first screen, before there is any user. So signing in that
the front server cannot offer at all is a Sentry error. A failure after Onshape came back to a
trip this front server opened (refusing the token exchange, not answering, answering with an
error) is counted, and three in a row with no sign-in finished between make one Sentry error,
"Sign-in failing: 3 in a row with none finished (front server)"; a user's own refusal and the
limit on failed sign-ins do not count. A hosted front server that starts in its reduced form
(signing in not set up, or the buckets on the container's disk) sends one Sentry error at
start naming what it runs without. Fast tests verify each case, with the details' list.

**A front server that crashed and came back says so.** The front server at work already
refreshes a record in the state bucket every few seconds, and now marks there that it stopped.
One that takes up the work and finds that record stale with no stop mark sends a Sentry error,
"Front server restarted without a stop: not seen from 14:02 to 14:31 (front server)". Railway
restarts a failed container up to ten times, so the owner hears of an outage when it returns.

**A printer whose model is not yet seen** sends one Sentry error at its first report, naming
the model and the printer's name, so the owner is mailed once for each such model: for a
believed or slicing-only model a calibration run is waiting; for a model with two nozzles none
is planned, and the mail records interest. It is never sent again for that model. A field of
its reports the relay cannot read is an early warning grouped by model and field.

## A fault sent once, and when it is heard again

**A repeating failure is sent once.** The first time a fault is met it is a Sentry error; while
it keeps happening, at most one Sentry log line a minute counts its repeats. A fault's name is
made from where it happened and its code, never from an error's text, and the front server
keeps a record of the faults it sent, which survives a deploy.

A fault already sent is **new again**, and sends a Sentry error, when it has been quiet seven
days; when it was last seen before the release now running started, so a fix that did not
hold sends one error after its deploy; or when it has stood seven days since its last Sentry
error, so a fault that never stops sends one a week.

**What sends a second mail.** Sentry mails on an issue's first error (observed) and on an error
for an issue marked resolved (believed: the mirror's mail rule asks for it, never observed); an
error for an issue left open is counted, not mailed (believed). So the agent who deploys a fix
marks its issue resolved, and the regular look resolves the issues whose fix has shipped. A
fault back after its fix then mails once; one the owner resolved while it still stands mails
within a week; one left open does not mail again.

**One order for every limit.** A would-be Sentry error meets these in order:

1. **The repeating rule.** A fault already sent and not new again is a repeat line, counted
   against no limit below.
2. **Its source's limit.** One piece of long work (one slice job, one sweep) sends at most 20
   Sentry errors, then one at its end saying how many were held. One printer connector sends
   at most 5 a day.
3. **The whole of PenguinSlicer:** 30 a day, then one more, once that day, saying so.

A fault held back by step 2 or 3 is a log line and is remembered as held, not sent: its first
occurrence after the limit allows sends its error. The free plan has no limit for one sender
(believed), so these limits live in PenguinSlicer's code; the front server's existing limits
on the page's reports (6 a minute a page, 30 a user) come first. Fast tests on a moved clock
verify each rule and case of this section.

## Long work: start, progress and finish

Four pieces of long work send Sentry log lines: every **slice job**, every **delivery job**
(the sliced file fetched by the printer connector, uploaded, printed), every **sweep** of the
sliced files (every ten minutes) and every **deploy**.

- **The start line** says what was asked (a slice job's number of parts, printer profile, and filament
  and profile by the names the Onshape group gave them; a delivery job's printer by name and id). **The
  finish line**, sent too when the work fails or is stopped, carries the outcome and the
  figures that size the service: a slice job's wait, Orca's time and peak memory beside the
  ceiling; a delivery job's transfer times and how the print ended; a deploy's check and walk.
- **A progress line** goes every minute while the work runs, with the finish line's figures as
  they stand; while a print runs, every ten minutes with its layer, since a print may last a day.
- **Work killed partway** shows as a start line with no finish, its last progress line saying
  how far it got. A slice job lost with its slice service process gets a finish line marked
  lost. A delivery job outlives a restart of the front server, and so do its lines.

Each job's progress lines stop with it, and a ceiling of 10,000 a day for each front server,
sized for fifty printers printing all day (20 prints send about 1,200), stops a runaway fault.

## Slow requests

PenguinSlicer takes three of the mirror's four kinds of request line (the fourth watches a
single loop, which this front server does not have); every line carries the threads in use.

- **A slow-request line** for each request slower than its type's threshold: its route (never
  its ids, query string or host), status, time, size and how busy the front server was. A
  page's ordinary request is slow from 1 second, an upload or a sliced file served from 10, a
  call to Onshape from 5; the details list all nine types. The sign-in trip and the page's
  first load send them though nobody is signed in yet; other requests of clients not signed in
  send none. At most 2,000 a day.
- **A summary line** every five minutes for each type of request that had any, signed in or
  not: the count, a fixed set of buckets of their times, the median and the 90th percentile.
  The buckets add up across lines, so a day's percentiles come from Sentry alone, and slow
  lines are read against the count of all requests.
- **An early warning** when the page's ordinary requests have a 90th percentile over 5 seconds
  in a five-minute span of at least ten requests.

The thresholds start at figures no measurement backs; after two weeks an agent moves each, by a
pull request, to where the summaries show the healthy bulk below it.

## Early warnings

An **early warning** is a Sentry log line at warning, sent once while it stands and remembered
seven quiet days, never mailed (the owner's decision for the mirror): a slice past 80 percent
of its memory ceiling or time limit; a container past 75 percent of its memory; a slice refused
for a full queue; a store answering only after retries; a sweep taking over half its interval;
a printer past 80 percent of its day's printer messages; requests running slow; an
unread field of a printer whose model is not yet seen; a printer connector's warning (a printer
switched off overnight, say). One is a Sentry error, because missing it costs a year: fewer
than 250 calls left of Onshape's yearly allowance.

## What the owner hears, and where to look

**A mail for each Sentry error new to Sentry or reopening a resolved issue.** The free plan
cannot change the mail (the mirror's notes; believed), so the title says what happened, to
what, and where, under 100 characters, with the error code as the fault's stable name; an
unexpected failure's title names the exception's class and the function that raised it:

- "Slice job failed inside the service: slice.orca_crashed (slice service)"
- "Background work late: the sweep has not finished for 25 minutes (front server)"
- "Printer of a model not yet seen: P1S first reported by Garage P1S (relay)"

Each Sentry error carries an incident id that is also on its line in the log bucket, so an
agent goes from the mail to the whole line, its detail and its trace in one step.

**Agents read Sentry** with commands in the repository: the faults repeating now, the month's
use, recent errors and lines, the runs (with slice jobs past 80 percent of a limit), requests
by type, and the failures users could act on. Each deploy prints the month's use and warns
past half of it.

**The regular look for errors** reads the faults repeating now first, since a fault that began
before its span sends only repeat lines in it; then the issues new or reopened in the span, the
failures users could act on, the early warnings, the runs, the requests and the month's use;
then the failure check and the log bucket's report of the slicing queue. It resolves the
issues whose fix has shipped. Its ledger keeps its form, with these readings in its counts.

**Two reports of the log bucket are retired,** its report of errors and its report of slices
near a limit, at a cost. The errors of clients not signed in, 99 of the measured week's 103,
are grouped by nothing: the sweep's finish line carries their count by code, so a rise shows in
Sentry, and the lines stay in the log bucket, read raw. When Sentry holds nothing for a span
(the month's 5,000 spent, the day's 30 held, a span older than Sentry keeps), an agent reads
error lines raw from the log bucket by incident id or code, with no grouping. Slices near a
limit are read from the finish lines. The reader's other reports stay.

## The failure check

Every minute the front server judges each piece of its background work. One not finished within its
limit (counted from the front server's start until it first finishes) is late; one whose last
run failed is failing; newly either is a Sentry error. When no front server holds the
background work nothing runs the check; a restart without a stop covers that. The verdict
joins the front server's public report of its parts and joints (moments and yes or no only),
so a monitor can read it later. No uptime monitor calls it now (the owner, Tue 2026-12-15; the
free plan's one is the mirror's, believed): a front server that is down sends nothing, and the
owner hears when it returns, or from a user.

## What may go to Sentry, and how that is held to

**Never:** a part's or instance's name, a file name of a part or print, any part of a
printer's serial number (its last four characters, which the configuration area shows,
included), a printer's IP address, an access code, a pairing code, a token, a cookie, any other
network address, a query string, or free text of an error: an exception's message, Orca's sentences,
an error report's detail, a failed step's output.

**Allowed, as the owner allowed a user's name and a document's name:** the names an Onshape
group gives its printers, printer connectors, filaments and profiles. Users type these, so one
could hold a part's name, a serial number or an IP address; nothing checks them, as nothing
limits a user inside an Onshape group, and the owner accepted that as for a document's name. Beside them go the
user's name and key, the Onshape group's id, job ids, the printer's and printer connector's ids, codes,
routes, figures and places in PenguinSlicer's code.

**Held by construction.** Each kind of Sentry error or line has a fixed list of fields in the
details, naming each allowed field and its value's form; a payload copies only those, never a
whole line. A stack travels as the file, line and function of each frame of PenguinSlicer's
own code, with the exception's class, never its message or variables. Two sources need more.
The printer connector runs on a user's computer, so the relay keeps a frame only when it names
a function in the printer connector's code as the front server serves it, and an exception's
class only when it is Python's own or defined in that code; nothing the printer connector sends as
text reaches Sentry, not even in a title. A deploy step that fails sends its name, exit code
and time, never its output, which stays on the screen of the agent who ran the deploy.

**Held by test.** For every sender (the front server, the slice service, the relay, the
printer connector, the page, the deploy command), a test plants a made-up part name and serial
number in every field that is not an allowed name, in an exception's message and in a frame's
variables, and fails if either, or the serial number's last four characters, appears in what
would be sent. A test with the real Sentry
library holds what it sends to a list of allowed keys, so a library feature switched on later
fails it; a test of the real server plants values in a request's query, headers and body.

## When Sentry fails

A send that Sentry refuses, drops or never answers changes no answer and holds no work: it is
printed on the container's own log, counted, and the count rides on the next sweep's finish
line. The front server's sending code catches its own faults the same way. The record of
faults sent is written by background work, never while a request waits; when it cannot be read
at start, the front server sends at most five Sentry errors until it can, so ten restarts cost
at most fifty. That is Sentry at run time. One setting is checked before it: a hosted front
server with no Sentry address does not start, so a deploy lacking it fails its check and the
running version keeps serving, as for any required setting.

## What is kept where, and who can see it

The log bucket keeps everything, private, 90 days, as today. Sentry keeps the chosen part for
its own retention (believed 30 days). The Sentry organisation has one member, the owner;
agents read it with the token the owner made for them. The security rule touched is what
reaches a log: Sentry becomes a second place holding users' names and keys and the names an
Onshape group gives its printers, printer connectors, filaments and profiles, at an outside service,
but no secret, part name, serial number or IP address. What never rests on the server and who may
do what are unchanged; the page and the printer connector still talk to no outside service.

## Older pages and the printer connector

An older page keeps reporting to the front server as it does; no shape it sends changes. The
printer connector does not change for this work: it already sends each error's class and the
frames of its own code, which the relay reads as above. The one printer connector release and
restart of these designs is owned by
[several printers, "The moment this ships"](2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release),
and the printer's id on the printer connector's lines comes with it.

## Fitting the free plan

| What | A month as expected | A month at every ceiling |
|---|---|---|
| Sentry errors | A handful; the measured week would have sent none | About 950, of the shared 5,000 |
| Lines of long work | About 60 MB at 200 slice jobs and 20 prints a day | About 430 MB |
| Slow-request and summary lines | About 15 MB of summaries; slow lines not known yet | About 125 MB |
| Failures users could act on, early warnings, repeats, starts | Under 5 MB | About 90 MB |
| All Sentry log lines | About 80 MB, under 2 percent of the 5 GB | About 650 MB, 13 percent |

Every ceiling but the day's 30 errors is for each front server, and a deploy starts one at
zero, so that column is a guide, not a bound. The printer messages could pass 5 GB in five
days from one printer, so they stay in the log bucket.

## New entities and identifiers

- **PenguinSlicer's Sentry project,** in the owner's organisation, both plain settings in the
  repository. The address the front server sends to is read from Sentry with the agents'
  token when a deploy sets the service up, and is not committed.
- **The record of faults sent,** in the state bucket: each fault's name, when it was first and
  last seen and last sent, whether it is held, and the day's count of Sentry errors.
- **A fault's name,** from where it happened and its code; a rename in the code makes a new
  fault and one more mail. **The run id** of a sweep or a deploy, random, made at its start.

## Risks and what is not known

- **What Sentry does once the month's 5,000 are spent** has not been observed, at the mirror
  either. It is believed Sentry refuses further errors until the month starts again, so
  neither project would mail about a new fault. The daily limit, the repeating rule and the
  warning at each deploy keep that far away; the calibration run cannot show it.
- **Anyone holding a project's address can spend the shared 5,000.** PenguinSlicer's is kept
  out of the repository, so only the front server and the deploy command hold it. The setup
  sets Sentry's spike protection on PenguinSlicer's project, as the mirror's setup does on
  each of its own (observed); that it bounds a flood is believed.
- **Believed, and confirmed by the calibration run:** that Railway lets the library send after
  a request is answered (the front server's own threads already run there, observed); that the
  organisation takes a third project (if not, the run stops and the owner is asked); the mail
  on a reopened issue (the run resolves its test issue and sends the test error again).

## What the owner must do

Decide [the choice below](#the-owners-choice-one-sentry-project-or-two), the one owner's
choice left in the six designs. Nothing to set up: the account, the agents' token and the mail
rule exist from the mirror's setup.

## The owner's choice: one Sentry project or two

**What it is.** Which parts of PenguinSlicer send to Sentry themselves. The plan the owner
reviewed says "one Sentry project for the server side, the deploy commands and the GitHub
workflows, and one for the pages", as on the mirror. This design recommends one project with
the front server the only sender.

**Today.** Nothing sends to Sentry. The page may connect to its own front server alone; the
front server gathers the slice service's lines every five seconds. PenguinSlicer has no GitHub
workflow. The mirror's pages are static files with no server to report through.

**Option A: one project, the front server the only sender** (recommended). A user sees
nothing, and the page talks to no outside service. It loses a page failure that cannot reach
the front server (a script that fails to load, a page that fails before it can report, any
failure while the front server is down), and the last lines of a slice service process that
dies, which wait in its memory and die with it: Sentry sees the slice job marked lost, with no
exception. It costs nothing beyond this design, and the address stays private, so only
PenguinSlicer's own code can spend the shared 5,000.

**Option B: two projects, the page sending for itself as on the mirror.** The page loads
Sentry's browser library and sends its failures to a pages project; the slice service sends
its own errors. A user sees nothing on screen, but every user's browser connects to Sentry, an
outside service, and the rule that the page talks to its front server alone is opened. It
gains the page failures and the slice service's last lines above. It loses the address's
privacy: the pages project's address is in the page, so anyone can spend the shared 5,000 from
anywhere, past every limit in PenguinSlicer's code, each new title mailing the owner (the
mirror carries this exposure already). The page carries the library's weight and its own
limits for each browser; the slice service gains a dependency and a setting.

**Recommendation: A.** Its losses are faults with no record today either, and the front
server's lines show most of them indirectly (a page that never reports, a slice job lost). B
can be added later without undoing A. **Not known:** how often a page fails without reaching
the front server; nothing records it.

## What this design needs from the others

- [Several printers](2026-12-15-several-printers-design.md): the printer's id on a delivery
  job's lines and on the printer connector's error and warning reports; confirmation that no
  printer's id or name is built from its serial number.
- [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md):
  every failure it adds has a code with its kind in the contract. A saved configuration the
  front server cannot use, and a history entry that cannot be written, are Sentry errors here.
- [Onshape group profiles](2026-12-15-group-profiles-design.md): the same, for building a
  profile's filament settings at a slice. [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md): the
  line at a model not yet seen's first report, the model in the form several printers fixes.

## Differences from the code as built

- Nothing reaches Sentry today: no Sentry project, setting, sender or command.
- The reader's report of errors and report of slices near a limit exist and are retired; the
  regular look reads the report of errors and the report of slicing today.
- No run, progress, slow-request or summary lines exist. The failure check does not exist, and
  a front server marks no stop in its record. An incident id exists only for the front
  server's own unexpected failures. No favicon and no file for crawlers is served.
- [The plan for before other Onshape groups](../plans/2026-12-15-before-other-groups.md) says one
  Sentry project for the server side and one for the pages; it changes with the owner's choice.
- The architecture, the plan's standing requirement "Supportable from the server", the guides
  and the notes for agents describe the log bucket as the only place errors are read.
