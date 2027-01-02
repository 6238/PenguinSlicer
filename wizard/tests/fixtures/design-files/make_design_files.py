"""The design files the tests read beside nightstand-phone-bracket.3mf, which 3D Builds wrote.

Every file made here is BELIEVED: its form is taken from the 3MF specification and from what Orca
Slicer's reader takes, and no file of another program has been looked at. Run it again after a change
(`python3 wizard/tests/fixtures/design-files/make_design_files.py`) and commit what it writes: the same
script gives the same bytes. Standard library only.
"""
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).parent
WHEN = (2027, 1, 2, 0, 0, 0)
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRODUCTION = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
ROOT = "3D/3dmodel.model"
MODEL_SETTINGS = "Metadata/model_settings.config"
LAYER_RANGES = "Metadata/layer_config_ranges.xml"
WHOLE_SETTINGS = "Metadata/project_settings.config"


def write(name, entries):
    with zipfile.ZipFile(HERE / name, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, text in entries:
            archive.writestr(zipfile.ZipInfo(path, WHEN), text, zipfile.ZIP_DEFLATED)


def wedge(x=30, y=10, z=5, at=(0, 0, 0), paint=""):
    """A prism over the right triangle of sides x and y: no turn or mirroring leaves it the same."""
    corners = [(a + at[0], b + at[1], c + at[2]) for c in (0, z) for a, b in ((0, 0), (x, 0), (0, y))]
    faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]
    return ("<mesh><vertices>" + "".join(f'<vertex x="{a}" y="{b}" z="{c}"/>' for a, b, c in corners) + "</vertices><triangles>"
            + "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"{paint}/>' for a, b, c in faces) + "</triangles></mesh>")


def model(objects, items, unit="millimeter", before="", about=""):
    return (f'<?xml version="1.0" encoding="UTF-8"?>{before}<model unit="{unit}" xmlns="{CORE}" xmlns:p="{PRODUCTION}">{about}<resources>{objects}</resources>'
            f"<build>{items}</build></model>")


def config(*objects, plates=""):
    return f'<?xml version="1.0" encoding="UTF-8"?><config>{"".join(objects)}{plates}</config>'


def metadata(**values):
    return "".join(f'<metadata key="{key}" value="{value}"/>' for key, value in values.items())


def one(name, mesh=None, before=""):
    """A file of one wedge, for the ones that differ in a single fault."""
    return model(f'<object id="1" name="{name}">{mesh or wedge()}</object>', '<item objectid="1"/>', before=before)


# ---- what other programs may write

write("transforms.3mf", [(ROOT, model(
    f'<object id="1" name="Wedge">{wedge(at=(100, 50, 7))}</object>'
    f'<object id="2" name="Pair"><components><component objectid="1"/><component objectid="1" transform="1 0 0 0 1 0 0 0 1 40 0 0"/></components></object>',
    '<item objectid="1"/>'
    '<item objectid="1" transform="0.866025404 0.5 0 -0.5 0.866025404 0 0 0 1 200 0 0"/>'
    '<item objectid="1" transform="1 0 0 0 0 1 0 -1 0 0 100 0"/>'
    '<item objectid="1" transform="2 0 0 0 2 0 0 0 2 0 150 0"/>'
    '<item objectid="1" transform="-1 0 0 0 1 0 0 0 1 300 200 0"/>'
    '<item objectid="2" transform="0 1 0 -1 0 0 0 0 1 400 0 0"/>',
))])

write("copies.3mf", [(ROOT, model(
    f'<object id="1" name="Hook">{wedge()}</object><object id="2" name="Left hook">{wedge()}</object>'
    f'<object id="3" name="Spare">{wedge(8, 8, 8)}</object><object id="4" name="Empty"><mesh><vertices/><triangles/></mesh></object>',
    '<item objectid="1"/><item objectid="1" transform="1 0 0 0 1 0 0 0 1 50 0 0"/><item objectid="1" transform="1 0 0 0 1 0 0 0 1 100 0 0"/>'
    '<item objectid="2" transform="1 0 0 0 1 0 0 0 1 0 40 0"/><item objectid="3" printable="0"/><item objectid="4"/>',
))])

write("colors.3mf", [
    (ROOT, model(
        f'<object id="1" name="Base">{wedge()}</object><object id="2" name="Lid">{wedge(20, 20, 5)}</object>'
        f'<object id="3" name="Sign">{wedge(25, 9, 4)}</object><object id="4" name="Cutter">{wedge(5, 5, 9)}</object>'
        '<object id="5" name="Sign with a modifier"><components><component objectid="3"/><component objectid="4"/></components></object>'
        '<object id="6" name="Plug with a hole"><components><component objectid="2"/><component objectid="4"/></components></object>'
        + f'<object id="7" name="Painted">{wedge(12, 7, 3, paint=chr(32) + "paint_color=" + chr(34) + "4" + chr(34))}</object>',
        '<item objectid="1"/><item objectid="2" transform="1 0 0 0 1 0 0 0 1 40 0 0"/><item objectid="5" transform="1 0 0 0 1 0 0 0 1 80 0 0"/>'
        '<item objectid="6" transform="1 0 0 0 1 0 0 0 1 120 0 0"/><item objectid="7" transform="1 0 0 0 1 0 0 0 1 160 0 0"/>',
        about='<metadata name="Application">BambuStudio-02.05.00.66</metadata>',
    )),
    (MODEL_SETTINGS, config(
        f'<object id="1">{metadata(name="Base", extruder=1, wall_loops=4, travel_speed=300, nozzle_temperature=250, wall_loop_color="x", layer_height="thick", source_file="a/b.stl")}'
        f'<part id="1" subtype="normal_part">{metadata(name="Base", sparse_infill_density="40%")}</part></object>',
        f'<object id="2">{metadata(name="Lid", extruder=2)}</object>',
        f'<object id="5">{metadata(name="Sign", extruder=1)}<part id="3" subtype="normal_part">{metadata(name="Sign", extruder=3)}</part>'
        f'<part id="4" subtype="modifier_part">{metadata(name="Cutter", sparse_infill_density="90%")}</part></object>',
        f'<object id="6">{metadata(name="Plug")}<part id="2" subtype="normal_part"/><part id="4" subtype="negative_part"/></object>',
    )),
    (LAYER_RANGES, '<?xml version="1.0" encoding="UTF-8"?><objects>'
     '<object id="2"><range min_z="0" max_z="2"><option opt_key="layer_height">0.1</option></range>'
     '<range min_z="2" max_z="9"><option opt_key="layer_height">0.3</option><option opt_key="wall_loops">6</option></range></object></objects>'),
])

WHOLE = {
    "from": "project", "name": "project_settings", "version": "2.4.0.5", "printer_model": "Bambu Lab H2S", "printer_settings_id": "Bambu Lab H2S 0.4 nozzle",
    "nozzle_diameter": ["0.4"], "printable_area": ["0x0", "340x0", "340x320", "0x320"], "machine_start_gcode": "G28 ; made up",
    "print_settings_id": "0.20mm Standard @BBL H2S", "layer_height": "0.2", "wall_loops": "6", "sparse_infill_pattern": "zig-zag", "post_process": ["made-up-script"],
    "filament_settings_id": ["Generic PETG @BBL H2S"], "filament_type": ["PETG"], "fan_max_speed": ["60"], "filament_start_gcode": ["M106 P3 S150"],
}
write("whole-settings.3mf", [(ROOT, one("Block")), (WHOLE_SETTINGS, json.dumps(WHOLE, indent=4))])
write("two-filaments.3mf", [(ROOT, one("Block")), (WHOLE_SETTINGS, json.dumps({
    **WHOLE, "filament_settings_id": ["Generic PETG @BBL H2S", "Generic PLA @BBL H2S"], "filament_type": ["PETG", "PLA"], "fan_max_speed": ["60", "100"],
}))])

write("two-plates.3mf", [
    (ROOT, model(f'<object id="1" name="First">{wedge()}</object><object id="2" name="Second">{wedge(20, 20, 5)}</object>',
                 '<item objectid="1"/><item objectid="2" transform="1 0 0 0 1 0 0 0 1 400 0 0"/>')),
    (MODEL_SETTINGS, config(plates="".join(
        f'<plate>{metadata(plater_id=n)}<model_instance>{metadata(object_id=n, instance_id=0)}</model_instance></plate>' for n in (1, 2)))),
])

write("pieces-in-their-own-files.3mf", [
    (ROOT, model('<object id="8" name="Case"><components><component p:path="/3D/Objects/case.model" objectid="1" transform="1 0 0 0 1 0 0 0 1 5 5 0"/></components></object>',
                 '<item objectid="8"/>', unit="inch")),
    ("3D/Objects/case.model", model(f'<object id="1">{wedge(3, 1, 0.5)}</object>', "", unit="inch")),
])

# ---- damaged and hostile files, each with one fault

nested = "".join(f'<object id="{n}"><components>{f"<component objectid=%s/>" % json.dumps(str(n + 1)) * 10}</components></object>' for n in range(1, 9))
write("hostile-many-copies.3mf", [(ROOT, model(nested + f'<object id="9">{wedge()}</object>', '<item objectid="1"/>'))])
write("hostile-many-empty-copies.3mf", [(ROOT, model(nested.replace("</components></object>", '<component objectid="10"/></components></object>', 1)
                                                   + f'<object id="9"/><object id="10">{wedge()}</object>', '<item objectid="1"/>'))])
deep = "".join(f'<object id="{n}"><components><component objectid="{n + 1}"/></components></object>' for n in range(1, 10))
write("hostile-nested-too-deep.3mf", [(ROOT, model(deep + f'<object id="10">{wedge()}</object>', '<item objectid="1"/>'))])
write("hostile-holds-itself.3mf", [(ROOT, model(
    '<object id="1"><components><component objectid="2"/></components></object><object id="2"><components><component objectid="1"/></components></object>',
    '<item objectid="1"/>'))])
write("hostile-document-type.3mf", [(ROOT, one("&a;", before='<!DOCTYPE model [<!ENTITY a "aaaaaaaaaa">]>'))])
write("hostile-unpacks-too-large.3mf", [(ROOT, one("Block") + " " * (33 * 1024 * 1024))])
write("hostile-too-many-entries.3mf", [(ROOT, one("Block")), *((f"Metadata/{n}.txt", "") for n in range(1000))])
write("hostile-entry-outside.3mf", [(ROOT, model('<object id="1"><components><component p:path="/../../etc/passwd" objectid="1"/></components></object>', '<item objectid="1"/>')),
                                     ("../../etc/passwd", "made up")])
write("hostile-corner-not-there.3mf", [(ROOT, one("Block", wedge().replace('v3="5"', 'v3="6"')))])
write("hostile-not-a-number.3mf", [(ROOT, one("Block", wedge().replace('x="30"', 'x="NaN"')))])
write("hostile-not-closed.3mf", [(ROOT, one("Block").replace("</resources>", ""))])
write("no-model.3mf", [(MODEL_SETTINGS, config())])
write("nothing-to-print.3mf", [(ROOT, model(f'<object id="1">{wedge()}</object>', ""))])
