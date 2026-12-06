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
| `pick-<code>.json` | The error report of each code of [The refusals](../../onshape-front-server.md#the-refusals): [export failed](pick-export-failed.json), [not a solid](pick-not-a-solid.json), [standard content](pick-standard-content.json), [pick unreadable](pick-unreadable.json), [part too detailed](pick-part-too-detailed.json), [unreachable](pick-unreachable.json), [asked too often](pick-asked-too-often.json), [took too long](pick-took-too-long.json), [document not readable](pick-document-not-readable.json), [allowance spent](pick-allowance-spent.json). The front server's suite asserts that each of its reports equals its file but for the `detail` |
| [lines-request.json](lines-request.json) | A batch of `POST /api/onshape/lines` from a signed-in page |
| [lines-request-not-signed-in.json](lines-request-not-signed-in.json) | A batch from the Connect page, with no sign-in: only the kinds kept without one |
| [log-lines.jsonl](log-lines.jsonl) | One example of each log line of [The log lines](../../onshape-front-server.md#the-log-lines), one object a line. They show shapes, not one story |
| [selection-answer-part-studio.json](selection-answer-part-studio.json) | Onshape's page's answer to `requestSelection` in a Part Studio: one pick |
| [selection-answer-assembly.json](selection-answer-assembly.json) | The same in an Assembly: the pick carries an occurrence path |
| [selection-answer-pending.json](selection-answer-pending.json) | The answer while nothing is picked yet, which is not a pick |

## What is seen and what is believed

The three `selection-answer-*.json` files stand for Onshape's page, and are what the fake
Onshape's page sends.

| Behaviour | Mark | From |
|---|---|---|
| `messageName` `REQUESTED_SELECTION`, a list `selections`, and `status.statusCode` `PENDING` while nothing is picked | SEEN | PenguinCAM's CNC panel in production (`static/source_onshape.js`), for a face |
| The same answer for a whole part (`entityTypeSpecifier` `BODY`) | BELIEVED | PenguinCAM's print prototype, never run in Onshape; Onshape's documentation lists `BODY` |
| An entry names its part as `partId` | BELIEVED | The CNC panel reads `partId`, else `bodyId`, beside a face's id |
| `entityType`, `selectionType`, `selectionId`, `elementId` in an entry | BELIEVED | The prototype's made-up messages (`testbed/host/onshape_shapes.js`) |
| An entry in an Assembly carries `occurrencePath`, a list of instance ids from the top | BELIEVED | The prototype, which also accepts `occurrence.path` and `path` |
| `status.statusCode` `SUCCESS` on a pick, and the three ids and `messageId` on the answer | BELIEVED | The prototype's made-up messages |
