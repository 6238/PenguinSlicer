# The fake Onshape's interface: its answers

The answers the fake Onshape's interface gives to the calls of a pick
([the Onshape integration and the front server](../../onshape-front-server.md#the-fake-onshape)).
Both stand-ins serve these files and hold no second form of them: the front server's
(`front/tests/onshape_standin.py`) and the joined suite's (`together/joined/onshape.py`).
The three files of the second route for an assembly (the bill of materials, the
sub-assembly's definition and the definition's `500`) are served by the front server's
stand-in only: the route is held by the front server's suite alone.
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
| `GET /assemblies/d/{d}/{wvm}/e/{e}` (with `configuration` when given) | The assembly's definition; when the test asks, `500` with Onshape's error body | [assembly-definition.json](assembly-definition.json), [definition-internal-error.json](definition-internal-error.json) |
| `GET /assemblies/d/{d}/{wvm}/e/{e}/bom?indented=true&multiLevel=false` (with `configuration` when given) | The assembly's bill of materials, top level | [assembly-bom.json](assembly-bom.json) |
| `GET /assemblies/d/{d}/v/{v}/e/…0d03` (with `configuration` and `linkDocumentId`) | The definition of the linked sub-assembly the bill of materials' first row names | [sub-assembly-definition.json](sub-assembly-definition.json) |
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
| Instance `IGussetCopy00000001` in `MSubAssembly1Instance00`, made by the sub-assembly's pattern `FGussetPattern01` from the seed `MGussetInstance0000002` (BELIEVED: a level's `patterns` with `seedToPatternInstances`, the instances a pattern made not among `instances`; SEEN Sun 2026-12-06: paths with ids beginning with `I` that the definition's instances did not hold) | The same | A path through an instance a pattern made names its seed's instance, part `JHH` |
| Instance `MConfiguredInstance003`, with a configuration of its own | The same | The export names the instance's configuration, not the panel context's |
| Instance `MScrewInstance00000004`, `isStandardContent` true | The same | `onshape.standard_content` |
| Instance `MLinkedInstance0000005`, of another document, with `documentVersion` | The same | Exported from that version, with the open document as `linkDocumentId` |
| Instance `MLinkedNoVersion000006`, of another document, with no `documentVersion` | The same | Exported from `documentMicroversion`, with `linkDocumentId` |
| Row of instance `MLinkedAssembly01`: a sub-assembly (`partId` empty) of document `…0d01` at version `…0d02`, element `…0d03` | [assembly-bom.json](assembly-bom.json) | The second route through a sub-assembly of another document |
| Row of instance `MBomRibInstance/1` (an id with a slash): part `JHD` of the open document, in its workspace, element `…0003`, named "Shooter Hood Rib" | The same | The second route to a part at the top level |
| Instance `MLinkedGusset0000001`, part `JKG` "Linked Gusset", of document `…0d01` | [sub-assembly-definition.json](sub-assembly-definition.json) | The part found in the sub-assembly's definition, exported from that document's version with `linkDocumentId` |

[assembly-bom.json](assembly-bom.json) is the bill of materials Onshape answered on Sun
2026-12-06 for one very large assembly, its structure and field names kept and two of its
five rows (one of each kind), with every name, id, address and free text replaced by
made-up values of the same form: ids by made-up ids, addresses by addresses of the same path
built from them, every other text by random letters and digits in the same pattern, every
decimal by a made-up one. A search of the made file for every string, key and word of three
or more characters of the original found only field names, Onshape's own type words
(`STRING`, `ENUM`, …) and the made-up values chosen here.

## What is seen and what is believed

Rows marked SEEN were shown by the owner's first use of the panel in real Onshape on Sun
2026-12-06 (the design of that day,
[Phase 4 after its first use in Onshape](../../../docs/specs/2026-12-06-phase-4-after-first-use-design.md),
"What was seen"). Every other row is BELIEVED, and is the first suspect when the record of
a real pick disagrees.

| Behaviour | Mark | From |
|---|---|---|
| A first pick of a part costs 4 calls and one download | SEEN Sun 2026-12-06 | The log of the first use |
| The definition of one very large assembly with linked sub-assemblies answers `500` every time, with the body of [definition-internal-error.json](definition-internal-error.json) (its support code made up) | SEEN Sun 2026-12-06 | The log of the first use; the owner's own Onshape session answered the same |
| The bill of materials answers where the definition does not: `rows`, each `relatedOccurrences` (instance ids) and `itemSource` (`documentId`, `wvmType`, `wvmId`, `elementId`, `partId` empty for a sub-assembly, `configuration`, `isStandardContent`); the name under the header whose `propertyName` is `name`; `type` `topLevel` | SEEN Sun 2026-12-06 | The owner's saved answer |
| `indented=true&multiLevel=false` gives the top level | BELIEVED | The OpenAPI description's parameters |
| A sub-assembly's definition answers where the whole assembly's does not, and holds its lower levels: the second route worked end to end (the bill of materials' row matched, the sub-assembly's definition read at a version in another document, the part exported at that version, its redirect and download) | SEEN Sun 2026-12-06 | The owner's second use, that afternoon: four parts of the very large assembly |
| The bill of materials once gave no answer in 10 s, and answered in 1.3 s (44 KB) the next time | SEEN Sun 2026-12-06 | The same; it now waits 60 s and is tried five times |
| An export's download takes about 15 s for one Part Studio and 1.5 s for another | SEEN Sun 2026-12-06 | The same; a download waits 45 s |
| An instance id may hold a slash (of the form `MQx7Kp2Lr9vB4sT/3`, or after its first letter), a plus, or begin with `I` | SEEN Sun 2026-12-06 | A click and the bill of materials; a tester's clicks in an ordinary Assembly |
| A level's `patterns`, each `seedToPatternInstances` from a seed instance's id to the ids of the instances the pattern made, which are not among `instances` | BELIEVED | Onshape's assembly definition; the ids beginning with `I` the definition's instances did not hold |
| A renewal in PenguinCAM's form, at opening, is answered with new tokens | SEEN Sun 2026-12-06 | The owner's second use: three renewals at opening answered `renewed` |
| Answers of `500` are not counted against the year's calls | SEEN Sun 2026-12-06 | Onshape's count rose by 17 at most across 50 such calls |
| A linked part is exported from its own document at the version the assembly names (`/parts/d/<other document>/v/<version>/e/<element>/partid/<id>/stl`) | SEEN Sun 2026-12-06 | The log of the first use |
| Onshape refused (`400`) the renewal of a cookie made the night before; its body and cause are not known | SEEN Sun 2026-12-06 | The log of the first use |
| The list of elements answers a list, each with `id` and `elementType` (`PARTSTUDIO`, `ASSEMBLY`); `elementId` narrows it to one | BELIEVED | PenguinCAM's print prototype (`print/onshape_parts.py`), never run against Onshape |
| A Part Studio's parts answer a list, each with `partId`, `name` and `bodyType` (`solid` for a solid) | BELIEVED | The prototype; the OpenAPI description (`BTPartMetadataInfo`) lists the fields |
| The assembly's definition: `rootAssembly.instances` and `subAssemblies[].instances`, an instance's `id`, `name`, `partId`, `documentId`, `elementId`, `documentVersion`, `documentMicroversion`, `configuration`, `fullConfiguration`, `isStandardContent`; a sub-assembly found by `documentId`, `elementId`, `documentMicroversion` and configuration | BELIEVED | The OpenAPI description (`BTAssemblyInstanceInfo`); the matching rule is the prototype's |
| An instance's name ends in a space and its number in angle brackets | BELIEVED | The prototype |
| The units answer `defaultUnits.units`, a list of `key` and `value`; the length's key is `LENGTH` and its values `INCH` and `MILLIMETER` | SEEN Sun 2026-12-06 | The units answered and were read in the first use; the OpenAPI description (`BTUnitInfo`) gives the list's shape |
| The STL export takes `mode`, `units` (`inch`, `millimeter`), `chordTolerance` in metres and `angleTolerance` in radians, and the prototype's `Accept` value | BELIEVED | The prototype; the OpenAPI description names the parameters |
| The export answers a redirect whose `Location` names another Onshape host (`cad-usw2.onshape.com/modelexport`), which takes the token | SEEN Sun 2026-12-06 | The log of the first use; the stand-ins point to their own address in its place |
| The redirect's status is `307` and its query is signed | BELIEVED | Onshape's documentation of the export; the prototype |
| A renewal answers a new renewal token and spends the one used | BELIEVED | Onshape's OAuth guide ("each refresh returns a new refresh token"); PenguinCAM's working code |
| `X-Rate-Limit-Remaining` on every answer, and `Retry-After` on a `429` | BELIEVED | Onshape's documentation of errors |
| `402` when the year's allowance is spent | BELIEVED | The same |
