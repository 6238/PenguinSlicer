"""The walk of phase 2's "Done when", over HTTP as the wizard makes it: read the table of
settings in format 2, the configuration with `shape=new` and the catalog's entries for it,
upload real parts, submit a plate, follow its progress stream to the end, read the sliced
file's details and download it. It crosses the whole of the front server's HTTP interface to
the slice service once, with the run's shared servers (`shared_page`), and stops neither.

What no fake shows: the real front server and slice service agree on the new routes (the
format 2 table, the entries passed through, the built-in default merged), and a profile's
filament changes, sent as the page sends them, reach the slice service's own filament profile
(G-Flex PETG, whose changes give the sliced file its own filament id)."""

import io
import re
import zipfile

from joined.plates import CLAMP_PLATE, PULLEY, TARGET, Placed, entries_request, plate, resolved_profile

STAGES = ["queued", "building_plate", "slicing", "loading", "preparing", "slicing_mesh",
          "generating_walls", "generating_infill", "generating_supports", "optimizing_toolpath",
          "generating_gcode", "exporting", "reading_result"]


def test_from_upload_to_download(shared_page, shared_slice_service, shared_front):
    page, slice_service, front_server = shared_page, shared_slice_service, shared_front
    table = page.settings_table("2")
    assert table["format"] == 2 and len(table["settings"]) > 300 and table["filament_settings"]
    assert {"name": TARGET["printer"], "nozzle_flow": TARGET["nozzle_flow"]}.items() <= next(
        p for p in table["catalog"]["printers"]
        if (p["name"], p["nozzle_flow"]) == (TARGET["printer"], TARGET["nozzle_flow"])).items()
    answer = page.configuration_new()
    configuration = answer["configuration"]
    assert configuration["format"] == 2 and answer["revision"] is None      # the built-in default
    entries = page.catalog_entries(entries_request(configuration))
    assert entries["lost"] == {"printers": [], "filaments": [], "processes": []}
    assert set(entries["layers"][TARGET["printer"]]) >= {"thin", "medium", "thick"}
    profile = resolved_profile(configuration, entries, "G-Flex PETG", "Standard")
    assert profile["filament"] == "Generic PETG @BBL H2S" and profile["filament_overrides"]["filament_id"] == "PMPE20"
    assert set(entries["process_values"]) >= {profile["process"]}
    clamp = page.upload(CLAMP_PLATE)
    assert clamp["units"] == "mm" and clamp["measurements"]["triangles"] == 8756
    assert clamp["measurements"]["size_mm"] == [4.762, 50.8, 50.8]
    pulley = page.upload(PULLEY)
    # The same bytes again answer the same record.
    assert page.upload(CLAMP_PLATE) == clamp

    configuration = plate([Placed("clamp", "Clamp Plate Inner", clamp, [("+x", 0, 100.0, 100.0)]),
                           Placed("pulley", "Pulley v3", pulley,
                                  [("+z", 0, 220.0, 100.0), ("+z", 90, 220.0, 200.0)])], profile)
    accepted = page.submit(configuration)
    assert accepted["plate_id"] == configuration["plate_id"]
    assert accepted["submission_id"] == configuration["submission_id"]
    assert accepted["progress"]["job"] == accepted["id"]
    # The latest report when the answer was made: the first, waiting with nothing ahead, or,
    # since nothing else waits, already a later one (seam-front-slice.md, mismatch 1).
    first = accepted["progress"]
    assert first["state"] in ("queued", "running")
    assert first["state"] == "running" or first["ahead"] == 0

    stream = page.stream(accepted["id"]).wait_closed()
    assert stream.events[0] == ("version", {"version": front_server.version})
    reports = stream.reports
    sequences = [r["sequence"] for r in reports]
    assert sequences == sorted(set(sequences)), "each report once, in order"
    stages = [r["stage"] for r in reports if r.get("stage") in STAGES]
    assert [STAGES.index(s) for s in stages] == sorted(STAGES.index(s) for s in stages), \
        "a slice job never goes back to an earlier stage"
    elapsed = [r["elapsed_s"] for r in reports]
    assert all(isinstance(e, (int, float)) and e >= 0 for e in elapsed)
    assert elapsed == sorted(elapsed)
    done = stream.final
    assert done["state"] == "done" and done["job"] == accepted["id"]
    details = done["sliced_file"]
    assert details["slice"] == accepted["id"]
    assert re.fullmatch(r"Clamp_Plate_Inner_plus1-\d{8}-\d{4}\.gcode\.3mf", details["file"])
    summary = details["summary"]
    assert summary["file"] == details["file"]
    assert summary["instances"] == 3
    # The filament changes reached the slice: the filament id is G-Flex PETG's, not Generic
    # PETG's, and the front server named the configuration's filament and profile.
    assert (summary["filament_id"], summary["filament_profile"]) == ("PMPE20", "Generic PETG")
    [submitted] = [line for line in front_server.running.events("slice_submitted")
                   if line.get("slice") == accepted["id"]]
    assert (submitted["filament_name"], submitted["profile_name"]) == ("G-Flex PETG", "Standard")
    assert (submitted["config_filament_id"], submitted["config_profile_id"]) == ("dgflex", "dgflexstd")
    assert 0 < details["expires_in_s"] <= 7200

    # Asking again, and the sliced file's details, answer the same.
    assert page.ask(accepted["id"])["sliced_file"]["summary"] == summary
    asked = page.summary(accepted["id"])
    assert {k: v for k, v in asked.items() if k != "expires_in_s"} == \
        {k: v for k, v in details.items() if k != "expires_in_s"}

    body, headers = page.download(accepted["id"])
    assert headers["content-type"] == "application/octet-stream"
    assert headers["content-disposition"] == f'attachment; filename="{details["file"]}"'
    assert int(headers["content-length"]) == len(body) == details["size_bytes"]
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
    assert {"Metadata/plate_1.gcode", "Metadata/slice_info.config", "Metadata/plate_1.json"} <= names
    # Download's plain link, the group in the query, gives the same bytes.
    assert page.download(accepted["id"], by_link=True)[0] == body

    # The front server told the slice service it had stored the file, and the slice service
    # deleted its copy.
    deleted = [line for line in slice_service.lines("slice_job")
               if line.get("job") == accepted["id"] and line.get("state") == "file_deleted"]
    assert len(deleted) == 1
