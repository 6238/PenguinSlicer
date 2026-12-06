# The Onshape integration's browser half: the builder's details

The builder's document for `onshape/`. The guide beside it, [README.md](README.md), is what the
owner reads and decides from; where the two differ, the guide is right and this file is to be
corrected. Everything here is true of the code as built (phase 4, Sun 2026-12-06), against the
fakes only: nothing of it has met real Onshape. The names and shapes that pass between this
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
| `src/onshape-panel.js` | The contract's export: `createOnshapePanel`, with `PICK_PATH` and `PICK_ATTEMPT_TIMEOUT_S` |
| `src/onshape-sentences.js` | The contract's export: `CLICK_A_PART`, `ARRIVING`, `NO_DOCUMENT`, `WINDOW_BLOCKED`, with `CONNECT`, `SIGN_IN_WITH_ONSHAPE` and `NO_ANSWER` |
| `src/open/` | The small scripts and what they import, served unhashed at `/open/<file>` with no sign-in: `connect.js`, `window-end.js` and `open.css` (the three fixed names); `connect-trip.js` (the contract's `createConnectTrip`); `connect-page.js` (`startConnectPage`, `addressAfter`), `window-end-page.js` (`endWindow`, `CLOSE_MS`), `open-context.js`, `open-lines.js`, `open-page.js` (`openedFields`, `pageIdOf`, `faultText`, `storageState`, `createWidthLine`, `steadyClock`), `open-request.js` (`createOpenApi`), `open-sentences.js`. The `onshape-*.js` modules re-export from here, since a file of `open/` may import only another file of `open/` |
| `fake/` | The fake Onshape's page: `index.html`, `fake.js` (the window's glue), `fake-onshape.js` (its behaviour), `fake.css`. Static files, never in the wizard's build |
| `tests/` | The suite, on Node's own test runner; `tests/fakes.js` holds the clock, the request module, the window's seam and the lines a test reads |
| `scripts/` | `quiet-reporter.mjs` and `check_node.py`, copies of the wizard's, since a component depends on no other's files |
| `Makefile` | `test` |

Every file of `src/` is named `onshape-<what>.js` and every helper of `src/open/` `open-<what>.js`
(but the contract's fixed names and `connect-trip.js`, `connect-page.js`,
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

`createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer })` gives
`{ start, enterParts, leaveParts, subscribe, pending, idle, pageLeft }`.

- `start()` sends `applicationInit`. `enterParts()` sends `requestSelection`
  (`messageId` `penguinslicer-<n>`, `filterType` `simple`, `entityTypeSpecifier` `['BODY']`,
  `bodyTypeSpecifier` `['SOLID']`, `requiredSelectionCount` 1) when the context is usable, and
  again after every answer that is not pending, empty ones included. `leaveParts()` sends
  `stopRequest` with the open request's `messageId`. Every message carries `messageIds`, is
  posted to `target.origin`, and is a line `message_sent`.
- A message heard is a line `message_heard`, `accepted` only `fromParent` at an origin that
  passes `isOnshapeOrigin(origin, context.extraOrigin)` and holding an object (`why_not`
  `not_parent`, `origin`, `not_an_object`, checked in that order). An accepted
  `REQUESTED_SELECTION` is a line `pick_heard`; off the Parts step, or with
  `status.statusCode` `PENDING`, it gives no pick and asks nothing again. Each object of
  `selections` is a pick, numbered from 1 in the page, told `{ type: 'heard', pick }`.
- Picks go one at a time, in the order heard (`drain`): `POST /api/onshape/parts` with
  `{ context: context.request, pick, pick_number, message_id }`, `expect: 'bytes'`,
  `timeoutS: PICK_ATTEMPT_TIMEOUT_S` (90), each attempt a line `pick_sent` (the api's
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
  again by this module.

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

`createConnectTrip({ open, listen, clock, whoIsSignedIn, record, pageId, origin })`: `press()`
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

`endWindow({ doc, win, clock })` (`window-end.js`) reads `body[data-outcome]` and, failed, the
report in `#window-end-report`, posts the contract's message to `win.opener` at
`location.origin` only, and closes the window `CLOSE_MS` (300) later. The small window's last
page carries no page id, so its faults cannot be lines.

Tests: `tests/onshape-connect-trip.test.js`, `tests/onshape-open-pages.test.js` (the
contract's markup holds every element the scripts read; `open/` imports only `open/`).

## The fake Onshape's page

`fake/index.html?panel=<the page's address, encoded>&kind=<partstudio|assembly>[&company=<id>&user=<id>]`
embeds the address in `iframe#panel` with `panelAddress`'s parameters (the examples' document,
workspace and element; `versionId` `{$versionId}` and `configuration` `{$configuration}`
unfilled; `server` its own origin). `createFakeOnshape()` refuses a message lacking a non-empty
`documentId`, `workspaceId` or `elementId` (an `<li>` of `#fake-refusals`), answers nothing
before `applicationInit`, keeps the open `requestSelection`'s `messageId`, and closes it on its
`stopRequest` or an answer. `button[data-fake-pick=<name>]` plays each pick: `part` and
`assembly-part` (equal to `contracts/examples/onshape-front/selection-answer-*.json`),
`pending` (equal to `selection-answer-pending.json`), `no-part-id`, `part-id-bodyId`,
`part-id-selectionId`, `part-id-entityId`, `path-occurrence.path`, `path-path`, and
`other-origin`, posted through `iframe#stranger` (sandboxed, an opaque origin, not the
panel's parent). Every message heard is an `<li>` of `#fake-heard`, as JSON.

| Behaviour played | Mark | From |
|---|---|---|
| `applicationInit` before any answer | BELIEVED | The design; Onshape's documentation |
| A message without the three ids refused; the unfilled text accepted | SEEN (the unfilled text), BELIEVED (the refusal) | PenguinCAM's CNC panel (`frc_cam_gui_app.py`); Onshape's documentation |
| `requestSelection` answered `REQUESTED_SELECTION` with `selections` and `status.statusCode` | SEEN for `FACE`; BELIEVED for `BODY` | PenguinCAM's CNC panel (`static/source_onshape.js`); the print prototype |
| `PENDING` while nothing is picked | SEEN | The CNC panel |
| `SUCCESS`, the answer's `messageId` and three ids | BELIEVED | The prototype's made-up messages (`testbed/host/onshape_shapes.js`) |
| An entry naming its part as `partId`; else `bodyId`, `selectionId`, `entityId` | BELIEVED | The CNC panel reads `partId` else `bodyId`; the prototype's `_SELECTION_ID_KEYS` |
| An Assembly's entry with `occurrencePath`; else `occurrence.path` or `path` | BELIEVED | The prototype (`print/static/print_onshape.js`) |
| `stopRequest` closes the open request | BELIEVED | The prototype |

Tests: `tests/onshape-fake.test.js`; in Chromium, the wizard's
`tests_browser/test_onshape_panel.py`.

## What the code believes of Onshape, and where its reading lives

| Belief | Where it is read |
|---|---|
| The address's parameters and their forms (24 hexadecimal characters; unfilled `{$…}`) | `open/open-context.js`, `PARAMETERS` |
| `location.ancestorOrigins[0]` is Onshape's page's origin, when the browser gives it | `open/open-context.js`, `readPanelContext`'s `target` |
| Onshape's page is at an `https` host under `onshape.com` with no port | `open/open-context.js`, `isOnshapeOrigin` |
| The messages' names and fields (`applicationInit`, `requestSelection` for `BODY`, `stopRequest`, `REQUESTED_SELECTION`, `PENDING`) | `onshape-panel.js`, its opening comment, each marked |
| An entry of `selections` is one pick, sent whole; its reading is the front server's table | `onshape-panel.js`, `heard` |

## Security

No request of this half reaches Onshape; it never holds a token. A message is heard only from the
embedding window at an Onshape host (or the one extra origin a front server on one machine names)
and the window's message only from the front server's own origin and the window opened. Messages
carry ids only. The small scripts hold none of the wizard's code and no secret. No line holds a
value of the page's address (only `context_fields`, the names), a code or state of a trip (the
window's report gives only its `code`), a cookie or a token (`tests/onshape-connect-trip.test.js`
and `tests/onshape-open-pages.test.js` plant them).
