#!/usr/bin/env python3
"""Slice real parts with a configuration's profiles and with the stock process profiles they
start from, with the real Orca, and print what each does to the part: print time, filament,
layers, the walls and infill Orca sliced with, and how much of the filament went into supports.

A measurement for people, outside every suite. Run it under the real-Orca lock:

    flock /var/tmp/penguin-locks/real-orca.lock \
        uv run --project slice python slice/scripts/compare_profiles.py \
        --filament PETG --part pulley-v3 --part elevator-block-carriage --out results.jsonl

Each part is one instance alone in the middle of the plate, in the orientation the Popcorn
Penguins print it in (as tests/frc_parts.py has it). For each part it slices every profile of the
filament (or those named with --profile), and once more each process profile they start from
with only supports turned on (`enable_support` "1", the process's own tree supports): the
stock profile. Every slice goes through the slice service's HTTP interface, as a plate
configuration from the wizard would, so a profile the slice service refuses is refused here.
"""
import argparse
import hashlib
import json
import re
import tempfile
import uuid
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACTS = HERE.parent.parent / "contracts"
PARTS_DIR = CONTRACTS / "examples" / "parts" / "real"
# The real parts, each with the orientation the Popcorn Penguins print it in (its largest flat
# face on the plate), as tests/frc_parts.py gives them.
PARTS = {
    "clamp-plate-inner": "-x", "elevator-block-bottom-inner": "-z", "elevator-block-carriage": "+y",
    "elevator-block-top": "+y", "elevator-top-inner": "+y", "inner-spacer": "+x", "outer-clamp": "-x",
    "pulley-v3": "+x",
}
PLATE_CENTRE = (170.0, 160.0)       # the H2S plate, 340 x 320 mm
DEFAULT_CONFIGURATION = CONTRACTS / "examples" / "configuration-default.json"
USER_KEY = "compare-profiles"
STOCK = "stock"
# The settings read back from the sliced file, as Orca sliced with them.
SHOWN = ("layer_height", "wall_loops", "sparse_infill_density", "sparse_infill_pattern", "top_shell_layers",
         "bottom_shell_layers", "wall_sequence", "outer_wall_speed", "enable_support", "support_type",
         "support_style", "support_threshold_angle", "support_top_z_distance", "support_interface_top_layers",
         "support_interface_spacing")
FEATURE = re.compile(r"^; FEATURE: (.+)$")
E_MOVE = re.compile(r"^G[0-3] .*E(-?[\d.]+)")


def extrusion_by_feature(gcode):
    """{feature: mm of filament pushed} from the G-code's FEATURE comments; Bambu's G-code
    extrudes in relative mode (M83), so each E is a length of its own."""
    totals, feature = {}, None
    for line in gcode.splitlines():
        m = FEATURE.match(line)
        if m:
            feature = m.group(1)
            continue
        m = E_MOVE.match(line)
        if m and feature:
            e = float(m.group(1))
            if e > 0:
                totals[feature] = totals.get(feature, 0.0) + e
    return totals


def slice_one(client, part_ref, profile, keep=None):
    from penguin_slice.jobs import FINAL
    data = (PARTS_DIR / f"{part_ref}.stl").read_bytes()
    headers = {"X-Penguin-User-Key": USER_KEY}
    answer = client.post("/parts?units=mm", data=data, headers=headers, content_type="application/octet-stream",
                         environ_overrides={"CONTENT_LENGTH": str(len(data))})
    assert answer.status_code in (200, 201), answer.get_json()
    # A submission id of its own for each slice: the slice service answers a submission it has
    # seen with the slice job it already made.
    configuration = {
        "plate_id": "compare-profiles", "submission_id": uuid.uuid4().hex,
        "parts": {part_ref: {"name": part_ref, "sha256": hashlib.sha256(data).hexdigest(), "units": "mm"}},
        "instances": [{"ref": part_ref, "orientation": PARTS[part_ref], "angle": 0,
                       "x": PLATE_CENTRE[0], "y": PLATE_CENTRE[1]}],
        "printer": profile["printer"], "filament": profile["filament"], "process": profile["process"],
        "overrides": profile.get("overrides", {})}
    answer = client.post("/slices", data=json.dumps(configuration), headers=headers, content_type="application/json")
    if answer.status_code != 202:
        return {"verdict": "refused", "report": answer.get_json()}
    job = answer.get_json()["job"]
    for chunk in client.get(f"/slices/{job}/events", headers=headers, buffered=False).response:
        report = json.loads((chunk.decode() if isinstance(chunk, bytes) else chunk).split("data: ", 1)[1])
        if report["state"] in FINAL:
            break
    if report["state"] != "done":
        return {"verdict": report["state"], "report": report}
    fetched = client.get(f"/slices/{job}/file", headers=headers)
    archive = fetched.data
    fetched.close()
    summary = client.get(f"/slices/{job}/summary", headers=headers).get_json()
    if keep:
        keep.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9.-]+", "-", f"{part_ref} {profile['name']}")
        (keep / f"{safe}.gcode.3mf").write_bytes(archive)
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "sliced.3mf"
        path.write_bytes(archive)
        with zipfile.ZipFile(path) as zf:
            used = json.loads(zf.read("Metadata/project_settings.config"))
            gcode = zf.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
    by_feature = extrusion_by_feature(gcode)
    total = sum(by_feature.values()) or 1.0
    support = sum(v for k, v in by_feature.items() if k.startswith("Support"))
    return {"verdict": "done", "print_time_s": summary["print_time_s"], "filament_g": summary["filament_g"],
            "layers": summary["layer_count"], "support_share": round(support / total, 3),
            "warnings": summary.get("warnings", []),
            "used": {k: (used[k][0] if isinstance(used.get(k), list) else used.get(k)) for k in SHOWN}}


def profiles_to_slice(configuration, filament, names):
    entry = next(f for f in configuration["filaments"] if f["name"] == filament)
    chosen = [p for p in entry["profiles"] if not names or p["name"] in names]
    stock, seen = [], set()
    for p in chosen:
        if p["process"] not in seen:
            seen.add(p["process"])
            stock.append({"name": f"{STOCK}: {p['process']}", "printer": p["printer"], "filament": p["filament"],
                          "process": p["process"], "overrides": {"enable_support": "1"}})
    return chosen + stock


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--configuration", type=Path, default=DEFAULT_CONFIGURATION)
    parser.add_argument("--filament", required=True)
    parser.add_argument("--part", action="append", required=True, choices=sorted(PARTS))
    parser.add_argument("--profile", action="append", default=[], help="a profile's name; every one when left out")
    parser.add_argument("--out", type=Path, help="append one JSON object per slice to this file")
    parser.add_argument("--keep", type=Path, help="keep each sliced file in this folder")
    args = parser.parse_args(argv)
    from penguin_slice.web import create_app
    configuration = json.loads(args.configuration.read_text())
    with tempfile.TemporaryDirectory() as work:
        app = create_app(Path(work), start_sweeper=False)
        client = app.test_client()
        try:
            for part in args.part:
                for profile in profiles_to_slice(configuration, args.filament, args.profile):
                    row = {"part": part, "profile": profile["name"], "process": profile["process"],
                           "overrides": profile.get("overrides", {}), **slice_one(client, part, profile, args.keep)}
                    if row["verdict"] == "done":
                        u = row["used"]
                        print(f"{part:28} {profile['name'][:48]:48} {row['print_time_s'] / 60:7.1f} min "
                              f"{row['filament_g']:7.2f} g  walls {u['wall_loops']} infill {u['sparse_infill_density']} "
                              f"{u['sparse_infill_pattern']}  supports {row['support_share']:.0%}", flush=True)
                    else:
                        print(f"{part:28} {profile['name'][:48]:48} {row['verdict'].upper()}: "
                              f"{json.dumps(row['report'])[:300]}", flush=True)
                    if args.out:
                        with args.out.open("a") as fh:
                            fh.write(json.dumps(row) + "\n")
        finally:
            app.extensions["penguin_slice_pool"].shutdown()


if __name__ == "__main__":
    main()
