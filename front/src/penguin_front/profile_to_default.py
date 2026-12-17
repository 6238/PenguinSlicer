"""A profile made on the page, shipped with PenguinSlicer: the copy command (docs/specs/
2026-12-15-group-profiles-design-details.md, "A profile made on the page, shipped with
PenguinSlicer").

    python -m penguin_front profile-to-default --group <id> --filament <name> \\
        --profile <name> [--state-dir <folder>] [--slice-url <address>]

Run by an agent, outside every suite. It reads the Onshape group's merged configuration from
the state bucket (a folder by `--state-dir`, else R2 by `PENGUIN_R2_ENDPOINT`,
`PENGUIN_STATE_BUCKET`, `PENGUIN_R2_ACCESS_KEY_ID` and `PENGUIN_R2_SECRET_ACCESS_KEY`), asks
the slice service (`--slice-url`, else `PENGUIN_SLICE_URL`, else the address on this machine)
whether the catalog still offers the profile's catalog filament, and writes the built-in
default's file (`default_configuration_2.json`) and its contract example
(`contracts/examples/to-be-built/configuration-default-2.json`), which must stay equal, with
the profile's entry unchanged but for a new id of the default's form: under the default's
filament of the same name and catalog filament, else as a new filament. It appends to
`changes` a line `profile` `added` dated in Pacific time, so `default_version` moves, naming
no Onshape group and no person, and prints the change for the pull request. Whoever runs it
reads the profile's name and purpose first: a user typed them, and they reach every Onshape
group. A refusal is one sentence, exit status 2, and nothing written.
"""

import argparse
import base64
import copy
import hashlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .buckets import FolderBucket
from .configuration_formats import default_problem, is_default_id
from .configuration_merge import default_version_of, merged

PACIFIC = ZoneInfo("America/Los_Angeles")
PACKAGE = Path(__file__).resolve().parent
DEFAULT_FILE = PACKAGE / "default_configuration_2.json"
EXAMPLE_FILE = PACKAGE.parents[2] / "contracts" / "examples" / "to-be-built" / \
    "configuration-default-2.json"
R2_SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_STATE_BUCKET", "PENGUIN_R2_ACCESS_KEY_ID",
               "PENGUIN_R2_SECRET_ACCESS_KEY")
#: The fields of a merged entry that are the merge's marks, never the entry's own.
MARKS = ("no_longer_offered", "display_suffix")


class Refused(Exception):
    """The command's refusal: one sentence for whoever runs it."""


def _every_id(default):
    found = set()
    for filament in default["filaments"] + [d for d in default["dropped"] if "id" in d]:
        found.add(filament["id"])
        found.update(p["id"] for p in filament["profiles"])
    found.update(d["profile"]["id"] for d in default["dropped"] if "profile" in d)
    return found


def new_default_id(seed, taken):
    """An id of the built-in default's form, never one `taken`: `d` and nine characters of a
    base-32 SHA-256 of `seed`, its last one replaced by a digit while taken."""
    digest = base64.b32encode(hashlib.sha256(seed.encode()).digest()).decode().lower()
    base = "d" + digest[:9]
    for candidate in [base] + [base[:-1] + digit for digit in "0123456789"]:
        if candidate not in taken and is_default_id(candidate):
            return candidate
    raise Refused(f"No new id could be made for {seed}.")  # pragma: no cover


def copy_profile(configuration, default, *, filament, profile, catalog, today):
    """(the built-in default with the profile `profile` of the filament `filament` of the
    Onshape group's merged `configuration` copied into it, the sentence saying so). `catalog`
    is the slice service's answer to `POST /catalog/entries` for the filament's catalog
    filament; `today` the date in Pacific time. `Refused` with the sentence of a refusal."""
    source = next((f for f in configuration["filaments"] if f["name"] == filament), None)
    entry = None if source is None else next(
        (p for p in source["profiles"] if p["name"] == profile), None)
    if entry is None:
        raise Refused(f"The Onshape group has no profile named {profile} under {filament}.")
    alias = source["catalog_filament"]
    result = copy.deepcopy(default)
    target = next((f for f in result["filaments"] if f["name"] == filament), None)
    if target is not None and target["catalog_filament"] != alias:
        raise Refused(f"The built-in default already has a filament named {filament} on "
                      f"another catalog filament ({target['catalog_filament']}).")
    if target is not None and any(p["name"] == profile for p in target["profiles"]):
        raise Refused(f"The built-in default already has a profile named {profile} under "
                      f"{filament}.")
    found = [f for f in catalog.get("filaments", []) if f.get("alias") == alias]
    if alias in catalog.get("lost", {}).get("filaments", []) or not found:
        raise Refused(f"The catalog no longer holds the filament {alias} that {profile} "
                      "prints with.")
    if not found[0].get("offered", True):
        raise Refused(f"The catalog does not offer the filament {alias} that {profile} "
                      "prints with.")
    taken = _every_id(result)
    copied = {key: copy.deepcopy(value) for key, value in entry.items() if key not in MARKS}
    copied["id"] = new_default_id(f"profile\n{filament}\n{profile}", taken)
    taken.add(copied["id"])
    if target is None:
        target = {"id": new_default_id(f"filament\n{filament}", taken), "name": filament,
                  "catalog_filament": alias, "profiles": []}
        result["filaments"].append(target)
    target["profiles"].append(copied)
    result["changes"].append({"at": today, "lines": [
        {"what": "profile", "how": "added", "id": copied["id"], "name": profile,
         "filament": filament}]})
    result["default_version"] = default_version_of(result["changes"])
    broken = default_problem(result)
    if broken is not None:
        raise Refused(f"The written file would break a rule of the built-in default: "
                      f"{broken.why}.")
    return result, (f"Added the profile {profile} under {filament} ({alias}) to the built-in "
                    f"default, id {copied['id']}; its version is now "
                    f"{result['default_version']}.")


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="python -m penguin_front profile-to-default",
                                     description=__doc__.splitlines()[0])
    parser.add_argument("--group", required=True)
    parser.add_argument("--filament", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--state-dir")
    parser.add_argument("--slice-url")
    parser.add_argument("--default", default=str(DEFAULT_FILE), help=argparse.SUPPRESS)
    parser.add_argument("--example", default=str(EXAMPLE_FILE), help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv, *, environ, stdout, stderr, clock):
    from . import configuration
    from .errors import FrontError
    from .settings import DEFAULT_SLICE_URL
    from .slice_client import NotOffered, SliceClient, SliceUnreachable, catalog_entries

    args = parse_args(argv)

    def say(text):
        print(text, file=stdout, flush=True)

    if args.state_dir:
        bucket = FolderBucket(args.state_dir, clock)
    else:
        missing = [name for name in R2_SETTINGS if not environ.get(name)]
        if missing:
            say(f"stopped: {missing[0]} is not set (or give --state-dir)")
            return 2
        from .r2 import R2Bucket

        bucket = R2Bucket(*(environ[name] for name in R2_SETTINGS), clock)
    client = SliceClient(args.slice_url or environ.get("PENGUIN_SLICE_URL")
                         or DEFAULT_SLICE_URL)
    default_path = Path(args.default)
    default = json.loads(default_path.read_bytes())
    try:
        stored = configuration.current_in(bucket, client, args.group)
        source = merged(default, stored.differences)
        alias = next((f["catalog_filament"] for f in source["filaments"]
                      if f["name"] == args.filament), None)
        answer = catalog_entries(client, {"printers": [], "filaments": [alias]}) \
            if alias is not None else {"filaments": [], "lost": {"filaments": []}}
        today = datetime.fromtimestamp(clock.now(), PACIFIC).strftime("%Y-%m-%d")
        result, said = copy_profile(source, default, filament=args.filament,
                                    profile=args.profile, catalog=answer, today=today)
    except Refused as refused:
        say(str(refused))
        return 2
    except (FrontError, SliceUnreachable, NotOffered) as exc:
        say(f"stopped: {exc}")
        return 1
    finally:
        client.close()
    data = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    for path in (default_path, Path(args.example)):
        path.write_bytes(data)
    say(said)
    say("The slice service's copy of the built-in default's values follows this file: run its "
        "fast suite before the pull request.")
    return 0
