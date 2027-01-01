#!/usr/bin/env python3
"""The documentation's pictures command (make -C wizard docs-pictures): each picture of
docs/user/pictures.json taken of the built wizard (wizard/dist/) in Chromium, served by the fake front
server with the scene in front of it (tests_browser/docs_scene.py), and written to
front/src/penguin_front/docs_pages/assets/pictures/<name>.png with the manifest manifest.json beside
them.

- Each picture is taken at its width from pictures.json at twice the pixel density, cropped to the
  panel (or to the elements its reach names) and to at most MAX_HEIGHT CSS pixels, on the scene's
  fixed clock and time zone.
- Before a picture is kept, every text of the page is read (the visible text and every title,
  aria-label, placeholder and value) and the picture is refused, naming the text, for a word the
  documentation never uses, an IPv4 address outside the documentation ranges, a name (in any case)
  or serial number (in any case, or of figures only) the scene does not hold, an email address, a
  host name other than PenguinSlicer's own, a home folder's path or an IPv6 address
  (`text_faults`). A request the scene does not answer, or an error
  of the page, refuses the picture too.
- A picture over MAX_PICTURE_BYTES, or all of them over MAX_ALL_BYTES, is refused (`budget_faults`).
- Only a picture that shows something else is written (`write_pictures`): bytes that differ with
  at most PIXELS_PAST_TOLERANCE pixels more than PIXEL_TOLERANCE apart in a channel are the same
  picture (`same_picture`),
  since Chromium draws a blurred shadow a level apart from take to take on a loaded machine; the manifest gives each picture's
  size, pixel size, SHA-256 and the hash of wizard/src it was taken from.
- CHECK=1 takes every picture into a scratch folder, prints the names that differ from the committed
  ones and writes nothing in the checkout. Another machine or browser draws every picture slightly
  differently, so it runs in the agent container with the pinned Chromium.
- ONLY="<name> <name>" takes only those pictures.

Each picture's `reach` in pictures.json names its function in REACHES, which puts the scene in the
picture's state, opens the page and brings it to the screen. It is not a test: it passes or fails
nothing but the pictures, each step waits on an event and never on a duration, and it reaches
nothing outside the machine.

Usage: DISPLAY=:99 make -C wizard docs-pictures [CHECK=1] [ONLY="header parts-rows"]
"""
import collections
import datetime
import hashlib
import ipaddress
import json
import os
import re
import struct
import sys
import tempfile
import time
import zlib
from pathlib import Path

WIZARD = Path(__file__).resolve().parent.parent
if str(WIZARD) not in sys.path:
    sys.path.insert(0, str(WIZARD))
ROOT = WIZARD.parent
sys.path.insert(0, str(ROOT / "contracts" / "scripts"))

from check_docs import NEVER_USED_RE  # noqa: E402  the documentation check's rule 1, never copied
from check_user_words import CONTRACTION_RE, GROUP_RE, NOT_THE_CONNECTORS_WORDS_RE, RETIRED_PHRASES_RE  # noqa: E402

from tests_browser import docs_scene, slicer_presets  # noqa: E402

PICTURES_JSON = ROOT / "docs" / "user" / "pictures.json"
PICTURES_DIR = ROOT / "front" / "src" / "penguin_front" / "docs_pages" / "assets" / "pictures"
MANIFEST = "manifest.json"
#: Each picture at most this many bytes, all of them together at most MAX_ALL_BYTES.
MAX_PICTURE_BYTES = 300_000
MAX_ALL_BYTES = 8_000_000
#: The pixel density pictures are taken at, and the tallest crop in CSS pixels.
DENSITY = 2
MAX_HEIGHT = 900
#: The window's height a picture is taken in, unless its reach opens the page taller or shorter.
HEIGHT = 640
#: A hang guard on each wait for an event, never a measure of speed; DOCS_PICTURES_HANG_GUARD_S
#: shortens it while a reach is being written.
HANG_GUARD_S = float(os.environ.get("DOCS_PICTURES_HANG_GUARD_S") or 60)
DOCUMENTATION_RANGES = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]

# ---- the check of each picture's text

_IPV4_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")
#: A serial number's form: 12 to 16 upper-case letters and figures, at least one of each; a
#: release's version (20261127T221405Z) is not one.
_SERIAL_RE = re.compile(r"\b(?=[0-9A-Z]*\d)(?=[0-9A-Z]*[A-Z])[0-9A-Z]{12,16}\b")
_VERSION_RE = re.compile(r"\d{8}T\d{6}Z")
#: The same, in lower case or of figures only (a serial typed by hand, or another maker's form).
_SERIAL_OTHER_RE = re.compile(r"\b(?:(?=[0-9a-z]*\d)(?=[0-9a-z]*[a-z])[0-9a-z]{12,16}|\d{12,16})\b")
#: An email address, a host name, a home folder's path and an IPv6 address: nothing of the scene's
#: is any of them, but the product's own address.
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_HOST_RE = re.compile(r"(?<![\w@.-])(?:[a-z0-9-]+\.)+(?:com|org|net|io|dev|app|edu|local|lan|internal|co|uk|de)\b",
                      re.IGNORECASE)
OWN_HOSTS = {"penguinslicer.popcornpenguins.com"}
_PATH_RE = re.compile(r"(?:/home/|/Users/|/root/|[A-Za-z]:\\Users\\)[^\s]*")
#: Eight groups, or fewer with "::"; a time of day ("10:05:30") is neither.
_IPV6_RE = re.compile(r"(?<![\w:])(?=[0-9a-f:]*::|(?:[0-9a-f]{1,4}:){7})[0-9a-f]{0,4}(?::[0-9a-f]{0,4}){2,7}(?![\w:])",
                      re.IGNORECASE)
#: The keys under which the examples and fakes hold a person's, an Onshape group's, a printer's or a
#: printer connector's name: `name` inside these, and inside any key ending `_by`.
_NAMED_BY = {"user", "groups", "sender", "by", "connectors", "printer_connector", "additions", "removed",
             "printers", "printer", "target"}
#: Names the examples and fakes hold outside such keys, which no picture may show either.
_KNOWN_FOREIGN = {"6238 (Popcorn Penguins)", "Popcorn Penguins", "FRC 1678"}


def _walk(value, parent, names, serials):
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str):
                if key == "name" and (parent in _NAMED_BY or (parent or "").endswith("_by")) \
                        and not item.startswith("Bambu Lab ") and item != "PenguinSlicer":
                    names.add(item)
                elif key == "serial":
                    serials.add(item)
            _walk(item, key, names, serials)
    elif isinstance(value, list):
        for item in value:
            _walk(item, parent, names, serials)


def _foreign(root):
    names, serials = set(_KNOWN_FOREIGN), set()
    for folder in (root / "contracts" / "examples", root / "wizard" / "tests" / "fakes"):
        for path in sorted(folder.rglob("*.json")):
            try:
                _walk(json.loads(path.read_text(encoding="utf-8")), None, names, serials)
            except ValueError:
                continue
    held = docs_scene.Scene().names()
    return names - held, serials - docs_scene.SERIALS


_FOREIGN_CACHE = {}


def _foreign_cached():
    if "it" not in _FOREIGN_CACHE:
        _FOREIGN_CACHE["it"] = _foreign(ROOT)
    return _FOREIGN_CACHE["it"]


def foreign_names(root=ROOT):
    """Every name and serial number the contract examples and the fakes hold that the scene does
    not: what a picture would show if a fake's answer reached it."""
    names, serials = _foreign(root) if root != ROOT else _foreign_cached()
    return names | serials


def _whole(text, word):
    """Whether `word` stands in `text` as a whole, whatever its case ("popcorn penguins" too)."""
    return re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.IGNORECASE) is not None


def orca_words():
    """Orca's own words the panel shows: each setting's explanation in the table of settings, the
    tooltip of its label in advanced settings. They are Orca's, as written, and are taken out of a
    text before it is checked, as the documentation check leaves Orca's words after "Orca Slicer:"
    unread; longest first, so that no shorter one cuts a longer one."""
    table = docs_scene.settings_table()
    found = {s.get("explanation") or "" for s in table["settings"] + table.get("filament_settings", [])}
    return sorted((w for w in found if w.strip()), key=len, reverse=True)


def text_faults(texts, scene, orca=()):
    """Each fault of the texts read on a picture's page, as '<text>: <rule>: <what>', one per text
    and rule: a word never used, an IPv4 address outside the documentation ranges, a name or a
    serial number the scene does not hold. Each of Orca's own words in `orca` is taken out of a
    text first (`orca_words`)."""
    names, serials = _foreign_cached()
    names = names - scene.names()
    faults = []
    for original in dict.fromkeys(t for t in texts if t and t.strip()):
        text = original
        for words in orca:
            if words in text:
                text = text.replace(words, " ")
        shown = original if len(original) <= 120 else None
        found = []
        for rule, pattern in (("a word never used", NEVER_USED_RE), ("a word never used", CONTRACTION_RE),
                              ("a word never used", RETIRED_PHRASES_RE),
                              ("a word never used", NOT_THE_CONNECTORS_WORDS_RE), ("a word never used", GROUP_RE)):
            hit = pattern.search(text)
            if hit and rule not in [r for r, _ in found]:
                found.append((rule, hit.group(0)))
        for address in _IPV4_RE.findall(text):
            try:
                ip = ipaddress.ip_address(address)
            except ValueError:
                continue
            if not any(ip in net for net in DOCUMENTATION_RANGES):
                found.append(("an IPv4 address outside the documentation ranges", address))
                break
        named = sorted(n for n in names if _whole(text, n))
        if named:
            found.append(("a name the scene does not hold", named[0]))
        plain = _VERSION_RE.sub("", text)
        held = {s.lower() for s in docs_scene.SERIALS}
        serial = [s for s in _SERIAL_RE.findall(plain) if s not in docs_scene.SERIALS] + \
            [s for s in _SERIAL_OTHER_RE.findall(plain) if s.lower() not in held] + \
            sorted(s for s in serials if s.lower() in plain.lower())
        if serial:
            found.append(("a serial number the scene does not hold", serial[0]))
        for rule, pattern in (("an email address", _EMAIL_RE), ("a path of a computer's folders", _PATH_RE),
                              ("an IPv6 address", _IPV6_RE)):
            hit = pattern.search(text)
            if hit:
                found.append((rule, hit.group(0)))
        if not _EMAIL_RE.search(text):
            host = [h.group(0) for h in _HOST_RE.finditer(text) if h.group(0).lower() not in OWN_HOSTS]
            if host:
                found.append(("a host name other than PenguinSlicer's own", host[0]))
        for rule, what in found:
            if shown is None:
                at = text.find(what)
                shown = "…" + text[max(0, at - 40):at + len(what) + 40].strip() + "…"
            faults.append(f"{shown!r}: {rule}: {what}")
    return faults


def budget_faults(sizes):
    """Each picture over MAX_PICTURE_BYTES, and all of them over MAX_ALL_BYTES: `sizes` maps a
    picture's name to its bytes."""
    faults = [f"{name}: {size} bytes, over the budget of {MAX_PICTURE_BYTES} bytes a picture"
              for name, size in sorted(sizes.items()) if size > MAX_PICTURE_BYTES]
    total = sum(sizes.values())
    if total > MAX_ALL_BYTES:
        faults.append(f"all pictures: {total} bytes, over the budget of {MAX_ALL_BYTES} bytes in all")
    return faults


# ---- writing

def sha256(data):
    return hashlib.sha256(data).hexdigest()


def png_size(data):
    """A PNG's width and height in pixels, from its header."""
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("not a PNG")
    return list(struct.unpack(">II", data[16:24]))


def source_hash(folder=WIZARD / "src"):
    """The hash of every file of the wizard's source, by relative path and bytes."""
    digest = hashlib.sha256()
    for path in sorted(p for p in Path(folder).rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


#: Two takes of one unchanged screen differ by at most this much in any colour channel. Chromium
#: rasterises a blurred shadow a level apart from one take to the next on a loaded machine (seen:
#: change-details.png, 1,830 pixels of the change details' shadow one level apart, under a load of
#: 14; the review of the whole build met the same on six pictures under a load of 5 to 8), so bytes
#: alone named a different set of pictures each run. An anti-aliased corner can move one pixel
#: further (seen: parts-empty.png, one pixel of the drop area's dashed corner 12 levels apart), so
#: up to PIXELS_PAST_TOLERANCE pixels may pass the tolerance. A changed screen moves hundreds of
#: pixels by tens to hundreds of levels: one figure of text at twice the density is about 300 pixels.
PIXEL_TOLERANCE = 8
PIXELS_PAST_TOLERANCE = 16
_CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}


def png_pixels(data):
    """(width, height, channels, rows) of an 8-bit, non-interlaced PNG, each row its unfiltered
    bytes; ValueError for any other PNG."""
    width, height = png_size(data)
    depth, kind, interlace = data[24], data[25], data[28]
    if depth != 8 or kind not in _CHANNELS or interlace:
        raise ValueError("not an 8-bit, non-interlaced grey or RGB(A) PNG")
    at, idat = 8, bytearray()
    while at < len(data):
        length, chunk = struct.unpack(">I4s", data[at:at + 8])
        if chunk == b"IDAT":
            idat += data[at + 8:at + 8 + length]
        at += 12 + length
    raw, bpp = zlib.decompress(bytes(idat)), _CHANNELS[kind]
    stride, rows, prev, i = width * bpp, [], bytearray(width * bpp), 0
    for _ in range(height):
        kind_of_filter, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if kind_of_filter == 2:
            line = bytearray((x + y) & 255 for x, y in zip(line, prev))
        elif kind_of_filter:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
                if kind_of_filter == 1:
                    line[x] = (line[x] + a) & 255
                elif kind_of_filter == 3:
                    line[x] = (line[x] + (a + b) // 2) & 255
                else:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    return width, height, bpp, rows


def same_picture(old, new):
    """Whether two takes show the same screen: the same bytes, or the same size and kind with at
    most PIXELS_PAST_TOLERANCE pixels having a colour channel more than PIXEL_TOLERANCE apart."""
    if old == new:
        return True
    try:
        a, b = png_pixels(old), png_pixels(new)
    except ValueError:
        return False
    if a[:3] != b[:3]:
        return False
    channels, past = a[2], 0
    for ra, rb in zip(a[3], b[3]):
        if ra == rb:
            continue
        past += len({i // channels for i, (x, y) in enumerate(zip(ra, rb)) if abs(x - y) > PIXEL_TOLERANCE})
        if past > PIXELS_PAST_TOLERANCE:
            return False
    return True


Outcome = collections.namedtuple("Outcome", "written differ folder")


def write_pictures(taken, folder, check, source_hash):
    """Writes `taken` (a file name: its bytes) into `folder`, only the pictures that show something
    else than the file there (`same_picture`), then the manifest; or with `check`, into a new
    scratch folder, naming those pictures and writing nothing in `folder`."""
    folder = Path(folder)
    differ = sorted(name for name, data in taken.items()
                    if not (folder / name).is_file() or not same_picture((folder / name).read_bytes(), data))
    if check:
        scratch = Path(tempfile.mkdtemp(prefix="docs-pictures-check-"))
        for name, data in taken.items():
            (scratch / name).write_bytes(data)
        return Outcome([], differ, scratch)
    for name in differ:
        (folder / name).write_bytes(taken[name])
    before = {}
    if (folder / MANIFEST).is_file():
        before = json.loads((folder / MANIFEST).read_text(encoding="utf-8")).get("pictures", {})
    pictures = {}
    for path in sorted(folder.glob("*.png")):
        data = path.read_bytes()
        entry = {"bytes": len(data), "pixels": png_size(data), "sha256": sha256(data)}
        old = before.get(path.stem, {})
        entry["wizard_src"] = source_hash if path.name in taken else (
            old.get("wizard_src") if old.get("sha256") == entry["sha256"] else None)
        pictures[path.stem] = entry
    text = json.dumps({"about": "Each documentation picture's size in bytes, its size in pixels, its SHA-256 and "
                                "the hash of wizard/src it was taken from (null for a picture not taken by the "
                                "pictures command). Written by make -C wizard docs-pictures.",
                       "pictures": pictures}, indent=1, sort_keys=True) + "\n"
    if not (folder / MANIFEST).is_file() or (folder / MANIFEST).read_text(encoding="utf-8") != text:
        (folder / MANIFEST).write_text(text, encoding="utf-8")
    return Outcome(differ, differ, folder)


# ---- the page

def _browser_modules():
    from tests_browser.conftest import DIST, Wizard, main_module
    from tests_browser.fake_front_server import FakeFrontServer
    return DIST, Wizard, main_module, FakeFrontServer


#: The attributes whose text a person can see: a tooltip (the panel turns each `title` into its own
#: tooltip's `data-tip`, panel/tooltips.js), a label read aloud, a field's placeholder.
TEXT_ATTRIBUTES = ("title", "data-tip", "aria-label", "placeholder")
PAGE_TEXTS = """() => {
  const out = [document.body.innerText];
  for (const el of document.body.querySelectorAll('*')) {
    for (const name of %s) {""" % json.dumps(list(TEXT_ATTRIBUTES)) + """
      const v = el.getAttribute(name);
      if (v) out.push(v);
    }
    if ((el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement || el instanceof HTMLSelectElement) && el.value)
      out.push(el.value);
  }
  return out;
}"""


class Panel:
    """The page open on the scene at a width, the clock fixed at the scene's NOW: a Wizard of the
    browser suite (its run, until and set), opened here so that the clock is the scene's."""

    def __init__(self, page, server, scene, width, height=HEIGHT):
        DIST, Wizard, main_module, _ = _browser_modules()
        self.page, self.server, self.scene = page, server, scene
        self.problems = []
        self.clip = None                    # the selectors a picture is cropped to; the panel when None
        page.on("pageerror", lambda e: self.problems.append(str(e)))
        from tests_browser.conftest import FETCHES_IN_FLIGHT, FETCHES_IN_FLIGHT_NAME, OPENING_MS, SITE_BAR_H
        page.add_init_script("Math.random = () => 0.5;")
        page.add_init_script(FETCHES_IN_FLIGHT)
        # stopped from before the page loads, and moved to NOW once it has opened, as the browser
        # suite's Wizard does: no request of the opening grows old however long it takes
        page.clock.install(time=docs_scene.NOW - datetime.timedelta(minutes=10))
        page.clock.pause_at(docs_scene.NOW - datetime.timedelta(milliseconds=OPENING_MS))
        page.set_viewport_size({"width": width, "height": height + SITE_BAR_H})
        page.goto(server.url + "app")
        page.wait_for_selector('html[data-started="true"]', state="attached")
        page.wait_for_selector('html[data-opened="true"]', state="attached")
        self.main = main_module()
        self._wizard = Wizard.__new__(Wizard)
        self._wizard.page, self._wizard.server, self._wizard.main = page, server, self.main
        self._wizard.problems = self.problems
        self._wizard.fake_clock = True
        # this command's waits have its hang guard, those of the suite none
        self._wizard.answered = lambda: self.until(f"return window.{FETCHES_IN_FLIGHT_NAME} === 0;")
        self._wizard.move(OPENING_MS)
        self._wizard.answered()

    def run(self, body, arg=None):
        return self._wizard.run(body, arg)

    def until(self, condition, arg=None):
        return self._wizard.until(condition, arg, HANG_GUARD_S)

    def set(self, patch):
        self.run("wizard.store.set(arg);", patch)


def crop(page, selectors):
    """The clip of a picture: the panel, or the union of `selectors`' boxes inside it, at most
    MAX_HEIGHT tall."""
    panel = page.locator("#wizard").bounding_box()
    if not selectors:
        return {"x": panel["x"], "y": panel["y"], "width": panel["width"], "height": min(panel["height"], MAX_HEIGHT)}
    boxes = [b for b in (page.locator(s).first.bounding_box() for s in selectors) if b]
    if not boxes:
        raise AssertionError(f"none of {selectors} is on the page")
    top = max(panel["y"], min(b["y"] for b in boxes))
    bottom = min(panel["y"] + panel["height"], max(b["y"] + b["height"] for b in boxes))
    return {"x": panel["x"], "y": top, "width": panel["width"], "height": min(bottom - top, MAX_HEIGHT)}


def take(browser, picture):
    """(the picture's PNG bytes or None, its faults)."""
    DIST, _, _, FakeFrontServer = _browser_modules()
    scene = docs_scene.Scene()
    server = docs_scene.attach(FakeFrontServer(DIST, printer=True), scene)
    faults = []
    with server:
        context = browser.new_context(device_scale_factor=DENSITY, timezone_id=docs_scene.TIME_ZONE, locale="en-US",
                                      viewport={"width": picture["width"], "height": HEIGHT})
        try:
            page = context.new_page()
            page.set_default_timeout(HANG_GUARD_S * 1000)
            page.on("filechooser", lambda chooser: None)
            opened = []

            def open_page(width=picture["width"], height=HEIGHT):
                panel = Panel(page, server, scene, width, height)
                opened.append(panel)
                return panel

            try:
                REACHES[picture["reach"]](scene, open_page)
            except Exception as e:  # noqa: BLE001  the picture is refused, naming why; the others go on
                first = str(e).strip().splitlines()[0] if str(e).strip() else ""
                if os.environ.get("DOCS_PICTURES_FAILED"):
                    # where a reach being written stopped: the page as it was, in that folder
                    page.screenshot(path=str(Path(os.environ["DOCS_PICTURES_FAILED"]) / f"{picture['name']}-failed.png"))
                return None, [f"its reach {picture['reach']} failed: {type(e).__name__}: {first}"]
            panel = opened[-1]
            page.evaluate("document.fonts.ready.then(() => true)")
            if "orca" not in _FOREIGN_CACHE:
                _FOREIGN_CACHE["orca"] = orca_words()
            faults += text_faults(page.evaluate(PAGE_TEXTS), scene, _FOREIGN_CACHE["orca"])
            faults += [f"the scene does not answer {r}" for r in scene.unanswered]
            faults += [f"the page's error: {p}" for p in panel.problems]
            data = page.screenshot(clip=crop(page, panel.clip), animations="disabled", caret="hide")
        finally:
            scene.stop()
            context.close()
    if len(data) > MAX_PICTURE_BYTES:
        faults += budget_faults({picture["name"]: len(data)})
    return data, faults


# ---- the reaches: each puts the scene in its picture's state, opens the page with `open_page()`
# and brings it to the screen; a picture cropped to some elements sets the panel's `clip`.

def parts(scene, *names):
    """The parts the user chooses on the Parts step: (file name, bytes) of the scene's parts."""
    return [(f"{n}.stl", docs_scene.PARTS[n].read_bytes()) for n in names]


def choose(panel, files):
    panel.page.set_input_files("#f-upload", [{"name": n, "mimeType": "application/octet-stream", "buffer": b}
                                             for n, b in files])


def rows_settled(panel, count):
    panel.until(f"return wizard.parts.rows().length === {count} && wizard.parts.rows().every((r) => !r.arriving && r.drawn) "
                f"&& document.querySelectorAll('#parts-list canvas.thumb').length === {count};")


def reach_parts_empty(scene, open_page):
    panel = open_page()
    panel.page.wait_for_selector("#upload-units")


def reach_header(scene, open_page):
    panel = open_page()
    panel.page.wait_for_selector("#config-open")
    panel.clip = ["#wiz-header"]


def reach_help_overlay(scene, open_page):
    panel = open_page()
    panel.page.wait_for_selector("#upload-units")
    panel.page.click("#screen-help-open")
    panel.until("const d = document.getElementById('screen-help'); "
                "return d.open && document.getElementById('screen-help-title').textContent !== '';")


def frames(panel, count=4):
    """Lets the page draw `count` frames on its paused clock (16 ms each)."""
    for _ in range(count):
        panel.page.clock.run_for(16)


def with_parts(panel, quantity_of_bracket=1):
    """bracket and pulley chosen on the Parts step in millimetres, both arrived and drawn."""
    panel.page.check("#upload-units input[value=mm]")
    choose(panel, parts(panel.scene, "bracket", "pulley"))
    rows_settled(panel, 2)
    if quantity_of_bracket != 1:
        panel.run("const r = wizard.parts.rows().find((x) => x.name === 'bracket'); wizard.parts.setQuantity(r.key, arg);",
                  quantity_of_bracket)
        panel.until(f"return wizard.parts.rows().find((x) => x.name === 'bracket').quantity === {quantity_of_bracket};")


def listed(panel):
    panel.until("return wizard.store.get().printers !== null && wizard.store.get().plate.target != null;")


def reach_parts_rows(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)


def reach_parts_refused(scene, open_page):
    panel = open_page()
    with_parts(panel)
    # a part larger than the page takes: refused before it is uploaded, the red message at the top
    big = docs_scene.PARTS["pulley"].read_bytes()
    big = big + b"\0" * (7_864_320 + 1 - len(big))
    choose(panel, [("pulley-assembly.stl", big)])
    panel.page.get_by_text("PenguinSlicer takes parts up to").first.wait_for()


def settings(panel):
    """The Settings step, with Shop H2S chosen as the printer, as the user chooses it (a plate
    starts on the first printer by name, Lab P1S)."""
    listed(panel)
    panel.page.click("#stepbar li[data-step=settings]")
    panel.page.wait_for_selector("#p-filament")
    panel.page.click("#p-printer")
    panel.page.locator("#p-printer ~ .pick-list .pick-item", has_text=docs_scene.H2S["name"]).first.click()
    panel.until("return document.querySelector('#p-printer').textContent.includes(arg) "
                "&& wizard.store.get().plate.profile === 'Structural';", docs_scene.H2S["name"])


def reach_settings_step(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    settings(panel)


def reach_printer_menu(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    settings(panel)
    panel.page.click("#p-printer")
    panel.page.wait_for_selector("#p-printer ~ .pick-list .pick-item")


def reach_change_details(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    settings(panel)
    panel.page.select_option("#ov-walls", "3")
    panel.until("return wizard.settings.changes().length === 1;")
    panel.page.select_option("#ov-adhesion", "no_brim")
    panel.until("return wizard.settings.changes().length === 2 && document.querySelector('#chg-chip') !== null;")
    panel.page.click("#chg-chip")
    panel.page.wait_for_selector("#chg-pop:not([hidden])")


def advanced(panel):
    settings(panel)
    panel.page.click("#btn-advanced:visible, #adv-effect-btn:visible")
    panel.page.wait_for_selector("#advanced:not([hidden]) .adv-area .adv-row")


def reach_advanced_settings_tabs(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    advanced(panel)
    panel.page.click("#adv-kind-print")
    panel.page.click("#adv-tab-Strength")
    panel.page.wait_for_selector("#adv-wall_loops")
    panel.page.fill("#adv-wall_loops", "3")
    panel.page.press("#adv-wall_loops", "Tab")
    panel.page.wait_for_selector("#adv-row-wall_loops.changed")
    panel.run("document.activeElement && document.activeElement.blur();")


def reach_save_as_profile(scene, open_page):
    panel = open_page(height=760)   # tall enough to show the dialog's Save and Cancel
    with_parts(panel, 2)
    advanced(panel)
    panel.page.click("#adv-kind-print")
    panel.page.click("#adv-tab-Strength")
    panel.page.fill("#adv-wall_loops", "3")
    panel.page.press("#adv-wall_loops", "Tab")
    panel.page.wait_for_selector("#adv-row-wall_loops.changed")
    panel.page.click("#adv-save-as")
    panel.page.wait_for_selector("#adv-save-dialog:not([hidden])")
    panel.page.fill("#adv-save-name", "Six walls")
    panel.page.fill("#adv-save-purpose", "Stiffer brackets")


def layout(panel):
    settings(panel)
    panel.page.click("#stepbar li[data-step=layout]")
    panel.until("return wizard.store.get().step === 'layout' && wizard.layoutStep.view() && wizard.layout.model().instances.length === 3 "
                "&& wizard.layout.model().instances.every((i) => i.bounds);")
    panel.run("await wizard.layout.idle();")


def reach_layout_step(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    layout(panel)
    panel.page.click("#btn-arrange")
    panel.until("return wizard.layout.model().problems.length === 0 && wizard.layout.model().status.ok;")
    panel.run("await wizard.layout.idle(); wizard.layoutStep.view().invalidate();")
    frames(panel)


def reach_layout_problem(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    layout(panel)
    a, b, _ = panel.run("return wizard.layout.model().instances.map((i) => ({ id: i.id, x: i.x, y: i.y }));")
    panel.run("wizard.layout.place([{ id: arg[0], x: arg[1], y: arg[2] }]); await wizard.layout.endDrag(); await wizard.layout.idle();",
              [b["id"], a["x"] + 8, a["y"] + 4])
    panel.until("return wizard.layout.model().problems.length === 1;")
    panel.run("wizard.layoutStep.view().invalidate(); document.getElementById('wiz-body').scrollTop = 0;")
    frames(panel)


def preview(panel):
    settings(panel)
    panel.page.click("#stepbar li[data-step=layout]")
    panel.until("return wizard.store.get().step === 'layout' && wizard.layout.model().instances.length === 3 "
                "&& wizard.layout.model().instances.every((i) => i.bounds) && wizard.layout.model().status.ok;")
    panel.run("await wizard.layout.idle();")
    panel.page.click("#stepbar li[data-step=preview]")


def reach_slicing_card(scene, open_page):
    scene.slice_running(0.42)
    panel = open_page()
    with_parts(panel, 2)
    preview(panel)
    panel.until("return wizard.slicing.model().kind === 'card' && document.querySelector('#preview-errors .msg') === null;")
    frames(panel)


def sliced(panel):
    preview(panel)
    panel.until("return wizard.slicing.model().kind === 'done';")


def reach_preview_result(scene, open_page):
    """The layer preview draws the committed sliced file of a hex spacer (the scene's
    SLICED_FILE): a sliced file of bracket and pulley needs the real Orca."""
    panel = open_page()
    with_parts(panel, 2)
    sliced(panel)
    at_rest(panel)


def at_rest(panel):
    """The layer preview reads the sliced file in its worker and draws on the page's frames: the
    clock moved 50 ms at a time until it is at rest. The worker reads on the machine's own time, so
    the bound is HANG_GUARD_S of that time, a hang guard: a count of steps ran out first on a machine
    under a load of 14, refusing two pictures that were not hung."""
    deadline = time.monotonic() + HANG_GUARD_S
    while time.monotonic() < deadline:
        if panel.run("const v = wizard.previewStep.view(); return Boolean(v && !document.getElementById('btn-layer-up').disabled && v.atRest());"):
            return
        panel.page.clock.run_for(50)
    raise AssertionError("the layer preview never came to rest")


def reach_preview_failure(scene, open_page):
    scene.slice_fails_with_a_gap()
    panel = open_page()
    with_parts(panel, 2)
    preview(panel)
    panel.until("return wizard.slicing.model().kind === 'failed';")
    panel.page.wait_for_selector("#preview-errors .msg.error")


def reach_configuration_changed(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    sliced(panel)
    scene.save_first({"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"changed": [
        {"id": "dpetgstruct", "layers": "thick"}]}}]}})
    panel.run("await wizard.panel.reloadConfiguration();")
    panel.page.wait_for_selector("#preview-stats .config-changed")
    at_rest(panel)


def send_step(panel):
    sliced(panel)
    panel.page.click("#btn-next")
    panel.until("return wizard.store.get().step === 'send' && document.querySelector('#send-printer-choice') !== null;")


def reach_send_printer_choice(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    send_step(panel)


def reach_send_plate_clear(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    send_step(panel)
    panel.page.wait_for_selector("section.step[data-step=send] .plate-clear-line")
    panel.clip = ["section.step[data-step=send] .plate-clear-line", "#btn-do"]


def reach_send_nozzle_held(scene, open_page):
    # the Bambu Lab A1 for download, a printer type with no High Flow nozzle
    scene.save_first({"format": 2, "download_printers": [{"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}]})
    panel = open_page()
    with_parts(panel, 2)
    send_step(panel)
    panel.page.click("#send-printer-choice")
    panel.page.locator("#send-summary .pick-item", has_text="Bambu Lab A1").first.click()
    panel.page.locator("section.step[data-step=send] button:visible", has_text="Change settings").first.wait_for()


def reach_print_card_printing(scene, open_page):
    panel = open_page()
    with_parts(panel, 2)
    send_step(panel)
    panel.until("return document.querySelector('#btn-do').textContent === 'Send to ' + arg && !document.querySelector('#btn-do').disabled;",
                docs_scene.H2S["name"])
    panel.page.click("#btn-do")
    panel.page.wait_for_selector("#send-live .print-card")
    panel.until("return document.querySelector('#send-live .print-card').textContent.includes('61');")


def reach_print_card_warning(scene, open_page):
    scene.waits_on_a_warning()
    panel = open_page()
    with_parts(panel, 2)
    send_step(panel)
    panel.until("return document.querySelector('#btn-do').textContent === 'Send to ' + arg && !document.querySelector('#btn-do').disabled;",
                docs_scene.H2S["name"])
    panel.page.click("#btn-do")
    panel.until("return document.querySelectorAll('#send-live .pc-answer').length === 2;")


def details(panel, until, row=None):
    """The printer details open from the printer-status icon; with `row`, that printer's own
    details opened from its row."""
    listed(panel)
    panel.page.click("#pstat")
    panel.page.wait_for_selector("#pstat-pop:not([hidden])")
    if row:
        panel.page.locator("#pstat-pop .pp-row-btn", has_text=row).first.click()
    panel.until(until)


def reach_printer_details_printing(scene, open_page):
    scene.print_going_on(61)
    details(open_page(), "return document.querySelector('#pstat-pop').textContent.includes('time left') "
            "|| document.querySelector('#pstat-pop').textContent.includes('Time left');", docs_scene.H2S["name"])


def reach_printer_details_several(scene, open_page):
    scene.other_printing()
    details(open_page(), "return document.querySelectorAll('#pstat-pop .pp-row-btn').length === 2;")


def reach_camera_picture(scene, open_page):
    panel = open_page()
    details(panel, "return document.querySelector('#pstat-pop .camera-show') !== null;", docs_scene.H2S["name"])
    panel.page.click("#pstat-pop .camera-show")
    panel.until("const i = document.querySelector('#pstat-pop .camera-frame img'); return i !== null && i.complete && i.naturalWidth > 0;")


def reach_last_ending_note(scene, open_page):
    scene.last_ending(25)
    details(open_page(), "return document.querySelector('#pstat-pop').textContent.includes('finished');", docs_scene.H2S["name"])


def reach_printer_not_connected(scene, open_page):
    scene.not_connected()
    details(open_page(), "return document.querySelector('#pstat-pop').textContent.includes('access code');", docs_scene.H2S["name"])


def reach_panel_line_retrying(scene, open_page):
    panel = open_page()
    panel.page.route("**/api/me", lambda route: route.abort())
    panel.run("wizard.api.get('/api/me');")
    for _ in range(120):
        panel.page.clock.run_for(500)
        if panel.run("const e = document.getElementById('step-why'); return !!e && e.offsetParent !== null && e.textContent.includes('retrying in 4\\u00a0s');"):   # one figure of the countdown, whichever step meets it
            break
    else:
        raise AssertionError("the panel line never said it was retrying in 4 s")


# -- the configuration area

def area(panel, section=None, width=None):
    """The configuration area open, on `section` when one is given: by its row in the list from
    480 px, by the band's menu below."""
    page = panel.page
    page.click("#config-open")
    page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col, #config:not([hidden]) #cfg-body .cfg-download")
    if section is None:
        return
    if (width or page.viewport_size["width"]) < 480:
        page.click("#cfg-menu-btn")
        page.click(f"#cfg-menu [data-section='{section}']")
    else:
        page.click(f"#cfg-nav [data-section='{section}']")


def printers_section(panel):
    area(panel)
    panel.page.wait_for_selector("#cfg-body .cfg-conn")
    panel.page.locator("#cfg-body .cfg-row", has_text=docs_scene.P1S["name"]).first.wait_for()


def reach_printers_rows(scene, open_page):
    printers_section(open_page())


def reach_printers_empty(scene, open_page):
    scene.no_printers()
    panel = open_page()
    area(panel)
    panel.page.locator("#cfg-body .cfg-add", has_text="Add a printer connector").wait_for()


def reach_pair_task(scene, open_page):
    scene.no_printers()
    panel = open_page()
    area(panel)
    panel.page.locator("#cfg-body .cfg-add", has_text="Add a printer connector").click()
    panel.page.wait_for_selector("#cfg-task-button")
    panel.page.mouse.move(0, 0)     # the task's link stands where the press was: not drawn as pointed at


def reach_add_printer_task(scene, open_page):
    scene.printers = [p for p in scene.printers if p["name"] == docs_scene.H2S["name"]]
    panel = open_page()
    area(panel)
    panel.page.wait_for_selector("#cfg-body .cfg-conn")
    panel.page.locator("#cfg-body .cfg-add", has_text=f"Add a printer to {docs_scene.CONNECTOR_NAME}").click()
    panel.page.wait_for_selector("#cfg-task-button")
    inputs = panel.page.locator("#cfg-body input")
    for i, value in enumerate((docs_scene.P1S["name"], docs_scene.P1S["serial"], docs_scene.P1S["address"],
                               docs_scene.P1S["access_code"])):
        inputs.nth(i).fill(value)
    panel.until("return !document.querySelector('#cfg-task-button').disabled;")


def reach_printer_screen(scene, open_page):
    panel = open_page()
    printers_section(panel)
    panel.page.locator("#cfg-body .cfg-row", has_text=docs_scene.H2S["name"]).first.click()
    panel.page.wait_for_selector(f"#cfg-body .cfg-whole:text('{docs_scene.H2S['serial']}')")


def reach_connector_screen(scene, open_page):
    panel = open_page()
    printers_section(panel)
    panel.page.locator("#cfg-body .cfg-conn").first.click()
    panel.page.wait_for_selector("#cfg-body .cfg-guide")


def reach_for_download(scene, open_page):
    scene.save_first({"format": 2, "download_printers": [{"printer": "Bambu Lab A1 0.4 nozzle", "nozzle_flow": "standard"}]})
    panel = open_page()
    area(panel)
    panel.page.wait_for_selector("#cfg-body .cfg-dl-row")


def reach_filament_section(scene, open_page):
    panel = open_page()
    area(panel, "filament_dpetg")
    panel.page.wait_for_selector("#cfg-body .cfg-filament")


def reach_add_filament_search(scene, open_page):
    panel = open_page()
    area(panel, "add_filament")
    panel.page.wait_for_selector("#cfg-body .cfg-result")
    panel.page.fill("#cfg-body input.cfg-search", "PLA")
    for alias in ("Bambu PLA Matte", "Bambu PLA Tough+"):
        found = panel.page.locator("#cfg-body .cfg-result:visible", has=panel.page.get_by_text(alias, exact=True)).first
        found.locator("input").check()
    # the list scrolled so that the first ticked filament is at its top
    panel.page.locator("#cfg-body .cfg-result:visible", has=panel.page.get_by_text("Bambu PLA Matte", exact=True)).first \
        .evaluate("e => e.scrollIntoView({block: 'start'})")


def reach_slicer_import(scene, open_page):
    panel = open_page()
    area(panel, "slicer_import")
    slicer_presets.choose(panel.page, slicer_presets.good_files())


def profile_screen(panel, filament="dpetg", profile="dpetgstruct"):
    area(panel, f"filament_{filament}")
    panel.page.click(f"#cfg-body .cfg-row[data-profile='{profile}']")
    panel.page.wait_for_selector("#cfg-profile-name")


def reach_profile_screen(scene, open_page):
    profile_screen(open_page())


#: A profile holding a setting PenguinSlicer no longer has: filament_ramming_parameters, an Orca
#: setting the real table of settings does not hold.
LOST_SETTING = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"added": [{
    "id": "m4x7b2qe", "name": "Low fan", "purpose": "Stronger layers: less part cooling", "layers": "medium",
    "overrides": {"wall_loops": "6"}, "filament_overrides": {"fan_max_speed": "25", "filament_ramming_parameters": "120 100"}}]}}]}}


def reach_profile_lost_setting(scene, open_page):
    scene.save_first(LOST_SETTING)
    panel = open_page()
    profile_screen(panel, "dpetg", "m4x7b2qe")
    panel.page.wait_for_selector("#cfg-body .cfg-lost")


def reach_profile_advanced(scene, open_page):
    panel = open_page()
    profile_screen(panel)
    panel.page.click("#cfg-profile-advanced")
    panel.page.wait_for_selector("#padv-kind-filament")
    panel.page.click("#cfg-nav [data-group='filament:Filament']")
    panel.page.wait_for_selector("#padv-nozzle_temperature-high_flow")


def reach_config_area_320(scene, open_page):
    panel = open_page(width=320)
    area(panel)
    panel.page.click("#cfg-menu-btn")
    panel.page.wait_for_selector("#cfg-menu:not([hidden]) [data-section]")


def reach_configuration_menu(scene, open_page):
    scene.two_groups()
    panel = open_page()
    area(panel)
    panel.page.click("#cfg-conf-btn")
    panel.page.wait_for_selector("#cfg-conf-menu:not([hidden])")


def reach_config_conflict(scene, open_page):
    panel = open_page()
    area(panel)
    panel.page.click("#cfg-add-download")
    panel.page.wait_for_selector("#cfg-task-button")
    scene.save_first({"format": 2, "download_printers": [{"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}]})
    panel.page.click("#cfg-task-button")
    panel.page.wait_for_selector("#cfg-body .cfg-said .msg.warn")


def open_history(panel):
    area(panel, "history")
    panel.page.wait_for_selector("#cfg-body .cfg-file-top")
    panel.page.wait_for_selector("#cfg-body .cfg-entry")


def reach_history_entries(scene, open_page):
    open_history(open_page())


def reach_history_file_question(scene, open_page):
    panel = open_page()
    open_history(panel)
    with panel.page.expect_file_chooser() as chooser:
        panel.page.click("#cfg-file-open")
    chooser.value.set_files([{"name": f"penguinslicer-{docs_scene.GROUP['id']}-2026-12-15.json",
                              "mimeType": "application/json",
                              "buffer": json.dumps(docs_scene.configuration_file()).encode()}])
    panel.page.wait_for_selector("#cfg-body .cfg-fromfile [data-act=yes]")


REACHES = {
    "parts_empty": reach_parts_empty,
    "header": reach_header,
    "help_overlay": reach_help_overlay,
    "parts_rows": reach_parts_rows,
    "parts_refused": reach_parts_refused,
    "settings_step": reach_settings_step,
    "printer_menu": reach_printer_menu,
    "change_details": reach_change_details,
    "advanced_settings_tabs": reach_advanced_settings_tabs,
    "save_as_profile": reach_save_as_profile,
    "layout_step": reach_layout_step,
    "layout_problem": reach_layout_problem,
    "slicing_card": reach_slicing_card,
    "preview_result": reach_preview_result,
    "preview_failure": reach_preview_failure,
    "configuration_changed": reach_configuration_changed,
    "send_printer_choice": reach_send_printer_choice,
    "send_plate_clear": reach_send_plate_clear,
    "send_nozzle_held": reach_send_nozzle_held,
    "print_card_printing": reach_print_card_printing,
    "print_card_warning": reach_print_card_warning,
    "printer_details_printing": reach_printer_details_printing,
    "printer_details_several": reach_printer_details_several,
    "camera_picture": reach_camera_picture,
    "last_ending_note": reach_last_ending_note,
    "printer_not_connected": reach_printer_not_connected,
    "panel_line_retrying": reach_panel_line_retrying,
    "printers_rows": reach_printers_rows,
    "printers_empty": reach_printers_empty,
    "pair_task": reach_pair_task,
    "add_printer_task": reach_add_printer_task,
    "printer_screen": reach_printer_screen,
    "connector_screen": reach_connector_screen,
    "for_download": reach_for_download,
    "filament_section": reach_filament_section,
    "add_filament_search": reach_add_filament_search,
    "slicer_import": reach_slicer_import,
    "profile_screen": reach_profile_screen,
    "profile_lost_setting": reach_profile_lost_setting,
    "profile_advanced": reach_profile_advanced,
    "config_area_320": reach_config_area_320,
    "configuration_menu": reach_configuration_menu,
    "config_conflict": reach_config_conflict,
    "history_entries": reach_history_entries,
    "history_file_question": reach_history_file_question,
}


# ---- the command

def main(argv=None):
    check = os.environ.get("CHECK", "") not in ("", "0")
    only = set(os.environ.get("ONLY", "").split())
    pictures = json.loads(PICTURES_JSON.read_text(encoding="utf-8"))["pictures"]
    unknown = only - {p["name"] for p in pictures}
    if unknown:
        print(f"docs-pictures: not in pictures.json: {' '.join(sorted(unknown))}")
        return 2
    chosen = [p for p in pictures if not only or p["name"] in only]
    from playwright.sync_api import sync_playwright

    taken, refused = {}, {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        try:
            for picture in chosen:
                data, faults = take(browser, picture)
                if faults:
                    refused[picture["name"]] = faults
                else:
                    taken[f"{picture['name']}.png"] = data
        finally:
            browser.close()
    sizes = {p.stem: p.stat().st_size for p in PICTURES_DIR.glob("*.png")}
    sizes.update({Path(n).stem: len(d) for n, d in taken.items()})
    total = budget_faults({n: s for n, s in sizes.items() if s <= MAX_PICTURE_BYTES})
    if total:
        refused["all pictures"] = total
        taken = {}
    outcome = write_pictures(taken, PICTURES_DIR, check, source_hash())
    for name, faults in refused.items():
        for fault in faults:
            print(f"docs-pictures: refused {name}: {fault}")
    if check:
        print(f"docs-pictures: CHECK: {len(taken)} taken into {outcome.folder}; differing from the committed: "
              f"{' '.join(outcome.differ) or 'none'}")
    else:
        print(f"docs-pictures: {len(taken)} taken, {len(outcome.written)} written"
              f"{': ' + ' '.join(outcome.written) if outcome.written else ''}; {len(refused)} refused")
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
