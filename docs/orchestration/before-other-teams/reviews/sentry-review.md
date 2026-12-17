# Adversarial review: errors, the log of the running service and long work, in Sentry

Reviewed: [the spec](../../../specs/2026-12-15-sentry-design.md) ("the spec") and
[its details](../../../specs/2026-12-15-sentry-design-details.md) ("the details"), against
the code of this worktree, the contracts, [the plan's section](../../../plans/2026-12-15-before-other-groups.md#errors-logs-and-background-work-in-sentry),
[the owner's feedback](../owner-feedback.md), the two Sentry briefs and the mirror's
`backend/src/failures/sentry.py` on `origin/cph-staging`. No suite was run and nothing
outside the container was reached. Sentry's own documents were not read; where a finding
rests on what Sentry does, it says so.

Counts: 4 must fix before the owner reads it, 14 should fix, 8 notes.

What held up when checked against the code: the week's figures (103 errors, 99 from clients
not signed in, 2 and 2: `docs/error-looks.md` lines 44 to 65); the incident id
(`app.py:206`, `secrets.token_hex(6)`); the two kinds (`errors.py:24-25`); the page's
`what` and `step` being checked against fixed lists (`reports.py:48`, `:69`, `:161-162`),
so neither is free text; the report limits of 6 a page and 30 a user a minute
(`reports.py:35`, `:39`); the report of the joints holding versions, moments and yes or no
and always answering 200 (`joints.py:9-13`); the sweep every 600 s (`sweep.py:49`); the log
kept 90 days (`log_retention.py:23`); the drain of 30 s (`deploy/settings.toml:54`); the
connector id being random (`pairing.py:43`), not made from a serial number; every event
name of the details' table existing in the code; every figure of "Fitting the free plan"
recomputed from the details' line sizes and ceilings (60 MB, 167 MB, 46 MB, 93 MB, 307 MB,
6 percent).

## Must fix before the owner reads it

### M1. A broken sign-in sends nothing to Sentry, at any level

- Spec lines 77 and 107 to 112; details lines 69 and 83.
- The rule is "a request from a client that is not signed in never makes a Sentry error,
  whatever its code", and a failure a user can act on is a Sentry log line only "for a
  signed-in user". Every failure of the sign-in trip happens before there is an identity:
  `front.sign_in_failed`, `front.onshape_unreachable` (both `USER`, `errors.py:54-76`) and
  `front.sign_in_unavailable` (`SERVICE`, `errors.py:66-71`), written with no `user_key`
  (`signing_in.py:269`). The details' table also sends the sign-in lines and `onshape_token`
  nowhere (line 83), and has no row for `reduced_form` (`hosting.py:121`), the line a hosted
  front server writes when it runs without signing in.
- So an expired Onshape secret, Onshape refusing every token exchange, or a hosted front
  server in its reduced form stops every user of every group at the first screen, and Sentry
  holds no error and no log line. The first thing a new group does is sign in. This is the
  fault the design exists to tell the owner of.
- Fix: sort the sign-in trip's lines by what they are, not by whether an identity exists.
  A failure of the service on the trip is a Sentry error. Failures of the trip that Onshape
  or PenguinSlicer caused (not a user's refusal, not the limit on failed sign-ins) are
  counted, and a run of them with no sign-in finished between is one Sentry error under the
  standing rule. A hosted front server in its reduced form is a Sentry error at start. Keep
  the bar for everything else a client that is not signed in sends. Add the three to the
  details' table and to the spec's table "Where each stream goes".

### M2. The standing rule contradicts the promise of a mail when a fault comes back, and the limits beside it do not say which wins

- Spec lines 114 to 117 against lines 183 to 184; details lines 152 to 163.
- The spec promises a mail "when an issue is first seen, comes back after it was resolved,
  or reappears". The standing rule sends one Sentry error the first time and then only
  Sentry log lines "while it keeps happening", with the fault "remembered for seven days
  after it was last seen". Sentry mails on events, and after the first no event is sent.
  Two cases follow that the owner would not expect: a fault fixed and shipped that comes
  back within seven days sends no error and no mail; a fault the owner resolves in Sentry
  while it still stands sends no error and no mail for as long as it stands. The mirror has
  the same property (brief section 2), but this spec states the opposite to its reader.
- The same memory makes four limits unreachable or undefined. Every fault has a fingerprint
  (details line 145) and the standing rule allows one error for a fingerprint in seven
  days, so "10 errors for one unexpected failure at one place in one day", "5 errors a day
  for one printer connector" (fingerprint by event and code) and the browser's one a day
  for each kind can each be met only if the standing rule does not apply to them. The
  details never say. In the mirror the route limit exists because route errors are outside
  the failure record; here everything is inside one record.
- Fix: say in the spec, in plain words, what the owner hears when a fault returns, and
  choose: (a) keep seven days and say that a returning fault is heard at the regular look,
  not by mail; or (b) forget a fault when a deploy's release differs and the fault has been
  quiet since that deploy began, so a fix that did not hold mails once. Either way state
  for each row of the limits table whether it is counted before or after the standing rule,
  and remove a limit the standing rule already makes unreachable. Recompute "a month at
  every ceiling" from what remains.

### M3. Free text reaches Sentry by three paths the design itself adds, and the planted-value test as written cannot pass beside them

The spec says (lines 226 to 232) that a payload is built from named fields, "free text never
travels", and a test "plants a made-up part name and serial number in every field it reads
and fails if either appears anywhere in what would be sent". The details say each value is
"a code, an id, a route template, a version, a user's name, a group id or a figure's unit"
(lines 307 to 309). Three places break this:

- **A slice job's start line carries profile names** (`printer`, `filament`, `process`,
  details line 186; spec line 135). A group's filament profile and process profile are
  identified by a name a user types, up to 40 characters
  ([group profiles](../../../specs/2026-12-15-group-profiles-design.md), lines 230 to 236),
  and that spec says "Profile and setting names may go to Sentry" (line 217). A user can
  name a profile after a part. The planted-value test plants in every text field, so it
  fails on `process`, or the test quietly leaves these fields out and the claim is false.
- **The deploy command sends a failed step's last 50 lines of output**, "every secret of
  the environment replaced" (details line 203). That is free text passed on whole. The walk
  and the deploy check print what they met. The planted-value test for the deploy command
  (details line 326: "a failing step whose output holds both") asserts both values are
  absent, which cannot hold while the 50 lines are sent.
- **The printer connector's `frames`** (details lines 365 to 370) are checked for shape
  only: `file` any text of 200 characters, `function` any text of 100, and the exception's
  type any text. They come from a program on a user's computer and go into the title
  ("Printer connector failed: `<type>` in `<function>`", details line 136) that Sentry
  mails. The test (details line 323) plants the part name in a frame's file path and
  expects it gone, but nothing in the design removes it.

Fix: (1) Decide the profile names in the open: either the start line carries whether each
profile is PenguinSlicer's own or a group's and, for an own profile, its id, with a group's
name left out; or the spec's withheld list says that profile names typed by users are sent,
and the test's exception is written down. The two specs must say the same. (2) The deploy
command sends the step's name, its exit status, its time and the incident's place in the
deploy's own printed log, not the lines; an agent reads the lines where the deploy ran.
(3) See S11: the new `frames` field is not needed; whichever field carries the frames, the
relay keeps a frame only when its module and function match the form of a Python name inside
`penguin_delivery_connector` and its line is a whole number, and the exception's type only
when it matches the form of a class name; the test plants in each.

Also add to the test with the real library (details lines 328 to 330): assert the whole
envelope against a list of the keys allowed in it, not only the absence of the planted
values. What the library adds by itself (the request, the machine's name, the command line,
the list of installed packages, breadcrumbs of outgoing calls with their addresses) is kept
out today by turning the integrations off; a test that looks only for two planted strings
would not notice an integration switched on later whose data holds neither string but holds
an address or a query string. The real-process test (details lines 339 to 344) should make
its request with planted values in the query string, a header, a cookie and the body.

### M4. One Sentry project and no sending from the page depart from the plan the owner reviewed, and the spec does not say so

- Spec lines 12 to 14, 41 to 44, 313 to 315 ("Choices for the owner: None").
- The plan the owner finished reviewing says, under the patterns to take over: "One Sentry
  project for the server side, the deploy commands and the GitHub workflows, and one for the
  pages" (`docs/plans/2026-12-15-before-other-groups.md` lines 295 to 296). The spec has one
  project and a page that never sends. The choice is defensible: the page's rule today is
  `connect-src 'self'` (`pages.py:36`), a second project exists on the mirror only because
  its pages send for themselves, and PenguinSlicer has no GitHub workflow. But the body
  states it as settled and the owner is given no sign that it differs from what was read.
- What the choice costs is also missing, and the owner would feel it: a failure the page
  cannot report through the front server never reaches Sentry. That is a page whose script
  fails to load or fails before sign-in, a page that cannot reach the front server at all,
  and any failure in a browser while the front server is down. The same holds one level
  down for the slice service: its lines are held in its memory until the front server
  gathers them, so the exception line of a slice service process that dies is lost with it
  and Sentry sees only a slice job marked lost.
- Fix: this is a small choice of the owner's and belongs in "Choices for the owner" with its
  backing: what the plan said, what the mirror does and why, the two options (the front
  server alone; the page also sending for itself to a second project, which needs the page's
  rule opened to Sentry's address and a browser library), what each lets through and loses,
  the recommendation (the front server alone) and what is not known. If the orchestrator
  judges it too small for a choice, the spec still states the departure and the losses in
  one paragraph, and "Differences" lists the plan's sentence as one to change.

## Should fix

### S1. Retiring the report of errors leaves 96 percent of the log's error lines with no reader, and removes the fallback for the days Sentry is blind

- Spec lines 91 to 94; details lines 101 to 104.
- The plan left this line for the design to draw (plan lines 336 to 337), and the owner's
  reason for Sentry is to stop keeping an error system, so retiring is the writer's to
  propose. But the spec gives the gain and none of the cost. Under this design 99 of the
  week's 103 error lines go only to the log bucket, and with the report retired nothing
  groups or counts them; `--event error` prints raw lines. The same report is the only
  grouped reading of errors when Sentry refuses (the month's 5,000 spent, which this spec
  believes means no new errors are taken), when the day's 30 are held back as log lines,
  and for anything older than Sentry's retention (believed 30 days against the bucket's 90).
- The report of slices near a limit prints each slice with its group, job and reason
  (`log_reading.py:431-438`). Its replacement is a note "sent once while it stands and
  remembered 7 quiet days" (details lines 240 to 241), which says that some slice came near
  a limit this week, not which or how many. The finish lines carry the figures, but `runs`
  prints only outcomes and the slowest (details line 270).
- Fix: say what is lost in the spec. Give `runs` a line for slice jobs past 80 percent of a
  limit, read from finish lines. For the errors of clients not signed in, either keep a
  count by code on the sweep's finish line or say that nobody reads them and why that is
  acceptable. State what an agent reads when Sentry holds nothing for a span.

### S2. A front server that crashed and came back tells nobody, though the design has what it needs to say so

- Spec lines 88 and 215 to 216; details lines 79 and 75.
- The spec is honest that a front server that is down sends nothing, and the owner decided
  against a monitor. But a start is only a Sentry log line. A front server killed for
  memory or crashed and restarted by Railway (`restart_policy = "ON_FAILURE"`,
  `restart_retries = 10`, `deploy/settings.toml:17-18`) shows as a start line with no stop
  line before it, which nothing reads until the next look. The sent-faults record is in the
  state bucket and survives a restart.
- Fix: keep the last moment the front server was known running in the record it already
  writes each minute. At start, a previous process that left no stop, or a gap longer than a
  deploy explains, is one Sentry error: "Front server restarted without a stop: not seen
  from 14:02 to 14:31 (front server)". The owner then hears of an outage when the service
  returns, at no cost in monitors. Say in the spec that the free plan's one uptime monitor
  is already the mirror's, which is the fact behind the decision.

### S3. The address Sentry is sent to is public, so the limits in PenguinSlicer's code do not bound the shared 5,000, and the spec does not say so

- Spec lines 45 to 47 ("Limits in PenguinSlicer's own code keep it well inside the shared
  5,000"), 276 to 278; details lines 20 and 445.
- The repository is public and the DSN is committed in it. Anyone can send errors to it
  from anywhere, past every limit of the design, and each new title mails the owner. The
  details accept this in one row of a table ("Sentry's spike protection, already set for the
  organisation, is the only bound") and the spec is silent. On the mirror a public DSN is
  forced, because its pages send from browsers; here no browser sends, so it is a choice.
- The bound is also unmarked and may be wrong: the mirror's setup sets spike protection as
  part of making each project (brief section 6), which reads as a setting of a project, and
  PenguinSlicer's setup "reads at most, never writes" it (details lines 258 to 260).
- Fix: add it to "Risks and what is not known" in the spec. Mark the spike protection claim
  believed, say what it rests on, and have the setup command set it on PenguinSlicer's own
  project if it is a project's setting. Say why the DSN is not held as a Railway variable
  and an agent's environment value instead (one fewer thing for the owner to make is a fair
  reason; say it).

### S4. The ceiling on progress lines is four fifths spent at the spec's own expected load

- Spec lines 137 to 140 and 266; details lines 206 to 208 and 387.
- The details expect 20 prints a day at about 60 progress lines each: 1,200 lines against
  `RUN_PROGRESS_LINES_PER_DAY` = 1,500. The mirror sized 1,500 for one run open all day.
  Here every delivery job open sends its own lines, slice jobs longer than a minute add
  theirs, and the work this design belongs to adds several printers for a group and more
  groups. A sixth more prints than expected and the last prints of each UTC day lose their
  progress, which is the evidence for a killed job.
- Fix: size the ceiling from the code's own limits (delivery jobs that can be open at once
  times 144 a day while printing, plus the transfer minutes), or count the ceiling for each
  job, not for the day. Recompute the "every ceiling" column.

### S5. Slow requests are recorded without the count of all requests, so the command's figures mislead and the thresholds cannot be judged

- Spec lines 153 to 170; details lines 212 to 231 and 271.
- The mirror sends, beside each slow-request line, a summary every five minutes for each
  family of routes with a histogram of every request, so a median and a 90th percentile come
  from Sentry alone; it also has a line for a stalled server and a note when the 90th
  percentile is high (conventions brief, section 1). The spec takes the slow line only and
  does not say it left the rest. Then `slow` prints "count, median, 90th percentile, max"
  for each route (details line 271), which are figures of the slow requests alone: a median
  of requests that were all over the threshold. And "the regular look reads how many lines
  arrive and the figures move" (spec line 168) has no denominator: 40 slow lines mean one
  thing in 400 requests and another in 400,000. The front server logs no request's time
  today, so the log bucket cannot supply it either.
- A request from a client that is not signed in sends no slow line, so a slow sign-in trip
  and a slow first load of the page are never recorded; only the call to Onshape inside
  them is.
- Fix: either take the mirror's summary line (one for each kind of request of the
  thresholds table, every five minutes, with the fixed histogram) and say what it costs in
  bytes, or keep it out and say so, rename the command's figures to what they are and state
  how a threshold is to be judged without the count. The owner asked for the mirror's
  conventions to be taken over (feedback section 4), so leaving a part out is a statement
  the spec owes.

### S6. A fault that stands through a whole span is invisible to the regular look's first reading

- Spec lines 203 to 206; details lines 268 and 277 to 283.
- The look reads "the issues first seen or back in its span". A fault that began before the
  span and still stands has no event in the span, only repeat lines at up to one a minute.
  `sentry-recent` lists issues "seen in the span, with counts", and every count is 1 by the
  standing rule. Nothing the look reads is named as the list of faults standing now.
- Fix: one command prints the faults standing now with when each began and how often it
  repeated in the span, from the sent-faults record or the repeat lines, and the look reads
  it first.

### S7. A signed-in browser's request for a path that does not exist is a failure of the service, and all such requests are one fault

- Spec lines 101 to 104; details lines 66 and 143 to 146.
- `front.no_such_request` and `front.bad_request` are of kind `SERVICE` (`errors.py:28-35`),
  so from a signed-in user each is a Sentry error. A browser asks for a favicon with its
  cookie. The ledger's first entry says a favicon and a `robots.txt` were "left until the
  errors move to Sentry" (`docs/error-looks.md` lines 51 to 54); this spec does not take
  them up. A request with no route has no route template, and its path may not be sent, so
  the fingerprint `[part, kind, subject]` is the same for every such request: the favicon's
  standing fault then hides, for as long as it stands, the first request of a page for a
  route a deploy removed, which is a real fault.
- Fix: serve the two files as part of this work, as the ledger planned. Say what `subject`
  is for a request with no route. Consider the method and the first segment of the path
  when it is one of the front server's own fixed prefixes, never the rest.

### S8. The table of which line goes where is not complete, and nothing holds it complete

- Details lines 64 to 94.
- The front server writes at least these events that no row names: `reduced_form`,
  `slice_record_unwritten`, `sliced_file_expire_failed`, `abandoned_writes_failed`,
  `newest_record_unread`, `newest_record_unrefreshed`, `slice_log_cursor_unreadable`,
  `slice_log_lines_unreadable`, `plate_needs_unreadable`, `plate_needs_unread`,
  `slices_entry_unreadable`, `stop_requests_cut`, `stop_storing_cut`, `stop_background_cut`,
  `answer_after_stop`, `panel_lines_dropped`, `previous_key_connectors_unlisted`,
  `connector_py_refused`. Several are failures of background work, which the spec says are
  Sentry errors. With no rule for an event that has no row, each is silently sent nowhere,
  and so is every event added later.
- Fix: the table lists every event, and a test fails when the code writes an event with no
  row (the mirror's rule for a new kind, brief section 2). State the default for the test's
  message: an event is given a row, never a fallback.

### S9. The field lists are described by what they leave out, not given

- Details lines 305 to 312.
- "One row per kind of Sentry payload, each a tuple of allowed attribute names" is the
  mechanism the whole withholding rests on, and the details give no tuple, only 22 names no
  row holds. A builder must invent the lists, and a reviewer cannot say what travels. The
  `connector` line matters most: the connector's warnings carry `detail`, `address`,
  `other_serial_end`, `printer_address`, `from` and `to` (the fixture `events.json`), and
  only an allowed list written down shows which of an event's fields go.
- Fix: write each kind's list of names in the details, with the type of each value. For the
  `connector` line, give the names allowed for each event.

### S10. Three statements about the path a line takes do not match the code

- Details lines 59 to 62 and 120 to 125.
- "`Log.write_as` stays the one door": the slice service's lines enter through `Log.gather`
  (`log.py:168-170`), never `write_as`. A router placed only in `write_as` sees no slice
  line.
- "The front server makes [the frames] from the exception object", but the router is handed
  the line after it is written, and today's lines carry the exception as text only
  (`trace` in `app.py:207-210` and `server.py:355`, `why=str(exc)` in `sweep.py:106`).
- "The log bucket's line gains `incident` when a Sentry error is made from it": the line is
  serialised and printed inside `write_as` before anything could decide that, and a
  gathered slice line was already printed by the slice service without it.
- Fix: name both doors. Say that each writer of a failure line puts `frames` and the
  exception's type on the line, as the slice service is asked to. Say that the incident id
  is made before the line is written, for every line that could become a Sentry error
  whether or not a limit then holds it back, and that a gathered line gets it in the front
  server's kept form only.

### S11. The connector already sends its frames; the new field, the contract change and the statement about a connector of before are not needed

- Spec lines 257 to 259; details lines 91 to 92, 125 and 365 to 371.
- The spec says "a connector of before sends its faults without the location of their
  code". Today's `error` event carries `kind` (the exception's class), `where` (the
  innermost frame inside the connector, `module:function:line`) and `trace` (the frames
  inside the connector and the printer library in the same form, "no values")
  (`delivery/README-details.md` line 4453; the fixture `events.json`). The relay can build
  Sentry's frames from those two fields.
- Fix: drop `frames` from the telemetry, the change to the connector and the change to the
  contract; the relay reads `where` and `trace` by their form and drops what does not match
  it (M3). The spec's section on the printer connector then says the connector does not
  change for this work. If the builder finds a reason the existing fields do not serve, the
  details say what it is.

### S12. "Sentry failing never fails the work" covers Sentry's faults, not the sender's own

- Spec lines 234 to 243; details lines 168 to 174 and 332 to 347.
- The tests named hold a Sentry that refuses, drops or hangs. Three other ways the new code
  can hold or fail work are not covered. The router runs inside every write of a line, on
  the thread of the request; a fault in building a payload must change no answer (the mirror
  tests "a line that cannot be built leaves the run unchanged"). The sent-faults record is
  written to the state bucket "after each new fault"; if that write runs on the request's
  thread, a slow or failing bucket, which is often the fault being reported, holds the
  failed request longer. And a state bucket that cannot be written means the day's count and
  the faults sent are lost at each restart: with Railway restarting a failing container up
  to 10 times, "losing it costs at most one error more for each standing fault" (spec lines
  283 to 284) is true for each restart, not once.
- Fix: say that the router catches its own faults, prints and counts them, with a test;
  that the record is written by background work, never by a request; and what bounds errors
  across restarts when the record cannot be written (for example, a front server that could
  not read the record at start sends at most a small fixed number of errors until it can).

### S13. Statements about Sentry's own behaviour that are neither marked seen nor believed

The details' table (lines 424 to 434) marks nine. These are load-bearing and unmarked:

| Statement | Where | What it should say |
|---|---|---|
| The free plan gives 5,000 errors and 5 GB of log lines a month, counted in bytes | Spec lines 14 to 16 | The 5,000 is seen at the mirror (`sentry-usage`); the 5 GB and that it is counted by bytes as sent: source, seen or believed |
| The free plan has no limit for one sender | Spec line 119 | Believed, from the mirror's design |
| Sentry mails on first seen, on a resolved issue seen again and on one that reappears | Spec lines 183 to 184 | Seen at the mirror for first seen; the other two believed unless the mirror's record shows them |
| The free plan cannot change the mail | Spec line 185 | The mirror's `DEPLOY.md` states it; seen or believed there |
| A Sentry log line never mails | Spec line 16 | Believed |
| The library started bare adds no field by itself to an error or a log line | Details lines 40 to 45 | Seen for the mirror's settings at its version; here two settings differ (`attach_stacktrace`, `environment`) and the user is set; the test with the real library is what shows it |
| Spike protection is set for the organisation and bounds a flood | Details line 445 | Believed; may be a project's setting (S3) |
| The billing month starts on the 14th | Details line 267 | Seen at the mirror |
| A third project's use is shown for each project by the usage reading | Details line 267 | Believed |
| Sentry scrubs the sender's address when the project is set to | Details line 251 | Seen at the mirror as a setting accepted; that it takes effect, believed |

The spec's "believed, not read" for what happens at 5,000 and for retention can be turned
into "read" cheaply: Sentry's documents on quotas and retention are public. Reading them is
not seeing them, but it is better than the mirror's guess, and the calibration run should
list what it cannot show (it cannot spend 5,000 errors).

### S14. The spec is 342 lines against 200 to 300, and one word names three things

- Length. To reach the range: cut the table "Where each stream goes" (lines 73 to 89) to
  the six rows where a reader would guess wrong (clients not signed in, sign-ins, the page's
  reports, the printer's messages, a connector that is not paired, the minute line) and
  leave the rest to the details' table, which already holds every row; replace the slow
  requests table (lines 156 to 165) with two sentences and three example figures; merge
  "What is kept where" (lines 245 to 250) and "Security rules touched" (lines 286 to 290),
  which say the same thing twice; cut the title examples to three. That is about 45 lines.
- The terms block (lines 12 to 23) defines eleven terms in one paragraph before the reader
  knows why any matters. Define each at first use, and keep the block for the four the
  whole document leans on (Sentry error, Sentry log line, log bucket, standing failure).
- "Note" is the early warning (line 20), then "the page's drawing summaries and notes"
  (line 81), "two notes of the page's" (line 111) and "Whole, notes included" for the
  connector's telemetry (line 85), where it means the connector's `note` event. Three
  things, one name. Rename the early warning (the section is already titled "Early
  warnings"; use "early warning" throughout) and call the others what the contracts call
  them.
- "Kind" is the kind of a failure (the service's or a user's), the kind of request, the
  kind of long work, the kind of page failure and, in the details, the tag `kind` that holds
  a code or an event and the `kind` of an early warning. In the spec keep "kind" for the
  error report's two kinds and use another word for the rest.
- Line 15: "A Sentry error is an event Sentry counts"; "event" is not defined and is also
  the details' word for a log line's name.

## Notes

- **N1.** Spec lines 332 to 333 say the regular look reads both retired reports today. It
  reads the report of errors and the report of slicing; the report of slices near a limit is
  not named in `.claude/commands/error-look.md`.
- **N2.** Details line 22 gives `PENGUIN_RELEASE` as "already the front server's version
  (`version.py`)". `version.py` reads `PENGUIN_VERSION`, a date and seven characters of the
  commit; `PENGUIN_RELEASE` is the Dockerfile's. Say which value becomes Sentry's release;
  the mirror uses all 40 characters.
- **N3.** A printer switched off overnight makes the connector report
  `printer_connect_failed` at warning at each try. Under details line 92 that is up to the
  200 lines a day for each connector, every day, for an ordinary state. Consider sending a
  connector's warning once while it stands, as an early warning is.
- **N4.** Every ceiling but the day's 30 errors is "per process". The project deploys
  continuously, and each deploy starts a process with its counts at zero, so "a month at
  every ceiling" is a floor, not a ceiling. The deploy command's errors and the test errors
  of `sentry-test` are outside the 30, and the error that says the limit was reached makes
  31. None of it moves the answer (about 1,000 of 5,000); say so in one sentence.
- **N5.** The failure check (details lines 287 to 296) needs two cases stated: a process
  just started has no last finish, so lateness counts from its start; and when no front
  server holds the background work (both stood down), nothing runs the check.
- **N6.** The spec's title example "Page failed: wizard.layout_failed on the Layout step"
  (line 191) does not follow the details' form `Page failed: <what> on the <step> step`,
  whose values would be `layout_failed` and `layout` (`reports.py:48`, `:69`).
- **N7.** The page's daily mark in the browser's storage (details line 161) stops nothing
  the standing rule and the front server's report limits do not already stop: a page
  failure's fingerprint is its `what` and `step`, the same for every browser. It adds a
  stored key and a path through blocked storage. Recommend removing it (lens 9).
- **N8.** A hosted front server without the DSN does not start (details lines 30 to 34).
  That follows the mirror and the rule on failing closed, and Railway keeps the old
  deployment when the new one fails its check, but it is a new required setting whose
  absence stops a deploy; the spec's "What the owner must do: Nothing" should name it as a
  cost carried by the deploy command. The user's sentence "Tell the PenguinSlicer team"
  (spec line 69) holds the word "team"; it is today's contract text and not this spec's to
  change.

## The eight things asked for

1. **Part names and serial numbers reaching Sentry.** An exception's message: withheld by
   construction (frames and type only), caught by the test. A stack's variables: not
   collected, caught by the test with the real library. A request's address and query
   string: dropped; the route is the template; not caught by the planted test unless the
   real-process test plants them (M3). A breadcrumb or other field the library adds:
   prevented by the bare start, caught only if the envelope's keys are asserted (M3). A log
   line's free text: three paths open (M3), and the allowed fields are not written (S9).
2. **Arithmetic.** The details' figures recompute. The gaps are the public DSN (S3), the
   progress ceiling (S4), limits that overlap the standing rule (M2) and ceilings for each
   process (N4).
3. **Clients not signed in.** The bar is right for probes and wrong for the sign-in trip
   (M1). Slow lines share the gap (S5). A signed-in browser's missing path is the opposite
   problem (S7).
4. **Sentry failing.** Refused, dropped and hung are designed and tested. The sender's own
   faults, the record's write and restarts are not (S12).
5. **The writer's three choices.** One project and the front server as the only sender
   differ from the reviewed plan and belong before the owner (M4). Retiring the two reports
   was the writer's to propose, with its costs stated (S1).
6. **Slow requests and progress against the mirror.** Progress follows the mirror; its
   ceiling does not fit (S4). Slow requests take one of the mirror's four parts and do not
   say so (S5).
7. **The service down.** Stated honestly. A restart after a crash could tell the owner at
   no cost (S2).
8. **Sentry's behaviour, seen or believed.** Nine marked, ten not (S13).

## Dispositions: the nine standing lenses

- **Lens 1, identity and entities: findings.** The spec has its section (lines 274 to 284).
  The fault's fingerprint is a new id form and is in the details only as "derived"; it is
  the key of the sent-faults record and of Sentry's grouping, so it is durable in effect
  and a rename of a route, a function or a file makes a new fault (one more mail, harmless,
  but say it). `subject` for a request with no route is undefined (S7). The profile's name
  as an identifier that travels is M3.
- **Lens 2, single source of knowledge: findings.** The connector's frames would exist in
  `trace` and in `frames` (S11). A page code's kind in `reports.py` and in the contract is a
  true mirror with its guard named (details lines 96 to 99): pass for that one. The event
  table against the code has no guard (S8).
- **Lens 3, state and caching: findings.** The sent-faults record's category is stated
  (tolerant, gates nothing a user sees) and its writer is serialised by the ETag: pass on
  those. Its write path and its loss across restarts are S12.
- **Lens 4, config, secrets, environment: pass with one finding.** Checked: each setting has
  one home; the token is read only by the deploy commands and never printed; a missing DSN
  fails closed (N8). The finding is the DSN as a public value (S3).
- **Lens 5, layering and placement: pass.** Checked: one module imports the library, with a
  guard; the slice service gains no dependency; no route moves across the sign-in line
  (the `sentry-test` route is reached only with the test identity's cookie, as the walk's);
  the setup command changes only PenguinSlicer's own names and attempts, then reads the
  answer. The one prerequisite on an outside system is that the organisation takes a third
  project, marked believed with what follows.
- **Lens 6, succession: findings.** The two retired reports are deleted with their tests
  and the sweep of documents is listed (details lines 476 to 486): pass on the mechanics.
  What the retired reports did that nothing now does is S1. The favicon and `robots.txt`
  the ledger deferred to this work are S7. The plan's sentence on two projects is not in the
  list of things to change (M4).
- **Lens 7, vocabulary: findings.** "Note" and "kind" (S14).
- **Lens 8, security invariants: findings.** The spec names the rule it touches (what
  reaches a log). No careless serialisation: broken by the deploy command's 50 lines (M3).
  No error passthrough: holds for messages, broken for the connector's frame text (M3).
  Coverage of the new outbound channel: the planted test, with the gaps in M3 and S9. No
  secret committed: the DSN is public by choice (S3). Hostile input: the connector's frames
  (M3); the page's `what` and `step` are checked against lists, pass.
- **Lens 9, proportionality: findings.** Theatre or redundant: the browser's daily mark
  (N7); the limits the standing rule makes unreachable (M2); the connector's `frames` field
  (S11). Real but not worth more: a hostile signed-in user's page can send at most one error
  for each `what` and `step` in seven days, which the standing rule already bounds; no
  further mechanism is needed. Costs to name to the owner: the required DSN (N8), the
  sent-faults record as new state, the calibration run as a step an agent runs once. No
  mechanism defends against the owner or a user of the same group.

## Dispositions: the four document lenses, for the spec

- **Lens 1, the set agrees with itself: findings.** Spec line 257 to 259 against the
  connector's contract (S11); spec line 191 against the details' title form (N6); spec lines
  183 to 184 against lines 114 to 117 (M2); spec lines 226 to 232 against details lines 186
  and 203 and the group profiles spec line 217 (M3); the spec against the plan on the
  number of projects (M4). Figures agree between the two files.
- **Lens 2, nothing assumed: findings.** "Event" (line 15), "the failure's kind" used
  before the section that explains kinds (line 80), "the report of the joints" and "walk"
  (lines 144, 213) are not given to a reader who has only this page; one clause each.
- **Lens 3, the facts that matter, in prose: findings.** The slow requests table and the
  full streams table are lists a reader need not hold to approve (S14). Conclusions with no
  fact behind them: "keep it well inside the shared 5,000" (S3) and "Under 30" errors in an
  expected month (the only measured week sent none; say that the figure is a guess).
- **Lens 4, each thing explained once: findings.** What Sentry holds and who sees it is in
  "What is kept where" and again in "Security rules touched" (S14). The four specs it needs
  things from are linked, not restated: pass on that.

## The details file

An agent could not yet build from it: the field lists (S9), the full event table (S8), the
path of a line (S10), which limit wins (M2) and the profile fields (M3) are open. Tests are
named at the lowest level and none waits on real time or reaches outside the container;
the one real-process test says what only it can show. Missing tests: the router's own fault
(S12), an event with no row (S8), the envelope's allowed keys (M3), a sign-in that fails
for everyone (M1).
