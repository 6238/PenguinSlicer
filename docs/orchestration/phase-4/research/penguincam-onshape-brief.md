# PenguinCAM Onshape panel and print prototype: how it works

Tags: SEEN-IN-ONSHAPE = code that, by the notes, ran inside Onshape's right panel (the print wizard on `feature/3d-print-stage1` and `feature/printer-relay`); SEEN-IN-PRODUCTION = code on `origin/main` (6b296a58) that runs today; WRITTEN-NOT-RUN = code on `origin/feature/onshape-test-bed` (worktree `/repos/popcornpenguins/PenguinCAM/.worktrees/onshape-test-bed`, head da39282) that never touched real Onshape; NOTE = a claim in the notes repo (`/repos/popcornpenguins/PenguinCAM-notes`). Branch paths are relative to the branch root. No Onshape call was made while reading.

## Short answer
- Correction taken: the print wizard WAS run in Onshape's panel and printed on the H2S, but only with ONE FIXED PART. The branches `feature/3d-print-stage1` (42 commits, Sep 13) and `feature/printer-relay` (+7, tested Fri 10-09 about 13:40 PT) slice `print/sample_part.stl` (L bracket 40 x 30 x 12 mm, binary STL, mm). Nothing selects a part in Onshape or exports an STL from Onshape on those branches ("Nothing is exported from Onshape yet", `3D_PRINTING.md`). That is the stated "next piece of work" in the 2026-09-14 handoff.
- What ran in Onshape (SEEN-IN-ONSHAPE): the entry route and the wizard shell. CNC wizard's "3D Printing" mode radio navigates the iframe to `/print?source=onshape&theme=<t>&return=<panel path+query>`; the page is served with `Content-Security-Policy: frame-ancestors https://*.onshape.com`, behind the same session gate; Setup, Parts, Layout, Preview steps, a real Orca slice of the sample part, download, and Send to Printer to the H2S. Notes evidence is in section E.
- Part selection, STL export and units from Onshape: SEEN-IN-ONSHAPE is empty. The only proven Onshape messaging is the CNC panel's face selection (SEEN-IN-PRODUCTION): `applicationInit`, `requestSelection` (FACE, SOLID, count 1), `REQUESTED_SELECTION`. The BODY/part version, the select dialog, and every REST call for STL are WRITTEN-NOT-RUN on `feature/onshape-test-bed`.
- Port base: (1) `/print` entry, page shell, and frame/cookie handling from stage1 plus the CNC panel's proven messaging; (2) the test bed branch's `print/static/print_onshape.js`, `print/onshape_parts.py` as unverified drafts.
- Panel opens from one action URL; server reads `documentId`, `workspaceId`, `versionId`, `microversionId`, `elementId`, `server`, `theme`. Session cookie must be `SameSite=None; Secure` (`EMBED_COOKIES=1`). OAuth in a popup with a Connect button. Same URL for Part Studio and Assembly; the element type is not in the URL.
- Written STL path: `GET /api/v13/parts/d/{did}/{w|v|m}/{id}/e/{eid}/partid/{pid}/stl?mode=binary&units=millimeter&chordTolerance=0.00005&angleTolerance=0.1309` (+`configuration`, `linkDocumentId`), 307 followed by hand, auth re-attached only to `*.onshape.com`. Document units are never read; mm always. NOTE: Onshape's default is `units=inch`, `mode=text` regardless of document units.
- Calls (count by the prototype): Part Studio cold 3 resolve calls then 1 per new part (2 requests if the 307 is followed); Assembly 2 resolve calls then the same. Cache: 10 min, per (document, workspace/version id, element, configuration), not microversion. No quantities or transforms come from Onshape.
- NOTE: 2,500 counted calls/year (EDU Student); private OAuth apps like the dev app count, the public production app does not; panel width unpublished (320 px assumed); Chrome 142+ Local Network Access can block framing `http://localhost`.
- Test bed (record/replay/local, ledger of 250 calls, scrub, drift, UI run) was built but never run live: `testbed/cassettes` and `testbed/messages` are empty. Its validation run (about 177 of 250 calls) is the stated first job for verifying every message shape.
- Docs on what is registered in Onshape conflict and are stale (section A); the registration itself lives in Onshape's developer portal.

## A. Registration and panel opening

- Production panel route is `/onshape-panel`; `/onshape/element-panel` is an alias — `origin/main:frc_cam_gui_app.py:2250-2255` — "Legacy panel URL that existing Onshape app configs point at. Now serves the new multi-part wizard (same handler as /onshape-panel), so no Onshape-side reconfiguration is needed." — stated — SEEN-IN-PRODUCTION
- Query parameters read: `documentId`, `workspaceId`, `versionId`, `microversionId`, `elementId`, `server` (default `https://cad.onshape.com`), `theme` (`light` default) — `origin/main:frc_cam_gui_app.py:877-889` — stated — SEEN-IN-PRODUCTION
- Ids go to the page RAW because Onshape's selection channel rejects an empty `workspaceId` but tolerates the literal `{$workspaceId}` — `origin/main:frc_cam_gui_app.py:872-876` — "it tolerates the unsubstituted '{$workspaceId}' literal (version context) but not ''." — stated — SEEN-IN-PRODUCTION
- REST boundary cleans placeholders (any value containing `{` or `$` is absent) and picks `w/`, `v/` or `m/` — `origin/main:frc_cam_gui_app.py:848-861`, `origin/main:onshape_integration.py:503-522` — stated — SEEN-IN-PRODUCTION
- Panel opened on an older version: `{$versionId}` is filled, `{$workspaceId}` stays literal — `origin/main:onshape_integration.py:503-520` — stated (code comment) — SEEN-IN-PRODUCTION
- Headers: `Content-Security-Policy: frame-ancestors https://*.onshape.com`, `X-Frame-Options` removed — `origin/main:frc_cam_gui_app.py:903-906` — stated — SEEN-IN-PRODUCTION. The print page sets the same for `source=onshape` — `feature/3d-print-stage1:print/routes.py` (`print_page`) — SEEN-IN-ONSHAPE (NOTE: evidence section E)
- Template parameters a URL can fill: `{$documentId}`, `{$workspaceId}`, `{$elementId}`, `{$partId}` (old docs), `{$versionId}`, `{$microversionId}`, `{$configuration}` (not registered). `server` and `theme` are supplied by Onshape. `companyId`, `userId` are read nowhere — inferred
- Registration docs conflict (all stale or partial):
  - `origin/main:docs/ONSHAPE_SETUP.md:26-60`: Location "Tree context menu", Context "Selected part", URL `https://penguincam.popcornpenguins.com/onshape/element-panel?documentId={$documentId}&workspaceId={$workspaceId}&elementId={$elementId}&partId={$partId}`, Action Type "Open in new window" — NOTE
  - `origin/main:docs/INTEGRATIONS_GUIDE.md:96-125`: Location "Element tab", Context "Inside document", URL `.../onshape/element-panel` with no parameters, Action Type `GET`, status "blocked pending Onshape support" — NOTE
  - `origin/main:README.md:78,118`: "Extension appears in right side panel" / "Open the PenguinCAM app in the right panel" — NOTE
- OAuth app: redirects `https://penguincam.popcornpenguins.com/onshape/oauth/callback` and `http://localhost:6238/onshape/oauth/callback`; scopes `OAuth2Read OAuth2ReadPII`; `/oauth/authorize` and `/oauth/token` on `cad.onshape.com` — `origin/main:onshape_integration.py:152-182,210-215`, `docs/INTEGRATIONS_GUIDE.md:30-60` — SEEN-IN-PRODUCTION. Dev app "PenguinCAM-chondl-dev", redirect pinned to port 6238 (workspace CLAUDE.md).
- Part Studio versus Assembly: the same action URL serves both. The CNC wizard works on Part Studio faces only. The written print code learns the element type by REST (section C).
- How the print page is reached (SEEN-IN-ONSHAPE per section E): `static/wizard.js:446-455` — `location.href = '/print?source=' + encodeURIComponent(state.source) + '&theme=' + ... + '&return=' + encodeURIComponent(location.pathname + location.search);` — stated — comment: "Carry source and theme, and the current path and query as the way back (the panel needs its Onshape parameters to re-handshake)." Note the print page in stage1 does no Onshape messaging of its own; "Back" returns through `return`. On `/print`, an absent session redirects to the return URL with `verify=1` (`print_page`, `_with_verify`).
- Branch `onshape-test-bed` additionally rebuilds the ids from the `return` query (`print/routes.py:219-229`, `print/onshape_parts.py:65-85`) and only lets an id into a REST path when it is exactly 24 hex (`:95-118`); `server` accepted only as https on `*.onshape.com` (`:52-62`) — WRITTEN-NOT-RUN
- Separate print extension (opens `/print` directly) and `configuration={$configuration}` in the registered URL: recommended, not done, owner decisions — `PenguinCAM-notes/specs/2026-10-09-print-onshape-features-design.md:70-72,284-285,825-826`; restart notes 7.3 — NOTE

## B. Messaging with Onshape's page

### B1. What ran: CNC panel (`origin/main:static/source_onshape.js`, 147 lines), SEEN-IN-PRODUCTION
This is the only proven Onshape messaging. The print wizard in stage1 sends no messages at all (grep of `print/static`, `print/templates` on stage1 finds no `postMessage`).
- Out on load: `{messageName:'applicationInit', documentId, workspaceId, elementId}` via `window.parent.postMessage(msg,'*')` — `:33`, `:25`
- Out: `{messageName:'requestSelection', messageId:'penguincam-sel-<n>', documentId, workspaceId, elementId, filterType:'simple', entityTypeSpecifier:['FACE'], bodyTypeSpecifier:['SOLID'], requiredSelectionCount:1}` — `:45-53`
- In: only `messageName === 'REQUESTED_SELECTION'`; the generic `SELECTION` events are ignored — `:63`
- Fields read: `selections[]`, `status.statusCode` (`'PENDING'` = not yet picked), per entry `selectionId || entityId || id` (face) and `partId || bodyId` (part) — `:65-72`. Nothing else is read in code or recorded in notes: `selectionType`, `entityType`, `workspaceMicroversionId`, occurrence path are not evidenced.
- Re-arm: empty list re-arms; every handled answer re-arms; `active` gate drops stray answers off the Parts step; no `stopRequest` is ever sent — `:41-75,127`
- Origin check: host `onshape.com` or `*.onshape.com`, scheme and port ignored — `:27-30,61`
- Theme: a message with `theme` of `'light'`/`'dark'` is applied, no origin check — `origin/main:static/wizard.js:1627-1630`
- Keep-alive: none anywhere in main or either branch — inferred (grep)
- Whole parts: never selected in production; faces only. For bodies, Onshape's right-panel message docs list `BODY` in `entityTypeSpecifier` (NOTE, `specs/2026-10-09-onshape-test-bed-design.md:343-360`; https://onshape-public.github.io/docs/app-dev/messages/element-right-panel/).

### B2. Written for printing: `print/static/print_onshape.js` (166 lines, test bed branch), WRITTEN-NOT-RUN
- Out `applicationInit` (ids added by `send()`; no `messageId`) — `:86-91,112`
- Out `requestSelection` `messageId:'penguincam-print-<n>'`, `filterType:'simple'`, `entityTypeSpecifier:['BODY']`, `bodyTypeSpecifier:['SOLID']`, `requiredSelectionCount:1`; re-armed after every answer — `:93-98`
- Out `stopRequest {messageId}` on leaving Parts; `closeSelectItemDialog` if a dialog is open — `:114-118`
- Out `openSelectItemDialog {selectParts:true, selectMultiple:true}` — `:119-122`
- In `REQUESTED_SELECTION`: `PENDING` ignored; `partSelectionsFromMessage` returns `{partId?, selectionId?, occurrencePath?, name?}` accepting `partId|bodyId`, `selectionId|entityId`, and the path as `occurrencePath`, `occurrence.path` or `path` — `:41-64,100-109`. "partSelectionsFromMessage is the one place that knows the shape of Onshape's selection answers, which is not documented." (`:13-14`)
- In `itemSelectedInSelectItemDialog`: copies `documentId, workspaceId, versionId, elementId, elementConfiguration, partName, idTag, isSurface, isComposite, isSketch, isFlattenedBody` — `:19-20,66-73,130-132`
- In `selectItemDialogClosed`: re-arm — `:133`
- Origin check: exact match with the server-validated `server`, else `https://<host>.onshape.com` with no port (stricter than production), plus a local-mode origin — `:28-39`. Posts target `'*'` — `:83-90`
- Message shapes the test bed plays are inventions ("synthetic"): `{elementId, entityType:'BODY', partId, selectionId, selectionType:'ENTITY'}`, `status:{statusCode:'SUCCESS'|'PENDING'}`; dialog `{elementType:'PARTSTUDIO', itemType:'PART', idTag, partName, is* flags}` — `testbed/host/onshape_shapes.js:5-6,41-68`
- Unverified (restart notes 4.4, `:292-295`): "`REQUESTED_SELECTION` and its `PENDING` status are undocumented; whether the select dialog's `idTag` is the REST part id; what Onshape sends for several selected parts under `requiredSelectionCount: 1`."

## C. REST calls from selection to STL

Proven in Onshape: none for STL. Proven in production (CNC): `GET /partstudios/d/{did}/{w|v|m}/{id}/e/{eid}/bodydetails`, `POST .../exportinternal` for DXF, `GET /users/sessioninfo`, `GET /documents/{id}` (`origin/main:onshape_integration.py:524-571,787-806,1887-1900,1976-1990`), with `units:"inch"` for the DXF body. Everything below is WRITTEN-NOT-RUN, under `https://cad.onshape.com/api/v13`, Bearer OAuth token (or API-key Basic), one refresh-and-retry on 401 (`request_absolute`, `onshape_integration.py:396-436` on the branch). The browser posts selections to `POST /print/onshape/parts` (20/min), server-side export (`print/routes.py:499-583`).

Resolution (`print/onshape_parts.py`; `{wvm}` = `w/{workspaceId}` preferred, then `v/{versionId}`, then `m/{microversionId}`, `:111-118,131-151`):
1. Element type: `GET /documents/d/{did}/{wvm}/{id}/elements?elementId={eid}` reads `elementType` (`PARTSTUDIO`/`ASSEMBLY`) — `:416-422`
2. Part Studio, only when the panel URL has no `configuration`: `GET /elements/d/{did}/{wvm}/{id}/e/{eid}/configuration`; non-empty `configurationParameters` refuses the click selection ("Use Add from another document…") — `:424-429,461-462`
3. Part Studio parts: `GET /parts/d/{did}/{wvm}/{id}/e/{eid}` (+`configuration`, `linkDocumentId`); match by `partId`, name from `name`, non-solid refused by `bodyType` — `:437-445,460-482`
4. Assembly: `GET /assemblies/d/{did}/{wvm}/{id}/e/{eid}` (+`configuration`), one call: walk the selected occurrence path (instance ids) through `rootAssembly.instances` and `subAssemblies` (match on `documentId`, `elementId`, `documentMicroversion`, `fullConfiguration`/`configuration`); last instance must carry `partId` — `:431-435,485-513`
5. From the instance: name (strip ` <n>`), `isStandardContent` refused, `documentVersion` → `v`, same document → open wvm, else `m/{documentMicroversion}`, `elementId`, `partId`, `configuration`, `linkDocumentId` = open document when the part is elsewhere — `:516-551`. Parts export in their own Part Studio's frame; assembly pose and transforms are not read (ruling, restart notes 4.1).
6. Dialog picks: no resolve call; `idTag` tried as part id; on failure the element's parts list is fetched and matched by `partName` — `:554-573,658-681`

Export, one request per part (`:620-628`, constants `:18-23`, `print/limits.py:30-31`):
```
GET /parts/d/{did}/{w|v|m}/{id}/e/{eid}/partid/{partId}/stl
    ?mode=binary&units=millimeter&chordTolerance=0.00005&angleTolerance=0.1309
    [&configuration=<string>][&linkDocumentId=<open document>]
Accept: application/vnd.onshape.v1+octet-stream   allow_redirects=False, stream=True
```
- Units: always mm; chord 0.05 mm (given in metres); angle 7.5 degrees (given in radians). "Onshape's OpenAPI gives the units (chord in metres, angle in radians and under π/2) but not the server's defaults, so the print path never relies on them." (`specs/2026-10-09-print-onshape-features-design.md:317-319`) — NOTE
- Sync redirect, not translation: Onshape answers 307; up to 3 hops are followed by hand (`:181-222`); hop to `*.onshape.com` https goes through `request_absolute` (credentials), any other host unauthenticated; stream capped (7.5 MB, 150,000 triangles). NOTE: `requests` drops auth on a cross-host redirect and Onshape's guide says the follow-up must carry it (`handoffs/2026-10-09-onshape-test-bed-and-milestone-1-build.md:287-292`). The 307's target host and whether the follow-up is counted: UNRECORDED.
- Not used: Part Studio STL zip export, translations API, 3MF (probe of `GET /translations/translationformats` planned only).
- Document units: not obtained by any call. Nothing in the prototype reads them. In stage1 the units question did not arise (fixed mm sample STL).
- Names: parts list `name`, assembly instance `name` (suffix stripped), dialog `partName`. Quantities: typed by the user (default 1, max 25), not read from Onshape; one export per distinct part (`print/static/print_wizard.js:152-196,440-470`). Assembly import with instance counts is future work (restart notes 6.3).
- Configuration: raw string (max 2000 chars) passed in parts, assembly and export calls; click selections use the panel URL's `configuration` (needs `{$configuration}` registered), else the configuration call refuses configured Part Studios; dialog picks carry `elementConfiguration` — `:19,148-151,460-462,539-540`

Call counts (prototype's own `calls` field = HTTP requests including hops; whether Onshape bills the follow-up is unknown; NOTE: Onshape counts 2xx and 3xx):

| Case | Resolve calls | Per new part | Total, N new parts |
|---|---|---|---|
| Part Studio, cold cache, no configuration in URL | 3 (elements, configuration, parts) | 1 + hops | 3+N to 3+2N |
| Part Studio, `configuration` in URL | 2 (elements, parts) | same | 2+N to 2+2N |
| Assembly, cold cache | 2 (elements, assembly) | same | 2+N to 2+2N |
| Dialog picks | 0 | same | N to 2N |
| Dialog pick whose `idTag` fails | 0 | export + parts list + retry | up to 2N+1 |
| Re-click of a stored part | 0 | 0 | 0 |
| Id/occurrence missing from cached answer | +1 refetch, once per request | | |
| Refresh from Onshape | 0 | re-export | N to 2N |

Caching designed: `ElementCache`, in-process, TTL 600 s, 256 entries, key (kind, document, wvm id, element, configuration), shared across users (`:372-448`); not keyed by microversion, so edits show after up to 10 minutes or on a miss. The part store keeps each STL per page id for one hour and de-duplicates by source key — `print/part_store.py`, `print/routes.py:549-570`. No microversion cache. Production-app calls are not counted by Onshape (NOTE), so cost matters for the dev app and recordings only.

## D. Verified versus believed (notes)

- 2,500 calls/year: EDU Student 2,500 per user, EDU Educator 2,500 per company, EDU Enterprise 10,000 — `specs/2026-10-09-onshape-test-bed-design.md:15-22` — "The owner's account is on the per-user Education plan, EDU Student: **2,500 calls a year**." — stated — NOTE (cites https://onshape-public.github.io/docs/auth/limits/; plan given by the owner Fri 10-09)
- Counted: API-key calls, API Explorer calls, calls from private OAuth apps (the dev app), only 2xx/3xx responses (a redirect counts), charged to the app's owner. Not counted: public App Store apps (production PenguinCAM), Onshape's own clients, webhooks, 4xx/5xx. Past the cap: 402; throttling 429 with `Retry-After` — `:23-37` — NOTE
- Terms of Use section 4 forbids "any robot, spider, scraper or other automated means to access the Service"; the owner reports from Onshape conversations that scripting the UI to develop the extension is fine; the UI run stops on any bot check; an `ONSHAPE_PASSWORD` in the container arguably conflicts with the clause on sharing a password — `...-build.md:286-300`, `...-design.md:38-51` — NOTE
- Panel width: unpublished; 320 px assumed, `wizard.css` assumes about 300 px — `restart-notes.md:261` — NOTE
- Cookies in the iframe: `SameSite=None; Secure` is required (HTTPS) or the OAuth popup sets a first-party cookie the iframe cannot send; `EMBED_COOKIES=1` forces it, auto-on with `FLASK_SECRET_KEY`, `PORT`, Railway or Vercel — `origin/main:frc_cam_gui_app.py:223-242` — SEEN-IN-PRODUCTION. Dev server over `http://localhost:6238` works in Onshape with `EMBED_COOKIES=1` ("confirmed working on 2026-09-13", workspace CLAUDE.md) — NOTE
- OAuth popup: Connect button → `window.open('/onshape/auth?popup=1','penguincam_oauth','width=520,height=720')`; callback redirects to `/onshape/auth-complete` which closes after 300 ms; the iframe polls `popup.closed` every 500 ms (cap 180 s), then `GET /onshape/authed` (session only), then reloads — `origin/main:static/wizard.js:1580-1630`, `frc_cam_gui_app.py:1731-1855` — SEEN-IN-PRODUCTION. Reason in code: cross-origin OAuth navigation severs `window.opener`. Blocked pop-ups and ad/tracking blockers are the named failure causes.
- A server started without the Onshape secrets still answers 200 but the panel "no longer logs in"; check the `/onshape/auth` redirect's `client_id` — `guides/PRINTER_DEV_TESTING.md:334-336` — SEEN-IN-ONSHAPE (NOTE)
- Chrome Local Network Access (142+): a public https page cannot frame `http://localhost` until the user accepts a prompt; the owner's Chrome works because it was accepted once for cad.onshape.com — `...-build.md:312-318` — NOTE. Safari and Firefox: nothing in notes or code.
- Onshape gaps: no folder or units setter in the OpenAPI; `REQUESTED_SELECTION`/`PENDING` undocumented; dialog answer has `idTag` not `partId`; 3MF not in the API docs — `...-build.md:301-310` — NOTE

## E. What ran in real Onshape, and the test bed

Evidence that the print wizard ran in Onshape's panel (SEEN-IN-ONSHAPE, with its limits):
- `PenguinCAM-notes/handoffs/2026-09-14-print-handoff.md:29-34` — "A `.gcode.3mf` produced by `feature/3d-print-stage1` — the current profile set, Bambu Lab H2S with the 0.6 mm High Flow nozzle, Generic PETG, textured PEI plate — printed successfully on the team's H2S." — stated
- `handoffs/2026-10-09-printer-relay-first-hardware-test.md:12-27` — "The wizard sliced the sample part and showed Send to Printer. ... The H2S printed the part" (Fri 10-09 about 13:40 PT; backend in the agent container on 6238, daemon on the Mac) — stated. Issues from that test (start check never matches, no progress shown) are printer-side, not Onshape-side.
- `guides/PRINTER_DEV_TESTING.md:36-44,222-262` — the whole path "is tested from the wizard in the Onshape panel, the way a student would use it"; pairing code presented through the team YAML "Add to the team's `PenguinCAM-config.yaml` in Onshape", "Open PenguinCAM in the Onshape panel in Chrome and click the config refresh link", and "In the Onshape panel, open the print wizard and go through Setup, Parts and Layout to Preview, and slice" — stated (a recipe; the first-test note does not itself repeat "in the Onshape panel", so that the run was inside Onshape is inferred from the recipe plus the `:334` troubleshooting line "The panel in Onshape no longer logs in after the server switch", which reads as observed)
- Branch stage1 code that ran: `/print` (`print_page`), `/print/part?stl=1` (sample STL), `POST` job submit (3/min), event stream, `print_wizard.js` and `print_viewer.js` (three.js mesh on bed), `print/slicer.py`, Orca CLI with flattened H2S profiles, `print_jobs.py` pool. Last commits: stage1 `feade00` Sun 09-27 16:17; relay `76c3539` Sun 09-27 16:19 (all times PT).
- Not run in Onshape, by the same notes: part selection from Onshape, STL export from Onshape, units, Onshape REST for parts, the select dialog, assemblies. Per `2026-09-14-print-handoff.md:83-87` — "**Onshape integration: get the model from Onshape instead of the hardcoded STL.** ... The wizard's Parts step exists but has nothing real to choose from."
- The test bed branch (`feature/onshape-test-bed`, 116 commits ahead of main, later in time, Oct 9-11) wrote that missing part, and nothing of it touched real Onshape: "Nothing has run against real Onshape yet" (restart notes `:15`); "Nothing has touched real Onshape yet beyond loading its sign-in page once" (build handoff `:22`). Evidence in tree: `testbed/cassettes` and `testbed/messages` are empty; `~/.local/state/penguincam-testbed/` has no `ledger.jsonl`; fixtures are marked `"synthetic": true`.
- Test bed pieces (all WRITTEN-NOT-RUN live): record, replay and local modes (`testbed/adapters.py`, `local.py`); cassette format and scrub (names, emails, ids, auth, signed redirect queries, team config; `find_secrets()` fails the build, `testbed/scrub.py:1-9`); call ledger with 250 call budget and 150 per command cap, 402 latch (`testbed/ledger.py:1-7`); drift report labelling "request" versus "response" changes (`testbed/drift.py:1-8`); fake Onshape host at `https://cad-testbed.onshape.com` with Chrome local network permission granted (`...-design.md:330-352`); automated UI run in real Chrome 155 under Xvfb, stops with exit 3 on a bot check (`testbed/ui_run.py:1-22`); manual fallback `guides/ONSHAPE_CHECKPOINT.md`; seven `tb-` test documents built by API (estimate 48 calls); scenarios `panel-load`, `to-print`, `part-select`, `multi-select`, `assembly-select`, `print-select-parts`, `print-dialog-parts`, `print-assembly-part`, `print-configured-part`, `part-export`, `print-export`.
- Validation run (never done): needs `ONSHAPE_ACCESS_KEY`, `ONSHAPE_SECRET_KEY`, `ONSHAPE_USERNAME`, `ONSHAPE_PASSWORD`, a folder "PenguinCAM test bed", used counted calls and cycle reset, budget share; about 177 of 250 calls (build-docs 48, part-export 47, print-export 14, UI panel scenarios up to 28, print scenarios 40) — `restart-notes.md:632-641`, `...-build.md:540-590`.
- Still unverified (restart notes `:284-297`): Onshape selectors after sign-in, the OAuth popup, the 307 target and whether the follow-up counts, real triangle counts at 0.05 mm / 7.5 degrees, selection shapes, `idTag` versus part id, multi-select under `requiredSelectionCount:1`, panel width, Layout and Preview with real parts.
- Open items (restart notes): `-100` sentence is wrong (cause was a broken STL, not placement); plate triangle cap measures the wrong thing; requests for 3D Layout, layer preview, progress, cancellation, advanced mode, assembly import (one button, instance counts as quantities; open questions on unprinted parts, counts above 25, suppressed instances, `:398-414`).

## F. Restart notes: what to do differently for the Onshape part

- Record before guessing: do the validation run first; every selector, message shape and the OAuth popup are unverified; a bot check can stop the UI run — `restart-notes.md:668` — "Feasibility: every Onshape selector after sign-in's first field, the OAuth popup and every message shape are unverified; a bot check can stop the automated Onshape UI run." — NOTE
- Assembly answers are unverified and cost counted calls; local mode cannot model assemblies (`:673`, `:412`).
- Rulings the owner's feedback touches: parts exported in their own Part Studio's frame ignoring assembly pose; six orientations; one plate (`:248-255`).
- Open owner decisions: a separate print extension; `{$configuration}` in the panel URL; copy names; STL upload outside Onshape; others (`:649-656`).
- Keep local mode (drop an STL into a stand-in Part Studio, no Onshape) supported; every print feature must work there (`:150-157`).
- The design for the same job: `specs/2026-10-09-print-onshape-features-design.md` (886 lines; 3.2 messaging, 3.3 resolving and exporting, 5 limits).

## G. File map (porting priority)

Primary, ran in Onshape (SEEN-IN-ONSHAPE; `feature/3d-print-stage1` and `feature/printer-relay`, byte sizes from `git ls-tree -l`, line counts not taken for these):

| Path | What it does |
|---|---|
| `print/routes.py` (stage1) | `/print` entry (reads `source`, `theme`, `return`; session gate with `verify=1`; frame-ancestors for `source=onshape`), `/print/part`, job submit, event stream |
| `static/wizard.js:446-455` | The "3D Printing" mode radio that navigates the iframe to `/print?...&return=` |
| `print/templates/print_wizard.html`, `print/static/print_wizard.js`, `print/static/print_viewer.js` | Print wizard shell and three.js viewer |
| `print/slicer.py`, `print/jobs.py`, `print/profiles/`, `print/scripts/install-orca.sh` | Orca CLI wrapper, job pool, H2S profiles, install |
| `print/printer_routes.py`, `print/printer_relay.py`, `print/static/printer_panel.js`, `print/printer_daemon/` (relay branch) | Send to Printer |

Onshape messaging proven in production:

| Path | Lines | What it does |
|---|---|---|
| `origin/main:static/source_onshape.js` | 147 | `applicationInit`, `requestSelection` FACE, `REQUESTED_SELECTION` |
| `origin/main:frc_cam_gui_app.py` | | `_serve_onshape_panel` :864-906, OAuth routes :1731-1855, cookie config :223-242, `/onshape/export-face` :1858 |
| `origin/main:static/wizard.js` | | Connect popup :1580-1630 |
| `origin/main:onshape_integration.py` | | `OnshapeClient`, `_wvm_path` :503, `_make_api_request` |

Drafts, WRITTEN-NOT-RUN (`feature/onshape-test-bed`; counted with `wc -l` for the first group, sizes otherwise):

| Path | Lines | What it does |
|---|---|---|
| `print/static/print_onshape.js` | 166 | BODY selection messenger, select dialog, parser |
| `print/onshape_parts.py` | 682 | Panel context, REST address, element cache, selection resolving, STL export, redirect following |
| `print/routes.py` | about 625 | adds `/print/onshape/parts` and page-id gate |
| `print/part_store.py` | 176 | STL store per page id |
| `onshape_integration.py` diff | +51 | `request_absolute` |
| `testbed/adapters.py`, `local.py`, `ledger.py`, `scrub.py`, `cassette.py`, `drift.py` | 376, 352, 87, 276, 92, 416 | Record/replay/local, ledger, scrub, cassette, drift |
| `testbed/ui_run.py`, `browser.py`, `documents.py` | 661, 283, 415 | UI run, fake host browser, test documents |
| `testbed/host/onshape_shapes.js`, `local.js`, `local.html` | 78, 250ish, 200ish | Synthetic message shapes, stand-in Part Studio |
| `docs/ONSHAPE_TEST_BED.md` | | developer guide, local mode is section 13 |

## Conflicts and open questions
- The coordinator's recollection (print prototype tested in real Onshape) is right for the wizard, slicing and printer path, and not supported for part selection, STL export or units: the notes say these were never run live.
- Registration is not in the repo; the three docs disagree; whether the registered URL carries `versionId`, `microversionId`, `server`, `theme` is unknown (code tolerates absence).
- Whether Onshape returns `partId` for a BODY selection, and an occurrence path in assemblies, is unverified.
- Whether the 307 follow-up is counted, and where it points, is unverified.
- Whether the Oct 9 relay test happened inside Onshape's panel is inferred from the test recipe, not stated in the result note.

## Not read
- `plans/2026-10-09-print-onshape-features.md` (1,721 lines) and `plans/2026-10-09-onshape-test-bed.md` (797 lines): grepped only.
- `docs/ONSHAPE_TEST_BED.md`, `docs/3D_PRINTING.md` (read only matching lines), most `testbed/*.py`, `print/static/print_wizard.js`, `print/part_store.py` body, tests.
- Restart notes sections 5 and 6.1-6.2, 6.4-6.11; build handoff apart from sections 3.3, 6, 9.2; `2026-09-13` specs referenced by the handoff (in the PenguinCAM repo, not the notes repo).
- Stage1 `print/static/print_wizard.js` contents beyond a grep; `onshape_harness.py`, `debug_onshape.py`, CNC DXF internals.
