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
OTHER_FILAMENT = "Generic PETG"         # for a printer it does not fit (the Prusa MK3S+)
NO_FORM = ("Generic PLA", "Bambu Lab P1S 0.4 nozzle")
# The filament settings held for each variant that the check of standard values compares.
STANDARD_VALUES = ("nozzle_temperature", "nozzle_temperature_initial_layer", "filament_flow_ratio",
                   "filament_max_volumetric_speed")
WORDS = {"standard": "standard", "high_flow": "High Flow"}


def _client(work):
    from penguin_slice.web import create_app
    app = create_app(work, start_sweeper=False, log=lambda entry: None)
    return app, app.test_client()


def slice_once(work, printer, flow, filament, process, area):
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
                         "overrides": {}}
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
    names = [name for each in (alias, OTHER_FILAMENT) for name in sorted(catalog.alias(each)["profiles"])]
    return next(name for name in names if catalog.fits(name, printer, flow))


def _sentence(report):
    """The failure's code and Orca's sentence (else the sentence a user reads), never its
    detail, which may hold a path."""
    error = report.get("error", report) if isinstance(report, dict) else {}
    return f"{error.get('code', 'no code')}: {error.get('orca_sentence') or error.get('message', 'no sentence')}"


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
        if summary is None:
            verdict, sentence = "fails", _sentence(report)
        elif (summary["nozzle_diameter_mm"], summary["nozzle_flow"]) != (entry["nozzle_diameter_mm"], flow):
            verdict = "fails"
            sentence = (f"the summary names a {summary['nozzle_diameter_mm']} mm "
                        f"{WORDS.get(summary['nozzle_flow'], summary['nozzle_flow'])} nozzle")
        else:
            verdict, sentence = "slices", (f"the summary names a {summary['nozzle_diameter_mm']:g} mm "
                                           f"{WORDS[summary['nozzle_flow']]} nozzle and {summary['printer_model']}")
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


def record(rows, no_form, orca_version, day):
    lines = [f"# The one-off slice per printer type and nozzle, {day}", "",
             "A calibration run of the catalog against the real Orca "
             f"{orca_version} (`make -C slice catalog-calibration`, the wider profile catalog's details, "
             "\"The one-off slice per printer type and nozzle\"). Each printer type and nozzle sliced the sample part "
             f"with its default Orca print settings and the filament profile of {FILAMENT} that fits it, or of "
             f"{OTHER_FILAMENT} where none does.", "",
             "| Printer type and nozzle | Flow | Verdict | Sentence |", "|---|---|---|---|"]
    lines += [f"| {printer} | {WORDS[flow]} | {verdict} | {sentence} |" for printer, flow, verdict, sentence in rows]
    failing = [row for row in rows if row[2] != "slices"]
    lines += ["", "## A filament with no form for a High Flow nozzle", "",
              f"{no_form[0]} on {no_form[1]}, High Flow nozzle: {no_form[2]}.", "",
              "## For the offered list", ""]
    lines += [f"- {printer}, {WORDS[flow]}: not offered, \"the one-off slice: {sentence}\"."
              for printer, flow, _verdict, sentence in failing] or ["Every printer type and nozzle slices: "
                                                                      "nothing goes into `not_offered`."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    day = datetime.date.today()
    parser.add_argument("--out", type=Path, default=RECORDS / f"{day.isoformat()}-one-off-slice.md")
    args = parser.parse_args(argv)
    from penguin_slice.catalog import load_catalog
    with tempfile.TemporaryDirectory(prefix="catalog-calibration-") as work_root:
        rows, no_form = calibrate(work_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(record(rows, no_form, load_catalog().orca_version, day.strftime("%a %Y-%m-%d")),
                        encoding="utf-8")
    print(f"catalog-calibration: wrote {args.out.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
