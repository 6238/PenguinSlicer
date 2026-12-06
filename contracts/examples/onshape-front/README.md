# Examples: the Onshape integration and the front server

Each file here is one example of
[the contract between the Onshape integration and the front server](../../onshape-front-server.md):
a request, an error report, a message of Onshape's page, or lines of the log. The contract
wins over a file wherever the two differ. The ids are made up and agree with the answers
of the fake Onshape's interface in [onshape-interface/](../onshape-interface/README.md).

| File | What it is |
|---|---|
| [pick-request-part-studio.json](pick-request-part-studio.json) | The body of `POST /api/onshape/parts` for a part clicked in a Part Studio |
| [pick-request-assembly.json](pick-request-assembly.json) | The same for a part clicked in an Assembly, inside a sub-assembly, with the address's configuration unfilled |
| `pick-<code>.json` | The error report of each code of [The refusals](../../onshape-front-server.md#the-refusals): [export failed](pick-export-failed.json), [not a solid](pick-not-a-solid.json), [standard content](pick-standard-content.json), [pick unreadable](pick-unreadable.json), [path not followed](pick-path-not-followed.json), [part too detailed](pick-part-too-detailed.json), [unreachable](pick-unreachable.json), [asked too often](pick-asked-too-often.json), [took too long](pick-took-too-long.json), [document not readable](pick-document-not-readable.json), [allowance spent](pick-allowance-spent.json). The front server's suite asserts that each of its reports equals its file but for the `detail` |
| [lines-request.json](lines-request.json) | A batch of `POST /api/onshape/lines` from a signed-in page |
| [lines-request-not-signed-in.json](lines-request-not-signed-in.json) | A batch from the Connect page, with no sign-in: only the kinds kept without one |
| [log-lines.jsonl](log-lines.jsonl) | One example of each log line of [The log lines](../../onshape-front-server.md#the-log-lines), one object a line. They show shapes, not one story |
| [selection-answer-part-studio.json](selection-answer-part-studio.json) | Onshape's page's answer to `requestSelection` in a Part Studio: one pick |
| [selection-answer-assembly.json](selection-answer-assembly.json) | The same in an Assembly: the pick carries an occurrence path |
| [selection-answer-pending.json](selection-answer-pending.json) | The answer while nothing is picked yet, which is not a pick |
| [selection-answer-cancelled.json](selection-answer-cancelled.json) | The answer for a request a newer one replaced: no pick, and asked again only on the retry policy's waits when it was the page's open request |

## What is seen and what is believed

The four `selection-answer-*.json` files stand for Onshape's page, and are what the fake
Onshape's page sends.

| Behaviour | Mark | From |
|---|---|---|
| `messageName` `REQUESTED_SELECTION`, a list `selections`, and `status.statusCode` `PENDING` while nothing is picked | SEEN | PenguinCAM's CNC panel in production (`static/source_onshape.js`), for a face |
| The same answer for a whole part (`entityTypeSpecifier` `BODY`) | SEEN Sun 2026-12-06 | The owner's first use of PenguinSlicer's panel in real Onshape, in a Part Studio and an Assembly |
| An entry is `{selectionType: "BODY", selectionId, workspaceMicroversionId}`, the part's id in `selectionId` | SEEN Sun 2026-12-06 | The same use |
| An entry in an Assembly carries `occurrencePath`, a list of instance ids from the top level down to the part; an instance id may hold a slash | SEEN Sun 2026-12-06 | The same use |
| A stop answered by `REQUESTED_SELECTION` with `status.statusCode` `STOPPED` and no selections, then `STOPPED_REQUEST` | SEEN Sun 2026-12-06 | The same use; played by the fake Onshape's page, with no file here |
| An entry names its part as `partId`, `bodyId`, `occurrence.path` or `path` | BELIEVED | The CNC panel and PenguinCAM's print prototype; the front server's reader keeps them as other names |
| `status.statusCode` `SUCCESS` on a pick, with the request's `messageId` | SEEN Sun 2026-12-06 | The owner's second use, that afternoon |
| The three ids on a `SUCCESS` answer | BELIEVED | The prototype's made-up messages |
| A cancelled request answered by `REQUESTED_SELECTION` with its `messageId` and `status.statusCode` `CANCELLED`, nothing else (`selection-answer-cancelled.json`) | SEEN Sun 2026-12-06 | The owner's second use: a page reloaded for a new version was told the request of the page before it was cancelled |
| A second `requestSelection` while one is open cancels the open one | BELIEVED | The order of that day's lines; played by the fake Onshape's page |
