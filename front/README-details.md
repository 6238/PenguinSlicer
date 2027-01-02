# The front server: the builder's document

This is the builder's document for the front server. The guide beside it,
[README.md](README.md), is what the owner reads and decides from. Where the two differ, the
guide is right and this file is to be corrected. Of the front server, items 1 to 16 of
[Phase 2](#phase-2-one-machine-no-onshape-no-printer) are built: the project and its fakes,
[the bucket interface](#the-bucket-interface) in its folder form,
[the rules for every request](#rules-for-every-request) with
[the version on every answer](#the-version-and-old-and-new-versions-together),
[the log's writer](#the-log), [the development identity](#the-development-identity) and
[the cookie](#the-cookie) with one cookie key,
[serving the wizard's pages](#serving-the-wizards-pages),
[the current group's check and `GET /api/me`](#groups-and-the-current-group),
[the configuration](#the-configuration), [the table of settings](#the-table-of-settings),
[the user key](#the-user-key) and [uploading a part](#parts),
[submitting a plate configuration](#submitting-a-plate-configuration),
[following every slice job and storing its sliced file](#following-slice-jobs-and-storing-sliced-files),
[asking about a slice job](#asking-about-a-slice-job),
[progress streams](#progress-streams),
[the sliced file's details and the sliced file](#the-sliced-files-details-and-the-sliced-file),
and [the two-hour rule and the sweep](#two-hours-the-sweep-and-the-backstop) with the
once-a-minute line on how full the server is ([the log](#the-log)); and items 17 to 20, the
collecting at start, the log's gathering and the page's reports, the tests across the whole
(but for those that need a second release) and the joined suite in `together/`
([Running phase 2 on one machine](#running-phase-2-on-one-machine)); and the front server's
half of the owner's feedback on the phase 2 review, items 19, 20, 21, 24 and 25 (listed
under [Phase 2](#phase-2-one-machine-no-onshape-no-printer)).
Of [Phase 5](#phase-5-the-printer), items 1 to 9 are built, against the stand-in relay: the
stand-in relay itself ([the fakes as built](#the-fast-suite)), the store for the relay's
records, the relay's secret keys with the relay made at start (a start that fails stopping
the front server's) and stopped first at a stop, routing the connector's requests, the
`/api/printer` requests, the one-line description and the SHA-256 beside each sliced file
with the send's own checks, the sliced file's second rule and the sliced files the relay
reads through, progress streams for delivery jobs, and the relay's log lines and the
connectors' telemetry written through the `log` it is given, with pairing codes and connectors'
tokens in the search for secrets (the "As built" of
[Running the relay](#running-the-relay-from-phase-5), of
[Two hours](#two-hours-the-sweep-and-the-backstop), of
[Progress streams](#progress-streams) and of [The log](#the-log)); and item 10, printer
delivery's real relay in place of the stand-in, its own store tests run against the front
server's store, the stop answering held syncs before it closes, and the joined suite with
the real connector and the simulated printer
([The printer on one machine](#the-printer-on-one-machine-phase-5-against-the-simulated-printer));
and item 11, the command that lists the connectors still to be given a new token after the
relay's secret key is replaced ([Running the relay](#running-the-relay-from-phase-5));
and item 12, of printer delivery after the first prints: the connector's abilities passed
through, a printer message kept in the log and not printed, the setting that turns printer
messages off, and
[the log folder's ninety days and size](#the-log-folders-ninety-days-and-size); and item 13,
[the printer connector's file and its code](#the-printer-connectors-file-and-its-code),
handed out with no sign-in, packed from the checkout at start, and run joined with this
machine's `uv`; and items 14 to 17: the printer object's new fields, the print stop, what the
plate needs passed to the relay with each send and each status asked with `slice`, and the
send's `print_from` (the "As built" of [Running the relay](#running-the-relay-from-phase-5));
and item 19, [a printer that cannot be connected to](#a-printer-that-cannot-be-connected-to-the-front-servers-half);
and item 20, [the last print's ending and the printer's state](#the-last-prints-ending-and-the-printers-state-the-front-servers-half).
What needs the real printer is the hardware session's: phase 5 is built against the simulated
printer only.
Of [Phase 3](#phase-3-hosted), built: [the R2 form of the bucket interface](#the-bucket-interface)
with the fake of R2 and its calibration run, each bucket's form from the settings
([Secrets and settings](#secrets-and-settings)), finishing work in flight when asked to stop
([Stopping](#stopping)), [two front servers at once](#two-front-servers-at-once), the new
connection after a stopping slice service
([The slice service's requests](#the-slice-services-requests)), and
[running hosted](#running-hosted): the health route, the
client's address behind Railway's edge and the public scheme, the image, the check after each
deploy and the measurements' commands; [the command that reads the log bucket](#the-log),
with the test identity the walk after each deploy signs in as;
and the test that the previous front server's records are read, as far as it can be built
before a second release ([The version](#the-version-and-old-and-new-versions-together)).
Also of phase 3, against the stand-in for Onshape only: [signing in](#signing-in)
with Onshape outside Onshape, with the failed sign-in page; [signing out](#signing-out) and
the signed-out page; [the two cookie keys](#two-cookie-keys-and-replacing-one) and the
procedure for replacing the cookie key and the Onshape app's secret; every
[call to Onshape](#calls-to-onshape) counted, with
[the calibration run](#the-calibration-run) of the stand-in; the defences against
[requests from other sites](#requests-from-other-sites); and
[the development identity](#the-development-identity)'s refusal to start on Railway or on an
`https` address. And of phase 3's review fixes: the limit on failed sign-ins
([Signing in](#signing-in)), the cookie keys held to the relay's keys' form and the Onshape
app's settings under `PENGUIN_ONSHAPE_` names ([Secrets and settings](#secrets-and-settings)),
the report of the joints, the deploy check that reads it and no bucket, and the check of the
owner's credential ([Running hosted](#running-hosted)), and the log read with keys derived
from the agents' Cloudflare token ([The log](#the-log)).
Of [Phase 4](#phase-4-inside-onshape), every item is built, against the fake Onshape's
interface only and not yet joined with the Onshape integration's browser half: the whole of
[Inside Onshape's panel](#inside-onshapes-panel-phase-4) (the page id and the Connect page,
the small window, framing and the settings of one machine, renewing Onshape's tokens, a pick
into a part, the page's lines, reading a page's story and the fake Onshape's interface),
a different person under
[Groups and the current group](#groups-and-the-current-group), and the phase 4 rows of
[Calls to Onshape](#calls-to-onshape); and items 12 to 16, after the first use in real
Onshape: [retrying](#retrying), the second route for an assembly, an instance id with a
slash, the sign-in checked when the panel opens with the renewal in PenguinCAM's form, and
the fake Onshape marked by what was seen.
Of [errors and long work in Sentry](#errors-and-long-work-in-sentry), built Wed 2026-12-16
against the fake sender and a fake ingest only, nothing yet sent to real Sentry: the whole of
[The sender to Sentry](#the-sender-to-sentry) (the gate, the routing table `sentry.ROUTES`,
the record of faults sent, the limits and the line ceilings, the library started bare, the
excepthooks, `python -m penguin_front sentry-test`), the whole of
[The lines written for Sentry](#the-lines-written-for-sentry) (the accepted line, the lost
slice job with its mark, sign-in failing, the failure check, slow requests and summaries,
the early warnings, the sweep's run lines, and the incident and exception fields on the
lines), the restart without a stop under
[Two front servers at once](#two-front-servers-at-once), the reader's retired reports and
its two new filters under [The log](#the-log) ("Reading"), `failing` in the report of the
joints and the deploy check's reading of it ([Running hosted](#running-hosted)),
`GET /favicon.ico` and `GET /robots.txt`
([Serving the wizard's pages](#serving-the-wizards-pages)), and the settings
`PENGUIN_SENTRY_DSN`, `PENGUIN_SENTRY_REQUIRED`, `PENGUIN_SENTRY_LOG_FLUSH_S`,
`PENGUIN_SENTRY_SLOW_S` and `PENGUIN_SENTRY_SUMMARY_S`
([Secrets and settings](#secrets-and-settings)), each with the tests its section names.
Of [stage 1 before other Onshape groups](#before-other-onshape-groups-stage-1), built
Thu 2026-12-17 against the fake slice service and joined with the real slice service: the
configuration's format 2, its merge over the built-in default, the conversion of format 1,
the format 2 save, the file's preview, the Settings step's check and the copy command
([The configuration](#the-configuration)); [the configuration's history](#the-configurations-history);
the table's `format` passed on, the catalog's three pass-throughs and the routes kept for
pages of before ([The table of settings](#the-table-of-settings)); the submit's two ids and
the slice job's line naming the configuration's filament and profile
([Submitting a plate configuration](#submitting-a-plate-configuration)); the reports `sends`
with those names and `kept-routes` ([The log](#the-log), "Reading"); and the codes
`front.configuration_file_invalid` and `front.configuration_save_unknown` with
`front.configuration_invalid` a failure of the service ([Error reports](#error-reports)).
Of [stage 2 before other Onshape groups](#before-other-onshape-groups-stage-2), built
Thu 2026-12-17 against the stand-in relay and printer delivery's real relay, joined in
`together/` against two simulated printers, and shipped Sat 2026-12-19: the whole of
[Several printers: the front server's half](#several-printers-the-front-servers-half)
(`GET /api/printers`, the six writes and the fetch of a printer's three values with their
refusals, the send's `printer`, `GET /api/printer` kept and counted as a kept route, the
pairing routes answering `404`, the three values held out of the log and Sentry, the
connector's telemetry kept off standard output but for 21 events, the history writer, the
page's lines of stage 2, Sentry's rows and the stand-in relay's calls); the log's withholding
of `serial` and of a `values` object, and the four new result words
([Running the relay](#running-the-relay-from-phase-5), "As built", the log function); what the
plate needs gaining the printer type sliced for (the same "As built"); the command
`previous-key-connectors` printing a printer connector record's name; and the test of the
models list, now held over the documentation site's page `printer-models`
([The documentation site](#the-documentation-site)).
Of [stage 3 before other Onshape groups](#before-other-onshape-groups-stage-3), built
Sun 2026-12-20 and shipped that day: the page lines `config_file_chosen` and
`config_history_downloaded`
([The page's reports about itself](#the-pages-reports-about-itself)) and a date alone taken in
`from_file.at` ([Saving](#saving)); the History's round trip joined in `together/`.
Of [the user documentation](#the-user-documentation), built Mon 2026-12-21 and shipped that day:
[the documentation site](#the-documentation-site) (the `/docs` routes, the hash rule for
assets, the missing page, the lines and their hourly limit, the per-process read, the
redirects of the old guide pages' addresses and the tests), the help lines with their own limit
([The page's reports about itself](#the-pages-reports-about-itself)), the deploy check's step
`docs` ([Running hosted](#running-hosted)), and the joined test of a help link.
What this file says of those is true of the code in `front/` and `together/`;
every other sentence is design: it restates each requirement of the guide in the builder's
terms, with the code-level names (requests, settings, constants, error codes, records) and
the tests each requirement needs.

The names of every request and answer between the wizard and the front server, their
headers, statuses and error codes, are fixed by
[the contract between the wizard and the front server](../contracts/wizard-front-server.md),
and the shapes that pass are fixed by the data contracts it names. This file uses those
names and does not restate the shapes; where this file and a contract differ on a name or a
shape, the contract is right. The slice service's requests and answers are fixed the same
way by [the slice service's HTTP interface](../contracts/slice-http-interface.md). Names
marked *proposed* (constants, the names of records in the buckets, test names) are this
file's suggestions, and the builder settles them while building; the settings and their
defaults are fixed under [Running phase 2 on one machine](#running-phase-2-on-one-machine). A
line marked **Open** names an item the guide leaves undecided or unmeasured, with a link to
it in the guide; build nothing past it until it is settled, and where something must be
built before it is settled, the line says which reading to build.

**Terms.** The **front server** is everything behind PenguinSlicer's one address: it serves
the wizard's page files, signs users in with Onshape, passes parts and plate configurations
to the slice service, keeps sliced files and configurations, writes the log, and from
phase 5 runs the relay. It is a component of its own, in `front/`. The **wizard** is the code
in the browser, in `wizard/` ([the wizard's guide](../wizard/README.md)); a **page** is the
wizard as loaded in one browser tab or in Onshape's panel. **The Onshape integration**, in
`onshape/`, is the component that makes PenguinSlicer work inside Onshape: the Onshape app
and its panel, the exchange with Onshape's page that tells the wizard which document and
element it is in and what is selected, and the export of the selected parts and the
document's units to the wizard as a part set. Signing in is the front server's, not the
Onshape integration's. A **stand-in** is a fake of something outside the front server that a
test controls. The phases are those of [the plan](../docs/plans/penguin-slicer-plan.md):
phase 2, one machine; phase 3, hosted on Railway; phase 4, inside Onshape; phase 5, the
printer.

## Contents

- [Where the front server sits](#where-the-front-server-sits)
- [Rules for every request](#rules-for-every-request)
- [Serving the wizard's pages](#serving-the-wizards-pages)
- [Signing in](#signing-in)
- [The cookie](#the-cookie)
- [Signing out](#signing-out)
- [Groups and the current group](#groups-and-the-current-group)
- [Calls to Onshape](#calls-to-onshape)
- [Inside Onshape's panel (phase 4)](#inside-onshapes-panel-phase-4)
- [Requests from other sites](#requests-from-other-sites)
- [The development identity](#the-development-identity)
- [The user key](#the-user-key)
- [The slice service's requests](#the-slice-services-requests)
- [Parts](#parts)
- [Submitting a plate configuration](#submitting-a-plate-configuration)
- [Following slice jobs and storing sliced files](#following-slice-jobs-and-storing-sliced-files)
- [Asking about a slice job](#asking-about-a-slice-job)
- [Progress streams](#progress-streams)
- [The sliced file's details and the sliced file](#the-sliced-files-details-and-the-sliced-file)
- [Two hours, the sweep, and the backstop](#two-hours-the-sweep-and-the-backstop)
- [The configuration](#the-configuration)
- [The configuration's history](#the-configurations-history)
- [The table of settings](#the-table-of-settings)
- [The bucket interface](#the-bucket-interface)
- [The log](#the-log)
- [The page's reports about itself](#the-pages-reports-about-itself)
- [The version, and old and new versions together](#the-version-and-old-and-new-versions-together)
- [Starting, and what a restart does](#starting-and-what-a-restart-does)
- [Stopping](#stopping)
- [Two front servers at once](#two-front-servers-at-once)
- [Threads](#threads)
- [Running the relay, from phase 5](#running-the-relay-from-phase-5)
- [Secrets and settings](#secrets-and-settings)
- [Running hosted](#running-hosted)
- [Running phase 2 on one machine](#running-phase-2-on-one-machine)
- [Limits](#limits)
- [Security](#security)
- [Error reports](#error-reports)
- [The fast suite](#the-fast-suite)
- [What is undecided or unmeasured, and where it bears](#what-is-undecided-or-unmeasured-and-where-it-bears)
- [By phase](#by-phase)

## Where the front server sits

Guide: [What it is for](README.md#what-it-is-for).

One address, `https://penguinslicer.popcornpenguins.com/`, serves the wizard's pages, the
address a connector is given for the relay, and the redirect address of the Onshape app. The
browser and the connectors talk only to the front server. The front server calls the slice
service over Railway's private network (on one machine, over the loopback address), so the
slice service cannot be reached from the internet and the browser never makes a request to
another site ([the architecture](../docs/architecture.md#the-shape)).

The slice service runs in a container of its own, the **slice container**, which holds no
secret and no credential and accepts requests only from the front server. So the front
server passes every part and plate configuration through, fetches every sliced file, and
fetches the slice service's log lines ([The slice service's requests](#the-slice-services-requests)).

Cloudflare's proxy sits in front of the address and runs none of PenguinSlicer's logic.
Every answer except the wizard's page files carries `Cache-Control: no-store`
([the contract](../contracts/wizard-front-server.md#not-kept-by-any-proxy-or-browser)), so no
proxy or browser ever keeps one user's sliced file or configuration.

**What it holds.** No database, no table of sessions, no accounts. What must outlast a
restart is in one of two places the front server does not itself contain:

- **The browser:** who is signed in is in [the cookie](#the-cookie); the user's parts,
  layout and chosen settings are in the browser's storage, which is the wizard's.
- **Two object stores at Cloudflare R2:** the **state bucket** (each group's configuration;
  the sliced files, each with its record; from phase 5 the relay's records) and the **log
  bucket** (the log as files). On one machine, in phase 2, a folder stands in for each,
  behind [the bucket interface](#the-bucket-interface).

The front server holds the only credential that writes to the buckets; beyond it only the
owner can, through Cloudflare's console.

**What it never holds:** a user's part (it passes through, no copy kept); a session; a
password or an account; a plate configuration that is waiting (it passes each one to the
slice service at once and keeps none back, even while the slice service is stopping); and
anything that is lost by restarting it, with three exceptions: the log lines gathered in
the last minute before a crash; from phase 5 the printers' latest status, which each connector
sends again within seconds; and from phase 5 the pairing codes connectors are offering, which
each connector offers again within six seconds.

**One process.** *Proposed:* the front server runs as one process with a fixed pool of 100
threads ([Threads](#threads)), because it follows each unfinished slice job once, and from
phase 5 the relay's memory (the printers' status, the pairing codes on offer, the held
syncs) belongs to one process.

**What it exchanges.**

| With | What passes | Contract |
|---|---|---|
| The wizard | Pages; parts and plate configurations going up; progress, the sliced file's details and the sliced file coming down; the group's configuration; the table of settings; the page's reports about itself; from phase 5, sends and the printer's status | [The wizard and the front server](../contracts/wizard-front-server.md); [error reports](../contracts/error-report.md); [progress reports](../contracts/progress-report.md) |
| The slice service | Parts and [plate configurations](../contracts/plate-configuration.md) in; progress, the [sliced file](../contracts/sliced-file.md) and its summary, the [table of settings](../contracts/settings-table.md), the catalog's entries, the offered list, a catalog filament's values, the check of profiles, the list of slice jobs and log lines out | [The slice service's HTTP interface](../contracts/slice-http-interface.md) |
| Onshape | Who a user is and their companies and classrooms; from phase 4, the parts a user selected, on behalf of the Onshape integration | Onshape's public interface |
| The state bucket | Configurations (format 1 kept, format 2 differences) and the configuration's history, sliced files and their records; from phase 5 the relay's records | [The configuration](../contracts/configuration.md) for the configuration |
| The relay, from phase 5 | Who is asking; a store for its records; the sliced file | [The interface the relay offers its caller](../delivery/README-details.md#the-interface-the-relay-offers-its-caller) |

**Open:** [the cost](README.md#the-cost); nothing to build depends on it.

### Tests

- Every answer other than a page file carries `Cache-Control: no-store`; the test
  enumerates the front server's requests from the application itself.
- No part's bytes are in the state bucket or the log bucket after the whole fast suite.
  Built as a watch on every test (`tests/conftest.py`, `_no_part_stored`): each part body
  the front server passes to the slice service is noted, and at the test's end every file
  under every bucket folder the test made, temporary files included, is searched for the
  part's first and last 64 bytes; `tests/test_project.py` shows the watch finding a part
  stored whole and one cut short.

## Rules for every request

Guide: [What it exchanges](README.md#what-it-exchanges-and-under-which-contract).
Contract: [Rules for every request](../contracts/wizard-front-server.md#rules-for-every-request).

The contract's rules hold for every request. What the front server must build for them:

- **The requests at a glance.** The front server offers exactly the requests of
  [the contract's table](../contracts/wizard-front-server.md#the-requests-at-a-glance) that
  its phase builds, and answers any other path or method `404` `front.no_such_request`. It
  offers no request to cancel a slice job and none to read a user's groups again.
- **Answers.** A successful `/api/` answer is a JSON object, except the sliced file and the
  progress streams. Every failure is an [error report](../contracts/error-report.md) as the
  whole body: the front server's own (`front.*`, [Error reports](#error-reports)), or the
  slice service's (`slice.*`) and, from phase 5, printer delivery's (`delivery.*`) passed
  unchanged with the status the component gave. A request that should carry JSON and does
  not is `400` `front.bad_request`. An exception inside the front server is answered `500`
  `front.unexpected`, and its trace goes to the log.
- **Times.** A time is RFC 3339 in UTC to the second; a length of time is whole seconds in
  a field ending `_s`; where the page must act at a moment the front server reckons, the
  answer gives the seconds from the answer to that moment (`expires_in_s`).
- **Ids.** A slice job's id is the slice service's, a delivery job's the relay's: opaque
  strings of 1 to 64 letters, digits, `-` and `_`. A group's id is Onshape's id for the
  company or classroom, or the user's own Onshape id for a group of one. The front server
  refuses an id of another form in a path as `404` before it asks anyone: a slice job's as
  `front.slice_unknown`, after the sign-in and the current group are checked, with the
  `refused` line of every unknown slice job ([Asking](#asking-about-a-slice-job)).
- **Every request is safe to repeat.** The page retries quietly for up to 300 seconds, so
  any request may arrive several times; each section below says how a repeat is
  recognised. The quiet retries are the page's; the front server's part is to answer the
  codes that the page retries quietly (`front.slice_unreachable`,
  `front.state_bucket_unreachable`, `front.onshape_unreachable`, `front.too_many_requests`,
  `front.unexpected`) exactly when they apply, with `Retry-After` on the `429`s.

The cookie, the current group, the wizard's mark and the version are in their own sections
below: [The cookie](#the-cookie), [Groups and the current group](#groups-and-the-current-group),
[Requests from other sites](#requests-from-other-sites) and
[The version](#the-version-and-old-and-new-versions-together).

**As built** (`penguin_front.app`, `penguin_front.errors`):

- A handler refuses by raising `FrontError(code, detail)`; the application answers its
  report with the code's status. Each code the front server produces is in
  `errors.FRONT_REPORTS` with its status, `retryable` and its two sentences, added in the
  commit that first produces it. So far: `front.bad_request`, `front.no_such_request`,
  `front.unexpected`, `front.not_signed_in`, `front.group_not_allowed`,
  `front.configuration_changed`, `front.configuration_invalid`,
  `front.configuration_file_invalid`, `front.configuration_save_unknown`,
  `front.slice_unreachable`,
  `front.state_bucket_unreachable`, `front.too_many_requests`, `front.slice_unknown`,
  `front.sliced_file_not_ready`, `front.sliced_file_expired`, `front.too_many_streams`,
  `front.delivery_unknown` (phase 5) and
  `front.sliced_file_too_large` (whose status is `None`: it is only ever the `error` of a
  `failed` report). A report whose sentence must say what in particular
  went wrong (`front.configuration_file_invalid`, naming the file) passes its own `message`;
  one that must say where passes `where` (`path`, and for a file `why` and `problem`); a
  refusal that needs
  a header beside its report passes `headers` (`Retry-After` on `front.too_many_requests`).
  Another component's report is passed by raising `PassedReport(status, body, report)`,
  answered with its bytes unchanged, with `headers` beside it when it has any (the relay's
  `Retry-After`). From phase 5 the sentence of `front.too_many_streams` names slices and
  prints, since a print's stream counts toward the four.
- **Not offered** includes an `OPTIONS` request to any path, a request target whose path
  does not start with a slash (`GET x`, or `GET http://host` with no path at all), a path
  with a doubled slash anywhere in it, its start included, a path holding an encoded slash
  `%2F` (in either case) anywhere, which the server would decode into a slash and serve
  `/t%2Fx` as `/t/x`, and a path that differs from an offered one only by a trailing slash, all `404`
  `front.no_such_request`, never a redirect, with no `Allow` header. The check reads the
  path of the request's target as sent (`REQUEST_URI`, without its query and, in the
  absolute form `http://host/path`, without its scheme and host), since waitress drops a
  path's leading slashes before the application sees it and would have `//x` served as
  `/x`; the report and the log line give that path, still percent-encoded. A doubled slash
  in the query alone is no reason to refuse. A `HEAD` is answered wherever a `GET` is, as
  HTTP requires. `tests/test_server.py` sends these request lines through waitress itself.
- **Not JSON** (`json_body()`): the body is read as JSON whatever its `Content-Type` says;
  an empty body, one cut short, one not in UTF-8, one using `NaN` or `Infinity`, one
  holding a number too large for a float (`1e999`, which would be read as an infinity), or
  one nested too deeply for Python's reader (whole or cut short) is `400`
  `front.bad_request`. A refusal of the web framework's own below 500 (a body too large, a
  header too long) is `front.bad_request` too, and one of 500 or more `front.unexpected`.
- **Unexpected:** the report's `detail` names an incident id and nothing of the failure;
  the log line carries the same `incident` and the whole `trace`.
- **One line for each error report answered**, event `error`: `code`, `status`, `method`,
  `path` (never the query string, which carries Onshape's code from phase 3), `detail`
  except on a `500`, `user_key` and `group` once the request has read the cookie and
  checked the current group, and `page_version` when `X-PenguinSlicer-Page` has the version's form
  (a header of any other form is not written).
- **The page files** are marked by `page_file(response, cache_control)`; every other answer,
  an error report from a page file's request included, gets `Cache-Control: no-store`.

### Tests

- The application's requests, enumerated from the application, are exactly the contract's
  for the phase built: the test reads the contract's table "The requests at a glance" from
  [the contract](../contracts/wizard-front-server.md#the-requests-at-a-glance) and holds the
  application to `BUILT` in `tests/test_rules.py`, the requests built so far, no more and no
  fewer. Each item that builds a request adds it to `BUILT`; stage 1 before other Onshape
  groups added its eleven rows (three of them new shapes of requests already offered:
  `shape=new`, the format 2 save and `format=2`).
- A path and a method the front server does not offer each answer `404`
  `front.no_such_request`.
- A request whose JSON body is not JSON answers `400` `front.bad_request`.
- A handler made to raise (by a stand-in) answers `500` `front.unexpected`, and the log
  holds the trace.
- Every failure answer of every request is an error report with all its required fields.

## Serving the wizard's pages

Guide: [Why it is the one thing the internet reaches](README.md#why-it-is-the-one-thing-the-internet-reaches).
Contract: [The page files and the version](../contracts/wizard-front-server.md#the-page-files-and-the-version).

The page files are built from `wizard/` and go out with the front server, so a deploy of
one is a deploy of both. What the wizard's build hands over, and how the front server finds
it, is fixed in [The wizard's built files](../contracts/wizard-front-server.md#the-wizards-built-files):
`make -C wizard build` writes `wizard/dist/index.html` and `wizard/dist/assets/`, every asset
already named with the hash of its contents and every reference to it already written; the
front server finds the folder by `PENGUIN_WIZARD_DIST` (default: `wizard/dist/` of its
checkout), reads `index.html` once at start, replaces the placeholder
`__PENGUINSLICER_VERSION__` with its version, and serves the assets as it finds them. Its
version is `PENGUIN_VERSION`, set by a release build, or, unset, the moment it started in UTC
followed by `-0000000`. A hosted release's image holds the built folder.

- **`GET /`.** The landing page (`landing.py`, built Fri 2026-12-25), for anyone, no sign-in read:
  `landing.html` beside the module, rendered from `docs/user/landing/` by `docs/user/render.py`; its
  style sheet and pictures are served by `docs.py` under `/docs/assets/`. Its policy names its one
  inline script by its SHA-256. It writes `landing_page` on the documentation's count of lines. With
  `in=onshape`, the address registered with the Onshape app, the answer is `panel.panel_page`'s.
- **`GET /app`.** Signed in: the wizard's page, with its version in
  `<meta name="penguinslicer-version">`, `Cache-Control: private, no-cache`. Not signed in,
  outside Onshape's panel: `302` to `/signin?return=<path and query>`; in phase 2 the trip
  signs in [the development identity](#the-development-identity) at once. Not signed in,
  inside the panel (`in=onshape`, phase 4): `200` with the **Connect page**, a plain page
  with the header's first line and one button, Connect, and none of the wizard's code. Any
  query string is kept through a sign-in.
- **`GET /assets/<file>`.** `200` with `Cache-Control: private, max-age=31536000,
  immutable`; `401` `front.not_signed_in` without a sign-in, so that no browser without a
  signed-in user receives the wizard's code; `404` `front.no_such_request` for a name this
  release does not have.
- **Every browser gets the same page.** Chrome is the supported browser and Edge is tested; what
  the others need is the page's own ([the wizard's details](../wizard/README-details.md#browsers)).
- **The content security policy.** Every page answer carries the contract's whole
  `Content-Security-Policy` ([The wizard's built files](../contracts/wizard-front-server.md#the-wizards-built-files)),
  whose `frame-ancestors` is `'self'` on one machine and, hosted, from phase 4
  `https://onshape.com https://*.onshape.com` (every `https` host under `onshape.com`).
- **Starting without the page files.** A folder without `index.html`, or an `index.html`
  without the placeholder, stops the start with a log line naming the folder.
- **`GET /favicon.ico` and `GET /robots.txt`** (built with the Sentry work, Wed 2026-12-16;
  in the contract's list of paths outside the sign-in rule). Every browser asks a site for
  the first by itself, and crawlers ask for the second; answered, neither is a `404`
  `front.no_such_request` `error` line with no identity (such requests and other probes were
  99 of the 103 error lines of the week the design measured). `GET /favicon.ico`
  answers `200` with the wizard's mark from the build's `assets/` (the first by name of
  the files named `favicon.<hash>.svg`, `pages._MARK`), `image/svg+xml` and `X-Content-Type-Options:
  nosniff`, or `404` `front.no_such_request` when the build holds none; `GET /robots.txt`
  answers `200` `text/plain` with `pages.ROBOTS`: every crawler may read all but `/api/`, `/app` and
  `/signin`, so search engines and AI agents find the landing page and the documentation (Fri
  2026-12-25); Cloudflare puts its own block first, for the whole domain. Neither
  needs a sign-in. Tests: `tests/test_pages.py` (additions), and the two rows of "The requests
  at a glance" held by `tests/test_rules.py`.

**As built** (`penguin_front.pages`): `load_pages(folder, version)` reads `index.html` (UTF-8)
and the bytes of every file directly in `assets/` once, at start, so a rebuild of the folder
while the front server runs changes nothing it serves; a file in a folder inside `assets/`
or one whose name starts with `.` is not served. A folder that cannot be served raises
`PagesUnusable`, a `SettingError` of `PENGUIN_WIZARD_DIST`, so the start writes
`start_refused` naming the setting and the folder and exits with status 2. `GET /app` without
a sign-in answers `302` to `/signin?return=` followed by the path and query as sent,
percent-encoded whole. An asset answers with its kind from a fixed table (`.js` and `.mjs`
`text/javascript`, `.css`, `.woff2`, `.woff`, `.svg`, `.png`, `.json`, `.wasm`, `.map`), and
otherwise the machine's, and `X-Content-Type-Options: nosniff`. The policy's
`frame-ancestors` is Onshape's hosts whenever `PENGUIN_BASE_URL` is `https`, and `'self'`
otherwise, the fake Onshape's origin after either when `PENGUIN_ONSHAPE_EXTRA_ORIGIN` is
given (one machine only) (`CSP_HOSTED`, `CSP_ONE_MACHINE`, `pages.policy`,
`panel_rules.frame_ancestors`), on the plain pages too. From phase 4 `GET /` with
`in=onshape` is `panel.panel_page`'s, and `load_pages` also reads the folder `open/`
([Inside Onshape's panel](#inside-onshapes-panel-phase-4)).

### Tests

Built: `tests/test_pages.py`; the Connect page
(phase 4) in `tests/test_panel_page.py`.

- `GET /` answers the landing page with no cookie, and every address it names is served
  (`tests/test_landing.py`).
- `GET /app` with no cookie answers `302` to `/signin` with `return`, and the answer holds no
  byte of the wizard's built files; `GET /assets/<file>` with no cookie answers `401`
  `front.not_signed_in`.
- With a cookie, `GET /app` answers the page with the version in its `meta` and
  `private, no-cache`; an asset answers with `immutable`; an unknown asset `404`.
- A Chrome, Edge, Safari and Firefox user agent, and none, receive the wizard.
- Every page answer carries the contract's whole content security policy, with
  `frame-ancestors` Onshape's hosts alone hosted and `'self'` on one machine.
- The page is served with the placeholder replaced by the version, from a built folder the
  test makes; a folder without the placeholder stops the start; with `PENGUIN_VERSION` unset
  the version is the fake clock's start moment followed by `-0000000`.
- `GET /?in=onshape` with no cookie answers the Connect page (phase 4).

## Signing in

Guide: [Signing in](README.md#signing-in),
[Onshape is the only sign-in](README.md#onshape-is-the-only-sign-in-and-there-are-no-accounts),
[Who may sign in](README.md#who-may-sign-in).
Contract: [Signing in and signing out](../contracts/wizard-front-server.md#signing-in-and-signing-out).

Every user signs in with Onshape's OAuth, the same way inside Onshape's panel and outside
it, through one registered Onshape app. No other sign-in is offered, so PenguinSlicer keeps
no accounts and no passwords. Signing in is open to anyone with an Onshape account: there
is no list of permitted users or groups. From phase 3 the Onshape app asks permission for
three things: to read who the user is, to read their companies and classrooms, and to read
their documents (unused until phase 4, asked from the start so nobody approves the app
twice). It never asks permission to write.

A sign-in is a **trip**: the browser goes to Onshape and comes back.

1. **`GET /signin?return=<path>`** sends the browser to Onshape's approval page with a
   random value of the front server's own making, which it also keeps in a short-lived
   cookie of its own for the callback to compare (*proposed*: OAuth's `state`, in a cookie
   named `penguinslicer_trip`, hosted `__Host-penguinslicer_trip`, lasting ten minutes,
   `SIGNIN_TRIP_S` 600). `return` must
   start with a single `/`; anything else is ignored and `/app` used; `/` becomes `/app`, its
   query kept, but for `in=onshape`. A signed-in browser makes
   the trip as well; each trip makes a fresh value and the last one wins. In phase 2,
   with the development identity on, it sets the development identity's cookie and goes
   straight to `return`.
2. **`GET /signin/callback`** checks that the returned value is the one sent out.
3. It exchanges the code for tokens and makes the only two calls of a sign-in: who the user
   is, and their companies and classrooms ([Calls to Onshape](#calls-to-onshape)).
4. It sets [the cookie](#the-cookie), writes the sign-in's log line (the user key, the
   user's name and their groups) and answers `302` to `return`. It reads no configuration:
   the page, once it opens, asks for the current group's.

A user who belongs to no company or classroom is a group of one: one group whose id is the
user's own Onshape id and whose name is the user's name. **Open:**
[what Onshape answers for an account with no company or classroom](README.md#what-onshape-answers-for-an-account-with-no-company-or-classroom);
build the group of one from an empty list, and add a test of the real answer once it is
seen in phase 3. **Open:**
[whether any Onshape account can approve the app before it is public](README.md#whether-any-onshape-account-can-approve-the-app-before-it-is-public);
nothing to build depends on it.

**The callback's answers** are the contract's: `302` with the cookie; in the small window
(`window=1`, phase 4) `200` with the small window's last page, signed in
([The small window](#the-small-window-phase-4)); otherwise the
**failed sign-in page**, a plain page served by the front server with the header's first
line, the error report's `message` and `remedy`, that the user's parts, layout and settings
are kept in this browser, and one button, Sign in with Onshape, a link to `/signin` with
the same `return`:

| Status | When | Error report |
|---|---|---|
| `401` | The user refused Onshape's request | `front.sign_in_refused` |
| `401` | The value is not the one sent out (including a callback used a second time, whose value is spent), or Onshape refused the code | `front.sign_in_failed` |
| `429` | Too many failed sign-ins in the last minute from the client's address or from every address; Onshape is not asked | `front.sign_in_limited`, with `Retry-After` |
| `503` | Onshape did not answer | `front.onshape_unreachable` |
| `429` | Onshape asked to wait ([Onshape asking to wait](#onshape-asking-to-wait)) | `onshape.asked_too_often`, with `Retry-After` |

**Failed sign-ins are limited** (built, phase 3; the security review's F4), so that a script
cannot make the front server send Onshape token exchanges without end (each carries the
app's client id and secret, and a slow Onshape holds one of the front server's threads for
up to ten seconds). A callback is counted, by the client's address as
`connector_routes.client_of` reckons it (an IPv6 address by its /64,
`ratelimit.address_key`) and for the whole service, in `RateLimit`s of the sliding minute
the front server's other limits use (`sign_in_failures`, `sign_in_failures_all`), and the
count is given back when the sign-in succeeds: what stays counted is the failures. A
callback that finds either count at its figure is answered the failed sign-in page with
`front.sign_in_limited` (`429`, `Retry-After` the seconds until a failure leaves the
window), its `error` line written, the trip's cookie removed, Onshape not asked and nothing
counted. *Proposed* figures, for the owner: `SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE` 10 and
`SIGN_IN_FAILURES_PER_MINUTE` 100. A person makes one trip, and a second after a mistake, so
neither is met but by a script; a school's many users behind one address meet the first only
if ten of their sign-ins fail within one minute. The counts are in memory, forgotten at a
restart. Tests: `tests/test_signing_in_limits.py`.

In the small window every failed ending is the small window's last page, failed, with the
same status ([The small window](#the-small-window-phase-4)).

**What starts a trip** is the page's: a request answered `front.not_signed_in` tells an
open page to make the trip at a quiet moment and return to the same step; a page that comes
back still not signed in does not leave again by itself
([the wizard's guide](../wizard/README.md#signing-in)). The front server's part is to answer
`401` `front.not_signed_in` to every `/api/` and `/assets/` request without a readable
cookie in date, and `302` to `/signin` for `GET /app`. Nothing offers a user a way to sign in
again by hand.

**As built** (`penguin_front.signing_in`, `penguin_front.onshape`,
`penguin_front.plain_pages`; phase 3, against the stand-in for Onshape only). `/signin`
makes a random value of 32 bytes (`STATE_BYTES`, 43 base64url characters) and seals it, with
the checked `return` and the trip's start in whole seconds, under the cookie key into the
trip's cookie, `Max-Age` of `SIGNIN_TRIP_S` (600), with the cookie's own attributes otherwise
(`identity.cookie_attributes`, the one place they are decided): on one machine
`penguinslicer_trip` (`TRIP_COOKIE`) at `Path=/signin`; hosted `__Host-penguinslicer_trip` at
`Path=/` (`signing_in._trip_cookie`), since the prefix requires `Path=/`, for the reason
[The cookie](#the-cookie) gives: no other site of the zone can plant a trip begun in its own
browser and so end a user's callback in another sign-in. Hosted, a trip's cookie under the
name without the prefix is not read, and the callback is a failed sign-in. It answers `302` to Onshape's approval page,
`https://cad.onshape.com/oauth/authorize` (`onshape.AUTHORIZE_URL`, the host SEEN working in
PenguinCAM's integration; the setting `PENGUIN_ONSHAPE_AUTHORIZE_URL` switches it to the host
Onshape's OAuth guide documents, `https://oauth.onshape.com/oauth/authorize`
(`onshape.DOCUMENTED_AUTHORIZE_URL`), never seen working with this client) with
`response_type=code`, `client_id`, `redirect_uri`
(`PENGUIN_BASE_URL` followed by `/signin/callback`, the address registered with the Onshape
app), `scope=OAuth2ReadPII OAuth2Read` (`onshape.SCOPES`: who the user is with their
companies and classrooms, and their documents; nothing to write) and `state`, and writes
`sign_in_trip` (`return_path`). The callback opens the trip's cookie with either cookie key and
compares the value in constant time; a cookie it cannot read (none, another browser's, one
removed by an earlier callback) or a trip of 600 s or more is `front.sign_in_failed`. Then, in
order: Onshape's `error=access_denied` is `front.sign_in_refused` and any other `error`, or no
`code`, `front.sign_in_failed`; the code is exchanged at
`https://cad.onshape.com/oauth/token` (`onshape.TOKEN_URL`; `PENGUIN_ONSHAPE_TOKEN_URL`
switches it to the documented `https://oauth.onshape.com/oauth/token`,
`onshape.DOCUMENTED_TOKEN_URL`) by a `POST` of `grant_type=authorization_code`, `code` and
`redirect_uri`, the client authenticating with HTTP Basic, the pairing of host and credentials
SEEN working in PenguinCAM's integration (Basic at the documented host is BELIEVED only), which writes
`onshape_token` (`status`, `ms`; the exchange is not a call of the allowance); then the two
calls, `GET /users/sessioninfo` and `GET /companies?activeOnly=true&includeAll=false` under
`https://cad.onshape.com/api/v13` (`onshape.API_URL`, `PENGUIN_ONSHAPE_API_URL`), with the
access token as a bearer. The user is the session's `id`, named by its `name` (by the id when
it has none); the groups are the listing's `items` in its order, an item without a text `id`,
or repeating one, left out, and one without a name named by its id; no group at all, or a
listing with no `items` list, is the group of one. Onshape not answering within
`ONSHAPE_TIMEOUT_S` (10 s, *proposed*), or answering `429` or `5xx`, is
`front.onshape_unreachable`; any other answer outside `2xx`, an exchange with no access token,
an answer that is not JSON, or a session with no `id`, is `front.sign_in_failed`. The tokens
kept in the cookie are `{"access", "refresh", "expires_at"}`, `expires_at` the sign-in's moment
plus Onshape's `expires_in` (3600 when it gives none). The sign-in's line `sign_in` holds
`user_key`, `user_name`, `groups`, `dev_identity` false, `onshape_calls` (2), `cookie_bytes`
and `groups_kept`. Every answer of the callback removes the trip's cookie, which is what spends
a value. A failure answers the failed sign-in page with its status and writes the `error` line
every report writes (`path` without the query, which holds Onshape's code). The plain pages
hold the header's first line, "PenguinSlicer", as a heading, their sentences and at most one
link; no inline script and no style, since the content security policy allows neither
inline; they are unstyled, not yet in the wizard's look (the small window's last page and
the Connect page take the Onshape integration's `/open/open.css`). With the development
identity on, `/signin` signs it in as before (in the small window, its last page at once)
and `/signin/callback` answers `404` `front.no_such_request`. The callback's two endings are
one function each (`_signed_in`, `_failed`), and with `window=1` each answers the small
window's last page.

### Which requests need a signed-in user

Every request needs one except `/`, `/signin`, `/signin/callback`, `/api/signout`,
`/signed-out`, `/guides/<guide>`, `/docs`, `/docs/`, `/docs/<page>` and
`/docs/assets/<file>` ([The documentation site](#the-documentation-site)), which each say what they
do without one; from phase 4, `/open/<file>`, the small scripts, and `POST
/api/onshape/lines`, which keeps a reduced set of the page's lines without one and never
answers `401` ([Inside Onshape's panel](#inside-onshapes-panel-phase-4)); and, from
phase 5, the connector's own
requests to the relay, which carry the relay's token instead, the offer of a pairing
code by a connector not yet paired, which carries neither
([printer delivery's details](../delivery/README-details.md#pairing)), and the printer
connector's file and its code, `/connector.py` and `/connector/<wheel>`, which anyone may
download ([The printer connector's file and its code](#the-printer-connectors-file-and-its-code)),
with the addresses of the printer connector as one executable
([The connector version and its download addresses](#the-connector-version-and-its-download-addresses)).

### Tests

Built: `tests/test_signing_in.py` and `tests/test_onshape.py` (phase 3), except those marked
phase 4.

On the stand-in for Onshape, with a fake clock:

- Every request but the exceptions, enumerated from the application, refuses a request
  with no cookie: `/api/` and `/assets/` with `401` `front.not_signed_in`.
- `/signin` answers `302` to the stand-in's approval page with a fresh `state`, and sets
  the trip's cookie; a `return` of `//other.example/`, `https://other.example/` or `x`
  comes back as `/`.
- The callback with a `state` other than the one sent out answers `401` with the failed
  sign-in page and `front.sign_in_failed`, and writes a refusal line; a callback repeated
  after success does the same.
- The stand-in refusing the code gives `front.sign_in_failed`; the user's refusal,
  `front.sign_in_refused`; the stand-in not answering, `503` `front.onshape_unreachable`;
  each page holds the report's sentences and a Sign in with Onshape link carrying the same
  `return`.
- A sign-in makes exactly two calls, sets the cookie, writes the sign-in line with the user
  key, name and groups, reads nothing from the state bucket, and answers `302` to `return`.
- A user the stand-in reports with no company or classroom gets one group, their own id
  and name.
- A trip past `SIGNIN_TRIP_S` on the fake clock is refused `front.sign_in_failed`.
- The authorization request names the three permissions and no permission to write
  (phase 3).
- In the small window, success and failure each answer the small window's last page
  (phase 4, built: `tests/test_signin_window.py`).

## The cookie

Guide: [The cookie, and why there are no sessions](README.md#the-cookie-and-why-there-are-no-sessions),
[The cookie inside Onshape's panel](README.md#the-cookie-inside-onshapes-panel).
Contract: [Signed in](../contracts/wizard-front-server.md#signed-in).

A sign-in sets one cookie, **the cookie**, `HttpOnly`, `Path=/`, with no `Domain`. Hosted it
is named `__Host-penguinslicer` and is `Secure; SameSite=None`, the kind a browser sends to a
page embedded in another site, so that the same cookie serves Onshape's panel from phase 4;
on one machine over plain HTTP it is named `penguinslicer` and is `SameSite=Lax` without
`Secure`. **Why the prefix** (the hosting design's "Cloudflare", from its review's S4): the
hosted address shares the zone `popcornpenguins.com` with the Railway project's other sites,
and any of them can set a cookie for the whole zone; a browser accepts a cookie whose name
begins `__Host-` only from the address itself, `Secure`, `Path=/` and without `Domain`, so no
other site can set this one and put a user into another sign-in. The trip's own cookie takes
the prefix too ([Signing in](#signing-in)). There is one hosted environment, at
`https://penguinslicer.popcornpenguins.com`. Phase 4's embedded cookie needs nothing more: `SameSite=None` already demands `Secure`, which
the prefix demands too, and neither rule touches `SameSite`; whether Chrome sends an embedded
page's cookie at all is the open question below, the same with the prefix as without. It holds the user's Onshape id and name, each
of their groups by id and name in a fixed order, the two tokens Onshape issued (the access
token, which authorises calls for an hour, and the refresh token, which renews it), the
time of its last use, when its groups were last read (`groups_read_at`, absent from a cookie
of before) and a format number. Only me is never in it ([Groups and the current
group](#groups-and-the-current-group)). It is encrypted and authenticated with the
**cookie key**, a secret only the front server has, so the browser can neither read it nor
change it (*proposed*: AES-GCM or Fernet over the JSON of its fields).

**No session on the server.** The cookie is the whole of the sign-in. Nothing about it is
kept in memory or in a bucket, and the cookie key is a setting the front server is given at
start. So a restart or a deploy signs nobody out, two front servers of different versions
agree at once about who a user is, and a cookie set by the previous front server is read by
the new one.

**Thirty days from its last use.** A sign-in lasts thirty days (`COOKIE_LIFETIME_S`,
2,592,000 s; *proposed* name) from its last use, and each use extends it: an answer to a
signed-in request carries a new `Set-Cookie` moving the thirty days on. How often is the
builder's (*proposed*: when more than a day, `COOKIE_EXTEND_AFTER_S` 86,400, has passed
since the cookie's last-use time, so that most answers carry no `Set-Cookie`). A cookie
past its thirty days, one neither cookie key reads, or one that is missing is treated as no
sign-in. A user who opens PenguinSlicer at least once in thirty days is never asked to sign
in again in that browser. Two answers extending the same cookie at once carry the same
tokens, so either may win.

**Onshape's tokens.** The access token is renewed with the refresh token only when a call
to Onshape needs one, and the renewed tokens are written back into the cookie; two
requests renewing at once are kept from spoiling it as
[Renewing Onshape's tokens](#renewing-onshapes-tokens-phase-4) says (built, phase 4). An
answer that only moves the thirty days on writes the newest pair the front server holds for
the user. **Open:**
[whether renewing a token counts as a call](README.md#whether-renewing-a-token-counts-as-a-call):
every renewal writes its own lines (`onshape_renewal`, `onshape_token` with `grant`
`refresh_token`), so it is known from the log either way.

**Size: the groups capped by it** (the owner's feedback on the phase 2 review, item 24). A
browser drops a cookie over about 4 kB without a word, and that user could never sign in. So
the cookie keeps the user's groups in the order Onshape gives them for as long as it stays
under 3,800 bytes (`COOKIE_SIZE_LINE_BYTES`, counted as the browser counts it, `name=value`),
and drops the rest; the first group is always kept, even when it alone takes the cookie past
3,800 bytes, so that a sign-in never ends with no group. When any group is dropped the front
server writes one line, `groups_dropped`, naming how many. A dropped group is a group the
cookie does not list: `/api/me` never offers it, and a request naming it is refused
`front.group_not_allowed` ([Groups and the current group](#groups-and-the-current-group)).
Which groups are dropped follows Onshape's order, not the user's choice, and only the log
says that any were. **Open:** how long Onshape's tokens are, learned with a real account in
phase 3 ([whether the cookie fits](README.md#whether-the-cookie-fits)).

### Two cookie keys, and replacing one

Guide: [Secrets](README.md#secrets). From phase 3 the front server holds two cookie keys,
the current one and the previous one for reading only (*proposed* settings:
`PENGUIN_COOKIE_KEY`, `PENGUIN_COOKIE_KEY_PREVIOUS`). A cookie it can read only with the
previous key is rewritten with the current one, and each such use writes a log line. A
planned replacement makes the current key the previous one and a new key current, which is
a change of settings and so a restart; the previous key is removed one week after the
replacement (`PREVIOUS_COOKIE_KEY_KEPT`, 7 days; *proposed*; the removal is the owner's
change of settings). A user who does not open PenguinSlicer in that week signs in again, for
two calls to Onshape. A leaked key is replaced and not kept as the previous key, and every
user signs in again. The steps are written in the repository as a procedure
([the architecture](../docs/architecture.md#security)), below.

**As built** (phase 3, `CookieKey(secret, previous)`): a cookie is sealed with the current key
alone and opened with the current key, then the previous one
(`CookieKey.open_noting_key`). A cookie only the previous key reads is moved on at once,
whatever its last use: its answer carries it sealed with the current key, and the use writes
`cookie_previous_key` (`user_key`, `path`). The trip's cookie is opened the same way, so a
trip begun before the restart that replaces the key ends well. `PENGUIN_COOKIE_KEY_PREVIOUS`
set without `PENGUIN_COOKIE_KEY` stops the start; neither key is in the settings' printed form.

**Replacing the cookie key** (the procedure; the clicks and commands at Railway are in
[the hosting guide](../docs/guides/hosting.md#the-cookie-key), which this follows):

1. Make a new key of 64 hexadecimal digits, the form the setup command makes:
   `python3 -c "import secrets; print(secrets.token_hex(32))"`.
2. In the front service's variables at Railway, set `PENGUIN_COOKIE_KEY_PREVIOUS` to the value
   `PENGUIN_COOKIE_KEY` holds now, and `PENGUIN_COOKIE_KEY` to the new key, in one change,
   then deploy the front service, so that one new front server takes both. Nobody is signed
   out: each cookie is renewed under the new key at its user's next request, which the log
   shows as `cookie_previous_key`.
3. One week later, remove `PENGUIN_COOKIE_KEY_PREVIOUS`. A user who did not open PenguinSlicer
   in that week signs in again, for two calls to Onshape.
4. In an emergency (the key leaked), set only the new `PENGUIN_COOKIE_KEY` and no previous
   key: every user signs in again.

**Replacing the Onshape app's secret** (the procedure): in Onshape's developer portal, on the
app's Keys and secret tab, make a new secret; at once store it in the Keychain as
`PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, run the setup command from a new shell (it sets the
front service's `PENGUIN_ONSHAPE_CLIENT_SECRET` from it) and deploy the front service, as
[the hosting guide](../docs/guides/hosting.md#the-onshape-apps-secret) says. No cookie
depends on the secret, so
nobody is signed out. Whether a sign-in fails between Onshape making the new secret and the
front server having it is not known
([Replacing the Onshape app's secret](README.md#replacing-the-onshape-apps-secret)): do it at a
quiet hour, and note in the log reader whether any `onshape_token` line of status `401` falls
in that minute.

**Open (phase 4):** [what Chrome allows an embedded page](README.md#what-chrome-allows-an-embedded-page),
whether Chrome always sends this cookie to the page embedded in Onshape. Build the cookie
as above; phase 4 tries it in real Chrome first.

**As built** (`penguin_front.cookie`, `penguin_front.identity`): the fields are one JSON
object (`format` 1, `user` `id` and `name`, `groups` each `id` and `name`, `tokens`, null
for the development identity, and `used_at` in whole seconds), sealed with AES-256-GCM
under a key derived from `PENGUIN_COOKIE_KEY` by HKDF-SHA256, a fresh 12-byte nonce each
time, written as unpadded base64url. `CookieKey.open` gives None for text over 8,192
characters or of the wrong form, a changed byte, another key, a format other than 1 to
`COOKIE_FORMAT`, a shape it does not read, or `used_at` thirty days or more ago. The thirty
days (`COOKIE_LIFETIME_S`) move on when more than `COOKIE_EXTEND_AFTER_S` (86,400 s) has
passed since `used_at`, on every answer to a request that read the cookie, an error
included; a request that reads no cookie (a path not offered) carries none. The cookie goes
out with `Max-Age` of the thirty days; named `__Host-penguinslicer` with
`Secure; SameSite=None` whenever `PENGUIN_BASE_URL` is `https` (`identity.session_cookie_name`,
`cookie.cookie_name`, `cookie.HOSTED_PREFIX`), and is then read under that name alone;
`penguinslicer` with `SameSite=Lax` otherwise. Its size is counted under the name it is set
with, so hosted it is seven bytes longer for the same groups. Every cookie set (`identity.set_cookie_for`, at
sign-in and when the thirty days move on) is sealed by `CookieKey.seal_fitted`: the most
groups, in their order and at least one, whose sealed cookie is under
`COOKIE_SIZE_LINE_BYTES` (3,800); a sealed cookie's length depends on its fields alone, never
on its nonce, so the number kept is found by halving. A drop writes `groups_dropped` with
`user_key`, `kept`, `dropped` and `bytes` (the cookie's size); a cookie still at or over
3,800 bytes, which only a first group that alone passes the line makes, writes
`cookie_large` with `bytes`, `user_key` and `groups` (the count kept). A cookie moved on
holds the groups already kept, so it drops none again. Measured: the development identity's
cookie is far under the line; a user in sixty groups of 80-character names, with two
40-character tokens, keeps the first 20, a cookie of 3,746 bytes.

### Tests

Built: `tests/test_identity.py`, the previous cookie key among them (phase 3).

On a fake clock:

- A cookie made with the current key is read; one changed by a single byte, or made with
  an unknown key, is treated as no sign-in.
- A cookie used twenty-nine days after its last use is read, and its answer moves the
  thirty days on; one unused for thirty days is treated as no sign-in; a cookie used every
  twenty days for a year is still read.
- An answer within a day of the last extension carries no `Set-Cookie`.
- The cookie hosted is named `__Host-penguinslicer` and carries `HttpOnly`, `Secure`,
  `SameSite=None`, `Path=/` and no `Domain`, is read and moved on under that name alone, and
  the same value under `penguinslicer` is no sign-in; on one machine it is `penguinslicer`
  with `HttpOnly`, `SameSite=Lax`, no `Secure`. Hosted, the trip's cookie is
  `__Host-penguinslicer_trip` at `Path=/`, a trip's cookie planted without the prefix ends
  no callback, and signing out removes the prefixed cookie (`tests/test_identity.py`,
  `tests/test_signing_in.py`).
- A cookie made with the previous key is accepted, rewritten with the current key, and the
  use is logged (phase 3).
- The cookie of a user with sixty groups of 80-character names keeps the first that fit,
  under 3,800 bytes, writes `groups_dropped` and no `cookie_large`, and the test reports
  how many it kept and its size; a first group that alone passes the line is kept, with
  `cookie_large`. The line is held exactly: lists of groups tuned to seal to a cookie of
  3,798 bytes (the largest under the line a seal can make: an unpadded base64 text is never
  one character over a multiple of four, so 3,799 cannot be made), 3,800, 3,802, 3,900 and
  3,998 bytes, a full list kept whole only at 3,798, and a first part of a longer list that
  seals to each of 3,798, 3,800 and 3,802 bytes kept only at 3,798, one group fewer
  otherwise. The sign-ins of users in many long-named groups with tokens of 40 to 1,200
  characters are in `tests/test_groups.py` ([Groups and the current group](#groups-and-the-current-group)).
- A restart of the front server with the same keys reads every cookie set before it.
- A cookie of the previous format is read by the new front server.

## Signing out

Guide: [Signing out](README.md#signing-out). Contract:
[`POST /api/signout`](../contracts/wizard-front-server.md#post-apisignout--sign-out),
[`GET /signed-out`](../contracts/wizard-front-server.md#get-signed-out--the-page-after-signing-out).
Phase 3.

Outside Onshape the page has a Sign out link; inside the panel there is none.
`POST /api/signout` answers `200` `{}` with a `Set-Cookie` that removes the cookie; it costs
no call to Onshape and needs no sign-in, so a second sign-out answers the same. It carries
the wizard's mark. `GET /signed-out` is a plain page with the header's first line, "You are
signed out of PenguinSlicer.", and one button, Sign in with Onshape, a link to `/signin`;
nothing on it leaves for Onshape by itself, it needs no sign-in and holds none of the
wizard's code. Signing out of PenguinSlicer does not sign the user out of Onshape (accepted:
on a shared computer the next person is one click from the previous user's sign-in).

**As built** (`penguin_front.signing_in`): the answer removes the cookie with the cookie's own
attributes (so hosted `Secure; SameSite=None`) and writes `sign_out` (`user_key`, null without a
readable cookie). Hosted, like every changing request, it needs the wizard's mark and the
front server's origin ([Requests from other sites](#requests-from-other-sites)).

### Tests

Built: `tests/test_signing_in.py` (phase 3).

- Sign-out removes the cookie, makes no call to the stand-in, and answers the same with no
  cookie.
- `/signed-out` holds the sentence and the link, and no wizard code.

## Groups and the current group

Guide: [Groups and the current group](README.md#groups-and-the-current-group).
Contract: [The current group](../contracts/wizard-front-server.md#the-current-group),
[`GET /api/me`](../contracts/wizard-front-server.md#get-apime),
[Inside Onshape's panel](../contracts/wizard-front-server.md#inside-onshapes-panel),
[Choosing a printer](../contracts/wizard-front-server.md#choosing-a-printer).

A **group** is the users who share one configuration and its printers: one Onshape company or
classroom, or a user alone who belongs to none. Every user of a group may do everything in
it; there are no roles.

**Only me** is the configuration every user has of their own, in groups or not: its id is the
user's own id, its name `cookie.ONLY_ME`. It is worked out from the cookie's user and never
stored. A user's **configurations** (`Identity.configurations`) are Only me first, then the
cookie's groups but the group of one of a user in none, which has the same id and is Only me.
On the wire and in every record a configuration's id is still called `group`. Each request acts for one
group, the **current group**, which the page names: that of the printer the user chose, or the
one shown in the configuration area, in a tab and in Onshape's panel alike.

**The check.** A request that acts for a group carries the current group in the header
`X-PenguinSlicer-Group`, a group's `id` as `/api/me` gives it; a `GET` may carry it instead
in the query parameter `group`, and when both are present they must be equal. The front
server accepts it only when it is one of the user's configurations. A request that acts
for a group and names none, names one that is not the user's, or names two that differ is
answered `403` `front.group_not_allowed` and the refusal is logged. The requests that act
for a group: `GET` and `PUT /api/configuration`; `POST /api/configuration/file-preview`;
`POST /api/profiles/check`; `GET /api/configuration/history`, `/history/<entry>` and
`/history/<entry>/file`; `GET /api/filament-values`; `POST /api/parts`; `POST /api/slices`;
`GET /api/slices/<slice>`, its `/events`, `/summary` and `/file`; and from phase 5 every
`/api/printer` request, `GET /api/printers` and every request under `/api/printer/` among
them. The page's reports carry the group when the page has one and are
never refused for it. `/api/me`, `/api/configurations`, `/api/settings-table`, `POST /api/catalog/entries`,
`GET /api/catalog/offered`, the page files and the sign-in requests act for no group, and an
Onshape group header sent with one of them is ignored, neither checked nor refused
(`tests/test_catalog_routes.py::test_an_onshape_group_sent_with_the_entries_is_ignored`).

**`GET /api/me`** answers from the cookie, calling Onshape only when the groups are due to be
read again (below): `user` (`id`, the user
key, and `name`), `configurations` (each `id` and `name`, Only me first), `last_printer`
([The printer a user last sent to](#the-printer-a-user-last-sent-to)) and `groups` (at least one, each `id` and `name`, in a fixed order; "the
first of the user's groups" is the first of this list). In phase 2 it answers the
development identity's made-up user and group. *Proposed:* the order is Onshape's order at
sign-in, with a group of one last. The list is the groups the cookie carries: those of a
user in more groups than fit under the cookie's 3,800 bytes are cut to the first that fit
([The cookie](#the-cookie), "Size: the groups capped by it"); a dropped group is never
offered, and naming it is refused as naming any group the cookie does not list.

**When the groups are read again** (built, `penguin_front.groups_again`). The groups in the
cookie are read from Onshape at every sign-in, and again at a `GET /api/me`, in a tab and in
Onshape's panel alike, once `GROUPS_READ_AGAIN_AFTER_S` (2,592,000, 30 days) have passed since
`groups_read_at`; a cookie without one is due at once. The reading is one call (step `groups`,
its answer kept in `onshape_answer`) with the tokens in the cookie, renewed first when they
are expiring. The fresh list and the time are written into the cookie in the same answer,
which is `/api/me`'s from the groups the cookie now lists.

- **No failure of the reading fails the request.** No answer, `429`, 500 or above, any refusal
  of Onshape's, and a renewal refused or unanswered each answer `/api/me` `200` as the cookie
  has it, `groups_read_at` unchanged, so that a later `GET /api/me` asks again. Tokens renewed
  for the reading are in the answer's cookie all the same.
- **At most `GROUPS_READS_PER_HOUR` (4) readings of a user's groups in any hour;** past it
  `/api/me` answers as the cookie has it, with no call.
- **Each reading writes `groups_read_again`**: `user_key`, `calls`, and `groups` (how many
  Onshape gave) and `kept` (in the cookie), or `failed` (`front.onshape_unreachable`,
  `front.sign_in_renewing`, `front.not_signed_in`, `refused` or `too_often`) with `status` when
  Onshape answered.
- **Nothing is read with the development identity,** which has no tokens. The deploy walk's
  identity holds made-up tokens, so its cookie is made with `groups_read_at` at that moment
  (`walk_identity.py`).
- `X-PenguinSlicer-Onshape-Company`, which a page of before sends, is ignored. Every other
  request is accepted or refused from the cookie.

The setting `PENGUIN_GROUPS_REREAD` is still checked at the start and read by nothing.

**A different person at the same browser** (phase 4, built). On an `/api/` request other
than `POST /api/onshape/lines`, an `X-PenguinSlicer-Onshape-User` of 24 hexadecimal
characters that is not, letter case set aside, the user the cookie names is answered `401`
`front.not_signed_in`, as one that is not signed in, and writes `panel_user_mismatch`
(`user_key`, the two ids' shapes `panel_user` and `user`, `method`, `path`, `page_id`); a
value of any other form is ignored (`identity.signed_in`). The page makes the trip by
Connect, and the wizard clears the previous user's stored work.

**Open (phase 4):** [what Onshape tells a panel](README.md#what-onshape-tells-a-panel):
whether it gives the user and the company, believed; `panel_page` shows it at the first
load.

**As built** (`penguin_front.identity`): `signed_in()` gives the cookie's `Identity` or
raises `front.not_signed_in`; `current_group(identity)` reads the header, and on a `GET` or
`HEAD` the query's `group` (a changing request naming its group in the query alone names
none), compares the id exactly with the cookie's, and on a refusal writes `refused`
(`reason` `group_not_allowed`, `why`, `user_key`, `method`, `path` as sent, still
percent-encoded like the `error` line's, and the `header` and the first `query` named, each
cut to 200 characters) before the `error` line. A query naming `group` twice is accepted
when both are the same id and refused when they differ. Each request that acts
for a group is marked `@acts_for_group`, which is how the tests find them. `/api/me` keeps
the cookie's order of groups; with the development identity that is its one group.

### The printer a user last sent to

`penguin_front.last_printer`. One record for each user in the state bucket,
`last-printer/<user id>.json`, of the kind `last_printer`: `format` (1), `printer` (the
printer's id) and `at`. It is written after the relay accepted a send that named its printer,
and never for a refused one; a page of before the several printers names none, so its send
changes nothing. `GET /api/me` gives it as `last_printer`, or `null`. Neither side fails its
request: a write the state bucket refuses is the line `last_printer_unwritten` and the send
still answers `202`; a read that fails is `last_printer_unread` and `null`, and a record of
another form is `null`. The id is given as it was kept: the printer may since have been
removed, which the page sees from the list of printers. Tests: `tests/test_last_printer.py`.

### Tests

Built: `tests/test_groups.py`, except those marked phase 4.

- On every request that acts for a group, enumerated from the application, a request naming
  a group the cookie lists is accepted; one naming another group, one naming none, one
  whose header and query differ (on a `GET`; a changing request reads the header alone) and
  one whose query names two groups are each refused `403` `front.group_not_allowed` with a
  refusal line.
- A `GET` with the group in the query alone is accepted.
- `/api/me` answers the contract's example: the cookie's user and groups in order, the
  configurations with Only me first, and the printer last sent to; a user in no group has one
  configuration, Only me, with the id of the group of one they had; another user's Only me is
  refused.
- A user in many groups (built, item 24): users of 30 to 200 groups of 20- to 80-character
  names, with tokens of 40 to 1,200 characters, sign in with the first groups in Onshape's
  order, as many as keep the cookie under 3,800 bytes and not one more, and one line
  `groups_dropped`; such a user uses a kept group and is refused a dropped one
  `front.group_not_allowed`; a user in three groups with long tokens keeps all three and
  writes no line; a cookie moved on keeps the same groups and drops none again.
- The groups read again (`tests/test_groups_read_again.py`, on the fake clock): not a second
  before 30 days and once at 30, in a tab and in the panel; a cookie of before read again once;
  each failure of the reading answering `200` with the cookie's groups; renewed tokens kept
  after a failed reading; 4 readings in an hour; the company header ignored; nothing read by
  another request or with the development identity.
- In the panel, an `X-PenguinSlicer-Onshape-User` other than the cookie's user answers `401`
  `front.not_signed_in` (phase 4, built: `tests/test_panel_user.py`).

## Calls to Onshape

Guide: [Onshape's yearly allowance of calls](README.md#onshapes-yearly-allowance-of-calls),
[Sign-ins and the allowance](README.md#sign-ins-and-the-allowance).

Until an Onshape app is public in Onshape's App Store, every call it makes counts against a
yearly allowance of the account that owns it: 2,500 calls a year on a free or education
account (Onshape's figure). **Nothing calls Onshape that can be done without it.**

| Use | Calls to Onshape |
|---|---|
| Work on one machine, with the development identity | None |
| The automated tests, which use a stand-in for Onshape | None |
| A sign-in to the hosted service | 2; for a user who keeps coming back, once for each browser |
| Reading a signed-in user's groups again, 30 days after the last reading | 1 (`groups`) for each browser; after a failure at most 4 in an hour for a user |
| The first part picked in a Part Studio, from phase 4 | 4: `kind`, `parts`, `units`, `export` |
| The first part picked in an Assembly, from phase 4 | 4: `kind`, `definition`, `units`, `export` |
| Each further part in the same element within `KEPT_S` (600 s), a part already on the plate included | 1: `export` |
| The download after an export's redirect | 1 more for each export (`download`), if counted; the report `onshape` gives them apart |
| A renewal of the tokens | None, believed (`onshape_token`, not `onshape_call`) |
| A Connect | 2: the sign-in's |

Nothing limits how often a user signs in; 1,250 sign-ins spend the year's allowance
(accepted). **Every call is counted:** each call the front server makes to Onshape writes
one log line naming it (*proposed* event `onshape_call`, with the endpoint and the user
key), and the command that reads the log reports the year's total.

**Open:** [which allowance the owner's account has](README.md#which-allowance-the-owners-account-has);
nothing to build depends on it. One Onshape app serves the hosted service and the
development copy, so a sign-in against real Onshape from either is counted against the
same allowance.

**As built** (`penguin_front.onshape.Onshape`, one for the application, `ctx["onshape"]`, None
with the development identity on): every request to Onshape's interface goes through
`Onshape.call`, which writes one `onshape_call` line (`endpoint`, the path without the query;
`status`, null when Onshape did not answer; `user_key`, the session's own id for
`/users/sessioninfo`; `ms`; and `detail` when Onshape did not answer), whatever the answer.
The token exchange writes `onshape_token` instead: Onshape's limits page counts calls to its
interface, and the exchange is at its OAuth address (believed not to count; the calibration
run and Onshape's usage view confirm). From phase 4 every call goes through `Onshape.ask`
(`call` is built on it), which gives the answer whatever its status, reads at most the bytes
asked (`onshape.MAX_JSON_BYTES`, 8 MiB, *proposed*, unless the call names its own limit, as
the export does; past it the answer is `too_large`), stops reading an answer still
arriving once the call's own time limit has passed on the clock (a time-out, as httpx's
limit bounds each read only), and writes the `onshape_call` line with `step` (`who`, `groups`, `kind`, `parts`,
`definition`, `units`, `export`, `download`), `hop` (on `export` and `download`), Onshape's
`X-Rate-Limit-Remaining` as `rate_limit_remaining`, `pick_number` and `page_id`; an
`endpoint` is the path under the interface without its query, or for a hop elsewhere its
host and path. With `keep_answer` it writes `onshape_answer` after it (the body as text,
its first 65,536 characters, `cut`, `bytes`; the request's two tokens and the query of
every address in the body replaced, `onshape.hidden`; for a redirect no body at all, since
it may repeat the signed address, and `location_host` and `location_path`, never the query;
`retry_after` on a `429`), but for a `200` of `export` or `download`. A sign-in's own answers are not kept (they hold an e-mail address). The renewal
(`Onshape.renew`, `grant_type=refresh_token`) writes `onshape_token` with `grant`
`refresh_token`, the exchange `grant` `authorization_code`. No line holds a token, a code,
the client's secret or a redirect's signed query.

### Onshape asking to wait

`onshape.wait_given` reads a `429`'s `Retry-After`, seconds or an HTTP date, of any length; with
none that can be read, the `429` is an ordinary failure. A wait ends the call
`onshape.asked_too_often` with the seconds left (`asked_to_wait`), raised in `Onshape.ask`,
`exchange` and `renew`, so every caller answers it alike, and `AskedWaits` remembers until when for
the user, in memory. Until then `ask` and `renew` raise the same before anything is sent
(`_still_waiting`), the loop guard not counting it.

A sign-in may meet the wait before anybody is known. So the failed page also sets the cookie
`penguinslicer_wait` (`WAIT_COOKIE`, named and placed as the trip's cookie is), holding the moment the
wait ends, and `GET /signin` and the callback answer the failed page while that moment, or the
signed-in user's wait, is ahead (`signing_in._wait_left`). The page's remedy is
`plain_pages.again_in`, for a browser that runs no script, in the paragraph `#again-at` with
`data-wait-s`; `/open/again-at.js` writes the time there. A front server that restarts forgets the
waits in memory; the page and the cookie keep theirs. Tests: `tests/test_onshape_waits.py`.

### The calibration run

The stand-in for Onshape (`tests/onshape_standin.py`) is a model of Onshape, kept like code:
each of its behaviours is marked SEEN (from PenguinCAM's working integration, or Onshape's
OAuth guide and OpenAPI description, cited) or BELIEVED. The calibration run compares it with
the real Onshape. It is not a test and no suite runs it; it is run by hand once the Onshape
app's credentials exist, and again whenever there is reason to think the stand-in wrong:

```
make -C front onshape-calibration
```

It takes the PenguinSlicer app's client identifier from `deploy/settings.toml` (the front
service's `PENGUIN_ONSHAPE_CLIENT_ID`, `calibration.client_id_from`) and its secret from
`PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, the name the owner stores it under, and gives them to
the front server it starts as `PENGUIN_ONSHAPE_CLIENT_ID` and `PENGUIN_ONSHAPE_CLIENT_SECRET`;
`ONSHAPE_CLIENT_ID` and `ONSHAPE_CLIENT_SECRET`, another product's on the same machines, are
never read. Either missing stops it with status 2, naming what is missing. It serves at
`http://localhost:6238` (`calibration.PORT`), the only development redirect address
registered with the app (`http://localhost:6238/signin/callback`), whatever
`PENGUIN_BASE_URL` the shell holds; when the port is taken, as it is while the owner's
running copy of PenguinSlicer or PenguinCAM's development server runs, it stops with status 1
and a plain message saying so, before serving. The command
(`python -m penguin_front onshape-calibration`, `penguin_front.calibration`) starts a front
server of its own on `--host 0.0.0.0`, with signing in with Onshape, throwaway keys (a cookie
key of the form the front server requires) and folders and a one-line page where none is
given, and an address for the slice service that nobody listens on; prints the address to
open; and waits for one sign-in to come back to its callback. The client for Onshape tells the record (`PENGUIN_ONSHAPE_RECORD`) the shape of
every answer; the callback tells it the outcome. It then writes the record and stops, with
status 0 when the sign-in succeeded and 1 when it failed. The record, JSON, by default
`docs/orchestration/phase-3/trials/onshape-calibration.json` (`--out` to change), holds: the
callback's query names with each value's length (Onshape's `error` as it is); the lengths of
the access and refresh tokens; for the token answer and each call, its status and its shape,
every field's name with its type, a text's length in place of the text, and the values of
the fields that name no one (`calibration.KEPT_VALUES`: `expires_in`, `token_type`, `scope`
and the like); the calls made; and the cookie's resulting size with the groups read, kept and
dropped. No secret, token, code, name, address or id is in it. What the stand-in's author does
with it: compare each answer's shape and each BELIEVED mark with the stand-in, correct the
stand-in where they differ, and mark SEEN what the record shows.

### Tests

Built: `tests/test_onshape.py`, `tests/test_signing_in.py`, `tests/test_calibration.py`
(phase 3).

- The whole fast suite runs with no route to Onshape: the client for Onshape is given the
  stand-in, and a test fails if any other client is built or any real address is called.
- Each call to the stand-in writes exactly one log line naming it; a sign-in writes two and
  the stand-in counts two.
- The calibration command against the stand-in, over loopback: one sign-in recorded with its
  tokens' lengths, the cookie's size and two calls, and no personal value in the record,
  made with another product's credentials under `ONSHAPE_CLIENT_*` in the environment (the
  stand-in takes only PenguinSlicer's); a refused sign-in recorded with status 1; the client
  identifier empty or the secret absent, status 2; the port taken, status 1 and nothing
  served; port 6238 by default.
- A client identifier ending in `=` (the real one's form) reaches Onshape intact: `%3D` in
  the approval address, whole in HTTP Basic (the stand-in's made-up id ends so).

## Inside Onshape's panel (phase 4)

Guide: [The cookie inside Onshape's panel](README.md#the-cookie-inside-onshapes-panel),
[A click in Onshape turned into a part](README.md#a-click-in-onshape-turned-into-a-part),
[What the front server writes](README.md#what-the-front-server-writes).
Design: [the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md).
Contracts: [the Onshape integration and the front server](../contracts/onshape-front-server.md),
[Inside Onshape's panel](../contracts/wizard-front-server.md#inside-onshapes-panel).

All of this section is built, against the fake Onshape's interface
(`tests/onshape_standin.py`). The owner first used it in real Onshape on Sun 2026-12-06: a
click in a Part Studio and in an ordinary Assembly worked end to end, and what that use
showed is marked SEEN where it is read; the rest is believed. The terms are the design's:
Onshape's panel, panel context, pick, resolving, export, call, page id.

### The page id and the Connect page

`GET /` with `in=onshape` (`panel.panel_page`, reached from `landing.landing_page`, and from `pages.page` at `/app`) makes a page id
(`panel_rules.new_page_id`, a version 4 UUID in lowercase) whatever it answers, and writes
`panel_page`: `page_id`, `answer` (`wizard` or `connect`), `cookie` (`none`,
`unreadable`, `read`), `user_key` when read, `parameters` (at most 24, each `name` cut to 40
with its shape, `panel_rules.shape`, and `value`, cut to 100, only for a value of Onshape's id
form, a parameter of `VALUES_KEPT` (`in`, `workspaceOrVersion`, `locale`, `after`) or a
`server` that passes the rule for an Onshape host), `sec_fetch_site` and `sec_fetch_dest`
(cut to 40), `referer_origin` (cut to 100), `user_agent` (cut to 200) and `after` in a page
id's form. The wizard's page gets the panel's tags written just after the version's and the
settings' tags (`Pages.panel_at`): `<meta name="penguinslicer-page-id">`, and when given the
settings' `penguinslicer-onshape-extra-origin` and `penguinslicer-panel-lines-s`. No
readable cookie answers the **Connect page** (`panel.CONNECT_PAGE`), the contract's markup
exactly, `Cache-Control: private, no-cache`, under the policy of every page answer.
`GET /open/<file>` (`panel.open_file`) serves
the files of the wizard's built folder `open/`, read once at start like the assets
(`Pages.open_files`), with `Cache-Control: no-cache` and `nosniff`, no sign-in; any other
name is `404` `front.no_such_request`. Tests: `tests/test_panel_page.py`,
`tests/test_open_files.py`.

### The small window (phase 4)

`/signin?window=1&page=<page id>` keeps `window` and `page` (in a page id's form, else
ignored), and `press=1`, in the trip's cookie (`signing_in._window_of_request`), and every ending of that
trip, the development identity's and a front server not set up for signing in included, is
the small window's last page (`plain_pages.window_end`) with the status that ending has:
signed in, the one sentence, or with `press` `WINDOW_PRESS` and `CONTINUE`; failed, the failed sign-in page's four sentences and the report
in `<script type="application/json" id="window-end-report">` with every `<` written
`<`. A callback whose trip's cookie cannot be read cannot know the trip was the
window's, and answers the failed sign-in page. `sign_in_trip`, `sign_in` and the `error` of a
failed trip carry `window` and `page_id`. Tests: `tests/test_signin_window.py`.

### Framing and the settings of one machine

Every page answer's `frame-ancestors` is `panel_rules.frame_ancestors`: hosted
`https://onshape.com https://*.onshape.com`, on one machine `'self'`, and after either the
origin of `PENGUIN_ONSHAPE_EXTRA_ORIGIN` when given. That setting (`http://` or `https://`, a
host, an optional port, nothing after) stops a hosted front server's start, naming itself;
`PENGUIN_PANEL_LINES_S` is seconds above zero. Both are for runs on one machine, and
`deploy/settings.toml` holds neither (`tests/test_framing.py` reads it). The rule for an
Onshape host is `panel_rules.is_onshape_origin`: `https://`, `onshape.com` or a host ending
`.onshape.com`, no port, no path, or the extra origin exactly.

### Renewing Onshape's tokens (phase 4)

`token_renewal.UserCalls` makes one request's calls with the cookie's tokens: it renews
before a call when `expires_at` is within `RENEW_BEFORE_S` (300) or past (`why`
`expiring`), and once when Onshape answers `401` (`unauthorised`), making the call again; a
second `401` is `front.not_signed_in`. A download after a redirect is not renewed for (its
`401` is `onshape.export_failed`). The new pair goes into `g.penguin_extend`, which the
answer writes into the cookie, error answers included. `token_renewal.Renewals`, one for the
front server (`ctx["renewals"]`), runs a user's renewals one at a time (one of `LOCKS` (64)
locks chosen by the user key), remembers the pair that replaced a spent renewal token for
`SPENT_KEPT_S` (120: `outcome` `shared`, Onshape not asked), a refused renewal token for
`REFUSED_KEPT_S` (600: `refused_again`, `front.not_signed_in`), and each user's newest pair
for `NEWEST_KEPT_S` (3,600, *proposed*), each memory at most `MEMORY_ENTRIES` (10,000,
*proposed*). Onshape refusing a renewal token is `refused`, `503` `front.sign_in_renewing`;
not answering is `unreachable`, `front.onshape_unreachable` on the panel's opening `/api/me` and
`onshape.unreachable` on a pick. A cookie with no renewal token is `refused_again` with a
`detail`. `identity.extend_cookie`, moving the thirty days on, writes the newest pair when
it is newer than the cookie's (a later expiry), with the line `cookie_tokens_newer`
(`user_key`, `path`, `page_id`). Each case writes `onshape_renewal` (`user_key`, `why`,
`outcome`, `ms`, `page_id`; for `refused`, `status` and `reason`). Tests:
`tests/test_renewing_tokens.py`.

**The sign-in checked when the panel opens.** `GET /api/me` with `X-PenguinSlicer-In:
onshape`, from a cookie holding tokens on a front server set up for signing in, calls
`token_renewal.opening` before anything else: when the tokens are expiring
(`token_renewal.expiring`, the same 300 s), it renews them (`why` `opening`) and the answer
sets the cookie with the new pair. A refusal (`refused`, and `refused_again`) is `401`
`front.not_signed_in` at once, never `front.sign_in_renewing`, so that the page shows
Connect before its Parts step asks Onshape's page for a click; no answer is `503`
`front.onshape_unreachable`. Reading the groups again ([Groups and the current
group](#groups-and-the-current-group)) then runs with the renewed tokens. Outside the panel,
`GET /api/me` renews tokens only for that reading.

**The renewal's form** is PenguinCAM's `refresh_access_token`, seen working in production,
in every respect: a `POST` to `TOKEN_URL` (`https://cad.onshape.com/oauth/token`), the
client's id and secret in HTTP Basic, `Content-Type: application/x-www-form-urlencoded`
(`onshape.FORM_TYPE`, written out as PenguinCAM writes it) and the form `grant_type`
`refresh_token` with `refresh_token`, nothing else; the code exchange has the same form with
`grant_type`, `code` and `redirect_uri`. Onshape's reason for a refusal
(`onshape.reason_of`: the body's `error` and `error_description`, joined by `: `, with
`onshape.hidden` writing the renewal token `[renewal token]`, the cookie's access token
`[access token]` and the client's secret `[client secret]`, each as written and
percent-encoded (a value under `SECRET_MIN_CHARS`, 8, is never taken for one), the value
after every `code=`, `token=`, `access_token=`, `refresh_token=` and `client_secret=`
`[hidden]`, and every address's query `[query]`, as in `onshape_answer`; cut to
`REASON_CHARS`, 200; tests `test_a_renewals_reason_hides_every_secret_it_echoes` and
`test_a_refused_renewal_hides_the_access_token_and_the_clients_secret`) is the line's `reason`, `null` when the body gives neither (Onshape
refused one renewal with `400` on Sun 2026-12-06, cause not known).

### A pick into a part

`POST /api/onshape/parts` (`picks.pick_route`, acting for a group) checks the form
(`checked_form`: a body of at most 65,536 bytes; `context`'s fields in their checked forms,
a configuration cut to 2,000, a usable place; `pick` an object; `pick_number` a whole
number from 1; `message_id` text cut to 64; anything else `front.bad_request`, and fields
not named dropped), then takes one of `PICKS_PER_MINUTE` (30) for the user
(`front.too_many_requests` with `Retry-After`), then:

1. With no tokens (the development identity) or no client for Onshape,
   `onshape.export_failed`, no call made.
2. **The reader's table** (`pick_reading.PART_ID_ROWS`: `partId`, `bodyId`, `selectionId`,
   `entityId`; `PATH_ROWS`: `occurrencePath`, `occurrence.path`, `path`; `selectionId` and
   `occurrencePath` SEEN Sun 2026-12-06, the others BELIEVED, from PenguinCAM's CNC panel and
   print prototype) finds the part id (`PART_ID`: 1 to 100 of `[A-Za-z0-9_:+=-]`) and an
   occurrence path (1 to 32 instance ids, each any text of 1 to `MAX_INSTANCE_ID` (200)
   characters: an instance id is only compared, never put in an address, so nothing about
   its characters is assumed; SEEN Sun 2026-12-06: a slash after the first letter, a slash
   and a plus in one id, ids beginning with `I`). No part id is `onshape.pick_unreadable`, its `detail` naming
   the pick's keys and saying it is a fault.
3. `kind`: `GET /documents/d/{d}/{wvm}/elements?elementId={e}`, `elementType`
   `PARTSTUDIO` or `ASSEMBLY`; anything else, or an element not listed, is
   `onshape.pick_unreadable`.
4. A Part Studio: `parts`, `GET /parts/d/{d}/{wvm}/e/{e}` (with the panel's configuration),
   the part by `partId`, named by `name` (else its id), refused `onshape.not_a_solid` when
   `bodyType` is not `solid`. An Assembly: `definition`, `GET /assemblies/d/{d}/{wvm}/e/{e}`
   (with the panel's configuration), the path walked through `rootAssembly.instances` and
   the `subAssemblies` matched by document, element, microversion and configuration
   (`pick_reading.walk`), the last instance a part's; an id not among a level's `instances`
   but made by one of its `patterns` (`seedToPatternInstances`) names its seed's instance
   (BELIEVED: what an id beginning with `I` is). A path not followed to a part is
   `onshape.path_not_followed` (`Pick.path_not_followed`), the definition asked again once,
   its line's `walk` from `pick_reading.walk_trace` (the leading ids matched, their
   instances' `type`, the occurrences counted, whether an occurrence's path holds the first
   id not matched, its first letter, the first letters of the ids at the level where the
   walk stopped and that level's patterns; no id); `isStandardContent` is
   `onshape.standard_content`; a `bodyType` in the definition's `parts` other than `solid`
   is `onshape.not_a_solid`; the name is the instance's without ` <n>`; the source is the
   open document's place, else the instance's `documentVersion` (`v`), else its
   `documentMicroversion` (`m`), with the open document as `linkDocumentId`, and the
   instance's own configuration cut to 2,000 (`pick_reading.instance_source`). A part not
   in a kept list asks for the list again once; still missing, it is
   `onshape.pick_unreadable`. A definition answered 500 or above takes the second route
   (below).
5. `units`: `GET /documents/d/{d}/{wvm}/unitinfo`; `defaultUnits.units` with `key`
   `LENGTH` and `value` `INCH` is `in` (`inch`), any other length `mm` (`not_inch`), another
   shape `mm` (`unreadable`), a failed call `mm` (`failed`); only `402` fails the pick.
6. `export`: `GET /parts/d/{d}/{wvm}/e/{e}/partid/{part id percent-encoded whole}/stl` with
   `mode=binary`, `units` `inch` or `millimeter`, `chordTolerance=0.00005`,
   `angleTolerance=0.1309`, the configuration and `linkDocumentId` when given, and `Accept:
   application/vnd.onshape.v1+octet-stream` on the call and every hop. A redirect is
   followed by hand at most `MAX_REDIRECTS` (3) times, only to `https` or to the interface's
   own origin (`picks.may_follow`), the token sent only to an `https` host under
   `onshape.com` or that origin (`picks.token_may_go`); no `Location`, a fourth redirect,
   another address, or one that cannot be followed (`picks.takeable`: one httpx cannot
   read, or holding a control character, a backslash or a user part) is
   `onshape.export_failed`. Reading stops past `MAX_STL_BYTES`
   (7,864,320): `onshape.part_too_detailed`. Bytes that are not a binary STL are
   `onshape.export_failed`.

**The second route for an assembly** (`Pick.by_bill_of_materials`, from Sun 2026-12-06;
[the contract](../contracts/onshape-front-server.md#the-second-route-for-an-assembly)): the
definition's `5xx` (`_DefinitionUnanswered`, raised by `Pick.json_call` for the step
`definition` only) asks for `bom`, `GET /assemblies/d/{d}/{wvm}/e/{e}/bom` with `BOM_QUERY`
(`indented=true`, `multiLevel=false`, BELIEVED to give the top level) and the panel's
configuration. `pick_reading.bom_row` (the table `BOM_PLACES`, `BOM_NAME_PROPERTY`; SEEN
Sun 2026-12-06) finds the row whose `relatedOccurrences` holds the path's first id: `kind`
`part` when `itemSource.partId` is given, else `sub_assembly`; its ids checked (24
hexadecimal, `wvmType` `w`, `v` or `m`, a part id of its form), else `Unusable`. Standard
content is `onshape.standard_content`. A part row with a one-id path is exported from its
source (`Pick._place_of_row`: the open document's place for a row of the open document,
else the row's place with the open document as `linkDocumentId`), named by the row. A
sub-assembly row asks `sub_definition`, `GET /assemblies/d/{d}/{wvm}/e/{e}` at that place
with the row's configuration and that `linkDocumentId`, and walks the rest of the path in
it (`pick_reading.walk`); the instance found goes through `Pick.of_instance` with that place
as home, and a part of another document than the open one gets the open document as
`linkDocumentId`. Both answers are kept in the tables `bom` and `sub_definition`, keyed by
the user and the place asked, and a row or path missing from a kept answer asks for it again
once (`Pick._route_found`). **Waits and tries** (`Pick._route_call`): `bom` waits
`BOM_TIMEOUT_S` (60) and is tried `retrying.BOM_TRIES` (5) times while it gives no answer or
answers `5xx`, the waits between tries `retrying.Waits` (1, 1.4, 2, 2.8 s) passed through
`ctx["onshape_pause"]` (the clock's `sleep`; the suite's `panel_app` passes them on the fake
clock); its tries spent are `onshape.took_too_long` ("Onshape took too long to answer about
the part you clicked"), which the page never sends again, so the bill of materials is asked
at most five times for one click. `sub_definition` waits `SUB_DEFINITION_TIMEOUT_S` (30); no
answer is `onshape.unreachable`, which the page tries again within its three tries, `bom`
kept. Taking the route moves the pick's bound to `SECOND_ROUTE_BOUND_S` (300) from its
start; a wait that would pass it is `onshape.took_too_long`. Every other failure of either
step (a status that is not a success, an answer not JSON or past its limit; `Unusable`; no
row; a part row with a longer path; a sub-assembly row with a one-id path; a path the
sub-assembly does not hold) is `onshape.pick_unreadable` (`Pick.route_failed`), its
`detail` naming the step; a second `401` (`front.not_signed_in`) is as for any call. The
line's `second_route`: `definition_status`, `row`, `failed_step`, `bom_tries`.
**Remembered failing:** the definition's `5xx` is kept (`Pick._remember_definition_fails`)
in the table `definition_fails`, keyed by the user, place, element, configuration and the
click's `workspaceMicroversionId` (none in a version), as long as the front server runs, or,
for a click in a workspace with no microversion, in `definition_fails_recent` for `KEPT_S`;
a pick meeting it (`Pick._definition_known_failing`, before the definition's call) goes
straight to the bill of materials, its `kept` holding `definition_fails`. The bill of
materials itself is kept for `KEPT_S` per user and element, across pages.

**Each call once.** A `5xx` to any other call of a pick is `onshape.unreachable`, the call
made once in the request; the page's three tries are the page's. **Picks at once** share one
call of the same answer (`Memory.shared`: while one pick fetches a key, another asking for it
waits, at most `SHARED_WAIT_S` (330) as a hang guard, and takes the fetcher's answer, kept or
not (the units' millimetres after a failed read), or its failure, raised again: the tries of one
answer are made once for picks at once, so three picks of a failing bill of materials make its
five tries once; a fetch that failed keeps nothing, and a pick that asks after it fetches
again). The kind, a Part Studio's parts, a definition, the bill of materials, a sub-assembly's
definition and the units are all read so; a pick's own state (`Pick`, its `UserCalls`, its
line) is its own, and a user's renewals are one at a time (`Renewals`). Tests:
`tests/test_pick_calls.py` (one call counted for each step; picks at once share one call),
`tests/test_pick_second_route.py`, `tests/test_pick_second_route_waits.py`.

**What is kept** (`picks.Memory`, `ctx["onshape_memory"]`): `kind` and `definition_fails` for as long as the front
server runs, `parts`, `definition`, `bom`, `sub_definition`, `definition_fails_recent` and `units` for `KEPT_S` (600), at most `KEPT_ENTRIES`
(256) of each and `KEPT_BYTES` (32 MiB, *proposed*) of the answers each was read from, the
oldest dropped first, and every keeping drops the entries past their time; keyed by the
user, document, place, element and configuration (*proposed*: by the user too, so that no
answer of Onshape's reaches a user it was not given to). An answer that answers JSON past
`onshape.MAX_JSON_BYTES` is `onshape.pick_unreadable`.
**One read a pick** (`Reads`, `ctx["pick_reads"]`; the contract's "Still reading"): the
route runs the pick (`Pick.make` and its line) in a thread of its own (`_read_pick`, in an app
context), keyed by the user, page id, `message_id` and `pick_number`; a request of a pick
already being read joins it. The request waits for the read's end at most
`PICK_ANSWER_WITHIN_S` (90, under Cloudflare's 100 s on a silent request, past which the page
would see `524` and send a new pick) on the clock (`clock.sleep(…, read.done)`; the read wakes
the clock at its end), then answers the part or the refusal, or, the read going on,
`onshape.still_reading` (`503`, `Retry-After` 1), an answer to ask again that is part of
ordinary work, so its `error` line sends nothing to Sentry (`sentry.WAIT_CODES`). A
renewal in the read sets the cookie of the request that answers. A read that ended while no
request waited is kept `READ_KEPT_S` (600), at most `READS_KEPT` (1,024), until a repeat takes
it once. `PICKS_PER_MINUTE` counts reads, not requests. Tests: `tests/test_pick_reads.py`.
**Time:** the calls together have `PICK_BOUND_S` (60) on the front server's clock; before
each call and after each the time left is checked, and a call's own time-out is the smaller
of what is left and its share (`CALL_TIMEOUT_S` 10, `EXPORT_TIMEOUT_S` 45, *proposed*): a
time-out cut by what is left, or a call that ends past the bound, is `onshape.took_too_long`;
a time-out within its share is `onshape.unreachable`. **Statuses** (`Pick.refuse_status`):
`402` `onshape.allowance_spent`; `429` `onshape.asked_too_often`, with its wait when Onshape gave
one ([Onshape asking to wait](#onshape-asking-to-wait)); 500 or above `onshape.unreachable` (but the
definition's, which takes the second route); `403`, or `404` of
`kind`, `parts` or `definition`, `onshape.document_not_readable`; any other
`onshape.export_failed`; an answer that is not JSON `onshape.pick_unreadable`. The sentences
are `errors.ONSHAPE_REPORTS`, named with the part's name once resolving found one
(`error_report(..., name=)`, which also sets `where.part`).

**The answer:** `200`, `application/octet-stream`, the bytes as Onshape gave them, with
`X-PenguinSlicer-Part-Name` (`quote(name, safe="")`, cut to 200 before), `-Part-Units` and
`-Part-Sha256`. **The line `pick`**, at the end of every pick that passed the checks of its
form: `page_id`, `user_key`, `group`, `pick_number`, `message_id`, `context`, `pick` (its
first 16,384 characters) and `pick_cut`, `outcome` (`part` or the code), `element_kind`,
`read` (`part_id_from`, `path_from`), `part` (`name`, `part_id`, `document_id`, `wvm`,
`wvm_id`, `element_id`, `link_document_id`, `configuration`: `panel`, `instance` or `none`),
`configuration_unfilled`, `units` and `units_why`, `bytes`, `triangles`, `sha256`,
`sha256_after_header`, `calls`, `kept`, `ms`, `second_route`. Tests:
`tests/test_pick_reading.py`,
`test_pick_resolving.py`, `test_pick_calls.py`, `test_pick_export.py`, `test_pick_units.py`,
`test_pick_refusals.py`, `test_pick_lines.py`.

### The page's lines

`POST /api/onshape/lines` (`panel_lines.lines_route`) needs `X-PenguinSlicer-Page-Id` in a
page id's form, a JSON object of at most 65,536 bytes (a `Content-Length` over it refused
before anything is read, and a body without one read to one byte past it,
`answers.body_up_to`, as `POST /api/onshape/parts` does too), `lines` of 1 to 50, each with whole
`seq` and `at_ms` and a text `kind`, else `front.bad_request`; the mark and the origin as
every changing request; never `401`. It writes one line of component `onshape`, event
`panel_<kind>`, for each line kept: `page_id`, `seq`, `at_ms`, `user_key` (or `signed_in`
false), `page_version` when `X-PenguinSlicer-Page` has the version's form, and the kind's
own fields as `KINDS` checks them (a string cut to its length, a field of the wrong type or
off its list left out, a field not named dropped; a `message` over 16,384 characters cut
and marked `cut`). Without a readable cookie only `UNSIGNED_KINDS` (`opened`,
`signin_window`, `signin_check`, `storage_access`, `script_fault`, `message_sent`, the last for the Connect
page's `applicationInit`) are kept; a cookie whose user is not the
panel's is taken as signed in. The limits, each over an hour of the front server's clock
(`RateLimit` with `window_s`): `PANEL_LINES_PER_PAGE_PER_HOUR` 600 for the user and the page
id, `PANEL_LINES_PER_USER_PER_HOUR` 3,000 for the user, `PANEL_LINES_PER_ADDRESS_PER_HOUR`
120 for the client's address (an IPv6 one by its /64) and `PANEL_LINES_UNSIGNED_PER_HOUR`
2,000 for every address together without a sign-in. A batch that had lines dropped, or
whose own `dropped` is above 0, writes `panel_lines_dropped` (`by_page`, `by_user`,
`by_address`, `by_all`, `not_allowed`, `unknown`, `page_dropped`). Answer `204`. Tests:
`tests/test_panel_lines.py`.

### Reading a page's story

`make -C front log ARGS="--report panel --since 2h"` (`log_reading.report_panel`) prints,
for each `page_id` in the span, a heading (its lines, its calls with status 200 to 399, the
`download` hops apart, its users' keys or "not signed in", its page versions, the Connect
page's load it followed by `after`, and "the page's code did not run" for a `panel_page`
with no `panel_opened`), then, when the page has `panel_lines_dropped` lines, their totals
(`page_dropped`, the lines the page itself dropped, and the sum of the front server's six
limits) and, when the page dropped more than `PAGE_DROPPED_MANY` (1,000) of its own, a
plain warning that it was probably repeating something, then its lines of both components in the order of `time`, the
page's own in the order of `seq`, one line each, cut to 400 characters (`body`,
`parameters`, and the `user_key`, `page_version` and `signed_in` the heading names, left
out). Each `panel_lines_dropped` line also reaches Sentry as a `user_failure` line
([The sender to Sentry](#the-sender-to-sentry)). `--folder <log folder>` reads a folder on this machine in place of the log bucket. The report `onshape` counts the `download`
hops apart from the year's calls. Tests: `tests/test_log_reading.py`.

Every load of the page in Onshape's panel has a page id. The front server records the load
itself, the sign-in's trip, every pick with every call it made and every answer of Onshape's
but the STL, and the page sends its own lines: every message heard from and sent to
Onshape's page whole, the small window's steps, the group chosen, each pick heard, sent and
ended. No token, code, cookie or secret is in any line. The Connect page's load and the
wizard's that followed it are tied by the second's heading. The commands, from the
repository's root:

```
make -C front log ARGS="--report panel --since 2h"
make -C front log ARGS="--report panel --since 2026-12-07T19:00:00-08:00 --until 2026-12-07T20:00:00-08:00"
make -C front log ARGS="--report panel --since 1h --folder /path/to/a/log/folder"
make -C front log ARGS="--event panel_message_heard --since 2h --json"
make -C front log ARGS="--report onshape"
```

The first three print stories; the fourth prints one kind of line whole, for a message the
story cuts short; the last is the year's calls, the downloads after an export's redirect
counted apart.

Every reading of Onshape is a table or a file, each row marked believed, so that a
correction from the record is a change of a row, not of the code around it:

| What is believed | Where it is read |
|---|---|
| The names under which a click names its part, and an Assembly's path to it | `front/src/penguin_front/pick_reading.py`, `PART_ID_ROWS` and `PATH_ROWS` |
| The kind of an element, a Part Studio's parts, an assembly's definition, the instance's number in its name, the units, an instance id's form, a row of the bill of materials | `front/src/penguin_front/pick_reading.py`: `element_kind`, `part_in_studio`, `walk`, `INSTANCE_NUMBER`, `units_of`, `INSTANCE_ID`, `bom_row` with `BOM_PLACES` and `BOM_NAME_PROPERTY` |
| The bill of materials' query | `front/src/penguin_front/picks.py`: `BOM_QUERY` |
| The export's parameters and the redirect it answers | `front/src/penguin_front/picks.py`: `EXPORT_ACCEPT`, `EXPORT_UNITS`, `may_follow`, `token_may_go` |
| The fake Onshape's answers to those calls | `contracts/examples/onshape-interface/`, with its README marking each |
| The messages with Onshape's page: asking for a whole part, the answer, a pending answer | `onshape/src/onshape-panel.js`, its opening comment; the fake's in `onshape/fake/fake-onshape.js` and `contracts/examples/onshape-front/selection-answer-*.json` |
| The address's parameters and their forms | `onshape/src/open/open-context.js`, `PARAMETERS` |
| The panel's user is the signed-in user | `wizard/src/panel-user-guard.js` |

A calibration run compares a recorded message or answer with the fake's and corrects the
fake's file and the reading's row together, as
[the contract's section on the fake Onshape](../contracts/onshape-front-server.md#the-fake-onshape)
says.

### The fake Onshape's interface

`tests/onshape_standin.py` serves the calls of a pick from the files of
`contracts/examples/onshape-interface/` (the joined suite's stand-in serves the same, but
the second route's), with a `307` from the export to a download address of its own whose
query is signed (and watched as a secret), `redirects` hops, a renewal that spends its
renewal token (`refuse_renewals` to refuse; `next_exchange` for a refusal's own body), each
request to the token address recorded by its shape (`token_requests`: path, content type,
whether HTTP Basic held the client's credentials, the fields' names), `expire_tokens`,
`X-Rate-Limit-Remaining` on every answer, `definition_fails` (the definition answering
`500` with Onshape's error body), the bill of materials (`bom`) and the linked
sub-assembly's definition (`sub_definition`, for the element `SUB_ELEMENT`), and
`plan(step, status, body, headers)` for each refusal; `on_call` lets a test move its clock
as a call arrives. What the first use in real Onshape showed on Sun 2026-12-06 is marked
SEEN in its opening comment and the folder's README (4 calls and one download for a first
pick, the units, the export's redirect to another Onshape host taking the token, a linked
part exported from its own document's version, the definition's `500` and the bill of
materials, answers of `500` not counted against the year, a refused renewal); the rest is
BELIEVED. Tests: `tests/test_onshape_standin.py`.

## Requests from other sites

Guide: [Requests from other sites](README.md#requests-from-other-sites).
Contract: [The wizard's mark and the origin](../contracts/wizard-front-server.md#the-wizards-mark-and-the-origin).
Phase 3; the page sends the mark from phase 2, and the front server ignores it until
phase 3.

- **The wizard's mark and the origin.** Every request that changes something (every `POST`,
  `PUT`, `PATCH` and `DELETE`) must carry `X-PenguinSlicer-Wizard: 1`, and its `Origin` header, when
  present, must be the front server's own address; when absent, `Sec-Fetch-Site` must be
  `same-origin`. These are: `POST /api/parts`, `POST /api/slices`, `PUT /api/configuration`,
  `POST /api/signout`, `POST /api/reports/failure`, `POST /api/reports/drawing`, and from
  phase 5 `POST /api/printer/deliveries`, its `/cancel` and its `/stop-following`,
  `POST /api/printer/print-stop`, `POST /api/printer/warning-answer` and
  `POST /api/printer/connection-change`; from stage 2
  before other Onshape groups `POST /api/printer/connectors`, `PATCH` and `DELETE
  /api/printer/connectors/<id>`, `POST /api/printer/printers`, `PATCH` and `DELETE
  /api/printer/printers/<id>`, and the retired `POST` and `DELETE /api/printer/pairing`, which
  answer `404` after the checks. `POST /connector/waiting` alone needs neither: a script sends it, no
  cookie is read, and only [the owner's signature](#the-signature-of-a-connector-version) is taken. A request that fails either test is answered `403`
  `front.not_from_wizard` and logged. No `GET` changes anything.
- **No reads from other sites.** No answer carries `Access-Control-Allow-Origin` or any
  other header that lets another site read it, the answer to a preflight included.
- **The sign-in checks the random value it sent out** ([Signing in](#signing-in)).
- **Only Onshape may frame the pages** ([Serving the wizard's pages](#serving-the-wizards-pages)).

**As built** (`penguin_front.from_wizard`, phase 3): the check runs before every request the
application offers whose method is not `GET` or `HEAD`, after the check of what is offered
(so a request not offered is `404`) and before the sign-in; the connector's requests under
`/printer/` reach the relay before it. It applies hosted only, when `PENGUIN_BASE_URL` is
`https`: on one machine there is no other site and no real cookie to protect, and the address
a browser uses there (`localhost`, a forwarded port) need not be `PENGUIN_BASE_URL`, so an
origin check would refuse every honest request; the page sends the mark everywhere from
phase 2. Hosted, the mark must be exactly `1`, and the `Origin` exactly `PENGUIN_BASE_URL`
(`null`, another site or an explicit port all refused); with no `Origin`, `Sec-Fetch-Site`
must be `same-origin`, so a request with neither header is refused. A refusal writes
`refused` (`reason` `not_from_wizard`, `why`, `method`, `path`, `origin` and `sec_fetch_site`
each cut to 200 characters) before the `error` line. No answer carries an
`Access-Control-*` header; Flask's own answer to `OPTIONS` is never given, since every
`OPTIONS` is `404`.

### Tests

Built: `tests/test_from_wizard.py` (phase 3).

- Each changing request, enumerated from the application as every route whose method is not
  `GET` or `HEAD`, refuses one with a valid cookie but no mark, one whose `Origin` is
  another site, and one with no `Origin` and `Sec-Fetch-Site: cross-site`, each `403`
  `front.not_from_wizard` with a refusal line.
- No answer of any request, a preflight included, carries `Access-Control-Allow-Origin`.

## The development identity

Guide: [The development identity](README.md#the-development-identity).
Contract: [`GET /signin`](../contracts/wizard-front-server.md#get-signin--start-the-trip).

The **development identity** is a fixed, made-up user in a fixed, made-up group that the
front server signs in when a setting tells it to (`PENGUIN_DEV_IDENTITY=1`), for work on one
machine; its four fixed values are under
[Running phase 2 on one machine](#running-phase-2-on-one-machine). With it on, `/signin` sets the development identity's cookie at once
with no call to Onshape. Everything else runs as it does hosted: the cookie, the current
group's check, the user key. Built in phase 2 (`penguin_front.identity.DEV_IDENTITY`):
`/signin` sets the cookie, writes `sign_in` (`user_key`, `user_name`, `groups`,
`dev_identity` true) and answers `302` to `return` when it is a path of this site (a single
leading `/`, no `\`, which a browser reads as a slash, and no control character), and to `/`
otherwise. With the development identity off, `/signin` makes the trip to Onshape
([Signing in](#signing-in)).

**It can never be on in the hosted service** (built, phase 3). The command that starts the
hosted front server never sets it, `deploy/settings.toml` may not hold it (its loader refuses
it), and the front server refuses to start with it on whenever it is hosted
(`PENGUIN_BASE_URL` `https`, the code's own notion of hosted, `settings._not_hosted`; the
security review's F3), and, whatever its address, when it finds itself on Railway: any of
the variables Railway gives every deployment
(`settings.RAILWAY_VARIABLES`: `RAILWAY_PROJECT_ID`, `RAILWAY_ENVIRONMENT_ID`,
`RAILWAY_ENVIRONMENT_NAME`, `RAILWAY_SERVICE_ID`, `RAILWAY_DEPLOYMENT_ID`,
`RAILWAY_REPLICA_ID`, from Railway's reference read Sat 2026-12-05) set and not empty. It
writes `start_refused` (`setting` `PENGUIN_DEV_IDENTITY`, the variable named in `detail`) and
exits with status 2. `RAILWAY_API_TOKEN` and `RAILWAY_TOKEN`, a person's credentials for
Railway's command line found on machines that are not Railway, are not among them. The
Onshape app's settings among the others are not a reason to refuse: with the development
identity on they are never read. A test that needs a hosted front server with a signed-in
user plants the cookie the front server itself sets (`front_helpers.sign_in`).

**On one machine it listens on loopback only, or it says so** (built). With the development
identity on, anyone who reaches the front server is signed in, and from phase 5 can pair a
printer and start a print. The rule is the guide's
([The development identity](README.md#the-development-identity)): the front server with the
development identity listens on the machine's own loopback address (the default `--host`,
`127.0.0.1`) unless the person starting it knows nobody else reaches the address given. It
does not refuse another address, since the owner's own copy runs on `0.0.0.0` inside a
container whose ports only the owner's computer reaches; instead, when the development identity
is on and `--host` is not loopback (`server.is_loopback`: an address of `127.0.0.0/8` or
`::1`, with or without brackets, or `localhost` in any case; `0.0.0.0`, `::`, the empty text,
every other address and every other name are not), the start writes the line
`dev_identity_reachable` (`host`, `detail`) just after the `start` line, before anything is
served, and says the same `detail` on standard error after `penguin_front serve: warning: `.
The `detail` (`server.dev_identity_reachable`) names the host and says that anyone who can
reach it is signed in without a password and can pair a printer and start a print on it.
It says nothing of plain HTTP: the relay takes connectors over plain HTTP always, whatever
the development identity.
Without the development identity no line is written, whatever the host.

### Tests

- With the setting on, `/signin` sets the development identity's cookie and the stand-in
  for Onshape receives no call; `/api/me` answers its user and group.
- With the setting on and a Railway variable present, the front server does not start,
  writes the one line and exits with a failure status (built, phase 3:
  `tests/test_dev_identity_hosted.py`).
- The hosted start command, read from the repository, does not set the setting (built,
  phase 3: every tracked image, Railway or process file is read; until the front server's
  image is committed the list is empty).
- With the setting on and `--host` `0.0.0.0`, `::` or another machine's address, the start
  writes `dev_identity_reachable` just after `start`, naming the host, and says it on
  standard error; with `127.0.0.1`, `localhost` or `::1`, or with the setting off on any
  host, it writes nothing of the kind (built: `tests/test_reachable.py`, the web server
  itself listening on loopback whatever the host, so that no test listens beyond it).

## The user key

Guide: [Whose it is](README.md#whose-it-is).

The **user key** is the signed-in user's Onshape id, taken from the cookie and from nowhere
else. With every request about a part or a slice job the front server tells the slice
service whose it is by the user key, in the header `X-Penguin-User-Key`
([the slice service's interface](../contracts/slice-http-interface.md#rules-for-every-request)). A user
key, or anything like one, in a request from the browser is never read. So a user reaches
only their own parts, slice jobs and sliced files, even among users of one group.

A slice job, sliced file or delivery job of another user is answered exactly as one that
does not exist (`404` `front.slice_unknown`, or `front.delivery_unknown` from phase 5), so
nobody learns whether another user's is there, and the attempt is logged as a refusal. The
slice service answers `slice.unknown_job` for another user key's slice job, and the front
server turns that into `front.slice_unknown`; sliced files are kept under the user key in
the state bucket, so another user's is never found.

**As built** (`penguin_front.slice_client`): `user_key_header(user_key)` is the only place
the header `X-Penguin-User-Key` is made, from `signed_in().user_id`; the client's requests
are built from the front server's own headers alone, so no header, query parameter or body
field of the browser's names a user key to the slice service. The body of a plate
configuration passes unchanged, but the slice service reads its user key from the header
only. The following of a slice job (item 12) keeps the user key it was given at the
submission and sends it on every request about that slice job. Answering another user's
slice job `front.slice_unknown` is built with the requests that ask about one (items 13 to
15); so far the following's `subscribe` and `latest` give nothing for a slice job followed
for another user key.

### Tests

- A request carrying a user key or another user's id in its body, query or headers reaches
  the stand-in for the slice service with the cookie's user key (built for uploading a part
  and submitting a plate configuration: `tests/test_parts.py`, `tests/test_slices.py`).
- Asking about, following, and fetching the details or the file of another user's slice
  job each answer `404` `front.slice_unknown`, the same body as for one that never existed,
  and write a refusal line.
- No request to the stand-in for the slice service lacks the user key, except those that
  answer for the whole slice service (the table of settings, the list of slice jobs, the
  log, and from stage 1 before other Onshape groups the catalog's entries, the offered list,
  a catalog filament's values and the check of profiles).

## The slice service's requests

Guide: [What it does for a part and for a slice](README.md#what-it-does-for-a-part-and-for-a-slice).

The front server is the slice service's only caller. Its client for the slice service is
given the slice service's address by the setting `PENGUIN_SLICE_URL`: the private network's
address hosted; on one machine, by default, `http://127.0.0.1:8640`, the slice service's
own default. The requests it uses, with every answer's shape, status and code, are fixed by
[the slice service's HTTP interface](../contracts/slice-http-interface.md):

| The slice service's request | The front server uses it for |
|---|---|
| `POST /parts?units=` | [Uploading a part](#parts) |
| `POST /slices` (JSON) | [Submitting a plate configuration](#submitting-a-plate-configuration) |
| `GET /slices` | [Starting](#starting-and-what-a-restart-does): every slice job the slice service process knows, with its user key and whether its sliced file is still there |
| `GET /slices/<job>` | [Asking about a slice job](#asking-about-a-slice-job) |
| `GET /slices/<job>/events` | [Following](#following-slice-jobs-and-storing-sliced-files) each unfinished slice job |
| `GET /slices/<job>/file`, `GET /slices/<job>/summary` | Collecting the sliced file and its summary |
| `DELETE /slices/<job>/file` | Telling the slice service the sliced file is stored |
| `GET /settings-table` (`format` as the page asked) | [The table of settings](#the-table-of-settings); with `format=2`, also the conversion of format 1 ([The configuration](#the-configuration)) |
| `POST /catalog/entries` | [The catalog's pass-throughs](#the-catalogs-pass-throughs), the conversion (with `process_names`) and the copy command |
| `GET /catalog/offered`, `GET /filament-values` | [The catalog's pass-throughs](#the-catalogs-pass-throughs) |
| `POST /profiles/check` | The check at a save, with no printer, and the Settings step's check, with one ([The configuration](#the-configuration)) |
| `GET /log?after=<n>` | [Gathering](#the-log) the slice service's log lines |

The front server never uses the slice service's request to cancel a slice job
(`DELETE /slices/<job>`): a slice cannot be cancelled by hand, and the front server offers
the page no request to cancel one. A slice service that does not answer is, to the page,
`503` `front.slice_unreachable`, a quiet retry. A slice service's answer of `slice.no_user_key`
is a fault of the front server's and is answered `500` `front.unexpected`.

**As built** (`penguin_front.slice_client.SliceClient`): one httpx client for
`PENGUIN_SLICE_URL`, shared by every request and every following, with `trust_env` off so
that no proxy or `.netrc` the environment names is used for it. `send(method, path,
headers=, params=, content=)` gives the status, the headers and the answer's bytes as sent,
never decompressed (it asks for `Accept-Encoding: identity` unless told otherwise); its
`content` may be an iterable of byte pieces, passed on as they come with the
`Content-Length` the caller gives, and a failure of that iterable (the browser's upload cut
short) is raised as it is. `get_raw(path, headers)` is `send("GET", …)`. `stream(path,
headers)` holds a `GET` open for a progress stream or a sliced file. No connection, a
connection cut, or nothing for `SLICE_TIMEOUT_S` (30 s, *proposed*) is `SliceUnreachable`
(within `stream`, a failure after the answer has begun is httpx's own `TransportError`).
`refusal(raw, what)` is what a failure answer of the slice service becomes for the page: its
own `slice.*` report passed byte for byte with its status, or, for `slice.no_user_key` and
for an answer that is not the slice service's report, a failure answered `500`
`front.unexpected`. A test passes an httpx `transport` in place of the network, which raises
what a silent slice service makes the network raise, so that no test waits out the 30 s;
another wraps the network of the client the application builds for itself and sees each
request it sends carry 30 s for connecting, reading, writing and waiting for a pooled
connection
(`test_the_front_servers_own_requests_to_the_slice_service_carry_slice_timeout_s`).

**A new connection after a stopping slice service** (phase 3, built; the spec's
[The slice service at Railway](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-slice-service-at-railway)).
The client's connections are kept open and reused, and at Railway an open connection still
reaches the old slice service process after a deploy has moved the name to the new one. So
when a request's connection fails (`httpx.TransportError` before the answer), or the slice
service answers `503` `slice.stopping` (`is_stopping`), the client gives up its set of open
connections (`_renew`: new requests take a new set; the old set is closed once its last
request ends, so that a progress stream the old process is still finishing is never cut) and,
for a request its caller marks safe to make twice, sends it once more on a new connection.
Only that second answer, or its failure, is the caller's; a second `slice.stopping` reaches
the page, which waits and submits again. Every request names the choice: `send(method, path,
*, again, …)`, `get_raw(path, *, again, …)` and `stream(path, headers, *, again)` take
`again` as a required `True` or `False` (anything else is `TypeError`). An iterable `content`
is never sent twice whatever `again` says. `renewals` counts the sets given up.

| Request | `again` | Why |
|---|---|---|
| `POST /slices` | `True` | A repeated submission is answered with the first attempt's slice job |
| `GET /slices`, `GET /slices/<job>`, `GET /slices/<job>/events`, `GET /slices/<job>/summary`, `GET /slices/<job>/file` | `True` | The listing and asking about a slice job, which change nothing |
| `GET /settings-table`, `GET /log?after=<n>` | `True` | The table and the gathering, which change nothing the next asking does not repeat |
| `POST /catalog/entries`, `GET /catalog/offered`, `GET /filament-values`, `POST /profiles/check` | `True` | Each reads the catalog or checks values and starts nothing |
| `DELETE /slices/<job>/file` | `False` | Made again it would reach the new process, whose `slice.unknown_job` the following takes for a delete done while the old process still holds its copy; a failure is tried again as a step of storing, after a wait |
| `POST /parts` | `False` | The upload is passed on as it comes and not kept; its failure is answered to the page, which uploads again by itself |

A progress stream open on the old process ends when that process is killed; the page, asking
about its slice job, is told the slice job is unknown and submits again.

**The front server's own calls of the wider catalog** (stage 1 before other Onshape groups,
built): `slice_client.ask_json(client, method, path, body)` makes one with `again=True` and
gives the raw `200`; the slice service not answering, or answering `503` after the client's
own second try, is `SliceUnreachable`; its `404` is `NotOffered` (a slice service of before),
which every caller answers as `503` `front.slice_unreachable` with nothing written; any other
answer is a failure inside the front server. `settings_table_2` asks
`GET /settings-table?format=2` and takes a table not of format 2 (a slice service of before
serves format 1 whatever it is asked) as `NotOffered` too; `catalog_entries` and
`profiles_check` ask their routes. The pass-throughs answer through
`settings_table.pass_through` instead ([The catalog's pass-throughs](#the-catalogs-pass-throughs)).
The requests' timing (`requests_timing._SLICE_OPERATIONS`) names none of these routes, so the
slow-request and summary lines count them as `slice:other`.

### Tests

- The retry on a new connection (`tests/test_slice_client.py`, on httpx's `MockTransport`): a
  stopping answer and a failed connection are each tried once more on a new connection and
  the old set closed; a second stopping answer is passed on; two failed connections are
  `SliceUnreachable`; a request marked `again=False` is sent once and still renews the
  connections; an upload passed on as it comes is never sent twice; a call without `again`, or
  with one that is not a boolean, is refused; another refusal is not tried again; a stream
  open on a set given up is not cut. Which caller marks which request:
  `test_only_the_requests_safe_to_make_twice_are_tried_again_on_a_new_connection`
  (`tests/test_slices.py`).
- The stand-in for the slice service answers as [its contract](../contracts/slice-http-interface.md)
  says, its answers checked against the contract's examples, and lets a test put its events
  in an exact order; it records every request it receives (built:
  `tests/test_slice_standin.py`). Its `GET /log` reads `after` as the slice service's own
  route does: left out it is 0, any run of ASCII digits is taken with leading zeros dropped
  and one of more than 18 digits is past every line, and anything else is `400`
  `slice.bad_request` with the slice service's sentence; the joined suite runs the
  gathering against the real route.
- No request of the whole fast suite reaches the stand-in's cancel.
- The stand-in not answering gives `503` `front.slice_unreachable` on each request that
  calls it.

## The printer connector's debug mode (temporary)

For [the camera's calibration](../docs/specs/2026-12-22-printer-camera-design.md#the-debug-mode), and
taken out with it. `connector_debug.arm` gives the relay the public half of an Ed25519 key
derived (HKDF-SHA256, a purpose of its own) from the cookie key the settings give; without that
setting the relay's two debug routes answer `404`. `python -m penguin_front.connector_debug`,
run by [the hosting commands](../deploy/README.md#the-printer-connectors-debug-mode) with the
cookie key on its standard input, is the only code that signs (`tests/test_connector_debug.py`).

## Parts

Guide: [A part](README.md#a-part).
Contract: [`POST /api/parts`](../contracts/wizard-front-server.md#post-apiparts--upload-one-part).

The page uploads each part by itself, at the moment the user adds it, in one request: the
query parameter `units` (`mm` or `in`), the part's binary STL as the body with
`Content-Length`. The front server passes it to the slice service's `POST /parts?units=`
with the user key, and passes the answer back unchanged: `201` with the part's record, or
the slice service's refusal (`slice.part_too_detailed`, `slice.part_unreadable`,
`slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`,
`slice.part_too_large`, `slice.bad_units`), which the page shows on the Parts step as a
notification without adding the part. Neither the browser nor the front server ever changes
a part's bytes; only the slice service applies the scale. The slice service keeps a part
that passes in its **part store**, under the user key, the part's SHA-256 **hash** and its
units, for two hours after its last use. The front server keeps no copy.

- **Size.** At most 7,864,320 bytes (7.5 MB of 1,048,576 bytes, the plate configuration's
  `MAX_PART_BYTES`; the largest binary STL of its 157,284 triangles, 7,864,284 bytes, is
  36 bytes under it). A `Content-Length` over it, from 7,864,321 bytes, is refused `413`
  before the body is read, with the slice
  service's own report for that limit, `slice.part_too_detailed`, exactly as
  [examples/error-report-part-over-size.json](../contracts/examples/error-report-part-over-size.json)
  holds it; the slice service's suite asserts its own answer against the same file. No
  `Content-Length` is `400` `front.bad_request`.
- **Passed in pieces.** The body passes to the slice service in pieces of at most
  `PIECE_BYTES` (64 kB) and is never held whole by the front server's code, so its memory
  does not grow with the uploads under way. The web server, waitress, receives the whole
  body before the application runs, keeping a body over 512 kB in a temporary file rather
  than in memory; so "refused before the body is read" means before the front server reads
  it, and the slice service is never sent a byte of it.
- **A repeat.** The same bytes under the same units answer the same record and count as a
  use; nothing more is needed of the front server.
- **How fast.** Uploads are limited for each signed-in user; past the limit, `429`
  `front.too_many_requests` with `Retry-After`, a quiet retry. The figure, the builder's,
  is settled at 120 uploads a minute for each user (`PART_UPLOADS_PER_MINUTE`), enough for
  a part set of 25 parts uploaded again after a restart of the slice service with room to
  spare.

**As built** (`penguin_front.parts`, `penguin_front.ratelimit.RateLimit`): the checks run in
this order: signed in; the current group; `Content-Length` (none is `400`
`front.bad_request`, over the limit is the slice service's `413` report made by the front
server, `parts.over_size(length)`, whose `message` states the limit by the rule for sizes,
"larger than 7.5 MB" ([Error reports](#error-reports)), and whose `detail` gives the length
sent and equals the example's at 7,864,321); the limit on how fast; then the upload. The limit's window slides:
a user may make `PART_UPLOADS_PER_MINUTE` uploads in any sixty seconds of the front
server's clock; a refused request does not count; `Retry-After` is the whole seconds until
the oldest counted upload leaves the window, at least 1; the counts are in memory, so a
restart forgets them. `units` is passed exactly as the page sent it, or left out when the
page sent none, so the slice service gives `slice.bad_units`. A body that ends short of its
`Content-Length` is `400` `front.bad_request`. Each part accepted writes a line
`part_uploaded` (`user_key`, `group`, `sha256`, `units`, `bytes`, `triangles`, the number
of `warnings`); each refusal writes the `error` line every report writes.

**Open:** [Railway's limit on one request](README.md#railways-limit-on-one-request): build
the 7.5 MB limit; a lower limit has no fallback.

### Tests

- An uploaded part reaches the stand-in byte for byte with the cookie's user key and its
  `units`; the stand-in's record reaches the page unchanged, `201`.
- Each refusal of the stand-in reaches the page unchanged with its status.
- A `Content-Length` of 7,864,321 is refused `413` before any byte of the body is read
  (the stand-in receives nothing), with a body equal to
  [examples/error-report-part-over-size.json](../contracts/examples/error-report-part-over-size.json);
  a body of exactly 7,864,320 bytes reaches the slice service, and so does the largest
  binary STL of 157,284 triangles, which it keeps (built, item 20). No `Content-Length` is
  `400` `front.bad_request`.
- A part streamed through a stand-in that reads slowly does not raise the front server's
  memory by the part's size, measured by the bytes held in the pipe: a slice service of the
  test's that reads the upload piece by piece notes, after each piece, how far the front
  server has read ahead of it, which is never more than `PIECE_BYTES` (built).
- Past the limit on a fake clock, `429` `front.too_many_requests` with `Retry-After`; once
  the clock moves on, accepted.

Built: `tests/test_parts.py`.

## Submitting a plate configuration

Guide: [A plate configuration](README.md#a-plate-configuration),
[A plate configuration submitted twice](README.md#a-plate-configuration-submitted-twice),
[A plate configuration submitted while the slice service stops](README.md#a-plate-configuration-submitted-while-the-slice-service-stops).
Contract: [`POST /api/slices`](../contracts/wizard-front-server.md#post-apislices).

On the Preview step the page sends a **plate configuration** in its phase 2 form: each part
named by `sha256` and `units` with no files, the plate's `plate_id` and the submission's
`submission_id` ([the plate and the submission](../contracts/plate-configuration.md#the-plate-and-the-submission)),
the three profile names and the `overrides`. The front server passes it to the slice
service's `POST /slices` with the user key, and the slicing of it, a **slice job**, waits its
turn or runs in the slice container.

- **Size.** At most 1,048,576 bytes (1 MB, the plate configuration's
  `MAX_PLATE_CONFIGURATION_BYTES`, *proposed* there); a larger body is refused `413` before
  it is read, with the slice service's report for that limit, exactly as
  [examples/error-report-plate-configuration-over-size.json](../contracts/examples/error-report-plate-configuration-over-size.json)
  holds it, which both components' suites assert: a failure of the service, so the
  service's words, with the slice service's own sentence first in the `detail`.
- **The current group** is noted beside the slice job, for the log and for the sliced
  file's record. On acceptance the front server writes the slice job's record
  in the state bucket ([The records](#the-records-of-a-sliced-file)) with the group and the
  state `submitted`, so that a front server started later still knows the group; a write
  that fails is not an error for the page (it writes the line `slice_record_unwritten`), and
  the group is then kept in the following's memory only. The record is written only if the
  slice job has none, so a repeat never replaces a stored file's record.
- **The answer** is the contract's: `202` `{"slice": {"id", "plate_id", "submission_id",
  "progress"}}` made from the slice service's `202` (`job`, `plate_id`, `submission_id`,
  `progress`, `part_warnings`; [its example](../contracts/examples/slice-http/slice-accepted.json)). The
  slice service's refusals reach the page unchanged: `slice.part_missing` with
  `where.missing_parts` (the page uploads those parts again and submits again with the same
  `submission_id`), the plate's checks (`slice.bad_plate_configuration`,
  `slice.too_many_instances`, `slice.too_many_parts`, `slice.unknown_printer`,
  `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.part_too_large`,
  `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close`),
  **the busy answer** `slice.busy` (`503`, which the page shows and never retries by
  itself), and **the stopping answer** `slice.stopping` (`503`, `retryable` true), passed
  unchanged: the page shows the slice as waiting with the words that the slicer is
  restarting, and submits again by itself with the same `submission_id` for up to 300
  seconds. The front server holds no submission back for later and never turns
  `slice.stopping` into another answer.
- **Several slice jobs for one user.** Nothing limits a user's slice jobs; everyone shares
  the slice service's places (one running and four waiting, as it starts). The only slice job
  a submission replaces is the earlier unfinished slice job of the same plate (the same user
  key and `plate_id`), which the slice service ends, its last report `cancelled` with
  `cancel_reason` `replaced`. The front server does nothing for the replacement except
  follow both slice jobs to their ends.
- **A repeat.** The slice service recognises a repeat by the user key and `submission_id`
  and answers `202` with the first attempt's slice job; the front server passes the value
  in and the answer back, and has nothing of its own to remember.
- **No cancel.** A slice cannot be cancelled by hand; the front server offers no request for
  it. A user who no longer wants a slice changes the plate or leaves it to finish.
- **How fast.** Submissions are limited for each signed-in user; past the limit, `429`
  `front.too_many_requests` with `Retry-After`. The figure, the builder's, is settled at 30
  a minute for each user (`SUBMISSIONS_PER_MINUTE`).

Once accepted, the front server [follows](#following-slice-jobs-and-storing-sliced-files)
the slice job.

**As built** (`penguin_front.slices`): the checks run in this order: signed in; the current
group; a `Content-Length` over the limit (the slice service's `413` report made by the
front server, `slices.over_size`, equal to the example at 1,048,577); the limit on how fast,
with the same sliding window as uploads; then the body is read, and a body sent without
`Content-Length` is read no further than one byte past the limit and refused the same way
when longer. The body passes to the slice service unchanged, even when it is not JSON:
the slice service owns the plate configuration's form and answers
`slice.bad_plate_configuration`, so the front server never answers `front.bad_request` here.
A `202` whose body is not a slice job (no `job` of the id's form, no `progress` object) is
`500` `front.unexpected`. The answer's `progress` is the report as pages see it
(`Follower.as_pages_see`): a `done` report of a repeat is held back until its sliced file is
stored, as on the stream. The slice service's `part_warnings` are not in the answer, since
the contract's slice job has none; they reach the page in the summary. Each acceptance
writes a line `slice_submitted` (`user_key`, `group`, `slice`, `plate_id`, `submission_id`,
`state`, and `repeat`, true when the slice job was already followed; and from stage 1 before
other Onshape groups `process`, `filament_overrides`, the count of the plate's filament
changes, and the configuration's fields below).

**The configuration's ids** (stage 1 before other Onshape groups, built). The submit's body
may carry two top-level fields of the front server's own, `config_filament_id` and
`config_profile_id` (`slices.CONFIGURATION_IDS`), the ids of the configuration's filament and
profile the plate was made with. The front server removes them before the plate configuration
reaches the slice service, which refuses a field it does not list; a body holding neither is
passed byte for byte (`without_configuration_ids`). `configuration_names` then writes into
`slice_submitted` `config_filament_id`, `filament_name`, `config_profile_id`, `profile_name`
and `layers`, the names and the Layers taken from the Onshape group's merged configuration
(its stored differences held to the rules, else the built-in default), never from the page's
text; an id it does not find, a submit with neither id (a page of before) and a state bucket
that does not answer give `None` ids as sent and the names "name not known"
(`NAME_NOT_KNOWN`), with no Layers. The submit converts nothing: a format 1 document not yet
converted reads as the built-in default here. Tests: `tests/test_slices_configuration_ids.py`
(`test_a_submit_without_the_ids_is_passed_on_byte_for_byte` among them).

### Tests

- A plate configuration reaches the stand-in with the cookie's user key, unchanged; the
  answer has the contract's shape, with the stand-in's first progress report.
- `slice.part_missing` with `where.missing_parts`, each of the plate's refusals,
  `slice.busy` and `slice.stopping` reach the page unchanged with their statuses; the
  stopping answer is never `slice.busy` and never `front.slice_unreachable`.
- A body of 1,048,577 bytes is refused before it is read, with a body equal to the
  contract's example; 1,048,576 passes.
- Two submissions of one user with different `plate_id`s give two slice jobs, both
  followed; a later submission of the same plate leaves the earlier one followed to its
  `cancelled` report with `cancel_reason` `replaced`.
- A repeat with the same `submission_id` answers the first attempt's slice job, and the
  front server follows one slice job, not two.
- After acceptance the slice job's record holds the current group; a record already there
  is not replaced; a record that cannot be written is no error for the page.
- No request offered by the front server reaches the stand-in's cancel.
- Past the limit on a fake clock, `429` `front.too_many_requests` with `Retry-After`.

Built: `tests/test_slices.py`.

## Following slice jobs and storing sliced files

Guide: [The front server follows every slice job itself](README.md#the-front-server-follows-every-slice-job-itself).

**The front server follows every unfinished slice job itself**, page or no page: for each it
holds the slice service's progress stream (`GET /slices/<job>/events`, with the slice job's
user key). A slice job runs to its end through a refresh, a lost network or a closed laptop
lid, and the front server is what notices that it has ended and collects the result. Each
page's [progress stream](#progress-streams) is fed from the one stream the front server
holds, so three tabs watching one slice job cost the slice service one connection.

- **Each report once.** The front server passes each report on with its own `sequence` and
  drops a report whose `sequence` it has already passed (the slice service as built
  repeats its latest report every fifteen seconds on a quiet stream until phase 3).
- **A stream that closes** before a final report is reopened, with
  [the retry policy's waits](#retrying) (on the fake clock in tests). Only a stream that
  passes on a report past the last one passed on starts the waits afresh: one that opens and
  ends with nothing new, or fails after opening, waits longer each time, so the slice service
  is asked at most 12 times in any 60 seconds (`test_a_stream_that_opens_and_closes_with_nothing_new_keeps_the_waits_growing`,
  `test_a_done_report_whose_storing_faults_keeps_the_waits_growing`). A slice service
  that answers the slice job unknown (the slice container restarted, or the record expired)
  ends the following; the pages' streams are closed, and each page then learns
  `front.slice_unknown` and decides from the time it kept
  ([the contract](../contracts/wizard-front-server.md#asking-about-a-slice-job)).

**When a slice ends** with a `done` report, the front server holds that report back from
every page and:

1. fetches the sliced file (`GET /slices/<job>/file`) and its **summary**
   (`GET /slices/<job>/summary`: the predicted print time, the filament used, the layer
   count and the warnings, [the sliced file](../contracts/sliced-file.md#summary));
2. stores both in the state bucket under the user key and the slice job's id, with the time
   the slice ended and the group ([The records](#the-records-of-a-sliced-file));
3. tells the slice service they are stored (`DELETE /slices/<job>/file`), and the slice
   container deletes its own copy;
4. only then passes the `done` report to every page that is following, adding to it the
   field `sliced_file`, [the sliced file's details](#the-sliced-files-details-and-the-sliced-file).

```mermaid
sequenceDiagram
    participant S as slice service
    participant F as front server
    participant B as state bucket
    participant P as page
    S-->>F: done
    F->>S: fetch the sliced file and its summary
    F->>B: write the file, then its record
    F->>S: stored, delete your copy
    F-->>P: done, with the sliced file's details
```

- **Nothing half-written.** The file is written first and the record last, so a record
  always names a whole file; a fetch that fails partway writes no record and is tried again.
  The file passes from the slice service to the state bucket in pieces of at most
  `CHUNK_BYTES` (1 MB) and is never held whole in memory.
- **The state bucket not answering.** The front server keeps trying, with waits that grow;
  the slice container keeps its copy until told it is stored, and every page goes on seeing
  the slice job as running.
- **The slice container restarting before the file is stored** ends the following as
  above; that slice runs again when the page submits again.
- **At most 50 MB.** A sliced file larger than 52,428,800 bytes (50 MB of 1,048,576
  bytes, `MAX_SLICED_FILE_BYTES`: the contract's figure,
  [At most 50 MB](../contracts/sliced-file.md), and the slice service's name and figure,
  which the joined suite checks the two against) is not stored: the front server reads
  its `Content-Length`, and counts the bytes as they pass in case it lies, stops at the
  limit, still tells the slice service to delete its copy, writes the slice job's record as
  failed, and passes the `done` report to the pages as `failed`, with the same `sequence`
  and the error `front.sliced_file_too_large` ("This plate's sliced file would be larger
  than 50 MB.": the limit by the rule for sizes a user reads,
  [Sizes a user reads](../contracts/README.md#sizes-a-user-reads)). The slice service ends such a slice first,
  as `slice.output_too_large`, so this is a second defence. The plates measured so far gave
  0.08 to 14.1 MB ([the architecture](../docs/architecture.md#the-sliced-file)).

From then on the state bucket's copy is the one everything uses. The browser never stores a
sliced file, and no request takes one from a browser, so a printer only ever runs a file
the slice service made.

**As built** (`penguin_front.following.Follower`, one for the application, in its context
as `follower`):

- `follow(user_key, job, group)` starts a following on a background thread of its own, unless
  the slice job is followed already; `followed()` names the slice jobs followed;
  `subscribe(user_key, job, deliver)` gives a page's `deliver` every report pages are to
  see, then `None` when the following ends, and answers `None` for a slice job not followed
  for that user key; `latest(user_key, job)` is the latest report pages are to see;
  `as_pages_see(user_key, job, report)` turns a report the slice service gave elsewhere
  (the `202` of a submission) into what pages see, holding back a `done` until stored.
  `stop()` follows nothing more: each following ends at its next wait or when its stream
  next carries something; `join()` waits for the threads, for the tests. `whose(job)` is
  the user key a slice job is followed for (the `refused` line of an unknown slice job
  names another user's from it), and `states()` the latest `state` of each, for the
  once-a-minute line.
- **Who starts a following.** A submission ([Submitting](#submitting-a-plate-configuration)),
  and asking about a slice job, or opening its progress stream, when the slice service
  reports it not yet final and it is not followed (a front server started since it was
  submitted), with its record's group or else the current group. So a page that comes back
  after a restart of the front server has its slice job stored, before item 17 collects
  them all at start. The same holds at a deploy for a slice job submitted through the old
  front server after the new one collected: the old one follows nothing new, the page's
  progress stream there closes at once, and the page's next asking, which reaches the new
  one, starts its following there.
- **Only the newest front server starts a following.** `follow` reads the record of the
  newest front server (`newest.may_work("following")`) before it starts a new one, outside
  its lock, and starts none before this front server's claim, while it is stood down, or
  once it has been asked to stop (`halt`); the followings in progress go on to their ends, since they feed the pages
  still connected ([Two front servers at once](#two-front-servers-at-once)).
- **Each following has a thread of its own, counted among the 100.** The follower tells
  `on_count` the number followed whenever it changes, and the running server then serves
  with that many fewer request threads, never fewer than one ([Threads](#threads)). So a
  following never waits for a free request thread, and the process holds one set of
  threads to size and to watch.
- **What pages see while a `done` waits:** the slice service's report before it. A page
  that has none (it asks after the slice ended) is given `held_back(done)`: the `done`
  report as `running`, one `sequence` earlier.
- **Each step of storing is tried again from where it failed**, after the same growing
  waits: reading the slice job's record (a record already `stored` or `failed`, written by
  this front server before a restart or by an earlier one, is not fetched again: the slice
  service is told again that it is stored, since that front server may have stopped before
  its delete went out, and the record's final report then reaches the pages, with the line
  `sliced_file_already_stored` (`state`)), fetching the summary, fetching and writing the
  file, writing the record, telling the slice service. A summary or file the slice service
  answers `slice.unknown_job` ends the following as unknown. `slice.file_gone` (the copy
  gone without being stored: deleted, gone from the slice service's disk, or a front server
  stopped between a delete and its record) writes the line `sliced_file_lost` and the
  record `lost`, then ends the following; a write of it that fails is tried again from the
  start of storing. **A `stored` or `failed` record is never replaced by `lost`**
  (`_write_lost`): the record is read just before and `lost` written only if absent
  (`if_absent`) or unchanged since that read (`if_marker`); a write refused because the
  record changed is read again (`LOST_WRITE_TRIES`, 3, *proposed*, then the step waits and is
  tried again). This is the race of two front servers at a deploy
  ([Two front servers at once](#two-front-servers-at-once)): the other stored the file,
  wrote its record and told the slice service, which then answers this one
  `slice.file_gone`. Found `stored` or `failed`, the following writes
  `sliced_file_already_stored` and gives the pages the record's final report. A record of a
  format this front server cannot read is left as it is (`sliced_file_lost` with
  `recorded` false). From then on every ask about the slice job answers it unknown (`404`
  `front.slice_unknown`) without asking the slice service, so the page slices again by
  itself within its two hours ([Asking](#asking-about-a-slice-job)), rather than being told
  "running" for as long as the slice service remembers the slice job. A delete answered
  `slice.unknown_job` counts as done, since the slice service then holds no copy.
- **When the slice ended** (`slice_ended_at`) is the moment, on the front server's clock,
  that the `done` report first reached this following, to the second; a `done` handled
  again after a fault while storing keeps that moment. A stream opened again by a new
  following (a front server started later) takes it afresh. When the collector at start
  reaches a slice job a page's asking began following first, its `follow` with the slice
  service's `ended_at` replaces that moment, so long as the record is not yet written: the
  two hours count from when the slice really ended.
- **Over the limit:** `MAX_SLICED_FILE_BYTES` is in `penguin_front.sliced`; the `failed`
  record is written before the delete is sent, and is not written again when only the
  delete is tried again, so a front server stopped between the two leaves a `failed` record
  beside the slice service's copy, which the next one deletes. The `failed` report is the
  `done` report with `state` `failed` and `error` the front server's
  `front.sliced_file_too_large` report.
- **A fault of the front server's** while following or storing writes `following_failed`
  with its trace, and the stream is opened again after a wait; a `done` whose storing failed
  so is handled again when the stream gives it again.
- **The lines:** `slice_followed`; `slice_progress` on each change of `state` or `stage`
  (`state`, `stage`, `sequence`); `slice_stream_reopening` (`why`, `wait_s`);
  `slice_ended` for a `failed` or `cancelled` end (`state`, `cancel_reason`, the error's
  `code`); `slice_unknown`; `sliced_file_retry` (`step`, `why`, `wait_s`);
  `sliced_file_stored` (`size_bytes`, `stored_after_s`, the seconds from the slice's end to
  its storing); `sliced_file_already_stored` (`state`); `sliced_file_too_large`
  (`size_bytes`, `limit_bytes`); `sliced_file_lost`;
  `following_failed` (`trace`). Each carries `user_key`, `group` and `slice`.

### Retrying

The front server's three loops that try again after a failure (following a slice job,
storing a sliced file, collecting at start) wait as the one retry policy says
([the design of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md),
"Retrying: one policy"), from the figures of `penguin_front.retrying`, the one place they
are held: the first wait `FIRST_WAIT_S` (1 s), each next one `RATIO` (1.414) times the one
before, up to `CEILING_S` (60 s), each spread by up to `SPREAD` (a tenth) of itself either
way: 1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45, then 60 s for as long as the loop runs.
Each loop is inside PenguinSlicer and goes on until it succeeds or the front server stops;
none ends by itself. One failing request so makes at most `MOST_ATTEMPTS_A_MINUTE` (12)
attempts in any 60 s. `retrying.Waits` gives a loop its waits (`take`, and `reset` after a
success); the spread is drawn from `retrying.draw` (`random.random`), which the fast suite's
`conftest.py` sets to the middle so that a test moving the fake clock knows each wait.
`slice_stream_reopening`, `sliced_file_retry` and `slices_list_retry` carry the wait drawn,
to the millisecond, as `wait_s`. Tests: `tests/test_retrying.py` (the sequence, the spread,
the reset, at most 12 attempts in any minute), and the waits of each loop in
`tests/test_following.py` and `tests/test_collecting.py`.

The calls a pick makes to Onshape are not retried by the front server: each is made once in
a request, and the page's tries are the page's, but for the bill of materials, tried
`BOM_TRIES` (5) times on these waits
([A pick into a part](#a-pick-into-a-part)).

### The loop guard

A fail-safe below the retry policy at the one function that calls Onshape,
`onshape.Onshape.ask` (`_guarded`, before anything is sent): `retrying.LoopGuard` counts the
calls of one user (`GUARD_ONSHAPE_PER_USER`: 40 in any 10 s and 120 in any 60 s) and of one
page (`GUARD_ONSHAPE_PER_PAGE`: 100 in any 60 s), figures set against an allowance of 2,500
calls a year (honest peak: three first clicks at once, about 21 calls). The call past a ceiling
trips its key, which latches: a user stays refused `GUARD_USER_LATCH_S` (600 s), a page until
it reloads (a new page id), its refused calls neither made nor counted. A refused call is
`front.too_many_requests` with a `detail` saying the loop guard stopped calls until when, and
`Retry-After` the seconds left (300 for a page); the call that trips writes one line
`loop_guard_tripped` (`where` `onshape`, `scope` `user` or `page`, `step`, `count`, `until`, a
UTC time or "the page reloads", `user_key`, `page_id`). There is no ceiling across users. The calls to the slice service and to the buckets have no
one client function between them and are not guarded; printer delivery's connector is not
guarded either (its calls are not made through one function). Each trip is a Sentry error,
the front server's titled `Loop guard tripped: <where> (front server)` and the page's failure
report `loop_guard_tripped` titled `Loop guard tripped: <step> (page)`
([The sender to Sentry](#the-sender-to-sentry)); the report `panel` says so, in capitals,
under the page's heading. Tests:
`tests/test_loop_guard.py`.

### The records of a sliced file

The names and fields, within [the bucket interface](#the-bucket-interface)
(`penguin_front.sliced`, built):

- `sliced/<user_key>/<slice>.gcode.3mf`: the sliced file, byte for byte as the slice
  service gave it.
- `sliced/<user_key>/<slice>.json`: its record, of the kind `sliced_file`: `format` (1),
  `slice`, `group`, `state` (`submitted`, `stored`, `failed`, `lost` or, from the two-hour
  rule, `expired`), and as the state gives them `submitted_at`, `lost_at`, `file` (the sliced file's name, the
  summary's `file`), `size_bytes`, `summary` (the slice service's, unchanged),
  `slice_ended_at`, `stored_at`, `report` (the `done` report as passed to pages, without its
  `sliced_file`, which `sliced.final_report` makes afresh each time it is given, since
  `expires_in_s` counts from that moment; or the `failed` one), `expired_at` once
  `expired` (the record keeps its other fields), and from phase 5 `description` and
  `sha256` ([Running the relay](#running-the-relay-from-phase-5)), and `sent_under`, the ids of
  the other configurations it was sent in, absent until there is one. When the sliced file's
  last print ended is not kept here: the front server asks the relay
  (`slice_use`) each time it reckons expiry.

The record of a stored file is what lets the front server answer about a slice job after the
slice service has forgotten it. A `submitted` record whose slice job never ended `done`
(it failed, was replaced, or the slice service restarted) stays `submitted` until the sweep
([Two hours](#two-hours-the-sweep-and-the-backstop)) deletes it, once its slice job can no
longer be known: four hours after `submitted_at` (`SUBMITTED_RECORD_KEPT_S`, 14,400,
*proposed*: two hours, far longer than a slice job can wait and run, plus the slice
service's own two hours). A `lost` record is deleted by the sweep two hours after `lost_at`
(`LOST_RECORD_KEPT_S`, 7,200: by then the slice service, which remembers a slice job two
hours after it ends, answers it unknown by itself).

### Tests

With the stand-in for the slice service putting its events in an exact order, and a fake
clock:

- A slice job that ends with no page following has its sliced file and record in the state
  bucket under the user key and the slice job's id, with the time the slice ended and the
  group, and the stand-in received the delete after both were written.
- A page following a slice job receives `done` only after the stand-in received the delete,
  and the `done` carries `sliced_file`; until then it receives the last report before `done`.
- A report repeated with the same `sequence` reaches a page once.
- The stand-in's stream closing before a final report is reopened; the slice job answered
  unknown on reopening ends the following and closes the pages' streams.
- The stand-in failing mid-fetch leaves no record, and the fetch is tried again until it
  succeeds.
- The state bucket refusing writes: the front server keeps trying, never sends the delete,
  and a page asking sees the slice job running.
- A sliced file gone from the stand-in before it was stored writes the `lost` record before
  the pages' streams close, and a write of it that fails is tried again.
- A `stored` record written by another front server, just after this following's check or
  between its read for `lost` and the write, is never replaced by `lost`, and the pages get
  the stored `done` report (`test_a_stored_record_is_never_replaced_by_lost`, spec review
  M3); a `submitted` record is replaced; a record of a newer format is left; a record that
  keeps changing, or cannot be read, is tried again after a wait.
- An end time the collector gives a slice job already followed, before its record is
  written, is the one the record keeps.
- A stand-in giving a sliced file of 50 MB and one byte (the test may lower the limit)
  leaves nothing stored, writes the `failed` record before it sends the delete, and reaches the page as `failed` with
  `front.sliced_file_too_large` and the `done` report's `sequence`; one at the limit is
  stored. A `Content-Length` that understates the size is caught by the count (tested with
  no `Content-Length`, since an HTTP client reads no further than the length a header
  states).
- Three pages on one slice job make one connection to the stand-in.

Built: `tests/test_following.py`, where a page is a `deliver` the test gives `subscribe`;
the pages' own streams on it are in `tests/test_streams.py`.

## Asking about a slice job

Guide: [A page that comes back](README.md#a-page-that-comes-back).
Contract: [`GET /api/slices/<slice>`](../contracts/wizard-front-server.md#get-apislicesslice).

A page that has lost its state still has, in the browser's storage, the id of its plate's
slice job and the time it submitted it, and asks about it. The same request is the fallback
for a progress stream the hosts hold back. The answer is always the slice job's latest
progress report as the front server reckons it, `{"progress": …}`. The front server looks
in the state bucket first, then asks the slice service (`GET /slices/<job>`), which
remembers a slice job for two hours after it ends:

| Answer | Status | `progress` | When |
|---|---|---|---|
| Waiting or running | `200` | `state` `queued` (with `ahead`) or `running` | The slice service says so; also when the slice has ended but its sliced file is not yet stored |
| Finished | `200` | `state` `done`, with `sliced_file` | The record says `stored` and the file is not due |
| Ended in an error | `200` | `state` `failed`, with `error` | The slice service says so, or the record says `failed` (a sliced file over 50 MB) |
| Expired | `200` | `state` `failed`, with `error` `front.sliced_file_expired` | The sliced file was stored and is now due or gone: the record's `done` report turned `failed`, with `sequence` one more |
| Replaced | `200` | `state` `cancelled`, `cancel_reason` `replaced` | The slice service says so |
| Ended because the slice service was asked to stop | `200` | `state` `cancelled`, `cancel_reason` `shutdown` | The slice service says so; the page submits again by itself with a new `submission_id` |
| Unknown | `404` | none: `front.slice_unknown` | Neither the state bucket nor the slice service knows it, or it is another user's; or the record says `lost` (the slice ended but its sliced file was gone before it could be stored), so that the page slices again |

Asking about a sliced file that is due deletes it ([Two hours](#two-hours-the-sweep-and-the-backstop)).
To answer "expired" after the file is deleted, the record is kept, with `state` `expired`,
for a day more (*proposed*: `EXPIRED_RECORD_KEPT_S`, 86,400 s; the sweep then deletes it);
past that the answer is unknown, and the page, from the time it kept, knows the file has
expired. A state bucket that does not answer is `503` `front.state_bucket_unreachable`; a
slice service that does not answer, when the state bucket holds no record, is `503`
`front.slice_unreachable`.

**As built** (`penguin_front.asking`, `reckon(slice)`, the one answer `/summary`, `/file`
and the progress stream start from too):

- The checks, in order: signed in, the current group, the id's form (1 to 64 letters,
  digits, `-` and `_`; another is unknown before the state bucket or the slice service is
  asked), the record, then the slice service.
- A `stored` record whose file is due, or whose file is no longer in the state bucket
  (`sliced.file_present`, by listing its name), is expired at once: the file deleted, then
  the record turned `expired` with `expired_at`, the line `sliced_file_expired` (`by`
  `request`, `why` `due` or `gone`, `slice_ended_at`, `late_s`). A delete or write that
  fails writes `sliced_file_expire_failed` and leaves the record for the sweep; the answer
  is "expired" all the same, so the refusal is on time whatever the state bucket does.
- The expired report is `sliced.expired_report`: the record's `done` report with `state`
  `failed`, `sequence` one more and `error` `front.sliced_file_expired`.
- An `expired` record answers "expired" until `EXPIRED_RECORD_KEPT_S` after its
  `expired_at`, then unknown.
- A `lost` record answers unknown at once (`why` "its sliced file was lost before it was
  stored"), without asking the slice service and without starting a following.
- The slice service's answer: `200` with a report (a JSON object with a text `state` and a
  whole-number `sequence`; anything else is `500` `front.unexpected`) is passed through
  `Follower.as_pages_see`; `slice.unknown_job` is unknown; any other refusal of the slice
  service is passed unchanged with its status.
- A report not yet final for a slice job not followed starts its following
  ([Following](#following-slice-jobs-and-storing-sliced-files)), after the answer is
  reckoned.
- **Unknown** writes the line `refused` (`reason` `slice_unknown`, `why`, `user_key`,
  `group`, `slice`, `method`, `path`) beside the `error` line. The front server cannot tell
  another user's slice job from one that never was (the slice service answers both alike,
  and the records are filed under each user key), except one it follows itself for another
  user key, whose `why` then says "another user's slice job".

### Tests

One test for each row, the stand-in and the folder form set up for it on a fake clock,
including "waiting or running" for a slice that has ended and whose sliced file is not yet
stored, "expired" a day before and unknown a day after the record's extra day, "ended in an
error" for a record of a file over 50 MB, unknown for another user's slice job, and unknown
for a done slice job whose sliced file was lost (with its stream, summary and file). Also: the
state bucket not answering gives `front.state_bucket_unreachable`; the slice service not
answering with no record gives `front.slice_unreachable`, and with a stored record answers
"finished" without it. Built: `tests/test_asking.py`, where "finished" is
[the contract's example](../contracts/examples/wizard-front/slice-done.json) exactly, with
an id of another form, a file removed by hand, a delete that fails and a slice service
answer of the wrong shape besides.

## Progress streams

Guide: [Progress](README.md#progress).
Contract: [Progress streams](../contracts/wizard-front-server.md#progress-streams).

A **progress stream** is one connection on which the front server sends a job's progress
reports as server-sent events. `GET /api/slices/<slice>/events` answers `200`,
`Content-Type: text/event-stream`, then:

- first, an event `version` with the front server's version;
- second, the latest progress report at once, as an event `progress` whose `id` is the
  report's `sequence`, so a page that connects late or reconnects catches up in one event;
- then each new report as it happens, `done` only once the sliced file is stored and
  carrying `sliced_file`;
- a comment line (`: keep-alive`) at least every fifteen seconds while there is nothing to
  report (`PROGRESS_KEEPALIVE_S`, 15; *proposed* name), because Cloudflare closes a request
  after 125 seconds without data and Railway after five minutes; the page treats a stream
  that has carried nothing for 45 seconds as failed;
- after a final report (`done`, `failed`, `cancelled`) the front server closes the stream.
  Railway closes any request after fifteen minutes and every restart closes every stream;
  the page reopens a stream that closed before a final report.

**Refused before the stream starts,** with an ordinary JSON answer: `401`, `403`, `404`
`front.slice_unknown`, and `429` `front.too_many_streams` when the user already holds four
progress streams, on slice jobs and on delivery jobs together (`MAX_STREAMS_PER_USER`, 4;
*proposed* name). The count is the front server's, for each user key, in memory. A stream
whose page has gone is noticed when a keep-alive or a report fails to write, within fifteen
seconds; so that a page reconnecting at once is not refused on account of its own dropped
stream, a user **at the limit** who opens a stream on a job they already follow has their
oldest stream on that job closed before the new one is counted. Below the limit nothing is
closed, so that several tabs on one slice job (the guide's three tabs on one connection)
each keep their stream rather than closing each other's in turn. At the limit that turn
remains: a user with five tabs on one slice job not yet finished has each tab that reopens
close another's stream, which reopens in its turn, until the slice job ends; no tab is
refused, and each sees its reports, with a reconnection between them.

**As built** (`penguin_front.streams`): `Streams` holds the count (`open`, `close`, `held`,
`count`, `stop`), and each accepted stream is fed by `Follower.subscribe`; from phase 5 a
delivery job's stream is fed by the relay's `subscribe` and counted with them
([Running the relay](#running-the-relay-from-phase-5), "As built").

- The second event is `reckon`'s answer, or the following's latest report when that is
  newer; later reports are sent only with a `sequence` above the last sent, so a report
  the following gives again is not sent twice.
- A stream whose first report is already final (a slice job stored, failed, cancelled or
  expired) sends it and closes at once, and is never counted: a fifth tab on a finished
  slice job is answered.
- The fifteen seconds count from the last thing the stream sent, on the front server's
  clock, so that a wake that sends nothing does not put the comment line off.
- A stream is counted from its acceptance until its answer is closed: by its end, or by
  the web server when a write to a page that has gone fails (waitress closes the answer on
  `ClientDisconnected`), which is the moment it leaves the count.
- A `HEAD` is answered `200` with the stream's headers and holds nothing.
- `stop()`, at the stop of the running server, ends every stream and opens no more.
- The lines: `stream_opened` (`streams_held`) and `stream_closed` (`why`: `final`,
  `following_ended`, `replaced`, `stopping` or `page_gone`; `open_s`), each with
  `user_key`, `group` and `slice`. The refusal is the `error` line of
  `front.too_many_streams`.

**Open:** [whether progress arrives as it is sent](README.md#whether-progress-arrives-as-it-is-sent)
(phase 3; the fallback, the page asking `GET /api/slices/<slice>` every second or two, needs
nothing new of the front server); [the figures for users at once](README.md#the-figures-for-users-at-once)
(four streams for one user is the guide's proposal; build it as a constant); and
[the fifth progress stream](README.md#the-fifth-progress-stream) (what the page then shows
is the wizard's; the front server refuses it as above).

### Tests

On a fake clock:

- A stream's first event is `version` and its second the latest report; a stream opened
  after the slice job started gets the latest report as its second event.
- A stream with nothing to report sends a comment line when the clock moves fifteen seconds,
  and none before.
- A stream closes after a final report; `done` arrives only after the sliced file is stored
  and carries `sliced_file`.
- A fifth stream of one user, over slice jobs (and from phase 5, delivery jobs), is refused
  `429` `front.too_many_streams` before it starts; when one of the four closes, a new one is
  accepted; at the limit, a new stream of a user on a job they already follow closes their
  oldest on that job, and below it several streams on one job stay open.
- A stream on another user's slice job is refused `404` `front.slice_unknown`.
- A stream whose writer fails is removed from the user's count.

Built: `tests/test_streams.py`, where a page reads its stream on a thread of its own and
goes away by closing its answer; the stream of a stored slice job is checked against
[the contract's example](../contracts/examples/wizard-front/slice-events.txt).

## The sliced file's details and the sliced file

Guide: [How long a sliced file lives](README.md#how-long-a-sliced-file-lives),
[Telling the page when a sliced file expires](README.md#telling-the-page-when-a-sliced-file-expires).
Contract: [The sliced file](../contracts/wizard-front-server.md#the-sliced-file).

**The sliced file's details** are the contract's object: `slice`, `file` (the sliced file's
name), `size_bytes`, `summary` (unchanged), `slice_ended_at`, `expires_at` (the moment the
front server will refuse it, as the front server reckons it; `null` while a delivery job
that uses it has not ended) and `expires_in_s` (the seconds from this answer to
`expires_at`, so the page counts on its own clock). They are carried by the `done` report as
`sliced_file` and answered by `GET /api/slices/<slice>/summary`, and from phase 5 again in
a delivery job's final report and in `GET /api/printer/mine`, since a print's end moves the
moment.

- **`GET /api/slices/<slice>/summary`**: `200` `{"sliced_file": …}`; `409`
  `front.sliced_file_not_ready` while the slice job has not finished or its sliced file is
  not yet stored; `410` `front.sliced_file_expired` once it is due or has gone from the state
  bucket by any means; `404` `front.slice_unknown` for one not known or another user's.
- **`GET /api/slices/<slice>/file`**: `200`, `Content-Type: application/octet-stream`,
  `Content-Length`, `Content-Disposition: attachment; filename="<file>"`, read from the state
  bucket and passed through in pieces (*proposed*), never held whole; the same refusals as
  `/summary`. The current group may come in the query (`?group=<id>`), so that a plain link
  downloads the file. A fetch cut off is fetched again from the start. With `?as=printer`, the file the
  printer takes: when the summary's `printer_file` is `gcode`, `Metadata/plate_1.gcode` out of the
  sliced file as `text/x.gcode`, its name without `.3mf` (`asking._Gcode`).

The page fetches the file for the Preview step and for Download; from phase 5 the relay
hands it to the connector ([Running the relay](#running-the-relay-from-phase-5)). Each serving
writes a log line.

**A sliced file is asked for by its slice job alone, never by its plate.** No request names a
plate; each slice job's file and record are kept under its own id (`sliced/<user_key>/<slice>`),
so two slice jobs of one plate each answer their own file and details, a slice job a later one
of the same plate replaced answers `409` `front.sliced_file_not_ready` whatever the later one
stored, and a send hands the relay the file of the slice job it names. Which slice job is the
plate's as it now stands is the wizard's to know (the wizard's
[A sliced plate is the plate as it stands](../wizard/README-details.md#a-sliced-plate-is-the-plate-as-it-stands));
the front server never answers a page with the file of an earlier plate configuration in
place of the one it asked for (phase 2 review, item 22; `tests/test_no_old_sliced_file.py`,
`tests/test_printer_send.py`).

**As built** (`penguin_front.asking`, `summary` and `file`, on `reckon`):

- A slice job with no sliced file that will ever be stored (one failed, a `failed` record
  of a file over 50 MB, one cancelled) is `409` `front.sliced_file_not_ready`, as one not
  yet stored is: the page asks for neither in honest use.
- `/file` reads the state bucket's copy in its pieces (at most `CHUNK_BYTES`) and passes
  each on as it is read; `Content-Length` is the stored file's size. A file gone between the
  check and the read is expired as `reckon` expires one. The name in `Content-Disposition`
  is the record's `file` when it is made only of letters, digits, `.`, `+`, `-` and `_` (as
  [the sliced file's name](../contracts/sliced-file.md#name) always is), and otherwise
  `<slice>.gcode.3mf`, so no name can break the header.
- The line `sliced_file_served` (`size_bytes`, `sent_bytes`, `whole`), written when the
  answer is closed, so a fetch cut off shows as not whole.

### Tests

- The details of a stored file have every field, and `expires_in_s` is `expires_at` less the
  fake clock's now.
- `/summary` and `/file` each answer `409` `front.sliced_file_not_ready` for a slice job
  still running and for one ended but not yet stored, `410` `front.sliced_file_expired` for
  one due and for one whose file was removed from the folder by hand, and `404`
  `front.slice_unknown` for another user's.
- `/file` serves the state bucket's copy, byte for byte, after the stand-in has deleted its
  own, with the contract's headers; with the group in the query alone it is served.
- A file larger than the tests' memory chunk passes through without being held whole
  (*proposed*).

Built: `tests/test_sliced_file.py`, where the details are
[the contract's example](../contracts/examples/wizard-front/slice-summary.json) exactly.

## Two hours, the sweep, and the backstop

Guide: [The rule](README.md#the-rule),
[Why R2's own rule cannot do this alone](README.md#why-r2s-own-rule-cannot-do-this-alone).

**The rule.** A sliced file can be previewed, downloaded, sent to the printer, and sent again
after a print, until two hours after its slice ended or two hours after its last print
ended, whichever is later (`SLICED_FILE_KEPT_S`, 7,200 s; *proposed* name). Before phase 5
nothing is printed, so two hours after the slice ended is the whole rule. A sliced file is
**due** once both limits have passed; one that a delivery job not yet ended uses is never
due, and its two hours count from the moment that print ends.

The front server enforces it itself, in three ways:

- **It refuses a sliced file that is due** with `front.sliced_file_expired`, and deletes it
  (the file; the record turns `expired`).
- **It sweeps.** At a regular interval it deletes every sliced file that is due, so a file
  nobody asks for again is still gone on time. The interval, the builder's, is settled at
  ten minutes (`SWEEP_INTERVAL_S` 600); it bounds only how long past its due time an
  unasked-for file can exist, since a file somebody asks for is refused exactly on time.
  The sweep lists `sliced/` through [the bucket interface](#the-bucket-interface) and reads
  the records; it also deletes records `expired` for longer than `EXPIRED_RECORD_KEPT_S`
  (a day), `submitted` records older than `SUBMITTED_RECORD_KEPT_S` (four hours), `failed`
  records older than `FAILED_RECORD_KEPT_S` from their slice's end (a day and two hours,
  *proposed*: as long as a stored file and its `expired` record together), `lost` records
  older than `LOST_RECORD_KEPT_S` from their `lost_at` (two hours), each with any
  sliced file beside it, and a sliced file with no record two hours after it was stored. A
  front server stopped between storing a sliced file and writing its `stored` record leaves
  the file beside the `submitted` record its submission wrote, and the sweep deletes the
  two together four hours after the submission. A file with no record at all arises only
  when the `submitted` record was never written (`slice_record_unwritten`), or when a
  following started by asking or by a stream ([Asking about a slice
  job](#asking-about-a-slice-job)) found no record.
- **From phase 5, a sliced file whose print is under way is kept.** A delivery job's record
  names the sliced file it used, by the user key and slice job id it is stored under, and
  records when the delivery job ended
  ([printer delivery's details](../delivery/README-details.md#the-records-of-delivery-jobs)).
  Wherever the front server reckons a sliced file's expiry for itself (the details, the
  send's own check, the sweep) it first asks `relay.slice_use(<configuration>, slice)` for the
  record's `group` and each of its `sent_under`, and takes the uses together (`live` when any
  is, the latest `last_ended_at`)
  ([the contract](../contracts/relay-caller.md#what-the-front-server-asks-of-the-relay-for-itself)):
  a sliced file whose use is `live` is never due, and otherwise its two hours count from the
  later of its slice's end and `last_ended_at`. A `StoreUnavailable` from `slice_use` counts
  as not due. The sliced file's record keeps no time of a print; the front server reads no
  delivery job's record itself.

**The backstop at R2.** R2's own rule for deleting old files counts in whole days, removes a
file typically within 24 hours after it falls due, and counts from when a file was stored,
knowing nothing of prints. So it is only a backstop for a file the front server failed to
delete, set at **three days** on the sliced files (*proposed*: an R2 lifecycle rule on
`sliced/`, set by the owner at R2 in phase 3 and written in the repository's procedure).
Three, because the file must still be there two hours after the longest print ends.

**A send stores the sliced file afresh** (phase 5). Each send that is not a repeat copies
the file onto itself (*proposed*: R2 counts that as a new store), so R2's three days run from
the last send; a repeat (the send's check found `slice_use` `live`) stores nothing
([the contract](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send)). A
print that runs longer than about three days from its send loses its sliced file to the
backstop (the print is not affected; sending the plate again then means slicing it again),
and a file the front server failed to delete can rest at R2 for up to about four days after
it was last stored, in a private bucket (both accepted). A send whose sliced file has gone,
deleted by the rule, by the backstop or otherwise, is answered `410`
`front.sliced_file_expired`: the plate must be sliced again.

**As built** (`penguin_front.sliced`: `due`, `expire`, `expired_report` and the figures;
`penguin_front.sweep.Sweeper`; `penguin_front.every.Every`, the loop on the front server's
clock):

- A sliced file is due when the front server's clock reaches `slice_ended_at` plus
  `SLICED_FILE_KEPT_S`: served one second before, refused at that second.
- **From phase 5** (`penguin_front.keeping`): `Keeping.use(record)` asks
  `relay.slice_use` for the record's `group` and each of its `sent_under` and gives one `Use`
  (`live`, `last_ended_at`, `known`); without a relay, or for a record with no group, it asks nothing and the rule is
  phase 2's. `sliced.expires(record, use)` is the later of the slice's end and
  `last_ended_at`, plus `SLICED_FILE_KEPT_S`, or None while `live` or not `known` (a
  `StoreUnavailable`, written as `slice_use_failed`), which is never due and whose details
  carry `expires_at` and `expires_in_s` `null`. It is asked by `asking.reckon` for every
  `stored` record (so by the details, the `done` report, `/file`, a progress stream and the
  send), by the following for a record stored before it began, and by the sweep only for a
  file its slice's two hours already make due. `sliced_file_expired` carries
  `last_print_ended_at`, and the expired report's `detail` names the last print's end or
  "was never printed". The sentence of `front.sliced_file_expired` is phase 5's in every
  answer.
- The running server starts the sweep (`server.serve`): once at start, so a file that fell
  due while the front server was down goes at once, then every `SWEEP_INTERVAL_S`. An
  application built for a test sweeps only when the test calls `sweep()`.
- **Abandoned writes.** Each sweep, the one at start included, first removes from the
  state bucket and the log bucket (`remove_abandoned`, [the bucket
  interface](#the-bucket-interface)) the writes abandoned `ABANDONED_WRITE_S` (600 s,
  *proposed*: far longer than writing a 50 MB file takes, short beside the two hours) ago or
  more: a front server stopped or killed while it stored a sliced file leaves part of it in
  a temporary file no listing shows, which would otherwise stay for ever. The lines:
  `abandoned_writes_removed` (`bucket` `state` or `log`, `count`, `bytes`, the first twenty
  `names`), and `abandoned_writes_failed` (`bucket`, `why`) when a bucket cannot be walked;
  the sweep goes on. So a part of a sliced file cut short is gone within twenty minutes of
  the next start. The stop also lets a storing under way finish first, for a bounded time
  ([Stopping](#stopping)).
- **The log folder's ninety days and size.** On one machine each sweep then holds the log
  folder to ninety days and 5 GB
  ([The log folder's ninety days and size](#the-log-folders-ninety-days-and-size)).
- A slice job the front server follows is left alone, since its storing may be under way;
  so is a record this front server cannot read (a newer format, no format, not a JSON
  object), with its `record_unreadable` line at every sweep, and any name it does not
  make (`sliced/<user_key>/<slice>.json` and `.gcode.3mf` only; a folder at such a name
  holds names of another form and is passed over).
- A record of a format the front server reads but with a field missing or malformed (no
  `slice_ended_at` on a `stored` record, a `slice_ended_at` of a `stored` or `failed`
  record or a `submitted_at` or `expired_at` that is not an RFC 3339 time (a list, a
  number, a year past 9999), a `state` that is a list or an object, a due record with no
  `slice`) is
  counted `failed` and written as `sweep_item_failed` with `why`
  `the record is malformed: <the fault>`; the record and its file are left as they are,
  and fail the same way at every sweep until somebody looks. The sweep goes on to every
  other file.
- The lines: `sliced_file_expired` (`by` `sweep`); `sliced_record_deleted` (`state`,
  `age_s`); `sliced_file_deleted` (`why` `no record`, `size_bytes`); `sweep_item_failed`
  for a file that cannot be deleted, which the next sweep tries again, or a malformed
  record; `sweep_failed` when
  the listing fails; and at the end of each sweep `sweep` with its counts (`checked`,
  `files_expired`, `records_deleted`, `files_deleted`, `failed`). A fault inside a loop
  writes `loop_failed` (`loop`, `trace`) and the loop goes on.
- The group on these lines: a sweep serves no request, so it has no current group, and its
  lines carry the record's `group` (the one the slice was submitted under).
  `sweep_item_failed` carries it once the record has been read and `null` before, or for a
  file with no record; `sliced_file_deleted` deletes a file that has no record, so it
  carries none. The lines of a request (`sliced_file_served`, `stream_opened`,
  `stream_closed`, and `refused` with `reason` `slice_unknown`) carry the request's current
  group.

### Tests

All on a fake clock; none waits. Built: `tests/test_two_hours.py`, with the phase 2 tests
below and the records the sweep deletes besides; `tests/test_keeping.py` (the phase 5 rule
in the details, a request, the sweep and the sliced files the relay reads),
`tests/test_following.py` (a record stored before its following began, while a print uses
it) and `tests/test_printer_send.py` (the send's checks and storing afresh), with every
phase 5 test below but the R2 form's check of the new upload time, which is phase 3's.

- A sliced file one second under two hours after its slice ended is served; at two hours,
  never printed, it is refused `410` `front.sliced_file_expired`, deleted, and asking about
  its slice job answers "expired".
- The sweep deletes a file that fell due and leaves one that has not; a restarted front
  server's sweep finds a file stored before the restart; an `expired` record past its extra
  day is deleted.
- A sliced file whose delivery job ended five hours after its slice is served one hour after
  that delivery job ended, and refused and deleted two hours after it; `expires_at` moved
  with the end (phase 5).
- A sliced file used by a delivery job not yet ended is kept past two hours after its slice,
  its `expires_at` is `null`, and it is served to the connector (phase 5).
- A send stores the sliced file afresh: the folder form records a new store time, and the R2
  form's suite checks the object's new upload time (phase 5). A send while `slice_use` is
  `live` writes nothing to the state bucket and still reaches `send` (phase 5).
- A send whose sliced file is gone is answered `410` `front.sliced_file_expired` (phase 5).

## The configuration

Guide: [The configuration](README.md#the-configuration).
Contract: [the configuration](../contracts/configuration.md) and its
[format 2](../contracts/configuration.md#format-2-an-onshape-groups-differences),
[`GET /api/configuration`](../contracts/wizard-front-server.md#get-apiconfiguration--read-it),
[`PUT /api/configuration`](../contracts/wizard-front-server.md#put-apiconfiguration--write-it),
[the configuration format 2, its history and the catalog](../contracts/wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog).
Design: [editing an Onshape group's configuration](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md).

An Onshape group's **configuration** is the settings everyone in the Onshape group shares. It
holds no secret. The state bucket holds it in two forms, each read whole and written whole:

- **Format 1**, `config/<group id>.json`: the whole document as pages of before read it.
  Never written by this release or any later one. It is read as it is for a page of before
  (a `GET` without `shape=new`), and read once to start an Onshape group's differences
  ([The conversion of format 1](#the-conversion-of-format-1)).
- **Format 2**, `config-2/<group id>.json`, kind `configuration`, format 2 in
  `records.FORMATS`: the Onshape group's **differences** from the **built-in default**. Read
  only with `shape=new`; written only by a save or by the conversion.

**Format 1, for pages of before.** Its fields are the contract's: `format`, `printer`,
`upload_units`, `filaments` (each `name`, `colour`, `profiles`, each profile `name`,
`purpose`, `printer`, `filament`, `process`, `overrides`), and `note`.
`GET /api/configuration` without `shape=new` answers exactly as before, never reading
`config-2/`: `configuration`, `source` (`"group"` or `"default"`), `name` (the Onshape
group's name, or `"PenguinSlicer default"`) and `revision` (the state bucket's marker of the
saved document as it stands, invalid or not, or `null` when there is none). **The front
server never gives the wizard a configuration it cannot use:**

- A group with no saved document gets the **built-in default**,
  [examples/configuration-default.json](../contracts/examples/configuration-default.json),
  which names the Bambu Lab H2S with the 0.6 mm High Flow nozzle, reads uploaded files in
  millimetres (`upload_units` `"mm"`), offers three filaments, PETG with four profiles
  for kinds of part (Structural, Pulley, Mount, Draft), PLA with one, and G-Flex PETG with
  one (Standard, on the filament profile `Polymaker G-Flex PETG @BBL H2S` with PETG
  Structural's process profile and overrides), and turns
  supports on in every profile (`enable_support` `"1"` in each profile's `overrides`, held by
  the slice service's `tests/test_configuration_profiles.py`).
- A group whose saved document is invalid, by the six rules of
  [When a document is invalid](../contracts/configuration.md#when-a-document-is-invalid)
  (larger than 256 kB, 262,144 bytes, *proposed* there; not a JSON object; an unknown `format`; a missing or
  unlisted field; a wrong type or a broken rule; a profile's `printer` not the document's; an
  override not a string), gets the built-in default in its place, with `source`
  `"default"`. The saved file is left untouched, and the front server writes an error line
  to the log naming the group, the first rule broken and the path of the field
  (`filaments[1].profiles[0].purpose`). It is never an error for the page.
- The front server does not check the Orca names against the profile catalog or the
  overrides against the table of settings; the slice service does, when a plate
  configuration arrives.

**Format 1 is never written.** A `PUT /api/configuration` whose body holds `configuration`
and no `differences` (a page of before's write) is `422` `front.configuration_invalid` by
rule 2 at the path `format`, "format 1 is not a format this server writes", and nothing is
written; `config/<group id>.json` changes only by hand, through Cloudflare's console,
following [the annotated example](../contracts/configuration.md#an-annotated-example-for-writing-one-by-hand).

**A format the page asks for.** A page states which format it reads, and the front server
keeps no table of versions: `shape=new` asks for format 2, and a request without it is
answered format 1 ([the contract](../contracts/wizard-front-server.md#a-page-loaded-before-a-deploy)).
The routes kept in that form for pages of before are counted for their retirement
([Routes kept for pages of before](#routes-kept-for-pages-of-before)).

**Open:** [a configuration that names a profile the catalog has lost](README.md#a-configuration-that-names-a-profile-the-catalog-has-lost),
settled at the first Orca upgrade; build no comparison.

**As built, format 1** (`penguin_front.configuration`, `parse`): the built-in default of
format 1 is `penguin_front/default_configuration.json`, the contract's example file byte for
byte; the conversion compares with it (`DEFAULT_1`). A
saved document over `MAX_CONFIGURATION_BYTES` (262,144) is not read. The line for an invalid
one is `configuration_invalid` (`group`, `user_key`, `rule` 1 to 6, `path`, empty for the
whole document, `why` in plain words, `revision`). Bytes nested deeper than Python's
reader goes (it raises `RecursionError`) are rule 1's "not JSON". A field's name is shown cut to 200 characters in a
`path`, a `why` and an answer, and a wrong `format` by its kind or as JSON cut to 40. The
first rule broken is the lowest number broken, and within it the first mistake the checks
meet. The checks run in a fixed order of fields, not in the document's order: in each
object the fields missing (by name) before the fields not listed (in the document's order);
then the document's `printer`, `upload_units`, `note` and `filaments`; each filament's
`name`, `colour`, `note` and `profiles`; each profile's `name`, `purpose`, `printer`,
`filament`, `process`, `note` and `overrides`; filaments and profiles in their lists'
order. So a document whose `note` is too long and whose `upload_units` is `"cm"` is named at
`upload_units`, whichever comes first in it. The rules are those
of the contract and no more: a `note` is text of at most 2,000 characters, a colour's
hexadecimal digits may be of either case, names are compared exactly. A state bucket that
fails is `503` `front.state_bucket_unreachable`.

### Format 2: the built-in default and the merge

Built (stage 1 before other Onshape groups, Thu 2026-12-17). Contract:
[format 2, an Onshape group's differences](../contracts/configuration.md#format-2-an-onshape-groups-differences).

**The built-in default** of format 2 is `penguin_front/default_configuration_2.json`, equal to
[examples/configuration-default-2.json](../contracts/examples/configuration-default-2.json)
(`tests/test_default_configuration_2.py`), read once at start (`configuration_merge.DEFAULT_2`).
Its ids are `dpetg`, `dpla`, `dgflex` and the profiles `dpetgstruct`, `dpetgpulley`,
`dpetgmount`, `dpetgdraft`, `dplastd`, `dgflexstd`: each begins with `d` and is never 8
characters long, so it never meets an id the page or the conversion makes, which are exactly
8. Each profile writes `filament_overrides` (`{}` when empty). Its `default_version` is
derived from `changes` (`default_version_of`: the last item's `at` and the count of items,
`2026-12-14.1`), and a fast test recomputes it. Its printer type and nozzle, for a plate of an
Onshape group with no printer and none for download, is `DEFAULT_PRINTER`, the H2S with the
0.6 mm High Flow nozzle.

**The differences** are the Onshape group's changes to the built-in default, by id:
`upload_units` when it differs, `download_printers`, and `filaments` with `added`, `removed`
and `changed` (each optional, left out meaning none), and `saved`, written by the front server
at every save. `configuration_formats.parse_differences(raw)` holds them to the rules 1 to 4,
6 and 7 to 12 of the contract and gives the differences and `None`, or `None` and the first
rule broken (`Broken(rule, path, why)`). Where the rules overlap:

- a missing `id` is rule 7 and a missing `layers` of an added profile rule 9, never rule 3; a
  field not listed is rule 11, but inside `saved` rule 12 and inside a `download_printers`
  entry rule 8, a missing field of those two objects likewise;
- the printer type of a `download_printers` entry (rule 8, two entries of one printer type)
  is the name of Orca's printer profile before its " <size> nozzle" ending (`model_of`);
- only a changed entry's `overrides` or `filament_overrides` may map a name, or one flow, to
  null (removing the built-in default's change of it); an added entry may not (rules 6 and 10);
- a plain string for a setting Orca keeps for each nozzle flow (rule 10) and a setting that
  follows the nozzle in `overrides` are not refused here but by the slice service's check at a
  save: the front server reads no table of settings at a save.

**The merge** (`configuration_merge.merged(default, differences)`, in the front server only;
the wizard never merges) starts from the built-in default's filaments, drops the ids in
`removed`, applies `changed` at the grain of a field (`overrides` and `filament_overrides`
name by name, a per-flow value flow by flow, null removing), adds `added`, brings back an
entry of `dropped` the differences still use, marked `no_longer_offered`, settles names in one
place (of two of one name, the one holding no differences is left out; when both hold
differences the built-in default's shows with `display_suffix` " (PenguinSlicer)"), and sorts
the filaments by name after Unicode case folding (`sort_key`); a filament's profiles keep the
built-in default's order, the Onshape group's added ones after. Every merged profile carries
`overrides` and `filament_overrides` (`{}` when empty), as the contract's merged example does.
`merged` takes differences already held to the rules and never raises: every caller holds
stored differences to the rules with `parse_differences` first, and differences that break
one count as none.

### Reading format 2

`GET /api/configuration?shape=new` answers `configuration` (the merged configuration),
`differences` (the stored ones, the converted ones, or `null`), `default_version`, `name`
(always the Onshape group's name, never "PenguinSlicer default"), `revision` (the marker of
`config-2/<group id>.json`, or `null`) and `unusable`. `configuration.current` reads, in
order: `config-2/<group id>.json` held to the rules; else a valid `config/<group id>.json`
turned into differences and written ([The conversion of format 1](#the-conversion-of-format-1));
else no differences. Stored differences that break a rule (rule 4's no filament or a filament
with no profile held on their merged configuration, `configuration_formats.merged_problem`),
or a format 1 document that does, are **unusable**: the answer is the built-in default alone with `unusable`
`{"why": "<the reason> (rule N)"}` (`why_unusable`), the stored file is left as it is, and
the line `configuration_invalid` (`group`, `user_key`, `rule`, `path`, `why`, `revision`) is
written. A document over 262,144 bytes is not read (rule 1). A state bucket that fails is `503`
`front.state_bucket_unreachable`.

### The conversion of format 1

At the first `shape=new` read of an Onshape group with a valid `config/<group id>.json` and no
`config-2/<group id>.json`, the front server turns the document into differences
(`configuration_formats.conversion`) and writes them at once with `if_absent`. A lost race
reads the winner's differences. Nothing is written back to `config/`, no history entry is
written, and nothing converts back. The written `config-2/<group id>.json` is its record; its
one line, `configuration_converted_left_out` (`group`, `revision`, `left_out`, each item
`{"filament", "profile", "why"}`, `profile` null for a whole filament), is written only when
it left something out, an error to Sentry. A save sent before any read converts the same way
([Saving](#saving), step 2).

**What it asks the slice service** (`configuration._convert`): `GET /settings-table?format=2`
for the catalog's printers, then `POST /catalog/entries` with the one printer type and nozzle
the document names (`target`), no filament, and the document's `process` names in document
order as `process_names` (`catalog_request`), each once. A `process` longer than 120
characters, or past the 100 names the route takes (`MAX_PROCESS_NAME_CHARS`,
`MAX_PROCESS_NAMES`), is never sent and is read as one the catalog lacks, so a hand-written
document never fails its read for ever. A slice service that does not answer, one that is
stopping (`503`) and one of before (`404`, or a table of format 1) are answered `503`
`front.slice_unreachable` with nothing written; the page retries.

**The rules it applies**, as the editing design's details give them, with what was settled
while building:

- `printer` becomes `download_printers`: none for the built-in default's printer profile or
  one the catalog lacks; else one entry, `high_flow`, but `standard` for a 0.2 mm nozzle or a
  model with one flow.
- Each profile's `process` becomes a Layers word on that printer type and nozzle: the word
  whose row of the table of layers names exactly those Orca print settings, an exact set
  preferring Medium, then Thin, then Thick (so a set that is both Thin and Medium converts to
  Medium); else the word whose set's layer height is nearest, a tie to Medium. `overrides`
  gains every value in which the named Orca print settings differ from the word's, but for
  the settings that follow the nozzle (`follows_nozzle` in the format 2 table); a user's own
  override of any name is kept as it was, so the profile slices as before. A `process` the
  catalog lacks gives `medium` and no added override.
- A filament whose profiles name filament profiles of two catalog filaments is split into one
  filament per catalog filament, the later ones named "<name> 2", "<name> 3"; the colour and a
  top-level `note` are dropped.
- Compared with today's format 1 default file (`DEFAULT_1`): name by name for `overrides`,
  field by field for `purpose`, by the `process` string for `layers`; the format 1 default's
  filament is found by the old filament's name, else by the matched default filament's name.
  A field equal to that file is no difference. A filament matching a built-in default filament
  by `name` and `catalog_filament` is a `changed` entry of that id, its profiles matched by
  name; every other is `added`, with an id derived as the first 8 characters of a base-32
  SHA-256 of `"f\n" + name` (or `"p\n" + profile name`), a collision broken by a digit
  (`derived_id`). Notes of matched items are dropped; an added item keeps its note. A built-in
  default filament or profile the old document lacks is not put in `removed`.
- **G-Flex PETG's own filament profile** (`OWN_FILAMENT_PROFILES`): a format 1 filament whose
  profiles name `Polymaker G-Flex PETG @BBL H2S` matches `dgflex` whatever its name (a
  different name becomes a changed `name`) and is never `added`; a profile added under it
  carries `dgflexstd`'s `filament_overrides`, so it slices as before.

**Its result is always valid** (`conversion_problem`: `parse_differences` on the bytes stored,
the 262,144-byte limit with it, and `merged_problem` on the merged configuration). Format 1
asks less than format 2, so where a valid format 1 document would give differences that break
a rule, these rules apply, in order, and the stored document never reads as unusable later:

- a split filament's later names take the next number free among every filament name of the
  document and the split names given before ("A" split beside a filament "A 2" gives "A 3"),
  the name cut so that it and its number fit in 40 characters;
- a catalog filament longer than 80 characters (a profile's `filament` before `" @"`) is cut
  to 80, and reads as lost where the catalog has no such name;
- a profile whose `filament` names no catalog filament (empty, or beginning `" @"`) is left
  out (`why` "its filament profile names no catalog filament"), and a filament left with no
  profile with it;
- then, while the result still breaks a rule (above all its size: each converted profile
  gains the values its set carries), the last added filament, else the last changed one, is
  left out (`why` "the converted configuration broke rule N: …").

`front/tests/test_configuration_conversion_valid.py` feeds the conversion 300 documents
generated from format 1's rules on fixed seeds, with the extremes of each, and the largest
documents with heavy sets, asserting each result passes; and shows a read after converting the
review's shapes never answering `unusable`.

**Proven, and believed.** Today's default file converts to no differences, and every built-in
default profile, converted, slices to G-code equal to `main`'s but for the lines naming
profiles on the H2S with the 0.6 mm High Flow nozzle (the slice service's real-Orca
`tests_orca/test_converted_default_profiles_slice_as_before.py`); G-Flex PETG's summary now
names the filament profile "Generic PETG" where it named "Polymaker G-Flex PETG", with the
same `filament_id` PMPE20, so a send's choice of spool is unchanged. The first conversion in
production is believed: whether the owner's Onshape group has a saved format 1 document at
all is not known until the state bucket's `config/` is listed; if it has none, production
reads the built-in default and never runs the conversion.

### Saving

`PUT /api/configuration` takes `{"differences", "based_on", "save"}` and optionally
`put_back` (an entry's id) or `from_file` (`{"file_name", "group", "group_name", "entry",
"at", "by"}`), never both (`SAVE_FIELDS`, `FROM_FILE_FIELDS`). Before any read: a field not
listed, a missing one, a `save` not of 20 characters of `[a-z0-9]`, a `based_on` neither a
revision nor null, or a `from_file` of another form is `400` `front.bad_request`. A name the
file carries (`file_name`, `group_name`, `by.name`) is held to the rule every name follows
before it is stored (`plain_name`: 1 to 120 characters after trimming, none a control, format
or direction character); `from_file.group` to an Onshape group id's form (1 to 200
characters, no control, space or path separator, `MAX_GROUP_ID_CHARS`); `from_file.entry` to
the entry id's form; `at` to a time in UTC, or the date alone (`YYYY-MM-DD`) that the file of
PenguinSlicer's own entry carries, which the page sends as the file holds it (`_from_file`; stage
3, unit 3J: refusing it broke the contract on the front server's own side, and the save keeps only
the file's `group` and `entry`, so nothing kept changes). Past `SAVES_PER_MINUTE` (20) saves in any minute
by one user, `429` `front.too_many_requests` with `Retry-After`; the counter is made on first
use in the application's context (`configuration_saves`), and the file's preview, the Settings
step's check and printer entries of the history are not counted.

Then, in order (`configuration.Save`):

1. The differences are held to the rules (`checked`), the page's `saved` set aside; a rule
   broken is `422` `front.configuration_invalid` (`where.path`), or with `from_file`
   `front.configuration_file_invalid`.
2. The stored configuration the save replaces is read as a read reads it
   (`configuration.current`): the stored differences, or an unusable one (its bytes kept for
   the history's copy), or none; a usable format 1 document with no `config-2/` yet (a save
   sent before any read, by hand) is converted and written first, so the save then meets the
   converted revision, `409` for `based_on` null, and the conversion is never skipped.
3. **A repeat** is answered before anything else: the stored document's `saved.save` equal to
   `save` is `200` with its revision (the history's entry written if missing, with the save's
   own lines only, since the configuration it replaced is no longer known); a history entry of
   that id while the stored document has moved on is `200` with the current revision and
   `"repeated": true`.
4. A stale `based_on` is `409` `front.configuration_changed`.
5. Rule 4's no filament and a filament with no profile, held on the merged configuration at
   every save, a Put back's too, and at a file's preview (`whole_enough`; `422` with the path
   `filaments`, or the filament's differences path and `.profiles`). Then, unless
   `put_back`: the limits of 20 filaments and 20 profiles of one filament, held on the
   merged configuration at a save that adds an entry (`within_limits`; rule 4 at the path
   `filaments.added`, or the filament's differences path and `.profiles`); then **the slice
   service's check** (`check_with_slice_service`): every profile whose `overrides` or
   `filament_overrides` the save adds or changes, compared by id with the merged
   configuration it replaces, is sent to `POST /profiles/check` with `printers` empty, so
   only names, forms and the table of settings' own bounds are held, never a printer's or a
   nozzle's limit. A new profile whose two maps are empty is not sent. The first problem is
   `422` `front.configuration_invalid` with `where.path`, or with `from_file`
   `front.configuration_file_invalid` (`where` `why` `"value"`, `path` and `problem`
   "<profile> of <filament>: <the check's sentence>"); a slice service that does not answer,
   or of before, is `503` `front.slice_unreachable` with nothing written. A save with
   `put_back` is never checked and never held to the limits: it restores differences once
   accepted.
6. The conditional write of `config-2/<group id>.json`, `if_absent` for `based_on` null, else
   `if_marker`, with `saved` (`save`, `by.name` the user's name cut to 120 characters, `at`)
   written over the page's, by `records.record_bytes`. A failed condition is checked for a
   repeat again, else `409`.
7. The history's entry (`configuration_history.record_save`), with the save's own lines
   first, then the lines between the two merged configurations
   ([The configuration's history](#the-configurations-history)). The save's own lines:
   `unusable_replaced` when the save replaced an unusable document; `put_back`, its `value`
   the put-back entry's `at` read from its head when it can be; `put_back_file` for a file of
   this Onshape group and `replaced_from_file` (`value` the file's `group_name`) for another's;
   each `how` `changed`, `name` the Onshape group's name.
8. The line `configuration_edited` (`group`, `user_key`, `user_name`, `revision`, `save`,
   `put_back`, `lines` without `file_name`, and `from_file_group` and `from_file_entry` for a
   file), so neither a file's contents nor its name reach the log or Sentry. Then `200`
   `{"revision", "name"}`.

A save whose body the web server would not read is `422` `front.configuration_invalid` by
rule 1 (`configuration.over_size`).

### The file's preview and the Settings step's check

**`POST /api/configuration/file-preview`** (Put back from a file) takes exactly
`{"differences", "from_file": {"group", "entry"}}`; any other form is `400`
`front.bad_request`. It runs the save's rules, limits and the slice service's check (steps 1,
2 and 5 above) as for a save with `from_file`, merges over the built-in default as it is now,
writes nothing, and answers `200 {"filaments": [<names, sorted by case-folded name>],
"profiles": <count>}`. Every refusal is `422` `front.configuration_file_invalid`, whose
message names "The file", the page putting the file's own name in its sentence.

**`POST /api/profiles/check`** (the Settings step) takes exactly `printer` (1 to 120
characters, `MAX_PRINTER_CHARS`), `nozzle_flow` (`standard` or `high_flow`),
`config_filament_id`, `config_profile_id` (each of the id's form), `plate_overrides` and
`plate_filament_overrides` (objects of text); any other form is `400` `front.bad_request`. It
takes the profile from the Onshape group's merged configuration by id (an id it does not hold
is `400` `front.bad_request`), puts the plate's changes on top and asks `POST /profiles/check`
for that one printer type and nozzle, answering its `200 {"problems": [...]}` as the slice
service gave it; the slice service not answering, or of before, is `503`
`front.slice_unreachable`.

### A profile copied into the built-in default

`python -m penguin_front profile-to-default --group <id> --filament <name> --profile <name>
[--state-dir <folder>] [--slice-url <address>]` (`make -C front profile-to-default ARGS=...`;
`penguin_front.profile_to_default`) is run by an agent, outside every suite, to ship a profile
an Onshape group made with PenguinSlicer. It reads the Onshape group's merged configuration
from the state bucket (a folder by `--state-dir`, else R2 by `PENGUIN_R2_ENDPOINT`,
`PENGUIN_STATE_BUCKET`, `PENGUIN_R2_ACCESS_KEY_ID` and `PENGUIN_R2_SECRET_ACCESS_KEY`),
converting a format 1 document first as a read would; asks the slice service (`--slice-url`,
else `PENGUIN_SLICE_URL`, else the address on this machine) whether the catalog still offers
the profile's catalog filament; and writes the built-in default's file and its contract
example, which the fast suite holds equal, as `json.dumps(indent=2)`: the profile's entry
unchanged but for a new id of the built-in default's form (`d` and nine base-32 characters,
`new_default_id`), under the built-in default's filament of the same name and catalog
filament, else as a new filament with a new id; and appends to `changes` the line `profile`
`added` (`id`, `name`, `filament`) dated in Pacific time, so `default_version` moves, naming no
Onshape group and no person. It prints the change for the pull request. Whoever runs it reads
the profile's name and purpose first: a user typed them, and they reach every Onshape group.
Its refusals, each one sentence on its output, exit status 2 and nothing written: "The Onshape
group has no profile named <profile> under <filament>."; "The built-in default already has a
profile named <profile> under <filament>."; "The built-in default already has a filament named
<filament> on another catalog filament (<catalog filament>)."; "The catalog no longer holds the
filament <catalog filament> that <profile> prints with." (or "does not offer"); and "The written
file would break a rule of the built-in default: <the rule>." after checking the result by the
built-in default's own rules (`configuration_formats.default_problem`). A state bucket or slice
service that cannot be reached is status 1, "stopped: …". Tests:
`tests/test_profile_to_default.py`.

### A deploy, and rolling back

During a deploy's overlap no front server serves the built-in default, or a document it
cannot slice with, because of a document's format, and no order of releases is relied on:
a page of before reads `config/` as before, a page of now reads `config-2/`, and the page
ignores a configuration answer from a front server older, by `X-PenguinSlicer-Version`, than
one it has already heard (the wizard's). **A redeploy of the commit before stage 1 loses
nothing**: the conversion writes only `config-2/<group id>.json`, conditionally, and
`config/<group id>.json` is never written, so the configuration of before is kept untouched,
and stage 1's page cannot save. **A wrong conversion is recovered** by shipping the corrected
conversion, then deleting `config-2/<group id>.json` of the Onshape groups it touched in the
bucket `penguinslicer-state` (within [the limits at Cloudflare](../CLAUDE.md#limits-at-railway-and-cloudflare)),
so the next read converts again from the kept format 1 document; before the Onshape group's
first save this loses nothing, and from stage 2 on it loses the saves made since the
conversion ([the plan's "Rollback and recovery"](../docs/plans/2026-12-17-before-other-groups-plan.md#rollback-and-recovery)).
**Known at stage 3's deploy, changed for nothing** (stage 3's review, N5 and N6): during the
overlap a front server of stage 2 refuses `400` the `from_file` of PenguinSlicer's own entry,
whose `at` is a day alone (`from_file.at` took only a time before stage 3), and the page lines
`config_file_chosen` and `config_history_downloaded`; the page shows the first in the service's
words and drops the lines for that load, and each ends with the overlap. After a rollback to
stage 2, its page reads a stored set of parts whose settings hold a filament change as holding
none and slices with the profile's value, saying nothing; stage 3 is fixed forward.

### Tests

Built. Format 1, `tests/test_configuration.py` (its write tests turned into "refused by
rule 2"):

- An Onshape group with no document gets `source` `"default"`, `name`
  `"PenguinSlicer default"`, `revision` `null`, and a configuration equal to the contract's
  default example file.
- An Onshape group's valid document is answered with `source` `"group"`, the Onshape group's
  name and its revision; [the hand-written example](../contracts/examples/configuration-hand-written.json)
  is read as valid.
- For each of the six rules, a document breaking it is answered as the default, is left byte
  for byte as it was, and writes the error line with the Onshape group, the rule and the
  field's path; the checks' fixed order of fields and the lowest rule broken decide which
  mistake is named; a document at each upper limit, and one of exactly 256 kB, is read.
- A read for an Onshape group the cookie does not list is refused `front.group_not_allowed`.
- A format 1 write is `422` `front.configuration_invalid` by rule 2, and nothing is written.

Format 2:

- The merge, names in one place in each order the design names, `dropped` brought back,
  sorting by case-folded name (`tests/test_configuration_merge.py`); every rule 1 to 12 with
  its overlaps (`tests/test_configuration_rules.py`).
- The conversion: today's default file converts to no differences, with G-Flex PETG the
  built-in default's entry; each shape format 1 allows that the catalog does not; the Layers
  word of each of today's profiles; a `process` past the route's bounds read as one the
  catalog lacks; a slice service of before or not answering writes nothing; a read after a
  restart reads the written differences and converts no more
  (`test_a_read_after_a_restart_reads_the_written_differences_and_converts_no_more`); a lost
  race reads the winner's (`tests/test_configuration_formats.py`).
- Storage across a deploy (`tests/test_configuration_storage.py`): after every kind of save,
  Put back and repeat, the bytes of `config/<group id>.json` are unchanged and no other key
  under `config/` is written; a read without `shape=new` answers as before byte for byte and
  never reads `config-2/`
  (`test_a_read_without_shape_new_answers_as_before_byte_for_byte`,
  `test_a_save_with_nothing_kept_under_config_writes_nothing_there`).
- The save (`tests/test_configuration_save.py`): its form refused before any read, the 20
  saves a minute, both kinds of repeat, `409`, the limits of 20, the slice service's check
  sent only what changed and never with `put_back` (a Put back holding a setting the check
  refuses is written), "Add a filament" written while the slice service does not answer, and
  the save's own lines.
- Put back from a file and the preview, with hostile files (`tests/test_configuration_file.py`);
  the Settings step's check (`tests/test_profiles_check_route.py`); the copy command
  (`tests/test_profile_to_default.py`).

## The configuration's history

Guide: [The configuration's history](README.md#the-configurations-history).
Contract: [the configuration format 2, its history and the catalog](../contracts/wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog).
Design: [the history](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-history).

Built (stage 1 before other Onshape groups, Thu 2026-12-17; `penguin_front.configuration_history`,
`penguin_front.history_routes`). Each save of an Onshape group's configuration, and from
stage 2 each change of its printers, is an **entry** of its history, kept in the state bucket,
kind `configuration_history`, format 1, under `config-history/<group id>/`:

- `<entry>.json`, the **head**: `format`, `entry`, `at`, `user` (`{"id", "name"}`), `kind`
  (`"save"` or `"printers"`), `revision`, `based_on` and `default_version` (saves only),
  `put_back`, `from_file` (`{"group", "entry"}`, never the file's bytes or name) and `lines`;
  at most `MAX_HEAD_BYTES` (16,384).
- `<entry>.document.json`: the differences as saved, for every save.
- `<entry>.unusable`: an unusable document's bytes, copied unchanged on the save that replaced
  it, at most `MAX_UNUSABLE_BYTES` (262,144), else not copied; never offered for Put back.

An entry's id is its save's `save` (20 characters of `[a-z0-9]`, `ENTRY_ID`); a printer
entry's is the relay's, in the same form, written through the relay's `history` callable
([Several printers: the front server's half](#several-printers-the-front-servers-half), "The
history writer"). A head's `at` is the differences' `saved.at`, else
the state bucket's own clock (`bucket.clock`), as `YYYY-MM-DDTHH:MM:SSZ`; a printer entry's is
the clock's. Order by `at` parses the time (a hand-written head may carry milliseconds); an
`at` that does not parse sorts oldest.

**Writing.** `record_save(bucket, log, *, group, entry, user, revision, based_on,
default_version, put_back, from_file, lines, differences, unusable)` is called after every
written save, and on a repeat whose head is missing. It writes the document, then the unusable
copy, then the head with `if_absent`: a head already there is left as it is (a repeat), and a
document without its head is finished by the repeat. It never raises: any failure is the line
`configuration_history_failed` (`group`, `entry`, `user_key`, `step` `document`, `head` or
`retention`, and the exception fields of `errors.frames_of`), and the save still answers
`200`; with no repeat the entry is lost (accepted). `record_printers(bucket, log, *, group,
user, entry, lines)` checks the id's form, a user of exactly `{"id", "name"}` and each line's
fields, `what` (`printer`, `printer_connector`, `nozzle`) and `how` (`added`, `renamed`,
`removed`), raising `ValueError` with nothing written; writes the head with `if_absent` (a
repeat writes nothing); and raises `BucketUnavailable` on a failed write. It takes no serial
number, IP address or access code. Both then keep the newest `KEPT_ENTRIES` (100) heads by
`at`, deleting the others with their files (document and unusable copy first, the head
last); the heads are read only when more than 100 are listed, and a head this front server
cannot read (a newer format) is neither counted nor deleted. Worst case for an Onshape group:
100 × (16 kB + 256 kB) + 256 kB, about 27 MB.

**Lines.** `lines_between(old, new)` compares two merged configurations (`old` None is an
empty one): filaments and profiles by `id`, `download_printers` by printer type (the name of
Orca's printer profile before " <size> nozzle"). The order: the filaments' lines by name
(case folded); then each filament's profiles' lines (per profile layers, purpose, settings,
renamed; added ones in place; removed ones after, naming the filament as it is now); then
`section` lines; then `download_printer` lines by printer type, `how` `added`, `removed` or
`changed` (same printer type, another nozzle or flow), with `printer` and `nozzle_flow` of the
new entry (the old one when removed). A change of a filament's or a profile's `note`, or of a
field with no line of its own, is `section` `changed` naming the filament; a change of
`upload_units` is `section` `changed` named "the units of uploaded parts"
(`UPLOAD_UNITS_SECTION`). The merge's marks `no_longer_offered` and `display_suffix` are no
change. A head keeps `MAX_LINES` (50) lines, then `{"what": "more", "count": n}`, and fewer
while the head is over 16 kB.

**PenguinSlicer's entries** are worked out at each read from the built-in default's `changes`,
never stored: `by` `{"name": "PenguinSlicer"}`, `kind` `"default"`, no document, never offered
for Put back, not counted among the 100. Their ids are `default`, the date as `YYYYMMDD` and the
item's place as five digits (`default2026121400001`), 20 characters of `[a-z0-9]`, so the
routes' one form check accepts them. A line reaches the Onshape group when: `added`, its `id`
is in the merged configuration; `removed`, its `id` is not; any other, its `id` is there and
the Onshape group's own `changed` entry for it does not hold the field the line's `what` names
(`name` for `filament` and `profile`, `layers`, `purpose`); a `profile_settings` line whenever
the profile is there, since settings merge name by name. Only items dated strictly after the
UTC date of the oldest kept head are shown, placed before that day's heads; an Onshape group
with no head sees none. The merged configuration they are shown against is
`history_routes.current_configuration(group)`: `config-2/<group id>.json` held to the rules
with `parse_differences`, then merged; differences that cannot be read, break a rule or are
of a newer format count as none (the built-in default alone). It converts no format 1 document:
the page's `shape=new` read does that first.

**The routes**, each signed in, the Onshape group checked, safe to repeat:

- `GET /api/configuration/history`: `{"entries": [...]}`, newest first, every kept head and
  PenguinSlicer's entries that reached the Onshape group (`entry`, `at`, `by`, `kind`,
  `put_back`, `has_document`, `lines`); reads heads only.
- `GET /api/configuration/history/<entry>`: `{"entry", "differences"}`; a form-valid id with
  no kept document (gone by retention, a printer entry, PenguinSlicer's) is `404`
  `front.configuration_save_unknown`; a document of a format this front server does not read
  (a newer front server's, during a deploy's overlap) is `500` `front.unexpected`.
- `GET /api/configuration/history/<entry>/file`: the configuration file, kind
  `penguinslicer_configuration`, format 1 (`group`, `group_name`, `entry`, `at`, `by`,
  `default_version`, `differences`), with `Content-Disposition` naming
  `penguinslicer-<group id>-<YYYY-MM-DD>.json`: the Onshape group's id keeping
  `[A-Za-z0-9._-]`, any other character a `-`, and the entry's date in Pacific time. The
  configuration after an entry is the document of the newest save with a document at or before
  it, as the history lists them; `default_version` is that save's head's, else the built-in
  default's current one, and for PenguinSlicer's entry its own (its date and place). It serves
  any PenguinSlicer entry id of `changes`, shown to the Onshape group or not; an id that is
  neither a kept head nor such an item is `404` `front.configuration_save_unknown`.

An `<entry>` not of the id's form is `400` `front.bad_request` before any read; one holding a
path separator never reaches a view (a `/` makes another path, an encoded `%2F` is refused by
the rule for every request), `404` `front.no_such_request`.

### Tests

Built: `tests/test_configuration_history.py` (heads, documents and the unusable copy, the
repeat, retention of 100 with unreadable heads kept, every `what` and `how` of the lines, the
caps, PenguinSlicer's entries for each kind reached and not reached and for an Onshape group
made after an item's date, the three routes and the file's name), and through the real
`GET /api/configuration/history` with differences in the state bucket: PenguinSlicer's entry
shown with none, hidden when the differences remove G-Flex PETG, shown again when the stored
document breaks rule 3 or 4, is not JSON or is of a newer format. The previous release's
hand-written head (`tests/previous_release/state/config-history/`) is of the form this code
writes.

## The table of settings

Guide: [The list of settings and the profile catalog's names](README.md#the-list-of-settings-and-the-profile-catalogs-names).
Contract: [`GET /api/settings-table`](../contracts/wizard-front-server.md#get-apisettings-table),
[the table of settings](../contracts/settings-table.md) and its
[format 2](../contracts/settings-table.md#format-2),
[the wider catalog and profiles](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles).

`GET /api/settings-table` answers `200` with the [table of settings](../contracts/settings-table.md)
as the slice service that is running supplies it (`GET /settings-table`), unchanged and
whole. The query's `format` is passed on as the page sent it (none, `1`, `2`, or anything
else, which the slice service refuses with its own report, passed on): the slice service alone
knows which formats it has. Format 2 is the one a page of now asks for; a request without
`format=2` is a page of before's and is counted
([Routes kept for pages of before](#routes-kept-for-pages-of-before)). It is a few
hundred kilobytes (format 2 about 196 kB) and goes compressed when the browser accepts it. It
needs a signed-in user and acts for no Onshape group. `503` `front.slice_unreachable` when
the slice service does not answer.

The front server keeps no copy from one start to the next. *Proposed:* it keeps none in
memory either, since the slice service is deployed separately and a new Orca version changes
the table under a running front server; it asks the slice service each time, which is rare
(the page asks once when it opens, and again only when a configuration read again names a
printer its table lacks).

**As built** (`penguin_front.settings_table`; every pass-through answers through
`pass_through(method, path, *, params, content, headers)`): the front server asks with
`Accept-Encoding: gzip` when the browser's `Accept-Encoding` names `gzip` with a weight
above zero, or does not name `gzip` and names `*` with a weight above zero (`accepts_gzip`;
a coding named explicitly overrides `*`, as RFC 9110 says; a coding named twice takes its
highest weight; the parameter `q` is read in any case and other parameters are passed
over), and `identity` otherwise, and
answers the bytes and the
`Content-Encoding` as the slice service sent them, with `Vary: Accept-Encoding`. It sends no
user key. A failure answered with the slice service's own error report (a JSON object whose
`code` starts `slice.`, not compressed) is passed byte for byte with its status; any other
failure answer is `500` `front.unexpected`, its status and first bytes in the trace.

### Tests

Built: `tests/test_settings_table.py`.

- The answer is the stand-in's table, byte for byte once decompressed, compressed when the
  request accepts it.
- A changed table at the stand-in is answered at the next request with no restart.
- The stand-in not answering gives `503` `front.slice_unreachable`: a refused connection,
  a slice service never there, and one that connects and then sends nothing.
- The table's `format` is passed on as the page asked
  (`tests/test_catalog_routes.py::test_the_tables_format_is_passed_on_as_the_page_asked`).

### The catalog's pass-throughs

Built (stage 1 before other Onshape groups, Thu 2026-12-17; `penguin_front.catalog_routes`).
Each is signed in and safe to repeat, and answers as `pass_through` does: the slice service's
`200` whole and unchanged, compressed when the browser accepts gzip; a refusal of the slice
service's passed byte for byte with its status; `503` `front.slice_unreachable` when it does
not answer.

- **`POST /api/catalog/entries`** acts for no Onshape group. The page's body is passed on as it
  came, byte for byte, `process_names` among it (the page's import of presets asks Orca print
  settings by name). A body over `MAX_ENTRIES_REQUEST_BYTES` (65,536, *proposed*,
  far above the slice service's own bounds for the route, about 35 kB), or that is not a JSON
  object as `answers.json_body` reads it (not JSON, nested too deep, NaN, a number too large),
  is `400` `front.bad_request` before the slice service is asked, so a body the front server
  parsed one way never reaches a parser that might read it another.
- **`GET /api/catalog/offered`** acts for no Onshape group.
- **`GET /api/filament-values`** checks the Onshape group, then passes on `alias`, `printer`
  and `nozzle_flow` as the page sent them (`VALUES_FIELDS`), and no other parameter.

An Onshape group header sent with a request that acts for no Onshape group is ignored
([Groups and the current group](#groups-and-the-current-group)). Tests:
`tests/test_catalog_routes.py` (each route passed through unchanged, gzip or plain, signed in,
the Onshape group as each row says, unreachable, hostile bodies).

### Routes kept for pages of before

Built (stage 1 before other Onshape groups; `penguin_front.kept_routes`, registered from
`catalog_routes.register`). A shape kept for pages loaded before a deploy is retired in the
first release after the log shows no request for it in 7 days ([the plan's backlog entry
"Retiring the shapes kept for pages of before"](../docs/plans/penguin-slicer-plan.md#retiring-the-shapes-kept-for-pages-of-before)).
So every request to a kept route (`KEPT`), whatever its status and signed in or not, writes
one line `kept_route_request`: `route`, `status`, and when known `user_key`, `group` and
`page_version` (`X-PenguinSlicer-Page` of a version's form). A request is a page of before's
when it lacks the value that asks for the new shape, so a mistaken value is counted too. The
kept routes: `configuration_format_1`, `GET /api/configuration` without `shape=new`;
`settings_table_format_1`, `GET /api/settings-table` without `format=2`; and
`printer_status`, `GET /api/printer` (stage 2, `parameter` None: a page of several printers
reads `GET /api/printers`, so every request of it is a page of before's). A page of before
asks the printer's status every ten seconds, so each such page writes a line every ten
seconds until it reloads. The line routes to nothing in
Sentry (`sentry.ROUTES`). The report `kept-routes` reads the lines ([The log](#the-log),
"Reading"). The walk after each deploy asks the configuration's and the table's kept shapes,
and not `GET /api/printer` (`deploy/penguin_deploy/walk.py`): it must move to the new shapes
before the old ones stop answering. Tests: `tests/test_kept_routes.py`, and for
`GET /api/printer` `tests/test_printer_routes_before.py`.

## The bucket interface

Guide: [What it holds, and what it never holds](README.md#what-it-holds-and-what-it-never-holds).

The front server reaches each bucket through one interface with two forms: R2, hosted
(phase 3), and a folder, on one machine (`penguin_front.buckets.FolderBucket`, built; its
settings `PENGUIN_STATE_DIR` and `PENGUIN_LOG_DIR`; the R2 form's under
[Secrets and settings](#secrets-and-settings)). Both give the same operations:

| Operation | What it does |
|---|---|
| `open(name)` | A `Stored` file to read in pieces (`chunks()`), with its `marker`, `size` and `stored_at`; a context manager |
| `get(name)` | The whole of a small file and its marker |
| `put(name, data, if_marker=None, if_absent=False)` | Write from bytes, an iterable of byte pieces or a binary file object, and give the new marker; with `if_marker`, only if the file's marker is still that one; with `if_absent`, only if no such file exists |
| `delete(name)` | Remove a file; one already gone is not an error |
| `copy_onto_itself(name)` | Give the file a new store time, its contents unchanged |
| `list(prefix)` | Every file whose name starts with `prefix`, sorted by name, each an `Entry` of `name`, `size` and `stored_at` |
| `remove_abandoned(before)` | Remove what writes abandoned at or before that moment left behind, giving each one's name and size: the folder form's temporary files, by their modification time (a process ended in the middle of a write leaves one, which no listing shows); the R2 form has none to remove, since it begins no multipart upload (checked when it was built, below), and makes no request |

A file not there is `NotFound`; a conditional write whose condition does not hold is
`ConditionFailed` and writes nothing; a store that cannot be read or written is
`BucketUnavailable`, which a request answers `front.state_bucket_unreachable`; a name no file
may have is `BadName`, a fault of the code. A name is 1 to 1,024 bytes (`MAX_NAME_BYTES`) of
parts separated by `/`, each at most 255 bytes (`MAX_PART_BYTES`, a file system's limit on
one file's name), none empty, `.` or `..`, none starting with `.`, with no `\` and no NUL,
and no lone surrogate (which no form can encode, and which a user key read from another
component's JSON can hold: such an entry or line is skipped as one of another form), so no name leaves its bucket and both forms take the same names. A name that is a folder of other
files' names in the folder form is not found and its delete is harmless, and a listing under
a file is empty, as R2 answers. One difference remains and the layout never meets it: R2
can hold a file `a` beside a file `a/b`, the folder form cannot, and a write that would make
a name both a file and a folder is `BucketUnavailable` there. Reads and writes pass in pieces of at
most `CHUNK_BYTES` (1 MB), so a sliced file is never held whole in memory.

**The R2 form as built** (`penguin_front.r2.R2Bucket`, phase 3), over R2's S3-compatible
interface: five calls, PutObject, GetObject, DeleteObject, CopyObject and ListObjectsV2
(path-style, `<endpoint>/<bucket>/<key>`, each key encoded but for `/` and the unreserved
characters), each signed with AWS Signature Version 4 (`r2.sign`, region `auto`, service
`s3`, the payload's SHA-256 signed) on the standard library's `hmac` and `hashlib` and sent
with `httpx`, which the front server already depends on: no new dependency. A client library
of hundreds of calls with an HTTP stack of its own would be the larger risk for five calls;
the signing is held to AWS's two published examples (`tests/test_r2.py`). The marker is the
ETag without its quotes, lower-cased (`r2._marker`; for a single-part object the MD5 of its
contents, seen); `if_marker` is sent as `If-Match: "<marker>"` and `if_absent` as
`If-None-Match: *`, and R2's `412` is `ConditionFailed` (seen), as is S3's `409` for a
conditional write racing another (believed); a marker not of the ETag's form (hexadecimal,
and `-<parts>` for a multipart object) can match nothing and is `ConditionFailed` without a
request, so no text from a page reaches a header. **A write** is gathered first into a
`SpooledTemporaryFile` (in memory up to `chunk_bytes`, then on the disk), so a source that
fails halfway sends nothing and the stored file stays as it was, and sent as one PutObject
with its length; no multipart upload is begun (one PutObject takes up to 5 GiB, a sliced
file is at most 50 MB), so **`remove_abandoned` has nothing to remove**, which answers the
question this table left open: a write cut short leaves nothing in the bucket, and its
temporary file is removed when the write ends or, in a process killed mid-write, goes with
the container's own temporary folder at the next deploy. R2's default rule that ends
unfinished multipart uploads after seven days is then never needed. **The store time** is
R2's: a listing's `LastModified` (ISO 8601, to the millisecond), a read's `Last-Modified`
(to the second), and a copy onto itself's `CopyObjectResult` (`x-amz-metadata-directive:
REPLACE`), which moves it (seen). **Failures:** no answer, `5xx`, `429` (one write a second to
one key, documented), `403` (a credential refused) or an answer not readable is
`BucketUnavailable`, naming the call, the status and R2's code, never the credential; a
`404` is `NotFound`; a read cut partway is `BucketUnavailable`. A listing is read across
answers of 1,000 keys (`continuation-token`). Each call waits `TIMEOUT_S` (60) to connect or
for the next bytes. The fake of R2 the tests use (`tests/r2_fake.py`) marks each behaviour
SEEN (the trial of Sat 2026-12-05,
[docs/orchestration/phase-3/trials/r2.md](../docs/orchestration/phase-3/trials/r2.md)),
DOCUMENTED ([the Cloudflare brief](../docs/orchestration/phase-3/research/cloudflare-docs-brief.md))
or BELIEVED, and the calibration run holds it to a real bucket (Tests, below).

The folder form writes to a temporary file
beside its place (named `.tmp-<random>`, which no listing shows) and renames it over the
place, so a reader sees the old file or the new and a write that fails partway leaves the old
file as it was; its marker is the SHA-256 of the contents; its store time is the file's
modification time, set from the front server's clock; a lock makes each conditional write's
check and rename one step, which holds because the front server is one process.

Every record the front server writes to the state bucket carries its format number
(`format`, counting from 1; [the contracts](../contracts/README.md#rules)), and the front
server reads every format up to its own and refuses one it does not know, saying so in the
log. As built (`penguin_front.records`): `write_record(bucket, name, kind, record)` is the
one way a record is written, and always writes the front server's format for its kind
(`FORMATS`: `configuration` 1, `sliced_file` 1, `log_cursor` 1, where the log's gathering of
the slice service's lines stopped, [The log](#the-log), and `newest_front_server` 1, the
record of the newest front server,
[Two front servers at once](#two-front-servers-at-once)), whatever
`format` the record held;
`read_record(bucket, name, kind, log)` gives the record and its marker when its `format` is a
whole number from 1 to the front server's, and otherwise raises `UnreadableRecord` and writes
one line, `record_unreadable`, with the record's name, its kind, the format found and the
newest read. A file that is not a JSON object is refused the same way: one that is empty,
not UTF-8, not JSON, nested deeper than Python's reader goes (which raises
`RecursionError`, not `ValueError`), or JSON of another kind than an object. From phase 5 the same
interface, on the state bucket, is the store the front server gives the relay.

The configurations and the relay's printer connector records and printer records have no
second copy; if the bucket is
damaged, or a hand-written document is overwritten, nothing restores them (accepted).

### Tests

- One set of tests (`tests/bucket_interface.py`, collected by `tests/test_buckets.py` for
  every form in its `FORMS`) runs in the fast suite against the folder form, in a fresh
  temporary folder for each test, and against the R2 form on the fake of R2 in process (built,
  phase 3); and against a real R2 bucket outside every suite, the calibration run
  `make -C front test-r2` (`calibration/test_real_r2.py`: `PENGUIN_R2_ENDPOINT`,
  `PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY` and
  `PENGUIN_R2_CALIBRATION_BUCKET`, an empty throwaway bucket; it refuses a bucket holding
  anything and deletes all it wrote after each test; built, not yet run), an agent's run,
  made whole by `make -C deploy r2-calibration`, which makes a bucket of its own
  (`penguinslicer-calibration-` and eight hexadecimal digits) with the agents' Cloudflare
  token, gives the tests R2 keys derived from that token and deletes the bucket after: read with its
  marker; write; a conditional write that
  succeeds, one that fails because the file changed, a conditional create that fails
  because the file exists; eight writers racing on one marker leave one winner; delete;
  copy onto itself, which gives a new store time; a listing under a prefix; a stream larger
  than the tests' memory chunk; a stream that fails halfway leaves the old file; every name
  of the wrong form refused; a store that cannot be written or read is unavailable; an
  abandoned write older than the moment given is removed and a newer one kept; a name with
  spaces and letters beyond ASCII; a marker of another form. The R2 form's own
  (`tests/test_r2.py`, built): the signing against AWS's examples, each failure R2 answers
  (`500`, `503`, `429`, `403`, a wrong secret, no answer, an unreadable listing or copy, a
  read cut short), the `409` race, a listing read across answers, a write holding one piece
  in memory, and the form over a real loopback connection.
- Every record the front server writes carries a format number; a record of the previous
  format is read; a record of a format newer than the front server's is refused and logged
  (built: `tests/test_records.py`).

## The log

Guide: [The log](README.md#the-log).

Each log line is one JSON object carrying the time (UTC), the **component** that wrote it
(`front`, `slice`, `wizard` for the page's reports, and from phase 5 `relay` and `connector`,
which [the relay and its caller](../contracts/relay-caller.md#the-log) fixes),
the event, and whichever of the group, the user key, the slice job, the delivery job and the
page's version it concerns; the form of a line is the architecture's
([Reading what happened](../docs/architecture.md#reading-what-happened)).

**The front server's own lines:**

- each sign-in: the user key, the user's name and their groups;
- each call to Onshape;
- each edit of a configuration: the user's name and what changed;
- every error a user is shown: its code, the user, the group, and the slice job or delivery
  job it belongs to;
- every unexpected failure inside the front server, with its trace, including one no user
  saw because the request was retried;
- every saved configuration found invalid: the group and what is wrong;
- every refusal: a failed sign-in; a request for something that belongs to another user; a
  current group the cookie does not list; a changing request without the wizard's mark or
  from another address;
- what happened to each sliced file: stored (with its size, and *proposed*, the time from
  the slice's end to its storing), served, expired, deleted;
- once a minute: the memory it holds, the slice jobs running and waiting, the connections it
  holds open and the threads in use (built: the line `load`, written by the running server
  at start and every `LOAD_LINE_S`, 60, from `penguin_front.load`: `memory_bytes`, the
  kernel's `VmRSS`, or `null` where there is no `/proc`; `slices_followed`,
  `slices_running` and `slices_waiting`, by the latest report pages see of each, `queued`
  being waiting; `streams_open` and `connections_open`, the pages' streams and those with
  the followings' own; `threads`, and `threads_in_use`, the requests in flight, each
  holding one request thread from waitress's call to the close of its answer
  (`load.InFlight`, counted directly: waitress's own count is all but the idle, which at
  start counts every thread not yet started), and the followings' threads);
- each start, with the version that started; each use of the previous cookie key.

Every line about a slice or a send carries the user key and the current group. No line holds
a secret, a token, a pairing code, the cookie or a part's shape. In the record kept in full, lines do
hold users' names and parts' names, which is why the log bucket is private; every other Onshape
group's is reduced ([The record of a group](#the-record-of-a-group)).

**Gathering.** The front server is the only thing that can write to the log bucket, so it
gathers for the others: the slice service's lines, fetched over the private network
([`GET /log?after=<n>`](../contracts/slice-http-interface.md#get-logaftern), passing back the
last `n` received, asking again at once while `more` is true or, from a stopping slice
service, `stopping` is true, starting again from `0` when the answer's `process` changes, and
writing one line of its own whenever `dropped` is not 0);
the page's [reports about itself](#the-pages-reports-about-itself); and from
phase 5 the relay's lines and what the connectors report about themselves, which the relay
hands to the `log` the front server supplies, in its own process, so they are written at
once rather than fetched (built, against the stand-in relay). It adds to each of
the slice service's lines the group, which the slice service never knows, from the group
noted beside the slice job ([Submitting](#submitting-a-plate-configuration)); a line whose
slice job it cannot place keeps no group.

**The gathering as built** (`penguin_front.gathering.Gatherer`, started by the running
server; `gather_once()` for the tests):

- every `LOG_GATHER_S` (5) on the front server's clock, and once at start, it asks
  `GET /log?after=<n>` and asks again at once while the answer held a line it kept and
  `more` or `stopping` is true (an answer of only unreadable lines leaves `after` where it
  was, and asked again would answer the same), at most `MAX_ASKS` (100) times in one
  gathering (*proposed*: ten times the 10,000 lines the slice service keeps), the rest
  waiting for the next gathering;
- **the receipt** (the owner's feedback on the phase 2 review, item 19): a stopping slice
  service exits only once an asking's `after` reaches its last line, for at most 10 seconds
  from its last line `slice_service_stopped`
  ([Gathered before it exits](../contracts/slice-http-interface.md#gathered-before-it-exits)).
  Asking again at once after an answer saying `stopping` with a line kept gives that
  receipt within the same gathering, so a slice service drained between two gatherings
  exits at the next, at most 5 seconds later. An answer without `stopping`, from a slice
  service of the previous version, is read as not stopping; one whose `stopping` is not a
  boolean is not the log;
- a line whose `n` is not a whole number past the last one received, or that is not an
  object, is dropped and counted in one line `slice_log_lines_unreadable` (`process`,
  `count`), so no line is gathered twice; so is a line whose `n` is past the highest the
  answer can hold (the `after` asked, plus `dropped`, plus the lines in the answer), since
  the slice service numbers its lines from 1 with none skipped, so that one absurd `n` cannot
  move the cursor past every line of the process still to come;
- every gathered line's `component` is written as `slice`, whatever the line names, so that
  a line from the slice service never passes for another component's;
- **one slice service process at a time**, known by the `process` mark its lines carry: a
  `process` other than the last one's writes `slice_log_process_changed` (`previous`,
  `process`, `after`, `goes_on_from`) and asks again from `0` for a process it has not met,
  or from where its gathering stopped for one it has (at a deploy the old process can still
  answer on a connection opened before the name moved: spec review S1d), unless it had asked
  from there already. The processes met are remembered in memory, the most recent
  `PROCESSES_KEPT` (8, *proposed*), each with its last line's number;
- `dropped` not 0 writes `slice_log_lines_dropped` (`process`, `after`, `dropped`);
- the group is the one the following notes beside the slice job while it is followed
  (`Follower.group_of`), or else the `group` of the slice job's record in the state bucket,
  read once and remembered for the most recent `GROUPS_KEPT` (10,000) slice jobs
  (*proposed*); a slice job whose record is missing or cannot be read is looked for once in
  a gathering, and a line with no `job` or `user_key`, or with ones that cannot name a
  record, keeps no group; a `group` a line carried from the slice service is removed;
- **where it stopped** is a record in the state bucket, `log-cursor/slice.json` (kind
  `log_cursor`: `process` and `after`), read at the first gathering and written after each
  gathering that moved it, so that a front server started later goes on from there and
  gathers no line twice; a cursor of another form, or of a format it does not read, is no
  cursor. A cursor that cannot be read writes `slice_log_cursor_unreadable` and that
  gathering takes nothing, so that lines are not gathered again; one that cannot be written writes
  `slice_log_cursor_unwritten` and is kept in memory. **The cursor is written only if it
  has not changed** since this front server read or wrote it (`if_marker`, or `if_absent`
  when there was none; a cursor that could not be read is written over), and **a gathering's
  lines reach the log only after their cursor is written**: they are kept aside while the
  gathering asks, and when the write is refused because another front server moved the
  cursor (two are alive at a deploy, [Two front servers at once](#two-front-servers-at-once))
  they are thrown away, since that one has them, with `slice_log_cursor_moved` (`process`,
  `after`, `lines_thrown_away`), and the cursor is read again at the next gathering. A
  cursor that cannot be written keeps its lines. The lines gathered reach the log
  bucket within the minute, so a crash between the cursor and the file loses that minute's
  lines, which stay in the slice service's own output;
- **only the newest front server gathers**: each gathering first reads the record of the
  newest front server (`newest.may_work("gathering")`), and gathers nothing once this one has
  stood down;
- a slice service that does not answer, or answers with what is not the log (a slice service
  of a version without `GET /log` answers `404`), writes `slice_log_unavailable` (`why`,
  `after`) once, and again only after an answer that was the log; nothing is gathered
  meanwhile;
- the first gathering of each start that the slice service answers with its log writes
  `slice_log_resumed` (`process`, `after` it went on from, `lines` gathered), once, so that
  the log shows where each front server took up the gathering
  (`test_the_first_gathering_that_reaches_the_log_after_a_start_says_where_it_went_on_from`);
  it is also the joined suite's sign that a new front server has asked for the log, since
  the slice service writes no line for an answer it gives.

**One file each minute holds the lines of all components.** About once a minute
(`LOG_FLUSH_S`, 60) the front server writes everything gathered since the
last file as one new file of newline-separated JSON, written once and never rewritten, since
an object store cannot add to a file. **The files sit in folders by year, then month, then
day,** so no folder holds more than about 1,440 files; names use UTC:
`<YYYY>/<MM>/<DD>/<HHMMSS>-<8 hexadecimal digits>.jsonl`, the moment of writing, each created
only if its name is free (`if_absent`), with a new random part tried up to `NAME_ATTEMPTS`
(5) times. A minute with no lines writes no file. Picking out one component's lines is the
reader's job. Every line of the front server's own also goes to standard output at once,
which Railway's log view shows and keeps seven days; the log bucket keeps the files ninety
days (an R2 lifecycle rule, set in phase 3). In phase 2 the files go into the folder that
stands for the log bucket.

### The record of a group

`PENGUIN_LOG_IN_FULL` holds the ids of the Onshape groups whose record is kept in full, separated by
commas. `reduced_log.Record.kept` is the one place every line passes: `log.Log` hands it each line it
writes or gathers before the line is printed, kept for the log bucket or given to Sentry.

**Whose line it is:** the `group` the line names; else, for the front server's own lines and the
page's, the Onshape group in use in the request (`group_in_use`); else none. A `sign_in` line, which
names every Onshape group of the user, is whole only when each of them is kept in full; so is the
`onshape_answer` line of the step `groups`, Onshape's list of them, which is also reduced when its
body cannot be read as such a list (`_lists_groups_in_full`). The slice
service's lines come reduced already or marked `in_full`
([the contract](../contracts/slice-http-interface.md#the-record-of-a-group)); the front server
asks for that with `X-Penguin-Log`. A line of no known Onshape group is reduced, Onshape's answers during a
sign-in among them.

**The reduced line** has `reduced` `true`, also when nothing had to be taken from it: by that mark
Sentry's sender leaves the user's name out. Numbers, yes or no and
nulls stay. A text stays only where a set of `reduced_log.py` names its field (`IDS`, `WORDS`,
`MOMENTS`, `KINDS`, `CODE`, `CATALOG`, `FREE`), and only in the form that set allows; a field no set
names is left out, so a new field is added to a set in the change that first writes it. What replaces
the rest:

| Of | The reduced line has |
|---|---|
| A part's name in a text | "part 1", "part 2"; its size, triangles and fingerprint are fields of their own |
| A person, an Onshape group, a printer, a printer connector or a profile of the Onshape group | Its id |
| Another quoted text, an address, a serial number, in a text | `…`, `[address]`, the last four characters |
| An answer of Onshape's | Status, size, time and `parts_listed` |
| A message between the page and Onshape's | Its name, status and ids |
| A text from the page or from a printer connector's computer | The classes of failure, the places in the code and the codes it names |
| What a printer, or its printer connector, answered when something failed (`PRINTERS_ANSWERS`: the printer connector's `printer_connect_failed`, `printer_connection_lost`, `upload_failed` and `file_removed`, the relay's `delivery_ended`) | The `reason` and `detail` whole, for every Onshape group by the owner's decision of Fri 2027-01-01, but for a file's name (`[file]`), a folder of a computer's (`[path]`), and quoted texts, addresses and serial numbers as in any text. The access code is taken out by the printer connector before it sends them |
| A printer's fault codes (`FAULTS`) | The codes |
| A printer's address that changed | `address_changed` |
| A printer's message | Nothing. A line `printer_state` is written when the main state, stage, percent, error, fault codes, nozzle or filament types changed (of a Prusa: the status, state and percent of PrusaLink's answer about its printer, and whether there is a job; and each request PrusaLink refused, each upload and the storage after a refused one are lines of their own), and else every 300 s while messages come (`_Printers.AGAIN_S`), from which the release command sees who prints |

A line that cannot be reduced leaves its time, component and event alone. The records of a print and
the History are the product's own, not the log. The log's reports read both forms. Tests:
`tests/test_reduced_log.py`, which writes every kind of line with made-up names, a serial number and
an address in it.

### The log folder's ninety days and size

On one machine, where a folder stands for the log bucket, the sweep holds that folder to the
same ninety days and to a size (`log_retention.py`, built in PR-3, T3.11): at start and at
every sweep, after the abandoned writes, `log_retention.trim` removes the files whose name's
minute is `LOG_KEEP_DAYS` (90) days old or more, then the oldest by name while the rest hold
more than `LOG_KEEP_BYTES` (5,368,709,120 bytes, *proposed*), never the newest. Only names of
the log's own form, `<YYYY>/<MM>/<DD>/<HHMMSS>-<8 lowercase hex digits>.jsonl` naming a real
UTC moment, are removed or counted toward the size: a file the log did not write is left
alone whatever its age or size. Each reason that removed any writes `log_files_removed`
(`why` `age` or `size`, `count`, `bytes`, `oldest`, `newest`); a listing or a removal that
fails writes `log_files_failed` (`name`, none for a listing, and `why`) and the sweep goes
on. The sweep does this only with `keep_log_within`, which the application sets when the log
bucket is a `FolderBucket`; hosted, the bucket's own rule removes old files. One connector
sending its whole day's ceiling of printer messages (1 GB) fills 5 GB in five days, after
which the size, not the ninety days, decides how long every component's lines are kept.
`tests/test_log_retention.py` holds it.

**What a deploy and a crash lose from the log bucket.** Every line lost from the log bucket
stays in Railway's log view, seven days, since every component writes each line to its
standard output at once.

| Event | Lines lost from the log bucket |
|---|---|
| A deploy of the front server | None: a stopping front server writes what it has gathered ([Stopping](#stopping)); the slice service keeps its lines until they are asked for, and the new front server goes on from the cursor |
| A crash of the front server | Up to the last minute of every component's lines it held, its own and those it gathered (the slice service's, the page's reports, from phase 5 the relay's and the connectors'): the minute's file was not yet written |
| A deploy of the slice container | None: the slice service exits only on the receipt, at most 10 seconds after its last line; past the bound (a front server down for those seconds) the lines not gathered, and `slice_service_lines_not_gathered`, reach only its standard error |
| A crash of the slice container | At most 5 seconds of its lines: those written since the last gathering |
| Orca crashing inside a slice container that goes on | None: the slice service writes the failure and its lines are gathered as any others |

**A failure to write the log never changes an answer.** A file that cannot be written leaves
its lines kept for the next minute, and the failure is said on standard output only
(`log_bucket_unwritable`, with the lines kept and the store's words). At most
`MAX_PENDING_LINES` (100,000) lines and `MAX_PENDING_BYTES` (67,108,864 bytes, 64 MB, for
printer messages of up to 256 kB each) are kept; past either the oldest are dropped, and
the next file written starts with a line `log_lines_dropped` giving how many. A standard
output that fails is ignored.

**Printer messages are kept, not printed** (PR-3). A line written with `printed` false
(`write_as(component, event, False, **fields)`; the flag is positional, so a field named
`printed` stays a field) goes to the minute's file only. Such lines are all the connector's,
written so by `relaying.relay_log`: its `printer_message`, and from stage 2 before other
Onshape groups every telemetry line whose event is not in `PRINTED_CONNECTOR_EVENTS`
([Several printers: the front server's half](#several-printers-the-front-servers-half)).
Each minute that kept any, the file begins with a line `printer_messages_kept` (`count`,
`bytes`: the lines' own bytes), which is printed, so that standard output shows they arrive;
it counts every line kept and not printed, the connector's other unprinted lines among them.
Routing to Sentry does not depend on printing.

**What the log may hold of a printer** (the owner's rule, confirmed Sat 2026-12-19). The log
folder, and so the log bucket, keeps the printer's own messages whole and the printer
connector's lines about reaching a printer, which name the IP address tried: there a whole
serial number or IP address may stand, for calibration runs, which need the messages as the
printer sent them, the log bucket being PenguinSlicer's own and deleted under its control. No
access code is in them (the connector replaces it in every message it passes on). Every other
line carries at most a serial number's last four characters; the connector's
`printer_certificate` reduces a serial number in its `issuer` to them. None of the whole values
reaches the printed output (`relaying.PRINTED_CONNECTOR_EVENTS`), Sentry (its never list), the
state bucket or a page's line.

**A request's held values** (`log.withholding`, `log.held_here`, stage 2 before other Onshape
groups). A request that holds a printer's serial number, IP address or access code holds them
in its thread for the rest of the request (`printer._hold`). While a thread holds values,
every line it writes through `write_as` is first made what the log writes (`jsonable`), then
has each held text of at least `SHORTEST_WITHHELD` (4) characters, longest first, replaced by
`WITHHELD` wherever it stands (a field's name or value, the `error` line, a trace) before the
line is printed, kept or routed to Sentry. 4 is the relay's shortest access code
(`connection_change.ACCESS_CODE_RE`, `[!-~]{4,32}`, the design's 4 to 32), so every value the
relay takes is looked for; a shorter one is not, since it would match by chance and garble the
line, and the relay refuses it
(`tests/test_printer_routes_withholding.py::test_an_access_code_of_the_shortest_length_the_relay_takes_is_withheld_in_any_text`). A holder that raises
holds nothing back. The log never reads the relay's
`values_in_hand()`, which takes the relay's lock, under which the relay may be writing a line.

**Who can read the log folder on one machine.** With printer messages the folder holds
what a printer says about itself, its serial number and the names of the files it prints
among it, beside the lines it held before. The front server writes the folder where
`PENGUIN_LOG_DIR` says and sets no permissions of its own on it: whoever can read that
path on that computer can read all of it, and where the folder is put, and who may read
there, is the owner's choice. How many bytes of printer messages an idle and a printing
H2S send in an hour is not measured; `make -C delivery printer-messages` gives the figures
from the owner's first log folder, to be set here beside the 5 GB.

**The writer as built** (`penguin_front.log.Log`): `write(event, **fields)` writes a line of
the front server's own (component `front`); `write_as(component, event, **fields)` a line it
writes for another component, as for the page's reports (component `wizard`) and, from
phase 5, for the relay that runs in its process (`relay` and `connector`, through
`relaying.relay_log`, [Running the relay](#running-the-relay-from-phase-5)); both print
the line and keep it. `gather(lines)` keeps lines another component wrote, which already
carry their component and are in that component's own output, so they are not printed again.
A line's `time` is UTC, RFC 3339, to the millisecond, as the slice service's are; `time`,
`component` and `event` come first and no field can replace them; a value JSON cannot hold
(an object, `NaN`, an infinity) is written as its text, a key that is not text as its text,
and as a short note a value or key with no text (an integer past Python's limit of 4,300
digits, an object whose text fails), a list, tuple or mapping whose items cannot be read
(`<Type that cannot be read>`), a value met again inside itself and anything nested past
`MAX_DEPTH` (64) levels (`line_text`), so no field can make writing a line fail. When a
file fails, `log_bucket_unwritable` gives in `lines_kept` the lines kept for the next
minute, not counting the `log_lines_dropped` line, which is made again for the next file. `start()` runs the minute's loop on the front server's clock;
`stop()` ends it and writes what is gathered. The running front server writes `start`
(with `version`, `host`, `port`, `threads`, `dev_identity`, and with a relay
`connector_code_of` and `connector_build_time`, the code id and build time of the printer
connector's code it serves) and, when stopped, `stop`.

**Reading** (phase 3, built: `penguin_front.log_reading`, `python -m penguin_front log`,
`make -C front log ARGS="..."`). The owner's coding agents read the log bucket with R2 keys
derived from the Cloudflare token they already hold (the owner's decision of Sat
2026-12-05; `penguin_front.token_keys`): `POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`, whose id,
from Cloudflare's check of the token (`/user/tokens/verify`, else the account's), is the
access key id and the SHA-256 of whose value is the secret access key, and
`POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID` for the endpoint; the bucket is
`PENGUIN_LOG_READER_BUCKET`, by default `penguinslicer-log`. A missing one is named, and a
token Cloudflare gives no id for refused, status 2, neither quoting the token. That token can
also write to and empty every bucket of the account and edit the zone's DNS: an agent reading
the log holds all of it, a cost the owner accepted. Keys may instead be given outright, all
four of `PENGUIN_LOG_READER_ENDPOINT`, `_ACCESS_KEY_ID`, `_SECRET_ACCESS_KEY` and `_BUCKET`,
which is how the tests reach the fake of R2; `--folder PATH` reads a folder that stands for
the log bucket (`tests/test_log_reading.py`). Every
time is shown in Pacific time with its weekday and date (`Sat 12-05 17:03:00.123 PT`). It
picks out lines by `--component`, `--group`, `--user` (the user key), `--connector`, `--job`
(a line's `slice`, `job` or `delivery`), `--event`, `--incident` (the 12 hexadecimal digits a
Sentry error and its log line share, so an agent goes from a mail to the whole line in one
step) and `--code` (an error code, matched against a line's `code` or `error_code`), over
`--since` and `--until` (a date
read in Pacific time, an RFC 3339 time with its zone, or `7d`, `12h`, `30m` ago; the last
day by default), reading only the day folders of that time and the files named in it (and
five minutes past, `FILE_REACH`, for lines gathered late), and skipping, counted on standard
error, a line that is not a JSON object with a time and a file not of the log's own form.
Without `--report` it prints each line (`--json`: each as JSON with `time_pacific`). The
errors users met, grouped, and the slices that came near a limit are read in Sentry, not
here: the reader has no report of either, and `--report errors` and `--report near-limit` are
refused as unknown reports, status 2. When Sentry holds nothing for a span, or an error's
whole line is wanted, the raw lines are read here with `--event error`, `--code` and
`--incident`. The reports (`--report`, `log_reading.REPORTS`): `slicing` (whether slicing queued, `log_reading.slicing_figures`, from the slice service's
`slice_job` lines: the slice jobs accepted, `queued`, and how many had another ahead,
`ahead` more than 0, with the most ahead and a count of `queued` lines carrying no `ahead`
(written before the slice service gave it); the `refused` lines of `slice.busy`; how many
ran, a final line with `wall_s`, and how many ended `done`, `failed` and `cancelled`; the
longest `waited_s` and the longest `wall_s` of a final line, each with its slice job and
the Pacific time it ended; and the most `waiting` of a `slice_service_load` line; the test
identity's slice jobs are counted, since they take the slicer's places as any other),
`active` (the user keys and groups of each Pacific day),
`groups` (each group's `slice_ended` by `state` and `delivery_ended` by how it ended),
`hours` (lines with a user key by Pacific hour, busiest first), `onshape` (`onshape_call` lines since the start of the Pacific year, by month,
naming the oldest moment the log holds, since it keeps ninety days) and `sends`
(`log_reading.report_sends`, from the relay's `send` lines,
[the line of a send](../contracts/relay-caller.md#the-line-of-a-send): under the heading the
line "Places count from 0, as the printer's report does: ams unit 0 slot 1 is the slot users
call slot 2.", then one line a send, `Sun 12-13 08:46:02.481 PT  filament G-Flex PETG
profile Standard  Generic PETG  preselected ams unit 0 slot 1  sent ams unit 0 slot 0
changed  accepted`: the time; the configuration's filament and profile (stage 1 before
other Onshape groups, built), `filament_name` and `profile_name` of the first line of the
span and of the `SLICE_LINES_BEFORE` (7,200 s, `sliced.SLICED_FILE_KEPT_S`) before it whose
`slice` or `job` is the send's slice and that holds `filament_name` as text (the front
server's `slice_submitted`), looked up whatever the filters asked, else "name not known" for
each (a slice of a page of before, a line lost or older, and today's `slice_accepted`, which
holds no `filament_name`); the plate's
filament profile, its `needs.filament_id` named by the relay's `FILAMENT_PROFILE_NAMES` where
the table holds it, else the id, else `needs.material`, else `-`; the place `preselected` and
the place `print_from` (`external spool`, `ams unit U slot S`, or `none` for `null`);
`changed` or `as preselected`; and `accepted`, `repeated` (`repeat` true) or `refused` with
its `code`. A `send` line written before it held `changed` prints the time, "(written before
the line held the choice)" and its answer; one whose choice could not be worked out (the six
fields `null` and `changed` not a boolean, beside a line `send_choice_failed`) prints the time,
the plate's filament profile, "choice not known" and its answer, and is neither changed nor as
preselected; a `429` line is left out, having reached no rule.
The last line counts them: `5 sends (3 accepted, 1 refused, 1 repeated), 2 changed`, ending
`, 1 with the choice not known` when there is such a line; with
none, "No send in this time."), `kept-routes` (stage 1 before other Onshape groups, built,
`log_reading.report_kept_routes`: for each route of `kept_routes.KEPT`, by its label
(`GET /api/configuration without shape=new`), "<route>: N requests, the last <Pacific
time>; statuses <status count, ...>; N users; page versions ..." from the
`kept_route_request` lines, or "<route>: no request", so a route with none is named
outright; then any other route a line names, by its name; read over 7 days for
the retirement rule, `make -C front log ARGS="--report kept-routes --since 7d"`), `connectors`
(who runs the Rust connector and who the Python one, `log_reading.report_connectors`: for each
printer connector that sent telemetry with its token, by the `runtime` of its newest line,
"<connector>: Rust, last heard <Pacific time>; <runtime>, code <code id>, on <system>; Onshape
group <group>", then "2 printer connectors: 1 Rust, 1 Python";
`make -C front log ARGS="--report connectors --since 7d"`, `tests/test_log_reading_connectors.py`),
and `panel` ([Reading a page's story](#reading-a-pages-story)). A G-Flex PETG plate's filament profile in
`sends` reads "Generic PETG", its `filament_id` PMPE20, since the built-in default's G-Flex
PETG prints with the catalog filament Generic PETG and its own filament changes; the
configuration's names beside it say "G-Flex PETG" (tests:
`tests/test_log_reading_sends_names.py`, `tests/test_kept_routes.py`). With `--report slicing`, `--json` prints
the report as one JSON object instead (`report`, `since`, `until`,
`test_identity_lines_left_out`, and the figures `accepted`, `behind_another`, `most_ahead`,
`no_count_ahead`, `refused_busy`, `ran`, `ended`, `longest_wait`, `longest_slice` and
`most_waiting`); the other reports ignore it.
[The regular look for errors](../.claude/commands/error-look.md) reads Sentry through the
deploy command's read commands, `--report slicing` here, and raw lines here by `--incident`
and `--code` (`tests/test_log_reading.py`: the two retired reports refused as unknown, and raw lines
picked out by incident and by code). Statuses: 0, 1 the
bucket unreadable, 2 a setting or argument refused. The reports `active`, `connectors`, `groups`,
`hours`, `sends` and `kept-routes` leave out the test identity's lines (a line whose `user_key` or `group` is the
test identity's, `walk_identity.is_test_identity`) and say how many on their second line,
"(N lines of the test identity, the walk after each deploy, left out)", so that the owner's
figures count users alone; without `--report` every line is printed, and `--user
penguinslicer-walk` finds the walk's (`tests/test_log_reading_walk.py`).

**The test identity** (`walk_identity.py`, built in phase 3) is the made-up user the walk
after every deploy signs in as (`deploy/penguin_deploy/walk.py`;
[the hosting design](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-walk)): user id
`penguinslicer-walk`, name "PenguinSlicer's deploy walk (a made-up user, not a person)", one
group `penguinslicer-walk-group`, and Onshape tokens made up and marked
`NOT-AN-ONSHAPE-TOKEN`. Its ids cannot be Onshape's, which are 24 hexadecimal digits. `python
-m penguin_front.walk_identity --hosted|--local` reads the cookie key on its standard input
and prints the test identity's cookie, sealed by `CookieKey.seal_fitted` as every sign-in
is, with its name and the identity, as JSON; the key is never printed, and an absent key is
status 2. The front server treats the test identity as any user: no route, setting or
secret is added for it (`tests/test_walk_identity.py`).

Accepted: users' names and parts' names stay ninety days, and removing one user's lines on
request is not designed.

### The sender to Sentry

Guide: [What reaches Sentry](README.md#what-reaches-sentry). Contract:
[Sentry's kinds and attributes](../contracts/sentry-events.md). Design:
[the Sentry design](../docs/specs/2026-12-15-sentry-design.md) and
[its details](../docs/specs/2026-12-15-sentry-design-details.md), as
[the plan](../docs/plans/2026-12-16-sentry-plan.md) settles them. Built Wed 2026-12-16
(`penguin_front.sentry`, the only module of `penguin_front` that imports `sentry_sdk`, pinned
at 2.78.0 in `pyproject.toml`), against the fake sender and a fake ingest. Nothing has been
sent to real Sentry yet: the calibration run has not happened, so every statement here about
what real Sentry does with what it receives is believed until it does.

The log bucket keeps every line whole, as before. Sentry gets the errors, the run lines of
long work, the slow-request and summary lines, the early warnings and the failures a
signed-in user could act on. The front server sends for itself, the relay, the page and the
printer connector; the page and the connector load no Sentry library and talk to no outside
service (`tests/test_sentry_imports.py` reads `wizard/src/`, `onshape/src/` and
`delivery/connector/` for an import, a script source or an address naming Sentry). The lines
the front server gathers from the slice service are never routed: the slice service sends its
own (`tests/test_sentry_gathering.py`).

**From a line to Sentry.** `Log.write_as` keeps the line for the log bucket and then hands a
copy to `Sender.route` (the log's `sentry`, which `create_app` sets on a real `Log`). Before
keeping it, the writer asks `Sender.would_error(component, event, fields)` whether the line's
row can make an error and, if so, puts `incident` on the line (`secrets.token_hex(6)`, 12
lowercase hexadecimal digits), whether or not a limit then holds the error back; the error
carries the same id, so `--incident` finds its whole line ([Reading](#the-log)). The two lines
the log writes of its own failure, `log_bucket_unwritable` and `log_lines_dropped`, are not
written through `write_as`; `Log._own_failure` gives each an incident and routes it where it
is made.

**Every event has a row**, `sentry.ROUTES[component][event]`, and every event of the printer
connector's telemetry the one row `CONNECTOR` (`row_of`). A row's `build(sender, line)` gives
its offers: an error, a log line of one of the contract's kinds, an early warning, a count of
an error with no identity, or a sweep run's end. An event with no row is sent nowhere and
counted in `unrouted`; `tests/test_sentry_routes.py` reads every literal event passed to a
write in `penguin_front` and in the relay's package with `ast` and fails naming each event
with no row, saying "give the event a row in `sentry.ROUTES`". The rows:

| Line | Sentry |
|---|---|
| front `error`, a code of kind `SERVICE` (`errors.FRONT_REPORTS`, `ONSHAPE_REPORTS`; a code in neither is taken as `SERVICE`), signed in | Error `<Request, Upload or Delivery job> failed inside the service: <code> (front server)`, fingerprint `[front, <code>, <subject>]` |
| front `error`, `front.unexpected` | Error whoever asked: with the exception fields an unexpected failure, `Unexpected failure: <class> in <top frame's function> (front server)`, fingerprint `[front, <class>, <top frame's file>, <function>]`; without them as the row above |
| front `error`, `front.sign_in_unavailable` | Error, though nobody is signed in |
| front `error`, a code of kind `USER`, signed in | Line `user_failure` |
| front `error`, any other code with no identity | Nothing; counted by code in `unsigned_errors`, on the sweep's finish line |
| front `error`, a `delivery.*` code | By the relay's kind, then as the rows above: `error_kind` when the line carries it, else asked of the relay's table (`penguin_delivery_relay.errors.kind_of`), as for the front server's own `error` line of a report the relay answered (`printer.PassedReport`), which carries no kind |
| front `error`, a `slice.*` code | Nothing: the slice service's own line is the one sent |
| `reduced_form`, hosted | Error `Front server in its reduced form: <sign_in, buckets or other> (front server)`, fingerprint `[front, reduced_form, <what>]`; nothing on one machine |
| `front_server_restarted` | Error, fingerprint `[front, restarted_without_stop]` ([Two front servers at once](#two-front-servers-at-once)) |
| `slice_accepted` | Line `slice_accepted` |
| `sign_in_failing` | Error `Sign-in failing: 3 in a row with none finished (front server)`, fingerprint `[front, sign_in_failing]` |
| `refused`, signed in | Line `user_failure`; nothing with no identity |
| `background_work_late`, `background_work_failing` | Error `Background work late: the <work> has not finished for <n> minutes (front server)`, or `Background work failing: the <work> (front server)`, fingerprint `[front, <event>, <work>]` |
| `background_work_recovered` | Line `container` |
| `slice_job_lost` | The slice job's finish line (`run`, `outcome` `lost`, `waited_s`, `duration_s`), and an error `Slice job lost with its slice service process (front server)`, fingerprint `[front, slice_job_lost]`, with `jobs` |
| `sliced_file_lost` | Error `Sliced file lost before it was stored (front server)`, no finish line (the slice service sent the slice job's) |
| `log_bucket_unwritable`, `log_lines_dropped`, `log_files_failed`, `slice_log_unavailable` (the slice service not answering) | Error `<Log not written, Log lines dropped, Log files or Slice service not answering> failed: <event> (front server)` |
| `slice_log_cursor_unwritten`, `slice_log_cursor_unreadable`, `slice_log_lines_dropped`, `slice_log_lines_unreadable`, `relay_start_failed`, `relay_stop_failed`, `loop_failed`, `following_failed`, `slice_use_failed`, `slice_record_unwritten`, `sliced_file_expire_failed`, `abandoned_writes_failed`, `newest_record_unwritten`, `newest_record_unread`, `newest_record_unrefreshed`, `record_unreadable`, `plate_needs_unreadable`, `plate_needs_unread`, `slices_entry_unreadable`, `previous_key_connectors_unlisted`, `connector_py_refused`, `connector_signature_not_read`, `connector_version_not_read`, `configuration_invalid`, `configuration_history_failed`, `configuration_converted_left_out`, `sliced_sha256_unwritten`, `last_printer_unread`, `last_printer_unwritten` | Error `Background work failed: <event> (front server)`, fingerprint `[front, <event>, <subject>]` |
| `unexpected_exit`, `thread_failed` (the excepthooks, below) | An unexpected failure, as `front.unexpected`'s |
| `loop_guard_tripped` | Error `Loop guard tripped: <where> (front server)`, fingerprint `[front, loop_guard_tripped, <where>]` |
| `onshape_call` whose `rate_limit_remaining` is under `ONSHAPE_LEFT_ALERT` (250) | One error a Pacific year, `Onshape's allowance nearly spent: <n> calls left (front server)`, fingerprint `[front, onshape_allowance, <year>]`, kept `once` |
| `sweep_started`, `sweep_progress`, `sweep` | The sweep's run lines `start`, `progress` (`outcome` `running`) and `finish` (`outcome` `ok`), `work` `sweep` |
| `sweep_failed` | The finish line with `outcome` `failed`, and an error as background work |
| `sweep_item_failed` | Error `Sweep item failed: <state>, <class> (front server)`, fingerprint `[front, sweep_item_failed, <state>, <class>]`, within its run's limit |
| `early_warning` | Line `early_warning`, once while it stands, by component, `warning` and `subject` |
| `slow_request`, `request_summary` | Line `slow` (under the slow ceiling), line `summary` |
| `start`, `stop`, `front_server_stood_down`, `slice_log_process_changed`, `connector_version_offered` | Line `container` |
| `stop_requests_cut`, `stop_storing_cut`, `stop_background_cut`, `answer_after_stop`, `stop_connector_answers_cut`, `cookie_key_made`, `relay_key_made`, `dev_identity_reachable` | Line `container`, warning |
| `panel_lines_dropped` | Line `user_failure`, warning, no code |
| `slice_submitted`, `kept_route_request`, `configuration_edited`, `slice_unknown`, `load`, `sign_in`, `sign_in_trip`, `start_refused`, `front_server_newest`, `front_server_took_up` and every other front event | Nothing (`start_refused` because the sender may not exist yet and the DSN may be the setting refused; Railway's health check reports it) |
| relay `record_write_failed`, `records_unread`, `record_unreadable`, `record_remove_failed`, `tick_failed`, `connector_request_failed`, `send_choice_failed`, `connector_in_two_groups` | Error `Relay work failed: <event> (relay)`, within the connector's limit when the line names a connector |
| relay `printer_report_unread` | Error `Printer report not read: <model> (relay)`, fingerprint `[relay, printer_report_unread, <model>, <field>]`, a model or field not of the form `[A-Za-z0-9 ._-]{1,32}` read `unreadable`; for every model |
| relay `printer_unknown_to_relay` (stage 2) | Error `Relay work failed: printer_unknown_to_relay (relay)`, fingerprint `[relay, printer_unknown_to_relay, <printer>]` |
| relay `printer_model_not_yet_seen` (stage 2) | Error `Printer of a model not yet seen: <model> first reported by <printer name> (relay)`, fingerprint `[relay, model_not_yet_seen, <model>]`, sent once for each model (`once`) |
| relay `printer_record_upgraded` (stage 2) | Line `container` |
| relay `configuration_history_failed` (stage 2, the history writer's) | Error as background work, as the front server's own |
| relay `send`, `202` and not a repeat | The delivery job's start line (`delivery`, `connector`, `bytes` from `size_bytes`) |
| relay `delivery` (a page asking a delivery job's progress) | Nothing |
| relay `delivery_stage`, `delivery_restored` (with `restored` true), `delivery_progress` | The delivery job's progress lines |
| relay `delivery_ended` | The delivery job's finish line: `outcome` `ok`, `failed` or `stopped` from `ended`, the relay's `code` as `error_code`, `to_printer_s`, `printed_s`, `size_bytes` |
| relay `delivery_quiet`, `connector_offline`, `printer_outage` | Line `printer_event` |
| relay `printer_messages_near_ceiling` | Early warning `printer-messages-high`, by connector |
| every other relay event | Nothing |
| connector telemetry with a verified token, event `error` | Error `Printer connector failed: <class> in <function> (printer connector)`, fingerprint `[connector, error, <class>, <file>:<function>]`, within the connector's limit; `trace` and `kind` dropped, `frames` and `exception_class` rebuilt from what the connector's own code defines (below) |
| connector telemetry with a verified token, `level` `warning` | Early warning `connector-warning`, by connector, printer and event |
| any other connector telemetry, and any without a verified token | Nothing |
| wizard `failure_report` | By `reports.WHAT_KINDS`: a `what` of the service's kind (`layout_failed`, `page_failed`) an error `Page failed: <what> on the <step> step (page)`, fingerprint `[page, <what>, <step>]`; one a user can act on (`part_not_drawable`, `storage_refused`, `storage_cleared`, `drawing_context_lost`) a line `user_failure`; `loop_guard_tripped` an error `Loop guard tripped: <step> (page)`; the notes (`printer_case_shown`, `last_ending_badge_shown`, `last_ending_seen`, `source_chosen`, `camera_picture_not_shown`, from stage 2 `printer_chosen`, `catalog_lost_shown`, `printer_type_none`, and from stage 3 `config_file_chosen` and `config_history_downloaded`) nothing |
| wizard `drawing_report`; the panel's lines (`onshape` `panel_*`) | Nothing |

**What each carries** (`Sender._common`; the contract's names). `component` is the line's,
`wizard` becoming `page` and `onshape` `front`. `code_or_event` is the error code on an error
or a `user_failure` line, else the event. `subject` comes from a fixed set, never free text:
the request's route template (Flask's `url_rule`), else its method and the first segment of
its path when that is one of `FIXED_PREFIXES`, else `other`; outside a request, the work's
name, a failed loop's name or the event; the page's step for the page's reports. `release`
is `PENGUIN_RELEASE_COMMIT` (`RELEASE_VARIABLE`), which the deploy command sets, else the
version; `version` is `PENGUIN_VERSION`; `user_key`, and `user_name` from the request's
identity or the line; `group`; `serial_end`, the last four characters of a serial number on
the line. Every log line carries `kind`, its kind's name, which the deploy command's read
commands ask by (`kind:repeat`, `kind:run`); its attributes go as text, a number or a yes or
no, a list or an object as its JSON. An error carries `incident` and `title`, under
`TITLE_CHARS` (100), its variable part cut by `fit`; its tags are `component`,
`code_or_event`, `subject`, `release` and `incident`, Sentry's `user.id` the user key and
`user.username` the user's name. A repeat line's `fingerprint` is the fault's fingerprint
with its parts joined by `|`. The front server's sender passes every field the gate does not
drop, under the line's own name (the design's "every other field goes"); a reader relies only
on the contract's names.

**The exception fields.** A failure line written from an exception carries
`exception_class`, `exception_message` and `frames` beside its `trace` text
(`errors.frames_of(exc)`: the frames oldest first, at most the innermost `FRAMES_KEPT`, 50,
each `file`, `line`, `function`, the file named from the folder after the last
`site-packages` or `src`, never by the machine's path): `front.unexpected`,
`relay_start_failed`, `loop_failed`, `relay_stop_failed`, `following_failed`,
`unexpected_exit` and `thread_failed`, and the relay's own failure lines. The router never
parses `trace`.

**The gate** (`Sender.gate`, `Sender.scrub`), the one place an error or a line is built:

- **The never fields are dropped by name, at any depth** (`NEVER_FIELDS`): part and instance
  names and the panel's picks (`parts`, `instances`, `where`, `part`, `instance`,
  `other_instance`, `missing_parts`, `picks`, `description`, which drops a sliced file's
  one-line description); geometry and file contents (`body`, `size_mm`, `volume_mm3`,
  `triangles`, `sha256`, `part_sha256`); secrets, headers, cookies and query strings
  (`access_code`, `token`, `cookie`, `authorization`, `code_hash`, `token_key`, `headers`,
  `query`, `query_string`, `state`, `download`, `tokens`, `secret`); whole serial numbers and
  the printer's own messages (`serial`, `printer_serial`, `serial_mark`, `printer_message`,
  `message_text`); addresses (`address`, `printer_address`, `from`, `to`, `address_now`,
  `address_then`, `client`, `x_real_ip`, `remote_addr`, `ip`). Some only on some events
  (`NEVER_ON`): `name` on `part_uploaded`, `file` on the delivery and sliced file lines, `code`
  on the pairing lines. `state` is kept on `sweep_item_failed`, `printer_outage`,
  `connector_offline` and `delivery_quiet`, where it names a state of work
  (`STATE_KEPT_ON`). Every other field goes.
- **In every string, the exact value of each value in hand is replaced** by `[removed]`, the
  longest first, none shorter than `SHORTEST_IN_HAND` (4, the relay's shortest access code)
  looked for: each secret the process
  holds (both cookie keys, the Onshape app's secret, both relay keys in each written form, the
  R2 key id and secret, the DSN and its key); the request's `Cookie` header and each cookie's
  value, its `Authorization` and the credential in it, and the user's Onshape tokens on the
  request's identity; what a thread holds through `sentry.holding`: a thread a request hands
  work to, which only a pick's read is (`picks._read_pick`, the user's tokens as handed in and
  as renewed), no other path of the front server holding a user's token or cookie, and from
  stage 2 a printer request's own thread holding an addition's, a connection change's or a
  fetch's serial number, IP address and access code for the rest of the request
  (`printer._hold`,
  [Several printers: the front server's half](#several-printers-the-front-servers-half)); and the
  relay's `values_in_hand()` at that moment (the serial numbers, addresses and access codes
  it holds, [the relay and its caller](../contracts/relay-caller.md)). Then every address
  becomes `[address]`, by the rule the three senders share (`replace_addresses`, held by the
  cases of [contracts/examples/sentry-addresses.json](../contracts/examples/sentry-addresses.json)).
  Each replacement counts in `values_replaced`.
- **Each text is then cut** at `SENTRY_TEXT_CHARS` (8,192), the error or line then carrying
  `cut` true: replaced first, so a value in hand across the cut never leaves in part; the
  log bucket keeps it whole.
- **Free text that quotes a part name is sent:** Orca's warnings, an exception's message, an
  account of a failure. That is the design's known limit; the slice service's placement
  failures, which name parts, are the slice service's to hold back.
- **The library's own hooks keep only the allowed envelope:** `before_send` keeps
  `ENVELOPE_KEYS`, the contexts `runtime` and `trace`, the user's `id` and `username`, and of
  an exception its type, value and each frame's `filename`, `lineno`, `function` and
  `in_app`; `before_send_log` keeps the library's seven keys of a log line (`LOG_KEYS`; a line
  without `trace_id` is dropped at Sentry) and every `sentry.*` attribute, and scrubs the
  other attributes and the body again, with the line's own `event` as the gate had it (so
  `state` stays on the lines of `STATE_KEPT_ON`).

**One order for every limit** (`Sender.decide`, a fault named by its fingerprint joined by
`|`; first match wins):

1. **The repeating rule.** A fault in the record and not new again sends a `repeat` line at
   most once each `REPEAT_LINE_S` (60 s), with its `count` since the last and `first_sent`,
   and counts against nothing below. A fault is new again when quiet `RETAIN_S` (7 days),
   when last seen before the running release started (`release_started`), or when its last
   error is `RESEND_S` (7 days) old. A `once` entry is never new again; the record holds at
   most `ONCE_ENTRIES` (200) of them, past which a new `once` fault is a line. Of its other
   entries (faults and early warnings) it holds at most `FAULT_ENTRIES` (1,000): past it the
   held entry seen least recently is let go first, then the entry seen least recently, and a
   merged record is held to the same bound; a fault let go is new again when next heard, as
   one quiet past `RETAIN_S`, so the day's share still bounds what it sends.
2. **Its source's limit.** One sweep run sends at most `SENTRY_ERRORS_PER_RUN` (20) errors,
   then lines, and at its end one error `Sentry errors held: <n> in sweep <run> (front
   server)`; one printer connector's reports make at most `SENTRY_ERRORS_PER_CONNECTOR_DAY` (5)
   errors a UTC day, a held one sent as a `connector` line.
3. **The record unread.** Until the record is read, at most `SENTRY_ERRORS_UNREAD` (5).
4. **The day's share.** `SENTRY_ERRORS_PER_DAY` (20) a UTC day. Past it an error is a line of
   its kind with `held` true and its title, and once that day one more error, `Sentry errors
   held: front server reached its 20 today (front server)`.

A fault held back is remembered as held and sends its error once a limit allows.

**Line ceilings**, for each process and UTC day (`CEILINGS`): `RUN_LINES_PER_DAY` (3,000)
start and finish lines, `RUN_PROGRESS_LINES_PER_DAY` (10,000) progress lines,
`SLOW_LINES_PER_DAY` (2,000) slow lines and `OTHER_LINES_PER_DAY` (3,000) others. A line past
its ceiling is held, counted in `lines_held` (and a slow one in `slow_lines_held`), and the
first of each day printed: `sentry: lines held: <ceiling> lines past <n> today`.

**An early warning** is a line sent once while it stands: its entry in the record, under
`warning|<component>|<warning>|<subject>` (the connector's and the relay's by their own
keys), follows the repeating rule's three ways of being new again.

**The record of faults sent** is `sentry/sent.json` in the state bucket (`RECORD_NAME`,
`format` 1): `day`, `errors_today`, `release_started` (`<release>@<UTC milliseconds>`) and
`faults`, each `first`, `last`, `sent`, `held` and `once`. `server.build` reads it before the
application is made, so that what the application writes as it is made (its reduced form) is
decided against it: none there is an empty record, read; a state bucket that does not answer
leaves it unread, read again at the next round. After each minute's log file the log's loop
calls `Sender.round`, which sets `release_started` when the release changed, lets go of
entries quiet past `RETAIN_S`, and writes the record at most once each `RECORD_WRITE_S`
(60 s), by the front server at work only (`newest.working`), under the marker it read
(`if_marker`, or `if_absent`); a write refused because another front server wrote it is read
again and merged (the union of faults, the latest moments, the larger count), up to three
tries. A stood-down front server writes nothing. At the stop the front server at work writes
it once after the drain, and the excepthooks write it at once. Nothing writes it inside a
request, so a state bucket that hangs on the write holds no answer.

**The library** (`init_sdk`, from `serve`, only when the settings give a DSN): started with
`default_integrations` and `auto_enabling_integrations` off and the atexit integration alone
(`shutdown_timeout` 0), so nothing of the library's captures by itself; no local variables,
an empty `server_name`, no breadcrumbs, logs on; `environment` `production` when the DSN is
required, else `development`; the release. Its transport (`CountingTransport`) counts what it
drops in `sentry_drops` and prints each reason and category once (`sentry: not sent: <reason>
(<category>)`); its batcher of log lines waits `PENGUIN_SENTRY_LOG_FLUSH_S`. The fake
sender's two doors, `SENDER` (errors) and `LINE_SENDER` (log lines), then become the
library's; with no DSN they send nowhere, and the gate, the record, the ceilings and the
counts all still run (`tests/test_sentry_no_dsn.py`). **Nothing is sent or flushed inside a
request:** the library sends from its own thread, and the one flush is the stop's, after the
calls of `ctx["at_drain_end"]` and the record, within what is left of the stop's bound and at
most `SENTRY_FLUSH_S` (2 s), besides an excepthook's. `shutdown` closes the library when
serving ends.

**Its own faults never reach a write:** `route` never raises; a fault building a row prints
`sentry: not sent: <class> building <event>` at most once each `FAULT_PRINT_S` (60 s) and
counts `route_faults`.

**The excepthooks** (`install_hooks`, from `serve`, put back when serving ends):
`sys.excepthook` writes `unexpected_exit` and `threading.excepthook` writes `thread_failed`
(with `thread`, the thread's name), each with `trace` and the exception fields, so its row
offers it to the gate; then the record is written at once, the library flushed for at most
`SENTRY_FLUSH_S`, and Python's own hook called.

**The printer connector's frames** (`Sender.connector_frames`, `connector_class`): the
connector's telemetry carries its `trace` as text, `module:function:line` joined by ` > `. A
frame is kept only when its `module:function` is one the connector's own code defines, read
with `ast` from its package when the front server packs the connector
(`sentry.connector_names`, `ConnectorFiles.known_functions`), and its line is a whole number
under 100,000; any other is dropped and counted in `frames_dropped`. The Rust connector knows the
place of a panic and not its function, so it sends one frame `module:line`: that is kept when
`module` is one of its own (from the connector version's `names.json`), with `function`
`unknown`, and the title and the fingerprint then name the line (`run_loop line 1330`,
`run_loop:1330`). A `kind` that is neither
a built-in exception nor a class of the connector's own becomes `other`. The title is built
only from what is kept, so nothing the connector sends as text reaches a title.

**The counts on the sweep's line** (`Sender.counts`, given as `ctx["sentry_counts"]` to the
sweep's `counts`): since the last sweep, each of `unsigned_errors` (by code), `errors_sent`,
`sentry_drops`, `lines_held`, `slow_lines_held`, `route_faults` and `values_replaced` that is
not zero; a quiet sweep's line is as it was.

**The test send** (`python -m penguin_front sentry-test --mark <M>`, `sentry.test_command`;
the plan's decision 7, no route added for it): `M` is 12 lowercase hexadecimal digits. It
sends one error, fingerprint `[front, test]`, title `Sentry test error (front server): <M>`,
and one `container` line titled `Sentry test line (front server): <M>`, through the front
server's own gate and library, with `PENGUIN_RELEASE_COMMIT` as its release. It plants the
DSN's key, the documentation-range address `192.0.2.61` (`PLANTED_ADDRESS`), and a made-up
serial number and access code (`PLANTED_SERIAL`, `PLANTED_ACCESS_CODE`) given to the gate as
values in hand, none of which may arrive. It writes no record and moves no share, and
flushes for at most `TEST_FLUSH_S` (10 s). Status 0 when both left, 1 when the library
dropped one, 2 for an argument or a setting refused, or no DSN. The deploy command's
`sentry-hosted-test` runs it inside the front container.

### The lines written for Sentry

Each is one line through `Log.write`, kept whole in the log bucket like any other, and
routed by its row above. Built Wed 2026-12-16 and tested at the log line, with no Sentry; the
join of each with its row is `tests/test_sentry_front_lines.py` (J3).

- **The accepted line** (`slice_accepted`: `job`, `profile_name`, `profiles_matching`,
  `override_count`, `plate_id`, `submission_id`, `user_name`, with `user_key`, `group` and
  `slice`). The slice service never learns a group's names, so this line joins the group, the
  user and the profile's name to the slice service's own lines by `job`. Only a following that
  `POST /api/slices` starts, not a repeat's, is handed what the line needs: the plate
  configuration's `printer`, `filament`, `process` and `overrides`, read from the body already
  in hand (`slices.plate_profile`). The following's own thread writes the line once, first
  (`Follower._accept`), so the submit request reads nothing more. The profile is found there
  (`slices.accepted_profile`) from the group's configuration (`config/<group>.json`, or the
  built-in default where there is none or one that cannot be used): among the profiles whose
  printer, filament and process are the plate's and whose every override the plate holds with
  the same value, those with the most overrides. One: `profile_name` its filament's name and
  its own (`PETG Structural`), `profiles_matching` 1. None, or a tie: `null` and the count. A
  plate that cannot be read gives `null` and 0, a configuration the state bucket does not
  give `null` and `null`, and a fault finding it writes `following_failed`; the line comes
  all the same. A following started by collecting at start or by a page's ask writes none.
- **A slice job lost with its slice service process** (`slice_job_lost`: `job`, `waited_s`
  and `duration_s` as far as the following knows, from its start and the first report past
  `queued`, `marked`). The one trigger is the following's own call answered
  `slice.unknown_job` before any final report reached it (`Follower._lost`); a lost slice job
  is never inferred from a line. The mark `sliced/sentry/lost/<job>.json`
  (`following.lost_mark_name`, three segments, so the sweep, which takes only
  `sliced/<user key>/<leaf>`, never reads one, and the lifecycle rule on `sliced/` removes it)
  is written with `if_absent` on the following's thread before the line: a mark already there
  (another front server, or this one before a restart) says nothing, and a state bucket that
  does not answer says it with `marked` false, at most once for each front server alive.
  `slice.unknown_job` after a final `done`, and `slice.file_gone` with no `stored` or
  `failed` record, are the sliced file's loss, `sliced_file_lost`, never a second finish line.
  When the front server and the slice service restart together nobody reports the loss:
  Sentry shows the slice service's start line with no finish.
- **Sign-in failing** (`sign_in_failing`: `codes`, the three). `signing_in.FailingInARow`
  counts, in memory across every address, the callbacks with a trip open that fail
  `front.sign_in_failed` (the trip's cookie found and its value held) or
  `front.onshape_unreachable`; at `SIGN_IN_FAILURES_IN_A_ROW` (3) it writes the line and
  counts again, and every finished sign-in starts the count again. `front.sign_in_refused`,
  `front.sign_in_limited` and a callback with no trip open never count.
- **The failure check** (`penguin_front.failure_check`, registered on the application, its
  loop in `ctx["loops"]`). Every `FAILURE_CHECK_S` (60) the front server at work judges each
  piece of background work from moments it already holds, the ones the report of the joints
  reads:

  | `work` | Late after (`LIMITS_S`) | Failing when |
  |---|---|---|
  | `sweep` | 1,500 s since its last finish | its last run ended `failed` (`Sweeper.last_outcome`) |
  | `log_file` | 180 s since the log bucket's last answered write | its last write was refused |
  | `slice_log` | 60 s since the gathering last read the slice service's log, not judged while `slice_log_unavailable` stands (a silent slice service is that one error, not two) | not judged |
  | `relay` | 60 s since the relay's last finished tick (`last_tick_at`) | not judged |

  Before a work's first finish, lateness counts from the check's own first run. A work with
  nothing to judge it by is not judged (a log with no bucket, no relay, or a relay that tells
  no tick). A work newly in the list writes `background_work_late` or
  `background_work_failing` (`work`, `since`, `limit_s`) once while it stays (a change of
  reason writes the new one), and leaving the list writes `background_work_recovered`. `since`
  is the last good moment when late, the failed run's or write's moment when failing. **The
  relay's rounds are judged late only, never failing:** a tick that keeps failing finishes
  none, so it turns late after 60 s, and each failed tick is already its own Sentry error
  (`tick_failed`). This is a stated limit, recorded in the backlog of
  [the plan](../docs/plans/penguin-slicer-plan.md#known-future-work). A stood-down front
  server runs no check and reports nothing failing. The list is the report of the joints'
  `failing` ([Running hosted](#running-hosted)). At the drain's end the check's module also
  marks the newest front server's record stopped (`Newest.mark_stopped`,
  [Two front servers at once](#two-front-servers-at-once)).
- **Slow requests and summaries** (`penguin_front.requests_timing`). Every request of the
  page's is timed from the first byte the WSGI application sees to its answer's last byte
  handed to waitress (a progress stream to its first report), every request of the printer
  connector's the same through the relay's own WSGI application, which `register` wraps, and
  each call out to the slice service, R2 and Onshape around the call (their clients' `timer`).
  Nine types (`PENGUIN_SENTRY_SLOW_S`, the contract's table): `entry` (`GET /`, `/app`, `/signin`,
  `/signin/callback`), `transfer` (`POST /api/parts`, a sliced file served), `stream_first`
  (the two progress streams), `page` (every other request of the page's), `connector`,
  `connector_fetch`, `call`, `store` and `onshape`. The health routes and the connector's held
  sync are not timed, nor is the page's fetch of a camera picture, which the relay holds. A request past its type's threshold writes `slow_request`
  (`direction` `in` or `out`, `type`, `route` a template, never the path, the query string or a
  host, `method`, `status`, `duration_s`, `bytes`, `in_flight`, `threads_in_use`, and
  `user_key` when signed in); a request with no signed-in user writes none, but for the entry
  type and the connector's requests whose token was not refused. Every request is counted in
  the summary: every `PENGUIN_SENTRY_SUMMARY_S` (300 s), from its own loop in `ctx["loops"]`,
  and once more at the drain's end, one `request_summary` for each type with a request in the
  interval (`count`, the buckets `b_0_1` to `b_inf`, `p50_s`, `p90_s` and `max_s` by nearest
  rank, `status_5xx`, `status_4xx`, `threads_max`). A summary of the page's requests whose
  `p90_s` passes `SLOW_P90_ALERT_S` (5.0) over at least `SLOW_P90_MIN_COUNT` (10) requests
  writes the early warning `requests-slow`. The thresholds start unmeasured: after two weeks
  of summaries they are moved to where the summaries show the bulk (the backlog entry
  "Slow-request thresholds moved").
- **The early warnings** (`early_warning`: `warning`, `subject`, `share`, `limit` and the
  figures of that warning), each written once while it stands: `memory-high` from the `load`
  line when the resident memory reaches `MEMORY_HIGH_SHARE` (0.75) of the cgroup's
  `memory.max` (`load.memory_limit_bytes`; none where it cannot be read or is `max`);
  `store-retrying` (`early_warnings.StoreRetries`) when the state bucket is tried again
  `STORE_RETRIES` (5) times in one storing of a sliced file or in any `STORE_RETRY_WINDOW_S`
  (60 s), counting only the storing's steps the state bucket refused; `run-slow` from a sweep
  past `RUN_SLOW_SHARE` (half) of its interval; `requests-slow` (above); and from the relay
  `printer-messages-high` (`printer_messages_near_ceiling`) and from a paired connector
  `connector-warning`, which the rows make.
- **The sweep's run lines.** Each sweep of the front server at work writes `sweep_started`
  with its run id (`secrets.token_hex(6)`), `sweep_progress` (`run`, `elapsed_s`, `checked`)
  each time another `SWEEP_PROGRESS_S` (60 s) has passed, judged between two items, and ends
  with `sweep` carrying `run`, `duration_s` and the sender's counts beside its own, or
  `sweep_failed` with `run` and `duration_s`; `sweep_item_failed` names the run too.
- **The restart without a stop** (`front_server_restarted`) is under
  [Two front servers at once](#two-front-servers-at-once).

### Tests

- Each kind of line above is written by a test that causes it, and holds the fields listed.
- On a fake clock, a minute's gathered lines of every component (the front server's, the
  stand-in slice service's, the page's reports) are written as one new file under its year,
  month and day folders, named in UTC; nothing is written to a file already written
  (`tests/test_log.py`, built).
- The log folder unwritable keeps the lines for the next minute; lines past the bound are
  dropped oldest first and counted; a failing standard output changes nothing (built).
- The stand-in slice service's lines gain the group of their slice job, are fetched in order
  with the last number passed back, and none is fetched twice; a `more` answer is followed at
  once; a changed `process` starts again from `0`; a `dropped` count is written as a line
  (built: `tests/test_gathering.py`, with the cursor across a restart, a slice service that
  does not answer, every answer of another form, an `n` past what the answer can hold, a
  line naming another component, and a gathering broken off that still saves where it
  stopped; and in `tests/test_server.py`, the running server's gathered line in the log
  folder's file with its group, and its gathering ended by its stop).
- One slice service process at a time: one met before is asked from its own last line, never
  from `0` again, across old, new, old, new
  (`test_a_process_met_before_goes_on_from_where_its_gathering_stopped`); the processes met
  are bounded. A cursor that cannot be written keeps its lines; lines of a gathering whose
  cursor is refused never reach the log (`tests/test_two_front_servers.py`).
- Gathering every 5 seconds, and the receipt (built, item 19, on the fake clock, in
  `tests/test_gathering.py`): an answer saying `stopping` with lines is followed at once by
  the asking that is its receipt; one with no line is not; the stand-in drained between two
  gatherings is gathered at the next and exits on its receipt, every line gathered; one
  nobody gathers exits at its bound of 10 seconds; an answer without `stopping` reads as
  before; a `stopping` that is not a boolean is not the log.
- A stop writes the gathered lines before the process ends (built:
  `tests/test_server.py`, a second stop during the stop among them; and across real
  processes against the fake of R2 by `make -C front image-check-local` and `image-check`).
- No line written during the whole fast suite contains the cookie, an Onshape token, a cookie
  key, the relay's secret key, a connector's token or a pairing code; the test searches every
  line for the values the suite used (built: after every test,
  `tests/conftest.py` with `tests/secret_watch.py` searches every line the log writes,
  prints or gathers, every line given to a test's stand-in for the log, and every answer of
  the front server, its headers but `Set-Cookie` and its body when held whole, for every
  cookie key given or made, every cookie sealed, every token the stand-in for Onshape
  issued, and from phase 5 every relay secret key given or made, every pairing code a page
  typed, in its three forms, and every connector's token that reached the stand-in relay;
  `tests/test_no_secrets.py` shows it finds one in each place. The relay's answers to a
  connector bypass the web framework and are not searched: they are the relay's, and carry a
  connector's token by design when it collects one).
- The relay's lines and the connectors' telemetry, handed to the `log` the front server
  supplies, are written as the contract's two examples, field for field and in their order,
  to standard output and the minute's file under the day in UTC; a connector's telemetry
  request over HTTP through the running server reaches both once (built:
  `tests/test_relay_log.py`).
- The log folder failing to be written leaves every answer unchanged (built).

The sender to Sentry and the lines written for it (built Wed 2026-12-16, each in
`make -C front test`, waiting on events and never on a duration, reaching nothing beyond
loopback; `tests/conftest.py` gives the fake sender as the fixtures `sentry_sent` and
`sentry_lines` and refuses a DSN that is not loopback, and `tests/sentry_ingest.py` is the
fake ingest, a receiver on loopback port 0 that can answer, refuse or hold a request until the
test releases it):

- Only `sentry.py` imports `sentry_sdk`, nothing outside the gate captures (read with `ast`),
  and no file of the page, the Onshape integration or the connector names Sentry
  (`tests/test_sentry_imports.py`).
- Every literal event of `penguin_front` and the relay has a row; an event with no row at run
  time counts in `unrouted` (`tests/test_sentry_routes.py`).
- Each row as the table says, table-driven from a line per row, and Onshape's allowance under
  250 one error a Pacific year (`tests/test_sentry_rows.py`); the page's `what` kinds
  (`tests/test_reports.py`, additions).
- `incident` on every line whose row can make an error, held or not, and the two lines that do
  not pass `write_as` routed (`tests/test_log.py`, additions).
- The gathering routes nothing, though its lines hold every planted value
  (`tests/test_sentry_gathering.py`).
- The never fields dropped at any depth, every other field kept, each text cut with `cut`, and
  each kind of value in hand and both address shapes replaced and counted
  (`tests/test_sentry_gate.py`).
- **The planted values**, on every path of the front server's, the page's and the
  connector's, against the stand-in relay's `values_in_hand()`: none but a part name in free
  text arrives, and with the replacement turned off it fails naming each kind
  (`tests/test_sentry_planted.py`, which alone registers its planted values with the gate
  rather than with the suite's secret watch); and **J1**, the same on every relay path with
  the real relay's `values_in_hand()` and its exception fields: a planted serial number and
  address arrive nowhere but as the serial's last four characters, and with the relay's values
  in hand taken away the serial number would leave (`tests/test_sentry_planted_relay.py`).
- **The order of every limit** on a moved clock: a fault every minute for 7 days is one error
  and its repeat lines; one more after the release changes; repeating 8 days gives two; quiet
  8 days then back gives two; the day's share plus one gives the share, the held error, a line,
  and the last fault's error the next day; `once` never resent and bounded; a connector's
  sixth; a sweep's 21st and its run's end error; the record unread (`tests/test_sentry_decide.py`).
- The record written at most once a minute by the front server at work, a refused write merged,
  a stood-down one writing nothing, the excepthook writing at once, and a hanging state bucket
  holding no request (`tests/test_sentry_record.py`).
- Titles under 100 characters with the longest name of each field, the unexpected failure's
  title, tags, fingerprints and `subject` from the fixed set (`tests/test_sentry_titles.py`);
  the connector's frames and classes kept and dropped (`tests/test_sentry_connector.py`); the
  exception fields on each line that holds an exception
  (`tests/test_sentry_exception_fields.py`).
- No DSN: starts, sends nothing, everything before the send still runs; a DSN not of its form
  printed once (`tests/test_sentry_no_dsn.py`). The excepthooks (`tests/test_sentry_hooks.py`).
  The router's own fault, the transport's drops, and a stuck library whose transport waits on
  an event the test releases while requests are answered and a sweep finishes
  (`tests/test_sentry_faults.py`). The four ceilings
  (`tests/test_sentry_ceilings.py`). The front server's kinds and attributes equal the
  contract's example for `front`, both ways (`tests/test_sentry_events_contract.py`, one of
  the three contract tests, J4).
- `sentry-test` against the fake ingest: one error and one line ending in the mark, no planted
  value arriving, no record written, status 1 on a drop (`tests/test_sentry_test_command.py`).
- The envelope, a real `sentry_sdk` with a transport in memory: every key within the allowed
  envelope and a planted local value nowhere (`tests/test_sentry_envelope.py`).
- **The real process** (`tests/test_sentry_real_process.py`), what no fake sender shows: the
  front server under waitress on port 0 sends to the fake ingest with
  `PENGUIN_SENTRY_LOG_FLUSH_S` and `PENGUIN_SENTRY_SUMMARY_S` at 0.05; a request raising with
  planted values in its query string, a header, a cookie and its body arrives with none of
  them and no `request`; the `request_summary` sent from the background round arrives after
  the answer; an ingest that never answers holds no request.
- The accepted line: only a submission's following writes it, once, each built-in profile
  named, a changed setting giving `null` and 0, a tie giving `null` and its count, a
  configuration that cannot be read giving `null` with the line still written, the submit
  request reading nothing more (`tests/test_slice_accepted.py`).
- The lost slice job: one mark and one line; none from a second front server on the same
  bucket; `marked` false when the mark cannot be written; `sliced_file_lost` after a final
  `done`; the sweep reading no mark (`tests/test_slice_lost.py`).
- Sign-in failing at the third and not the second, a finished sign-in between, and the three
  codes that never count (`tests/test_signing_in_failing.py`).
- The failure check on a moved clock, each work late, failing and recovered, the gathering not
  judged while the slice service is silent, the relay judged by a stand-in's `last_tick_at`,
  a stood-down front server checking nothing (`tests/test_failure_check.py`); and **J5**, the
  real relay's `last_tick_at` left past its limit giving `background_work_late` for its
  rounds (`tests/test_sentry_relay_ticks.py`).
- Slow requests and summaries, the excluded requests, the calls out timed
  (`tests/test_requests_timing.py`); the early warnings (`tests/test_load.py`, additions, and
  `tests/test_early_warnings.py`); the sweep's run lines (`tests/test_sweep_runs.py`).
- **J3** (`tests/test_sentry_front_lines.py`): each of these lines written by the real code
  reaches the fake sender as its row says (the restart's error, the lost slice job's finish
  line and error, sign-in failing, late and failing, slow and summary lines within their
  ceiling and an early warning once, the sweep's finish line carrying the sender's counts
  through `ctx["sentry_counts"]`).

## The page's reports about itself

Guide: [What the wizard's guide asks of the front server](README.md#what-the-wizards-guide-asks-of-the-front-server).
Contract: [The page's reports about itself](../contracts/wizard-front-server.md#the-pages-reports-about-itself).
Phase 2.

The page reports two kinds of thing, and the front server writes one log line for each
report, component `wizard`:

- **`POST /api/reports/failure`**: a failure that happened only in the browser: `page`,
  `what`, `step`, `browser`, `browser_version`, `software_3d`, and optionally `part_sha256`
  and `detail`, with the page's version from `X-PenguinSlicer-Page`.
- **`POST /api/reports/drawing`**: one summary for each use of the Layout view and of the
  Preview step: `page`, `view`, `fps_typical`, `fps_worst`, `first_layer_ms` (with
  `preview`), `longest_hold_ms`, `instances`, `sliced_file_bytes` and `sliced_file_lines`
  (with `preview`), `browser`, `browser_version`, `os`, `drawing`, and optionally
  `graphics_card`, `processors`, `memory_gb`, then `panel_width_px`, `pixel_ratio`,
  `in_onshape`.

The front server writes only the fields the contract lists, cuts each string to the length
given there (`browser` and the like at 40 characters, `graphics_card` at 120, `detail` at
1,000), checks each enumerated value against its list, and drops anything else a report
carries, since a report comes from a browser like any other request. It holds each page to a
few reports a minute, counted for the signed-in user and the report's `page`; past it, `429`
`front.too_many_reports` (*proposed*: six a minute, `REPORTS_PER_PAGE_PER_MINUTE`); and each
user, whatever `page` they name, to thirty a minute (`REPORTS_PER_USER_PER_MINUTE`,
*proposed*: five pages at their six), since the page's id is the browser's to choose and
the limit for each page alone limits no user. Answers:
`204`, no body; `429`; or the refusals every request can meet. The group is written when
sent and never a reason to refuse. A report never holds a part's bytes or geometry, a part's
name in a drawing summary, or the browser's storage.

**As built** (`penguin_front.reports`): the lines are `failure_report` and `drawing_report`,
component `wizard`, carrying `user_key`, `group` when the page names one of the user's own,
`page_version` when `X-PenguinSlicer-Page` has the version's form, then the report's fields
in the contract's order. A required field missing, of the wrong kind or off its list is
refused `400` `front.bad_request` naming the field, and nothing is written; an optional
field of the wrong kind is dropped (a `part_sha256` that is not 64 lowercase hexadecimal
characters among them, so that the field can never carry a part's name); a drawing summary
of `layout` drops the fields that go `with preview`, and one of `preview` without them is
refused. A number is a JSON number a float can hold: `json_body` refuses `NaN`, `Infinity`
and a fraction too large for a float such as `1e999`, but JSON's whole numbers have no
bound, so one past a float's range (`10**400`) is of the wrong kind, refused when the field
is required and dropped when it is optional. `page` is cut at
`PAGE_CHARS` (64, *proposed*: the contract gives no length, and the page's id is a UUID of
36), and a `page` that is empty, only spaces, or holds a character that is not printable
(a control character, an invisible one such as U+200B, a lone surrogate) is refused.
`front.too_many_reports` is not
retryable, since the page drops a refused report. A body over `MAX_REPORT_BYTES`
(16,384, *proposed*; a whole report is under 2 kB) is refused `400` `front.bad_request`
before the front server's code reads it: a `Content-Length` over the limit is refused with
nothing taken from the body, and one sent without `Content-Length` is read no further than
one byte past it. As for every request, waitress has by then received the whole body
(keeping one over 512 kB in a temporary file, as under "Uploading a part"); what the limit
bounds is what the front server's code takes into its memory for a report. The limit counts the signed-in user and the report's `page` together on a sliding
minute (`penguin_front.ratelimit.RateLimit`); a refused report is not counted, by either
limit: one the user's limit refuses gives back the use its page's limit had just counted
(`RateLimit.give_back`;
`test_a_report_refused_by_the_users_limit_leaves_its_pages_count_untouched`). A group the
cookie does not list is left out of the line and writes no `refused` line, since the report
is not refused.

**The help lines** (built with the user documentation; contract:
[the page's help lines](../contracts/wizard-front-server.md#the-pages-help-lines)).
`screen_help_opened` (`help`, `in_onshape`) and `screen_help_link_followed` (`help`,
`docs_page`) are in `reports.WHAT`, notes in `WHAT_KINDS` (nothing to Sentry), with their fields
checked: `help` `[a-z0-9-]{1,40}` (`HELP_ID`), `docs_page` a page name of at most 64
(`DOCS_PAGE`), `in_onshape` a boolean; a body of another form is `400` `front.bad_request`.
They form the family `"screen help"`, counted on their own limits instead of the reports':
`SCREEN_HELP_LINES_PER_PAGE_PER_HOUR` (40) and `SCREEN_HELP_LINES_PER_USER_PER_HOUR` (200),
each a `RateLimit` over a sliding hour, a refused line not counted and the page's use given
back when the user's limit refuses. A line over either is `429` `front.too_many_reports`,
detail "more than 40 help lines from page … in an hour", the reports' own code, which the page
already drops. Tests in `tests/test_reports.py` (31): exactly their fields in seven bodies, 19
refusals of a bad form, their fields dropped beside another `what`, counted apart from the
reports both ways, the user's 200, a refused line not counted, the page's use given back.

### Tests

Built: `tests/test_reports.py`.

- Each kind of report is written as one line with exactly the contract's fields; a field
  not listed is dropped; a string over its length is cut; an enumerated value off its list
  is refused `400` `front.bad_request`.
- A seventh report from one page in a minute (fake clock) is refused `429`
  `front.too_many_reports`; another page of the same user is not, nor the same page of
  another user.
- A report without a sign-in is refused `401`; one naming a group not the user's is still
  written, without the group.
- A report over its size is refused before the front server's code reads it, with or
  without `Content-Length`: with it, nothing is taken from the body; without it, no more
  than one byte past the limit is taken from a body sixty-four times the limit. A body of
  exactly `MAX_REPORT_BYTES` is written and one byte more is refused, both ways.
- A whole number too large for a float is refused in a required field and dropped in an
  optional one; a `page` of only spaces, or with a character that is not printable, is
  refused.

## The version, and old and new versions together

Guide: [Old and new versions together](README.md#old-and-new-versions-together).
Contract: [The version on every answer](../contracts/wizard-front-server.md#the-version-on-every-answer),
[A page loaded before a deploy](../contracts/wizard-front-server.md#a-page-loaded-before-a-deploy).

Every answer of the front server, whatever its status, carries `X-PenguinSlicer-Version`:
the version of the front server and of the wizard's page files it serves, written
`YYYYMMDDTHHMMSSZ-<commit>` (the moment the release was built, in UTC, then the first seven
characters of its commit). A progress stream carries it as its first event too. The page
sends its own version in `X-PenguinSlicer-Page`, which the front server writes in its log
lines. A page that sees a newer version reloads at a quiet moment; that is the wizard's
([the wizard's guide](../wizard/README.md#the-page-reloading-itself-for-a-new-version)).
A release build sets the version in the setting `PENGUIN_VERSION`; unset, as when run from a
checkout, it is the moment the front server started, in UTC, then `-0000000`
([The wizard's built files](../contracts/wizard-front-server.md#the-wizards-built-files)).
A `PENGUIN_VERSION` not of that form stops the start. Built (`penguin_front.version`, the
header added to every answer by `penguin_front.app`, and the progress stream's first event
by `penguin_front.streams`).

Three rules hold across a deploy:

- **A page loaded before the deploy keeps working against the new front server,** at least
  until it reloads. A change to the contract may only add; the contract lists what is
  forbidden. Of all the rules here this is the one most easily broken by accident.
- **Each container's previous version works against the other's new one.** A change to the
  plate configuration's contract or to the slice service's HTTP interface is made so that
  the previous front server works against the new slice service, and the previous slice
  service against the new front server.
- **What the old front server wrote, the new one reads:** every record in the state bucket,
  and the cookie; from phase 5 an installed connector keeps working
  ([the architecture](../docs/architecture.md#old-and-new-versions-together)).

### Tests

- Every answer of every request carries `X-PenguinSlicer-Version` in the contract's form,
  including a `404`, an error report and a `500` (built); a progress stream's first event is
  `version`.
- The previous release's page (its built files) is run against the new front server (from
  the second release on: before it there is no previous release).
- The new front server reads a record of each kind and a cookie written by the previous one
  (built for the records as far as it can be before a second release,
  `tests/test_previous_records.py`: `tests/previous_release/state/` keeps one record of each
  kind of `records.FORMATS`, in the first release's form, with the sliced file beside its
  record; the new front server serves the configuration as the group's, answers and serves
  the sliced file, and goes on gathering from the cursor; a kind added to `FORMATS` without a
  kept record fails. At each release whose writing of a record changes, the release before's
  files replace these. Waiting for a second release: records written by the previous
  release's own code; the cookie, sealed by the previous release, is signing in's).
- The new front server runs against the previous release's stand-in for the slice service,
  kept from its example requests and answers, and the new one (from the second release on;
  the new one is `tests/slice_standin.py`).

## Starting, and what a restart does

Guide: [Restarts and deploys](README.md#restarts-and-deploys),
[Why nothing is lost](README.md#why-nothing-is-lost).

A restart of the front server is routine: it interrupts no user and loses nothing a user did.
From phase 5, a pairing code typed just after a restart must be typed again.

**When it starts,** the front server writes the start line with its version, then asks the
slice service for all its slice jobs (`GET /slices`), and asks again until the slice service
answers (*proposed*: waits growing from one second to thirty, on the fake clock in tests).
It follows the unfinished ones again, and collects every finished one whose sliced file it
has not yet stored (the list's `file_on_disk` is true and the state bucket has no stored
record), taking each one's group from its record and its `slice_ended_at` from the list's
`ended_at`, from which the two hours are counted. So a slice that ended while the
front server was down is stored a moment after it comes back. It answers requests meanwhile.
A secret it needs and lacks stops the start ([Secrets and settings](#secrets-and-settings)).

**The newest front server's record** (phase 3, built): the running server collects, gathers
and sweeps only once it has claimed the background work, which it does when Railway gives
it traffic, not at its start: it then writes the record `front-servers/newest.json`
(`newest.Newest.claim`, line `front_server_newest`), so that a front server still alive from
before stands down at its next round of background work
([Two front servers at once](#two-front-servers-at-once)). On one machine, where no health
check asks, the first request of a page claims.

**Collecting as built** (`penguin_front.collecting.Collector`, on a thread of its own, started
by the running server at its claim and again at each taking up again, never two at once;
`collected` is set when it has ended):

- each pass first reads the record of the newest front server
  (`newest.may_work("collecting")`); one that finds a newer front server ends the
  collection at once, `collected` unset: the newer one collects;
- the waits are [the retry policy's](#retrying), each with a line `slices_list_retry`
  (`why`, `wait_s`); an answer other than `200` with a list
  of slice jobs, and a state bucket that does not answer while the records are read, are
  waited on and asked again like a slice service that does not answer, since following a
  slice job without its record's group would store it without one;
- a waiting or running slice job is followed (`Follower.follow`) with its record's `group`,
  or none when it has no record; so is one in a state off the contract's list that is not
  final, since its following then reads the slice job's own reports and ends on its final
  one;
- a `done` one with `file_on_disk` true is followed, and so stored as every followed slice
  job is, with its record's group and with the list's `ended_at` given to the following
  (`follow(..., ended_at=)`) as the moment the slice ended, when its record is missing or
  `submitted`. An `ended_at` not of the form RFC 3339 in UTC to the second counts the two
  hours from when the following hears the slice is done. When its record is `stored` or
  `failed` already (a front server stopped between writing the record and telling the slice
  service), it is followed too: the following finds the record, fetches nothing and tells
  the slice service to delete its copy;
- every other slice job is left alone: one that ended `failed` or `cancelled`, a `done` one
  whose sliced file the slice service no longer holds, and one whose record is `expired`,
  which is never stored again;
- an entry of another form (not an object; a `job` not of the id's form; a `user_key` empty,
  holding a slash or otherwise unable to name a folder; a `progress` without a `state`)
  writes `slices_entry_unreadable` with the entry cut to 300 characters, and is skipped;
- the end writes `slices_collected`: `listed`, `followed`, `collecting`, `already_stored`,
  `left`, `unreadable` and `ended_at_refused`. A slice job already followed (a page asked
  about it first) is not followed twice, and is counted in none of `followed`, `collecting`
  and `already_stored`, which count the followings the start began. `ended_at_refused`
  counts those of `collecting` whose `ended_at` was not of the form above, so that their
  two hours count from when the following hears the slice is done: the moment written then
  has the same form as the list's and usually the same second, and only this count tells a
  taken `ended_at` from a refused one;
- asked to stop while it waits, it ends at once.

| What the user did | Where it is | After a restart of the front server |
|---|---|---|
| Signed in | The cookie | Still signed in; the cookie key is a setting |
| Added parts, laid out a plate, chose settings | The browser's storage | Untouched |
| Submitted a slice job that is still running | The slice container | It keeps running; the front server finds it again when it starts |
| Finished a slice | The state bucket | Untouched |
| Edited the configuration | The state bucket | Untouched |
| Paired a printer; sent a print (phase 5) | The state bucket | Untouched; the print goes on, and the printer's status is not known until the connector's next sync, within about ten seconds; the printer's `state` is `not_heard_from` meanwhile |
| A connector fell silent just before the restart (phase 5) | Its offline time was never noted | Two minutes after the restart its printer is `offline`, with `silent_at_least` true and `silent_for_s` the time since the front server started |
| Typed a pairing code in the half minute after a restart (phase 5) | The relay's memory, which the restart emptied | Told that no connector is showing that code; typing it again a moment later works |

**Every request is safe to repeat**: uploading the same part again gives the same answer; a
repeated submission is answered with the first attempt's slice job. For a repeated send,
**Open** (printer delivery's):
[a send repeated while its delivery job is live](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live).

### Tests

- Each row of the table is a test: the front server is stopped at that moment and started
  again on the same folders and the same stand-ins, and the result is checked (built for the
  five rows of phase 2: `tests/test_restarts.py`; the browser's storage row as the page's
  repeats after the restart answered as the first attempts were; with the architecture's
  row of an open page, whose stream is closed at the stop and carries on when opened again;
  and a slice that ended while the front server was down, stored on its return with the
  slice service's end time. The three rows of phase 5 come with the relay).
- A front server started while the stand-in holds one unfinished slice job and one
  finished, unstored one follows the first and stores the second, with the group its record
  holds (built: `tests/test_collecting.py`, which holds the rest of this section's rules).
- A finished slice job whose sliced file is already stored is not fetched again at start,
  nor one whose record is `failed`; for each the slice service is told to delete its copy,
  and the record stays as it was (built).
- A front server started while the stand-in does not answer keeps asking (fake clock),
  answers other requests meanwhile, and follows the slice jobs once the stand-in answers
  (built).

## Stopping

Guide: [Restarts and deploys](README.md#restarts-and-deploys). Phase 3. Built in phase 2:
when the running server's serving ends, it stops the relay first, from phase 5, when one is
made, and sends the answers the relay's stop gave its held syncs before it closes any
connection, for at most `CONNECTOR_ANSWERS_S` (5 s, *proposed*, or what is left of the stop's
own bound; built in phase 5,
[Running the relay](#running-the-relay-from-phase-5)), then ends every page's progress stream
(`stream_closed` `why` `stopping`), then stops following and lets each sliced file being
stored at that moment be stored, waiting for at most `FINISH_STORING_S` (10 s, *proposed*: in
a 52,428,800-byte file's stand-in slice, storing and download across real processes
together took 0.89 s on one machine; what is left of the stop's own bound `PENGUIN_FRONT_STOP_S` when that is shorter; past it the line
`stop_storing_cut` (`bound_s`), and what was cut short is removed by a later sweep, as
[Two hours](#two-hours-the-sweep-and-the-backstop) says), then lets the uploads and downloads
in progress finish (below, built in phase 3), then stops the newest front server's rounds,
the sweep, the gathering and the once-a-minute line, each waited for within its bound
(below), and writes the `stop` line and what the log has gathered. A progress stream whose answer ends after the web
server's loop has closed its wake-up pipe makes waitress's wake-up fail with a bad file
descriptor; once stopping, that writes the line `answer_after_stop` once (`why`), not
waitress's raw traceback (`server.tolerate_closed_wakeup`; before the stop it is raised as
before). The joined suite fails a stop whose output holds any raw traceback. A stream that sees its following's end and the stop
together is closed `why` `stopping`. Tested in `tests/test_server.py`: a page's stream open
over HTTP on the running server is closed `why` `stopping` before the `stop` line; and in
`tests/test_streams.py`, a stream given both at once. That the gathering, the sweep and the
newest front server's rounds end at the stop is checked
(`test_once_asked_to_stop_it_starts_no_following_gathering_collecting_or_sweep`); the
once-a-minute line's is not. The signals are taken before the `start` line is written (`server.serve`), so a
stop sent the moment that line appears ends the serving the same way, `stop` line and
gathered lines included, never by the signal's default action; a stop that arrives before
the web server runs is caught there (`KeyboardInterrupt`) and ends the same. While the web
server runs, the signal only asks for the stop and wakes the web server's loop
(`_stop_on_signals.ask`), which ends between two rounds: an exception raised there could cut the
reading of a request in two, leaving it unanswered and its connection busy until the stop's bound
(`test_a_request_being_read_when_the_sigterm_comes_is_answered_and_holds_no_stop`). Once the stop
has begun, a second `SIGTERM` or Ctrl-C is ignored, so the stop is never cut short before its
`stop` line and the gathered lines are written; a host that will not wait ends the process
outright. Tested in `tests/test_server.py`, in the main thread where the handlers are taken
(the second stop: `test_a_second_stop_during_the_stop_still_writes_what_the_log_gathered`).

Asked to stop (`SIGTERM`, as at every deploy), the front server takes no new requests, lets
uploads and downloads in progress finish, closes its progress streams and, from phase 5,
answers its held syncs, so that pages and connectors reconnect to its replacement; and it
writes the log lines it has gathered. It does not touch the slice container and ends no
slice job; a slice job it was following is found again by its replacement at start. It has
the time Railway allows a stopping container, the draining time, 45 s hosted
(`RAILWAY_DEPLOYMENT_DRAINING_SECONDS`), and its own bound on the stop, a setting,
`PENGUIN_FRONT_STOP_S`, 30 s hosted: both are written in the hosting's settings file, not
in the front server's defaults (unset, there is no bound of its own). The bound is
one deadline counted from the stop's beginning and shared by every wait of the stop
(`server.StopDeadline`): the wait for the connectors' answers gets `CONNECTOR_ANSWERS_S` or what
is left, the wait for storings `FINISH_STORING_S` or what is left after that, and a wait
whose deadline has passed gets none. The relay's `stop()` takes no bound (the contract's
`stop()` has no argument), so the time it takes comes off the waits after it, and a relay
whose thread is slow to end may hold the stop up to its own `STOP_CEILING_S` (10 s) past
the deadline. Every other wait of the stop is under the deadline: each loop's thread (the
collector's, the newest front server's rounds, the sweep's, the gathering's, the
once-a-minute line's) is waited for at most `FINISH_BACKGROUND_S` (5 s, *proposed*: a
collecting, a gathering or a sweep against a slice service and a state bucket that answer
takes well under a second) or what is left, on the front server's clock
(`server._wait_for`, each part's `stop(bound_s)`); past it the line `stop_background_cut`
(`work`: `collecting`, `newest`, `sweep`, `gathering` or `load`; `bound_s`), and the thread
is left to end with the process. So a slice service that neither answers nor refuses, which
holds a gathering up to `SLICE_TIMEOUT_S` (30 s) twice, never holds the stop past its bound,
and `log.stop()` is written whatever still runs. The waitress shutdown after them waits for
its request threads its own 5 s (`DISPATCHER_S`) or what is left. Set `PENGUIN_FRONT_STOP_S`
at least 15 s below Railway's bound to cover the relay's 10 s with room.
Tested in `tests/test_real_relay.py`
(`test_the_stops_waits_share_one_deadline_of_its_own_bound`) and `tests/test_stopping.py`
(`test_each_loop_is_waited_for_its_own_figure_or_what_is_left_of_the_stops_bound`;
`test_the_stop_holds_its_bound_with_a_slice_service_that_never_answers`: a gathering whose
request is never answered, the stop's `stop_background_cut`, its `stop` line and the log
written).

**Finishing work in flight, as built** (phase 3, `server._end`, `server._finish_requests`):

- **No new connection** from the moment the stop begins: the listening socket alone is
  closed first in the stop (before the relay's stop), the connections already open stay.
- **No new background work** from the same moment (`halt()` of the newest front server's
  rounds, the follower, the collector, the gatherer and the sweep, each returning at once):
  no new following of a slice job, no collecting, no gathering and no sweep starts, and the
  front server neither claims nor takes the work up again; a run of one in progress
  finishes, and the threads are waited for at the end of the stop within the bound. A new front server may already
  hold the address and work on the same buckets (at Railway the old one is told to stop up to
  three seconds after the new one serves and lives on for the draining time). Most often
  this front server has stood down before then
  ([Two front servers at once](#two-front-servers-at-once)); the halt covers a stop that
  comes first.
- **No new request on an open connection:** once stopping, a connection reads no request
  begun after the stop began (`_channel_refusing_large_bodies(..., stopping)`, whose
  `received` drops the bytes of one whose head had not begun to arrive); a request whose head
  or body was arriving is read to its end and answered. The connection is closed once it has
  nothing in progress, its unread bytes first read and dropped (`close_unread`), since a
  socket closed with bytes unread is reset and a reset can take from the client the end of
  an answer it has not yet read. The client sees a closed connection, and the page sends the
  request again to the replacement.
- **Uploads and downloads in progress finish:** after the storings, the web server's loop
  runs until no connection has a request in progress (a head or body arriving, a request
  queued or being served, an answer not all sent: `channel_busy`) and no request is in flight
  (`load.InFlight`), each connection with nothing in progress closed as it is seen, for at
  most `FINISH_REQUESTS_S` (30 s, *proposed*: 50 MB at about 14 Mbit/s) or what is left of
  `PENGUIN_FRONT_STOP_S`, on the front server's clock. Past it, the line `stop_requests_cut`
  (`bound_s`, `in_flight`, `connections`), and each connection still busy is closed at once
  (`handle_close`), which lets a request thread waiting to hand its answer over go at once
  instead of holding the stop for the web server's own five seconds.
- **The bound:** the waits of the stop are now the connectors' answers
  (`CONNECTOR_ANSWERS_S`, 5), the storings (`FINISH_STORING_S`, 10) and the requests in
  progress (`FINISH_REQUESTS_S`, 30), then each loop's thread (`FINISH_BACKGROUND_S`, 5)
  and the web server's own end (`DISPATCHER_S`, 5), one after another under the one
  deadline; with the relay's stop (up to 10) outside it. Hosted,
  `PENGUIN_FRONT_STOP_S` is 30 and Railway's draining time
  (`RAILWAY_DEPLOYMENT_DRAINING_SECONDS`, 0 unless set, the
  [Railway brief](../docs/orchestration/phase-3/research/railway-docs-brief.md)) is 45: the
  bound plus the 15 s those two may take (`deploy/settings.toml`); with
  Railway's at its default of 0 nothing of this stop runs, since the container is killed at
  once. Both are in the hosting's settings file, not in the front server's defaults.

**What Railway does at a deploy** (seen in the phase 3 trials, the spec's
[What a deploy does](../docs/specs/2026-12-05-phase-3-hosting-design.md#what-a-deploy-does)):
the new container starts while the old one serves; when its health check answers, the name
and the public traffic move to it; within three seconds the old one is told to stop and lives
on until the draining time ends. So two front servers are alive at once, which
[Two front servers at once](#two-front-servers-at-once) covers. The deploy check, run after each deploy, and
what follows its failure, are in
[A deploy that fails](README.md#a-deploy-that-fails-and-learning-that-the-service-is-down)
(built: `make -C front test-hosted`, [Running hosted](#running-hosted)).

### Tests

Built in `tests/test_stopping.py`, over real HTTP on the running server, with the web
server's own five seconds made none so that what finishes was finished by the stop:

- A stop during an upload (its head read, shown by `Expect: 100-continue`) lets it finish and
  answers it; during a download of 32 MB, larger than every buffer between the two, lets it
  finish whole; a download whose client reads nothing until the bound is cut, said in
  `stop_requests_cut` before the `stop` line; the wait's bound is its own figure or what is
  left of `PENGUIN_FRONT_STOP_S`. With a progress stream open, it is closed (`stopping`);
  with a held sync open, it is answered (phase 5, `tests/test_real_relay.py`); the gathered
  lines are written (`tests/test_server.py`).
- A request arriving after the stop began is not accepted: a new connection is refused, and
  one on a connection kept open, or sent behind a download, is not read or answered.
- No request reaches the stand-in for the slice service's cancel during a stop with a slice
  job followed.
- Once asked to stop, while a request in progress holds the stop, it starts no following,
  its gathering, sweep and the newest front server's rounds end at their wait (the test
  waits for each thread to end before it moves the clock, so a loop the stop forgot to halt
  fails it), collecting runs no more, and it does not claim
  (`test_once_asked_to_stop_it_starts_no_following_gathering_collecting_or_sweep`).
- Each loop is waited for its own figure or what is left of the bound, and a gathering that
  a silent slice service holds is cut, said, and the log written all the same (above).

## Two front servers at once

Guide: [Restarts and deploys](README.md#restarts-and-deploys). Phase 3, built (the spec's
[The front service](../docs/specs/2026-12-05-phase-3-hosting-design.md#the-front-service)).

At a deploy Railway starts the new front server while the old one serves, and tells the old
one to stop only after the new one serves; the old one then lives on for the draining time.
Both work on one set of buckets for up to about 48 seconds. What follows keeps that harmless.

**Only the newest front server does background work** (`penguin_front.newest.Newest`, in the
application's context as `newest`):

- **The record.** `front-servers/newest.json` in the state bucket, kind
  `newest_front_server` (`records.FORMATS`, format 1): `boot` (sixteen hexadecimal digits
  made at random for the process), `started_at` (the moment of its claim, RFC 3339 in UTC,
  to the millisecond), `version`, `round` (a count, the number of the write) and
  `refreshed_at` (the moment of that write, for a person reading the bucket, and for the
  restart's verdict below), and from the Sentry work `stops_marked` (always `true`) and, once
  its holder has stopped, `stopped_at` (UTC to the millisecond). A record of a release
  before the rounds has no `round` and no `refreshed_at`; one of a release before the Sentry
  work has no `stops_marked` and never a `stopped_at`.
- **Claimed on Railway's traffic, never at the start.** The running server arms its
  `Newest` at its start (`arm`, in `server._begin`) and starts its rounds; until the claim,
  `may_work` answers no without reading and its rounds do nothing. It claims (`claim`, line
  `front_server_newest` with `boot` and `started_at`, the record written with no condition,
  last writer wins) when Railway gives it traffic (`traffic`, from the application's
  wrapper `server.claiming`): before a request whose path is not `/health` nor under
  `/health/` is handled, so that a page's first submission there is followed; or once
  `GET /health` has answered `2xx`. A path under `/health/` claims nothing. The claim, and
  each taking up again, runs every action given to `on_take_up`: the running server's
  start of collecting at start, the gathering and the sweep (`server._start_background`;
  the gathering's and the sweep's loops start once, collecting runs again each time, never
  two at once), and the relay told (`Relay.take_up()`, nothing when not stood down). So a
  new front server whose health check never passes, or that dies before it gets traffic,
  writes nothing and leaves the old one at work. Once stopping (`halt`), it never claims.
  `working` is true from the claim (even one whose write failed) until it stands down.
- **Read before each round.** A new following of a slice job, each pass of collecting at
  start, each gathering of the slice service's lines and each sweep first ask
  `may_work(work)`, which reads the record. Its own `boot` there: work. Another's: it
  **stands down** at once: the line `front_server_stood_down` (`boot`, `started_at`,
  `newer_boot`, `newer_started_at`, `work`), then every action given to `on_stand_down`: the
  relay told (`Relay.stand_down()`, whose rounds then write nothing,
  [the relay and its caller](../contracts/relay-caller.md#threads)). Its loops keep their
  rhythm and each round is refused by `may_work`, which answers no without reading while
  stood down. It goes on answering every request it receives. So the two overlap in
  background work for at most one round, and the gathering's five seconds bound that round
  for the relay as well. The followings in progress go on to their ends, since they feed
  pages still connected; what they write is harmless twice (below).
- **Refreshed at each round, taken up again when stale.** `Newest.round`, on a loop of its
  own (`Newest.loop`, `every.Every`) every `PENGUIN_LOG_GATHER_S` (the gathering's 5 s, the
  constant `ROUND_S`): the front server at work reads the record and, finding its own,
  writes it again with `round` one more under the marker it read (refused by another's
  write: left, the next read decides; a state bucket that refuses it: said once by
  `newest_record_unrefreshed` until a refresh is written). A front server stood down reads
  the record instead and compares (`boot`, `round`) with what it read the round before.
  Found the same at `STALE_ROUNDS` rounds in a row (**6, *proposed***: 30 s without a
  refresh at the gathering's interval, six of the newest's rounds missed, far more than one
  slow write of the state bucket, and inside the old front server's draining time of 45 s),
  or no record at all, or its own, it **takes the work up again**: it writes its own record
  (its `started_at` kept) under the stale record's marker (`if_marker`, or `if_absent`), so
  that of two front servers stood down that find it stale at once only one does; the other's
  write is refused and it goes on watching. Then the line `front_server_took_up` (`boot`,
  `stale_boot`, `stale_round`, `rounds`) and the actions of `on_take_up` (above). A record
  with no `round` (the previous release's, which never refreshes it) and a record this
  front server cannot read (a newer release's) are never stale. A state bucket that does
  not answer the read or the write leaves it stood down, the count as it was. Should the
  front server named come back (alive after all, a slow bucket), it finds another's record
  at its next round and stands down: after the dust settles, at most one works. This covers
  a deploy that fails after the claim (the new container crashes, Railway removes it): the
  front server still serving every user works again within 30 s.
- **What a front server does with no answer.** An application never armed nor claimed (as
  in most tests) reads nothing and always works. A claim that could not be written
  (`newest_record_unwritten`) still starts the background work, and the record is written
  before the next round, only over no record or over the record of a front server that
  claimed earlier (compared by `started_at`), on the condition of what was read, so that a
  front server whose claim's write failed never takes the place of one that claimed after
  it. A state bucket that does not answer leaves the front server working as it was, said
  once by `newest_record_unread` until it answers again. A record removed by hand is written
  again. A record of a format this front server cannot read is a newer front server's: it
  stands down.
- **Pages on the front server stood down.** A submission or an asking there starts no
  following: the page's progress stream closes at once (`following_ended`), and its next
  asking, which reaches the newest front server, starts the following there
  ([Following](#following-slice-jobs-and-storing-sliced-files), spec review S13).
- **Its stop marked** (built with the Sentry work, Wed 2026-12-16; `Newest.mark_stopped`,
  called once the drain is over from `ctx["at_drain_end"]`, registered by `failure_check`):
  `stopped_at` is written into the record under the marker read, and only while the record is
  still this front server's (its `boot`), so a front server stood down never writes over the
  newer one's. Nothing is written when it never claimed or the state bucket does not answer.
- **A holder that died is said: the restart without a stop** (`front_server_restarted`). At
  `claim` the front server first reads the record it is about to replace (one more read of the
  state bucket, once a process, the plan's decision 6), and at a take-up it has the stale
  record in hand. A record that carries `stops_marked`, no `stopped_at`, another `boot`, and a
  `refreshed_at` at least `STALE_ROUNDS` rounds old (six rounds of the record's loop, 30 s
  at its default) was
  left by a front server that ended without its stop: one line `front_server_restarted`
  (`stale_boot`, `stale_version`, and `refreshed_at` and `seen_at` written in Pacific as the
  error's title needs them, `newest.pacific_span`: the first with its day, `Fri 11-27 11:14`,
  the second `HH:MM` on the same day, else with its own). The sender makes it the error `Front
  server restarted without a stop: not seen from <refreshed_at> to <seen_at> (front server)`,
  fingerprint `[front, restarted_without_stop]`. A record without `stops_marked`, as every
  release before this one writes it, is never judged, so the first deploy of this release
  sends nothing; neither does a fresh record, a stopped one, or one the state bucket does not
  give. **A known false alarm:** a front server whose stop could not be marked (the state
  bucket not answering at its drain), or whose refreshes failed past the stale bound before a
  deploy replaced it, is taken for one that died: one error, kept single by the repeating
  rule. The reading code of before (`read_record`, `_seen`) reads a record holding the two new
  fields to the same verdicts.

**What both may still write is harmless twice:** a sliced file stored twice is the same bytes
under the same name; a `stored` or `failed` record is never replaced by `lost`
([Following](#following-slice-jobs-and-storing-sliced-files)); the slice service's lines are
written by whichever front server moves the log's cursor, which is written only if it has
not changed, and the one refused throws its lines away ([The log](#the-log)); a delivery
job's permission to start is given once, by the bucket's own check; the relay reads the
store before it answers that it does not know a delivery job, a connector or a pairing
([printer delivery's details](../delivery/README-details.md#two-relays-at-once)); a lost slice
job is said once whatever the front servers, by its mark written with `if_absent`
([The lines written for Sentry](#the-lines-written-for-sentry)); and the record of faults
sent is written only by the front server at work, under its marker, a refused write merged
([The sender to Sentry](#the-sender-to-sentry)). Each sender to Sentry holds its own day's
share in memory, so two front servers alive at a deploy may each send up to their share that
day.

### Tests

Built: `tests/test_newest.py` (the record's rules, on one folder for two front servers:
armed, no work and no read until the claim; the refresh at each round; stood down while the
newest refreshes; taken up after six unchanged rounds and not before, a late refresh
starting the count again; two stood down that take up at once, one refused; two that claim
at once, one left at work; a previous release's record and a newer format's never taken
up; a halted one never takes up), `tests/test_two_front_servers.py` (two applications on
one folder of the state bucket and one stand-in for the slice service: the final review's
scenario, a new front server that never gets traffic, the old one still storing sliced
files, gathering and sweeping an hour later; a new one that claims then dies, the old one
taking the work up again with its relay; two that claim at once, one at work after many
rounds; only the newest does background work and the old one, stood down, still answers; a slice job submitted through the old one after the new one
collected is followed and stored by the new one when the page asks; a sliced file stored
by both; the log's cursor never moved back, and lines gathered by the one refused not in the
log; a cursor written by another front server read again; a delivery job's permission to
start given once), `tests/test_stopping.py`
(`test_the_start_claims_nothing_until_railway_gives_it_traffic`,
`test_a_request_that_is_not_a_health_check_claims_before_it_is_handled` and
`test_taking_the_work_up_again_collects_again`, on the running server) and
`tests/test_previous_records.py` (the record as the previous release writes it). The stop
mark and the restart (built with the Sentry work): `tests/test_newest.py` (additions: a claim
over a fresh record, over a stale one with `stopped_at`, or over one shaped as the release
before writes it, gives nothing; over a stale one with `stops_marked` and no `stopped_at`, one
`front_server_restarted` with its times in Pacific; a take-up the same verdicts; the new
fields read by the reading code of before to the same verdicts; `stopped_at` written only
while the record is the front server's own) and `tests/test_stopping.py` (addition: the end
of the drain marks the stop in the record); the error it makes, in J3
(`tests/test_sentry_front_lines.py`).

## Threads

Guide: [The limits that matter](README.md#the-limits-that-matter),
[How many users at once](README.md#how-many-users-at-once-and-what-happens-when-the-threads-run-out).

The front server serves requests with 100 threads (built: waitress in one process with a
fixed pool of `PENGUIN_FRONT_THREADS` threads, default 100). Each of these holds a thread for as long as
it lasts:

- from phase 5, an idle connector's **held sync**, which the relay holds for up to 55 seconds
  (the **held wait**);
- a page's open progress stream, on a slice job or, from phase 5, on a print;
- the front server's own following of an unfinished slice job, counted among the 100: the
  slice service starts with one slice running and four waiting, so at most five. As built
  each following runs on a thread of its own, and while n slice jobs are followed waitress
  serves with n fewer threads, never fewer than one (`Follower.on_count`, set by
  `server.serve`, calling waitress's `set_thread_count`), so the threads of the process
  stay at `PENGUIN_FRONT_THREADS`;
- an upload or a download in progress, and every short request for its moment.

**The target,** the guide's proposal, is about fifty idle connectors and forty pages following
a slice job or a print at once: 50 + 40 + 5 + 5 for uploads, downloads and short requests =
100. **When no thread is free, a request waits its turn**; the page's retrying covers the
wait, and the once-a-minute log line shows the threads in use so that it is seen coming. Moving
the held syncs and the progress streams to a server of a different kind is known future work,
in no phase.

**Open:** [the figures for users at once](README.md#the-figures-for-users-at-once) (fifty,
forty and four; build the four as a constant and the test below against fifty and forty) and
[the front server's memory](README.md#the-front-servers-memory) (whether 100 is safe).

### Tests

- The once-a-minute line reports the threads in use and the connections held open, checked
  with a known number of open progress streams and followings (built: `tests/test_load.py`,
  and in `tests/test_server.py` the running server's line at start and a minute later, and
  its line a minute later with one page's progress stream open over HTTP on a following,
  which must give `threads_in_use` 2: the stream's request thread, counted as a request in
  flight, and the following's; and the first line after a start with sixty threads, which
  must give 0).
- With every thread held by the tests' streams, a further request waits and is served when
  one closes (event-ordered, no sleep) (built: `tests/test_users_at_once.py`, three threads,
  one the following's, two streams, the request seen waiting in waitress's queue and served
  when the slice job's final report ends the streams).
- Forty progress streams and their followings (ten, where the guide's sum of 100 counts the
  three the slice service gives at once) held open against the stand-ins, with short
  requests still answered; from phase 5, with fifty held syncs beside them (built:
  `tests/test_users_at_once.py`, on the running server over HTTP. Since one user holds at
  most four streams, the forty are ten users' four each, each user on a slice job of their
  own, so ten followings rather than three; the threads are 40 + 10 + 7 = 57, and twenty
  short requests are answered while the forty are open).
- While slice jobs are followed, the running server serves with that many fewer threads,
  never fewer than one, and with all of them again once the followings end (built:
  `tests/test_server.py`).

## Running the relay, from phase 5

Guide: [Running the relay, from phase 5](README.md#running-the-relay-from-phase-5).
Contract: [The printer, from phase 5](../contracts/wizard-front-server.md#the-printer-from-phase-5).
Printer delivery's side: [the front server's requests](../delivery/README-details.md#the-front-servers-requests)
and [the interface the relay offers its caller](../delivery/README-details.md#the-interface-the-relay-offers-its-caller).

The **relay** is the half of printer delivery that runs on a server; the **connector** is the
half on the connector's computer, which opens no port and only calls out. From phase 5
the relay runs inside the front server's process, and the connector reaches it at the same
public address. The relay stays a separate component with its own tests. The seam between
the two is fixed by [the relay and its caller](../contracts/relay-caller.md): the front
server makes one `Relay` with what it supplies, calls it for each page's printer request,
and routes the connector's requests to it. The page's requests and answers are fixed by
[the printer's section of the page's contract](../contracts/wizard-front-server.md#the-printer-from-phase-5).
The front server:

- **Answers each `/api/printer` request** by calling the relay's call for it with an
  `Asker(user_key, user_name, group)` from the cookie and the checked current group; the
  relay never sees the cookie. It sends the page the relay's `Answer` as it is (status,
  body, `Retry-After`), adding what it adds to every answer and its `error` line when the
  body is an error report. It turns the relay's `UnknownDelivery` into `404`
  `front.delivery_unknown` and `StoreUnavailable` into `503`
  `front.state_bucket_unreachable`. It applies to these requests no limit of its own: the
  relay counts the page's limits for the user. A body of another shape is `400`
  `front.bad_request` before the relay is called: a send's that is not a JSON object or whose
  `slice` is missing or not a string, and the shapes of the requests of several printers
  ([Several printers: the front server's half](#several-printers-the-front-servers-half)).
- **Serves a delivery job's progress stream** as it serves a slice job's
  ([Progress streams](#progress-streams)): `version` first, then the subscription's `first`
  report, then each report its listener is given, a comment line every
  `PROGRESS_KEEPALIVE_S`, closed after a final report or when the listener is given `None`.
  The stream counts toward the user's four, slices and prints together.
- **Writes the one-line description of a plate** when a plate configuration is submitted,
  by [the contract's rule](../contracts/wizard-front-server.md#the-one-line-description-of-a-plate)
  from the plate configuration's parts and instances, and keeps it in the slice job's record
  (`description`, a field added to the record of a sliced file, its format staying 1 since a
  record without it means a slice submitted before phase 5, whose description is then
  `"<n> instances"` from its summary).
- **Supplies the sliced file.** On a send it checks that the slice job's sliced file is the
  signed-in user's and that it
  is not due (`404` `front.slice_unknown` for another user's or one not
  known, alike; `409` `front.sliced_file_not_ready`; `410` `front.sliced_file_expired`),
  whichever of the user's configurations it was submitted in. When that is not the request's,
  the request's is written in the record's `sent_under` before the relay is asked, so
  that `slice_use` sees the delivery job. Unless that `slice_use` was `live` (a
  repeat of the user's own send, for which it writes nothing), it then stores it afresh; and
  it calls `send` with `SlicedFile(slice, user_key, file, size_bytes, sha256, description)`. The
  SHA-256 is computed as the sliced file is stored and kept in its record (`sha256`, added
  the same way); a record without one has it computed once, by reading the file from the
  state bucket in pieces, at its first send. Its `sliced_files` object opens a sliced file
  for the connector's fetch, in pieces, refusing (`SlicedFileGone`) only one whose record is
  missing or `expired` or whose file is gone, never by the two-hour rule, since the relay
  opens a sliced file only for a delivery job that has not ended
  ([the contract](../contracts/relay-caller.md#the-sliced-files)); and it answers `expiry`
  by the rule below.
- **Applies the second half of the sliced file's rule.** A sliced file is kept until two
  hours after its slice ended or two hours after its last print ended, whichever is later,
  and never while a delivery job that uses it has not ended: where the front server reckons
  a sliced file's expiry for itself (the details, the send's own check, the sweep) it asks
  `relay.slice_use` first, for every configuration in its record, and a `StoreUnavailable`
  there counts as "not due" ([Two hours](#two-hours-the-sweep-and-the-backstop)). Its
  `sliced_files.expiry` is the one place that never asks: the relay calls it from inside its
  own calls and passes `print_live` and `last_print_ended_at` as arguments, so `expiry`
  reckons from those and the record alone and never calls the relay
  ([the contract](../contracts/relay-caller.md#the-sliced-files)). Its sentence of
  `front.sliced_file_expired` from phase 5 says "kept for two hours after its slice ends, or
  after its last print ends" ([its example](../contracts/examples/wizard-front/printer-send-expired.json)).
- **Gives the relay a store**: an adapter (*proposed* `RelayStore`) over the state bucket
  through [the bucket interface](#the-bucket-interface) that turns the bucket's `NotFound`,
  `ConditionFailed` and `BucketUnavailable` into the relay's, and passes the relay's own
  store tests. The relay writes only names under `printer/`.
- **Routes the connector's requests:** every path beginning `/printer/` goes to
  `relay.connector_app`, unchanged, with `REMOTE_ADDR` set to the client's address as the front
  server reckons it and `wsgi.url_scheme` to the scheme the client used; no sign-in, group,
  mark or origin check, and no limit of its own but the web server's bound on any request's
  body ([the limits](#limits), refused from 7,864,321 bytes, far above the relay's own:
  1,048,576 for a paired connector's telemetry, 32,768 for any other telemetry and 65,536
  on every other route), which a connector never meets. Under that bound the web server
  takes in the whole body of any request, from anyone, token or not, before the relay's code
  runs, so a body the relay refuses "unread" has still been received and held (spooled) by
  the web server, up to 7,864,320 bytes a request; a bound of the relay's paths' own at the
  web server is not built. These are the only requests besides `/`,
  `/signin`, `/signin/callback`, `/api/signout`, `/signed-out`, `/guides/<guide>` and the
  documentation site's that need no sign-in.
- **Says whether printer messages are taken** (PR-3, built): the setting
  `PENGUIN_PRINTER_MESSAGES`, `on` or `off`, unset or empty meaning `on`
  (`Settings.printer_messages`), is passed to the relay as `RelaySettings.printer_messages`
  (`relaying.make_relay`). On, the relay tells each connector that can to send the
  printer's messages and writes those a paired connector sends; off, it tells them not to
  and drops any that arrive. Any other value (`1`, `0`, `ON`) stops the start with
  `SettingError`, since this setting's unset means on where a flag's means off
  (`tests/test_settings.py`, `tests/test_relay_start.py`; through the real relay,
  `tests/test_real_relay.py::test_a_paired_connectors_printer_messages_reach_the_log_through_the_real_relay`,
  a request near the paired connector's 1,048,576 bytes, each message a line as sent and a
  repeat written once).
- **Holds the relay's secret keys**, `PENGUIN_RELAY_SECRET_KEY` and, during a replacement,
  `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`, each 64 hexadecimal digits
  ([Secrets and settings](#secrets-and-settings)); without the first the front server does
  not start, except with the development identity on, when it makes one at start and says
  so in a line, as for the cookie key.
- **Writes the relay's lines**: its `log(component, event, fields)` writes a line of that
  component with the front server's time, to standard output and the minute's file
  ([The log](#the-log)), for the relay's lines (`relay`) and the connectors' telemetry
  (`connector`) alike, never as another component's and never with a secret in it.
- **Starts and stops the relay**: `relay.start()` before it serves, and `relay.stop()` when
  it is asked to stop, before it stops taking requests ([Stopping](#stopping)).
- **Lists the connectors still to be given a new token**, for step 3 of the procedure that
  replaces the relay's secret key
  ([printer delivery's details](../delivery/README-details.md#replacing-the-relays-secret-key)):
  a command of its own that prints `relay.previous_key_connectors()`, so that the previous key
  can be removed as soon as no connector needs it rather than after the full week.

**As built** (items 1 to 11 of [Phase 5](#phase-5-the-printer), against the stand-in relay
and then printer delivery's real one):

- **The relay package.** The front server's code imports nothing of printer delivery's but
  in its command: it is handed the relay's package, an object offering the names the
  contract's import lists (`create_app(..., relay_package=)`, `server.build` and
  `server.serve` likewise), and makes the one relay of an application from it
  (`penguin_front.relaying.make_relay`, kept as the context's `relay`). Without a package no
  relay is made and no path under `/printer/` is served (`404` `front.no_such_request`, as
  before). The command (`python -m penguin_front serve`) passes `penguin_delivery_relay`,
  a path dependency of the front server's project (`../delivery/relay`); the fast suite
  passes the stand-in (`tests/relay_fake.py`) to most tests and the real package to
  `tests/test_real_relay.py`.
- **The relay made** with `store=RelayStore(state bucket, package)`,
  `sliced_files=SlicedFiles(state bucket, clock, package, log)` (below), `clock` the front
  server's, `log` the function below,
  `secret_keys=SecretKeys(current, previous)` from the two settings,
  `history=history_writer(state bucket, log)`
  ([Several printers: the front server's half](#several-printers-the-front-servers-half)),
  `settings=RelaySettings(printer_messages=<the setting>)`, with
  `held_wait_s` and `stale_after_s` only when `PENGUIN_RELAY_HELD_WAIT_S` and
  `PENGUIN_RELAY_STALE_AFTER_S` give them (`relaying.relay_intervals`), the counts a minute
  that `PENGUIN_RELAY_RATE_LIMITS` names (`relaying.relay_rate_limits`, a name the relay's
  settings do not hold being `SettingError`), and no other field set: the relay's
  `end_settle_s` (15 s, how long it holds a print the printer shows ended badly with no sign
  yet of a stop, for a cancelling code that comes after the end) keeps its default, since
  no joined test ends a print that way. With the
  development identity on and no key given, the current key is 32 random bytes made at start
  and kept in memory only, and the start writes the line `relay_key_made` after its `start`
  line, as for the cookie key.
- **The log function** (`relaying.relay_log`, item 9): `log(component, event, fields)`
  writes one line through the log's `write_as`, which adds `time` (the front server's
  clock), `component` and `event` first, keeps the relay's fields after them in the order it
  gave them, prints the line on standard output at once and keeps it for the minute's file in
  the log folder, with every other component's lines; so a line is the contract's example
  field for field ([log-line-telemetry.json](../contracts/examples/relay-caller/log-line-telemetry.json),
  [log-line-delivery-ended.json](../contracts/examples/relay-caller/log-line-delivery-ended.json)).
  It writes only as `relay` or `connector` (`RELAY_COMPONENTS`): any other component, whatever
  its type, is written as `relay` with the name it gave in `component_named` (its text), so
  that no line of the relay's passes for the front server's, the slice service's or the
  page's. A field named `time`, `component` or `event` cannot replace them, as for every
  line. The fields `component_named` and `withheld` are the front server's
  (`FRONT_FIELDS`): a field of the relay's of either name is not written. Fields of any form
  write one line: `None` is no field; fields that are not a mapping, or whose items cannot
  be read, are the one field `fields_unreadable` naming their type; an event that is not
  text is its text. The line is then made what the log writes (`log.jsonable`): a key or a
  value that is not text, a number, `True`, `False` or `None` is its text (a set, an object
  of any class), and a container met again inside itself, one at the log's `MAX_DEPTH` and
  one whose items cannot be read are the log's notes, so nothing inside them is written and
  no line takes long to write. Only then are secrets withheld, so that no text escapes the
  search: the relay's secret keys in every text the line holds (its event,
  `component_named`, the name of every field at any depth and every value), in each form
  `relaying.key_texts` gives (hexadecimal in either case; standard and url-safe base64,
  with their padding and without; and the text Python gives the key's bytes between the
  quotes, which is what a `bytes` or `bytearray` of the key handed over as it is, as a
  value, a field's name or an item of a list, becomes in the line), longest first, and
  the value of a field whose name is, in any case, one of `WITHHELD_NAMES` (`token`,
  `access_code`, `pairing_code`, `secret_key`, `download`, `authorization`, `cookie`,
  `password`, `serial`), at any depth of objects and lists, are written as `WITHHELD`
  ("<withheld by the front server>"), and so is a field named `values` (`VALUES_NAME`, in any
  case, at any depth) holding an object, whole, since an addition's or a fetch's three values
  sit there and an IP address has no name of its own to be withheld by; a list under that
  name (the `connection_change` line's names of the values a change held, `["access_code"]`)
  is written as it is. The one exception is a value under `access_code` in an object named
  `results` that is a text and one of the result words (`RESULT_WORDS`: a connection
  change's `applied`, `rejected`, `pending`, `address_silent`, `address_other_serial`,
  `not_this_printer`, `taken`, and from stage 2 an addition's `already_added`,
  `not_accepting`, `not_added`, `removed`) or `null`, which the relay's `connection_change`
  lines name each value by (`results.access_code`) and which is written as it is
  (`test_a_connection_changes_result_under_the_name_access_code_is_written_and_a_value_is_not`,
  `test_only_a_result_word_under_results_is_written_under_the_name_access_code`,
  `tests/test_printer_routes_withholding.py::test_an_additions_result_word_is_written_as_it_is`);
  and the line's `withheld` lists where, as dotted paths (`event`,
  `component_named`, `request.headers.Authorization`, `tries.0.token`), a path naming a
  field by its name as written; a line with nothing withheld has no such field. A field's
  name that withholding changes into the name of another field of the same object takes
  the first free name of `<name> 2`, `<name> 3`, ..., so no value is lost and no field
  whose name was not changed moves. A path does not mark a dot inside a field's name
  (`{"a.b": {"token": …}}` and `{"a": {"b": {"token": …}}}` both give `a.b.token`): the
  field is withheld either way and the path only points a reader at it. The guard
  is no wider than that: a secret of any other form, such as a connector's token in a field of
  another name (`connector_token`) or inside a sentence (`"Authorization: Bearer …"`), is
  written as given, and keeping it out is the relay's own duty (the contract's "The log").
  A connector's `printer_message` line (PR-3) is kept for the file and not printed, and
  inside its `message` only the value of a key named `access_code` (`PRINTER_MESSAGE_WITHHELD`,
  in any case, at any depth) is withheld: every other key and value there, a printer's
  `download` or `token` included, is written as the connector sent it, the relay's keys
  are not searched for and no key is renamed (the plan's decision 16; tests in
  `tests/test_relay_log.py`, among them
  `test_a_key_named_download_inside_a_printer_message_is_kept_as_sent`). The rest of that
  line, and every other line, is withheld as above. A connector's line of any event not in
  `PRINTED_CONNECTOR_EVENTS` is kept for the file and not printed too, withheld as every
  other line ([Several printers: the front server's half](#several-printers-the-front-servers-half)).
  It never raises, takes the log's lock only to print and to keep the line, and never calls
  the relay. The relay's lines (one for each call and connector request, each
  refusal, each change of a delivery job, `delivery_ended`) and which telemetry reports it
  accepts are the relay's own (the contract's "The log"); the front server checks only what
  it writes.
- **The store** (`penguin_front.relay_store.RelayStore`): `get`, `put` (bytes, `if_marker`,
  `if_absent`), `delete` and `list` (the names, sorted), each the bucket's own operation, with
  the bucket's `NotFound`, `ConditionFailed` and `BucketUnavailable` raised as the package's
  `NotFound`, `ConditionFailed` and `StoreUnavailable`. A name or a listing's prefix that does
  not begin `printer/`, holds a part `.` or `..` or a character other than letters, digits,
  `-`, `_`, `.` and `/`, or is over 1,024 bytes, is `ValueError` and reaches no bucket, so no
  fault of the relay can read or overwrite the front server's own records
  (`tests/test_relay_store.py`, the contract's table; and printer delivery's own
  `penguin_delivery_relay.testing.store_tests`, every one of them, in
  `tests/test_real_relay.py`).
- **Start and stop** (`server._begin`, `server._end`): `relay.start()` after the `start`
  line and before the web server serves its first request. A `relay.start()` that raises
  (the contract does not say it may) writes the line `relay_start_failed` (`trace`,
  `detail`), and the front server stops at once with status 1, never telling anyone it
  listens: its stop writes the `stop` line and the log folder's file, and does not call
  `relay.stop()` for a relay that did not start (`server.RelayStartFailed`). A front server
  that served pages but no printer would hide the fault, and hosted, a deploy that fails to
  start leaves the previous front server serving. At a stop, `relay.stop()` first,
  before the pages' progress streams are closed and the following stops, so that its
  listeners' `None` ends its streams with the rest. A stop that raises writes the line
  `relay_stop_failed` (`trace`) and the front server's own stop goes on to its `stop` line.
  The web server's loop is the front server's own (`server._run`, waitress's `select` loop
  ended by a signal or `server.stop_server` without closing anything), so when the stop
  begins every connection is still open and the web server's threads still run: after
  `relay.stop()` has answered every held sync, the listening socket is closed (no new
  connection) and the loop runs on until no connector's request is in flight
  (`InFlight.count_apart`, the requests under `/printer/`) and no connection that carried a
  connector's request (the web server's connection marks itself `connector` when one arrives)
  has a request queued and not yet started or an answer waiting in its buffer
  (`server.connector_answers_waiting`; a page's connection is never waited for, so a page that
  reads slowly does not hold the stop; any client's request under `/printer/` marks its
  connection, so a client that never reads such an answer holds the stop to this bound and
  no further), for at most `CONNECTOR_ANSWERS_S` (5 s, *proposed*, or
  what is left of the stop's own bound when shorter); past it the line
  `stop_connector_answers_cut` (`bound_s`, `in_flight`) (`server._send_connector_answers`). So
  each held sync reaches its connector with `stopping` true, and a fetch of a sliced file in
  flight is let finish within the bound (`tests/test_real_relay.py`, a 41,943,040-byte fetch
  under way at the stop arrives whole). Waitress's request threads also send their own
  answers, and its shutdown waits up to 5 s for them, so that fetch arrives whole with this
  wait removed as well: what the wait adds is the order (the connectors' answers before the
  pages' streams end and before the shutdown drops queued requests), its bound and its
  line. Every
  connection is closed at the end of the stop, after the web server's threads. The pages'
  progress streams are closed, not finished; finishing uploads and downloads in flight is
  phase 3's ([Stopping](#stopping)). Measured in `tests/test_real_relay.py`: fifty held
  syncs answered and sent within the stop, well under a second.
- **Routing** (`penguin_front.connector_routes`, wrapping the application's WSGI entry): a
  request goes to `relay.connector_app` when its path begins `/printer/` as sent (the target,
  as the rules for every request read it, not the path the web server decoded), so
  `//printer/x` and `/printer%2Fx` stay the front server's to refuse; the relay gets the
  method, path, query, headers and body unchanged, `REMOTE_ADDR` and `wsgi.url_scheme` from
  `client_of` (on one machine the socket's address and the web server's scheme; behind
  Railway's edge its `X-Real-IP`, never `CF-Connecting-IP`, and hosted `https`, in that one
  function, built in
  phase 3: [Running hosted](#running-hosted)); the answer passes
  back with `X-PenguinSlicer-Version` and `Cache-Control: no-store` put in place of any the
  relay gave. Waitress itself drops the proxy headers (`X-Forwarded-For` and the rest) of a
  client it does not trust before any application sees them, so a client's claim of its
  address never reaches the relay. An exception escaping `connector_app` before its answer
  began is `500` `front.unexpected`, with the `error` line, its incident and trace (its path
  cut to 200 characters, as every `error` line's, and a connector's download named by its route
  alone, `/printer/download/…`, whether the target as sent or the decoded `PATH_INFO` spells
  it, slashes doubled or not, so the download's secret is in no line); one
  after is raised to the web server. The
  one limit of the front server's own that a connector's request meets is the web server's bound
  on any request's body (`MAX_BODY_BYTES`, kept for every path, [Limits](#limits)): a body of
  7,864,321 bytes or more under `/printer/` is refused before it is read and never reaches the
  relay, `400` `front.bad_request` with a `detail` that says it was the relay's path
  (`server.large_body_refusal`), and its `error` line names a download by its route alone
  as the backstop's does. Without it waitress would spool up to 1 GB to disk for any
  client before the relay's own refusal over 65,536 bytes; every body the relay may take, and
  every body up to the bound, reaches the relay whole (`tests/test_connector_routes.py`, through
  `server.serve`).
- **The page's requests** (`penguin_front.printer`): the requests of the contract's
  table, the print stop (`POST /api/printer/print-stop`, the relay's `stop_print`), the
  warning answer (`POST /api/printer/warning-answer`, the relay's `answer_warning`), the
  connection change and, from stage 2, the requests of several printers among them
  ([Several printers: the front server's half](#several-printers-the-front-servers-half)),
  registered only when the application has a relay, so that without one each is `404`
  `front.no_such_request` as before. Each is marked as acting for a group, makes
  `Asker(user_key, user_name, group)` from the cookie and the checked group, and calls its
  call (`printer.call`); the `Answer` goes out as JSON with its status and its headers
  (`Retry-After`), and an answer of status 400 or more whose body is an error report goes
  out through the application's handler for another component's report (`PassedReport`,
  which now carries headers), so that it writes the `error` line with its code and status.
  `UnknownDelivery` is `404` `front.delivery_unknown`, whose sentences are its example's and
  whose `detail` is "no delivery job `<id>` in group `<group>`" (a delivery job is its
  group's: one of another group and one not known are alike);
  `StoreUnavailable` is `503` `front.state_bucket_unreachable`; any other exception is `500`
  `front.unexpected` with its trace. The send's `slice` and the print stop's `print` must be
  strings in a JSON object, or `400` `front.bad_request` before any call; the print stop's
  `print` passes to `stop_print` as the page sent it, opaque. The warning answer's `print` and
  `warning` must be strings, its `answer` `try_again` or `ignore`, or the same `400`; which warning may be
  answered is the relay's alone. The send's `printer`, the
  requests of several printers and the retired pairing routes are under
  [Several printers: the front server's half](#several-printers-the-front-servers-half). No
  limit of the front server's own applies.
- **The one-line description** (`penguin_front.description`): `describe_bytes` of the body
  the submission passes to the slice service, by the contract's rule, at most 200
  characters; a body the front server cannot describe (not JSON, no instance, an instance
  naming no part, a part an instance names with no name) has none, and is passed on all the
  same for the slice service to judge; a part no instance names is not read, as the plate
  configuration's contract says. It is written into the `submitted` record and given to the following
  (`Follower.follow(..., description=)`), and the following keeps it in the `stored` record;
  a following started without one (collecting at start, a page's asking) takes the
  `submitted` record's when it stores the file. A record without one is described at the
  send as `<n> instances` (`1 instance` for one) from its summary's `instances`, or
  `A plate` when that is missing or not a whole number of at least one
  (`description.from_summary`).
- **The SHA-256** is counted as the sliced file's pieces pass to the state bucket
  (`following._Counted`) and kept in the `stored` record as `sha256`. A record without one
  has it computed at its first send, by reading the file from the state bucket in pieces,
  and written into the record only if the record is unchanged since it was read and still
  `stored` (a failed write is the line `sliced_sha256_unwritten`, and the send goes on).
- **The send's own checks** (`printer._sliced_file_to_send`), in order: an id of another
  form and
  a slice job with no record and no following of the user's, or one `asking.reckon` answers
  unknown, are `404` `front.slice_unknown` with one `detail` for all ("no sliced file
  of slice `<id>` for this user in group `<group>`") and a `refused` line whose `why` tells
  them apart; a record in any state but `stored`, `expired`, `failed` and `lost` (a
  `submitted` one), or a following with no record, is `409` `front.sliced_file_not_ready`.
  The slice service is never asked, so a send answers only the codes of its table, never
  `front.slice_unreachable`: `reckon` is called only for a record it answers from the state
  bucket alone. Then `reckon`'s answer: expired is
  `410` `front.sliced_file_expired` with the expired report's `detail`, not stored `409`
  `front.sliced_file_not_ready`. Unless `reckon`'s `slice_use` was `live`, the file is then
  stored afresh (`copy_onto_itself`; gone is `410` and the record turned `expired`). When the
  current group is neither the record's `group` nor in its `sent_under`, it is added there by a
  conditional write (`_note_sent_under`, at most `_WRITE_TRIES`, 5, tries when the record
  changes meanwhile); one that cannot be written is `503` `front.state_bucket_unreachable` and
  the relay is never asked. It stays when the relay then refuses: with no delivery job there
  it keeps the file no longer. Then
  `send` with `SlicedFile(slice, user_key, file, size_bytes, sha256, description, needs)`,
  the page's `print_from` and, only when the page named one, the keyword `printer=`, and the line `sliced_file_sent` (`repeat`, `stored_afresh`,
  `size_bytes`). Before every check, `print_from` (`printer._print_from`) is left out (the
  relay given None) or exactly `{"kind": "external"}` or exactly `kind` `"ams"`, `unit` and
  `slot`, each an integer that is not a boolean; anything else, `null` included, is `400`
  `front.bad_request` and reaches no relay. The ranges of `unit` and `slot` are the relay's
  to judge.
- **What the plate needs** (`printer.plate_needs`), PR-13: read from the summary kept whole in
  the `stored` record, its `material`, `nozzle_diameter_mm`, `nozzle_flow`, `filament_id`,
  `filament_profile` and, from stage 2 before other Onshape groups, `printer_model` (the
  printer type sliced for, "Bambu Lab H2S", which the relay compares with the printer's model
  for `delivery.plate_for_another_model`) and, since Fri 2027-01-01, `build_plate` (the
  [build plate](../contracts/plate-configuration.md#the-build-plate)'s word) (`NEEDS_FIELDS`) as the relay's `PlateNeeds`; a
  summary holding none of them gives `needs` None (a sliced file of before PR-13), and one of
  before a field was recorded gives that field None (the filament profile's two: the relay
  compares by material alone; the printer type: the relay does not compare it).
  A field missing or `null` is None; one of the wrong type (a material or a filament id that
  is not a text of at most 16 characters, a diameter that is not a finite positive number,
  a flow that is neither `standard` nor `high_flow`, a filament profile or a printer type that
  is not a text of at most 64 characters, `FILAMENT_PROFILE_CHARS` and `PRINTER_MODEL_CHARS`)
  is None with the line
  `plate_needs_unreadable` (`field`, `why`, `user_key`, `group`, `slice`), never a failure
  (`tests/test_plate_needs.py`).
  `GET /api/printer?slice=<id>` and `GET /api/printers?slice=<id>` (`printer._plate_for_status`)
  find the sliced file as a send
  does, without storing it afresh or writing anything: an id of another form, no record, a
  record not `stored`, or one due by the two-hour rule calls `printer(asker)`
  as without `slice`, never a refusal; a state bucket that fails is the same, with the line
  `plate_needs_unread`; otherwise `printer(asker, plate)`, a summary without any of them
  giving a `PlateNeeds` of Nones so that the relay still gives its verdict.
- **The sliced files** (`penguin_front.relaying.SlicedFiles`): `open` reads the record and
  the file through the bucket interface, in pieces of at most `CHUNK_BYTES` (1 MB), and
  refuses with `SlicedFileGone` only a record missing or not `stored` (an `expired` one, or
  one that never had a file), a user key or slice id that cannot name one, or the file gone;
  never by the two-hour rule. Closing its reader writes `sliced_file_served` with `to`
  `connector`. `expiry` reckons `{"slice", "expires_at", "expires_in_s"}` from the record and
  its two arguments alone, with `null` times while `print_live`, and None once the file is
  due or its record not `stored`; it does not look for the file itself. A failing bucket,
  or a record of a format this front server does not read, is the package's
  `StoreUnavailable`. Neither calls the relay.
- **Progress streams for delivery jobs** (`streams.delivery_stream`): the relay's
  `subscribe` is called with a stream's `deliver` as its listener before the stream is
  counted, so that no report is lost; a first report already final is sent at once, the
  subscription closed, and never counted; otherwise the stream is counted with the user's
  slice streams (its job `("delivery", <id>)`, so no slice job's id can name it) or refused
  `429` `front.too_many_streams`, its subscription closed. Reports pass by the same loop as a
  slice job's (`streams.follow`): once each and in rising `sequence`, a comment line after
  fifteen seconds of quiet, closed after a final report; the listener's `None` closes it
  with `why` `relay_ended`. `stream_opened` and `stream_closed` carry `delivery` in place of
  `slice`. A `HEAD` subscribes, closes at once and answers the stream's headers.

- **The command that lists the connectors still to be given a new token** (item 11,
  `penguin_front.renewing`): `python -m penguin_front previous-key-connectors`, with the same
  settings as `serve` (hosted, run where the front server's settings are, from phase 3). It
  makes the relay as `serve` makes it, on the state folder, without starting it, and calls
  `previous_key_connectors()`. Standard output holds the list alone: with no
  `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`, "No previous relay secret key is set …"; with one
  and no connector listed, "No connector is still to be given a new token: … so
  PENGUIN_RELAY_SECRET_KEY_PREVIOUS can be removed."; otherwise "`<n>` connector(s) still to be
  given a new token:", one line for each (`renewing._listed`): for a printer connector record
  (one holding `name`, as every relay of several printers gives)
  `  Onshape group <group>  printer connector <connector>  named <name>`, and for an entry of a
  relay of before, which named the paired printer,
  `  group <group>  connector <connector>  printer <printer_name>`
  (`tests/test_previous_key_connector_records.py`),
  and a line saying each is given one at its next sync and one still listed when the key is
  removed must be paired again; status 0. Its one log line, `previous_key_connectors_listed`
  (`count`, `previous_key`), goes to standard error and into the log folder. A state bucket
  that cannot be read (`StoreUnavailable`) is the line `previous_key_connectors_unlisted`
  (`detail`) and "penguin_front previous-key-connectors: the state bucket could not be read, so
  the connectors could not be listed: …" on standard error, status 1; a setting refused is
  `start_refused` and its words on standard error, status 2, as for `serve`. No key is in
  any line (`tests/test_previous_key_command.py`, with the real relay). A connector paired
  through the front server under the previous key is listed; after the replacement its sync
  with the old token is answered with a new one and it is still listed; its sync with the
  new token moves its record's `token_key`, and the list then says the previous key may be
  removed.

**Built meanwhile** (each owned elsewhere, each the guide's recommendation as the contracts
fix it):

- [a send repeated while its delivery job is live](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live):
  answered by the relay with the same delivery job;
- [the one-line description of a plate](README.md#the-one-line-description-of-a-plate):
  written by the front server, as above; the send carries no `description`;
- [how the connector's fetch of the sliced file is authorised](../delivery/README.md#how-the-connectors-fetch-of-the-sliced-file-is-authorised):
  the relay's own, an unguessable address; the front server only routes it;
- [clearing the recorded time of silence](../delivery/README.md#clearing-the-recorded-time-of-silence),
  [the rate limits](../delivery/README.md#the-rate-limits),
  [unpairing while a delivery job has not ended](../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended)
  and [pairing again](../delivery/README.md#pairing-again-three-cases): the relay's, nothing
  of the front server's;
- [a connector through Cloudflare](README.md#a-connector-through-cloudflare): no exception at
  Cloudflare.

### A printer that cannot be connected to: the front server's half

Built (item 19 of [Phase 5](#phase-5-the-printer)), against the stand-in relay and once
through printer delivery's real relay. Guide:
[A printer that cannot be connected to](README.md#a-printer-that-cannot-be-connected-to).
Contracts: the sections "A printer that cannot be connected to" of
[the wizard and the front server](../contracts/wizard-front-server.md#a-printer-that-cannot-be-connected-to)
and [the relay and its caller](../contracts/relay-caller.md#a-printer-that-cannot-be-connected-to);
the relay's half is [printer delivery's](../delivery/README-details.md#a-printer-that-cannot-be-connected-to-the-relays-half).
The relay makes every field of the printer object it gains (`id`, `serial_end`, `address`,
`address_source`, `connector_os`, `paired`, `outage`, `followed`, `connection_change`); the
front server passes the object on as it is given, and keeps nothing of an outage itself.

**`POST /api/printer/connection-change`** (`printer.connection_change`, acting for a group,
with the wizard's mark, as every printer request): the body read by
`_connection_change_body`, then the relay's `connection_change(asker, printer, values,
change, entered_age_s)`, its `Answer` passed on as every printer request's is. `400`
`front.bad_request`, never reaching the relay, for a body that is not a JSON object, a
`printer` that is not a string, `values` that is not an object holding `access_code`,
`address` or both and nothing else, a value that is not a string of at most 256 characters
(`CONNECTION_VALUE_CHARS`), an `id` that is not `c` and 16 lowercase hexadecimal digits, an
`entered_age_s` missing beside `id` or not a whole number from 0 to 600
(`ENTERED_AGE_MAX_S`), or an `entered_age_s` without `id`. Without `id` the call is given
`None` and 0. Every `detail` names the fault, never a value. From stage 2 the `printer` is a
printer's id and the change's values are held out of every line and of Sentry for the rest of
the request (`printer._hold`,
[Several printers: the front server's half](#several-printers-the-front-servers-half)). The relay judges the values
themselves (`404` `delivery.printer_unknown`, `409` `delivery.connection_change_unavailable`,
`422` `delivery.access_code_invalid` and `delivery.address_invalid`) and counts the request
with the user's other changes; the front server applies no limit of its own and keeps no
count of rejected access codes. An access code is in no line the front server writes, no
error report and no answer to a page: the request's body is never logged, and the relay's own
lines, written through the front server's log, name only which values a change held.

**The page's line when it shows a case** (`reports.py`): `POST /api/reports/failure` takes
the `what` `printer_case_shown` with the field `printer_case`, one of the ten cases
(`PRINTER_CASES`: the nine of a printer that cannot be connected to and, from stage 2,
`connector_needs_restart`), required with that `what` and dropped with any other, and
from stage 2 the optional field `printer`, the printer's id (`p` and sixteen lowercase
hexadecimal digits), dropped when absent or of another form, as a page of before sends none;
the line is the `failure_report` of every other `what`.

The stand-in relay answers the call (`relay_fake.REQUESTS["connection_change"]`) with the
contract's examples, as every call: by default the `202` of
`printer-connection-change-accepted.json`, and each refusal on demand; a body without a
printer is `printer-connection-change-bad-request.json`. The watch for secrets notes each access code handed to the real relay's
`connection_change` (`conftest._watch_the_real_relay`) as it does a pairing code.

*Tests:* `tests/test_printer_connection_change.py` (`test_the_route_reaches_the_relay`,
`test_each_bad_body`, `test_the_access_code_is_in_no_line_and_no_answer`, and a change through
the real relay, collected, rejected and shown, with no access code in any line) and
`tests/test_printer_case_report.py`.

### The last print's ending and the printer's state: the front server's half

Built Tue 2026-12-08 from [the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)
([the contract's section](../contracts/wizard-front-server.md#the-last-prints-ending-and-the-printers-state)).
The relay makes the printer object's `last_ending` and `printer_notice` and never sends the
state `failed`
([printer delivery's details](../delivery/README-details.md#the-last-prints-ending-and-the-printer-notice));
the front server passes the object on as the relay gives it, as every printer request's
answer, and holds neither news nor "seen", which are the page's.

**The page's lines for an ending** (`reports.py`): `POST /api/reports/failure` takes the
`what`s `last_ending_badge_shown` and `last_ending_seen` (`ENDING_LINES`), each with the
fields `ending_id` (`j` and eight, or `e` and sixteen, lowercase hexadecimal digits,
`ENDING_ID`) and `ended` (`done`, `failed` or `stopped`, `NEWS_ENDED`), required with either
`what` (`400` `front.bad_request` without them) and dropped with any other; the line is the
`failure_report` of every other `what`, counted toward the page's reports a minute. A front
server of before answers `400` to either `what`; the page sends each line once and never again
after a refusal. Neither reaches Sentry: they record what a user was shown, not an error met,
and `reports.WHAT_KINDS` gives both the kind of a note, which routes nowhere.

*Tests:* `tests/test_reports.py::test_the_last_ending_lines`,
`::test_a_last_ending_line_without_its_fields`,
`::test_an_endings_fields_beside_another_what_are_dropped`;
`tests/test_printer_requests.py::test_the_last_ending_passes_through` (the stand-in relay
answering with a body that holds both fields, `relay_fake.Relay.answer_with`);
`tests/test_log_reading.py::test_the_pages_lines_for_an_ending_are_no_errors`.

### The filament source a user picks: the page's line

Built Mon 2026-12-14 from [the design of G-Flex PETG as a filament](../docs/specs/2026-12-13-g-flex-petg-filament-design.md)
([the contract's section](../contracts/wizard-front-server.md#the-pages-line-when-a-user-picks-another-filament-source)).
`POST /api/reports/failure` (`reports.py`) takes the `what` `source_chosen` with the fields
`preselected` (a place or `null`), `picked` (a place) and `slice` (the slice job's id,
`SLICE_ID`, the form every route reads), required with that `what` (`400`
`front.bad_request` without them or with one of another form) and dropped with any other. A
place is exactly `{"kind": "external"}` or exactly `kind` `"ams"` with `unit` and `slot`
JSON integers that are not booleans, as a send's `print_from` (`_place`), the unit from 0 to
255 and the slot from 0 to 15 (`MAX_PLACE_UNIT`, `MAX_PLACE_SLOT`): every unit and slot the
relay reads of a printer's report, so every place the printer object gives the page passes,
while a negative or enormous number (two 4,001-digit integers once made an 8.4 kB line) is
refused. The line is the
`failure_report` of every other `what`, counted toward the page's reports a minute; it
records what a user chose, so it does not reach Sentry (`reports.WHAT_KINDS` gives it the
kind of a note). With the relay's line `send`, whose `preselected` is the relay's
preselection at the moment of the send, it tells a user's choice from a change at the
printer between the status and the send.

*Tests:* `tests/test_reports.py::test_the_source_chosen_line`,
`::test_a_source_chosen_line_of_a_bad_form_is_refused`,
`::test_a_chosen_sources_fields_beside_another_what_are_dropped`;
`tests/test_log_reading.py::test_the_pages_lines_for_an_ending_are_no_errors`.

### Several printers: the front server's half

Built Thu 2026-12-17 (stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
units 2A, 2F and 2J1) from [the design of several printers](../docs/specs/2026-12-15-several-printers-design-details.md)
and [the design of other Bambu Lab models](../docs/specs/2026-12-15-other-bambu-models-design-details.md),
against the stand-in relay and through printer delivery's real relay
(`tests/test_real_relay.py`), and joined in `together/` against two simulated printers; never
met a real printer other than the H2S, and shipped Sat 2026-12-19. Guide:
[Several printers](README.md#several-printers). Contracts:
[the wizard and the front server](../contracts/wizard-front-server.md) and
[the relay and its caller](../contracts/relay-caller.md). The relay keeps every printer
connector record and printer record and makes every answer; the front server checks each
request's shape, calls the relay with the `Asker` as for every printer request
([Running the relay](#running-the-relay-from-phase-5)), passes the relay's `Answer` on
unchanged (`printer.answered`), and keeps nothing of printers itself.

**The routes** (`printer._register_several`), registered only with a relay, each acting for
an Onshape group and, hosted, needing the wizard's mark when it changes something
([Requests from other sites](#requests-from-other-sites)):

| Request | The relay's call | What the front server takes |
|---|---|---|
| `GET /api/printers` | `printers(asker, plate)` | `?slice=<id>`: the plate found as for `GET /api/printer?slice=` (`_plate_for_status`), else `plate` None; never refused for the slice |
| `POST /api/printer/connectors` | `pair_connector(asker, code, name)` | exactly `code` and `name`, each a string; the code as typed (the relay normalises it), in no line |
| `PATCH /api/printer/connectors/<id>` | `rename_connector(asker, connector, name)`, or `move_connector(asker, connector, to, name, from_name=, to_name=)` | `name`, `configuration` or both, each a string; the two names are the cookie's ("Moving a printer connector" below) |
| `DELETE /api/printer/connectors/<id>?pairing=<paired.at>` | `remove_connector(asker, connector, pairing)` | no body; the query names exactly one `pairing` of 1 to `PAIRING_CHARS` (64) printable characters; another parameter beside it is not refused |
| `POST /api/printer/printers` | `add_printer(asker, connector, name, values, addition)` | exactly `connector`, `name`, `values` and `addition`; `values` exactly `serial`, `address` and `access_code`, each a string of at most `CONNECTION_VALUE_CHARS` (256) characters |
| `PATCH /api/printer/printers/<id>` | `update_printer(asker, printer, save, name=, nozzles_added=, nozzles_removed=)` | `save`, and any of `name`, `nozzles_added` and `nozzles_removed`, each list at most `NOZZLES_MAX` (8) nozzles, each exactly `{"diameter_mm": <a finite number>, "flow": "standard" or "high_flow"}`; one not given is None |
| `DELETE /api/printer/printers/<id>` | `remove_printer(asker, printer)` | no body |
| `GET /api/printer/printers/<id>/values` | `printer_values(asker, printer)` | nothing more; never retried; its answer carries `Cache-Control: no-store`, as every answer of the front server but a page file |
| `POST /api/printer/printers/<id>/pictures` | `ask_picture(asker, printer)` | no body ([a camera picture](../contracts/wizard-front-server.md#a-camera-picture)) |
| `GET /api/printer/printers/<id>/pictures/<picture>` | `picture(asker, printer, picture)` | nothing more; the relay holds it up to 10 s while the picture is being taken, so it is not timed (`requests_timing.UNTIMED`); the picture is in this answer's body only, which no line and nothing sent to Sentry holds |

The ids' forms: a printer connector `d` and sixteen lowercase hexadecimal digits
(`CONNECTOR_ID`), a printer `p` and sixteen (`PRINTER_ID`), an addition `c` and sixteen
(`ADDITION_ID`), a camera picture `i` and sixteen (`PICTURE_ID`), a save 20 of `[a-z0-9]` (`SAVE_ID`). **Every other shape is `400`
`front.bad_request`, and the relay is never called:** a body that is not a JSON object; a field
missing; a field not listed (the detail names each, cut to 40 characters); a field of another
type; an id in the path or the body not of its form; a nozzle list or a nozzle not of its form;
a value over 256 characters; a connector's removal whose query names no `pairing`, two, or one
not of its form; a removal with a body. No detail holds a value the page sent: each names the
fault. Names, the serial number's form, the nozzles' diameters and every other rule of the
design are the relay's to judge, with its own codes.

**Every configuration at once** (built Fri 2027-01-01). `GET /api/printers` and
`GET /api/printer/mine` with `configurations=all` call the relay with
`configurations=[<id>, …]`, every configuration of the user in the order of `/api/me`, taken
from the cookie alone; without the parameter, or with another value, the relay is called as
before. `GET /api/configurations` (`configuration.list_configurations`) acts for no group and
answers each configuration's `id`, `name` and `download_printers`, read from its stored
configuration; the state bucket not answering is `503` `front.state_bucket_unreachable`.

**Moving a printer connector** (built Fri 2027-01-01). A `PATCH` whose `configuration` is
another of the user's configurations calls `move_connector`; one that is none of the user's is
`403` `front.group_not_allowed` with a `refused` line, the relay never called; the header's own
is no move, so `name` is then needed (else `400`). The relay writes an entry in both
configurations' histories, its `how` `moved_out` or `moved_in` with `configuration`, the other
one's name (`configuration_history.MOVED_HOWS`).

**The send names its printer.** `POST /api/printer/deliveries` takes an optional `printer`, a
printer's id (else `400`), passed to `send` as the keyword `printer=` only when the page names
one; left out, as by a page of before, `send` is called without it, and the relay sends to the
Onshape group's only printer or answers `409` `delivery.printer_not_named`. The send's own
checks are unchanged ([Running the relay](#running-the-relay-from-phase-5), "As built").

**For pages of before.** `GET /api/printer` answers as built, the relay giving the Onshape
group's first printer by name of a supported standing, and is a kept route, `printer_status`
([Routes kept for pages of before](#routes-kept-for-pages-of-before)): each request writes
`kept_route_request`, and the log's report `kept-routes` counts them under
"GET /api/printer". `POST` and `DELETE /api/printer/pairing` (`printer.retired`) are refused
as every printer request is (no cookie `401`, an Onshape group the cookie does not list `403`),
then answer `404` `front.no_such_request`, whose detail says the route was retired with several
printers and a page of before reloads for the new version; the relay is never called
(`tests/test_printer_routes_before.py`). A printer connector of before syncing with this
relay is the relay's to answer; the front server passes on the case `connector_needs_restart`
in `GET /api/printers` as every printer object field.

**The three values held out of the log and Sentry.** An addition's `values` (held as soon as
the body is read, before their lengths are checked), a connection change's `values`, and the
three values `GET /api/printer/printers/<id>/values` fetched, once the relay answers `200`,
are held in the request's thread until the request ends (`printer._hold`, released by
`app.teardown_request`): in the log by `log.withholding` ([The log](#the-log), "A request's
held values") and in Sentry's gate by `sentry.holding`
([The sender to Sentry](#the-sender-to-sentry)). So no line the request writes, the `error`
line and a `500`'s trace included, and nothing it sends to Sentry carries them, however the
relay's exception words them. By name, in every line the relay writes, the log function
withholds `serial` and `access_code` at any depth and a `values` object whole
([Running the relay](#running-the-relay-from-phase-5), "As built", the log function). The
relay's own lines are the relay's to keep clean.

**The connector's telemetry kept off standard output.** A connector's telemetry line is printed
only when its event is one of `relaying.PRINTED_CONNECTOR_EVENTS`, 21 events whose every field
is a fixed word, a number, an id or a text that cannot hold a printer's IP address or serial
number: `connector_started`, `connector_stopping`, `connector_unpaired`, `pairing_offered`,
`printer_connected`, `printer_reconnected`, `computer_slept`, `connector_late`,
`reports_dropped`, `printer_messages_dropped`, `printer_report_cut`, `job_received`,
`fetch_done`, `upload_done`, `gate_answered`, `start_sent`, `first_status_after_start`,
`job_ended`, `print_stop_sent`, `print_stop_held`, `warning_answer_sent`,
`warning_answer_held` and `connection_change`. Every other event
(the printer's messages, `printer_connecting`, `printer_probe`, `printer_followed`,
`printer_follow_refused`, `note`, `printer_certificate`, and every event carrying a free text
from the connector's computer, `detail`, `message`, `trace` or `reason`) is written to the
minute's file only, counted in `printer_messages_kept`, since Railway keeps the service's
output beyond the owner's control and those lines may name an IP address or a serial number
(a believed model's `note` holds the model answer's `sn`, which no withheld name catches). The
list names those printed, so that an event the relay comes to accept later stays off the
output until it is named. Routing to Sentry does not depend on printing, so a connector's
error still reaches Sentry. `test_every_printed_event_is_one_the_relay_takes_with_no_free_text_from_the_computer`
holds the list against the relay's `telemetry.EVENTS`: no open row, no detail or trace but
`connector_started`'s `fetch_error` (PenguinSlicer's address, not the printer's), no field
naming an address or a serial number, each text field named.

**The history writer** (`relaying.history_writer(bucket, log)`, given by `make_relay` as the
relay's `history`): `history(group, user, entry, lines)` writes one printer entry of the Onshape
group's history with `configuration_history.record_printers`
([The configuration's history](#the-configurations-history)), the relay's `user`
`{"user_key", "name"}` given as the history's `{"id", "name"}`. It answers True once the entry
is written, and for a repeat of an entry already written, which writes nothing; False, with
no line, while the state bucket does not answer (or the write fails in any other way that may
pass), so that the relay keeps the entry due and calls again at its next tick; and for a call
of another shape (`ValueError`: an entry id, a user or a line the history does not take) the
line `configuration_history_failed` (`group`, `entry`, `user_key`, `step` `printers`, the
exception fields) and True, since such an entry can never be written. It never raises.

**The page's lines of stage 2** (`reports.py`, through `POST /api/reports/failure`, each field
required with its `what` and dropped with any other, a field missing or of another form
refused `400` `front.bad_request`):

- `printer_chosen`, a user choosing another printer or printer type: `where` (`settings` or
  `send`), `from` and `to` (a printer's id or `download`), `nozzle` (exactly `diameter_mm`,
  above 0 and at most 2, and `flow`, `standard`, `high_flow` or `null`), `fitted` (a nozzle or
  `null`), `outcome` (one of `CHOSEN_OUTCOMES`: `same_slice`, `slice_again`, `lay_out`,
  `change_settings`, `kept_slice`, `download_only`, `redrawn`, `wait_for_swap`,
  `slice_instead`) and `slice` (a slice job's id or `null`);
- `catalog_lost_shown`: `lost`, exactly `printers` and `filaments`, each a list of at most
  `LOST_NAMES` (50) names, each cut at `LOST_NAME_CHARS` (120) characters;
- `printer_type_none`, a printer for which no printer type and nozzle can be sliced:
  `printer` (an id or `null`), `model` (a text cut at 64 characters, or `null`),
  `diameter_mm`, `flow` (or `null`) and `reason` (`model_not_known`,
  `model_not_in_catalog`, `nozzle_not_in_catalog` or
  `printer_type_and_nozzle_not_offered`);
- `printer_case_shown` gains its optional `printer` and the tenth case
  ([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to-the-front-servers-half)).

**The page's line of stage 3** (`reports.CONFIG_FILE_CHOSEN`, the same rules):
`config_file_chosen`, written once a press of Put back from a file ends, with exactly `chooser`
(`file`, `cancelled` or `no_answer`), `file_bytes` (a whole number from 0, or `null`) and
`file_read` (`configuration`, `not_json`, `not_configuration`, `too_large`, `unreadable`, or
`null`); never the file's name or contents. A note in Sentry's routing, which sends nothing. It is
the record of whether the browser's file chooser opens inside real Onshape's panel (the plan's
decision 8). A front server of before stage 3 refuses it `400` during a deploy's overlap, and the
page drops that line alone. Test: `tests/test_reports_config_file.py`, against the contract's
example, and the kinds table in `tests/test_reports.py`.

**The import's line** (`reports.SLICER_PRESETS_READ`, the same rules): `slicer_presets_read`, written once
the page has read the files of an import from Bambu Studio or Orca Slicer, with exactly the fields of
[its contract](../contracts/wizard-front-server.md#the-pages-line-when-presets-are-read): counts under
fixed names, the program, a version of figures and points, names of settings in the form of one, and
how many names the page did not know. Anything else is `400`; the page sends only names PenguinSlicer
itself knows, so no text of a user's file passes. A note, which sends nothing to Sentry. Test:
`tests/test_reports_slicer_presets.py`.

**The History's Download** (`reports.CONFIG_HISTORY_DOWNLOADED`, the same rules):
`config_history_downloaded`, written once a press of an entry's Download, with exactly `entry`
(20 characters of `a`–`z` and `0`–`9`, `reports.HISTORY_ENTRY`); never anything of the file. A
note, which sends nothing to Sentry. `GET /api/configuration/history/<entry>/file` itself writes
no line, so this is the record of a Download's first use inside real Onshape's panel. A front
server that does not know it refuses it `400` during a deploy's overlap, and the page drops that
line alone. Test: `tests/test_reports_history_downloaded.py`, against the contract's example.

Each is a note (`reports.WHAT_KINDS`), routed nowhere in Sentry, and counted toward the page's
reports a minute. No page line carries a serial number, an IP address or an access code.

**Sentry's rows** (`sentry.ROUTES`): the relay's `printer_unknown_to_relay`, an error titled
as relay work with the fingerprint `[relay, printer_unknown_to_relay, <printer>]`;
`printer_model_not_yet_seen`, an error "Printer of a model not yet seen: <model> first reported
by <printer name> (relay)", fingerprint `[relay, model_not_yet_seen, <model>]`, sent once for
each model; `printer_record_upgraded`, a line `container`; the relay's
`configuration_history_failed`, an error as background work, as the front server's own line
of a save's entry; and nothing for the relay's `printer_values_asked`,
`printer_values_dropped`, `printer_listed_by_other_connector`, `printer_model_disagrees`,
`printer_model_unlisted`, `paired_printer_record_removed`, `printer_messages_day`, and for its
lines of the page's calls and of the records' steps (`printers`, `pair_connector`,
`rename_connector`, `remove_connector`, `add_printer`, `update_printer`, `remove_printer`,
`printer_addition`, `printer_settled`, `printer_record_removed`,
`printer_not_on_connector`), as for `printer` and `connection_change`; and nothing for the
page's three new notes.

**The stand-in relay** (`tests/relay_fake.py`) offers the eight calls of several printers,
each answering the contract's examples of several printers with their statuses
(`STAGE_2_REQUESTS`, `STAGE_2_ANSWERS`, the first success by default), and `send` with its
`printer` keyword; takes `history=None` at construction; gives `previous_key_connectors()`
from `relay.previous_key`, printer connector records with `name`; and notes as secrets for the
watch each pairing code given to `pair_connector` and each typed value given to
`add_printer`. It still offers `pair` and `unpair`, which no route calls.

*Tests:* `tests/test_printer_routes.py` (each route reaching its call with the asker and what
the page sent, each answering the relay's answer unchanged, the fetch with `no-store`, a store
that fails a write, the list with a slice, every refused shape and id, a removal's `pairing`
and body, eight nozzles and the name alone taken, no typed value in a refusal, the send's
`printer`, the send's new refusals passed on), `tests/test_printer_routes_before.py`,
`tests/test_printer_routes_withholding.py` (an addition's, a change's and the fetch's values in
no line, while the relay fails with them and while it writes, released at the request's end;
`serial`, `access_code` and a `values` object withheld by name, a list of the names kept, an
addition's result words written; a telemetry line that may name an address kept and not
printed, one of a printed event printed, and the printed list held against the relay's events),
`tests/test_printer_history_writer.py`, `tests/test_previous_key_connector_records.py`,
`tests/test_reports_printers.py`, `tests/test_sentry_rows_printers.py`,
`tests/test_relay_fake_printers.py`, and in `tests/test_sentry_gate.py` the planted values of
a fetch and of an addition leaving in no event of their request. Through the real relay,
`tests/test_real_relay.py` pairs and adds through the page's routes, and
`tests/test_printer_connection_change.py`, `tests/test_previous_key_command.py` and
`tests/test_two_front_servers.py` run on the records of several printers. Joined,
`together/tests/test_browser_printer.py` ([The printer on one machine](#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).

### The documentation site

Guide: [The documentation site](README.md#the-documentation-site).

Built with the user documentation (`penguin_front.docs` and `penguin_front.guides`; contract:
[the user documentation](../contracts/wizard-front-server.md#the-user-documentation); design:
[the documentation's details](../docs/specs/2026-12-21-documentation-design-details.md),
"Serving"). The pages and assets are rendered by `docs/user/`
([its README](../docs/user/README.md)) into `src/penguin_front/docs_pages/` and committed; the
front server only reads them, and its image holds them because it holds `front/src`.

- **Routes.** `GET /docs` (the contents page, `index.html`), `GET /docs/` (`308` to `/docs`),
  `GET /docs/<page>` and `GET /docs/assets/<name>.<hash>.<ext>`, registered by `docs.register`
  before `guides.register`. No sign-in is read and no cookie set: the cookie is never opened, so
  a cookie due to be extended is not extended here.
- **The per-process read.** `docs.load(folder)` reads `docs_pages/` once per process into a
  `Docs` (pages and assets in memory: 28 pages, and 42 assets, the stylesheet and 41 pictures),
  cached by the folder's resolved
  path, so every application a test builds shares it (`docs.load()` of the whole folder, imports
  included, 0.09 s). A missing folder, a folder without `index.html` or `not-found.html`, or two
  assets of one plain name stop the start with `DocsUnusable`, a `SettingError` of `docs_pages`
  naming the folder, which the start's `start_refused` line says.
- **A page.** `text/html; charset=utf-8`, the page policy `docs.CSP`
  (`default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none';
  frame-ancestors 'none'`), `Cache-Control: no-cache` (`docs.PAGE_CACHE`), a strong `ETag` of the
  first 32 hexadecimal characters of the page's SHA-256 (`docs.etag_of`), `nosniff` and
  `Referrer-Policy: no-referrer`, through `page_file`. `If-None-Match` is compared weakly (a
  list, or `*`): `304`, no body.
- **The hash rule for assets.** An asset answers `200` only under the first 12 hexadecimal
  characters of its file's SHA-256 in this release (`docs.ASSET`), its kind from
  `docs.ASSET_KINDS` (`.css` and `.png` only), `Cache-Control: public, max-age=31536000, immutable` (`docs.ASSET_CACHE`).
  Every other hash, case, kind, bare name, `..`, `%2e` or deeper path answers `404`
  `front.no_such_request` with `no-store`. The stylesheet and the pictures are both addressed
  flat under `/docs/assets/`. The pictures command's `manifest.json` beside the pictures is no
  asset and is never served (`test_only_the_stylesheet_and_the_pictures_are_assets`).
- **The missing page.** Any other name of one segment, `/docs/index` and `/docs/not-found`
  among them, answers `404` with `not-found.html` (policy, `no-cache`, no `ETag`) and writes
  `docs_not_found` with `asked`, the name with each character outside `[a-z0-9-]` as `?`, cut at
  `docs.ASKED_CHARS` (64). It is no `error` line. A deeper path or a trailing slash
  (`/docs/a/b`, `/docs/print-parts/`) answers the ordinary `404` `front.no_such_request` JSON.
- **The lines.** `docs_page` (`page`, and `from`: `help` only for the exact query value
  `from=help`, else null) for each page answered `200` or `304`; assets and redirects write
  none. `docs.DocsLines` holds `docs_page` and `docs_not_found` together to
  `DOCS_LINES_PER_HOUR` (600, *proposed*) in each hour of the clock (`floor(now / 3600)`, not a
  sliding hour), counts the rest, and writes one `docs_lines_dropped` (`count`) once the hour
  has ended: from its round (`Every`, `DOCS_LINES_ROUND_S` 60 s, in `ctx["loops"]` as
  `docs_lines`), from the next line, or at the stop (`ctx["at_drain_end"]`). The three lines
  are routed `NONE` in `sentry.py`, and `docs` is among `requests_timing.FIXED_PREFIXES`.
- **The redirects.** `guides.REDIRECTS`, the four rows of `docs/user/redirects.json`'s `guides`:
  `301`, `Location` exactly the row's, `Cache-Control: public, max-age=86400`
  (`docs.REDIRECT_CACHE`), `nosniff`, `no-referrer`; any other name `404`
  `front.no_such_request`. `docs.MOVED`, the page rows of its `docs` (none yet), answers the
  same way inside `/docs`. The rows are written in the code as well as in `redirects.json`,
  since the front server's image copies only `front/` (with the relay, the connector and the
  wizard's build) and could not read `docs/user/` hosted; `test_docs.py` holds the two equal.
- **The help lines** are the page's reports
  ([The page's reports about itself](#the-pages-reports-about-itself)).
- **The deploy check's step `docs`** reads `/docs` and one of its assets
  ([Running hosted](#running-hosted)).
- **Tests.** `tests/test_docs.py` (208 with parameters, about 0.4 s): every page served without
  a sign-in byte for byte with its headers and ETag; no cookie for a signed-in browser whose
  cookie is due; `304` for four forms of `If-None-Match`; `/docs/` `308`; `HEAD`; no script,
  form, handler or style in any page; hosted, pages and assets with no wizard's mark; each asset
  with its kind and year's cache, every asset a page names served, 15 other hashes and names
  `404` with `no-store`, a changed stylesheet's old address `404`; the missing page and its
  line for ten names; deeper paths `404`; `docs_page` with `from` for six queries and a `304`;
  the hour's limit with the real 600 on a fake clock, the count before a new hour's line, at the
  stop, and once only; the loop and its stop wired; the three lines routed nowhere; the folder
  read once for two applications, and refused without its pages or with two assets of one
  name; **each page's recorded inputs equal to its sources** (`render.recorded_inputs`, loaded
  from `docs/user/render.py` by path), so a source, picture or table of settings changed
  without a render fails here; the pictures shown equal the pictures taken, and the budgets
  (300,000 bytes each, 8,000,000 in all, read from the `*.png` files); the models list under
  "Which models PenguinSlicer sends to" of `printer-models` equal to
  `model_families.MODEL_FAMILIES`, each model's standing in words, and each family's section
  naming its models; `guides.REDIRECTS` and `docs.MOVED` equal to `redirects.json`; each row's
  `301`, cache, `Location` and anchors; every old address (17 listed, and every `/guides/`
  literal in the wizard's, front server's and printer delivery's code and the contracts)
  landing on an id of its page; any other guide name `404`.
  `tests/test_docs_check.py` runs the documentation check whole over the checkout and its
  `--self-test`, printing each one's time (about 0.6 s and 0.7 s), and, since the review fixes of
  Mon 2026-12-21, `docs/user/render.py --check` with `docs/user/.venv/bin/python` (this project's
  environment lacks the pinned Markdown library), so a rendered page or the wizard's help texts'
  module that differs from its sources byte for byte fails the suite (under a second; a missing
  `docs/user/.venv` stops `make -C front test` before its first test; `make -C front install`
  makes it). `tests/test_rules.py` holds
  the four routes to the contract's rows of phase "documentation" and the page files' marking;
  `tests/test_identity.py` the four paths without a sign-in; `tests/test_seams.py` the loop
  `docs_lines` and its stop among an application's loops and drain-end calls.

### Prusa printers: the front server's half

Built Tue 2026-12-29. Guide: [Prusa printers](README.md#prusa-printers). Contract:
["Prusa printers"](../contracts/wizard-front-server.md) of the page's.

- `POST /api/printer/printers` takes `kind`, `bambu` when left out, `model` with a Prusa (one of the relay's `PRUSA_MODELS`), and the `values` of that kind;
  `POST /api/printer/connection-change` takes `username` and `password`. `password` is withheld from
  the log and Sentry as `access_code` is.
- `connector_versions.py` reads `abilities` of the connector version it serves, and the relay asks it
  what a restart would bring a printer connector (`abilities_on`); `GET /connector/current` tells them.
- `reduced_log.py` keeps of PrusaLink's answers what its `_of_a_prusa` lists, and makes the lines `prusalink_refused`,
  `prusalink_upload` and `prusalink_storage` of the others (`_asked_of_a_prusa`).

*Tests:* `tests/test_prusa_printers.py`, `tests/test_connector_versions.py`.

### The printer connector's file and its code

Built (PR-4 of [printer delivery after the first prints](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)),
with printer delivery's real packing
([the relay and its caller](../contracts/relay-caller.md#making-the-relay)). With a relay, the
front server serves `GET /connector.py` and `GET /connector/<wheel>`
([the contract](../contracts/wizard-front-server.md#the-printer-connectors-file-and-its-code)),
without a sign-in and without a limit (`penguin_front.connector_files`). At start,
`create_app` packs the folder `PENGUIN_CONNECTOR_DIR` (default `delivery/connector/` of the
checkout) once with the relay package's `pack_connector`, so a change of the folder while
the front server runs changes nothing it serves; a restart serves the new code. A folder that
cannot be packed (`ConnectorUnusable`, or a template without `__PENGUINSLICER_ADDRESS__`) is
`ConnectorFolderUnusable`, a `SettingError` of `PENGUIN_CONNECTOR_DIR`, which stops the start
with `start_refused` as an unusable page folder does. The packing gives the code id and the
build time of the code served (`Served.code_of`, `Served.build_time`,
[the connector's code, as served](../contracts/connector-relay.md#the-connectors-code-as-served)):
the build time comes from the git history of `PENGUIN_CONNECTOR_DIR`, so a deploy that packs
a folder with no history, or one with changes not committed, serves none. The `start` line
names both, `connector_code_of` and `connector_build_time` (`null` when not known), so that a
connector's `connector_started` line can be held against the code this start serves
(`tests/test_server.py`).

The template is packed once and filled in per request (`Served.template`,
`connector_files.address_to_write`), in one of two ways:

- **Hosted** (`PENGUIN_BASE_URL` begins `https://`, the notion of hosted `identity.py` and
  `pages.py` already use): the address written is `PENGUIN_BASE_URL` itself, never anything
  of the request, whatever its `Host` says; no `http` address is ever written. A hosted
  front server serves everything over HTTPS (the owner, Sat 2026-12-05).
- **Not hosted** (any other `PENGUIN_BASE_URL`, set or not): the address written is the one
  the request came to, `request.scheme` and the raw `Host` header, with no setting needed.
  Anything that reaches a front server run on one machine is on a trusted network, and a
  home network's addresses change too often to fix one (the owner, Sat 2026-12-05). A
  `Host` that is missing or not of the strict form is answered `400` with the plain sentence
  `connector_files.HOST_NOT_USABLE` and the line `connector_py_refused` (`reason`
  `host_not_usable`; the header is never written).

Either address is held to the strict form (`http` or `https`, a host of letters, digits,
dots and hyphens or a bracketed IPv6 literal that `ipaddress` takes, an optional port of at
most 65535, nothing else; `PENGUIN_BASE_URL` not of that form is a `SettingError` at start)
and written as the inside of a JSON string, since the template's placeholder stands inside
string literals. This check is the only thing between a request header and code a person
runs, so the fast suite tries it with hostile headers (quotes, backslashes, newlines, `@`,
paths, spaces, non-ASCII, an over-long port, empty and missing). Both answers carry
`Cache-Control: no-store` and `X-Content-Type-Options: nosniff`.

Tests: `tests/test_connector_files.py`. The fast suite gives every application a stand-in
connector folder (`front_helpers.make_connector`), which the stand-in relay's packing and the
real one both pack; one test packs the checkout's real `delivery/connector/` with the real
relay and holds the served file and wheel to it
(`test_the_real_relay_packs_the_checkouts_connector_and_both_files_agree`). Joined, the real
front server hands out the file that this machine's `uv` runs, in the joined suite's
`tests/test_connector_file.py`
([the joined suite](#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).

**Over a plain address.** Over an address that begins `http://`, the printer connector's code
is fetched unencrypted, so whoever can see the connection can change the code the printer
connector runs at its next start. A plain address is for a network trusted end to end, such
as a tailnet. The connector follows no redirect, so a plain address that a proxy would turn
into a secure one is refused rather than followed; the address written into the file is the
one the connector will use.

**Hosted.** The front server's image holds `delivery/connector/` beside the front server's
code, so a deploy serves the connector's code of the same commit; phase 3 builds the image.

### The connector version and its download addresses

Built Wed 2026-12-23 against made-up files ([the plan](../docs/plans/2026-12-23-rust-connector-plan.md),
B3 and B4). With a
relay, the front server serves the printer connector as one executable, with no sign-in and no
limit (`penguin_front.connector_versions`,
[the contract](../contracts/wizard-front-server.md#the-printer-connector-as-one-executable)):
`GET /connector/current` and the files at `/connector/mac`, `mac.zip`, `windows`, `linux` and
`names.json`, each with `X-Content-Type-Options: nosniff` and, but for `names.json`, the name a
browser saves it under.

**The folder.** `PENGUIN_CONNECTOR_VERSION_DIR` holds one **connector version**
([its files](../contracts/connector-relay.md#a-connector-version)), which the deploy command puts
into the files it sends to Railway. `connector_versions.load` reads it once, at start, into
memory, so a change of the folder changes nothing until the next start and no name in a request
ever reaches the disk. A folder holding only its `README.md` holds none: each address answers
`404 front.no_such_request` and the front server runs. A folder with half of a connector version, or
one whose sizes, SHA-256 or `names.json` are not what `version.json` says, or whose signature is not valid,
stops the start with a `SettingError` naming the file. The `start` line names the code id offered,
`connector_version` (`null` for none), the one that waits for a signature, `connector_waiting`, and in
`connector_earlier` the code of each system whose program is of an earlier
one. The functions and classes in `names.json` join those kept in a connector's frames for Sentry.

**Which code each system is served, inside the process.** `context()["connector_files"].version` is the
`connector_versions.Version` served, or None. Its `programs` gives the `Program` (`code`, `built`) for each
of `mac`, `windows` and `linux`; the Mac's may be of an earlier code than the others
([the contract](../contracts/wizard-front-server.md#the-printer-connector-as-one-executable)).
**`version.restart_brings(os, code)`** says whether a restart would bring a newer program on one
computer: given the `platform.os` of the connector's telemetry (`macOS`, `Windows`, `Linux`) and the code
id of its `User-Agent`, it answers the `Program` a restart would bring, or None when a restart changes
nothing. It answers None for every Mac while the Mac's program is of an earlier code, also for one that
runs a code older still, because no released connector takes a program then. It is about the
executable alone: `connector.py` takes the wheel at each start, whose code id is
`connector_files.code_of`.

**The connector bucket.** `python -m penguin_front connector-bucket list`, `get <version> <folder>`,
`put <version> <folder>`, `delete <version>` and `check <version> <folder>`, which asks the bucket nothing
(`penguin_front.connector_bucket`), are the deploy
command's: the running front server never reads that bucket. `<version>` is the code id and the build time,
`0123456789ab-20261223T160000Z`, since the same code merged again is another connector version. They take `PENGUIN_R2_ENDPOINT`,
`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY` and `PENGUIN_CONNECTOR_BUCKET` from the
environment and refuse any bucket but `penguinslicer-connector`. A connector version lies under
`versions/<version>/`; `put` writes `version.json` last and `delete` removes it first, so one
without it counts as absent, and `put` leaves a stored one as it is, but adds the signature it was given. `get`,
`put` and `check` hold the files to `connector_versions.load`, a signature to the checkout's public keys. Status 0 done, 1 R2 or the files failed, 2 refused, 3 `get`
found none. Each request waits at most 10 s (*proposed*).

Tests: `tests/test_connector_versions.py` and `tests/test_connector_bucket.py`.

### The signature of a connector version

`penguin_front.connector_signing`
([the contract](../contracts/wizard-front-server.md#the-signature-of-a-connector-version)). The printer
connector takes only a connector version whose `version.json` the owner has signed with minisign, so the front
server is given two: the one to offer, in the folder above with its `version.json.minisig`, and in the
folder's `waiting/` the newest when it has no signature yet. In `waited/` lies the one that waited until this
deploy, when `waiting/` holds another.

- **The public keys** are `delivery/connector-rust/public-keys.txt`, the file built into the printer connector,
  which the image holds too (`PENGUIN_CONNECTOR_KEYS_FILE` names another). `checked(statement, signature, keys)`
  is the one place a signature is checked, with the library `py-minisign`: any one key suffices, and only
  minisign's prehashed form, as in the printer connector. With no key in the file every signature is refused.
- **`Versions`**, `context()["connector_files"].versions`, holds `offered`, `waiting` and `waited`; `connector_files.version`
  is the one offered now, which the download addresses, the header `X-PenguinSlicer-Connector` and
  `abilities_on` read at each request.
- **`POST /connector/waiting`** takes a signature of the one that waits, of at most `MAX_SIGNATURE` (2,048)
  bytes: it is written to the state bucket as `connector-signatures/<version>.minisig` first, and then that
  connector version is offered, with the line `connector_version_offered`. Everything else is refused in one sentence.
- **A restart and a second front server.** `Versions.look` reads that file at each start and every `LOOK_S`
  (60 s) at the front server at work, for the one that waits and for the one in `waited/`, whose signature the
  front server of before may have taken while the deploy ran, and offers the connector version once its signature is there. A bucket that
  does not answer is the line `connector_signature_not_read` and another look, and never stops the start. Nothing that lies in
  `waiting/` or `waited/` does: what cannot be used is the line `connector_version_not_read` and left out, and one with
  its valid signature beside it is offered at the start. The
  deploy command stores the signature beside the connector version in the connector bucket at its next run.
- An unsigned connector version is offered as before, without `signed`: on one machine, and hosted until the
  first signature. A printer connector that checks signatures does not take it.

Tests: `tests/test_connector_signing.py`.

### Tests

First against a stand-in relay that meets [the relay and its caller](../contracts/relay-caller.md)
(its answers the page's example files), then against the real relay on the folder form, with
fakes for the connectors and a fake clock. Built against the stand-in:
`tests/test_relay_fake.py` (the stand-in held to the contract's import, its tables'
calls and arguments, and its answers to the example files the examples' README gives each
call's request, with the statuses the contract lists for it, an example of each status of
each call), `tests/test_printer_examples.py` (every answer the page's contract lists for a
printer request, each status with its code in the request's table or prose, and the `503`
and `404` of the relay's two exceptions, has an example file named in the examples' README
beside that request, a complete error report or answer, `Retry-After` beside each
`delivery.rate_limited`; the contract read without its sections headed "To be built", the
requests of its as-built headings being the phase 5 rows of its table of requests, with no
count written in the test; the stand-in reading only the examples' README rows whose file
is in the as-built folder and whose request a call answers today, the print stop's
`POST /api/printer/print-stop` among them),
`tests/test_relay_store.py`,
`tests/test_relay_start.py` (the two settings, the relay made, started before serving and
stopped first, a start that fails and is never stopped), `tests/test_relay_log.py` (the
relay's `log`: the contract's two example lines field for field, in standard output and the
minute's file, a component, fields and an event of every other form, the front server's own
fields, the withheld fields and the keys in every text a line holds, handed over as bytes
or in hexadecimal or base64, two fields that withholding makes alike, a line holding itself
twice and one nested past the interpreter's limit, lines from
many threads at once, and a connector's telemetry over HTTP through the running server),
`tests/test_connector_routes.py` (the routing, through the test client and
through waitress), `tests/test_printer_requests.py` (each request against every example
answer of its call, the asker, the group check, the two exceptions and malformed bodies),
`tests/test_printer_send.py` (the send's checks, storing afresh, the repeat, the SHA-256
and the description), `tests/test_description.py`, `tests/test_keeping.py` (the second
rule wherever expiry is reckoned, and the sliced files), `tests/test_printer_streams.py`
(a delivery job's stream, event for event against its example, and the four streams across
slice and delivery jobs) and `tests/test_printer_restarts.py` (the restart rows that concern
a print); and against the real relay, `tests/test_real_relay.py`, as the last bullet says.
Every bullet below is built, against the stand-in but the first and the last, which say
what they are built against.

- The front server's store passes the relay's own store tests (built: the contract's table,
  and `store_tests` itself against the real package).
- The relay is given the cookie's user and the checked current group, never the cookie; a
  request naming a group the cookie does not list never reaches the relay.
- Each `/api/printer` request reaches its call and answers the relay's `Answer` unchanged,
  with the version header; `UnknownDelivery` answers `404` `front.delivery_unknown` and
  `StoreUnavailable` `503` `front.state_bucket_unreachable`; a malformed body is `400` and
  never reaches the relay.
- A send of another user's slice job is `404`, of the user's own slice job submitted under
  another of the user's groups `404` with the same body, of an unfinished one `409`, of an
  expired one `410`, none reaching the relay; `sliced_files.expiry` called with
  `print_live` true answers `expires_at` `null` and calls nothing of the relay (a stand-in
  relay that fails any call made during it); an accepted send stored the file afresh and passed its
  size, SHA-256 and description.
- The description of a plate of one, two and three parts, and of one instance, is the
  contract's; a name of 61 characters is cut.
- A sliced file whose `slice_use` is live is never due; one whose last print ended at
  1 h 59 min ago is kept and at 2 h 1 min is due.
- A delivery job's stream sends `version`, the first report and each listener's report, and
  closes on a final report and on `None`; a fifth progress stream across slice and delivery
  jobs is refused `front.too_many_streams`.
- Every path under `/printer/` reaches `connector_app` without a cookie, with `REMOTE_ADDR` and
  `wsgi.url_scheme` set; no other path does (built).
- Each row of the restart tables of [the architecture](../docs/architecture.md#what-a-restart-does)
  that concerns a print: the front server's half, against the stand-in (built).
- Asked to stop, the front server calls `relay.stop()` before it stops taking requests
  (built: first in the stop, before the listening socket is closed, the progress streams
  close and the `stop` line; a held sync, of the stand-in in `tests/test_relay_start.py` and
  of the real relay in `tests/test_real_relay.py`, reaches its connector answered `stopping`
  before the front server ends, and a connector's request still in flight at the bound is cut
  with its line).
- With the real relay (built, `tests/test_real_relay.py`): every `store_tests` test; a walk
  through the application from a connector's offer to a finished print, the connector's fetch
  through the front server being the sliced file's bytes; `UnknownDelivery` and
  `StoreUnavailable` of the real relay answered `404` and `503`; the watch for secrets given
  every pairing code typed, token issued and download address the real relay makes; and
  fifty held syncs beside forty progress streams with twenty short requests answered, on
  107 threads (fifty, forty, the ten followings and seven spare), every held sync answered
  at the stop.

## Secrets and settings

Guide: [Secrets](README.md#secrets).

PenguinSlicer has five secrets, and with Sentry a sixth, the DSN of its Sentry project, which
the front server and the slice service each hold. The front server holds five, as settings
given to it through Railway: the DSN (`PENGUIN_SENTRY_DSN`, below); the Onshape app's secret (`PENGUIN_ONSHAPE_CLIENT_SECRET`, with its
identifier `PENGUIN_ONSHAPE_CLIENT_ID`, which is not a secret, by the owner's ruling of
Sat 2026-12-05: it is in every signing-in user's address bar, is set from
`deploy/settings.toml`, and a log line may show it), from phase 3; the cookie key (`PENGUIN_COOKIE_KEY`, and from
phase 3 `PENGUIN_COOKIE_KEY_PREVIOUS`); from phase 5 the relay's secret key
(`PENGUIN_RELAY_SECRET_KEY`, and during a replacement `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`,
each 64 hexadecimal digits, fixed by [the relay and its caller](../contracts/relay-caller.md#making-the-relay));
and the credential that reads and writes both buckets, from
phase 3 (`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`, with the account's
endpoint and the buckets' names, `PENGUIN_R2_ENDPOINT`, `PENGUIN_STATE_BUCKET`,
`PENGUIN_LOG_BUCKET`, as plain settings). None is in the repository, a bucket, a log line or
a page. The cookie key or the relay's key absent or of the wrong form, or one of the R2
credential's two values without the other, stops the start with a log line naming the
setting, never its value. On one machine the development identity stands in for Onshape's
two, and the folder form for the bucket credential.

**The reduced form** (built, phase 3; the owner's decision of Sat 2026-12-05: "make the prod
work without those values", so that an agent can bring production up and test it before they
exist). `Settings.reductions` names what the front server runs without, and nothing else
changes how it starts:

- `sign_in`: the development identity off and `PENGUIN_ONSHAPE_CLIENT_ID` or
  `PENGUIN_ONSHAPE_CLIENT_SECRET` absent or empty (both are then None). The client for
  Onshape is not made (`app.onshape_client` gives None); `/signin` and `/signin/callback`
  answer the failed sign-in page at once with `front.sign_in_unavailable` (`503`, a failure
  of the service, the service's two sentences), its `error` line written, nothing sent to
  Onshape (`signing_in._not_set_up`). Every request carrying a valid cookie works as ever.
  The development identity stays refused when hosted.
- `buckets`: hosted (`PENGUIN_BASE_URL` `https`) and not at R2: both `PENGUIN_R2_ACCESS_KEY_ID`
  and `PENGUIN_R2_SECRET_ACCESS_KEY` absent, whatever other R2 settings are given, gives both
  buckets in their folder form at `DEFAULT_STATE_DIR` and `DEFAULT_LOG_DIR`
  (`/var/tmp/penguin-front/`, which the image's user `penguin` can write: `/var/tmp` is open to
  every user in the base image), or at the folders given. Nothing there outlasts a deploy or
  a restart of the container (sliced files, configurations, printer connectors and printers, delivery jobs,
  the log beyond Railway's own log view): the stated cost.

Never silent: `create_app` writes one `reduced_form` line (`what`, `detail` in plain words,
`settings.REDUCED_WORDS`) for each at every start, once nothing more can refuse it; the report
of the joints names each in `reduced`; the deploy check prints each as a `WARNING  reduced:`
line at the top of its report and passes, unless `--whole`, which the deploy command passes
whenever its environment holds the owner's three values, makes a step `whole` fail. Tests:
`tests/test_settings.py` (each start, the keys and half an R2 credential still stopping it),
`tests/test_joints.py::test_the_reduced_form_is_named_in_the_report_and_at_start`,
`tests/test_signing_in_limits.py::test_in_the_reduced_form_a_sign_in_answers_at_once_and_a_cookie_still_works`,
`tests/test_deploy_check.py` (the warnings and `--whole`).

The other settings: `PENGUIN_DEV_IDENTITY`, `PENGUIN_SLICE_URL`, `PENGUIN_STATE_DIR`,
`PENGUIN_LOG_DIR`, `PENGUIN_WIZARD_DIST`, `PENGUIN_VERSION`, `PENGUIN_GROUPS_REREAD`,
`PENGUIN_FRONT_THREADS`, `PENGUIN_FRONT_STOP_S`, `PENGUIN_PRINTER_MESSAGES` (`on`, the
default, or `off`: [Running the relay](#running-the-relay-from-phase-5)), and the public
address (`PENGUIN_BASE_URL`, used for the callback's address and the origin check). Each one's default is in
[Running phase 2 on one machine](#running-phase-2-on-one-machine).

**As built** (`penguin_front.settings.Settings.from_environ`), each is read once at start
and checked for its form; one of the wrong form stops the start with `SettingError`, whose
message begins with the setting's name and never quotes a secret; the command writes the
log line `start_refused` (`setting`, `detail`) on standard output, where every log line
goes (the log bucket is itself a setting, so this line reaches no file), says the same
words on standard error, and exits with status 2. `PENGUIN_DEV_IDENTITY` is `1` (on), or
unset, empty or `0` (off). `PENGUIN_SLICE_URL` and `PENGUIN_BASE_URL` are `http` or `https`
addresses with no path (a trailing `/` is dropped), no user or password, and a port, if
given, from 1 to 65535. The three folders are absolute paths. `PENGUIN_VERSION` has the
version's form and a real date and time. `PENGUIN_GROUPS_REREAD` is `never` (the default) or a whole number of
seconds of at least 1. `PENGUIN_FRONT_THREADS` is a whole number from 1 to 1,000.
`PENGUIN_FRONT_STOP_S` is unset or a whole number of at least 1. The five intervals a
joined run on one machine shortens, so that no test waits on real time, are each unset or a
number of seconds above zero with at most three decimals: `PENGUIN_LOG_GATHER_S`, the
seconds between two gatherings of the slice service's lines (5 unset, `LOG_GATHER_S`);
`PENGUIN_RELAY_HELD_WAIT_S` and `PENGUIN_RELAY_STALE_AFTER_S`, the relay's `held_wait_s` and
`stale_after_s`, passed to it only when given ([Running the relay](#running-the-relay-from-phase-5));
`PENGUIN_PRINTER_POLL_S`, which, given, the front server writes into the page it serves as
`<meta name="penguinslicer-printer-poll-s" content="…">` after the version's tag, the page then
asking the printer's status that many seconds apart instead of its ten; and
`PENGUIN_RETRY_FIRST_WAIT_S`, which, given, it writes after that as
`<meta name="penguinslicer-retry-first-wait-s" content="…">`, the page then waiting that long
instead of its one second before it tries a failed request again or opens a closed progress
stream again, the later waits doubling from it as before. Each figure is written
whole, in plain digits with up to three decimals and no trailing zeros (`999999.5`, `40`), the
only form the page reads; an `index.html` with no `>` after the version's placeholder cannot
take the tags, and with either setting given is `PagesUnusable`. `PENGUIN_RELAY_RATE_LIMITS`
raises the relay's counts of requests a minute for such a run, whose near-zero intervals make
more requests than production does: unset, or `name=count` pairs joined by commas, each name a
field of the relay's settings ending in `_per_minute` named once and each count a whole number
from 1 to 1,000,000 (`syncs_per_minute=6000,status_per_minute=6000`). `PENGUIN_COOKIE_KEY`, when
the development identity is off, must be set; it and `PENGUIN_COOKIE_KEY_PREVIOUS`, whenever
given, are held to the relay's keys' form, the form the setup command makes: 64 hexadecimal
digits (either case), anything else refused naming the variable and the value's length,
never the value (`settings._cookie_key`; the security review's F5: a short or mistyped key
could be guessed from one cookie). Its value never appears in the settings' printed form. From phase 5 (built), `PENGUIN_RELAY_SECRET_KEY`, when the
development identity is off, must be set to 64 hexadecimal digits (either case), read as its
32 bytes (`Settings.relay_key`); `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` likewise when set
(`relay_key_previous`), and only beside the first; a value of another form is refused
naming its length, never quoting it, and neither key appears in the settings' printed
form. With the development identity on and no relay key, one is made at start
([Running the relay](#running-the-relay-from-phase-5)). From phase 3 (built):
`PENGUIN_COOKIE_KEY_PREVIOUS`, when set, only beside `PENGUIN_COOKIE_KEY`;
`PENGUIN_ONSHAPE_CLIENT_ID` and `PENGUIN_ONSHAPE_CLIENT_SECRET` (`settings.ONSHAPE_CLIENT_ID`,
`settings.ONSHAPE_CLIENT_SECRET`), each required when the development identity is off (after
the cookie key and the relay's key are checked) and never read when it is on; neither they
nor the cookie keys appear in the settings' printed form. `ONSHAPE_CLIENT_ID` and
`ONSHAPE_CLIENT_SECRET` are never read by anything of PenguinSlicer's: they carry another
product's credentials (PenguinCAM's) in the owner's shells and the agents' containers
(`tests/test_settings.py` holds that no file under `front/`, `deploy/`, `wizard/`, `slice/`
or `delivery/` reads them, and that set beside PenguinSlicer's they are ignored). The
development identity with an `https` `PENGUIN_BASE_URL` stops the start
([The development identity](#the-development-identity)). `PENGUIN_ONSHAPE_AUTHORIZE_URL`,
`PENGUIN_ONSHAPE_TOKEN_URL` and `PENGUIN_ONSHAPE_API_URL`, unset for Onshape's addresses of
[Calls to Onshape](#calls-to-onshape), are `http` or `https` addresses with a path and no
user, query or fragment; `PENGUIN_ONSHAPE_RECORD`, an absolute path, is given only by the
calibration command ([The calibration run](#the-calibration-run)). With the development
identity on, any variable Railway gives a deployment stops the start
([The development identity](#the-development-identity)). **Which form each bucket takes**
(built in phase 3, `settings._buckets`): a bucket whose folder (`PENGUIN_STATE_DIR`,
`PENGUIN_LOG_DIR`) is set is that folder. A bucket whose folder is unset is at R2 when the
front server is hosted (`PENGUIN_BASE_URL` `https`) or any of `PENGUIN_R2_ENDPOINT`,
`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`, `PENGUIN_STATE_BUCKET` and
`PENGUIN_LOG_BUCKET` is given, and is otherwise the folder of the table below, so the
one-machine start is unchanged. A bucket at R2 needs the endpoint (an `http` or `https`
address with no path; `http` for a fake of R2 on one machine), the access key id and the
secret (each printable, without spaces, never quoted) and its bucket's name (3 to 63
lowercase letters, digits and hyphens, a hyphen neither first nor last); the log bucket may
not name the state bucket. The first missing one stops the start, named:
`PENGUIN_R2_ENDPOINT: is needed for the state bucket and the log bucket at R2: the front
server is hosted (PENGUIN_BASE_URL is https) and PENGUIN_STATE_DIR and PENGUIN_LOG_DIR
unset`. Neither the key id nor the secret is in the settings' printed form.
`PENGUIN_BEHIND_RAILWAY_EDGE` is `1` (on) or unset, empty or `0` (off)
([Running hosted](#running-hosted)).

**Sentry's settings** (built Wed 2026-12-16, `settings._sentry`; the names and forms are
[the contract's](../contracts/sentry-events.md#settings)):

- `PENGUIN_SENTRY_DSN`, the DSN of the project `penguinslicer`, a secret. Empty or absent:
  nothing is sent, and everything before the send still runs. With the requirement `1`, only
  the hosted form is accepted (`https://<32 lowercase hexadecimal digits>@<host>/<project
  number>`, a host that is not loopback); with the requirement off, the loopback form too
  (`http://<32 hex>@<127.x.x.x, localhost or [::1]>:<port>/<number>`), for a test's fake
  ingest (`settings.dsn_form`). A DSN of neither form with the requirement off sends nothing,
  and the sender prints `sentry: DSN not of its form, nothing sent` once
  (`Settings.sentry_dsn_refused`). It is never in the settings' printed form, never quoted in a
  refusal (its length only), and is replaced wherever it appears in what is sent, with its key.
  The deploy command's `setup` writes it to each service marked `sentry_dsn = true` in
  `deploy/settings.toml`, before it writes the requirement; it is never in the repository.
- `PENGUIN_SENTRY_REQUIRED`: `1`, a DSN absent or not of the hosted form refuses the start,
  naming `PENGUIN_SENTRY_DSN`, so a hosted release lacking it fails Railway's health check and
  the release before keeps serving; `0`, empty or absent, not required; any other value
  refuses the start naming itself. Hosted, `setup` sets it `1`, or `0` in
  [the off state](../deploy/README.md), which also removes the DSN.
- `PENGUIN_SENTRY_LOG_FLUSH_S`: the seconds the library's batcher of log lines waits, more
  than 0 and at most 60; 5.0 unset.
- `PENGUIN_SENTRY_SLOW_S`: each request type's slow threshold, `type=seconds,...` in the form of
  `PENGUIN_RELAY_RATE_LIMITS`, over the nine types (`settings.SENTRY_SLOW_S_DEFAULTS`: `page`
  1.0, `entry` 2.0, `transfer` 10.0, `stream_first` 2.0, `connector` 1.0, `connector_fetch`
  30.0, `call` 2.0, `store` 10.0, `onshape` 5.0), each named once with seconds above zero; a
  type left out keeps its default.
- `PENGUIN_SENTRY_SUMMARY_S`: the seconds between two summaries of the requests, more than 0
  and at most 3,600, fractions allowed (the real-process test sets 0.05); 300 unset.

`PENGUIN_RELEASE_COMMIT`, the commit the deploy command sets on each service, is read as
Sentry's `release` (`sentry.RELEASE_VARIABLE`), not as a setting: absent, the version stands
in. Every other share, ceiling, interval and threshold is a constant of its module
([The sender to Sentry](#the-sender-to-sentry), [The lines written for Sentry](#the-lines-written-for-sentry)),
changed by pull request like the settings file. A start refused for any setting
(`start_refused`) sends nothing to Sentry. Tests: `tests/test_settings.py` (additions: every
form of the DSN with the requirement `1` and off, a loopback DSN refused with it `1`, the
requirement's values, the flush, the slow thresholds, the summary interval with a fraction),
`tests/test_sentry_no_dsn.py`.

Every secret can be replaced, and a planned replacement interrupts nobody who uses
PenguinSlicer within a week of it; the procedures are in
[the architecture](../docs/architecture.md#security) and are written in the repository in
phase 3. The cookie key's two keys are under [Two cookie keys](#two-cookie-keys-and-replacing-one).
The DSN: the deploy command's `sentry-setup --new-key` makes a new client key, `setup` and a
deploy of both services give it to them, and `sentry-revoke-key` then revokes the old one; a
send with a key revoked or disabled is a drop, counted, and changes no answer
([the deploy command's guide](../deploy/README.md)).
The Onshape app's secret: no cookie depends on it, so replacing it signs nobody out.
**Open:** [replacing the Onshape app's secret](README.md#replacing-the-onshape-apps-secret)
(whether sign-ins fail between Onshape issuing the new secret and the front server having it);
the written procedure says what is learned.

### Tests

- A start lacking each needed secret stops with a line naming the setting and not holding
  any value.
- No answer, page or log line of the whole suite carries any secret's value.

## Running hosted

Guide: [How the host runs it](README.md#how-the-host-runs-it),
[A deploy that fails](README.md#a-deploy-that-fails-and-learning-that-the-service-is-down).
Built in phase 3 (`penguin_front.hosting`, `front/Dockerfile`, `penguin_front.deploy_check`,
`penguin_front.log_reading`, `front/scripts/`). Railway's project and Cloudflare's settings
(the service, its variables, the draining time, the health check's path, the domain, the
buckets and their rules, the credentials) are the hosting's, not the front server's; this
section says what the front server needs of them.

**The buckets** are each in the form [Secrets and settings](#secrets-and-settings) says:
hosted, at R2 ([The bucket interface](#the-bucket-interface)) through `hosting.state_bucket`
and `hosting.log_bucket`, which `server.build`, `create_app` and the command
`previous-key-connectors` use. Hosted, the log bucket's age is R2's rule, so the sweep keeps
no log folder (`keep_log_within` false).

**The health route**, `GET /health` (contract:
[the requests at a glance](../contracts/wizard-front-server.md#the-requests-at-a-glance)):
no sign-in, no current group, no wizard's mark, no origin and no host is checked; it reads no
bucket, calls nothing and writes no line, and answers `200` `{"version": <version>}` with the
version header and `Cache-Control: no-store`. Its path is on no path of the contract's table
and outside `/api/`, `/assets/` and `/printer/`. The web server reads no request before the
start has run to its end (`server._begin`: the start line, the relay started, the log's
minute, the collecting, the gathering, the sweep and the once-a-minute line begun), and none
after the stop began, so a `200` says that this front server serves. Railway asks it with
the `Host` `healthcheck.railway.app` on `PORT` until it answers `2xx`, and only then sends the
new container traffic; the deploy check asks it too. Tested in
`tests/test_hosting.py`: its answer, no check refusing it (Railway's `Host`, another site's
`Origin`, the development identity off and hosted), no bucket read, no collision with the
contract's paths, and a request sent while the relay starts answered only once the start
has ended.

**The client's address and the scheme** (`connector_routes.client_of(environ, settings)`,
the one function that reckons them): with `PENGUIN_BEHIND_RAILWAY_EDGE` on, the address is
`X-Real-IP` when it is an IP address, and otherwise the connection's own (a Railway address
behind the edge); off, the connection's own, the header never believed. Why `X-Real-IP` and
never `CF-Connecting-IP`, both SEEN on Sat 2026-12-05
([the trial](../docs/orchestration/phase-3/trials/railway.md), C and D): Railway's edge
writes `X-Real-IP` itself on both paths a request takes, through Cloudflare (the true
client's address, not Cloudflare's) and straight to the edge, and drops a client's own;
but Railway's edge also serves the public name straight, with a valid certificate and
without Cloudflare, and on that path a forged `CF-Connecting-IP` reached the container
unchanged. So `CF-Connecting-IP` is read nowhere, and anything Cloudflare alone enforces can
be walked around. The address counts a pairing code's offers by address, beside the relay's
count over every address. Waitress drops the proxy headers of a client it does not trust
(`X-Forwarded-For` and the rest), not `X-Real-IP`, which is why it is read only behind the
setting, set only where Railway's edge is in front. The scheme is `https`
whenever the front server is hosted (`Settings.hosted`, `PENGUIN_BASE_URL` `https`): every
client reaches it over HTTPS, and the web server is made with `url_scheme` `https`, so the
application sees `https` for its cookie and its redirects whatever the last hop inside
Railway was. Tested in `tests/test_hosting.py`, over real HTTP through waitress too.

**The image** (`front/Dockerfile`), built with the repository's root as its context, as
Railway builds it when given the root and `RAILWAY_DOCKERFILE_PATH=front/Dockerfile`:

- a first stage builds the wizard with its own script (`wizard/build.py`, on Python's
  standard library: Node is not needed to build, only to run the wizard's tests);
- the second, `python:3.12-slim-bookworm`, installs `uv` 0.8.14 from the package index and
  the front server with `uv sync --frozen --no-dev --project front` from `front/uv.lock`, in
  the checkout's own layout (`/app/front`, `front/connector-version/` in it, `/app/delivery/relay`,
  `/app/delivery/connector`, `/app/wizard/dist`), so the lock's path to the relay and the settings' defaults
  (`PENGUIN_WIZARD_DIST`, `PENGUIN_CONNECTOR_DIR`) hold unchanged; nothing of `contracts/` is
  read at run time, so none is held. The build's context is the repository's root under the
  root `.dockerignore` (lane slice's; it excludes `.git`, `.worktrees`, every `.venv` and the
  slice service's tests, tools and trials, and keeps `front/`, `delivery/`, `wizard/` and
  `contracts/` whole), which leaves this image everything it copies. **The printer
  connector's build time in the hosted image is "not known"** (`connector_build_time`
  `null` on the `start` line, and the connector's own `BUILD_TIME` `None`): printer
  delivery's `pack_connector` reads it from git, and the image holds no history. Ruled
  (Sat 2026-12-05): left so. The connector's code id (a hash of the code served) already
  says which code runs, and the front server's version (its build moment and commit) says
  which release served it; Railway gives a build its commit's SHA but not the time of the
  connector's last change, so a build argument could give only the build's moment, which is
  not the connector's build time and would make a connector whose code did not change look
  new at every deploy. To record it, printer delivery's packing would take the commit's
  time from a build argument filled from a fetch of the history at build time: not built;
- the version: `ARG PENGUIN_RELEASE_COMMIT`, the full commit the deploy command sets as a
  variable of the service at Railway (Railway passes a service variable to a build that
  declares it as an argument: *believed*, docs.railway.com/builds/dockerfiles), read first;
  then `ARG RAILWAY_GIT_COMMIT_SHA` (Railway's, for a deploy from GitHub,
  docs.railway.com/variables/reference, "Git variables"); then `0000000`. The commit is
  written at build as `<build moment in UTC>-<its first seven characters>` to
  `/app/release-version`, with `0000000` as the stated stand-in when the build was given
  none, or one shorter than seven characters or not of hexadecimal digits. Both arguments
  are declared after every other step, so a new commit rebuilds only this one. Tested in
  `tests/test_image.py`: the step itself, run by `sh` with the arguments as its
  environment, for each order and each refused form;
- it runs as the unprivileged user `penguin` (uid 10001); its `CMD`, in exec form, is
  `/bin/sh -c 'export PENGUIN_VERSION=...; exec python -m penguin_front serve --host ::
  --port "${PORT:-8600}"'`: the shell only reads `PORT` (8080 on Railway, seen) and the
  version and is replaced by the front server, which receives Railway's `SIGTERM` itself, as
  process 1, or process 2 under Railway's own wrapper once
  `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` is set (seen); nothing depends on being process 1.
  Railway runs the process as root unless the image says otherwise (seen), so the image
  says otherwise. **Listening on `::`** (`server.listening_on`): Railway's edge reaches the
  container over IPv4 and its health check over IPv6 (an IPv4-mapped peer to the
  container's private IPv6 address, seen); waitress makes the IPv6 socket of `host="::"`
  IPv6-only, so for `::` (or `[::]`) the front server makes one socket of both families
  itself (`IPV6_V6ONLY` 0) and gives it to waitress. The command sets no development
  identity.
- **Scripts name themselves:** Cloudflare refused every request of a script sending Python's
  default user agent (`403`, error 1010, Browser Integrity Check) and passed the same under
  a name of its own (seen). The R2 form sends `penguinslicer-front/1` (`r2.USER_AGENT`, also
  the log reader's), the deploy check `penguinslicer-check-deploy/1`, the
  measurements `penguinslicer-measure/1`.

No `.dockerignore` is needed for it: it copies named folders only. `make -C front image`
builds it (`IMAGE`, default `penguin-front:local`); `make -C front image-check`
(`scripts/image_check.py`) starts it with `--network host` and made-up settings against the
fake of R2 and the stand-in slice service, each on a port of this machine, and checks: the
health route with the image's own version, the wizard's page and one of its files (signed in
by the development identity, on this machine only), the health route over IPv6 as Railway's
health check asks it, the user it runs as, process 1, a stop by
`SIGTERM` with status 0, and the start and stop lines in the log bucket at R2.
`make -C front image-check-local` runs the Dockerfile's `CMD` itself, its paths taken to the
checkout's, for a machine where docker cannot run, and checks all but the user.

**The report of the joints**, `GET /health/joints` (built, phase 3, `penguin_front.joints`;
contract: [`GET /health/joints`](../contracts/wizard-front-server.md#get-healthjoints)):
beside the health route, with no sign-in and no check of host, origin or mark, so that the
deploy check reads no bucket and holds no credential (the orchestrator's ruling of
Sat 2026-12-05). It reads only what the process holds in memory, calls nothing and writes no
line, and always answers `200` (`no-store`) with the evidence, never a verdict, so a broken
joint never turns it, or `/health`, into a failure. Versions, moments (RFC 3339 UTC to the
millisecond, by the front server's own clock, `now` among them) and true or false only:
`version`, `now`, `started_at` (`ctx["started_at"]`, the application's making);
`background_work` (`newest.working`); for `state_bucket` and `log_bucket`, `last_write_ok`,
`last_write_at` and `last_answered_write_at`, noted by each bucket's `put`
(`buckets.noting_writes`, both forms: a write refused `BucketUnavailable` is not answered, a
condition that did not hold is); `slice_service` `version` and `heard_at`, the version on the
newest line of the slice service's log read and when (`Gatherer.slice_heard`, set in
`gather_once`), and `slice_log_gathered_at` (`Gatherer.last_gathered`, a round that read the
log); `log_file_written_at`, the log bucket's last answered write (nothing else of the front
server writes that bucket); and from the Sentry work (built Wed 2026-12-16) `failing`, the
failure check's list (`FailureCheck.failing`, judged from memory at the moment of asking):
one `{"work", "reason", "since"}` for each background work late or failing now, `work` one of
`sweep`, `log_file`, `slice_log` and `relay`, `reason` `late` or `failing`; empty when all is
well, before the check's first run and on a front server stood down
([The lines written for Sentry](#the-lines-written-for-sentry)). The report still answers
`200` with `failing` not empty: it is evidence, and something outside may read it later (no
uptime monitor reads it now). Tested in `tests/test_joints.py`: a fresh process's report, no
check refusing it hosted, a state bucket's write answered then refused, a log file written,
the slice service's version from its newest line read and kept through a round with nothing
new, an unreachable slice service moving no moment, nothing read but memory and no user's
name, and (additions) `failing` held with the report still `200`.

**The deploy check** (`python -m penguin_front check-deploy`,
`make -C front test-hosted URL= EXPECT= EXPECT_SLICE=`), the hosting design's term,
run after each deploy: its steps are those of
[A deploy that fails](README.md#a-deploy-that-fails-and-learning-that-the-service-is-down).
It is given both services' commits, `--expect` for the front service and `--expect-slice`
for the slice service, each a commit (seven to forty hexadecimal digits) or a whole version,
both required, since a release that changes one service leaves the other on the commit it
ran. `health` (`200` with the version expected, and that version in the header), `page`
(`GET /app` `302` to `/signin`), `landing` (`GET /` `200` with its link to the app), `file` (`GET /assets/panel.js` `401` `front.not_signed_in`,
and `GET /connector.py` `200` naming the address checked), `onshape` (from phase 4:
`GET /?in=onshape` `200`, the Connect page with its button, the version and a policy whose
`frame-ancestors` names Onshape; `GET /open/connect.js` and `/open/window-end.js` `200`;
a hosted front server whose built folder `open/` lacks either does not start,
`pages.OPEN_NEEDED`), `mark` (`POST /api/parts`
without the mark, with another site's `Origin`, `403` `front.not_from_wizard`),
`signed-out` (`GET /api/me` `401` `front.not_signed_in`), `docs` (from the user
documentation: `GET /docs` with no sign-in `200` under the page policy `docs.CSP` with the
version expected, then the first `href` or `src` under `/docs/assets/` the contents page names,
its stylesheet as rendered, `200` with the year-long `docs.ASSET_CACHE`; it fails on another
status, another policy, a page of another version, no asset named, or an asset without that
cache, and prints when well `ok    docs: GET /docs answered 200 under the page policy;
GET /docs/assets/docs.<hash>.css answered 200 with a year's cache`; the check makes 12 requests
where it made 10, besides the joints' askings), `connector` (only with `--connector-version`, which
the deploy command gives: the code id `/connector/current` must name, each file then downloaded and
held to its size and SHA-256 there; or `none`, a `404` from this release) and `joints`: the report of the
joints asked every `--round-s` 10 s for at most `--wait-s` 150 s until
`deploy_check.joints_broken` finds nothing broken, every moment compared being the report's
own, so no two clocks are compared:

- the report of the version expected, from the front server doing the background work;
- a write the state bucket answered at or after `started_at`, and neither bucket's last
  write refused (the front server reaches R2);
- a file of the log written at or after `started_at`, or none yet within `LOG_DUE_S` (150 s)
  of it (the first is written about a minute after the start);
- the slice service's log read within `GATHERED_RECENT_S` (60 s; every 5 s when well), else
  "the front server does not reach the slice service"; and its version of the commit
  expected heard within `SLICE_RECENT_S` (300 s; its version is on a line once a minute);
- no background work in `failing`, each one listed named as broken, `background work <reason>:
  the <work>, since <since>`; a report with no `failing`, from a front server of before,
  passes (`deploy_check._failing`).

A healthy fresh start passes within a round or two; a front server that cannot reach R2 or
the slice service fails at the end of the wait, the step's line naming each joint still
broken. It holds no credential and reads no setting. One line a step, `ok` or `FAIL` with
what was seen, then a sentence; status 0 healthy, 1 not, 2 an argument refused. The `mark`
step holds the defences against requests from other sites
([Requests from other sites](#requests-from-other-sites)), which are on only when the front
server is hosted (`PENGUIN_BASE_URL` `https`), as it is wherever this check is run, and which
come before the sign-in check, so an unsigned request without the mark is `403`. Tested in
`tests/test_deploy_check.py`: whole, every step `ok`, against a local front server whose
`PENGUIN_BASE_URL` is `https` (its defences on), with the stand-in slice service (its start
line of a version of another commit) and the stand-in relay, the report asked again on the
gathering's round; and each failure against answers a test chooses: each joint broken in
turn, each bound on its edge passing, a report that is not one or holds no moment, the
report asked again until it holds and failing after the bounded wait; each of the two
commits refused when of the wrong form, and both required; an empty `failing` passing and a
non-empty one named (additions).

**Trying the owner's credential** (`python -m penguin_front check-credentials`,
`penguin_front.credentials_check`, run by the setup command before it gives Railway
anything; the documents review's S1): the front server's R2 credential
(`PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`, with `PENGUIN_R2_ENDPOINT`,
`PENGUIN_STATE_BUCKET` and `PENGUIN_LOG_BUCKET`) writes one small file under the prefix
reserved for it, `credential-check/` (`credentials_check.PREFIX`), in each bucket and
deletes it; one line a bucket, `ok` or `FAILED` with R2's answer, never a secret; status 0,
1 when one failed, 2 when a setting is missing. Nothing else of the front server reads that
prefix (the log's readers and its trim take only names of the log's form; the sweep only
`sliced/`). Tested in `tests/test_credentials_check.py` against the fake of R2 with each
credential limited as the owner makes it (`FakeR2(scopes=...)`).

**The front container's checks** are the image's (`make -C front image-check`, with docker)
and, at Railway, the deploy check from outside, whose report of the joints shows what only
the running container can; no script runs inside the front container (ruled, phase 3's
review fixes: the slice container's `check-container.sh` checks its users, capabilities and
a real slice, which the front container has no counterpart of).

**The measurements only the hosted service can make** (`scripts/measure_hosted.py`,
`make -C front measure-hosted ARGS="..."`, run by hand against the hosted address with a
signed-in browser's cookie in `PENGUIN_MEASURE_COOKIE`): `upload` (7,864,284 bytes, the
largest binary STL under the limit, through both hosts to the slice service), `download` (a
sliced file whole, its bytes, time and rate beside its details' size), `stream` (each
event and comment line of a slice job's progress stream with the gap since the last:
unheld, the comment lines come every 15 s) and `memory` (progress streams and idle
connectors' held syncs held open for some minutes, given in files, with the front server's
`load` lines read from the log bucket before and while; with fewer than forty streams and
fifty syncs the cost of each is multiplied out, and says so). Not run.

**What the previous front server wrote** is read by the new one: see
[The version](#the-version-and-old-and-new-versions-together), Tests.

## Running phase 2 on one machine

Guide: [What is built in which phase](README.md#what-is-built-in-which-phase). Built in
phase 2.

The three components run on one machine as three processes of one person, started in this
order, each from the repository's root:

```
make -C slice install                      # once: the slice service's environment and Orca
make -C wizard install                     # once: the wizard's tools
make -C front install                      # once: the front server's environment

uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice
make -C wizard build                       # wizard/dist/
PENGUIN_DEV_IDENTITY=1 uv run --project front python -m penguin_front serve
```

then a browser opens `http://127.0.0.1:8600/`. The slice service listens on
`127.0.0.1:8640`, its default as built. The front server listens on `127.0.0.1:8600` by
default (`python -m penguin_front serve --host` and `--port`, as the slice service's take,
built; it serves with waitress, `PENGUIN_FRONT_THREADS` threads, and stops on Ctrl-C or
`SIGTERM`, writing its `stop` line and what its log has gathered); it may start before the slice service, since it asks for the slice jobs
until the slice service answers ([Starting](#starting-and-what-a-restart-does)), and answers
`front.slice_unreachable` meanwhile. `make -C wizard build` is run again after each change to
the wizard; the front server reads the built folder at start, so it is restarted to serve
the new files, and an open page then reloads itself for the new version.

| Setting | Default on one machine | Hosted (phase 3) |
|---|---|---|
| `PENGUIN_DEV_IDENTITY` | unset: off; `1` turns the development identity on | never set; the front server refuses to start with it |
| `PENGUIN_SLICE_URL` | `http://127.0.0.1:8640` | the slice container's private address |
| `PENGUIN_STATE_DIR` | `/var/tmp/penguin-front/state` | unset: the state bucket at R2 |
| `PENGUIN_LOG_DIR` | `/var/tmp/penguin-front/log` | unset: the log bucket at R2 |
| `PENGUIN_LOG_IN_FULL` ([The record of a group](#the-record-of-a-group)) | unset: every line whole | the id of FRC Team 6238's Onshape group; unset or empty: every line reduced |
| `PENGUIN_WIZARD_DIST` | `wizard/dist/` of the checkout | the built folder in the image |
| `PENGUIN_VERSION` | unset: the start moment in UTC, then `-0000000` | set by the release build |
| `PENGUIN_BASE_URL` | `http://127.0.0.1:8600` | `https://penguinslicer.popcornpenguins.com` |
| `PENGUIN_COOKIE_KEY` | unset with the development identity on: a key made at start and kept in memory | required |
| `PENGUIN_COOKIE_KEY_PREVIOUS` (phase 3) | unset | set during a replacement only, one week |
| `PENGUIN_ONSHAPE_CLIENT_ID`, `PENGUIN_ONSHAPE_CLIENT_SECRET` (phase 3) | not read with the development identity on | required: the PenguinSlicer Onshape app's |
| `PENGUIN_ONSHAPE_AUTHORIZE_URL`, `PENGUIN_ONSHAPE_TOKEN_URL`, `PENGUIN_ONSHAPE_API_URL` (phase 3) | unset: Onshape's own | unset |
| `PENGUIN_ONSHAPE_RECORD` (phase 3) | unset; given by the calibration command | unset |
| `PENGUIN_GROUPS_REREAD` | as [Groups](#groups-and-the-current-group) says | the same |
| `PENGUIN_FRONT_THREADS` | 100 | 100 |
| `PENGUIN_FRONT_STOP_S` | unset: no bound of its own | 30, with Railway's draining time 45 |
| `PENGUIN_RELAY_SECRET_KEY` (phase 5) | unset with the development identity on: a key made at start and kept in memory | required, 64 hexadecimal digits |
| `PENGUIN_RELAY_SECRET_KEY_PREVIOUS` (phase 5) | unset | set during a replacement only, 64 hexadecimal digits |
| `PENGUIN_CONNECTOR_DIR` (phase 5) | `delivery/connector/` of the checkout, an absolute path when set | the image's `delivery/connector/` |
| `PENGUIN_CONNECTOR_VERSION_DIR` | `front/connector-version/` of the checkout, an absolute path when set | the image's `front/connector-version/`, filled by the deploy command |
| `PENGUIN_LOG_GATHER_S` | unset: 5 s | unset |
| `PENGUIN_RELAY_HELD_WAIT_S`, `PENGUIN_RELAY_STALE_AFTER_S` (phase 5) | unset: the relay's 55 s and 40 s | unset |
| `PENGUIN_PRINTER_POLL_S` (phase 5) | unset: the page's 10 s | unset |
| `PENGUIN_RETRY_FIRST_WAIT_S` | unset: the page's 1 s | unset |
| `PENGUIN_LOOP_GUARD_TIMES` (a whole number, 1 to 1,000; written into the page as `penguinslicer-loop-guard-times`, which multiplies the page's loop guard's ceilings; only a joined run gives it) | unset: the page's own ceilings | unset |
| `PENGUIN_RELAY_RATE_LIMITS` (phase 5) | unset: the relay's own counts | unset |
| `PENGUIN_R2_ENDPOINT`, `PENGUIN_R2_ACCESS_KEY_ID`, `PENGUIN_R2_SECRET_ACCESS_KEY`, `PENGUIN_STATE_BUCKET`, `PENGUIN_LOG_BUCKET` (phase 3) | unset: both buckets are folders | required: the account's endpoint, the credential that reads and writes both buckets, and the two buckets' names |
| `PENGUIN_BEHIND_RAILWAY_EDGE` (phase 3) | unset: the client's address is the connection's | `1` |
| `PORT` (phase 3, read by the image's start command, not by the front server) | unset: `--port`, 8600 | given by Railway |

**The relay's key on one machine** (phase 5, built). With the development identity on and
`PENGUIN_RELAY_SECRET_KEY` unset, the front server makes a random key of 32 bytes when it
makes the relay, keeps it in memory only and writes `relay_key_made` after the `start` line.
A restart then makes every connector's token fail, so each connector on the machine must be paired
again, which on one machine is accepted; a key given in the setting keeps the pairings across
restarts.

**The cookie key on one machine.** With the development identity on and `PENGUIN_COOKIE_KEY`
unset, the front server makes a random key at start, keeps it in memory only and writes one
log line saying so (built: `cookie_key_made`, just after the `start` line). A restart then makes every cookie unreadable; the page's next request
is answered `front.not_signed_in`, it makes the trip, and `/signin` signs the development
identity in again at once, so nothing is lost. A test of the restart table sets the key. With
the development identity off, a missing key stops the start (the Onshape app's values and
the R2 credential, missing, give the reduced form instead: [Secrets and settings](#secrets-and-settings)).

**The development identity's values,** fixed, so that a configuration can be written by hand
for its group and a joined test can name them:

| Value | |
|---|---|
| The user's Onshape id, and so the user key | `dev-user` |
| The user's name | `Development User` |
| The group's id | `dev-group` |
| The group's name | `Development Group` |

A configuration for it is written by hand at `config/dev-group.json` under
`PENGUIN_STATE_DIR` ([the configuration's example](../contracts/examples/configuration-hand-written.json));
without one the built-in default is served.

**The joined suite.** One suite outside the three fast suites runs the components together,
as printer delivery's `test-together` does for its two halves. It is its own `uv` project at
the repository's root, `together/` ([its README](../together/README.md)), run with
`make -C together test` (`install` once). It starts the real
slice service with the slice service's stand-in Orca (`PENGUIN_SLICE_ORCA` naming a small
executable wrapper the suite writes, which runs `slice/tests/fake_orca.py` with Python, as
`install_fake_orca` in `slice/tests/helpers.py` does; the file is not executable by itself)
and the real front server with the development identity, each on
a port the system chooses and each with fresh folders, for each test. It waits on events,
never on a duration, behind a backstop that fails the test (`joined/waits.py`, 60 s an
event); it reaches the components only through their start commands, their HTTP interfaces
and the folders it gave them, never by importing their code. As built:

- **The start commands** are run from each component's own environment
  (`slice/.venv/bin/python -m penguin_slice serve --work … --port 0`,
  `front/.venv/bin/python -m penguin_front serve --port 0`), not through `uv run`, so that a
  signal the suite sends reaches the server and is not passed on a second time by a wrapper.
  Each is found listening by its start line (`slice_service_started`, `start`) and its
  `port`. A restart of the slice service starts a new process on the same port, since the
  front server was given one address.
- **The stand-in Orca's mode** is read by the wrapper from a file at each slice, so a test
  sets how the next slice goes (`ok`, `empty_layers`, `gate` to hold Orca until the test lets
  it go) without a restart.
- **The front server** is given `PENGUIN_COOKIE_KEY`, so a restart signs nobody out (the one
  test of a restart with a new key sets another before it), and a folder of page files: for
  the HTTP tests a one-line `index.html` with the version's placeholder, for the browser tests
  the wizard's build.
- **The page** (`joined/page.py`) makes the wizard's requests over HTTP: the trip that signs
  in, `X-PenguinSlicer-Group`, `X-PenguinSlicer-Page`, `X-PenguinSlicer-Wizard` on each
  changing request, and the progress stream read as server-sent events on a thread of its
  own.
- **The tests** (`together/tests/`) are a smoke run of twelve, each for what only real
  processes show, listed in [its README](../together/README.md#what-the-run-holds); every
  other behaviour is held by a fast suite. Over HTTP: the walk from upload to download on
  real parts; a slice service killed mid-slice, one stopped as a deploy stops it, and a slice
  collected at start after it ended while the front server was down; and a stopping slice
  service exiting once its last lines are gathered. No test waits on real time: the
  intervals a test would wait through are settings the run sets near zero, among them this
  server's `PENGUIN_LOG_GATHER_S`, `PENGUIN_RELAY_HELD_WAIT_S`, `PENGUIN_PRINTER_POLL_S` and
  `PENGUIN_RETRY_FIRST_WAIT_S`, with the relay's counts a minute raised to match
  (`PENGUIN_RELAY_RATE_LIMITS`) ([its README](../together/README.md#no-real-waits)). No test
  passes or fails by how long it took: a test over the run's target of 10 s is named at the end
  of the run as a finding to confirm on a quiet machine. A stop sent the moment the start line is written is held by this
  server's fast suite (`tests/test_server.py`,
  `test_a_stop_sent_as_the_start_line_is_written_ends_the_serving_with_the_stop_line`), with the
  real signal and no second process.
- **One walk with the real Orca**, `make -C together test-orca`, outside `make -C together
  test`: the same walk for one small real plate with the pinned Orca, under the real-Orca
  lock (`flock /var/tmp/penguin-locks/real-orca.lock`), the downloaded sliced file checked
  as [the sliced file's contract](../contracts/sliced-file.md) describes a real one; and the
  browser walk below with the real Orca, in the same target.

- **The browser half** (`together/tests/test_browser_*.py`, `joined/browser.py`) builds the
  wizard first (`make -C together test` runs `make -C wizard build`) and drives it in Chromium
  through Playwright for Python, headless, with no graphics card, over the same two servers:
  the fixture `slice_service`, and `wizard_front`, a front server whose page files are
  `wizard/dist/`. The page runs on its own real clock, since the two servers take no fake
  clock; every wait is for the page to reach a state, asked on each animation frame, behind
  the same backstop. Covered: the phase's "Done when" on real parts, from adding them to the
  download, the bytes downloaded being those the stand-in Orca wrote (the wrapper keeps a copy
  of each sliced file), the layer preview drawing the sliced file and the layer bar changing
  it, on the servers the run shares; and an open page following a slice that signs in again by
  the trip when the front server restarts with a new cookie key. The address-space limit is given
  to each server (`JOINED_SERVER_AS_BYTES`), not to pytest, since Chromium cannot start
  under it.
- **The real-Orca walk in the browser** (`tests_orca/test_real_orca_browser.py`, in
  `make -C together test-orca`): a plate configuration the page made, with a setting changed
  in advanced settings, sliced by the pinned Orca, the layer preview drawing the real sliced file,
  and the download carrying the changed setting.

What the joining found is in the records of the two seams,
[the front server and the slice service](../docs/orchestration/phase-2/seam-front-slice.md) and
[the wizard and the front server](../docs/orchestration/phase-2/seam-wizard-front.md).

### The printer on one machine (phase 5, against the simulated printer)

Built with item 10 of [Phase 5](#phase-5-the-printer). The front server's command runs
printer delivery's real relay (`penguin_delivery_relay`, a path dependency of the front
server's project), so the three components above serve the printer's requests as they
are. Beside them, printer delivery's two processes, each from the repository's root after
`make -C delivery install` once: the simulated printer, an H2S played on 127.0.0.1, and the
printer connector, run from the checkout,
paired with the code it shows, and the simulated printer added to it from the page. Give the front server a relay key, so that a restart keeps the connector's
token (without one, a restart makes every connector pair again):

```
make -C delivery install                   # once: printer delivery's environment

uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice
make -C wizard build
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) uv run --project front python -m penguin_front serve
uv run --directory delivery python -m simulator --scenario nozzle_new_form
uv run --directory delivery python -m penguin_delivery_connector pair --backend http://127.0.0.1:8600 --home /var/tmp/penguin-connector
uv run --directory delivery python -m penguin_delivery_connector run --home /var/tmp/penguin-connector
```

The scenario `nozzle_new_form` is a whole print whose printer reports its 0.6 mm High Flow
nozzle as the H2S does; under `whole_print`, which reports no nozzle, the page reads "Nozzle
not known" and keeps Send off. `pair` asks nothing: it shows a pairing code such as
`9JCT-55VC`, and `run` offers it to the relay every six seconds. In the wizard open the
configuration area with the gear, then Printers, then Add a printer connector, and type the
code and a name (or `POST /api/printer/connectors` with the development identity's cookie, as
below); the connector's next offer collects its token, within six seconds, and its screen says
`The printer connector is paired with PenguinSlicer.`. Then Add a printer on that printer
connector, with a name and the serial number, access code and IP address the simulated
printer prints when it starts: `0930SIM00000001`, `12345678` and `127.0.0.1:18883,18990`, the
IP address with its two ports, a form the printer connector takes only from a PenguinSlicer
that is not hosted (a second simulated printer takes `--serial`, other ports and a serial of
its own). The printer connector checks them at the printer, and `GET /api/printers` then
lists the printer `free`. Its settings are in the folder `--home` names,
its log file in `logs/connector.log` there. A change under `delivery/connector/` reaches it at its
next start. A plate
sliced in the wizard is sent from its Send step, and the simulated printer prints each file it
receives (`--keep-files DIR` also writes each into `DIR`), one status document every three
seconds (`--step-seconds`). Ctrl-C stops each program; the connector started again with the same
`--home` needs no pairing again. Without a browser, the development identity's requests are
made with `curl`:

```
curl -s -c /tmp/jar -o /dev/null http://127.0.0.1:8600/signin
curl -s -b /tmp/jar -H 'X-PenguinSlicer-Group: dev-group' http://127.0.0.1:8600/api/printers
curl -s -b /tmp/jar -H 'X-PenguinSlicer-Group: dev-group' -H 'X-PenguinSlicer-Wizard: 1' -H 'Content-Type: application/json' -d '{"code": "9JCT-55VC", "name": "Bench"}' http://127.0.0.1:8600/api/printer/connectors
curl -s -b /tmp/jar -H 'X-PenguinSlicer-Group: dev-group' -H 'X-PenguinSlicer-Wizard: 1' -H 'Content-Type: application/json' -d '{"connector": "<the id the pairing answered>", "name": "Bench H2S", "values": {"serial": "0930SIM00000001", "address": "127.0.0.1:18883,18990", "access_code": "12345678"}, "addition": "c0123456789abcdef"}' http://127.0.0.1:8600/api/printer/printers
```

An addition's `addition` is the page's own id, `c` and sixteen lowercase hexadecimal digits,
made at each press and sent again unchanged with each repeat.

**With a host, a port and folders of one's own** (run with the real Orca by batch
printer-join-2-wizard-browser on Sun 2026-11-29, with the pairing of one printer; the
commands of `pair` and the scenario as written here are not run by hand): the front server takes `--host` and `--port`,
and its own address in `PENGUIN_BASE_URL`; the slice service `--port`, which the front server is
told in `PENGUIN_SLICE_URL`; the connector's `pair` the front server's address in `--backend`;
the simulated printer its two ports, which are typed in Add a printer as
the IP address's ports (`127.0.0.1:$MQTT,$FTPS`). A second copy on a
machine where one already runs needs folders of its own, since the defaults
(`/var/tmp/penguin-slice`, `/var/tmp/penguin-front/state` and `/log`) are the first copy's. From
the repository's root, with `HOST`, `PORT` and the others set first (for example `HOST=0.0.0.0
PORT=6238 BASE=http://localhost:6238 SLICE_PORT=8640 MQTT=18883 FTPS=18990
HERE=/var/tmp/penguin-copy`):

```
uv run --project slice python -m penguin_slice serve --work $HERE/slice --port $SLICE_PORT
make -C wizard build
PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) PENGUIN_SLICE_URL=http://127.0.0.1:$SLICE_PORT PENGUIN_BASE_URL=$BASE PENGUIN_STATE_DIR=$HERE/state PENGUIN_LOG_DIR=$HERE/log uv run --project front python -m penguin_front serve --host $HOST --port $PORT
uv run --directory delivery python -m simulator --scenario nozzle_new_form --mqtt-port $MQTT --ftps-port $FTPS
uv run --directory delivery python -m penguin_delivery_connector pair --backend $BASE --home $HERE/connector
uv run --directory delivery python -m penguin_delivery_connector run --home $HERE/connector
```

The connector talks to `$BASE`, which must reach the front server from where the
connector runs. A browser opens `$BASE`. `HOST=0.0.0.0` is for a
machine, such as a container whose ports only its owner's computer reaches, where nobody else
can reach the port: with the development identity on, anyone who reaches it can pair the
printer and start a print, and the front server says so in its `dev_identity_reachable` line
([The development identity](#the-development-identity)). On a network other people share,
keep the default `HOST=127.0.0.1`. The simulated printer takes
an upload as fast as it comes; `--upload-bytes-per-second 40000` makes the share sent visible on
the icon and the print card. `pair` is refused while `run` runs from the same folder ("The
printer connector is running in another window. Stop it there first, then run … again.").

**The joined suite's printer tests** (`together/tests/test_printer.py`, `joined/printer.py`):
the four processes, each from its own command with a port the system chooses (the simulated
printer `--mqtt-port 0 --ftps-port 0`, found by the line naming its ports, its address typed
as `127.0.0.1:<mqtt>,<ftps>`; the connector's `pair` asking nothing, its `run` stopped by
`SIGINT`), the front server given a relay key as it is given its cookie key
(`PENGUIN_RELAY_SECRET_KEY`). The page of HTTP (`joined/page.py`) pairs the printer connector
with `POST /api/printer/connectors`, adds the simulated printer with
`POST /api/printer/printers` and sends naming the printer. Covered, once: the
connector's story of a print in the log folder, read from its lines alone, with the printer's
messages and no secret in any line, nor the printer's whole serial number (the simulated
printer's self-signed certificate's issuer, which is its serial number, reduced to its last
four characters on the connector's `printer_certificate` line). Every refusal, cancel, restart and telemetry event of the
relay and the connector is held by printer delivery's suite on its fake clock, and the front
server's side of each by this server's fast suite against the real relay
(`tests/test_real_relay.py`, `tests/test_printer_restarts.py`), among them a user of another
group who cannot take a paired connector by its id. The
joined test of a connector of the previous version against the real front server
(the connector of version 1.0.0 at 69616ec) was retired
with the connector's rename, since the names on the wire changed with no old form kept and
no version had been released. Old and new together are tested again with abilities
([the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
"Old and new together"): a connector that lists no abilities stands for an older one, in
printer delivery's suite (`delivery/tests/test_abilities_together.py` and its deploys and
keys tests), the printer connector as released against the relay of several printers is
`delivery/tests/test_previous_connector.py`, and the header's passage through the front
server is held by `tests/test_connector_routes.py`. What the
joining found is in [the seam of the front server and the relay](../docs/orchestration/printer/seam-front-relay.md).
The connector offers its pairing code every 50 ms in the suite (`run --pairing-offer-seconds`,
`joined.printer.OFFER_S`; 6 s by default), and its other rhythms are shortened likewise
([the suite's README](../together/README.md#no-real-waits)). The connector's screen holds only
what a person needs, so a joined test waits on the screen (`Connector.wait_for`) only for a
line the screen has, such as the pairing's.

**The printer connector's file, joined** (`together/tests/test_connector_file.py`,
`joined/printer.py`'s `FetchedConnector`): one test. The joined suite's ordinary front server,
on a port the system picks and told no address, hands out `connector.py` with no sign-in,
naming the address it was downloaded at; the file is run with this
machine's `uv`, which fetches the connector's code from that front server and takes the
connector's pinned dependencies from the folder of wheels `make -C together install` wrote
(`UV_NO_INDEX`, `UV_FIND_LINKS`), never from the package index; `pair` asks nothing and shows a
code, and `run` pairs through `POST /api/printer/connectors` and reports `connector_started`
with `fetched` true; no printer is added. It shows what no
fast test can: that the wheel packed from the checkout holds everything the connector needs
to run, and that the real `uv` takes the real front server's file and wheel route. The
refusals, the packing and the headers are held by `tests/test_connector_files.py`, and the
file's own behaviour with `uv` (changed code, the copy on the computer) by printer delivery's
`make -C delivery test-uv`
([The printer connector's file and its code](#the-printer-connectors-file-and-its-code)).

**The printer in the browser** (`together/tests/test_browser_printer.py`,
`joined/wizard_printer.py`): the real wizard in Chromium over the same five processes, the
fixtures `wizard_front` and `wizard_connector`, the simulated printer playing the scenario
`nozzle_new_form` (a whole print reporting its 0.6 mm High Flow nozzle as the H2S does: a
printer whose nozzle is not known keeps Send off). Covered: the walk from a page with no printer
through pairing and adding in the Printers section, a plate sliced and sent from the Send step,
the print card and the icon following the delivery job through every stage (the share sent on
both, the simulated printer reading the upload at a pace, `--upload-bytes-per-second`, of a
sliced file padded to 8 MB) to the last-print note; the front server restarted during a print,
the stream back and the print on to its end; and a second simulated printer
(`SimulatedPrinter(serial=)`, the simulated printer's `--serial`) added to the same printer
connector from the page and sent to while the first prints, which shows that the real page,
front server, relay and connector agree on which printer a send goes to, and that the serial
number typed in Chromium reaches the connector's settings file and no state bucket record or
front server line, with no access code in the log folder or on the connector's screen. The
page asks the printer's status every 50 ms in the
suite (`PENGUIN_PRINTER_POLL_S`) and opens a closed stream again 50 ms after it closed
(`PENGUIN_RETRY_FIRST_WAIT_S`). Every other case of the printer's page is held by the
wizard's own suites against its fake front server.
With the real Orca, `tests_orca/test_real_orca_printer.py` in `make -C together test-orca`,
which still pairs through the printer details (`pair_in_the_details`, a helper the joined
suite does not have), so it fails at collection until it pairs through the Printers section.
What
the joining found is in [the seam of the wizard and the front server for the printer](../docs/orchestration/printer/seam-wizard-front-printer.md).

### Tests

- With no setting given, the front server listens on `127.0.0.1:8600`, calls the slice
  service at `http://127.0.0.1:8640`, and uses the two folders of the table (built:
  `tests/test_settings.py`, `tests/test_server.py`).
- With the development identity on and no cookie key, a key is made, the line is written,
  and after a restart the development identity is signed in again by the trip; with it off
  and no key, the start stops.
- `/api/me` with the development identity answers the four values of the table.

## Limits

Guide: [The limits that matter](README.md#the-limits-that-matter). A figure that is a length
of time is checked by a test with a fake clock.

| Limit | Figure | Protects | From | Name (*proposed*) |
|---|---|---|---|---|
| Threads serving requests | 100 | The front server's memory; a known ceiling | The design's choice | `PENGUIN_FRONT_THREADS` |
| Idle connectors served (phase 5) | About fifty | Room for users' requests | The guide's proposal | |
| Pages following a slice job or a print at once | Forty | A user's request finding a thread | The guide's proposal | |
| Progress streams one user may hold | Four | One user not taking every thread | The guide's proposal | `MAX_STREAMS_PER_USER` |
| One part | 7,864,320 bytes (7.5 MB of 1,048,576 bytes; the largest binary STL of 157,284 triangles is 36 bytes under it) | The slice service's checks and memory | The plate configuration's contract | `MAX_PART_BYTES` |
| One plate configuration | 1,048,576 bytes (1 MB) | What one submission makes the slice service read | The plate configuration's contract (*proposed* there) | `MAX_PLATE_CONFIGURATION_BYTES` |
| A sliced file | 52,428,800 bytes (50 MB); 0.08 to 14.1 MB so far | Every fetch inside the 100 MB Cloudflare allows one request | The design's choice | `MAX_SLICED_FILE_BYTES` |
| A stream with nothing to report | A comment at least every 15 s | The stream staying open, and the page's 45 s | Cloudflare's 125 s and Railway's five minutes | `PROGRESS_KEEPALIVE_S` |
| Any one request | Closed by Railway after 15 minutes | Nothing of ours | Railway | |
| How long a sign-in lasts | Thirty days from its last use | Onshape's allowance | The design's choice | `COOKIE_LIFETIME_S` |
| The cookie's size | Under 3,800 bytes: the groups kept in Onshape's order while it stays under, the first always, the rest dropped with a line | Being able to sign in, under the browsers' 4 kB | Browsers; the owner's ruling, item 24 | `COOKIE_SIZE_LINE_BYTES` |
| A sign-in | 2 calls to Onshape | The allowance of 2,500 a year | Onshape's interface | |
| The previous cookie key kept | One week | Users away briefly | The design's choice | `PREVIOUS_COOKIE_KEY_KEPT` |
| A sliced file kept | Two hours after its slice ended, or after its last print ended if later | Sending again after a print | The design's choice | `SLICED_FILE_KEPT_S` |
| An `expired` record kept | A day after its file was deleted | Asking about it answering "expired" | The builder's | `EXPIRED_RECORD_KEPT_S` |
| A `submitted` record kept | Four hours after its submission | Its slice job being known | The builder's | `SUBMITTED_RECORD_KEPT_S` |
| A `failed` record kept | A day and two hours after its slice ended | Asking about it answering the failure | The builder's | `FAILED_RECORD_KEPT_S` |
| R2's backstop on sliced files | Three days from last stored | A file the front server failed to delete | The design's choice | An R2 lifecycle rule |
| Log files in the log bucket | Ninety days | A problem reported weeks later | The design's choice | An R2 lifecycle rule; on one machine the sweep, `LOG_KEEP_DAYS` |
| The log folder on one machine | 5,368,709,120 bytes of the log's own files, the oldest removed first at each sweep, never the newest | A disk not filled by a connector's printer messages (1 GB a day at most) | *Proposed*, the builder's | `LOG_KEEP_BYTES` |
| One connector's printer messages kept in a UTC day | 1,073,741,824 bytes; it counts printer messages only, in the relay's memory, so it starts again at every restart of the front server, a deploy included, and the folder's size above is what bounds a disk | A printer or a connector gone wrong filling the log | The design of printer delivery after the first prints | The relay's, `RelaySettings.telemetry_printer_message_day_bytes` |
| Lines kept while the log cannot be written | 100,000 lines and 67,108,864 bytes, the oldest dropped past either | The front server's memory while the log bucket is unwritable | The builder's | `MAX_PENDING_LINES`, `MAX_PENDING_BYTES` |
| Gathering the slice service's lines | Every 5 seconds, and at once again for a stopping slice service's receipt | Lines lost in a crash of the slice container (at most 5 s), and the wait of a stopping one (at most 10 s) | The owner's ruling, item 19 | `LOG_GATHER_S` |
| Writing the log bucket | About once a minute | Lines lost in a crash of the front server | The design's choice | `LOG_FLUSH_S` |
| The page's reports about itself | A few a minute from one page (*proposed*: six), and thirty from one user (*proposed*) | The log not filling from one page or one user | The design's choice | `REPORTS_PER_PAGE_PER_MINUTE`, `REPORTS_PER_USER_PER_MINUTE` |
| Uploads of parts by one user | 120 a minute | The slice service's checks | The builder's, settled | `PART_UPLOADS_PER_MINUTE` |
| Failed sign-ins from one client's address (an IPv6 address by its /64), phase 3 | 10 a minute | Onshape's token exchange, made with the app's secret; the front server's threads | The builder's, *proposed* for the owner | `SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE` |
| Failed sign-ins from every address together, phase 3 | 100 a minute | The same, against many addresses | The builder's, *proposed* for the owner | `SIGN_IN_FAILURES_PER_MINUTE` |
| Submissions by one user | 30 a minute | The slice service's places | The builder's, settled | `SUBMISSIONS_PER_MINUTE` |
| The sweep | Every ten minutes, and at each start | How long an unasked-for file outlives its two hours | The builder's, settled | `SWEEP_INTERVAL_S` |
| A `lost` record kept | Two hours after the loss | Asking about it answering unknown, so the page slices again | The builder's | `LOST_RECORD_KEPT_S` |
| An abandoned write removed | Ten minutes after it was last written, at the next sweep | Nothing of a sliced file outliving a stop | The builder's | `ABANDONED_WRITE_S` |
| A stop waiting for the uploads and downloads in progress | At most 30 s, or what is left of `PENGUIN_FRONT_STOP_S` if shorter; past it what is unsent is cut | A user's transfer not cut by a deploy | The builder's: 50 MB at about 14 Mbit/s | `FINISH_REQUESTS_S` |
| A call to R2 | 60 s to connect or for the next bytes | A hang | The builder's | `r2.TIMEOUT_S` |
| A stop waiting for the connectors' answers | At most 5 s, or what is left of `PENGUIN_FRONT_STOP_S` if shorter | Each connector told at once that the front server is stopping, and a fetch in flight let finish | The builder's | `CONNECTOR_ANSWERS_S` |
| A stop waiting for storings | At most 10 s, or what is left of `PENGUIN_FRONT_STOP_S` if shorter | A sliced file being stored not cut short | The builder's | `FINISH_STORING_S` |
| The stop as a whole | `PENGUIN_FRONT_STOP_S`, one deadline from the stop's beginning shared by its waits (`server.StopDeadline`), past which a wait gets none; the relay's `stop()` takes no bound and may run up to its own 10 s (`STOP_CEILING_S`) past it | Ending within the host's own bound | The builder's | `PENGUIN_FRONT_STOP_S` |
| Any request's body | Under 7,864,321 bytes, refused before it is read, with the refusal its own request would give (`413` `slice.part_too_detailed` for a part, `413` `slice.bad_plate_configuration` for a plate configuration, `422` `front.configuration_invalid` naming rule 1's "larger than 256 kB" for a configuration, else `400` `front.bad_request`, a connector's request under `/printer/` among them, which then never reaches the relay; `server.large_body_refusal`). On a chunked body waitress counts the chunks' framing too, so a chunked part a few bytes under the limit of data may be refused; no page sends a body chunked | The disk and time the web server spends on a body: waitress's default is 1 GB, spooled to disk, signed in or not | The largest part | `MAX_BODY_BYTES` (`server.py`, waitress's `max_request_body_size` one more) |
| Connections held open at once | 400 | The process's open files | The builder's: four times the default threads | `CONNECTION_LIMIT` (waitress's `connection_limit`) |
| An Onshape group's differences | 262,144 bytes (256 kB); 20 filaments and 20 profiles of one filament, on the merged configuration at a save that adds an entry; 10 printer types for download | The front server's memory; a configuration a user can read | The editing design | `configuration_formats.MAX_CONFIGURATION_BYTES`, `MAX_FILAMENTS`, `MAX_PROFILES`, `MAX_DOWNLOAD_PRINTERS` |
| Saves of the configuration by one user | 20 a minute; the file's preview, the Settings step's check and printer entries not counted | The state bucket and the slice service's check | The editing design | `configuration.SAVES_PER_MINUTE` |
| The configuration's history | The newest 100 entries of an Onshape group; a head at most 16,384 bytes and 50 lines; an unusable copy at most 262,144 bytes; about 27 MB at worst | The state bucket | The editing design | `configuration_history.KEPT_ENTRIES`, `MAX_HEAD_BYTES`, `MAX_LINES`, `MAX_UNUSABLE_BYTES` |
| A printer's typed value (a serial number, an IP address, an access code) at the front server | 256 characters, else `400` before the relay | The relay's and the log's work on a value; the relay's own rules are narrower | The design of several printers | `printer.CONNECTION_VALUE_CHARS` |
| A printer's nozzles added or removed in one save | 8 | A body the relay reads | The design of several printers | `printer.NOZZLES_MAX` |
| A printer connector's removal's `pairing` | 1 to 64 printable characters | A query the relay reads | The builder's | `printer.PAIRING_CHARS` |
| The shortest held value looked for in a line's text | 4 characters, the relay's shortest access code | A line garbled by a chance match; any longer and an access code the relay takes could stand in a line's text | The builder's, as Sentry's `SHORTEST_IN_HAND` | `log.SHORTEST_WITHHELD` |
| A page's `POST /api/catalog/entries` | 65,536 bytes | The slice service's parser; the front server's own reading | The builder's, *proposed* | `catalog_routes.MAX_ENTRIES_REQUEST_BYTES` |
| The names the conversion sends | 100 names of at most 120 characters | The bounds of `POST /catalog/entries` | The contract | `configuration_formats.MAX_PROCESS_NAMES`, `MAX_PROCESS_NAME_CHARS` |

The relay's limits (the held wait of 55 seconds, offers of pairing codes, wrong codes, the
rate of status requests and sends) are printer delivery's
([its guide](../delivery/README.md#how-well-it-must-do-it)); how long the page retries is
the wizard's. No target for time is set for the front server, not for an answer, nor for the
time between a slice ending and the page being told, nor for a fetch of a sliced file; a
target is set from what the first slices on the hosted service show, which is why the
stored line carries the time from the slice's end to its storing.

## Security

Guide: [Security](README.md#security).

**Who can reach it.** Anyone on the internet. It answers three kinds of caller: a browser
with a cookie it can read; from phase 5 a connector with a token the relay signed; and, for the
one request of offering a pairing code, an unpaired connector, which is rate-limited. Everyone
else gets the sign-in or a refusal. The sign-in is open to anyone with an Onshape account,
and what bounds such a person is what bounds every user: the slice service's places, which
all users share; the part store's limit on disk, which bounds all users' parts together with
no count for one user; the limits on how fast one user may upload parts and submit plate
configurations; every slice bounded in memory and time; four progress streams; and from
phase 5 wrong pairing codes limited for each signed-in user.

**What it trusts:** Onshape's word on who a user is and their groups; its own secrets; the
contents of the state bucket, because only it and the owner can write there; the slice
service's results. **What it treats as hostile:** everything from a browser: the cookie until
it decrypts and is in date; the current group until the cookie confirms it; what the page
says Onshape told it about the user, which can cause a new sign-in and grants nothing; any claim about whose a thing is; any changing request
without the wizard's mark; and the page's reports about itself. Uploaded parts are hostile
too, but the front server never opens or parses them. The slice container can call the front
server over the private network and meets the same sign-in there as anyone else
(*proposed*: no request trusts the private network).

**What a flaw in it would expose: everything.** It holds all four secrets and, from phase 3,
tokens that open a user's name, companies and classrooms and their documents to read. That
is why it is kept small, opens no uploaded file and runs no Orca.

**Accepted risks** are the guide's list: a removed user keeping a group while they keep
using PenguinSlicer outside Onshape, until the app is public; anyone signing in as often as
they like and taking the shared places; no permissions inside a group; users of a group
seeing each other's names and the one-line description of a printing plate; a flaw in the
slice service itself handing the front server any file of up to 50 MB as a sliced file, which
is not inspected; a sliced file resting at R2 until the backstop; a leaked key costing every
user a sign-in or every group a pairing; a shared computer one click from the previous user's
sign-in; names in the log for ninety days; no second copy of the configurations and of the
relay's printer connector records and printer records.

## Error reports

Guide: [When things go wrong](README.md#when-things-go-wrong).
Contract: [The front server's error reports](../contracts/wizard-front-server.md#the-front-servers-error-reports).

Every failure a caller can see is an [error report](../contracts/error-report.md), and each
has a test that produces it on purpose. The front server passes the slice service's
(`slice.*`) and, from phase 5, printer delivery's (`delivery.*`) reports unchanged, with the
status the component gave, `slice.stopping` among them. Its own sentences say "your CAD
program", never "Onshape" alone, since a sentence written on a server cannot know whether the
page is inside Onshape; "Onshape group" is the one use of the word allowed, and a sentence
never says "group" without it. A sentence about a configuration, which may be Only me, says
"configuration" (`front.group_not_allowed`: "That configuration is not one of yours." /
"Reload the page, then try again.").

**Two kinds, and nothing of the inside** (the owner's feedback on the phase 2 review, item
21; [Two kinds of failure](../contracts/error-report.md#two-kinds-of-failure)). Each code is
either a failure the user can act on, with its own `message` and `remedy`, or a failure of
the service, which shows every user the same two sentences, "Something went wrong inside
PenguinSlicer." and "Tell PenguinSlicer developers what you were doing when it happened."
(`errors.SERVICE_MESSAGE`, `errors.SERVICE_REMEDY`). The failures of the service are
`front.bad_request`, `front.no_such_request`, `front.not_from_wizard` (phase 3),
`front.configuration_invalid` (every case a screen can cause is prevented there, so one that
still arrives is the service's; a person writing by hand reads the `detail`),
`front.sliced_file_not_ready`, `front.slice_unreachable`, `front.state_bucket_unreachable`,
`front.too_many_reports` and `front.unexpected`. Each keeps its own sentence (`own` in
`errors.FRONT_REPORTS`), which says what went wrong and which no user reads: it is the
first line of the `detail`, then the evidence, so the log alone tells the codes apart. No
sentence a user reads, of either kind, says anything of the
[inside of the service](../contracts/error-report.md#what-a-user-never-reads); the only
`message` given in place of a code's own is `front.configuration_file_invalid`'s, which names
the file ("<file name> is not a PenguinSlicer configuration, so nothing was put back." or
"<file name> holds a value PenguinSlicer does not accept, so nothing was put back."). The two reports
the front server makes in the slice service's name follow the slice service's kinds: the
part over its limit is one the user can act on ("larger than 7.5 MB", by the rule for sizes),
the plate configuration over its limit a failure of the service. Every size in a sentence is
written by `sizes.size_text`, the one function of the rule
[Sizes a user reads](../contracts/README.md#sizes-a-user-reads).

Its own codes are the contract's, and none other:

| Code | Status | When | `retryable` | The test that produces it |
|---|---|---|---|---|
| `front.not_signed_in` | `401` | No cookie, one neither key reads, one past its thirty days, or (phase 4) a different person signed in to Onshape | false | [Signing in](#signing-in), [The cookie](#the-cookie), [Groups](#groups-and-the-current-group) |
| `front.sign_in_refused` | `401` | The user refused Onshape's request | false | [Signing in](#signing-in) |
| `front.sign_in_failed` | `401` | The returned value was not the one sent out, or Onshape refused the code | false | [Signing in](#signing-in) |
| `front.sign_in_unavailable` | `503` | The reduced form: signing in not set up (`PENGUIN_ONSHAPE_CLIENT_ID` or `PENGUIN_ONSHAPE_CLIENT_SECRET` not given); `/signin` and its callback answer the failed sign-in page at once, Onshape not asked; a failure of the service | false | [Secrets and settings](#secrets-and-settings) (`tests/test_signing_in_limits.py`) |
| `front.sign_in_limited` | `429` | More failed sign-ins in a minute than `SIGN_IN_FAILURES_PER_ADDRESS_PER_MINUTE` from the client's address or `SIGN_IN_FAILURES_PER_MINUTE` from every address; Onshape not asked | true | [Signing in](#signing-in) (`tests/test_signing_in_limits.py`) |
| `front.onshape_unreachable` | `503` | Onshape did not answer, at sign-in or while renewing the tokens when the panel opens | true | [Signing in](#signing-in), [Groups](#groups-and-the-current-group) |
| `front.group_not_allowed` | `403` | No group, or one that is none of the user's configurations; a move to such a one | false | [Groups](#groups-and-the-current-group) |
| `front.not_from_wizard` | `403` | A changing request without the wizard's mark, or from another address | false | [Requests from other sites](#requests-from-other-sites) |
| `front.configuration_changed` | `409` | A write whose `based_on` is no longer the saved document | false | [The configuration](#the-configuration) |
| `front.configuration_invalid` | `422` | A save whose differences break a rule 1 to 12 or a limit of 20, or whose changed profile the slice service's check refuses, or a format 1 write (rule 2); a failure of the service | false | [The configuration](#the-configuration) |
| `front.configuration_file_invalid` | `422` | A save with `from_file`, or the file's preview, whose differences break a rule or limit (`where.why` `"rule"`) or hold a value the slice service's check refuses (`"value"`, with `where.problem`); remedy "Choose another file, or put back a save from the History." | false | [The configuration](#the-configuration) (`tests/test_configuration_file.py`) |
| `front.configuration_save_unknown` | `404` | A history entry with no kept document; "That earlier configuration is no longer kept." / "Choose a newer save from the History." | false | [The configuration's history](#the-configurations-history) |
| `front.slice_unknown` | `404` | No such slice job for this user, or another user's | false | [Asking about a slice job](#asking-about-a-slice-job) |
| `front.sliced_file_not_ready` | `409` | The sliced file of a slice job not finished or not yet stored | false | [The sliced file](#the-sliced-files-details-and-the-sliced-file) |
| `front.sliced_file_expired` | `410` | The sliced file is due, or gone from the state bucket | false | [Two hours](#two-hours-the-sweep-and-the-backstop) |
| `front.sliced_file_too_large` | in a `failed` report | A sliced file over 50 MB reached the front server | false | [Following](#following-slice-jobs-and-storing-sliced-files) |
| `front.delivery_unknown` | `404` | No such delivery job for this user (phase 5) | false | [Running the relay](#running-the-relay-from-phase-5) |
| `front.slice_unreachable` | `503` | The slice service did not answer | true | [The slice service's requests](#the-slice-services-requests) |
| `front.state_bucket_unreachable` | `503` | Reading or writing the state bucket failed | true | [Asking about a slice job](#asking-about-a-slice-job) |
| `front.too_many_requests` | `429` | Parts uploaded, plate configurations submitted or the configuration saved faster than allowed | true | [Parts](#parts), [Submitting](#submitting-a-plate-configuration) |
| `front.too_many_streams` | `429` | The user already holds four progress streams | true | [Progress streams](#progress-streams) |
| `front.too_many_reports` | `429` | The page sends reports about itself faster than allowed | false | [The page's reports](#the-pages-reports-about-itself) |
| `front.bad_request` | `400` | No `Content-Length` on a part, a body that is not JSON where JSON is required | false | [Rules](#rules-for-every-request), [Parts](#parts) |
| `front.no_such_request` | `404` | A path or method this front server does not offer | false | [Rules](#rules-for-every-request) |
| `front.unexpected` | `500` | An unexpected failure inside the front server; the trace goes to the log | true | [Rules](#rules-for-every-request) |
| `front.sign_in_renewing` | `503` | Phase 4: Onshape refused the renewal token of the user's cookie; a quiet retry | true | [Renewing Onshape's tokens](#renewing-onshapes-tokens-phase-4) (`tests/test_renewing_tokens.py`) |

From phase 4 `POST /api/onshape/parts` also answers the Onshape integration's codes,
`onshape.*` (`errors.ONSHAPE_REPORTS`, the table of
[the refusals](../contracts/onshape-front-server.md#the-refusals)), whose sentences are the
only ones of the front server's that name Onshape, each produced on purpose and held equal to
its example but for the `detail` by `tests/test_pick_refusals.py`, and held to the rule of
its kind by `tests/test_words.py` ([A pick into a part](#a-pick-into-a-part)).

A saved configuration that is invalid is not an error: the built-in default is served in its
place (to a page of now with `unusable` saying why).
**Cancelling:** a slice cannot be cancelled by hand, and a changed plate's new slice job
replaces that plate's earlier unfinished one in the slice service; from phase 5 a cancel of a
print is passed to the relay. The front server has no long work of its own to cancel. **A
page that goes away** cancels nothing: the slice runs to its end and the front server
collects the result.

### Tests

- Every code above is produced on purpose by the test named, with its status and
  `retryable`; every report has `message`, `remedy`, `retryable` and `detail`, and no
  `message` or `remedy` says "Onshape" but in "Onshape group(s)".
- The walk over every report the front server can produce (built, item 21:
  `tests/test_words.py`): each code's kind is the one
  [Every code and its kind](../contracts/error-report.md#every-code-and-its-kind) gives it,
  read by the contract's own check, `contracts/scripts/check_user_words.py`; a failure of the
  service carries exactly the service's words and its own sentence first in the `detail`,
  and takes no `message` of its own; every other `message` and `remedy`, the file's two
  messages, and the two reports made in the slice service's name hold none of the check's
  words a user never reads, nor "Onshape" but in "Onshape group(s)", nor "group" without
  "Onshape" before it, nor "student", "mentor", "team" or the retired "the PenguinSlicer
  team", nor
  the printer connector's names of before its rename (the check's list
  `NOT_THE_CONNECTORS_WORDS`: its old name, "the PenguinSlicer program", "PenguinSlicer's
  printer program", or the computer placed by its distance from the printer, such as
  beside, next to, near or at the printers), each refused when planted
  on purpose and the connector's own words allowed; and
  only `front.configuration_file_invalid` gives a `message` in place of a code's own, so the
  walk misses none. From phase 4 the Onshape integration's codes are walked the same way, with and
  without a part's name, naming Onshape allowed, and their sentences are held to the
  contract's text.
- Every size a user reads is written by the rule, tested at each boundary it names and at
  the three limits (`tests/test_sizes.py`, built, item 20).
- A `slice.*` and a `delivery.*` report from the stand-ins reach the page byte for byte with
  their status.

## The fast suite

Guide: [How it is tested](README.md#how-it-is-tested).

The front server is its own `uv` project in `front/`, whose commands run with
`make -C front ...`: `install`, `test` (random order on each run, on `WORKERS` processes,
half the machine's processors unless set, `workers.mk`; `test-parallel` is the same) and `coverage` (branch coverage, failing under 100%), built; and
outside the fast suite, built in phase 3 ([Running hosted](#running-hosted)): `test-r2`, the
calibration run against a real R2 bucket; `test-hosted`, the deploy check, run
against the hosted service after each deploy; `log`, the command that reads the log bucket;
`image`, `image-check` and `image-check-local`, the front server's image; and
`measure-hosted`, the measurements only the hosted service can make. Each target that runs pytest runs it from the project's
environment, bounded on pytest's own process by `prlimit` on its address space (`RUN_MEMORY`,
4G). No test passes or fails by how long it took: one over `slow_test_s` (`pyproject.toml`, 5 s)
passes and is named at the end of the run on a line that begins `SLOW:`, and
`test_support/slow_and_stuck.py` fails a test that is stuck, one in which for 60 s nothing could
run or which has used 900 s of processor time, saying what it waited for, and the run goes on.
The front server's own limits on a wait for another process are out in the suite
(`test_support/no_real_limits.py`), so an answer that comes late on a busy machine is still an
answer; each limit is tested by the time-out raised in its place. The targets set `MALLOC_ARENA_MAX=2`: glibc reserves 64 MB of address
space for each thread's own allocation arena, up to eight for each processor, and the test
of forty progress streams holds about seventy threads, which with an arena each passed the
4G limit and failed to start threads (seen on an aarch64 Linux machine, Fri 2026-11-27,
Pacific time); the
memory used is unchanged.

A new test with threads or processes in it is tried by `make -C front test-late TESTS=<files>`:
three runs, each with the threads late in another way
([test_support/late_threads.py](../test_support/late_threads.py)): a new thread begins late, whoever
started it goes on late, and each hand-over between two threads takes a random moment. A test that
reads something before it is done fails there at once, on any machine. Without `TESTS` it runs the
whole fast suite so.

The fast suite uses no real network, no real waiting and no fixed ports, and passes in any
order, any number of times. A test that fails once is fixed at its cause, never retried.

- **Onshape** is a stand-in that answers as Onshape's OAuth and its user and company calls
  do, and counts the calls it receives. A test fails if anything calls the real one.
- **The slice service** is a stand-in that answers as its HTTP interface does and lets a test
  put its events in an exact order: a slice ending just before a restart, a fetch failing
  halfway, a stopping answer.
- **The relay** (phase 5) is a stand-in made from its contract and the page's example files
  until item 10 of [Phase 5](#phase-5-the-printer), then the real relay with fakes for the
  connectors, which put syncs in an exact order.
- **The buckets** are the folder form, in a fresh temporary folder for each test, and for
  the R2 form the fake of R2 (`tests/r2_fake.py`), in process.
- **Time** is a fake clock the test moves: thirty days, two hours, a minute and fifteen
  seconds pass in an instant. A test waits on an event, never on a duration; a test that
  calls `time.sleep` fails, and a check fails if any module of `penguin_front` other than
  `clock.py` reads the real clock or sleeps.
- **Servers** a test needs listen on a port the system chooses.
- **No network beyond loopback:** a name lookup of, or a connection to, any address but the
  loopback address fails the test where it is made, naming the address, so no test can reach
  Onshape or R2.

**The fakes as built** (in `front/tests/`):

- `front_fakes.py`: `FakeClock` (`now()`, `sleep(seconds, stop)`, `wake()`, `advance()`,
  `wait_for_sleepers(n)`, and a step limit that fails a test whose loop moves time without
  end); `Announcer`, on which fakes announce each change so a test waits by being told;
  `LoopbackServer`, which serves a fake on the loopback address and can stop listening and
  listen again on the same port (its serving loop looks for a stop every 2 ms);
  and `loopback_client`, an HTTP client for a stand-in made without a TLS context.
- `sliced_helpers.py`: the contract's example slice job `3f9a1c2b` and its reports, the
  records the following writes (`write_stored`, `write_failed`, `write_submitted`), a state
  bucket a test can make refuse reads or writes (`Failing`), and the application on it with
  the stand-in, for the tests of asking, streams, the sliced file and the two-hour rule.
- `slice_standin.py`: `SliceStandIn`, every request of
  [the slice service's HTTP interface](../contracts/slice-http-interface.md), checked against
  each of its examples. A slice job moves only when the test calls `report`; `repeat` sends
  the fifteen-second repeat; `close_streams` closes a stream before its final report;
  `cut_file` cuts the sliced file partway; a job's `send_length` false sends it without a
  `Content-Length`; `answer_next` gives one request a chosen answer; `stopping`, `restart`,
  `unreachable` and `reachable` put the service in each state; from stage 1 before other
  Onshape groups it answers `?format=2` and the four routes of the wider catalog and profiles
  from their examples, and its settings `before` (a slice service of before, answering those
  routes `404` and the table in format 1), `unknown_filaments` and `profiles_check`
  (`"yes"`, `"refused"` or `"unreachable"`) put it in each state those need; `requests` records every
  request, `refusals` counts the requests about another user key's slice job, and `cancels()`
  lists every cancel received. Its limits are the slice service's: a part of at most
  7,864,320 bytes, a plate configuration of at most 1,048,576, one slice job running and four
  waiting. Its failures of the service carry the service's words, its own sentence first in
  the `detail`. **At a stop** it behaves as
  [Gathered before it exits](../contracts/slice-http-interface.md#gathered-before-it-exits)
  says (built, item 19): `ask_to_stop()` makes it stopping (`slice.stopping` to a new
  submission, `stopping` true in `GET /log`, the line `slice_service_stopping`); `drained()`
  writes `slice_service_stopped` and waits, answering every request as before, until a
  `GET /log` whose `after` reaches its last line, the receipt, and exits once that answer is
  written (it stops listening); past `GATHER_BOUND_S` (10) on the fake clock it writes
  `slice_service_lines_not_gathered` (`last_line`, `received`) and exits; a second
  `ask_to_stop()` ends it at once (`how` `second_stop`). `exited` and `exit_reason`
  (`receipt`, `bound` or `second_stop`) tell a test how it ended.
- `onshape_standin.py`: `OnshapeStandIn`, Onshape's approval page and token exchange and the
  two calls of a sign-in under `/api/v13`, each behaviour marked SEEN or BELIEVED
  ([The calibration run](#the-calibration-run)), counting each call (`calls`), each exchange
  (`exchanges`) and each approval asked (`approvals`); it checks the client's id at the
  approval page and its HTTP Basic credentials and the same `redirect_uri` at the exchange;
  the tokens have real Onshape's lengths (`access_chars` 24, `refresh_chars` 32) unless a test
  sets `token_chars` for both; `refuse_approval`, `refuse_codes`, `next_call` and
  `next_exchange` (one planted answer), `unreachable`; `settings()` gives the front server's
  settings that point at it. Every token and code it issues is noted for the watch.
- `relay_fake.py` (phase 5): the stand-in relay, a package of every name
  [the relay and its caller](../contracts/relay-caller.md) imports. Each page's call answers
  an example file of `contracts/examples/wizard-front/`, whole, with the status and
  `Retry-After` its README gives (`answer(call, file)`, refusing a file that is not an answer
  of that call's request; by default its first success); `fail(call, exception)` raises
  `UnknownDelivery` (only from the four calls that name a delivery job), `StoreUnavailable`
  or any planted fault; `uses` sets `slice_use`; `subscribe` gives the events example's first
  report (or `firsts[delivery]`), `feed(delivery, report)` calls the listeners outside its
  lock, a final report or `None` closing the subscription, and `stop()` calls each open one
  with `None`; `connector_app` records each request (`connector_requests`) and answers
  `connector_answer` or raises it; `calls` records every call with its arguments, `made_with`
  the six arguments it was made with, and `on_stop` lets a test see the moment of the stop;
  `write(component, event, fields)` writes a line through the `log` it was made with, and
  `on_connector_request(request)` is called on a connector request's thread before its answer, so
  a test has it write a `connector` line as the real relay does for a report it accepts; each
  code given to `pair` (as typed, normalised and in its display form) and each token in a
  connector request's `Authorization` header is noted as a secret for the watch. Corrected
  where the joining found it answered unlike the real relay
  ([the seam](../docs/orchestration/printer/seam-front-relay.md)): `during_subscribe[delivery]`
  hands reports (or `None`) to a new subscription's listener before `subscribe` returns, and
  `hold_connector_requests` holds each connector request until `stop()` answers it `stopping`, as
  the real relay holds an idle sync (`held` is set once one is held).
  `tests/test_relay_fake.py` holds it to the contract's text and examples; the real relay is
  held by `tests/test_real_relay.py`, whose `conftest.py` guard notes for the watch every code
  the real relay is given, every token it issues and every download address it makes.
- `r2_fake.py` (phase 3): `FakeR2`, R2's S3 interface for the five calls the R2 form makes,
  on buckets held in memory, as a WSGI application: in process through `transport()`, or
  served on a port (`python tests/r2_fake.py`, for the image's check). It checks each
  request's signature with the credentials it is given, and marks each behaviour SEEN (the
  trial of Sat 2026-12-05), DOCUMENTED or BELIEVED; `fail_next(status, code)` answers the
  next requests with a failure, `conflict_next()` answers the next conditional write `409`,
  `page` lowers the keys of a listing answer, `requests` records each request, `keys(bucket)`
  lists a bucket.
- `bucket_interface.py` (phase 3): the bucket interface's tests every form passes, collected
  by `test_buckets.py` and by the calibration run, each taking `bucket`, `elapse` and `slack`.
- `secret_watch.py`: the `Watch` that `conftest.py` gives every test, holding the secrets the
  test used (the relay's secret keys among them, given or made, and the pairing codes and
  connectors' tokens the stand-in relay sees) and every log line and answer it wrote, searched
  after the test ([The log](#the-log), its tests).
- `conftest.py` gives every test a `standin` fixture on the test's clock, and
  `front_helpers.shut(app, standin)` ends what an application started: its collection at
  start and its gathering, its pages' progress streams and its followings, then the
  stand-in's streams, then it waits for the followings' threads.
- **What makes the suite take seconds:** every test builds the application on fresh
  folders, so what an application costs to build is paid about 900 times. Each client for
  the slice service once made its own TLS context, reading the system's certificates (about
  8 ms); one context now serves them all. With that and the stand-ins' faster stop, the
  suite went from about 10 s on one worker (6 s on two) to about 3.8 s (2.7 s on two), Fri
  2026-11-27, Pacific time, on 776 tests; on 1,028 tests, with the search for secrets after
  each, it was 7 to 12 s on one worker and 5 to 6 s on two, Fri 2026-11-27, Pacific time,
  on a machine shared with three other builds. By Wed 2026-12-23 an application's cost was mostly
  the web framework compiling a small function for each of its routes, two fifths of the suite's
  time: `test_support/routes_once.py`, which the suites of `front/`, `slice/` and `delivery/` install,
  now keeps those functions for the run. The suite also reads the certificates once, makes the
  wizard's built folder and the stand-in printer connector's once and read only
  (`front_helpers.SHARED`; a test that changes one makes its own under its `tmp_path` first),
  and its stand-ins (`front_fakes.LoopbackServer`) stop at once instead of at their next look. A test of the following
  waits for its next wait on the fake clock by a clock that notes each wait
  (`Recording.next_wait` in `tests/test_following.py`), never by counting sleepers, which
  can still count a sleeper that has just been woken.
- **The target "finishes in seconds" is met.** The plan's standing requirement asks that
  the fast suite finish in seconds; 7 to 10 seconds on one worker meets it, as the owner
  ruled on Wed 2026-12-02 (the owner's feedback on the phase 2 review, item 25), and nothing
  is built to make it faster. Those 7 to 10 seconds were measured at 1,028 tests; with this
  feedback built the suite holds 2,040, and its time has grown with it. On Wed 2026-12-02 at
  22:40, Pacific time, on a machine of 8 processors at a load of 2 to 3.5 (the suite itself
  and other builds), `make -C front test` ran in 16.7 and 18.7 s on one worker and
  `make -C front test-parallel` in 11.1 and 11.8 s on two; its time on one worker on a
  machine with nothing else running is not measured.

Rules the suite is held to:

- Every refusal, limit and change of state in this document has a test that reaches it and
  checks what the caller sees; every error report has a test that produces it on purpose.
- The tests that every request needs a signed-in user, that every request acting for a group
  checks the group, and that every changing request needs the wizard's mark discover the
  front server's requests by themselves, so a request added later cannot be forgotten.
- Each row of the restart table is a test.
- The previous release's page is run against the new front server, and the previous
  release's stand-in for the slice service against the new front server (from the second
  release on).
- No log line or answer of the whole run holds the cookie, a token or a key (built: checked
  after every test).
- The folder form and the R2 form of the buckets pass the same tests (built: the R2 form on
  the fake in the fast suite, on a real bucket by `make -C front test-r2`).
- From phase 5, the front server's store passes the relay's own tests of a store.

For each row of the architecture's table "The slice container restarts", this suite asserts
the front server's half against the stand-in: following ends when the stand-in answers the
slice job unknown, the page is answered `front.slice_unknown`, a stopping answer is passed
unchanged, a finished slice's stored file is untouched. The three components together are
the joined suite's ([Running phase 2 on one machine](#running-phase-2-on-one-machine)).

What only the real thing can prove: how Railway behaves at a deploy; that Cloudflare and
Railway pass progress on as it is sent; that a 7.5 MB upload and a 50 MB download pass both;
what Onshape really answers, above all for an account with no company; what Onshape tells a
panel and what Chrome allows a page embedded in Onshape; and the front server's memory under
load. After each deploy the deploy check runs against the hosted service.

## What is undecided or unmeasured, and where it bears

Each item is in the guide's [What is undecided or unmeasured](README.md#what-is-undecided-or-unmeasured);
this list says only where each bears on the work. Build nothing past an item until it is
settled, except as the line says.

| Item | Bears on | Build meanwhile |
|---|---|---|
| [What Railway does at a deploy](README.md#what-railway-does-at-a-deploy) | [Stopping](#stopping); the first work of phase 3 | The stop for a plain stop and start |
| [Whether progress arrives as it is sent](README.md#whether-progress-arrives-as-it-is-sent) | [Progress streams](#progress-streams) | Streams; the fallback needs nothing new |
| [Railway's limit on one request](README.md#railways-limit-on-one-request) | [Parts](#parts), [the sliced file](#the-sliced-files-details-and-the-sliced-file) | The 7.5 MB and 50 MB limits |
| [The front server's memory](README.md#the-front-servers-memory) | [Threads](#threads) | 100 threads |
| [The cost](README.md#the-cost) | Nothing to build | |
| [A connector through Cloudflare](README.md#a-connector-through-cloudflare) | [The relay](#running-the-relay-from-phase-5) | Nothing |
| [What Onshape tells a panel](README.md#what-onshape-tells-a-panel) | [Groups](#groups-and-the-current-group), phase 4 | The contract's headers; phase 4's design counts the calls |
| [What Chrome allows an embedded page](README.md#what-chrome-allows-an-embedded-page) | [The cookie](#the-cookie), phase 4 | The Connect button and its window |
| [Whether any Onshape account can approve the app before it is public](README.md#whether-any-onshape-account-can-approve-the-app-before-it-is-public) | [Signing in](#signing-in) | Nothing changes |
| [Which allowance the owner's account has](README.md#which-allowance-the-owners-account-has) | [Calls to Onshape](#calls-to-onshape) | Nothing changes |
| [Whether renewing a token counts as a call](README.md#whether-renewing-a-token-counts-as-a-call) | [Renewing Onshape's tokens](#renewing-onshapes-tokens-phase-4) | Each renewal and each download after a redirect its own line, the downloads counted apart (built) |
| [What Onshape answers for an account with no company or classroom](README.md#what-onshape-answers-for-an-account-with-no-company-or-classroom) | [Signing in](#signing-in) | The group of one from an empty list |
| [Replacing the Onshape app's secret](README.md#replacing-the-onshape-apps-secret) | [Secrets](#secrets-and-settings) | The procedure says what is learned |
| [Whether the cookie fits](README.md#whether-the-cookie-fits) | [The cookie](#the-cookie) | The groups capped by the cookie's 3,800 bytes (built); with long tokens, the tokens out of the cookie until phase 4 |
| [The figures for users at once](README.md#the-figures-for-users-at-once) | [Threads](#threads), [Progress streams](#progress-streams) | Four streams, and the test at fifty and forty |
| [A configuration that names a profile the catalog has lost](README.md#a-configuration-that-names-a-profile-the-catalog-has-lost) | [The configuration](#the-configuration) | No comparison |
| [The one-line description of a plate](README.md#the-one-line-description-of-a-plate) | [The relay](#running-the-relay-from-phase-5), phase 5 | The recommendation: the front server writes it at the submission, by the contract's rule |
| [The fifth progress stream](README.md#the-fifth-progress-stream) | [Progress streams](#progress-streams) | The refusal |

## By phase

From [the guide](README.md#what-is-built-in-which-phase).

### Phase 2: one machine, no Onshape, no printer

The front server runs beside one slice service process on one machine, with the development
identity and a folder for each bucket. Build in this order; each item rests on those before
it, and each is done with its tests. Items 1 to 20 are built, except in item 19 the previous
release's page and the previous slice service's stand-in, which wait for a second release.

1. **The project and its fakes** (built). `front/` as a `uv` project with its make targets; the
   fake clock; the stand-in for the slice service on the requests of
   [its contract](../contracts/slice-http-interface.md), checked against its examples; the
   stand-in for Onshape (no test calls Onshape from the first test on); the settings and
   their defaults ([Secrets and settings](#secrets-and-settings),
   [Running phase 2 on one machine](#running-phase-2-on-one-machine)).
2. **The bucket interface, folder form** (built), with the format number on every record it writes
   ([The bucket interface](#the-bucket-interface);
   guide: [What it holds](README.md#what-it-holds-and-what-it-never-holds)).
3. **The rules for every request** (built): error reports, `front.no_such_request`,
   `front.bad_request`, `front.unexpected`, `Cache-Control: no-store`, and the version on
   every answer ([Rules](#rules-for-every-request), [The version](#the-version-and-old-and-new-versions-together);
   contract: [Rules for every request](../contracts/wizard-front-server.md#rules-for-every-request)).
4. **The log's writer** (built): lines on standard output and gathered into one file a minute in the
   log folder, by year, month and day ([The log](#the-log); guide: [The log](README.md#the-log)).
5. **The development identity and the cookie, with one cookie key** (built): `GET /signin` for the
   development identity, the cookie's thirty days extended by use
   ([The development identity](#the-development-identity), [The cookie](#the-cookie);
   contract: [`GET /signin`](../contracts/wizard-front-server.md#get-signin--start-the-trip),
   [Signed in](../contracts/wizard-front-server.md#signed-in)).
6. **Serving the wizard's pages** (built): `GET /app` (at `/` until Fri 2026-12-25) and `GET /assets/<file>`, `frame-ancestors 'self'`
   ([Serving the wizard's pages](#serving-the-wizards-pages); contract:
   [The page files](../contracts/wizard-front-server.md#the-page-files-and-the-version)).
7. **The current group's check and `GET /api/me`** (built)
   ([Groups and the current group](#groups-and-the-current-group); contract:
   [The current group](../contracts/wizard-front-server.md#the-current-group),
   [`GET /api/me`](../contracts/wizard-front-server.md#get-apime)).
8. **The configuration** (built): the built-in default, reading, the default served in place of an
   invalid document with its log line, and the conditional write (its format 1 write
   replaced by the format 2 save of [stage 1 before other Onshape groups](#before-other-onshape-groups-stage-1))
   ([The configuration](#the-configuration); contract:
   [`GET` and `PUT /api/configuration`](../contracts/wizard-front-server.md#the-configuration)).
9. **The table of settings** passed from the slice service (built)
   ([The table of settings](#the-table-of-settings); contract:
   [`GET /api/settings-table`](../contracts/wizard-front-server.md#get-apisettings-table)).
10. **The user key, and uploading a part,** with its limit on how fast (built)
    ([The user key](#the-user-key), [Parts](#parts); contract:
    [`POST /api/parts`](../contracts/wizard-front-server.md#post-apiparts--upload-one-part)).
11. **Submitting a plate configuration,** with each plate's id and each submission's value
    passed through, the stopping answer passed unchanged, and the limit on how fast (built)
    ([Submitting a plate configuration](#submitting-a-plate-configuration); contract:
    [`POST /api/slices`](../contracts/wizard-front-server.md#post-apislices)).
12. **Following every slice job and storing the sliced file and its summary,** with the
    refusal of one over 50 MB (built) ([Following](#following-slice-jobs-and-storing-sliced-files);
    guide: [The front server follows every slice job itself](README.md#the-front-server-follows-every-slice-job-itself)).
13. **Progress streams,** four at most for one user (built)
    ([Progress streams](#progress-streams); contract:
    [`GET /api/slices/<slice>/events`](../contracts/wizard-front-server.md#get-apislicessliceevents)).
14. **Asking about a slice job** (built) ([Asking about a slice job](#asking-about-a-slice-job);
    contract: [`GET /api/slices/<slice>`](../contracts/wizard-front-server.md#get-apislicesslice)).
15. **The sliced file's details and the sliced file,** with the moment it expires (built)
    ([The sliced file's details](#the-sliced-files-details-and-the-sliced-file); contract:
    [`/summary`](../contracts/wizard-front-server.md#get-apislicesslicesummary),
    [`/file`](../contracts/wizard-front-server.md#get-apislicesslicefile)).
16. **The two-hour rule:** refusing, deleting and the sweep, with the once-a-minute line on
    how full the server is (built)
    ([Two hours](#two-hours-the-sweep-and-the-backstop), [The log](#the-log); guide:
    [The rule](README.md#the-rule)).
17. **Collecting at start** (built) ([Starting](#starting-and-what-a-restart-does)).
18. **The log's gathering of the slice service's lines, and the page's reports about
    itself** (built) ([The log](#the-log), [The page's reports](#the-pages-reports-about-itself);
    contract: [The page's reports about itself](../contracts/wizard-front-server.md#the-pages-reports-about-itself)).
19. **The tests across the whole:** each row of the restart table (built); the previous
    release's page and the previous slice service's stand-in against the new front server
    (from the second release on, not yet built); forty progress streams with short requests
    still answered (built); no secret in any log line or answer (built).
20. **The joined suite,** `together/` ([Running phase 2 on one machine](#running-phase-2-on-one-machine)):
    the two servers run together, driven over HTTP as the wizard drives them, and one walk
    with the real Orca (built); the browser half, the wizard driven in Chromium over the same
    two servers, and one browser walk with the real Orca (built).

In phase 2 the page sends the wizard's mark, and the front server does not yet check it.

**The owner's feedback on the phase 2 review** (Wed 2026-12-02), built on Wed 2026-12-02:

- item 19, the front server's half: the slice service's lines gathered every 5 seconds, and
  a stopping slice service given its receipt at once; the stand-in waits for its receipt,
  at most 10 seconds ([The log](#the-log), the stand-in under [The fast suite](#the-fast-suite));
- item 20: every size a user reads in kB of 1,024 and MB of 1,048,576 bytes, by one function;
  the part's limit of 7,864,320 bytes and the body refused from 7,864,321
  ([Parts](#parts), [Limits](#limits), [Error reports](#error-reports));
- item 21: the two kinds of failure, the service's words, nothing of the inside in a sentence
  a user reads, and the walk over every report ([Error reports](#error-reports));
- item 24: the cookie's groups capped by its 3,800 bytes ([The cookie](#the-cookie),
  [Groups and the current group](#groups-and-the-current-group));
- item 25: the fast suite's 7 to 10 seconds meets "finishes in seconds"
  ([The fast suite](#the-fast-suite)).

### Phase 3: hosted

First, before anything else of this phase,
[what Railway does at a deploy](README.md#what-railway-does-at-a-deploy) is tried. Then:

- the front server in its own container at `https://penguinslicer.popcornpenguins.com/`,
  calling the slice container over the private network (built of the front server's part:
  the image, `PORT`, `GET /health`, `client_of` behind Railway's edge and the `https` scheme,
  [Running hosted](#running-hosted); the image built and checked only through
  `image-check-local` so far, docker not running where it was built);
- the two buckets at R2 (built: the R2 form passing the bucket interface's tests against the
  fake of R2, the calibration run against a real bucket, an agent's on a bucket of its own,
  ready and not yet run), with the
  three-day backstop on sliced files and the ninety days for the log (R2's rules, the
  hosting's to set);
- signing in with Onshape outside Onshape: `/signin` and `/signin/callback`, the failed
  sign-in page, the three permissions, the thirty days extended by use, every call counted,
  signing out and `/signed-out` (built against the stand-in for
  Onshape, with [the calibration run](#the-calibration-run) for when the app's credentials
  exist; unproven against real Onshape);
- the defences against requests from other sites: the wizard's mark, the origin check, and
  `frame-ancestors` naming Onshape (built);
- the cookie's and the trip's cookie's names with the prefix `__Host-` when hosted (built,
  [The cookie](#the-cookie));
- the second cookie key (built), and the written procedure for replacing each secret (the
  cookie key's and the Onshape app's secret's built, under
  [Two cookie keys](#two-cookie-keys-and-replacing-one));
- the test that a record written by the previous front server is read by the new one (the
  format number is written from phase 2; built as far as it can be before a second
  release, `tests/test_previous_records.py`);
- finishing work in flight when asked to stop, with no new background work from the stop's
  first moment (built, [Stopping](#stopping));
- two front servers alive at once at a deploy (built,
  [Two front servers at once](#two-front-servers-at-once)): only the newest does background
  work, by its record in the state bucket; a `stored` record never replaced by `lost`; the
  log's cursor written only if unchanged, with the lines of a refused gathering thrown away
  and one slice service process followed at a time; a slice job submitted through the old
  one followed by the new one when its page asks; the relay told to stand down and reading
  the store for what it does not know (printer delivery's part);
- a new connection to the slice service after a stopping answer or a failed connection, for
  the requests each caller marks safe to make twice (built,
  [The slice service's requests](#the-slice-services-requests));
- the refusal to start with the development identity on Railway or on an `https` address
  (built);
- the limit on failed sign-ins, by the client's address (an IPv6 one by its /64) and for the
  whole service (built, [Signing in](#signing-in));
- the command that reads the log bucket with keys derived from the agents' Cloudflare token
  (built, [The log](#the-log)), the report of the joints, and the check that runs after each
  deploy, given both services' commits and reading that report, no bucket (built,
  [Running hosted](#running-hosted)), which tells the owner when it fails (how it tells the
  owner is the hosting's); the check of the owner's R2 credential (built);
- the test identity the walk after each deploy signs in as, its cookie made by
  `python -m penguin_front.walk_identity`, and its lines left out of the log's reports of who
  uses the service (built, [The log](#the-log));
- the measurements only the hosted service can make, as commands (built, not run,
  [Running hosted](#running-hosted)).

### Phase 4: inside Onshape

Designed in [the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md)
and built as its plan's unit FRONT
([the record](../docs/orchestration/phase-4/records/front.md)), against the fake Onshape's
interface only, not yet joined with the browser half nor used in real Onshape, each item
under [Inside Onshape's panel](#inside-onshapes-panel-phase-4):

1. `GET /` with `in=onshape`: the page id, `panel_page`, the Connect page and the panel's
   tags (built).
2. `GET /open/<file>` from the wizard's built folder `open/` (built).
3. The small window: `window` and `page` on `/signin`, its last page for every ending, the
   trip's lines (built).
4. The framing rule for every Onshape host, `PENGUIN_ONSHAPE_EXTRA_ORIGIN` (refused hosted)
   and `PENGUIN_PANEL_LINES_S` (built).
5. A different person (built, [Groups and the current group](#groups-and-the-current-group)).
6. Renewing the tokens, with `front.sign_in_renewing` (built).
7. `POST /api/onshape/parts` with every refusal and its lines (built).
8. `POST /api/onshape/lines` with its four limits (built).
9. The log's report `panel`, and the downloads after a redirect counted apart (built).
10. The fake Onshape's interface (built).
11. This file, the guide, `COPY onshape/src` in the image and `onshape/src/` among the front
    service's folders (built; the image is not built here, docker cannot run).

After the owner's first use in real Onshape, Sun 2026-12-06
([the design](../docs/specs/2026-12-06-phase-4-after-first-use-design.md),
[the record](../docs/orchestration/phase-4/records/after-first-use-front.md)), built against
the fake Onshape's interface only:

12. [Retrying](#retrying): the one policy's waits for following, storing and collecting
    (built).
13. A pick's `5xx` made once in a request, and the second route for an assembly whose
    definition answers `5xx` (built, [A pick into a part](#a-pick-into-a-part)).
14. An instance id with a slash (built).
15. The sign-in checked when the panel opens, the renewal in PenguinCAM's form, Onshape's
    reason in the line (built, [Renewing Onshape's tokens](#renewing-onshapes-tokens-phase-4)).
16. The fake Onshape's interface marked by what was seen, with the bill of materials and a
    definition answering `500` (built).

### Phase 5: the printer

The relay joins the front server's process ([Running the relay](#running-the-relay-from-phase-5)),
against [the relay and its caller](../contracts/relay-caller.md) and
[the page's printer requests](../contracts/wizard-front-server.md#the-printer-from-phase-5).
The front server's builder builds against a stand-in relay first, made from the contract and
the page's example files, since printer delivery's builder builds the relay at the same
time; the last item joins the two. Build in this order, each item with its tests:

Items 1 to 11 are built (the "As built" of [Running the relay](#running-the-relay-from-phase-5)
and [The printer on one machine](#the-printer-on-one-machine-phase-5-against-the-simulated-printer)),
against the simulated printer; nothing has met the H2S. The build records are
[front-p1-relay-standin-store-routing](../docs/orchestration/printer/records/front-p1-relay-standin-store-routing.md)
(items 1 to 4),
[front-p2-printer-requests-streams](../docs/orchestration/printer/records/front-p2-printer-requests-streams.md)
(items 5 to 8) and
[front-p3-log-telemetry-whole](../docs/orchestration/printer/records/front-p3-log-telemetry-whole.md)
(item 9, and the reading of the whole), and
[printer-join-1-real-relay](../docs/orchestration/printer/records/printer-join-1-real-relay.md)
(item 10, with [the seam of the front server and the relay](../docs/orchestration/printer/seam-front-relay.md)).

1. **The stand-in relay** (built) in the fast suite (`tests/relay_fake.py`): every call of
   the contract, answering the page's example files, raising `UnknownDelivery` and
   `StoreUnavailable` on demand, a subscription the test feeds, a `connector_app` that records
   what reached it.
2. **The store for the relay's records** (built: `RelayStore`): the adapter over the state
   bucket, passing the relay's store tests (run against the real package once it is there;
   until then the contract's table).
3. **The relay's secret keys and the relay made at start** (built): the two settings, the
   start's `relay.start()`, the stop's `relay.stop()` before the last request
   ([Secrets and settings](#secrets-and-settings), [Stopping](#stopping)).
4. **Routing the connector's requests** (built): every path under `/printer/` to `connector_app`, with
   `REMOTE_ADDR` and `wsgi.url_scheme`, excepted from every rule of a page's request.
5. **The `/api/printer` requests** (built): each mapped to its call with the asker; the two
   exceptions mapped to their answers; malformed bodies refused before the relay.
6. **The one-line description and the SHA-256** (built) written beside each slice job's sliced
   file, and the send's own checks (`404`, `409`, `410`), storing afresh unless the send
   is a repeat (`slice_use` `live`), and `send`.
7. **The sliced file's second rule** (built): `slice_use` wherever the front server reckons expiry
   for itself (never inside `sliced_files.expiry`, which takes the relay's arguments), the details'
   `expires_at` `null` while a print is live, the sweep keeping a printing file,
   `sliced_files.open` (refusing only a file removed, never by the two-hour rule) and
   `sliced_files.expiry` for the relay, and the phase 5 sentence of
   `front.sliced_file_expired`.
8. **Progress streams for delivery jobs** (built), through `subscribe`, counted with slice
   streams toward the four.
9. **The relay's log lines and the connectors' telemetry** (built) written through `log`,
   components `relay` and `connector`, with the stand-in writing through it, gathered into the
   log folder's minute file like every other line, no secret in any line, and the pairing
   codes and connectors' tokens joining the search for secrets; beside it, a `relay.start()`
   that raises stops the start. The build record is
   [front-p3-log-telemetry-whole](../docs/orchestration/printer/records/front-p3-log-telemetry-whole.md).
10. **The joined test with the real relay** (built): the stand-in replaced by printer
    delivery's package in the command (`__main__` passes `penguin_delivery_relay`), the
    tests of [Running the relay](#running-the-relay-from-phase-5) held against it in the
    fast suite (`tests/test_real_relay.py`: `store_tests` on the front server's store, a walk
    from pairing to a finished print through the application, the two exceptions, the watch
    for secrets, a held sync answered at the stop, fifty held syncs beside forty progress
    streams), the stand-in corrected where it answered unlike the real relay, and the walks
    against the simulated printer and a connector on the same machine in `together/`
    ([The printer on one machine](#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).
11. **The command that lists the connectors still to be given a new token** (built, batch
    [printer-fixes-front-together](../docs/orchestration/printer/records/printer-fixes-front-together.md)):
    `python -m penguin_front previous-key-connectors`, printing the relay's
    `previous_key_connectors()` for step 3 of printer delivery's procedure
    ([Replacing the relay's secret key](../delivery/README-details.md#replacing-the-relays-secret-key));
    the "As built" of [Running the relay](#running-the-relay-from-phase-5). Beside it, the
    development identity's warning on an address other than loopback
    ([The development identity](#the-development-identity)).

**After the first prints at the H2S**
([the design](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
[its implementation plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)). Built:
the words of the printer requests' example files, which say "the printer connector" and never
the connector's names of before its rename, read by `tests/test_words.py` (PR-2). The shapes of
the items below are fixed in [the page's contract](../contracts/wizard-front-server.md) and
[the relay and its caller](../contracts/relay-caller.md), with their examples, and every item
is built:

12. **Built: the connector's abilities through the front server, and a printer message in
    the log**: the relay's telemetry lines that carry a printer message written to the log
    folder, the log folder kept to ninety days and a size, and the setting that turns
    printer messages off (PR-3, T3.3, T3.5, T3.10, T3.11). T3.3:
    the abilities header `X-PenguinSlicer-Abilities` passes through `connector_routes.routing`
    unchanged in both directions, which `tests/test_connector_routes.py` holds against the
    stand-in and against the real relay; `_to_relay` needed no change. T3.5: the setting
    `PENGUIN_PRINTER_MESSAGES` passed to the relay
    ([Running the relay](#running-the-relay-from-phase-5)). T3.10:
    the log's byte bound, the `printer_message` line kept and not printed with
    `printer_messages_kept` each minute, and only `access_code` withheld inside a message
    ([The log](#the-log), [Running the relay](#running-the-relay-from-phase-5)), a telemetry
    request of 1,048,576 bytes passing the running server against the stand-in, and one near
    it through the real relay (`tests/test_real_relay.py`). T3.11: the log folder held to
    ninety days and 5 GB by the sweep
    ([The log folder's ninety days and size](#the-log-folders-ninety-days-and-size)).
    Joined across the real processes in `together/tests/test_printer.py` (T3.14).
13. **Built: `GET /connector.py` and `GET /connector/<wheel>`**, the connector's code served
    with no sign-in, packed by printer delivery's real `pack_connector` at start
    (PR-4, T4.5; [The printer connector's file and its code](#the-printer-connectors-file-and-its-code)),
    joined in `together/tests/test_connector_file.py` (T4.10).
14. **Built: the printer object's new fields and the stand-in that follows them**: the
    stages seen, this print's figures, the printer's fault, and a delivery job of the group,
    `front.delivery_unknown`'s `detail` naming the group (PR-9, T9.5; PR-10, T10.3); the
    stand-in relay reads the moved examples.
15. **Built: `POST /api/printer/print-stop`**, the page's print stop (PR-11, T11.5), under
    "The page's requests" of [Running the relay](#running-the-relay-from-phase-5); a print
    stop surviving the application built again on the same state is held against the real
    relay (`tests/test_real_relay.py`).
16. **Built: what the plate needs, passed from the sliced file's summary** to the send and to
    the status asked with `slice` (PR-13, T13.4), under "The page's requests" of
    [Running the relay](#running-the-relay-from-phase-5); held against the stand-in
    (`tests/test_plate_needs.py`) and the real relay (`tests/test_real_relay.py`).
17. **Built: the send's `print_from`**, carried to the relay and refused when malformed (PR-14,
    T14.3), in the same place; the four refusals for the plate pass unchanged from the
    contract's examples (`tests/test_printer_send.py`).
18. **Built: the delivery job's stage `preparing` and the printer object's state
    `preparing`** in place of `heating` (Sat 2026-12-05, the first calibration run at the
    H2S), passed through from the relay unchanged; the front server adds nothing of its own.
    The contract's examples `printer-delivery-preparing.json` and
    `printer-preparing-yours.json` are held by `tests/test_printer_examples.py` as every
    other. What a page of before shows against it, and the reverse, is the contract's
    ([the stage `preparing`](../contracts/wizard-front-server.md#a-delivery-jobs-progress-report)).
19. **Built: a printer that cannot be connected to**
    ([the design](../docs/specs/2026-12-07-printer-unreachable-design.md)): the printer
    object's new fields passed on from the relay, `POST /api/printer/connection-change` with
    its checks, and the page's report `printer_case_shown`
    ([A printer that cannot be connected to: the front server's half](#a-printer-that-cannot-be-connected-to-the-front-servers-half)).
20. **Built: the last print's ending and the printer's state**
    ([the design](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)): the
    printer object's `last_ending` and `printer_notice` passed on from the relay, and the
    page's lines `last_ending_badge_shown` and `last_ending_seen`
    ([The last print's ending and the printer's state: the front server's half](#the-last-prints-ending-and-the-printers-state-the-front-servers-half)).

### Errors and long work in Sentry

Designed in [the Sentry design](../docs/specs/2026-12-15-sentry-design.md), approved
Wed 2026-12-16, and built by [its plan](../docs/plans/2026-12-16-sentry-plan.md) as units A
(the seams and settings), B1 (the sender) and B2 (the lines), with the join tests J1, J3, J4
and J5. Every item is built, Wed 2026-12-16, against the fake sender and a fake ingest only:
nothing has been sent to real Sentry, and what real Sentry does with what it receives is
believed until the calibration run (the plan's "The calibration run").

1. **Built: the settings** `PENGUIN_SENTRY_DSN`, `PENGUIN_SENTRY_REQUIRED`,
   `PENGUIN_SENTRY_LOG_FLUSH_S`, `PENGUIN_SENTRY_SLOW_S` and `PENGUIN_SENTRY_SUMMARY_S`
   ([Secrets and settings](#secrets-and-settings)).
2. **Built: the sender** ([The sender to Sentry](#the-sender-to-sentry)): the routing table
   with a row for every event, the gate, the limits in their one order, the line ceilings,
   the record of faults sent, the library started bare, the excepthooks, the exception fields
   on the lines that hold an exception, the incident on every line whose row can make an
   error, the printer connector's frames, and `python -m penguin_front sentry-test`.
3. **Built: the lines written for Sentry**
   ([The lines written for Sentry](#the-lines-written-for-sentry)): the accepted line, the
   lost slice job with its mark, sign-in failing, the failure check with `failing` in the
   report of the joints and the deploy check's reading of it
   ([Running hosted](#running-hosted)), the slow-request and summary lines, the early
   warnings, and the sweep's run lines.
4. **Built: the stop mark and the restart without a stop**
   ([Two front servers at once](#two-front-servers-at-once)).
5. **Built: the reader's two reports retired** (`errors`, `near-limit`) and its filters
   `--incident` and `--code` ([The log](#the-log), "Reading").
6. **Built: `GET /favicon.ico` and `GET /robots.txt`**
   ([Serving the wizard's pages](#serving-the-wizards-pages)).

Left, with no code to write: the calibration run, which sends the front server's test error
through `sentry-hosted-test` once the hosted service holds the DSN; and the slow-request
thresholds, moved after two weeks of summaries (the backlog entry "Slow-request thresholds
moved"). The rows of the events the other designs of
[what is left before other groups](../docs/plans/2026-12-15-before-other-groups.md) add
(a printer of a model not yet seen among them) come with those designs; the routing table's
test makes each one's build add its rows.

### Before other Onshape groups, stage 1

Planned in [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
from the designs [editing an Onshape group's configuration](../docs/specs/2026-12-15-editing-a-groups-configuration-design.md)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design.md),
and built Thu 2026-12-17 as its units 1A (the seams), 1F, 1H and 1P, joined by 1J. Shipped
Thu 2026-12-17. Every item is built against the fake slice service; the joined walks of
`together/` (`tests/test_walk.py`, `tests/test_browser_walk.py`) run the real front server and
the real slice service on the format 2 table, the `shape=new` read and the entries route, and
slice G-Flex PETG · Standard to the `filament_id` PMPE20 with `slice_submitted` naming G-Flex
PETG, Standard, `dgflex` and `dgflexstd`.

1. **Built: the configuration's format 2** ([The configuration](#the-configuration)): the
   built-in default of format 2, the differences' rules 1 to 12, the merge, the read with
   `shape=new` and `unusable`, the conversion of format 1 written once with `if_absent`
   (no log line of its own), the format 2 save with its repeat, limits, the slice service's
   check with no printer, `put_back` and `from_file`, the format 1 write refused by rule 2,
   `POST /api/configuration/file-preview` and `POST /api/profiles/check`.
2. **Built: the configuration's history** ([The configuration's history](#the-configurations-history)):
   heads, documents and the unusable copy, retention of 100, `configuration_history_failed`,
   the lines, PenguinSlicer's entries shown where they reached the Onshape group, held over the
   real merge, `record_printers` for stage 2, and the three routes.
3. **Built: the table's `format` passed on, the catalog's three pass-throughs and the routes
   kept for pages of before** ([The table of settings](#the-table-of-settings)), with the
   line `kept_route_request`.
4. **Built: the submit's two ids and the slice job's line** naming the configuration's
   filament, profile and Layers ([Submitting a plate configuration](#submitting-a-plate-configuration)).
5. **Built: the reports `sends`, with the configuration's names, and `kept-routes`**
   ([The log](#the-log), "Reading").
6. **Built: the copy command** `profile-to-default`
   ([A profile copied into the built-in default](#a-profile-copied-into-the-built-in-default)).
7. **Built: the codes** `front.configuration_file_invalid` and
   `front.configuration_save_unknown`, `front.configuration_invalid` a failure of the service,
   and the service's remedy "Tell PenguinSlicer developers what you were doing when it
   happened." ([Error reports](#error-reports)).

What the owner sees that changed: `--report sends` names the configuration's filament and
profile of each send; a G-Flex PETG plate's filament profile there reads "Generic PETG" where
it read "Polymaker G-Flex PETG" (the `filament_id` PMPE20 unchanged, so sends are unaffected);
filaments are listed by name, case folded; and `--report kept-routes` counts the requests of
pages of before for the retirement rule's 7 days. **Believed until production shows it:** the
first conversion in production, and whether the owner's Onshape group has a saved format 1
document at all ([A deploy, and rolling back](#a-deploy-and-rolling-back)). Several printers
for an Onshape group and `GET /api/printer` in `kept_routes.KEPT` are stage 2's (below); the
page's screens that save, put back and download are the wizard's, of stages 2 and 3.

### Before other Onshape groups, stage 2

Planned in [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
from the designs [several printers](../docs/specs/2026-12-15-several-printers-design-details.md)
and [other Bambu Lab models](../docs/specs/2026-12-15-other-bambu-models-design-details.md),
and built Thu 2026-12-17 as the front server's part of its units 2A (the seams), 2F (the
printer routes), 2M (the guide pages) and 2J1 (the joins with the real relay), joined by 2J2.
Shipped Sat 2026-12-19. Every item is built against the stand-in relay and through printer delivery's
real relay in the fast suite; the joined suite runs the real page, front server, relay and
printer connector against two simulated printers. None of it has met a real printer.

1. **Built: the routes of several printers**: `GET /api/printers` with `?slice=`, the six
   writes and the fetch of a printer's three values with `Cache-Control: no-store`, every
   `400` `front.bad_request` before the relay, and the send's `printer`
   ([Several printers: the front server's half](#several-printers-the-front-servers-half)).
2. **Built: the routes kept and retired**: `GET /api/printer` kept and counted as the kept
   route `printer_status` ([Routes kept for pages of before](#routes-kept-for-pages-of-before));
   `POST` and `DELETE /api/printer/pairing` answering `404` `front.no_such_request` after the
   sign-in and the Onshape group's checks.
3. **Built: the three values held out of the log and Sentry**: `serial`, a `values` object and
   the four new result words in the log function, a request's held values in every line of its
   thread (`SHORTEST_WITHHELD`, 4) and in Sentry's gate (`sentry.holding`)
   ([Running the relay](#running-the-relay-from-phase-5), "As built";
   [The log](#the-log), "A request's held values").
4. **Built: the connector's telemetry kept off standard output** but for the 21 events of
   `PRINTED_CONNECTOR_EVENTS`.
5. **Built: the history writer**, `history_writer` given as the relay's `history`, writing
   printer entries with `record_printers`
   ([The configuration's history](#the-configurations-history)).
6. **Built: `previous-key-connectors`** printing a printer connector record's name.
7. **Built: what the plate needs gains `printer_model`**, read from the sliced file's summary
   (`NEEDS_FIELDS`, `PRINTER_MODEL_CHARS`), so that the relay refuses a send of a plate sliced
   for another printer type with `delivery.plate_for_another_model`.
8. **Built: the page's lines of stage 2** (`printer_chosen`, `catalog_lost_shown`,
   `printer_type_none`, `printer_case_shown`'s `printer` and tenth case) and **Sentry's rows**
   for every new event of the relay's and the page's.
9. **Built: the documentation of other Bambu Lab models**, served since the user documentation
   as the documentation site's page `printer-models`, its models list held to printer
   delivery's family table by `tests/test_docs.py` ([The documentation site](#the-documentation-site)).
10. **Built: the stand-in relay's calls of several printers**, and the fast suite's printer
    tests moved to the new shapes (`tests/test_real_relay.py`,
    `tests/test_printer_connection_change.py`, `tests/test_previous_key_command.py`,
    `tests/test_two_front_servers.py`, `tests/test_printer_requests.py`).

What the owner sees that changed: `--report kept-routes` counts the requests of pages of before
to `GET /api/printer`, one every ten seconds from each such page until it reloads; the hosted
service's own output shows none of the printer connector's lines that may name a printer's IP
address or serial number, which are in the log bucket's files only; and `previous-key-connectors`
names each printer connector by its name. **Believed until production shows it:** every model
but the H2S; a printer connector as released meeting this relay across the deploy (shown only
against a copy of its code, `delivery/tests/test_previous_connector.py`).

### Before other Onshape groups, stage 3

Stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
brings the page's screens of filaments, profiles and the history, which call only routes stage 1
shipped. Built Sun 2026-12-20 as the front server's part of units 3A and 3J; shipped that day.

1. **Built: the page line `config_file_chosen`**, its three fields checked and its kind a note
   ([The page's reports about itself](#the-pages-reports-about-itself), unit 3A).
2. **Built: a date alone in `from_file.at`**, taken as the file of PenguinSlicer's own entry
   carries it ([Saving](#saving), unit 3J), with `tests/test_configuration_file.py` (that file
   taken, four malformed `at` refused).
3. **Joined: the History's round trip** through the real front server,
   `together/tests/test_browser_history.py`: a save from a filament's section, the entry in the
   real history list, its file downloaded under the name the page shows, and the file put back
   through the real preview and the save with `from_file`. Put back by an entry, the filament
   values and the profile check are held by this suite against the contract's examples only.
4. **Built: the page line `config_history_downloaded`** (the stage 3 review's fixes), its entry id
   checked and its kind a note ([The page's reports about itself](#the-pages-reports-about-itself)).

**Believed until production shows it:** the browser's file chooser and Download inside real
Onshape's panel. The chooser is read from `config_file_chosen` and a Download's press from
`config_history_downloaded` in the log's report `panel`; whether the file then reached the
user's computer only the user sees.

### The user documentation

[The user documentation's build plan](../docs/plans/2026-12-21-documentation-plan.md) (its design
[User documentation: design](../docs/specs/2026-12-21-documentation-design.md)) brings the
documentation site, the help icon and the help overlay. Built Mon 2026-12-21 as the front
server's part of its units `serving`, `check` and `join`; shipped that day.

1. **Built: the documentation site** ([The documentation site](#the-documentation-site)):
   `docs.py` with the routes, the headers, the ETag, the hash rule for assets, the missing page,
   the lines and their hourly limit and the per-process read; `guides.py` as the four
   redirects; `app.py`'s per-application read of the old guide pages removed, with
   `scripts/render_guide.py`, `src/penguin_front/guide_pages/`, `tests/test_guides.py` and
   `tests/test_guide_models.py` (their tests folded into `tests/test_docs.py`).
2. **Built: the help lines** with their own limit
   ([The page's reports about itself](#the-pages-reports-about-itself)).
3. **Built: `docs` among the slow-request prefixes and the three lines routed nowhere** in
   Sentry's table.
4. **Built: the deploy check's step `docs`** ([Running hosted](#running-hosted)).
5. **Built: the documentation check in the fast suite**, `tests/test_docs_check.py`, whole and
   its self-test, with the render check beside them.
6. **Joined: a help link to its page**, `together/tests/test_browser_docs.py`, on the shared
   servers: the built wizard's help link from the Parts step's help text
   (`/docs/parts-step?from=help`) opens a new tab; the page carries the page policy; the browser
   fetches and applies the stylesheet and draws both pictures under their hashed names, with no
   console error; and the front server prints `docs_page` with `page` `parts-step` and `from`
   `help` (the printed line, since the shared front server writes its log folder only at its
   flush or its stop). Only a real browser against the real front server shows the policy at
   work.

The front suite's time: 55.3 s before the unit `serving` and 52.0 s to 53.9 s after on a quieter
machine (5,020 and 5,248 tests), within the run-to-run noise of about 15 s; 58.4 s for 5,252
tests on the merged branch, 84 lines printed.

**Believed until production shows it:** the help overlay's link opening its new tab from inside
real Onshape's panel. Its first use shows in the log: `screen_help_opened` with `in_onshape`
true, then `screen_help_link_followed` for that help id, then `docs_page` for its page with
`from` `help` (`make -C front log ARGS="--report panel --since 2h"`, and
`--event docs_page`). Cloudflare's keeping of the assets is believed to follow their headers;
the hash rule keeps a wrong file from being kept either way.

### Choosing a printer

The front server's half of [the plan of Fri 2027-01-01](../docs/plans/2027-01-01-printer-choice-plan.md),
built that day against the stand-ins, not yet shipped:

1. **Built: Only me, `configurations` and `last_printer`** in `/api/me`, and the groups read
   again after 30 days ([Groups and the current group](#groups-and-the-current-group)).
2. **Built: `GET /api/configurations`, `configurations=all` and the move**
   ([Several printers](#several-printers-the-front-servers-half)).
3. **Built: a sliced file sent from any of the user's configurations**, kept by `sent_under`
   ([Running the relay](#running-the-relay-from-phase-5)).

### In no phase

Permissions inside an Onshape group; the different kind of server for many connections; and
something outside the host that watches the service.
