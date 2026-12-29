# The Onshape integration and the front server

What passes between the **Onshape integration** and the front server, and between the
Onshape integration's browser half and the wizard. The Onshape integration's browser half
(`onshape/`), the wizard and the front server are built separately against this file and
meet.

The Onshape integration has two halves
([the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md)). Its
**browser half** runs in the page in Onshape's panel: it reads the panel context, exchanges
messages with Onshape's page, sends each pick to the front server and hands the wizard a
[part set](part-set.md). The **front server** makes every call to Onshape's interface. The
page talks to the front server only, at its own address, as
[the wizard and the front server](wizard-front-server.md) says, and every rule of that
contract's [Rules for every request](wizard-front-server.md#rules-for-every-request) holds
for the requests here: the cookie, the current group, the wizard's mark and the origin, the
version on every answer, `Cache-Control: no-store`, error reports, and retrying.

Everything here is **phase 4's**, and is built with phase 4: the shapes reach `main` in the
same pull request as the code, so nothing is under a heading "To be built". Its examples
are in [examples/onshape-front/](examples/onshape-front/README.md), and the answers the
fake Onshape's interface gives in
[examples/onshape-interface/](examples/onshape-interface/README.md).

**Read after:** [the design of phase 4](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md#terms),
whose terms it uses: Onshape's panel, panel context, Onshape's page, message, pick,
resolving, export, call, the fake Onshape, page id.

## Contents

- [The requests at a glance](#the-requests-at-a-glance)
- [The headers of a page in Onshape's panel](#the-headers-of-a-page-in-onshapes-panel)
- [The page id](#the-page-id)
- [The panel context](#the-panel-context)
- [`POST /api/onshape/parts` — a pick into a part](#post-apionshapeparts--a-pick-into-a-part)
- [The refusals](#the-refusals)
- [`POST /api/onshape/lines` — the page's lines](#post-apionshapelines--the-pages-lines)
- [The small scripts and their pages](#the-small-scripts-and-their-pages)
- [What the front server writes into a page](#what-the-front-server-writes-into-a-page)
- [The log lines](#the-log-lines)
- [The browser half and the wizard](#the-browser-half-and-the-wizard)
- [The fake Onshape](#the-fake-onshape)

## The requests at a glance

| Method | Path | For | Signed in |
|---|---|---|---|
| `POST` | `/api/onshape/parts` | Turn one pick into one part: the front server resolves it and exports its STL | yes |
| `POST` | `/api/onshape/lines` | Take a batch of the page's lines into the log | no: a reduced set without |
| `GET` | `/open/<file>` | One of the small scripts of the Connect page and of the small window's last page, or their style sheet | no |

What this phase changes in requests that exist is in
[the wizard and the front server](wizard-front-server.md): `GET /` with `in=onshape`,
`GET /signin` and its callback in the small window, `GET /api/me` naming a company, the
framing rule and `front.sign_in_renewing`.

## The headers of a page in Onshape's panel

Every request of a page in Onshape's panel, to any path, carries these beside the headers
of every request (`X-PenguinSlicer-Page`, and the wizard's mark on a changing request):

| Header | Value | Sent |
|---|---|---|
| `X-PenguinSlicer-In` | `onshape` | Always |
| `X-PenguinSlicer-Page-Id` | [The page id](#the-page-id) | Always |
| `X-PenguinSlicer-Onshape-Document` | The panel context's document id | When the panel context has one |
| `X-PenguinSlicer-Onshape-User` | The panel context's user id | When the panel context has one, and the loop guard has not stopped it ([Inside Onshape's panel](wizard-front-server.md#inside-onshapes-panel)) |
| `X-PenguinSlicer-Group` | The current group, as in a tab | On every request that acts for a group, and on `POST /api/onshape/lines` once there is a current group, where it says only whose record the lines are of ([the record of a group](slice-http-interface.md#the-record-of-a-group)) |
| `X-PenguinSlicer-Onshape-Company` | The panel context's company id | Only on `GET /api/me`, and only while the browser does not remember that the user is not in that company |

The Connect page's script sends the first two, and the wizard's mark, on its own two
requests (`GET /api/me` and `POST /api/onshape/lines`).

## The page id

One load of the page in Onshape's panel has one **page id**. The front server makes it when
it answers `GET /` with `in=onshape`, whatever page it answers, in the form of the page's
own random id: a version 4 UUID in lowercase,
`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx` (36 characters). It writes it into the page
([What the front server writes into a page](#what-the-front-server-writes-into-a-page)).
The page sends it back in `X-PenguinSlicer-Page-Id` on every request, and the wizard uses
it as the `page` of its [reports about itself](wizard-front-server.md#the-pages-reports-about-itself)
in place of an id of its own making. In a tab nothing changes: the page makes its own
`page` and sends no `X-PenguinSlicer-Page-Id`.

The front server writes the header's value into its lines as `page_id` when it has that
form, and otherwise leaves `page_id` out. Only `POST /api/onshape/lines` requires it. The
page id grants nothing: no request is accepted or refused by it otherwise.

## The panel context

The page reads the panel context from the query of its own address
([the design](../docs/specs/2026-12-06-phase-4-onshape-panel-design.md#the-address-onshape-opens)).
Each parameter is taken only in its checked form; a value that holds `{` or `$` was not
filled in by Onshape and is absent, as is one that fails its form.

| Parameter of the address | Field in a request | Checked form |
|---|---|---|
| `documentId` | `document_id` | 24 hexadecimal characters, either case |
| `workspaceId` | `workspace_id` | The same |
| `versionId` | `version_id` | The same |
| `workspaceOrVersion` | `workspace_or_version` | `w` or `v` |
| `workspaceOrVersionId` | `workspace_or_version_id` | 24 hexadecimal characters |
| `elementId` | `element_id` | The same |
| `configuration` | `configuration` | A string of 1 to 2,000 characters; a longer one is cut to 2,000 |
| (the same, unfilled) | `configuration_unfilled` | `true` when the address held `configuration` with `{` or `$` in it; left out otherwise |
| `server` | `server` | An origin that passes the rule for an Onshape host: `https://`, then the host `onshape.com` or one ending `.onshape.com`, no port, no path |
| `companyId` | `company_id` | 24 hexadecimal characters |
| `userId` | `user_id` | The same |

- A field whose value is absent is left out of a request; none is sent as `null` or `""`.
- **Where a part is read from.** The front server takes `workspace_or_version` with
  `workspace_or_version_id` when both are present; else `workspace_id`, as a workspace;
  else `version_id`, as a version. A panel context with no `document_id`, no `element_id`
  or none of those three is not usable: the page sends no pick with it and shows that
  PenguinSlicer was opened without a document; the front server answers one
  `400` `front.bad_request`.
- `server`, `company_id` and `user_id` are in a request for the line only. The front
  server calls Onshape's interface at its own setting's address, never at `server`.
- **In a message to Onshape's page** the three ids travel as they arrived, unfilled text
  included: `documentId`, `workspaceId` and `elementId`, on every message.

## `POST /api/onshape/parts` — a pick into a part

**For:** one part the user clicked in Onshape. The front server resolves the pick to one
part of one Part Studio, exports its binary STL in the document's units, and answers with
the bytes. The browser half makes a part set of one part from the answer and hands it to
the wizard, which adds it as it adds an uploaded file, uploading it with
[`POST /api/parts`](wizard-front-server.md#post-apiparts--upload-one-part).

**Request.** `Content-Type: application/json`, a body of at most 65,536 bytes:

```json
{
  "context": {
    "document_id": "5f0c2a9e1b7d4c3a8e6f0001",
    "workspace_or_version": "w",
    "workspace_or_version_id": "5f0c2a9e1b7d4c3a8e6f0002",
    "workspace_id": "5f0c2a9e1b7d4c3a8e6f0002",
    "element_id": "5f0c2a9e1b7d4c3a8e6f0003",
    "server": "https://cad.onshape.com",
    "company_id": "61a9c0d2e4b7f80012345678",
    "user_id": "5f0c2a9e1b7d4c3a8e6f1234"
  },
  "pick": {"elementId": "5f0c2a9e1b7d4c3a8e6f0003", "entityType": "BODY", "partId": "JHD", "selectionId": "JHD", "selectionType": "ENTITY"},
  "pick_number": 1,
  "message_id": "penguinslicer-1"
}
```

See [examples/onshape-front/pick-request-part-studio.json](examples/onshape-front/pick-request-part-studio.json)
and [examples/onshape-front/pick-request-assembly.json](examples/onshape-front/pick-request-assembly.json).

| Field | Required | Meaning |
|---|---|---|
| `context` | yes | [The panel context](#the-panel-context), in its checked fields |
| `pick` | yes | The pick: one entry of the `selections` of Onshape's `REQUESTED_SELECTION` answer, whole and unchanged, a JSON object. The browser half reads nothing in it; the front server's reader finds the part's id and an Assembly's occurrence path in it by its table |
| `pick_number` | yes | The pick's number in this page, counting from 1 in the order the picks were heard |
| `message_id` | no | The `messageId` of the answer the pick came in, at most 64 characters, for the line |

A body that is not a JSON object, is over 65,536 bytes, lacks a required field, holds a
field of `context` that fails its checked form, or whose `context` is not usable, is
answered `400` `front.bad_request`. A field this file does not name is dropped.

**The answer.** `200`, `Content-Type: application/octet-stream`, with a `Content-Length`.
The body is the part's binary STL, byte for byte as Onshape gave it, at most 7,864,320
bytes. Beside it:

| Header | Value |
|---|---|
| `X-PenguinSlicer-Part-Name` | The part's name, 1 to 200 characters, as UTF-8 with every byte but letters, digits, `-`, `.`, `_` and `~` percent-encoded (what `encodeURIComponent` reads back). In a Part Studio the name in its list of parts; in an Assembly the instance's name without the number Onshape adds (`Gusset <2>` gives `Gusset`); the part's id when Onshape gives no name; cut to 200 characters |
| `X-PenguinSlicer-Part-Units` | `in` when the document's units of length are inches; `mm` otherwise. The STL was exported in these units |
| `X-PenguinSlicer-Part-Sha256` | The SHA-256 of the body, 64 lowercase hexadecimal characters, as the front server reckoned it |

The browser half hashes the bytes it received. When its hash is not the header's, it sends
the pick once more; a second difference is the wizard's `wizard.bad_answer`. From the
answer it makes this part set and hands it to the wizard:

```json
{"format": 1, "source": "onshape", "parts": [{"name": "Shooter Hood Rib", "quantity": 1, "units": "in", "stl_bytes": "<the body>"}]}
```

**Times.** The front server gives all the calls of one pick together 60 seconds
(`PICK_BOUND_S`), and 300 seconds from the pick's start once it takes
[the second route](#the-second-route-for-an-assembly) (`SECOND_ROUTE_BOUND_S`); past it, it
stops and answers `onshape.took_too_long`. Every request of a pick is answered within 90
seconds (`PICK_ANSWER_WITHIN_S`), under Cloudflare's 100 seconds on a request that has sent no
byte, past which it answers `524` ([Still reading](#still-reading)). The page gives one attempt
of this request 120 seconds (`PICK_ATTEMPT_TIMEOUT_S`) from sending until the answer's
headers arrive, in place of the 15 seconds of other requests, so that it never gives up an
attempt the front server is still answering; a pick still being made after 5 seconds
(`PICK_WAITING_S`) has its row say it is still waiting for Onshape.

### Still reading

A pick is one read, however many requests carry it. The front server keys a read by the
user, the page id, `message_id` and `pick_number`. A request of a pick starts its read, or
joins the read of the same pick under way, and waits for its end at most 90 seconds. A read
still going on then is answered `onshape.still_reading` (`503`, `Retry-After` `1`), for
example
[pick-still-reading.json](examples/onshape-front/pick-still-reading.json):

```json
{"code": "onshape.still_reading", "message": "PenguinSlicer is still reading the part you clicked from Onshape.", "remedy": "It is asked for again by itself.", "retryable": true, "detail": "pick 2: still being read after 90 s; the page sends it again to wait for it"}
```

The page sends the same pick again (the same body) on the retry policy's waits, quietly,
not counting it among the pick's three tries, and the repeat joins the read: the read's
calls, and the bill of materials' five tries, are made once for the click. A read that ends
while no request waits is kept, at most 600 seconds, for the next repeat, which takes its
answer once; the pick's own bound (300 seconds at most) bounds it all. The read's line
`pick` is written once, at its end.

**Several at once.** The browser half sends up to three picks at once (the wizard's
`PICKS_AT_ONCE`), in the order heard; a further click waits for one of them to end. The
parts are told to the wizard in the order the picks were heard, whatever order their
answers come in. A click that says what a click still being fetched said raises that pick's
arriving row and sends nothing. The front server shares one call of the same answer (the
kind, a Part Studio's parts, a definition, a bill of materials, a sub-assembly's definition,
the units) between picks made at once, so that none is spent twice.

### Where a redirect is followed

The export answers with a redirect. The front server follows at most three, each only to an
`https` address or to the origin of Onshape's interface as its own setting names it
(`PENGUIN_ONSHAPE_API_URL`; hosted, `https://cad.onshape.com`). It sends the user's token
with a hop only to an `https` host that is `onshape.com` or ends `.onshape.com`, or to that
same origin; any other host is asked without it. The origin of the setting is what lets a
run on one machine export from the fake Onshape's interface, which is plain HTTP on
loopback; hosted, it adds nothing to the rule.

### The second route for an assembly

When Onshape answers the call for an Assembly's definition with a status of 500 or above,
the front server resolves the pick another way, in the same request (seen Sun 2026-12-06:
for one very large assembly with linked sub-assemblies, the definition answered `500` every
time and its bill of materials answered). The page sees nothing new: the answer is the
part, or one of [the refusals](#the-refusals).

1. **`bom`:** `GET /assemblies/d/{d}/{wvm}/e/{e}/bom` with `indented=true`,
   `multiLevel=false` and the panel's configuration: the bill of materials' top level. Its
   `rows` each name the instances they stand for (`relatedOccurrences`) and their source
   (`itemSource`: `documentId`, `wvmType`, `wvmId`, `elementId`, `partId`, empty for a
   sub-assembly, `configuration`, `isStandardContent`); a row's name is under the header
   whose `propertyName` is `name`.
2. The row whose `relatedOccurrences` holds the first id of the pick's occurrence path is
   the pick's branch. A row of standard content is `onshape.standard_content`. A part row
   with a path of one id is the part, exported from its source: the open document's place
   when the row is of the open document, else the row's own place with the open document as
   `linkDocumentId`. Its name is the row's, else its part id.
3. **`sub_definition`:** for a sub-assembly row, `GET /assemblies/d/{d}/{wvm}/e/{e}` at the
   row's source, with the row's configuration and, for a source in another document,
   `linkDocumentId` the open document; the rest of the path is walked in it as a whole path
   is walked in a definition. A part found in another document than the open one is
   exported through the open document (`linkDocumentId`).
4. **Waits and tries.** The bill of materials waits 60 seconds for an answer
   (`BOM_TIMEOUT_S`) and is tried up to five times (`BOM_TRIES`, the one exception to three
   tries of a call to Onshape), on the retry policy's waits, while it gives no answer or
   answers 500 or above; its tries spent are `onshape.took_too_long`, which the page does
   not send again. A sub-assembly's definition waits 30 seconds (`SUB_DEFINITION_TIMEOUT_S`);
   no answer is `onshape.unreachable`, which the page tries again within its three tries,
   the bill of materials kept. The route's calls together end within 300 seconds of the
   pick's start.
5. Every other failure of either step (a status that is not a success, an answer the
   reader cannot use, no row for the first id, a part row with a longer path, a
   sub-assembly row with a path of one id, a path the sub-assembly's definition does not
   hold) is `onshape.pick_unreadable`, its `detail` and the pick's line naming the step.
   A second `401` is as for any call.
6. **Remembered.** A definition that answered 500 or above is remembered for the element at
   the click's workspace microversion (or at the version the panel is at) as long as the
   front server runs, and for 600 seconds when the click names no microversion; a pick
   meeting it goes straight to the bill of materials, and its line's `kept` holds
   `definition_fails`.

Both answers are kept as the others are, and a row or path not found in a kept answer asks
for it again once. The route costs two calls more for the first pick in such an assembly;
a later pick there costs the definition's `500` (not counted against the year: seen Sun
2026-12-06), the export and its download. That a sub-assembly's definition answers where
the whole assembly's does not, and holds the levels below it, is believed.

**Each call once in a request.** A status of 500 or above to any other call of a pick is a
failure of that call: the front server makes it once in the request and answers
`onshape.unreachable`. The tries are the page's, at most three
([Retrying](wizard-front-server.md#retrying-and-why-every-request-is-safe-to-repeat)).

**Limit.** A user may send 30 picks in any minute; past it, `429`
`front.too_many_requests` with `Retry-After`, a quiet retry.

**Signed in:** yes. **Group:** yes, for the line and the check. **Mark:** yes.
**Repeat:** safe: a repeat resolves and exports again, changes nothing, and costs its
calls again. **Phase:** 4.

## The refusals

Beside the refusals every request can meet (`front.not_signed_in`,
`front.group_not_allowed`, `front.not_from_wizard`, `front.bad_request`,
`front.too_many_requests`, `front.unexpected`) and `front.sign_in_renewing`
([the wizard and the front server](wizard-front-server.md#the-front-servers-error-reports)),
`POST /api/onshape/parts` answers these. They are the **Onshape integration's codes**,
`onshape.*`, and their sentences are the only ones that name Onshape. The front server
writes them. `<name>` is the part's name when resolving found one; each sentence without a
name is used when it did not. `where.part` carries the name when there is one.

| Code | Status | When | `retryable` | `message` | `remedy` |
|---|---|---|---|---|---|
| `onshape.export_failed` | `502` | Onshape refused or failed the export or a call before it with a status no other row names; or the export's redirects could not be followed (more than three, no address, an address that is neither `https` nor at [the origin of Onshape's interface](#where-a-redirect-is-followed), or one that cannot be followed: one the HTTP client cannot read, or holding a control character, a backslash or a user part); or the bytes are not a binary STL | false | "Onshape could not export `<name>`, so it was not added." Without a name: "Onshape could not export the part you clicked, so it was not added." | "Check in Onshape that it is one closed solid, not a surface and not several bodies, and that its Part Studio rebuilds with no red features." |
| `onshape.not_a_solid` | `422` | The part the pick names is not a solid body | false | "`<name>` is not a solid part, so it was not added." Without a name: "What you clicked is not a solid part, so it was not added." | "Only a solid part can be printed. Click a solid part in Onshape." |
| `onshape.standard_content` | `422` | The pick is an instance of Onshape's standard content | false | "`<name>` is from Onshape's standard content, so it was not added." Without a name: "What you clicked is from Onshape's standard content, so it was not added." | "Parts from Onshape's standard content cannot be added. Click a part of your own." |
| `onshape.pick_unreadable` | `422` | The reader's table finds no part id (or, in an Assembly, no occurrence path) in the pick; or the part id names nothing in a Part Studio's list of parts, asked again once; or the element is neither a Part Studio nor an Assembly; or an answer of Onshape's has a shape the reader cannot use, or is longer than 8 MiB, past which reading stops; or a step of [the second route](#the-second-route-for-an-assembly) failed | false | "PenguinSlicer could not tell which part was clicked in Onshape." | "Click the part again." |
| `onshape.path_not_followed` | `422` | The pick's occurrence path, read, does not lead to an instance of a part in an Assembly's definition (or, on [the second route](#the-second-route-for-an-assembly), in the sub-assembly's), the definition asked again once; an instance a pattern made is followed to its seed's. Clicking again cannot help. The pick's line `walk` says where the walk stopped: `matched` (the leading ids matched), `types` (each matched instance's `type`), `occurrences` (how many the definition lists), `unmatched_in_occurrences` (whether any occurrence's path holds the first id not matched), `unmatched_letter`, `level_letters` (the first letters of the ids at the level where it stopped, counted) and `level_patterns`; no id | false | "PenguinSlicer cannot yet read this kind of part in an assembly." | "Open the part's own Part Studio in Onshape and click the part there." |
| `onshape.part_too_detailed` | `413` | The STL passed 7,864,320 bytes; the front server stopped reading | false | "`<name>` is too detailed to print here: it is larger than 7.5 MB, so it was not added." Without a name: "The part you clicked is too detailed to print here: it is larger than 7.5 MB, so it was not added." | "Simplify the part in Onshape, then click it again." |
| `onshape.unreachable` | `503` | Onshape did not answer a call: no connection, a time-out of one call, or a status of 500 or above (but to an Assembly's definition, which takes [the second route](#the-second-route-for-an-assembly)) | true | "Onshape did not answer while exporting `<name>`." Without a name: "Onshape did not answer while PenguinSlicer looked up the part you clicked." | "Wait a moment, then click the part again." |
| `onshape.asked_too_often` | `429` | Onshape answered `429`, or a wait it asked for lasts ([Onshape asking to wait](#onshape-asking-to-wait)). `Retry-After` is the whole seconds left of the wait, whatever its length; there is none when Onshape gave none | true | "Onshape asked PenguinSlicer to wait." | "Wait a moment, then try again." |
| `onshape.still_reading` | `503` | Not a failure: the pick is still being read after 90 seconds ([Still reading](#still-reading)); `Retry-After` `1`. The page sends the same pick again, quietly, never shows it and does not count it among its three tries | true | "PenguinSlicer is still reading the part you clicked from Onshape." | "It is asked for again by itself." |
| `onshape.took_too_long` | `504` | The calls of the pick together passed 60 seconds (300 on the second route), or the bill of materials' tries were spent | true | "Onshape took too long to export `<name>`, so it was not added." Without a name: "Onshape took too long to answer about the part you clicked, so it was not added." | "Click the part again." |
| `onshape.document_not_readable` | `403` | Onshape answered `403`, or `404` to a call that reads the element (its kind, its parts, its definition) | false | "Onshape did not let PenguinSlicer read this document." | "Check that the document is shared with you in Onshape, then click the part again." |
| `onshape.allowance_spent` | `503` | Onshape answered `402`: the year's allowance of calls is spent | false | The service's words | The service's words |

- **Kinds** ([the error report](error-report.md#every-code-and-its-kind)):
  `onshape.allowance_spent` is a failure of the service, its `detail` beginning "Onshape
  answered 402: the year's allowance of calls is spent."; every other is a failure the user
  can act on.
- **Quiet retries.** The page retries `onshape.unreachable` and `onshape.asked_too_often`
  quietly, as it does the codes of
  [Retrying](wizard-front-server.md#retrying-and-why-every-request-is-safe-to-repeat), and
  not before a `Retry-After` has passed, however long. Every other code is shown as a notification, the
  arriving row removed, and is not sent again by the page by itself;
  `onshape.took_too_long` above all, since a retry would pay for the export twice.
- **Onshape answering not authorised (`401`)** is not a refusal of its own: the front
  server renews the user's tokens once and makes the call again
  ([Renewing the tokens](wizard-front-server.md#renewing-onshapes-tokens)); a second `401`
  is `front.not_signed_in`.
- **The units call never fails a pick.** Any failure of it but `402` gives millimetres,
  with the reason in the pick's line.
- Each code has an example: `examples/onshape-front/pick-<the code's name with hyphens>.json`.

### Onshape asking to wait

A `429` of Onshape's with a `Retry-After`, in seconds or as a date, asks PenguinSlicer to wait. It is
followed whatever its length: until it has passed the front server makes no call and no renewal
for that user, and answers whatever would need one `429` `onshape.asked_too_often` with the
seconds left in `Retry-After`. That holds for a pick, for `GET /api/me` and for a sign-in
([its pages](wizard-front-server.md#get-signincallback--onshapes-return)). No request is held
open meanwhile.

The page sends the request again by itself when the wait is over, and says so under the step
tabs from the start: "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again in 12 s.", or,
more than 60 seconds ahead, "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again by itself
at 3:45 pm.", the time in the browser's time zone. Such an answer counts among the request's three
tries. After the third the pick ends with "Onshape asked PenguinSlicer to wait." and "Click the
part again after 3:45 pm."

A `429` with no wait that can be read is `onshape.asked_too_often` without `Retry-After`, and
follows the ordinary retry policy.

## `POST /api/onshape/lines` — the page's lines

**For:** what happens in the page in Onshape's panel, kept in the log so that a fault met
there is understood from the log alone. The page gathers its lines and sends them in
batches; the front server writes one log line for each line it keeps
([The log lines](#the-log-lines)).

**Request.** `Content-Type: application/json`, a body of at most 65,536 bytes, with
`X-PenguinSlicer-Page-Id` in its form:

```json
{
  "dropped": 0,
  "lines": [
    {"seq": 1, "at_ms": 41, "kind": "opened", "home": "wizard", "context_fields": ["document_id", "workspace_id", "element_id", "server", "company_id", "user_id"], "width_px": 412, "framed": true, "ancestor_origin": "https://cad.onshape.com", "target": "ancestor", "target_origin": "https://cad.onshape.com", "storage": "kept", "storage_access": true},
    {"seq": 2, "at_ms": 44, "kind": "message_sent", "target_origin": "https://cad.onshape.com", "message": "{\"messageName\":\"applicationInit\",\"documentId\":\"5f0c2a9e1b7d4c3a8e6f0001\",\"workspaceId\":\"5f0c2a9e1b7d4c3a8e6f0002\",\"elementId\":\"5f0c2a9e1b7d4c3a8e6f0003\"}"}
  ]
}
```

See [examples/onshape-front/lines-request.json](examples/onshape-front/lines-request.json)
and, from a page with no sign-in,
[examples/onshape-front/lines-request-not-signed-in.json](examples/onshape-front/lines-request-not-signed-in.json).

| Field | Required | Meaning |
|---|---|---|
| `lines` | yes | 1 to 50 lines, in the order they happened |
| `dropped` | no | How many lines the page itself dropped since its last batch, because it held more than 200 unsent; a whole number, 0 when left out |

Every line has:

| Field | Required | Meaning |
|---|---|---|
| `seq` | yes | The line's number in this page, counting from 1; a whole number |
| `at_ms` | yes | Milliseconds from the page's start to the line, on the page's steady clock; a whole number |
| `kind` | yes | One of the kinds below |

**The kinds and their fields.** A string is cut to the length given; a field of the wrong
type, or off its list, is left out of the written line; a field not named here is dropped.

| `kind` | When | Fields | Without a sign-in |
|---|---|---|---|
| `opened` | Once, when the page's code starts | `home`: `wizard` or `connect`. `context_fields`: the names of [the panel context](#the-panel-context)'s fields the page took, at most 12. `width_px`: the page's width. `framed`: whether the page is in a frame. `ancestor_origin`: the embedding page's origin as the browser gives it (`location.ancestorOrigins[0]`), at most 100 characters, or `null`. `target`: how the origin for messages was chosen, `ancestor`, `server` or `any`. `target_origin`: that origin, at most 100 characters, `*` for any. `storage`: `kept`, `refused` or `unknown`, whether the browser gave the page its storage. `storage_access`: what `document.hasStorageAccess()` answered, or `null` | yes |
| `signin_window` | Each step of a trip by Connect | `state`: `pressed` (Connect pressed), `opened`, `blocked` (the browser gave no window), `message` (the window's message heard), `closed` (the window seen closed), `still_open_180` (180 seconds passed with it open). `ms`: milliseconds since `pressed`. With `message`: `outcome`, `signed_in` or `sign_in_failed`, and `code`, the report's code, at most 64 characters | yes |
| `signin_check` | Each time the page asks who is signed in after a trip | `after`: `message`, `closed` or `still_open_180`. `outcome`: `signed_in`, `not_signed_in` or `no_answer`. `ms`: milliseconds since `pressed` | yes |
| `storage_access` | Each time the Connect page asks the browser for the panel's cookies ([when](#a-browser-that-keeps-the-sign-in-from-the-panel)) | `when`: `start` or `press`. `outcome`: `refused` (by the browser), or, with access given, `signed_in`, `not_signed_in` or `no_answer`. `ms`: milliseconds the asking took, the user's answer included | yes |
| `script_fault` | An error one of the Onshape integration's scripts did not catch | `where`: `connect`, `window_end` or `browser_half`. `detail`: the error's name and message, at most 300 characters | yes |
| `message_heard` | Every `message` event the page hears, from any window and origin | `origin`: at most 100 characters. `accepted`: whether it came from the embedding window at an origin that passes the rule. `why_not`, when not: `not_parent`, `origin` or `not_an_object`. `message`: the message as JSON text, its first 16,384 characters. `cut`: `true` when it was longer. `repeats`: how many messages equal to this one came just before it and were not sent as lines | no |
| `message_sent` | Every message to Onshape's page | `target_origin`. `message`: as above. `cut` | yes (the Connect page's `applicationInit`) |
| `user_guard` | The loop guard | `state`: `fired` (after Connect the signed-in user is still not the panel context's), `used` (a load that sent no user because of a kept finding), `cleared` (a kept finding dropped, a different user having signed in). `panel_user` and `user`: each id's [shape](#the-shape-of-a-value) | no |
| `group_chosen` | Once the current group is chosen | `how`: `company` (the panel context's company is among the user's groups), `not_in_company` (it was named and is not), `remembered` (not named: the browser remembers the user is not in it), `no_company` (the panel context has none) | no |
| `pick_heard` | A `REQUESTED_SELECTION` answer accepted | `message_id`: at most 64 characters. `status`: its `status.statusCode`, at most 40 characters (`SUCCESS`, `PENDING`, `STOPPED` for the answer to a stop, or `CANCELLED` for a request a newer one replaced). `picks`: how many entries its list held | no |
| `pick_sent` | A pick's request sent, each attempt | `pick_number` | no |
| `pick_repeat` | A click that says what an earlier click of a part on the plate said, or what the click of a pick still being fetched said: the part's (or the arriving row's) quantity raised, no request sent (SEEN working Sun 2026-12-06) | `pick_number`; `of_pick`, the pick still being fetched, when it is one | no |
| `pick_ended` | A pick's end | `pick_number`. `outcome`: `part`, `refused` or `stopped` (the page left before the answer). `code`: with `refused`, at most 64 characters. `ms`: from heard to ended | no |
| `width` | The page's width changed; at most once in 5 seconds | `width_px` | no |

**Sending.** The page sends a batch at most once every 2 seconds
(`PANEL_LINES_S`; [a page's tag](#what-the-front-server-writes-into-a-page) may shorten
it), holding at most 50 lines and 65,536 bytes; a line that alone would pass the size is
sent with its `message` cut further. It sends each batch once and never again, whatever
the answer, as it sends its reports about itself. When the page is hidden or left it sends
what it holds. The first batch, and the first after a quiet spell, goes at once. Past 200
lines held the newest are dropped, take no `seq`, and are counted in the next batch's
`dropped`. Of a run of equal messages heard, the first is written with `repeats` 0, and the
run's last is written, with `repeats` the number of equal messages before it that were not
sent, when another line comes or a batch goes.

The small window's last page carries no page id and sends no line: `script_fault` with
`where` `window_end` is reserved for when it does. A load whose address holds `after` (the
wizard loaded again by the Connect page) asks who is signed in once at its first refusal,
and writes that as a `signin_check` line.

**Answers.** `204`, no body, whenever the batch could be read, whatever was kept. `400`
`front.bad_request`: no `X-PenguinSlicer-Page-Id` in its form, a body that is not a JSON
object or is over 65,536 bytes, `lines` missing, empty or over 50, or a line without
`seq`, `at_ms` or `kind`. `403` `front.not_from_wizard`, as every changing request. Never
`401`.

**Without a sign-in** (no readable cookie in date) the front server keeps only the kinds
marked yes above, and counts and drops the others. A request with a cookie whose user is
not the one `X-PenguinSlicer-Onshape-User` names is taken as signed in: this request does
not compare the two.

**Limits.** A line of a kind this file does not name is dropped. The front server keeps:

| Limit | Figure | Counted for |
|---|---|---|
| `PANEL_LINES_PER_PAGE_PER_HOUR` | 600 | The signed-in user and the page id |
| `PANEL_LINES_PER_USER_PER_HOUR` | 3,000 | The signed-in user, whatever page ids are named |
| `PANEL_LINES_PER_ADDRESS_PER_HOUR` | 120 | Without a sign-in: the client's address (an IPv6 address by its /64) |
| `PANEL_LINES_UNSIGNED_PER_HOUR` | 2,000 | Without a sign-in: every address together |

What is over a limit is dropped, and each batch that had lines dropped writes one
`panel_lines_dropped` line. Nothing is ever retried.

**Signed in:** not needed. **Group:** none. **Mark:** yes. **Repeat:** not retried; a
duplicate costs its lines again. **Phase:** 4.

### The shape of a value

Where a line says what a value looked like without holding it, it holds its **shape**:

```json
{"length": 24, "classes": ["digit", "lower"], "unfilled": false}
```

`length` is its length in characters; `classes` lists, in this order, those of `digit`,
`lower`, `upper` and `other` that it holds; `unfilled` is whether it holds `{` or `$`.

## The small scripts and their pages

The Connect page and the small window's last page each run one script of the Onshape
integration's. The scripts hold none of the wizard's code and no secret, and are served
without a sign-in.

### `GET /open/<file>`

**Answers.** `200` with the file, from the folder `open/` of the wizard's built files
([below](#what-the-wizards-build-adds)), under its own name, with
`Cache-Control: no-cache` and `X-Content-Type-Options: nosniff`. `404`
`front.no_such_request` for a name the folder does not hold. **Signed in:** not needed.
**Group:** none. **Repeat:** safe. **Phase:** 4.

Four names are fixed: `connect.js`, `window-end.js`, `again-at.js`, the script of the
[failed sign-in page](wizard-front-server.md#get-signincallback--onshapes-return) when Onshape
asked PenguinSlicer to wait, and `open.css`. The three scripts are modules and may import other modules of the same folder by relative name, and nothing
else.

### The Connect page

`GET /` with `in=onshape` and no readable cookie answers `200` with this page, the front
server's, under the content security policy of every page answer. The text in angle
brackets is the front server's to fill in; nothing else varies:

```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>
<meta name="penguinslicer-version" content="<version>">
<meta name="penguinslicer-page-id" content="<page id>">
<link rel="stylesheet" href="/open/open.css"></head>
<body data-penguinslicer-page="connect">
<header><h1>PenguinSlicer</h1></header>
<main>
<p id="connect-message" hidden></p>
<p id="connect-remedy" hidden></p>
<p><button id="connect" type="button">Connect</button></p>
<p><a id="connect-tab" href="/app" target="_blank" rel="noopener" hidden>Open PenguinSlicer in its own tab</a></p>
</main>
<script type="module" src="/open/connect.js"></script>
</body></html>
```

The tags of [What the front server writes into a page](#what-the-front-server-writes-into-a-page)
follow the page id's when their settings are given. `connect.js` does the rest:

- at its start it sends the line `opened` with `home` `connect`;
- at its start, in a frame, it posts `applicationInit` with the three ids as they arrived to
  Onshape's page, at the same target origin the wizard's page uses, as PenguinCAM's panel
  does on every load, signed in or not (SEEN), and sends the line `message_sent`;
- a press of `#connect` makes the trip
  ([Inside Onshape's panel](wizard-front-server.md#inside-onshapes-panel)): it opens
  `/signin?window=1&page=<page id>&return=/` in a window named `penguinslicer_signin`,
  520 by 720, in the click itself and before any request;
- when the trip ends signed in, it loads the page's own address again with the parameter
  `after=<page id>` added (replacing an `after` already there), which now answers the
  wizard;
- when it ends otherwise, it shows the two sentences in `#connect-message` and
  `#connect-remedy` (an error report's `message` and `remedy`, or the blocked window's
  two below) and leaves Connect in place.

The blocked window's sentences, the Onshape integration's: "Your browser blocked the
sign-in window." and "Allow pop-ups for Onshape in your browser and press Connect again."

### A browser that keeps the sign-in from the panel

Safari, Firefox and Brave, as they are installed, do not send a page embedded in another
site the cookie it has in a tab, and Chrome does not when its user blocks cookies from other
sites ([what each documents](../docs/research/2026-12-23-other-browsers.md)). The cookie and
its protections are the same for every browser. The Connect page asks the browser for the
cookie by the one standard way, the Storage Access API, and never reads a browser's name:

- at its start it asks `document.hasStorageAccess()`. When that is true, or the browser does
  not have it, all that follows waits for a trip that signed in and left the panel signed out;
- when it is false, the page calls `document.requestStorageAccess()` once, unasked, which
  shows the user nothing: a browser that remembers its grant gives access, and any other
  refuses. Signed in then, the page loads itself again as after a trip;
- when it is false, a trip's address holds `press=1`: its window closes at a press of Continue.
  A browser gives access only to a site whose own page the user has pressed or typed in;
- a trip has signed in and the panel is still signed out when the window said `signed_in`, or
  `hasStorageAccess()` was false and the window gave no failure, and `GET /api/me` answers
  `401`. The page then says "Your browser keeps this panel signed out." and "Press Connect
  again, and press Allow if your browser asks.", and shows `#connect-tab`;
- the next press calls `requestStorageAccess()` in the click itself and opens no window.
  Given access and signed in, the page loads itself again, which keeps the access, and notes in
  `localStorage` (`penguinslicer.storage_access`) that access was given: a later panel's first
  press asks the browser and opens no window;
- refused, or in a browser with no such call, it says "Your browser does not let PenguinSlicer
  sign in inside Onshape." and "Open PenguinSlicer in its own tab and upload your parts there.
  Or allow cookies from other sites for Onshape in your browser's settings, then open this panel
  again.", with `#connect-tab`; the next press makes the trip again. When access was noted as
  given and is now refused, or is given and nobody is signed in, it says "You are not signed in
  to PenguinSlicer." and "Press Connect again.";
- before it loads itself the page notes in `sessionStorage` (`penguinslicer.connect_reload`) how
  it was signed in and when. A load with `after` in its address that is the Connect page all the
  same, less than 60 seconds later, does nothing unasked: it shows the sentences above. So no
  browser can make the panel load without end.

### The small window's last page

With `window=1`, every ending of `GET /signin/callback`, and the ending of `GET /signin`
itself where it ends at once (signing in not set up; the development identity signed in),
is this page in place of a redirect or of the failed sign-in page, with the status that
ending has in [the wizard and the front server](wizard-front-server.md#get-signincallback--onshapes-return):

```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>
<link rel="stylesheet" href="/open/open.css"></head>
<body data-penguinslicer-page="window-end" data-outcome="<signed_in or sign_in_failed>">
<header><h1>PenguinSlicer</h1></header>
<main><p><each sentence, one paragraph each></p></main>
<script type="application/json" id="window-end-report"><the error report></script>
<script type="module" src="/open/window-end.js"></script>
</body></html>
```

Signed in, the one sentence is "You are signed in to PenguinSlicer. This window closes by
itself." and there is no `window-end-report`. Failed, the sentences are the failed sign-in
page's four, and `window-end-report` holds the error report as JSON, with every `<` written
`<` so that no text of it ends the element.

Signed in by a trip with `press=1`, the sentence is "You are signed in to PenguinSlicer. Press
Continue to go back to Onshape.", followed by
`<p><button id="window-end-continue" type="button">Continue</button></p>`.

`window-end.js` sends the window's opener, when it has one, the message of
[the callback](wizard-front-server.md#get-signincallback--onshapes-return),
`{"penguinslicer": "signed_in"}` or `{"penguinslicer": "sign_in_failed", "report": <the
report>}`, addressed to the page's own origin and no other, then closes the window 300
milliseconds later, or, when the page has `#window-end-continue`, at its press. A window it cannot close stays, showing the sentences.

When Onshape asked PenguinSlicer to wait, the remedy's paragraph is
`<p id="again-at" data-wait-s="<seconds>">`, and `window-end.js` writes "Sign in again after 3:45
pm." in its place and in the report it sends. With no opener to tell, that window stays open.

## What the front server writes into a page

Beside the version's tag and the tags of
[the wizard's built files](wizard-front-server.md#the-wizards-built-files), in the order
below, after them:

| Tag | Written | The page |
|---|---|---|
| `<meta name="penguinslicer-page-id" content="<page id>">` | In every answer to `GET /` with `in=onshape`: the wizard's page and the Connect page | Uses it as [the page id](#the-page-id). A page in Onshape's panel that finds none makes an id of its own and goes on |
| `<meta name="penguinslicer-onshape-extra-origin" content="<origin>">` | When the setting `PENGUIN_ONSHAPE_EXTRA_ORIGIN` is given | Takes that one origin as passing the rule for an Onshape host, for the origin messages go to and are heard from |
| `<meta name="penguinslicer-panel-lines-s" content="<seconds>">` | When the setting `PENGUIN_PANEL_LINES_S` is given (seconds above zero) | Sends its batches of lines that many seconds apart in place of 2 |

`PENGUIN_ONSHAPE_EXTRA_ORIGIN` is the origin of the fake Onshape's page (`http://` or
`https://`, a host, an optional port, nothing after). The front server adds it to
`frame-ancestors`. A hosted front server (an `https` `PENGUIN_BASE_URL`) given it stops at
its start, naming the setting. Both settings are for runs on one machine.

### What the wizard's build adds

`make -C wizard build` takes `onshape/src/` as a third source beside `wizard/src/` and
`wizard/vendor/`:

- a module of `onshape/src/` that the wizard's code imports is built as any module of the
  wizard's, flat in `wizard/dist/assets/` under its name and hash. Every file directly in
  `onshape/src/` is named `onshape-<what>.js`, and the files of `onshape/src/open/` by
  what they are (its shared helpers `open-<what>.js`), so that none meets a name of the
  wizard's; a file of
  `onshape/src/open/` the wizard imports (`connect-trip.js`, `open-page.js`) is built the
  same way, under its own name; the build refuses two files that would get the same built
  name, as now;
- every file of `onshape/src/open/` is also written to `wizard/dist/open/` under its own
  name, with no hash, its bytes unchanged. The build refuses one that imports anything
  outside that folder;
- nothing else of `onshape/` is read: not `onshape/fake/`, not its tests.

## The log lines

Every line has the log's own `time`, `component` and `event`. `page_id` is in every line
below when the request carried one in its form. No line holds a token, a code of a trip, a
cookie or a secret. Examples of each, one object a line:
[examples/onshape-front/log-lines.jsonl](examples/onshape-front/log-lines.jsonl).

### Written by the front server, component `front`

| `event` | When | Fields |
|---|---|---|
| `panel_page` | Every `GET /` whose query has `in=onshape` | `page_id` (the one made for this answer). `answer`: `wizard` or `connect`. `cookie`: `none`, `unreadable` or `read`. `user_key`, when read. `parameters`: for each parameter of the query, at most 24, `name` (at most 40 characters) with its [shape](#the-shape-of-a-value), and `value` when the value is 24 hexadecimal characters or the parameter is `in`, `workspaceOrVersion`, `locale`, `after`, or a `server` that passes the rule (at most 100 characters). `sec_fetch_site`, `sec_fetch_dest`: those headers, at most 40 characters each, or `null`. `referer_origin`: the origin of `Referer`, at most 100 characters, or `null`. `user_agent`: at most 200 characters. `after`: the parameter `after` when it has a page id's form |
| `sign_in_trip` | As now, at `GET /signin` | Now also `window` (whether `window=1`) and `page_id` (the parameter `page`, when in its form) |
| `sign_in` | As now, at a sign-in | Now also `window` and `page_id`, from the trip |
| `error` | As now, for every error report answered | On a failed trip, now also `window` and `page_id` |
| `panel_user_mismatch` | A request whose `X-PenguinSlicer-Onshape-User` is not the cookie's user, answered `front.not_signed_in` | `user_key`. `panel_user`: the header's [shape](#the-shape-of-a-value). `user`: the cookie's user id's shape. `method`, `path` |
| `groups_read_again` | `GET /api/me` naming a company the cookie does not list | `user_key`, `company`, `found` (whether Onshape lists it for the user), `groups` (how many Onshape gave), `kept` (how many the cookie now lists), `calls` (1), or `failed`: the code answered; or `failed` `refused`, with `status`, when Onshape refused the read with a status that is not "Onshape did not answer", the answer then being as the cookie has it; or, with `calls` 0 and the answer as the cookie has it, `failed` `not_in_company` (Onshape did not list that company for the user within the last day) or `too_often` (the user's reads of the last hour are spent) |
| `onshape_call` | As now, every call to Onshape's interface | Now also `step`: `who`, `groups`, `kind`, `parts`, `definition`, `bom`, `sub_definition`, `units`, `export` or `download`; `hop`: on `export` and `download`, 0 for the export's own call and 1 to 3 for each redirect followed; `rate_limit_remaining`: Onshape's `X-Rate-Limit-Remaining` as a whole number, or `null`; `pick_number`, for a call of a pick. For a hop to a host other than Onshape's interface, `endpoint` is that host and its path, without the query |
| `onshape_answer` | After every `onshape_call` of the steps `groups`, `kind`, `parts`, `definition`, `bom`, `sub_definition`, `units`, `export` and `download` that Onshape answered, but a `200` of `export` or `download`, whose body is the STL | `step`, `hop`, `endpoint`, `status`, `user_key`, `pick_number`. `body`: the answer's body as text, its first 65,536 characters, with the request's access token written `[access token]`, its renewal token `[renewal token]` (each also when percent-encoded), the value after any `code=`, `token=`, `access_token=`, `refresh_token=` or `client_secret=` `[hidden]` and the query of every address in it `[query]`; for a redirect (a `3xx`), empty, since its body may repeat the signed address. `cut`: whether it was longer. `bytes`: its whole length. For a redirect: `location_host` and `location_path`, the address it points to without its query. `retry_after`: that header, on a `429` |
| `onshape_token` | As now, every token exchange | Now also `grant`: `authorization_code` or `refresh_token` |
| `onshape_renewal` | Every time a request needs the user's tokens renewed | `user_key`. `why`: `opening` (the page's `GET /api/me` from Onshape's panel, the cookie's own expiry time within 5 minutes or past), `expiring` (the same, before a call of another request) or `unauthorised` (Onshape answered `401`). `outcome`: `renewed` (Onshape gave a new pair), `shared` (the pair another request of this front server already got for the same renewal token; Onshape not asked), `refused` (Onshape refused the renewal token; answered `front.sign_in_renewing`, but `front.not_signed_in` for `opening`), `refused_again` (a renewal token this front server already saw refused, or a cookie that holds no renewal token, which the line's `detail` then says; answered `front.not_signed_in`), `unreachable`. For `refused`, `status` and `reason`: Onshape's `error` and `error_description` from the refusal's body, joined by `: `, the renewal token written `[renewal token]`, the cookie's access token `[access token]` and the client's secret `[client secret]` (each also when percent-encoded), the value after any `code=`, `token=`, `access_token=`, `refresh_token=` or `client_secret=` `[hidden]` and the query of every address `[query]`, cut to 200 characters, or `null`. `ms` |
| `cookie_tokens_newer` | An answer that moves the cookie's thirty days on, written with a newer pair than its request arrived with | `user_key`, `path` |
| `pick` | The end of every `POST /api/onshape/parts` that passed the checks of its form | `user_key`, `group`, `pick_number`, `message_id`. `context`: the request's, as checked. `pick`: the pick as JSON text, its first 16,384 characters; `pick_cut`. `outcome`: `part`, or the code answered. `element_kind`: Onshape's word for it, at most 40 characters. `read`: which row of the reader's table found the part id, `part_id_from`, and the occurrence path, `path_from`. `part`: `name`, `part_id`, `document_id`, `wvm` (`w`, `v` or `m`), `wvm_id`, `element_id`, `link_document_id`, `configuration` (`panel`, `instance` or `none`: whose configuration the export named). `configuration_unfilled`. `units`, and `units_why`: `inch`, `not_inch`, `unreadable` or `failed`. `bytes`, `triangles`, `sha256` (of the body) and `sha256_after_header` (of the body after its first 80 bytes). `calls`: how many `onshape_call` lines the pick wrote. `kept`: which answers came from the front server's memory, of `kind`, `parts`, `definition`, `bom`, `sub_definition`, `units`. `ms`. `second_route`: `null`, or when the definition answered 500 or above, `definition_status`, `row` (`part`, `sub_assembly`, or `null` when none was found) and `failed_step` (`bom`, `sub_definition`, or `null`) |
| `panel_lines_dropped` | A batch of `POST /api/onshape/lines` that had lines dropped | `user_key`, or `signed_in` false. `by_page`, `by_user`, `by_address`, `by_all`: how many each limit dropped. `not_allowed`: how many were of a kind not kept without a sign-in. `unknown`: how many were of no kind. `page_dropped`: the batch's own `dropped` |

`pick` holds the part's name, and `onshape_answer` the names in Onshape's answers; no
other line here holds a name.

### Written for the page, component `onshape`

One line for each line of a batch the front server keeps. Its `event` is `panel_` and the
line's `kind`: `panel_opened`, `panel_signin_window`, `panel_signin_check`,
`panel_storage_access`, `panel_script_fault`, `panel_message_heard`, `panel_message_sent`, `panel_user_guard`,
`panel_group_chosen`, `panel_pick_heard`, `panel_pick_sent`, `panel_pick_repeat`,
`panel_pick_ended`,
`panel_width`. Its fields are `page_id`, `seq`, `at_ms`, then `user_key` (or `signed_in`
false, without a sign-in), `page_version` when `X-PenguinSlicer-Page` has the version's
form, then the kind's own fields as checked.

### Reading them

`make -C front log ARGS="--report panel --since 2h"` prints the story of each page in
Onshape's panel in the span: for each `page_id`, its lines of both tables in the order of
`time`, one line each, a page's own lines in the order of `seq`, with the calls counted
(`onshape_call` lines whose status is 200 to 399, `download` hops counted apart). A
`page_id` with a `panel_page` line and no `panel_opened` line is marked as a page whose
code did not run. `after` joins the Connect page's load to the wizard's that followed it.

## The browser half and the wizard

The wizard's build takes the browser half's modules into the page
([What the wizard's build adds](#what-the-wizards-build-adds)), and the wizard's code
uses them through these exports and no other. Each takes the wizard's seams (the clock,
the module that makes every request) as arguments and reaches nothing by itself.

| Module of `onshape/src/` | Export | What it is |
|---|---|---|
| `onshape-context.js` | `readPanelContext({ search, ancestorOrigins, extraOrigin })` | [The panel context](#the-panel-context) from the page's query: `{ inOnshape, usable, fields, request, headers, messageIds, target }`. `inOnshape`: whether the query has `in=onshape`. `usable`: whether a part can be read with it. `fields`: the names of the fields taken. `request`: the object sent as `context`. `headers`: `{ document, user, company }`, each an id or `null`. `messageIds`: `{ documentId, workspaceId, elementId }` as they arrived. `target`: `{ origin, how }`, the origin messages go to (`*` for any) and `ancestor`, `server` or `any` |
| `onshape-context.js` | `isOnshapeOrigin(origin, extraOrigin)` | The rule for an Onshape host |
| `onshape-context.js` | `shapeOf(value)` | [The shape of a value](#the-shape-of-a-value), for the lines that hold one |
| `onshape-lines.js` | `createLines({ api, clock, pageId, everyS, startedAt })` | `{ add(kind, fields), flush() }`: the page's lines, numbered, batched and sent; `startedAt` is the page's start on the clock, from which `at_ms` counts |
| `onshape-lines.js` | `everySecondsOf(content)` | The seconds between batches from [the page's tag](#what-the-front-server-writes-into-a-page), else 2 |
| `onshape-panel.js` | `createOnshapePanel({ context, post, listen, api, clock, lines, hash, badAnswer, repeat })` | The exchange with Onshape's page and the picks. `post(message, targetOrigin)` and `listen(handler)` are the window's seam, the handler given `{ data, origin, fromParent }`, `fromParent` whether the message came from the embedding window. `badAnswer(path, status, text)`, optional, is the wizard's maker of `wizard.bad_answer`. `repeat(click)`, optional, is the wizard's memory of clicks: given a click's memory, true when it raised the part that click brought before, and then nothing is sent. It gives `{ start(), enterParts(), leaveParts(), subscribe(listener), pending(), idle(), pageLeft() }` |
| `onshape-panel.js` | `clickOf(context, pick)` | A click's memory, as text: the panel context's document, workspace or version, element and configuration with the pick's `selectionId`, `occurrencePath` and `workspaceMicroversionId`. Two clicks that say the same have the same memory; `null` when the pick has no `selectionId` or no `workspaceMicroversionId`, so that such a click is always exported |
| `onshape-sentences.js` | `CLICK_A_PART`, `ARRIVING`, `NO_DOCUMENT`, `NOT_ANSWERED`, `WINDOW_BLOCKED`, `CONNECT`, `SIGN_IN_WITH_ONSHAPE`, `ONSHAPE_WAIT`, `ONSHAPE_WAIT_UNTIL` | The Onshape integration's sentences the page itself writes: "Click a part in Onshape."; "Arriving from Onshape…"; `{ message: "PenguinSlicer was opened without a document.", remedy: "Close this panel and open it from a Part Studio or an Assembly in Onshape." }`; `NOT_ANSWERED(name)`, a pick whose three tries are spent, "Onshape did not answer about <name>, so it was not added." (the part's name when the report named it, else "the part you clicked") and "Click the part again later."; the blocked window's two; the Connect button's word; the failed trip's button, "Sign in with Onshape"; and while Onshape has asked PenguinSlicer to wait, "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again in <seconds> s.", or, more than 60 seconds ahead, "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again by itself at 3:45 pm.", in the browser's time zone |
| `open/again-at-page.js` | `timeFrom(ms, now)`, `showAgainAt({ doc, now })` | The time from which something works again, "3:45 pm" or "Sat 3:45 pm", in the browser's time zone; and the sentence "Sign in again after <time>." written on a page of a failed sign-in that Onshape asked to wait with, for `open/again-at.js` and `open/window-end.js` |
| `open/connect-trip.js` | `createConnectTrip({ open, listen, clock, whoIsSignedIn, record, pageId, origin, restricted })` | The trip by Connect, for the Connect page's script and for the wizard's home in Onshape's panel alike: `{ press(), subscribe(listener) }`, the listener told `{ outcome: 'signed_in' }`, `{ outcome: 'failed', report, withheld }` or `{ outcome: 'blocked' }`. `withheld`, true or absent, is a trip that signed in and left the panel signed out; `restricted()`, optional, is whether the browser said it keeps the cookies from the panel. `press()` calls `open(address)` before anything else. `pageId` goes into the window's address; `origin` is the front server's own, the only origin a window's message is heard from; `listen`'s handler is given `{ data, origin, source }` |
| `open/connect-trip.js` | `WINDOW_NAME`, `WINDOW_FEATURES` | The small window's name, `penguinslicer_signin`, and its size, 520 by 720 |
| `open/open-page.js` | `openedFields({ win, doc, context, home })`, `pageIdOf(content, makeOne)`, `faultText(error)`, `createWidthLine({ clock, readWidth, record })` | The fields of the line `opened`; the page id from its tag, else one of the page's own; an error's text for `script_fault`; the line `width`, at most once in 5 seconds |

What `createOnshapePanel` gives:

| Member | Meaning |
|---|---|
| `start()` | Sends `applicationInit`. Called once, when the page's code starts |
| `enterParts()` | The Parts step is shown: sends `requestSelection`, one open at most. After a click (`SUCCESS` with an entry) for the open request it asks again at once; after any other ending of the open request (`CANCELLED`, an empty answer, a status not yet seen) only after the retry policy's next wait (`retry`, handed in by the wizard), at most 12 in any 60 s; an answer for a request that is not the open one asks nothing again |
| `leaveParts()` | The Parts step is left: sends `stopRequest`. A pick already heard still ends |
| `pageLeft()` | The page is hidden for good or unloaded: sends `stopRequest` for the open request, so that a page reloaded in the same panel inherits none, and every pick not ended ends as stopped |
| `subscribe(listener)` | The listener is told, for each pick, `{ type: 'heard', pick }` the moment it is heard, `{ type: 'waiting', pick }` at its request's first failure while it is retried or 5 seconds after it was sent, `{ type: 'repeat_arriving', pick }` for each click on the same part while it is fetched, then exactly one of `{ type: 'part', pick, partSet, click }` (`click` the click's memory, or `null`), `{ type: 'refused', pick, report, click }` (an error report, shown as it is; `NOT_ANSWERED`'s sentences when the three tries are spent) and `{ type: 'stopped', pick }`. A click that `repeat` raised gives only `{ type: 'repeat', pick }`. `pick` is the pick's number. Gives a function that ends the subscription |
| `pending()` | How many picks are heard and not ended |
| `tryAgain(pick)` | A refused pick's Try again: the same click sent again as a new pick, whose number it gives; `null` for a pick not refused or no longer kept (the newest 20) |
| `idle()` | A promise that resolves once none is |

What the wizard does with it, in its home for Onshape's panel: adds the headers of
[a page in Onshape's panel](#the-headers-of-a-page-in-onshapes-panel) to every request;
calls `enterParts` and `leaveParts` as the Parts step is shown and left; on `heard` shows
the arriving row, held in memory only and counted among the parts still arriving; on
`waiting` gives that row the retry's words; on `part` removes that row and adds the part
set as it adds any, keeping the click's memory with the part (the newest 20 for each part,
in the stored plate); on `repeat` (its `repeat(click)` having found the click and raised
the part's quantity) flashes the part's row; on `repeat_arriving` raises the arriving row's
quantity, which the part keeps when it comes; on `refused` removes the arriving row and
shows the report as a notification keyed by its code and the click (the `refused` event's
`click`, else the pick), the same click refused the same way again replacing the notification
before it, with Try again (`tryAgain`) only when the report is `retryable`; and counts `pending()` among the work the Preview step
waits for. It sends `requestSelection` (through `enterParts`) only once its opening
`GET /api/me` has answered `200`; on `401` it shows Connect in place of the step at once.

## The fake Onshape

Every test uses the fake Onshape and none reaches Onshape. It has two parts, and one set
of answers:

- **Its interface** is the stand-in that already plays the sign-in
  (`front/tests/onshape_standin.py`, and the joined suite's `together/joined/onshape.py`).
  Both serve the files of [examples/onshape-interface/](examples/onshape-interface/README.md)
  for the calls of a pick, so that a calibration run corrects one place; the front server's
  also serves the second route's (a definition answering `500`, the bill of materials and a
  sub-assembly's definition). That folder's
  README marks each file, and each field a reader depends on, **seen** or **believed**,
  with where the belief comes from.
- **Its page** is `onshape/fake/`, static files: a page that embeds the wizard's page in a
  frame as Onshape does and answers its messages in the shapes of
  [examples/onshape-front/](examples/onshape-front/README.md) (`selection-answer-*.json`),
  answers a stop with the two messages seen (`REQUESTED_SELECTION` with status `STOPPED`,
  then `STOPPED_REQUEST`), answers a second request while one is open with `CANCELLED` for
  the open one (the shape seen, the cancelling believed), and carries a user and a company in the panel's address, as
  Onshape's page was seen to. It refuses a message without the three ids, saying so on its
  own page.
