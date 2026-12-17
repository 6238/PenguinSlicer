"""The configuration history's routes (contracts/wizard-front-server.md, "To be built: the
configuration format 2, its history and the catalog", "The history"):
`GET /api/configuration/history`, `GET /api/configuration/history/<entry>` and
`GET /api/configuration/history/<entry>/file`, registered through `app.py`'s one tuple of
routes modules. Each is signed in, checks the Onshape group, and is safe to repeat.

An `<entry>` not of the id's form (20 characters of `[a-z0-9]`) is `400 front.bad_request`
before any read. An entry holding a path separator never reaches a view: a `/` makes another
path, and an encoded one (`%2F`) is refused by the application's rule for every request; both
are `404 front.no_such_request`, before any read too.
"""

import json
import re
from pathlib import Path

from flask import Response

from . import configuration_history as history
from .buckets import BucketUnavailable, NotFound
from .configuration_formats import parse_differences
from .configuration_merge import merged
from .context import context
from .errors import FrontError
from .identity import acts_for_group, current_group, signed_in
from .records import UnreadableRecord, read_record

#: The built-in default, format 2 (contracts/configuration.md, "To be built"), whose
#: `changes` give PenguinSlicer's entries.
DEFAULT_BYTES = Path(__file__).with_name("default_configuration_2.json").read_bytes()
#: The characters an Onshape group's id keeps in the file's name; any other is a `-`.
_FILE_NAME_CHARACTER = re.compile(r"[^A-Za-z0-9._-]")


def register(app):
    """Add this module's routes to `app`."""
    app.add_url_rule("/api/configuration/history", "configuration_history",
                     read_history, methods=["GET"])
    app.add_url_rule("/api/configuration/history/<entry>", "configuration_history_entry",
                     read_entry, methods=["GET"])
    app.add_url_rule("/api/configuration/history/<entry>/file", "configuration_history_file",
                     read_file, methods=["GET"])


def built_in_default():
    return json.loads(DEFAULT_BYTES)


def current_configuration(group):
    """The Onshape group's stored differences (or None) and its merged configuration, which
    PenguinSlicer's entries are shown against.

    Reads `config-2/<group>.json`, holds it to the differences' rules as the read with
    `shape=new` does (`configuration_formats.parse_differences`), and merges it over the
    built-in default with unit 1F's merge, `configuration_merge.merged(default, differences)`,
    which takes differences already held to the rules and never refuses any itself.
    Differences that cannot be read or break a rule count as none, so the merged
    configuration is the built-in default alone, as the read with `shape=new` answers for
    unusable differences. A format 1 document is not turned into differences here (that asks
    the slice service): the read with `shape=new`, which the page makes first, does it."""
    ctx = context()
    default = built_in_default()
    try:
        record = read_record(ctx["state_bucket"], f"config-2/{group}.json",
                             "configuration", ctx["log"])[0]
    except (NotFound, UnreadableRecord):
        record = None
    differences = None
    if record is not None:
        differences, _broken = parse_differences(json.dumps(record).encode())
    return differences, merged(default, differences)


@acts_for_group
def read_history():
    identity = signed_in()
    group = current_group(identity)
    ctx = context()
    try:
        differences, merged = current_configuration(group)
        return history.history(ctx["state_bucket"], ctx["log"], group, built_in_default(),
                               merged, differences)
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"reading {history.folder(group)}: {exc}") from None


@acts_for_group
def read_entry(entry):
    return _entry(entry, is_file=False)


@acts_for_group
def read_file(entry):
    return _entry(entry, is_file=True)


def _entry(entry, is_file):
    identity = signed_in()
    group = current_group(identity)
    if not history.ENTRY_ID.fullmatch(entry):
        raise FrontError("front.bad_request",
                         "a history entry's id is 20 characters of a-z and 0-9")
    ctx = context()
    try:
        if is_file:
            return _file(ctx, identity, group, entry)
        return {"entry": entry, "differences": history.entry_document(
            ctx["state_bucket"], ctx["log"], group, entry)}
    except NotFound:
        raise FrontError("front.configuration_save_unknown",
                         f"No history document for the entry {entry} of this Onshape "
                         "group.") from None
    except UnreadableRecord as exc:
        raise FrontError("front.unexpected", f"the history entry {entry}: {exc}") from None
    except BucketUnavailable as exc:
        raise FrontError("front.state_bucket_unreachable",
                         f"reading {history.folder(group)}{entry}: {exc}") from None


def _file(ctx, identity, group, entry):
    document = history.configuration_file(ctx["state_bucket"], ctx["log"], group,
                                          identity.group_name(group), entry,
                                          built_in_default())
    name = (f"penguinslicer-{_FILE_NAME_CHARACTER.sub('-', group)}-"
            f"{history.file_date(document['at'])}.json")
    return Response(json.dumps(document), 200, content_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
