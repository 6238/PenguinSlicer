#!/usr/bin/env python3
"""Write the shared values of every setting at its bounds, which hold the wizard's check of
what a user types and the slice service's check of a plate configuration's `overrides` in
agreement; with `--check`, fail when the checked-in file differs from what this writes.

contracts/plate-configuration.md, "Settings in phase 2", fixes the rule both checks apply: a
choice is one of the entry's values; a number is of the entry's form and within its least
and greatest values where it has them; a text is no longer than its greatest length. This
script reads the slice service's real table of settings
(slice/src/penguin_slice/settings/table.json, the table it supplies) and writes
contracts/examples/settings-at-bounds.json:

- `settings`: every entry of the real table, with only the fields the two checks read;
- `tries`: for each setting, the texts a user may type or pick at its bounds and just past
  them, each with `value`, the value written as Orca writes it that the wizard takes and the
  slice service accepts, or null when both refuse it. The slice service is sent `value`, or
  the text itself when `value` is null;
- `filament_settings` and `filament_tries`: the same for the table's filament settings (the
  Filament tab's), whose entries may also carry `min_exclusive` (the least value itself
  refused, tried) and `nil_allowed` (the value "nil" accepted and "NIL" refused, both tried).

Each verdict is computed here, from the contract's rule, never with a component's code: the
slice service's suite holds its check to every try, and the wizard's suite holds its reading
of what a user types to every try. Each text is written the shortest way in plain decimal
digits, so a value taken is the text itself. Standard library only, so any Python 3 runs it:

    python3 contracts/scripts/make_settings_bounds.py           # write the file
    python3 contracts/scripts/make_settings_bounds.py --check   # compare

Deterministic: the checked-in file equals the output byte for byte. Run it again whenever
the table of settings changes (a new Orca version).
"""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
TABLE = REPO / "slice" / "src" / "penguin_slice" / "settings" / "table.json"
OUT = REPO / "contracts" / "examples" / "settings-at-bounds.json"

KEPT_FIELDS = ("name", "kind", "label", "unit", "number_form", "min", "max", "max_length", "min_exclusive",
               "nil_allowed")
NOT_A_CHOICE = "not-one-of-its-choices"
NIL, NOT_NIL = "nil", "NIL"         # Orca's word for someone else's value; the same in capitals is no word of Orca's
# The forms of a number (contracts/settings-table.md, `number_form`), in ASCII digits.
_DECIMAL = r"-?[0-9]+(?:\.[0-9]+)?"
FORMS = {"integer": re.compile(r"-?[0-9]+"), "decimal": re.compile(_DECIMAL),
         "percent": re.compile(_DECIMAL + "%"), "decimal_or_percent": re.compile(_DECIMAL + "%?")}


def _plain(number):
    """A number in plain decimal digits, the shortest way: 0.08, 100, -0.92, never 1e-05."""
    text = format(number.normalize(), "f")
    return "0" if text == "-0" else text


def _as_text(entry, number):
    return _plain(number) + ("%" if entry["number_form"] == "percent" else "")


def _texts(entry):
    """The texts tried for one setting, in a fixed order."""
    return _own_texts(entry) + ([NIL, NOT_NIL] if entry.get("nil_allowed") else [])


def _own_texts(entry):
    if entry["kind"] == "choice":
        return [c["value"] for c in entry["choices"]] + [NOT_A_CHOICE]
    if entry["kind"] == "text":
        return ["a" * entry["max_length"], "a" * (entry["max_length"] + 1)]
    texts = []
    if "min" in entry:
        low = Decimal(repr(entry["min"]))
        texts += [_as_text(entry, low), _as_text(entry, low - 1)]
    if "max" in entry:
        high = Decimal(repr(entry["max"]))
        texts += [_as_text(entry, high), _as_text(entry, high + 1)]
    if "min" not in entry and "max" not in entry:
        texts.append(_as_text(entry, Decimal(1)))
    texts.append("1.5" if entry["number_form"] == "integer" else "1e3")
    return texts


def taken(entry, text):
    """The contract's verdict: the value Orca would be given, or None when it is refused."""
    if text == NIL and entry.get("nil_allowed"):
        return text
    if entry["kind"] == "choice":
        return text if text in [c["value"] for c in entry["choices"]] else None
    if entry["kind"] == "text":
        return text if len(text) <= entry["max_length"] else None
    if not FORMS[entry["number_form"]].fullmatch(text):
        return None
    figure = float(text[:-1] if text.endswith("%") else text)
    if "min" in entry and (figure <= entry["min"] if entry.get("min_exclusive") else figure < entry["min"]):
        return None
    if "max" in entry and figure > entry["max"]:
        return None
    return text


def _kept(entry):
    kept = {k: entry[k] for k in KEPT_FIELDS if k in entry}
    if entry["kind"] == "choice":
        kept["choices"] = [{"value": c["value"], "label": c["label"]} for c in entry["choices"]]
    return kept


def _tries(entries):
    return [{"name": e["name"], "text": t, "value": taken(e, t)} for e in entries for t in _texts(e)]


def build(table):
    settings = table["settings"]
    data = {
        "made_by": "contracts/scripts/make_settings_bounds.py",
        "from": "slice/src/penguin_slice/settings/table.json",
        "orca_version": table.get("orca_version"),
        "settings": [_kept(e) for e in settings],
        "tries": _tries(settings),
    }
    if "filament_settings" in table:
        data["filament_settings"] = [_kept(e) for e in table["filament_settings"]]
        data["filament_tries"] = _tries(table["filament_settings"])
    return data


def render(data):
    """One setting and one try to a line, so a change of the table reads as a short diff."""
    def lines(items):
        return ",\n".join("    " + json.dumps(item, ensure_ascii=False, sort_keys=True) for item in items)
    head = {k: data[k] for k in ("made_by", "from", "orca_version")}
    out = "{\n" + "".join(f"  {json.dumps(k)}: {json.dumps(v)},\n" for k, v in head.items())
    lists = [k for k in ("settings", "tries", "filament_settings", "filament_tries") if k in data]
    out += ",\n".join(f'  "{k}": [\n' + lines(data[k]) + "\n  ]" for k in lists)
    return out + "\n}\n"


def expected_text():
    return render(build(json.loads(TABLE.read_text(encoding="utf-8"))))


def main(argv):
    text = expected_text()
    if "--check" in argv:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print(f"{OUT.relative_to(REPO)} differs from what {Path(__file__).name} writes from "
                  f"{TABLE.relative_to(REPO)}: run it without --check", file=sys.stderr)
            return 1
        print(f"{OUT.relative_to(REPO)}: in step with the table of settings")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
