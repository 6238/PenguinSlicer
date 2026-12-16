# Feedback round 3: review of the three model changes

Adversarial review, Wed 2026-12-16, of the owner's three decisions of
[owner-feedback.md](../owner-feedback.md) section 7 as the editor wrote them
([what was applied](../feedback-round-3-applied.md)): A, the configuration stores an Onshape
group's differences from the built-in default; B, filament changes are stored in the profile;
C, G-Flex PETG is an entry of the built-in default, and a profile made on the page can be
copied into it.

Files, by the letters used below:

- **E** [editing design](../../../specs/2026-12-15-editing-a-groups-configuration-design.md),
  **Ed** [its details](../../../specs/2026-12-15-editing-a-groups-configuration-design-details.md)
- **G** [group profiles design](../../../specs/2026-12-15-group-profiles-design.md),
  **Gd** [its details](../../../specs/2026-12-15-group-profiles-design-details.md)
- **C** [wider profile catalog design](../../../specs/2026-12-15-wider-profile-catalog-design.md),
  **Cd** [its details](../../../specs/2026-12-15-wider-profile-catalog-design-details.md)
- **Yd** [Sentry details](../../../specs/2026-12-15-sentry-design-details.md)

Code read against: `front/src/penguin_front/configuration.py` and
`default_configuration.json`, `contracts/configuration.md`, `contracts/plate-configuration.md`,
`slice/src/penguin_slice/profiles/own/filament/Polymaker_G-Flex_PETG__BBL_H2S.json`,
`delivery/relay/penguin_delivery_relay/plate_fit.py`, `wizard/src/printer-sentences.js`, the
pinned Orca's `PrintConfig.cpp`, the
[G-Flex plan](../../../plans/2026-12-14-g-flex-petg-filament-plan.md) and
[the G-Flex design](../../../specs/2026-12-13-g-flex-petg-filament-design.md).

Severity is strict: **must-fix** means a user is told something false or loses work, an entry
cannot be sliced or is silently changed, two documents contradict each other on what gets
built, or a built behaviour is lost without being listed. Counts: 8 must-fix, 17 should-fix,
8 notes.

## Must-fix

1. **A saved format 1 document's G-Flex PETG: two rules, two outcomes, one of them loses the
   filament.** Ed 213-225 and E 323-326 match a format 1 filament to a built-in default
   filament "by `name` and `catalog_filament`", where `catalog_filament` is the filament
   profile's name before `" @"`. The built G-Flex PETG names `Polymaker G-Flex PETG @BBL H2S`
   (`default_configuration.json`), so its `catalog_filament` is "Polymaker G-Flex PETG", not
   the new entry's "Generic PETG" (Gd 182-183): by the rule it does not match and becomes an
   `added` filament on the own filament profile, the built-in default's G-Flex PETG is then
   left out for that Onshape group by the name rule (Ed 181), and when the own filament
   profile leaves the catalog (Gd 200-202) the filament is lost. Ed 225-227 says the opposite
   in one sentence: it "matches the built-in default's G-Flex PETG by its name, as any
   filament". *Fix:* state the one rule (a format 1 filament whose profiles name an own
   filament profile matches the built-in default entry that replaced it, by name alone), and
   a test: today's default file, saved as an Onshape group's format 1 document, converts to
   no differences, and its G-Flex PETG is the built-in default's entry with its
   `filament_overrides`.

2. **PenguinSlicer's history entries say things that are false for some Onshape groups.**
   E 211-213 and Ed 323-327 merge every item of the built-in default's `changes` into every
   Onshape group's history, whatever the merge did for that group. "PenguinSlicer · Added
   the filament G-Flex PETG." shows for a group where the entry is left out because its own
   entry holds the name (E 192-193), which is exactly the source group of every copied
   profile (G 243-245); a "removed" line shows for a group that keeps the dropped entry as
   "No longer offered" (E 187-189); a "changed" line shows for a group whose own value wins
   (E 184-186). *Fix:* requirement: a PenguinSlicer entry is shown to an Onshape group only
   when the change reached its configuration, or its line says what happened there ("…, kept
   out because this Onshape group has its own Low fan"); a front server test for each of the
   three cases.

3. **Put back's question and its history line say "as it was", which is false once the
   built-in default has moved.** E 217-226: the question is "Put the configuration back as it
   was after Alex Chen's save…" and the entry "Put back the configuration as it was on Tue
   Dec 15", but what is restored is that day's differences over the default as it is now: a
   filament PenguinSlicer added since stays, a default entry dropped since (and not used by
   the old differences) does not come back, and a default field changed since has its new
   value. The result can be a configuration that never existed, and no sentence tells the
   user. *Fix:* when `default_version` differs from the one current at that save (keep it in
   the entry's head), the question says so in one short sentence ("PenguinSlicer's own
   changes since then stay."), and both sentences say "this Onshape group's changes" rather
   than "the configuration as it was"; a wizard test for both forms.

4. **A value equal to the catalog filament's on the plate's printer is dropped from the
   profile, which silently changes what other printers print.** G 203 ("A value equal to the
   catalog filament's is not kept"), Gd 104-106 and Gd 317-318: the comparison is with the
   filament profile of the plate's printer profile only. G 190-192 promises the opposite: "A
   changed value prints as typed on every printer profile", with flow limit 15 as its
   example. A profile holding flow limit 12 (set on an A1, whose catalog value is 8) loses
   it when any user presses Replace from an H2S plate, where Generic PETG's is 12 (the build
   takes "the starting profile's" changes and leaves out each equal value), and the A1 goes
   back to 8 with no notice. *Fix:* requirement: a save never removes a changed filament
   setting the user did not touch in this save, and a value the user typed is kept even when
   equal on this printer; a wizard test with two printer profiles whose catalog values differ.

5. **Which of G-Flex PETG's built values are lost is not determined, and the design and its
   details disagree.** G 232-234 gives a closed list of what stays Generic PETG's: the
   filament id, the vendor and the recommended range. Gd 192-196 adds "each replaced setting
   the classification does not offer (the builder lists them in the change; the hole and
   counter coefficients are among the candidates)". The built own file replaces 28 settings;
   those on no page of Orca's filament tab (candidates: the eight `hole_*`/`counter_*`,
   `impact_strength_z`, `temperature_vitrification`, `filament_velocity_adaptation_factor`,
   `filament_prime_volume`, `filament_tower_ironing_area`) would silently become Generic
   PETG's. The fast test (Gd 196-197) compares only the offered ones, so it cannot show a
   loss. *Fix:* the design lists by name every replaced setting that is not carried over and
   what each does in the sliced file; and one real-Orca check: the same part sliced with the
   own filament profile and with the new entry on the H2S 0.6 mm High Flow nozzle gives the
   same G-code but for the lines the design lists.

6. **The copy command, as G words it, writes a second filament of the same name into the
   built-in default.** G 241-242 and Gd 299-301: the profile goes under the built-in
   default's filament of the same name *and* catalog filament, "else as a new filament".
   When the default holds a filament of that name on another catalog filament, the command
   adds a second filament of one name, against the entry's rule (Ed 115, `name` unique;
   rule 4 of `contracts/configuration.md`). The refusal stated covers only a profile name
   inside the target filament. Nothing is said for a source filament marked "No longer
   offered" or lost, or a `processes` entry the catalog lost. *Fix:* the command refuses,
   naming the reason, when the filament's name is held on another catalog filament, when the
   catalog filament or a chosen process profile is lost or not offered, and when the written
   file would break any rule of the built-in default; the test below (finding 7) covers each
   refusal.

7. **The round-trip test cannot fail on most of what the command does.** G 247-249 and
   Gd 305-310 compare only `overrides`, `filament_overrides` and `processes` of one profile
   under an existing filament. It does not exercise the "new filament" path (name, colour,
   catalog filament copied), the refusals, the id, `default_version` and `changes`, or that
   the written file passes the built-in default's own rules and the slice service's check;
   and "the plate configuration the page would build" is computed for no stated printer
   profile. A command that dropped the filament's catalog filament on the new-filament path,
   or wrote a duplicate id, would pass. *Fix:* the test names its cases: under an existing
   filament and as a new filament; the written file checked by the default's rules; the
   plate configuration compared for each printer profile the source Onshape group slices for
   and for one it does not; each refusal produced on purpose.

8. **A built-in default entry reaches every Onshape group on every printer profile with no
   check, where a profile made on the page is checked at its save.** G 196-203 and Ed 205-211
   check a page's save for each printer profile the Onshape group slices for. The built-in
   default's entries (G-Flex PETG's `filament_overrides`, a copied profile) pass through no
   save, and G-Flex PETG now "fits every printer profile Generic PETG fits" (G 233-234), with
   values that are differences from the H2S's Generic PETG file laid over other printers'
   Generic PETG files, a mix Polymaker never published and nothing has sliced. The only tests
   are the entry against the own file and one real slice on the H2S 0.6 mm High Flow nozzle
   (Gd 394-399, 406). After an Orca upgrade drops a setting the entry holds, every Onshape
   group is told to "Drop this setting" itself (G 258-262) for an entry it never made.
   *Fix:* requirement: every profile of the built-in default passes the slice service's check
   for every catalog printer profile its catalog filament fits, as a fast test in the slice
   service's suite beside today's check of the configurations' profiles; G's risks say that
   G-Flex PETG on any printer but the H2S is untried, or the entry is limited to the H2S by a
   stated means.

## Should-fix

### A. Differences from the built-in default

9. **Two filaments of one name in the merged configuration.** E 192-193 and Ed 181 leave a
   built-in default entry out only when an *added* entry holds its name. A group that renamed
   a default filament ("PETG" to "Tough") and then meets a default that adds "Tough", or a
   default that renames one of its entries to a name a group's renamed default entry holds,
   gets two entries of one name; a default that renames an entry the group changed, to a
   name a group's added entry holds, loses the group's changes and profiles under it without
   a word. Whether rule 4's "two filaments of one name" is judged on the merged configuration
   is not said (Ed 197-203 speaks of the limits only). *Fix:* one rule for every clash of
   names in the merged configuration, saying which entry shows and that no entry holding an
   Onshape group's differences is ever left out; tests for the three orders.

10. **A default drop can leave an Onshape group with no filament, or a filament with no
    profile.** E 187-191: a dropped entry "simply leaves" for a group that does not use it. A
    group that removed every default filament but one and changed nothing on it has none
    left when the default drops that one; the same for the last profile of a filament. The
    page's guard ("The configuration needs at least one filament.", E 131-132) covers only a
    user's own removal. *Fix:* a dropped entry also stays (marked) for a group it would leave
    with no filament or no profile; a merge test.

11. **A format 1 document's fields equal to the old default become the group's own changes
    once the default moves.** Ed 213-222 compares the converted document with the built-in
    default as it is at each read (E 324 says "first reads", Ed 214 "at each read until the
    first save": pick one). After the default changes a field, a group whose format 1
    document still holds the old value has it recorded as `changed`, so it stops following
    the default though it never chose that value, and the result differs from read to read.
    *Fix:* a field of a format 1 document equal to today's format 1 default file (which stays
    in the repository) is never a difference; a test converting a copy of today's default
    against a changed format 2 default.

12. **`order` and whole-field replacement freeze more than the group changed.** (a) Ed 174:
    `order` is "as last saved"; if every save writes it, a group that saved only its units
    stops following a change of order in the default, against E 194-195. *Fix:* `order` and
    `profile_order` are present only when the group moved an entry. (b) Ed 173: a changed
    field "replaces the built-in default's field whole", so one process profile chosen for a
    group's X1 Carbon on Structural stops every later default choice for that profile on
    other printer profiles (the backlog's "Nozzle options" is exactly such a change), and one
    changed setting stops every later default change to `overrides`. E 370-371 states the
    risk but not this breadth. *Fix:* requirement: a group's choice for one printer profile,
    or change of one setting, does not stop the default's later values for others reaching
    it; a merge test.

13. **Put back that fails the slice service's check, or passes a limit.** Ed 205-211 sends
    every profile a save changes to the check; a Put back changes many at once, and one old
    setting a newer Orca dropped refuses the whole Put back with `422`, shown as "a failure
    of PenguinSlicer" (E 145-146), while the same profile read normally gets the page's own
    "Drop this setting" path (G 258-262). The same for a Put back whose differences, over a
    default that has grown, pass 20 (Ed 197-199), and for the slice service unreachable. The
    design is silent on all three. *Fix:* say what a user sees in each; the smallest is that
    a Put back is not checked and not limit-refused (it restores what was once accepted, and
    the lost marks cover the rest), with a test.

14. **The page cannot do what Ed 273-275 says.** "The page computes the differences from the
    configuration it edits and the built-in default it read", but no route returns the
    built-in default (Ed 265-270: merged configuration, differences, `default_version`). The
    *proposed* alternative (the page edits the differences by id) is the only one that works,
    and with it a default change arriving between a page's read and its save is harmless.
    *Fix:* make it the rule, not a proposal, and add the test: a save based on a read of
    before a default change writes only the user's one change.

15. **Identifier spaces overlap, and rule 7 then turns a whole stored document unusable.**
    Ed 130-134: a default id is 1 to 16 of `[a-z0-9]`, a page's is 8 random of the same, a
    converted one 8 of base 32. Rule 7 (Ed 188-189) makes a stored document invalid when an
    added entry's id is one of the built-in default's, so a later default id (the copy
    command's "new fixed id", Gd 298) equal to any group's id serves that group the bare
    default with "cannot be used". Unlikely, but nothing prevents it and no one can see every
    group's ids. *Fix:* reserve a form for default ids that the page and the conversion never
    make (for instance a leading `d` and a length other than 8), held by a test on the
    default's file and on the page's id maker.

16. **Two front servers with two defaults during a deploy.** E 315-337 holds the overlap only
    for the document's format. At any later deploy that adds a default entry, a page's reads
    alternate between servers for up to 48 seconds; a plate just set to the new filament is
    told "… is no longer in the configuration." by the older server and moved (E 256-259).
    *Fix:* the page ignores a configuration answer from a front server older than one it has
    already heard from (the same version header the quiet retry uses, Ed 253-255); a wizard
    test.

17. **The test "`changes` grown with `default_version`" cannot fail as stated.** Ed 326-327:
    a fast test has no earlier `default_version` to compare with. *Fix:* tie them in the
    file (the version is derived from the last item of `changes`, or the test compares with
    the file at the merge base in the check script run before a merge).

### B. Filament changes in the profile

18. **Whether "Add a filament" is checked by the slice service is not stated.** E 148-152,
    G 196-198, Ed 205-207 and Gd 283-286 agree on the trigger's words ("adds or changes a
    profile's `overrides`, `filament_overrides` or `processes`"), but a filament added from
    the catalog brings a new profile with all three empty: by id it is added, by content
    nothing is. E 151 lists "a rename, a colour, a removal" as unchecked and is silent on
    adding. So whether a filament can be added while the slice service is unreachable is the
    builder's guess. *Fix:* one sentence in E and the same in Ed and Gd (a profile whose
    three fields are empty is not sent), with the front server test.

19. **A profile tuned on one nozzle flow prints the catalog filament's value on the other,
    and in two cases nothing says so.** G 83-89: the note shows only in advanced settings and
    in Profiles, not on the Settings step, so a user on a standard nozzle who picks "PETG
    240" tuned on a High Flow one prints at 255 °C unwarned unless advanced settings is
    opened. And "neither shows where the catalog filament lists one value, as on an A1"
    (G 88, Gd 79-81): on an A1 (standard) a value held under `high_flow` is not applied and
    no note exists at all. G 190 ("prints as typed on every printer profile") is also only
    true within one flow. *Fix:* requirement: wherever a profile holds a value the plate's
    printer profile will not print, the Settings step says so in one line while that profile
    is chosen; the one-variant case stated either way with its test; G 190 reworded.

20. **"Whether a fan setting is one Orca keeps per nozzle flow" is answered by the source
    Gd cites, and the design still calls it not settled.** G 310-311. The pinned Orca's
    `filament_options_with_variant` (`PrintConfig.cpp`, 38 names, 36 besides
    `filament_extruder_id` and `filament_extruder_variant`, as Gd 132-133 counts) holds
    `during_print_exhaust_fan_speed` and `complete_print_exhaust_fan_speed` and none of
    `fan_min_speed`, `fan_max_speed`, `overhang_fan_speed`, `additional_cooling_fan_speed`:
    a changed part-cooling fan value holds for both flows (the built G-Flex file agrees, one
    value each). *Fix:* state it and drop the risk; the example note "Low fan changes this
    for the High Flow nozzle only." (G 86-87) then needs another profile name, since a fan
    change never shows it.

21. **No shape carries the filament's and the profile's names to the slice job's line.**
    Gd 339-341 and Yd 270 give the line `filament_name`, `profile_name`, `filament_id` and
    `profile_id`, and the report of sends reads them (G 211-213, Gd 324-327). The slice
    service "never reads a configuration" (G 183), the plate configuration gains "one
    optional field" (Gd 238-244), and no change to the page's submit to the front server is
    listed. *Fix:* say who supplies them (the page's submit carries the two ids and the
    front server reads the names from the merged configuration, so no page text is trusted),
    in the wizard and front server contract's "To be built", with a test.

22. **`filament_id` names two things.** Gd 339 uses it for the configuration's hidden
    identifier of a filament; Gd 249, Gd 323, the sliced file's summary and the relay's
    `needs.filament_id` use it for Orca's id (`GFG99`). The report of sends joins the two
    lines. *Fix:* another name for the configuration's (the stored plate's too, Ed 363).

### C. G-Flex PETG and the copy

23. **The Send step's behaviour for a G-Flex plate changes, and printer delivery's guide is
    not in the differences.** Built: a G-Flex plate carries `PMPE20`, matches no spool's id,
    and falls to every PETG source (loaded, else first AMS slot); the guide tells the owner
    to set the G-Flex slot to "any but Generic PETG"
    ([the G-Flex design](../../../specs/2026-12-13-g-flex-petg-filament-design.md), "The
    Send step and the G-Flex spool"). New: it carries `GFG99` and prefers a Generic PETG
    slot (G 227-229), so with the guide followed it now steers to an ordinary PETG spool
    when one is set to Generic PETG. G 345-351 lists the preference but not the guide, and
    Gd 500-501 lists the wizard's, front server's and slice service's guides only. The
    owner's decision of Mon 2026-12-14 was "nothing built" for the Send step until the send
    log gave evidence; this changes the preselection without it. *Fix:* list the guide's
    passage with the advice a user is now given, and say in G's risks that the preselection
    for a G-Flex plate changes before the evidence.

24. **The own filament profile meanwhile shows as a 234th catalog filament.** Cd 137-139 and
    Cd 152 keep it in the wider catalog "as built" while pages of before are served; C 76 and
    C 208 count 233 and "109 filaments fit your printers", and nothing keeps "Polymaker
    G-Flex PETG" out of "Add a filament", beside the default's "G-Flex PETG" with other
    values. As built it is forced High Flow for two H2S profiles; its form in the catalog
    with both flows is not said. *Fix:* it is in the offered list's `not_offered` from the
    first release, fits exactly what it fits today, and is counted nowhere; a test on the
    offered answer.

25. **The release that retires the own filament profile needs the other deploy order.**
    G 277 and Cd 406 deploy the slice service first. In the release that removes the own
    filament profile and the read for pages of before (Gd 200-202), the slice service going
    first leaves the front server of before serving today's default, whose G-Flex PETG then
    cannot be sliced, for the length of the deploy. *Fix:* two releases (the read retired
    first, the own filament profile the release after), stated in Gd, so no order has to be
    remembered (E 317-318's own requirement).

## Notes

26. **Answered by the documents, no change needed.** "Removed" survives a rename because it
    is by fixed id (Ed 130-134, 172); a default that re-adds under a new id shows again,
    which follows from "never reused" but is worth one sentence. PenguinSlicer's entries are
    written nowhere per group and computed at each read from `changes` (Ed 323-327), so a
    group nobody opens for months sees all three changes by date. The merge is done once, in
    the front server (Ed 177-184); the wizard, the copy command and the history's lines read
    the merged result; the slice service reads none; a page of before reads today's
    unmerged document, which is stated (E 332-335). A plate configuration with a field the
    slice service does not know is refused (`contracts/plate-configuration.md` 78), so a
    slice service of before never slices a profile's filament changes as the plain catalog
    filament. The plate-clear line already takes the stored plate's filament name
    (`wizard/src/printer-sentences.js` 118), so "G-Flex PETG is loaded" is kept.
27. **Dates.** A PenguinSlicer entry carries its commit's date with no time (Ed 106, 118);
    it reaches users at the deploy, and its place among entries of the same day is not
    defined. Whether these entries count toward the 100 kept, and whether a new Onshape group
    sees entries from before it existed, is not said.
28. **"No longer offered" now names two things** (C 42-43: the offered list dropped it;
    E 187-189 and C 240-242: the built-in default dropped it), and C's table (233-237) has no
    row for a dropped *profile*, so its line in Profiles is undefined.
29. **Printer profiles for download and the units are not differences in the same sense.**
    `download_printers` is the whole list (the default has none, Ed 170); `upload_units` set
    back to the default's value is forgotten and follows the default again (Ed 169). Both
    are fine today; a default that gains a printer profile for download has no rule.
30. **A plain string for a per-flow setting** in `filament_overrides` (Ed 123-124,
    Gd 273-275) is neither allowed nor refused in words; the check's list of refusals
    (Gd 377-381) names only the reverse case.
31. **What the printer's own screen shows for a G-Flex print** (Generic PETG's identity
    in place of an id it does not know) is not said; G 205-207 says only "Nothing new". The
    table of names losing `PMPE20` (G 350-351) means a spool that one day reports it shows as
    an id: listed, but not what a user sees.
32. **The report of sends** shows "name not known" for a send whose slice job's line is
    before the span read (Gd 326-327); the relay's `send` line alone no longer tells a G-Flex
    plate from an ordinary PETG one, which the G-Flex design's "without the printer's
    messages" asked of it. Reading slice lines from two hours before the span (the sliced
    file's life) closes it.
33. **Identifying and secret values (owner-feedback sections 4 and 6).** Nothing in E, G or C
    or their details puts a serial number, an IP address or an access code in the
    configuration, the differences, the history, the log line or Sentry (Ed 329-337, 459;
    Gd 343-345; C 303-305). Two things to know: the history's head keeps the user's Onshape
    id beside the name in the state bucket (Ed 304), and the copy command writes a name and a
    purpose that a user typed into the public repository and every Onshape group's menu
    (Gd 295-304), which whoever runs it should read first. The example's colour for PETG
    (`#1f6fd1`, Ed 87) differs from the built `#3a7bd5` with no difference listed; the
    builder should take the built one.
