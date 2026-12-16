# The second mockup, after the owner's first look: report

Built Wed 2026-12-16 from [the brief](mockup-round-2-brief.md), for the owner's feedback in
section 8 of [owner-feedback.md](owner-feedback.md). The mockup is
[docs/mockups/before-other-groups](../../mockups/before-other-groups/index.html); its
[README](../../mockups/before-other-groups/README.md) lists the controls and every screen with
its address. Only the mockup changed: `css/panel.css` and `css/wizard.css` are untouched, the
new look is in `css/config.css`, and no spec, plan or product code was edited.

## What changed

### 1. Three setups

- **Setup** is the first control of the yellow bar, after its badge: No printer, One printer,
  Several printers. It replaces "Start from". The setup reaches every screen: the wizard's
  steps, the Send step, the printer-status icon and the whole configuration area.
- **No printer**: no printer connector, no printer, the built-in default. The icon reads "No
  printer"; its details say, as built, that PenguinSlicer needs to be paired with a printer,
  and their link **How to pair a printer** opens the configuration's Printers with the form to
  add a printer connector already open. Printers shows "No printer connector is paired yet."
  with one sentence on what a printer connector is. The wizard slices for the built-in
  default's printer type, and the Send step offers **Download the sliced file**, with "No
  printer of this Onshape group can be sent to." and "To add one, press No printer at the top
  of the panel."
- **One printer**: the printer connector "Shop" with "Shop H2S", which keeps three nozzles
  (0.6 mm High Flow; 0.6 mm standard named TPU; 0.6 mm standard named PA6-CF only). The
  Onshape group has PETG (Structural, Pulley, Draft, for the High Flow nozzle), TPU (Grip and
  Bumper, for the nozzle named TPU) and PA6-CF (Strong, Light and Draft, for the nozzle named
  PA6-CF only). Where there is one printer, its name is plain text on the Layout and Send
  steps, with no choice.
- **Several printers**: the first mockup's case (two printer connectors, five supported
  printers, the badge, Shop P1S with its nozzle not known), plus one printer not supported
  (Shop H2D, two nozzles). The first mockup's variants (a printer connector offline, every kind
  of unsupported printer, another user saved first) stay as links of the index inside this
  setup, and through Make it happen and Next save.
- **Printers' states** and **Make it happen** list only what makes sense in the chosen setup
  (each option and group is marked for its setups); a menu with nothing left is disabled and
  greyed, which is Printers' states with No printer. Next save, Next Add printer, which
  reports and Next pairing work in every setup.
- **The address carries the setup**: `#setup=one&s=printer`. A screen that exists in several
  setups (marked "any setup" in the README, about 40 of them) opens in the one the address
  names; the others open in their own. The index in the bar follows the chosen Setup and
  names, after a link, the setup it will open in when that is another.

### 2. The printer choice at the Send step

The printer choice itself never had a link at its foot; the "Printers" link the owner saw
was at the foot of the printer details, the list the printer-status icon opens, which was on
screen at the Send step. That link is gone, and so is the "Printers" link of the Send step's
no-printer message. Nothing in the wizard's steps links into the configuration from a list.
The one link left from the main panel into the configuration is the as-built "How to pair a
printer" in the printer details when there is no printer.

### 3. The configuration area

- **One level of sections, always in view**: Printers, Filaments, Profiles, Uploaded files,
  History (the five the mockup had). The gear opens the area on Printers; there is no screen
  that is only a menu of sections.
- **At 320 px** the sections are one row of round buttons that wraps onto a second line
  (Printers, Filaments, Profiles / Uploaded files, History). **From 480 px** they are a list
  down the left, 140 px wide, in advanced settings' rail style, with the content to the right
  in one column at most 480 px wide. Both are container queries on the panel's width, as the
  built style sheets use. The page never scrolls sideways.
- **The band**: under the "PenguinSlicer" line with the printer-status icon, a light blue band
  across the panel holds "Configuration", **Close configuration** at its right (the same place
  on every configuration screen, the one way out) and the line that says where the user is:
  "Configuration, 6238 (Popcorn Penguins) › Profiles › Strong of PA6-CF". The wizard has no
  band and no section list, so the two cannot be mistaken; everything stays light and at
  PenguinCAM's sizes.
- **Items**: a printer, a printer connector, a filament, a profile and Add a filament each open
  one step below their section, with a return button at the top named for the section ("‹
  Printers", "‹ Profiles"). Nothing is deeper. The printer connector and the printer, which
  had no screens of their own (their actions were inline in the Printers list), now have
  screens; the pairing form, Add a printer and the For download forms still open in place in
  Printers; rename, the access code, the IP address and remove open in place on the item's
  screen.
- **Unsaved changes** keep the first mockup's rule and words: any way off a screen with a
  change not saved (the return button, another section, Close configuration, the link "Change
  its profiles in Profiles") first asks "Leave without saving your change to PETG?" in a
  yellow strip at the bottom of the panel, with **Leave** and **Cancel**.
- **History** keeps its content and look; it gains the printers' entries for kept nozzles.
- "Back to configuration" is gone everywhere, including the button that "another user
  removed it" left after a save; that one is now named for the section ("‹ Filaments").

### 4. A nozzle is not part of the printer

- **A printer's screen** lists **Nozzles kept for** the printer: size, flow, and the optional
  name, with Remove in place (a printer keeps at least one) and **Add a nozzle** (Size, Flow
  where the model has High Flow nozzles and the size is not 0.2 mm, and Name, optional). Above
  the list, "Fitted now: 0.6 mm standard nozzle, as Shop H2S reports it." When the fitted
  nozzle matches two kept ones, the page names both ("It may be the one named TPU or the one
  named PA6-CF only. The printer cannot tell them apart."); with one named match, "That
  matches the one named TPU."; with no report yet, "Fitted now: not known. PenguinSlicer reads
  it when the printer connector reaches the printer."; for a printer that does not report its
  flow, "It does not report the flow."
- **A profile names its nozzle**: the Profiles list shows "For a 0.6 mm standard nozzle, the
  one named PA6-CF only" under each profile, and a profile's screen has a **Nozzle** row (Size,
  Flow, and **Kept nozzle**, offering the names the Onshape group keeps for that size and flow)
  with its own Save. Its print settings are listed for each model of the Onshape group's
  printers with the profile's nozzle ("Bambu Lab H2S, 0.6 mm standard nozzle · Shop H2S"), and
  change when the nozzle is saved.
- **In the wizard the nozzle follows the profile.** The Settings step shows a grey line under
  the Profile menu: "For a 0.6 mm standard nozzle, the one named PA6-CF only." The printer
  type sliced for is the chosen printer's model with the profile's nozzle. The printer choice
  shows, under a printer whose fitted nozzle differs, "Has a 0.4 mm standard nozzle now.
  Structural is for a 0.6 mm High Flow nozzle."
- **At the Send step**: when the printer reports another nozzle, Send is off with "Garage H2S
  has a 0.4 mm standard nozzle, and these parts were sliced for a 0.6 mm High Flow nozzle." /
  "Change the nozzle on Garage H2S, or go back and choose a profile for the 0.4 mm standard
  nozzle." and **Choose another profile** (the Settings step). When sizes and flows match and
  the profile names a kept nozzle, one grey line under the plate-clear line: "This profile is
  for the nozzle named PA6-CF only." A printer that does not report its flow gets "Shop P1S
  does not report its nozzle flow. Check that it has a standard nozzle."
- **Nozzle not known** stays: on the icon and in the printers' rows as before, and at the Send
  step "Shop H2S has not reported its nozzle yet, so PenguinSlicer cannot check it." / "Send is
  off until it does. You can download the file now."
- **Make it happen** has "The nozzle the chosen printer reports": a 0.6 mm High Flow, a 0.6 mm
  standard or a 0.4 mm standard nozzle, or none yet. A printer added keeps the nozzle it
  reports, and the success message says so.

### 5. Everything else stays

Every screen of the first mockup's list opens by its link, but one: `settings-fallback`, the
grey line when a profile's print settings fall back, has no case left under the new model
(see the choices below); the README says so. Links whose fixtures named things the One printer
setup no longer has were moved to things every setup has (PETG in place of PLA), or kept in
Several printers (`conflict-removed` now removes Black PPA). The `screens/` pictures of the
first mockup were deleted; 72 new ones show 36 changed or added screens at 320 and 640 px.

## Choices where the brief and the specs were silent

- **The section row at 320 px wraps** onto two lines rather than scrolling sideways: all five
  sections stay in view at once, which is what the owner asked for, and nothing hides behind
  an edge a user may not think to scroll.
- **The band is light blue, not dark**: the brief keeps the wizard's light look; a tinted band
  with its own border, plus the section list, is enough to tell the area from the wizard,
  whose header is white with the step bar.
- **The location line sits in the band under "Configuration"** rather than beside Close
  configuration, so at 320 px it has the panel's full width.
- **The area opens on Printers**, the first section, since a first screen of sections alone is
  gone.
- **Printer connectors and printers got item screens**, because the brief lists them as items
  and a printer's kept nozzles need a screen; the forms to pair and to add a printer stay in
  place in Printers, where the printer connectors are, so they are no deeper.
- **A printer connector's head in Printers opens its screen**; its printers stay rows under it
  in Printers (not only on the connector's screen), so a printer is always one step from its
  section.
- **Kept nozzles are printers' data, not configuration**: adding or removing one is a printers'
  entry in History (like adding a printer) and Put back does not change them, since a nozzle
  belongs to a physical printer as the printer itself does.
- **The model's word "High Flow" is offered only for models that have one** (not the A1),
  and a 0.2 mm nozzle is always standard, as the first mockup's printer types were.
- **A nozzle not known no longer greys a printer in the printer choice**: the slice no longer
  depends on the printer's nozzle, so the printer can be chosen and the parts sliced; only Send
  waits for the report.
- **A printer type for download keeps its own nozzle** ("Bambu Lab X1 Carbon, 0.4 mm standard
  nozzle") and is sliced as listed; the profile's nozzle governs printers only. The brief
  speaks of printers; making For download a model only would change the For download screens,
  which the brief did not ask for.
- **The change of printer at the Send step that a printer does not allow** was a layer height
  too large for the other printer's nozzle; since the nozzle no longer changes with the
  printer, it is now a bed temperature above the other model's hottest bed (an invented sample
  per model). The faked slice service refusal on save now reads "Layer height 0.42 mm is more
  than a 0.4 mm nozzle prints, at most 0.28 mm."
- **A new profile takes a nozzle**: Save as profile copies the base profile's nozzle (the
  dialog says "It is for a 0.6 mm High Flow nozzle, as Structural is."); a filament added from
  the catalog gets one Standard profile for the first printer's fitted nozzle, or the built-in
  default's 0.6 mm High Flow nozzle without a printer.
- **The per-flow filament fields** (one value for each nozzle flow) stay as the spec has them,
  though a profile now names one nozzle; whether a profile still needs values for the other
  flow is left to the spec.
- **The configuration area no longer repeats "Config: 6238 (Popcorn Penguins)"** under the
  "PenguinSlicer" line; the band's location line names the Onshape group instead.

## Where the mockup now differs from the specs

The list of what the specs would need if the owner approves:

- [Editing an Onshape group's configuration](../../specs/2026-12-15-editing-a-groups-configuration-design.md):
  - "The configuration area": the header with the title "Configuration" or the section's name
    and the muted line "Shared by everyone in 6238 (Popcorn Penguins).", the list of five
    sections as card rows with summaries, Close configuration at the bottom of the list and
    Back to configuration at the bottom of each section become the band (Close
    configuration, the location line), the always-visible sections (row below 480 px, list
    down the left from 480 px), item screens one step below with a return button named for
    the section; the section summaries are gone. The question before leaving now also guards
    moving to another section.
  - "The configuration button", last paragraph: inside the area the header's second line
    ("Config: …") no longer stays; the band names the Onshape group.
  - "The configuration area", the table: Printers holds printer connectors, printers and
    their kept nozzles, with a screen for each printer and each printer connector; under each
    printer there is no longer "the printer profile it selects". Profiles holds each profile's
    nozzle.
  - "The history": kept nozzles added and removed are printers' entries.
- [Several printers](../../specs/2026-12-15-several-printers-design.md):
  - "The printer-status icon": the printer details lose the quiet link **Printers** at their
    foot; a row's heading names the model and the fitted nozzle ("Bambu Lab H2S with a 0.6 mm
    High Flow nozzle · …").
  - "Which printer a plate starts on" (the no-printer paragraph): the Send step's "No printer
    of this Onshape group can be sent to." loses its link **Printers** and gains "To add one,
    press No printer at the top of the panel."
  - "The printer choice at the Send step", the states table: "Nozzle not known" is no longer
    greyed; a printer whose fitted nozzle differs from the profile's carries a line saying so.
  - "Changing the printer at the Send step": the same printer type means the same model, since
    the nozzle follows the profile; the setting the other printer does not allow is no longer
    a nozzle-bound one.
  - "The order of the Send step's lines": the nozzle's refusal and its two reminders (named
    kept nozzle, flow not reported) take a place, the reminders under the plate-clear line.
  - "The printers' screen, in the configuration area": printer rows open a printer's screen
    with its kept nozzles and actions; printer connectors have a screen with Rename and
    Remove.
- [The wider profile catalog](../../specs/2026-12-15-wider-profile-catalog-design.md):
  - "Which printer profile a printer selects": a printer no longer selects a printer profile
    from its model and nozzle; the printer profile sliced for is the printer's model with the
    chosen profile's nozzle.
  - "What a profile slices with on a printer profile": the fallback to Orca's default and its
    grey line have no case left, since a profile's printer profiles all share its nozzle size.
  - "In the configuration area", Add a filament: the Printer menu lists models, not printer
    profiles; "Not for …" lines name printers by model.
- [Onshape group profiles](../../specs/2026-12-15-group-profiles-design.md):
  - "Terms" and "The Profiles section of the configuration area": a profile names the nozzle
    it is made for (size, flow) and may name a kept nozzle; its screen has a Nozzle row; its
    print settings are listed per model of the Onshape group's printers with that nozzle.
  - "The Settings step": a grey line names the profile's nozzle.
  - "Save as profile": the new profile takes the base profile's nozzle, and the dialog says so.
  - "What the printer is told at Send": the check is the printer's reported nozzle against the
    profile's.
- [Other Bambu Lab models](../../specs/2026-12-15-other-bambu-models-design.md):
  - "Refusals and warnings at Send": a refusal for the nozzle ("… has a 0.4 mm standard
    nozzle, and these parts were sliced for a 0.6 mm High Flow nozzle." / "Change the nozzle
    on …, or go back and choose a profile for the 0.4 mm standard nozzle."), the line for a
    nozzle not reported yet, and the reminders for a named kept nozzle and a flow not reported.

## What was checked, and what was seen

- **Every link of the index in every setup it opens in** (178 openings) at 320, 480 and 640 px,
  by script in `playwright-cli` against `http://127.0.0.1:6240/index.html`: no script error,
  `document.documentElement.scrollWidth === clientWidth` on all 534, no sideways overflow inside
  the panel, the configuration's body, the section list, the band, the wizard's body or
  advanced settings, and the setup asked for in force.
- **A walk by clicks** in each setup at each width: from the Layout step, the gear, each of the
  five sections, a printer's screen and back, a printer connector's screen and back, a
  filament with an unsaved change (the return button asks; Cancel stays; another section asks
  and Leave goes there), a profile and back, Add a filament and Cancel, Close configuration,
  back on the Layout step. Every screen had a way out and every button tried answered. Close
  configuration with an unsaved change asks too, and Leave closes the area.
- **The nozzle flows by script**: adding a named nozzle (listed, flashed, in History);
  changing a profile's nozzle and saving (its print settings follow); the Send step's mismatch,
  Choose another profile, a TPU profile, then Send on with "This profile is for the nozzle
  named TPU."
- **Pictures looked at**: about 40 of the 72 in `screens/` and two dozen more at 480 px, among
  them every new configuration screen, the Send step's nozzle lines in each setup, the printer
  choice opened, the no-printer icon and Send step. One fault was found and fixed: a profile
  for a High Flow nozzle listed print settings for the A1, which has no High Flow nozzle; that
  row now says "PenguinSlicer cannot slice for a Bambu Lab A1 with a High Flow nozzle."
- **Words**: `contracts/scripts/check_user_words.py` does not read the mockup, so the new
  sentences were read against the brief's rules (no bare "group", no "student", "mentor" or
  "team", no "plate" for the user's work, no distance for the printer connector's computer, no
  contraction, no IP address, only the last four characters of a serial number); a search of the
  new strings found none of the forbidden words.

## What does not work

Nothing found broken. Known limits, as in the first mockup: the guide links ("How to start
it.", "What this changes on the printer", "How to check") go nowhere; nothing is kept after a
reload; the index's fixtures name invented things, so a link opened in a setup it is not marked
for opens in its own setup instead. Kept nozzles are not undone by Put back, by choice (above).
