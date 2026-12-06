# The fake Onshape's interface: its answers

The answers the fake Onshape's interface gives to the calls of a pick
([the Onshape integration and the front server](../../onshape-front-server.md#the-fake-onshape)).
Both stand-ins serve these files and hold no second form of them: the front server's
(`front/tests/onshape_standin.py`) and the joined suite's (`together/joined/onshape.py`).
A calibration run that finds Onshape answering otherwise corrects a file here, and the
row of the reader's table that reads it.

Paths are under Onshape's interface, `/api/v13`. `{d}` is a document id, `{wvm}` one of
`w`, `v` and `m` with its id, `{e}` an element id. Every call carries
`Authorization: Bearer <the user's access token>`; one without a token the stand-in
issued is answered `401` (SEEN, in phase 3).

| Call | The stand-in answers | File |
|---|---|---|
| `GET /documents/d/{d}/{wvm}/elements?elementId={e}` | The element named, in a list | [elements-part-studio.json](elements-part-studio.json) for `…0003`, [elements-assembly.json](elements-assembly.json) for `…0004` |
| `GET /parts/d/{d}/{wvm}/e/{e}` (with `configuration` and `linkDocumentId` when given) | The Part Studio's parts | [parts.json](parts.json) |
| `GET /assemblies/d/{d}/{wvm}/e/{e}` (with `configuration` when given) | The assembly's definition | [assembly-definition.json](assembly-definition.json) |
| `GET /documents/d/{d}/{wvm}/unitinfo` | The document's units | [unitinfo-inch.json](unitinfo-inch.json), or [unitinfo-millimeter.json](unitinfo-millimeter.json) when the test asks |
| `GET /parts/d/{d}/{wvm}/e/{e}/partid/{part id}/stl?mode=binary&units=…&chordTolerance=0.00005&angleTolerance=0.1309` (with `configuration` and `linkDocumentId` when given), `Accept: application/vnd.onshape.v1+octet-stream` | `307` with a `Location` on the stand-in's own address; that address answers `200` with the bytes of [the example spacer](../parts/spacer.stl) | none: the bytes are the spacer's |
| `POST` to the token address with `grant_type=refresh_token` | A new pair of tokens; the renewal token used is spent, and a second use of it is answered `400` with `{"error": "invalid_grant"}` | none: made by the stand-in |

The stand-in records every request it receives, so that a test reads what was asked: the
path, the query, the `Accept` value and whether the token went with it.

## The parts and instances in the files

| What | Where | For |
|---|---|---|
| Part `JHD`, "Shooter Hood Rib", solid | [parts.json](parts.json) | A pick that becomes a part |
| Part `JHH`, "Gusset", solid | [parts.json](parts.json) | The part of the instance inside the sub-assembly |
| Part `JHF`, "Hood Surface", `bodyType` `sheet` | [parts.json](parts.json) | `onshape.not_a_solid` |
| Instance `MRibInstance000000001`, of `JHD`, in the open document | [assembly-definition.json](assembly-definition.json) | A pick in an Assembly: exported from the open document's workspace |
| Instances `MSubAssembly1Instance00`, then `MGussetInstance0000002` ("Gusset <2>") | The same | An occurrence path through a sub-assembly; the name without its number |
| Instance `MConfiguredInstance003`, with a configuration of its own | The same | The export names the instance's configuration, not the panel context's |
| Instance `MScrewInstance00000004`, `isStandardContent` true | The same | `onshape.standard_content` |
| Instance `MLinkedInstance0000005`, of another document, with `documentVersion` | The same | Exported from that version, with the open document as `linkDocumentId` |
| Instance `MLinkedNoVersion000006`, of another document, with no `documentVersion` | The same | Exported from `documentMicroversion`, with `linkDocumentId` |

## What is seen and what is believed

Nothing here has been seen from Onshape: no call of a pick has been made to it. Each row
is BELIEVED, and is the first suspect when the record of a real pick disagrees.

| Behaviour | Mark | From |
|---|---|---|
| The list of elements answers a list, each with `id` and `elementType` (`PARTSTUDIO`, `ASSEMBLY`); `elementId` narrows it to one | BELIEVED | PenguinCAM's print prototype (`print/onshape_parts.py`), never run against Onshape |
| A Part Studio's parts answer a list, each with `partId`, `name` and `bodyType` (`solid` for a solid) | BELIEVED | The prototype; the OpenAPI description (`BTPartMetadataInfo`) lists the fields |
| The assembly's definition: `rootAssembly.instances` and `subAssemblies[].instances`, an instance's `id`, `name`, `partId`, `documentId`, `elementId`, `documentVersion`, `documentMicroversion`, `configuration`, `fullConfiguration`, `isStandardContent`; a sub-assembly found by `documentId`, `elementId`, `documentMicroversion` and configuration | BELIEVED | The OpenAPI description (`BTAssemblyInstanceInfo`); the matching rule is the prototype's |
| An instance's name ends in a space and its number in angle brackets | BELIEVED | The prototype |
| The units answer `defaultUnits.units`, a list of `key` and `value`; the length's key is `LENGTH` and its values `INCH` and `MILLIMETER` | BELIEVED | The OpenAPI description (`BTUnitInfo`) gives the list's shape; the key and the values are a guess |
| The STL export takes `mode`, `units` (`inch`, `millimeter`), `chordTolerance` in metres and `angleTolerance` in radians, and the prototype's `Accept` value | BELIEVED | The prototype; the OpenAPI description names the parameters |
| The export answers `307` with a `Location`, and the address it names wants the token | BELIEVED | Onshape's documentation of the export; the prototype |
| A renewal answers a new renewal token and spends the one used | BELIEVED | Onshape's OAuth guide ("each refresh returns a new refresh token"); PenguinCAM's working code |
| `X-Rate-Limit-Remaining` on every answer, and `Retry-After` on a `429` | BELIEVED | Onshape's documentation of errors |
| `402` when the year's allowance is spent | BELIEVED | The same |
