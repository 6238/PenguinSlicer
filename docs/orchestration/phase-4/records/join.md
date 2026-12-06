# Phase 4: the record of unit JOIN

Written Sun 2026-12-06, Pacific time. Unit JOIN of
[the plan of phase 4](../../../plans/2026-12-06-phase-4-onshape-panel-plan.md#unit-join), on the
branch `phase-4/onshape-panel` after the merge of unit FRONT's and unit BROWSER's branches
([the record of unit FRONT](front.md), [the record of unit BROWSER](browser.md)). No question
was asked of the owner; each decision is below. Nothing here called Onshape, Railway or
Cloudflare; no fixed port was used; no real-Orca suite was run.

## What the merge itself broke

Nothing. Every suite passed on the merged tree before any change of this unit, but for two
environments not yet made in this worktree (`deploy/` and `delivery/`, installed and then
passing). The failure each builder reported of the other half was already gone: the wizard's
set of the service's codes holds `onshape.allowance_spent` (unit BROWSER added it), and the
front server's count of the contract's requests is 36 (unit FRONT's suite passes).

## The seams read on both sides

Each was read in the code of both halves, and then met in the joined test. None disagreed.

| Seam | Front server | Browser half and wizard | Agree |
|---|---|---|---|
| The Connect page's markup against its script | `penguin_front.panel.CONNECT_PAGE` | `onshape/src/open/connect-page.js`: `#connect`, `#connect-message`, `#connect-remedy`, the three tags | yes |
| The small window's last page against its script | `penguin_front.plain_pages`: `data-outcome`, `#window-end-report`, every `<` written `<` | `onshape/src/open/window-end-page.js`, `JSON.parse` | yes |
| `POST /api/onshape/parts` | `picks.checked_form`: `context`, `pick`, `pick_number`, `message_id`; the context's field names | `onshape-panel.js` `make`, `open-context.js` `PARAMETERS` | yes |
| `POST /api/onshape/lines` | `panel_lines.KINDS` | `open-lines.js`, the kinds and fields each page sends | yes |
| The headers | `X-PenguinSlicer-In`, `-Page-Id`, `-Onshape-Document`, `-Onshape-User`, `-Onshape-Company`, `-Group`, the answer's `-Part-Name`, `-Part-Units`, `-Part-Sha256` | `wizard/src/panel-headers.js`, `open-request.js`, `onshape-panel.js` `read` | yes |
| `/api/me` with the company | `groups_again` | `wizard/src/panel-group.js` | yes |
| The build's output folders | `pages.py` reads `dist/open/`; `front/Dockerfile` copies `onshape/src`; `deploy/settings.toml` names `onshape/src/` | `wizard/build.py` writes `dist/open/` | yes |

## Contract gaps settled

Every correction is in the contracts; no example's shape changed.

| Gap (record) | Decided | Changed |
|---|---|---|
| The token and the redirect on one machine (FRONT 1) | As built: a hop is followed, with the token, to the origin of Onshape's interface as the front server's setting names it | [onshape-front-server.md](../../../../contracts/onshape-front-server.md), a new section "Where a redirect is followed" and the row of `onshape.export_failed` |
| Two sentences without a name (FRONT 2) | As built | The table of the refusals |
| The report in the small window's last page (FRONT 3) | Every `<` written `<`, as built; the text had lost its escape | The small window's last page |
| `groups_read_again` when Onshape refuses (FRONT 4) | `failed` `refused`, with `status` | The log lines' table |
| `onshape_renewal` for a cookie with no renewal token (FRONT 5) | `refused_again`, its `detail` saying so | The log lines' table |
| `endpoint` of a hop to another host (FRONT 6) | Its host and path, no query | The log lines' table |
| `step` and `rate_limit_remaining` on every call (FRONT 7) | The contract already said so | Nothing |
| The development identity in the panel (FRONT 8) | Not a fault: a run on one machine signs in through the stand-in for Onshape and the fake Onshape's page names that user (its `user` parameter); the joined stand-in's user and company now have Onshape's form | [wizard-front-server.md](../../../../contracts/wizard-front-server.md), "A different person"; `together/joined/onshape.py` |
| The broken link (FRONT 9) | Fixed | [the architecture](../../../architecture.md), "The cookie's size" |
| `createConnectTrip` takes `pageId` and `origin` (BROWSER) | As built | The browser half's table of exports |
| `createOnshapePanel`'s handler, `badAnswer`, `pageLeft()` (BROWSER) | As built | The same |
| The wizard's imports beyond the table (BROWSER) | Each is now in the table: the contract says the wizard uses these exports and no other | The same, and the build's naming rule for `onshape/src/open/` |
| The small window's last page carries no page id (BROWSER) | It sends no line; `window_end` is kept in the list for when it does | The page's lines, "Sending" |
| `repeats` at the end of a run, `seq` past 200 (BROWSER) | The browser half's readings | The same |
| The line of the question a load after the Connect page asks (BROWSER) | A `signin_check` line | The same |

Where the two records disagreed: nowhere; each gap was one half's reading of a silent contract.

## The joined test

`together/tests/test_browser_onshape_panel.py`, one test, with `together/joined/onshape.py`
extended to answer a pick's calls from `contracts/examples/onshape-interface/` and to keep
every code, token and signature it makes (`secrets_given`). What it shows that no fast test
can is in its opening docstring: the three real parts agree across two origins and a second
window. It runs in about 2 s, the story command included.

Its first run found one fault, in the joined stand-in: it answered the document's units as
inches, and the example spacer, 40 by 30 by 10 in millimetres, read as inches was refused by
the slice service as larger than any plate. The stand-in answers millimetres
(`unitinfo-millimeter.json`). A second fault was the test's own: a condition written as an
async function, whose promise is always true.

**One test, not two.** An Assembly pick differs from a Part Studio's only in the front
server's resolving, which `front/tests/test_pick_resolving.py` holds against the same files;
a token that runs out mid-pick differs only in the front server's renewal and the cookie it
sets, held by `front/tests/test_renewing_tokens.py`, and a real browser keeping a cookie set
on a fetch is already shown by phase 3's joined sign-in. Neither shows anything new across
real processes.

## The story command

The report `panel` reads a local log folder with `--folder`. Its lines named the user and the
page's version on every line, and its heading said "1 downloads". Changed in
`front/src/penguin_front/log_reading.py`, with its test: the heading names the page's users
(or "not signed in") and versions once, each line leaves them out, and the counts take the
right number; `front/README-details.md`, "Reading a page's story", says so. This departs
from the plan, which gives `front/` to unit FRONT alone: the
builders had finished, and the task of this unit asked for the output to be made readable.

A sample, from the joined test's log folder, each line cut here at 190 characters:

```
panel: Sat 12-05 22:44:16.263 PT to Sun 12-06 00:44:16.263 PT
page 89b1d4fe-4017-45e9-b7ed-5b55e0c3e155: 8 lines, 0 calls to Onshape and 0 downloads after a redirect; user 5f1e0c2a9b3d4e6f7a8b9c0d; page version 20261206T084326Z-0000000
  Sun 12-06 00:43:26.870 PT  front panel_page  parameters=11  answer=connect  cookie=none  sec_fetch_site=same-site  sec_fetch_dest=iframe  referer_origin=http://127.0.0.1:33699  user_agent=
  Sun 12-06 00:43:26.884 PT  onshape panel_opened  seq=1  at_ms=14  home=connect  context_fields=["document_id", "workspace_id", "workspace_or_version", "workspace_or_version_id", "element_i
  Sun 12-06 00:43:26.955 PT  front sign_in_trip  return_path=/  window=true
  Sun 12-06 00:43:26.955 PT  onshape panel_signin_window  seq=2  at_ms=84  state=pressed  ms=0
  Sun 12-06 00:43:26.956 PT  onshape panel_signin_window  seq=3  at_ms=84  state=opened  ms=6
  Sun 12-06 00:43:26.971 PT  front sign_in  user_name=Joined User  groups=[{"id": "c0ffee0000000000000000aa", "name": "Joined Company"}]  dev_identity=false  onshape_calls=2  cookie_bytes=40
  Sun 12-06 00:43:26.979 PT  onshape panel_signin_window  seq=4  at_ms=109  state=message  ms=30  outcome=signed_in
  Sun 12-06 00:43:26.979 PT  onshape panel_signin_check  seq=5  at_ms=110  after=message  outcome=signed_in  ms=31
page 834d6a32-20f2-4654-a001-0bc323478ae2: 20 lines, 4 calls to Onshape and 1 download after a redirect; user 5f1e0c2a9b3d4e6f7a8b9c0d; page version 20261206T084326Z-0000000; loaded after th
  Sun 12-06 00:43:26.984 PT  front panel_page  parameters=12  answer=wizard  cookie=read  sec_fetch_site=same-origin  sec_fetch_dest=iframe  referer_origin=http://127.0.0.1:39495  user_agent
  Sun 12-06 00:43:27.037 PT  onshape panel_message_sent  seq=1  at_ms=56  target_origin=http://127.0.0.1:33699  message={"messageName":"applicationInit","documentId":"5f0c2a9e1b7d4c3a8e6f000
  Sun 12-06 00:43:27.087 PT  onshape panel_opened  seq=2  at_ms=58  home=wizard  context_fields=["document_id", "workspace_id", "workspace_or_version", "workspace_or_version_id", "element_id
  Sun 12-06 00:43:27.087 PT  onshape panel_group_chosen  seq=3  at_ms=70  how=company
  Sun 12-06 00:43:27.087 PT  onshape panel_message_sent  seq=4  at_ms=82  target_origin=http://127.0.0.1:33699  message={"messageName":"requestSelection","messageId":"penguinslicer-1","filte
  Sun 12-06 00:43:27.372 PT  onshape panel_message_heard  seq=5  at_ms=390  origin=http://127.0.0.1:33699  accepted=true  message={"messageName":"REQUESTED_SELECTION","messageId":"penguinsli
  Sun 12-06 00:43:27.372 PT  onshape panel_pick_heard  seq=6  at_ms=390  message_id=penguinslicer-1  status=SUCCESS  picks=1
  Sun 12-06 00:43:27.372 PT  onshape panel_message_sent  seq=7  at_ms=391  target_origin=http://127.0.0.1:33699  message={"messageName":"requestSelection","messageId":"penguinslicer-2","filt
  Sun 12-06 00:43:27.372 PT  onshape panel_pick_sent  seq=8  at_ms=391  pick_number=1
  Sun 12-06 00:43:27.374 PT  front onshape_call  endpoint=/documents/d/5f0c2a9e1b7d4c3a8e6f0001/w/5f0c2a9e1b7d4c3a8e6f0002/elements  step=kind  pick_number=1  status=200  ms=2  rate_limit_re
  Sun 12-06 00:43:27.374 PT  front onshape_answer  cut=false  bytes=159  step=kind  pick_number=1  endpoint=/documents/d/5f0c2a9e1b7d4c3a8e6f0001/w/5f0c2a9e1b7d4c3a8e6f0002/elements  status=
  ...
  Sun 12-06 00:43:27.375 PT  front onshape_call  endpoint=/parts/d/5f0c2a9e1b7d4c3a8e6f0001/w/5f0c2a9e1b7d4c3a8e6f0002/e/5f0c2a9e1b7d4c3a8e6f0003/partid/JHD/stl  step=export  hop=0  pick_num
  Sun 12-06 00:43:27.375 PT  front onshape_answer  cut=false  bytes=0  location_host=127.0.0.1  location_path=/api/v13/documents/d/5f0c2a9e1b7d4c3a8e6f0001/externaldata/0123456789abcdef01234
  Sun 12-06 00:43:27.376 PT  front onshape_call  endpoint=/documents/d/5f0c2a9e1b7d4c3a8e6f0001/externaldata/0123456789abcdef01234561  step=download  hop=1  pick_number=1  status=200  ms=0
  Sun 12-06 00:43:27.376 PT  front pick  group=c0ffee0000000000000000aa  pick_number=1  message_id=penguinslicer-1  context={"company_id": "c0ffee0000000000000000aa", "configuration_unfilled
  Sun 12-06 00:43:27.422 PT  onshape panel_pick_ended  seq=9  at_ms=401  pick_number=1  outcome=part  ms=11
```

## The documents

- [The owner's guide](../../../guides/onshape-panel-setup.md), new. Its last section, for the
  agent, holds commands and file names: the task asked for the story command and for where
  each believed reading lives, which cannot be said without them. The rest of the guide
  holds none.
- [The plan](../../../plans/penguin-slicer-plan.md): the short answer, the documents' table,
  the repository's entry for the Onshape integration, "Where things stand", phase 4 as
  built, and eight entries of "Known future work" from the design's "Outside this phase".
- [The architecture](../../../architecture.md): "To confirm before building on it" now holds
  one entry for what Onshape's panel does, pointing at the design's table of beliefs, and
  the broken link is fixed. Its log section is unchanged: it describes what is written in
  general terms, and the panel's lines are in the contract.
- [README.md](../../../../README.md), [CLAUDE.md](../../../../CLAUDE.md) and
  [the joined suite's README](../../../../together/README.md): the component, the contract,
  the row for `onshape/`, the count of fourteen joined tests, reading a panel's story, and
  every reading of Onshape being a believed table.

## The suites at the end

The closing run, every suite in full, after every change of this unit, on an aarch64 Linux
machine with 8 processors for the container (`PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`
for the browser suites):

| Suite | Result |
|---|---|
| `make -C front test` | 3,363 passed, 29 s; `make -C front coverage` 100 percent |
| `make -C wizard test` | 1,582 page tests and 370 tool tests passed |
| `make -C onshape test` | 77 passed; the five contract checks pass |
| `make -C wizard test-browser` | 401 passed, 200 s |
| `make -C deploy test` | 269 passed |
| `make -C delivery test` | 3,076 passed, 2,845 subtests |
| `make -C slice test` | 2,242 passed |
| The five contract check scripts | all pass |
| `make -C together test` | 14 passed, 25 s; none over the target of 10 s |

## Not done

- Nothing has met real Onshape. The first use is the owner's, after a deploy, in the order
  of the guide; the extension is not yet added to the app.
- No deploy, no pull request, no push.
- Four files were changed by a shell command rather than the edit tool (`README.md` by a
  short Python script; `together/README.md`, `together/Makefile` and the docstring of
  `together/joined/onshape.py` by `sed`), against this
  unit's rule on the shell; each change was read back and is as intended.
- The front server's and the wizard's guides and details files were not touched by this
  unit: the builders brought them to the design.
