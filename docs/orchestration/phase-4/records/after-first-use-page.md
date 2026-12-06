# The record of unit PAGE, after the first use in Onshape

Unit PAGE of the fixes after the owner's first use of the panel in real Onshape, built on the
branch `afu/page` from `phase-4/after-first-use`, Sun 2026-12-06 from about 08:50 Pacific time,
against [the design of that day](../../../specs/2026-12-06-phase-4-after-first-use-design.md)
and [the retry audit](retry-audit.md). Its files are the page's: `wizard/` and `onshape/`, the
retrying text of [the contract of the wizard and the front server](../../../../contracts/wizard-front-server.md),
and the three examples of a selection answer the fake Onshape's page plays. Nothing reached
real Onshape; nothing was deployed or pushed.

## What was built

**The one policy for retrying, in the page** (`wizard/src/retry.js`, `wizard/src/api.js`, the
figures in `wizard/src/page-constants.js`):

- The waits: each 1.414 times the one before it, from 1 s, up to a ceiling of 60 s, spread by
  a tenth either way (rules 1 and 2), in place of 1, 2, 4, 8, 16, 30. Attempts fall at 0, 1,
  2.4, 4.4, 7.2, 11.2, 16.9, 24.9, 36.2, 52.2, 74.8, 107, 152, 212, 272 and 300 s. The same
  waits serve sending a plate again while the slice service stops (`slicing.js`) and opening a
  progress stream again (`following.js`), which already took them from `retryWaitS`.
- One wake in a request's life (rule 7): `board.answered()` wakes each waiting request not yet
  woken, once (`life.woken`, which outlives the request's entries, so Try again does not renew
  it); a parked request (300 s, a `Retry-After` past them, or Stop) is never woken. This ends the
  loop of the morning: the record's failing test now passes.
- At most 12 attempts in any 60 s by one failing request (rule 8), held before every attempt
  whatever woke it (`windowOpensAt`); tested with other requests answered every second and Try
  now and Try again pressed every second for 1,200 s.
- Three tries for a request that spends a call to Onshape (rule 5): `POST /api/onshape/parts`,
  and `GET /api/me` carrying `X-PenguinSlicer-Onshape-Company`, fail at the third answer of
  `onshape.unreachable`, `onshape.asked_too_often`, `front.onshape_unreachable` or
  `front.sign_in_renewing`, resolving `{ok: false, status, report, triesSpent: true}`.
- Try now and Stop (rule 9): two `linkish` links on the amber line, a middle dot between them,
  while the whole wait before the next attempt is longer than 15 s. Try now is the former Retry
  now, renamed; Stop parks everything waiting and shows the red line with Try again at once.

**Inside Onshape's panel** (`onshape/src/onshape-panel.js`, `onshape/src/open/open-sentences.js`,
`wizard/src/parts.js`, `wizard/src/panel-picks.js`, `wizard/src/main.js`, the style sheets):

- The sign-in checked at opening, the page's side of the seam: the opening `GET /api/me`
  carries `X-PenguinSlicer-In: onshape` as every panel request does; `requestSelection` is sent
  only once the opening has resolved, which needs that request answered 200; a `401`
  `front.not_signed_in` shows Connect in place of the step at once. Shown in Chromium: only
  `applicationInit` reaches the fake Onshape's page until Connect has been used.
- Connect in place of a step, centred both ways in the step's area with its sentences above it,
  without the message's box, at 320 px and at 680 px; the Connect page centred the same way.
- A repeat click that costs nothing: `clickOf` makes a click's memory from the panel context's
  document, place, element and configuration and the pick's `selectionId`, `occurrencePath` and
  `workspaceMicroversionId`; the wizard keeps the newest 20 for each part as `clicks` in the
  stored plate; a match raises the quantity, flashes the row, sends nothing and writes the line
  `pick_repeat`. A stored part without `clicks` opens as before.
- A row that is waiting says "Taking longer than usual; still trying…" from the pick's first
  failure; a pick whose tries are spent removes its row and shows `NOT_ANSWERED`'s sentences,
  naming the part from the report's `where.part` when there is one.
- The answer to a stop (`STOPPED`) gives no pick and asks nothing again; `STOPPED_REQUEST` is
  heard and recorded only.

**The fake Onshape's page** (`onshape/fake/`) plays the click's seen shape, in a Part Studio and
an Assembly, a part changed since (`part-changed`, another microversion), the two answers to a
stop, the pending answer, and an address that always carries a user and a company. Each is
marked SEEN Sun 2026-12-06 or BELIEVED in `fake-onshape.js` and in
[the integration's details](../../../../onshape/README-details.md#the-fake-onshapes-page).

## Decisions where the design or the task was open

- **"Longer than 15 s" is the whole wait**, not the countdown left, so the links do not vanish
  as the countdown passes under 15 s. With the policy's waits they first show at 36.2 s.
- **Below 15 s the line has no link at all.** The two links replace Retry now; Try now does
  what Retry now did (every waiting request at once, the counts kept).
- **Stop applies to requests on the board** (failing ones). A request whose attempt is being
  made parks when that attempt fails; a request on its first attempt is not stopped. Stop does
  not reach the resubmission of a plate while the slice service stops, which waits off the board
  and shows nothing on the panel line.
- **The line at another request's answer** goes only when that answer woke everything waiting
  (as before, in the usual case of one failing request); it stays while a request waits that the
  answer could not wake, since the red line with Try again must not vanish at the page's lines
  every two seconds.
- **The three tries count answers, not attempts**: an attempt with no answer, or answered with
  another quiet code, spends no call to Onshape and does not count. Try again does not reset the
  count.
- **`GET /api/me` is capped whenever it names a company.** The page cannot know whether the
  user's groups lack it; when they do not, the front server answers from the cookie and the cap
  never binds.
- **The 12 attempts in 60 s** are held by a window over the request's own attempts, kept across
  Try again and reset only by a rate-limited poll's pause and a trip by Connect, which are
  answers, not failures.
- **The waiting row shows from the first failure** of a pick (`slowAfterS: 0`), not after the
  4 s of an upload: a pick's three tries pass in about 2.4 s, so 4 s would show it almost never.
- **The tries-spent sentence** keeps the report's `code` (so lines and tests say which answer
  it was), with `retryable` true and `detail` "three tries spent: " and the report's.
- **A click with no `selectionId` or no `workspaceMicroversionId` has no memory** and is always
  exported; a merge by bytes adds a click's memory to the listed part.
- **The fake's clicks use the examples' ids** (`JHD`, the examples' instance ids), not the
  owner's: the fake Onshape's interface knows only the examples'. The shape is
  the seen one. The three selection-answer examples were changed to that shape, since the
  contract says the fake plays them; `part-id-selectionId` is gone (the main click is it) and
  `part-id-partId` was added for the reader's first row.
- **The Connect page is centred too**, so that "as on the Connect page" is true; its markup is
  the front server's and unchanged, only `open.css`.
- **The join of picks to the Parts step** moved from `main.js` into `panel-picks.js`, so the
  Node test drives the same code as the page.

## What is believed of Onshape, and where its reading lives

| Believed | Where |
|---|---|
| `SUCCESS` and the answer's `messageId` on a click's answer | `onshape-panel.js`, its opening comment; `fake-onshape.js` |
| The workspace's microversion changes whenever the part changes (a repeat click relies on it) | `onshape-panel.js`, `clickOf` and its opening comment; `fake-onshape.js`, `part-changed` |
| `partId`, `bodyId`, `entityId`, `occurrence.path`, `path` as other names of the part and path | `fake-onshape.js`; the front server's reader table |
| `applicationInit` needed before any answer; a message without the three ids refused | `fake-onshape.js` |

Seen Sun 2026-12-06 and so marked: `requestSelection` for `BODY` answered; a click's entry
`{selectionType: 'BODY', selectionId, workspaceMicroversionId}` with `occurrencePath` in an
Assembly; `PENDING` with `selections` empty; the two answers to a stop; the user and the company
in the panel's address.

## Corrections needed in files this unit does not own

- [The Onshape integration and the front server](../../../../contracts/onshape-front-server.md)
  (unit FRONT): the page's lines gain the kind `pick_repeat` (`pick_number`; not kept without a
  sign-in), which the front server must keep, or it is counted `unknown` and dropped, and which
  the report `panel` should show; `pick_heard`'s `status` may be `STOPPED`; the browser half's
  exports gain `clickOf` and `NOT_ANSWERED`, `createOnshapePanel` the option `repeat` and the
  events `waiting` and `repeat`, and `part` carries `click`; "The fake Onshape" gains the two
  answers to a stop and the user and company always in the address;
  [the examples' README](../../../../contracts/examples/onshape-front/README.md) should mark the
  selection answers' new shape seen Sun 2026-12-06.
- [The contract of the wizard and the front server](../../../../contracts/wizard-front-server.md),
  "The wizard's built files": one phrase ("the later waits doubling from it") was changed to
  the new ratio, outside the retrying section proper.
- `together/tests/test_browser_onshape_panel.py`, outside this unit's folders, was changed by
  one word: the joined click now reads its part id from `selectionId`, since the fake plays the
  seen click, which has no `partId`. Without it the joined suite fails on this branch.

## Suites, as last run

- `make -C wizard test`: 1,604 page tests and 370 tool tests passed, quiet.
- `make -C onshape test`: 89 tests passed, then the contracts' five check scripts.
- `make -C wizard test-browser`: 404 passed in 213 s.
- `make -C together test`: 14 passed in 27 s, after the one change below.

## Not done

- **Pictures** of Connect in place and of the two links by the wizard's look tooling: the
  look scripts open the page alone, not in the fake Onshape's page, so a picture of Connect in
  place needs a new script; not cheap, not made. `look.py`'s amber picture now walks to the
  first wait with the links, but was not run, so its pictures in the phase 2 look folder are the
  old ones.
- Nothing here has met real Onshape. The front server's side of each seam (the renewal at
  opening, the second route for an assembly, rule 6, `pick_repeat` kept) is the other units'.
