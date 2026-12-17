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
is the R2 bucket where the front server keeps every component's lines for 90 days, as today.
The **slice service** is the private service that runs Orca; a **slice service process** is
one running slice service, holding its slice jobs in its memory. A **sender** is a component
that talks to Sentry itself: the front server, the slice service, and the deploy command an
agent runs. Each sender's **gate** is the one place in its code where everything it sends is
built and checked ([The gate](#the-gate)). An **instance** is one placement of a part on the
plate, and the **plate configuration** the parts, instances and profiles sent to be sliced. A
**repeating failure** is the same fault met again and again. An **early warning** is a Sentry
log line about something not yet failing. A **calibration run** compares what PenguinSlicer
believes of an outside system with the real one, once, by an agent; a printer's model is **not
yet seen** until one at a printer of that model has shown a whole print. **Long work** is a
slice job, a delivery job, a sweep or a deploy, each sending start, progress and finish lines;
**background work** is what the front server runs by itself (the sweep, the minute's log file,
the gathering of the slice service's lines, the relay's rounds), which the **failure check**
judges every minute. The front server's **reduced
form** is how it runs hosted without signing in set up or with the buckets on its own disk.
The **regular look for errors** is an agent's reading of the errors since the last one. The
**never list** is what never goes to Sentry ([What never goes to Sentry](#what-never-goes-to-sentry)).

## The problem

PenguinSlicer keeps a complete record but tells nobody anything: every failure has a stable
code and every line reaches the log bucket, yet nothing mails the owner when the service
breaks, and the reader's report of errors is an error system PenguinSlicer maintains itself.
Other Onshape groups will meet faults nobody saw at FRC Team 6238. The slicer matters most: a
slice that fails, crawls or dies with its slice service process must be understood from
Sentry alone.

## What the work does

- **Sentry tells, the log bucket remembers.** Every line still goes to the log bucket, whole.
  Sentry gets errors, the lines of long work, slow requests, early warnings and failures a
  user could act on.
- **Two services send, to one Sentry project.** The front server sends for itself, the relay,
  the page and the printer connector; the page and the printer connector never talk to
  Sentry. The slice service sends for itself; the deploy command sends its own deploy's lines.
  The address each service sends to is a private setting of it, never in the page or the
  repository.
- **The component where a thing happens reports it, and nothing is reported twice.** The
  front server still gathers the slice service's lines into the log bucket and passes none of
  them on to Sentry.
- **Everything a sender sends passes its gate,** which holds the day's share, sends a standing
  failure once, and keeps the never list out: the inside of a user's documents, secrets,
  whole serial numbers and IP addresses. Everything else an error carries goes, its cause
  text included.
- **Sentry failing never fails the work. A user sees nothing new.**

## Where each stream goes, and who sends it

Every line a service sends is first written to its log, so the log bucket has it whole; only
the lines the gate makes about its own counting, and the deploy command's, are Sentry's
alone. Every line has a row in the details' table for its sender, and a test fails on a line
with none.

| What happens | Sentry | Sender |
|---|---|---|
| A failure of the service, an unexpected failure or a failure of background work in the front server, the relay or the page | A Sentry error | Front server |
| In the slice service: a slice job's failure of the service, an exception, a failure at start, a restart without a stop | A Sentry error | Slice service |
| A failure a user can act on, or a refusal, for a signed-in user | A Sentry log line | The slice service for its own refusals, the front server for the rest |
| A failure or refusal for a client that is not signed in | Nothing, but a broken sign-in and an unexpected failure | Front server |
| A front server started in its reduced form, or after a crash | A Sentry error | Front server |
| A slice job lost with its slice service process; the slice service not answering | A Sentry error, and the lost slice job's finish line | Front server |
| A slice job's start, progress and finish, with Orca's reason on a failure | Sentry log lines | Slice service |
| A slice job accepted: its Onshape group, user and profile's name | A Sentry log line | Front server |
| Delivery jobs and sweeps | Start, progress and finish lines | Front server |
| A deploy | Its lines; a failed step a Sentry error | Deploy command |
| The first report of a printer whose model is not yet seen | A Sentry error, once for each model | Front server |
| A paired printer connector's errors and warnings | Errors and lines, by field | Front server |
| The page's notes and drawing summaries, a page's story in Onshape's panel, the printer's own messages (up to 1 GB a day a printer) | Nothing | None |

The slice service alone queues slice jobs, so the wait before one starts is its to report.

## Which failures are Sentry errors

The error report's contract gives every code a kind, and the rule follows from it:

- **A failure of the service is a Sentry error;** so is an unexpected failure anywhere in
  PenguinSlicer's code, a failure in background work (the log bucket refusing files, a record
  that cannot be written, the slice service not answering, a saved configuration the front
  server cannot use), and background work the failure check finds late.
- **A failure a user can act on is a Sentry log line** at warning, with its code and the user
  (from the slice service, the user key and the slice job's id). So is a routine answer of the
  slice service to the front server that is no fault (a slice job unknown after a restart, a
  file already gone at a deploy).
- **A request from a client that is not signed in** makes no Sentry error unless it raised an
  exception in PenguinSlicer's code: 99 of the 103 error lines of the week before the first
  regular look were probes, favicon requests and uploads without the page's mark, and that
  week would have sent no Sentry error. This work serves a favicon and a file for crawlers.

**A broken sign-in reaches Sentry, though nobody is signed in:** signing in the front server
cannot offer, and three failures in a row after Onshape came back to a trip it opened, are
each a Sentry error, and so is a hosted start in the reduced form.

**A front server that crashed and came back says so:** one that finds the record of the front
server before it stale with no stop mark sends "Front server restarted without a stop: not seen
from 14:02 to 14:31 (front server)", so the owner hears of an outage when it returns.

**A printer whose model is not yet seen** sends one Sentry error at its first report, once for
each model.

## Errors from the slicer

Each is a requirement with a fast test that produces the failure on purpose (the details'
list):

- **Every failed slice job reaches Sentry with its cause in full.** Its finish line carries the
  code, the stage it failed in, the slice service's own account of the failure, Orca's reason
  and warnings as Orca wrote them, the exit code or signal, and the figures of every finish
  line. A failure of the service's kind (Orca crashed, killed or missing, its output
  unreadable) is also a Sentry error carrying the same:
  "Slice job failed inside the service: slice.orca_crashed (slice service)". A failure a user
  can act on (the plate too large to slice, two instances too close) is the finish line alone.
- **A failure of the slice service outside a slice job is sent by the slice service itself:**
  an exception in its own code, with its message and traceback; one that ends the process,
  before it exits; a setting refused at start, before it exits. Each passes the gate, so an
  exception raised in a slice job's thread for every slice job is one error, then repeats.
- **A slice service process that starts again reports that the one before it ended without a
  finish, when it can know.** Each slice service process keeps a small record in its work
  folder, marked when it stops cleanly. A new process that finds it unmarked sends "Slice
  service restarted without a stop: not seen since 14:02 (slice service)", naming the slice
  jobs that process held. At Railway the work folder survives a process that is killed, and
  the report comes (seen Wed 2026-12-16: the process was ended with a kill while nothing
  sliced, and the next one sent it). A deploy starts a new container with an empty folder, and
  a deploy is a clean stop, so nothing is lost there.
- **The one limit: a slice service process the system kills outright sends nothing.** Sentry
  then shows each slice job it held as lost, from the front server, after the last progress
  line that slice job sent; the cause is read from the slice service's own log at Railway.

**Each ending of a slice job is reported once, by one sender.** The slice service reports
every ending it sees. The front server reports a slice job lost (it ended with no final
report), once for each slice job: a mark in the state bucket, written only if absent, lets one
front server send it, across restarts and two front servers alive at a deploy; with the state
bucket unwritable, each front server alive may send it once. When the front server and the
slice service both restart together, nobody reports the loss: Sentry shows a start line with no
finish. A lost slice job and a restart without a stop are two faults, so such a crash can mail
twice.

## A fault sent once, and when it is heard again

**A repeating failure is sent once.** The first time a fault is met it is a Sentry error; while
it keeps happening, at most one Sentry log line a minute counts its repeats. A fault's name is
made from its sender, where it happened and its code, never from an error's text.

A fault already sent is **new again**, and sends a Sentry error, when it has been quiet seven
days; when it was last seen before the release now running started, so a fix that did not
hold sends one error after its deploy; or when it has stood seven days since its last Sentry
error, so a fault that never stops sends one a week.

**Each sender keeps its own record of faults sent.** The front server's is in the state
bucket and survives a deploy. The slice service holds no credential for the buckets, so its
record is in its work folder; a deploy of the slice service is a new release, so a standing
fault sends one more error after it, as the rule says anyway.

**What sends a second mail.** Sentry mails on an issue's first error (observed) and on one for
an issue marked resolved (believed), so the agent who deploys a fix marks its issue resolved.
If that is forgotten, a fault back after its fix lands in an open issue and mails nobody; the
regular look lists open issues that received an error after a deploy, so it is seen there.

**One order for every limit.** A would-be Sentry error meets these in order, in its sender:

1. **The repeating rule.** A fault already sent and not new again is a repeat line, counted
   against no limit below.
2. **Its source's limit.** One sweep sends at most 20 Sentry errors, then one at its end
   saying how many were held; one slice job, its failure; everything made from one printer
   connector's reports, 5 a day.
3. **The sender's share of the day.** The two services share 30 a day: the front server 20,
   the slice service 10 for each slice service process. Past its share, a sender sends one
   more error, once that day, saying so.

Each sender holds its own share with no coordination between them, and writes its record
before it exits at a start failure or an exception that ends it. A new slice service process
starts its share at zero; Railway restarts a failed container at most ten times, so a slice
service failing at every start sends at most eleven errors (one where the work folder
survives). A fault held back is a log line, remembered as held, and sends its error once the
limit allows. The free plan has no limit for one sender (believed), so these limits live in
PenguinSlicer's code.

## Long work: start, progress and finish

The **slice job** is the main case: a slow, stuck, failed or lost slice must be understood
from its lines alone. The slice service sends them as Sentry log lines:

- **The start line,** when the slice job is accepted: the parts and the instances counted,
  the bytes uploaded (the parts and the plate configuration), the printer profile (Orca's
  printer profile and nozzle flow), the catalog's filament and process, the user key, how
  many slice jobs were ahead, the time limit, the memory ceiling and the slice service's
  estimates. The slice service never learns an Onshape group's names, so the front server
  sends one line of its own when it accepts the slice job, with the Onshape group, the user
  and the profile's name (absent when the user changed a setting the profile sets, since the
  plate configuration then matches no profile); a reader joins the two by the slice job's id.
- **A progress line every 5 seconds** while Orca runs: the stage Orca reports and its share,
  how long each stage so far has taken, and Orca's memory now and at its peak, from the
  memory watchdog's last reading.
- **The finish line,** sent too when the slice job fails or is ended early: how it ended
  (done, failed, or ended early with its reason), the code and Orca's own reason and warnings
  when it failed, the wait before it started, Orca's total and processor time, each stage's
  time, the peak memory beside the ceiling (with the note when a delivered slice passed it),
  and the sliced file's size.

**Why 5 seconds.** The eleven plates measured at Railway on Sat 2026-12-05 took 4 to 30
seconds against a time limit of 240: a line a minute would show none of them. At 5 seconds they
send up to five, a slice at the limit 48, and a lost slice job shows its state from about 10
seconds before the loss (the interval and the library's batch). A shorter slice sends none and
loses nothing: its finish line has every stage's time. The interval is a setting.

**The slice service's day ceilings** are its own, so no other long work squeezes a slice job's
lines: 17,280 progress lines (one slice running all day; about 17 MB) and 4,000 start and
finish lines (2,000 slice jobs, ten times the expected 200). Past the progress ceiling only
progress lines are held, so a finish line is never lost to it.

**Delivery jobs, sweeps and deploys** follow the same form, shorter. A delivery job names its
printer and finishes with its transfer times and how the print ended; it sends progress every
minute while transferring and every ten minutes with its layer while printing, and its lines
outlive a restart of the front server. A sweep sends its counts; a deploy, its check and walk.
The front server's ceiling of 10,000 progress lines a day, sized for fifty printers printing
all day, stops a runaway fault. Work killed partway shows as a start line with no finish.

## Slow requests

The front server sends **a slow-request line** for each request slower than its type's
threshold (its route, status, time, size and how busy it was; a page's request from 1 second,
an upload from 10, a call to Onshape from 5; at most 2,000 a day), **a summary line** every
five minutes for each type of request (count, buckets of times, median, 90th percentile), and
an early warning when the page's requests run slow. The thresholds start unmeasured and are
moved after two weeks to where the summaries show the bulk.

## Early warnings

An early warning is sent once while it stands, never mailed. The slice service sends its own
(a slice past 80 percent of a limit, a full queue, its container's memory); the front server
the rest (its memory, a store retrying, a slow sweep, a printer's messages near their ceiling,
slow requests, an unread field, a printer connector's warning). Fewer than 250 calls left of
Onshape's yearly allowance is a Sentry error, because missing it costs a year.

## What the owner hears, and where to look

**A mail for each Sentry error new to Sentry or reopening a resolved issue.** The free plan
cannot change the mail (believed), so the title says what happened, to what, and where, under
100 characters, with the error code as the fault's stable name; an unexpected failure's title
names the exception's class and the function that raised it:

- "Slice job failed inside the service: slice.orca_crashed (slice service)"
- "Background work late: the sweep has not finished for 25 minutes (front server)"
- "Printer of a model not yet seen: P1S first reported by Garage P1S (relay)"

Each Sentry error carries an incident id that is also on its line in the log bucket, so an
agent goes from the mail to the whole line in one step.

**Agents read Sentry** with commands in the repository (faults repeating, the month's use,
recent errors and lines, the runs, requests, failures users could act on); each deploy prints
the month's use. The regular look reads these and resolves the issues whose fix has shipped.
**Two reports of the log bucket are retired,** of errors and of slices near a limit; when
Sentry holds nothing for a span, an agent reads error lines raw from the log bucket.

## The failure check

Every minute the front server judges each piece of its background work: one not finished
within its limit is late, one whose last run failed is failing, and newly either is a Sentry
error. The verdict joins the front server's public report of its parts and joints, so a
monitor can read it later. No uptime monitor calls it now (the owner, Tue 2026-12-15): a front
server that is down sends nothing, and the owner hears when it returns, or from a user.

## The gate

Everything a sender sends is built and checked at its gate, which applies the day's share and
the source limits, sends a standing failure once, and keeps the never list out. What the Sentry
library would send by itself (an unhandled exception, an exception in a thread, any default
integration) is routed to the gate; an integration that cannot be is turned off. A test holds
it: an exception raised in a slice job's thread a thousand times sends no more Sentry errors
than the slice service's share.

## What never goes to Sentry

Everything an error or a line carries goes (the owner, Wed 2026-12-16), its cause text first:
the service's own account of a failure, the reason a write or a read failed, Orca's reason and
warnings, the printer's fault text, an exception's message and traceback; and ids, user and
document names, the names an Onshape group gives its printers, printer connectors and
profiles, and the last four characters of a serial number. The rule is a never list:

- **the inside of a user's documents:** part and instance names as fields, geometry, and the
  contents of uploaded parts and sliced files;
- **secrets:** access codes, pairing codes, tokens, cookies, keys, the Sentry address, and the
  one-time code a sign-in carries back from Onshape;
- **whole printer serial numbers and IP addresses.**

**At the gate, by field:** the fields that hold the never list by design are dropped by name (a
plate configuration's parts and instances, an error report's `where`, a request's body,
headers, cookies and query string, a frame's local variables, and the fields that name a
serial number or an address); every other field goes. **At the gate, in every string,** free
text included: the exact value of each secret the process holds, and of each access code,
whole serial number or address in hand on that path, is replaced, and so is anything shaped
like an IPv4 or IPv6 address. The paths that hold a whole serial number or an address are: the
printer connector's reports, the relay's sync with each printer connector, the relay's
records of paired printers, the relay's addition, change and removal of a printer, and the
relay's connection changes (listed by event in the details). The slice service holds none.

**The known limit: free text quotes part names, and it is sent.** Orca's warnings name the
object ("It seems object Bracket #1 has floating regions"), the account of a failure about a
part or two instances names them, and an exception's message may hold a name it was handed.

**Held by test.** For each sender, a test plants a part name as a field, file contents, each
kind of secret, a whole serial number and an IP address, in a field and in an exception's
message on every path above, and fails if any but the part name in free text arrives; with the
gate's replacement turned off it fails for each kind. A test with the real Sentry library holds
what it sends to a list of allowed keys.

## When Sentry fails

A send that Sentry refuses, drops or never answers changes no answer and holds no work: it is
printed and counted. The gate catches its own faults the same way and never writes while a
request waits. A hosted service with no Sentry address does not start, so a deploy lacking it
fails its check and the running version keeps serving.

## What is kept where, and who can see it

The log bucket keeps everything, private, 90 days, as today. Sentry keeps what the senders send
for its own retention (believed 30 days), never anything on the never list. Its organisation
has one member, the owner; agents read it with the token the owner made for them. The page and
the printer connector still talk to no outside service.

## Older versions together

No shape between components changes; the printer's id on the printer connector's lines comes
with [the one release of several printers](2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release).

## Fitting the free plan

| What | A month as expected | A month at every ceiling |
|---|---|---|
| Sentry errors | A handful; the measured week would have sent none | About 1,000 of the shared 5,000: 30 a day between the senders, the held errors and deploys |
| Slice jobs' lines | About 30 MB at 200 slice jobs a day, three progress lines each | About 760 MB |
| Delivery jobs', sweeps' and deploys' lines | About 45 MB at 20 prints a day | About 420 MB |
| Slow-request and summary lines | About 15 MB of summaries; slow lines not known yet | About 125 MB |
| Failures users could act on, early warnings, repeats, starts | Under 5 MB | About 120 MB |
| All Sentry log lines | About 95 MB, under 2 percent of the 5 GB | About 1.4 GB, 28 percent |

Every ceiling is for each service process, and a deploy starts one at zero, so that column is
a guide, not a bound.

## New entities and identifiers

- **PenguinSlicer's Sentry project,** named in the repository, its address never committed;
  **two records of faults sent** (state bucket, work folder), **a record of running**, **a
  lost slice job's mark**, **a fault's name** (sender, place, code) and **a run id**.

## Risks and what is not known

- **What Sentry does once the month's 5,000 are spent** has not been observed; it is believed
  no project of the organisation would then mail about a new fault. The day's shares, the
  repeating rule and the warning at each deploy keep that far away.
- **Anyone holding the project's address can spend the shared 5,000,** so only the two
  services and the deploy command hold it, and spike protection is set on the project
  (observed at the mirror; that it bounds a flood is believed).
- **Believed, and confirmed by the calibration run:** that Railway lets the library send after
  a request is answered (seen); that the slice service's work folder survives Railway
  restarting a killed process (seen); that the organisation takes a third project (seen); the
  mail on a reopened issue (not readable by a command, still believed).

## What the owner must do

Nothing, as planned. An agent creates the Sentry project with the token already in its
environment and sets each service's address at Railway. The owner hears of it only if the
organisation refuses another project, or once, if the calibration run cannot read from
Sentry's alert history whether a reopened issue mailed: then the owner says whether two mails
arrived.

## What this design needs from the others

- [Several printers](2026-12-15-several-printers-design.md): the printer's id on a delivery
  job's lines and the printer connector's reports; no printer's id or name built from its
  serial number. [Editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design.md)
  and [Onshape group profiles](2026-12-15-group-profiles-design.md): a code with its kind for
  every failure they add.
  [Other Bambu Lab models](2026-12-15-other-bambu-models-design.md): the line at a model not
  yet seen's first report.

## Differences from the code as built

- The page line of a printer type that cannot be used, which
  [the details](2026-12-15-sentry-design-details.md) call `printer_profile_none`, is built as
  `printer_type_none`, the wider profile catalog's name ("printer type" is the specs' term),
  with its row in the front server's routes; `process_fallback_shown`, from the text before
  the mockup rounds, is not built.

- Nothing reaches Sentry today. The slice service keeps no record in its work folder, records
  no time for each stage, and its watchdog keeps only Orca's peak, not each reading.
- The reader's two reports exist; no run, progress, slow-request or summary line, failure
  check, stop mark, favicon or file for crawlers does; an incident id exists only for the front
  server's unexpected failures. The architecture, the plan, the guides and the notes for
  agents describe the log bucket as the only place errors are read.
