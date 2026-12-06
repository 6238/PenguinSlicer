# The record of unit BROWSER

Unit BROWSER of [the plan of phase 4](../../../plans/2026-12-06-phase-4-onshape-panel-plan.md):
the Onshape integration's browser half (`onshape/`, new) and the wizard's changes (`wizard/`),
built on the branch `phase-4/browser` from `phase-4/onshape-panel`, Sun 2026-12-06 from about
00:00 Pacific time, against [the design](../../../specs/2026-12-06-phase-4-onshape-panel-design.md)
and the two contracts. Nothing reached real Onshape; nothing was deployed; no file of `front/`,
`together/`, `deploy/` or `contracts/` was touched.

## What was built

**`onshape/`**, a component of its own: plain JavaScript, no npm package, `make -C onshape test`
on Node's own test runner through a quiet reporter, then the contracts' five check scripts.
Its guide is [onshape/README.md](../../../../onshape/README.md) and its details
[onshape/README-details.md](../../../../onshape/README-details.md).

- The contract's exports: `readPanelContext` and `isOnshapeOrigin` (`onshape-context.js`),
  `createLines` (`onshape-lines.js`), `createOnshapePanel` (`onshape-panel.js`), the sentences
  (`onshape-sentences.js`) and `createConnectTrip` (`open/connect-trip.js`).
- The panel context read and checked from the page's address; the origin rule; messages to
  `location.ancestorOrigins[0]`, else `server`, else `*`; a message accepted only from the
  embedding window at an Onshape host.
- `applicationInit` at start; `requestSelection` for one solid body on the Parts step, again
  after every answer that is not pending; `stopRequest` on leaving; every message with the three
  ids as they arrived.
- Picks sent one at a time, whole, in the order heard, with the 90 second attempt; the hash
  compared and the pick sent once more on a difference; the part set of one part.
- The page's lines, numbered, timed, batched to 50 lines and 64 kB at most every 2 seconds (or
  the page's tag), sent once with `keepalive`, 200 held at most, a run of equal messages counted.
- The trip by Connect, the Connect page's script and the small window's last page's script
  with their style sheet (the wizard's light look), on the contract's markup.
- The fake Onshape's page in `onshape/fake/`, every behaviour marked SEEN or BELIEVED.

**`wizard/`:**

- The home in Onshape's panel beside the tab's, chosen by `in=onshape` (`src/panel-home.js`):
  the trip by Connect in place of the step, with the blocked window's sentences; no Sign out
  link; no group details.
- The group as the design's "The group" says, with the 24-hour memory (`src/panel-group.js`).
- The loop guard on the user, with the 30-day finding (`src/panel-user-guard.js`).
- The panel's headers on every request (`src/panel-headers.js`, through `createApi`'s new
  `extraHeaders`); the page id as the reports' `page`.
- The quiet retry of `front.sign_in_renewing`, `onshape.unreachable` and
  `onshape.asked_too_often` (`src/retry.js`).
- The Parts step in the panel: the prompt "Click a part in Onshape.", no upload area, the
  arriving row the moment a pick is heard (in memory only, counted as arriving so the Preview
  step waits), merging into an existing row with its quantity raised and flashed, a failed
  pick's notification, and a page opened without a document.
- The page's lines of the wizard's page: `opened`, `script_fault`, `width`, `group_chosen`,
  `user_guard`, the trip's lines and the exchange's.
- The build taking `onshape/src/` as a third source and writing `wizard/dist/open/` unhashed,
  with a test that nothing of `onshape/fake/` reaches `wizard/dist/`.
- The fakes of the front server: the Node fake (`tests/fakes/front_server.js`) answers
  `POST /api/onshape/parts` with a part and `POST /api/onshape/lines` with `204`, and knows
  every new code's status; the Python fake (`tests_browser/fake_front_server.py`) also serves
  `/open/<file>`, the Connect page, a page id for every load with `in=onshape`, the small
  window's last page (signed in, or failed with a test's report), the two tags, and the extra
  origin in `frame-ancestors`.
- Browser tests (`tests_browser/test_onshape_panel.py`, ten) that run the real page inside the
  fake Onshape's page on another port against the Python fake front server.
- `wizard/README.md` and `wizard/README-details.md` brought to the design's "Differences": the
  one prompt, the window watched as well as heard, the group in a company the user is not in,
  the row of a pick in memory only; phase 4 added to the details' opening list and to "By phase".

The tab's page behaves as before: no page test was changed. Two of the build's own tests
(`test_the_real_page_builds`, `test_the_real_page_builds_with_the_real_vendor_folder_and_every_name_resolves`)
now pass the third source, since the real page imports it.

## The suites at the end

| Suite | Command | Result |
|---|---|---|
| onshape | `make -C onshape test` | 77 tests pass; the five contract checks pass |
| wizard, fast | `make -C wizard test` | 1,582 page tests and 370 tool tests pass |
| wizard, browser | `make -C wizard test-browser` (`PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`) | 401 pass |
| front | `make -C front test` | 3,008 pass, 1 fails: `tests/test_rules.py::test_the_contracts_table_is_read_whole` counts 33 requests in the contract's table, which now has 36 (the three requests phase 4 added on the base branch). No file of `front/` was changed by this unit; the fix is unit FRONT's |
| contracts | the five check scripts (in `make -C onshape test`) | All pass |

## Decisions the design and the contracts left open

- **The two memories live in `localStorage`** (`browserKeep` in `src/seams/browser-storage.js`),
  not in the IndexedDB records of the storage module: the company's header is decided before
  `GET /api/me` is sent and must be read at once. Keys `penguinslicer.onshape_not_in_company`
  (by company: the user's id and the time) and `penguinslicer.onshape_user_guard` (by the panel
  user's id: the signed-in user's id and the time).
- **Whose memory of the company.** A memory is the signed-in user's; before `/api/me` the page
  compares it with the loop guard's user when a finding is kept, else the panel context's user.
  With neither known, any memory of that company counts.
- **The user `/api/me` names** reaches the group's memory and the loop guard through a wrapper of
  the opening's `api.get` in `src/main.js`, so neither the opening (`src/opening.js`) nor the
  storage module changed.
- **The trip by Connect resolves the refused requests:** the panel's sign-in answers a promise
  from `refused(report)`, and `api.request` makes the request again once it resolves. A tab's
  trip answers `true` as before.
- **The loop guard after the Connect page:** a load whose address has `after` asks who is signed
  in at its first refusal while it names the panel's user, before showing Connect, and goes on
  without Connect when the guard fires.
- **What Connect in place of the step looks like:** the panel's message with the report's two
  sentences and one primary button, Connect; kind `info` for `front.not_signed_in`, `error` for
  a failed trip and the blocked window.
- **Lines:** the first batch, and the first after a quiet spell, goes at once; past 200 held the
  newest are dropped, take no `seq`, and are counted in `dropped`. A run of equal messages heard:
  the first written with `repeats` 0, the run's last written with how many came before it
  unsent, when another line comes or a batch goes.
- **`opened`'s `storage`** is a write and removal of a probe key in `localStorage`: `kept`,
  `refused` when it throws, `unknown` when the browser gives none.
- **`script_fault` `browser_half`** records every uncaught error and rejection of the wizard's
  page in the panel, not only the browser half's, beside the report `page_failed`, since the
  log is read for the panel's story.
- **A pending answer** asks nothing again (PenguinCAM's panel does the same); an empty answer
  that is not pending asks again. A selection answer heard off the Parts step is recorded and
  gives no pick.
- **A pick in flight when the page is left** ends as `stopped` with its line (`pageLeft()` at
  `pagehide`), and the lines are flushed.
- **The arriving row** has no remove button; Remove all parts takes it away, and its part adds
  nothing when it comes. While an Onshape part's upload runs, its row also reads "Arriving from
  Onshape…". A pick's notification has the key `pick:<n>`.
- **The Connect page's own requests** are made once each, `whoIsSignedIn` bounded at 15 s; with
  no answer after the window closed it shows "PenguinSlicer did not answer." and "Wait a moment,
  then press Connect again." (`NO_ANSWER`), a report whose code `onshape.no_answer` is the page's
  own and never on the wire.
- **The open folder's helpers** are named `open-<what>.js`, since `open/sentences.js` met the
  wizard's `sentences.js` in the build's flat names.
- **"Sign in with Onshape"** moved from the wizard's `sentences.js` to the Onshape integration's
  sentences, so that only the integration's sentences name Onshape; the wizard's failed trip
  imports it from there.
- **`onshape.allowance_spent` joined the wizard's `SERVICE_CODES`**: the contract's table on
  this branch lists it as a failure of the service, and the wizard's test that its set is the
  contract's failed on the branch before any change of this unit.
- **`/api/onshape/lines` acts for no group** in the wizard's api, as the contract says
  ("Group: none").

## Contract gaps

Built to the smallest reading; unit JOIN may fold them into the contract.

- `createConnectTrip` also takes `pageId` (for the window's address) and `origin` (the front
  server's own, the only origin a window's message is heard from); `listen`'s handler is given
  `{ data, origin, source }`.
- `createOnshapePanel`'s `listen` handler is given `{ data, origin, fromParent }`; it also takes
  an optional `badAnswer` (the wizard's maker of `wizard.bad_answer`) and gives `pageLeft()`.
- The wizard imports, beyond the contract's table: `shapeOf` from `onshape-context.js`;
  `WINDOW_NAME` and `WINDOW_FEATURES` from `open/connect-trip.js`; `openedFields`, `pageIdOf`,
  `faultText` and `createWidthLine` from `open/open-page.js`; `everySecondsOf` from
  `onshape-lines.js`; `CONNECT` and `SIGN_IN_WITH_ONSHAPE` from `onshape-sentences.js`.
- The small window's last page carries no page id, so a fault of `window-end.js` cannot be a
  line (`script_fault` `window_end` is never sent).
- The contract does not say what `repeats` counts at the end of a run, nor whether lines past
  200 take a `seq`; the readings are under "Decisions" above.
- `wizard-front-server.md`'s "Inside Onshape's panel" names no line for the question asked when
  a load comes straight from the Connect page; it is the `signin_check` lines' only source in
  the Connect page, and in the wizard the loop guard's `fired` line.

## What the code believes of Onshape, and where its reading lives

| Belief | From | Where it is read |
|---|---|---|
| The address's parameters, their forms, `{$…}` for an unfilled one | Onshape's documentation; PenguinCAM's panel (SEEN for the unfilled workspace) | `onshape/src/open/open-context.js`, `PARAMETERS` |
| Onshape's page is at an `https` host under `onshape.com`, no port | PenguinCAM's framing rule (SEEN) | `onshape/src/open/open-context.js`, `isOnshapeOrigin` |
| `location.ancestorOrigins[0]` is Onshape's page's origin | The browser's documentation | `readPanelContext`'s `target` |
| `applicationInit`, `requestSelection` with `messageId` and the simple filter, `REQUESTED_SELECTION` with `selections`, `PENDING` | PenguinCAM's CNC panel (SEEN, for a face) | `onshape/src/onshape-panel.js`, its opening comment |
| `BODY` and `SOLID` ask for a whole part | The print prototype; the documentation (BELIEVED) | `requestSelection` in `onshape-panel.js` |
| `stopRequest` with the request's `messageId` | The prototype (BELIEVED) | `leaveParts` in `onshape-panel.js` |
| `SUCCESS` and the answer's `messageId` | The prototype's made-up messages (BELIEVED) | `pick_heard`'s fields; the fake's answers |
| Each entry of `selections` is one pick, read by the front server's table | The design | `heard` in `onshape-panel.js`; the fake's `PICKS` |
| `userId` is the id the sign-in reads | BELIEVED | `wizard/src/panel-user-guard.js` |
| `companyId` is the document's company and a group's id | BELIEVED | `wizard/src/panel-group.js` |
| Chrome gives the embedded page its storage | PenguinCAM (SEEN for the cookie) | `storageState` in `open/open-page.js`, recorded in `opened` |
| A small window opens from the panel, and its opener may be cut off | PenguinCAM (SEEN) | `onshape/src/open/connect-trip.js` |

Every one of them is recorded at its first use: the address's field names in `opened`, every
message whole in `message_heard` and `message_sent`, the guard and the group in their lines.

## What is not done

- Nothing has met real Onshape; the owner's session in Onshape is what proves this unit.
- The joined test (the real front server with this page in the fake Onshape's page) is unit
  JOIN's; the Python fake front server's Connect page and last page are the contract's markup,
  so the joined run is expected to meet the same scripts.
- The Parts step's drawing in the panel (the prompt, the arriving row, the flash, the page
  without a document) is tested in Chromium only: the Node fake document cannot draw a list.
- Tests first, in part: the tests of the panel context, the messages, the picks, the trip by
  Connect, the build's third source and the wizard's headers, group and loop guard were run and
  seen to fail before their code; those of the lines, the two small pages, the fake's page, the
  width line, the panel's sign-in and the Parts step's picks were written in the same sitting as
  their code and first run green. A reviewer's mutation of those modules is where to start.
- No `look` target was added for the panel's screens; the prompt reuses the mockup's
  `#parts-onshape` and `.select-status`.
