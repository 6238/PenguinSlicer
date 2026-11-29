"""The one-line description of a plate (contracts/wizard-front-server.md, "The one-line
description of a plate"; README-details.md, "Running the relay, from phase 5").

The front server writes it when a plate configuration is submitted, from the plate
configuration it passes to the slice service, and keeps it in the slice job's record until a
send hands it to the relay; no page writes it. It counts the instances of each part by the
part's `name`, orders the names by their count, most first, a tie in the order the plate
configuration lists its parts, and names the one part, the first two, or the first and how
many others; with several parts the count, which is the plate's, stands before a colon:

    1 instance of Gusset Plate
    8 instances of Gusset Plate
    12 instances: Gusset Plate and L Bracket
    16 instances: Gusset Plate and 2 other parts

A name longer than `MAX_NAME_CHARS` is cut to one fewer and ends in `…`. A plate
configuration of another form, which the slice service will refuse, has no description
(None) and is never a failure here. A record of a slice submitted before phase 5 has none,
and is described from its summary's count of instances (`from_summary`).
"""

import json

#: The longest part's name a description holds whole.
MAX_NAME_CHARS = 60
#: The longest description the relay takes (contracts/relay-caller.md, `SlicedFile`).
MAX_DESCRIPTION_CHARS = 200
#: What a send hands the relay for a sliced file whose record holds neither a description
#: nor a count of instances (*proposed*): never met in honest use.
NO_COUNT = "A plate"


def _name(name):
    return name if len(name) <= MAX_NAME_CHARS else name[:MAX_NAME_CHARS - 1] + "…"


def _instances(count):
    return f"{count} instance" if count == 1 else f"{count} instances"


def describe(plate_configuration):
    """The description of a plate configuration (a dict), or None when it is of another
    form: no instance, an instance naming no part, a part an instance names with no name."""
    if not isinstance(plate_configuration, dict):
        return None
    parts, instances = plate_configuration.get("parts"), plate_configuration.get("instances")
    if not isinstance(parts, dict) or not isinstance(instances, list) or not instances:
        return None
    refs = []
    for instance in instances:
        ref = instance.get("ref") if isinstance(instance, dict) else None
        if not isinstance(ref, str) or ref not in parts:
            return None
        refs.append(ref)
    # Only the parts an instance names are read (contracts/plate-configuration.md), in the
    # order the plate configuration lists them, which breaks a tie.
    named, names, counts = set(refs), {}, {}
    for ref, part in parts.items():
        if ref not in named:
            continue
        name = part.get("name") if isinstance(part, dict) else None
        if not isinstance(name, str) or not name:
            return None
        names[ref] = name
        counts.setdefault(name, 0)
    for ref in refs:
        counts[names[ref]] += 1
    ordered = sorted((name for name in counts if counts[name]), key=lambda n: -counts[n])
    count = _instances(len(instances))
    # One part: the count is its own. Several: the count is the plate's, before a colon, so
    # that it never reads as a count of the first part named.
    if len(ordered) == 1:
        text = f"{count} of {_name(ordered[0])}"
    elif len(ordered) == 2:
        text = f"{count}: {_name(ordered[0])} and {_name(ordered[1])}"
    else:
        text = f"{count}: {_name(ordered[0])} and {len(ordered) - 1} other parts"
    return text[:MAX_DESCRIPTION_CHARS]


def describe_bytes(body):
    """The description of a plate configuration as the page sent it, or None when the bytes
    are not one."""
    try:
        return describe(json.loads(body))
    except (ValueError, RecursionError):
        return None


def from_summary(summary):
    """The description of a sliced file whose record holds none (a slice submitted before
    phase 5): `<n> instances`, from its summary."""
    count = summary.get("instances") if isinstance(summary, dict) else None
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        return NO_COUNT
    return _instances(count)
