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
below says which phase builds it. The sections headed "To be built", under
[The requests at a glance](#the-requests-at-a-glance) and at the end of
[The printer, from phase 5](#the-printer-from-phase-5), fix shapes that no component builds
yet ([shapes not yet built](README.md#shapes-not-yet-built)); everything else describes the
code as built.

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
- [The front server's error reports](#the-front-servers-error-reports)
- [Left open by the guides](#left-open-by-the-guides)

## The requests at a glance

Every path is on the front server's own address: hosted,
`https://penguinslicer.popcornpenguins.com`; on one machine, the local address the front
server is started on. Paths under `/api/` answer JSON; the others answer pages or files.

| Method | Path | For | Phase |
|---|---|---|---|
| `GET` | `/` | The wizard's page, or the start of a sign-in | 2 |
| `GET` | `/assets/<file>` | One file of the wizard's code, styles or fonts | 2 |
| `GET` | `/signin` | Start the trip to Onshape and back | 2 (development identity), 3 |
| `GET` | `/signin/callback` | Onshape's return from the trip | 3 |
| `POST` | `/api/signout` | End the sign-in, outside Onshape | 3 |
| `GET` | `/signed-out` | The plain page after signing out | 3 |
| `GET` | `/api/me` | The signed-in user and their groups | 2 |
| `GET` | `/api/configuration` | The current group's configuration | 2 |
| `PUT` | `/api/configuration` | Write the current group's configuration | 2 |
| `GET` | `/api/settings-table` | The table of settings, with the profile catalog's names | 2 |
| `POST` | `/api/parts` | Upload one part to be checked and kept | 2 |
| `POST` | `/api/slices` | Submit a plate configuration | 2 |
| `GET` | `/api/slices/<slice>` | What became of a slice job; also the fallback for its progress | 2 |
| `GET` | `/api/slices/<slice>/events` | The slice job's progress stream | 2 |
| `GET` | `/api/slices/<slice>/summary` | The sliced file's details: its summary and its expiry | 2 |
| `GET` | `/api/slices/<slice>/file` | The sliced file itself | 2 |
| `POST` | `/api/reports/failure` | A failure that happened only in the browser | 2 |
| `POST` | `/api/reports/drawing` | A summary of one use of a 3D view | 2 |
| `GET` | `/api/printer` | The current group's printer: its state and its last print | 5 |
| `POST` | `/api/printer/pairing` | Pair the printer by its pairing code | 5 |
| `DELETE` | `/api/printer/pairing` | Unpair the printer | 5 |
| `POST` | `/api/printer/deliveries` | Send a sliced file to the printer | 5 |
| `GET` | `/api/printer/deliveries/<delivery>` | A delivery job's latest progress report | 5 |
| `GET` | `/api/printer/deliveries/<delivery>/events` | A delivery job's progress stream | 5 |
| `POST` | `/api/printer/deliveries/<delivery>/cancel` | Cancel a send before the printer starts | 5 |
| `POST` | `/api/printer/deliveries/<delivery>/stop-following` | Give up a print nobody can hear, by its sender | 5 |
| `GET` | `/api/printer/mine` | The signed-in user's live delivery job and last print | 5 |

There is no request to cancel a slice job, and no request to read a user's groups again: the
front server reads them again itself
([Groups and the current group](../front/README.md#groups-and-the-current-group)).

The connector's own requests to the relay, and the connector's offer of a pairing code, are printer
delivery's and are not part of this contract
([printer delivery's guide](../delivery/README.md#how-a-group-and-a-connector-are-paired)).

### To be built: printer delivery after the first prints

Three requests fixed by
[the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md)
and not yet built: two of the front server's own
([The connector's file and its code](#the-connectors-file-and-its-code)), built in PR-4, and
the print stop ([`POST /api/printer/print-stop`](#post-apiprinterprint-stop--stop-a-print)),
built in PR-11, of
[the plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests).
The pull request that builds each moves its row into the table above.

| Method | Path | For | Phase |
|---|---|---|---|
| `GET` | `/connector.py` | The printer connector's one file, naming this front server's address; no sign-in | 5 |
| `GET` | `/connector/<wheel>` | The printer connector's code, one wheel, which `connector.py` fetches; no sign-in | 5 |
| `POST` | `/api/printer/print-stop` | Stop the print the printer is running, by any user of the group | 5 |

The first two begin `/connector`; the relay's routes for a connector's own requests begin
`/printer/connector/` ([the connector and the relay](connector-relay.md)), one segment apart,
and are not the page's.

## Rules for every request

These hold for every request and every answer below, and are not repeated under each.

### Signed in

Every request needs a signed-in user, except `/`, `/signin`, `/signin/callback`,
`/api/signout` and `/signed-out`, which each say what they do without one. The sign-in is the **cookie**, one
encrypted cookie the front server sets and the page's code never reads
([The cookie](../front/README.md#the-cookie-and-why-there-are-no-sessions)). An `/api/` or
`/assets/` request without a readable cookie in date is answered `401` with the error report
`front.not_signed_in`. That answer is what tells an open page to make the trip to Onshape
([Signing in](../wizard/README.md#signing-in)).

The cookie is named `penguinslicer`, `HttpOnly`, `Path=/`. Hosted it is `Secure;
SameSite=None`, the kind a browser sends to a page embedded in another site, so that the same
cookie serves Onshape's panel from phase 4; on one machine over plain HTTP it is
`SameSite=Lax` without `Secure`. A sign-in lasts thirty days from its last use: an answer to a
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
groups. The cookie lists as many of them as keep it under 3,800 bytes, in Onshape's order,
and always the first ([`GET /api/me`](#who-the-user-is)). A request that acts for a group and names none, or names one the cookie does not list,
is answered `403` with `front.group_not_allowed`, and the refusal is logged. On that answer the
page takes the first group of `/api/me` and says so
([A user in several groups](../wizard/README.md#a-user-in-several-groups-outside-onshape)).
Inside Onshape's panel, from phase 4, a group the cookie does not list first makes the front
server read the user's groups again ([Inside Onshape's panel](#inside-onshapes-panel)).

### The wizard's mark and the origin

Every request that changes something (every `POST`, `PUT` and `DELETE` below) carries the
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
Onshape's address alone (from phase 3; `'self'` on one machine), so no other site can show the
wizard in a frame; its whole value is under [The wizard's built files](#the-wizards-built-files).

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
page retries ([When the server is slow](../wizard/README.md#when-the-server-is-slow-or-cannot-be-reached)):
quietly for 20 seconds; from 20 seconds, the panel line says the server is being slow and the
browser is retrying, with a countdown to the next attempt and Retry now; the waits between
attempts double from one second to thirty; after 300 seconds in all, the panel line says the
server could not be reached, with Try again, which starts the 300 seconds afresh. Nothing of
the user's work is dropped.

**What the page retries quietly** (a **quiet retry**):

- an attempt that gets no answer in the time the builder sets, or whose connection fails;
- an answer without the header `X-PenguinSlicer-Version`, which is not the front server's (a
  proxy's error page, for one);
- an error report whose code is one of `front.slice_unreachable`,
  `front.state_bucket_unreachable`, `front.onshape_unreachable` (on an `/api/` request),
  `front.too_many_requests` and `front.unexpected`. An answer with a `Retry-After` header is not
  tried again before that many seconds have passed.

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
- serve a data contract in a format number the requesting page cannot read. A change that
  raises a format number (of the configuration or the table of settings) is served only to a
  page whose `X-PenguinSlicer-Page` names a version that reads it; an older page is answered in
  the format it reads;
- stop reading a cookie the previous front server set.

On its side the page fetches every file of its own code when it loads and nothing later by
name, so a deploy that replaces the page files cannot break a page already loaded.

The tests of the front server run the previous release's page against the new front server.

## The page files and the version

### `GET /` — the wizard's page

**For:** loading the wizard in a tab or, from phase 4, in Onshape's panel.

**Request.** No body. Any query string is kept through a sign-in. Inside Onshape's panel, from
phase 4, the address registered with the Onshape app carries `in=onshape` and Onshape's own
parameters (the document and element).

**Answers.**

| Status | When | Body |
|---|---|---|
| `200` | The browser is Safari, in a tab or in the panel, signed in or not | A plain page saying that PenguinSlicer needs Chrome, with none of the wizard's code (phase 3) |
| `200` | Signed in | The wizard's page: an HTML file naming its code and style files under `/assets/`, with its version in `<meta name="penguinslicer-version" content="…">` |
| `302` | Not signed in, outside Onshape's panel | To `/signin?return=<this path and query>`. In phase 2 the trip signs in the development identity at once |
| `200` | Not signed in, inside Onshape's panel (`in=onshape`, phase 4) | The **Connect page**: a plain page with the header's first line and one button, Connect, and none of the wizard's code ([Inside Onshape's panel](#inside-onshapes-panel)) |

The page answer is `Cache-Control: private, no-cache`: a browser may keep it but asks again on
every load, so a reload always finds the newest version, and no proxy keeps it.

**Signed in:** no, as above. **Group:** none. **Mark:** none (a `GET`). **Repeat:** safe,
changes nothing. **Phase:** 2; the Safari page 3; the Connect page 4.

### `GET /assets/<file>` — one file of the wizard

**For:** the files the wizard's page names: code, style sheets, fonts, pictures.

**Answers.** `200` with the file, its name carrying a hash of its contents, and
`Cache-Control: private, max-age=31536000, immutable`, since a file of that name never changes.
`401` `front.not_signed_in` without a sign-in, so that no browser without a signed-in user
receives the wizard's code. `404` `front.no_such_request` for a name this release does not have.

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
  the result as [`GET /`](#get---the-wizards-page). The page reads its version from that tag.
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
  again, the later waits doubling from it. Unset, as when hosted, no such tag is written.
- **Where the front server finds them.** The setting `PENGUIN_WIZARD_DIST`, the folder;
  unset, `wizard/dist/` of the checkout the front server runs from. A folder without
  `index.html` or without the placeholder stops the start with a log line naming the folder.
- **The version from a checkout.** A release build sets the version in the setting
  `PENGUIN_VERSION`, in the form of [The version on every answer](#the-version-on-every-answer).
  Unset, as when run from a checkout, the version is the moment the front server started, in
  UTC, then `-0000000`: `20261127T221405Z-0000000`. So each start on one machine is a newer
  version, and an open page reloads itself as it would after a deploy.
- **The content security policy.** Every page answer (`/`, the Connect page, the failed
  sign-in page, the Safari page and the signed-out page) carries exactly:

  ```
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; worker-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'
  ```

  with `frame-ancestors https://cad.onshape.com` in place of `'self'` from phase 3. So the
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
| `return` | no | The path, with its query, to come back to. It must start with a single `/`; anything else (another site, `//…`) is ignored and `/` used |
| `window` | no | `1` when the trip is made in the small window that the Connect button opens (phase 4) |

**Answers.**

| Status | When | Then |
|---|---|---|
| `302` | Hosted | To Onshape's approval page, with a random value of the front server's own making, which it also keeps in a short-lived cookie of its own for the callback to compare |
| `302` | Phase 2, the development identity on | The cookie of the development identity is set and the browser goes straight to `return`, with no call to Onshape ([The development identity](../front/README.md#the-development-identity)) |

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
| `200` | The same, in the small window (`window=1`) | A small page that tells its opener, by a message to the front server's own address only, `{"penguinslicer": "signed_in"}` ([examples/wizard-front/signin-window-signed-in.json](examples/wizard-front/signin-window-signed-in.json)), and closes itself |
| `401` | The user refused Onshape's request | The **failed sign-in page**, with `front.sign_in_refused` |
| `401` | The value is not the one sent out, or Onshape refused the code | The failed sign-in page, with `front.sign_in_failed` |
| `503` | Onshape did not answer | The failed sign-in page, with `front.onshape_unreachable` |

The **failed sign-in page** is a plain page served by the front server, since the wizard's
code cannot run without a sign-in: the header's first line, the error report's `message` and
`remedy`, and that the user's parts, layout and settings are kept in this browser, with one
button, **Sign in with Onshape**, a link to `/signin` with the same `return`
([Signing in](../wizard/README.md#signing-in)). In the small window the failed page instead
tells its opener `{"penguinslicer": "sign_in_failed", "report": <error report>}` and closes
itself; the panel shows the report's sentences in place of the step, with the Connect button.

**Repeat:** a callback is used once; a repeat of it finds its random value spent and answers
`front.sign_in_failed`, and Sign in with Onshape makes a new trip. **Phase:** 3; the window 4.

### Inside Onshape's panel

From phase 4 the page in Onshape's panel signs in through the **Connect** button: the first
time in a browser, or when the sign-in has run out, the panel shows Connect, which opens
`/signin?window=1&return=/` in a small window; the window makes the trip and closes itself
when its callback tells the opener the outcome
([The cookie inside Onshape's panel](../front/README.md#the-cookie-inside-onshapes-panel)).
On `signed_in` the Connect page reloads itself, or an open page goes on with the request that
was refused. The opener accepts a message only from the front server's own address.

Every request of a page in the panel carries:

| Header | Meaning |
|---|---|
| `X-PenguinSlicer-In: onshape` | The request comes from the page in Onshape's panel |
| `X-PenguinSlicer-Onshape-Document` | The id of the Onshape document the user has open |
| `X-PenguinSlicer-Onshape-User` | The Onshape user Onshape says is signed in, when Onshape tells the panel |
| `X-PenguinSlicer-Group` | The company of that document, when Onshape tells the panel |

- **A different person.** When `X-PenguinSlicer-Onshape-User` is not the user the cookie names,
  the request is answered `401` `front.not_signed_in`, as one that is not signed in. The page
  makes the trip by Connect; after it, `/api/me` names the new user and the page clears the
  previous user's stored work.
- **The group follows the document.** With `X-PenguinSlicer-In: onshape`, a current group the
  cookie does not list makes the front server read the user's groups again from Onshape with
  the tokens in the cookie, and write the fresh list into the cookie in the same answer; only
  then is the request accepted or answered `front.group_not_allowed`. Without the group
  header, the front server finds the company of `X-PenguinSlicer-Onshape-Document` from
  Onshape. What the browser says is never proof: it can cause a fresh read, and only
  Onshape's answer adds a group. Outside the panel nothing causes a fresh read.

Whether Onshape tells a panel the user and the company is not known until phase 4; the headers
are written so that either answer fits ([Left open by the guides](#left-open-by-the-guides)).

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
groups the others. The front server answers from the cookie, without calling Onshape
([Groups and the current group](../front/README.md#groups-and-the-current-group)).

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

See [examples/wizard-front/me.json](examples/wizard-front/me.json).

**Signed in:** yes. **Group:** none. **Repeat:** safe. **Phase:** 2.

## The configuration

### `GET /api/configuration` — read it

**For:** the current group's configuration, whole and always usable, when a page opens (and so
after every sign-in) and when the user presses the reload glyph
([Reading it and writing it](../front/README.md#reading-it-and-writing-it)).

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

**Signed in:** yes. **Group:** yes. **Repeat:** safe. **Phase:** 2.

### `PUT /api/configuration` — write it

**For:** the configuration's edit screens, which are in no phase yet. Built in phase 2, with
nothing in the wizard using it, to prove the conditional write early.

**Request.**

```json
{"based_on": "<revision from the read>", "configuration": { "format": 1, "...": "..." }}
```

`based_on` is the `revision` the edit started from, `null` for a group that had none. See
[examples/wizard-front/configuration-write-request.json](examples/wizard-front/configuration-write-request.json).

**Answers.**

| Status | When | Body |
|---|---|---|
| `200` | Written | `{"revision": "<new>", "source": "group", "name": "<the group's name>"}` |
| `409` | The saved document is no longer `based_on`: someone else changed it | `front.configuration_changed`. Nothing is written and nothing is merged |
| `422` | The document is invalid by [the configuration's rules](configuration.md#when-a-document-is-invalid) | `front.configuration_invalid`, whose sentence names the first rule broken |

The `200` answer: [examples/wizard-front/configuration-written.json](examples/wizard-front/configuration-written.json).

**Signed in:** yes. **Group:** yes. **Mark:** yes. **Repeat:** a write repeated because its
answer was lost finds `based_on` stale, since its own first attempt changed the document. The
front server recognises it: when the condition fails and the saved document is byte for byte
the one this request carries, the answer is `200` with the current `revision`. **Phase:** 2.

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
group. **Repeat:** safe. **Phase:** 2.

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
| `503` | **The busy answer:** one slice running and four waiting, no more may wait | `slice.busy`, "The slicer is busy, try again in a minute." | An amber message with Slice again; never retries by itself |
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
  page makes when it loads (the figure is the builder's). Past it the answer is `429`
  `front.too_many_reports`.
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
| `what` | yes | What failed: `part_not_drawable` (a part the slice service accepted and the page cannot draw), `storage_refused`, `storage_cleared`, `drawing_context_lost`, `layout_failed` (the layout code failing on a part), `page_failed` (the page's own code failing) |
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

Everything here is built in phase 5. The front server answers each request by calling the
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
- **A delivery job is its sender's.** Every request that names a delivery job
  (`/api/printer/deliveries/<delivery>`, and the three below it) answers `404`
  `front.delivery_unknown` for a delivery job sent by another user, one of another group, and
  one not known, the three answers alike in status and body. Other users of the group see the
  print through `GET /api/printer` only.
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
  | `POST /api/printer/deliveries` that is not a repeat, `POST …/cancel`, `POST …/stop-following` and `DELETE /api/printer/pairing`, together | 10 |
  | `POST /api/printer/pairing` answered with a wrong code | 10 |

  A progress stream counts toward the user's four progress streams, on slice jobs and
  delivery jobs together ([Progress streams](#progress-streams)), and not toward these. A page
  that asks for the printer's status every 10 seconds in each of four tabs uses 24 of its 120.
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
| `state` | string | One of the twelve states below |
| `name` | string or null | The printer's name as the printer itself reports it, sent by the connector when it offered its pairing code and kept in the paired-printer record; at most 64 characters; never empty (a printer that reports no name is named by its model, such as "Bambu Lab H2S"). `null` only with `no_printer` |
| `pairing` | string or null | `awaiting_connector` from the moment the code is typed until the connector has collected its token, then `complete`. `null` only with `no_printer` |
| `silent_for_s` | integer or null | With `offline` only: the seconds since the connector's last sync, or, with `silent_at_least` true, since the front server started. `null` in every other state |
| `silent_at_least` | boolean or null | With `offline` only: `true` when the front server has no recorded time of the connector's last sync (the connector went silent before the front server started, and its offline time was never written), so that `silent_for_s` is a lower bound ("Not heard from for at least 3 minutes."); `false` when `silent_for_s` is exact. `null` in every other state |
| `current` | object or null | The print going on now, below |
| `last_print` | object or null | The group's last delivery job that has ended, below |
| `connector` | object or null | `{"version": "1.1.0", "outdated": false}`: the version the connector sent with its last request (`"unknown"` when it sent none), kept for display and deciding nothing, and whether the relay lists an ability the connector did not list in that request (`X-PenguinSlicer-Abilities`). `null` while the relay has heard nothing from the connector since the front server started, and with `no_printer` |

**`state`.** The rules are tried in order; the first that holds decides.

| Order | `state` | When | The printer-status icon ([its guide](../wizard/README.md#the-printer-status-icon)) |
|---|---|---|---|
| 1 | `no_printer` | The current group has no paired-printer record | No printer |
| 2 | `not_heard_from` | A code was typed and the connector has not yet collected its token (`pairing` `awaiting_connector`); a record whose token is not collected within fifteen minutes of the typing is removed, and the state is then `no_printer` | The grey dot and "…" |
| 3 | `offline` | The connector's last sync is more than two minutes old; or the connector has not synced since the later of two moments, the collection of its token and the start of the front server, and that moment is more than two minutes ago | Offline |
| 4 | `not_heard_from` | The relay does not yet know the printer's status: the connector has not synced since that moment, or has synced without a status of the printer | The grey dot and "…" |
| 5 | `sending`, `starting`, `heating`, `printing` or `waiting_for_person` | A delivery job of the group has not ended: its stage decides, by the table below | Sending, Heating, Printing or Waiting |
| 6 | `unreachable` | The connector answers, but reports that it cannot reach the printer | Offline |
| 7 | `not_understood` | The connector reports a main state of the printer that printer delivery does not know | The grey dot and "?" |
| 8 | `printing`, `heating` or `waiting_for_person` | The printer reports a print going on that has no delivery job (started at its own screen): `waiting_for_person` when paused, `heating` while its stage is heating the bed or the nozzle, `printing` otherwise | Heating, Printing or Waiting |
| 9 | `failed` | The printer reports that its last print ended badly (failed or stopped at the printer) and nothing has started since | Failed |
| 10 | `free` | The printer reports no print, or that its last print finished | Free |

A delivery job's stage gives the state of rule 5:

| The delivery job's `stage` | `state` |
|---|---|
| `waiting_for_connector`, `waiting_for_printer`, `waiting_for_earlier_print`, `downloading`, `uploading` | `sending` |
| `starting`, `start_not_shown` | `starting` |
| `printing`, with `printer_stage` `heating_bed` or `heating_nozzle` | `heating` |
| `printing`, otherwise | `printing` |
| `waiting_for_person` | `waiting_for_person` |

A printer whose state is `failed` is free for a send: the printer cannot tell whether a person
has cleared the plate, and the Send step's reminder asks the user to look. A delivery job that
ends by Stop following, or that the relay gives up after a day without word, never makes the
state `failed`: the state is then whatever the connector next reports (rules 3, 4 and 6 to 10),
and how the print ended is in `last_print.ended`.

**`current`**, the print going on now, is not `null` in the states of rules 5 and 8, and in
the states of rules 3, 4, 6 and 7 when a delivery job of the group has not ended (a followed
print whose connector or printer has gone quiet, or a print being followed when the front
server restarted). It is `null` otherwise.

| Field | Type | Meaning |
|---|---|---|
| `from_penguinslicer` | boolean | `true` for a delivery job; `false` for a print started at the printer's own screen |
| `sender` | object or null | `{"name": "Alex Chen", "you": false}`: the sender's display name, and whether the sender is the signed-in user, decided by user key and never by name. `null` when `from_penguinslicer` is false |
| `description` | string or null | The one-line description of the plate, written by the front server ([The one-line description of a plate](#the-one-line-description-of-a-plate)). `null` when `from_penguinslicer` is false |
| `delivery` | string or null | The delivery job's id, to its sender only; `null` for every other user and for a print started at the printer |
| `sent_at` | string or null | When the send was accepted; `null` for a print started at the printer |
| `percent` | number or null | The printer's own percent done, 0 to 100; `null` before the print reports it, during `sending`, and after a restart of the front server until the connector's next sync |
| `sent_percent` | integer or null | With `sending` only, the share of the plate on its way: of the sliced file's bytes, the share the connector has uploaded to the printer so far, in whole percent rounded down, 0 to 100, from the bytes its delivery job's report names (`bytes_sent`, `bytes_total`) while it uploads. `null` while the delivery job waits or the connector fetches the file (nothing has reached the printer yet), from the start on, for a print started at the printer, and whenever the connector has not reported both figures. The same for every user of the group. No time is given for the rest of the upload, since nothing measures it |
| `layer`, `total_layers` | integer or null | The layer printing now and the layers in all, as the printer reports them; `null` when not reported |
| `remaining_min` | integer or null | The printer's own minutes left; `null` when not reported |
| `waiting_label` | string or null | With `waiting_for_person`: what the printer waits for, in words a user understands ("Paused: the filament ran out"); `null` otherwise |
| `at_the_printer` | string or null | With `waiting_for_person`: what to do at the printer ("Load new filament, then resume the print on the printer's screen."); `null` otherwise |
| `stale` | boolean | `true` when nothing fresh has been heard of the print for more than 40 seconds (at exactly 40 it is still fresh), and at once when the printer cannot be reached or its own reports no longer show a print they showed (the figures then being from the last report that showed it): the print has gone quiet ([A print that has gone quiet](../wizard/README.md#a-print-that-has-gone-quiet)). Always `false` for a print started at the printer |
| `stale_age_s` | integer or null | With `stale` true: the seconds since the last fresh word, as of this answer; `null` otherwise |

**`last_print`**, the group's latest delivery job that has ended, kept until a day after it
ended, or `null`. A later send of the group replaces it only when that delivery job ends. A
last print belongs to the pairing it was sent under: only a delivery job sent under the
pairing that holds now is named, so after an unpairing and a new pairing the earlier
pairing's last print is `null` here, for every page, whether or not it saw the unpairing.

| Field | Type | Meaning |
|---|---|---|
| `sender` | object | `{"name", "you"}`, as in `current` |
| `description` | string | The one-line description of the plate |
| `delivery` | string or null | The delivery job's id, to its sender only |
| `sent_at` | string | When the send was accepted |
| `ended_at` | string | When the delivery job ended |
| `ended` | string | How it ended: `done` (the printer reported the print finished); `failed` (it ended without a finished print, by a fault or a refusal at the printer, or without having started); `cancelled` (cancelled before the start); `stopped_following` (its sender stopped following it); `given_up` (the relay stopped following it after a day without word). The last two mean that how the print ended is not known |
| `error` | object or null | The [error report](error-report.md) with which it ended: present with `failed`, `stopped_following` and `given_up` (the last two always `delivery.outcome_unknown`); `null` with `done` and `cancelled` |
| `layer`, `total_layers` | integer or null | The last layer the printer reported for it, and the layers in all; `null` when the printer reported none |

Users of one group see each other's names and descriptions; nobody outside the group sees
either.

### `GET /api/printer` — the printer's status

**For:** the printer-status icon on every step, the printer details, the busy card and the
Send step ([The printer-status icon](../wizard/README.md#the-printer-status-icon)). The page
asks when it opens, every 10 seconds after while it is open, at once after each pairing,
unpairing and send, after a refusal of a send, and when a delivery job it follows ends.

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
print started at the printer's screen),
[printer-waiting-for-person.json](examples/wizard-front/printer-waiting-for-person.json)
(another user's print waiting for filament),
[printer-gone-quiet.json](examples/wizard-front/printer-gone-quiet.json) (offline, with a
followed print gone quiet),
[printer-offline-at-least.json](examples/wizard-front/printer-offline-at-least.json) (offline
since before a restart of the front server),
[printer-failed.json](examples/wizard-front/printer-failed.json) (the last print failed at
layer 51) and
[printer-not-followed.json](examples/wizard-front/printer-not-followed.json) (offline, after
the user stopped following a print).

`429` `delivery.rate_limited`, with `Retry-After`, when the user has made 120 of this request
and `GET /api/printer/mine` together in the minute
([printer-rate-limited.json](examples/wizard-front/printer-rate-limited.json), sent with
`Retry-After: 12`); the page asks again after the wait and shows nothing.

**Repeat:** safe. **Limit:** with `GET /api/printer/mine`, 120 a minute for each user.

### `POST /api/printer/pairing` — pair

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
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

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
| `429` | The user's limit of sends (4), or for a repeat the user's limit of status requests (3) | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) (sends), [printer-rate-limited.json](examples/wizard-front/printer-rate-limited.json) (a repeat) |

The order, whole: the front server's `400`, `404`, `409` and `410` (step 1); then the
repeat, `202` (step 3), or `429` past the status requests' limit; then the user's limit of
sends, `429`; then the relay's `409` refusals in the order the table lists them, from
`delivery.not_paired` to `delivery.job_in_flight` (step 4).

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
| `stage` | always | One of the nine stages below; a final report keeps the stage it ended in |
| `stage_label` | always | The stage in words, printer delivery's own; the page shows it under the print card's track and never acts on it |
| `fraction` | when known | How far through the whole delivery job, 0 to 1: the stages before the print take its first tenth (fetching 0 to 0.02, uploading 0.02 to 0.08, `starting` and `start_not_shown` 0.08 throughout, and `printing` at 0 percent 0.10) and the print's percent the rest; `1.0` on `done`; left out while waiting, when the printer reports no percent, and on `failed` and `cancelled` |
| `elapsed_s` | always | Seconds, to one decimal place, since the connector collected it; `0.0` while `queued` |
| `expected_s` | while `printing` with `remaining_min` | `elapsed_s` plus the printer's minutes left, to one decimal place |
| `sequence` | always | Rises by one with every report of the delivery job, within one front server process (see the stream's rule below) |
| `file` | always | The sliced file's name |
| `cancel_requested` | while a cancel is marked and has not taken effect | `true` |
| `bytes_sent`, `bytes_total` | while `downloading` or `uploading` | The bytes moved so far and in all |
| `waited_s` | while `start_not_shown` | Seconds since the start command, or since the start was allowed for a connector restarted since |
| `printer_stage`, `printer_stage_label` | while `printing` or `waiting_for_person`, and kept on the final report | What the printer reports it is doing, as a stable name (`heating_bed`, `heating_nozzle`, `leveling_bed`, `cleaning_nozzle`, `printing`, `paused_by_user` and the rest, `stage_<n>` for one printer delivery does not know) and in words |
| `percent`, `layer`, `total_layers`, `remaining_min` | each when the printer reports it, kept on the final report | The printer's own figures, passed as reported, never smoothed |
| `waiting_for`, `waiting_label`, `at_the_printer` | while `waiting_for_person` | What the printer waits for, as a stable name (`paused`, `paused_by_user`, `paused_filament_runout`, `paused_cover_open` and the rest of printer delivery's table) and in words, and what to do at the printer |
| `printer_error`, `printer_error_meaning` | while `waiting_for_person`, when the printer has set an error code | The printer's code, and its meaning where printer delivery knows it |
| `unrecognised` | when the printer reported a value printer delivery does not know | The value, for the log; the page never shows it |
| `stale`, `stale_age_s` | while nothing fresh has been heard for more than 40 seconds, and at once while the printer cannot be reached or its own reports no longer show a print they showed | `true`, and the seconds since the last fresh word, as of this report or answer |
| `error` | with `failed` | The [error report](error-report.md); `delivery.outcome_unknown` when the sender stopped following it or the relay gave it up |
| `failure_details` | with `failed`, when the printer itself reported the print failed (`error` `delivery.print_failed`) | A string of at most 300 characters, for a user to read under the failed print card's folded Details: what the printer reported of the fault, its own error code as a person reads it ("The printer reported error 0300 4002.", or that it gave none), and where to look for more ("The printer's screen shows the fault and its own help for it."). Printer delivery's own words from the printer's report alone: never a cause or a check printer delivery does not know. Left out on every other report, and on a failure the printer did not report (a fetch, an upload or a start that failed, a print stopped at the printer, a print that vanished, `delivery.outcome_unknown`). Kept on the final report, so a stream reopened, `GET /api/printer/deliveries/<delivery>` and `GET /api/printer/mine` carry it after a restart |
| `sliced_file_kept` | on a final report only, always present there | Named apart from a slice job's `sliced_file`, which is the sliced file's details and a different shape. Put in by printer delivery, from the front server's reckoning of the sliced file's keeping (the relay asks it through `sliced_files.expiry` of [the relay and its caller](relay-caller.md#the-sliced-files)), so the front server passes it on unchanged. `{"slice", "expires_at", "expires_in_s"}`: the slice job's id, the sliced file's new moment of expiry (two hours after this delivery job ended, or two hours after the slice ended if that is later) and the seconds from this answer to it, which the page counts on its own clock; `null` when the sliced file is no longer kept |

The nine stages, in the order a delivery job meets them; a delivery job may skip a stage, and
returns from `waiting_for_person` to `printing`:

| `stage` | `stage_label` | `state` | What is happening | Cancel |
|---|---|---|---|---|
| `waiting_for_connector` | Waiting for the printer connector | `queued`, then `running` once collected | The connector has not collected it, or has just collected it | Cancelled at once while `queued`; marked once collected |
| `waiting_for_printer` | Waiting for the printer to answer | `running` | The connector waits for a whole, fresh report from the printer showing it free | Yes |
| `waiting_for_earlier_print` | Waiting for the printer to show that no earlier print is about to start | `running` | An earlier start command has not yet shown what became of it | Yes |
| `downloading` | Fetching the file | `running` | The connector fetches the sliced file | Yes |
| `uploading` | Sending the file to the printer | `running` | The connector uploads it to the printer | Yes |
| `starting` | Starting the print | `running` | The start was allowed; the start command and the wait for the printer to show the print | No |
| `start_not_shown` | The printer has the file and has not shown the print yet | `running` | The start command went a minute ago and the printer has not shown the print | No |
| `printing` | Printing | `running`, then `done` or `failed` | The printer's own reports | No |
| `waiting_for_person` | The printer is waiting for someone | `running` | The print is under way and waits for someone at the printer; never an end | No |

The labels are printer delivery's words from phase 5; a stage is never renamed once released,
from the first release, and a new one is added to this table in the commit that makes printer delivery send it. A
stage a page does not know is shown by its `stage_label` alone, under Sending.

Examples: [printer-delivery-printing.json](examples/wizard-front/printer-delivery-printing.json)
(printing, at layer 76 of 200),
[printer-delivery-done.json](examples/wizard-front/printer-delivery-done.json) (done, with
`sliced_file_kept`),
[printer-delivery-failed.json](examples/wizard-front/printer-delivery-failed.json) (failed at
layer 51 on the printer's fault, with `failure_details`), and the reports in
[printer-delivery-events.txt](examples/wizard-front/printer-delivery-events.txt).

#### `GET /api/printer/deliveries/<delivery>`

**For:** a page coming back to a delivery job whose id it holds, and a page that follows by
asking every two seconds where a stream cannot be had.

**Answers.** `200` `{"progress": <the delivery job's progress report>}`, with `sliced_file_kept`
when it is final ([printer-delivery-printing.json](examples/wizard-front/printer-delivery-printing.json),
[printer-delivery-done.json](examples/wizard-front/printer-delivery-done.json)). `404`
`front.delivery_unknown` for a delivery job of another user or group, or not known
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
| `404` | Not known, or not the user's | `front.delivery_unknown` | [printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

Neither `409` of the start says the print started; the page goes on following.

**Mark:** yes. **Repeat:** a cancel of a delivery job already cancelled answers `200` with its
final report, and one already marked answers `202` with its latest report, never
`delivery.already_finished`. **Limit:** with sends that are not repeats, stop-followings and
unpairing, 10 a minute for each user.

#### `POST /api/printer/deliveries/<delivery>/stop-following` — stop following

**For:** Stop following, offered to and accepted from the sender of the print only, for a
delivery job past the start whose report is stale ([Stop following](../delivery/README.md#stop-following)).

**Answers.**

| Status | When | Body | Example |
|---|---|---|---|
| `200` | Accepted: it ends `failed`, with `delivery.outcome_unknown`; or it had already ended so | `{"progress": <its final report, with sliced_file_kept>}` | [printer-stop-following.json](examples/wizard-front/printer-stop-following.json) |
| `409` | The printer still reports the print | `delivery.still_reporting`, `retryable` false | [printer-stop-following-refused.json](examples/wizard-front/printer-stop-following-refused.json) |
| `409` | Past the start, the printer answers and has not shown the print yet | `delivery.start_not_shown_yet`, `retryable` false | [printer-stop-following-start-not-shown-yet.json](examples/wizard-front/printer-stop-following-start-not-shown-yet.json) |
| `409` | The start was not yet allowed | `delivery.not_started`, `retryable` false, `action` `cancel` | [printer-stop-following-not-started.json](examples/wizard-front/printer-stop-following-not-started.json) |
| `409` | It ended otherwise | `delivery.already_finished`, `retryable` false | [printer-already-finished.json](examples/wizard-front/printer-already-finished.json) |
| `404` | Not known, or not the user's | `front.delivery_unknown` | [printer-delivery-unknown.json](examples/wizard-front/printer-delivery-unknown.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |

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
| `front.delivery_unknown` | `404` | a delivery job's requests | false | Asks `GET /api/printer/mine` and follows `live` when it uses the plate's slice job, else shows `last_print` when it does, else nothing |
| `front.too_many_streams` | `429` | a delivery job's stream | true | Follows by asking every two seconds; shows nothing |
| `delivery.rate_limited` | `429`, `Retry-After` | any | true | On pairing: the field and Pair off for the wait, with the sentence. On a status request or a delivery job's report: asks again after the wait, showing nothing. On a send, cancel, stop-following or unpairing: the sentence where the button is |
| `delivery.pairing_code_unknown` | `404` | pair | true | The sentence in red under the field; to a request it had sent before, asks `GET /api/printer` first and shows the success if a printer is now paired |
| `delivery.already_paired` | `409` | pair | false | The sentence in red under the field |
| `delivery.unpair_while_printing` | `409` | unpair | true | The sentence under the link, which stays off; asks `GET /api/printer` |
| `delivery.not_paired`, `delivery.connector_never_reported`, `delivery.connector_silent`, `delivery.no_printer_status`, `delivery.printer_unreachable`, `delivery.printer_state_unrecognised`, `delivery.printer_busy`, `delivery.printer_paused` | `409` | send | as listed above | The sentence in place of Send; never sent again by itself; asks `GET /api/printer` at once |
| `delivery.job_in_flight` | `409` | send | true | To a send it had sent before: asks `GET /api/printer/mine` and follows `live` when it uses the same slice job. Otherwise as the row above |
| `delivery.start_being_sent`, `delivery.cancel_too_late` | `409` | cancel | false | The sentence on the print card; Cancel sending goes; goes on following |
| `delivery.already_finished` | `409` | cancel, stop-following | false | Asks the delivery job's report and shows how it ended |
| `delivery.still_reporting`, `delivery.start_not_shown_yet` | `409` | stop-following | false | Stopping is refused; asks the delivery job's report and shows its figures |
| `delivery.not_started` | `409` | stop-following | false | Its `action` `cancel`: offers Cancel sending |
| `delivery.outcome_unknown` | (in a report) | a final `failed` report | false | The card goes; "Stopped following your print on Shop H2S. How it ended is not known." after the user's own Stop following, else the report's sentences; never shown as a failed print |
| Any other `delivery.*` | (in a report) | a final `failed` report | as given | The failure on the print card in its sentences, with the report's `failure_details` under the folded Details when it carries one; with `action` `slice_again`, Slice again; Send comes back for the same sliced plate while `sliced_file_kept` is not `null` |

### What a restart of the front server does

A restart closes every connection: a request in flight gets no answer and the page retries it
quietly, which the rules for repeating above make safe. Then:

| Request | In the seconds after a restart |
|---|---|
| `GET /api/printer` | The paired-printer record and the delivery jobs' records are in the state bucket, so `state` is never `no_printer` for a paired group. Until a connector's first sync, at most ten seconds plus up to ten of random wait after the front server answers again, its printer is `not_heard_from`, with `current` naming a delivery job that has not ended, its figures `null`; `last_print` is as before. A connector whose offline time was recorded before the restart is `offline` with `silent_at_least` false; one that went silent just before the restart is `not_heard_from` for two minutes, then `offline` with `silent_at_least` true and `silent_for_s` counted from the restart |
| `POST /api/printer/pairing` | Codes on offer are in the relay's memory and are lost: a code typed before the connector offers it again, within half a minute, is `404` `delivery.pairing_code_unknown`. A code typed just before the restart is already in its record; the connector collects its token at its next offer |
| `DELETE /api/printer/pairing` | As before the restart |
| `POST /api/printer/deliveries` | Refused `delivery.connector_never_reported` until the group's connector syncs, then as before |
| `GET /api/printer/deliveries/<delivery>` | The report from the delivery job's record: its state and stage, with the figures of the print left out until the connector's next sync; its `sequence` goes on from the record's |
| `…/events` | Every stream is closed; the page reopens it and takes its first report as current |
| `…/cancel` | A cancel is written to the record before it is answered; a delivery job the connector holds learns of it at the connector's next sync |
| `…/stop-following` | A delivery job past the start whose connector has not synced since the restart is stale once more than 40 seconds have passed since the restart, and may be stopped following from then |
| `GET /api/printer/mine` | From the records, as before the restart |

A delivery job's deadlines run on across a restart: the 3 minutes to be collected and the 15
from collection to the start are counted from the times its record holds. The day without word
after which the relay gives a print up starts again at a restart.

### What the wizard needs, and where it comes from

| The wizard needs | Request and field |
|---|---|
| Who sent a delivery job, with "(you)" for the user's own | `GET /api/printer`: `current.sender` and `last_print.sender` (`name`, `you`) |
| The plate's one-line description | `GET /api/printer`: `current.description`, `last_print.description` |
| When a print ended and, for a failure, its layer | `GET /api/printer`: `last_print.ended_at`, `last_print.ended`, `last_print.layer`, `last_print.total_layers`; the final report's `layer` and `total_layers`; `GET /api/printer/mine`: `last_print.ended_at` |
| Stop following accepted from the sender only | `POST /api/printer/deliveries/<delivery>/stop-following`, a delivery job's request and so its sender's only; the link offered when `current.delivery` is not `null` and `current.stale` is true |
| The printer's name as the printer reports it | `GET /api/printer`: `name` |
| The sliced file each delivery job used | The delivery job object's `slice`; the final report's `sliced_file_kept.slice` |
| The user's live delivery job and last print | `GET /api/printer/mine`: `live`, `last_print` |
| The time of a connector's last sync before it went offline | `GET /api/printer`: `silent_for_s`, `silent_at_least` |
| A print started at the printer's screen | `GET /api/printer`: `current.from_penguinslicer` false |
| How a print that is no longer followed ended | `GET /api/printer`: `last_print.ended` `stopped_following` or `given_up` |
| A connector too old | `GET /api/printer`: `connector.outdated` |
| When the sliced file expires after a print | The final report's `sliced_file_kept` |
| The share of a plate sent, while it is on its way | `GET /api/printer`: `current.sent_percent`; the sender's own print card also from its report's `bytes_sent` and `bytes_total` |
| A failed print's details, under the print card's folded Details | The final `failed` report's `failure_details` |

### To be built: printer delivery after the first prints

Fixed by [the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md)
and not yet built ([shapes not yet built](README.md#shapes-not-yet-built)). Each part names
the pull request of
[the plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests)
that builds it; that pull request moves its text into the body above and its examples under
[examples/wizard-front/](examples/wizard-front/README.md). Until then the body above holds,
and no component's test reads these examples, which are under
[examples/to-be-built/wizard-front/](examples/to-be-built/README.md).

#### The printer object: the nozzle, the filament sources and the verdict on a plate

Three fields join [the printer object](#the-printer-object), each always present, as every
field of it is. A **filament source** is a place the printer can draw filament from: the
external spool, or one slot of a unit of the AMS.

| Field | Type | Meaning | Built in |
|---|---|---|---|
| `nozzle` | object or null | `{"diameter_mm": <number or null>, "flow": "standard", "high_flow" or null}`: the nozzle as the printer reports it, the diameter in millimetres rounded to 0.01, each part `null` when the printer does not report it. `null` when the printer reported no nozzle, or the connector lacks the ability to pass on the printer's report | PR-13 |
| `filament_sources` | list or null | Each filament source the printer reports, in the order the printer numbers them, the external spool first; each the object below. `null` when the printer reported none, or the connector lacks the ability to pass on the printer's report | PR-13 |
| `for_plate` | object or null | The relay's verdict on sending one sliced plate to this printer, below; only with `GET /api/printer?slice=<id>`, and `null` in every other answer that carries the printer object | PR-13 (`send_allowed`, `refusal`), PR-14 (`print_from`, `warnings`) |

**A filament source.**

| Field | Type | Meaning |
|---|---|---|
| `place` | object | Where it is: `{"kind": "external"}`, or `{"kind": "ams", "unit": 0, "slot": 2}`, the unit and the slot numbered as the printer numbers them (an AMS HT unit is one of 128 to 135, with the one slot 0). A send names a source by its place |
| `material` | string or null | The filament's material as the printer reports it (`"PLA"`), at most 16 characters; `null` when not reported |
| `colour` | string or null | `#RRGGBB`; `null` when the printer reports none or one of another form |
| `name` | string or null | The spool's name as the printer reports it (`"Bambu PLA Basic"`), at most 40 characters; `null` when not reported |
| `identified` | boolean | Whether the printer identified the spool (read its tag), rather than taking what a person typed at its screen |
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
| `print_from` | object or null | The place of the source the relay preselects, among the choosable sources only: the source loaded in the nozzle if its material is the plate's; failing that, the first slot of the AMS whose material is the plate's; failing that, the external spool if its material is the plate's; failing that, `null`, and the page's Send waits for a choice. Two materials match when equal after trimming and upper-casing (`"PETG"` and `"PETG-CF"` do not). `null` also when `filament_sources` is `null` |
| `send_allowed` | boolean | Whether the relay would accept a send of this plate as far as the nozzle goes; `false` exactly when `refusal` is not `null` |
| `refusal` | object or null | The [error report](error-report.md) a send of this plate would be refused with, `delivery.nozzle_mismatch`, the same report the send answers; `null` when the nozzle allows it. Whatever of the nozzle the printer does not report, or the plate does not need, is not checked |
| `warnings` | list | `[{"place": <a place>, "message": <the relay's sentence>}]`, one for each choosable source whose material differs from the plate's ("This spool is PLA; the plate was sliced for PETG.") or that the printer has not identified ("The printer has not identified this spool; the plate was sliced for PETG."), the first sentence when both hold; empty when there is none. The page shows the warning of the source chosen. A warning never refuses a send |

The rules are the relay's alone; the page shows them and decides nothing.

**`connector.outdated`** (PR-3) is `true` when the relay lists an ability the connector did
not list in its last request, and `false` when it listed them all; `version` decides
nothing. A connector that lists no ability, as a connector of the previous version does, is
outdated by this rule whatever its version, `"unknown"` included.

Examples: [printer-free-with-sources.json](examples/to-be-built/wizard-front/printer-free-with-sources.json)
(free, with a nozzle and the external spool and an AMS of four slots, one empty),
[printer-free-for-plate.json](examples/to-be-built/wizard-front/printer-free-for-plate.json)
(the same, asked with a sliced plate: a slot preselected and a warning on another), and
[printer-free-for-plate-nozzle-refused.json](examples/to-be-built/wizard-front/printer-free-for-plate-nozzle-refused.json)
(the printer reports a standard nozzle and the plate was sliced for a high-flow one).
Each shows the printer object as PR-14 gives it, with a connector able to start from a
chosen source. PR-13 moves a copy of each over the as-built examples and leaves these in
place: in its copies `for_plate.print_from` is `null`, `warnings` is `[]`, and, since no
connector can start from a chosen source before PR-14, every source but the external spool
has `choosable` false with the reason "The printer connector cannot start a print from this
unit.". PR-14 moves these over its copies as shown here and deletes them.

#### `GET /api/printer?slice=<id>` — the printer's status, for a plate

Built in PR-13. The page's Send step, with a sliced plate, asks `GET /api/printer` with the
query parameter `slice`, the slice job's id. The front server finds the slice job's sliced
file among the signed-in user's in the current group, as a send does (step 1 of the send),
and hands the relay what the plate needs, from the sliced file's summary
([the sliced file](sliced-file.md#to-be-built-printer-delivery-after-the-first-prints)). The
answer is `{"printer": <the printer object>}` with `for_plate` the relay's verdict. Without
`slice`, or with a slice job not found, not the user's, not of the current group, not
finished or past its keeping, the answer is as without it, `for_plate` `null`: never a
refusal of the status. A sliced file whose summary says nothing of what the plate needs (one
sliced before PR-13) gets a verdict that allows the send and preselects nothing. The request
is counted as any status request (120 a minute with `GET /api/printer/mine`) and is answered
`429` as `GET /api/printer` is.

#### The send names its filament source, and is refused for the nozzle

The request becomes `{"slice": "<slice job id>", "print_from": <a place>}`
([printer-send-request.json](examples/wizard-front/printer-send-request.json) keeps the
older form, which stays valid). `print_from` left out is the external spool, which is what a
page of the previous version sends. `print_from` is exactly `{"kind": "external"}`, or
exactly the keys `kind` (`"ams"`), `unit` and `slot`, each of `unit` and `slot` a JSON
integer that is not a boolean; any other key, type or value of `kind`, and `null`, is `400`
`front.bad_request` and never reaches the relay (PR-14), so the relay stores only a place of
one of those two forms. A connector that
lacks the ability to start from a chosen source is not given `print_from`, and prints from
the external spool; a send to it naming any other source is refused
`delivery.filament_source_unnamable` (the `choosable` row above), so the Send step never
says one source while the printer draws from another.

Four new `409` refusals, checked after the present ones, in this order, after
`delivery.job_in_flight`:

| Status | When | Body | Example | Built in |
|---|---|---|---|---|
| `409` | The printer reports a nozzle whose diameter or flow differs from the one the plate was sliced for, the sentence naming both | `delivery.nozzle_mismatch`, `retryable` false | [`printer-send-nozzle-mismatch.json`](examples/to-be-built/wizard-front/printer-send-nozzle-mismatch.json) | PR-13 |
| `409` | The printer no longer reports the source `print_from` names | `delivery.filament_source_gone`, `retryable` false | [`printer-send-filament-source-gone.json`](examples/to-be-built/wizard-front/printer-send-filament-source-gone.json) | PR-14 |
| `409` | The source `print_from` names holds no spool | `delivery.filament_source_empty`, `retryable` true | [`printer-send-filament-source-empty.json`](examples/to-be-built/wizard-front/printer-send-filament-source-empty.json) | PR-14 |
| `409` | The source `print_from` names is in a kind of unit the start command cannot name, or is not the external spool and the connector lacks the ability to start from a chosen source | `delivery.filament_source_unnamable`, `retryable` false | [`printer-send-filament-source-unnamable.json`](examples/to-be-built/wizard-front/printer-send-filament-source-unnamable.json) | PR-14 |

A send whose source carries a warning is accepted: a warning never refuses. On each of the
four the page does as on the send's other refusals: the sentence in place of Send, never sent
again by itself, and `GET /api/printer` asked at once.

#### Two failures of a delivery job

| Code | In | Example | Built in |
|---|---|---|---|
| `delivery.filament_source_empty_at_start` | A final `failed` report, at the stage `starting`: when the printer connector was about to start the print, the chosen slot held no spool, so it started nothing and removed the file it had sent. `retryable` true | [`printer-delivery-filament-source-empty-at-start.json`](examples/to-be-built/wizard-front/printer-delivery-filament-source-empty-at-start.json) | PR-14 |
| `delivery.upload_failed` | A final `failed` report, at the stage `uploading`, as today; its sentence now says the printer's storage may be full. `retryable` true | [`printer-delivery-upload-failed.json`](examples/to-be-built/wizard-front/printer-delivery-upload-failed.json) | PR-10 |

The page shows each as it shows any other `delivery.*` failure in a report.

#### Asking every second after a pairing

Built in PR-4. After a `201` to `POST /api/printer/pairing`, and after the lost-answer
recovery that finds a printer paired, the tab that paired asks `GET /api/printer` every
second until `state` is no longer `not_heard_from`, for at most thirty seconds, and then goes
back to every 10 seconds. No other tab does so, and an unpairing or a refused code never
starts it. A `429` while asking so is waited out and shows nothing. The limit's sentence
under [Rules for every printer request](#rules-for-every-printer-request) then reads: a page
that asks every 10 seconds in each of four tabs uses 24 of its 120 in a minute, and the tab
that has just paired adds at most 30 in that minute, 54 of 120 in all.

#### The connector's file and its code

Built in PR-4. Both requests are offered only when the front server runs a relay; without
one each is `404` `front.no_such_request`, as any path not offered. Neither needs a sign-in, a
group or the wizard's mark, and neither is limited (each answer is a file held in memory).
Both carry `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`, and `HEAD` is
answered as `GET` without the body.

- **`GET /connector.py`** answers `200` with the printer connector's one file,
  `Content-Type: text/x-python; charset=utf-8` and `Content-Disposition: attachment;
  filename="connector.py"`. The file names the front server's own address, the setting
  `PENGUIN_BASE_URL`, never anything of the request. It is answered only when that setting
  was set and the request came to that address (its `Host` is the setting's host and port, a
  scheme's own port counting as given; the header is compared and never written). Otherwise
  the answer is `409` with `Content-Type: text/plain; charset=utf-8` and one sentence that
  names the setting: "This PenguinSlicer has not been told its own address, so it cannot hand
  out the printer connector. Set PENGUIN_BASE_URL to the address this page was opened at and
  start it again." It is a plain sentence and not an error report because a person reads it
  in a browser's download or in the file `uv` was asked to run.
- **`GET /connector/<wheel>`** answers `200` with the printer connector's code, one wheel
  packed at the front server's start, `Content-Type: application/octet-stream`. `<wheel>`
  is the one name `penguin_delivery_connector-1.1.0-py3-none-any.whl`, which every
  `connector.py` names; any other name under `/connector/` is `404` `front.no_such_request`.

#### A delivery job is its group's

Built in PR-10. Every user of the group may follow, cancel and stop following any delivery
job of the group: there are no permissions inside a group
([the design's Security](../docs/specs/2026-12-03-printer-after-first-prints-design.md#security)).
So, in place of "A delivery job is its sender's" under
[Rules for every printer request](#rules-for-every-printer-request):

- `current.delivery` and `last_print.delivery` carry the delivery job's id for every user of
  the group, not to its sender only; each is `null` only for a print not sent from
  PenguinSlicer.
- Every request that names a delivery job (`/api/printer/deliveries/<delivery>`, the three
  below it, and the print stop below) answers any user of the group. It answers `404`
  `front.delivery_unknown` for a delivery job of another group and for one not known, the two
  alike in status and body; its `detail` reads "no delivery job `<id>` in group `<group>`"
  ([`printer-delivery-unknown.json`](examples/to-be-built/wizard-front/printer-delivery-unknown.json)).
- Stop following is offered to, and accepted from, any user of the group.
- `GET /api/printer/mine` stays the signed-in user's own.

A user who did not send the print sees its card where the busy card was, drawn from
`current` at each status answer, with the same one button as the sender
([`printer-printing-anothers.json`](examples/to-be-built/wizard-front/printer-printing-anothers.json):
another user's print, as every user of the group sees it). PR-9 moves a copy of it over the
as-built examples and leaves it in place: in its copy `current.delivery` is `null`, and
`last_print` has neither `stopped_by` nor `printer_fault`. PR-10 moves it over its copy as
shown here and deletes it.

#### The print going on now: its figures, its stages and the printer's fault

Built in PR-9. [`current`](#the-printer-object) changes so:

| Field | Type | Meaning |
|---|---|---|
| `percent`, `layer`, `total_layers`, `remaining_min` | number or null | Each `null` until the relay holds it to be this print's, then the printer's own figure for the rest of the print. The relay keeps the first percent and layer it reads after the start was allowed (for a print not sent from PenguinSlicer, when it first sees the print), and a figure is this print's once the percent is above zero and differs from that first percent, or the layer is at least 1, below the layer count and differs from that first layer. So the layer, layer count, percent and minutes a previous print left on the printer are never shown as this print's. `remaining_min` stays while the print waits for a person |
| `printer_stages_seen` | list of strings | The stable names of the printer's stages this print has passed (`heating_bed`, `leveling_bed`, `heating_nozzle`, `printing` and the rest of the relay's table), in the order first seen; a stage the relay's table does not list is never in it. Empty before the first. The same for every user of the group |
| `printer_fault` | object or null | With `waiting_for_person`, the fault the printer waits on, below; `null` otherwise |
| `at_the_printer` | string or null | With `waiting_for_person`, the relay's one fixed sentence: "Fix the error showing on the printer's screen, then resume the print from the printer's screen. To stop the print instead, press Stop print.", without its last sentence when `stop_offered` is `false`; `null` otherwise |
| `waiting_label` | | Goes: the fault is said by `printer_fault`, and the wait is never joined to a stage's name |

**A fault**, `printer_fault`, wherever it is carried:
`{"code": "0500-8061", "message": <the printer's sentence> or null, "kind": "print_error" or "health"}`.

| Field | Type | Meaning |
|---|---|---|
| `code` | string | The fault's key as the printer reports it, in capital hexadecimal digits shown in groups of four joined by hyphens: eight digits for an error of the print (`0500-8061`), sixteen for a health report (`0300-1200-0002-0001`) |
| `message` | string or null | The printer's own sentence for that code, from the relay's table for the printer's model, which Orca ships ("No print plate detected. Please make sure it is placed correctly."); `null` when the table does not hold the code, holds it with no sentence, or no table serves the printer's model. A page quotes it, marked as the printer's, and shows it as its characters, never as markup |
| `kind` | string | `print_error` for the printer's error of the print, `health` for a health report. With both standing, the error of the print is the one given; of several health reports, the most serious |

The waiting card shows the printer's sentence quoted with its code, or the code alone when
`message` is `null`, then `at_the_printer`, and no expected finish. A connector that does not
pass on the printer's report (a connector of the previous version) is shown as it reports:
its figures as it gives them, no stages, and no sentence of the fault, only its code.

Examples: [`printer-waiting-for-person.json`](examples/to-be-built/wizard-front/printer-waiting-for-person.json)
(the user's own print waiting at its start because the plate is not in place: its figures
not yet this print's) and
[`printer-busy-at-the-printer.json`](examples/to-be-built/wizard-front/printer-busy-at-the-printer.json)
(a print started at the printer's screen, its figures this print's).

#### Stopping a print

Built in PR-11. From the moment Send is pressed until the print ends, the card offers one of
Cancel sending, until the relay has allowed the start, and Stop print after. Any user of the
group may stop any print the printer is running, whoever sent it and wherever it was started.
Three fields join `current`:

| Field | Type | Meaning |
|---|---|---|
| `print` | string or null | The id a print stop names: the delivery job's id for a print sent from PenguinSlicer; for a print started at the printer, the id of the connector's watch of it, `w` and sixteen lowercase hexadecimal digits, a new one after every break in the watch. `null` for a print started at the printer while the connector reports no watch of it (a connector without the ability to stop a print, or none yet after a restart of the front server). The page treats it as opaque |
| `stop_offered` | boolean | `true` when the connector listed the ability to stop a print in its last request and the print's start has been allowed (for a print started at the printer, when `print` is not `null`); `false` otherwise. The page offers Stop print exactly when it is `true` |
| `print_stop` | object or null | The group's print stop of this print, below; `null` when there is none |

**A print stop**, `current.print_stop`, and the same object in a delivery job's progress
report:

| Field | Type | Meaning |
|---|---|---|
| `state` | string | `asked` (written, not yet given to the connector), `given` (given to the connector in a sync's answer), `sent` (the connector said it told the printer to stop), `lapsed` (the connector did not tell the printer within a minute of the asking), `not_stopped` (the printer still showed the print thirty seconds after it was told) |
| `by` | object | `{"name": "Sam Rivera", "you": true}`: who asked, and whether it was the signed-in user, decided by user key |
| `asked_at` | string | When it was asked |
| `error` | object or null | With `lapsed`, the [error report](error-report.md) `delivery.print_stop_lapsed`, "The print could not be stopped from here." and "Stop it at the printer's screen."; with `not_stopped`, `delivery.printer_did_not_stop`, "The printer did not stop." and "Stop the print at the printer's screen."; `null` otherwise. Both `retryable` true |

While a print stop is `asked`, `given` or `sent` the page shows that it is stopping and offers
no second press. After `lapsed` or `not_stopped` it shows the report's sentences and offers
Stop print again; pressing it makes a new print stop. When the print ends, however it ends,
the print stop is gone and `print_stop` is `null`. A print that finishes before it is stopped
ends `done`.

Examples: [`printer-print-stop-lapsed.json`](examples/to-be-built/wizard-front/printer-print-stop-lapsed.json)
and [`printer-print-stop-not-stopped.json`](examples/to-be-built/wizard-front/printer-print-stop-not-stopped.json).

#### `POST /api/printer/print-stop` — stop a print

Built in PR-11. **For:** Stop print on the print card, after the card's question ("Stop Alex
Chen's print of 2 instances of Pulley v3? This cannot be undone.").

**Request.** `{"print": "<current.print>"}`. A body that is not a JSON object, or whose
`print` is missing or not a string, is `400` `front.bad_request` and never reaches the relay.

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
| `202` | Accepted, or a print stop of this print is already `asked`, `given` or `sent` | `{"printer": <the printer object>}`, its `current.print_stop` the print stop | [`printer-print-stop-accepted.json`](examples/to-be-built/wizard-front/printer-print-stop-accepted.json) |
| `429` | The user's limit of sends that are not repeats, cancels, stop-followings, print stops and unpairings | `delivery.rate_limited`, with `Retry-After`, its sentence naming the wait | [printer-change-rate-limited.json](examples/wizard-front/printer-change-rate-limited.json) |
| `404` | `print` is neither a watch's id nor a delivery job of the current group | `front.delivery_unknown` | [`printer-delivery-unknown.json`](examples/to-be-built/wizard-front/printer-delivery-unknown.json) |
| `409` | `print` names a delivery job of the group that has ended | `delivery.already_finished`, `retryable` false | [`printer-print-stop-already-finished.json`](examples/to-be-built/wizard-front/printer-print-stop-already-finished.json) |
| `409` | Nothing is printing: `current` is `null`, or `print` is a watch's id other than the watch the relay holds for the printer | `delivery.nothing_printing`, `retryable` false | [`printer-print-stop-nothing-printing.json`](examples/to-be-built/wizard-front/printer-print-stop-nothing-printing.json) |
| `409` | `print` names a delivery job of the group whose start the relay has not yet allowed | `delivery.not_started`, `retryable` false, `action` `cancel` | [printer-stop-following-not-started.json](examples/wizard-front/printer-stop-following-not-started.json) (its message reworded as below) |
| `409` | The connector did not list the ability to stop a print in its last request | `delivery.print_stop_unavailable`, `retryable` false | [`printer-print-stop-unavailable.json`](examples/to-be-built/wizard-front/printer-print-stop-unavailable.json) |
| `503` | The relay's store could not be written | `front.state_bucket_unreachable`, `retryable` true | [printer-state-bucket-unreachable.json](examples/wizard-front/printer-state-bucket-unreachable.json) |

A print stop asked while the connector is silent, restarted or cannot reach the printer is
accepted, and lapses after its minute. Two messages are reworded so that each fits every
request that answers it: `delivery.already_finished`'s reads "This print has already ended,
so there is nothing to cancel, stop or stop following.", and `delivery.not_started`'s "This
print has not been started on the printer yet, so it can still be cancelled." PR-11 writes
the new sentences into the as-built examples
[printer-already-finished.json](examples/wizard-front/printer-already-finished.json) and
[printer-stop-following-not-started.json](examples/wizard-front/printer-stop-following-not-started.json),
which the not_started row cites.

**Mark:** yes. **Repeat:** a press repeated while the print stop is live answers `202` with
the same one. **Limit:** counted with sends that are not repeats, cancels, stop-followings and
unpairing, 10 a minute for each user; the row of that limit under
[Rules for every printer request](#rules-for-every-printer-request) gains
`POST /api/printer/print-stop`.

#### A delivery job's progress report, its new fields

Fields of [a delivery job's progress report](#a-delivery-jobs-progress-report) that change.
As in every progress report, a field the report does not carry is left out, never `null`.

| Field | When | Meaning | Built in |
|---|---|---|---|
| `percent`, `layer`, `total_layers`, `remaining_min` | each once the relay holds it to be this print's, as `current`'s are, kept on the final report | The printer's own figures; left out before | PR-9 |
| `expected_s` | while `printing` with `remaining_min` | Left out while `remaining_min` is, and while `waiting_for_person` | PR-9 |
| `fraction` | while `printing`, left out while `percent` is; before the print, as built | The share of the whole delivery job, as built; while `printing` it is never computed from a percent not yet this print's | PR-9 |
| `printer_stage`, `printer_stage_label` | while `printing` or `waiting_for_person`, kept on the final report | Left out for a stage the relay's table does not list (no `stage_<n>`); the stage's number goes to the log | PR-9 |
| `printer_stages_seen` | while `printing` or `waiting_for_person`, kept on the final report | As `current.printer_stages_seen` | PR-9 |
| `printer_fault` | while `waiting_for_person`; always on a final report | The fault, as in `current`; on a final report the fault the print ended with, `null` when none (as for a job that ended before the print, or a stopped print) | PR-9 (waiting), PR-10 (final) |
| `at_the_printer` | while `waiting_for_person` | The relay's fixed sentence, as in `current` | PR-9 |
| `waiting_for`, `waiting_label`, `printer_error`, `printer_error_meaning` | | Go | PR-9 |
| `failure_details` | | Goes: a page shows `printer_fault` | PR-10 |
| `stopped_by` | on a final `cancelled` report of a print that was stopped | `{"kind": "user", "name", "you"}` for a print stop from PenguinSlicer, `you` decided by user key for each answer; `{"kind": "printer"}` for a stop at the printer's screen | PR-10 (`printer`), PR-11 (`user`) |
| `print_stop` | while the group's print stop names this delivery job | The print stop, as in `current` | PR-11 |

A stopped print's final report has `state` `cancelled`, which
[the progress report](progress-report.md) allows once the work has stopped, with
`stopped_by`, and never `cancel_reason`. So a page of the previous version shows it as a
cancel, and never meets a final state it does not know.

Examples: [`printer-delivery-printing.json`](examples/to-be-built/wizard-front/printer-delivery-printing.json)
(printing, its figures this print's),
[`printer-delivery-waiting.json`](examples/to-be-built/wizard-front/printer-delivery-waiting.json)
(waiting for a person, its figures not yet this print's),
[`printer-delivery-stopped-by-user.json`](examples/to-be-built/wizard-front/printer-delivery-stopped-by-user.json),
[`printer-delivery-stopped-at-printer.json`](examples/to-be-built/wizard-front/printer-delivery-stopped-at-printer.json),
[`printer-delivery-failed.json`](examples/to-be-built/wizard-front/printer-delivery-failed.json)
(failed on the printer's fault, a code its table does not hold) and
[`printer-delivery-ended-while-waiting.json`](examples/to-be-built/wizard-front/printer-delivery-ended-while-waiting.json).

#### How a print ended

Built in PR-10, the ending by a user in PR-11.

| What the relay sees | The final report | `last_print.ended` | Built in |
|---|---|---|---|
| The printer reports the print finished | `done` | `done` | as built |
| The print ended after the connector told the printer to stop it | `cancelled`, `stopped_by` `{"kind": "user", …}` | `stopped` | PR-11 |
| The print ended with a sign of a stop at the printer's screen (the printer's fault is one of the relay's cancelling codes). A cancelling code is the sign of the stop, not a fault: a stopped print's `printer_fault` is `null` | `cancelled`, `stopped_by` `{"kind": "printer"}` | `stopped` | PR-10 |
| The print ended while it waited for a person with a fault, with no sign of a stop | `failed`, `delivery.print_ended_while_waiting` ("The print ended while the printer was waiting for someone."), with `printer_fault` | `failed` | PR-10 |
| Any other bad ending of a print | `failed`, `delivery.print_failed`, whose message is now "The print failed.", with `printer_fault` | `failed` | PR-10 |

`delivery.print_stopped` goes. [`last_print`](#the-printer-object) gains:

| Field | Type | Meaning |
|---|---|---|
| `ended` | string | Gains `stopped`: the print was stopped, from PenguinSlicer or at the printer's screen |
| `stopped_by` | object or null | With `stopped`, who stopped it, as the final report's `stopped_by`; `null` otherwise |
| `error` | object or null | `null` with `stopped`, as with `done` and `cancelled` |
| `printer_fault` | object or null | The fault the print ended with, as the final report's; `null` when none, and `null` with `stopped`, a cancelling code being the sign of a stop and not a fault |

After a stop, from PenguinSlicer or at the printer, the printer's `state` is `free` (rule 9 of
`state` does not hold for a stopped print), as after a print that finished
([`printer-free-after-stop.json`](examples/to-be-built/wizard-front/printer-free-after-stop.json)).
The remedies of `delivery.start_being_sent` and `delivery.cancel_too_late` name Stop print:
"Look at the printer: if this print starts, press Stop print or stop it at the printer's
screen; if it does not, wait for this print's report to end before sending it again." and
"Press Stop print, or stop the print at the printer's screen, if it should not go on."

#### The codes, their new rows

In [The codes of the printer requests](#the-codes-of-the-printer-requests):

| Code | Status | On | `retryable` | The page | Built in |
|---|---|---|---|---|---|
| `delivery.nothing_printing` | `409` | print stop | false | The sentence on the print card; asks `GET /api/printer` | PR-11 |
| `delivery.already_finished` | `409` | cancel, stop-following, print stop | false | Asks the delivery job's report and shows how it ended | PR-11 (print stop) |
| `delivery.not_started` | `409` | stop-following, print stop | false | Its `action` `cancel`: offers Cancel sending | PR-11 (print stop) |
| `delivery.print_stop_unavailable` | `409` | print stop | false | The sentence on the print card; Stop print goes | PR-11 |
| `delivery.rate_limited` | `429`, `Retry-After` | print stop | true | The sentence where Stop print is | PR-11 |
| `front.delivery_unknown` | `404` | a delivery job's requests, print stop | false | As listed above | PR-10 |
| `delivery.print_stop_lapsed`, `delivery.printer_did_not_stop` | (in `print_stop.error`) | the printer's status, a delivery job's report | true | The sentences on the print card in amber; Stop print comes back | PR-11 |
| `delivery.print_failed` | (in a report) | a final `failed` report | true | "The print failed at 8:50 pm.", then the printer's sentence of `printer_fault` quoted; the layer reached, the stages seen and the fault's code under the folded Details | PR-10 |
| `delivery.print_ended_while_waiting` | (in a report) | a final `failed` report | true | A line that says the print ended while the printer waited, neither stopped nor failed, with the time, then the printer's sentence quoted; Details as above | PR-10 |
| Any other `delivery.*` | (in a report) | a final `failed` report | as given | As listed above, without `failure_details` | PR-10 |

A final `cancelled` report with `stopped_by` is shown as stopped ("Stopped by Sam Rivera at
8:50 pm.", "Stopped by you at 8:50 pm.", "Stopped at the printer at 8:50 pm."), never as
"Sending cancelled"; the wizard writes these lines in the browser's time.

#### What a restart of the front server does, its new rows

| Request | In the seconds after a restart | Built in |
|---|---|---|
| `POST /api/printer/print-stop` | A print stop is written to the paired-printer record before it is answered. One asked before the restart is given to the connector at its next sync, and its minute counts from when it was asked, across the restart. A connector's word that it told the printer, lost to the restart, is said again at its next sync | PR-11 |
| `GET /api/printer` | `current.print_stop` is read from the paired-printer record. For a print started at the printer, `print` is `null` and `stop_offered` `false` until the connector's next sync names its watch. A delivery job's figures already held to be this print's stay so, the marks being in its record, and are `null` until the connector's next sync brings them; a print started at the printer has no record, so its figures are withheld again until they are seen to change | PR-9, PR-11 |

#### What the wizard needs, its new rows

| The wizard needs | Request and field | Built in |
|---|---|---|
| The filament sources under "Print from", each with its material, colour, name and whether it can be chosen | `GET /api/printer?slice=<id>`: `filament_sources` | PR-14 |
| The source preselected, and the warnings to show | `GET /api/printer?slice=<id>`: `for_plate.print_from`, `for_plate.warnings` | PR-14 |
| Whether the nozzle allows Send, and the sentence when it does not | `GET /api/printer?slice=<id>`: `for_plate.send_allowed`, `for_plate.refusal` | PR-13 |
| The connector lacking an ability the relay has | `GET /api/printer`: `connector.outdated` | PR-3 |
| A print's figures, only once they are this print's, and "not known yet" before | `GET /api/printer`: `current.percent`, `current.layer`, `current.total_layers`, `current.remaining_min`, each `null` until then; a delivery job's report: the same fields and `expected_s`, left out until then | PR-9 |
| Which stages of the printer to tick | `GET /api/printer`: `current.printer_stages_seen`; a delivery job's report: `printer_stages_seen` | PR-9 |
| The printer's own words for the fault a print waits on, its code, and what to do at the printer | `GET /api/printer`: `current.printer_fault`, `current.at_the_printer`; a delivery job's report: `printer_fault`, `at_the_printer` | PR-9 |
| Every user's card for the print going on, and every user's Cancel sending and Stop following | `GET /api/printer`: `current.delivery`, for every user of the group | PR-10 |
| How a print ended, and who stopped it | `GET /api/printer`: `last_print.ended`, `last_print.stopped_by`, `last_print.printer_fault`; the final report's `state`, `stopped_by`, `printer_fault` and `error` | PR-10, PR-11 |
| The layer reached, the stages and the fault's code, under a print's folded Details | The final report's `layer`, `total_layers`, `printer_stages_seen` and `printer_fault.code` | PR-10 |
| Whether to offer Stop print, and the id to name | `GET /api/printer`: `current.stop_offered`, `current.print` | PR-11 |
| Who asked a print stop, whether it is still on its way, and why it did not stop the print | `GET /api/printer`: `current.print_stop`; a delivery job's report: `print_stop` | PR-11 |

#### The examples' keys

`python3 contracts/scripts/check_to_be_built.py` holds each example of this section that
carries the printer object or a delivery job's progress report to exactly the keys its row
lists, at its top and at each key path whose keys the row lists, no more and no fewer. The
error reports are held by that script to the error report's fields. Each example holds the
fields of the pull request its row in
[the examples' list](examples/to-be-built/README.md) names, and of the earlier ones, and no
field of a later one; a pull request whose tests hold the as-built examples adds its own
fields to them as it builds.

| Example | Keys |
|---|---|
| `wizard-front/printer-free-with-sources.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.nozzle`, `printer.filament_sources`, `printer.for_plate`, `printer.nozzle.diameter_mm`, `printer.nozzle.flow`, `printer.filament_sources[].place`, `printer.filament_sources[].material`, `printer.filament_sources[].colour`, `printer.filament_sources[].name`, `printer.filament_sources[].identified`, `printer.filament_sources[].loaded`, `printer.filament_sources[].empty`, `printer.filament_sources[].choosable`, `printer.filament_sources[].reason`, `printer.last_print.sender`, `printer.last_print.description`, `printer.last_print.delivery`, `printer.last_print.sent_at`, `printer.last_print.ended_at`, `printer.last_print.ended`, `printer.last_print.stopped_by`, `printer.last_print.error`, `printer.last_print.printer_fault`, `printer.last_print.layer`, `printer.last_print.total_layers` |
| `wizard-front/printer-free-for-plate.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.nozzle`, `printer.filament_sources`, `printer.for_plate`, `printer.nozzle.diameter_mm`, `printer.nozzle.flow`, `printer.filament_sources[].place`, `printer.filament_sources[].material`, `printer.filament_sources[].colour`, `printer.filament_sources[].name`, `printer.filament_sources[].identified`, `printer.filament_sources[].loaded`, `printer.filament_sources[].empty`, `printer.filament_sources[].choosable`, `printer.filament_sources[].reason`, `printer.for_plate.print_from`, `printer.for_plate.send_allowed`, `printer.for_plate.refusal`, `printer.for_plate.warnings`, `printer.for_plate.warnings[].place`, `printer.for_plate.warnings[].message`, `printer.last_print.sender`, `printer.last_print.description`, `printer.last_print.delivery`, `printer.last_print.sent_at`, `printer.last_print.ended_at`, `printer.last_print.ended`, `printer.last_print.stopped_by`, `printer.last_print.error`, `printer.last_print.printer_fault`, `printer.last_print.layer`, `printer.last_print.total_layers` |
| `wizard-front/printer-free-for-plate-nozzle-refused.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.nozzle`, `printer.filament_sources`, `printer.for_plate`, `printer.nozzle.diameter_mm`, `printer.nozzle.flow`, `printer.filament_sources[].place`, `printer.filament_sources[].material`, `printer.filament_sources[].colour`, `printer.filament_sources[].name`, `printer.filament_sources[].identified`, `printer.filament_sources[].loaded`, `printer.filament_sources[].empty`, `printer.filament_sources[].choosable`, `printer.filament_sources[].reason`, `printer.for_plate.print_from`, `printer.for_plate.send_allowed`, `printer.for_plate.refusal`, `printer.for_plate.warnings` |
| `wizard-front/printer-printing-anothers.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s`, `printer.current.sender.name`, `printer.current.sender.you`, `printer.last_print.sender`, `printer.last_print.description`, `printer.last_print.delivery`, `printer.last_print.sent_at`, `printer.last_print.ended_at`, `printer.last_print.ended`, `printer.last_print.stopped_by`, `printer.last_print.error`, `printer.last_print.printer_fault`, `printer.last_print.layer`, `printer.last_print.total_layers` |
| `wizard-front/printer-busy-at-the-printer.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s` |
| `wizard-front/printer-waiting-for-person.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s`, `printer.current.printer_fault.code`, `printer.current.printer_fault.message`, `printer.current.printer_fault.kind` |
| `wizard-front/printer-print-stop-accepted.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.print`, `printer.current.stop_offered`, `printer.current.print_stop`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s`, `printer.current.print_stop.state`, `printer.current.print_stop.by`, `printer.current.print_stop.asked_at`, `printer.current.print_stop.error`, `printer.current.print_stop.by.name`, `printer.current.print_stop.by.you` |
| `wizard-front/printer-print-stop-lapsed.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.print`, `printer.current.stop_offered`, `printer.current.print_stop`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s`, `printer.current.print_stop.state`, `printer.current.print_stop.by`, `printer.current.print_stop.asked_at`, `printer.current.print_stop.error`, `printer.current.print_stop.by.name`, `printer.current.print_stop.by.you`, `printer.current.print_stop.error.code`, `printer.current.print_stop.error.message`, `printer.current.print_stop.error.remedy`, `printer.current.print_stop.error.retryable`, `printer.current.print_stop.error.detail` |
| `wizard-front/printer-print-stop-not-stopped.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.current.from_penguinslicer`, `printer.current.sender`, `printer.current.description`, `printer.current.delivery`, `printer.current.sent_at`, `printer.current.print`, `printer.current.stop_offered`, `printer.current.print_stop`, `printer.current.percent`, `printer.current.sent_percent`, `printer.current.layer`, `printer.current.total_layers`, `printer.current.remaining_min`, `printer.current.printer_stages_seen`, `printer.current.printer_fault`, `printer.current.at_the_printer`, `printer.current.stale`, `printer.current.stale_age_s`, `printer.current.print_stop.state`, `printer.current.print_stop.by`, `printer.current.print_stop.asked_at`, `printer.current.print_stop.error`, `printer.current.print_stop.by.name`, `printer.current.print_stop.by.you`, `printer.current.print_stop.error.code`, `printer.current.print_stop.error.message`, `printer.current.print_stop.error.remedy`, `printer.current.print_stop.error.retryable`, `printer.current.print_stop.error.detail` |
| `wizard-front/printer-free-after-stop.json` | `printer`, `printer.state`, `printer.name`, `printer.pairing`, `printer.silent_for_s`, `printer.silent_at_least`, `printer.current`, `printer.last_print`, `printer.connector`, `printer.last_print.sender`, `printer.last_print.description`, `printer.last_print.delivery`, `printer.last_print.sent_at`, `printer.last_print.ended_at`, `printer.last_print.ended`, `printer.last_print.stopped_by`, `printer.last_print.error`, `printer.last_print.printer_fault`, `printer.last_print.layer`, `printer.last_print.total_layers`, `printer.last_print.stopped_by.kind` |
| `wizard-front/printer-delivery-printing.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.fraction`, `progress.elapsed_s`, `progress.expected_s`, `progress.sequence`, `progress.file`, `progress.printer_stage`, `progress.printer_stage_label`, `progress.printer_stages_seen`, `progress.percent`, `progress.layer`, `progress.total_layers`, `progress.remaining_min` |
| `wizard-front/printer-delivery-waiting.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.printer_stages_seen`, `progress.printer_fault`, `progress.at_the_printer`, `progress.printer_fault.code`, `progress.printer_fault.message`, `progress.printer_fault.kind` |
| `wizard-front/printer-delivery-stopped-by-user.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.stopped_by`, `progress.printer_stage`, `progress.printer_stage_label`, `progress.printer_stages_seen`, `progress.printer_fault`, `progress.percent`, `progress.layer`, `progress.total_layers`, `progress.remaining_min`, `progress.sliced_file_kept`, `progress.stopped_by.kind`, `progress.stopped_by.name`, `progress.stopped_by.you` |
| `wizard-front/printer-delivery-stopped-at-printer.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.stopped_by`, `progress.printer_stage`, `progress.printer_stage_label`, `progress.printer_stages_seen`, `progress.printer_fault`, `progress.percent`, `progress.layer`, `progress.total_layers`, `progress.remaining_min`, `progress.sliced_file_kept`, `progress.stopped_by.kind` |
| `wizard-front/printer-delivery-failed.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.printer_stage`, `progress.printer_stage_label`, `progress.printer_stages_seen`, `progress.printer_fault`, `progress.percent`, `progress.layer`, `progress.total_layers`, `progress.remaining_min`, `progress.error`, `progress.sliced_file_kept`, `progress.printer_fault.code`, `progress.printer_fault.message`, `progress.printer_fault.kind` |
| `wizard-front/printer-delivery-ended-while-waiting.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.printer_stages_seen`, `progress.printer_fault`, `progress.percent`, `progress.layer`, `progress.total_layers`, `progress.remaining_min`, `progress.error`, `progress.sliced_file_kept`, `progress.printer_fault.code`, `progress.printer_fault.message`, `progress.printer_fault.kind` |
| `wizard-front/printer-delivery-upload-failed.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.printer_fault`, `progress.error`, `progress.sliced_file_kept` |
| `wizard-front/printer-delivery-filament-source-empty-at-start.json` | `progress`, `progress.job`, `progress.state`, `progress.stage`, `progress.stage_label`, `progress.elapsed_s`, `progress.sequence`, `progress.file`, `progress.printer_fault`, `progress.error`, `progress.sliced_file_kept` |

## The front server's error reports

Each is an [error report](error-report.md). The sentences are the front server's own; they say
"your CAD program", never "Onshape", since a sentence written on a server cannot know whether
the page is inside Onshape. Each code is of one of the error report's two kinds
([Every code and its kind](error-report.md#every-code-and-its-kind)): a failure of the
service (`front.bad_request`, `front.no_such_request`, `front.not_from_wizard`,
`front.sliced_file_not_ready`, `front.slice_unreachable`, `front.state_bucket_unreachable`,
`front.too_many_reports`, `front.unexpected`) carries the service's words and says what went
wrong only in its `detail`. "Quiet retry" is defined under
[Retrying](#retrying-and-why-every-request-is-safe-to-repeat).

| Code | Status | When | `retryable` | The page |
|---|---|---|---|---|
| `front.not_signed_in` | `401` | No cookie, one neither cookie key reads, one past its thirty days, or (phase 4) a different person signed in to Onshape | false | Makes the trip to Onshape at a quiet moment; inside the panel, Connect |
| `front.sign_in_refused` | `401` | The user refused Onshape's request (the failed sign-in page) | false | Sign in with Onshape |
| `front.sign_in_failed` | `401` | The returned value was not the one sent out, or Onshape refused the code (the failed sign-in page) | false | Sign in with Onshape |
| `front.onshape_unreachable` | `503` | Onshape did not answer, at sign-in (the failed sign-in page) or while reading a user's groups again | true | On an `/api/` request, a quiet retry |
| `front.group_not_allowed` | `403` | A request that acts for a group names none, or one the cookie does not list, even after reading the groups again | false | Takes the first group and says so |
| `front.not_from_wizard` | `403` | A changing request without the wizard's mark, or from another address | false | Nothing, in honest use |
| `front.configuration_changed` | `409` | A write whose `based_on` is no longer the saved document | false | Reload and edit again |
| `front.configuration_invalid` | `422` | A write of a document that breaks the configuration's rules | false | Shown |
| `front.slice_unknown` | `404` | No such slice job for this user, or another user's; on a send, also one the user submitted under another group than the current one | false | As [Asking about a slice job](#asking-about-a-slice-job) says |
| `front.sliced_file_not_ready` | `409` | The sliced file of a slice job not yet finished or not yet stored | false | A fault of the page; shown |
| `front.sliced_file_expired` | `410` | The sliced file is past both its two hours, or has gone from the state bucket | false | The expired message, with Slice again |
| `front.sliced_file_too_large` | (in a report) | A sliced file over 50 MB reached the front server, which refuses to store it; it arrives as the `error` of a `failed` progress report | false | The failure, with no Slice again |
| `front.delivery_unknown` | `404` | No such delivery job for this user: not known, sent by another user, or of another group, the three alike | false | Asks `GET /api/printer/mine` ([The codes of the printer requests](#the-codes-of-the-printer-requests)) |
| `front.slice_unreachable` | `503` | The slice service did not answer | true | Quiet retry |
| `front.state_bucket_unreachable` | `503` | Reading or writing the state bucket failed | true | Quiet retry |
| `front.too_many_requests` | `429` | The user uploads parts or submits plate configurations faster than the front server allows | true | Quiet retry, after `Retry-After` |
| `front.too_many_streams` | `429` | The user already holds four progress streams | true | Open |
| `front.too_many_reports` | `429` | The page sends reports about itself faster than allowed | false | Drops the report |
| `front.bad_request` | `400` | A request of the wrong form: no `Content-Length` on a part, a body that is not JSON where JSON is required | false | A fault of the page; shown |
| `front.no_such_request` | `404` | A path or method this front server does not offer | false | A fault of the page; shown |
| `front.unexpected` | `500` | An unexpected failure inside the front server; the trace goes to the log | true | Quiet retry |

One code is the slice service's and is named by this contract: `slice.stopping` (`503`,
`retryable` true), the stopping answer to a submission
([Submitting a plate configuration](#submitting-a-plate-configuration)).

## Left open by the guides

Each item is owned by a guide and not settled here. The requests above are written so that
either answer fits.

- **What Onshape tells a panel** (phase 4): whether it gives the user and the company. The
  page sends `X-PenguinSlicer-Onshape-User` and `X-PenguinSlicer-Group` when it knows them and
  the document always; without the company the front server finds it from the document, at a
  call to Onshape; without the user nothing triggers a new sign-in for a different person.
  Also open there: what a user meets for a document of a company they are not in, answered
  `front.group_not_allowed` as designed
  ([What Onshape tells a panel](../front/README.md#what-onshape-tells-a-panel)).
- **Whether the trip can be made unseen inside the panel, and whether Chrome sends the cookie
  to the embedded page** (phase 4). Connect and its small window are the baseline; an unseen
  trip would use the same `/signin` and callback
  ([What Chrome allows an embedded page](../front/README.md#what-chrome-allows-an-embedded-page)).
- **Two requests renewing Onshape's tokens at once** (phase 4): answers that each rewrite the
  cookie could spoil it
  ([Two requests renewing the tokens at once](../front/README.md#two-requests-renewing-the-tokens-at-once)).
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
