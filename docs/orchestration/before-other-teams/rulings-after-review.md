# Rulings after the first review of the six specs

A working file for the sub-agents who revise the specs. The six specs were written apart
and disagree where they meet. These rulings settle each meeting point; every spec is
revised to them. Where a ruling and a spec's text differ, the ruling wins. The reviews are
in `reviews/` beside this file; `reviews/whole-set-review.md` is cited as M1 to M12 (must
fix), H (should fix) and P (decisions to put to the owner). Letters for the specs: S several
printers, E editing a group's configuration, C wider profile catalog, G group profiles,
O other Bambu Lab models, Y Sentry.

The owner has said a spec may run to 400 lines; set aside findings that ask for cuts only
to reach 300.

## The model the six specs share

1. **A printer profile** is an Orca printer profile together with a nozzle flow (standard
   or High Flow): C's definition, in every spec, stored as two fields wherever one is
   stored. "Orca printer profile" is the name for Orca's own profile alone. (M2)
2. **A group's filament names a catalog filament** (C's folded filament, of which there
   are 233), never one printer's filament profile. For a plate, the slice service takes the
   filament profile of that catalog filament that fits the plate's printer profile. **A
   group's filament profile's parent is a catalog filament** too, so it has a form on every
   printer profile the catalog filament fits; its checks at a save run for each printer
   profile the group slices for. E's "Add a filament" asks for no filament profile per
   printer profile. (M3)
3. **The printer profiles a group slices for come from its printers:** each printer's
   reported model and nozzle select one (C's rule). Nobody adds a real printer's printer
   profile by hand, and adding a printer does not write the configuration document. The
   configuration document lists only the printer profiles a group enabled **for download**
   (a group with no printer, or one that downloads for a printer it has not paired). A
   group that never saved and has no printer slices for the built-in default's printer
   profile, the H2S with the 0.6 mm High Flow nozzle, as today. (M11)
4. **S owns the one rule for the printer profile a plate is laid out and sliced for,** for
   groups with printers and without: the printer this user last sent to in this group if it
   still exists; else the group's first printer by name that is connected; else its first
   printer by name; else the first printer profile enabled for download; else the built-in
   default's. S's printer choice lists the printer profiles for download beside the
   printers. E and C link to S's rule and state none of their own. Where a user changes the
   printer before any slice exists is an owner's choice in S (below). (M5)
5. **A profile always has a form for every printer profile.** A configuration profile
   holds its name, its purpose, its replaced settings, and a process profile for each
   printer profile where a user chose one. Where none is chosen, C's rule fills it when
   needed, without saving: the process profile of the same name before " @" where one fits
   that printer profile, else Orca's default process profile for that printer profile; the
   replaced settings are kept. When the rule falls back to the default, the Settings step
   says so in one line (C writes the sentence). No sentence anywhere says a profile "is not
   set up" for a printer, and no printer is greyed for that reason. E owns the shape, C the
   rule, G the screen where a user sees and changes a profile's process profile for a
   printer profile. (M4)
6. **The configuration area's sections, owned and named by E:** **Printers** (S's screen:
   printer connectors and printers; under each printer C's line of the printer profile it
   selects; then C's list of printer profiles enabled for download), **Filaments** (the
   group's filaments, the catalog's and the group's own filament profiles alike; "Add a
   filament" opens C's search of the catalog filaments, the one way a filament is added;
   rename, colour, place and remove live here), **Profiles** (G's screen: the entries of
   the Profile menu under their filament; rename, remove, and each profile's process
   profile for each printer profile, chosen from C's list), **Uploaded files** and
   **History**. There is no "Slicer profiles", "Profiles made here" or "Print settings"
   section and no tabs named like a section. Removing a filament names the profiles that
   go with it and asks once. (M6, P2, P7)
7. **E owns the document's shape and every save.** One shape (E's format 2, revised to
   rulings 1 to 5), hidden identifiers for a filament, a profile and a group's filament
   profile so that a rename changes only the name shown, one list for the group's filament
   profiles with one limit (40), and no list no spec fills. G writes into that shape. One
   rule when another user saved first, E's: the screen keeps the user's entries and says
   who saved and when, with "Save again"; nothing merges silently, from any screen. A save
   that adds or changes a group's filament profile, a profile's replaced settings or its
   chosen process profiles is checked by the slice service before it is written (every
   other save needs no check), and is refused while the slice service cannot be reached; E's details say so.
   (M1, M7)
8. **S owns one table of a printer's states in the printer choice** (free, printing, not
   connected, nozzle not known, model not known, model outside the profile catalog, cannot
   be sent to, a model not yet seen), with for each: whether it can be chosen, what its row
   reads and the line shown, in a group with one printer and with several. O and C supply
   the words for their rows in their own specs and place nothing themselves. A printer
   whose model is outside the profile catalog cannot be chosen; a printer that cannot be
   sent to can be chosen for download. (M8)
9. **Only an entry the profile catalog no longer holds is refused.** An entry the offered
   list dropped still slices for a group that uses it, marked "No longer offered"; the
   slice service does not read the offered list. The lost state reads "PenguinSlicer can no
   longer slice with this filament." (and the like for a process profile and a printer
   profile, each with what the user does next). G follows C. (M9)
10. **One printer connector release, one restart.** The changes S, O and Y make to the
    printer connector ship together; S's section on the upgrade owns it and says what the
    relay does with a printer connector of before; O and Y link to it. The top document
    says so. (M10)
11. **What may go to Sentry.** Never: a part's name, a printer's serial number, a
    printer's address, an access code, free text of an error (an exception's message,
    Orca's sentences, a failed step's output). Allowed, as the owner allowed a user's name
    and a document's name: the names a group gives its printers, printer connectors,
    filaments and profiles. Y's fixed list of fields names each allowed field; its
    planted-value test plants a part name and a serial number in every other field. A
    deploy step that fails sends its name and exit code, not its output. (M12, Y's review
    M3)
12. **What rests where, said plainly in S.** A printer's serial number, address and
    access code rest in its printer connector's settings file. The state bucket and the
    relay's records hold none of them; the relay's memory holds an address or an access
    code only while a change passes through, and no part of a serial number. The log
    bucket in R2 still holds the printer's messages whole and the printer connector's
    lines, serial numbers and addresses among them, because the owner said everything may
    go to R2 for calibration runs, where deletion is under control. S says this as the
    design and does not write "nowhere on the server" without it. (S's review M1)
13. **Changes to printers are in the History** (who added, renamed or removed which
    printer or printer connector, by name; never a serial number, address or access code).
    S writes them through the record E owns. (P5)
14. **The first report of a printer whose model is not yet seen sends one Sentry error,**
    so the owner is mailed once for each such model: it is a calibration run waiting. (P6)

## Choices to put to the owner, each in its spec with its backing

Each as its own section: what it is, what the code does today with figures, each option
with its cost and what a user sees, a recommendation, what is not known.

- **S:** who may send to a printer at someone's home (already there); **where the plate's
  printer is chosen** (only at the Send step, as the owner's feedback describes, against
  also on the Layout step's line of figures, which already names the printer: plates
  differ in size by printer, so a user who knows the target would otherwise lay out and
  slice once for the wrong one) (P1, S's review M5).
- **E:** "Put back" in the History (already there). The gear in place of the reload glyph
  stays decided and goes to the mockup round; say what the reload glyph did.
- **C:** whether process profiles are enabled one by one (already there); **a filament
  with no High Flow form on a High Flow nozzle** (hidden, against offered with the
  standard form as Orca does, with the count of filaments lost on a P1S 0.4 mm High Flow
  nozzle and Generic PLA and Generic PETG among them) (C's review M3).
- **G:** one value or one for each nozzle kind (already there; correct its backing with
  the review's counts); **how a group's filament profile is named and kept** (named by
  the page and removed with the last profile that uses it, against named and kept by the
  user as a thing of its own) (G's review M6); **a temperature far past what a printer
  takes** (a line of warning only, against a refusal past a stated bound) (P3).
- **O:** its three (already there).
- **Y:** **one Sentry project with the front server the only sender, against two projects
  with the page sending for itself as on the statbotics mirror,** with what each loses
  (Y's review M4).

Decided here, not put to the owner: the link to the printers' screen from the printer
details stays (P4); a printer is added only while it is on and its printer connector
reaches it, and S's "What the owner must do" says so for the printers at people's houses.

## For every reviser

Apply every must-fix and should-fix finding of your spec's own review and every finding of
the whole-set review that names your spec, as ruled above; apply a note where it is cheap.
Where a finding and a ruling differ, the ruling wins. Where a finding needs a decision
that neither the review nor these rulings make and that a user would feel, make it an
owner's choice with its backing; otherwise decide it and say so in your final message.
Keep the spec to 400 lines at most, moving builder's detail to the details file. Keep the
two files agreeing. After editing, read both files once from the top.
