# Phase 4 after its first use: the record of unit FRONT

Written Sun 2026-12-06, Pacific time. Unit FRONT of the fixes after the owner's first use
of the panel in real Onshape, built on the branch `afu/front` from
`phase-4/after-first-use`, against
[the design of that day](../../../specs/2026-12-06-phase-4-after-first-use-design.md),
[the retry audit](retry-audit.md),
[the Onshape integration and the front server](../../../../contracts/onshape-front-server.md)
and [the wizard and the front server](../../../../contracts/wizard-front-server.md). No
question was asked; where something was open, the simplest reading that fits the design was
taken and is written below. Nothing here called Onshape, Railway or Cloudflare, no fixed
port was used, and no server was left running.

## What was built

Everything is in `front/` and the contract text this unit owns; the front server's details
file says where each lives
([Retrying](../../../../front/README-details.md#retrying),
[Renewing Onshape's tokens](../../../../front/README-details.md#renewing-onshapes-tokens-phase-4),
[A pick into a part](../../../../front/README-details.md#a-pick-into-a-part), items 12 to 16 of
[Phase 4](../../../../front/README-details.md#phase-4-inside-onshape)).

1. **The retry policy's figures in one module**, `penguin_front.retrying`: first wait 1 s,
   ratio 1.414, ceiling 60 s, spread a tenth either way, at most 12 attempts in any 60 s,
   with `Waits` (`take`, `reset`). Following a slice job, storing a sliced file and
   collecting at start use it in place of the old 1 s doubling to 30 s; each goes on until
   it succeeds or the front server stops, as before. `tests/test_retrying.py` holds the
   sequence, the spread, the reset and the bound of 12 a minute; the loops' own tests hold
   their waits.
2. **A `5xx` to a pick's call is a failure of that call, made once in the request**:
   `tests/test_pick_calls.py` counts one call of `kind`, `parts`, `export` and `download`
   each answered `5xx`, the answer `503 onshape.unreachable`. This behaviour was already
   the code's (the audit says so), so this test passed when first run; it now holds it.
3. **The second route for an assembly** (`Pick.by_bill_of_materials`): on the definition's
   `5xx`, the bill of materials' top level (step `bom`), the row whose
   `relatedOccurrences` holds the path's first id (`pick_reading.bom_row`), a part row with
   a one-id path exported from its source, a sub-assembly row's definition at its
   `itemSource` (step `sub_definition`, `linkDocumentId` the open document for a source in
   another document) walked with the existing walker, standard content refused as now,
   every failure `onshape.pick_unreadable` naming the step in its `detail` and in the pick
   line's new field `second_route`. Both answers are kept in memory as the others are, a row
   or path missing from a kept answer asks again once, and each call has its
   `onshape_call` and `onshape_answer` lines. `tests/test_pick_second_route.py`.
4. **The instance id with a slash**: `pick_reading.INSTANCE_ID`, the part id's form, then at
   most one `/` and more of that form. Part ids keep their form without a slash.
5. **The sign-in checked at opening**: `GET /api/me` with `X-PenguinSlicer-In: onshape`,
   from a cookie with tokens, renews them when expiring (`token_renewal.opening`, the same
   300 s); renewed, `200` with the new cookie; refused, `401 front.not_signed_in` at once; no
   answer, `503 front.onshape_unreachable`. Its line is `onshape_renewal` with `why`
   `opening`.
6. **The renewal's form**: PenguinCAM's `refresh_access_token` on `origin/main` was read,
   with the code exchange beside it. Address (`https://cad.onshape.com/oauth/token`, the
   front server's default, which `deploy/settings.toml` does not override), the client's id
   and secret in HTTP Basic, the fields (`grant_type`, `refresh_token`, nothing else) and the
   content type were already the same; the content type is now written out as PenguinCAM
   writes it, for both the renewal and the exchange. The stand-in records each request to
   the token address by its shape and a test holds the renewal to PenguinCAM's. A refusal's
   `error` and `error_description` go into the renewal line's `reason`, the renewal token
   and every address's query hidden, cut to 200 characters.
7. **The fake Onshape's interface**: SEEN Sun 2026-12-06 marked in
   `front/tests/onshape_standin.py`, in `pick_reading.py` (`selectionId`,
   `occurrencePath`, the units, a linked part's version) and in
   [the examples' README](../../../../contracts/examples/onshape-interface/README.md): the
   export's redirect to another Onshape host that takes the token, the units, a linked part
   exported from its own document's version, the 4-call first pick with one download, the
   definition's `500` with Onshape's error body, answers of `500` not counted. The fake gains
   `definition_fails`, the bill of materials and the linked sub-assembly's definition, and
   three files under `contracts/examples/onshape-interface/`: `assembly-bom.json`,
   `sub-assembly-definition.json` (made up) and `definition-internal-error.json` (the seen
   body, its support code made up).
8. **Documents**: the front server's guide and details, the contract of the Onshape
   integration and the front server (the second route, the two steps, the lines, each call
   once), the `GET /api/me` section of the contract of the wizard and the front server, and
   the log lines' example file.

## Decisions where the design was open

- **The spread in the front server's loops.** The policy's spread of a tenth either way is
  drawn from `random.random` through `retrying.draw`, read at each wait; the fast suite's
  `conftest.py` sets it to the middle for every test, so each existing test of a wait knows
  the exact figure, and `test_retrying.py` holds the spread itself with its own draws. The
  lines carry the wait drawn, to the millisecond.
- **Every failure of the second route is `onshape.pick_unreadable`**, a `402` and a `429`
  of its two steps included, as the task says. Two things are not the route's own failures
  and stay as for any call: the pick's 60 seconds (`onshape.took_too_long`) and a second
  `401` (`front.not_signed_in`). A row of standard content, and an instance of standard
  content in the sub-assembly, are `onshape.standard_content`, as now.
- **Only a status of 500 or above to the definition takes the route**; the definition not
  answering at all (a time-out, no connection) is still `onshape.unreachable`.
- **The bill of materials' query** is `indented=true&multiLevel=false`, believed from the
  OpenAPI description's parameters to give the top level; the answer seen had `type`
  `topLevel`, but which query the owner used to save it is not known.
- **A row's kind** is read from `itemSource.partId`: given, a part; empty or absent, a
  sub-assembly (as seen: the sub-assembly rows had `partId` `""`).
- **A row's name** is the value under the header whose `propertyName` is `name`; a part row
  without one is named by its part id. A sub-assembly row's name is never the part's.
- **A source in the open document** (a row, or a sub-assembly) is read at the open
  document's own place, as the existing linked-part rule does for instances; another
  document's at the row's place with `linkDocumentId` the open document. A part found in the
  sub-assembly's definition that is not of the open document is exported through the open
  document too (`linkDocumentId`), whichever document the sub-assembly was in.
- **What is kept** of the route: the tables `bom` and `sub_definition` of the existing
  memory, `KEPT_S` (600 s), the sub-assembly's definition keyed by the user and the place
  asked. A later pick in that assembly asks the definition again (its `500` is not counted,
  as seen), then answers from memory.
- **The instance id's form**: one `/` with the part id's set on both sides, not only digits
  after it, since an instance id is only compared and never enters an address; no empty
  side, no second slash, no `.`, `%`, `?`, space or backslash.
- **The opening check applies to every `GET /api/me` from the panel**, since the front
  server cannot tell the page's first from a later one; outside the panel nothing changes.
  A refusal there is `front.not_signed_in` even the first time, where a pick's is still the
  quiet retry `front.sign_in_renewing`; so the tests that held the quiet retry and the
  "expiring" renewal through `GET /api/me` now hold them through a pick.
- **Where the reason goes**: the line `onshape_renewal` (outcome `refused`), as `reason`;
  `null` when the body gives neither field as text. `onshape_token` is unchanged.
- **The log's panel report** needs no change: the two new steps appear in the story as any
  call does, and the heading counts only calls answered 200 to 399, so the definition's
  `500` is not counted, as Onshape does not count it.

## How the bill of materials example was made free of the owner's data

The saved answer (`bom-as-seen.json` in the session's scratch folder, 1,505 lines) was read
by its structure only, never printed whole. A script in the scratch folder, not in the
repository, wrote the example: the structure and field names kept, the first sub-assembly
row (another document, at a version) and the part row (the open document, in a workspace)
kept of five; every 24-hexadecimal id replaced by a made-up id (the ids the fake's other
files use for the open document, its workspace and elements, new ones `…0d01` to `…0d03`
for the linked sub-assembly, `…b001` onward for every other); every address rebuilt on
`cad.onshape.com` from the made-up ids, its query values replaced; every other text,
`propertyName` values that were ids included, replaced by random letters and digits in the
same pattern; every decimal replaced; the two instance ids, the part id, the two names and
the configurations set to made-up values. A second script then searched the made file for
every string, every key and every run of three or more letters or digits of the original:
what it found was only field names (`itemSource`, `relatedOccurrences`, …), Onshape's own
type words (`STRING`, `ENUM`, `VALUE_WITH_UNITS`, …), `cad`, `onshape`, `com`, `https`,
`api`, `assemblies`, `documents`, `default`, `topLevel`, `2.1` and the made-up values chosen
here (`JHD`, words of "Linked Bracket Assembly" and "Shooter Hood Rib"). No name, id or free
text of the robot or the owner reached the repository. Neither script nor the saved answer
is committed.

## What is believed of Onshape, and where its reading lives

- That a sub-assembly's definition answers where the whole assembly's does not, and holds
  its lower levels: the second route's `sub_definition` step; the fake's
  `sub-assembly-definition.json` is made up, not seen.
- That `indented=true&multiLevel=false` gives the top level: `picks.BOM_QUERY`.
- That `wvmType` `m` may appear: `pick_reading.BOM_PLACES` (only `v` and `w` were seen).
- That `linkDocumentId` the open document reaches a sub-assembly and its parts in another
  document, whichever document links which: `Pick._place_of_row`, `Pick.of_instance`.
- That the refusal's body of a renewal carries OAuth's `error` and `error_description`:
  `onshape.reason_of`.
- That a renewal is not counted against the year's calls (the design's table).

The reading of every row is in `front/src/penguin_front/pick_reading.py` (`INSTANCE_ID`,
`bom_row`, `BOM_PLACES`, `BOM_NAME_PROPERTY`) and `picks.py` (`BOM_QUERY`), each marked SEEN
or BELIEVED there; the fake's answers in `contracts/examples/onshape-interface/` with its
README's table.

## Corrections needed in text this unit does not own

- [The wizard and the front server](../../../../contracts/wizard-front-server.md),
  "Renewing Onshape's tokens": its list should gain the renewal at opening (`why`
  `opening`, a refusal there `front.not_signed_in` at once), which this unit wrote only in
  the `GET /api/me` section it owns; its second bullet about `GET /api/me` naming a company
  still holds.
- The joined suite's stand-in (`together/joined/onshape.py`) does not serve the second
  route's files; the examples' README and the contract now say the route is held by the
  front server's suite alone. Whether the joined suite should play it is the joined
  suite's owner's to decide.

## Suites

- `make -C front test`: 3,469 passed, quiet, about 35 to 45 s on this machine.
- `make -C front coverage`: 100 % of lines and branches. Two lines outside this unit's
  change (`answers.body_up_to` without a length, `Onshape.call` past its limit) were found
  uncovered and given a test each. One run under coverage failed
  `tests/test_real_relay.py::test_fifty_held_syncs_beside_forty_progress_streams_leave_short_requests_answered`
  once; it passed three times alone and in the next whole coverage run. It is not this
  unit's code; it is a finding for whoever owns that test, to confirm on a quiet machine.
- The contracts' five check scripts: each reports itself in step.

## What is not done

- Nothing here has met real Onshape; the second route, the opening check and the renewal's
  reason wait for the owner's next use of the panel, whose log says which step a failing
  pick reached and why Onshape refused a renewal.
- The page's side of every seam (the three tries, the opening request before
  `requestSelection`, Connect at once on `401`, the repeat click that costs nothing) is
  unit PAGE's; the connector's waits are unit CONNECTOR's.
- The cause of the `400` to the renewal of Sun 2026-12-06 is not known: the request was
  already PenguinCAM's in address, credentials, fields and content type; the remaining
  differences are the HTTP client's own headers (`User-Agent`, `Accept-Encoding`), which
  are not changed. The next refusal's `reason` is the evidence.
