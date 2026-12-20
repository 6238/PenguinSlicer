"""Unit 3W3's screens for make -C wizard look-configuration (look_configuration.py says the form): a
profile's screen, its advanced settings in the area and Add a profile. Its rows of
config_screens_stage3.py, each (name, the mockup's picture's name or None, what it shows, reach)."""

# Another filament with a profile named Structural, as under PA6-CF in the mockup.
SAME_NAME = {"format": 2, "filaments": {"added": [{
    "id": "k3v9q2ma", "name": "PA6-CF", "catalog_filament": "Generic PETG",
    "profiles": [{"id": "r8t2w5nc", "name": "Structural", "purpose": "Stiff parts: 4 walls, 40% infill", "layers": "medium",
                  "overrides": {"wall_loops": "4", "sparse_infill_density": "40%"}}]}]}}
# A profile holding a setting PenguinSlicer no longer has, as Low fan in the mockup.
LOST = {"format": 2, "filaments": {"changed": [{"id": "dpetg", "profiles": {"added": [{
    "id": "m4x7b2qe", "name": "Low fan", "purpose": "Stronger layers: less part cooling", "layers": "medium",
    "overrides": {"wall_loops": "6"}, "filament_overrides": {"fan_max_speed": "25", "pressure_advance": "0.02"}}]}}]}}


def keep(w, differences, until):
    """The Onshape group's configuration kept from `differences`, read again by the page."""
    w.server.keep_configuration(differences)
    w.run("wizard.panel.reloadConfiguration();")
    w.until(until)


def section(w, width, section_id):
    """The area open on a section: its row in the list from 480 px, the band's menu below."""
    w.page.click("#config-open")
    w.page.wait_for_selector("#config:not([hidden]) #cfg-body .cfg-col")
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click(f"#cfg-menu [data-section='{section_id}']")
    else:
        w.page.click(f"#cfg-nav [data-section='{section_id}']")


def profile(w, width, filament="dpetg", profile_id="dpetgstruct"):
    section(w, width, f"filament_{filament}")
    w.page.click(f"#cfg-body .cfg-row[data-profile='{profile_id}']")
    w.page.wait_for_selector("#cfg-profile-name")


def profile_one(w, width):
    w.run("const p = wizard.store.get().printers; if (p) wizard.store.set({printers: {...p, printers: p.printers.filter((x) => x.name === 'Shop H2S')}});")
    profile(w, width)


def profile_same_name(w, width):
    keep(w, SAME_NAME, "return (wizard.store.get().configuration?.filaments ?? []).some((f) => f.id === 'k3v9q2ma');")
    profile(w, width, "k3v9q2ma", "r8t2w5nc")


def profile_lost(w, width):
    keep(w, LOST, "return (wizard.store.get().configuration?.filaments ?? []).some((f) => f.profiles.some((p) => p.id === 'm4x7b2qe'));")
    profile(w, width, "dpetg", "m4x7b2qe")
    w.page.wait_for_selector("#cfg-body .cfg-lost")


def profile_gflex(w, width):
    profile(w, width, "dgflex", "dgflexstd")


def profile_remove(w, width):
    profile(w, width, "dpetg", "dpetgpulley")
    w.page.click("#config .cfg-rm")
    w.page.wait_for_selector("#config [data-confirm=yes]")


def advanced(w, width):
    profile(w, width)
    w.page.click("#cfg-profile-advanced")
    w.page.wait_for_selector("#padv-kind-filament")


def advanced_menu(w, width):
    advanced(w, width)
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.wait_for_selector("#cfg-menu:not([hidden]) [data-group]")


def advanced_flow(w, width):
    advanced(w, width)
    if width < 480:
        w.page.click("#cfg-menu-btn")
        w.page.click("#cfg-menu [data-group='filament:Filament']")
    else:
        w.page.click("#cfg-nav [data-group='filament:Filament']")
    w.page.wait_for_selector("#padv-nozzle_temperature-high_flow")


def typed(w, value):
    field = "#padv-nozzle_temperature-high_flow"
    w.page.fill(field, value)
    w.page.press(field, "Tab")


def advanced_changed(w, width):
    advanced_flow(w, width)
    typed(w, "260")
    w.page.wait_for_selector("#padv-row-nozzle_temperature.changed")


def advanced_back(w, width):
    advanced_changed(w, width)
    w.page.locator("#config .cfg-back:visible").click()
    w.page.wait_for_selector("#config .cfg-ask, #cfg-profile-name")


def ceiling(w, width):
    advanced_flow(w, width)
    typed(w, "2400")
    w.page.wait_for_selector("#padv-row-nozzle_temperature .bad")


def add_profile(w, width):
    section(w, width, "filament_dpetg")
    w.page.click("#cfg-body button:text-is('Add a profile')")
    w.page.wait_for_selector("#cfg-add-profile-name")


SCREENS = [
    ("profile", "several-profile", "A profile's screen: Name, What it is for, Layers, What it changes, the example line", profile),
    ("profile-one", "one-profile", "A profile's screen with one printer", profile_one),
    ("profile-same-name", "several-profile-same-name", "Structural under PA6-CF, told apart from PETG's by its line", profile_same_name),
    ("profile-lost", "several-profile-lost", "A setting PenguinSlicer no longer has, with Drop this setting", profile_lost),
    ("profile-gflex", "several-profile-gflex", "G-Flex PETG's Standard, its settings beyond the table under Also set by", profile_gflex),
    ("profile-remove", "several-profile-remove", "Remove this profile's question in place of the foot", profile_remove),
    ("profile-adv", "several-profile-adv", "A profile's advanced settings, its groups in the list's place", advanced),
    ("profile-adv-menu", "several-profile-adv-menu", "Its groups as the band's menu below 480 px", advanced_menu),
    ("profile-adv-flow", "several-profile-adv-flow", "A setting kept for each nozzle flow: Standard and High Flow", advanced_flow),
    ("profile-adv-changed", "several-profile-adv-changed", "A value changed from Orca's, Changes not saved", advanced_changed),
    ("profile-adv-back", "several-profile-adv-back",
     "The back button with a change: the question until the area keeps the form for this back (3W3's ask)", advanced_back),
    ("profile-ceiling", "several-profile-ceiling", "A temperature past the ceiling refused in the row", ceiling),
    ("add-profile", "several-add-profile", "Add a profile with Start from", add_profile),
]
