# Phase 4: the record of unit FRONT

Written Sun 2026-12-06, Pacific time. Unit FRONT of
[the plan of phase 4](../../../plans/2026-12-06-phase-4-onshape-panel-plan.md#unit-front),
built on the branch `phase-4/front` from `phase-4/onshape-panel`, against
[the design](../../../specs/2026-12-06-phase-4-onshape-panel-design.md),
[the Onshape integration and the front server](../../../../contracts/onshape-front-server.md)
and [the wizard and the front server](../../../../contracts/wizard-front-server.md). No
question was asked of the owner; where something was open, the design's recommendation was
taken, else the simplest thing that fits. Nothing here called Onshape, Railway or
Cloudflare, and no fixed port was used.

## What was built

Every item of the plan's unit FRONT, against the fake Onshape's interface only
(`front/tests/onshape_standin.py`); the front server's details file says where each lives,
under [Inside Onshape's panel](../../../../front/README-details.md#inside-onshapes-panel-phase-4).

1. `GET /` with `in=onshape`: a page id for every load, the line `panel_page`, the Connect
   page with the contract's markup exactly, and the panel's tags in the wizard's page
   (`penguin_front.panel`).
2. `GET /open/<file>` from the wizard's built folder `open/`, no sign-in; a test builds the
   folder itself.
3. The small window: `window` and `page` kept in the trip's cookie, its last page for every
   ending (the development identity's and a front server not set up included), the trip's
   lines with `window` and `page_id`.
4. The framing rule for every Onshape host (`https://onshape.com https://*.onshape.com`),
   `PENGUIN_ONSHAPE_EXTRA_ORIGIN` (refused when hosted, added to `frame-ancestors`) and
   `PENGUIN_PANEL_LINES_S`; a test reads `deploy/settings.toml` for the absence of both.
5. A different user (`panel_user_mismatch`), and `GET /api/me` naming a company: one read of
   the groups, the company kept straight after the first group (`penguin_front.groups_again`).
6. Renewing the tokens: before a call when expiring, once on a `401`, one at a time for a
   user, the spent token's pair shared for 120 s, a refused token remembered for 600 s, the
   newest pair written when the cookie is moved on (`penguin_front.token_renewal`).
7. `POST /api/onshape/parts`: the reader's table, resolving in a Part Studio and an Assembly,
   the units, the export with its redirect followed by hand, the memory, the 60 s bound, 30
   picks a minute, every refusal of the contract, and the lines `pick`, `onshape_call` and
   `onshape_answer` (`penguin_front.picks`, `penguin_front.pick_reading`).
8. `POST /api/onshape/lines` with its kinds, the reduced set without a sign-in and its four
   limits (`penguin_front.panel_lines`).
9. The log command's report `panel` (`--report panel --since 2h`) and the downloads after a
   redirect counted apart in the report `onshape`.
10. The fake Onshape's interface serving `contracts/examples/onshape-interface/`, every
    behaviour marked BELIEVED.
11. `front/README.md` and `front/README-details.md` brought to the design's "Differences";
    `COPY onshape/src` in `front/Dockerfile` and `onshape/src/` among the front service's
    `folders` in `deploy/settings.toml`.

Commits: `1f0ef76` (the code and the tests), `4333183` (the image and the folders), and the
documents' commit after them.

## Suites

- `make -C front test`: 3,363 passed in about 31 s, quiet (about 50 lines).
- `make -C front coverage`: 100 percent, as before.
- The five contract check scripts: all pass.
- `make -C deploy test`: 269 passed (the folders line).
- `make -C wizard test`: 1 failure, not this unit's: `slicing.test.js` "the wizard's set of
  the service's codes is the contract's" fails because `contracts/error-report.md` now
  lists `onshape.allowance_spent` as a failure of the service and the wizard's set lacks it.
  It fails the same way on `phase-4/onshape-panel`; unit BROWSER owns it.
- `PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright make -C wizard test-browser`: 391 passed.
- `make -C onshape test`: not run; `onshape/` does not exist on this branch (unit BROWSER
  makes it).

## Decisions the design and the contracts did not settle

| What | Decided | Why |
|---|---|---|
| What is kept of Onshape's answers about elements | Keyed by the user as well as the document, place, element and configuration | So that no answer of Onshape's (a part's name in a refusal) reaches a user Onshape did not give it to; it costs a second user of the same element its own first calls |
| How the 60 s are divided | Each call's own time-out is the smaller of what is left and its share: 10 s for a call that answers JSON, 45 s for each hop of the export | A time-out within its share is Onshape not answering (`onshape.unreachable`); one cut by what is left is `onshape.took_too_long` |
| The bound and the last hop | The time is checked after every call, the last download included: bytes that arrive past 60 s are `onshape.took_too_long` | The contract's bound is on the calls together |
| A `401` of a download after a redirect | Not renewed for; `onshape.export_failed` | A renewal there would need the export made again |
| A `401` of the units call | Renewed for, as every call; a second is `front.not_signed_in` | The rule for `401` is the contract's for every call; "the units call never fails a pick" is read as of Onshape's other answers |
| The sizes of the memories of renewals | 10,000 entries each, the newest pair kept 3,600 s, 64 locks chosen by the user key | Far above one front server's users in an hour |
| The reader's table beyond the design's rows | `partId`, `bodyId`, `selectionId`, `entityId`; `occurrencePath`, `occurrence.path`, `path` | PenguinCAM's CNC panel and print prototype read these |
| A part id and an occurrence path | 1 to 100 of `[A-Za-z0-9_:+=-]`; a path of 1 to 32 such ids | The prototype's set; 32 levels far past any assembly |
| An Assembly's part whose body type is not solid | Refused `onshape.not_a_solid` when the definition's `parts` says so; exported when it says nothing | The definition is the one answer at hand that may say |
| A configuration over 2,000 characters in a request | Cut to 2,000, not refused | The page cuts it so; the server does the same |
| `groups_read_again` when Onshape refuses | `failed` `refused` with the `status`; the answer as the cookie has it | The contract's `failed` is "the code answered", and the answer is no error |
| A Connect page's extra tags | `penguinslicer-onshape-extra-origin` and `penguinslicer-panel-lines-s` are written only into pages answered with `in=onshape` | A page in a tab has no use for them |
| The `error` line | Carries `page_id` whenever the request carries one in its form, not only on a failed trip | Every line a load causes carries its id |
| The token to a hop on one machine | See the first contract gap | |

## Contract gaps

Each is built to the smallest reading that fits; unit JOIN applies the corrections it
accepts.

1. **The token and the redirect on one machine.** The contract sends the token only to an
   `https` host under `onshape.com` and follows a redirect only to `https`. The fake
   Onshape's interface is plain HTTP on loopback, so the joined test could not export. Built:
   a hop is also followed, with the token, to the origin of Onshape's interface as the
   front server's setting names it (`PENGUIN_ONSHAPE_API_URL`; hosted, `cad.onshape.com`).
   Correction: add that origin to both rules.
2. **Two sentences without a name.** The contract gives `onshape.standard_content` and
   `onshape.part_too_detailed` only a sentence with the part's name. Built for the case of no
   name: "What you clicked is from Onshape's standard content, so it was not added." and
   "The part you clicked is too detailed to print here: it is larger than 7.5 MB, so it
   was not added." Correction: add both to the table of the refusals.
3. **The report in the small window's last page.** The contract reads "with `<` written
   `<`", which loses its escape. Built: every `<` written `<`. Correction: the text.
4. **`groups_read_again` when Onshape refuses** the read with a status that is not
   "Onshape did not answer": `failed` `refused` with `status`. Correction: name that value.
5. **`onshape_renewal` for a cookie with no renewal token:** `outcome` `refused_again` with
   a `detail`, answered `front.not_signed_in`. Correction: name the case.
6. **`onshape_call`'s `endpoint` for a hop to another host:** its host and path, no query.
   Correction: say so beside `location_host`.
7. **`onshape_call` without a pick:** `step` is set for the sign-in's two calls too (`who`,
   `groups`), and `rate_limit_remaining` is on every line (`null` when absent).
8. **The development identity in the panel.** A panel context's user of Onshape's form can
   never equal the development identity's `dev-user`, so a page in the fake Onshape's page
   that sends `X-PenguinSlicer-Onshape-User` while the development identity is signed in is
   answered `front.not_signed_in` on every `/api/` request. The joined test signs in through
   the stand-in for Onshape and is not met by it; the fake page should send the stand-in
   user's id (`5f1e0c2a9b3d4e6f7a8b9c0d`) or none.
9. **A link left broken for JOIN.** `docs/architecture.md` links to the guide's section
   "Two requests renewing the tokens at once", which the design replaced with what is built
   and this unit removed; the guide's
   [Renewing Onshape's tokens](../../../../front/README.md#the-cookie-and-why-there-are-no-sessions)
   paragraph is now its place.

## What the code believes of Onshape, and where its reading lives

Nothing of a pick has been seen from Onshape. Each row is BELIEVED and is the first suspect
when the record of a real pick disagrees; a calibration run changes the row or the fake's
file, not the code around it.

| Belief | From | Where it is read |
|---|---|---|
| A body's pick names its part `partId`, else `bodyId`, `selectionId`, `entityId` | The CNC panel (for a face), the print prototype | `pick_reading.PART_ID_ROWS` |
| An Assembly's pick carries `occurrencePath`, else `occurrence.path`, `path` | The print prototype | `pick_reading.PATH_ROWS` |
| The list of elements: a list of `id` and `elementType` (`PARTSTUDIO`, `ASSEMBLY`), narrowed by `elementId` | The prototype | `pick_reading.element_kind`, `picks.PART_STUDIO`/`ASSEMBLY` |
| A Part Studio's parts: `partId`, `name`, `bodyType` (`solid`) | The prototype; OpenAPI `BTPartMetadataInfo` | `pick_reading.part_in_studio`, `SOLID` |
| An assembly's definition, its sub-assemblies matched by document, element, microversion and configuration; `isStandardContent`; `parts[].bodyType` | OpenAPI `BTAssemblyInstanceInfo`; the prototype's rule | `pick_reading.walk`, `body_type_in_definition`, `instance_source` |
| An instance's name ends ` <n>` | The prototype | `pick_reading.INSTANCE_NUMBER` |
| The units: `defaultUnits.units`, key `LENGTH`, `INCH` | OpenAPI `BTUnitInfo` for the list; the key and values a guess | `pick_reading.units_of` |
| The export's parameters, the `Accept` value, `inch`/`millimeter` | The prototype; OpenAPI names | `picks.EXPORT_ACCEPT`, `EXPORT_UNITS`, `CHORD_TOLERANCE`, `ANGLE_TOLERANCE` |
| The export answers a redirect to an Onshape host that takes the token | Onshape's documentation; the prototype | `picks.may_follow`, `picks.token_may_go` |
| `X-Rate-Limit-Remaining` on every answer, `Retry-After` on `429`, `402` for a spent allowance | Onshape's documentation of errors | `onshape.Answer.rate_limit_remaining`, `picks.Pick.refuse_status` |
| A renewal gives a new renewal token and spends the one used, and is not a call | The OAuth guide; the limits page | `token_renewal`, `onshape.Onshape.renew` |
| `userId` in the panel context is the id the sign-in reads | Belief | `identity.signed_in` (the page's loop guard is the browser half's) |
| The 24-hexadecimal form of every Onshape id | PenguinCAM's production check | `panel_rules.ONSHAPE_ID` |

## What is not done

- Nothing has met real Onshape or real Chrome: every row above waits for the first hosted
  use, which the lines `panel_page`, `pick`, `onshape_call` and `onshape_answer` record.
- The front server's half is not joined with the browser half (unit JOIN's); the joined
  test and `together/joined/onshape.py` are JOIN's.
- The image is not built here: docker cannot run in this container.
- The guide page [the Onshape panel's setup](../../../guides/onshape-panel-setup.md) is
  JOIN's to write.
- Tests were written beside the code in the same sitting, not each strictly before it; the
  riskiest checks were mutated by hand and seen to fail (a redirect's query put in the
  line, the shared renewal disabled, the 60 s check after a call weakened, which found a
  missing test of the last hop, now added).
