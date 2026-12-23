"""errors.error_report: every code the slice service can produce, each produced on purpose
by the code that really raises it, and the shape of every report.

The expected sentence, remedy, action, retryable flag, stage and evidence of every code are
written out here, not read from errors.CODES, so a change to that table fails a test.
"""
import io
import json
import re
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from helpers import (CONTRACTS, FAILSAFE_S, FIXTURES, Parts, bounded, box_stl, install_fake_orca, kill_fake,
                     part_entry, phase_2, submit, upload)
from penguin_slice import limits, plate_configuration as plate_configuration_module, profile_check
from penguin_slice import service as service_module, slicer
from penguin_slice.errors import error_report
from penguin_slice.errors import CODES
from penguin_slice.jobs import JobFailure, JobPool, QueueFull
from penguin_slice.service import slice_plate_configuration
from penguin_slice.slicer import OrcaExit

def _contract_check():
    """contracts/scripts/check_user_words.py, the error report's contract's own check: the kind
    of every code, the service's words and the words a user never reads, read from the
    contract itself."""
    import importlib.util
    path = CONTRACTS / "scripts" / "check_user_words.py"
    spec = importlib.util.spec_from_file_location("check_user_words", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECK = _contract_check()
ERROR_REPORT_DOC = (CONTRACTS / "error-report.md").read_text()
KIND = CHECK.kinds(ERROR_REPORT_DOC)                 # code -> "service" or "user"
SERVICE_WORDS = CHECK.service_words(ERROR_REPORT_DOC)  # {"message": ..., "remedy": ...}
NEVER_READ_RE = CHECK.NEVER_READ_RE
REQUIRED = {"code": str, "message": str, "remedy": str, "retryable": bool, "detail": str}
OPTIONAL = {"where": dict, "action": str, "orca_sentence": str}
# The two failures about a gap with nothing under it, the only ones whose report carries
# Orca's own sentence (contracts/error-report.md, orca_sentence), and that sentence as the
# fake Orca writes it, which is the pinned Orca's (tests_orca pins it).
ORCA_SENTENCE_CODES = ("slice.empty_layers", "slice.empty_layers_with_supports")
ORCAS_GAP_SENTENCE = "Object can't be printed for empty layer between 9.9 and 11.34."
WHERE_KEYS = {"part", "instance", "other_instance", "height_mm", "stage", "missing_parts"}
STAGES = {"checking", "queued", "building", "slicing", "saving", "fetching"}
BOX = box_stl(20, 20, 10)


def _to_be_built_check():
    """contracts/scripts/check_to_be_built.py, the contracts' check of the examples of shapes
    not yet built, run wherever check_user_words.py is."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "check_to_be_built", CONTRACTS / "scripts" / "check_to_be_built.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TO_BE_BUILT = _to_be_built_check()


def test_the_examples_of_shapes_not_yet_built_hold_to_their_rules():
    assert TO_BE_BUILT.check(CONTRACTS.parent) == []


def test_the_check_of_shapes_not_yet_built_fails_on_each_bad_file_it_plants():
    assert TO_BE_BUILT.self_test() == []


def _no_old_name_check():
    """contracts/scripts/check_no_old_name.py, the standing check that the printer
    connector's name of before its rename is in no tracked file, run wherever
    check_user_words.py is."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "check_no_old_name", CONTRACTS / "scripts" / "check_no_old_name.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NO_OLD_NAME = _no_old_name_check()


def test_no_tracked_file_holds_the_connectors_name_of_before_the_rename():
    assert NO_OLD_NAME.check(CONTRACTS.parent) == []


def test_the_check_of_the_old_name_fails_on_each_name_it_plants():
    assert NO_OLD_NAME.self_test() == []


def plate_configuration(**changes):
    job = phase_2({"box": ("Box", BOX)}, [{"ref": "box", "orientation": "+z", "angle": 0, "x": 50.0, "y": 50.0}])
    job.update(changes)
    return job


class Scene:
    """A part store with a 20 x 20 x 10 mm box part uploaded, and ways to fail."""

    def __init__(self, tmp_path, monkeypatch):
        self.tmp, self.monkeypatch = tmp_path, monkeypatch
        self.parts = Parts(tmp_path)
        self.parts.add(BOX)
        self.out = tmp_path / "out"
        self.buffers = []

    def read(self, data):
        return self.parts.read(data)

    def upload(self, data):
        return self.parts.add(data)

    def slice(self, data=None, **kwargs):
        return slice_plate_configuration(self.read(data or plate_configuration()), self.out, **kwargs)

    def web(self, executor=None):
        from penguin_slice.web import create_app, slice_worker
        pool = JobPool(slice_worker, executor=executor or mock.Mock(), error_report=error_report)
        app = create_app(self.tmp / "work", pool, start_sweeper=False)
        self.buffers.append(app.extensions["penguin_slice_log_buffer"])
        return app.test_client(), pool

    def log_lines(self):
        """Every line the HTTP interfaces this scene made have written."""
        return [line for buffer in self.buffers for line in buffer.read(0)["lines"]]

    def orca_exit(self, returncode, return_code=None, archive=None):
        """Orca replaced at slicer.run_process: it writes result.json and the archive."""
        self.monkeypatch.setenv(slicer.ORCA_ENV, str(FIXTURES / "slice_info.config"))      # a file that exists

        def fake_run(cmd, **kwargs):
            out = Path(cmd[cmd.index("--outputdir") + 1])
            if return_code is not None:
                (out / "result.json").write_text(json.dumps({"return_code": return_code}))
            if archive is not None:
                archive(out / cmd[cmd.index("--export-3mf") + 1])
            return OrcaExit(returncode, "orca output line")
        with mock.patch.object(slicer, "run_process", fake_run):
            return self.slice()


def no_gcode(path):
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("Metadata/slice_info.config", "")


def busy(scene):
    # Every place taken: the one running place, held by a job its executor never runs, and no waiting place.
    pool = JobPool(lambda job_id, payload, context: {}, executor=mock.Mock(), max_queued=0)
    pool.submit()
    pool.submit()


def stopping(scene):
    """A plate configuration submitted through the HTTP interface after the slice service was
    asked to stop."""
    client, pool = scene.web()
    upload(client, BOX)
    pool.stop()
    return submit(client, plate_configuration()).get_json()


def stl(scene, data):
    """`data` uploaded as a part (the checks on arrival)."""
    scene.upload(data)


def placed(scene, data):
    """`data` uploaded, then a plate of one instance of it at (50, 50)."""
    scene.upload(data)
    scene.read(plate_configuration(parts={"box": part_entry("Box", data)}))


def oversize(scene):
    """An upload whose Content-Length is one byte over the cap, through the HTTP interface."""
    client, _pool = scene.web()
    return client.post("/parts?units=mm", headers={"X-Penguin-User-Key": "user-a"},
                       environ_overrides={"CONTENT_LENGTH": str(limits.MAX_PART_BYTES + 1)},
                       content_type="application/octet-stream").get_json()


def no_user_key(scene):
    client, _pool = scene.web()
    return upload(client, BOX, user_key=None).get_json()


def bad_units(scene):
    client, _pool = scene.web()
    return upload(client, BOX, units="cm").get_json()


def parts_gone(scene):
    """A plate whose part the part store does not hold (another user key's)."""
    scene.parts.read(plate_configuration(), user_key="user-b")


def profile_unreadable(scene):
    # The server's own printer profile damaged on disk.
    broken = scene.tmp / "printer.json"
    broken.write_text("{not a profile")
    scene.monkeypatch.setattr(service_module, "printer_profile",
                              lambda profiles: __import__("json").loads(broken.read_text()))
    scene.read(plate_configuration())


def over_the_memory_ceiling(instances):
    """The memory watchdog stops a stand-in Orca whose processes read 2,050 MB, over the
    default ceiling. Bounded: with the watchdog's stop removed this fails in FAILSAFE_S and
    kills the stand-in."""
    def produce(scene):
        scene.monkeypatch.setattr(slicer, "MEMORY_READER", lambda pgid: (2050 * 1024, 2050 * 1024))
        install_fake_orca(scene.tmp, scene.monkeypatch, "hang")
        try:
            _returned, raised, finished = bounded(lambda: scene.slice(plate_configuration(instances=instances)))
        finally:
            for out in scene.out.rglob("fake-orca.pid"):
                kill_fake(out.parent)
        assert finished, f"the watchdog never stopped Orca within {FAILSAFE_S} s"
        assert raised is not None, "the slice over the ceiling succeeded"
        raise raised
    return produce


def fake_orca(mode, **slice_kwargs):
    def produce(scene):
        install_fake_orca(scene.tmp, scene.monkeypatch, mode)
        scene.slice(**slice_kwargs)
    return produce


ON_AN_EDGE = [0.923879533, 0.382683432, 0.0, 0.0]     # the box turned 45 degrees about x: on one edge


def rests_on_an_edge(supports="0"):
    """Orca's general failure (-100) on a plate whose one instance touches the plate only
    along an edge: the pinned Orca's reason, an empty first layer, reaches no file."""
    def produce(scene):
        install_fake_orca(scene.tmp, scene.monkeypatch, "general")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        scene.slice(plate_configuration(instances=[instance], overrides={"enable_support": supports}))
    return produce


def with_supports(scene):
    install_fake_orca(scene.tmp, scene.monkeypatch, "empty_layers")
    scene.slice(plate_configuration(overrides={"enable_support": "1"}))


def timeout(scene):
    timers = slicer.TIMER
    install_fake_orca(scene.tmp, scene.monkeypatch, "hang")
    scene.slice(plate_configuration(instances=SPACED), on_progress=lambda stage, fraction, message: stage == "slicing_mesh" and timers.made[-1].fire())


def cancelled(scene):
    stop = slicer.Stop()
    install_fake_orca(scene.tmp, scene.monkeypatch, "hang")
    scene.slice(stop=stop, on_progress=lambda stage, fraction, message: stage == "slicing_mesh" and stop.set())


def orca_missing(scene):
    scene.monkeypatch.setenv(slicer.ORCA_ENV, str(scene.tmp / "nowhere" / "orca-slicer"))
    scene.slice()


def output_is_a_file(scene):
    scene.out.write_text("a file where the output folder should be")
    scene.slice()


def output_too_large(scene):
    """A sliced file over the limit, which the test lowers to 1 byte: the third guard."""
    install_fake_orca(scene.tmp, scene.monkeypatch, "ok")
    scene.monkeypatch.setattr(limits, "MAX_SLICED_FILE_BYTES", 1)
    scene.slice(plate_configuration(instances=SPACED))


def disk_full(scene):
    def full(*args, **kwargs):
        raise OSError(28, "No space left on device")
    scene.monkeypatch.setattr(plate_configuration_module, "write_plate_3mf", full)
    scene.slice()


def through_the_web(path):
    """A report the HTTP interface answers with: an unknown job, or the file of a queued one."""
    def produce(scene):
        client, pool = scene.web()
        headers = {"X-Penguin-User-Key": "user-a"}
        upload(client, BOX)
        if path == "file":
            job_id = submit(client, plate_configuration()).get_json()["job"]
            return client.get(f"/slices/{job_id}/file", headers=headers).get_json()
        if path == "gone":
            install_fake_orca(scene.tmp, scene.monkeypatch, "ok")
            pool._executor = ImmediateExecutor()
            job_id = submit(client, plate_configuration()).get_json()["job"]
            Path(pool.result(job_id)["path"]).unlink()          # the sliced file left the disk
            return client.get(f"/slices/{job_id}/file", headers=headers).get_json()
        if path == "nothing":
            return client.get("/nothing").get_json()
        return client.get("/slices/j0000", headers=headers).get_json()
    return produce


class ImmediateExecutor:
    def submit(self, fn, *args):
        fn(*args)


def bug_in_the_pipeline(scene):
    # A defect in the slice service's own code, reached through the entry point.
    def broken(*args, **kwargs):
        return 1 / 0
    scene.monkeypatch.setattr(plate_configuration_module, "write_plate_3mf", broken)
    scene.slice()


TWO = [{"ref": "box", "orientation": "+z", "angle": 0, "x": 50.0, "y": 50.0},
       {"ref": "box", "orientation": "+z", "angle": 0, "x": 70.0, "y": 50.0}]
SPACED = [dict(TWO[0]), dict(TWO[1], x=80.0)]
# A failure of the service: the user reads the service's words, and the slice service's own
# sentence (an Expected's `message` for these codes) leads its detail, for the log.
SERVICE_REMEDY = "Tell PenguinSlicer developers what you were doing when it happened."
SERVICE_MESSAGE = "Something went wrong inside PenguinSlicer."
# Written out, not imported, so a change to the remedies fails a test.
TOO_CLOSE_REMEDY = ("Spread the instances out (or press Arrange), or remove some and print them later; then "
                    "slice again.")
TOO_CLOSE_SUPPORTS_REMEDY = ("Spread the instances out (or press Arrange), turn supports off, or remove some and "
                             "print them later; then slice again.")
ASCII_BOX = b"solid box\n facet normal 0 0 1\n  outer loop\n   vertex 0 0 0\n" + b" " * 100 + b"\nendsolid box\n"
LOOSE = (FIXTURES / "bad_stls" / "single_triangle.stl").read_bytes()
EMPTY_LAYERS = "Box #1 has nothing to print between 9.9 and 11.34 mm high, so the layers above would start in mid-air."


class Expected:
    """What the caller sees for one code; `detail` is a piece of the evidence it must hold."""

    def __init__(self, producer, message, stage, retryable, action, remedy, detail):
        self.producer, self.message, self.stage = producer, message, stage
        self.retryable, self.action, self.remedy, self.detail = retryable, action, remedy, detail


EXPECTED = {
    "slice.no_user_key": Expected(
        no_user_key, "The slicer was not told whose request this is.", "checking", False, None,
        SERVICE_REMEDY, "POST /parts without X-Penguin-User-Key"),
    "slice.bad_plate_configuration": Expected(
        lambda s: s.read(plate_configuration(instances=[])), "This plate configuration could not be read: it has no instances.", "checking",
        False, None, SERVICE_REMEDY, "it has no instances"),
    "slice.too_many_instances": Expected(
        lambda s: s.read(plate_configuration(instances=[TWO[0]] * 151)),
        "This plate has 151 instances; up to 150 can be printed together.",
        "checking", False, "lower_quantities", "Lower some quantities and print the rest later.",
        "151 instances, cap 150"),
    "slice.too_many_parts": Expected(
        lambda s: s.read(plate_configuration(parts={f"p{i}": part_entry("Box", BOX) for i in range(26)},
                                             instances=[dict(TWO[0], ref=f"p{i}") for i in range(26)])),
        "This plate uses 26 different parts; up to 25 can be printed together.", "checking", False, None,
        "Use fewer different parts and print the rest later.",
        "26 different parts, cap 25"),
    "slice.unknown_printer": Expected(
        lambda s: s.read(plate_configuration(printer="Nope")), "The printer 'Nope' is not one the slicer knows.", "checking",
        False, None, "Choose a printer from the list, and slice again.",
        "printer 'Nope' is not in the catalog"),
    "slice.profiles_not_offered": Expected(
        lambda s: s.read(plate_configuration(filament="Bambu PLA Basic @BBL H2S")),
        "This plate's filament or print settings cannot be used with this printer.", "checking", False, "choose_profiles",
        "Choose a filament and print settings from the lists and slice again.",
        "filament 'Bambu PLA Basic @BBL H2S' or process None is not offered with the default set"),
    "slice.bad_overrides": Expected(
        lambda s: s.read(plate_configuration(overrides={"wall_loops": "5.5"})),
        "Wall loops (Strength, Walls) must be a whole number, not '5.5'.", "checking", False, "choose_profiles",
        "Change that setting to a value it takes, or back to the profile's, and slice again.",
        "override 'wall_loops' is '5.5', not of the form integer"),
    "slice.bad_filament_overrides": Expected(
        lambda s: profile_check.plate_filament_overrides({"fan_max_speed": "50", "filament_start_gcode": "G28"}),
        "The filament setting filament_start_gcode cannot be changed here.", "checking", False, "choose_profiles",
        "Change that setting to a value it takes, or back to the profile's, and slice again.",
        "filament_overrides: filament_start_gcode is not in the table's filament_settings (programmatic)"),
    "slice.unknown_filament": Expected(
        lambda s: s.web()[0].get("/filament-values?alias=Northwind+PETG&printer=Bambu+Lab+H2S+0.6+nozzle"
                                 "&nozzle_flow=high_flow").get_json(),
        "PenguinSlicer does not have the filament Northwind PETG for this printer.", "checking", False, None,
        "Choose a filament from the list.",
        "no filament profile of the alias Northwind PETG fits Bambu Lab H2S 0.6 nozzle high_flow"),
    "slice.setting_past_printer_limit": Expected(
        lambda s: s.web()[0].post("/profiles/check", json={
            "printers": [{"printer": "Bambu Lab H2S 0.4 nozzle", "nozzle_flow": "high_flow"}],
            "profiles": [{"path": "filaments[0].profiles[0]", "alias": "Bambu PLA Basic",
                          "overrides": {"default_acceleration": "25000"}}]}).get_json()["problems"][0]["report"],
        "Normal printing must be at most 20000 on a Bambu Lab H2S with a 0.4 mm nozzle, not 25000.", "checking",
        False, "choose_profiles", "Change that setting, or choose another printer.",
        "overrides: default_acceleration 25000 is above machine_max_acceleration_extruding 20000"),
    "slice.profile_unreadable": Expected(
        profile_unreadable, "The slicer could not read its settings for this printer.", "checking", False,
        None, SERVICE_REMEDY, "JSONDecodeError"),
    # Without missing_parts (an instance naming no part of the plate configuration): the page's
    # fault, a failure of the service; with them, below, one the user can act on.
    "slice.part_missing": Expected(
        lambda s: s.read(plate_configuration(parts={})), "An instance on the plate names a part this plate configuration does not include.",
        "checking", False, None, SERVICE_REMEDY,
        "instance 0 names part 'box', which parts does not list"),
    "slice.bad_units": Expected(
        bad_units, "The slicer was not told whether this part is in millimetres or inches.", "checking", False, None,
        SERVICE_REMEDY, "units 'cm', not 'mm' or 'in'"),
    # The part checks run when a part is added, on the Parts step: their remedies are about
    # adding it (service.UPLOAD_REMEDIES); the same codes from a slice are tested below.
    "slice.part_unreadable": Expected(
        lambda s: stl(s, b""), "The file for this part is empty.", "checking", False, None,
        "Export the part again as an STL and add it again.", "upload: 0 bytes"),
    "slice.part_not_binary": Expected(
        lambda s: stl(s, ASCII_BOX), "The file for this part is a text STL; the slicer needs a binary STL.",
        "checking", False, None, "Export the part again as a binary STL and add it again.", "bytes of ASCII STL"),
    "slice.part_too_detailed": Expected(
        oversize, "This part is too detailed to print here: it is larger than 7.5 MB.",
        "checking", False, None, "Export the part again at a coarser resolution, or simplify it, and add it again.",
        "upload Content-Length 7,864,321 bytes, cap 7,864,320"),
    "slice.part_too_small": Expected(
        lambda s: stl(s, box_stl(0.05, 0.05, 0.05)), "This part is too small to print (0.05 x 0.05 x 0.05 mm).",
        "checking", False, None, "Check the part's units and size, and add it again.",
        "upload: 0.05 x 0.05 x 0.05 mm"),
    "slice.part_no_volume": Expected(
        lambda s: stl(s, LOOSE), "This part is loose triangles that enclose nothing, so there is nothing to print.",
        "checking", False, None, "Make the part a closed solid in CAD, export it again and add it again.",
        "1 triangles, none shares an edge with another"),
    "slice.part_too_large": Expected(
        lambda s: stl(s, box_stl(500, 500, 500)),
        "This part is 500 x 500 x 500 mm, larger than any printer here can print in any orientation (the largest "
        "prints 340.0 x 320.0 x 340.0 mm).", "checking", False, None,
        "Check the part's units, or split the part in CAD so each piece fits, and add the pieces.", "upload: "),
    "slice.placement_off_plate": Expected(
        lambda s: s.read(plate_configuration(instances=[dict(TWO[0], x=1.0)])), "Box #1 is not fully on the plate.", "checking",
        False, "arrange", "Move the instance fully onto the plate, or press Arrange, and slice again.",
        "Box #1 is not fully on the plate."),
    "slice.placement_too_tall": Expected(
        lambda s: placed(s, box_stl(20, 20, 341)), "Box #1 is taller than the printer can print (340 mm).", "checking",
        False, "choose_orientation", "Lay the part on another face so it is lower, and slice again.",
        "Box #1 is taller than the printer can print (340 mm)."),
    "slice.placement_too_close": Expected(
        lambda s: s.read(plate_configuration(instances=TWO)), "Box #1 and Box #2 are closer than 5 mm.", "checking", False,
        "arrange", TOO_CLOSE_REMEDY, "Box #1 and Box #2 are closer than 5 mm."),
    "slice.busy": Expected(
        busy, "The slicer is busy with other plates.", "queued", True, None, "Wait a minute and slice again.",
        "the job queue is full"),
    "slice.stopping": Expected(
        stopping, "The slicer is restarting.", "queued", True, None,
        "Your plate will be sliced as soon as the slicer is back.",
        "asked to stop; finishing the running slice job before exiting"),
    "slice.scratch_unwritable": Expected(
        disk_full, "The slicer could not write its working files.", "building", True, None, SERVICE_REMEDY,
        "No space left on device"),
    "slice.orca_missing": Expected(
        orca_missing, "The slicer could not be started.", "slicing", False, None, SERVICE_REMEDY,
        "Orca Slicer is missing at "),
    "slice.orca_unstartable": Expected(
        lambda s: s.slice(), "The slicer could not be started.", "slicing", False, None, SERVICE_REMEDY,
        "Permission denied"),
    "slice.timeout": Expected(
        timeout, "The slicer took too long on this plate.", "slicing", True, "lower_quantities",
        "Try again, or slice fewer instances at once.", "orca code timeout\nstopped by the slice service (timeout)"),
    "slice.cancelled": Expected(
        cancelled, "The slice was cancelled.", "slicing", True, None, SERVICE_REMEDY,
        "stopped by the slice service (cancel) with SIGTERM"),
    "slice.out_of_memory": Expected(
        over_the_memory_ceiling(SPACED), "This plate is too large to slice.", "slicing", False,
        "lower_quantities", "Remove some instances or the largest part and print them later.",
        "Orca's processes reached a peak of 2,099,200 kB (the watchdog's high-water reading of Orca's processes)"),
    "slice.orca_crashed": Expected(
        fake_orca("segv"), "The slicer crashed while slicing this plate.", "slicing", False, None, SERVICE_REMEDY,
        "ended by signal 11 (SIGSEGV), not sent by the slice service"),
    "slice.orca_killed": Expected(
        fake_orca("sigterm"), "Something on the server stopped the slicer before it finished.", "slicing",
        True, None, SERVICE_REMEDY, "ended by signal 15 (SIGTERM), not sent by the slice service"),
    "slice.orca_too_close": Expected(
        fake_orca("refuse"), "Two instances are too close together: the slicer found that their paths would meet.",
        "slicing", False, "arrange", TOO_CLOSE_REMEDY,
        "orca code -101\nexit code 155\norca error_string: too close\nSome objects are too close together"),
    "slice.crosses_edge": Expected(
        lambda s: s.orca_exit(204, -52), "A part crosses the edge of the plate.", "slicing", False, "arrange",
        "Move the instance fully onto the plate, or press Arrange, and slice again.",
        "orca code -52\nexit code 204\norca output line"),
    "slice.empty_layers": Expected(
        fake_orca("empty_layers"), EMPTY_LAYERS, "slicing", False, "enable_supports",
        "Turn Supports on, or repair the part in CAD so it has no gap, and slice again.",
        "orca warning_message: Object can't be printed for empty layer between 9.9 and 11.34."),
    "slice.empty_layers_with_supports": Expected(
        with_supports, EMPTY_LAYERS, "slicing", False, None,
        "Repair the part in CAD so it has no gap or loose surfaces, export it again and slice again.",
        "orca warning_message: Object can't be printed for empty layer"),
    "slice.no_layers": Expected(
        fake_orca("no_layers"), "The slicer found no layers to print: a part's surface may have holes, or a part may "
                                "be too thin to slice.", "slicing", False, None,
        "Repair the part in CAD so it is a closed solid, check its size and thickness, export it again and slice "
        "again.", "orca said: No layers were detected. You might want to repair your STL file(s)"),
    "slice.print_empty": Expected(
        fake_orca("print_empty"), "The slicer found nothing it can print with these settings: a part may be thinner "
                                  "than the nozzle can print.", "slicing", False, None,
        "Check the part's size and units, make thin features thicker than the nozzle, and slice again.",
        "orca said: The print is empty. The model is not printable with current print settings."),
    "slice.nothing_on_plate": Expected(
        lambda s: s.orca_exit(206, -50), "No part is fully on the plate.", "slicing", False, "arrange",
        "Move the instances onto the plate, or press Arrange, and slice again.", "orca code -50\nexit code 206"),
    "slice.orca_failed": Expected(
        fake_orca("general"), "The slicer could not slice this plate.", "slicing", False, None,
        "Try another orientation or other print settings, and slice again.",
        "orca code -100\nexit code 156\norca error_string: Failed slicing the model."),
    "slice.rests_on_an_edge": Expected(
        rests_on_an_edge(), "Box #1 touches the plate only along an edge or at a point, so the slicer can give it no "
                            "first layer.", "slicing", False, "choose_orientation",
        "Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion to Raft, and slice again.",
        "orca code -100\nresting on no face of its own: Box #1\nexit code 156\norca error_string: Failed slicing"),
    "slice.no_output": Expected(
        fake_orca("no_output"), "The slicer finished without writing the sliced file.", "slicing", True, None,
        SERVICE_REMEDY, ""),
    "slice.unreadable_output": Expected(
        fake_orca("truncated"), "The sliced file the slicer wrote is damaged.", "slicing", True, None, SERVICE_REMEDY,
        "plate.gcode.3mf is not a zip archive"),
    "slice.no_gcode": Expected(
        lambda s: s.orca_exit(0, archive=no_gcode), "The sliced file the slicer wrote has no G-code in it.", "slicing",
        True, None, SERVICE_REMEDY, "archive entries:\nMetadata/slice_info.config"),
    "slice.left_off_plate": Expected(
        fake_orca("drop"), "A part was left off the plate.", "slicing", False, "arrange",
        "Move every instance fully onto the plate, or press Arrange, and slice again.",
        "expected 1 objects, found 0; missing ['Box #1']; unexpected []"),
    "slice.output_unwritable": Expected(
        output_is_a_file, "The slicer could not save the sliced file.", "saving", False, None, SERVICE_REMEDY,
        "File exists"),
    "slice.output_too_large": Expected(
        output_too_large, "The sliced file of this plate is larger than the 50 MB a sliced file may be.", "saving",
        False, None, "Remove some instances, print them later, and slice again.",
        "bytes, over the limit of 1 bytes"),
    "slice.unknown_job": Expected(
        through_the_web("progress"), "The slicer does not know this slice; it may have expired.", "fetching",
        False, None, SERVICE_REMEDY, "job 'j0000'"),
    "slice.not_ready": Expected(
        through_the_web("file"), "The sliced file is not ready yet.", "fetching", True, None, SERVICE_REMEDY,
        "is queued"),
    "slice.file_gone": Expected(
        through_the_web("gone"), "The slicer no longer has the sliced file.", "fetching", False, None,
        SERVICE_REMEDY, "FileNotFoundError"),
    "slice.bad_request": Expected(
        through_the_web("nothing"), "The slicer does not offer GET /nothing.", "fetching", False, None,
        SERVICE_REMEDY, "HTTP 404 Not Found"),
    "slice.unexpected": Expected(
        bug_in_the_pipeline, "The slicer failed unexpectedly.", "slicing", False, None, SERVICE_REMEDY,
        "ZeroDivisionError: division by zero"),
}


def produce(code, tmp_path, monkeypatch):
    """The error report for `code`: from the exception its producer raises, or the report
    a producer that goes through the HTTP interface returns."""
    return produce_in(Scene(tmp_path, monkeypatch), code)


def produce_in(scene, code):
    try:
        returned = EXPECTED[code].producer(scene)
    except Exception as exc:
        return exc, error_report(exc)
    assert isinstance(returned, dict), f"{code}: the producer neither raised nor returned a report"
    return None, returned


def assert_report_shape(report):
    for key, kind in REQUIRED.items():
        assert isinstance(report[key], kind), key
    for key in set(report) - set(REQUIRED):
        assert key in OPTIONAL and isinstance(report[key], OPTIONAL[key]), key
    assert set(report.get("where", {})) <= WHERE_KEYS
    assert report["message"].endswith(".") and report["remedy"].endswith(".")
    json.dumps(report)


def test_every_code_is_expected():
    assert list(EXPECTED) == list(CODES)


def test_every_stage_is_a_known_stage():
    assert {stage for stage, *_ in CODES.values()} == STAGES


@pytest.mark.parametrize("code", list(EXPECTED))
def test_failure_produces_its_code(code, tmp_path, monkeypatch):
    _exc, report = produce(code, tmp_path, monkeypatch)
    expected = EXPECTED[code]
    assert report["code"] == code
    assert_report_shape(report)
    if of_the_service(report):
        # The service's words for the user; the slice service's own sentence leads the detail.
        assert (report["message"], report["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY) == \
            (SERVICE_WORDS["message"], SERVICE_WORDS["remedy"])
        assert report["detail"].startswith(expected.message)
    else:
        assert report["message"] == expected.message
    assert report["where"]["stage"] == expected.stage
    assert report["retryable"] is expected.retryable
    assert report.get("action") == expected.action
    assert report["remedy"] == expected.remedy
    assert expected.detail in report["detail"]
    assert report.get("orca_sentence") == (ORCAS_GAP_SENTENCE if code in ORCA_SENTENCE_CODES else None)


def of_the_service(report):
    """Whether the contract makes this report a failure of the service (contracts/error-report.md,
    "Every code and its kind"): `slice.part_missing` only without `missing_parts`."""
    if report["code"] == "slice.part_missing":
        return not report.get("where", {}).get("missing_parts")
    return KIND[report["code"]] == "service"


def test_every_code_has_the_kind_the_contract_gives_it():
    from penguin_slice.errors import SERVICE_CODES
    slice_kinds = {code: kind for code, kind in KIND.items() if code.startswith("slice.")}
    assert set(slice_kinds) == set(CODES)
    assert set(SERVICE_CODES) == {code for code, kind in slice_kinds.items() if kind == "service"}


@pytest.mark.parametrize("code", list(EXPECTED))
def test_the_sentences_a_user_reads_say_nothing_of_the_inside(code, tmp_path, monkeypatch):
    """The owner's feedback on the phase 2 review, item 21: a failure of the service shows the
    service's words and no action; every other holds no word of "What a user never reads"."""
    _exc, report = produce(code, tmp_path, monkeypatch)
    if of_the_service(report):
        assert (report["message"], report["remedy"]) == (SERVICE_WORDS["message"], SERVICE_WORDS["remedy"])
        assert "action" not in report
    else:
        for field in ("message", "remedy"):
            assert not NEVER_READ_RE.search(report[field]), (field, report[field])


@pytest.mark.parametrize("code", list(EXPECTED))
def test_the_log_line_of_each_failure_holds_its_code_and_its_detail(code, tmp_path, monkeypatch):
    """Whoever runs PenguinSlicer reads the inside of every failure in the log: its own code and
    its whole detail, the slice service's own sentence first for a failure of the service. A
    report answered through the HTTP interface is in that request's line; a raised one is in
    the failed slice job's line (jobs.JobPool's log)."""
    scene = Scene(tmp_path, monkeypatch)
    exc, report = produce_in(scene, code)
    if exc is None:
        lines = scene.log_lines()
    else:
        lines = []

        def fails(job_id, payload, context):
            raise exc
        pool = JobPool(fails, executor=ImmediateExecutor(), error_report=error_report, log=lines.append)
        pool.submit()
    if isinstance(exc, slicer.SliceCancelled):
        assert lines[-1]["state"] == "cancelled"          # never an error report: its reason instead
        return
    logged = [line for line in lines if line.get("error_code") == code]
    assert logged, lines
    assert logged[-1]["error_detail"].startswith(report["detail"])


# The codes whose remedy is to print some of the plate another time: they say "later", the
# words of the wizard's panel (the owner's phase 2 review, items 1 and 2), never "new plate"
# or "second plate", since no button or step has that name.
PRINT_LATER_CODES = ("slice.too_many_instances", "slice.too_many_parts", "slice.out_of_memory",
                     "slice.placement_too_close", "slice.orca_too_close", "slice.output_too_large")


@pytest.mark.parametrize("code", list(EXPECTED))
def test_no_report_says_new_plate_and_printing_another_time_is_later(code, tmp_path, monkeypatch):
    _exc, report = produce(code, tmp_path, monkeypatch)
    words = report["message"] + " " + report["remedy"]
    assert "second plate" not in words and "new plate" not in words
    assert ("later" in report["remedy"]) is (code in PRINT_LATER_CODES)


@pytest.mark.parametrize("code", list(EXPECTED))
def test_no_report_names_a_role_or_the_server_by_an_old_or_internal_name(code, tmp_path, monkeypatch):
    """The plan's standing requirement "Words": no sentence a user sees says student, mentor or
    team; and none calls the slice service "the print server" or by its internal name, since the
    wizard shows every sentence as it is. "The slicer" and "the server" are the words."""
    _exc, report = produce(code, tmp_path, monkeypatch)
    words = report["message"] + " " + report["remedy"]
    assert not re.search(r"student|mentor|\bteam|print server|slice service|ask an? ", words, re.I), words
    assert "`" not in words and "upgrade-orca" not in words          # no command of the code's


def test_the_supports_remedy_of_two_instances_too_close_says_print_them_later():
    from penguin_slice import plate
    for remedy in (plate.TOO_CLOSE_REMEDY, plate.TOO_CLOSE_SUPPORTS_REMEDY, plate.TOO_CLOSE_RAFT_REMEDY):
        assert "print them later" in remedy and "plate" not in remedy


@pytest.mark.parametrize("code", list(EXPECTED))
def test_only_the_two_gap_failures_ever_carry_orcas_sentence(code):
    """Even an exception that carries a sentence of Orca's gives it only on the two codes."""
    exc = slicer.SliceError("A sentence.", "detail", error_code=code)
    exc.orca_sentence = ORCAS_GAP_SENTENCE
    assert ("orca_sentence" in error_report(exc)) is (code in ORCA_SENTENCE_CODES)


@pytest.mark.parametrize("code", ORCA_SENTENCE_CODES)
def test_a_gap_failure_without_orcas_sentence_leaves_it_out(code):
    assert "orca_sentence" not in error_report(slicer.SliceError("A sentence.", "detail", error_code=code))


class TestSettingsOrcaRefuses:
    """Orca's -51: a setting the table of settings accepts but Orca refuses before it slices
    (a first layer of 9 mm on a 0.4 mm nozzle: "Layer height cannot exceed nozzle diameter.").
    It is a refused setting, as `slice.bad_overrides` is, so the wizard sends the user back to
    Settings, with the slice service's own sentence naming the settings this plate changes from
    its process profile; Orca's own reason goes to the detail and the log only, since the
    contract lets Orca's words reach a user on the two failures about a gap alone."""

    def refused(self, scene, overrides):
        install_fake_orca(scene.tmp, scene.monkeypatch, "refuse_settings")
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(overrides=overrides))
        return caught.value, error_report(caught.value)

    def test_the_settings_changed_from_the_profile_are_named_and_the_action_is_back_to_settings(
            self, tmp_path, monkeypatch):
        # wall_loops "2" is the default process's own value, so it is no change and not named.
        exc, report = self.refused(Scene(tmp_path, monkeypatch), {"initial_layer_print_height": "9",
                                                                    "sparse_infill_density": "40%", "wall_loops": "2"})
        assert report["code"] == "slice.bad_overrides"
        assert report["message"] == ("The slicer cannot use these print settings together on this printer. This "
                                     "plate changes First layer height and Sparse infill density from the profile.")
        assert report["remedy"] == "Put one of those settings back to the profile's value, and slice again."
        assert (report["action"], report["retryable"], report["where"]["stage"]) == ("choose_profiles", False,
                                                                                     "checking")
        assert "orca code -51" in report["detail"]
        assert "orca validate error: Layer height cannot exceed nozzle diameter." in report["detail"]
        assert "Layer height cannot exceed nozzle diameter." in exc.reason      # the log's orca_reason
        assert "nozzle" not in report["message"] + report["remedy"] and "orca_sentence" not in report

    def test_no_setting_changed_says_so_and_asks_for_other_settings(self, tmp_path, monkeypatch):
        _exc, report = self.refused(Scene(tmp_path, monkeypatch), {"wall_loops": "2"})
        assert report["message"] == "The slicer cannot use these print settings together on this printer."
        assert report["remedy"] == "Choose other print settings, and slice again."
        assert report["action"] == "choose_profiles"

    def test_many_changed_settings_are_named_up_to_five(self, tmp_path, monkeypatch):
        overrides = {"initial_layer_print_height": "9", "sparse_infill_density": "40%", "wall_loops": "3",
                     "enable_support": "1", "brim_type": "no_brim", "layer_height": "0.2", "top_shell_layers": "7"}
        _exc, report = self.refused(Scene(tmp_path, monkeypatch), overrides)
        assert report["message"].endswith("This plate changes First layer height, Sparse infill density, Wall loops, "
                                          "Enable support, Brim type and 2 more from the profile.")

    def test_exactly_five_changed_settings_are_all_named(self, tmp_path, monkeypatch):
        # Found by the fixes' review: no test had exactly CHANGED_SETTINGS_NAMED, where `>=`
        # for `>` would read "... and 0 more".
        overrides = {"initial_layer_print_height": "9", "sparse_infill_density": "40%", "wall_loops": "3",
                     "enable_support": "1", "top_shell_layers": "7"}
        _exc, report = self.refused(Scene(tmp_path, monkeypatch), overrides)
        assert report["message"].endswith("This plate changes First layer height, Sparse infill density, Wall loops, "
                                          "Enable support and Top shell layers from the profile.")

    def test_a_value_the_profile_has_in_other_words_is_no_change(self, tmp_path, monkeypatch):
        # Found by the fixes' review: "0.240" against the profile's "0.24", and the brim type
        # the profile file leaves to Orca's default ("auto_brim", the table's process value),
        # were named as changed.
        overrides = {"initial_layer_print_height": "9", "layer_height": "0.240", "brim_type": "auto_brim"}
        _exc, report = self.refused(Scene(tmp_path, monkeypatch), overrides)
        assert report["message"].endswith("This plate changes First layer height from the profile.")

    def test_one_changed_setting_is_named_alone(self, tmp_path, monkeypatch):
        _exc, report = self.refused(Scene(tmp_path, monkeypatch), {"initial_layer_print_height": "9"})
        assert report["message"].endswith("This plate changes First layer height from the profile.")
        assert report["remedy"] == "Put that setting back to the profile's value, and slice again."

    def test_without_a_reason_in_the_debug_log_the_detail_has_orcas_general_words(self, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        real = slicer.orca_log_validate_error
        monkeypatch.setattr(slicer, "orca_log_validate_error", lambda output_dir: None)
        _exc, report = self.refused(scene, {"initial_layer_print_height": "9"})
        assert real is not None and "orca validate error" not in report["detail"]
        assert "incorrect slicing parameters" in report["detail"] and report["code"] == "slice.bad_overrides"


class TestRestsOnAnEdge:
    """Orca's general failure is explained by the slice service when an instance touches the
    plate along an edge or at a point only: the pinned Orca refuses such an instance ("One
    object has an empty first layer", which reaches no file) with supports off and on."""

    def test_the_contract_example_is_a_report_the_service_produces(self, tmp_path, monkeypatch):
        """contracts/examples/error-report-rests-on-an-edge.json is what the real Orca gave for
        the bracket on its hull face (tests_orca checks it whole); here, with the fake Orca and a
        box on its edge, every field but the instance's name and the detail is the code's."""
        example = json.loads((CONTRACTS / "examples" / "error-report-rests-on-an-edge.json").read_text())
        assert_report_shape(example)
        with pytest.raises(slicer.SliceError) as caught:
            rests_on_an_edge()(Scene(tmp_path, monkeypatch))
        report = error_report(caught.value)
        same = ("code", "remedy", "action", "retryable")
        assert {k: report.get(k) for k in same} == {k: example.get(k) for k in same}
        assert report["message"] == example["message"].replace("Bracket #1", "Box #1")
        assert report["where"] == dict(example["where"], instance="Box #1")
        assert list(report) == list(example)
        assert example["detail"].splitlines()[:2] == ["orca code -100", "resting on no face of its own: Bracket #1"]

    def test_with_supports_on_the_remedy_is_a_raft(self, tmp_path, monkeypatch):
        with pytest.raises(slicer.SliceError) as caught:
            rests_on_an_edge("1")(Scene(tmp_path, monkeypatch))
        report = error_report(caught.value)
        assert report["code"] == "slice.rests_on_an_edge" and report["where"]["instance"] == "Box #1"
        assert report["remedy"] == \
            "Lay the part on one of its own flat faces, or set Bed adhesion to Raft, and slice again."

    def test_the_first_instance_on_an_edge_is_named_and_every_one_listed(self, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        instances = [dict(TWO[0], x=40.0), {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 90.0, "y": 50.0},
                     {"ref": "box", "rotation": ON_AN_EDGE, "angle": 30, "x": 150.0, "y": 50.0}]
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=instances, overrides={"enable_support": "0"}))
        report = error_report(caught.value)
        assert report["message"].startswith("Box #2 touches the plate only along an edge")
        assert "resting on no face of its own: Box #2, Box #3" in report["detail"]

    def test_instances_that_rest_on_faces_keep_orcas_general_failure(self, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=SPACED))
        assert error_report(caught.value)["code"] == "slice.orca_failed"

    @pytest.mark.parametrize("curved, laid", [
        (("Ball", "ball"), {"orientation": "+z"}),                               # on its pole: a point
        (("Tube", "tube"), {"rotation": [0.5 ** 0.5, 0.0, -(0.5 ** 0.5), 0.0]})])  # on a line of vertices
    def test_a_curved_part_that_prints_is_not_blamed_for_anothers_failure(self, curved, laid, tmp_path,
                                                                           monkeypatch):
        """A ball or a lying tube touches the plate at a point or along a line, yet its first
        layer is millimetres across, so it prints: beside a part that fails for another reason
        (the stand-in's -100 with no reason), the report stays Orca's general failure."""
        from helpers import ball_stl, cylinder_stl
        name, ref = curved
        stl = ball_stl() if ref == "ball" else cylinder_stl(10, 40, segments=48)
        scene = Scene(tmp_path, monkeypatch)
        scene.upload(stl)
        install_fake_orca(tmp_path, monkeypatch, "general")
        data = plate_configuration(instances=[{"ref": ref, **laid, "angle": 0, "x": 60.0, "y": 100.0},
                                              dict(TWO[0], x=160.0, y=100.0)])
        data["parts"][ref] = part_entry(name, stl)
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(data)
        report = error_report(caught.value)
        assert report["code"] == "slice.orca_failed", report
        assert name not in report["message"] and "instance" not in report.get("where", {})

    @pytest.mark.parametrize("beside", [False, True])
    def test_a_part_on_a_face_of_its_own_narrower_than_a_line_is_not_said_to_rest_on_an_edge(self, beside, tmp_path,
                                                                                          monkeypatch):
        """The face-area condition: the block on a stem stands on the stem's own face, 0.16 mm2
        on the plate, which is narrower at its first layer than one line. It gets Orca's general
        failure, not "touches the plate only along an edge"; beside the box on its edge, only
        the box is named."""
        from helpers import block_on_a_stem_stl
        stem = block_on_a_stem_stl()
        scene = Scene(tmp_path, monkeypatch)
        scene.upload(stem)
        install_fake_orca(tmp_path, monkeypatch, "general")
        instances = [{"ref": "block", "orientation": "+z", "angle": 0, "x": 40.0, "y": 100.0}]
        if beside:
            instances.append({"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 120.0, "y": 100.0})
        data = plate_configuration(instances=instances, overrides={"enable_support": "0"})
        data["parts"]["block"] = part_entry("Block", stem)
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(data)
        report = error_report(caught.value)
        assert "Block" not in report["message"], report
        if beside:
            assert report["code"] == "slice.rests_on_an_edge" and report["where"]["instance"] == "Box #1"
            assert "resting on no face of its own: Box #1\n" in report["detail"] + "\n"
        else:
            assert report["code"] == "slice.orca_failed" and "instance" not in report.get("where", {})

    @pytest.mark.parametrize("overrides", [
        {"initial_layer_line_width": "0.25"},                                    # 0.3 mm across, lines 0.25
        {"initial_layer_line_width": "0.5", "initial_layer_print_height": "0.6"}])   # 0.6 mm across, lines 0.5
    def test_a_first_layer_as_wide_as_the_processs_line_is_not_explained_so(self, overrides, tmp_path, monkeypatch):
        """The width that counts is the process's own first layer: the box on its edge is
        twice as wide, at the middle of the first layer, as that layer is high (0.3 mm under
        the default 0.3 mm layer), and with lines narrower than that Orca can lay one in it."""
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance], overrides=overrides))
        assert error_report(caught.value)["code"] == "slice.orca_failed"

    @pytest.mark.parametrize("overrides", [
        {"initial_layer_line_width": "0.4"},          # 0.3 mm across at 0.15 mm up, lines 0.4: no room
        {"initial_layer_print_height": "0.4"}])       # 0.4 mm across at 0.2 mm up, lines 0.62: no room
    def test_a_first_layer_just_narrower_than_the_processs_line_is_explained(self, overrides, tmp_path,
                                                                            monkeypatch):
        """Near the threshold, the rule's own figures decide: the section is taken at half the
        first layer's height and must hold one whole line (half a line inward from each side)."""
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance], overrides=overrides))
        assert error_report(caught.value)["code"] == "slice.rests_on_an_edge"

    @pytest.mark.parametrize("first_layer, code", [
        ({"initial_layer_line_width": "0.25"}, "slice.orca_failed"),        # 0.3 mm across, lines 0.25
        ({"initial_layer_print_height": "0.8"}, "slice.orca_failed"),       # 0.8 mm across, lines 0.62
        ({"initial_layer_line_width": "0.9", "initial_layer_print_height": "0.8"}, "slice.rests_on_an_edge")])
    def test_the_first_layer_is_read_from_the_slice_jobs_own_process_file(self, first_layer, code, tmp_path,
                                                                          monkeypatch):
        """A process profile whose first layer differs from the default process's, with no
        overrides: the rule reads that file, not the default figures."""
        import dataclasses
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        process = json.loads(slicer.DEFAULT_PROFILES.process.read_text(encoding="utf-8"))
        process.update(first_layer)
        own = tmp_path / "own-process.json"
        own.write_text(json.dumps(process), encoding="utf-8")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        configuration = scene.read(plate_configuration(instances=[instance]))
        assert configuration.overrides.get("initial_layer_line_width") is None
        configuration.profiles = dataclasses.replace(configuration.profiles, process=own)
        with pytest.raises(slicer.SliceError) as caught:
            slice_plate_configuration(configuration, scene.out)
        assert error_report(caught.value)["code"] == code

    def test_the_contracts_bracket_on_its_hull_face_is_explained_under_the_default_process(self, tmp_path,
                                                                                         monkeypatch):
        """The bracket of contracts/examples/plate-configuration-phase-2.json, laid by its
        fourth instance's rotation on a hull face that touches the plate on two edges: 0.325 mm
        across at 0.15 mm up, under the default process's 0.62 mm line."""
        bracket = (CONTRACTS / "examples" / "parts" / "bracket.stl").read_bytes()
        scene = Scene(tmp_path, monkeypatch)
        scene.upload(bracket)
        install_fake_orca(tmp_path, monkeypatch, "general")
        rotation = [0.707106781, -0.588348405, 0.39223227, 0.0]
        data = plate_configuration(instances=[{"ref": "bracket", "rotation": rotation, "angle": 0,
                                               "x": 100.0, "y": 100.0}])
        data["parts"] = {"bracket": part_entry("Bracket", bracket)}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(data)
        report = error_report(caught.value)
        assert report["code"] == "slice.rests_on_an_edge" and report["where"]["instance"] == "Bracket #1"

    @pytest.mark.parametrize("width", ["0", "150%"])
    def test_a_line_width_that_is_no_length_is_taken_as_the_default_processs(self, width, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance], overrides={"initial_layer_line_width": width}))
        assert error_report(caught.value)["code"] == "slice.rests_on_an_edge"

    def test_orcas_debug_log_naming_only_other_instances_keeps_its_general_failure(self, tmp_path, monkeypatch):
        """Orca's debug log warns of Box #1 (the stand-in names the first object), which rests
        on its face; Box #2 rests on an edge, but Orca named another instance, so the slice
        service does not claim to know which one failed."""
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general_warned")
        instances = [dict(TWO[0], x=40.0), {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 90.0, "y": 50.0}]
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=instances, overrides={"enable_support": "0"}))
        report = error_report(caught.value)
        assert report["code"] == "slice.orca_failed"
        # Orca's warning goes to the detail only: its words reach a user on the two gap failures alone.
        assert report["message"] == "The slicer could not slice this plate."
        assert "Box #1 has floating regions" in report["detail"]

    def test_orcas_debug_log_naming_the_instance_on_an_edge_is_explained(self, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general_warned")
        instances = [{"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 40.0, "y": 50.0}, dict(TWO[0], x=90.0)]
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=instances, overrides={"enable_support": "0"}))
        report = error_report(caught.value)
        assert report["code"] == "slice.rests_on_an_edge" and report["where"]["instance"] == "Box #1"
        assert "orca debug log warning: It seems object Box #1 has floating regions" in report["detail"]

    def test_orcas_debug_log_naming_an_instance_whose_name_holds_has_is_explained(self, tmp_path, monkeypatch):
        """A part named "Arm has holes": its instance's label is "Arm_has_holes #1" (a label
        holds letters, digits, - and _ before its " #n", never a space), so Orca's warning
        "It seems object Arm_has_holes #1 has floating regions" names it whole."""
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general_warned")
        instances = [{"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 40.0, "y": 50.0}]
        data = plate_configuration(instances=instances, overrides={"enable_support": "0"})
        data["parts"] = {"box": part_entry("Arm has holes", BOX)}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(data)
        report = error_report(caught.value)
        assert report["code"] == "slice.rests_on_an_edge" and report["where"]["instance"] == "Arm_has_holes #1"

    def test_another_failure_of_orcas_is_not_explained_so(self, tmp_path, monkeypatch):
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "unknown_code")
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance]))
        assert error_report(caught.value)["code"] == "slice.orca_failed"

    def test_a_part_that_cannot_be_read_again_keeps_orcas_general_failure(self, tmp_path, monkeypatch):
        from penguin_slice import plate_configuration as module
        scene = Scene(tmp_path, monkeypatch)
        install_fake_orca(tmp_path, monkeypatch, "general")
        monkeypatch.setattr(module, "read_binary_stl", lambda *a, **k: 1 / 0)
        instance = {"ref": "box", "rotation": ON_AN_EDGE, "angle": 0, "x": 50.0, "y": 50.0}
        with pytest.raises(slicer.SliceError) as caught:
            scene.slice(plate_configuration(instances=[instance]))
        assert error_report(caught.value)["code"] == "slice.orca_failed"


def test_the_contracts_orca_sentence_example_is_what_the_code_produces(tmp_path, monkeypatch):
    """contracts/examples/error-report-orca-sentence.json: the fake Orca's empty-layer
    refusal of one instance of a part named Tower, field for field."""
    example = json.loads((CONTRACTS / "examples" / "error-report-orca-sentence.json").read_text())
    scene = Scene(tmp_path, monkeypatch)
    install_fake_orca(tmp_path, monkeypatch, "empty_layers")
    with pytest.raises(slicer.SliceError) as caught:
        scene.slice(plate_configuration(parts={"box": part_entry("Tower", BOX)}))
    assert error_report(caught.value) == example


def upload_without_a_length(scene):
    """An upload whose body comes without a Content-Length (Transfer-Encoding: chunked)."""
    client, _pool = scene.web()
    return client.post("/parts?units=mm", headers={"X-Penguin-User-Key": "user-a", "Transfer-Encoding": "chunked"},
                       content_type="application/octet-stream", input_stream=io.BytesIO(BOX),
                       environ_overrides={"wsgi.input_terminated": True}).get_json()


def part_store_full(scene):
    """An upload the part store cannot keep: its disk is full."""
    def full(*args, **kwargs):
        raise OSError(28, "No space left on device")
    client, _pool = scene.web()
    scene.monkeypatch.setattr("penguin_slice.part_store.os.fdopen", full)
    return upload(client, BOX).get_json()


# The two upload failures whose codes are shared with other failures: their own sentence and
# remedy, written out (a user adding a part on the Parts step reads them).
UPLOAD_EXPECTED = {
    "no_content_length": ("slice.bad_request", Expected(
        upload_without_a_length, "The slicer was not told how large this part is.", "fetching", False, None,
        SERVICE_REMEDY, "upload without Content-Length")),
    "part_store_full": ("slice.scratch_unwritable", Expected(
        part_store_full, "The slicer could not keep this part.", "building", True, None, SERVICE_REMEDY,
        "No space left on device")),
}


@pytest.mark.parametrize("case", list(UPLOAD_EXPECTED))
def test_an_upload_failure_of_the_service_keeps_its_own_sentence_in_the_detail(case, tmp_path, monkeypatch):
    code, expected = UPLOAD_EXPECTED[case]
    report = expected.producer(Scene(tmp_path, monkeypatch))
    assert report["code"] == code
    assert_report_shape(report)
    assert report["message"] == SERVICE_MESSAGE
    assert report["detail"].startswith(expected.message + "\n")
    assert report["where"]["stage"] == expected.stage
    assert report["retryable"] is expected.retryable
    assert report.get("action") == expected.action
    assert report["remedy"] == expected.remedy
    assert expected.detail in report["detail"]
    assert not re.search(r"mentor|print server|slice again", report["message"] + report["remedy"], re.I)


def web_upload(data, units="mm"):
    def produce(scene):
        client, _pool = scene.web()
        return upload(client, data, units=units).get_json()
    return produce


def over_the_triangle_cap(scene):
    scene.monkeypatch.setattr(limits, "MAX_PART_TRIANGLES", 11)
    return web_upload(BOX)(scene)                   # 12 triangles


def profiles_unreadable_on_upload(scene):
    """The server's own printer profiles cannot be read when a part arrives (the largest plate)."""
    def broken():
        raise ValueError("Expecting property name enclosed in double quotes")
    scene.monkeypatch.setattr(service_module, "_largest_plate", broken)
    return web_upload(BOX)(scene)


def cut_off_upload(scene):
    """An upload whose body ends before its Content-Length: the connection was lost."""
    client, _pool = scene.web()
    return client.post("/parts?units=mm", headers={"X-Penguin-User-Key": "user-a"},
                       content_type="application/octet-stream", input_stream=io.BytesIO(BOX[:100]),
                       environ_overrides={"CONTENT_LENGTH": str(len(BOX))}).get_json()


def bug_while_a_part_arrives(scene):
    scene.monkeypatch.setattr("penguin_slice.web.upload_part", lambda *a: 1 / 0)
    return web_upload(BOX)(scene)


# Every code POST /parts can answer, through the HTTP interface, with the remedy a user reads
# on the Parts step (slice/README.md, "When things go wrong": export the part again, simplify
# it, check its units), or the service's words for a failure of the service. Written out, not
# imported, so a change to them fails a test.
UPLOAD_ANSWERS = {
    "no_user_key": ("slice.no_user_key", no_user_key, SERVICE_REMEDY),
    "bad_units": ("slice.bad_units", bad_units, SERVICE_REMEDY),
    "no_content_length": ("slice.bad_request", upload_without_a_length, SERVICE_REMEDY),
    "cut_off": ("slice.bad_request", cut_off_upload, SERVICE_REMEDY),
    "content_length_over_cap": ("slice.part_too_detailed", oversize,
                                "Export the part again at a coarser resolution, or simplify it, and add it again."),
    "triangles_over_cap": ("slice.part_too_detailed", over_the_triangle_cap,
                           "Export the part again at a coarser resolution, or simplify it, and add it again."),
    "empty": ("slice.part_unreadable", web_upload(b""), "Export the part again as an STL and add it again."),
    "text_stl": ("slice.part_not_binary", web_upload(ASCII_BOX),
                 "Export the part again as a binary STL and add it again."),
    "too_small": ("slice.part_too_small", web_upload(box_stl(0.05, 0.05, 0.05)),
                  "Check the part's units and size, and add it again."),
    "no_volume": ("slice.part_no_volume", web_upload(LOOSE),
                  "Make the part a closed solid in CAD, export it again and add it again."),
    "too_large": ("slice.part_too_large", web_upload(box_stl(500, 500, 500)),
                  "Check the part's units, or split the part in CAD so each piece fits, and add the pieces."),
    "part_store_full": ("slice.scratch_unwritable", part_store_full, SERVICE_REMEDY),
    "profiles_unreadable": ("slice.profile_unreadable", profiles_unreadable_on_upload, SERVICE_REMEDY),
    "bug": ("slice.unexpected", bug_while_a_part_arrives, SERVICE_REMEDY),
}


def test_upload_answers_cover_every_code_post_parts_answers():
    from penguin_slice.errors import SERVICE_CODES
    from penguin_slice.service import UPLOAD_REMEDIES
    codes = {code for code, _p, _r in UPLOAD_ANSWERS.values()}
    assert codes - set(SERVICE_CODES) == set(UPLOAD_REMEDIES)


@pytest.mark.parametrize("case", list(UPLOAD_ANSWERS))
def test_every_upload_refusal_says_what_to_do_on_the_parts_step(case, tmp_path, monkeypatch):
    """No remedy of an upload asks for a slice, a mentor or the print server, and none
    carries an action: the part was never added, so there is nothing to slice again."""
    code, producer, remedy = UPLOAD_ANSWERS[case]
    report = producer(Scene(tmp_path, monkeypatch))
    assert report["code"] == code
    assert_report_shape(report)
    assert report["remedy"] == remedy
    assert "action" not in report
    assert not re.search(r"mentor|print server|\bslic", report["remedy"], re.I)
    assert not re.search(r"mentor|student|team|print server|slice again|new slice", report["message"], re.I)
    assert not NEVER_READ_RE.search(report["message"] + " " + report["remedy"])


def test_an_upload_cut_off_says_the_part_did_not_arrive_whole(tmp_path, monkeypatch):
    report = cut_off_upload(Scene(tmp_path, monkeypatch))
    assert (report["message"], report["detail"]) == (SERVICE_MESSAGE,
                                                     "This part did not arrive whole.\nHTTP 400 Bad Request")


def test_the_upload_detail_for_unreadable_profiles_is_about_the_part(tmp_path, monkeypatch):
    report = profiles_unreadable_on_upload(Scene(tmp_path, monkeypatch))
    assert report["message"] == SERVICE_MESSAGE
    assert report["detail"].startswith(
        "The slicer could not read its printer settings, so it could not check this part.\n")
    assert "Expecting property name" in report["detail"]


# The part codes from a slice (a part read again for a plate) keep the slice's remedies.
SLICE_PART_REMEDIES = {
    "slice.part_unreadable": ("refresh_parts", "Export the part again and send a new slice."),
    "slice.part_not_binary": (None, "Export the part again as a binary STL and send a new slice."),
    "slice.part_too_detailed": (None, "Export the part again at a coarser resolution, or simplify it, and slice again."),
    "slice.part_too_small": (None, "Check the part's units and size, then slice again."),
    "slice.part_no_volume": (None, "Make the part a closed solid in CAD, export it again and send a new slice."),
    "slice.part_too_large": (None, "Check the part's units, or split the part in CAD so each piece fits, and "
                                   "slice again."),
}


@pytest.mark.parametrize("code", list(SLICE_PART_REMEDIES))
def test_a_part_code_from_a_slice_keeps_the_slices_remedy(code):
    from penguin_slice.mesh import MeshError
    report = error_report(MeshError("A part could not be read.", "x", code))
    assert (report.get("action"), report["remedy"]) == SLICE_PART_REMEDIES[code]


def test_the_three_ways_orca_can_end_on_a_signal_are_distinct(tmp_path, monkeypatch):
    """A kill for memory, a crash, a stop by someone else, and the service's own stops: told
    apart by their codes and, for the three of the service, by their detail's first line."""
    reports = {code: produce(code, tmp_path / code, monkeypatch)[1]
               for code in ("slice.orca_crashed", "slice.orca_killed", "slice.timeout", "slice.cancelled",
                            "slice.out_of_memory")}       # last: its producer replaces the memory reader
    assert len({r["code"] for r in reports.values()}) == 5
    assert len({r["detail"].splitlines()[0] for r in reports.values()}) == 5
    assert len({r["message"] for r in reports.values()}) == 3      # the service's words, and two of their own


def test_orca_refusal_detail_leads_with_orca_code(tmp_path, monkeypatch):
    _exc, report = produce("slice.crosses_edge", tmp_path, monkeypatch)
    assert report["detail"].splitlines()[:3] == ["orca code -52", "exit code 204", "orca output line"]


def test_empty_layers_name_the_instance_and_the_height(tmp_path, monkeypatch):
    _exc, report = produce("slice.empty_layers", tmp_path, monkeypatch)
    assert report["where"] == {"instance": "Box #1", "height_mm": 9.9, "stage": "slicing"}


def test_with_supports_on_no_action_is_offered_that_cannot_help(tmp_path, monkeypatch):
    _exc, report = produce("slice.empty_layers_with_supports", tmp_path, monkeypatch)
    assert "action" not in report and "Supports" not in report["remedy"]


def test_with_supports_on_the_placement_check_asks_for_the_supports_spacing(tmp_path, monkeypatch):
    """SPACED is 10 mm apart: enough with supports off, refused with them on, before Orca
    runs, with both instances named and a remedy that offers turning supports off."""
    scene = Scene(tmp_path, monkeypatch)
    with pytest.raises(service_module.PlateConfigurationRefused) as caught:
        scene.read(plate_configuration(instances=SPACED, overrides={"enable_support": "1"}))
    report = error_report(caught.value)
    assert report["code"] == "slice.placement_too_close"
    assert report["message"] == "Box #1 and Box #2 are closer than 12 mm, the room supports need between instances."
    assert report["where"] == {"part": "Box", "instance": "Box #1", "other_instance": "Box #2", "stage": "checking"}
    assert (report["remedy"], report["action"]) == (TOO_CLOSE_SUPPORTS_REMEDY, "arrange")
    scene.read(plate_configuration(instances=SPACED))                                   # supports off: passes
    scene.read(plate_configuration(instances=[TWO[0], dict(TWO[1], x=82.0)], overrides={"enable_support": "1"}))  # 12


def test_a_wide_brim_passes_the_placement_check_and_orca_refuses_it(tmp_path, monkeypatch):
    """A wide brim (or a raft made wider, or printing one object at a time) makes an instance need more room;
    the placement check does not know it, so a plate 5 mm apart passes and Orca's -101 comes
    back as slice.orca_too_close."""
    scene = Scene(tmp_path, monkeypatch)
    apart_5 = [TWO[0], dict(TWO[1], x=75.0)]            # 20 mm boxes, footprints 5 mm apart
    brim = {"brim_type": "outer_only", "brim_width": "10"}
    assert scene.read(plate_configuration(instances=apart_5, overrides=brim)).overrides == brim
    install_fake_orca(tmp_path, monkeypatch, "refuse")
    with pytest.raises(slicer.SliceError) as caught:
        scene.slice(plate_configuration(instances=apart_5, overrides=brim))
    assert error_report(caught.value)["code"] == "slice.orca_too_close"


def test_a_table_of_settings_that_cannot_be_read(tmp_path, monkeypatch):
    """The server's own table damaged on disk: a plate with settings is refused with the
    server's failure, and the route that serves the table answers 500 with the same report
    (format 1 from its kept copy, here damaged too)."""
    from penguin_slice import catalog_routes, settings_table
    broken = tmp_path / "table.json"
    broken.write_text("{not a table")
    monkeypatch.setattr(settings_table, "TABLE_PATH", broken)
    monkeypatch.setattr(settings_table, "FORMAT_1_PATH", broken)
    settings_table.load.cache_clear()
    settings_table.load_format_1.cache_clear()
    catalog_routes.served.cache_clear()
    try:
        scene = Scene(tmp_path, monkeypatch)
        with pytest.raises(settings_table.TableUnreadable) as caught:
            scene.read(plate_configuration(overrides={"wall_loops": "3"}))
        report = error_report(caught.value)
        assert_report_shape(report)
        assert (report["code"], report["message"]) == ("slice.profile_unreadable", SERVICE_MESSAGE)
        assert report["detail"].startswith("The slicer could not read its table of settings.\n")
        assert "JSONDecodeError" in report["detail"] and report["where"] == {"stage": "checking"}
        from penguin_slice.web import create_app, slice_worker
        logs = []
        pool = JobPool(slice_worker, executor=mock.Mock(), error_report=error_report)
        client = create_app(tmp_path / "work", pool, start_sweeper=False, log=logs.append).test_client()
        answer = client.get("/settings-table")
        assert answer.status_code == 500
        assert answer.get_json()["code"] == "slice.profile_unreadable"
        assert logs[-1]["event"] == "slice_http_error" and logs[-1]["path"] == "/settings-table"
        assert logs[-1]["error_code"] == "slice.profile_unreadable"
        assert str(broken) in logs[-1]["error_detail"] and "JSONDecodeError" in logs[-1]["error_detail"]
    finally:
        settings_table.load.cache_clear()
        settings_table.load_format_1.cache_clear()
        catalog_routes.served.cache_clear()


PAIR_MEETS = "Box #1 and Box #2 are too close together: the slicer found that their paths would meet"
ANY_MEETS = "Two instances are too close together: the slicer found that their paths would meet"
SUPPORTS_CLAUSE = ", most likely their supports, which need more room between instances."


@pytest.mark.parametrize("mode, supports, message, where, remedy", [
    ("refuse_logged", "off", PAIR_MEETS + ".", {"instance": "Box #1", "other_instance": "Box #2"}, TOO_CLOSE_REMEDY),
    ("refuse_logged", "on", PAIR_MEETS + SUPPORTS_CLAUSE, {"instance": "Box #1", "other_instance": "Box #2"},
     TOO_CLOSE_SUPPORTS_REMEDY),
    ("refuse", "on", ANY_MEETS + SUPPORTS_CLAUSE, {}, TOO_CLOSE_SUPPORTS_REMEDY),
])
def test_orcas_too_close_names_the_pair_from_its_debug_log(mode, supports, message, where, remedy, tmp_path,
                                                           monkeypatch):
    """Orca's -101 for a plate the checks passed: the pair its debug log names (its line
    names the second instance first), the supports as the likely cause when they are on."""
    scene = Scene(tmp_path, monkeypatch)
    install_fake_orca(tmp_path, monkeypatch, mode)
    with pytest.raises(slicer.SliceError) as caught:
        scene.slice(plate_configuration(instances=[TWO[0], dict(TWO[1], x=95.0)],
                                        overrides={"enable_support": "1" if supports == "on" else "0"}))
    report = error_report(caught.value)
    assert_report_shape(report)
    assert (report["code"], report["message"], report["remedy"]) == ("slice.orca_too_close", message, remedy)
    assert report["where"] == dict(where, stage="slicing")
    assert ("orca debug log: paths meet between Box #1 and Box #2" in report["detail"]) is bool(where)


def test_out_of_memory_on_a_plate_of_one_instance_does_not_say_remove_instances(tmp_path, monkeypatch):
    scene = Scene(tmp_path, monkeypatch)
    with pytest.raises(slicer.SliceError) as caught:
        over_the_memory_ceiling(plate_configuration()["instances"])(scene)
    report = error_report(caught.value)
    assert report["code"] == "slice.out_of_memory"
    assert report["remedy"] == "Split the part in CAD into smaller pieces, or simplify it, and slice again."
    assert "action" not in report and "instances" not in report["remedy"]


@pytest.mark.parametrize("code", ["slice.no_layers", "slice.print_empty"])
def test_orcas_reason_for_nothing_to_slice_names_the_only_part(code, tmp_path, monkeypatch):
    _exc, report = produce(code, tmp_path, monkeypatch)
    assert report["where"] == {"part": "Box", "stage": "slicing"}


def test_with_two_parts_orcas_reason_names_none(tmp_path, monkeypatch):
    scene = Scene(tmp_path, monkeypatch)
    scene.upload(box_stl(8, 8, 8))
    install_fake_orca(tmp_path, monkeypatch, "no_layers")
    job = plate_configuration(parts={"box": part_entry("Box", BOX), "peg": part_entry("Peg", box_stl(8, 8, 8))},
                              instances=[TWO[0], dict(TWO[1], ref="peg", x=90.0)])
    with pytest.raises(slicer.SliceError) as caught:
        scene.slice(job)
    assert error_report(caught.value)["where"] == {"stage": "slicing"}


@pytest.mark.parametrize("code, where", [
    ("slice.part_missing", {}),
    # On arrival a part has no name: its refusals name none.
    ("slice.part_unreadable", {}), ("slice.part_too_small", {}), ("slice.part_too_detailed", {}),
    ("slice.part_too_large", {}), ("slice.part_no_volume", {}), ("slice.part_not_binary", {}),
    ("slice.placement_too_close", {"part": "Box", "instance": "Box #1", "other_instance": "Box #2"}),
    ("slice.placement_too_tall", {"part": "Box", "instance": "Box #1"}),
    ("slice.left_off_plate", {"instance": "Box #1"}),
])
def test_where_names_the_part_and_instance(code, where, tmp_path, monkeypatch):
    _exc, report = produce(code, tmp_path, monkeypatch)
    assert {k: v for k, v in report["where"].items() if k != "stage"} == where


def test_parts_missing_from_the_part_store_list_every_one(tmp_path, monkeypatch):
    scene = Scene(tmp_path, monkeypatch)
    with pytest.raises(service_module.PlateConfigurationRefused) as caught:
        parts_gone(scene)
    report = error_report(caught.value)
    assert_report_shape(report)
    assert (report["code"], report["action"], report["retryable"], report["remedy"]) == (
        "slice.part_missing", "refresh_parts", False, "Add the parts again and slice again.")
    assert [m["key"] for m in report["where"]["missing_parts"]] == ["box"]


def test_the_contracts_parts_missing_example_is_what_the_code_produces(tmp_path, monkeypatch):
    example = json.loads((CONTRACTS / "examples" / "error-report-parts-missing.json").read_text())
    missing = example["where"]["missing_parts"]
    assert error_report(service_module.parts_missing(missing)) == example


def test_job_failure_reports_the_failure_that_caused_it(tmp_path):
    with pytest.raises(JobFailure) as caught:
        try:
            slicer.slice_plate(tmp_path / "plate.3mf", slicer.DEFAULT_PROFILES, tmp_path / "out")
        except slicer.SliceError as exc:
            raise JobFailure(exc.message, exc.details) from exc
    report = error_report(caught.value)
    assert report["code"] == "slice.orca_unstartable"
    assert "Permission denied" in report["detail"]


def test_job_failure_without_a_cause_is_unexpected_and_keeps_its_words():
    report = error_report(JobFailure("The worker gave up.", "worker said no"))
    assert (report["code"], report["message"]) == ("slice.unexpected", SERVICE_MESSAGE)
    assert report["detail"] == "The slicer failed unexpectedly.\nJobFailure: The worker gave up.\nworker said no"


def test_mesh_error_with_an_unknown_sentence_is_still_a_part_report():
    from penguin_slice.mesh import MeshError
    report = error_report(MeshError("Something new about a part."))
    assert (report["code"], report["message"], report["where"]) == (
        "slice.part_unreadable", "Something new about a part.", {"stage": "checking"})


def test_unexpected_detail_names_the_exception():
    assert error_report(KeyError("plate"))["detail"] == "The slicer failed unexpectedly.\nKeyError: 'plate'"


def test_an_unexpected_detail_never_grows_without_bound():
    # A bug whose message carries what a caller sent: the detail is cut.
    detail = error_report(KeyError("k" * 300_000))["detail"]
    own = "The slicer failed unexpectedly.\n"
    assert detail.startswith(own + "KeyError: 'kkk") and detail.endswith(" [cut]") and len(detail) <= 2010 + len(own)


def test_queue_full_is_retryable():
    report = error_report(QueueFull())
    assert report["retryable"] is True and report["code"] == "slice.busy"


def test_codes_are_stable_names():
    for code in CODES:
        assert re.fullmatch(r"slice\.[a-z_]+", code), code


def test_reports_never_carry_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("SLICE_TEST_TOKEN", "s3cr3t-value")
    for code in ("slice.orca_unstartable", "slice.orca_too_close", "slice.unexpected", "slice.out_of_memory"):
        _exc, report = produce(code, tmp_path / code, monkeypatch)
        assert "s3cr3t-value" not in json.dumps(report)


def test_contract_example_is_a_report_the_service_produces(tmp_path, monkeypatch):
    """contracts/examples/error-report.json is what the real Orca's empty-layer refusal
    gave for the corpus' slivers_and_lattice part (tests_orca checks it); here every field
    but the message's instance name, the where and the detail must be what the code gives."""
    example = json.loads((CONTRACTS / "examples" / "error-report.json").read_text())
    assert_report_shape(example)
    _exc, report = produce(example["code"], tmp_path, monkeypatch)
    same = ("code", "remedy", "action", "retryable")
    assert {k: report.get(k) for k in same} == {k: example.get(k) for k in same}
    assert example["detail"].splitlines()[:2] == ["orca code -100", "exit code 156"]


def test_the_contracts_example_of_a_failure_of_the_service_is_what_the_code_produces(tmp_path, monkeypatch):
    """contracts/examples/error-report-service.json, slice.orca_killed: the service's words, and
    what went wrong in the detail only. The report equals the file but for the evidence after
    the detail's first line (the stand-in Orca is stopped by SIGTERM, the example's by SIGKILL)."""
    example = json.loads((CONTRACTS / "examples" / "error-report-service.json").read_text())
    _exc, report = produce(example["code"], tmp_path, monkeypatch)
    assert {k: v for k, v in report.items() if k != "detail"} == {k: v for k, v in example.items() if k != "detail"}
    assert report["detail"].splitlines()[0] == example["detail"].splitlines()[0]
