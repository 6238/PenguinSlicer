# Phase 3, lane `wizard`: the record

Built on Sat 2026-12-05 (Pacific), on the branch `phase-3/wizard` from `phase-3/hosting`, by an
agent with the owner away. Everything here is tested against the wizard's two fake front servers
(the Node one in `wizard/tests/fakes/front_server.js`, the Python one the browser tests use in
`wizard/tests_browser/fake_front_server.py`); nothing has met the real front server's sign-in, which
the lane `front-signin` builds at the same time from the same contract.

## What is built

As [the wizard's details](../../../../wizard/README-details.md#phase-3-hosted) list under "By
phase", each with an "As built, phase 3" paragraph in its section:

- **The page's home** (`wizard/src/home.js`): the three things that differ between a tab and
  Onshape's panel, each one replaceable piece: how the trip to Onshape is made (`trip`), whether
  there is a Sign out link (`signOut`), and whether and how the current group is chosen
  (`offersGroups`, `chooseGroup`). The page uses `tabHome`.
- **Signing in.** The trip at a quiet moment, which now also waits while anything is open over the
  panel (a confirmation, the Send menu, the printer details, the change details, the group details,
  the colour key, the layer preview's "?"). A page that comes back from its trip and is refused
  again shows the failed trip's message in place of the step (the front server's two sentences,
  "Your parts, layout and settings are kept in this browser.", Sign in with Onshape), with only the
  header's first line kept, and leaves again only when the button is pressed. Every request refused
  after that waits for nothing.
- **Sign out**, the quiet link on its own line under Back and Next on every step: `POST
  /api/signout` with the mark, then every storage write finished, then `/signed-out`.
- **The current group.** The group details for a user in several groups (the name a button in the
  mockup's accent-link look, a joined box of one row a group, the current one checked; closed by
  the name again, Escape or a click elsewhere); a change asks first when there is work to lose, then
  empties the plate, stores the choice and reloads the page into the new group. A
  `front.group_not_allowed` on any request for the current group reads `/api/me` afresh and changes
  to the first group in the same way, with the front server's sentence and "PenguinSlicer now uses
  …'s configuration and printer." in a notification after the reload. The same is found on
  opening, when the tab's plate or the stored choice names a group `/api/me` no longer lists.
- **The mark**, checked against the contract: every `POST`, `PUT` and `DELETE` carries
  `X-PenguinSlicer-Wizard: 1`, no `GET` does, and the page makes no request outside the module
  that adds it. Both fake front servers now refuse a changing request without it with
  `front.not_from_wizard` (marked BELIEVED in each fake: the contract's rule, built by the front
  server's lane), so the whole page suite and the browser suite show the page sends it.
- **The measurement of progress through the hosts**: `make -C wizard measure-progress-hosted
  BASE=<address>` (`wizard/scripts/measure_progress_hosted.py`), run by hand, never by a suite.

## Rulings (the owner may overrule)

1. **Changing the group reloads the page.** The guide says a click makes the other group current and
   clears everything; the page does that by emptying the plate, storing the choice and opening the
   page again in the new group, rather than resetting each module's state in place. It reads the new
   group's configuration and printer exactly as an opening does and cannot leave a module holding
   the old group's state. The cost is a moment's navigation after the user's own click. The guide now
   says so.
2. **A lost group found on opening is said too.** The guide describes the case only for a refused
   request. A user who has left a company meets it first when the page opens after signing in
   again, where `/api/me` no longer lists the group and the page would have opened an empty plate
   in another group with nothing said. The page then asks `GET /api/configuration` once naming the
   lost group, and on `front.group_not_allowed` shows the same two sentences. It drops the tab's
   plate of the lost group, as at any change of group.
3. **If the first group is itself refused**, the page does not reload (it would be refused again)
   and shows the refusal as a red notification.
4. **The failed trip's message is red** (the message kind that holds the user), with the front
   server's `message`, then its `remedy`, then the wizard's sentence, then the button, as the details
   list them.
5. **A `<select>` menu open does not hold the trip**: the page cannot see the browser's own menu.
6. **The group details have no title** and their rows carry only the group's name; the name's tooltip
   is "Choose which configuration and printer to use".
7. **The measurement compares the stream with asking**, not with the front server's log as the
   details first said: asking is a short request no host holds, both are timed on one machine's
   steady clock, and nothing needs reading from the log bucket. The details now say so.

## Contract

No change to [the contract](../../../../contracts/wizard-front-server.md): what the page needs of
signing in, signing out, the current group and the mark is all there. The front server's lane must
match, as the contract already says: `POST /api/signout` answered `200 {}` signed in or not and
checking the mark; `GET /signed-out` needing no sign-in; `front.group_not_allowed` (`403`) for a
group the cookie does not list, also on a `GET`; and on a `GET /` with no sign-in the `302` to
`/signin?return=…`.

## What the joined test should walk

Once both lanes are merged, with the real front server and its sign-in stood in by the Onshape
fake the front server's lane builds (the development identity cannot show these):

1. A page whose cookie the front server stops reading (the cookie key replaced) makes the trip at
   a quiet moment and comes back to the same step with the plate as it was, saying nothing.
2. A trip whose callback the front server refuses (`front.sign_in_refused`) ends on the front
   server's failed sign-in page, not the wizard's.
3. Sign out from the Parts step: the cookie removed, `/signed-out` shown, nothing leaving for
   Onshape by itself; signing in again as the same user finds the plate.
4. A changing request from another origin, and one without the mark, refused `front.not_from_wizard`
   by the real front server while the page's own work goes through.
5. A user in two groups changes group with a part on the plate: confirmation, reload, the second
   group's configuration; then the user is removed from that company and signs in again: the page
   opens in the first group with the two sentences.
6. The measurement command run against the joined front server on loopback (`BASE=http://…`), as a
   check of the command itself before it is run against the hosted address.

## What could not be verified inside the container

- Everything against real Onshape and the real front server's sign-in (the lane `front-signin`,
  then the joined run and the hosted trials).
- Whether progress reaches the page unheld through Cloudflare and Railway: the command exists and is
  tested against a fake on loopback; it needs the hosted service and a signed-in cookie, which only
  the owner can give (`PENGUINSLICER_COOKIE`, the value of the browser's `penguinslicer` cookie after
  signing in at the hosted address).
- The look of the group details, the failed trip's message and the Sign out line in the owner's
  Chrome; there is no `look-` target for them yet.

## For phase 4

What phase 4 changes, and nothing else: a home for the panel beside `tabHome` in
`wizard/src/home.js`, chosen in `wizard/src/main.js` when the page is opened with `in=onshape`:

- `trip`: show Connect in place of the step and open `/signin?window=1&return=/` in a small window,
  listening for the window's message from the front server's own address; on `signed_in` go on with
  the refused request (the sign-in module's `refused` returning true holds it; a `resume` beside
  `again` would let it go on), on `sign_in_failed` the same message in place of the step with
  Connect (`onFailed` with the report);
- `signOut: false` (the link stays hidden);
- `offersGroups: false` and a `chooseGroup` that returns the document's group; the requests then add
  the panel's headers (`X-PenguinSlicer-In`, the document, the user and the group when Onshape gives
  them) in `wizard/src/api.js`'s `headersFor`.

## Files outside the lane's folder

- [This record](wizard.md).
- Not touched, for the orchestrator to bring up to date at the merge: the wizard's row in the root
  [CLAUDE.md](../../../../CLAUDE.md) table (phase 3 built against the stand-ins; the new target
  `measure-progress-hosted`) and [the plan](../../../plans/penguin-slicer-plan.md)'s "Where
  things stand".

## Results

- `make -C wizard test`: 1,539 page tests on Node in about 11 s and 360 tools' tests in about 21 s,
  passing, in random order; the contract scripts it runs pass.
- The browser suite: 391 tests in about 4 minutes, passing. One test of phase 2 changed: the Remove
  all question's placement, whose premise (no room under the button) no longer holds with the Sign
  out line in the footer; it now hides that line, as the panel in Onshape will have none.

## Commands

- The fast suite, the gate: `make -C wizard test` (the page's tests on Node in random order, then the
  tools' tests in pytest with pytest-randomly). A fresh worktree first needs
  `make -C wizard check-node sync`.
- The browser tests: `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright make -C wizard test-browser`;
  this lane's own are `tests_browser/test_signing_in.py`.
- The measurement, by hand: `PENGUINSLICER_COOKIE=<cookie> make -C wizard measure-progress-hosted
  BASE=https://penguinslicer.popcornpenguins.com` (exit 0 unheld, 1 held, 2 not made).
