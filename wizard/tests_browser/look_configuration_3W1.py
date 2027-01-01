"""Unit 3W1's screens for make -C wizard look-configuration (look_configuration.py says the form): a
filament's section, with one printer, Remove this filament's question, Remove off for the only
filament, a filament whose catalog filament is lost, and Add a filament's search before and after
ticking. Its rows of config_screens_stage3.py, each (name, the mockup's picture's name or None, what
it shows, reach). And the import from Bambu Studio or Orca Slicer, whose rows are Add a filament's."""
from tests_browser import slicer_presets

LOST = {"format": 2, "filaments": {"added": [{
    "id": "k3v9q2ma", "name": "Black PPA", "catalog_filament": "Bambu PPA-CF",
    "profiles": [{"id": "r8t2w5nc", "name": "Standard", "purpose": "Bambu PPA-CF as Orca ships it", "layers": "medium"}]}]}}
ONLY = {"format": 2, "filaments": {"removed": ["dpla", "dgflex"]}}


def keep(w, differences, until):
    """The Onshape group's configuration kept from `differences`, read again by the page."""
    w.server.keep_configuration(differences)
    w.run("wizard.panel.reloadConfiguration();")
    w.until(until)


def section(w, width, section_id):
    """The area open on a section: its row in the list from 480 px, the band's menu below."""
    w.open_configuration(".cfg-col")
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click(f"#cfg-menu [data-section='{section_id}']")
    else:
        w.page.click(f"#cfg-nav [data-section='{section_id}']")


def filament(w, width):
    section(w, width, "filament_dpetg")
    w.page.wait_for_selector("#cfg-body .cfg-filament")


def filament_one(w, width):
    w.run("const p = wizard.store.get().printers; if (p) wizard.store.set({printers: {...p, printers: p.printers.filter((x) => x.name === 'Shop H2S')}});")
    filament(w, width)


def filament_remove(w, width):
    filament(w, width)
    w.page.click("#config .cfg-rm")
    w.page.wait_for_selector("#config [data-confirm=yes]")


def filament_only(w, width):
    keep(w, ONLY, "return (wizard.store.get().configuration?.filaments ?? []).length === 1;")
    filament(w, width)


def filament_lost(w, width):
    keep(w, LOST, "return (wizard.store.get().catalogEntries?.lost?.filaments ?? []).includes('Bambu PPA-CF');")
    section(w, width, "filament_k3v9q2ma")
    w.page.wait_for_selector("#cfg-body .cfg-catalog-line .amber")


def search(w, width):
    section(w, width, "add_filament")
    w.page.wait_for_selector("#cfg-body .cfg-result")


def search_ticked(w, width):
    search(w, width)
    for alias in ("Bambu PETG HF", "Generic PLA"):
        w.page.locator("#cfg-body .cfg-result", has_text=alias).locator("input").check()


def slicer_import(w, width):
    section(w, width, "slicer_import")
    slicer_presets.answer_import(w.server)
    slicer_presets.choose(w.page, slicer_presets.good_files())


def slicer_import_refused(w, width):
    section(w, width, "slicer_import")
    slicer_presets.answer_import(w.server)
    slicer_presets.choose(w.page, slicer_presets.refused_files())


SCREENS = [
    ("filament", "several-filament", "A filament's section: its profiles' rows, Add a profile, This filament", filament),
    ("filament-one", "one-filament", "A filament's section with one printer", filament_one),
    ("filament-remove", "several-filament-remove", "Remove this filament's question in place of the foot", filament_remove),
    ("filament-only", None, "Remove this filament off for the only filament", filament_only),
    ("filament-lost", None, "A filament whose catalog filament is lost", filament_lost),
    ("search", "several-search", "Add a filament: the count line, the search box and the three menus", search),
    ("search-ticked", None, "Add a filament with two filaments ticked, Add on", search_ticked),
    ("slicer-import", None, "Import from Bambu Studio or Orca Slicer: a filament and two process presets", slicer_import),
    ("slicer-import-refused", None, "the same with presets and files that cannot be added", slicer_import_refused),
]
