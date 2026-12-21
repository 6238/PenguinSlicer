"""Reading a pick and Onshape's answers about it, from phase 4 (README-details.md, "A pick
into a part"; contracts/onshape-front-server.md, `POST /api/onshape/parts`).

Every reading of something Onshape sends is a table or a small function here, each row or
rule marked with where its belief comes from, so that a calibration run (a recorded pick
or answer, from the lines `pick` and `onshape_answer`, held against the fake Onshape's
files in contracts/examples/onshape-interface/) changes a row, never the code around it.
Each row is BELIEVED until the record of a real pick shows it, and is then marked SEEN with
its date; a BELIEVED row is the first suspect when the record disagrees. The owner's first use
of the panel in real Onshape, Sun 2026-12-06, showed the rows marked SEEN that day.

Nothing here calls Onshape or writes a line.
"""

import re
import struct

#: The reader's table for a pick's part id: the names under which an entry of Onshape's
#: `REQUESTED_SELECTION` answer is looked in, in order, for the part's id. The first row
#: whose value is a part id of the right form finds it.
PART_ID_ROWS = (
    # BELIEVED: PenguinCAM's CNC panel (SEEN in production for a face) reads `partId`, else
    # `bodyId`, beside a face's id; its print prototype reads the same for a body (never run
    # in Onshape).
    "partId",
    "bodyId",
    # SEEN Sun 2026-12-06: a click on a part (`selectionType` `BODY`) carries the part's id in
    # `selectionId`.
    "selectionId",
    "entityId",
)
#: The reader's table for an Assembly's occurrence path, in order: a dotted name is looked
#: for inside an object. `occurrencePath` SEEN Sun 2026-12-06: a list of instance ids from
#: the top level down to the part; the other two BELIEVED (the prototype accepts them).
PATH_ROWS = ("occurrencePath", "occurrence.path", "path")

#: A part id: 1 to 100 letters, digits, `_`, `:`, `+`, `/`, `=` and `-`. The prototype's set
#: left out `/`; SEEN Mon 2026-12-21: a click on a part of a configured Part Studio carried
#: `selectionId` `J/D` (Onshape's ids use the base-64 alphabet, `/` and `+` included). A part
#: id enters an address only through `quote(..., safe="")`, the export's `partid/` segment.
PART_ID = re.compile(r"[A-Za-z0-9_:+/=-]{1,100}")
#: An instance id of an occurrence path is any text of 1 to `MAX_INSTANCE_ID` characters:
#: nothing about its characters is assumed, since an instance id never enters an address and
#: is only compared. SEEN Sun 2026-12-06: ids of 17 characters with a slash after the first
#: letter, with a slash and a plus, beginning with `I`,
#: and of the form `MQx7Kp2Lr9vB4sT/3`, in clicks and in the bill of materials'
#: `relatedOccurrences`.
MAX_INSTANCE_ID = 200
#: The longest occurrence path read (*proposed*): far past any real nesting.
MAX_PATH = 32
#: The kinds of element a pick is resolved in, as the list of elements names them
#: (BELIEVED: the prototype; the OpenAPI description's `elementType`).
PART_STUDIO = "PARTSTUDIO"
ASSEMBLY = "ASSEMBLY"
#: A solid part's `bodyType` (BELIEVED: the prototype; the OpenAPI description,
#: `BTPartMetadataInfo`).
SOLID = "solid"
#: The number Onshape adds to an instance's name (BELIEVED: the prototype): `Gusset <2>`.
INSTANCE_NUMBER = re.compile(r"\s*<\d+>\s*$")
#: A configuration is cut to this many characters before it reaches a call.
MAX_CONFIGURATION = 2000
#: The binary STL's header and the size of each triangle's record.
STL_HEADER = 80
STL_TRIANGLE = 50


class Unusable(Exception):
    """An answer of Onshape's has a shape the reader cannot use (`onshape.pick_unreadable`);
    the message says what."""


def _found(entry, name):
    value = entry
    for key in name.split("."):
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


def read_pick(pick):
    """(part id, the row that found it, occurrence path, the row that found it), each pair
    None when no row finds one. An occurrence path is a list of 1 to `MAX_PATH` instance ids,
    each text of 1 to `MAX_INSTANCE_ID` characters."""
    part_id = part_from = path = path_from = None
    for row in PART_ID_ROWS:
        value = _found(pick, row)
        if isinstance(value, str) and PART_ID.fullmatch(value):
            part_id, part_from = value, row
            break
    for row in PATH_ROWS:
        value = _found(pick, row)
        if isinstance(value, list) and 1 <= len(value) <= MAX_PATH and all(
                isinstance(item, str) and 1 <= len(item) <= MAX_INSTANCE_ID for item in value):
            path, path_from = list(value), row
            break
    return part_id, part_from, path, path_from


def element_kind(body, element_id):
    """Onshape's word for the kind of the element `element_id` in the list of elements
    (BELIEVED: a list of objects with `id` and `elementType`), or None when the list does not
    hold it."""
    if not isinstance(body, list):
        raise Unusable("the list of elements is not a list")
    for element in body:
        if isinstance(element, dict) and element.get("id") == element_id:
            kind = element.get("elementType")
            return kind if isinstance(kind, str) else None
    return None


def part_in_studio(body, part_id):
    """The part `part_id` of a Part Studio's list of parts (BELIEVED: a list of objects with
    `partId`, `name` and `bodyType`), as {"name", "body_type"}, or None when the list does
    not hold it. A part without a name is named by its id."""
    if not isinstance(body, list):
        raise Unusable("the Part Studio's list of parts is not a list")
    for part in body:
        if isinstance(part, dict) and part.get("partId") == part_id:
            name = part.get("name")
            return {"name": name if isinstance(name, str) and name.strip() else part_id,
                    "body_type": part.get("bodyType")}
    return None


def _same_definition(instance, sub):
    """Whether `sub` (an entry of `subAssemblies`) is the definition of the instance of a
    sub-assembly `instance`: the same document, element, microversion and configuration
    (BELIEVED: the prototype's rule)."""
    for key in ("documentId", "elementId", "documentMicroversion"):
        if instance.get(key) != sub.get(key):
            return False
    full = instance.get("fullConfiguration"), sub.get("fullConfiguration")
    if full[0] is not None and full[1] is not None:
        return full[0] == full[1]
    return instance.get("configuration") == sub.get("configuration")


def walk(definition, path):
    """The instance an occurrence path names, walked through the assembly's definition
    (BELIEVED: `rootAssembly.instances`, and `subAssemblies[].instances` for each
    sub-assembly along the path), or None when the path names nothing in it. The last
    instance is the one named; a path through an instance that is no sub-assembly names
    nothing."""
    if not isinstance(definition, dict) or not isinstance(definition.get("rootAssembly"),
                                                          dict):
        raise Unusable("the assembly's definition has no rootAssembly")
    instances = definition["rootAssembly"].get("instances")
    subs = definition.get("subAssemblies") or []
    if not isinstance(instances, list) or not isinstance(subs, list):
        raise Unusable("the assembly's definition holds no list of instances")
    return _walked(definition, path)[0]


def _level_patterns(level):
    patterns = level.get("patterns") if isinstance(level, dict) else None
    return [p for p in patterns if isinstance(p, dict)] if isinstance(patterns, list) else []


def _instance_at(level, instance_id):
    """The instance `instance_id` names at one level (`rootAssembly` or an entry of
    `subAssemblies`): one of its `instances`, else, for an instance a pattern made, its
    seed's instance (BELIEVED: Onshape's assembly definition lists a level's patterns under
    `patterns`, each `seedToPatternInstances` mapping a seed instance's id to the ids of the
    instances the pattern made, which are not among `instances`; SEEN Sun 2026-12-06: paths
    holding ids beginning with I, which the instances of the definition did not hold)."""
    instances = [i for i in level.get("instances") or [] if isinstance(i, dict)]
    found = next((i for i in instances if i.get("id") == instance_id), None)
    if found is not None:
        return found
    for pattern in _level_patterns(level):
        seeds = pattern.get("seedToPatternInstances")
        if not isinstance(seeds, dict):
            continue
        for seed, made in seeds.items():
            if isinstance(made, list) and instance_id in made:
                return next((i for i in instances if i.get("id") == seed), None)
    return None


def _walked(definition, path):
    """(the instance the path names or None, the instances matched in order, the level where
    the walk stopped)."""
    level = definition["rootAssembly"]
    subs = definition.get("subAssemblies") or []
    matched = []
    for depth, instance_id in enumerate(path):
        instance = _instance_at(level, instance_id)
        if instance is None:
            return None, matched, level
        matched.append(instance)
        if depth == len(path) - 1:
            return instance, matched, level
        sub = next((s for s in subs if isinstance(s, dict) and _same_definition(instance, s)),
                   None)
        if sub is None or not isinstance(sub.get("instances"), list):
            return None, matched, None
        level = sub
    return None, matched, level


def walk_trace(definition, path):
    """Where the walk of `path` stopped, for the pick's line when the path names no part:
    how many leading ids matched, the `type` of the instance at each matched step, how many
    occurrences the definition lists, whether any occurrence's path holds the first id not
    matched, that id's first letter, and at the level where it stopped the first letters of
    its instances' ids counted by letter and the number of its patterns. Holds no id."""
    _found, matched, level = _walked(definition, path)
    occurrences = definition["rootAssembly"].get("occurrences")
    occurrences = [o for o in occurrences if isinstance(o, dict)] \
        if isinstance(occurrences, list) else []
    unmatched = path[len(matched)] if len(matched) < len(path) else None
    letters = {}
    for instance in (level or {}).get("instances") or []:
        if isinstance(instance, dict) and isinstance(instance.get("id"), str) \
                and instance["id"]:
            letters[instance["id"][0]] = letters.get(instance["id"][0], 0) + 1
    return {
        "matched": len(matched),
        "types": [str(i.get("type"))[:40] for i in matched],
        "occurrences": len(occurrences),
        "unmatched_in_occurrences": unmatched is not None and any(
            isinstance(o.get("path"), list) and unmatched in o["path"] for o in occurrences),
        "level_letters": dict(sorted(letters.items())[:20]),
        "level_patterns": len(_level_patterns(level)),
        "unmatched_letter": unmatched[0] if unmatched else None,
    }


def body_type_in_definition(definition, instance):
    """The `bodyType` the definition's list of `parts` gives the instance's part, or None
    when it gives none (BELIEVED: the OpenAPI description's `parts`, each `documentId`,
    `elementId`, `partId` and `bodyType`)."""
    for part in definition.get("parts") or []:
        if isinstance(part, dict) and all(part.get(key) == instance.get(key) for key in
                                          ("documentId", "elementId", "partId")):
            return part.get("bodyType")
    return None


def instance_name(instance, part_id):
    """The instance's name without the number Onshape adds (`Gusset <2>` gives `Gusset`);
    the part id when it has none."""
    name = instance.get("name")
    if not isinstance(name, str) or not INSTANCE_NUMBER.sub("", name).strip():
        return part_id
    return INSTANCE_NUMBER.sub("", name).strip()


def instance_source(instance, document_id, wvm, wvm_id):
    """Where the part of an Assembly's instance is exported from: a part of the open
    document from the workspace or version the page was opened on; a part of another
    document from the version the instance names (SEEN Sun 2026-12-06: a linked part was
    exported so), else from the microversion it names (BELIEVED: the prototype), with the
    open document as the link document. `document_id`, `wvm` and `wvm_id` are the place of
    the document the definition was read at. Gives the fields of the
    pick line's `part` but `name`; raises `Unusable` for an id not of Onshape's form."""
    from .panel_rules import is_onshape_id

    part_id = instance.get("partId")
    other = instance.get("documentId")
    element = instance.get("elementId")
    if not isinstance(part_id, str) or not PART_ID.fullmatch(part_id):
        raise Unusable("the instance named carries no part id of the right form")
    if not is_onshape_id(other) or not is_onshape_id(element):
        raise Unusable("the instance named carries a document or element id of another form")
    configuration = instance.get("configuration")
    configuration = configuration[:MAX_CONFIGURATION] if isinstance(configuration, str) \
        and configuration else None
    source = {"part_id": part_id, "element_id": element, "configuration": configuration}
    if other.lower() == document_id.lower():
        return {**source, "document_id": document_id, "wvm": wvm, "wvm_id": wvm_id,
                "link_document_id": None}
    version, micro = instance.get("documentVersion"), instance.get("documentMicroversion")
    if is_onshape_id(version):
        return {**source, "document_id": other, "wvm": "v", "wvm_id": version,
                "link_document_id": document_id}
    if is_onshape_id(micro):
        return {**source, "document_id": other, "wvm": "m", "wvm_id": micro,
                "link_document_id": document_id}
    raise Unusable("the instance of another document names neither a version nor a "
                   "microversion")


#: The `wvmType` values a row's source may name (SEEN Sun 2026-12-06: `v` for a sub-assembly
#: of another document, `w` for a part of the open document; `m` BELIEVED).
BOM_PLACES = ("w", "v", "m")
#: The header whose column holds a row's name, by its `propertyName` (SEEN Sun 2026-12-06).
BOM_NAME_PROPERTY = "name"


def bom_row(body, instance_id):
    """The row of an assembly's bill of materials, top level, that stands for the instance
    `instance_id` (SEEN Sun 2026-12-06: `rows`, each with `relatedOccurrences`, a list of
    instance ids, and `itemSource`, with `documentId`, `wvmType`, `wvmId`, `elementId`,
    `partId` (empty for a sub-assembly), `configuration` and `isStandardContent`; the name in
    `headerIdToValue` under the id of the header whose `propertyName` is `name`), or None when
    no row does. Gives `kind` (`part` when `partId` is given, else `sub_assembly`), `name`
    (None when the row gives none), `standard_content`, `part_id`, `document_id`, `wvm`,
    `wvm_id`, `element_id` and `configuration`; raises `Unusable` for another shape, or for a
    source whose ids are not of their form."""
    from .panel_rules import is_onshape_id

    rows = body.get("rows") if isinstance(body, dict) else None
    if not isinstance(rows, list):
        raise Unusable("the bill of materials holds no list of rows")
    row = next((r for r in rows if isinstance(r, dict)
                and isinstance(r.get("relatedOccurrences"), list)
                and instance_id in r["relatedOccurrences"]), None)
    if row is None:
        return None
    source = row.get("itemSource")
    if not isinstance(source, dict):
        raise Unusable("the row of the bill of materials has no itemSource")
    part_id = source.get("partId") or None
    if not all(is_onshape_id(source.get(key)) for key in ("documentId", "wvmId", "elementId")) \
            or source.get("wvmType") not in BOM_PLACES \
            or (part_id is not None and not (isinstance(part_id, str)
                                             and PART_ID.fullmatch(part_id))):
        raise Unusable("the row of the bill of materials names a source of another form")
    headers = body.get("headers") if isinstance(body.get("headers"), list) else []
    named = next((h.get("id") for h in headers if isinstance(h, dict)
                  and h.get("propertyName") == BOM_NAME_PROPERTY), None)
    values = row.get("headerIdToValue") if isinstance(row.get("headerIdToValue"), dict) else {}
    # a header id that is not text names nothing: the row is then unnamed
    name = values.get(named) if isinstance(named, str) else None
    if not isinstance(name, str) or not name.strip():
        name = part_id
    configuration = source.get("configuration")
    return {"kind": "part" if part_id else "sub_assembly", "name": name,
            "standard_content": source.get("isStandardContent") is True, "part_id": part_id,
            "document_id": source["documentId"], "wvm": source["wvmType"],
            "wvm_id": source["wvmId"], "element_id": source["elementId"],
            "configuration": configuration[:MAX_CONFIGURATION]
            if isinstance(configuration, str) and configuration else None}


def units_of(body):
    """(units, why) from the document's units (`defaultUnits.units`, a list of `key` and
    `value`, the length's key `LENGTH` and its values `INCH` and `MILLIMETER`; SEEN Sun
    2026-12-06, the units answered and were read):
    `("in", "inch")` for inches; `("mm", "not_inch")` for any other length; `("mm",
    "unreadable")` for an answer of another shape."""
    units = body.get("defaultUnits") if isinstance(body, dict) else None
    units = units.get("units") if isinstance(units, dict) else None
    if not isinstance(units, list):
        return "mm", "unreadable"
    for entry in units:
        if isinstance(entry, dict) and entry.get("key") == "LENGTH":
            value = entry.get("value")
            if not isinstance(value, str):
                return "mm", "unreadable"
            return ("in", "inch") if value.upper() == "INCH" else ("mm", "not_inch")
    return "mm", "unreadable"


def stl_triangles(data):
    """The triangles of a binary STL, or None when `data` is not one: an 80-byte header, the
    count, and exactly that many 50-byte records."""
    if len(data) < STL_HEADER + 4:
        return None
    count = struct.unpack_from("<I", data, STL_HEADER)[0]
    if len(data) != STL_HEADER + 4 + STL_TRIANGLE * count:
        return None
    return count
