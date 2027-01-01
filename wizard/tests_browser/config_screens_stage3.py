"""The screens of stage 3 before other Onshape groups (unit 3A), for the navigation test
(test_config_area_navigation.py, which unit 3J runs over every configuration screen of the three
stages at 320, 479, 480 and 640 px) and for the look target (make -C wizard look-configuration,
whose screens each unit lists in its own look_configuration_<unit>.py).

Each row: (unit, name, section, screen, mockup, what), where
  section   'filament' (a filament's section: its id is filamentSectionId(<filament id>), the
            filament the row's unit chooses), 'add_filament', 'history', or None for a screen of
            the plate outside the configuration area (advanced settings, unit 3W2's)
  screen    the screen's id among its section's (src/config/sections.js: FILAMENT_SCREENS,
            ADD_FILAMENT_SCREENS, HISTORY_SCREENS), with the state named after a colon where one
            screen is drawn in several states (a confirmation in place of the foot), or None outside
            the area
  mockup    the mockup's picture of it, docs/mockups/before-other-groups/screens/<mockup>-<width>.png
            at 320 and 640 px, or None where the mockup draws none
  what      what it shows, in a few words

The navigation test reaches each row of a section by its unit's own way of reaching it, which the
unit writes in its look list (`reach`); this list is the one place that says which screens there are.
tests/python/test_config_screens_stage3.py holds every name to sections.js and every picture to the
mockup's folder."""

SCREENS = [
    # unit 3W1: a filament's section and Add a filament
    ("3W1", "filament", "filament", "filament", "several-filament", "a filament's section: its profiles' rows, Add a profile, This filament"),
    ("3W1", "filament-one", "filament", "filament", "one-filament", "a filament's section with one printer"),
    ("3W1", "filament-remove", "filament", "filament:remove", "several-filament-remove", "Remove this filament's question in place of the foot"),
    ("3W1", "filament-only", "filament", "filament:only", None, "Remove this filament off for the only filament"),
    ("3W1", "filament-lost", "filament", "filament:lost", None, "a filament whose catalog filament is lost, and one no longer offered"),
    ("3W1", "search", "add_filament", "search", "several-search", "Add a filament: the count line, the search box and the three menus"),
    ("3W1", "search-ticked", "add_filament", "search:ticked", None, "Add a filament with filaments ticked, Add on"),
    # the import from Bambu Studio or Orca Slicer, in 3W1's look list
    ("3W1", "slicer-import", "slicer_import", "presets", None, "the import: a filament and two process presets"),
    ("3W1", "slicer-import-refused", "slicer_import", "presets:refused", None, "the import with presets and files that cannot be added"),
    # unit 3W3: a profile's screen, its advanced settings, Add a profile
    ("3W3", "profile", "filament", "profile", "several-profile", "a profile's screen: Name, What it is for, Layers, What it changes, the example line"),
    ("3W3", "profile-one", "filament", "profile", "one-profile", "a profile's screen with one printer"),
    ("3W3", "profile-same-name", "filament", "profile:same_name", "several-profile-same-name", "two profiles named Structural, under PETG and under PA6-CF"),
    ("3W3", "profile-lost", "filament", "profile:lost", "several-profile-lost", "a setting no longer there, with Drop this setting"),
    ("3W3", "profile-gflex", "filament", "profile:gflex", "several-profile-gflex", "G-Flex PETG's Standard"),
    ("3W3", "profile-remove", "filament", "profile:remove", "several-profile-remove", "Remove this profile's question in place of the foot"),
    ("3W3", "profile-adv", "filament", "profile_advanced", "several-profile-adv", "a profile's advanced settings, its groups in the list's place"),
    ("3W3", "profile-adv-menu", "filament", "profile_advanced:menu", "several-profile-adv-menu", "its groups as the band's menu below 480 px"),
    ("3W3", "profile-adv-flow", "filament", "profile_advanced:flow", "several-profile-adv-flow", "a value set for each nozzle flow"),
    ("3W3", "profile-adv-changed", "filament", "profile_advanced:changed", "several-profile-adv-changed", "a value changed from Orca's, Changes not saved"),
    ("3W3", "profile-adv-back", "filament", "profile:after_advanced", "several-profile-adv-back", "back to the profile with the changes kept"),
    ("3W3", "profile-ceiling", "filament", "profile_advanced:ceiling", "several-profile-ceiling", "a temperature past the ceiling refused"),
    ("3W3", "add-profile", "filament", "add_profile", "several-add-profile", "Add a profile with Start from"),
    # unit 3W4: History
    ("3W4", "history", "history", "entries", "several-history", "Put back from a file, the entries newest first with Download and Put back"),
    ("3W4", "history-one", "history", "entries", "one-history", "the History with one printer"),
    ("3W4", "history-empty", "history", "entries:empty", "none-history-empty", "No changes yet."),
    ("3W4", "history-download", "history", "entries:downloaded", "several-history-download", "Saved <file> to this computer."),
    ("3W4", "history-put-back", "history", "entries:put_back", None, "Put back's question in place under the entry"),
    ("3W4", "history-file", "history", "entries:file", "several-history-file", "the file's question, Put back or Replace"),
    ("3W4", "history-file-done", "history", "entries:file_done", "several-history-file-done", "the entry Put back from a file made"),
    ("3W4", "history-file-refused", "history", "entries:file_refused", "several-history-file-refused", "a file that is not a PenguinSlicer configuration"),
    # unit 3W2: advanced settings on the plate, outside the area (its own look list draws them)
    ("3W2", "adv", None, None, "several-adv", "advanced settings' two tabs"),
    ("3W2", "adv-save", None, None, "several-adv-save", "Save as profile"),
    ("3W2", "save-refused", None, None, "several-save-refused", "a save refused by the slice service's check"),
]

UNITS = ("3W1", "3W2", "3W3", "3W4", "3W5")
