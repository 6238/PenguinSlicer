# The wizard and the front server

Every request the wizard's page makes of the front server, and every answer the front server
gives. The wizard and the front server are built separately against this file and meet.

The **wizard** is the code in the browser ([its guide](../wizard/README.md)). The **front
server** is everything behind PenguinSlicer's one address ([its guide](../front/README.md)):
it serves the wizard's page files, signs users in with Onshape, passes parts and plate
configurations to the slice service, keeps sliced files and configurations, and from phase 5
runs the relay of [printer delivery](../delivery/README.md). A **page** is the wizard as
loaded in one browser tab or in Onshape's panel. The page talks to the front server only, at
its own address, and never makes a request to another site.

The phases are those of [the plan](../docs/plans/penguin-slicer-plan.md): **phase 2**, one
machine, the development identity, no Onshape and no printer; **phase 3**, hosted, with
Onshape sign-in; **phase 4**, inside Onshape's panel; **phase 5**, the printer. Each request
below says which phase builds it, or **stage 1**, stage 1 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
whose requests are in
[The configuration format 2, its history and the catalog](#the-configuration-format-2-its-history-and-the-catalog),
or **stage 2**, stage 2 of that plan, whose requests are in
[Several printers and other Bambu Lab models](#several-printers-and-other-bambu-lab-models),
or **connector version**, [the printer connector as one executable](#the-printer-connector-as-one-executable).
Everything here describes the code as built. What is marked phase 4 is built
with phase 4, in the pull request that brings
[the Onshape integration and the front server](onshape-front-server.md).

This file refers to the data contracts by file and does not restate them:
[the configuration](configuration.md), [the part set](part-set.md),
[the plate configuration](plate-configuration.md), [the table of settings](settings-table.md),
[the error report](error-report.md), [the progress report](progress-report.md) and
[the sliced file](sliced-file.md).

**Read after:** [the architecture](../docs/architecture.md#terms), whose terms it uses.

## Contents

- [The requests at a glance](#the-requests-at-a-glance)
- [Rules for every request](#rules-for-every-request)
- [The page files and the version](#the-page-files-and-the-version)
- [Signing in and signing out](#signing-in-and-signing-out)
- [Who the user is](#who-the-user-is)
- [The configuration](#the-configuration)
- [The table of settings](#the-table-of-settings)
- [Parts](#parts)
- [Slice jobs](#slice-jobs)
- [The sliced file](#the-sliced-file)
- [The page's reports about itself](#the-pages-reports-about-itself)
- [The printer, from phase 5](#the-printer-from-phase-5)
- [The printer connector as one executable](#the-printer-connector-as-one-executable)
- [The front server's error reports](#the-front-servers-error-reports)
- [Left open by the guides](#left-open-by-the-guides)
- [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)
- [The last print's ending and the printer's state](#the-last-prints-ending-and-the-printers-state)
- [The configuration format 2, its history and the catalog](#the-configuration-format-2-its-history-and-the-catalog)
- [Several printers and other Bambu Lab models](#several-printers-and-other-bambu-lab-models)
- [The user documentation](#the-user-documentation)
- [Prusa printers](#prusa-printers)
- [Choosing a printer](#choosing-a-printer)
- [Claude connections](#claude-connections)

## The requests at a glance

Every path is on the front server's own address: hosted,
`https://penguinslicer.popcornpenguins.com`; on one machine, the local address the front
server is started on. Paths under `/api/` answer JSON; the others answer pages or files.

| Method | Path | For | Phase |
|---|---|---|---|
| `GET` | `/app` | The wizard's page, or the start of a sign-in | 2 |
| `GET` | `/app/` | To `/app` | 2 |
| `GET` | `/` | The landing page; with `in=onshape`, the wizard's page in Onshape's panel | documentation |
| `GET` | `/assets/<file>` | One file of the wizard's code, styles or fonts | 2 |
| `GET` | `/signin` | Start the trip to Onshape and back | 2 (development identity), 3 |
| `GET` | `/signin/callback` | Onshape's return from the trip | 3 |
| `POST` | `/api/signout` | End the sign-in, outside Onshape | 3 |
| `GET` | `/signed-out` | The plain page after signing out | 3 |
| `GET` | `/api/me` | The signed-in user, their groups, their configurations and the printer they last sent to | 2 |
| `GET` | `/api/configurations` | Every configuration of the user, each with its printer types for download ([Choosing a printer](#choosing-a-printer)) | choosing a printer |
| `GET` | `/api/claude` | The address for Claude, whether a connection code is good, and the user's Claude connections ([Claude connections](#claude-connections)) | Claude |
| `POST` | `/api/claude/code` | A new connection code | Claude |
| `DELETE` | `/api/claude/connections/<id>` | End a Claude connection | Claude |
| `GET` | `/api/configuration` | The current group's configuration; with `?shape=new` (stage 1), the merged configuration and its differences | 2 |
| `PUT` | `/api/configuration` | Save the current group's configuration: from stage 1, its differences in format 2 | 2 |
| `GET` | `/api/configuration/history` | The history's entries, newest first | stage 1 |
| `GET` | `/api/configuration/history/<entry>` | One save's differences, for Put back | stage 1 |
| `GET` | `/api/configuration/history/<entry>/file` | The configuration file of an entry, for Download | stage 1 |
| `POST` | `/api/configuration/file-preview` | What a file chosen for Put back from a file holds | stage 1 |
| `POST` | `/api/profiles/check` | The slice service's check of one profile with the plate's changes | stage 1 |
| `GET` | `/api/settings-table` | The table of settings, with the profile catalog's names; with `?format=2` (stage 1), format 2 | 2 |
| `GET` | `/api/filament-values` | One catalog filament's values, passed through from the slice service | stage 1 |
| `POST` | `/api/catalog/entries` | The catalog's entries for a configuration, passed through | stage 1 |
| `GET` | `/api/catalog/offered` | The offered catalog filaments, passed through | stage 1 |
| `POST` | `/api/parts` | Upload one part to be checked and kept | 2 |
| `POST` | `/api/slices` | Submit a plate configuration | 2 |
| `GET` | `/api/slices/<slice>` | What became of a slice job; also the fallback for its progress | 2 |
| `GET` | `/api/slices/<slice>/events` | The slice job's progress stream | 2 |
| `GET` | `/api/slices/<slice>/summary` | The sliced file's details: its summary and its expiry | 2 |
| `GET` | `/api/slices/<slice>/file` | The sliced file itself | 2 |
| `POST` | `/api/reports/failure` | A failure that happened only in the browser | 2 |
| `POST` | `/api/reports/drawing` | A summary of one use of a 3D view | 2 |
| `GET` | `/api/printer` | The current group's printer: its state and its last print; with `?slice=<id>`, also the relay's verdict on that sliced plate. From stage 2, kept for pages of before: the first supported printer | 5 |
| `POST` | `/api/printer/pairing` | Pair the printer by its pairing code; from stage 2, answered `404` `front.no_such_request` | 5 |
| `DELETE` | `/api/printer/pairing` | Unpair the printer; from stage 2, answered `404` `front.no_such_request` | 5 |
| `GET` | `/api/printers` | The current group's printers, printer connectors, additions and removals; with `?slice=<id>`, the relay's verdict for each printer | stage 2 |
| `POST` | `/api/printer/connectors` | Pair a printer connector by its code and name it | stage 2 |
| `PATCH` | `/api/printer/connectors/<id>` | Rename a printer connector | stage 2 |
| `DELETE` | `/api/printer/connectors/<id>` | Remove a printer connector and its printers | stage 2 |
| `POST` | `/api/printer/printers` | Add a printer to a printer connector | stage 2 |
| `PATCH` | `/api/printer/printers/<id>` | A printer's name and list of nozzles | stage 2 |
| `DELETE` | `/api/printer/printers/<id>` | Remove a printer | stage 2 |
| `GET` | `/api/printer/printers/<id>/values` | A printer's serial number, IP address and access code, for its screen | stage 2 |
| `POST` | `/api/printer/deliveries` | Send a sliced file to the printer | 5 |
| `GET` | `/api/printer/deliveries/<delivery>` | A delivery job's latest progress report | 5 |
| `GET` | `/api/printer/deliveries/<delivery>/events` | A delivery job's progress stream | 5 |
| `POST` | `/api/printer/deliveries/<delivery>/cancel` | Cancel a send before the printer starts | 5 |
| `POST` | `/api/printer/deliveries/<delivery>/stop-following` | Give up a print nobody can hear, by its sender | 5 |
| `GET` | `/api/printer/mine` | The signed-in user's live delivery job and last print | 5 |
| `POST` | `/api/printer/print-stop` | Stop the print the printer is running, by any user of the group | 5 |
| `POST` | `/api/printer/warning-answer` | Answer the warning a paused print waits on, by any user of the group | 5 |
| `POST` | `/api/printer/connection-change` | Change the access code or the IP address the printer connector uses for the printer ([a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)) | 5 |
| `GET` | `/connector/current` | Which connector version is served, and each file's size and SHA-256 ([the printer connector as one executable](#the-printer-connector-as-one-executable)); no sign-in | connector version |
| `GET` | `/connector/mac` | The connector version's program for a Mac; no sign-in | connector version |
| `GET` | `/connector/mac.zip` | The same program in a zip, for a browser's download; no sign-in | connector version |
| `GET` | `/connector/windows.exe` | Its program for Windows; no sign-in | connector version |
| `GET` | `/connector/windows` | The same, under [its former name](#the-former-name-of-windowsexe); no sign-in | connector version |
| `GET` | `/connector/linux` | Its program for Linux; no sign-in | connector version |
| `GET` | `/connector/names.json` | The function and type names of its source; no sign-in | connector version |
| `GET` | `/connector/waiting` | The statement of the connector version that waits for a signature ([the signature of a connector version](#the-signature-of-a-connector-version)); no sign-in | connector version |
| `POST` | `/connector/waiting` | Its signature, from the owner's script; no sign-in | connector version |
| `GET` | `/health` | Whether the front server serves, and its version, for the host's health check and the deploy check; no sign-in | 3 |
| `GET` | `/health/joints` | The report of the front server's joints, for the deploy check; no sign-in | 3 |
| `GET` | `/guides/<guide>` | An address of before the documentation site: a permanent redirect to its documentation page; no sign-in | 3 |
| `GET` | `/docs` | The documentation site's contents page ([the user documentation](#the-user-documentation)); no sign-in | documentation |
| `GET` | `/docs/` | A redirect to `/docs`; no sign-in | documentation |
| `GET` | `/docs/<page>` | A documentation page, or the page for a missing address; no sign-in | documentation |
| `GET` | `/docs/assets/<file>` | The documentation's stylesheet or one of its pictures, `<file>` being `<name>.<hash>.<ext>`; no sign-in | documentation |
| `GET` | `/favicon.ico` | The wizard's mark, which a browser asks of every site by itself; no sign-in | 3 |
| `GET` | `/robots.txt` | For crawlers: all but `/api/`, `/app` and `/signin` is open to them; no sign-in | 3 |
| `POST` | `/api/onshape/parts` | Inside Onshape's panel: one pick turned into one part ([the Onshape integration and the front server](onshape-front-server.md#post-apionshapeparts--a-pick-into-a-part)) | 4 |
| `POST` | `/api/onshape/lines` | Inside Onshape's panel: a batch of the page's lines for the log; a reduced set with no sign-in ([the same contract](onshape-front-server.md#post-apionshapelines--the-pages-lines)) | 4 |
| `GET` | `/open/<file>` | The small scripts of the Connect page and of the small window's last page; no sign-in ([the same contract](onshape-front-server.md#the-small-scripts-and-their-pages)) | 4 |

The three requests of phase 4's own are defined in
[the Onshape integration and the front server](onshape-front-server.md), with the headers
of a page in Onshape's panel, the page id and the log lines of that phase; this file holds
what phase 4 changes in the requests it already had.

The page makes no request of `/health`: it answers `200` with `{"version": "<the front
server's version>"}` once the front server serves, and is not the page's
([the front server's details](../front/README-details.md#running-hosted)).

### `GET /health/joints`

Not the page's either: the check after each deploy asks it, so that the check reads no
bucket and holds no credential. No sign-in, and no check of host, origin or mark. It reads
only what the front server holds in memory and calls nothing; it always answers `200`
(`Cache-Control: no-store`), the report holding the verdict's evidence, never the verdict,
so a broken joint never turns it, or `/health` beside it, into a failure. The report holds
versions, moments and true or false only, never a name, an address, a count of users or
anything of a user's. Every moment is RFC 3339 UTC to the millisecond, by the front server's
own clock, `now` among them, so a reader compares no two clocks; a moment not yet known is
`null`.

```json
{"version": "20261206T015410Z-1a2b3c4", "reduced": [], "now": "2026-12-06T02:01:10.250Z",
 "started_at": "2026-12-06T01:58:02.100Z", "background_work": true,
 "state_bucket": {"last_write_ok": true, "last_write_at": "2026-12-06T02:01:05.010Z",
                  "last_answered_write_at": "2026-12-06T02:01:05.010Z"},
 "log_bucket": {"last_write_ok": true, "last_write_at": "2026-12-06T02:00:03.400Z",
                "last_answered_write_at": "2026-12-06T02:00:03.400Z"},
 "slice_service": {"version": "20261206T014800Z-9f8e7d6", "heard_at": "2026-12-06T02:01:05.000Z"},
 "slice_log_gathered_at": "2026-12-06T02:01:05.000Z",
 "log_file_written_at": "2026-12-06T02:00:03.400Z", "failing": []}
```

| Field | What it is |
|---|---|
| `version` | The front server's version |
| `reduced` | What this front server runs without, in its reduced form: `sign_in` (signing in with Onshape not set up: the Onshape app's identifier or secret not given), `buckets` (no R2 credential: both buckets on the container's own disk, nothing kept across a deploy or a restart); empty when it runs whole |
| `now`, `started_at` | The front server's clock now, and when this process started |
| `background_work` | Whether this front server is the one doing the background work (following slice jobs, gathering, sweeping, the relay's rounds) |
| `state_bucket`, `log_bucket` | `last_write_ok`: whether the bucket answered this process's last write to it (a condition that did not hold is an answer); `last_write_at`: when that write was made; `last_answered_write_at`: the last write the bucket answered. Each `null` before the first write |
| `slice_service` | `version`: the slice service's version as the newest line of its log read over the private network says; `heard_at`: when that line was read |
| `slice_log_gathered_at` | When the slice service's log was last read |
| `log_file_written_at` | When this process last wrote a file of the log |
| `failing` | The front server's failure check: one `{"work", "reason", "since"}` for each background work late or failing, empty when all is well. `work` is `sweep`, `log_file`, `slice_log` or `relay`; `reason` is `late` (not finished within its limit) or `failing` (its last run failed); `since` is the moment it entered the list. Always empty on a front server not doing the background work. The report still answers `200`, and the deploy check reads the list into its own report. A reader of before ignores it |

The addresses under `/connector/` begin `/connector`; the relay's routes for a connector's own requests begin
`/printer/connector/` ([the connector and the relay](connector-relay.md)), one segment apart,
and are not the page's
([The printer connector as one executable](#the-printer-connector-as-one-executable)).

There is no request to cancel a slice job, and no request to read a user's groups again: the
front server reads them again itself
([Groups and the current group](../front/README.md#groups-and-the-current-group)).

The connector's own requests to the relay, and the connector's offer of a pairing code, are printer
delivery's and are not part of this contract
([printer delivery's guide](../delivery/README.md#how-a-group-and-a-connector-are-paired)).

## Rules for every request

These hold for every request and every answer below, and are not repeated under each.

### Signed in

Every request needs a signed-in user, except `/`, `/app`, `/signin`, `/signin/callback`,
`/api/signout`, `/signed-out`, `/health`, `/health/joints`, `/guides/<guide>`, `/docs`,
`/docs/`, `/docs/<page>`, `/docs/assets/<file>` ([the user documentation](#the-user-documentation)),
`/favicon.ico` (the wizard's mark) and `/robots.txt` (what crawlers may read), and,
from phase 4, `/open/<file>` and `/api/onshape/lines`, which each say what they do without one. The sign-in is the **cookie**, one
encrypted cookie the front server sets and the page's code never reads
([The cookie](../front/README.md#the-cookie-and-why-there-are-no-sessions)). An `/api/` or
`/assets/` request without a readable cookie in date is answered `401` with the error report
`front.not_signed_in`. That answer is what tells an open page to make the trip to Onshape
([Signing in](../wizard/README.md#signing-in)).

The cookie is `HttpOnly`, `Path=/`, with no `Domain`. Hosted (an `https` address) it is named
`__Host-penguinslicer` and is `Secure; SameSite=None`, the kind a browser sends to a page
embedded in another site, so that the same cookie serves Onshape's panel from phase 4; the
prefix makes a browser accept it only from the hosted address itself, so no other site of
`popcornpenguins.com` can set it. On one machine over plain HTTP it is named `penguinslicer`
and is `SameSite=Lax` without `Secure`. The sign-in's trip keeps a short-lived cookie of its
own, hosted `__Host-penguinslicer_trip` at `Path=/`, on one machine `penguinslicer_trip` at
`Path=/signin`. The page never reads either name. A sign-in lasts thirty days from its last use: an answer to a
signed-in request may carry a new `Set-Cookie` that moves the thirty days on (how often is the
builder's). The page ignores `Set-Cookie`; the browser keeps it.

**The user key** is the signed-in user's Onshape id, taken from the cookie and from nowhere
else. No request names a user. A slice job, sliced file or delivery job of another user is
answered exactly as one that does not exist, and the attempt is logged
([Whose it is](../front/README.md#whose-it-is)).

### The current group

A request that acts for a group carries the **current group** in the header
`X-PenguinSlicer-Group`, its value a group's `id` exactly as [`/api/me`](#who-the-user-is)
gives it. A `GET` may carry it instead in the query parameter `group`, so that a plain link
can download a sliced file; when both are present they must be equal. Each request below says
whether it acts for a group.

The front server accepts the current group only when the cookie lists it among the user's
groups, or when it is the user's own id
([Choosing a printer](#choosing-a-printer)). The cookie lists as many of them as keep it under 3,800 bytes, in Onshape's order,
and always the first ([`GET /api/me`](#who-the-user-is)). A request that acts for a group and names none, or names one the cookie does not list,
is answered `403` with `front.group_not_allowed`, and the refusal is logged. On that answer the
page reads the user's configurations and printers again and keeps the parts
([A configuration the user no longer has](../wizard/README.md#a-configuration-the-user-no-longer-has)).
Inside Onshape's panel the current group is chosen and sent in the same way,
and the same refusal holds. One request only, `GET /api/me`, makes the front server read the
user's groups again, once 30 days have passed since the last reading
([Reading a user's Onshape groups](#choosing-a-printer)).

A request that acts for no group is never refused for an `X-PenguinSlicer-Group` header sent
with it: the header is ignored, but by the page's reports about itself, which write a group the
cookie lists into their line.

### The wizard's mark and the origin

Every request of the page that changes something (every `POST`, `PUT` and `DELETE` below but the
[signature of a connector version](#the-signature-of-a-connector-version), which no page sends) carries the
header `X-PenguinSlicer-Wizard: 1`, **the wizard's mark**. A browser lets no other site's page
add a custom header to a request to this address, since the front server allows no
cross-origin request. The front server also checks where the request came from: its `Origin`
header, when present, must be the front server's own address; when absent, `Sec-Fetch-Site`
must be `same-origin`. A changing request that lacks the mark or fails the origin check is
answered `403` with `front.not_from_wizard` and logged
([Requests from other sites](../front/README.md#requests-from-other-sites)).

The page sends the mark from phase 2. The front server checks it, and the origin, from
phase 3. No `GET` changes anything, so no `GET` needs the mark.

No answer carries `Access-Control-Allow-Origin` or any other header that lets another site
read it. Every page answer carries a `Content-Security-Policy` whose `frame-ancestors` names
Onshape's hosts alone (from phase 3 Onshape's one address, from phase 4 every `https` host
under `onshape.com`; `'self'` on one machine), so no other site can show the wizard in a
frame; its whole value is under [The wizard's built files](#the-wizards-built-files).

### The version on every answer

Every answer of the front server, whatever its status, carries the header
`X-PenguinSlicer-Version`: the version of the front server and of the wizard's page files it
serves, which go out together. A progress stream also carries it as its first event
([Progress streams](#progress-streams)). A version is written `YYYYMMDDTHHMMSSZ-<commit>`:
the moment the release was built, in UTC, then the first seven characters of its commit.
Versions are ordered by the part before the hyphen.

Every request of the page's carries its own version in the header `X-PenguinSlicer-Page`. The
front server writes it in its log lines and uses it under
[A page loaded before a deploy](#a-page-loaded-before-a-deploy).

A page that sees a version newer than its own reloads itself at the next moment the wizard's
guide allows: when the user moves between steps, or once 120 seconds have passed since the
user last touched the page, and never while a request of its own is pending; an open progress
stream does not count as pending
([The page reloading itself](../wizard/README.md#the-page-reloading-itself-for-a-new-version)).
A page that sees an older version does nothing.

### Not kept by any proxy or browser

Every answer except the page files carries `Cache-Control: no-store`, so that no proxy or
browser keeps one user's sliced file, configuration or anything else. The page files are
marked as [The page files](#the-page-files-and-the-version) says.

### Answers, errors and times

- A successful `/api/` answer is a JSON object (`Content-Type: application/json`), except the
  sliced file and the progress streams. The page ignores any field it does not know.
- Every failure is answered with an [error report](error-report.md) as the whole JSON body.
  The front server writes its own reports (codes `front.*`, listed under
  [The front server's error reports](#the-front-servers-error-reports)) and passes the slice
  service's (`slice.*`) and, from phase 5, printer delivery's (`delivery.*`) unchanged, with
  the status the component gave. The page shows a report's `message` and `remedy` as they are,
  offers the button for its `action`, and never shows `detail`
  ([Who writes the sentences of a failure](../wizard/README.md#who-writes-the-sentences-of-a-failure)).
- The page acts on a report's `code` and `retryable`, never on the status alone. It treats a
  code it does not know as a failure to show, not to retry by itself.
- A time is a string in UTC, RFC 3339, to the second (`2026-11-27T22:14:05Z`). A length of
  time is a number of whole seconds, in a field whose name ends `_s`, except inside a
  [progress report](progress-report.md), whose `elapsed_s` and `expected_s` are the
  component's own and are passed unchanged: the slice service's carry a fraction of a second;
  and except the `print_time_s` of the [sliced file's summary](sliced-file.md#summary), also
  the slice service's own and passed unchanged, a number of seconds written as a decimal
  (`2145.0`). Where the page must act
  at a moment the front server reckons (a sliced file's expiry), the answer gives the seconds
  from the answer to that moment, so that the page counts them on its own clock from the
  moment the answer arrived and is never misled by a clock that is wrong.
- An id the front server or another component makes (a slice job's, a delivery job's) is an
  opaque string of 1 to 64 letters, digits, `-` and `_`. A group's id is Onshape's id for the
  company or classroom, or the user's own Onshape id for a group of one.

### Retrying, and why every request is safe to repeat

PenguinSlicer is deployed continuously, so a request can fall in the gap of a restart. The
page retries by PenguinSlicer's one policy for retrying
([the design of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy);
[When the server is slow](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)):
quietly for 20 seconds; from 20 seconds, the panel line says the server is being slow and the
browser is retrying, with a countdown to the next attempt, and, while that wait is longer
than 15 seconds, Try now and Stop; each wait between attempts is 1.414 times the one before
it, from one second up to a ceiling of 60 seconds, each spread by up to a tenth either way;
after 300 seconds in all, or at Stop, the panel line says the server could not be reached,
with Try again, which starts the 300 seconds afresh. Nothing of the user's work is dropped.

- **One wake.** When some request of the page is answered, a request waiting to retry is
  sent at once, a single time in that request's life; a request stopped at 300 seconds or by
  Stop is not sent by another's answer at all.
- **No sequence fast for long.** One failing request makes at most 12 attempts in any 60
  seconds, whatever else happens on the page.
- **Three tries for a call to Onshape.** A request that spends a call to Onshape,
  [`POST /api/onshape/parts`](onshape-front-server.md#post-apionshapeparts--a-pick-into-a-part)
  and `GET /api/me` from Onshape's panel (`X-PenguinSlicer-In: onshape`, for which the front
  server may renew the tokens), is
  tried at most three times, and then fails with the last answer it was given. Every attempt
  the front server received counts: any failure the page retries (`front.unexpected`
  included, since the call may have been spent first) and an attempt whose time ran out after
  it was sent. A connection that never reached the front server (the gap of a deploy) and
  `front.too_many_requests` do not count.

**What the page retries quietly** (a **quiet retry**):

- an attempt that gets no answer in the time the builder sets, or whose connection fails;
- an answer without the header `X-PenguinSlicer-Version`, which is not the front server's (a
  proxy's error page, for one);
- an error report whose code is one of `front.slice_unreachable`,
  `front.state_bucket_unreachable`, `front.onshape_unreachable` (on an `/api/` request),
  `front.too_many_requests` and `front.unexpected`; and, from phase 4,
  `front.sign_in_renewing`, `onshape.unreachable` and `onshape.asked_too_often`. An answer
  with a `Retry-After` header is not tried again before that many seconds have passed.

`slice.stopping` is retried by the page too, in its own way
([Submitting a plate configuration](#submitting-a-plate-configuration)). Every other error
report, `retryable` or not, is shown and not retried by the page by itself: `slice.busy`
above all, and printer delivery's refusals of a send, since nothing queues.

So any request may arrive several times over five minutes, and a request sent twice because
its first answer was lost must leave the same result as one sent once. Each request below says
how a repeat is recognised.

**Two exceptions.** The page's [reports about itself](#the-pages-reports-about-itself) are
sent once and dropped if they fail, never retried into a loop. A progress stream is not
retried but reopened, by its own rule ([Progress streams](#progress-streams)).

### A page loaded before a deploy

A page loaded before a deploy must keep working against the front server deployed after it,
at least until it reloads ([Old and new versions together](../front/README.md#old-and-new-versions-together)).
This is the rule most easily broken by accident. A change to this contract is therefore
**allowed** when it only adds: a new request; a new optional field of a request, with a
meaning when it is left out; a new field of an answer; a new error code (the page shows any
code's sentences and does not retry an unknown code by itself). It is **forbidden** to:

- remove or rename a request, or change its method or path, or where a value travels (header,
  query or body);
- remove a field of an answer, or change a field's type or meaning, or the meaning of an error
  code (an error report's code never changes once released);
- make an optional request field required, or require a header or a field the previous page
  does not send. This is why the page sends the wizard's mark and the current group from
  phase 2, before phase 3 enforces them;
- serve a data contract in a format number the requesting page cannot read. A raised format
  (of the configuration or the table of settings) is served only to a page that asks for it
  (`shape=new`, `format=2`); a page states what it reads, the server keeps no table of
  versions, and a page that does not ask is answered in the format it reads;
- stop reading a cookie the previous front server set.

On its side the page fetches every file of its own code when it loads and nothing later by
name, so a deploy that replaces the page files cannot break a page already loaded.

The tests of the front server run the previous release's page against the new front server.

## The page files and the version

### `GET /app` — the wizard's page

**For:** loading the wizard in a tab or, from phase 4, in Onshape's panel.

**Request.** No body. `GET /` with `in=onshape` is answered as `GET /app` with it; `GET /app/` is
`308` to `/app`, its query kept. Any query string is kept through a sign-in. Inside Onshape's panel, from
phase 4, the address registered with the Onshape app is `/`, and carries `in=onshape` and Onshape's own
parameters ([the panel context](onshape-front-server.md#the-panel-context)). The front
server reads none of them but `in`: with `in=onshape` it makes
[a page id](onshape-front-server.md#the-page-id), writes it into the page it answers, and
writes the line `panel_page`, whatever it answers.

**Answers.**

| Status | When | Body |
|---|---|---|
| `200` | Signed in | The wizard's page: an HTML file naming its code and style files under `/assets/`, with its version in `<meta name="penguinslicer-version" content="…">` |
| `302` | Not signed in, outside Onshape's panel | To `/signin?return=<this path and query>`. In phase 2 the trip signs in the development identity at once |
| `200` | Not signed in, inside Onshape's panel (`in=onshape`, phase 4) | The **Connect page**: a plain page with the header's first line and one button, Connect, and none of the wizard's code; its one script is the Onshape integration's ([the Connect page](onshape-front-server.md#the-connect-page)) |

The page answer is `Cache-Control: private, no-cache`: a browser may keep it but asks again on
every load, so a reload always finds the newest version, and no proxy keeps it.

**Signed in:** no, as above. **Group:** none. **Mark:** none (a `GET`). **Repeat:** safe,
changes nothing. **Phase:** 2; the Connect page 4. The answer does not depend on the browser.

### `GET /assets/<file>` — one file of the wizard

**For:** the files the wizard's page names: code, style sheets, fonts, pictures.

**Answers.** `200` with the file, its name carrying a hash of its contents, and
`Cache-Control: private, max-age=31536000, immutable`, since a file of that name never changes.
`401` `front.not_signed_in` without a sign-in, so that no browser without a signed-in user
receives the wizard's code. `404` `front.no_such_request` for a name this release does not have.
The small scripts of the Connect page and of the small window's last page are not under
`/assets/`: they hold none of the wizard's code and are served at
[`/open/<file>`](onshape-front-server.md#get-openfile) without a sign-in (phase 4).

**Group:** none. **Repeat:** safe. **Phase:** 2.

### The wizard's built files

What the wizard's builder hands the front server's builder, on one machine and in a release
alike. *Built in phase 2, both halves: the wizard's (the command, the layout, the names and
the placeholder) and the front server's (where it finds the files, the version it fills in,
the content security policy).*

- **The command.** `make -C wizard build` builds the page files from `wizard/src/` into
  `wizard/dist/`, which is not committed. The front server's own build, and its tests that
  serve the page, run it first.
- **The layout.** `wizard/dist/index.html`, the wizard's page, and `wizard/dist/assets/`,
  every other file (code, workers, style sheets, fonts, pictures, the vendored 3D library),
  flat, with no further folders.
- **The names.** The wizard's build gives each asset its name with a hash of its contents,
  `<name>.<first 12 hexadecimal characters of its SHA-256>.<extension>`
  (`panel.3f9a1c2b7e04.css`), and writes those names into `index.html` and into every asset
  that names another (a worker's own imports), as paths `/assets/<file>`. The front server
  serves `wizard/dist/assets/` as it finds it and never renames a file.
- **The version.** `index.html` carries exactly
  `<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">`. The front server
  reads `index.html` once at start, replaces that one placeholder with its version, and serves
  the result as [`GET /app`](#get-app--the-wizards-page). The page reads its version from that tag.
- **The printer's status, asked more often.** When the front server's setting
  `PENGUIN_PRINTER_POLL_S` is given (seconds above zero, for a joined run on one machine that
  waits on no real time), the front server writes
  `<meta name="penguinslicer-printer-poll-s" content="<seconds>">` just after the version's tag,
  and the page asks the printer's status that many seconds apart instead of its own ten. Unset,
  as when hosted, no such tag is written.
- **The first wait of retrying, shorter.** Likewise, when the setting
  `PENGUIN_RETRY_FIRST_WAIT_S` is given, the front server writes
  `<meta name="penguinslicer-retry-first-wait-s" content="<seconds>">` after the version's tag
  (after the printer's tag when both are written), and the page waits that long instead of its
  own one second before it tries a failed request again or opens a closed progress stream
  again, the later waits growing from it by the same ratio. Unset, as when hosted, no such tag
  is written.
- **Where the front server finds them.** The setting `PENGUIN_WIZARD_DIST`, the folder;
  unset, `wizard/dist/` of the checkout the front server runs from. A folder without
  `index.html` or without the placeholder stops the start with a log line naming the folder.
- **The version from a checkout.** A release build sets the version in the setting
  `PENGUIN_VERSION`, in the form of [The version on every answer](#the-version-on-every-answer).
  Unset, as when run from a checkout, the version is the moment the front server started, in
  UTC, then `-0000000`: `20261127T221405Z-0000000`. So each start on one machine is a newer
  version, and an open page reloads itself as it would after a deploy.
- **The content security policy.** Every page answer (`/app`, the Connect page, the failed
  sign-in page and the signed-out page) carries exactly:

  ```
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'
  ```

  with, hosted, `frame-ancestors https://cad.onshape.com` in place of `'self'` from phase 3
  and `frame-ancestors https://onshape.com https://*.onshape.com` from phase 4 (every
  `https` host under `onshape.com`, as PenguinCAM allows in production). The setting
  `PENGUIN_ONSHAPE_EXTRA_ORIGIN`, for one machine only, adds its one origin after them
  ([what the front server writes into a page](onshape-front-server.md#what-the-front-server-writes-into-a-page)).
  The small window's last page carries the same policy. So the
  wizard has no inline script and no `style` attribute or element in its markup (styles set
  from code on an element's style object are allowed), loads nothing from another site, and
  may start workers from its own files or from `blob:` addresses. It uses no WebAssembly in
  phase 2; a drawing method the first trial chooses that needs it adds `'wasm-unsafe-eval'`
  to `script-src` here, in the commit that brings it.

## Signing in and signing out

A sign-in is made by a **trip**: the browser goes to Onshape and comes back
([Onshape is the only sign-in](../front/README.md#onshape-is-the-only-sign-in-and-there-are-no-accounts)).
The page makes the trip by itself, at a quiet moment, when a request is answered
`front.not_signed_in`, and returns to the same step with the plate as it was. Before it leaves
it notes in the browser's storage that it is making a trip; a page that comes back and whose
first request is again answered `front.not_signed_in` takes the trip as failed and does not
leave again by itself, so a browser that withholds the cookie cannot repeat sign-ins without
end ([Signing in](../wizard/README.md#signing-in)).

```mermaid
sequenceDiagram
    participant P as page
    participant F as front server
    participant O as Onshape
    P->>F: a request
    F-->>P: 401, not signed in
    P->>F: GET /signin with the return address
    F-->>P: 302 to Onshape, with a random value
    P->>O: approve, or nothing if approved before
    O-->>P: 302 to /signin/callback
    P->>F: GET /signin/callback
    F->>O: who is this, and their companies
    F-->>P: the cookie, and 302 to the return address
```

### `GET /signin` — start the trip

**For:** sending the browser to Onshape to sign in, and back.

**Request.** Query parameters:

| Parameter | Required | Meaning |
|---|---|---|
| `return` | no | The path, with its query, to come back to. It must start with a single `/`; anything else (another site, `//…`) is ignored and `/app` used, and `/` becomes `/app`, its query kept, unless the query has `in=onshape`: a page of a release from before the landing page asks for `/` |
| `window` | no | `1` when the trip is made in the small window that the Connect button opens (phase 4). The trip keeps it, with `page`, in its short-lived cookie |
| `page` | no | With `window=1`: [the page id](onshape-front-server.md#the-page-id) of the page that opened the window, written in the trip's lines. A value not in a page id's form is ignored (phase 4) |
| `press` | no | With `window=1`: `1` asks that the window, once signed in, close at a press of Continue and not by itself ([A browser that keeps the sign-in from the panel](onshape-front-server.md#a-browser-that-keeps-the-sign-in-from-the-panel)). The trip keeps it as it keeps `window` |

**Answers.**

| Status | When | Then |
|---|---|---|
| `302` | Hosted | To Onshape's approval page, with a random value of the front server's own making, which it also keeps in a short-lived cookie of its own for the callback to compare |
| `302` | Phase 2, the development identity on | The cookie of the development identity is set and the browser goes straight to `return`, with no call to Onshape ([The development identity](../front/README.md#the-development-identity)) |
| `200` | The development identity on, in the small window (`window=1`, phase 4) | The cookie is set and the answer is [the small window's last page](onshape-front-server.md#the-small-windows-last-page), signed in |
| `429` | Onshape [asked PenguinSlicer to wait](onshape-front-server.md#onshape-asking-to-wait), at a sign-in of this browser or in a call for its user, and the wait lasts | The failed sign-in page, as [the callback](#get-signincallback--onshapes-return) answers it; no trip begins |

**Signed in:** not needed; a signed-in browser makes the trip as well, which is how a
different person is signed in. **Group:** none. **Mark:** none: it is a navigation of the
whole tab, which changes nothing until Onshape answers. **Repeat:** safe; each trip makes a
fresh random value and the last one wins. **Phase:** 2 for the development identity; 3 for
Onshape.

### `GET /signin/callback` — Onshape's return

**For:** Onshape's return from the trip. Only Onshape sends the browser here.

**Request.** Onshape's own query parameters: the code, the random value, or an error.

**Answers.**

| Status | When | Body |
|---|---|---|
| `302` | The value is the one sent out and Onshape answered both calls (who the user is, and their companies and classrooms) | Sets the cookie; to `return` |
| `200` | The same, in the small window (`window=1`) | Sets the cookie; [the small window's last page](onshape-front-server.md#the-small-windows-last-page), which tells its opener, by a message to the front server's own address only, `{"penguinslicer": "signed_in"}` ([examples/wizard-front/signin-window-signed-in.json](examples/wizard-front/signin-window-signed-in.json)), and closes itself, or at a press of Continue when the trip was given `press=1` |
| `401` | The user refused Onshape's request | The **failed sign-in page**, with `front.sign_in_refused` |
| `401` | The value is not the one sent out, or Onshape refused the code | The failed sign-in page, with `front.sign_in_failed` |
| `429` | Too many failed sign-ins in the last minute from the client's address or from every address; Onshape is not asked | The failed sign-in page, with `front.sign_in_limited` and `Retry-After` |
| `503` | Signing in is not set up on this front server (its reduced form: the Onshape app's identifier or secret not given), to `/signin` as to its callback; Onshape is not asked | The failed sign-in page, with `front.sign_in_unavailable` |
| `503` | Onshape did not answer | The failed sign-in page, with `front.onshape_unreachable` |
| `429` | Onshape [asked PenguinSlicer to wait](onshape-front-server.md#onshape-asking-to-wait) | The failed sign-in page, with `onshape.asked_too_often`, `Retry-After`, the remedy "Sign in again in 20 minutes.", in whose place the page's script writes "Sign in again after 3:45 pm." in the browser's time zone, and a cookie holding when the wait ends |

The **failed sign-in page** is a plain page served by the front server, since the wizard's
code cannot run without a sign-in: the header's first line, the error report's `message` and
`remedy`, and that the user's parts, layout and settings are kept in this browser, with one
button, **Sign in with Onshape**, a link to `/signin` with the same `return`
([Signing in](../wizard/README.md#signing-in)). In the small window each failed ending is,
with the same status, [the small window's last page](onshape-front-server.md#the-small-windows-last-page)
instead: it holds the same sentences, tells its opener
`{"penguinslicer": "sign_in_failed", "report": <error report>}`
([examples/wizard-front/signin-window-failed.json](examples/wizard-front/signin-window-failed.json))
and closes itself; the page that opened it shows the report's sentences, with the Connect
button.

**Repeat:** a callback is used once; a repeat of it finds its random value spent and answers
`front.sign_in_failed`, and Sign in with Onshape makes a new trip. **Phase:** 3; the window 4.

### Inside Onshape's panel

*Built in phase 4, with
[the Onshape integration and the front server](onshape-front-server.md), which holds the
Connect page's and the small window's pages, the headers' table and the lines.*

**The trip by Connect.** The page in Onshape's panel signs in through the **Connect**
button: the first time in a browser the front server answers the Connect page, and an open
page whose request is answered `front.not_signed_in` shows Connect in place of the step
([The cookie inside Onshape's panel](../front/README.md#the-cookie-inside-onshapes-panel)).

- A press opens `/signin?window=1&page=<page id>&return=/` in a small window, in the click
  itself and before any request. A browser that gives no window is the blocked window: the
  page shows the Onshape integration's two sentences for it, with Connect.
- The window makes the trip, and its last page tells its opener the outcome and closes
  itself. The opener accepts that message only from the front server's own address and
  only from the window it opened.
- The page does not depend on the message: it also watches the window, and when it sees it
  closed it asks `GET /api/me`, without `X-PenguinSlicer-Onshape-User`, who is signed in.
  `200` is signed in. `401` is not: the page shows the report of the window's message when
  one was heard, else the `401`'s own report, with Connect.
- After 180 seconds with the window still open the page asks once the same way. Not signed
  in, it goes on watching and listening for as long as the window stays open, and shows a
  failure only once the window has closed.
- Signed in, the Connect page loads its own address again, and an open page goes on with
  the request that was refused.
- In a browser that keeps the sign-in from the panel, the Connect page asks the browser for
  it ([how](onshape-front-server.md#a-browser-that-keeps-the-sign-in-from-the-panel)).

**The headers.** Every request of a page in Onshape's panel carries
`X-PenguinSlicer-In: onshape`, `X-PenguinSlicer-Page-Id`, the document and the user
Onshape named when it named them, and the current group as in a tab
([the headers of a page in Onshape's panel](onshape-front-server.md#the-headers-of-a-page-in-onshapes-panel)).

**A different person.** On an `/api/` request other than `POST /api/onshape/lines`, when
`X-PenguinSlicer-Onshape-User` is 24 hexadecimal characters and is not, letter case set
aside, the user the cookie names, the answer is `401` `front.not_signed_in`, as to a
request that is not signed in, and the line `panel_user_mismatch` is written. A value in
any other form is ignored. The page makes the trip by Connect; after it, `/api/me` names
the new user and the page clears the previous user's stored work. The development
identity's user is never of that form, so a page in a fake Onshape's page that names a user
while the development identity is signed in is answered not signed in on every request: a
run on one machine signs in through the stand-in for Onshape and names its user.

**The loop guard.** That the id Onshape names is the id the sign-in reads is only
believed. If, straight after a trip by Connect ends signed in, the user `/api/me` names is
still not the panel context's user, the page stops sending
`X-PenguinSlicer-Onshape-User`, keeps that finding in the browser's storage for thirty
days under the two ids, and works as the signed-in user. A later load whose panel context
names the same user sends no such header while the finding is kept; when `/api/me` then
names another user than the finding's, the finding is dropped and the header is sent
again. Each of the three is a line of the page's (`user_guard`).

**The document's company chooses nothing at the front server.** A page of before sends the panel
context's company with `GET /api/me` in `X-PenguinSlicer-Onshape-Company`. The field is
retired: the front server ignores it and answers from the cookie
([Choosing a printer](#choosing-a-printer)).

Every request carries the current group in `X-PenguinSlicer-Group`, as in a tab, and a
group that is none of the user's is answered `front.group_not_allowed`, as in a tab. Only
Onshape's answer adds a group.

### Renewing Onshape's tokens

From phase 4 two requests call Onshape for a signed-in user: `POST /api/onshape/parts` and
a `GET /api/me` that reads the user's Onshape groups again. Onshape's access token lasts an hour, and a renewal spends
the renewal token it used. So:

- Every `GET /api/me` from the panel (`X-PenguinSlicer-In: onshape`), the page's opening
  request among them, renews the tokens when the cookie's own expiry time for the access
  token is within 300 seconds or past, whether or not it calls Onshape after; a refusal
  there is `401` `front.not_signed_in` at once, never the quiet retry
  ([The sign-in checked when the panel opens](#get-apime)).
- Before a call, when the cookie's own expiry time for the access token is within 300
  seconds or past, and once when Onshape answers a call `401`, the front server renews the
  tokens and makes the call with the new pair. The answer to that request sets the cookie
  with the new pair.
- Within one front server a user's renewals run one at a time. For 120 seconds it
  remembers which pair replaced a renewal token: a request arriving with that spent token
  is given the same pair without asking Onshape, and its answer sets the cookie with it.
- An answer that moves the cookie's thirty days on ([Signed in](#signed-in)) carries the
  newest pair this front server holds for the user, never an older one its request arrived
  with.
- When Onshape refuses the renewal token on a pick, the answer is `503` `front.sign_in_renewing`, a
  quiet retry: the retry carries the browser's cookie as it then stands, which another
  answer may have renewed. A renewal token this front server has already seen refused
  (remembered for 600 seconds) is answered `401` `front.not_signed_in` instead, and the
  page shows Connect.
- Onshape not answering a renewal is `front.onshape_unreachable` at the panel's opening and
  `onshape.unreachable` on a pick; asking PenguinSlicer to wait, `onshape.asked_too_often` on both.
- A `GET /api/me` that reads the user's Onshape groups again answers `200` from the cookie as it is
  when its renewal is refused or not answered ([Choosing a printer](#choosing-a-printer)).

Each case writes the line `onshape_renewal`
([the log lines](onshape-front-server.md#the-log-lines)). The development identity has no
tokens: with it on, neither request calls Onshape. `/api/me` answers from the cookie, and
a pick is answered `onshape.export_failed`, its `detail` saying that the development
identity holds no tokens.

### `POST /api/signout` — sign out

**For:** the Sign out link outside Onshape ([Sign-out](../wizard/README.md#sign-out)).

**Request.** No body.

**Answers.** `200` `{}`, with a `Set-Cookie` that removes the cookie. The page then goes to
`/signed-out`. It costs no call to Onshape, and the front server has nothing else to forget
([Signing out](../front/README.md#signing-out)). See
[examples/wizard-front/signout.json](examples/wizard-front/signout.json).

**Signed in:** not needed; signing out without a cookie answers the same. **Group:** none.
**Mark:** yes. **Repeat:** safe; a second sign-out answers the same. **Phase:** 3.

### `GET /signed-out` — the page after signing out

**For:** what a user sees after Sign out.

**Answers.** `200`: a plain page with the header's first line, "You are signed out of
PenguinSlicer.", and one button, Sign in with Onshape, a link to `/signin`. Nothing on it
leaves for Onshape by itself. It needs no sign-in and holds none of the wizard's code.

**Repeat:** safe. **Phase:** 3.

## Who the user is

### `GET /api/me`

**For:** who the user is and which groups they are in, so that the page ties its stored work
to its user, names the configuration in use and, outside Onshape, offers a user in several
groups the others; inside Onshape's panel, also whether the sign-in can still reach
Onshape. The front server answers from the cookie, without calling Onshape's interface
([Groups and the current group](../front/README.md#groups-and-the-current-group)), but for
the two cases of the panel below.

**Answers.** `200`:

```json
{
  "user": {"id": "5f0c2a9e1b7d4c3a8e6f1234", "name": "Alex Chen"},
  "groups": [
    {"id": "61a9c0d2e4b7f80012345678", "name": "6238 (Popcorn Penguins)"},
    {"id": "6202bb11c0ffee0098765432", "name": "FRC 1678"}
  ]
}
```

| Field | Meaning |
|---|---|
| `user.id` | The user's Onshape id, which is also the user key. The page keeps it beside its stored work, and clears the stored work when a different id signs in at the browser |
| `user.name` | The user's name as Onshape gives it |
| `groups` | At least one. Each group's `id` (the value of `X-PenguinSlicer-Group`) and `name`, as Onshape gives it, in a fixed order; "the first of the user's groups" is the first of this list. A user in no company or classroom has one group, their own, named by their name. The list is the groups the cookie carries: the front server keeps the user's groups in the order Onshape gives them for as long as the cookie stays under 3,800 bytes, drops the rest, and writes a log line naming how many it dropped when it drops any; the first group is always kept, even when it alone takes the cookie past 3,800 bytes, so that a sign-in never ends with no group. A dropped group is a group the cookie does not list: it cannot be chosen, and a request naming it is answered `front.group_not_allowed` |

In phase 2 the answer is the development identity's made-up user and group.

**The sign-in checked when the panel opens.** A request carrying
`X-PenguinSlicer-In: onshape`, from a cookie that holds Onshape's tokens, has the front
server renew those tokens first when the cookie's own expiry time for the access token is
within 300 seconds or past. Renewed: the answer is as above and sets the cookie with the new
pair. Onshape refusing the renewal: `401` `front.not_signed_in` at once, never the quiet
retry; the page shows Connect in place of the step and does not ask Onshape's page for a
click until this request has answered `200`. Onshape not answering it: `503`
`front.onshape_unreachable`, a quiet retry. The renewal is no call of Onshape's interface
(believed not to be counted against the year's calls); the line `onshape_renewal` with `why`
`opening` records it, with Onshape's reason for a refusal
([the log lines](onshape-front-server.md#the-log-lines)). Outside the panel, or far from the
expiry time, `GET /api/me` asks nothing of Onshape for the sign-in.

**The groups read again.** Once 30 days have passed since the last reading, this request reads
the user's Onshape groups again before it answers, and a reading that fails leaves the answer as
the cookie has it. Two more fields, `configurations` and `last_printer`, are described with it
([Choosing a printer](#choosing-a-printer)).

See [examples/wizard-front/me.json](examples/wizard-front/me.json).

**Signed in:** yes. **Group:** none. **Repeat:** safe; a repeat whose cookie holds the fresh
reading makes no call, and one whose tokens were just renewed renews nothing. **Phase:** 2;
the sign-in checked at opening Sun 2026-12-06; the groups read after 30 days with choosing a
printer.

## The configuration

### `GET /api/configuration` — read it

**For:** the current group's configuration, whole and always usable, when a page opens (and so
after every sign-in) and when the user presses the reload glyph
([Reading it](../front/README.md#reading-it)).

**Answers.** `200`:

| Field | Meaning |
|---|---|
| `configuration` | The document, as [the configuration's contract](configuration.md) defines it. Never an invalid one |
| `source` | `"group"` when it is the group's own saved document; `"default"` when it is the built-in default, because the group has none or because its saved document is invalid |
| `name` | The name of the configuration in use, which the header shows after "Config: ": the group's name with `source` `"group"`, and `"PenguinSlicer default"` with `"default"` |
| `revision` | The state bucket's marker of the group's saved document as it stands, invalid or not, or `null` when the group has no saved document. A write names it |

A saved document that is invalid is answered as the default and is never an error: the saved
file is left untouched and the front server writes to the log what is wrong
([When a document is invalid](configuration.md#when-a-document-is-invalid)). The wizard has no
screen for it.

**Signed in:** yes. **Group:** yes. **Repeat:** safe. **Phase:** 2. This is the answer
to a read without `shape=new`, a page of before's; with it, the answer is
[`GET /api/configuration?shape=new`](#get-apiconfigurationshapenew).

### `PUT /api/configuration` — write it

**For:** the configuration's edit screens. Built in phase 2 with a whole format 1 document in
its body, which no page sent; from stage 1 it takes only the differences in format 2
([`PUT /api/configuration`, format 2](#put-apiconfiguration-format-2)), and a format 1 body
is refused (`422` `front.configuration_invalid`, by rule 2), so `config/<group>.json` is never
written again.

The phase 2 body was
[examples/wizard-front/configuration-write-request.json](examples/wizard-front/configuration-write-request.json),
`{"based_on": "<revision from the read>", "configuration": { "format": 1, "...": "..." }}`,
and its `200` answer
[examples/wizard-front/configuration-written.json](examples/wizard-front/configuration-written.json);
the wizard's fakes still answer with it.

**Signed in:** yes. **Group:** yes. **Mark:** yes. **Phase:** 2, format 2 from stage 1.

## The table of settings

### `GET /api/settings-table`

**For:** advanced settings, the changes box and the plate summary, which are drawn from the table
of settings; and the plate's size and height, from the printer the configuration names. The
page asks for it when the page opens, since the Layout step takes the plate's size and height
from it and the plate summary and the changes box take each profile's values from it; it asks
again only after a reload, or when the configuration it reads again names a printer the table
it holds does not have.

**Answers.** `200`, the [table of settings](settings-table.md) as the slice service that is
running supplies it, unchanged and whole, with the profile catalog's names in it. The front
server keeps no copy from one start to the next
([The list of settings and the profile catalog's names](../front/README.md#the-list-of-settings-and-the-profile-catalogs-names)).
It is a few hundred kilobytes and is sent compressed when the browser accepts it. `503`
`front.slice_unreachable` when the slice service does not answer.

**Signed in:** yes. **Group:** none: the table is the slice service's, the same for every
group. **Repeat:** safe. **Phase:** 2. That is format 1, for a page of before; with
`?format=2` the answer is [format 2](settings-table.md#format-2), passed through the same way
([The configuration format 2, its history and the catalog](#the-configuration-format-2-its-history-and-the-catalog)).

## Parts

### `POST /api/parts` — upload one part

**For:** checking and keeping one part at the moment the user adds it, so that a part that
cannot be sliced is refused on the Parts step before anything is laid out
([Check a part when it arrives](../slice/README.md#check-a-part-when-it-arrives)). A part
comes from a [part set](part-set.md); each of its parts is uploaded by itself.

**Request.** The query parameter `units`, `mm` or `in`: the part's units label, which for a
file is the switch beside the upload area and from phase 4 the Onshape document's units; it is
not assumed to equal the configuration's `upload_units`. The body is the part's binary STL,
the part set's `stl_bytes` exactly, with `Content-Type: application/octet-stream` and a
`Content-Length`. Neither the page nor the front server changes a byte.

The page checks the size itself first and sends nothing over 7,864,320 bytes, "7.5 MB" (the
plate configuration's [limit for one part](plate-configuration.md#limits)). The front
server refuses a `Content-Length` over that limit, 7,864,321 bytes or more, before reading the
body, with the slice service's own report for that limit, and passes the rest through to the
slice service in pieces with the user key and the label.

**Answers.**

| Status | When | Body |
|---|---|---|
| `201` | The part passes the checks and is kept in the part store | The part's record, below |
| `413` | Over 7,864,320 bytes, or over 157,284 triangles | `slice.part_too_detailed` |
| `422` | The slice service's checks refuse the part: not readable as a part, a text STL, too small or flat, nothing to print, too large for every printer of the catalog | The slice service's report (`slice.part_unreadable`, `slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large`). The page shows it as a notification and does not add the part ([A part that cannot be used](../wizard/README.md#a-part-that-cannot-be-used)) |
| `400` | No units label, or one that is neither `mm` nor `in` | `slice.bad_units` |
| `400` | No `Content-Length` | `front.bad_request` |
| `429` | The user is uploading faster than the front server allows (the figure is the builder's) | `front.too_many_requests`, with `Retry-After`; a quiet retry |
| `503` | The slice service does not answer | `front.slice_unreachable`; a quiet retry |

The part's record, the slice service's answer passed unchanged:

```json
{
  "sha256": "9f2c…64 lowercase hexadecimal characters…",
  "units": "in",
  "measurements": {"triangles": 1288, "size_mm": [50.8, 50.8, 4.775], "volume_mm3": 9910.4},
  "warnings": [
    {"code": "slice.part_not_watertight",
     "message": "This part is not watertight: its mesh has 14 open edges in 2 places. …",
     "detail": "…"}
  ]
}
```

See [examples/wizard-front/part-record.json](examples/wizard-front/part-record.json).

| Field | Meaning |
|---|---|
| `sha256` | The SHA-256 hash of the bytes, by which the plate configuration names the part. The page compares it with the hash it made itself, and uploads again once if they differ |
| `units` | The label it was kept under; with `sha256` it names one entry of the part store |
| `measurements` | `triangles`; `size_mm`, the bounding box in millimetres after the scale; `volume_mm3`, or `null` for a surface that is not closed |
| `warnings` | The slice service's warnings about the part, in the shape of the sliced file's `part_warnings` ([the sliced file](sliced-file.md#summary)), possibly empty. The part is added and each warning is shown on its row in amber. The part's name is not sent with an upload, so a warning here carries no `where` and its sentence does not name the part; the row it is shown on does |

**Signed in:** yes. **Group:** yes, for the log and the check. **Mark:** yes. **Repeat:** the
same bytes under the same units answer the same record and count as a use. **Phase:** 2.

## Slice jobs

### Submitting a plate configuration

#### `POST /api/slices`

**For:** slicing a plate: entering the Preview step with a plate not yet sliced as it stands,
Slice again, and the page submitting again by itself, also when the plate changes under the
Preview or Send step ([Slicing](../wizard/README.md#slicing)).

**Request.** The body is a [plate configuration](plate-configuration.md) in its phase 2 form:
parts named by `sha256` and `units` with no files, the plate's `plate_id` and the submission's
`submission_id` ([The plate and the submission](plate-configuration.md#the-plate-and-the-submission)),
the three profile names and the `overrides`, made from the configuration and the user's
changes as that contract's table says. The front server passes it to the slice service with
the user key, and notes the current group beside the slice job for the log and for storing its
sliced file. At most 1 MB; the front server refuses a larger body before reading it, with the
slice service's report for that limit.

**Answers.**

| Status | When | Body | The page |
|---|---|---|---|
| `202` | Accepted, or a repeat of a submission already accepted | The slice job, below | Keeps the slice job's id and the time it submitted in the browser's storage, and opens its progress stream |
| `422` | The plate configuration names parts the part store does not hold | `slice.part_missing`, with `where.missing_parts` ([Parts missing from the part store](plate-configuration.md#parts-missing-from-the-part-store)) | Uploads those parts again and submits again with the same `submission_id`, showing nothing |
| `422` or `400` | The plate is refused by the slice service's checks: its form, its size, its profiles or settings, a part too large for the plate's printer, its placement | The slice service's report (`slice.bad_plate_configuration`, `slice.too_many_instances`, `slice.too_many_parts`, `slice.unknown_printer`, `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.part_too_large`, `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close`) | Shows it ([When a slice fails](../wizard/README.md#when-a-slice-fails)) |
| `503` | **The busy answer:** one slice running and four waiting, no more may wait | `slice.busy`, "The slicer is busy with other plates." | An amber message with Slice again; never retries by itself |
| `503` | **The stopping answer:** the slice service has been asked to stop, as at a deploy, and takes no new slice job | `slice.stopping`, `retryable` true | Shows the slice as waiting, with a stage line that the slicer is restarting, and submits again by itself with the same `submission_id`, for up to 300 seconds; past them, the panel line says the server could not be reached |
| `429` | The user is submitting faster than the front server allows (the figure is the builder's) | `front.too_many_requests`, with `Retry-After` | A quiet retry |
| `503` | The slice service does not answer | `front.slice_unreachable` | A quiet retry |

The stopping answer is not the busy answer, so that a deploy that goes as designed never tells
a user the slicer is busy. The front server holds no submission back for later; it passes the
slice service's answer at once
([What a user sees while the slice service stops](../slice/README.md#what-a-user-sees-while-the-slice-service-stops)).
`slice.stopping` is the slice service's code and is named here; its guide's details follow
this name.

The slice job, in the answer to a submission:

```json
{"slice": {"id": "3f9a1c2b", "plate_id": "…", "submission_id": "…", "progress": { "job": "3f9a1c2b", "state": "queued", "ahead": 2, "...": "..." }}}
```

`progress` is the slice job's latest [progress report](progress-report.md) when the answer is
made: its first, `queued` with `ahead`, or a later one when the slice has already started, as
it does at once when nothing is ahead of it. See
[examples/wizard-front/slice-accepted.json](examples/wizard-front/slice-accepted.json).

**Signed in:** yes. **Group:** yes. **Mark:** yes. **Repeat:** recognised by the slice
service by the user key and `submission_id`: a repeat of a submission it accepted is answered
`202` with the first attempt's slice job and starts nothing, replaces nothing and takes no
place ([A plate configuration submitted twice](../slice/README.md#a-plate-configuration-submitted-twice)).
A submission that was refused started no slice job and may be sent again with the same value.
Within one plate, a new `submission_id` with the same `plate_id` replaces that plate's earlier
unfinished slice job, whose last report is `cancelled` with `cancel_reason` `replaced`; a
slice job is never replaced by another plate's. Nothing limits how many slice jobs one user
has. **Phase:** 2.

### Asking about a slice job

#### `GET /api/slices/<slice>`

**For:** a page that has lost its state and asks what became of the slice job whose id it
kept ([A page that comes back](../front/README.md#a-page-that-comes-back)); and, should
progress streams prove to be held back by the hosts, the request a page makes every second or
two in place of a stream ([Progress streams](#progress-streams)).

**Answers.** The front server asks the slice service, which remembers a slice job for two
hours after it ends, and looks in the state bucket for its sliced file. The answer is always
the slice job's latest progress report as the front server reckons it:

```json
{"progress": { "job": "3f9a1c2b", "state": "done", "sequence": 41, "...": "...", "sliced_file": { "...": "..." }}}
```

See [examples/wizard-front/slice-done.json](examples/wizard-front/slice-done.json).

| Answer | Status | `progress` | When | The page ([Coming back](../wizard/README.md#coming-back-to-running-work)) |
|---|---|---|---|---|
| Waiting or running | `200` | `state` `queued` (with `ahead`) or `running` | The slice service says so; also when the slice has ended but its sliced file is not yet stored | The Preview step, with its progress |
| Finished | `200` | `state` `done`, with the field `sliced_file`, the sliced file's details ([below](#the-sliced-files-details)) | The sliced file is stored and not expired | The Preview step, with the result |
| Ended in an error | `200` | `state` `failed`, with `error` | The slice failed | The Preview step, with the failure |
| Expired | `200` | `state` `failed`, with `error` `front.sliced_file_expired` | The sliced file was stored and has since expired | The plate as it was; the expired message on the Preview and Send steps |
| Replaced | `200` | `state` `cancelled`, `cancel_reason` `replaced` | A later slice job of the same plate replaced it | Nothing: it follows the later one |
| Ended because the slice service was asked to stop | `200` | `state` `cancelled`, `cancel_reason` `shutdown` | It was still waiting when the slice service was asked to stop | Submits the plate again by itself, with a new `submission_id` |
| Unknown | `404` | none: the body is `front.slice_unknown` | Neither the slice service nor the state bucket knows it, or it is another user's, or the front server holds a `lost` record of it (a done slice job whose sliced file was gone before it was stored), while the slice service may still know it | Decides from the time it kept: submitted less than two hours ago, the slice service restarted, so it uploads the parts and submits again; more, the sliced file has expired |

How a page tells the cancel at a stop from a replacement is the progress report's
`cancel_reason` ([A slice job's reports](progress-report.md#a-slice-jobs-reports)); there is
no cancel by hand, so `requested` never reaches a page.

**The reports the front server passes.** The front server passes the slice service's reports
with their own `sequence`, and holds back the `done` report until the sliced file and its
summary are stored, adding to it the field `sliced_file`. Until then a page sees the slice
service's last report before `done`. A `done` report whose sliced file is over 50 MB, which the
front server refuses to store, reaches the page instead as `failed`, with the same `sequence`
and the error `front.sliced_file_too_large`. The front server keeps the `done` report beside
the sliced file, so that it can answer after the slice service has forgotten the slice job;
the expired answer is that report turned `failed`, with `sequence` one more.

**Signed in:** yes. **Group:** yes. **Repeat:** safe. **Phase:** 2.

### Progress streams

A **progress stream** is one connection on which the front server sends a job's progress
reports as they happen, as server-sent events. The page opens it with `fetch`, so that it
sends the same headers as any request and can read an error report when the stream is refused.
The front server feeds every page's stream from the one stream it holds on each unfinished
slice job, so three tabs watching one slice job cost the slice service one connection
([The front server follows every slice job itself](../front/README.md#the-front-server-follows-every-slice-job-itself)).

#### `GET /api/slices/<slice>/events`

**Answers.** `200`, `Content-Type: text/event-stream`, then events:

```
event: version
data: {"version": "20261127T221405Z-ab12cd3"}

event: progress
id: 17
data: {"job": "3f9a1c2b", "state": "running", "stage": "generating_infill", "...": "..."}

: keep-alive

event: progress
id: 41
data: {"job": "3f9a1c2b", "state": "done", "...": "...", "sliced_file": {"...": "..."}}
```

See [examples/wizard-front/slice-events.txt](examples/wizard-front/slice-events.txt).

- The first event is `version`, the front server's version, since a page reading a stream may
  not see its headers.
- The second is the latest progress report at once, so a page that connects late or
  reconnects catches up in one event. Each `progress` event's `id` is the report's `sequence`.
- A comment line (`:`) is sent at least every fifteen seconds while there is nothing to report,
  because Cloudflare closes a request after 125 seconds without data and Railway after five
  minutes ([Progress streams](../docs/architecture.md#progress-streams)).
- The reports are those of [Asking about a slice job](#asking-about-a-slice-job): `done` only
  once the sliced file is stored, and carrying `sliced_file`.
- After a final report (`done`, `failed`, `cancelled`) the front server closes the stream.
  Railway closes any request after fifteen minutes, and every restart of the front server
  closes every stream; the page reopens a stream that closed before a final report, silently.

**Refused before the stream starts,** with an ordinary JSON answer: `401`, `403`, `404`
`front.slice_unknown`, and `429` `front.too_many_streams` when the user already holds four
progress streams, on slice jobs and delivery jobs together. That refusal is not a quiet retry;
what the page then shows is open ([Left open by the guides](#left-open-by-the-guides)).

**A stream that cannot be had.** A stream that has failed to reopen for 20 seconds, or that is
open and has carried nothing, not even a comment line, for 45 seconds, counts as a failed
request: the page shows the panel line and keeps reopening for up to 300 seconds
([When the server is slow](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)).
Should Cloudflare or Railway hold a stream's events back, the page asks
[`GET /api/slices/<slice>`](#asking-about-a-slice-job) every second or two instead, which
answers the same latest report
([Whether progress arrives as it is sent](../front/README.md#whether-progress-arrives-as-it-is-sent)).

**Signed in:** yes. **Group:** yes. **Repeat:** safe; reopening starts from the latest
report. **Phase:** 2.

## The sliced file

A sliced file is kept until two hours after its slice ended, or two hours after its last print
ended, whichever is later; before phase 5 nothing is printed, so two hours after the slice
ended is the whole rule. Past that the front server refuses it as expired and deletes it
([How long a sliced file lives](../front/README.md#how-long-a-sliced-file-lives)).

### The sliced file's details

The **sliced file's details** are one JSON object, carried by the `done` report as its field
`sliced_file` and answered by `GET /api/slices/<slice>/summary`:

| Field | Meaning |
|---|---|
| `slice` | The slice job's id |
| `file` | The sliced file's name ([the sliced file](sliced-file.md#name)), the name a download is offered under |
| `size_bytes` | Its size, which the Send step's download notification gives |
| `summary` | The summary the slice service gave beside the file, unchanged ([the sliced file](sliced-file.md#summary)): instances, print time, filament in metres and grams, layers, Orca's warnings and the part warnings |
| `slice_ended_at` | When its slice ended |
| `expires_at` | The moment the front server will refuse it, as the front server reckons it; `null` while a delivery job that uses it has not ended |
| `expires_in_s` | Seconds from this answer to `expires_at`; `null` with it. The page counts these on its own clock from the moment the answer arrived and shows, at that moment, that the plate's slice has expired ([A sliced plate that expires](../wizard/README.md#a-sliced-plate-that-expires)) |

From phase 5 the moment moves when a print of the plate ends; the new moment reaches the page
in the delivery job's final report ([A delivery job's progress report](#a-delivery-jobs-progress-report)) and
in [`GET /api/printer/mine`](#get-apiprintermine)
([Telling the page when a sliced file expires](../front/README.md#telling-the-page-when-a-sliced-file-expires)).

### `GET /api/slices/<slice>/summary`

**For:** the Preview step's print time, filament and warnings, and the moment of expiry, for a
page that has the slice job's id but not its `done` report.

**Answers.** `200` `{"sliced_file": <the sliced file's details>}`
([examples/wizard-front/slice-summary.json](examples/wizard-front/slice-summary.json)). `409`
`front.sliced_file_not_ready` while the slice job has not finished, or its sliced file is not
yet stored. `410` `front.sliced_file_expired` once it has expired, or has gone from the state
bucket by any other means. `404` `front.slice_unknown` for a slice job not known, or another
user's.

**Signed in:** yes. **Group:** yes. **Repeat:** safe. **Phase:** 2.

### `GET /api/slices/<slice>/file`

**For:** the sliced file itself, from the state bucket's copy, for the Preview step to draw
and for Download. The browser never stores a sliced file, and no request takes one from a
browser.

**Answers.** `200`, `Content-Type: application/octet-stream`, `Content-Length`, and
`Content-Disposition: attachment; filename="<file>"`, the name of the sliced file's details. At
most 50 MB. The front server passes it through without holding it whole. The same refusals as
`/summary`: `409` `front.sliced_file_not_ready`, `410` `front.sliced_file_expired` (a preview
or a download of a file that has gone is told it has expired and the plate must be sliced
again), `404` `front.slice_unknown`.

The page fetches it with its headers for the Preview step, and for Download may instead follow
a plain link with the current group in the query (`?group=<id>`), so that the browser saves the
file without the page holding it.

**Signed in:** yes. **Group:** yes, in the header or the query. **Repeat:** safe; a fetch cut
off is fetched again from the start. **Phase:** 2.

## The page's reports about itself

A failure that happens only in the browser reaches no server by itself, and a target for
drawing speed checked only before a release says nothing of users' own machines. So the page
reports both, and the front server writes one log line for each report
([What the wizard reports about itself](../wizard/README.md#what-the-wizard-reports-about-itself),
[What the wizard's guide asks of the front server](../front/README.md#what-the-wizards-guide-asks-of-the-front-server)).

Both kinds share these rules:

- A report never holds a part's bytes or geometry, a part's name in a drawing summary, or the
  contents of the browser's storage. The front server writes only the fields listed below,
  cuts each string to the length given, and drops anything else a report carries, since a
  report comes from a browser like any other request.
- The page sends at most a few reports a minute, and the front server holds each page to the
  same limit itself, counted for the signed-in user and the report's `page`, a random id the
  page makes when it loads (the figure is the builder's); inside Onshape's panel, from
  phase 4, `page` is [the page id](onshape-front-server.md#the-page-id) the front server
  wrote into the page. Past it the answer is `429` `front.too_many_reports`.
- A report that cannot be sent, or is refused, is dropped: the page does not retry it, so a
  report can never loop.
- **Answers:** `204`, no body; or `429` as above; or the refusals every request can meet.
- **Signed in:** yes; a page that is not signed in drops its reports. **Group:** sent when the
  page has one, and written in the line; never refused for it. **Mark:** yes. **Repeat:** not
  retried; a duplicate costs one log line. **Phase:** 2.

### `POST /api/reports/failure`

```json
{"page": "c1e0…", "what": "part_not_drawable", "step": "parts", "browser": "Chrome", "browser_version": "131.0", "software_3d": true, "part_sha256": "9f2c…", "detail": "RangeError at mesh.js:212"}
```

See [examples/wizard-front/report-failure-request.json](examples/wizard-front/report-failure-request.json).

| Field | Required | Meaning |
|---|---|---|
| `page` | yes | The page's random id |
| `what` | yes | What failed: `part_not_drawable` (a part the slice service accepted and the page cannot draw), `storage_refused`, `storage_cleared`, `drawing_context_lost`, `layout_failed` (the layout code failing on a part), `page_failed` (the page's own code failing), `loop_guard_tripped` (the page's loop guard stopped a request path, a message to Onshape's page or a kind of the page's lines that passed its ceiling; `detail` names the primitive, the kind, the count, the window and the first frames of the stack) |
| `step` | yes | `parts`, `settings`, `advanced`, `layout`, `preview`, `send`, or `none` |
| `browser`, `browser_version` | yes | As the browser gives them; at most 40 characters each |
| `software_3d` | yes | Whether the browser draws 3D in software |
| `part_sha256` | no | The hash of the part concerned, by which it is found in the slice service's own lines |
| `detail` | no | The error's own message and where in the page's code it arose, at most 1,000 characters; never a part's name, bytes or geometry, or anything from the storage |

The page's version comes from `X-PenguinSlicer-Page`.

### `POST /api/reports/drawing`

One summary for each use of the Layout view and of the Preview step, never frame by frame:

| Field | Required | Meaning |
|---|---|---|
| `page` | yes | The page's random id |
| `view` | yes | `layout` or `preview` |
| `fps_typical`, `fps_worst` | yes | Frames a second, typical and worst |
| `first_layer_ms` | with `preview` | Milliseconds from opening the Preview step to the first layer drawn |
| `longest_hold_ms` | yes | The longest stretch the main thread was held |
| `instances` | yes | The instances drawn |
| `sliced_file_bytes`, `sliced_file_lines` | with `preview` | The sliced file's size and its lines drawn |
| `browser`, `browser_version`, `os` | yes | As the browser gives them; at most 40 characters each |
| `drawing` | yes | `graphics_card` or `software` |
| `graphics_card` | no | The card's name as the browser gives it, at most 120 characters |
| `processors`, `memory_gb` | no | As the browser reports them |
| `panel_width_px`, `pixel_ratio` | yes | The panel's width and the screen's pixel density |
| `in_onshape` | yes | Whether the wizard is inside Onshape's panel |

See [examples/wizard-front/report-drawing-request.json](examples/wizard-front/report-drawing-request.json).

## The printer, from phase 5

Everything here is built in phase 5, for one printer an Onshape group pairs. Stage 2 gives an
Onshape group several printers behind several printer connectors
([Several printers and other Bambu Lab models](#several-printers-and-other-bambu-lab-models)):
from then on a front server of now answers `POST` and `DELETE /api/printer/pairing`
`404 front.no_such_request`, keeps `GET /api/printer` for pages of before, and the sections
below on pairing and unpairing say what a front server of before answers, which a page still
reads. The front server answers each request by calling the
relay of [printer delivery](../delivery/README.md), which runs inside the front server's
process, with the signed-in user (the user key and the display name) and the current group,
already checked against the cookie; the relay never sees the cookie. How the front server
calls the relay, and what the relay hands back, is fixed by
[the relay and its caller](relay-caller.md). Where printer delivery's guide leaves an item
undecided, this section builds its recommendation, so that the three builders build the same
thing; a ruling against a recommendation changes this section.

What each answer is made of, field by field, is written out here and in a complete example
file for each request and each answer, in
[examples/wizard-front/](examples/wizard-front/README.md). An answer described here is never
"as" another: where two answers carry the same object (the printer, a delivery job, a
delivery job's progress report), it is defined once under its own heading and each answer
names it.

### Rules for every printer request

- **Signed in:** every request; without a readable cookie in date, `401`
  `front.not_signed_in`, as for any request.
- **Group:** every request acts for the current group, named in `X-PenguinSlicer-Group` (a
  `GET` may carry it in the query parameter `group` instead); a request that names none, or
  one the cookie does not list, is `403` `front.group_not_allowed`, and never reaches the
  relay.
- **Mark:** every `POST` and `DELETE` carries the wizard's mark, sent from phase 2 and checked
  from phase 3 (`403` `front.not_from_wizard`).
- **Every answer** carries `X-PenguinSlicer-Version` and `Cache-Control: no-store`, as every
  answer of the front server does.
- **Error reports.** Printer delivery's refusals are `delivery.*` reports, which the front
  server passes unchanged with the status the relay gives; the front server's own are
  `front.*`. Every code a page can meet on these requests, its status and what the page does
  with it are in [The codes of the printer requests](#the-codes-of-the-printer-requests).
- **A delivery job is its group's.** Every user of the group may follow, cancel, stop
  following and stop any delivery job of the group: there are no permissions inside a group
  ([the design's Security](../docs/specs/2026-12-03-printer-after-first-prints-design.md#security)).
  Every request that names a delivery job (`/api/printer/deliveries/<delivery>`, the three
  below it, and the print stop) answers any user of the group, and answers `404` `front.delivery_unknown`
  for a delivery job of another group and for one not known, the two alike in status and
  body; its `detail` reads "no delivery job `<id>` in group `<group>`"
  ([printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json)).
  `GET /api/printer/mine` stays the signed-in user's own. A user who did not send the print
  sees its card where the busy card was, drawn from `current` at each status answer, with the
  same one button as the sender
  ([printer-printing-anothers.json](examples/wizard-front/printer-printing-anothers.json)).
- **Limits,** counted by printer delivery for the signed-in user, each refused `429`
  `delivery.rate_limited` with a `Retry-After` header in whole seconds, 1 to 60, whose
  sentence names the wait: in seconds when `Retry-After` is 30 or less ("Wait 12 seconds,
  then try again."), and as a minute when it is 31 to 60 ("Wait a minute, then try again.",
  as the wizard's guide quotes it), so that the sentence never promises less than the header
  asks. Each of the limited requests below lists this `429` among its answers:

  | Requests | Each minute, for one user |
  |---|---|
  | `GET /api/printer`, `GET /api/printer/mine` and a `POST /api/printer/deliveries` that is a repeat of a live send, together | 120 |
  | `GET /api/printer/deliveries/<delivery>` | 120 |
  | `POST /api/printer/deliveries` that is not a repeat, `POST …/cancel`, `POST …/stop-following`, `POST /api/printer/print-stop`, `POST /api/printer/warning-answer` and `DELETE /api/printer/pairing`, together | 10 |
  | `POST /api/printer/pairing` answered with a wrong code | 10 |

  A progress stream counts toward the user's four progress streams, on slice jobs and
  delivery jobs together ([Progress streams](#progress-streams)), and not toward these. A page
  that asks for the printer's status every 10 seconds in each of four tabs uses 24 of its 120
  in a minute, and the tab that has just paired adds at most 30 in that minute, 54 of 120 in
  all.
- **Times and lengths of time.** A time is RFC 3339 in UTC to the second, as everywhere. A
  length of time the front server or the relay reckons (`silent_for_s`, `stale_age_s`,
  `waited_s`, `expires_in_s`) is whole seconds. A delivery job's progress report carries
  `elapsed_s` and `expected_s` to one decimal place (`1503.4`), as
  [the progress report](progress-report.md) allows.
- **Ids.** A delivery job's id is made by printer delivery, `j` and eight lowercase
  hexadecimal digits (`j5b20e7c4`); the page treats it as opaque, as every id.
- **Presence of fields.** In the printer object, its `current` and `last_print`, a delivery
  job object and `GET /api/printer/mine`, every field is always present and is `null` where
  it does not apply. A delivery job's progress report, like every progress report, leaves out
  a field it does not carry.

### The printer object

`GET /api/printer` answers it, and so do pairing and unpairing, as `{"printer": <the printer
object>}`. It is the current group's printer as the front server knows it at the moment of
the answer.

| Field | Type | Meaning |
|---|---|---|
| `state` | string | One of the eleven states below |
| `name` | string or null | The printer's name as the printer itself reports it, sent by the connector when it offered its pairing code and kept in the paired-printer record; at most 64 characters; never empty (a printer that reports no name is named by its model, such as "Bambu Lab H2S"; a printer paired by its address, whose record names no model, is named "Bambu Lab printer" until a sync names a model the relay's tables know, by the model id, the model's name or the first three characters of the serial number, and then by that model in every state, offline included; the relay keeps the sync in memory only, so after a restart of the front server the name is "Bambu Lab printer" again until the connector's first sync). `null` only with `no_printer` |
| `pairing` | string or null | `awaiting_connector` from the moment the code is typed until the connector has collected its token, then `complete`. `null` only with `no_printer` |
| `silent_for_s` | integer or null | With `offline` only: the seconds since the connector's last sync, or, with `silent_at_least` true, since the front server started. `null` in every other state |
| `silent_at_least` | boolean or null | With `offline` only: `true` when the front server has no recorded time of the connector's last sync (the connector went silent before the front server started, and its offline time was never written), so that `silent_for_s` is a lower bound ("The printer connector has been offline for at least 3 minutes."); `false` when `silent_for_s` is exact. `null` in every other state |
| `current` | object or null | The print going on now, below |
| `last_print` | object or null | The group's last delivery job that has ended, below |
| `connector` | object or null | `{"code_of": "fd9f31483dc2", "build_time": "2026-12-05T22:03:11Z", "outdated": false}`: the code id and build time the connector named in its last request ([the connector and the relay](connector-relay.md#every-request)), each `null` when not known, kept for support and deciding nothing; the page shows neither. Its `version`, which no page read, is retired on Sat 2026-12-05 and no longer sent. Then whether the relay lists an ability the connector did not list in that request (`X-PenguinSlicer-Abilities`). `null` while the relay has heard nothing from the connector since the front server started, and with `no_printer` |
| `nozzle`, `filament_sources`, `for_plate` | object, list, object, each or null | The nozzle and the filament sources as the printer reports them, and the relay's verdict on one sliced plate: [The nozzle, the filament sources and the plate](#the-nozzle-the-filament-sources-and-the-plate) |
| `id`, `serial_end`, `address`, `address_source`, `connector_os`, `paired`, `outage`, `followed`, `connection_change` | (below) | [The printer object gains](#the-printer-object-gains), for a printer that cannot be connected to |
| `camera` | object or null | Whether a camera picture can be asked for: [A camera picture](#a-camera-picture) |
| `last_ending`, `printer_notice` | object or null | How the printer's last print ended, and a health report standing on an idle printer: [The last print's ending and the printer's state](#the-last-prints-ending-and-the-printers-state) |

**`state`.** The rules are tried in order; the first that holds decides.

| Order | `state` | When | The printer-status icon ([its guide](../wizard/README.md#the-printer-status-icon)) |
|---|---|---|---|
| 1 | `no_printer` | The current group has no paired-printer record | No printer |
| 2 | `not_heard_from` | A code was typed and the connector has not yet collected its token (`pairing` `awaiting_connector`); a record whose token is not collected within fifteen minutes of the typing is removed, and the state is then `no_printer` | The grey dot and "…" |
| 3 | `offline` | The connector's last sync is more than two minutes old; or the connector has not synced since the later of two moments, the collection of its token and the start of the front server, and that moment is more than two minutes ago | Not connected ([the icon's word](#the-printer-object-gains)) |
| 4 | `not_heard_from` | The relay does not yet know the printer's status: the connector has not synced since that moment, or has synced without a status of the printer | The grey dot and "…" |
| 5 | `sending`, `starting`, `preparing`, `printing` or `waiting_for_person` | A delivery job of the group has not ended: its stage decides, by the table below | Sending, Preparing, Printing or Waiting |
| 6 | `unreachable` | The connector answers, but reports that it cannot reach the printer | Not connected |
| 7 | `not_understood` | The connector reports a main state of the printer that printer delivery does not know | The grey dot and "?" |
| 8 | `preparing`, `printing` or `waiting_for_person` | The printer reports a print going on that has no delivery job (started at its own screen): `waiting_for_person` when paused, `preparing` until the printer says it prints, by the rule of [the delivery job's stage `preparing`](#a-delivery-jobs-progress-report), `printing` after | Preparing, Printing or Waiting |
| 9 | `free` | The printer reports no print going, whatever its main state (`IDLE`, `FINISH` or `FAILED`) and whatever its last print did | Free |

The state `failed`, once rule 9, is retired: a front server of now never sends it, and a page
of now reads it from a front server of before as `free`. How the last print ended is
`last_ending`; a health report standing while no print is going never moves `state`: it is a
printer notice or nothing ([The last print's ending and the printer's state](#the-last-prints-ending-and-the-printers-state)).

A delivery job's stage gives the state of rule 5:

| The delivery job's `stage` | `state` |
|---|---|
| `waiting_for_connector`, `waiting_for_printer`, `waiting_for_earlier_print`, `downloading`, `uploading` | `sending` |
| `starting`, `start_not_shown` | `starting` |
| `preparing` | `preparing` |
| `printing` | `printing` |
| `waiting_for_person` | `waiting_for_person` |

A front server of before the stage `preparing` sent `heating` where this one sends `preparing`
(for a delivery job's `printing` while the printer's stage was `heating_bed` or
`heating_nozzle`, and for a print at the printer in those stages), and never sends `preparing`.
A page reads `heating` as `preparing`. Example:
[printer-preparing-yours.json](examples/wizard-front/printer-preparing-yours.json). A page of
before `preparing` meets a state it does not
know and shows the grey dot until it reloads for the new version ([Old and new versions
together](../docs/architecture.md#old-and-new-versions-together)); a page of this version
against a front server of before shows Preparing where that one said `heating`.

A printer is free for a send after any ending: the printer cannot tell whether a person has
cleared the plate, and the Send step's reminder asks the user to look. A delivery job that
ends by Stop following, or that the relay gives up after a day without word, leaves the state
to whatever the connector next reports (rules 3, 4 and 6 to 9), and how the print ended is in
`last_print.ended`.

**`current`**, the print going on now, is not `null` in the states of rules 5 and 8, and in
the states of rules 3, 4, 6 and 7 when a delivery job of the group has not ended (a followed
print whose connector or printer has gone quiet, or a print being followed when the front
server restarted). It is `null` otherwise.

| Field | Type | Meaning |
|---|---|---|
| `from_penguinslicer` | boolean | `true` for a delivery job; `false` for a print started at the printer's own screen |
| `sender` | object or null | `{"name": "Alex Chen", "you": false}`: the sender's display name, and whether the sender is the signed-in user, decided by user key and never by name. `null` when `from_penguinslicer` is false |
| `description` | string or null | The one-line description of the plate, written by the front server ([The one-line description of a plate](#the-one-line-description-of-a-plate)). `null` when `from_penguinslicer` is false |
| `delivery` | string or null | The delivery job's id, for every user of the group; `null` only for a print started at the printer |
| `sent_at` | string or null | When the send was accepted; `null` for a print started at the printer |
| `print` | string or null | The id a print stop names: the delivery job's id for a print sent from PenguinSlicer; for a print started at the printer, the id of the connector's watch of it, `w` and sixteen lowercase hexadecimal digits, a new one after every break in the watch. `null` for a print started at the printer while the connector reports no watch of it (a connector without the ability to stop a print, or none yet after a restart of the front server). The page treats it as opaque |
| `stop_offered` | boolean | `true` when the connector listed the ability to stop a print in its last request and the print's start has been allowed (for a print started at the printer, when `print` is not `null`); `false` otherwise. The page offers Stop print exactly when it is `true` |
| `print_stop` | object or null | The group's print stop of this print ([Stopping a print](#stopping-a-print), below); `null` when there is none |
| `pause_warning` | object or null | The warning the print is paused on, when it is one a user may answer from the page ([Answering a warning](#answering-a-warning), below); `null` otherwise, and `null` from a connector that does not list `warning_answers` |
| `percent` | number or null | The printer's own percent done, 0 to 100; `null` until the relay holds the print's figures to be this print's (below), during `sending`, and after a restart of the front server until the connector's next sync |
| `sent_percent` | integer or null | With `sending` only, the share of the plate on its way: of the sliced file's bytes, the share the connector has uploaded to the printer so far, in whole percent rounded down, 0 to 100, from the bytes its delivery job's report names (`bytes_sent`, `bytes_total`) while it uploads. `null` while the delivery job waits or the connector fetches the file (nothing has reached the printer yet), from the start on, for a print started at the printer, and whenever the connector has not reported both figures. The same for every user of the group. No time is given for the rest of the upload, since nothing measures it |
| `layer`, `total_layers` | integer or null | The layer printing now and the layers in all, as the printer reports them; `null` when not reported, and until the relay holds the print's figures to be this print's |
| `remaining_min` | integer or null | The printer's own minutes left; `null` when not reported, and until the relay holds the print's figures to be this print's. It stays while the print waits for a person |
| `printer_stages_seen` | list of strings | The stable names of the printer's stages this print has passed (`preparing_chamber`, `homing`, `leveling_bed`, `printing` and the rest of the relay's table), in the order first seen; a stage the relay's table does not list, and a stage in which the printer waits for a person, is never in it. Every name but `printing` is a stage of the printer's preparation. Empty before the first. The same for every user of the group |
| `printer_fault` | object or null | With `waiting_for_person`, the fault the printer waits on ([a fault](#a-fault), below); `null` otherwise |
| `at_the_printer` | string or null | With `waiting_for_person`, the relay's one fixed sentence: "Fix the error showing on the printer's screen, then resume the print from the printer's screen. To stop the print instead, press Stop print.", without its last sentence when `stop_offered` is `false`; for a warning of the sets `camera` and `bed` of [Answering a warning](#answering-a-warning), "If the same warning comes back and nothing is wrong, ignore it on the printer's screen." stands before that last sentence; `null` otherwise. The wait is said by `printer_fault`, and is never joined to a stage's name |
| `stale` | boolean | `true` when nothing fresh has been heard of the print for more than 40 seconds (at exactly 40 it is still fresh), and at once when the printer cannot be reached or its own reports no longer show a print they showed (the figures then being from the last report that showed it): the print has gone quiet ([A print that has gone quiet](../wizard/README.md#a-print-that-has-gone-quiet)). Always `false` for a print started at the printer |
| `stale_age_s` | integer or null | With `stale` true: the seconds since the last fresh word, as of this answer; `null` otherwise |

**This print's figures.** The relay keeps the first percent and layer it reads after the
start was allowed (for a print not sent from PenguinSlicer, when it first sees the print),
and holds the figures to be this print's once the printer, showing this print, reports a
stage of its preparation at layer 0 (the print file's first percent and minutes,
`M73 P0 R<minutes>`, stand at its head, before the start instructions that claim the
stages; a layer above 0 beside such a stage may still be the previous print's); or once the percent
is above zero and differs from that first percent, or the layer is at least 1, below the
layer count and differs from that first layer; then for the rest of the print. Until then
`percent`, `layer`, `total_layers` and `remaining_min` are each `null`, so the layer, layer
count, percent and minutes a previous print left on the printer are never shown as this
print's. From then on every figure the printer sends is given, 0 included: the H2S's first
real print gave 0 percent, layer 0 of 74 and 18 minutes from its first stage, six minutes
before its percent moved.

#### A fault

`printer_fault`, wherever it is carried:
`{"code": "0500-8061", "message": <the printer's sentence> or null, "kind": "print_error" or "health"}`,
with `"hint"` beside them when PenguinSlicer has one for the code
([example](examples/wizard-front/printer-waiting-with-hint.json)).

| Field | Type | Meaning |
|---|---|---|
| `code` | string | The fault's key as the printer reports it, in capital hexadecimal digits shown in groups of four joined by hyphens: eight digits for an error of the print (`0500-8061`), sixteen for a health report (`0300-1200-0002-0001`) |
| `message` | string or null | The printer's own sentence for that code, from the relay's table for the printer's model, which Orca ships ("No print plate detected. Please make sure it is placed correctly."); `null` when the table does not hold the code, holds it with no sentence, or no table serves the printer's model. A page quotes it, marked as the printer's, and shows it as its characters, never as markup |
| `kind` | string | `print_error` for the printer's error of the print, `health` for a health report. With both standing, the error of the print is the one given; of several health reports, the most serious |
| `hint` | string, optional | PenguinSlicer's own words beside the printer's sentence, from the relay's table of hints by code, each row dated when it was seen to apply ("This can also mean that something is still on the plate." for `0500-8086`); left out when the table holds none. Never the printer's words: a page shows it under the printer's sentence, apart from it and marked as PenguinSlicer's, as its characters. A page of before the field ignores it |

The waiting card shows the printer's sentence quoted with its code, or, when `message` is
`null`, the code with the page's own words that the printer gave no description of it (never
a blank line or an empty quotation), then the hint when there is one, then `at_the_printer`,
and no expected finish. A connector that does not
pass on the printer's report (a connector of the previous version) is shown as it reports:
its figures as it gives them, no stages, and no sentence of the fault, only its code.

#### Stopping a print

From the moment Send is pressed until the print ends, the card offers one of Cancel sending,
until the relay has allowed the start, and Stop print after. Any user of the group may stop
any print the printer is running, whoever sent it and wherever it was started
([`POST /api/printer/print-stop`](#post-apiprinterprint-stop--stop-a-print)).

**A print stop**, `current.print_stop`, and the same object in a delivery job's progress
report:

| Field | Type | Meaning |
|---|---|---|
| `state` | string | `asked` (written, not yet given to the connector), `given` (given to the connector in a sync's answer), `sent` (the connector said it told the printer to stop), `lapsed` (the connector did not tell the printer within a minute of the asking), `not_stopped` (the printer answered the stop message with a refusal, at once; or it still showed the print thirty seconds after it was told) |
| `by` | object | `{"name": "Sam Rivera", "you": true}`: who asked, and whether it was the signed-in user, decided by user key |
| `asked_at` | string | When it was asked |
| `error` | object or null | With `lapsed`, the [error report](error-report.md) `delivery.print_stop_lapsed`, "The print could not be stopped from here." and "Stop it on the printer's screen."; with `not_stopped`, `delivery.printer_refused_stop`, "The printer refused to stop the print." and "The print can be stopped on the printer's screen." when the printer refused it, else `delivery.printer_did_not_stop`, "The printer did not stop." and "Stop the print on the printer's screen."; `null` otherwise. Each `retryable` true |

While a print stop is `asked`, `given` or `sent` the page shows that it is stopping and offers
no second press. After `lapsed` or `not_stopped` it shows the report's sentences and offers
Stop print again; pressing it makes a new print stop. When the print ends, however it ends,
the print stop is gone and `print_stop` is `null`. A print that finishes before it is stopped
ends `done`.

Examples: [printer-print-stop-lapsed.json](examples/wizard-front/printer-print-stop-lapsed.json),
[printer-print-stop-not-stopped.json](examples/wizard-front/printer-print-stop-not-stopped.json)
and [printer-print-stop-refused.json](examples/wizard-front/printer-print-stop-refused.json).

#### Answering a warning

Some warnings pause a print and may be wrong, and the printer lets a person pass them. Any user of
the group may answer one from the print card
([`POST /api/printer/warning-answer`](#post-apiprinterwarning-answer--answer-a-warning)). The relay
holds the list, in three sets:

| `set` | Codes | `answers` | The page's question |
|---|---|---|---|
| `camera` | `0500-8072`, `0500-8084`, `0500-8085`, `0500-8086`, `0500-8092`, `0C00-8034` | `try_again`, `ignore` | Before `ignore`, whether to go on, with the `risk` |
| `bed` | `0500-8051`, `0500-8061`, `0500-8062`, `0500-806E`, `0500-808C` | `try_again`, `ignore` | Before either, whether the build plate is in place and clear, with the `risk` |
| `failing` | `0300-8003`, the printer's own detection of a failing print | `ignore` | As `camera` |

A page treats a `set` it does not know as `camera`. `failing` has no `try_again`, since the printer has no
check to make again before it goes on.

A code on no list is never answered from the page, and no warning of a model whose pauses were not yet
seen is: today every model but the H2S. `current.pause_warning` is then `null`.

**A pause warning**, `current.pause_warning`. It is one pause: the same warning coming back is
another, with another `id`.

| Field | Type | Meaning |
|---|---|---|
| `id` | string | The pause's id, `q` and sixteen lowercase hexadecimal digits, which an answer names. The page treats it as opaque |
| `set` | string | `camera`, `bed` or `failing` |
| `answers` | list of strings | What may be pressed now: those of its set in the table above, or `[]` while an answer is on its way, once the printer was sent one that changed nothing, and while a print stop is on its way |
| `picture` | string or null | `offered`: a picture can be taken, to look at before an answer. `null`: none can be taken. Neither changes what may be answered: what a picture shows is the user's to judge. For pages loaded before Wed 2026-12-23: a page of now offers a picture at every wait for a person, by the printer object's [`camera`](#a-camera-picture) |
| `todo` | string | What to do, in the relay's words |
| `risk` | string | What can go wrong if the warning is true, in the relay's words; the page's question says it |
| `again` | boolean | `true` when the printer paused on the same warning after an answer to the pause before |
| `answer` | object or null | The answer given to this pause, below; `null` when none |

`answer` holds `state`, `answer` (`try_again` or `ignore`), `by` (`{"name", "you"}`), `asked_at` and
`error`:

| `state` | Meaning | `error` |
|---|---|---|
| `asked`, `given`, `sent` | On its way: written; given to the connector; told to the printer | `null` |
| `lapsed` | The connector did not tell the printer: it said so, or a minute passed. It may be answered again | `delivery.warning_answer_lapsed` |
| `closed` | No message goes for it, and this pause takes no other answer from the page: an earlier one went or may have gone to the printer, or the printer was sent a stop | `delivery.warning_closed` |
| `refused` | The printer refused it. This pause takes no other answer from the page | `delivery.printer_refused_answer` |
| `no_effect` | The printer still showed the same pause thirty seconds after it was told. No other answer | `delivery.printer_ignored_answer` |

An answer that worked is not shown: the printer has left that pause, and `current` says what it does
now.

Examples: [printer-waiting-with-hint.json](examples/wizard-front/printer-waiting-with-hint.json) (the set
`camera`), [printer-warning-bed.json](examples/wizard-front/printer-warning-bed.json) (`bed`, a picture
offered), [printer-warning-failing.json](examples/wizard-front/printer-warning-failing.json) (`failing`),
[printer-waiting-for-person.json](examples/wizard-front/printer-waiting-for-person.json) (`bed`, no
picture to be had) and
[printer-warning-answer-refused.json](examples/wizard-front/printer-warning-answer-refused.json).

**`last_print`**, the group's latest delivery job that has ended, kept until a day after it
ended, or `null`. A later send of the group replaces it only when that delivery job ends. A
last print belongs to the pairing it was sent under: only a delivery job sent under the
pairing that holds now is named, so after an unpairing and a new pairing the earlier
pairing's last print is `null` here, for every page, whether or not it saw the unpairing.

| Field | Type | Meaning |
|---|---|---|
| `sender` | object | `{"name", "you"}`, as in `current` |
| `description` | string | The one-line description of the plate |
| `delivery` | string | The delivery job's id, for every user of the group |
| `sent_at` | string | When the send was accepted |
| `ended_at` | string | When the delivery job ended |
| `ended` | string | How it ended: `done` (the printer reported the print finished); `failed` (it ended without a finished print, by a fault or a refusal at the printer, or without having started); `cancelled` (cancelled before the start); `stopped` (the print was stopped, from PenguinSlicer or at the printer's screen); `stopped_following` (a user of the group stopped following it); `given_up` (the relay stopped following it after a day without word). The last two mean that how the print ended is not known |
| `stopped_by` | object or null | With `stopped`, who stopped it, as the final report's `stopped_by` ([How a print ended](#how-a-print-ended)); `null` otherwise |
| `error` | object or null | The [error report](error-report.md) with which it ended: present with `failed`, `stopped_following` and `given_up` (the last two always `delivery.outcome_unknown`); `null` with `done`, `cancelled` and `stopped` |
| `printer_fault` | object or null | The fault the print ended with ([a fault](#a-fault)), as the final report's; `null` when none, and `null` with `stopped`, a cancelling code being the sign of a stop and not a fault |
| `layer`, `total_layers` | integer or null | The last layer the printer reported for it, and the layers in all; `null` when the printer reported none |

Users of one group see each other's names and descriptions; nobody outside the group sees
either.

### `GET /api/printer` — the printer's status

A front server of now answers it for pages of before, for the Onshape group's first printer
by name whose `model_standing` is `seen` or `believed`, or `no_printer`; a page of now reads
`GET /api/printers` ([several printers](#get-apiprinters)).

**For:** the printer-status icon on every step, the printer details, the print card of a print the page does not follow and the
Send step ([The printer-status icon](../wizard/README.md#the-printer-status-icon)). The page
asks when it opens, every 10 seconds after while it is open, at once after each pairing,
unpairing and send, after a refusal of a send, and when a delivery job it follows ends.

After a `201` to `POST /api/printer/pairing`, and after the lost-answer recovery that finds a
printer paired, the tab that paired asks every second until `state` is no longer
`not_heard_from`, for at most thirty seconds, and then goes back to every 10 seconds, so that
the icon turns within a second of the connector's first report. No other tab does so, and an
unpairing or a refused code never starts it. A `429` while asking so is waited out and shows
nothing.

**Answers.** `200` `{"printer": <the printer object>}`. Examples, one for each kind of
answer a page must draw:
[printer-no-printer.json](examples/wizard-front/printer-no-printer.json) (no printer paired),
[printer-free.json](examples/wizard-front/printer-free.json) (free, after another user's
print that finished),
[printer-sending.json](examples/wizard-front/printer-sending.json) (another user's plate on its
way, 40 percent of it uploaded),
[printer-printing-yours.json](examples/wizard-front/printer-printing-yours.json) (the user's
own print),
[printer-busy-at-the-printer.json](examples/wizard-front/printer-busy-at-the-printer.json) (a
print started at the printer's screen, its figures this print's),
[printer-waiting-for-person.json](examples/wizard-front/printer-waiting-for-person.json)
(the user's own print waiting at its start because the plate is not in place: its figures
not yet this print's),
[printer-printing-anothers.json](examples/wizard-front/printer-printing-anothers.json)
(another user's print, as every user of the group sees it),
[printer-gone-quiet.json](examples/wizard-front/printer-gone-quiet.json) (offline, with a
followed print gone quiet),
[printer-offline-at-least.json](examples/wizard-front/printer-offline-at-least.json) (offline
since before a restart of the front server),
[printer-free-news-failed.json](examples/wizard-front/printer-free-news-failed.json) (free,
another user's print having failed at layer 51 ten minutes before, with the printer's fault),
[printer-free-after-stop.json](examples/wizard-front/printer-free-after-stop.json) (free,
after a print was stopped at the printer's screen),
[printer-print-stop-lapsed.json](examples/wizard-front/printer-print-stop-lapsed.json) (a
print stop that did not reach the printer),
[printer-print-stop-not-stopped.json](examples/wizard-front/printer-print-stop-not-stopped.json)
(a print stop the printer did not obey) and
[printer-not-followed.json](examples/wizard-front/printer-not-followed.json) (offline, after
the user stopped following a print).

`429` `delivery.rate_limited`, with `Retry-After`, when the user has made 120 of this request
and `GET /api/printer/mine` together in the minute
([printer-rate-limited.json](examples/wizard-front/printer-rate-limited.json), sent with
`Retry-After: 12`); the page asks again after the wait and shows nothing.

**Repeat:** safe. **Limit:** with `GET /api/printer/mine`, 120 a minute for each user.

### `POST /api/printer/pairing` — pair

A front server of now answers it, and `DELETE /api/printer/pairing`,
`404 front.no_such_request` after the cookie's and the group's checks
([printer-pairing-retired.json](examples/wizard-front/printer-pairing-retired.json)); a printer
connector is paired with `POST /api/printer/connectors`. What follows is a front server of
before's answer, which the page still reads.

**For:** the pairing form in the printer details: any signed-in user of the group types the
code the connector shows ([Pairing a printer](../wizard/README.md#pairing-a-printer)).

**Request.** `{"code": "b6mq dn77"}`, a string
([printer-pairing-request.json](examples/wizard-front/printer-pairing-request.json)). The
front server and the relay read the code as printer delivery does: spaces and hyphens
anywhere are dropped, small letters are read as capitals, `O` as `0`, and `I` and `L` as `1`.
What is left must be eight of the symbols the connector shows, or the code is wrong. A body that
is not a JSON object, or whose `code` is missing or not a string, is `400`
`front.bad_request`
([printer-pairing-bad-request.json](examples/wizard-front/printer-pairing-bad-request.json)).
The code is never logged and never kept beyond its hash.

**What the relay does,** in this order:

1. If no connector is offering the code now, or a paired-printer record of any group already
   holds the hash of it, the code is wrong. Every wrong code gets the same answer, whatever was
   wrong with it (mistyped, never shown, run out after its fifteen minutes, already used, or
   typed in the half minute after a restart of the front server, before the connector offered it
   again): `404` `delivery.pairing_code_unknown`. One exception, below in 2.
2. If the current group's own paired-printer record holds the hash of this code (the same code
   typed again before the connector collected its token, as a page does when the first answer was
   lost), the answer is the `201` below, and nothing is written.
3. If the current group already has a paired-printer record, the answer is `409`
   `delivery.already_paired`, which names the paired printer and says to unpair it first.
4. Otherwise the relay writes the group's paired-printer record, naming the connector that offers
   the code, with the printer's name the connector sent and the hash of the code, and answers
   `201`.

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `201` | The record is written (4), or was written by this same code (2) | `{"printer": <the printer object>}`, its `state` `not_heard_from` and `pairing` `awaiting_connector` | [printer-paired.json](examples/wizard-front/printer-paired.json) |
| `404` | A wrong code (1) | `delivery.pairing_code_unknown`, `retryable` true | [printer-pairing-code-unknown.json](examples/wizard-front/printer-pairing-code-unknown.json) |
| `409` | The group already has a printer (3) | `delivery.already_paired`, `retryable` false | [printer-already-paired.json](examples/wizard-front/printer-already-paired.json) |
| `429` | The user's tenth wrong code this minute has been answered | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-pairing-rate-limited.json](examples/wizard-front/printer-pairing-rate-limited.json) |

**Mark:** yes. **Repeat:** a pairing sent again because its answer was lost is recognised by
rule 2 while the connector has not yet collected its token, and answered as the first. Once the
token is collected the code is no longer offered, so the repeat gets the wrong-code answer;
the page, on a `404` `delivery.pairing_code_unknown` to a request it had sent before, asks
`GET /api/printer` and shows the success if the group now has a printer paired.

### `DELETE /api/printer/pairing` — unpair

**For:** Unpair this printer in the printer details; any user of the group may.

**What the relay does.** While a delivery job of the group has not ended, it refuses: `409`
`delivery.unpair_while_printing`, which names the printer and says to unpair it when the
print has ended. Otherwise it removes the group's paired-printer record. The connector's next
request is then refused, and the connector says on its own screen that it has been unpaired.

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `200` | Unpaired, or the group had no printer paired | `{"printer": <the printer object>}`, its `state` `no_printer` | [printer-unpaired.json](examples/wizard-front/printer-unpaired.json) |
| `409` | A delivery job of the group has not ended | `delivery.unpair_while_printing`, `retryable` true | [printer-unpair-while-printing.json](examples/wizard-front/printer-unpair-while-printing.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings, print stops and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

**Mark:** yes. **Repeat:** safe; unpairing a group with no record answers the same `200`.
**Limit:** with sends that are not repeats, cancels and stop-followings, 10 a minute for
each user.

### `POST /api/printer/deliveries` — send

**For:** Send on the Send step: the sliced file goes to the current group's printer
([When a send is accepted](../delivery/README.md#when-a-send-is-accepted)).

**Request.** `{"slice": "<slice job id>"}`
([printer-send-request.json](examples/wizard-front/printer-send-request.json)). Any other
field is ignored; a page of phase 5 sends no other. A body that is not a JSON object, or whose
`slice` is missing or not a string, is `400` `front.bad_request`.

**What the front server does, then the relay.**

1. The front server finds the slice job's sliced file among the signed-in user's, by user
   key, and submitted under the current group: one of another user, one the user submitted
   under another group, and one not known are `404` `front.slice_unknown`, the three alike in
   status and body; one whose slice has not finished, or that is not yet stored, is `409`
   `front.sliced_file_not_ready`; one past its keeping, or gone from the state bucket, is
   `410` `front.sliced_file_expired`, whose remedy is to slice the plate again. So a delivery
   job always belongs to the group its sliced file was sliced under.
2. When the check of step 1 found the sliced file in use by a delivery job that has not
   ended (the relay's `slice_use` answered `live`), the send is a repeat, since only the
   user who sliced a plate can send it, and the front server stores nothing. Otherwise it
   stores the sliced file afresh, which restarts the backstop's three days at Cloudflare
   R2. Either way it then hands the relay the slice job's id, the sliced file's name, size
   and SHA-256, and the plate's one-line description. So a repeat writes nothing to the
   state bucket.
3. **A send repeated while its delivery job is live,** checked by the relay first, before
   the user's limit of sends and before any refusal of the table: a send of the same slice
   job by the same user in the same group, while the delivery job that slice job's earlier
   send created has not ended, is answered `202` with that delivery job, and starts
   nothing. It is not counted toward the user's limit of sends; it is counted with the
   user's status requests (`GET /api/printer` and `GET /api/printer/mine`, 120 a minute),
   past which it too is `429` `delivery.rate_limited`. So a repeat of a user's own send
   while it prints is `202`, never `delivery.printer_busy` or `delivery.job_in_flight`, and
   a page that resends without limit is stopped at 120 a minute.
4. Otherwise the user's limit is counted (`429` past it), and the relay accepts the send when
   the current group has a paired-printer record, the connector has synced within two minutes,
   its printer's status is known, the printer is free (rules 9 and 10 of `state`) and no
   delivery job of the group has not ended; the delivery job goes to the connector the record
   names. Otherwise it refuses, `409`, with the report of the first thing in the way, in the
   order of the table below. Nothing queues.

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `202` | A repeat (3), or accepted (4) | `{"delivery": <the delivery job object>}` | [printer-send-accepted.json](examples/wizard-front/printer-send-accepted.json) |
| `400` | A body that is not a JSON object, or no `slice` that is a string | `front.bad_request` | [printer-send-bad-request.json](examples/wizard-front/printer-send-bad-request.json) |
| `404` | No such slice job of this user in the current group (1) | `front.slice_unknown` | [printer-send-slice-unknown.json](examples/wizard-front/printer-send-slice-unknown.json) |
| `409` | The slice is not finished or its file not stored (1) | `front.sliced_file_not_ready` | [printer-send-not-ready.json](examples/wizard-front/printer-send-not-ready.json) |
| `410` | The sliced file has expired or gone (1) | `front.sliced_file_expired` | [printer-send-expired.json](examples/wizard-front/printer-send-expired.json) |
| `409` | No paired-printer record | `delivery.not_paired`, `retryable` false | [printer-send-not-paired.json](examples/wizard-front/printer-send-not-paired.json) |
| `409` | Paired, and no sync since the token was collected or since the front server started | `delivery.connector_never_reported`, `retryable` true | [printer-send-connector-never-reported.json](examples/wizard-front/printer-send-connector-never-reported.json) |
| `409` | The last sync is more than two minutes old | `delivery.connector_silent`, `retryable` true, its sentence naming the minutes | [printer-send-connector-silent.json](examples/wizard-front/printer-send-connector-silent.json) |
| `409` | The connector has synced, and the printer's status is not yet known | `delivery.no_printer_status`, `retryable` true | [printer-send-no-printer-status.json](examples/wizard-front/printer-send-no-printer-status.json) |
| `409` | The connector cannot reach the printer | `delivery.printer_unreachable`, `retryable` true | [printer-send-printer-unreachable.json](examples/wizard-front/printer-send-printer-unreachable.json) |
| `409` | The printer reports a state printer delivery does not know | `delivery.printer_state_unrecognised`, `retryable` true | [printer-send-state-unrecognised.json](examples/wizard-front/printer-send-state-unrecognised.json) |
| `409` | The printer is printing (whoever started it) | `delivery.printer_busy`, `retryable` true, naming the file and its percent when known | [printer-send-refused-busy.json](examples/wizard-front/printer-send-refused-busy.json) |
| `409` | The printer has a paused print | `delivery.printer_paused`, `retryable` true, naming the file when known | [printer-send-refused-paused.json](examples/wizard-front/printer-send-refused-paused.json) |
| `409` | Another delivery job of the group has not ended (never a repeat, 3) | `delivery.job_in_flight`, `retryable` true | [printer-send-job-in-flight.json](examples/wizard-front/printer-send-job-in-flight.json) |
| `409` | The printer reports a nozzle whose diameter or flow differs from the one the plate was sliced for, the sentence naming both | `delivery.nozzle_mismatch`, `retryable` false | [printer-send-nozzle-mismatch.json](examples/wizard-front/printer-send-nozzle-mismatch.json) |
| `409` | The plate was sliced for another [build plate](plate-configuration.md#the-build-plate) than Textured PEI, and the printer connector does not list the ability `build_plate`, so it would tell the printer to expect Textured PEI | `delivery.connector_needs_restart`, `retryable` false | [printer-send-connector-needs-restart.json](examples/wizard-front/printer-send-connector-needs-restart.json) |
| `409` | The printer no longer reports the source `print_from` names | `delivery.filament_source_gone`, `retryable` false | [printer-send-filament-source-gone.json](examples/wizard-front/printer-send-filament-source-gone.json) |
| `409` | The source `print_from` names holds no spool | `delivery.filament_source_empty`, `retryable` true | [printer-send-filament-source-empty.json](examples/wizard-front/printer-send-filament-source-empty.json) |
| `409` | The source `print_from` names is in a kind of unit the start command cannot name, or is not the external spool and the connector lacks the ability to start from a chosen source | `delivery.filament_source_unnamable`, `retryable` false | [printer-send-filament-source-unnamable.json](examples/wizard-front/printer-send-filament-source-unnamable.json) |
| `429` | The user's limit of sends (4), or for a repeat the user's limit of status requests (3) | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) (sends), [printer-rate-limited.json](examples/wizard-front/printer-rate-limited.json) (a repeat) |

The order, whole: the front server's `400`, `404`, `409` and `410` (step 1); then the
repeat, `202` (step 3), or `429` past the status requests' limit; then the user's limit of
sends, `429`; then the relay's `409` refusals in the order the table lists them, from
`delivery.not_paired` to `delivery.filament_source_unnamable` (step 4). The last five are
those of the plate against the printer
([The send names its filament source](#the-send-names-its-filament-source-and-is-refused-for-the-nozzle)).

"The printer is printing" and "has a paused print" are the printer's own report, as the
connector last brought it, not the printer object's `state`: while a delivery job of the group
has not ended and the printer's report shows no print yet (from the send until the connector's
sync brings the report of the print it started, including the moment its stage has turned
`printing` because the connector said the start command went), a send of another slice job is
`delivery.job_in_flight`, although `GET /api/printer` may already read `starting` or
`printing`; once the report shows the print, it is `delivery.printer_busy`.

**Mark:** yes. **Repeat:** step 3. **Limit:** a send that is not a repeat, with cancels,
stop-followings and unpairing, 10 a minute for each user; a repeat, with the status
requests, 120 a minute for each user.

#### The one-line description of a plate

The front server writes it, from the plate configuration it passed to the slice service,
when the plate configuration is submitted, and keeps it beside the slice job's sliced file
until the send; no page writes it. It counts the instances of each part, by the part's `name`
in the plate configuration, and orders the parts by their count, most first, a tie in the
order the plate configuration lists them:

| The plate holds | The description |
|---|---|
| One part, one instance | `1 instance of Gusset Plate` |
| One part, several instances | `8 instances of Gusset Plate` |
| Two parts | `12 instances: Gusset Plate and L Bracket` |
| Three parts or more | `16 instances: Gusset Plate and 2 other parts` |

A part's name longer than 60 characters is cut to 59 and ends in `…`. The count is of all the
plate's instances; with more than one part it stands before a colon, so that it never reads
as a count of the first part named.

### A delivery job

#### The delivery job object

The answer to a send, and the items of [`GET /api/printer/mine`](#get-apiprintermine), carry
the delivery job as one object:

| Field | Type | Meaning |
|---|---|---|
| `id` | string | The delivery job's id |
| `slice` | string | The slice job whose sliced file it uses; the page matches it to its plate by this |
| `sent_at` | string | When the send was accepted |
| `ended_at` | string or null | When it ended; `null` while it has not |
| `progress` | object | Its latest [progress report](#a-delivery-jobs-progress-report) when the answer is made |

#### A delivery job's progress report

A [progress report](progress-report.md), with printer delivery's fields beside the
contract's. A field the report does not carry is left out, never `null`.

| Field | When | Meaning |
|---|---|---|
| `job` | always | The delivery job's id |
| `state` | always | `queued` (the connector has not collected it), `running`, or one of the final `done`, `failed`, `cancelled` |
| `stage` | always | One of the ten stages below; a final report keeps the stage it ended in (`printing` for a print that finished) |
| `stage_label` | always | The stage in words, printer delivery's own; the page shows it under the print card's track and never acts on it |
| `fraction` | when known | How far through the whole delivery job, 0 to 1: the stages before the print take its first tenth (fetching 0 to 0.02, uploading 0.02 to 0.08, `starting` and `start_not_shown` 0.08 throughout, `preparing` 0.10 throughout, and `printing` at 0 percent 0.10) and the print's percent the rest; `1.0` on `done`; left out while waiting, while `printing` while `percent` is left out (it is never computed from a percent not yet this print's), and on `failed` and `cancelled`. While `preparing` the printer's percent is not used: it is the slicer's estimate of the time behind the printer, the preparation included (27 percent at layer 0 on the H2S) |
| `elapsed_s` | always | Seconds, to one decimal place, since the connector collected it; `0.0` while `queued` |
| `expected_s` | while `preparing` or `printing` with `remaining_min` | `elapsed_s` plus the printer's minutes left, to one decimal place; left out while `remaining_min` is, and while `waiting_for_person` |
| `sequence` | always | Rises by one with every report of the delivery job, within one front server process (see the stream's rule below) |
| `file` | always | The sliced file's name |
| `cancel_requested` | while a cancel is marked and has not taken effect | `true` |
| `bytes_sent`, `bytes_total` | while `downloading` or `uploading` | The bytes moved so far and in all |
| `waited_s` | while `start_not_shown` | Seconds since the start command, or since the start was allowed for a connector restarted since |
| `printer_stage`, `printer_stage_label` | while `preparing`, `printing` or `waiting_for_person`, and kept on the final report | What the printer reports it is doing, as a stable name (`preparing_chamber`, `homing`, `leveling_bed`, `cleaning_nozzle`, `printing`, `paused_by_user` and the rest of the relay's table) and in words ("Homing"); left out while the printer reports no stage, and for a stage the relay's table does not list, whose number goes to the log |
| `printer_stages_seen` | while `preparing`, `printing` or `waiting_for_person`, kept on the final report | As `current.printer_stages_seen` of [the printer object](#the-printer-object) |
| `percent`, `layer`, `total_layers`, `remaining_min` | each once the relay holds it to be this print's, as `current`'s are, kept on the final report | The printer's own figures, passed as reported, never smoothed; left out before |
| `at_the_printer` | while `waiting_for_person` | The relay's fixed sentence, as in `current` |
| `unrecognised` | when the printer reported a value printer delivery does not know | The value, for the log; the page never shows it |
| `stale`, `stale_age_s` | while nothing fresh has been heard for more than 40 seconds, and at once while the printer cannot be reached or its own reports no longer show a print they showed | `true`, and the seconds since the last fresh word, as of this report or answer |
| `error` | with `failed` | The [error report](error-report.md); `delivery.outcome_unknown` when a user of the group stopped following it or the relay gave it up |
| `printer_fault` | while `waiting_for_person`; always on a final report | While waiting, the fault the printer waits on; on a final report the fault the print ended with, [a fault](#a-fault) as in `current`, `null` when none (as for a job that ended before the print, or a stopped print). Kept on the final report, so a stream reopened, `GET /api/printer/deliveries/<delivery>` and `GET /api/printer/mine` carry it after a restart |
| `stopped_by` | on a final `cancelled` report of a print that was stopped | `{"kind": "user", "name", "you"}` for a print stop from PenguinSlicer, `you` decided by user key for each answer; `{"kind": "printer"}` for a stop at the printer's screen ([How a print ended](#how-a-print-ended)) |
| `print_stop` | while the group's print stop names this delivery job | The print stop, as in `current` ([Stopping a print](#stopping-a-print)) |
| `sliced_file_kept` | on a final report only, always present there | Named apart from a slice job's `sliced_file`, which is the sliced file's details and a different shape. Put in by printer delivery, from the front server's reckoning of the sliced file's keeping (the relay asks it through `sliced_files.expiry` of [the relay and its caller](relay-caller.md#the-sliced-files)), so the front server passes it on unchanged. `{"slice", "expires_at", "expires_in_s"}`: the slice job's id, the sliced file's new moment of expiry (two hours after this delivery job ended, or two hours after the slice ended if that is later) and the seconds from this answer to it, which the page counts on its own clock; `null` when the sliced file is no longer kept |

The ten stages, in the order a delivery job meets them; a delivery job may skip a stage, and
returns from `waiting_for_person` to `preparing` or `printing`:

| `stage` | `stage_label` | `state` | What is happening | Cancel |
|---|---|---|---|---|
| `waiting_for_connector` | Waiting for the printer connector | `queued`, then `running` once collected | The connector has not collected it, or has just collected it | Cancelled at once while `queued`; marked once collected |
| `waiting_for_printer` | Waiting for the printer to answer | `running` | The connector waits for a whole, fresh report from the printer showing it free | Yes |
| `waiting_for_earlier_print` | Waiting for the printer to show that no earlier print is about to start | `running` | An earlier start command has not yet shown what became of it | Yes |
| `downloading` | Fetching the file | `running` | The connector fetches the sliced file | Yes |
| `uploading` | Sending the file to the printer | `running` | The connector uploads it to the printer | Yes |
| `starting` | Starting the print | `running` | The start was allowed; the start command and the wait for the printer to show the print | No |
| `start_not_shown` | The printer has the file and has not shown the print yet | `running` | The start command went a minute ago and the printer has not shown the print | No |
| `preparing` | Preparing | `running`, then `failed` or `cancelled` when the print ended before its layers | The start acknowledged; the printer prepares the print: it reports a stage of the class preparing in the relay's table (homing, levelling, changing filament, calibrating, cleaning the nozzle, preparing the chamber and the rest), or no stage, in whatever order the stages come | No |
| `printing` | Printing | `running`, then `done`, `failed`, or `cancelled` when the print was stopped | The printer says it prints: it reported the stage `printing` while showing this print (a stage is the step the printer runs now; the H2S reports none in `PREPARE` and after `FINISH`), or a layer of at least 1 among figures that are this print's; from then on for the rest of the print, a stage of the preparation between layers (a filament change) included. A connector that passes on no report (one of the previous version) goes here from its first report | No |
| `waiting_for_person` | The printer is waiting for someone | `running` | The print is under way and waits for someone at the printer; never an end | No |

The labels are printer delivery's words from phase 5; a stage is never renamed once released,
from the first release, and a new one is added to this table in the commit that makes printer delivery send it. A
stage a page does not know is shown by its `stage_label` alone, under Sending.

The stage `preparing` was added on Sat 2026-12-05: on the H2S the printer's main state is
`RUNNING` from the start, through six minutes of homing, levelling and calibrating, so only
its stage tells the preparation from the layers. Which stages come, and in what order, is the
print file's own start instructions', and changes with the printer's profile, the filament and
the print; the relay reads no order. A page of before `preparing` shows the stage under
Sending, by its `stage_label` and the printer's stage ("Preparing: Homing"), with the layer
and the time left the report carries, until it reloads for the new version; a page of this
version against a front server of before meets no `preparing`, and shows that front server's
`printing` with a heating stage under Preparing and any other under Printing.

Examples: [printer-delivery-preparing.json](examples/wizard-front/printer-delivery-preparing.json)
(preparing, the printer calibrating extrusion, its figures given at 0 percent and layer 0 of
74), [printer-delivery-printing.json](examples/wizard-front/printer-delivery-printing.json)
(printing, at layer 76 of 200, its figures this print's),
[printer-delivery-waiting.json](examples/wizard-front/printer-delivery-waiting.json)
(waiting for a person, its figures not yet this print's),
[printer-delivery-done.json](examples/wizard-front/printer-delivery-done.json) (done, with
`sliced_file_kept`),
[printer-delivery-failed.json](examples/wizard-front/printer-delivery-failed.json) (failed at
layer 51 on the printer's fault, a code its table does not hold),
[printer-delivery-ended-while-waiting.json](examples/wizard-front/printer-delivery-ended-while-waiting.json),
[printer-delivery-stopped-at-printer.json](examples/wizard-front/printer-delivery-stopped-at-printer.json),
[printer-delivery-stopped-by-user.json](examples/wizard-front/printer-delivery-stopped-by-user.json),
[printer-delivery-upload-failed.json](examples/wizard-front/printer-delivery-upload-failed.json)
(`delivery.upload_failed`, whose sentence says the printer's storage may be full), and the
reports in [printer-delivery-events.txt](examples/wizard-front/printer-delivery-events.txt).

#### How a print ended

| What the relay sees | The final report | `last_print.ended` |
|---|---|---|
| The printer reports the print finished | `done` | `done` |
| The print ended after the connector told the printer to stop it | `cancelled`, `stopped_by` `{"kind": "user", …}`, naming the user who pressed Stop print | `stopped` |
| The print ended with a sign of a stop at the printer's screen (the printer's fault is one of the relay's cancelling codes, with the end or within 15 seconds after it: the H2S reports the end first and the code about five seconds later, so an end with no sign of a stop yet is decided only once those seconds have passed). A cancelling code is the sign of the stop, not a fault: a stopped print's `printer_fault` is `null` | `cancelled`, `stopped_by` `{"kind": "printer"}` | `stopped` |
| The print ended while it waited for a person with a fault, with no sign of a stop | `failed`, `delivery.print_ended_while_waiting` ("The print ended while the printer was waiting for someone."), with `printer_fault` | `failed` |
| Any other bad ending of a print | `failed`, `delivery.print_failed` ("The print failed."), with `printer_fault` | `failed` |

A stopped print's final report has `state` `cancelled`, which
[the progress report](progress-report.md) allows once the work has stopped, with
`stopped_by`, and never `cancel_reason`. So a page of the previous version shows it as a
cancel, and never meets a final state it does not know. After a stop the printer's `state`
is `free` (rule 9 of `state` does not hold for a stopped print), as after a print that
finished ([printer-free-after-stop.json](examples/wizard-front/printer-free-after-stop.json)).
The remedies of `delivery.start_being_sent` and `delivery.cancel_too_late` name Stop print:
"Look at the printer. If this print starts, press Stop print or stop it on the printer's
screen. If it does not, send it again once PenguinSlicer shows how this print ended." and
"Press Stop print, or stop the print on the printer's screen, if it should not go on."

#### `GET /api/printer/deliveries/<delivery>`

**For:** a page coming back to a delivery job whose id it holds, and a page that follows by
asking every two seconds where a stream cannot be had.

**Answers.** `200` `{"progress": <the delivery job's progress report>}`, with `sliced_file_kept`
when it is final ([printer-delivery-printing.json](examples/wizard-front/printer-delivery-printing.json),
[printer-delivery-done.json](examples/wizard-front/printer-delivery-done.json)). `404`
`front.delivery_unknown` for a delivery job of another group, or not known
([printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json)).
`429` `delivery.rate_limited`, with `Retry-After`, past 120 of these in the user's minute,
the page asking again after the wait and showing nothing
([printer-delivery-rate-limited.json](examples/wizard-front/printer-delivery-rate-limited.json),
sent with `Retry-After: 45`).

**Repeat:** safe. **Limit:** 120 a minute for each user, counted apart from the status
requests.

#### `GET /api/printer/deliveries/<delivery>/events`

The delivery job's progress stream, a [progress stream](#progress-streams) like a slice job's,
`200` with `Content-Type: text/event-stream`, then events in this order
([printer-delivery-events.txt](examples/wizard-front/printer-delivery-events.txt)):

1. `event: version`, `data: {"version": "<the front server's version>"}`;
2. `event: progress`, with `id:` the report's `sequence`, carrying the delivery job's latest
   report at once;
3. a `progress` event whenever the delivery job has a new report, carrying the latest, each
   report sent at most once and in rising `sequence`; a report made and replaced before the
   stream could send it is skipped, which is harmless since every report is whole; a report
   whose only change is a larger `stale_age_s` is not a new report;
4. a comment line (`: keep-alive`) whenever fifteen seconds pass without an event;
5. after a final report, which carries `sliced_file_kept`, the front server closes the stream.

The stream sends no other kind of event. It closes without a final report when the front
server stops or restarts, and when Railway's fifteen minutes for one request run out; the page
reopens it silently, as a slice job's. **The first report of every opened stream is the
delivery job's current report, whatever its `sequence`,** and the page takes it in place of
the one it holds: after a restart of the front server the relay goes on from the sequence the
delivery job's record last held, which may be lower than one a page saw before the restart.
Within one stream, sequences only rise.

**Refused before the stream starts,** with an ordinary JSON answer: `401`, `403`, `404`
`front.delivery_unknown`, and `429` `front.too_many_streams` when the user already holds four
progress streams
([printer-delivery-too-many-streams.json](examples/wizard-front/printer-delivery-too-many-streams.json)),
on which the page follows the delivery job by asking
`GET /api/printer/deliveries/<delivery>` every two seconds and shows nothing of the refusal.

**Repeat:** safe; reopening starts from the current report.

#### `POST /api/printer/deliveries/<delivery>/cancel` — cancel a send

**For:** Cancel sending, until printer delivery allows the print to start
([Cancelling](../delivery/README.md#cancelling)).

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `200` | Cancelled at once (the connector had not collected it), or already cancelled | `{"progress": <its final report, cancelled, with sliced_file_kept>}` | [printer-cancel-cancelled.json](examples/wizard-front/printer-cancel-cancelled.json) |
| `202` | The connector holds it: the cancel is marked; the report says `cancel_requested`, and a later report is `cancelled` once the work has stopped | `{"progress": <its latest report>}` | [printer-cancel-marked.json](examples/wizard-front/printer-cancel-marked.json) |
| `409` | The relay has allowed the start, and the connector has not said the start command went | `delivery.start_being_sent`, `retryable` false | [printer-cancel-start-being-sent.json](examples/wizard-front/printer-cancel-start-being-sent.json) |
| `409` | The connector said the start command went, or the printer showed the print | `delivery.cancel_too_late`, `retryable` false | [printer-cancel-too-late.json](examples/wizard-front/printer-cancel-too-late.json) |
| `409` | It ended `done` or `failed` | `delivery.already_finished`, `retryable` false | [printer-already-finished.json](examples/wizard-front/printer-already-finished.json) |
| `404` | Not known, or of another group | `front.delivery_unknown` | [printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings, print stops and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

Neither `409` of the start says the print started; the page goes on following.

**Mark:** yes. **Repeat:** a cancel of a delivery job already cancelled answers `200` with its
final report, and one already marked answers `202` with its latest report, never
`delivery.already_finished`. **Limit:** with sends that are not repeats, stop-followings and
unpairing, 10 a minute for each user.

#### `POST /api/printer/deliveries/<delivery>/stop-following` — stop following

**For:** Stop following, offered to and accepted from any user of the group, for a
delivery job past the start whose report is stale ([Stop following](../delivery/README.md#stop-following)).

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `200` | Accepted: it ends `failed`, with `delivery.outcome_unknown`; or it had already ended so | `{"progress": <its final report, with sliced_file_kept>}` | [printer-stop-following.json](examples/wizard-front/printer-stop-following.json) |
| `409` | The printer still reports the print | `delivery.still_reporting`, `retryable` false | [printer-stop-following-refused.json](examples/wizard-front/printer-stop-following-refused.json) |
| `409` | Past the start, the printer answers and has not shown the print yet | `delivery.start_not_shown_yet`, `retryable` false | [printer-stop-following-start-not-shown-yet.json](examples/wizard-front/printer-stop-following-start-not-shown-yet.json) |
| `409` | The start was not yet allowed | `delivery.not_started`, `retryable` false, `action` `cancel` | [printer-stop-following-not-started.json](examples/wizard-front/printer-stop-following-not-started.json) |
| `409` | It ended otherwise | `delivery.already_finished`, `retryable` false | [printer-already-finished.json](examples/wizard-front/printer-already-finished.json) |
| `404` | Not known, or of another group | `front.delivery_unknown` | [printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings, print stops and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

**Mark:** yes. **Repeat:** a repeat after it was accepted answers `200` with the same final
report. **Limit:** with sends that are not repeats, cancels and unpairing, 10 a minute for
each user.

### The user's own delivery jobs

#### `GET /api/printer/mine`

**For:** a page that has lost its state: the browser's storage holds no delivery job's id, so
the page asks for the signed-in user's own live delivery job and last one in the current
group, and opens on the Send step when its plate's slice job has one
([Coming back to running work](../wizard/README.md#coming-back-to-running-work)).

**Answers.** `200` `{"live": <the delivery job object> or null, "last_print": <the delivery
job object> or null}`:

- `live` is the signed-in user's delivery job in the current group that has not ended, or
  `null`; there is at most one, since the group has at most one;
- `last_print` is the signed-in user's latest delivery job in the current group that has
  ended, however it ended, kept until a day after it ended, or `null`; its `progress` is final
  and carries `sliced_file_kept`. As in the printer object, only a delivery job sent under
  the pairing that holds now is named: `null` while the group has no printer, and after a new
  pairing for every delivery job sent under an earlier one.

Each is found by the sender's user key in the delivery job's record, never by name. See
[printer-mine.json](examples/wizard-front/printer-mine.json) (one printing, one done) and
[printer-mine-nothing.json](examples/wizard-front/printer-mine-nothing.json).

`429` `delivery.rate_limited`, with `Retry-After`, counted with `GET /api/printer`: the same
answer as there ([printer-rate-limited.json](examples/wizard-front/printer-rate-limited.json));
the page asks again after the wait and shows nothing.

**Repeat:** safe. **Limit:** with `GET /api/printer`, 120 a minute for each user.

### `POST /api/printer/print-stop` — stop a print

**For:** Stop print on the print card, after the card's question ("Stop Alex Chen's print of
2 instances of Pulley v3? This cannot be undone."), offered to any user of the group when
`current.stop_offered` is `true` ([Stopping a print](#stopping-a-print)).

**Request.** `{"print": "<current.print>"}`. A body that is not a JSON object, or whose
`print` is missing or not a string, is `400` `front.bad_request` and never reaches the relay
([printer-print-stop-bad-request.json](examples/wizard-front/printer-print-stop-bad-request.json)).

**What the relay does.** It writes the print stop to the paired-printer record, with who
asked and when, before it answers, so that a deploy does not lose it. One print stop for a
printer at a time: a second press, by the same user or another, while one is `asked`, `given`
or `sent` for the same print is answered `202` with that one, and changes nothing. It gives
the print stop to the connector at each sync; the connector tells the printer only when it
has watched that same print without a break since before the print stop was asked, so a
print stop never reaches a print that began later; a print stop pressed before the printer
shows the print names the delivery job, and the connector acts on the first watch of that
job's print that its own process started, so it too never reaches a print that began later.

**Answers,** checked in this order after the front server's `400`:

| Status | When | Body | Example |
|---|---|---|---|
| `202` | Accepted, or a print stop of this print is already `asked`, `given` or `sent` | `{"printer": <the printer object>}`, the print stop in its `current` | [printer-print-stop-accepted.json](examples/wizard-front/printer-print-stop-accepted.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings, print stops and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |
| `404` | `print` is neither a watch's id nor a delivery job of the current group | `front.delivery_unknown` | [printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json) |
| `409` | `print` names a delivery job of the group that has ended | `delivery.already_finished`, `retryable` false | [printer-print-stop-already-finished.json](examples/wizard-front/printer-print-stop-already-finished.json) |
| `409` | Nothing is printing: `current` is `null`, or `print` is a watch's id other than the watch the relay holds for the printer | `delivery.nothing_printing`, `retryable` false | [printer-print-stop-nothing-printing.json](examples/wizard-front/printer-print-stop-nothing-printing.json) |
| `409` | `print` names a delivery job of the group whose start the relay has not yet allowed | `delivery.not_started`, `retryable` false, `action` `cancel` | [printer-stop-following-not-started.json](examples/wizard-front/printer-stop-following-not-started.json) |
| `409` | The connector did not list the ability to stop a print in its last request | `delivery.print_stop_unavailable`, `retryable` false | [printer-print-stop-unavailable.json](examples/wizard-front/printer-print-stop-unavailable.json) |
| `503` | The relay's store could not be written | `front.state_bucket_unreachable`, `retryable` true | [printer-state-bucket-unreachable.json](examples/wizard-front/printer-state-bucket-unreachable.json) |

A print stop asked while the connector is silent, restarted or cannot reach the printer is
accepted, and lapses after its minute. `delivery.already_finished` reads "This print has
already ended, so there is nothing to cancel, stop or stop following.", and
`delivery.not_started` "This print has not been started on the printer yet, so it can still
be cancelled.", so that each fits every request that answers it.

**Mark:** yes. **Repeat:** a press repeated while the print stop is live answers `202` with
the same one. **Limit:** with sends that are not repeats, cancels, stop-followings and
unpairing, 10 a minute for each user.

### `POST /api/printer/warning-answer` — answer a warning

**For:** Try again and Ignore and continue on the print card, offered to any user of the group while
`current.pause_warning.answers` lists them ([Answering a warning](#answering-a-warning)).

**Request.** `{"print": "<current.print>", "warning": "<pause_warning.id>", "answer": "try_again" or
"ignore"}`. A body that is not a JSON object, a `print` or `warning` that is not a string, or another
`answer` is `400` `front.bad_request` and never reaches the relay
([printer-warning-answer-bad-request.json](examples/wizard-front/printer-warning-answer-bad-request.json)).

**What the relay does.** It writes the answer to the printer record, with who asked and when, before
it answers. The first answer to a pause is the one kept: a second press, by the same user or another, is
answered `202` with the first and changes nothing. The connector sends the printer the answer only
while the printer still shows that same pause ([a warning answer](connector-relay.md#a-warning-answer)).

**Answers,** checked in this order after the front server's `400`:

| Status | When | Body | Example |
|---|---|---|---|
| `202` | Accepted, or this pause already has an answer | `{"printer": <the printer object>}`, the answer in its `current` | [printer-warning-answer-accepted.json](examples/wizard-front/printer-warning-answer-accepted.json) |
| `429` | The user's limit of changes, shared with print stops | `delivery.rate_limited`, with `Retry-After` | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |
| `409` | The printer no longer waits on that pause, the answer is not one of its set, `print` is not the print going on, the connector is silent or does not list `warning_answers`, or a print stop is on its way | `delivery.warning_gone`, `retryable` false | [printer-warning-gone.json](examples/wizard-front/printer-warning-gone.json) |
| `503` | The relay's store could not be written | `front.state_bucket_unreachable`, `retryable` true | [printer-state-bucket-unreachable.json](examples/wizard-front/printer-state-bucket-unreachable.json) |

**Repeat:** safe: one pause takes one answer, and the printer is told once. **Limit:** ten a minute with
the other changes.

### The codes of the printer requests

Every error report a page can meet on these requests, in an answer or as the `error` of a
progress report, with what the page does. The sentences of `delivery.*` codes are printer
delivery's and the page shows them as they are; a code not listed is shown and not retried.

| Code | Status | On | `retryable` | The page |
|---|---|---|---|---|
| `front.not_signed_in`, `front.group_not_allowed`, `front.not_from_wizard`, `front.bad_request`, `front.unexpected`, `front.state_bucket_unreachable` | as for any request | any | as listed under [The front server's error reports](#the-front-servers-error-reports) | As for any request |
| `front.slice_unknown` | `404` | send | false | Shows it in place of Send, with Slice again |
| `front.sliced_file_not_ready` | `409` | send | false | A fault of the page; shown |
| `front.sliced_file_expired` | `410` | send | false | The expired message, with Slice again |
| `front.delivery_unknown` | `404` | a delivery job's requests, print stop | false | Asks `GET /api/printer/mine` and follows `live` when it uses the plate's slice job, else shows `last_print` when it does, else nothing |
| `front.too_many_streams` | `429` | a delivery job's stream | true | Follows by asking every two seconds; shows nothing |
| `delivery.rate_limited` | `429`, `Retry-After` | any | true | On pairing: the field and Pair off for the wait, with the sentence. On a status request or a delivery job's report: asks again after the wait, showing nothing. On a send, cancel, stop-following, print stop or unpairing: the sentence where the button is |
| `delivery.pairing_code_unknown` | `404` | pair | true | The sentence in red under the field; to a request it had sent before, asks `GET /api/printer` first and shows the success if a printer is now paired |
| `delivery.already_paired` | `409` | pair | false | The sentence in red under the field |
| `delivery.unpair_while_printing` | `409` | unpair | true | The sentence under the link, which stays off; asks `GET /api/printer` |
| `delivery.not_paired`, `delivery.connector_never_reported`, `delivery.connector_silent`, `delivery.no_printer_status`, `delivery.printer_unreachable`, `delivery.printer_state_unrecognised`, `delivery.printer_busy`, `delivery.printer_paused` | `409` | send | as listed above | The sentence in place of Send; never sent again by itself; asks `GET /api/printer` at once |
| `delivery.job_in_flight` | `409` | send | true | To a send it had sent before: asks `GET /api/printer/mine` and follows `live` when it uses the same slice job. Otherwise as the row above |
| `delivery.nozzle_mismatch`, `delivery.connector_needs_restart`, `delivery.filament_source_gone`, `delivery.filament_source_empty`, `delivery.filament_source_unnamable` | `409` | send | as listed in [the send's refusals for the plate](#the-send-names-its-filament-source-and-is-refused-for-the-nozzle) | As the row of `delivery.not_paired` |
| `delivery.start_being_sent`, `delivery.cancel_too_late` | `409` | cancel | false | The sentence on the print card; Cancel sending goes; goes on following |
| `delivery.already_finished` | `409` | cancel, stop-following, print stop | false | Asks the delivery job's report and shows how it ended |
| `delivery.still_reporting`, `delivery.start_not_shown_yet` | `409` | stop-following | false | Stopping is refused; asks the delivery job's report and shows its figures |
| `delivery.not_started` | `409` | stop-following, print stop | false | Its `action` `cancel`: offers Cancel sending |
| `delivery.outcome_unknown` | (in a report) | a final `failed` report | false | The card goes; "Stopped following your print on Shop H2S. How it ended is not known." after the user's own Stop following, else the report's sentences; never shown as a failed print |
| `delivery.print_failed` | (in a report) | a final `failed` report | true | "The print failed at 8:50 pm.", then the printer's sentence of `printer_fault` quoted; the layer reached, the stages seen and the fault's code under the folded Details |
| `delivery.print_ended_while_waiting` | (in a report) | a final `failed` report | true | A line that says the print ended while the printer waited, neither stopped nor failed, with the time, then the printer's sentence quoted; Details as above |
| Any other `delivery.*` | (in a report) | a final `failed` report | as given | The failure on the print card in its sentences; with `action` `slice_again`, Slice again; Send comes back for the same sliced plate while `sliced_file_kept` is not `null` |

| `delivery.nothing_printing` | `409` | print stop | false | The sentence on the print card; asks `GET /api/printer` |
| `delivery.print_stop_unavailable` | `409` | print stop | false | The sentence on the print card; Stop print goes |
| `delivery.warning_gone` | `409` | warning answer | false | The sentence on the print card; asks `GET /api/printer` |
| `delivery.warning_answer_lapsed`, `delivery.warning_closed`, `delivery.printer_refused_answer`, `delivery.printer_ignored_answer` | (in `pause_warning.answer.error`) | the printer's status | true, false, false, false | The sentences on the print card in amber; the buttons come back only with the first |
| `delivery.print_stop_lapsed`, `delivery.printer_did_not_stop`, `delivery.printer_refused_stop` | (in `print_stop.error`) | the printer's status, a delivery job's report | true | The sentences on the print card in amber; Stop print comes back |

A final `cancelled` report with `stopped_by` is shown as stopped ("Stopped by Sam Rivera at
8:50 pm.", "Stopped by you at 8:50 pm.", "Stopped at the printer at 8:50 pm."), never as
"Sending cancelled"; the wizard writes these lines in the browser's time.

### What a restart of the front server does

A restart closes every connection: a request in flight gets no answer and the page retries it
quietly, which the rules for repeating above make safe. Then:

| Request | In the seconds after a restart |
|---|---|
| `GET /api/printer` | The paired-printer record and the delivery jobs' records are in the state bucket, so `state` is never `no_printer` for a paired group. Until a connector's first sync, at most ten seconds plus up to ten of random wait after the front server answers again, its printer is `not_heard_from`, with `current` naming a delivery job that has not ended, its figures `null`; `last_print` is as before. A connector whose offline time was recorded before the restart is `offline` with `silent_at_least` false; one that went silent just before the restart is `not_heard_from` for two minutes, then `offline` with `silent_at_least` true and `silent_for_s` counted from the restart. A delivery job's figures already held to be this print's stay so, the marks being in its record, and are `null` until the connector's next sync brings them; a print started at the printer has no record, so its figures are withheld again until they are seen to change |
| `POST /api/printer/pairing` | Codes on offer are in the relay's memory and are lost: a code typed before the connector offers it again, within half a minute, is `404` `delivery.pairing_code_unknown`. A code typed just before the restart is already in its record; the connector collects its token at its next offer |
| `DELETE /api/printer/pairing` | As before the restart |
| `POST /api/printer/deliveries` | Refused `delivery.connector_never_reported` until the group's connector syncs, then as before |
| `GET /api/printer/deliveries/<delivery>` | The report from the delivery job's record: its state and stage, with the figures of the print left out until the connector's next sync; its `sequence` goes on from the record's |
| `…/events` | Every stream is closed; the page reopens it and takes its first report as current |
| `…/cancel` | A cancel is written to the record before it is answered; a delivery job the connector holds learns of it at the connector's next sync |
| `…/stop-following` | A delivery job past the start whose connector has not synced since the restart is stale once more than 40 seconds have passed since the restart, and may be stopped following from then |
| `GET /api/printer/mine` | From the records, as before the restart |
| `POST /api/printer/print-stop` | A print stop is written to the paired-printer record before it is answered. One asked before the restart is given to the connector at its next sync, and its minute counts from when it was asked, across the restart. A connector's word that it told the printer, lost to the restart, is said again at its next sync. `GET /api/printer` reads `current.print_stop` from the paired-printer record; for a print started at the printer, `print` is `null` and `stop_offered` `false` until the connector's next sync names its watch |
| `POST /api/printer/warning-answer` | An answer is written to the printer record before it is answered, and goes on across the restart; its minute counts from when it was asked. `current.pause_warning` is `null` until the connector's next sync. |

A delivery job's deadlines run on across a restart: the 3 minutes to be collected and the 15
from collection to the start are counted from the times its record holds. The day without word
after which the relay gives a print up starts again at a restart.

### What the wizard needs, and where it comes from

| The wizard needs | Request and field |
|---|---|
| Who sent a delivery job, with "(you)" for the user's own | `GET /api/printer`: `current.sender` and `last_print.sender` (`name`, `you`) |
| The plate's one-line description | `GET /api/printer`: `current.description`, `last_print.description` |
| When a print ended and, for a failure, its layer | `GET /api/printer`: `last_print.ended_at`, `last_print.ended`, `last_print.layer`, `last_print.total_layers`; the final report's `layer` and `total_layers`; `GET /api/printer/mine`: `last_print.ended_at` |
| Stop following accepted from any user of the group | `POST /api/printer/deliveries/<delivery>/stop-following`; the link offered when `current.delivery` is not `null` and `current.stale` is true |
| The printer's name as the printer reports it | `GET /api/printer`: `name` |
| The sliced file each delivery job used | The delivery job object's `slice`; the final report's `sliced_file_kept.slice` |
| The user's live delivery job and last print | `GET /api/printer/mine`: `live`, `last_print` |
| The time of a connector's last sync before it went offline | `GET /api/printer`: `silent_for_s`, `silent_at_least` |
| A print started at the printer's screen | `GET /api/printer`: `current.from_penguinslicer` false |
| How a print that is no longer followed ended | `GET /api/printer`: `last_print.ended` `stopped_following` or `given_up` |
| A printer connector out of date | `GET /api/printer`: `connector.outdated` |
| When the sliced file expires after a print | The final report's `sliced_file_kept` |
| The share of a plate sent, while it is on its way | `GET /api/printer`: `current.sent_percent`; the sender's own print card also from its report's `bytes_sent` and `bytes_total` |
| Every user's card for the print going on, and every user's Cancel sending and Stop following | `GET /api/printer`: `current.delivery`, for every user of the group |
| How a print ended, and who stopped it | `GET /api/printer`: `last_print.ended`, `last_print.stopped_by`, `last_print.printer_fault`; the final report's `state`, `stopped_by`, `printer_fault` and `error` |
| Whether to offer Stop print, and the id to name | `GET /api/printer`: `current.stop_offered`, `current.print` |
| Which warning may be answered from the page, what it needs first, and what became of the answer | `GET /api/printer`: `current.pause_warning` |
| Who asked a print stop, whether it is still on its way, and why it did not stop the print | `GET /api/printer`: `current.print_stop`; a delivery job's report: `print_stop` |
| The layer reached, the stages and the fault's code, under a print's folded Details | The final report's `layer`, `total_layers`, `printer_stages_seen` and `printer_fault.code` |
| A print's figures, only once they are this print's, and "not known yet" before | `GET /api/printer`: `current.percent`, `current.layer`, `current.total_layers`, `current.remaining_min`, each `null` until then; a delivery job's report: the same fields and `expected_s`, left out until then |
| Which stages of the printer to tick | `GET /api/printer`: `current.printer_stages_seen`; a delivery job's report: `printer_stages_seen` |
| The printer's own words for the fault a print waits on, its code, and what to do at the printer | `GET /api/printer`: `current.printer_fault`, `current.at_the_printer`; a delivery job's report: `printer_fault`, `at_the_printer` |

### The nozzle, the filament sources and the plate

Three fields of [the printer object](#the-printer-object), each always present, as every
field of it is. A **filament source** is a place the printer can draw filament from: the
external spool, or one slot of a unit of the AMS. What the relay reads of the printer's
report to fill them is believed, not yet seen from the H2S
([printer delivery's details](../delivery/README-details.md)); a form it does not know gives
`null`, never a failure.

| Field | Type | Meaning |
|---|---|---|
| `nozzle` | object or null | `{"diameter_mm": <number or null>, "flow": "standard", "high_flow" or null}`: the nozzle as the printer reports it, the diameter in millimetres rounded to 0.01, each part `null` when the printer does not report it. `null` when the printer reported no nozzle, the connector is not online, or the connector lacks the ability to pass on the printer's report |
| `filament_sources` | list or null | Each filament source the printer reports, in the order the printer numbers them, the external spool first; each the object below. `null` when the printer reported none, the connector is not online, or the connector lacks the ability to pass on the printer's report |
| `for_plate` | object or null | The relay's verdict on sending one sliced plate to this printer, below; only with `GET /api/printer?slice=<id>`, and `null` in every other answer that carries the printer object |

**A filament source.**

| Field | Type | Meaning |
|---|---|---|
| `place` | object | Where it is: `{"kind": "external"}`, or `{"kind": "ams", "unit": 0, "slot": 2}`, the unit and the slot numbered as the printer numbers them (an AMS HT unit is one of 128 to 135, with the one slot 0). A send names a source by its place |
| `material` | string or null | The filament's material as the printer reports it (`"PLA"`), at most 16 characters; `null` when not reported |
| `colour` | string or null | `#RRGGBB`; `null` when the printer reports none or one of another form |
| `name` | string or null | The spool's name as the printer reports it (`"Bambu PLA Basic"`), at most 40 characters; `null` when not reported |
| `profile` | string or null | The name of the filament profile the printer reports for the spool (`"PolyLite PETG"`), from its id by [the table of filament profile names](sliced-file.md#filament-profile-names); `null` for an empty slot, an id the table does not hold, or none. A page shows it in the material's place where it is given. Absent from a front server of before it, which a page reads as `null` |
| `identified` | boolean | Whether the printer identified the spool (read its tag), rather than taking what was set on its screen or its own default (it fills a spool without a tag as PLA by itself before anyone sets it). A material set on the screen counts as a tag's in `print_from` and `warnings`; a page marks a source not identified, with a material reported, as not read from the spool |
| `loaded` | boolean | Whether this source is the one loaded in the nozzle now |
| `empty` | boolean | Whether the slot holds no spool; always `false` for the external spool, which no sensor reports (a missing material there means only that it is not reported) |
| `choosable` | boolean | Whether a send may print from it: not empty, and in a kind of unit the start command can name. With a connector that lacks the ability to start from a chosen source, every source but the external spool has `choosable` false with the reason "The printer connector cannot start a print from this unit.", so `print_from` preselects only the external spool and a send naming another is `delivery.filament_source_unnamable` |
| `reason` | string or null | With `choosable` false, the relay's sentence saying why ("This slot is empty.", "The printer connector cannot start a print from this unit."); `null` otherwise |

The material, colour and name are the printer's own text, cut and cleaned by the relay; a
page shows each as its characters and never as markup, and a colour not of the form
`#RRGGBB` never reaches a style.

**`for_plate`**, the verdict on a plate:

| Field | Type | Meaning |
|---|---|---|
| `print_from` | object or null | The place of the source the relay preselects, among the choosable sources only: the source loaded in the nozzle if its material is the plate's; failing that, the first slot of the AMS whose material is the plate's; failing that, the external spool if its material is the plate's; failing that, `null`, and the page's Send waits for a choice. Two materials match when equal after trimming and upper-casing (`"PETG"` and `"PETG-CF"` do not). That order is taken first among the sources of the plate's own filament profile (the summary's `filament_id`, [the sliced file](sliced-file.md#summary), equal to the printer's id for the spool after trimming and upper-casing), then among every source of the plate's material. `null` also when `filament_sources` is `null` |
| `send_allowed` | boolean | Whether the relay would accept a send of this plate as far as the nozzle and the build plate go; `false` exactly when `refusal` is not `null` |
| `refusal` | object or null | The [error report](error-report.md) a send of this plate would be refused with, `delivery.nozzle_mismatch`, or `delivery.connector_needs_restart` for a build plate the printer connector cannot name, the same report the send answers; `null` when neither stands in the way. Whatever of the nozzle the printer does not report, or the plate does not need, is not checked |
| `warnings` | list | `[{"place": <a place>, "message": <the relay's sentence>}]`, one for each choosable source whose material, as the printer reports it, is not the plate's ("The printer reports this spool as PLA, but the plate was sliced for PETG. Load PETG, or correct the material on the printer's screen.") or that has no material reported ("The printer reports no material for this spool. The plate was sliced for PETG. Set the spool's material on the printer's screen."), whether or not the printer read a tag. A spool of the plate's material is a match whatever its filament profile: for the warning, profiles of one material are taken as interchangeable, the profile only ordering the preselection (Polymaker G-Flex PETG beside ordinary PETG is a known case where they are not, and gets no warning either: [the design of Sun 2026-12-13](../docs/specs/2026-12-13-g-flex-petg-filament-design.md#the-send-step-and-the-g-flex-spool)). Empty when there is none. The page shows the warning of the source chosen. A warning never refuses a send, and a page never turns Send off for one: a user may know a slot's label or colour is wrong |

The rules are the relay's alone; the page shows them and decides nothing.

**`connector.outdated`** is `true` when the relay lists an ability the connector did
not list in its last request, and `false` when it listed them all; `version` decides
nothing. A connector that lists no ability, as a connector of the previous version does, is
outdated by this rule whatever its version, `"unknown"` included.

Examples: [printer-free-with-sources.json](examples/wizard-front/printer-free-with-sources.json)
(free, with a nozzle and the external spool and an AMS of four slots, one empty),
[printer-free-for-plate.json](examples/wizard-front/printer-free-for-plate.json)
(the same, asked with a sliced plate: a slot preselected and a warning on another), and
[printer-free-for-plate-nozzle-refused.json](examples/wizard-front/printer-free-for-plate-nozzle-refused.json)
(the printer reports a standard nozzle and the plate was sliced for a high-flow one).

#### The printer's status for a plate: `GET /api/printer` with `slice`

The page's Send step, with a sliced plate, asks `GET /api/printer` with the
query parameter `slice`, the slice job's id. The front server finds the slice job's sliced
file among the signed-in user's in the current group, as a send does (step 1 of the send),
and hands the relay what the plate needs, from the sliced file's summary
([the sliced file](sliced-file.md#summary)). The
answer is `{"printer": <the printer object>}` with `for_plate` the relay's verdict. Without
`slice`, or with a slice job not found, not the user's, not of the current group, not
finished or past its keeping, the answer is as without it, `for_plate` `null`: never a
refusal of the status. A sliced file whose summary says nothing of what the plate needs (one
sliced before the summary carried it) gets a verdict that allows the send and preselects nothing. The request
is counted as any status request (120 a minute with `GET /api/printer/mine`) and is answered
`429` as `GET /api/printer` is.

#### The send names its filament source, and is refused for the nozzle

The request becomes `{"slice": "<slice job id>", "print_from": <a place>}`
([printer-send-request.json](examples/wizard-front/printer-send-request.json) keeps the
older form, which stays valid). `print_from` left out is the external spool, which is what a
page of the previous version sends. `print_from` is exactly `{"kind": "external"}`, or
exactly the keys `kind` (`"ams"`), `unit` and `slot`, each of `unit` and `slot` a JSON
integer that is not a boolean; any other key, type or value of `kind`, and `null`, is `400`
`front.bad_request` and never reaches the relay, so the relay stores only a place of
one of those two forms. A connector that
lacks the ability to start from a chosen source is not given `print_from`, and prints from
the external spool; a send to it naming any other source is refused
`delivery.filament_source_unnamable` (the `choosable` row above), so the Send step never
says one source while the printer draws from another.

Five `409` refusals of [the send's table](#post-apiprinterdeliveries--send) are of the plate
against the printer, checked last, in this order, after `delivery.job_in_flight`:
`delivery.nozzle_mismatch`, `delivery.connector_needs_restart` (of a build plate),
`delivery.filament_source_gone`, `delivery.filament_source_empty`
and `delivery.filament_source_unnamable`.

A send whose source carries a warning is accepted: a warning never refuses. On each of the
five the page does as on the send's other refusals: the sentence in place of Send, never sent
again by itself, and `GET /api/printer` asked at once.

#### A failure of a delivery job at the start

| Code | In | Example |
|---|---|---|
| `delivery.filament_source_empty_at_start` | A final `failed` report, at the stage `starting`: when the printer connector was about to start the print, the chosen slot held no spool, so it started nothing and removed the file it had sent. `retryable` true | [`printer-delivery-filament-source-empty-at-start.json`](examples/wizard-front/printer-delivery-filament-source-empty-at-start.json) |

The page shows it as it shows any other `delivery.*` failure in a report.

#### What the wizard needs of them

| The wizard needs | Request and field |
|---|---|
| The filament sources under "Print from", each with its material, colour, name and whether it can be chosen | `GET /api/printer?slice=<id>`: `filament_sources` |
| The source preselected, and the warnings to show | `GET /api/printer?slice=<id>`: `for_plate.print_from`, `for_plate.warnings` |
| Whether the nozzle allows Send, and the sentence when it does not | `GET /api/printer?slice=<id>`: `for_plate.send_allowed`, `for_plate.refusal` |
| The connector lacking an ability the relay has | `GET /api/printer`: `connector.outdated` |

#### The page's line when a user picks another filament source

`POST /api/reports/failure` gains the `what` `source_chosen` and three fields. The page sends
it when the user picks, under "Print from" on the Send step, a choosable source other than the
one shown as preselected for that sliced plate (`for_plate.print_from`), so that the log tells
a user's choice from a change at the printer between the status and the send. Picking the
preselected source sends nothing. Picking the same other source again sends nothing; picking
yet another sends the line again. Coming back to the preselected source sends nothing, and the
next pick of another source after it sends the line again, the same source as before
included: each line is one move away from the preselection or one change of the source picked.
A new sliced plate starts afresh.

| Field | Required | Meaning |
|---|---|---|
| `preselected` | with `source_chosen` | The place shown as preselected, `null` when none was |
| `picked` | with `source_chosen` | The place picked |
| `slice` | with `source_chosen` | The slice job's id of the sliced plate on the step, at most 64 characters of letters, digits, `_` and `-` |

A place is of the same two forms as a send's `print_from`: exactly `{"kind": "external"}`, or
exactly the keys `kind` (`"ams"`), `unit` and `slot`, each of `unit` and `slot` a JSON integer
that is not a boolean, the unit from 0 to 255 and the slot from 0 to 15 (every unit and slot
the relay reads of a printer, so every place the printer object gives passes). Any field missing, or of another form, is `400` `front.bad_request` and
nothing is written; the three fields beside any other `what` are dropped. `step` is the step
the page is on; `detail` is left out. Example:
[report-failure-source-chosen.json](examples/wizard-front/report-failure-source-chosen.json).
The line counts toward the page's reports a minute, as every report does; over the limit the
page holds it until the limit lets it go. A front server of before refuses the `what` with
`400` `front.bad_request`; the page sends the line once and, after any refusal or loss, sends
none again for that page load, and shows nothing. The line is no error: the log's report
`errors` leaves it out.

## The printer connector as one executable

The front server serves [one connector version](connector-relay.md#a-connector-version), the
printer connector as an executable for each system. A front server that holds none answers `404`
`front.no_such_request` at each address below, which an executable already on somebody's
computer takes as "go on with the code you have". The addresses are offered only when the front
server runs a relay; without one each is the same `404`, as any path not offered. None needs a
sign-in, a group or the wizard's mark, and none is limited (each answer is a file held in memory).
Each carries `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`, and `HEAD` is
answered as `GET` without the body.

**`GET /connector/current`** answers `200` with
([example](examples/connector-relay/connector-current.json)):

| Field | What it is |
|---|---|
| `code` | The code id of the connector version served, twelve lowercase hexadecimal digits |
| `built` | Its build time, RFC 3339 UTC to the second |
| `files` | For each of the five files below, by its name: `size` in bytes and `sha256` in lowercase hexadecimal. `windows.exe` is there a second time under [its former name](#the-former-name-of-windowsexe). The files of a system named in `earlier` are not here |
| `abilities` | What the programs of `code` can do, the [abilities](connector-relay.md#every-request) they list, in alphabetical order. Left out when `version.json` names none. The connector does not read it |
| `signed` | `statement`, the `version.json` of the connector version as a text, byte for byte, and `signature`, the owner's signature of it as minisign writes it. Left out while there is no signature. The printer connector reads this field and no other, and takes only what the signed statement names |
| `earlier` | Only while the program of a system is of an earlier code than `code` (GitHub had no Mac free to build it): by system, `mac`, `windows` or `linux`, its `code` and `built`, and `files` as above for that system's files |

```json
{"code": "3f9a1c2b7e04", "built": "2026-12-29T06:02:58Z", "abilities": ["camera_picture", "…"],
 "files": {"windows.exe": {"size": 1929216, "sha256": "50e7…"}, "windows": {"size": 1929216, "sha256": "50e7…"},
           "linux": {"size": 2097152, "sha256": "acac…"},
           "names.json": {"size": 6120, "sha256": "1b16…"}},
 "earlier": {"mac": {"code": "2bfa1dff386e", "built": "2026-12-29T03:35:19Z",
                     "files": {"mac": {"size": 3604480, "sha256": "62c6…"},
                               "mac.zip": {"size": 1650213, "sha256": "594e…"}}}}}
```

`earlier` is never given with `signed`: only whole connector versions are signed, and the deploy command
makes no other.

**Why a system in `earlier` is left out of `files`.** Every executable of before `signed` compares the
one `code` with its own, says nothing of its system in the request, and takes its system's file from
`files`. With its file there it would download a program that is not of `code`, refuse it, and do so at
every start. With none there it goes on with the code it has after one request, whichever that is, and
its screen says "Could not update the printer connector (PenguinSlicer's answer was not of the form
expected); running the one on this computer." It takes the new code at the first start after that
system's program is served again. The program at the address itself is whole and of the earlier code,
so somebody who downloads it has one that works.

The whole request of the released executable, read on Tue 2026-12-29 from one built of the commit of
`2bfa1dff386e`, is `GET /connector/current`, with no query, `user-agent: penguinslicer-connector/<code id>
(built <time>)`, `accept: */*` and `host`. Nothing in it names the system, so the front server cannot give
a system an answer of its own. That executable, run against a front server serving its own system a program
of an earlier code, behaved as above, both when it was of that earlier code and when it was of another.

| Address | Saved by a browser as | `Content-Type` |
|---|---|---|
| `/connector/mac` | `penguinslicer-connector` | `application/octet-stream` |
| `/connector/mac.zip` | `penguinslicer-connector-mac.zip` | `application/zip` |
| `/connector/windows.exe` | `penguinslicer-connector.exe` | `application/octet-stream` |
| `/connector/linux` | `penguinslicer-connector` | `application/octet-stream` |
| `/connector/names.json` | (not named) | `application/json` |

### The former name of `windows.exe`

The front server also answers the Windows program under the name `windows`, in `files` of `/connector/current` and
at `/connector/windows`, with the same bytes. Printer connectors already on people's Windows computers know no
other name there, and update by themselves only while it is answered:

| The code id of the printer connector | Reads its file's size and SHA-256 | Downloads |
|---|---|---|
| `19128e7db129`, and every one before it | In `files`, under `windows` | `/connector/windows` |
| `b2da336e6e71` | In the signed statement, under `windows.exe` | `/connector/windows` |

Nothing new uses the former name; links people already have go on working. It is in one place of the front
server, `connector_versions.FORMER_NAMES`. **What ends it:** the front server's report `connectors` names no
Windows computer whose printer connector has one of these code ids or an earlier one. One that was off
meanwhile could then no longer update by itself, and whoever runs it downloads the program again.

### The signature of a connector version

A printer connector takes only a connector version whose
[statement](connector-relay.md#a-connector-version) is signed with one of its built-in public keys. The front
server offers one connector version, in `/connector/current` and at the addresses above, and may hold a
newer one that waits for its signature, which nothing else tells of.

- **`GET /connector/waiting`** answers `200` with the statement of the one that waits, byte for byte,
  `application/json`; `204` with no body when none waits.
- **`POST /connector/waiting`** takes the signature of that statement as its body, the file minisign writes,
  at most 2,048 bytes. No sign-in and no mark of the page: only the holder of the secret key can have made one.
  The front server checks it with the same public keys, keeps it in the state bucket, and offers that
  connector version from then on, after a restart too. Each answer is one plain sentence, since the
  signing script shows it to a person: `200` it is offered now; `400` the signature is not a valid one
  for it; `409` none waits; `413` too long, or sent without its length; `503` the signature could not be kept, and
  nothing changed.

Every executable ever downloaded asks `/connector/current` at each start and then downloads its own
system's file (one of since Fri 2027-01-01 also
[while it runs](connector-relay.md#the-update-of-a-connector-that-runs)), so these addresses, the fields `code`, `built`, `files` and `signed` and their meaning are never removed or
changed, but for [the former name of `windows.exe`](#the-former-name-of-windowsexe) once its end has come; a new
field may be added. None of these answers is ever a redirect, which the
executable does not follow.

## The front server's error reports

Each is an [error report](error-report.md). The sentences are the front server's own; they say
"your CAD program", never "Onshape", since a sentence written on a server cannot know whether
the page is inside Onshape. Each code is of one of the error report's two kinds
([Every code and its kind](error-report.md#every-code-and-its-kind)): a failure of the
service (`front.bad_request`, `front.configuration_invalid`, `front.no_such_request`,
`front.not_from_wizard`, `front.sliced_file_not_ready`, `front.slice_unreachable`,
`front.state_bucket_unreachable`, `front.too_many_reports`, `front.unexpected`) carries the service's words and says what went
wrong only in its `detail`. "Quiet retry" is defined under
[Retrying](#retrying-and-why-every-request-is-safe-to-repeat).

| Code | Status | When | `retryable` | The page |
|---|---|---|---|---|
| `front.not_signed_in` | `401` | No cookie, one neither cookie key reads, one past its thirty days, or (phase 4) a different person signed in to Onshape, or a renewal token of Onshape's refused a second time | false | Makes the trip to Onshape at a quiet moment; inside the panel, Connect |
| `front.sign_in_refused` | `401` | The user refused Onshape's request (the failed sign-in page) | false | Sign in with Onshape |
| `front.sign_in_failed` | `401` | The returned value was not the one sent out, or Onshape refused the code (the failed sign-in page) | false | Sign in with Onshape |
| `front.sign_in_limited` | `429` | More failed sign-ins in a minute from the client's address (an IPv6 address by its /64), or from every address, than the front server's limit; Onshape is not asked (the failed sign-in page, with `Retry-After`) | true | Sign in with Onshape, after a minute |
| `front.sign_in_unavailable` | `503` | Signing in with Onshape is not set up on this front server, in its reduced form (the Onshape app's identifier or secret not given); `/signin` and its callback answer the failed sign-in page at once, Onshape never asked | false | Nothing, in honest use; a cookie already held goes on working |
| `front.onshape_unreachable` | `503` | Onshape did not answer, at sign-in (the failed sign-in page) or while reading a user's groups again | true | On an `/api/` request, a quiet retry |
| `front.sign_in_renewing` | `503` | Phase 4: Onshape refused the renewal token of the user's cookie, most often because another answer has just renewed it ([Renewing Onshape's tokens](#renewing-onshapes-tokens)) | true | Quiet retry |
| `front.group_not_allowed` | `403` | A request that acts for a group names none, or one the cookie does not list | false | Takes the first group and says so |
| `front.not_from_wizard` | `403` | A changing request without the wizard's mark, or from another address | false | Nothing, in honest use |
| `front.configuration_changed` | `409` | A write whose `based_on` is no longer the saved document | false | Reload and edit again |
| `front.configuration_invalid` | `422` | A failure of the service, since every case a screen can cause is prevented there: a save whose differences break rules 1 to 12 or a limit, or that the slice service's check refuses; `where.path` | false | Shown as a failure of the service, the `detail` under Details |
| `front.configuration_save_unknown` | `404` | Put back of an entry with no kept document. "That earlier configuration is no longer kept." / "Choose a newer save from the History." | false | Shown |
| `front.configuration_file_invalid` | `422` | A save with `from_file`, or the file's preview, whose differences break a rule or a limit (`where.why` `"rule"`) or hold a value the slice service's check refuses (`where.why` `"value"`, `where.problem`) | false | Shown with the file's name |
| `front.slice_unknown` | `404` | No such slice job for this user, or another user's; on a send, also one the user submitted under another group than the current one | false | As [Asking about a slice job](#asking-about-a-slice-job) says |
| `front.sliced_file_not_ready` | `409` | The sliced file of a slice job not yet finished or not yet stored | false | A fault of the page; shown |
| `front.sliced_file_expired` | `410` | The sliced file is past both its two hours, or has gone from the state bucket | false | The expired message, with Slice again |
| `front.sliced_file_too_large` | (in a report) | A sliced file over 50 MB reached the front server, which refuses to store it; it arrives as the `error` of a `failed` progress report | false | The failure, with no Slice again |
| `front.delivery_unknown` | `404` | No such delivery job for this user: not known, sent by another user, or of another group, the three alike | false | Asks `GET /api/printer/mine` ([The codes of the printer requests](#the-codes-of-the-printer-requests)) |
| `front.slice_unreachable` | `503` | The slice service did not answer, also at a save's check, at the conversion of a read and at every pass-through | true | Quiet retry |
| `front.state_bucket_unreachable` | `503` | Reading or writing the state bucket failed | true | Quiet retry |
| `front.too_many_requests` | `429` | The user uploads parts, submits plate configurations or saves the configuration (past 20 saves a minute) faster than the front server allows, or the front server's loop guard stopped the calls to Onshape | true | Quiet retry, after `Retry-After` |
| `front.too_many_streams` | `429` | The user already holds four progress streams | true | Open |
| `front.too_many_reports` | `429` | The page sends reports about itself faster than allowed | false | Drops the report |
| `front.bad_request` | `400` | A request of the wrong form: no `Content-Length` on a part, a body that is not JSON where JSON is required | false | A fault of the page; shown |
| `front.no_such_request` | `404` | A path or method this front server does not offer | false | A fault of the page; shown |
| `front.unexpected` | `500` | An unexpected failure inside the front server; the trace goes to the log | true | Quiet retry |

`front.sign_in_renewing` reads "Your sign-in is being renewed." and "It is tried again by
itself in a moment."
([examples/wizard-front/sign-in-renewing.json](examples/wizard-front/sign-in-renewing.json)).
The codes `onshape.*`, which `POST /api/onshape/parts` answers, are the Onshape
integration's: their sentences name Onshape, since that request comes only from Onshape's
panel ([The refusals](onshape-front-server.md#the-refusals)).

One code is the slice service's and is named by this contract: `slice.stopping` (`503`,
`retryable` true), the stopping answer to a submission
([Submitting a plate configuration](#submitting-a-plate-configuration)).

## Left open by the guides

Each item is owned by a guide and not settled here. The requests above are written so that
either answer fits.

- **What Onshape tells a panel** (phase 4): whether it gives the user and the company is
  believed, not seen. Without the user nothing triggers a new sign-in
  for a different person. The first use of Onshape's panel shows which, in the line
  `panel_page` ([What Onshape tells a panel](../front/README.md#what-onshape-tells-a-panel)).
- **Whether the trip can be made unseen inside the panel, and whether Chrome sends the cookie
  to the embedded page** (phase 4). Connect and its small window are what is built; an
  unseen trip would use the same `/signin` and callback. The cookie of the embedded page is
  believed from PenguinCAM's panel, and `panel_page` says at each load whether one came
  ([What Chrome allows an embedded page](../front/README.md#what-chrome-allows-an-embedded-page)).
- **A user's fifth progress stream.** It is refused with `front.too_many_streams`; what the page
  shows, or whether it follows by `GET /api/slices/<slice>` every second or two instead, is the
  wizard's to settle
  ([The fifth progress stream](../front/README.md#the-fifth-progress-stream),
  [the wizard's item](../wizard/README.md#open-items-of-the-other-guides-that-would-change-the-panel)).
- **Whether progress arrives as it is sent through Cloudflare and Railway** (phase 3). If not,
  the page asks the latest report every second or two by the requests that give it
  ([Whether progress arrives as it is sent](../front/README.md#whether-progress-arrives-as-it-is-sent)).
- **Railway's limit on one request** (phase 3): the upload of one part is one request of up to
  7.5 MB and a sliced file one answer of up to 50 MB
  ([Railway's limit on one request](../front/README.md#railways-limit-on-one-request)).
- **The printer's undecided items** (phase 5), each owned by printer delivery's or the
  wizard's guide: who writes the one-line description of a plate, what follows a print that
  is no longer followed, a send repeated while its delivery job is live, unpairing while a
  delivery job has not ended, pairing again, clearing the recorded time of silence, connector
  versions and the rate limits of phase 5. [The printer, from phase 5](#the-printer-from-phase-5)
  builds each guide's recommendation; a ruling against one changes that section
  ([printer delivery's undecided items](../delivery/README.md#what-is-undecided-or-unmeasured)).

## A printer that cannot be connected to

Fixed by [the design of Mon 2026-12-07](../docs/specs/2026-12-07-printer-unreachable-design.md)
and [its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md), and built
([the build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md)). It adds to
[the printer, from phase 5](#the-printer-from-phase-5): the printer object's new fields, one
request, a line of the page's and four codes. Its examples are in
[examples/wizard-front/](examples/wizard-front/README.md). The relay makes every field below
([the relay and its caller](relay-caller.md#a-printer-that-cannot-be-connected-to)); the front
server passes it on as it is given.

Every sentence the page shows for these fields is the design's, word for word: its sections
"What a user reads" and "Changing the access code or the IP address from the page", and the
sentences added at the build under "How the messages are written". Which sentence and which
steps are shown for which values is the design's and the wizard's guide's; this section fixes
only the names and shapes the page reads them from.

### The printer object gains

Each field is always present, as every field of the printer object is, and `null` where it
does not apply; each is `null` with `no_printer`. A page of before ignores them.

| Field | Type | Meaning |
|---|---|---|
| `id` | string or null | The printer's id, `p` and sixteen lowercase hexadecimal digits, which a connection change names. Opaque to the page; a new pairing gives a new one. Nothing assumes one printer for each printer connector |
| `serial_end` | string or null | The last 4 characters of the printer's serial number, for the heading's second line; `null` until the connector's first sync names one |
| `address` | string or null | The IP address or host name the connector uses for the printer now, or the word `public` for an IP address that is not private (shown "a public IP address"); `null` until the connector names one |
| `address_source` | object or null | How the connector came to `address`, for the troubleshooting line "How the IP address is known": `{"found_by": "typed", "discovered", "entered" or "searched", "age_s": <whole seconds since, for entered and searched, else null>, "by": {"name", "you"} for entered, else null}`. `null` when `address` is |
| `connector_os` | string or null | The system of the computer running the printer connector (`Windows`, `macOS`, `Linux` or the system's own name), from the paired-printer record, so it stays across a restart of the front server; `null` until the connector names one. The page shows "a Windows computer", "a Mac", "a Linux computer", and leaves the sentence out for any other value |
| `paired` | object or null | `{"by": {"name": "Alex Chen", "you": false}, "at": <time>}`: who typed the pairing code, and when |
| `outage` | object or null | In the states `offline` and `unreachable`: the outage, below. `null` in every other state |
| `followed` | object or null | `{"from", "to", "age_s"}` for 24 hours after the connector followed the printer to a new address, in any state: the address before, the address now (each as `address` is written) and the whole seconds since, as of the answer; else `null` |
| `connection_change` | object or null | The connection change the relay holds for this printer, below; `null` when it holds none |

**`name`**, from the build: the name the printer announced (`printer_name` of the record, when
not empty); else "Bambu Lab" and the model (the model the printer gave, else the relay's table
from the serial number's first 3 characters); else "Bambu Lab printer". The model and the name
are kept in the paired-printer record, so the name no longer falls back to "Bambu Lab printer"
after a restart of the front server.

**The icon's word.** In the states `offline` and `unreachable` the printer-status icon reads
"Not connected" with the grey dot, in place of "Offline"; a screen reader hears "PenguinSlicer
is not connected to <name>." and the case's first sentence.

**`outage`.** Every key is present; `null` stands for a value not known or not read. With
`offline`, `case` is `connector_offline` and every other key is `null` but `lost_at` and
`lost_at_least` when the record holds them; the time of the last sync is `silent_for_s` and
`silent_at_least`, as built.

| Key | Type | Meaning |
|---|---|---|
| `case` | string | `connector_offline` with `offline`; with `unreachable` the connector's case (`access_code_rejected`, `connected_no_status`, `connector_computer_moved`, `other_device`, `blocked_on_computer`, `printer_not_accepting`, `no_answer`), or `not_known` for a connector that sent none |
| `case_age_s` | integer or null | Whole seconds since the case began to hold |
| `lost_at` | string or null | The time of the last connection: the moment the last message from the printer reached the connector, or, with `lost_at_least`, the moment the relay first learned of the outage |
| `lost_at_least` | boolean or null | `true` when `lost_at` is only when the relay learned of the outage: the third last-connected sentence ("…disconnected since at least…") |
| `last_message_from` | string or null | `run` or `file`: a message from the printer reached the running connector (the first sentence, "…last connected at…"); `pair`: the printer answered when it was paired and has not been connected since (the second, "…since it was paired at…") |
| `tries`, `last_try_age_s`, `last_try_took_s`, `last_reason` | integer, integer, integer, string; each or null | The failed tries of the outage, the last one's age and length, its reason (`timeout` "no response after 5 seconds", `refused` "connection refused", `no_route` "no route to that address", `access_code` "the printer rejected the access code", `tls` "the secure connection failed", `name` "the name was not found on the network", `other` "the connection failed") |
| `rejected_age_s` | integer or null | Whole seconds since the printer last rejected the access code in this outage. With `no_answer` it is the earlier rejection's sentence ("Just before it stopped responding, at 2:16 pm, …") |
| `ports` | object or null | `{"status_port", "file_port"}`, each `open`, `refused`, `silent` (shown "no response"), `no_route` or `not_read` (its part of the line left out) |
| `ping`, `ping_ms` | string, integer; each or null | `answered` with `ping_ms`, `silent`, or `not_read` (the line left out) |
| `device` | string or null | `printer` ("the printer"), `other` ("another device"), `none` ("none") or `not_read` (the line left out) |
| `computer` | object or null | `{"address_now", "address_then", "same_network", "same_router"}`, each as the connector sent it |
| `other_serial_end` | string or null | The other serial number's last 4 characters, for the first form of `other_device` |
| `search` | object or null | `{"age_s", "addresses", "found"}` of the outage's last search. The page shows its line only while the case is one that searches (`no_answer`, `other_device`, `printer_not_accepting`, `connector_computer_moved`) |

**`connection_change`.**

| Key | Type | Meaning |
|---|---|---|
| `id` | string | The change's id, `c` and sixteen lowercase hexadecimal digits |
| `state` | string | `sending`, `collected`, `done`, `not_collected`, `forgotten` or `too_old` ([the relay's memory of a change](relay-caller.md#a-connection-change-in-the-relays-memory)) |
| `results` | object | A key for each value the change held, `access_code` and `address`, each `null` until its result: `applied`, `rejected`, `pending`, `address_silent`, `address_other_serial` or `not_this_printer` |
| `by` | object | `{"name", "you"}`: who entered it, `you` decided by user key |
| `asked_at` | string | When it was first entered |
| `other_serial_end` | string or null | With `address_other_serial`, the last 4 characters of the serial number found at the address |

Never a value: no access code and no address a user entered is in the printer object, in any
answer, to any user. The page shows the line under the field from these keys and the printer's
state: `sending` with the state `offline` is "The printer connector is offline. PenguinSlicer
will keep trying…", `sending` otherwise "Sending the new …", `not_collected` "…stayed
offline…", `forgotten` "…restarted before it could try…", `too_old` "This printer connector is
too old…", and each result its own line. A change whose `by.you` is false is shown in the
form "Alex Chen entered a new access code at 2:20 pm." and its outcome.

### `POST /api/printer/connection-change` — change the access code or the IP address

**For:** the two fields "Change the access code" and "Change the IP address" in the printer
details, offered for every paired printer.

**Request** ([printer-connection-change-request.json](examples/wizard-front/printer-connection-change-request.json),
sent again: [printer-connection-change-again-request.json](examples/wizard-front/printer-connection-change-again-request.json)):

| Field | Required | Meaning |
|---|---|---|
| `printer` | yes | The printer object's `id` |
| `values` | yes | `{"access_code": <text>}`, `{"address": <text>}` or both, as the user typed them, spaces at either end removed by the page |
| `id` | no | Only when the tab sends its change again: the `id` the first answer gave |
| `entered_age_s` | with `id` | Whole seconds since the user pressed Save, 0 to 600 |

A body that is not a JSON object, a `printer` that is not a string, `values` that is not an
object holding one or both of the two keys and nothing else, each a string of at most 256
characters, an `id` not of its form, or an `entered_age_s` missing beside `id` or not a whole
number from 0 to 600, is `400` `front.bad_request`, and never reaches the relay. The front
server writes no part of `values` in any line, and its `detail` names the fault without the
value.

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `202` | The relay holds a change for the printer: this one, or another user's that replaced it | `{"printer": <the printer object>}`, its `connection_change` the change held | `printer-connection-change-accepted.json` |
| `400` | A body of another shape | `front.bad_request` | |
| `404` | `printer` is not the group's paired printer's `id` | `delivery.printer_unknown`, `retryable` false | `printer-connection-change-printer-unknown.json` |
| `409` | The printer connector, heard since the front server started, cannot take this change | `delivery.connection_change_unavailable`, `retryable` false | `printer-connection-change-unavailable.json` |
| `422` | An access code that cannot be one | `delivery.access_code_invalid`, `retryable` false | `printer-connection-change-access-code-invalid.json` |
| `422` | An address that is not an IP address or a host name | `delivery.address_invalid`, `retryable` false | `printer-connection-change-address-invalid.json` |
| `429` | The user's limit of changes | `delivery.rate_limited`, with `Retry-After`, as [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) | |

**Mark:** yes. **Group:** yes. **Limit:** counted with sends that are not repeats, cancels,
stop-followings, print stops and unpairings, 10 a minute for each user. No other limit: the
relay keeps no count of rejected access codes and refuses no change because earlier ones were
rejected. **Repeat:** a change sent again with its `id` changes nothing that was applied.

**What the tab does.** The tab that sent a change keeps its values and its `id` in its own
memory, never in the browser's storage, until the change's first result or 10 minutes after
the user pressed Save, whichever is first; then it forgets the values.

- When two status answers in a row carry `connection_change` `null`, or none at all (a front
  server of before, or a relay that restarted), within those 10 minutes, the tab sends its
  change again, once, with `id` and `entered_age_s`, unasked.
- When a status answer, or the `202`, carries a `connection_change` with another `id`, another
  user's change replaced this one: the tab forgets its values at once, sends nothing, and shows
  "Alex Chen entered a new access code at 2:20 pm, after yours. Yours was not sent." from that
  change's `by` and `asked_at`.
- While a change it sent is `sending` or `collected`, the tab asks `GET /api/printer` as it
  does after a pairing: every second for up to thirty seconds, then every 10 seconds.

### The page's line when it shows a case

`POST /api/reports/failure` gains the `what` `printer_case_shown` and one field: the page
sends it once a page load, for each case, when it first shows that case's text (in the printer
details or on the Send step).

| Field | Required | Meaning |
|---|---|---|
| `printer_case` | with `printer_case_shown` | The case shown, one of the nine names of `outage.case` |

`step` is the step the page is on; `detail` is left out. Example:
[report-failure-printer-case.json](examples/wizard-front/report-failure-printer-case.json).
A front server of before drops a `what` it does not know with its line, as it does any field
it does not list.

### The documentation page the steps link to

The cases' steps link to the documentation page "Keep the printer connector running"
(`GET /docs/run-the-printer-connector`, [the user documentation](#the-user-documentation)), at
two places whose anchors the page's headings give:

| The link's words | Address |
|---|---|
| "How to check and start the printer connector" | `/docs/run-the-printer-connector#check-that-it-is-running` |
| "How to restart the printer connector" | `/docs/run-the-printer-connector#restart-it` |

Each address is relative, so it reaches the front server that served the page, in a tab, in
Onshape's panel and on one machine. Every link of the page's to the documentation site is in
one module, `wizard/src/docs-links.js`, as such an address.

### The codes

| Code | Status | On | `retryable` | The page | Example |
|---|---|---|---|---|---|
| `delivery.printer_unknown` | `404` | connection change | false | The sentence under the field; asks `GET /api/printer` at once | `printer-connection-change-printer-unknown.json` |
| `delivery.connection_change_unavailable` | `409` | connection change | false | The sentence under the field, with the link "How to restart the printer connector" | `printer-connection-change-unavailable.json` |
| `delivery.access_code_invalid` | `422` | connection change | false | The sentence under the access code's field; the field keeps what was typed | `printer-connection-change-access-code-invalid.json` |
| `delivery.address_invalid` | `422` | connection change | false | The sentence under the IP address's field; the field keeps what was typed | `printer-connection-change-address-invalid.json` |

Each is a code a user can act on ([the error report](error-report.md#printer-deliverys)).

### The examples

| File | What it is |
|---|---|
| `printer-unreachable-no-answer.json` | The design's worked example 1: the incident of Sun 2026-12-06 at 2:20 pm, `no_answer` after the printer rejected the access code |
| `printer-unreachable-access-code-rejected.json` | The design's worked example 2: the printer back on its network, rejecting the access code |
| `printer-unreachable-not-known.json` | A printer connector of before: `unreachable` with no outage of its own, its time "at least" |
| `printer-offline-outage.json` | `connector_offline`, with the computer's system and who paired |
| `printer-followed.json` | Free, after the connector followed the printer to a new IP address, an access code entered by another user accepted earlier |
| `printer-connection-change-request.json`, `printer-connection-change-again-request.json` | A new access code; the same change sent again by its tab |
| `printer-connection-change-accepted.json` | The `202` to the request, the printer connector offline |
| `printer-connection-change-printer-unknown.json`, `printer-connection-change-unavailable.json`, `printer-connection-change-access-code-invalid.json`, `printer-connection-change-address-invalid.json` | The refusals |
| `report-failure-printer-case.json` | The page's line when it first shows a case |

Every printer example of [examples/wizard-front/](examples/wizard-front/README.md) carries the
nine new fields; those written before this section was built give them as the relay gives
them for a printer connector that names no address and no system.

### Old and new versions together, for a printer that cannot be connected to

| Pairing | What a user sees |
|---|---|
| A page of before, a front server of now | The page ignores the new fields and shows what it shows today |
| A page of now, a front server of before | No `outage` key: the page shows `not_known` without a time ("PenguinSlicer cannot connect to the printer." and the steps of `no_answer`), and offers no connection change, since the printer object has no `id` |
| Two front servers during a deploy, one of before | The page keeps the last `outage` it was given until two answers in a row lack one, so the text does not flicker; a change is sent again by the tab's rule above |
| A printer connector of before | `not_known` with the time of loss by the relay's rule; the fields answer "This printer connector is too old…", by `delivery.connection_change_unavailable` or the state `too_old` |

## The last print's ending and the printer's state

Fixed by [the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)
and built by [its build plan](../docs/plans/2026-12-08-last-print-ending-plan.md).
[The printer object](#the-printer-object)'s `state` says only what the printer can do now, and
two fields carry how the last print ended and a printer notice. Two lines of the page's tell
the log when an ending's badge was shown and when the ending was seen. The relay makes both
fields ([the relay and its caller](relay-caller.md#the-last-prints-ending)); the front
server passes them on as it is given them.

Which sentence is shown for which values, and where, is the design's (its section "What each
surface shows"), word for word; this section fixes only the names and shapes the page reads.

### `state` never `failed`

A front server never sends `failed` (rule 9 of the table of `state`): `free` when the printer
reports no print going, whatever its main state and whatever its last print did. A health
report standing while no print is going never moves `state`: it is a printer notice (below) or
nothing. The icon has no word Failed. A page reads `failed` from a front server of before as
`free`.

### The two fields

Each field is always present, as every field of the printer object is, and `null` with
`no_printer`. A page of before ignores them.

| Field | Type | Meaning |
|---|---|---|
| `last_ending` | object or null | How the printer's last print ended, whoever started it, the same for every user of the group; `null` when nothing is known under the current pairing. Given in every state but `no_printer`, a print going included (the page shows nothing of it then) |
| `printer_notice` | object or null | With `state` `free` only: a health report of level 1 or 2 that has stood for at least 30 seconds while no print is going, as [a fault](#a-fault) with `kind` `"health"` (and `hint` when the relay has one). Of several, the most serious. `null` in every other state and otherwise |

**`last_ending`.** Every key is always present.

| Key | Type | Meaning |
|---|---|---|
| `id` | string or null | Names the ending for "seen": the delivery job's id (`j` and eight lowercase hexadecimal digits) for an ending read from a delivery job; for every other ending the relay saw, an id it makes, `e` and sixteen lowercase hexadecimal digits, a new one for each ending. `null` for the printer's word alone, which is never news. Opaque to the page |
| `ended` | string | `done`, `failed` or `stopped`, the only three that can be news; or, for a delivery job no longer followed, `stopped_following` or `given_up`, as `last_print.ended` says them, until a later ending replaces it |
| `from_penguinslicer` | boolean or null | `true` for a print PenguinSlicer sent; `false` for one started on the printer's screen; `null` for the printer's word alone |
| `sender` | object or null | `{"name", "you"}` as in `current`, `you` decided by user key for each answer; `null` unless `from_penguinslicer` is `true` |
| `description` | string or null | The one-line description of the plate; `null` unless `from_penguinslicer` is `true` |
| `delivery` | string or null | The delivery job's id; `null` unless `from_penguinslicer` is `true` |
| `stopped_by` | object or null | With `stopped`: `{"kind": "user", "name", "you"}` for a print stop from PenguinSlicer, `{"kind": "printer"}` for a stop on the printer's screen, as `last_print.stopped_by`; `null` with `stopped` when the printer does not say who stopped it, and `null` with every other `ended` |
| `printer_fault` | object or null | With `failed`, the fault the print ended with ([a fault](#a-fault)); `null` when the printer gave none, and with every other `ended` (a cancelling code is the sign of a stop, never a fault) |
| `layer`, `total_layers` | integer or null | The last layer the printer reported for this print, and the layers in all; `null` when not reported, and for the printer's word alone |
| `ended_at` | string or null | When the relay first read the end (not when its 15 seconds' wait for a cancelling code ran out). `null` only for the printer's word alone: a page tells that ending by this `null` and by nothing else |
| `ended_after` | string or null | The last moment the relay heard the print still going; `null` when it is not known (the relay restarted while the printer was silent, or it never saw the print going) and for the printer's word alone |
| `ended_age_s` | integer or null | Whole seconds since `ended_at`, as of this answer; `null` when `ended_at` is |

**When it ended,** as the page reads it. The page places the end on its own clock as the
moment of the answer less `ended_age_s`, and `ended_after` the same distance before it as the
two times are apart, so that a wrong clock in the browser changes nothing. The time is
**exact** when `ended_after` is not `null` and the two times are at most 40 seconds apart (the
limit at which a print goes quiet, `stale` of `current`); a **span** when they are further
apart; a **bound** when `ended_after` is `null`. Only an exact time can be news. The 40 seconds
are this contract's figure, held by the page as a constant; the relay's setting for a quiet
print moves the relay's tests only.

**News, seen and the news window** are the page's alone: the front server holds neither, and
nothing about them travels in this contract but the page's lines below. The news window is 12
hours, a figure of the page's.

### The page's lines for an ending

`POST /api/reports/failure` gains two `what`s and two fields. The page sends
`last_ending_badge_shown` once for each ending, when it first draws that ending's badge in this
browser, and `last_ending_seen` once for each ending, when the user has seen it (the design's
rule: its sentence on the screen while the page is visible, then an action on the page).

| Field | Required | Meaning |
|---|---|---|
| `ending_id` | with either `what` | The ending's `id`, as `last_ending.id` gives it: `j` and eight, or `e` and sixteen, lowercase hexadecimal digits |
| `ended` | with either `what` | `done`, `failed` or `stopped` |

`step` is the step the page is on; `detail` is left out. Examples:
[report-failure-last-ending-badge.json](examples/wizard-front/report-failure-last-ending-badge.json),
[report-failure-last-ending-seen.json](examples/wizard-front/report-failure-last-ending-seen.json).
Each counts toward the page's reports a minute, as every report does. A front server of before
refuses a `what` it does not know with `400` `front.bad_request`; the page sends either line
once and never again after any refusal, and shows nothing.

### Old and new versions together, for the last print's ending

| Pairing | What a user sees |
|---|---|
| A page of before, a front server of now | The page ignores both fields. It never meets `failed`, so its icon reads Free after any ending; its grey last-print line and the sender's card are as before |
| A page of now, a front server of before | No `last_ending` key: no badge and no ending's line, and the sender's card of the last print and the last-print note as built, from the user's own delivery job. `failed` is read as `free` |
| Two front servers during a deploy, one of before | The page keeps the last `last_ending` it was given until two answers in a row lack the key, so the badge does not flicker; an ending the browser holds as seen stays seen |
| A paired-printer record of before | No last ending until the next print ends: `last_ending` `null`, or the printer's word alone when the printer reports `FAILED` |

### The examples, for the last print's ending

Every printer example of [examples/wizard-front/](examples/wizard-front/README.md) carries the
two fields; those written before this section was built give them as the relay gives them for
a paired-printer record of before, both `null`. No example carries the state `failed`. Each
example below is answered at the time its `ended_age_s` gives.

| File | What it is |
|---|---|
| [printer-free-news-failed.json](examples/wizard-front/printer-free-news-failed.json) | Free; Alex Chen's print failed at 3:12 pm, at layer 51 of 74, as another user of the group sees it ten minutes later: news, exact |
| [printer-free-news-finished-yours.json](examples/wizard-front/printer-free-news-finished-yours.json) | Free; the user's own print finished, ten minutes ago: news, exact |
| [printer-free-stopped-from-page.json](examples/wizard-front/printer-free-stopped-from-page.json) | Free; Sam Rivera stopped Alex Chen's print from the page, its stop read from `fail_reason` after a restart of the front server |
| [printer-free-at-printer-news.json](examples/wizard-front/printer-free-at-printer-news.json) | Free; a print someone started on the printer's screen failed, the relay having seen its end: news, exact |
| [printer-free-span.json](examples/wizard-front/printer-free-span.json) | Free; a print started on the printer's screen failed while the printer connector was silent: a span, never news |
| [printer-free-bound.json](examples/wizard-front/printer-free-bound.json) | Free; Alex Chen's print finished, learned after a restart of the front server in a silence: a bound, never news |
| [printer-free-printer-word.json](examples/wizard-front/printer-free-printer-word.json) | Free; the printer's word alone: `FAILED` with a cancelling code, nothing known under this pairing (the case reported) |
| [printer-free-notice.json](examples/wizard-front/printer-free-notice.json) | Free with a printer notice (`07FF-2000-0002-0004`), no last ending |
| [printer-free-not-followed.json](examples/wizard-front/printer-free-not-followed.json) | Free; the last ending is a delivery job whose following a user stopped |
| [report-failure-last-ending-badge.json](examples/wizard-front/report-failure-last-ending-badge.json), [report-failure-last-ending-seen.json](examples/wizard-front/report-failure-last-ending-seen.json) | The page's two lines |

## The configuration format 2, its history and the catalog

The requests of stage 1 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
as [editing an Onshape group's configuration](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#reading-and-saving),
[profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md#the-wizard-and-the-front-server-contractswizard-front-servermd)
and [the wider profile catalog](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md#the-contracts-to-be-built)
fixed them. Every request below is signed in; "Onshape group checked" means
[the current group](#the-current-group)'s check. Their examples are in
[examples/wizard-front/](examples/wizard-front/README.md). The configuration's shapes (format 2,
the differences, the merged configuration, the configuration file) are
[the configuration's](configuration.md#format-2-an-onshape-groups-differences). Every route of
this section shipped in stage 1, before any page calls it, so a page of a later stage never
meets a front server without the routes it calls.

### The requests of format 2, the history and the catalog

| Method | Path | For | Onshape group | Repeat |
|---|---|---|---|---|
| `GET` | `/api/configuration?shape=new` | The merged configuration and its differences | checked | safe |
| `PUT` | `/api/configuration` | A save of the differences, with its id (format 2 body) | checked, the area's | the save's id |
| `GET` | `/api/configuration/history` | The history's entries, newest first | checked | safe |
| `GET` | `/api/configuration/history/<entry>` | One save's differences, for Put back | checked | safe |
| `GET` | `/api/configuration/history/<entry>/file` | The configuration file of an entry, for Download | checked | safe |
| `POST` | `/api/configuration/file-preview` | What a file chosen for Put back from a file holds, checked as its save would be, written nowhere | checked | safe |
| `POST` | `/api/profiles/check` | The slice service's check of one profile with the plate's changes, for one printer type and nozzle (the Settings step) | checked | safe |
| `GET` | `/api/filament-values?alias=&printer=&nozzle_flow=` | One catalog filament's values, passed through from the slice service | checked | safe |
| `GET` | `/api/settings-table?format=2` | The table of settings in format 2, passed through | none | safe |
| `POST` | `/api/catalog/entries` | The catalog's entries for a configuration, or for presets being imported (`process_names`), passed through | none | safe |
| `GET` | `/api/catalog/offered` | The offered catalog filaments, passed through | none | safe |

`POST /api/configuration/file-preview` and `POST /api/profiles/check` are counted with the
page's reads, not its saves. Every pass-through is compressed when the request accepts it, and
answers `503 front.slice_unreachable` when the slice service does not answer, as
`GET /api/settings-table` does. Each pass-through passes the slice service's answer on
unchanged ([the slice service's HTTP interface](slice-http-interface.md#the-wider-catalog-and-profiles)).

### `GET /api/configuration?shape=new`

**Answer** `200` ([configuration-new.json](examples/wizard-front/configuration-new.json)):

| Field | Meaning |
|---|---|
| `configuration` | The merged configuration: the built-in default with the Onshape group's differences, each entry from `dropped` marked `no_longer_offered`, filaments sorted by name after case folding |
| `differences` | The stored differences, or the ones just converted from format 1, or `null` when the Onshape group has none or they are unusable |
| `default_version` | The built-in default's version |
| `name` | The Onshape group's name, always: the header's "Config: " name, never "PenguinSlicer default" |
| `revision` | The marker of the stored differences (`config-2/<group>.json`), or `null` when there are none |
| `unusable` | `null`, or `{"why": <the reason, for a person writing by hand>}` when the stored differences break a rule; `configuration` is then the built-in default alone ([configuration-unusable.json](examples/wizard-front/configuration-unusable.json)) |

Who saved last is `differences.saved`; no history read is made. The first read of an Onshape
group that has a format 1 document and no differences converts it and writes the differences
(`if_absent`; a lost race reads the winner's). It writes nothing while the slice service cannot
be reached, and answers `503 front.slice_unreachable`, which the page retries. A format 1
document that is invalid gives `unusable` from the format 1 rule broken and writes nothing. The
converted differences always pass the rules a read holds them to, by the stated rules of
[the configuration](configuration.md#format-2-an-onshape-groups-differences) ("Format 1 turned
into differences"), so a converted document never reads as unusable. A save sent before any
read converts first the same way, and so meets the converted revision. Stored differences
whose merged configuration holds no filament, or a filament with no profile, break rule 4 and
are unusable.

**Without `shape=new`** (a page of before): exactly the body above as built, on
`config/<group>.json` or today's built-in default, and `config-2/` is never read.

**Older answers.** The page reads `X-PenguinSlicer-Version` on every answer to this read: an
answer in format 1 to a `shape=new` read, from a front server older than the page, is retried
quietly; an answer from a front server older than one the page has already heard from is
ignored, so a filament a newer release adds never comes and goes during a deploy's overlap.
Two refusals from a front server older than the page are retried quietly too, by the one retry
policy, until the page's own front server answers: `404 front.no_such_request` to
`POST /api/catalog/entries` (a route it lacks), and `400 slice.bad_plate_configuration` to
`POST /api/slices` (it passes the submit's `config_filament_id` and `config_profile_id` to the
slice service of now, which refuses them). From a front server as new as the page, each is
shown as before.

### `PUT /api/configuration`, format 2

**Request** ([configuration-save-request.json](examples/wizard-front/configuration-save-request.json)):
`{"differences": <format 2>, "based_on": <revision or null>, "save": <the save's id>}`, and
optionally `put_back` (an entry's id, only with Put back) or `from_file` (only with Put back
from a file, never both;
[configuration-save-from-file-request.json](examples/wizard-front/configuration-save-from-file-request.json)):
`{"file_name", "group", "group_name", "entry", "at", "by": {"name"}}`, copied from the file.
`save` is required: 20 characters of `[a-z0-9]`, made by the page once for each press of Save
and sent unchanged with every try of it. `file_name`, `group_name` and `by.name` are 1 to 120
characters after trimming, none a control, format or direction character; every other field of
`from_file` of the configuration file's own form (`at` a time in UTC, or the date alone that the
file of PenguinSlicer's own entry carries, sent as the file holds it). A `save`, a `put_back` or a `from_file` that
breaks its form, or a field not listed, is `400 front.bad_request` before any read. A body
holding `configuration` (format 1, as a page of before would send) is `422
front.configuration_invalid` by rule 2: no page writes it. The page edits the `differences` it
read, by id, applying the user's one change; it never computes differences from a built-in
default, which no route returns. The front server writes `saved` over whatever the page sent.
`based_on` `null` writes with `if_absent`, otherwise `if_marker`. `config/<group>.json` is
never written.

**Answers.**

| Status | When | Body |
|---|---|---|
| `200` | Written, after the conditional write and the history entry | `{"revision", "name"}` ([configuration-saved.json](examples/wizard-front/configuration-saved.json)) |
| `200` | A repeat: the stored document's `saved.save` is this `save`; the entry is written if missing | `{"revision", "name"}`, the stored revision |
| `200` | A repeat after another user's save: the entry `config-history/<group>/<save>.json` exists while the stored document has moved on. The page then reads the configuration | `{"revision", "name", "repeated": true}` ([configuration-save-repeated.json](examples/wizard-front/configuration-save-repeated.json)) |
| `400` | `save`, `put_back` or `from_file` of the wrong form | `front.bad_request` |
| `409` | `based_on` is stale and it is no repeat | `front.configuration_changed`, as built. The page reads again and composes its message from the newer document's `saved` |
| `422` | The differences break a rule (1 to 12), their merged configuration holds no filament or a filament with no profile (rule 4, at every save, a Put back's too), or a limit (20 filaments, 20 profiles of a filament, on the merged configuration, at a save that adds an entry), or the slice service's check refuses a profile | `front.configuration_invalid`, a failure of the service with `where.path` ([configuration-invalid.json](examples/wizard-front/configuration-invalid.json)); with `from_file`, `front.configuration_file_invalid` instead |
| `429` | Past 20 saves a minute by one user (printer entries not counted) | `front.too_many_requests`, with `Retry-After` |
| `503` | The slice service's check cannot be made (unreachable, or a slice service of before answering `404`) | `front.slice_unreachable`; nothing written |

**The slice service's check at a save.** Before writing, when the merged configuration adds or
changes (by profile `id`, compared by value with the merged configuration it replaces) a
profile's `overrides` or `filament_overrides`, the front server sends those profiles to
`POST /profiles/check` with `printers` empty, so a save is never refused for a printer's or a
nozzle's limit. A new profile whose two maps are empty is not sent, nor a change of `layers`,
a rename or a removal. A save with `put_back` is never sent to the check and never refused by
the limits of 20. A save with `from_file` is a save like any other.

**The configuration's line** `configuration_edited` carries the history's lines in place of
leaf paths, and with `from_file` also `from_file_group` and `from_file_entry`, its lines
without `file_name`: neither a file's contents nor its name reach the log.

### The history

**Storage** in the state bucket, kind `configuration_history`, format 1, under
`config-history/<group>/`: `<entry>.json`, the head (`format`, `entry`, `at`, `user`
`{"id", "name"}`, `kind` `"save"` or `"printers"`, `revision`, `based_on` and
`default_version` for a save, `put_back` or `null`, `from_file` `{"group", "entry"}` or absent,
`lines`, at most 50 then `{"what": "more", "count": n}`; at most 16 kB);
`<entry>.document.json`, the differences as saved, for every save; `<entry>.unusable`, an
unusable stored document's bytes (at most 256 kB), copied on the save that replaced it. Written
after the conditional write: the document, then the head. Heads beyond the newest 100 (by `at`)
are deleted with their files. A failure to write the entry is the line
`configuration_history_failed` and does not fail the save.

**An entry's id** is 20 characters of `[a-z0-9]`: a save's is its `save`; a printer entry's is
made by the relay, from a cryptographic generator. **PenguinSlicer's entries** are worked out
at each read from the built-in default's `changes`, never stored: their id is `default`, the
item's date as `YYYYMMDD` and its place in `changes` from 1 as five digits
(`default2026121400001`), their `at` the date alone, `by` `{"name": "PenguinSlicer"}`, `kind`
`"default"`; shown to an Onshape group only where the change reached its merged configuration
and only when dated after its oldest kept head; placed before that day's heads; never offered
for Put back and not counted among the 100.

**The history's line**, the one shape for every entry and for the built-in default's `changes`:
`{"what", "how", "name", "id"?, "old_name"?, "filament"?, "profiles"?, "printer"?,
"nozzle_flow"?, "value"?, "file_name"?, "connector_name"?, "nozzle"?}`. `what` is one of
`filament`, `profile`, `profile_layers`, `profile_purpose`, `profile_settings`,
`download_printer`, `unusable_replaced`, `put_back`, `put_back_file`, `replaced_from_file`,
`section`, `printer`, `printer_connector`, `nozzle`, `more`; `how` one of `added`, `removed`,
`renamed`, `changed`. A change no row covers is `section` `changed` with the section's name;
the page shows a `what` it does not know as "Changed <section>.". `id` is held by the built-in
default's `changes` only.

**`GET /api/configuration/history`** ([configuration-history.json](examples/wizard-front/configuration-history.json)):
`{"entries": [{"entry", "at", "by": {"name"}, "kind", "put_back", "has_document", "lines"}]}`,
newest first, every kept entry and PenguinSlicer's entries; it reads heads only. The example
shows the shape only: its PenguinSlicer entry of 2026-12-14 sits below a first head of
2026-12-15, which the rule above does not show.

**`GET /api/configuration/history/<entry>`** ([configuration-history-entry.json](examples/wizard-front/configuration-history-entry.json)):
`{"entry", "differences"}`. An `<entry>` not of the id's form is `400 front.bad_request` before
any read; one the Onshape group has no document for is `404 front.configuration_save_unknown`
([configuration-save-unknown.json](examples/wizard-front/configuration-save-unknown.json)).

**`GET /api/configuration/history/<entry>/file`**: the [configuration file](configuration.md#format-2-an-onshape-groups-differences)
([configuration-file.json](examples/configuration-file.json)) of the configuration
as it was after that entry (the differences of the newest save at or before it; for an entry
with none kept, empty differences), with `Content-Disposition: attachment;
filename="penguinslicer-<group id>-<YYYY-MM-DD of the entry, Pacific>.json"`. Every entry the
history lists has one, PenguinSlicer's and printer entries included. It holds no printer field.

### `POST /api/configuration/file-preview`

**Body** ([configuration-file-preview-request.json](examples/wizard-front/configuration-file-preview-request.json)):
`{"differences", "from_file": {"group", "entry"}}`. It runs the same rules, limits and slice
service's check as a save with `from_file`, merges over the built-in default as it is now and
writes nothing. **Answer** `200 {"filaments": [<names, sorted>], "profiles": <count>}`
([configuration-file-preview.json](examples/wizard-front/configuration-file-preview.json)),
worked out from the differences alone, or the save's own refusal.

**A file refused,** by the preview or by its save, is `422 front.configuration_file_invalid`,
a code a user can act on, its `where.why` `"rule"` for the rules and limits
([configuration-file-invalid-rule.json](examples/wizard-front/configuration-file-invalid-rule.json))
or `"value"` for the slice service's check, with `where.problem` the line "<profile> of
<filament>: <the check's sentence>"
([configuration-file-invalid-value.json](examples/wizard-front/configuration-file-invalid-value.json)).
A file of another Onshape group is refused in nothing: its save writes the line
`replaced_from_file`, a file of the current Onshape group `put_back_file`.

### `POST /api/profiles/check`

**Body** ([profiles-check-request.json](examples/wizard-front/profiles-check-request.json)):
`{"printer", "nozzle_flow", "config_filament_id", "config_profile_id", "plate_overrides",
"plate_filament_overrides"}`. The front server takes the profile from the Onshape group's merged
configuration by its ids, puts the plate's changes on top and asks `POST /profiles/check` for
that one printer type and nozzle. **Answer** `200 {"problems": [...]}` as the slice service gave
them ([the slice service's example](examples/slice-http/profiles-check.json)); an
unknown id is `400 front.bad_request`; `503 front.slice_unreachable`.

### Submitting a plate, with the configuration's ids

`POST /api/slices` takes two optional fields beside the plate configuration,
`config_filament_id` and `config_profile_id`, the ids of the configuration's filament and
profile the plate uses ([slice-submit.json](examples/wizard-front/slice-submit.json)).
The front server removes both before passing the plate configuration to the slice service, and
writes into the slice job's line `layers`, `process`, `config_filament_id`, `filament_name`,
`config_profile_id` and `profile_name` from the Onshape group's merged configuration, never from
the page's text: an id it does not find writes "name not known". A submit without them is
accepted.

### A format the page asks for

A raised format is served only to a page that asks for it (`shape=new`, `format=2`), as
[A page loaded before a deploy](#a-page-loaded-before-a-deploy) says; a page states what it
reads, and the server keeps no table of versions.

### The page's line when a file is chosen for Put back from a file

Stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md#stage-3-units),
the screens of filaments, profiles and the history, calls only the routes above, which stage 1
shipped, and adds this page line and the next, `config_history_downloaded`. Whether the browser's file chooser opens inside
Onshape's panel cannot be tried by any suite (the plan's decision 8), so the page writes
`config_file_chosen` through `POST /api/reports/failure` once for each press of Put back from a
file, when the press ends: a file came back from the chooser, the chooser closed with none, or
the press was left with neither heard (the button pressed again, or the History left). A file
that comes back after its press ended as `no_answer` is still read, with no second line. It
never carries the file's name or contents. A note: the front server writes it to the log and
sends nothing to Sentry.

| `what` | Fields | Example |
|---|---|---|
| `config_file_chosen` | `chooser` (`file`: a file came back; `cancelled`: the chooser closed with none, the input's `cancel` event, or a `change` with no file; `no_answer`: neither was heard before the press was left), `file_bytes` (the file's size in bytes, an integer from 0, or `null` when no file came back), `file_read` (`configuration`: a PenguinSlicer configuration of a form the page reads; `not_json`; `not_configuration`: JSON of another `kind`, a `format` the page does not read, or a heading not of the form `from_file` takes; `too_large`: over the 300 kB the page reads; `unreadable`: the browser's file reader failed; or `null` when no file came back) | [report-failure-config-file-chosen.json](examples/wizard-front/report-failure-config-file-chosen.json) |

A body whose `chooser` is off its list, whose `file_bytes` is not a whole number from 0 or
`null`, or whose `file_read` is off its list or not `null`, is `400 front.bad_request`, as for
every page line. A front server of before stage 3 refuses the line with that `400` during a
deploy's overlap, and the page then drops that line alone for the page's load.

### The page's line when a History entry's file is downloaded

The History's Download is a plain link the browser follows, and the front server's answer to
`GET /api/configuration/history/<entry>/file` writes no line, so nothing else shows whether a
Download worked inside Onshape's panel. The page writes `config_history_downloaded` through
`POST /api/reports/failure` once for each press of Download, as the press is made, with the
entry's id and nothing of the file. A note: the front server writes it to the log and sends
nothing to Sentry.

| `what` | Fields | Example |
|---|---|---|
| `config_history_downloaded` | `entry` (the history entry's id, 20 characters of `a`–`z` and `0`–`9`, as `GET /api/configuration/history` names it) | [report-failure-config-history-downloaded.json](examples/wizard-front/report-failure-config-history-downloaded.json) |

A body whose `entry` is not of that form is `400 front.bad_request`. A front server that does not
know the line refuses it with that `400` during a deploy's overlap, and the page then drops that
line alone for the page's load.

### The page's line when presets are read

The import from Bambu Studio or Orca Slicer
([its design](../docs/specs/2027-01-01-slicer-import-design.md)) reads the user's files in the page
and sends none of them. So that a problem met in the field can be understood, the page writes
`slicer_presets_read` through `POST /api/reports/failure` once for each choice of files, when they
are read. It carries counts, the program and the names of settings, and never a file's name, a
preset's name, a value, a note, a path or an account. A note: the front server writes it to the log
and sends nothing to Sentry.

| `what` | Fields | Example |
|---|---|---|
| `slicer_presets_read` | `file_kinds` (how many files of each kind: `json`, `zip`, `bbscfg`, `bbsflmt`, `orca_printer`, `orca_filament`, `other`), `file_faults` (how many files were not read, by why: `kind`, `unreadable`, `damaged`, `locked`, `too_large`, `empty`), `program` (`bambu_studio` or `orca_slicer` when the kinds of file tell, else `null`), `program_version` (two to four numbers with points, from the first preset that has one, else `null`), `presets` (how many presets were found: `process`, `filament`, `printer`, `other`), `offered` (how many the user could add: `process`, `filament`), `refused` (how many could not be added, by why: `printer`, `parent`, `no_parent`, `not_a_preset`), `not_taken` (at most 100 names of changed settings not taken, each of `a`–`z`, `0`–`9` and `_`, at most 64 characters, and each a name PenguinSlicer itself knows: one of the table of settings or of the page's list of Orca's other settings), `not_taken_unknown` (how many other names were not taken, a whole number from 0: a name only the file holds could be anything, so it is never sent). A count of none is left out of the objects of counts | [report-failure-slicer-presets-read.json](examples/wizard-front/report-failure-slicer-presets-read.json) |

A field that holds anything else is `400 front.bad_request`. A front server that does not know the
line refuses it with that `400` during a deploy's overlap, and the page then drops that line alone
for the page's load.

### The codes of format 2, the history and the catalog

`front.configuration_invalid` (now a failure of the service), `front.configuration_save_unknown`
and `front.configuration_file_invalid`, with the new cases of `front.too_many_requests` and
`front.slice_unreachable`, are in [The front server's error reports](#the-front-servers-error-reports).

## Several printers and other Bambu Lab models

The requests of [several printers](../docs/specs/2026-12-15-several-printers-design-details.md#contractswizard-front-servermd-to-be-built)
and [sending to other Bambu Lab models](../docs/specs/2026-12-15-other-bambu-models-design-details.md#what-a-user-sees-contracts),
stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md#stage-2-units).
Every request below is signed in, carries the wizard's mark and follows
[the rules for every printer request](#rules-for-every-printer-request); "Onshape group
checked" means [the current group](#the-current-group)'s check. Their examples are in
[examples/wizard-front/](examples/wizard-front/README.md). The relay's calls behind them are
[the relay and its caller's](relay-caller.md#several-printers-and-other-bambu-lab-models); the
meaning of every record and rule is in the specs' details, which this section names and does
not repeat.

### The requests of several printers

| Method | Path | For | Onshape group | Repeat |
|---|---|---|---|---|
| `GET` | `/api/printers` (`?slice=<id>`) | The Onshape group's printers, printer connectors, additions and removals | checked | safe |
| `POST` | `/api/printer/connectors` | Pair a printer connector by its code and name it | checked | the code is used once |
| `PATCH` | `/api/printer/connectors/<id>` | Rename a printer connector (last write wins) | checked | safe |
| `DELETE` | `/api/printer/connectors/<id>?pairing=<paired.at>` | Remove a printer connector and its printers | checked | safe (`removed` false on a repeat) |
| `POST` | `/api/printer/printers` | Add a printer to a printer connector | checked | the addition's id |
| `PATCH` | `/api/printer/printers/<id>` | A printer's form: its name and its list of nozzles | checked | the save's id |
| `DELETE` | `/api/printer/printers/<id>` | Remove a printer | checked | safe (`removed` false on a repeat) |
| `GET` | `/api/printer/printers/<id>/values` | A printer's serial number, IP address and access code, for its screen | checked | safe, never retried by the server |
| `POST` | `/api/printer/deliveries` | Send, naming `printer` | checked | as in [the send](#post-apiprinterdeliveries--send) |
| `GET` | `/api/printer` | Kept for pages of before: the first supported printer | checked | safe |
| `POST`, `DELETE` | `/api/printer/pairing` | Retired: `404 front.no_such_request` after the cookie's and the group's checks ([printer-pairing-retired.json](examples/wizard-front/printer-pairing-retired.json)) | — | — |

Pairings with a right code, renames, removals and additions count toward the user's 10 changes
a minute (`429 delivery.rate_limited`); wrong pairing codes keep their own 10. Every
write answers `503` with the service's words when the store refuses it (`StoreUnavailable`, as
every relay call), and the page then keeps what it showed.

### `GET /api/printers`

**Answer** `200` ([printers.json](examples/wizard-front/printers.json)):
`{"printers": [...], "connectors": [...], "additions": [...], "removed": [...]}`. With
`?slice=<id>` each printer's `for_plate` is the relay's verdict on that sliced plate
([printers-for-plate.json](examples/wizard-front/printers-for-plate.json)), as
`GET /api/printer?slice=` gives it today; without it, `null`. Records are listed as
[the Printers section](../docs/specs/2026-12-15-several-printers-design-details.md#the-printers-section)
says: `printers` holds printer records `added` only, by name; `additions` holds the records
`adding` and every record whose result was written within the last 10 minutes, whatever its
state; `removed` holds each record `removing` or `ended` by a user's removal in its lifetime.
A record `removing` or `ended` is never in `printers`. A front server of before answers
`404 front.no_such_request`.

**A printer**: the printer object ([The printer object](#the-printer-object)), less the
fields that hold an IP address or serial characters, plus five fields. `GET /api/printer`,
kept for pages of before, gives the printer object with its address keys, each `null`:

| Field | Type | Meaning |
|---|---|---|
| `address` | — | Absent. The IP address is shown only on a printer's own screen, fetched by `GET /api/printer/printers/<id>/values` |
| `followed` | object or null | `{"age_s"}` only, without the addresses before and after |
| `outage.computer` | object or null | `{"same_network", "same_router"}`, without `address_now` and `address_then` |
| `outage.other_serial_end` | — | Absent |
| `connection_change` | object or null | As in the printer object; it holds no address. Its `other_serial_end` stays |
| `name` | string | The Onshape group's name for the printer, 1 to 40 characters, unique among its printers `adding` or `added` |
| `printer_connector` | object | `{"id", "name"}` of the printer connector that keeps it |
| `model` | string or null | "Bambu Lab " and the relay's model name ("Bambu Lab H2S", "Bambu Lab X1 Carbon"), or `null` until the printer connector's first sync names it |
| `nozzle` | object or null | As in the printer object: the fitted nozzle last reported, `{"diameter_mm", "flow"}`, or `null`; from the printer record when the printer is not connected |
| `nozzles` | list | The printer's list of nozzles, `{"diameter_mm", "flow"}` each, unique by both, in the order added, `flow` never `null`; empty only before the first report |
| `revision` | integer | The printer record's revision, from 1 |
| `model_standing`, `printer_warnings` | | Below, [The model's standing and the printer's warnings](#the-models-standing-and-the-printers-warnings) |

`serial_end`, `address_source`, `connector_os`, `paired`, `pairing`, `silent_for_s`,
`silent_at_least` and `connector` are as in the printer object; the last six describe the printer's printer
connector. `id` is the printer's id, `p` and sixteen lowercase hexadecimal digits. A printer of
the upgrade whose paired-printer record held no serial has `serial_end` `null`.

**A printer connector** ([printers.json](examples/wizard-front/printers.json)):

| Field | Type | Meaning |
|---|---|---|
| `id` | string | The connector id, `d` and sixteen lowercase hexadecimal digits |
| `name` | string | The Onshape group's name for it, 1 to 40 characters, unique among its connectors `paired` |
| `revision` | integer | The connector record's revision |
| `state` | string | `online` (a sync within 120 s), `offline`, `not_heard_from` (paired, no sync since) or `pairing` (its code typed, its token not yet collected) |
| `silent_for_s`, `silent_at_least` | integer, boolean; each or null | As the printer object's, for this connector |
| `connector_os` | string or null | As the printer object's |
| `paired` | object | `{"by": {"name", "you"}, "at"}`. `at` is the pairing's `paired_at`, which a removal names in `?pairing=` |
| `connector` | object or null | `{"code_of", "build_time", "outdated"}`, as the printer object's `connector` |

**An addition**: `id` (the addition's id), `printer`, `connector`, `name`, `state` (`adding`,
`added`, `removing` or `ended`), `result` (`null` while none, else one of the results below),
`existing` (with `already_added`, the id of the printer that already holds that serial; else
`null`), `by` `{"name", "you"}`, `asked_at`. Never a value typed: no serial number, IP address
or access code, in part or whole.

**A removal**: `{"printer", "name", "by": {"name", "you"}}`, for the page's sentences ("Sam
Rivera removed Garage H2S.").

**The case `connector_needs_restart`**, the tenth name of `outage.case`: with the state
`offline`, when the printer's printer connector synced without the ability
`several_printers`; every other key of `outage` `null`
([printers-needs-restart.json](examples/wizard-front/printers-needs-restart.json)).
`printer_case` of `printer_case_shown` may name it.

### The model's standing and the printer's warnings

The printer object, in `GET /api/printers` and in `GET /api/printer` alike, carries two fields
from
[sending to other Bambu Lab models](../docs/specs/2026-12-15-other-bambu-models-design-details.md#the-printer-object-contractswizard-front-servermd-to-be-built),
through the relay's `model_families.printer_fields`, so every printer example under
`examples/wizard-front/` carries them (`"seen"` and `[]` for an H2S).

| Field | Type | Meaning |
|---|---|---|
| `model_standing` | string | `seen`, `believed`, `slicing_only`, `two_nozzles`, `not_in_catalog` or `model_not_known`, worked out from the printer record's `model` at every answer; never `null`. The page's `supported` leaves a printer whose standing is `slicing_only`, `two_nozzles`, `not_in_catalog` or `model_not_known` out of every main screen |
| `printer_warnings` | list | Each a whole error report (`code`, `message`, `remedy`, `retryable` false, `detail`), the spec's `{"code", "message"}` with the error report's required fields added so that every check reads it as one; today only `delivery.signed_commands_possible` ("Shop P1S may not take commands from PenguinSlicer." / "If the print does not start, check that LAN Only Mode and Developer Mode are on."). It is a warning, never a refusal: Send stays on. A page of before ignores the field |

`for_plate.warnings` is unchanged. With a standing that refuses, `for_plate.send_allowed` is
`false` and `for_plate.refusal` is `delivery.model_cannot_be_sent_to`; a plate sliced for
another model, `delivery.plate_for_another_model`; a model that needs a storage card reporting
none or a problem, `delivery.storage_card_missing` or `delivery.storage_card_problem`. The
send is refused with the same report.

### The writes and the fetch

Any body of another shape, a field not listed, or an id not of its form is
`400 front.bad_request`, answered by the front server without calling the relay. A connector
id is `d` and sixteen lowercase hexadecimal digits, a printer id `p` and sixteen.

**`POST /api/printer/connectors`** ([printer-connector-pair-request.json](examples/wizard-front/printer-connector-pair-request.json)):
`{"code", "name"}`, the code as `POST /api/printer/pairing` took it, the name a string. `201
{"connector"}` ([printer-connector-paired.json](examples/wizard-front/printer-connector-paired.json));
`404 delivery.pairing_code_unknown`; `409 delivery.connector_name_taken`,
`delivery.too_many_connectors`; `422 delivery.name_invalid`; `429`. Pairing an id whose record
is `paired` or `removed` follows rule 9 of the spec and is never refused for it.

**`PATCH /api/printer/connectors/<id>`** ([printer-connector-rename-request.json](examples/wizard-front/printer-connector-rename-request.json)):
`{"name"}`, or with `configuration` a move ([Choosing a printer](#choosing-a-printer)).
`200 {"connector", "name", "revision", "configuration"}`
([printer-connector-renamed.json](examples/wizard-front/printer-connector-renamed.json)),
the name the server kept (last write wins); `404 delivery.connector_unknown`;
`409 delivery.connector_name_taken`; `422 delivery.name_invalid`; `429`.

**`DELETE /api/printer/connectors/<id>?pairing=<paired.at>`**, no body. `200 {"removed": true}`
when this call made the removal ([printer-removed.json](examples/wizard-front/printer-removed.json)),
`200 {"removed": false}` when nothing changed: unknown, already removed, or a `pairing` that is
not the connector's current one ([printer-remove-nothing.json](examples/wizard-front/printer-remove-nothing.json)).
Never refused for what its printers are doing. A `pairing` missing is `400`.

**`POST /api/printer/printers`** ([printer-add-request.json](examples/wizard-front/printer-add-request.json)):
`{"connector", "name", "values": {"serial", "address", "access_code"}, "addition"}`. `values`
holds exactly those three, each a string of at most 256 characters, trimmed by the page;
`addition` is `c` and sixteen lowercase hexadecimal digits, made by the page at the press and
sent unchanged with every repeat. `202 {"addition", "printer"}`
([printer-add-accepted.json](examples/wizard-front/printer-add-accepted.json)),
with `"result"` when the record already has one
([printer-add-applied.json](examples/wizard-front/printer-add-applied.json)); a
repeat of one addition answers with the same ids. `404 delivery.connector_unknown`,
`delivery.printer_was_removed`; `409 delivery.printer_name_taken`, `delivery.too_many_printers`,
`delivery.connector_offline`; `422 delivery.name_invalid`, `delivery.serial_invalid`,
`delivery.access_code_invalid`, `delivery.address_invalid`; `429`. No refusal holds any part of
a typed value, its length or its characters. The addition's result reaches the page in
`GET /api/printers`' `additions`:

| Result | Sentence |
|---|---|
| `applied` | "Garage H2S is added. Everyone in <Onshape group> can now send to it." |
| `rejected` | "The printer rejected the access code." "Check the access code on the printer's screen, then press Add printer again." |
| `address_silent` | "Nothing answered at that IP address within 15 seconds." "Check the IP address on the printer's screen, and that the printer is on." |
| `address_other_serial` | "The printer at that IP address has another serial number." "Check the serial number and the IP address on the printer's screen." |
| `already_added` | "The printer connector Shop already has this printer, as Garage H2S." (`existing`) |
| `not_accepting` | "The printer answered, but the printer connector could not connect to it." "Check that LAN Only Mode and Developer Mode are on." |
| `not_added` | "The printer connector Shop did not finish adding Garage H2S within 10 minutes." "Press Add printer again." |
| `removed` | "Sam Rivera removed Garage H2S before it was added." "Add it again to send to it." |

The sentences are the page's (its text table); no answer carries them.

**`PATCH /api/printer/printers/<id>`** ([printer-update-request.json](examples/wizard-front/printer-update-request.json)):
`{"save", "name"?, "nozzles_added"?, "nozzles_removed"?}`. `save` is 20 characters of
`[a-z0-9]`, made by the page once for each press of Save; each nozzles list holds at most 8
`{"diameter_mm", "flow"}`, `diameter_mm` a number and `flow` `standard` or `high_flow`. `200
{"printer", "name", "revision", "nozzles"}` ([printer-updated.json](examples/wizard-front/printer-updated.json));
a repeated `save` answers as the first and writes nothing. `404 delivery.printer_unknown`,
`delivery.printer_was_removed`; `409 delivery.printer_name_taken`; `422 delivery.name_invalid`,
`delivery.nozzles_invalid`; `429`. One history entry, a line for each change the write made.

**`DELETE /api/printer/printers/<id>`**, no body. `200 {"removed": true}` or
`{"removed": false}` as a connector's removal; never refused for a print going.

**`GET /api/printer/printers/<id>/values`**, no query. `200 {"serial", "address",
"access_code"}` ([printer-values.json](examples/wizard-front/printer-values.json)),
with `Cache-Control: no-store`; `404 delivery.printer_unknown`;
`409 delivery.connector_offline`; `409 delivery.connector_needs_restart` at once, from a
printer connector started before PenguinSlicer's update, which cannot be asked
([printer-values-needs-restart.json](examples/wizard-front/printer-values-needs-restart.json));
`504 delivery.values_no_answer`
([printer-values-no-answer.json](examples/wizard-front/printer-values-no-answer.json));
`429`. Neither the front server nor the relay retries it; the page asks again only at Try
again. **The front server's log withholds the whole body of this answer, of the addition and of
the connection change**, and no line holds any part of `values`.

**`POST /api/printer/deliveries`** takes `printer`, a printer id
([printer-send-request-printer.json](examples/wizard-front/printer-send-request-printer.json)).
Left out, the send goes to the Onshape group's printer when it has exactly one; with several it
is `409 delivery.printer_not_named`. Its refusals hold, before `delivery.not_paired`,
`404 delivery.printer_was_removed` and `delivery.printer_unknown` and
`409 delivery.printer_not_named`, and the models' refusals above.

**`GET /api/printer`** stays for pages of before: as in
[the printer's status](#get-apiprinter--the-printers-status), for the Onshape group's first
printer by name whose `model_standing` is `seen` or `believed`, or `no_printer`.

### The page's lines

`POST /api/reports/failure` takes, for several printers:

| `what` | Fields | Example |
|---|---|---|
| `printer_chosen` | `where` (`settings` or `send`), `from` and `to` (a printer id, or `download`), `nozzle` (the nozzle chosen), `fitted` (the target's, or `null`), `outcome` (`same_slice`, `slice_again`, `lay_out`, `change_settings`, `kept_slice`, `download_only`, `redrawn`, `wait_for_swap` or `slice_instead`), `slice` | [report-failure-printer-chosen.json](examples/wizard-front/report-failure-printer-chosen.json) |
| `printer_case_shown` | `printer`, the printer id whose case is shown, beside [its fields](#the-pages-line-when-it-shows-a-case) | [report-failure-printer-case-printer.json](examples/wizard-front/report-failure-printer-case-printer.json) |
| `catalog_lost_shown` | `lost` (`{"printers", "filaments"}`, the names the entries answer listed as lost), once a page load and Onshape group | [report-failure-catalog-lost-shown.json](examples/wizard-front/report-failure-catalog-lost-shown.json) |
| `printer_type_none` | `printer` (its id), `model`, `diameter_mm`, `flow` and `reason` (`model_not_known`, `model_not_in_catalog`, `nozzle_not_in_catalog` or `printer_type_and_nozzle_not_offered`), once a printer, nozzle and reason | [report-failure-printer-type-none.json](examples/wizard-front/report-failure-printer-type-none.json) |

None carries any of a printer's three values, a serial number or a part's name. The wider
profile catalog's details called the last `printer_profile_none` in Sentry's rows; its name is
`printer_type_none`.

### Old and new, for several printers

| Pairing | What a user sees |
|---|---|
| A page of before, a front server of now | `GET /api/printer` gives the first supported printer by name; a send without `printer` goes to the only printer or is `delivery.printer_not_named`; the pairing form gets `404 front.no_such_request` until the page reloads |
| A page of now, a front server of before | `GET /api/printers` is `404`: the page reads `GET /api/printer` as one printer, shows no menu, and the Printers section reads "PenguinSlicer is being updated. Open this screen again in a minute." until an answer of now |
| Two front servers during a deploy | The page keeps the last printers list until two answers in a row lack it, but drops a printer at once when an answer lists it under `removed` or a send answers `delivery.printer_was_removed`; records are read from the store before either relay says a printer is unknown |
| A printer connector of before, a relay of now | The case `connector_needs_restart`; delivery jobs not started end with `delivery.connector_needs_restart` |

### The codes of several printers

| Code | Status | When | `retryable` | The page | Example |
|---|---|---|---|---|---|
| `delivery.connector_name_taken` | `409` | Pair, rename a connector | false | Under the name field | `printer-connector-name-taken.json` |
| `delivery.printer_name_taken` | `409` | Add, rename a printer | false | Under the name field | `printer-name-taken.json` |
| `delivery.name_invalid` | `422` | Pair, add, renames; `detail` names the rule (`too_long`, `empty`, `character`) | false | Under the name field (the page prevents each) | `printer-name-invalid.json` |
| `delivery.serial_invalid` | `422` | Add | false | Under the serial number's field | `printer-serial-invalid.json` |
| `delivery.connector_unknown` | `404` | Add, rename a connector | false | Shown; the list read again | `printer-connector-unknown.json` |
| `delivery.connector_offline` | `409` | Add; the three values | true | Shown (the three values: the page's own sentence) | `printer-connector-offline.json` |
| `delivery.nozzles_invalid` | `422` | A printer's form | false | Shown (the page prevents each) | `printer-nozzles-invalid.json` |
| `delivery.values_no_answer` | `504` | The three values, after the wait, or at once when the printer connector answers that it does not hold the printer | true | "<connector> did not answer." with Try again | `printer-values-no-answer.json` |
| `delivery.connector_needs_restart` | `409` | The three values, at once, from a printer connector that cannot be asked (started before PenguinSlicer's update) | false | "<connector> needs a restart to take PenguinSlicer's update. Restart it on its computer, then try again." with Try again | `printer-values-needs-restart.json` |
| `delivery.printer_removed` | (a delivery job's final report) | Its printer, or its printer's connector, removed; `detail` `not_started`, `starting` or `printing` | false | The print card | `printer-delivery-printer-removed.json` |
| `delivery.stop_after_removal` | (a print stop's `error`) | A print stop not yet taken when its printer was removed: the delivery job's final report then carries `print_stop` in the state `lapsed` with this error | false | The print card | `printer-print-stop-after-removal.json` |
| `delivery.printer_was_removed` | `404` | Send, rename, add, on a printer a user removed; `where.printer` names it | false | The printer dropped from every menu at once | `printer-was-removed.json` |
| `delivery.too_many_printers` | `409` | Add, past 10 on one connector | false | Shown | `printer-too-many-printers.json` |
| `delivery.too_many_connectors` | `409` | Pair, past 20 in the Onshape group | false | Shown | `printer-too-many-connectors.json` |
| `delivery.printer_not_named` | `409` | A send without `printer` with several printers | false | Shown | `printer-send-printer-not-named.json` |
| `delivery.connector_needs_restart` | (a delivery job's final report) | A job not started when its connector synced without `several_printers` | false | The print card | `printer-delivery-connector-needs-restart.json` |
| `delivery.printer_unknown` | `404` | "This printer is no longer in the configuration." / "Choose another printer."; also on the send and the rename | false | Shown | — |
| `delivery.model_cannot_be_sent_to` | `409` | A send or `for_plate` for a standing that refuses; `detail` names it | false | Send off, the line | `printer-send-model-cannot-be-sent-to.json` |
| `delivery.plate_for_another_model` | `409` | The plate's `printer_model` and the printer's model differ | false | Send off, the line | `printer-send-plate-for-another-model.json` |
| `delivery.storage_card_missing` | `409` | A model that needs a storage card reports none | false | Send off, the line | `printer-send-storage-card-missing.json` |
| `delivery.storage_card_problem` | `409` | It reports a problem with its card | false | Send off, the line | `printer-send-storage-card-problem.json` |
| `delivery.start_refused_unverified` | (a delivery job's final report) | The printer answered the start that it could not verify the command | false | The print card, with How to check | `printer-delivery-start-refused-unverified.json` |
| `delivery.signed_commands_possible` | (in `printer_warnings`) | The printer's report suggests it takes signed commands only | — | The amber warning at Send, Send on | `printers.json` |
| `front.no_such_request` | `404` | `POST` and `DELETE /api/printer/pairing` | false | — | `printer-pairing-retired.json` |

`delivery.already_paired` and `delivery.unpair_while_printing` belong to the pairing routes of
a front server of before ([the error report](error-report.md#printer-deliverys)).

## The user documentation

The documentation site's routes, the redirects of the addresses under `/guides/`, and the
page's two help lines, as [the design of the user
documentation](../docs/specs/2026-12-21-documentation-design.md) gives them. The pages
themselves are made from `docs/user/` ([its README](../docs/user/README.md)).

### `GET /` — the landing page

**For:** a visitor's first page: what PenguinSlicer is for, with links to the app, the documentation
and GitHub. Made from `docs/user/landing/` with the site's bar; its style sheet and pictures are
[assets of the documentation](#get-docsassetsnamehashext--the-stylesheet-and-the-pictures).

**Answers.** `200`, whoever asks, with the documentation pages' headers and `304` rule. Its policy
allows its one inline script too, by that script's SHA-256: a tab that was open on the app at this
address in a release from before the landing page, and reloads itself, is sent on to `/app`. With
`in=onshape` the answer is [the wizard's page's](#get-app--the-wizards-page). Each landing page
answered writes the line `landing_page`, within the documentation lines' count an hour.

**Signed in:** not needed; no cookie is read or set. **Group:** none. **Repeat:** safe.

### `GET /docs`, `GET /docs/<page>` — a documentation page

**For:** the documentation site, the pages for the people who use PenguinSlicer, readable by
anyone given the address. The page's code makes no request of it; the help overlay and the
page's other links open these addresses in a new tab.

**Answers.**
- `GET /docs`: `200` with the contents page.
- `GET /docs/`: `308` to `/docs`.
- `GET /docs/<page>`: `200` with the documentation page `<page>`, for a name of lower-case
  letters, digits and single hyphens that is a page of this release other than `index` and
  `not-found` (`/docs/index` is `404`).
- Any other name of one path segment: `404`, with the page for a missing address (HTML, a link
  to the contents, `Cache-Control: no-cache`, no `ETag`).
- A deeper path, or a page's address with a trailing slash: `404` `front.no_such_request`, as
  any path no route answers.
- With `If-None-Match` equal to the page's `ETag` (compared weakly, a list or `*` included):
  `304`, no body.

Every page answer carries `text/html; charset=utf-8`,
`Content-Security-Policy: default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`,
`Cache-Control: no-cache`, an `ETag` of the page's bytes, `X-Content-Type-Options: nosniff`
and `Referrer-Policy: no-referrer`. A page holds no script and no form. The query is ignored
but for `from=help`, which the front server's log line of the page records; a page is the same
bytes with or without it.

**Signed in:** not needed; no cookie is read or set. **Group:** none. **Repeat:** safe.

### `GET /docs/assets/<name>.<hash>.<ext>` — the stylesheet and the pictures

**Answers.** `200` with the file `<name>.<ext>` of the documentation's stylesheet or pictures
when `<hash>` is the first 12 hexadecimal characters of that file's SHA-256 in this release,
with `Cache-Control: public, max-age=31536000, immutable`, `X-Content-Type-Options: nosniff`
and `Referrer-Policy: no-referrer`. Any other hash, and any other name, is `404`
`front.no_such_request` with `Cache-Control: no-store`, so no cache can keep one release's
bytes under another release's address.

**Signed in:** not needed. **Group:** none. **Repeat:** safe.

### `GET /guides/<guide>` — a redirect to the documentation page

Four addresses under `/guides/`, published before the documentation site, are permanent
redirects with no end date, since their addresses are public:

| Address | `Location` |
|---|---|
| `/guides/printer-connector` | `/docs/run-the-printer-connector` |
| `/guides/bambu-lab-printer-ready` | `/docs/printer-models` |
| `/guides/first-prints-on-a-new-model` | `/docs/printer-models#first-prints-on-a-new-model` |
| `/guides/petg-profiles` | `/docs/built-in-profiles` |

**Answers.** `301` with that `Location` and `Cache-Control: public, max-age=86400`. A
`Location` carries no fragment but the one its row names, so a browser keeps the old address's
fragment (`/guides/printer-connector#restart-it` lands on
`/docs/run-the-printer-connector#restart-it`). Any other `<guide>` is `404`
`front.no_such_request`. The rows, with the anchors each new page keeps, are
`docs/user/redirects.json`. The front server holds the same rows in its own code, since its
hosted image holds only the front server's folder, and its suite holds the two equal.

**Signed in:** not needed. **Group:** none. **Repeat:** safe.

The page's links to the documentation site are [the documentation page the steps link
to](#the-documentation-page-the-steps-link-to) and the others of `wizard/src/docs-links.js`.

### The page's help lines

The help overlay writes two page lines through `POST /api/reports/failure`, with the fields
every report carries and the ones below. Both are notes: the front server writes them to the
log and sends nothing to Sentry. They are counted on a limit of their own, never on the reports'
limit: 40 an hour from one page and 200 an hour from one user, over a sliding hour, a line
beyond either refused `429` `front.too_many_reports`. A refused one is not counted, and one the
user's limit refuses gives back its count on the page's limit. A body whose `help` or
`docs_page` is not of its form, or whose `in_onshape` is not a boolean, is
`400 front.bad_request`, as for every page line. A
front server of before refuses both with `400 front.bad_request`; that refusal ends only the
page's help lines, never its failure reports or printer lines.

| `what` | Fields | Example |
|---|---|---|
| `screen_help_opened` | `help` (the help id of the help text shown: lower-case letters, digits and hyphens, at most 40 characters), `in_onshape` (whether the page is in Onshape's panel) | [report-failure-screen-help-opened.json](examples/wizard-front/report-failure-screen-help-opened.json) |
| `screen_help_link_followed` | `help` (as above), `docs_page` (the page id of the documentation page the link opens, without its anchor: lower-case letters, digits and single hyphens, at most 64 characters) | [report-failure-screen-help-link-followed.json](examples/wizard-front/report-failure-screen-help-link-followed.json) |

The page sends each at most once for each help id in a page load, on a budget of its own of
four help lines a minute, apart from its failure reports' budget.

## A camera picture

A user asks for one picture from the printer's camera, and the page shows it. The relay's calls are
[the relay and its caller's](relay-caller.md#camera-pictures). Both requests are signed in, carry the
wizard's mark, check the current group and follow
[the rules for every printer request](#rules-for-every-printer-request).

**The printer object's `camera`** ([printers.json](examples/wizard-front/printers.json), the printer Shop H2S):
`null` when PenguinSlicer knows of no camera it can read: the printer is not connected, has not
reported yet, or is a model whose camera has another form. The page then shows no button. Otherwise the page offers one in the printer details, on the Send step while the
printer is free, and on the print card whenever the print waits for a person or has failed, whatever `can_ask` says:

| Field | Type | Meaning |
|---|---|---|
| `can_ask` | boolean | Whether a picture can be asked for now |
| `why` | string or null | When it cannot: `camera_off` (LAN Only Liveview is off at the printer) or `connector_needs_restart` (the printer connector was started before it could take pictures) |

A printer object without the field, from a front server of before, is read as `null`.

**`POST /api/printer/printers/<id>/pictures`**, no body: ask for a picture. `202 {"picture",
"printer"}` ([printer-picture-asked.json](examples/wizard-front/printer-picture-asked.json)), `picture` the
picture's id, `i` and 16 lowercase hexadecimal digits. A user who asks while a picture of the printer is being
taken is given that one. `404 delivery.printer_unknown`; `409 delivery.connector_offline`,
`delivery.connector_needs_restart`, `delivery.camera_none`, `delivery.camera_off`;
`429 delivery.rate_limited`, over 20 asks a minute for the user, which count toward no other limit. A repeat after a
lost answer is safe.

**`GET /api/printer/printers/<id>/pictures/<picture>`**, no query: fetch it. The front server
holds the request up to 10 seconds while the picture is being taken. A `HEAD` here is `404`
`front.no_such_request`: it would use the picture up and show none.

| Status | Answer |
|---|---|
| `200` | The picture ([printer-picture.json](examples/wizard-front/printer-picture.json), its data shortened), with `Cache-Control: no-store` |
| `202` | `{"picture", "printer", "state": "taking"}` ([printer-picture-taking.json](examples/wizard-front/printer-picture-taking.json)): ask again at once |
| `404` | `delivery.picture_unknown`: no picture of this id for this user. It was fetched before, was kept too long, was asked for by somebody else, or the front server restarted. The page asks for a new one by itself, once |
| `409`, `502` | `delivery.camera_off`; `delivery.picture_failed`, `delivery.picture_format` |
| `429` | `delivery.rate_limited`, counted with the user's questions about the printer's status |

| Field of the picture | Type | Meaning |
|---|---|---|
| `picture`, `printer` | string | The two ids |
| `format` | string | `h264`: one complete picture as an Annex B byte stream that begins with its parameter sets, which the page decodes; or `jpeg` |
| `data` | string | Its bytes in base64, at most 2,000,000 bytes before it |
| `age_s` | number | The seconds since it was taken, when the answer was written. The page subtracts them from its own clock to show the time |
| `light` | string | `as_it_was`, `turned_on` or `off` ([the connector and the relay](connector-relay.md#post-printerconnectorpicture)) |

A `format` the page does not know, or one its browser cannot decode, is said plainly in place of
the picture. No line of the log, no error report and nothing sent to Sentry holds a picture.

### The page's line when a camera picture cannot be shown

A picture that reached the page and could not be shown is known only to the page, so it says so once for
each picture: `POST /api/reports/failure` with `what` `camera_picture_not_shown`, `printer` and
`picture` (the two ids) and `reason`: `browser` (it has no decoder for the video), `format` (a
`format` the page does not know) or `damaged` (the browser could not decode the picture)
([report-failure-camera-picture-not-shown.json](examples/wizard-front/report-failure-camera-picture-not-shown.json)).
A note: it goes to the log, never to Sentry, and carries nothing of the picture.

### The codes of a camera picture

| Code | Status | When | `retryable` | Example |
|---|---|---|---|---|
| `delivery.camera_none` | `409` | PenguinSlicer knows of no camera it can read on this printer | false | [printer-camera-none.json](examples/wizard-front/printer-camera-none.json) |
| `delivery.camera_off` | `409` | The printer does not share its camera | false | [printer-camera-off.json](examples/wizard-front/printer-camera-off.json) |
| `delivery.picture_unknown` | `404` | Above | true | [printer-picture-unknown.json](examples/wizard-front/printer-picture-unknown.json) |
| `delivery.picture_failed` | `502` | The printer connector could not get a picture, or did not answer in time | true | [printer-picture-failed.json](examples/wizard-front/printer-picture-failed.json) |
| `delivery.picture_format` | `502` | The camera sends video of another format | false | [printer-picture-format.json](examples/wizard-front/printer-picture-format.json) |

Their sentences are [the error report's](error-report.md#printer-deliverys).

## Prusa printers

Fixed by [the design of Prusa printers](../docs/specs/2026-12-29-prusa-printers-design.md),
[its details](../docs/specs/2026-12-29-prusa-printers-design-details.md) and
[the design of more Prusa models](../docs/specs/2026-12-29-prusa-filaments-and-models-models.md). A page or a front server of before them goes on
with Bambu Lab printers as it did.

| Where | For a Prusa |
|---|---|
| A printer, an addition (`GET /api/printers`) and the printer object | `kind`: `"bambu"` or `"prusa"`. Missing (a front server of before): `"bambu"` |
| A printer connector (`GET /api/printers`) | `adds`: `{"prusa": <word>, "prusa_models": <word>}`, whether a Prusa MK3S+, and whether any other Prusa, can be added through it ([printers-prusa.json](examples/wizard-front/printers-prusa.json)). Words: `yes`; `restart`, a restart gives it the ability; `not_out`, the program served for its system cannot do it; `not_known`. The order they are decided in is [in the details](../docs/specs/2026-12-29-prusa-printers-design-details.md#what-a-restart-would-bring). `adds` missing: the page shows no kind of printer. `prusa_models` missing (a front server that knows the MK3S+ alone): `not_known`. A word the page does not know is `not_known` |
| A printer of `GET /api/printers` | `model`: the one the person chose. `stated_model`: the one the printer says it is, in the same form, when it is another; `null` when it is the same, not told or none PenguinSlicer knows. A Bambu Lab printer has no such key. `nozzle.flow` is `null` for a Prusa MK4S, CORE One and CORE One L: PrusaLink does not tell it |
| `POST /api/printer/printers` | `kind`, left out for `bambu`. `model` with `prusa`: `Prusa MK3S+`, `Prusa MK3.5`, `Prusa MK4`, `Prusa MK4S`, `Prusa MINI+`, `Prusa XL`, `Prusa CORE One` or `Prusa CORE One L`, any other `400 front.bad_request`; left out, a Prusa MK3S+, which is how the page sends one. With `prusa`, `values` holds exactly `address`, `username` and `password` ([printer-add-request-prusa.json](examples/wizard-front/printer-add-request-prusa.json)). Refusals, before any value is looked at: `409 delivery.connector_lacks_kind`; then `422 delivery.address_invalid`, `delivery.username_invalid`, `delivery.password_invalid` |
| `POST /api/printer/connection-change` | For a Prusa `values` holds one or more of `address`, `username` and `password` ([printer-connection-change-request-prusa.json](examples/wizard-front/printer-connection-change-request-prusa.json)). A key of the other kind is `400 front.bad_request`. `connection_change.results` has the same keys |
| `GET /api/printer/printers/<id>/values` | For a Prusa `{"address", "username", "password"}` ([printer-values-prusa.json](examples/wizard-front/printer-values-prusa.json)) |
| `outage.case` | Two new words: `connector_lacks_kind`, with the state `offline`, a Prusa whose printer connector was put back to an earlier program (the page takes its text from that connector's `adds`); `prusalink_without_printer`, with `unreachable`. `printer_case` of `printer_case_shown` may name both |
| `GET /api/slices/<slice>/file?as=printer` | Download asks for it, for every printer. When the summary's `printer_file` is `gcode`: the text of `Metadata/plate_1.gcode`, `Content-Type: text/x.gcode`, offered as `file` without `.3mf`; else the sliced file as without `as`. Without `as` it is always the archive, which the layer preview reads and a page of before gets. A front server of before ignores `as` |
| The log | No line holds any part of a username or a password; the lines of a request that carried them have them taken out, as an access code is |

**The results of an addition**, with the page's sentences, beside those of a Bambu Lab printer:

| Result | Sentence |
|---|---|
| `rejected` | "PrusaLink rejected the username or the password." "Type the ones that open the PrusaLink page of the printer, then press Add printer again." Every model but the MK3S+: "Type the ones the printer's screen shows under Settings, Network, PrusaLink, then press Add printer again." |
| `address_silent` | "Nothing answered at that IP address within 15 seconds." "Check the IP address on the printer's screen, and that the printer and its Raspberry Pi are on." Every model but the MK3S+: "Check the IP address on the printer's screen, that the printer is on, and that PrusaLink is enabled there under Settings, Network, PrusaLink." |
| `not_prusalink` | "What answered at that IP address is not PrusaLink." "Check the IP address on the printer's screen." |
| `other_model` | "The printer at that IP address is not a Prusa MK3S+." "Choose the right one under Model." Only from a printer connector that can add the MK3S+ alone |
| `printer_not_told` | "PrusaLink answered, but it has not reached its printer." "Check that the printer is on and that its cable to the Raspberry Pi is in place, then press Add printer again." Every model but the MK3S+: "PrusaLink answered, but it did not say which printer it is." "Check that the printer has finished starting, then press Add printer again." |
| `prusalink_too_old` | "This PrusaLink is too old for PenguinSlicer." "Update PrusaLink to version 0.7 or later, then press Add printer again." |

**The codes:**

| Code | Status | On | `retryable` | Example |
|---|---|---|---|---|
| `delivery.connector_lacks_kind` | `409` | An addition | false | [printer-add-connector-lacks-kind.json](examples/wizard-front/printer-add-connector-lacks-kind.json) |
| `delivery.connector_lacks_kind` | `409` | A send, a value change, the values, a print stop | false | [printer-send-connector-lacks-kind.json](examples/wizard-front/printer-send-connector-lacks-kind.json) |
| `delivery.connector_lacks_kind` | (a delivery job's final report) | A job not started when its connector synced without the abilities the printer's model needs | false | [printer-delivery-connector-lacks-kind.json](examples/wizard-front/printer-delivery-connector-lacks-kind.json) |
| `delivery.username_invalid` | `422` | An addition, a value change: fewer than 3 or more than 256 characters, a `:` or a quotation mark in it | false | [printer-username-invalid.json](examples/wizard-front/printer-username-invalid.json) |
| `delivery.password_invalid` | `422` | An addition, a value change: empty, or more than 256 characters | false | [printer-password-invalid.json](examples/wizard-front/printer-password-invalid.json) |

## Choosing a printer

Fixed by [the design of choosing a printer](../docs/specs/2027-01-01-printer-choice-design.md) and
[its plan](../docs/plans/2027-01-01-printer-choice-plan.md). A
**configuration** is a set of printers, filaments and profiles that the same people use. Each Onshape group
has one, whose id is the Onshape group's, and each user has one of their own, **Only me**, whose id is
the user's own id, as it is now for a user in no Onshape group. What a user can use are the
configurations of the Onshape groups the cookie lists, and Only me.

**The header.** `X-PenguinSlicer-Group` (and the query `group`) names the configuration a request acts
for. The front server accepts the ids of the cookie's groups and the user's own id, for every user; any
other is `403` `front.group_not_allowed`, as now. A request about a printer, a printer connector or a
delivery job names the configuration that one is in; a page may name another configuration on each
request.

| Shape | What it is |
|---|---|
| `GET /api/me` | Two more fields ([me.json](examples/wizard-front/me.json); a user in no Onshape group, [me-only-me.json](examples/wizard-front/me-only-me.json)). `configurations`: each `{"id", "name"}`, Only me first, then the Onshape groups in the order of `groups`; the order every menu keeps. `last_printer`: the id of the printer the user last sent to, from any page, or `null` when there is none or the state bucket did not answer, which never fails the request. A printer's id is the same wherever its printer connector is moved. `groups` stays as it is, for pages of before. Left out (a front server of before): `configurations` is read as `groups`, `last_printer` as `null` |
| `GET /api/configurations` | New; acts for no group. `{"configurations": [{"id", "name", "download_printers"}]}` ([configurations.json](examples/wizard-front/configurations.json)), each with its printer types for download as the merged configuration has them, in the order of `/api/me`. `503` with the code of a state bucket that does not answer. A front server of before answers `404` `front.no_such_request`: the page shows the configuration in use's own |
| `GET /api/printers?configurations=all`, with or without `slice` | The four lists over every configuration of the user, the configurations in the order of `/api/me` and each one's items in the order they have now ([printers-every-configuration.json](examples/wizard-front/printers-every-configuration.json)). Each item of each list has one more field, `configuration`, its configuration's id. The header is checked as for every request and chooses nothing. It counts once in the limit of `GET /api/printers`. Without the query: as now, with no `configuration`. A front server of before ignores the query: an item without `configuration` is of the configuration the header named |
| `GET /api/printer/mine?configurations=all` | `live`, `lives` and `last_print` over every configuration of the user, each delivery job with `configuration`, the one it was sent in, and `printer`, the id of the printer it was sent to ([printer-mine-every-configuration.json](examples/wizard-front/printer-mine-every-configuration.json)). The same reading of an answer without it |
| `POST /api/printer/deliveries` | The header names the printer's configuration. The sliced file may have been submitted in another of the user's configurations: it is looked for among the user's own sliced files alone. A front server of before answers such a send `404` `front.slice_unknown`, which a page newer than it repeats and does not read as a slice that is gone. `503` `front.state_bucket_unreachable` when the sliced file's record does not take the configuration it is sent in. An accepted send makes its printer the `last_printer` of `/api/me`; a send refused does not. `GET /api/printer?slice=` and `GET /api/printers?slice=` read a sliced file the same way |
| `PATCH /api/printer/connectors/<id>` | The body holds `name`, `configuration` or both, and at least one ([printer-connector-move-request.json](examples/wizard-front/printer-connector-move-request.json)); the header names the configuration the printer connector is in. `configuration`, another of the user's, moves the printer connector and all its printers there, with their ids, names and nozzles. `200` `{"connector", "name", "revision", "configuration"}` ([printer-connector-moved.json](examples/wizard-front/printer-connector-moved.json)), `configuration` always the one it is in now. A `configuration` that is the header's own is no move: the body's `name` is a rename, and without one the request is `400` `front.bad_request`. The name and the move are one change: both are made or neither. A repeat of a move that was made answers `200` as the first. Refusals, which change nothing: `403` `front.group_not_allowed` when `configuration` is none of the user's; `404` `delivery.connector_unknown`; `409` `delivery.connector_name_taken` and `delivery.printer_name_taken` when the configuration it would go to has one of that name (the first also when it already has this same printer connector, paired there by itself); `409` `delivery.too_many_connectors` when that one is full |
| The history | Two more values of `how` for `what` `printer_connector`, each with `name` and `configuration`, the **name** of the other configuration: `moved_out` in the History of the one it left and `moved_in` in that of the one it went to. Its printers have no lines of their own. A page of before shows "Changed <name>." |
| Reading a user's Onshape groups | At sign-in, and again at a `GET /api/me` once 30 days have passed since the last reading, with one request to Onshape, before which the tokens are renewed when they are expiring. Any failure of this reading (Onshape does not answer, answers a failure, or refuses to renew the tokens) leaves `/api/me` answering `200` from the cookie as it is, in a tab and in Onshape's panel alike: a reading signs nobody out and is no `503`. Tokens that were renewed are in the answer's cookie whatever the reading gave. A later `GET /api/me` asks again, within the limit of 4 readings an hour for a user. What the panel's opening does with the sign-in before the reading stays as it is. `X-PenguinSlicer-Onshape-Company`, which pages of before send, is ignored |

**The codes:**

| Code | Status | On | `retryable` | Example |
|---|---|---|---|---|
| `delivery.printer_moved` | (a delivery job's final report) | Its printer's connector was moved to another configuration; `detail` `not_started`, `starting` or `printing`, as for `delivery.printer_removed`. The print itself goes on | false | [printer-delivery-printer-moved.json](examples/wizard-front/printer-delivery-printer-moved.json) |

## Claude connections

Fixed by [the design of Claude printing](../docs/specs/2027-01-01-claude-prints-design.md). What Claude
itself asks is in [Claude and the front server](claude.md).

`GET /api/me` has `claude`, true, for a user who may use PenguinSlicer through Claude
([me-claude.json](examples/wizard-front/me-claude.json)). Left out: the user may not, and the page shows
nothing of it. To such a user the three requests below are `404` `front.no_such_request`.

They act for no configuration, and need the cookie and the wizard's mark as every request does.

| Request | Answer |
|---|---|
| `GET /api/claude` | `200` ([claude.json](examples/wizard-front/claude.json); none yet, [claude-none.json](examples/wizard-front/claude-none.json); while a code is good, [claude-code-shown.json](examples/wizard-front/claude-code-shown.json)). `address`: the address for Claude. `code`: `{"good_until"}` while the user has a connection code that is good and not used, else `null`; the code itself is never in this answer. `connections`, the newest first |
| `POST /api/claude/code` ([claude-code-request.json](examples/wizard-front/claude-code-request.json)) | `201` `{"code", "good_until"}` ([claude-code.json](examples/wizard-front/claude-code.json)): a new connection code, in this answer alone. It is good for 15 minutes and for one use, and the one before is no longer good. `time_zone` is the browser's, by name; another form is `400` `front.bad_request`. The eleventh within an hour is `429` `front.too_many_requests` |
| `DELETE /api/claude/connections/<id>` | `204`, also when the user has none of that id. Claude's next call is refused. A print that is going goes on |

Any of them is `503` `front.state_bucket_unreachable` when the state bucket does not answer.

A connection is `{"id", "client", "made_at", "last_used_at", "ended"}`:

| Field | What it holds |
|---|---|
| `client` | `claude` or `claude_code`; the page shows another as Claude |
| `made_at`, `last_used_at` | Times. `last_used_at` is right to about an hour |
| `ended` | `null`, or `{"at", "why"}` for a connection that ended by itself, which stays on the list for seven days. `why` is `reused`: a renewal token of it was used a second time |

A repeat of `POST /api/claude/code` whose answer was lost makes another code. While a code is shown, the
page asks `GET /api/claude` every 2 seconds and takes the code off once the list has a connection made
since (a sign-in connected again after End keeps its `id` and has a new `made_at`).

### What was asked through Claude

`via`, with the value `claude`, stands beside the `name` of a user who did something through Claude. Left
out, it was done on the page. A page of before passes it over. It may be in:

- `current.sender`, `last_print.sender` and `last_ending.sender` of the printer object
  ([printer-printing-claude.json](examples/wizard-front/printer-printing-claude.json)), and the sender of a
  delivery job
- a `stopped_by` whose `kind` is `user`
  ([printer-delivery-stopped-through-claude.json](examples/wizard-front/printer-delivery-stopped-through-claude.json))
- the `by` of a print stop and of an answer to a printer's warning

Claude changes no configuration, so no entry of the history has it.

What is asked through Claude is counted apart from the page's requests, each limit with the same figure.
