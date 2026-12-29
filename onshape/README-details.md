# The Onshape integration's browser half: the builder's details

The builder's document for `onshape/`. The guide beside it, [README.md](README.md), is what the
owner reads and decides from; where the two differ, the guide is right and this file is to be
corrected. Everything here is true of the code as built (phase 4, Sun 2026-12-06), against the
fakes only. The panel met real Onshape on Sun 2026-12-06; what that use showed is marked SEEN
with that date, and what it changed
([the design of that day](../docs/specs/2026-12-06-phase-4-after-first-use-design.md)) is built
here against the fakes, its record
[the record of unit PAGE](../docs/orchestration/phase-4/records/after-first-use-page.md). The names and shapes that pass between this
half, the wizard and the front server are fixed in
[the Onshape integration and the front server](../contracts/onshape-front-server.md) (the
contract); the design is [the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md);
the record of its building is [the record of unit BROWSER](../docs/orchestration/phase-4/records/browser.md).

## The project and its tools

Plain JavaScript modules, no npm package, as the wizard is
([the wizard's project](../wizard/README-details.md#the-project-and-its-tools)).

| Path | What it is |
|---|---|
| `src/onshape-context.js` | The contract's export: `readPanelContext`, `isOnshapeOrigin`, and `shapeOf` (the shape of a value, for the wizard's line of the loop guard) |
| `src/onshape-lines.js` | The contract's export: `createLines`, with `everySecondsOf` and `messageText` |
| `src/onshape-panel.js` | The contract's export: `createOnshapePanel`, with `PICK_PATH`, `PICK_ATTEMPT_TIMEOUT_S` and `clickOf` |
| `src/onshape-sentences.js` | The contract's export: `CLICK_A_PART`, `ARRIVING`, `NO_DOCUMENT`, `WINDOW_BLOCKED`, with `CONNECT`, `SIGN_IN_WITH_ONSHAPE`, `NO_ANSWER` and `NOT_ANSWERED` |
| `src/open/` | The small scripts and what they import, served unhashed at `/open/<file>` with no sign-in: `connect.js`, `window-end.js` and `open.css` (the three fixed names); `connect-trip.js` (the contract's `createConnectTrip`); `connect-page.js` (`startConnectPage`, `addressAfter`), `connect-access.js` (`createAccess`), `window-end-page.js` (`endWindow`, `CLOSE_MS`), `open-context.js`, `open-lines.js`, `open-page.js` (`openedFields`, `pageIdOf`, `faultText`, `storageState`, `createWidthLine`, `steadyClock`), `open-request.js` (`createOpenApi`), `open-sentences.js`. The `onshape-*.js` modules re-export from here, since a file of `open/` may import only another file of `open/` |
| `fake/` | The fake Onshape's page: `index.html`, `fake.js` (the window's glue), `fake-onshape.js` (its behaviour), `fake.css`. Static files, never in the wizard's build |
| `tests/` | The suite, on Node's own test runner; `tests/fakes.js` holds the clock, the request module, the window's seam and the lines a test reads |
| `scripts/` | `quiet-reporter.mjs` and `check_node.py`, copies of the wizard's, since a component depends on no other's files |
| `Makefile` | `test` |

Every file of `src/` is named `onshape-<what>.js` and every helper of `src/open/` `open-<what>.js`
(but the contract's fixed names and `connect-trip.js`, `connect-page.js`, `connect-access.js`,
`window-end-page.js`), so that none meets a name of the wizard's: the wizard's build refuses two
files of one built name ([its third source](../wizard/README-details.md#the-project-and-its-tools)).

| Target | What it does |
|---|---|
| `make -C onshape test` | `check-node` (Node 24 or later), `test-page` (every `tests/**/*.test.js` in a random order, Node printing the seed, through `scripts/quiet-reporter.mjs`: a passing run prints one line), then `contracts` (the contracts' five check scripts) |

The browser half's code runs in Chromium in the wizard's browser tests
(`wizard/tests_browser/test_onshape_panel.py`), which serve `fake/` on a port of its own beside
the wizard's fake front server.

## The panel context

`readPanelContext({ search, ancestorOrigins, extraOrigin })` reads the page's query with
`URLSearchParams`, the first value of each parameter, as the contract's table says: `ID`
(`/^[0-9a-fA-F]{24}$/`) for each id, `w`/`v` for `workspaceOrVersion`, the configuration cut
to `CONFIGURATION_CHARS` (2,000) characters, `server` by `isOnshapeOrigin`. A value holding `{`
or `$` (`unfilled`) is absent; an unfilled `configuration` sets `configuration_unfilled: true`.
`fields` is `Object.keys(request)`, in the contract's order. `usable` needs `document_id`,
`element_id` and a place (`workspace_or_version` with `workspace_or_version_id`, or
`workspace_id`, or `version_id`). `messageIds` holds `documentId`, `workspaceId` and
`elementId` as they arrived, the unfilled text included, each left out when the address has
none. `target` is `ancestorOrigins[0]` when it passes (`ancestor`), else `request.server`
(`server`), else `*` (`any`). `extraOrigin` is kept for the rule when a message is heard.

`isOnshapeOrigin(origin, extraOrigin)`: exactly `extraOrigin` when one is given; otherwise a
`URL` whose `origin` is the whole string (no path, no trailing slash, no user, no written
port), `https:`, no port, host `onshape.com` or ending `.onshape.com`.

Tests: `tests/onshape-context.test.js`, `tests/onshape-origin.test.js`.

## The exchange with Onshape's page and the picks

`createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer, repeat })` gives
`{ start, enterParts, leaveParts, subscribe, pending, idle, pageLeft }`.

- `start()` sends `applicationInit`. `enterParts()` sends `requestSelection`
  (`messageId` `penguinslicer-<n>`, `filterType` `simple`, `entityTypeSpecifier` `['BODY']`,
  `bodyTypeSpecifier` `['SOLID']`, `requiredSelectionCount` 1) when the context is usable.
  **One request is open at most:** none is sent while one is open or a wait to ask again runs,
  so entering the Parts step twice sends one. An answer ends the open request only when its
  `messageId` is the open one's (or it has none); an answer for any other request (an earlier
  one of this page, or one an earlier page in the same panel left open) asks nothing again,
  whatever its status. A `SUCCESS` with at least one entry is a click: the next request goes
  at once, and the count of failures goes back to 0. Any other ending (`CANCELLED`, an empty
  `SUCCESS`, a status not yet seen) is no click: the request is asked again only after the
  retry policy's next wait (`retry.waitS(failures)`: 1 s growing by 1.414 to 60 s), never
  sooner than `retry.opensAt` allows (at most `RETRY_WINDOW_ATTEMPTS` 12 in any
  `RETRY_WINDOW_S` 60 s). `retry` is handed in by `main.js` from the wizard's `retry.js`; without
  it such a request is asked again only when the Parts step is entered again. `leaveParts()`
  and `pageLeft()` cancel the wait and send `stopRequest` with the open request's `messageId`,
  so that a page reloaded in the same panel inherits no open request. Every message carries
  `messageIds`, is posted to `target.origin`, and is a line `message_sent`. Why: on Sun
  2026-12-06 a page reloaded for a new version was told `CANCELLED` for the request the page
  before it had left open, and answering every `CANCELLED` with a new request at once, which
  cancelled its own request before it, sent about 60 requests a second
  (`tests/onshape-selection-loop.test.js` replays it).
- A message heard is a line `message_heard`, `accepted` only `fromParent` at an origin that
  passes `isOnshapeOrigin(origin, context.extraOrigin)` and holding an object (`why_not`
  `not_parent`, `origin`, `not_an_object`, checked in that order). An accepted
  `REQUESTED_SELECTION` is a line `pick_heard`; off the Parts step, or with
  `status.statusCode` `PENDING` or `STOPPED` (`NO_PICK`: the first of a stop's two answers;
  the second, `STOPPED_REQUEST`, is no selection answer), it gives no pick and asks nothing
  again. Each object of `selections` is a pick, numbered from 1 in the page, told
  `{ type: 'heard', pick }`.
- **A repeat click.** `clickOf(context, pick)` is a click's memory, the JSON text of
  `[document_id, place, place id, element_id, configuration, selectionId, occurrencePath,
  workspaceMicroversionId]` (the place `w`, `v` or `m` and its id from the panel context;
  `null` for a missing configuration or path); `null` when the pick has no string
  `selectionId` or `workspaceMicroversionId`, so that such a click is always sent. Before a
  pick is queued, `repeat(click)` (the wizard's `parts.repeatClick`) is asked; true, the
  wizard raised the part, and the pick is a line `pick_repeat` (`pick_number`), told
  `{ type: 'repeat', pick }`, and sent nowhere. A `part`'s event carries its `click`.
- Picks go up to `atOnce` at a time (the wizard's `PICKS_AT_ONCE`, 3; 1 when not handed in),
  in the order heard, a further one queued (`drain`). A click whose memory equals that of a
  pick still open (being fetched, or a part held for an earlier pick) is a line
  `pick_repeat` (`pick_number`, `of_pick`), told `{ type: 'repeat_arriving', pick }` with the
  open pick's number, and sent nowhere. A part is told only once every pick heard before it
  has ended (`end`, `finish`), so that the parts join the list in the order of the clicks; a
  refusal or a stop is told at once. A pick still being made `PICK_WAITING_S` (5) after it
  was sent is told `{ type: 'waiting', pick }`. A refused pick is kept (the newest 20) for
  `tryAgain(pick)`, which queues the same click again under a new number. Each pick:
  `POST /api/onshape/parts` with
  `{ context: context.request, pick, pick_number, message_id }`, `expect: 'bytes'`,
  `timeoutS: PICK_ATTEMPT_TIMEOUT_S` (120, above the 90 s within which the front server
  answers every request of a pick; `onshape.still_reading` is the api's quiet retry, not one of
  the three tries, and the same body sent again joins the pick's read), each attempt a line
  `pick_sent` (the api's
  `onAttempt`). The answer's `X-PenguinSlicer-Part-Name` is `decodeURIComponent`-ed, its
  `X-PenguinSlicer-Part-Units` must be `in` or `mm`, and `hash(bytes)` must be
  `X-PenguinSlicer-Part-Sha256`; a difference sends the pick once more, a second is
  `wizard.bad_answer` (the wizard's `badAnswer`, with a `detail` naming both hashes), as is a
  missing or unreadable name or units. The part set is
  `{ format: 1, source: 'onshape', parts: [{ name, quantity: 1, units, stl_bytes }] }`.
- Each pick ends once: `{ type: 'part', pick, partSet }`, `{ type: 'refused', pick, report }`
  (the front server's report as it is) or `{ type: 'stopped', pick }` (the request stopped,
  or `pageLeft()`), with a line `pick_ended` (`outcome`, `code` with a refusal, `ms` from heard
  on the clock). `pending()` counts the picks heard and not ended; `idle()` resolves when none
  is. The quiet retries (`onshape.unreachable`, `onshape.asked_too_often` after its
  `Retry-After`, `front.sign_in_renewing`) are the wizard's api's; no `onshape.*` code is sent
  again by this module. Each pick asks the api's `onSlow` with `slowAfterS: 0`, so at its
  first failed attempt it is told `{ type: 'waiting', pick }` for its row. The api tries a pick
  at most three times, every attempt the front server received counting, whatever its
  answer, but `front.too_many_requests`
  ([the wizard's Retrying](../wizard/README-details.md#retrying), rule 5); an answer with
  `triesSpent` ends the pick `refused` (for `onshape.asked_too_often`, with the report's message and
  `CLICK_AFTER` the time of its `retryAfterS`, in `timeFrom`'s form) with `NOT_ANSWERED`'s sentences, the part's name from
  the report's `where.part` when it has one ("Onshape did not answer about Shooter Hood Rib,
  so it was not added." / "Click the part again later."), the report's `code`, `retryable`
  true and `detail` "three tries spent: " and the report's.

Tests: `tests/onshape-messages.test.js`, `tests/onshape-picks.test.js`.

## The page's lines

`createLines({ api, clock, pageId, everyS, startedAt })` gives `{ add(kind, fields), flush() }`.
A line is `{ seq, at_ms, kind, ...fields }`, `seq` from 1, `at_ms` from `startedAt` (the page's
start: 0 on `performance.now()`, the steady clock). Batches go to `POST /api/onshape/lines` as
`{ dropped, lines }` with `once` and `keepalive`, never retried, at most `BATCH_LINES` (50) lines
and `BATCH_BYTES` (65,536) bytes of JSON; a line alone over the size has its `message` halved
until it fits, `cut` true. The first batch, and the first after a quiet spell, goes at once (in
the same turn's microtask); then at most every `everyS` (`PANEL_LINES_S`, 2, or the page's tag
`penguinslicer-panel-lines-s` by `everySecondsOf`). Past `HELD_MAX` (200) held, the newest are
dropped, numbered nowhere, and counted in the next batch's `dropped`. A `message_heard` equal to
the one just before it (origin, accepted, why_not, message) is counted, not written; the run's
last is written with `repeats`, how many came before it unsent, when another line comes or a
batch goes. `messageText(value)` gives `{ message, cut }`, the JSON text's first
`MESSAGE_CHARS` (16,384) characters. `flush()` sends everything held at once.

`openedFields({ win, doc, context, home })` gives the line `opened`'s fields: `context_fields`
(at most 12 names, never a value), `width_px` (`documentElement.clientWidth`), `framed`
(`parent !== window`), `ancestor_origin` (`ancestorOrigins[0]`, 100 characters, or null),
`target` and `target_origin`, `storage` (`storageState`: a write and removal of
`penguinslicer.storage_probe` in `localStorage`; `kept`, `refused`, or `unknown` with none) and
`storage_access` (`document.hasStorageAccess()`, or null). `createWidthLine({ clock, readWidth,
record })` writes `width` when the width changes, at most once in `WIDTH_LINE_S` (5) seconds, a
change within that time told at its end. `faultText(error)` is the error's name and message, cut
to 300 characters, for `script_fault`.

Tests: `tests/onshape-lines.test.js`, `tests/onshape-width.test.js`.

## The trip by Connect and the two small pages

`createConnectTrip({ open, listen, clock, whoIsSignedIn, record, pageId, origin, restricted })`: `press()`
calls `open(signInAddress(pageId))` first (`/signin?window=1&page=<page id>&return=%2F`; the
callers open it as `WINDOW_NAME` `penguinslicer_signin`, `WINDOW_FEATURES`
`width=520,height=720`), then records `signin_window` `pressed`, and `opened` or `blocked`
(told `{ outcome: 'blocked' }`). It looks at `window.closed` every `WATCH_MS` (500 ms, as
PenguinCAM's panel). A message is heard only from `origin` and the window it opened, and only
`{penguinslicer: 'signed_in'}` or `{penguinslicer: 'sign_in_failed', report}` (`signin_window`
`message`, with the report's `code` only); it asks `whoIsSignedIn()` (`signin_check` `after`
`message`). Closed: `signin_window` `closed`, asks (`after` `closed`); signed in, the trip ends
`{ outcome: 'signed_in', me }`; not, `{ outcome: 'failed', report }` with the window's report
when one was heard, else the `401`'s, else `NO_ANSWER`'s sentences (`code` `onshape.no_answer`,
the page's own, never on the wire). After `CHECK_OPEN_S` (180) open: `still_open_180`, asks once,
and goes on watching; only a closed window fails. A trip ends once; a press during one starts
afresh.

`startConnectPage({ doc, win, clock, fetch })` (`connect.js`) runs on the front server's markup:
the page id from `penguinslicer-page-id` (`pageIdOf`), the extra origin and the lines' seconds
from their tags, its own requests by `createOpenApi` (`X-PenguinSlicer-Page`, `-In: onshape`,
`-Page-Id`, and the mark on its `POST`; `whoIsSignedIn` a `GET /api/me`, each attempt bounded at
15 s), the line `opened` with `home` `connect`, in a frame `applicationInit` with `messageIds`
posted at once to `target.origin` (as PenguinCAM's panel does on every load, SEEN) and its
line `message_sent` after `opened`, every uncaught error and rejection a
`script_fault` `connect`; signed in, `location.replace(addressAfter(location, pageId))`; failed
or blocked, the two sentences in `#connect-message` and `#connect-remedy`, unhidden; lines sent
at `visibilitychange` to hidden and at `pagehide`.

`createAccess({ doc, win, now, clock, whoIsSignedIn, record })` (`connect-access.js`) is the
Connect page's part for
[a browser that keeps the sign-in from the panel](../contracts/onshape-front-server.md#a-browser-that-keeps-the-sign-in-from-the-panel):
`ask(when)` calls `requestStorageAccess()` before any wait, asks who is signed in and records
`storage_access`; `restricted()`, `remembered()` and `reloaded` say what the browser answered at the
start, whether it once gave access, and whether this load follows the page's own; `reloading(how)`
notes a load about to be made. An open wizard page in the panel does not ask: the access it was
opened with lasts as long as its frame.

`endWindow({ doc, win, clock })` (`window-end.js`) reads `body[data-outcome]` and, failed, the
report in `#window-end-report`, posts the contract's message to `win.opener` at
`location.origin` only, and closes the window `CLOSE_MS` (300) later, or at a press of
`#window-end-continue` when the page has it. The small window's last
page carries no page id, so its faults cannot be lines.

Tests: `tests/onshape-connect-trip.test.js`, `tests/onshape-open-pages.test.js` (the
contract's markup holds every element the scripts read; `open/` imports only `open/`).

## The fake Onshape's page

`fake/index.html?panel=<the page's address, encoded>&kind=<partstudio|assembly>[&company=<id>&user=<id>]`
embeds the address in `iframe#panel` with `panelAddress`'s parameters (the examples' document,
workspace and element; `versionId` `{$versionId}` and `configuration` `{$configuration}`
unfilled; `server` its own origin; `companyId` and `userId` always, the examples' `COMPANY` and
`USER` unless the query names others). `createFakeOnshape()` refuses a message lacking a
non-empty `documentId`, `workspaceId` or `elementId` (an `<li>` of `#fake-refusals`), answers
nothing before `applicationInit`, keeps the open `requestSelection`'s `messageId`, and closes it
on an answer or on its `stopRequest`, which it answers with the two messages of a stop, posted
back to the panel: `REQUESTED_SELECTION` with `status.statusCode` `STOPPED` and no
`selections`, then `STOPPED_REQUEST` with `stoppedRequestId` and status `SUCCESS`. A
`requestSelection` while another is open cancels the open one, answered
`REQUESTED_SELECTION` with that one's `messageId` and status `CANCELLED`, nothing else
(`selection-answer-cancelled.json`).
`button[data-fake-pick=<name>]` plays each pick: `part` and `assembly-part` (equal to
`contracts/examples/onshape-front/selection-answer-*.json`: `{selectionType: 'BODY',
selectionId: 'JHD', workspaceMicroversionId}`, and in the Assembly `occurrencePath`),
`part-changed` (the same with another microversion), `assembly-pattern-copy` (a path through
an instance a pattern made, its id beginning with `I`, which the fake interface follows to its
seed), `assembly-slash-id` (an id with a slash after its first letter and a plus, then one
beginning with `I`, which no definition of the fake's holds), `pending` (equal to
`selection-answer-pending.json`), `no-part-id`, `part-id-partId`, `part-id-bodyId`,
`part-id-entityId`, `path-occurrence.path`, `path-path`, and `other-origin`, posted through
`iframe#stranger` (sandboxed, an opaque origin, not the panel's parent). Every message heard is
an `<li>` of `#fake-heard`, as JSON. The ids in the clicks are the examples', which the fake
Onshape's interface knows, not those of the owner's documents.

"SEEN Sun 2026-12-06" is the owner's first use of the panel in real Onshape
([the design of that day, "What was seen"](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#what-was-seen)).

| Behaviour played | Mark | From |
|---|---|---|
| `applicationInit` before any answer | BELIEVED | The design; Onshape's documentation |
| A message without the three ids refused; the unfilled text accepted | SEEN (the unfilled text), BELIEVED (the refusal) | PenguinCAM's CNC panel (`frc_cam_gui_app.py`); Onshape's documentation |
| `requestSelection` for `BODY` answered `REQUESTED_SELECTION` with `selections` and `status.statusCode` | SEEN Sun 2026-12-06 (for `FACE` before, in the CNC panel) | The owner's use; PenguinCAM's CNC panel (`static/source_onshape.js`) |
| A click's entry `{selectionType: 'BODY', selectionId, workspaceMicroversionId}`, in a Part Studio and an Assembly | SEEN Sun 2026-12-06 | The owner's use |
| An Assembly's entry with `occurrencePath`, the instance ids from the top level down | SEEN Sun 2026-12-06 | The owner's use |
| `PENDING` with `selections` empty while nothing is picked | SEEN; SEEN Sun 2026-12-06 | The CNC panel; the owner's use |
| A stop answered by `REQUESTED_SELECTION` `STOPPED` with no selections, then `STOPPED_REQUEST` `SUCCESS` with `stoppedRequestId` | SEEN Sun 2026-12-06 | The owner's use |
| The panel's address carries the user and the company | SEEN Sun 2026-12-06 | The owner's use |
| `SUCCESS` and the answer's `messageId`, the request's own | SEEN Sun 2026-12-06 | The owner's second use, that afternoon |
| The three ids on a `SUCCESS` answer | BELIEVED | The prototype's made-up messages (`testbed/host/onshape_shapes.js`) |
| A cancelled request answered `REQUESTED_SELECTION` with its `messageId` and `status.statusCode` `CANCELLED`, no `selections` and no ids | SEEN Sun 2026-12-06 | The owner's second use: a page reloaded for a new version |
| A second `requestSelection` while one is open cancels the open one | BELIEVED | The order of that day's lines: each `CANCELLED` came right after the panel's next request |
| Instance ids of any characters: a slash after the first letter, a slash and a plus, ids beginning with `I` (`assembly-slash-id`, `assembly-pattern-copy`, made-up ids) | SEEN Sun 2026-12-06 | A tester's clicks in an ordinary Assembly |
| An id beginning with `I` is an instance a pattern made, followed to its seed | BELIEVED | Onshape's assembly definition's `patterns`; the definition's instances did not hold such ids |
| The microversion changes when the part changes (`part-changed`) | BELIEVED | The design of Sun 2026-12-06, "What is believed still" |
| An entry naming its part as `partId`, `bodyId` or `entityId` in place of `selectionId` | BELIEVED | The CNC panel reads `partId` else `bodyId`; the prototype's `_SELECTION_ID_KEYS` |
| An Assembly's path as `occurrence.path` or `path` | BELIEVED | The prototype (`print/static/print_onshape.js`) |

Tests: `tests/onshape-fake.test.js`; in Chromium, the wizard's
`tests_browser/test_onshape_panel.py`.

## What the code believes of Onshape, and where its reading lives

| Belief | Where it is read |
|---|---|
| The address's parameters and their forms (24 hexadecimal characters; unfilled `{$…}`) | `open/open-context.js`, `PARAMETERS` |
| `location.ancestorOrigins[0]` is Onshape's page's origin, when the browser gives it | `open/open-context.js`, `readPanelContext`'s `target` |
| Onshape's page is at an `https` host under `onshape.com` with no port | `open/open-context.js`, `isOnshapeOrigin` |
| The messages' names and fields (`applicationInit`, `requestSelection` for `BODY`, `stopRequest`, `REQUESTED_SELECTION`, `PENDING`, `STOPPED`, `CANCELLED`, `STOPPED_REQUEST`), the seen ones marked with their date | `onshape-panel.js`, its opening comment, each marked; `NO_PICK`, `CLICKED` |
| An entry of `selections` is one pick, sent whole; its reading is the front server's table | `onshape-panel.js`, `heard` |
| A click's memory is its document, place, element, configuration, `selectionId`, `occurrencePath` and `workspaceMicroversionId`; the microversion changes whenever the part changes (BELIEVED) | `onshape-panel.js`, `clickOf` |

## Security

No request of this half reaches Onshape; it never holds a token. A message is heard only from the
embedding window at an Onshape host (or the one extra origin a front server on one machine names)
and the window's message only from the front server's own origin and the window opened. Messages
carry ids only. The small scripts hold none of the wizard's code and no secret. No line holds a
value of the page's address (only `context_fields`, the names), a code or state of a trip (the
window's report gives only its `code`), a cookie or a token (`tests/onshape-connect-trip.test.js`
and `tests/onshape-open-pages.test.js` plant them).
