"""The documentation's pictures command without a browser (tests_browser/docs_pictures.py and its scene,
tests_browser/docs_scene.py): the scene's answer to every route it serves and its refusal of any
other, the check of each picture's text refusing every kind of text no picture may show, the size
budget, writing only the pictures whose bytes changed, CHECK=1 writing nothing in the checkout, and
every picture of docs/user/pictures.json reached by a reach of the command's."""
import ast
import json
import shutil
import struct
import subprocess
import urllib.request
import zlib
from pathlib import Path

import pytest

from tests_browser import docs_pictures, docs_scene
from tests_browser.fake_front_server import FakeFrontServer

ROOT = Path(__file__).resolve().parents[3]


# ---- the scene

ROUTES = [
    ("GET", "/api/me", None, lambda b: b["user"]["name"] == "Sam Rivera" and b["groups"][0]["name"] == "Quillmont Makers"),
    ("GET", "/api/configuration?shape=new", None, lambda b: b["name"] == "Quillmont Makers" and b["configuration"]["format"] == 2),
    ("PUT", "/api/configuration", None, None),
    ("GET", "/api/configuration/history", None, lambda b: len(b["entries"]) == 4),
    ("GET", "/api/configuration/history/m4k8q2x7c1v5n9b3z6wt", None, lambda b: b["differences"]["saved"]["by"]["name"] == "Sam Rivera"),
    ("GET", "/api/settings-table?format=2", None, lambda b: b["format"] == 2),
    ("POST", "/api/catalog/entries", b'{"printers": [], "filaments": []}', lambda b: "filaments" in b),
    ("GET", "/api/catalog/offered", None, lambda b: isinstance(b, dict)),
    ("POST", "/api/profiles/check", b"{}", lambda b: b == {"problems": []}),
    ("GET", "/api/filament-values?alias=Generic%20PETG&printer=x&nozzle_flow=standard", None, lambda b: isinstance(b, dict)),
    ("GET", "/api/printers", None, lambda b: [p["name"] for p in b["printers"]] == ["Shop H2S", "Lab P1S"]
     and [c["name"] for c in b["connectors"]] == ["Shop"]),
    ("GET", "/api/printers?slice=5c2e8a1f", None, lambda b: [p["for_plate"]["send_allowed"] for p in b["printers"]] == [True, False]),
    ("GET", "/api/printer", None, lambda b: b["printer"]["name"] == "Shop H2S"),
    ("GET", "/api/printer/mine", None, lambda b: b == {"live": None, "last_print": None}),
    ("GET", f"/api/printer/printers/{docs_scene.H2S['id']}/values", None,
     lambda b: b == {"serial": docs_scene.H2S["serial"], "address": "192.0.2.41", "access_code": docs_scene.H2S["access_code"]}),
    ("POST", "/api/printer/connectors", b"{}", lambda b: b == {"connector": docs_scene.CONNECTOR_ID}),
    ("POST", "/api/printer/printers", b"{}", lambda b: set(b) == {"addition", "printer"}),
    ("POST", "/api/configuration/file-preview", b"{}", lambda b: "PETG" in b["filaments"] and b["profiles"] > 0),
    ("POST", "/api/parts?units=mm", b"solid", lambda b: b["units"] == "mm" and len(b["sha256"]) == 64),
    ("POST", "/api/slices", b"{}", lambda b: b["slice"]["id"] == docs_scene.SLICE_ID),
    ("GET", f"/api/slices/{docs_scene.SLICE_ID}", None, lambda b: b["progress"]["state"] == "done"),
    ("GET", f"/api/slices/{docs_scene.SLICE_ID}/summary", None, lambda b: b["sliced_file"]["file"] == docs_scene.SLICED_NAME),
    ("POST", "/api/reports/failure", b"{}", None),
    ("POST", "/api/reports/drawing", b"{}", None),
]


def _body(method, path, body):
    if method == "PUT":
        return json.dumps({"based_on": None, "save": "a" * 20, "differences": {"format": 2}}).encode()
    return body or b""


@pytest.mark.parametrize("method,path,body,holds", ROUTES, ids=[f"{m} {p}" for m, p, _, _ in ROUTES])
def test_the_scene_answers_each_route_it_serves_from_its_own_data(method, path, body, holds):
    scene = docs_scene.Scene()
    status, content, *_ = scene.answer(method, path, _body(method, path, body))
    assert 200 <= status < 300, (status, content)
    if holds is not None:
        assert holds(content), content
    assert scene.unanswered == []


def test_the_scene_streams_a_slice_and_the_users_print_and_files_the_sliced_file():
    scene = docs_scene.Scene()
    status, stream = scene.answer("GET", f"/api/slices/{docs_scene.SLICE_ID}/events")
    assert status == 200 and '"state": "done"' in "".join(stream.events)
    status, data, headers = scene.answer("GET", f"/api/slices/{docs_scene.SLICE_ID}/file")
    assert data == docs_scene.SLICED_FILE.read_bytes() and docs_scene.SLICED_NAME in headers["Content-Disposition"]
    assert scene.answer("GET", f"/api/printer/deliveries/{docs_scene.DELIVERY_ID}/events") is None
    scene.print_going_on(61)
    status, stream = scene.answer("GET", f"/api/printer/deliveries/{docs_scene.DELIVERY_ID}/events")
    assert '"percent": 61' in "".join(stream.events)
    assert scene.answer("GET", "/api/printer/mine")[1]["live"]["progress"]["percent"] == 61


def test_the_scene_answers_a_one_off_answer_once_then_its_own():
    scene = docs_scene.Scene()
    scene.once("GET", "/api/me", (503, {"code": "front.unexpected"}))
    assert scene.answer("GET", "/api/me")[0] == 503
    assert scene.answer("GET", "/api/me")[0] == 200


@pytest.mark.parametrize("method,path", [
    ("GET", "/api/no-such-route"),
    ("GET", "/api/slices/3f9a1c2b/summary"),                       # a slice the scene never made
    ("GET", "/api/printer/printers/p0000000000000000/values"),     # a printer the scene does not hold
    ("DELETE", "/api/printer/printers/p7e3a9c1d5f20b846"),
    ("POST", "/api/onshape/parts"),
])
def test_the_scene_refuses_any_other_request_and_records_it(method, path):
    scene = docs_scene.Scene()
    assert scene.answer(method, path) is None
    assert scene.unanswered == [f"{method} {path}"]


def test_attached_to_the_fake_front_server_the_scene_answers_every_api_request_and_refuses_the_rest(tmp_path):
    (tmp_path / "index.html").write_text("<html>__PENGUINSLICER_VERSION__</html>")
    scene = docs_scene.Scene()
    with docs_scene.attach(FakeFrontServer(tmp_path, printer=True), scene) as server:
        with urllib.request.urlopen(server.url + "api/me") as answer:
            assert json.load(answer)["user"]["name"] == "Sam Rivera"      # not the fake's own example
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(server.url + "api/printer/pairing")
        assert refused.value.code == 404
        with urllib.request.urlopen(server.url) as page:                 # the page itself, from the fake
            assert page.read().startswith(b"<html>")
        scene.stop()
    assert scene.unanswered == ["GET /api/printer/pairing"]


# ---- the check of each picture's text

def faults_of(*texts):
    return docs_pictures.text_faults(list(texts), docs_scene.Scene())


@pytest.mark.parametrize("text,rule", [
    ("Ask your student to pair it", "a word never used"),
    ("The Team's printers", "a word never used"),
    ("FRC parts", "a word never used"),
    ("6238 bracket", "a word never used"),
    ("The printer can't be reached", "a word never used"),
    ("Ask an administrator to pair it", "a word never used"),
    ("Run it on a computer next to the printer", "a word never used"),
    ("Choose a group", "a word never used"),
    ("Address 192.168.1.41", "an IPv4 address outside the documentation ranges"),
    ("10.0.0.7", "an IPv4 address outside the documentation ranges"),
    ("Paired by Jo Park", "a name the scene does not hold"),
    ("Alex's house", "a name the scene does not hold"),
    ("Garage P2S", "a name the scene does not hold"),
    ("Serial 0938FE000000001", "a serial number the scene does not hold"),
    ("01P00A00004F2A", "a serial number the scene does not hold"),
    ("01p00a00004f2a", "a serial number the scene does not hold"),
    ("Serial 093800000000017", "a serial number the scene does not hold"),
    ("popcorn penguins", "a name the scene does not hold"),
    ("Mail sam@example.org", "an email address"),
    ("Saved in /home/someone/printer-connector", "a path of a computer's folders"),
    ("Saved in /Users/someone/Printer Connector", "a path of a computer's folders"),
    ("At fe80::1c2a:3bff:fe4d:12", "an IPv6 address"),
    ("Open popcornpenguins.com", "a host name other than PenguinSlicer's own"),
    ("Runs on printers.example.net", "a host name other than PenguinSlicer's own"),
], ids=lambda v: v if isinstance(v, str) and len(v) < 40 else None)
def test_the_picture_check_refuses_each_planted_text_naming_it(text, rule):
    [fault] = faults_of("Shop H2S is free", text)
    assert text in fault or fault.split(": ")[0] in text
    assert rule in fault


def test_the_picture_check_refuses_a_forbidden_text_in_a_label_as_in_the_visible_text():
    assert len(faults_of("Printers", "Popcorn Penguins")) == 1


def test_orcas_own_explanation_of_a_setting_is_taken_out_before_the_check_and_nothing_else_is():
    orca = docs_pictures.orca_words()
    [explanation] = [w for w in orca if "can't" in w.lower() or "don't" in w.lower()][:1]
    scene = docs_scene.Scene()
    assert docs_pictures.text_faults([explanation, explanation + " Also on the Settings step."], scene, orca) == []
    [fault] = docs_pictures.text_faults([explanation + " You can't."], scene, orca)
    assert "a word never used: can't" in fault


def test_the_page_texts_read_include_the_panels_own_tooltips_labels_placeholders_and_values():
    for name in ("title", "data-tip", "aria-label", "placeholder"):
        assert f'"{name}"' in docs_pictures.PAGE_TEXTS
    assert "innerText" in docs_pictures.PAGE_TEXTS and "el.value" in docs_pictures.PAGE_TEXTS


def test_the_picture_check_passes_every_name_address_and_serial_of_the_scene():
    scene = docs_scene.Scene()
    texts = sorted(scene.names()) + sorted(docs_scene.SERIALS) + sorted(docs_scene.ADDRESSES) + [
        "Sam Rivera · Quillmont Makers", "Onshape group", "Printed 3 instances of bracket and pulley on Shop H2S.",
        "Orca Slicer 2.4.2", "0.6 mm High Flow", "PETG · Structural", "Saved at 10:30",
        "https://penguinslicer.popcornpenguins.com/connector.py", "Layer 13 of 13 · 12:05"]
    assert docs_pictures.text_faults(texts, scene) == []


def test_the_names_the_check_refuses_come_from_the_examples_and_fakes_but_never_the_scenes():
    foreign = docs_pictures.foreign_names()
    assert {"6238 (Popcorn Penguins)", "FRC 1678", "Alex's house", "Garage P2S", "0938FE000000001"} <= foreign
    assert not foreign & docs_scene.Scene().names()


def test_taking_a_picture_checks_every_text_its_page_shows(monkeypatch):
    """take() as the command calls it, its browser, page and panel stood in for: the texts the page
    gives are checked, so a picture whose page shows a planted text comes back with its fault."""
    planted = "Paired by Jo Park"

    class Page:
        def set_default_timeout(self, ms): pass
        def on(self, event, handler): pass
        def evaluate(self, script):
            return ["Shop H2S is free", planted] if script == docs_pictures.PAGE_TEXTS else True
        def screenshot(self, **options): return b"picture"

    class Context:
        def new_page(self): return Page()
        def close(self): pass

    class Browser:
        def new_context(self, **options): return Context()

    class Server:
        def __init__(self, dist, printer): pass
        def __enter__(self): return self
        def __exit__(self, *exc): return False

    class Panel:
        def __init__(self, page, server, scene, width, height):
            self.problems, self.clip = [], None

    monkeypatch.setattr(docs_pictures, "_browser_modules", lambda: (None, None, None, Server))
    monkeypatch.setattr(docs_scene, "attach", lambda server, scene: server)
    monkeypatch.setattr(docs_pictures, "Panel", Panel)
    monkeypatch.setattr(docs_pictures, "crop", lambda page, clip: {})
    monkeypatch.setitem(docs_pictures.REACHES, "planted", lambda scene, open_page: open_page())
    data, faults = docs_pictures.take(Browser(), {"name": "planted", "reach": "planted", "width": 480})
    assert data == b"picture"
    assert [f for f in faults if planted in f and "a name the scene does not hold" in f], faults


# ---- the size budget

def test_the_budget_refuses_a_picture_over_300_kb_and_all_of_them_over_8_mb():
    assert docs_pictures.budget_faults({"a": 300_000, "b": 1000}) == []
    [one] = docs_pictures.budget_faults({"a": 300_001, "b": 1000})
    assert one.startswith("a: ") and "300001 bytes" in one and "300000" in one
    many = {f"p{i}": 290_000 for i in range(28)}                   # 8,120,000 bytes in all
    [all_] = docs_pictures.budget_faults(many)
    assert "8120000 bytes" in all_ and "8000000" in all_


# ---- writing the pictures

def png(width, height, shade=0):
    """A small grey PNG of `width` by `height`."""
    raw = b"".join(b"\x00" + bytes([shade]) * width for _ in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def snapshot(folder):
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(folder.iterdir())}


def test_only_the_pictures_whose_bytes_changed_are_written_with_the_manifest(tmp_path):
    (tmp_path / "same.png").write_bytes(png(4, 2))
    (tmp_path / "other.png").write_bytes(png(4, 2, 9))
    before = snapshot(tmp_path)
    outcome = docs_pictures.write_pictures({"same.png": png(4, 2), "other.png": png(6, 3)}, tmp_path,
                                           check=False, source_hash="abc")
    assert outcome.written == ["other.png"]
    after = snapshot(tmp_path)
    assert after["same.png"] == before["same.png"]
    assert after["other.png"][0] == png(6, 3)
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["pictures"]["other"] == {"bytes": len(png(6, 3)), "pixels": [6, 3],
                                             "sha256": docs_pictures.sha256(png(6, 3)), "wizard_src": "abc"}
    assert set(manifest["pictures"]) == {"same", "other"}


def rgb_png(width, height, pixel, filter_kind=0, odd=None):
    """A small RGB PNG of one colour, its rows under one PNG filter; `odd`, (x, y, pixel), one
    pixel of another colour."""
    rows = []
    for y in range(height):
        row = bytearray(bytes(pixel) * width)
        if odd and odd[1] == y:
            row[odd[0] * 3:odd[0] * 3 + 3] = bytes(odd[2])
        if filter_kind == 1:                 # Sub: each byte less the one a pixel before
            row = bytearray((row[i] - (row[i - 3] if i >= 3 else 0)) & 255 for i in range(len(row)))
        rows.append(bytes(row))
    raw = b"".join(bytes([filter_kind]) + row for row in rows)
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def test_a_picture_a_level_apart_is_the_same_picture_and_a_changed_one_is_not(tmp_path):
    """Chromium draws a blurred shadow a level apart from one take to the next on a loaded machine:
    that is no change, so CHECK=1 names only pictures that show something else, the same every run."""
    shown = rgb_png(8, 4, (245, 247, 249))                               # 32 pixels
    assert docs_pictures.same_picture(shown, rgb_png(8, 4, (246, 248, 250), filter_kind=1))
    # an anti-aliased corner: one pixel 12 levels apart is still the same picture
    assert docs_pictures.same_picture(shown, rgb_png(8, 4, (245, 247, 249), odd=(7, 2, (233, 247, 249))))
    assert not docs_pictures.same_picture(shown, rgb_png(8, 4, (200, 247, 249)))
    assert not docs_pictures.same_picture(shown, rgb_png(8, 5, (245, 247, 249)))
    (tmp_path / "noise.png").write_bytes(shown)
    (tmp_path / "stale.png").write_bytes(shown)
    outcome = docs_pictures.write_pictures({"noise.png": rgb_png(8, 4, (246, 248, 250)), "stale.png": rgb_png(8, 4, (20, 20, 20))},
                                           tmp_path, check=False, source_hash="abc")
    assert outcome.written == ["stale.png"]
    assert (tmp_path / "noise.png").read_bytes() == shown


def test_check_writes_nothing_in_the_checkout_and_names_the_pictures_that_differ(tmp_path):
    checkout = tmp_path / "pictures"
    checkout.mkdir()
    (checkout / "same.png").write_bytes(png(4, 2))
    (checkout / "other.png").write_bytes(png(4, 2, 9))
    before = snapshot(checkout)
    outcome = docs_pictures.write_pictures({"same.png": png(4, 2), "other.png": png(6, 3), "new.png": png(2, 2)},
                                           checkout, check=True, source_hash="abc")
    try:
        assert snapshot(checkout) == before
        assert outcome.differ == ["new.png", "other.png"]
        assert checkout not in outcome.folder.parents and outcome.folder != checkout
        assert (outcome.folder / "other.png").read_bytes() == png(6, 3)
    finally:
        shutil.rmtree(outcome.folder)    # the command's scratch folder, made outside tmp_path


def test_the_source_hash_changes_with_any_file_of_the_wizards_source(tmp_path):
    (tmp_path / "a.js").write_text("one")
    first = docs_pictures.source_hash(tmp_path)
    (tmp_path / "a.js").write_text("two")
    assert docs_pictures.source_hash(tmp_path) != first


def test_the_make_target_builds_then_runs_the_command_with_check_and_only():
    shown = subprocess.run(["make", "--no-print-directory", "-s", "-n", "-C", str(ROOT / "wizard"), "docs-pictures",
                            "CHECK=1", "ONLY=header parts-rows"], capture_output=True, text=True, check=True, timeout=30).stdout
    build, command = [line for line in shown.splitlines() if line.strip()]
    assert build.endswith("build.py")
    assert command.startswith('CHECK="1" ONLY="header parts-rows" ') and command.endswith("tests_browser/docs_pictures.py")


# ---- the list of pictures and their reaches

def test_every_picture_of_the_list_names_a_reach_of_the_command_and_every_reach_is_used():
    pictures = json.loads((ROOT / "docs" / "user" / "pictures.json").read_text())["pictures"]
    reaches = {p["reach"] for p in pictures}
    assert all(p["reach"] in docs_pictures.REACHES for p in pictures), [p["name"] for p in pictures if p["reach"] not in docs_pictures.REACHES]
    assert set(docs_pictures.REACHES) == reaches


def test_the_reaches_never_use_the_look_targets_recorded_as_broken():
    tree = ast.parse(Path(docs_pictures.__file__).read_text())
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
        {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    broken = {f"tests_browser.{m}" for m in ("look_preview_step", "look_final_fixes", "look_settings_step", "look_panel_feedback")}
    assert not imported & broken
