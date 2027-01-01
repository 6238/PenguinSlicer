"""The made-up files of an import from Bambu Studio or Orca Slicer that the browser tests, the look list
and the documentation's pictures choose: real zip archives in the form the programs write, holding the
contract's two presets (contracts/examples/slicer-import/) and, for the refusals, presets no
configuration can take."""
import io
import json
import zipfile

from tests_browser.fake_front_server import example


def preset(name, **more):
    return {**example(f"slicer-import/{name}-preset.json"), **more}


FINE = {"from": "User", "inherits": "0.16mm Standard @BBL H2S", "name": "Fine cover", "print_settings_id": "Fine cover",
        "version": "2.4.0.5", "top_shell_layers": "7", "wall_loops": "3"}


def bundle(name, presets):
    """One archive, as a file the browser's chooser is given: `presets` by their place in it."""
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("bundle_structure.json", json.dumps({"bundle_id": "made_up", "bundle_type": "filament config bundle"}))
        for place, body in presets.items():
            archive.writestr(place, json.dumps(body))
    return {"name": name, "mimeType": "application/octet-stream", "buffer": held.getvalue()}


def good_files():
    """A filament and two process presets, in one file."""
    return [bundle("Workshop PETG.zip", {
        "filament/Workshop PETG @BBL H2S.json": preset("filament"),
        "process/Strong bracket.json": preset("process"),
        "process/Fine cover.json": FINE})]


def refused_files():
    """One preset that can be added, and a file of each kind of refusal a user meets."""
    return [
        bundle("Shop printers.orca_printer", {
            "printer/Shop H2D.json": {"name": "Shop H2D", "printer_settings_id": "Shop H2D", "inherits": "Bambu Lab H2D 0.4 nozzle"},
            "process/Two colors.json": {"name": "Two colors", "print_settings_id": "Two colors", "inherits": "0.20mm Standard @BBL H2D"},
            "process/Strong bracket.json": preset("process")}),
        {"name": "Old filaments.bbsflmt", "mimeType": "application/octet-stream", "buffer": b"PK\x03\x04 cut short"},
        {"name": "notes.json", "mimeType": "application/json", "buffer": b'{"made": "up"}'},
    ]


def answer_import(server):
    """The fake front server answers the import's requests with the slice service's real answers, kept
    as the contract's examples; asked after the page has opened."""
    by_name, by_printer = (example(f"slicer-import/entries-by-{n}.json") for n in ("name", "printer"))
    fine = by_name["named_processes"] + [p for p in by_printer["processes"] if p["name"] == FINE["inherits"]]
    values = {**by_name["process_values"], FINE["inherits"]: by_printer["process_values"][FINE["inherits"]]}
    server.script("POST", "/api/catalog/entries", (200, {**by_name, "named_processes": fine, "process_values": values}), (200, by_printer))
    server.script("GET", "/api/filament-values", (200, example("slicer-import/filament-values.json")))


def choose(page, files):
    page.set_input_files("#cfg-import-input", files)
    page.wait_for_selector("#cfg-body .cfg-import .cfg-result")
