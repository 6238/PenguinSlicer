#!/usr/bin/env python3
"""The one-off slice per printer type and nozzle (the wider profile catalog's details, "The
one-off slice per printer type and nozzle"): a calibration run of the catalog against the real
Orca, never part of a suite. `make -C slice catalog-calibration` runs it under the real-Orca
lock, one slice at a time.

For each printer type and nozzle of the catalog it slices the sample part (sample_part.stl)
through the HTTP interface, with Orca's printer profile's default Orca print settings and the
filament profile of `Generic PLA High Speed` that fits it, and records the verdict: the slice
done with the summary's nozzle diameter and flow (a summary that names another nozzle is a
failure), or the failure's code and sentence. It then slices `Generic PLA` on the P1S's 0.4 mm
High Flow nozzle, a filament with no form for that nozzle, and records whether the settings Orca
sliced with (the sliced file's project settings) are the filament profile's standard values.

For the printers of other makers it then slices more, since Orca is not made for them alone:
each printer type and nozzle with every set of its row of the table of layers, in each of
OTHER_MAKERS_FILAMENTS, and on each model's 0.4 mm nozzles every profile of the built-in default
configuration, worked out as the page does.

It writes the record, a Markdown file under docs/orchestration/catalog/records/, holding for
each pair the printer type and nozzle, the verdict and the sentence only: no path, host name or
user name. A pair that fails belongs in the offered list's `not_offered` with the record's
words; the record says which, and the builder adds them.

    make -C slice catalog-calibration [OUT=<record>]
"""
import argparse
import datetime
import json
import sys
import tempfile
import zipfile
from pathlib import Path

SLICE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SLICE_ROOT.parent
RECORDS = REPO_ROOT / "docs" / "orchestration" / "catalog" / "records"
USER_KEY = "catalog-calibration"
FILAMENT = "Generic PLA High Speed"
OTHER_MAKERS_FILAMENTS = ("Generic PETG", "Generic PLA", "Generic TPU")
BUILT_IN = REPO_ROOT / "contracts" / "examples" / "configuration-default-2.json"
NO_FORM = ("Generic PLA", "Bambu Lab P1S 0.4 nozzle")
# The filament settings held for each variant that the check of standard values compares.
STANDARD_VALUES = ("nozzle_temperature", "nozzle_temperature_initial_layer", "filament_flow_ratio",
                   "filament_max_volumetric_speed")
WORDS = {"standard": "standard", "high_flow": "High Flow"}


def _client(work):
    from penguin_slice.web import create_app
    app = create_app(work, start_sweeper=False, log=lambda entry: None)
    return app, app.test_client()


def slice_once(work, printer, flow, filament, process, area, overrides=None, filament_overrides=None):
    """(final report, summary, project settings) of one slice of the sample part, placed at
    the middle of the usable area, through the HTTP interface."""
    import hashlib

    from penguin_slice.jobs import FINAL
    from penguin_slice.slicer import SAMPLE_STL
    data = SAMPLE_STL.read_bytes()
    xs, ys = [c[0] for c in area], [c[1] for c in area]
    app, client = _client(work)
    headers = {"X-Penguin-User-Key": USER_KEY}
    try:
        stored = client.post("/parts?units=mm", data=data, headers=headers, content_type="application/octet-stream",
                             environ_overrides={"CONTENT_LENGTH": str(len(data))})
        assert stored.status_code == 201, stored.get_json()
        configuration = {"plate_id": "calibration", "submission_id": "calibration",
                         "parts": {"p": {"name": "Sample", "sha256": hashlib.sha256(data).hexdigest(), "units": "mm"}},
                         "instances": [{"ref": "p", "orientation": "+z", "angle": 0,
                                        "x": (min(xs) + max(xs)) / 2, "y": (min(ys) + max(ys)) / 2}],
                         "printer": printer, "nozzle_flow": flow, "filament": filament, "process": process,
                         "overrides": overrides or {}, "filament_overrides": filament_overrides or {}}
        answer = client.post("/slices", json=configuration, headers=headers)
        if answer.status_code != 202:
            return answer.get_json(), None, None
        job = answer.get_json()["job"]
        report = None
        for chunk in client.get(f"/slices/{job}/events", headers=headers, buffered=False).response:
            text = chunk.decode() if isinstance(chunk, bytes) else chunk
            if "data: " not in text:
                continue            # the stream's keep-alive comment
            report = json.loads(text.split("data: ", 1)[1])
            if report["state"] in FINAL:
                break
        if report["state"] != "done":
            return report.get("error") or report, None, None
        summary = client.get(f"/slices/{job}/summary", headers=headers).get_json()
        fetched = client.get(f"/slices/{job}/file", headers=headers)
        archive = Path(work) / "sliced.gcode.3mf"
        archive.write_bytes(fetched.data)
        fetched.close()
        with zipfile.ZipFile(archive) as zf:
            settings = json.loads(zf.read("Metadata/project_settings.config"))
        return report, summary, settings
    finally:
        app.extensions["penguin_slice_pool"].shutdown()


def _fitting(catalog, alias, printer, flow):
    return next(name for name in sorted(catalog.alias(alias)["profiles"]) if catalog.fits(name, printer, flow))


def _sentence(report):
    """The failure's code and Orca's sentence (else the sentence a user reads), never its
    detail, which may hold a path."""
    error = report.get("error", report) if isinstance(report, dict) else {}
    return f"{error.get('code', 'no code')}: {error.get('orca_sentence') or error.get('message', 'no sentence')}"


def _verdict(entry, flow, report, summary):
    """("slices" or "fails", the sentence) of one slice for the catalog's printer `entry`."""
    if summary is None:
        return "fails", _sentence(report)
    found = summary["nozzle_diameter_mm"], summary["nozzle_flow"], summary["printer_model"]
    words = f"the summary names a {found[0]} mm {WORDS.get(found[1], found[1])} nozzle"
    if found[:2] != (entry["nozzle_diameter_mm"], flow):
        return "fails", words
    return "slices", f"{words} and {found[2]}"


def _resolved(filament_overrides, flow):
    """A profile's filament changes as the page sends them for one flow."""
    return {name: value[flow] if isinstance(value, dict) else value for name, value in filament_overrides.items()
            if not isinstance(value, dict) or flow in value}


def calibrate_other_makers(work_root, out=sys.stdout):
    """[(printer, flow, what was sliced, verdict, sentence)] of the printers of other makers."""
    from penguin_slice.catalog import LAYERS, load_catalog
    catalog = load_catalog()
    built_in = json.loads(BUILT_IN.read_text(encoding="utf-8"))["filaments"]
    rows = []
    for printer, flow in sorted(catalog.pairs):
        entry, row = catalog.printer(printer), catalog.layers["rows"][printer]
        if "printer_file" not in entry:
            continue
        cases = [(f"{alias}, {word}", alias, row[word], {}, {}) for alias in OTHER_MAKERS_FILAMENTS
                 for word in LAYERS if not row.get(f"{word}_as_medium")]
        if entry["nozzle_diameter_mm"] == 0.4:
            cases += [(f"built-in {filament['name']}, {profile['name']}", filament["catalog_filament"],
                       row[profile["layers"]], profile["overrides"], _resolved(profile["filament_overrides"], flow))
                      for filament in built_in for profile in filament["profiles"]]
        for what, alias, process, overrides, filament_overrides in cases:
            with tempfile.TemporaryDirectory(dir=work_root) as work:
                report, summary, _settings = slice_once(
                    Path(work), printer, flow, _fitting(catalog, alias, printer, flow), process, entry["usable_area"],
                    overrides, filament_overrides)
            rows.append((printer, flow, what, *_verdict(entry, flow, report, summary)))
            print(f"{printer}, {WORDS[flow]}, {what}: {rows[-1][3]}: {rows[-1][4]}", file=out, flush=True)
    return rows


def calibrate(work_root, out=sys.stdout):
    from penguin_slice.catalog import load_catalog
    catalog = load_catalog()
    rows = []
    for printer, flow in sorted(catalog.pairs):
        entry = catalog.printer(printer)
        filament = _fitting(catalog, FILAMENT, printer, flow)
        with tempfile.TemporaryDirectory(dir=work_root) as work:
            report, summary, _settings = slice_once(Path(work), printer, flow, filament, entry["default_process"],
                                                    entry["usable_area"])
        verdict, sentence = _verdict(entry, flow, report, summary)
        rows.append((printer, flow, verdict, sentence))
        print(f"{printer}, {WORDS[flow]}: {verdict}: {sentence}", file=out, flush=True)

    alias, printer = NO_FORM
    filament = _fitting(catalog, alias, printer, "high_flow")
    profile = catalog.filament_profile(filament)
    with tempfile.TemporaryDirectory(dir=work_root) as work:
        report, summary, settings = slice_once(Path(work), printer, "high_flow", filament,
                                               catalog.printer(printer)["default_process"],
                                               catalog.printer(printer)["usable_area"])
    if settings is None:
        standard = f"fails: {_sentence(report)}"
    else:
        differ = {name: (profile[name][0], settings.get(name)) for name in STANDARD_VALUES
                  if (settings.get(name) or [None])[0] != profile[name][0]}
        standard = ("standard values used: " + ", ".join(f"{n} {profile[n][0]}" for n in STANDARD_VALUES)
                    if not differ else f"other values used: {differ}")
    print(f"{filament} on {printer}, High Flow: {standard}", file=out, flush=True)
    return rows, (filament, printer, standard)


def _other_makers_lines(rows):
    """The record's section of the printers of other makers: for each printer type and nozzle
    how many slices were done, and each failure."""
    lines = ["", "## The printers of other makers", "",
             f"Each printer type and nozzle with every set of its row of the table of layers, in "
             f"{', '.join(OTHER_MAKERS_FILAMENTS[:-1])} and {OTHER_MAKERS_FILAMENTS[-1]}, and each 0.4 mm nozzle "
             "also with every profile of the built-in default configuration.", "",
             "| Printer type and nozzle | Flow | Slices done |", "|---|---|---|"]
    for pair in dict.fromkeys(row[:2] for row in rows):
        verdicts = [row[3] for row in rows if row[:2] == pair]
        lines.append(f"| {pair[0]} | {WORDS[pair[1]]} | {verdicts.count('slices')} of {len(verdicts)} |")
    failing = [row for row in rows if row[3] != "slices"]
    return lines + ["", f"{len(rows) - len(failing)} of {len(rows)} slices were done."] + [
        f"- {printer}, {WORDS[flow]}, {what}: {sentence}" for printer, flow, what, _verdict, sentence in failing]


def record(rows, no_form, orca_version, day, other_rows=()):
    lines = [f"# The one-off slice per printer type and nozzle, {day}", "",
             "A calibration run of the catalog against the real Orca "
             f"{orca_version} (`make -C slice catalog-calibration`, the wider profile catalog's details, "
             "\"The one-off slice per printer type and nozzle\"). Each printer type and nozzle sliced the sample part "
             f"with its default Orca print settings and the filament profile of {FILAMENT} that fits it.", "",
             "| Printer type and nozzle | Flow | Verdict | Sentence |", "|---|---|---|---|"]
    lines += [f"| {printer} | {WORDS[flow]} | {verdict} | {sentence} |" for printer, flow, verdict, sentence in rows]
    failing = [row for row in rows if row[2] != "slices"]
    lines += ["", "## A filament with no form for a High Flow nozzle", "",
              f"{no_form[0]} on {no_form[1]}, High Flow nozzle: {no_form[2]}.", "",
              "## For the offered list", ""]
    lines += [f"- {printer}, {WORDS[flow]}: not offered, \"the one-off slice: {sentence}\"."
              for printer, flow, _verdict, sentence in failing] or ["Every printer type and nozzle slices: "
                                                                      "nothing goes into `not_offered`."]
    return "\n".join(lines + (_other_makers_lines(other_rows) if other_rows else [])) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    day = datetime.date.today()
    parser.add_argument("--out", type=Path, default=RECORDS / f"{day.isoformat()}-one-off-slice.md")
    args = parser.parse_args(argv)
    from penguin_slice.catalog import load_catalog
    with tempfile.TemporaryDirectory(prefix="catalog-calibration-") as work_root:
        rows, no_form = calibrate(work_root)
        other_rows = calibrate_other_makers(work_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(record(rows, no_form, load_catalog().orca_version, day.strftime("%a %Y-%m-%d"),
                               other_rows),
                        encoding="utf-8")
    print(f"catalog-calibration: wrote {args.out.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
