# Phase 4 after its first use: the record of the join

Written Sun 2026-12-06, Pacific time. The join of the three units of fixes after the owner's
first use of the panel in real Onshape, on the branch `phase-4/after-first-use`, against
[the design of that day](../../../specs/2026-12-06-phase-4-after-first-use-design.md):
[unit FRONT](after-first-use-front.md) (`afu/front`), [unit PAGE](after-first-use-page.md)
(`afu/page`) and [unit CONNECTOR](after-first-use-connector.md) (`afu/connector`), merged in
that order after `origin/main` (already in the branch). No question was asked; each decision
is below. Nothing here called Onshape, Railway or Cloudflare; no fixed port was used; no
real-Orca suite was run; nothing was pushed.

## What the merge itself broke

Nothing at the merge: the three branches merged with no conflict, the two units' edits of
[the contract of the wizard and the front server](../../../../contracts/wizard-front-server.md)
falling in different sections. One seam was open, as unit PAGE's record said: the page writes a
new kind of line, `pick_repeat`, which the front server did not know, so it was counted
`unknown` and dropped. Fixed at its cause (below).

## The seams read on both sides

| Seam | Front server | Page | Agree |
|---|---|---|---|
| The sign-in checked at opening | `identity.py` calls `token_renewal.opening` for every `GET /api/me` with `X-PenguinSlicer-In: onshape`: renewed, `200` and the cookie; refused, `401 front.not_signed_in`; no answer, `503 front.onshape_unreachable` | `wizard/src/panel-headers.js` puts `X-PenguinSlicer-In: onshape` on every request; `main.js` calls `enterParts` (and so `requestSelection`) only once the opening has resolved opened, which needs `/api/me` answered `200`; a `401` sends the page to Connect | yes |
| A `5xx` from Onshape to a pick's call against the three tries | One call, then `503 onshape.unreachable` (`tests/test_pick_calls.py`) | `api.js` counts answers of `onshape.unreachable`, `onshape.asked_too_often`, `front.onshape_unreachable` and `front.sign_in_renewing`, failing at the third; `onshape-panel.js` turns that into `NOT_ANSWERED` | yes: at most three calls of a failing step per click |
| The second route for an assembly | `bom` and `sub_definition` steps, every failure `onshape.pick_unreadable` | Nothing new: the existing refusal and its sentence | yes |
| A repeat click | Sees no request; keeps the page's line `pick_repeat` | `clickOf`, `parts.repeatClick`, the line `pick_repeat` | yes, after the fix below |
| The answer to a stop | `pick_heard`'s `status` is free text of 40 characters, so `STOPPED` is kept | `NO_PICK` holds `STOPPED`; `STOPPED_REQUEST` heard and recorded only | yes |
| The retry figures | `front/src/penguin_front/retrying.py` | `wizard/src/page-constants.js` | yes: 1 s, 1.414, 60 s, a tenth either way, 12 in 60 s |
| The fake Onshape used by the joined suite | `together/joined/onshape.py` answers from `contracts/examples/onshape-interface/` | `onshape/fake/` plays the seen click with the examples' ids | yes: the joined click reads its part id from `selectionId` (unit PAGE's one-word change) |

## Changes made in the join

- **The front server keeps `pick_repeat`** (`panel_lines.KINDS`, field `pick_number`, not kept
  without a sign-in, like every pick line). Tests first, seen to fail (`unknown` 1, then
  `not_allowed` 0): `front/tests/test_panel_lines.py`, a repeat line and `pick_heard` with
  `STOPPED` kept, and a repeat line dropped without a sign-in.
- **[The Onshape integration and the front server](../../../../contracts/onshape-front-server.md)**,
  as unit PAGE's record asked: the line `pick_repeat` in the table and among the log's events;
  `pick_heard`'s `STOPPED`; `createOnshapePanel`'s option `repeat`, the export `clickOf`, the
  sentence `NOT_ANSWERED`, the events `waiting` and `repeat` and the `click` on `part`; what the
  wizard does with them, the opening gate before `requestSelection` included; and the fake
  Onshape's page answering a stop with the two messages and carrying a user and a company.
  [Its examples' README](../../../../contracts/examples/onshape-front/README.md) marks the
  selection answers' shape seen Sun 2026-12-06.
- **[The wizard and the front server](../../../../contracts/wizard-front-server.md),
  "Renewing Onshape's tokens"**, as unit FRONT's record asked: the renewal of every panel
  `GET /api/me`, and that its refusal is `401` at once while a pick's stays the quiet retry.
- **The joined panel test** (`together/tests/test_browser_onshape_panel.py`) also clicks the
  same part a second time once the page has asked Onshape's page again: the quantity goes to
  2, the front server prints the page's `panel_pick_repeat`, and the log folder holds one
  `pick` line and one `panel_pick_sent`. What only real processes show, said at the test: the
  click's memory is kept beside the part the real front server sent, and the real front server
  keeps the page's line. Run with the front server's fix taken out, it failed waiting for
  `panel_pick_repeat`; with the fix, it passes.
- **Living documents:** the plan's standing requirement "Retrying" and its "Where things
  stand" for phase 4; [the design of phase 4](../../../specs/2026-12-06-phase-4-onshape-panel-design.md)'s
  table of what is believed, its seen rows moved into a paragraph dated Sun 2026-12-06;
  [the owner's guide](../../../guides/onshape-panel-setup.md), each step's seen or believed,
  the repeat click, the waiting row, the large assembly, the renewal at opening and Try now and
  Stop; `CLAUDE.md`, the retry policy and where its figures live.

## Decisions

- **The joined suite does not play the second route.** Unit FRONT left it to the joined
  suite's owner. The route lives inside the front server and is held by its suite against the
  fake's files; joining it adds nothing a real process shows that the front server's tests do
  not, so `together/joined/onshape.py` is unchanged.
- **Seen in the design of phase 4** is only what the design of Sun 2026-12-06 lists as seen.
  The small window, Chrome keeping the storage, `server` in the address, `userId` being the
  sign-in's id, the filled configuration, equal bytes of two exports and the token exchange not
  being counted stay believed.
- **The panel's report needs no change** for `pick_repeat`: the story prints every
  `panel_` line as it is.

## Not done

- Nothing has met real Onshape; what is still believed is in the design of Sun 2026-12-06,
  "What is believed still".
- Pictures of Connect in place and of Try now and Stop (unit PAGE's record): no look script
  opens the page inside the fake Onshape's page.
- Stop does not reach the resubmission of a plate while the slice service stops (unit PAGE's
  record).
- [The retry audit](retry-audit.md)'s table of printer delivery describes the waits before
  this change; it is a dated record and stays as it is.
- One run under coverage in unit FRONT failed
  `test_real_relay.py::test_fifty_held_syncs_beside_forty_progress_streams_leave_short_requests_answered`
  once; it passed in every run here. A finding for that test's owner.

## Suites on the merged tree

Run twice in full, after the join's changes, both runs passing; the figures are the second
run's. The browser targets ran with `PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`.

- `make -C front test`: 3,471 passed in 35 s.
- `make -C wizard test`: 1,604 page tests and 370 tool tests passed.
- `make -C onshape test`: 89 passed, then the contracts' five check scripts.
- `make -C wizard test-browser`: 404 passed in 186 s.
- `make -C deploy test`: 269 passed.
- `make -C delivery test`: 3,101 passed, 147 deselected, 2,846 subtests.
- `make -C slice test`: 2,242 passed in 24 s.
- The contracts' five check scripts: each ok.
- `make -C together test`: 14 passed in 25 s.
