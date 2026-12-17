# The fourth mockup, nozzles chosen in the wizard and profiles free of nozzles: report

Built Thu 2026-12-17 from [the brief](mockup-round-4-brief.md), for the owner's feedback in
section 10 of [owner-feedback.md](owner-feedback.md), with the facts of
[what Orca does with presets and nozzles](orca-presets-and-nozzles-brief.md). The mockup is
[docs/mockups/before-other-groups](../../mockups/before-other-groups/index.html); its
[README](../../mockups/before-other-groups/README.md) lists the controls and every screen with
its address. Only the mockup changed: `index.html`, `css/config.css`, `js/data.js`,
`js/core.js`, `js/wizard.js`, `js/config.js`, `js/frame.js`, the README and `screens/`. The
configuration area's approved navigation (the dark band with Close, the one list of sections,
the named back button, the line under an item's title, one form with one foot) is unchanged,
but for the profile's advanced settings, which the brief places in it.

## What changed, by the brief's twelve items

1. **The Settings step** has, in order, **Filament**, **Printer**, **Nozzle**, **Profile**,
   then one quiet line, then Advanced settings as before.
   - Printer: a menu of the supported printers by name, each row naming its fitted nozzle
     ("Has a 0.6 mm High Flow nozzle."); with one printer a plain line ("Shop H2S"); with no
     printer **Printer type**, the models PenguinSlicer slices for, with "For a download. This
     Onshape group has no printer yet." under it.
   - Nozzle: the chosen printer's nozzles as "0.6 mm High Flow", the fitted one marked "on Shop
     H2S now" in green and chosen first; a printer that has reported no nozzle has none marked,
     its first nozzle chosen and the line "Shop P1S has not reported its nozzle yet."; with no
     printer, the printer type's sizes and flows from Orca's catalog (0.2 mm standard only,
     High Flow for 0.4, 0.6 and 0.8 mm, none on the A1 and A1 mini).
   - Profile: the chosen filament's profiles.
   - The quiet line: "Print settings: Orca's 0.30mm Standard @BBL H2S 0.6 nozzle, with
     Structural's changes." Where the nozzle size has one layer height in Orca and the profile's
     quality is not Standard, it adds "Orca has only these for a 0.6 mm nozzle, so Fine changes
     nothing here." A Fine profile on a 0.4 mm nozzle takes "0.16mm Standard @BBL H2S", a Draft
     one "0.24mm Standard @BBL H2S" (Orca's own names: all three are its Standard family).
2. **Layout and Preview.** The Layout step's line of figures reads "**Shop H2S · 0.6 mm High
   Flow nozzle**: 340 × 320 mm, up to 320 mm tall, 12 mm apart", as plain text with no link;
   the Preview step's card reads "Slicing for Shop H2S · 0.6 mm High Flow nozzle" and its
   result "Sliced for Shop H2S · 0.6 mm High Flow nozzle."
3. **The Send step.**
   - Under the Printer menu: "Nozzle chosen: 0.6 mm High Flow" and "On Shop H2S now: 0.4 mm
     standard", the second in amber when it differs.
   - A different nozzle fitted: Send off, the amber line "Shop H2S has a 0.4 mm standard
     nozzle. Fit the 0.6 mm High Flow nozzle." and beside it **Slice for the 0.4 mm standard
     nozzle instead**, which chooses that nozzle and goes to the Preview step to slice again.
     Make it happen has a new first entry, "reports the nozzle chosen (Send turns on)", and
     Send turns on by itself when it is picked.
   - The printer choice at Send names each printer's fitted nozzle, and a printer with another
     nozzle says "Has a 0.4 mm standard nozzle, not the 0.6 mm High Flow chosen."
   - Nozzle not known: "Shop H2S has not reported its nozzle yet, so PenguinSlicer cannot check
     it." with "Send turns on when it does. You can download the file now.", Send off.
   - A printer that does not report its flow keeps its grey line, now naming the nozzle chosen.
4. **Uploading outside Onshape.** In the browser tab (Width 800 px) the Parts step shows the
   upload area and the built page's switch "Read STL files in: inches / millimetres", which the
   browser keeps; inside Onshape the prompt stands there as before. Uploaded files is gone from
   the configuration.
5. **Sections:** Printers; under "Filaments" the filaments alphabetically and Add a filament;
   then History below a thin line, with no label.
6. **A filament's screen:** its profiles (each row with what it is for and its quality), Add a
   profile, then "This filament" with Name and "From PenguinSlicer's catalog". No colour, no
   place in a menu. Filaments are alphabetical everywhere (the configuration sorts them), the
   wizard's Filament menu included.
7. **A profile's screen:** Name, What it is for, **Quality** (Draft, Standard, Fine), **What it
   changes** (a list: "Wall loops 6", "Sparse infill density 40 %", "Nozzle temperature 230 °C
   on a standard nozzle, 245 °C on a High Flow nozzle"), the button **Edit advanced settings**,
   and a quiet example: "For example, on Shop H2S with a 0.6 mm High Flow nozzle, Structural
   prints with Orca's 0.30mm Standard @BBL H2S 0.6 nozzle and these changes." No nozzle size,
   flow, kept nozzle or print-settings menus.
8. **A profile's advanced settings** take over the configuration area's content: the band
   with Close stays, the back button reads "‹ Structural", the title "Advanced settings", the
   line under it "Profile Structural of PETG". The wizard's two tabs (Print settings, Filament)
   with their counts, its "Based on" line, its group headings and rows and controls. From
   480 px the left side lists the two tabs as small labels with their groups under them
   (Quality, Strength, Speed, Support, Others; Filament, Cooling, Setting Overrides,
   Multimaterial), each with the wizard's amber count of changed values; below 480 px the
   band's second row holds "‹ Structural" and the current group's name with the arrow, which
   opens the same list. It is part of the profile's form: Save and Revert at its foot, and the
   back button keeps unsaved changes, so the profile's foot shows "Changes not saved" and What
   it changes lists them. A value that differs from Orca's is marked as the wizard marks a
   changed value (amber edge, dot, "Orca's value 3 Reset"). A per-flow value shows two fields,
   Standard and High Flow, the one that differs ringed in amber. A temperature past the ceiling
   is refused in the row, and one outside the catalog filament's range gets the range note.
9. **A printer's screen** asks its printer connector as it opens: "Asking Shop…" (about a
   second), then **Serial number** (read-only), **IP address** and **Access code**, whole, the
   last two with Change and Do not change; with the printer connector offline, "Alex's house
   is not connected, so these cannot be shown." Values are invented (192.0.2.41 and so on).
   **Nozzles for this printer**: rows of size and flow, the fitted one marked "On Shop H2S
   now", Remove on each (off on the last one), **Add a nozzle** as a new row with a Size and a
   Flow menu and Remove; a nozzle the printer already has is refused ("Shop H2S already has a
   0.4 mm standard nozzle.").
10. **A printer connector's screen** ends with the quiet link "Moving this printer connector to
    another computer", which goes nowhere like the other guide links.
11. **History** has **Put back from a file** at the top and **Download** on every entry.
    Download saves a small file of that entry's configuration through the browser and shows
    "Saved penguinslicer-6238-2026-12-15.json to this computer." Put back from a file opens the
    browser's file chooser; a file Download saved shows what it holds and when ("… was saved
    after Alex Chen's change of Tue Dec 15, 4:32 pm. It holds the filaments …, with 9
    profiles."), then Put back's question with **Put back** and **Cancel**; Put back is a new
    save and a new entry ("Put back this Onshape group's changes from the file …"). Any other
    file: "notes.txt is not a PenguinSlicer configuration, so nothing was put back." Put back
    on an entry is unchanged.
12. **Every dropdown** has one larger, wider arrow: a 16 × 10 px chevron with a heavier stroke,
    in `css/config.css` only, used by every native menu (wizard, configuration, advanced
    settings rows, the mockup's bar), the wizard's own menus of rows, the band's menu button
    and the Send button's arrow.

**Sample data.** One printer: Shop H2S with 0.6 mm High Flow (fitted), 0.6 mm standard and
0.4 mm standard; filaments PA6-CF, PETG and TPU with two or three profiles each, Structural
under PETG and PA6-CF. Several printers: Shop H2S (0.6 High Flow, 0.6 standard, 0.4 standard),
Garage H2S (0.6 High Flow, 0.4 standard), Shop P1S (0.4 standard, 0.2 standard), Alex's X1C
(0.6 High Flow, 0.4 standard, 0.4 High Flow), Alex's A1 (0.4, 0.2 and 0.8 standard).

## Choices where the brief was silent

- **Four printer types in Several printers, not three.** The brief asks for three; the P1S
  carries the storage card, the commands warning and the printer that reports no flow, and the
  A1 the printer type with no High Flow, so dropping either would have removed screens.
- **The printer is chosen at the Settings and Send steps, not on the Layout step.** The Layout
  step's line is plain text, as item 2 describes it; a second place to change the printer
  before Send would have competed with the Settings step's menu.
- **The upload switch is the built page's two radio buttons**, "Read STL files in: inches /
  millimetres", not a checkbox: that is what the built page has.
- **No label above History**, a thin line instead: "Other" over one entry says nothing, and a
  label "History" over the entry History would say it twice.
- **The left list in advanced settings shows the two tabs as labels with their groups**, and
  the tab bar stays above the rows, as the wizard draws it; choosing a group of the other tab
  switches the tab.
- **Advanced settings' foot has Save and Revert but no Remove**: removing the profile belongs
  on the profile's own screen.
- **A per-flow value always shows both fields**, whatever nozzles the Onshape group has,
  since one profile serves every printer and nozzle.
- **The fitted nozzle not in a printer's list** still appears in the Settings step's Nozzle
  menu, marked, since it is what the printer has; the printer's screen says it is not in the
  list.
- **A High Flow nozzle chosen and another printer type with no High Flow chosen at Send**
  gets the line "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Alex's A1 on the
  Settings step." with Change settings.
- **The quality word in the profile row** of the filament's screen, beside what it is for,
  in place of the old nozzle.
- **The whole serial number replaces "Serial number ending 7Q2X"** in the printer's line once
  the values are shown, so it is not said twice.
- **Download really saves a file**, so the owner can choose it again with Put back from a file;
  the file holds the entry's names and filaments, and Put back finds the entry by who and
  when.
- **For download keeps its printer types with a nozzle** in the configuration ("Bambu Lab X1
  Carbon, 0.4 mm standard nozzle"); in the wizard a printer type for download is named by its
  model and its nozzle is chosen in the Nozzle menu, preselected to the listed one.

## Where the mockup now differs from the specs

- [Onshape group profiles](../../specs/2026-12-15-group-profiles-design.md):
  - "Terms" and "The Settings step": a profile is tied to no printer profile; the Settings step
    chooses the printer and nozzle and takes Orca's print settings for the printer type,
    nozzle size and the profile's quality.
  - "Advanced settings": the per-flow note says "Set the standard nozzle's in Structural's
    advanced settings in the configuration", not "in Profiles".
  - "Save as profile": a new profile takes the base's quality; there is no nozzle to name.
  - "The Profiles section of the configuration area": a profile's screen is Name, What it is
    for, Quality and What it changes, with Edit advanced settings opening its advanced
    settings inside the configuration area; the per-flow fields and the print-settings menu
    for each printer type are gone from that screen.
- [The wider profile catalog](../../specs/2026-12-15-wider-profile-catalog-design.md):
  - "Which printer profile a printer selects" and "What a profile slices with on a printer
    profile": the nozzle is chosen at the Settings step from the printer's list of nozzles
    (the fitted one first), and the print settings are Orca's for that printer type, nozzle
    size and quality, not a process profile a profile names for each printer profile.
  - "In the configuration area": a filament added has no colour.
- [Several printers](../../specs/2026-12-15-several-printers-design.md):
  - "Which printer a plate starts on": the printer is chosen on the Settings step, and the
    Layout step's line names printer and nozzle as plain text, with no menu.
  - "The printer choice at the Send step" and "The order of the Send step's lines": each row
    names its fitted nozzle; a different nozzle fitted is a wait for the swap, with Slice for
    the fitted nozzle instead, not a refusal that sends the user back to choose a profile.
  - "Changing the printer at the Send step": the nozzle chosen stays; a printer type with no
    High Flow asks for another nozzle.
  - "The printers' screen, in the configuration area": a printer's screen shows its serial
    number, IP address and access code whole, asked of the printer connector when it opens;
    its nozzles are a list of size and flow, with no names; the printer connector's screen
    links the guide on moving it to another computer.
- [Editing an Onshape group's configuration](../../specs/2026-12-15-editing-a-groups-configuration-design.md):
  - "The configuration area": no Uploaded files section; History sits below a line with no
    label.
  - "The Filaments section": no Colour, no Place in the Filament menu; filaments are
    alphabetical everywhere.
  - "The history": Download on every entry and Put back from a file at the top.
- [Other Bambu Lab models](../../specs/2026-12-15-other-bambu-models-design.md), "Refusals and
  warnings at Send": the nozzle refusal becomes the wait for the swap described above.

## What was checked and seen

All with `playwright-cli` against `http://127.0.0.1:6240/index.html`.

- **Every opening**: each link of the index in every setup it opens in, at 320, 480 and 640 px:
  645 openings, no script error, `scrollWidth === clientWidth` on every one, nothing
  overflowing sideways in the wizard's body or the configuration's, and on every configuration
  screen the band and Close visible.
- **A walk by real clicks** in each setup at each width (nine runs, all passing, no script
  error): the Settings step's Printer and Nozzle menus and the Profile menu, the quiet line
  checked; Next to the Layout step (its line names the nozzle), the Preview step (sliced for
  the nozzle), the Send step; with a printer, Send on with the fitted nozzle, off after Make it
  happen reports another nozzle with "Fit the 0.6 mm High Flow nozzle.", on again after
  "reports the nozzle chosen", then Slice for the 0.4 mm standard nozzle instead through the
  Preview step to Send on, then nozzle not known with Send off, and in Several printers the
  printer choice's nozzle lines; with no printer, Download. In the configuration every section
  of the list (through the band's menu at 320 px), no Uploaded files; a printer: "Asking" then
  the whole values, Add a nozzle with two menus and Save on, the row's Remove, back; the printer
  connector's guide line; PETG, Structural, Edit advanced settings: the line "Profile
  Structural of PETG", the back button "‹ Structural", back with no changes and no "Changes not
  saved"; again, the group Strength from the list or the band's menu, a value typed, the row
  marked, "Changes not saved", back to the profile with the change kept and listed, Save;
  History: Download and its line, Put back from a file with a saved file, its question and Put
  back, then a text file refused; Close.
- **Pictures**: 137 new or replaced in `screens/` (68 states at 320 and 640 px, and the Parts
  step's upload area at 800 px), looked at for the Settings step in each setup, the menus
  opened, the Send step's lines, the profile and its advanced settings at both widths, the
  menu of groups below 480 px, the printer's three states, the nozzle refused, the menu of
  sections and History. One fault was found this way and fixed: with a High Flow nozzle chosen
  and Alex's A1 picked at Send, the page asked to fit a High Flow nozzle on an A1; the nozzle
  is now checked only once the parts are sliced for the chosen printer type, and before that
  the change line says what happens. Twelve pictures of screens that no longer exist were removed (`printer-fitted-two`,
  `profile-nozzle`, `send-one-named`, `settings-nozzle`, `files`, `profile-flow`).
- **What must be gone**, counted in `js/*.js` and `index.html`: "Kept nozzle" 0; nozzle names
  and tags (" named " about a nozzle, `cfg-tag`, `nozzleNamed`) 0; "Uploaded files" 0; the
  filament's colour and place ("Colour", `colour` on a filament, "Place in the Filament menu",
  the swatch) 0 (the eight remaining `colour` are the parts' drawing colours); a profile's
  nozzle fields (`nozzle` on a profile, `processes`, `processFor`, Nozzle size, Flow, Kept
  nozzle on the profile) 0.

## What does not work

Nothing found broken. Known limits:

- Most of this round's script and style changes were committed while the work was under way,
  inside the commit c5825f2 "Collect: the backlog entry for one nozzle of a two-nozzle
  printer" made by another session on the same branch; the rest (the Send step's fix, the
  README, the pictures and this report) is in the round's own commits after it. History was
  not rewritten.

- Put back from a file reads only the files this mockup's Download saves; a file of a change
  made in an earlier visit is shown but cannot be put back (its Put back is off, with a line
  saying so).
- The Orca print settings of the X1 Carbon, P1S and A1 use the H2S's layer heights with their
  own model code ("0.30mm Standard @BBL X1C 0.6 nozzle"); only the H2S's names and the A1's
  0.6 mm "Strength" name were read from Orca. The values advanced settings shows as Orca's
  are samples and do not change with the nozzle.
- As before: the guide links go nowhere; the dropzone only says uploading is not faked; nothing
  is kept after a reload.
