# The slice service

This guide is for the person who decides whether the slice service is being built
correctly: what it must do, how it does the hard parts, how well it must do them, and what
is still open. It uses the terms of [the plan](../docs/plans/penguin-slicer-plan.md).
[README-details.md](README-details.md) holds what a builder needs: the names in the code,
every error code, every measurement in full and the required tests.

Part of what this guide describes exists and part is still to be built. Each section
about what the slice service does opens with a line that says which, by the phase of the
plan that builds the rest, and elsewhere the sentence itself says it: phase 2 runs
everything on one machine, phase 3 hosts it on Railway. Phase 4 (inside
Onshape) and phase 5 (the real printer) change nothing in the slice service. Stage 1 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
built on Thu 2026-12-17, widened the profile catalog to every Bambu Lab printer with one
nozzle, and let an Onshape group's profiles change filament settings; the sections it
changed say so.

## What it is for

A user of PenguinSlicer lays parts out on a picture of the printer's plate and asks for
them to be sliced. **Slicing** is turning the solid shapes into the printer's instructions,
layer by layer: where the nozzle moves, how much plastic it pushes, at what temperature
and speed. PenguinSlicer does not write a slicer of its own. It runs **Orca** (Orca
Slicer, an open-source slicer; version 2.4.2 is the one in use, called the pinned Orca
below) on a server, with no window. The slice service is the component that does this: it takes a description of one
plate, checks it, runs Orca on it, watches Orca while it runs, and hands back the file the
printer runs, or a plain statement of why there is none.

### What goes in and what comes out

What goes in is a **plate configuration**: the description of one plate. It names the
parts (each a binary STL file, a list of triangles that describe a surface), says for each
**instance** (one placement of a part on the plate; a part printed four times has four
instances) which way up it lies, how far it is turned and where its centre sits, and
names three of Orca's named bundles of settings: **Orca's printer profile** (one printer
type with one nozzle size), a **filament profile** and a set of **Orca print settings**
(how a part is printed: layers, walls, infill, supports, speeds). With them come the
nozzle's **flow** (standard or High Flow), any settings that replace values of the Orca
print settings, and any that replace values of the filament profile. A plate configuration
is a description, not work. The work of slicing one plate configuration is a **slice job**.

What comes out is a **sliced file**: the one file Orca exports for a sliced plate, a
`.gcode.3mf` archive, ready for the printer. The profiles it was sliced with travel inside
it, and whatever sends it to a printer never opens it. With it comes a **summary**: the
file's name, the number of instances, Orca's predicted print time, the filament used in
metres and in grams, the number of layers, Orca's warnings about the plate, the slice
service's own warnings about the parts, and what the plate needs of the printer: the
filament's material and the filament profile it was sliced for (its id, the one a Bambu
printer reports for a spool set to that profile, and its name, such as Generic PETG), the
nozzle's diameter and flow, and the printer type (such as Bambu Lab H2S), each as the
profiles Orca was given state it, so that printer delivery can tell whether the printer is
set up for this plate. The slice
service also keeps, beside the contracts, a table of every filament profile id of its
catalog with the profile's name, which printer delivery uses to name a printer's spool. A number Orca did not report, or a need the profiles do not state in a form
the slice service reads, is left empty and the sliced file is still good. The wizard's Preview step draws its layers from the sliced file itself; the slice
service produces nothing else for it.

Two more things come out of a slice job. While it waits and runs it sends **progress
reports**, and when anything fails the answer is an **error report**: a sentence a user
understands saying what happened, which part or instance it concerns when that is known,
what to do next, and the underlying evidence for the log. Nothing fails in any other
shape.

The shapes are fixed in four contracts, which are all that any other component knows of
the slice service: [the plate configuration](../contracts/plate-configuration.md),
[the sliced file](../contracts/sliced-file.md),
[the error report](../contracts/error-report.md) and
[the progress report](../contracts/progress-report.md).

From phase 2 one thing comes out that belongs to no slice job: the **table of settings**,
which describes each setting a plate configuration may replace. The wizard draws its
advanced settings from it ([Accept settings](#accept-settings)). Since stage 1, four more
answers belong to no slice job, each the same for every user: the profile catalog's
entries for one configuration, the catalog filaments a user may add, one catalog
filament's values for one printer type and nozzle, and the check of an Onshape group's
profiles ([Offer profiles: the profile catalog](#offer-profiles-the-profile-catalog) and
[Check an Onshape group's profiles](#check-an-onshape-groups-profiles)).

### Why it is a component of its own

The slice service owns everything that touches Orca: the profiles Orca is given, the file
Orca reads, Orca's process, Orca's memory, and the reading of everything Orca writes. A
change in a new Orca version is absorbed here and nowhere else.

It is kept ignorant on purpose. It knows nothing of Onshape, of sign-in, of Onshape groups,
of printers or of the configuration. It holds no credentials at all. The reason is that Orca
reads files that strangers upload, and a program that large, reading hostile input, must
be assumed to have flaws; a flaw in Orca, or in the slice service around it, then reaches
no sign-in secret and no stored file of anyone's.

Only one thing sends it requests, the **front server**, the component that the browser
talks to and that signs users in. The **wizard**, the code in the browser, never reaches
the slice service directly; "the page" in this guide is the wizard, open in one browser
tab. The front server passes a **user key** with every request about a part or a slice
job: the signed-in user's Onshape id, which says whose part or slice job this is. The slice
service compares user keys and never interprets them, and refuses a request that carries
none.

```mermaid
flowchart TB
    wz["wizard, in the browser"] --> fr["front server"]
    fr -->|"part, with user key and units"| sl["slice service"]
    fr -->|"plate configuration"| sl
    sl -->|"progress reports"| fr
    sl -->|"sliced file and summary"| fr
    sl -->|"error report"| fr
    sl -->|"table of settings, catalog entries, checks"| fr
    sl -->|"log lines"| fr
    sl --> or["Orca"]
```

It has one interface, a set of web routes called its **HTTP interface**. There is no
command for slicing by hand.

A running slice service is one **slice service process**, and its slice jobs live in that
process's memory. This has two consequences that shape the rest of the design. A restart
forgets every slice job, which is acceptable only because the browser holds the user's
work and can submit it again. And the slice service must run as exactly one process behind
its address: a server that started several worker processes would send a request about a
slice job to a process that never heard of it.

Hosted, that one process runs alone in the **slice container**, a container on Railway
that nothing but the front server can reach. How the containers, the state bucket and the
log bucket (the two stores at Cloudflare R2 that the front server writes) and the browser
fit together is in [the architecture](../docs/architecture.md#the-shape).

## What it must do

### Check a part when it arrives

*Built, as the first part of phase 2.*

The wizard sends each part by itself at the moment the user adds it, and the slice service
checks it then. This puts the refusal where the user can act on it: a part that cannot be
sliced is refused on the wizard's Parts step, as a notification, and is not added, before
the user has laid anything out. The part arrives without a name, so the sentence of a
refusal or a warning on arrival says "This part"; once a plate names it, its warnings name
it.

A check either refuses the part or only warns. The rule that divides them: a finding that
makes a slice impossible or pointless refuses, and a finding that Orca copes with warns. A
warning travels with the part and into the summary of any sliced file made from it.

| What is found | Outcome | What it protects |
|---|---|---|
| The file is empty, too short, cut off, padded, has no triangles, has a coordinate that is not a number, or is not an STL at all (an image, a PDF, a zip or 3MF, an HTML or JSON error page saved under the wrong name) | Refused: the file could not be read as a part | The user, from a slice that fails minutes later with a reason nobody can read, and Orca, from input that is not what it claims to be |
| A text STL | Refused: a binary STL is needed | The strict reader: one format, whose length can be checked exactly against the count of triangles in its header |
| More than 157,284 triangles, or more than 7.5 MB (7,864,320 bytes, a megabyte being 1,024 × 1,024 bytes); a binary STL of exactly 157,284 triangles is the largest part accepted, 36 bytes under 7.5 MB, so the two limits meet | Refused: too detailed | The time the slice service spends reading and checking one part, and the size of one upload |
| 0.1 mm or less in every direction, or in one direction (flat) | Refused: too small, or flat | The user, from a part no nozzle can print |
| Every triangle is a line or a point, or no triangle shares an edge with another, or the surface is closed but encloses no volume | Refused: nothing to print | The same |
| Fits the printer in no orientation at any angle | Refused: too large | The user, before any layout work |
| Holes in the surface, or faces laid on top of each other | Warned | A part with holes is the one that later fails with empty layers, so the warning names it before the slice |
| A closed surface with its faces wound inwards | Warned | The user, who probably has an export problem |
| Every side under 5 mm | Warned: this may be a file in inches read as millimetres | The user, from a print 25.4 times too small |

The test of whether a part fits the printer is deliberately lenient: it compares the
part's least width with the plate's short side, its longest extent with the plate's
diagonal, and its height, so a part it refuses truly fits nowhere. A long part that fits
only along the diagonal passes, and the placement check decides later. A part arrives
before any plate names a printer, so on arrival the test uses the largest printer in the
profile catalog (the slice service's own list of profiles, described below; 340 by
320 by 340 mm as built), and it runs again against the plate's own printer when a plate names
the part. A part too large for every printer is thus refused on the Parts step, and one too
large only for the plate's own printer when the plate is submitted. The owner ruled on Wed
2026-12-02 that this test on arrival stays as built.

Why the last three only warn: the pinned Orca slices an open box, an inside-out box, two
shells, two boxes that pass through each other and a 2 by 1 by 0.5 mm block, and the
**upstream check** (the suite of tests that run the real Orca) proves it. Refusing them
would refuse good prints.

Two things are known limits of the checks, and stay as they are. A part whose surface
passes through itself is not looked for: Orca sliced the cases tried, so nothing is
refused wrongly, and such a part may print as something the user did not mean, with no
warning. And a part whose very first layer is empty (a needle thinner than the nozzle
prints, for example) is not caught on arrival: its slice fails with only the general
sentence, "The slicer could not slice this plate.", because the pinned Orca writes that
reason nowhere the slice service can read.

### Units

*Built, as part of phase 2.*

An STL file carries no units: the same numbers can mean inches or millimetres. So the
units of a part travel beside it as a label, inches or millimetres. For a part uploaded
from a file the label is the user's choice on the wizard's Parts step, which starts at
the value in the Onshape group's configuration; from phase 4, for a part exported from Onshape, it
is the units of the Onshape document.

The rule is that exactly one place applies the scale, and it is the slice service. The
browser reads a part to draw it and to lay it out, and never changes its bytes; the front
server passes the part and its label on untouched. The slice service uses the units in
its checks when the part arrives, so "too small", "too large" and "every side under 5 mm"
are judged on the part's true size, and it applies the scale when it prepares the plate
for Orca: a part in inches is made 25.4 times larger about the file's own origin, before
anything else is measured, while the positions of its instances on the plate stay in
millimetres. The plate configuration carries the units of each part. The slice service
never guesses units. It refuses a part that arrives without a units label, or
with one that is neither inches nor millimetres, and it refuses a plate configuration
that names a part without one. Taking a missing label as millimetres would slice a part
in inches 25.4 times too small without a word. The owner ruled on Wed 2026-12-02 that a
part without a label is refused, as built.

The reason for one place: if the browser rewrote the file, the bytes the slice service
checked would not be the bytes the user chose, and the hash of its bytes, by which a part
is named (see the part store, below), would name something the user never had. With a
label, a wrong guess about units is corrected by changing a label, not by exporting the
part again.

The same file under different units is a different part. A part 2 inches long and a part
2 mm long are different objects with different check results, so the part store keeps
them apart: a part is kept under its user key, its hash and its units together, so the
same file under inches and under millimetres is two parts.

The warning for a part with every side under 5 mm stays. With the label in place it points
at a label that is probably wrong. It is not raised for a part labelled in inches: the
warning exists to catch a file in inches read as millimetres, and a part labelled in
inches cannot be that. The owner ruled on Wed 2026-12-02 that it stays so.

### Keep each part once: the part store

*Built, as part of phase 2.*

The **part store** is the slice service's folder of uploaded parts. A part is uploaded
once, in a request of at most 7.5 MB, and from then on is named by the SHA-256 hash of its
bytes. A plate configuration names its parts by hash and carries no files. This buys two
things: a part is checked when it is added, as above, and slicing again uploads nothing,
so a user who looks at the preview, changes a setting and slices again sends only a small
description each time.

The part store is a cache. The record of a user's parts is the browser's own storage.
Everything about the part store follows from that:

- **A part stays for two hours after it was last used.** Its upload counts as a use, and
  so does each slice that names it.
- **A limit on the disk the part store may take in all.** Past it, the least recently used
  parts of any user are removed, never the part that has just arrived. The limit is a
  setting of the slice service, 1,024 MB unless it is set otherwise: a starting figure for
  one machine, room for about 140 parts of the largest size and thousands of ordinary
  ones. The disk was never measured (see [Unmeasured](#unmeasured)), so the slice
  container's figure is set from that measurement before phase 3.
- **No count of parts for one user.** A user may have several plates at once, one in each
  browser tab, and a count for each user would make one plate's uploads push the other
  plate's parts out. The limit on disk is what bounds the part store. One user with many
  plates can therefore push other users' parts out of it, and those users' pages upload
  them again without their being told; the front server limits how fast one user may
  upload parts, which bounds how much one user can push out.
- **It is emptied when the slice service starts.** Each slice service process keeps its
  parts in a folder of its own, and a starting process removes the folder of one that is no
  longer running.
- **A missing part is not an error the user sees.** When a plate configuration names parts
  the part store no longer holds, the slice service answers once, listing every missing
  hash. The page uploads those parts again from the browser's storage and submits again.
- **A part is found only under its own user key.** Two users who upload the same file each
  have their own entry, so nobody can learn whether someone else uploaded a given file.
- **A user key never names a place on the disk.** Each user key's parts are kept in a
  folder named by a fingerprint of the user key (its SHA-256 hash), never by the user key
  itself, since a user key is a string from outside that could otherwise be made to name a
  folder elsewhere. Two different user keys never share a folder, and the same user key
  gets the same folder in every process, so nothing needs to be remembered across a
  restart.
- **Removing a part never touches a slice job already accepted.** A slice job takes its
  own hold on each part's file when it is accepted.
- **The same part sent again is answered as the first time,** without being checked again,
  and counts as a use.

A part too large to be accepted is refused before its body is read.

### Check a plate before it is sliced

*Built.*

A plate configuration is checked the moment it arrives, before any slice job exists for
it, so a refusal comes back at once and never takes a place in the queue. The checks run
in a fixed order and stop at the first failure:

1. **Its form.** Every field is one the contract lists and has a sound value. A field that
   is not listed refuses the plate, so a misspelled setting is never silently ignored.
2. **Its size.** At most 150 instances, using at most 25 different parts. A plate
   configuration carries no files, and the description itself is at most 1 MB, which
   bounds what one submission can make the slice service read, with all of a plate's
   settings in it; a larger one is refused before it is read.
3. **Its profiles and settings,** described in the next two sections.
4. **Its parts.** The checks on a part have already run when the part arrived, so this
   step only finds the parts in the part store and tests each against the printer the
   plate names. Parts it does not find are all listed in one answer, as above.
5. **Its placement.** Every instance must lie inside the plate, stand no taller than the
   printer can print, and keep its distance from every other instance. An instance lies
   either with one of its part's six axes up or turned by a general rotation the page gives
   it, so that a part can be laid on any face of its convex hull (the shape a sheet shrunk
   round the part would take); the check, and the plate given to Orca, turn it the same way.

A turn that lays a part on a face of its convex hull that is not a face of the part itself (the
face across the open corner of an L-shaped bracket, for one) can leave the part touching the
plate only along edges or at points. Its first layer is then a few strips narrower than any
line the printer lays down (about 0.2 mm wide for the bracket), and the pinned Orca refuses
the plate, with supports off and with supports on, because the part has no first layer; it
slices the plate with supports and a raft. The check accepts such a plate, since it keeps
every rule above, and the wizard and the slice service agree on that. When Orca then refuses it, the
slice service names the instance and says that it touches the plate only along an edge or at
a point, and what to do: lay the part on one of its own flat faces, or turn Supports on and set
Bed adhesion to Raft. A raft alone does not help, and the same is then said, with supports as the
half that is missing. Orca writes its own reason nowhere the slice service can read, so the slice service
finds the instance itself: one whose own faces lying on the plate have almost no area and
whose cut through the middle of the first layer is nowhere as wide as one line of that
layer. A ball or a tube lying on its side also touches the plate only at a point or along a
line, but is millimetres across a first layer up and prints, so it is never named. When
Orca's own warnings name other instances only, the slice service names none and gives the
general sentence with those warnings. A part
laid by a general rotation on a face of the part itself slices, and Orca prints it within
0.6 mm of where the check put it.

The placement rules, with what each protects:

| Rule | Figure | What it protects |
|---|---|---|
| Every instance's footprint stays inside the printable area, less a margin | 3 mm margin | A print that starts at the very edge of the plate |
| On a printer that keeps a corner of its plate clear, every footprint stays away from that corner | 3 mm from the corner, which is 18 mm wide and 28 mm deep, at the front left, on the Bambu Lab P1P, P1S, X1, X1 Carbon and X1E. No other printer in the catalog has one | Orca's refusal of a plate with a part there |
| No instance is taller than the printer prints | The printer profile's height, 340 mm on every printer in the catalog as built, less what a raft lifts the instance (1.34 mm with the built-in default's Structural) | A print that cannot finish. Orca refuses such a plate without a reason the slice service can read |
| Two instances' shadows keep apart, with supports off | 5 mm | Orca's refusal of instances whose paths meet. Every pair of real parts tried sliced 1 mm apart side by side, and every nested plate tried sliced down to 1 mm between real parts, so 5 mm keeps 4 mm to spare |
| The same with supports off and a raft | 8 mm | Rafts that meet, which Orca refuses: a raft reaches 3.5 mm past its instance on every side. With each printer type and nozzle tried, 7 mm sliced; 5 mm and, on a 0.2 mm nozzle, 6 mm were refused |
| The same with supports on | 12 mm | Supports that meet the other instance. Orca's tree supports stand on the plate under every overhang and spread beyond the part. Side by side, 8.5 mm sliced every pair tried; nested, 8.5 mm still sliced but two instances' supports crossed on the first layer, while 12 mm kept every support clear of the other part, of its shadow and of its supports |

An instance's **footprint** is the shape of the turned part seen from above with its
hollows filled in: the shape a rubber band stretched round it would take.
Its **shadow** is the shape the whole part would cast on the plate in light from straight
overhead, the part's true shape seen from above: hollows and holes stay open, and an overhang
counts as far as it reaches, at whatever height it is. The margin is measured on the
footprint, which gives the same answer as the shadow there, since the printable area has no
hollows. The spacing is measured between shadows, so L-shaped parts nest one in another's
corner, a small part can stand in a ring's hole, and a part tucked wholly under another's
overhang is refused, since the shadows overlap. A plate
closer than the spacing is refused with a report naming both instances; with supports on
the sentence says supports need the room. The spacing was measured on eight real parts with
the default set of profiles (described below), side by side and nested, and another part or
setting may need more. So Orca may still refuse
a plate that passed, and then the report names the pair from Orca's own log, says supports
are the likely cause when they are on, and offers spreading the instances out, turning
supports off, or removing some and printing them later. Orca also warns that a nested instance "is too close to
others, and collisions may be caused" on plates it slices and that print well; that
warning travels in the sliced file's summary like any other, and nothing is refused for it.

The wizard's Arrange still packs footprints, not shadows: it never nests one part in
another, and the plates it makes pass, since two footprints the spacing apart hold shadows
at least as far apart. Nesting is done by hand. A wizard that arranges the plate itself must
leave 12 mm between footprints when supports are on.

**How the shadow is measured.** A part of 157,284 triangles makes a shadow that takes
seconds to build as one shape, which is too slow for a plate of 150 instances. So the
slice service never builds it. It measures the distance between two footprints first,
which settles almost every pair: a shadow lies inside its footprint, so two footprints the
spacing apart cannot hold shadows closer. For the pairs whose footprints come closer, it
takes from the part's own surface the edges that can make the edge of the shadow (an edge
where the surface folds over seen from above, an edge of a wall seen edge on, an edge of a
hole in the surface), each part once and each way it is laid once. These edges are the
part's **outline**, and the slice service measures the distance between the outlines of
the two instances. Where the two footprints overlap and the outlines stay apart, it also
asks whether one instance lies wholly inside the other's shadow. Every distance is within
five thousandths of a millimetre of the exact one, the tolerance the contract allows both
checks.

The work of this check is bounded by three figures, whatever the parts and however they
are laid out. Asking
whether one instance lies inside another's shadow costs at most one question for each
square of 2.5 mm of the other's footprint, however many separate pieces the instance is
made of, since two pieces that close together always get the same answer. The check counts
the pairs of edges and of triangles it measures, up to ten million, about two seconds of
measuring. A part drawn to defeat the check (tens of thousands of separate specks in a
ring's hole, or thousands of long thin triangles laid over one another a few millimetres
from them) would need hundreds of millions. And it counts the edges of outline it takes
from the parts, up to eight million, which bounds the time spent taking them to about three
seconds and the memory they hold to about 200 MB: 150 instances of a part of separate
specks, each laid a different way, would need nearly eighteen million, eleven seconds and
over 700 MB. And it counts the edges of outline it moves into place and the pieces it
gathers to ask about, up to forty million, about two seconds: each pair of instances whose
footprints come near moves both outlines into place whole, so a plate of many instances
whose footprints all overlap while their outlines stay apart would otherwise grow with the
pairs times the outlines. 150 instances of a part made of three tiny clouds at the corners
of a large triangle, laid 7 mm apart, would need over a billion, where 60 of them already
took 47 seconds and ran out of memory before this figure was counted. Past any of the three
figures, every pair of instances not yet found far enough apart is refused as too close,
which is what their footprints say; the report names both instances as usual. Every plate
of real parts the repository has needs under 13,000 pairs and 40,000 edges moved into
place, and the heaviest plate made up for the worst case that is accepted under 300,000
pairs, six million edges of outline and seventeen million edges moved into place.

Two things are deliberately not checked before slicing: the memory a plate will need, and
the triangles of the whole plate. No rule was found that refuses the plates Orca cannot
finish without also refusing plates it can, so memory is guarded while Orca runs (see
[Bounding Orca's memory](#bounding-orcas-memory)).

Each instance gets a name, the part's name and a number ("Bracket #1", "Bracket #2").
These names appear in error reports, in Orca's warnings and on the printer's screen, in
its list of objects that can be skipped during a print.

#### Shared plates for the two placement checks

*Built, as the first piece of phase 2.*

The wizard's Layout step applies the same placement rules as the slice service, each in
its own code, so that a plate the wizard passes is a plate the slice service accepts. A
plate that one passes and the other refuses is a defect in one of them, and a user would
meet it as a refusal on the Preview step of a plate the Layout step called good. The two
checks are kept in agreement by one shared set of plates, some just passing a rule and
some just failing it, kept with the contracts and run by both components' tests. A change
to a rule or a figure in either component then fails the other's tests until both agree
([the wizard's guide](../wizard/README.md#the-placement-rules-and-what-each-problem-says)).

The set has thirty-one plates. For the margin, the corner a printer keeps clear and the three spacings, and for an instance turned
at an angle and one laid on a slanted face, one plate is a hundredth of a millimetre inside
the rule and one a hundredth outside it. For the height, a post exactly as tall as the
printer prints passes, a post one millimetre taller fails, and the same taller post laid on
its side passes; a shorter post that a raft lifts to exactly that height passes, and one lifted a
hundredth of a millimetre more fails. Four plates try one part's own settings: a part with supports
beside one without, and a part on a raft beside a post without one, as tall as the printer prints,
which the other part's raft does not make too tall. Eight plates try shadows, again one a hundredth inside and one a hundredth
outside each figure: two L-shaped corners nested one in the other's corner, with supports
off and on; a small block in a ring's hole; and two blocks whose shelves overhang towards
each other. The nested and ring plates that pass would be refused if footprints were
measured, and the overhang plate that fails would pass if only the first layer were. The
positions on these plates are worked out by small programs with geometry of their own, not
with the slice service's, so the slice service's check is held to an independent answer as
well as to the wizard's; the program that wrote the eight also measures every plate of the
set on shadows, and the slice service's tests run it. The slanted-face plates lay the part with a
turn whose reverse would lay it differently, and turn it about the vertical afterwards, so
that a check which turns the part the wrong way round, or turns it about the vertical before
laying it down, gets a different answer on one of them: those are the usual mistakes in such
geometry, and a plate that cannot tell them apart would let them through. Each plate goes
through the slice service's front door like any other plate: its parts are uploaded, the
plate is submitted exactly as it is, its setting for supports under Orca's own name, and the
answer is compared with the one the plate expects. The slanted-face plates are checked, never
sliced: their face bridges the open corner of the bracket, which Orca cannot give a first
layer without supports and a raft (see [Check a plate before it is sliced](#check-a-plate-before-it-is-sliced)).
The four plates of nested parts that pass are sliced by the real Orca as well, and so are two
of the real Elevator Block Tops nested like bricks 12.01 mm apart with supports on; all
slice. Orca adds its warning that the nested instance is too close to others on the corners
and the ring.

Beside the plates, the wizard writes down every face it offers to lay each of the robot's
eight real parts on, one pose for each. The slice service checks each pose two ways: without
Orca, that none is a pose on which it would say the part touches the plate only along an
edge; and with the real Orca, that every one slices, as a plate of that one part with
supports off. The real Orca slices all 56 poses in a little over a minute. Before the wizard
left out the faces on which a part has no first layer, one of the 60 faces it then offered
was refused by Orca.

The slice service keeps the points of a footprint, and so where it puts each instance, to a
thousandth of a millimetre, and an outline's points to a few hundred-thousandths, so its
distances differ from the exact ones by under a thousandth; the contract allows each check
five thousandths, and the hundredth between each plate and its rule's figure leaves room for
both checks and for a wizard that computes with less precision.

### Offer profiles: the profile catalog

*Built; widened in stage 1 to every Bambu Lab printer with one nozzle, and on Tue 2026-12-29 to
eight Prusa models.*

Orca's profiles inherit from one another, and Orca run without a window does not resolve
that inheritance. So the slice service carries the **profile catalog**: Orca's printer
profile of every Bambu Lab printer with one nozzle that the pinned Orca ships, and every
filament profile and set of Orca print settings that names one, each resolved so that
nothing is left to inherit. The three Bambu Lab printers with two nozzles (the H2D, the H2D
Pro and the X2D) are left out
([the wider profile catalog's design](../docs/specs/2026-12-15-wider-profile-catalog-design.md)).

**Printers of other makers** come from a list the build reads, one row for each nozzle and flow: today
the Prusa MK3S+, MK3.5, MK4, MK4S, MINI+, XL with one tool, CORE One and CORE One L, with every nozzle
Orca has for them, 0.25 to 0.8 mm. The MK4S, CORE One and CORE One L also have High Flow nozzles. Some
bear the name people use rather than Orca's: the MK3S+ is Orca's MK3S, and the MINI+ its MINI with input
shaping. Such a printer takes plain G-code rather than Bambu Lab's file, and the summary of its sliced
file says so. No print has been made on one.

Orca's filament library holds filament profiles that name no printer, and so fit every one. A Prusa gets
its maker's own profile of a filament where Orca has one, and the library's for all the others: 283
catalog filaments on every nozzle, 291 on the XL, CORE One and CORE One L. A library profile knows the
plastic but not the printer, so three things in it are taken from the maker's own profile of the same
plastic: the commands that start the filament, the figure that keeps corners sharp at speed (pressure
advance), and the limit on how much plastic a second the nozzle melts, of which the lower holds. The
temperatures and the rest stay the brand's.

Some things are written another way than in Orca's files. The bed's temperature, which Orca gives for a
smooth build plate, is written for the textured one, the only one a Prusa's plate is sliced for. The plastic is named by the word the
printer knows, FLEX for TPU and PLA for PLA-CF, since the printer compares that word with the filament
loaded; the summary of the sliced file and the page keep the ordinary name. The XL's start commands gain two lines that Orca's
one-tool profile lacks and without which the printer asks at every print. Old names and values of settings are
written as Orca reads them today. Orca's print settings for soluble supports are left out, and of the
others the catalog holds those the table of layers names and each printer's default
([the design](../docs/specs/2026-12-29-prusa-filaments-and-models-filaments.md)).

A **printer type** is a model, such as the Bambu Lab H2S. Orca has one printer profile for
each printer type and nozzle size (0.2, 0.4, 0.6 or 0.8 mm on a Bambu Lab printer), and a nozzle of one
size comes in the flows that printer profile lists (a Prusa's High Flow nozzles have printer profiles of their own): **standard**, or **High Flow**, which melts
filament faster. A 0.2 mm nozzle is standard only, and the A1 and A1 mini list no High
Flow nozzle. A **printer type and nozzle** is one printer profile with one flow, and is
what a plate is sliced for. A **catalog filament** is a filament as a user names it, such
as Generic PETG, holding a filament profile for each printer profile it fits. A filament
profile or a set of Orca print settings **fits** a printer type and nozzle when Orca's own
files say so for that flow. A filament profile with no High Flow form for a nozzle it fits
is still offered there, and Orca slices it with its standard values: seen with the real
Orca on Thu 2026-12-17, with Generic PLA on the P1S's 0.4 mm High Flow nozzle.

As built from Orca 2.4.2 the catalog holds 17 printer types (the A1, A1 mini, H2S, P1P,
P1S, P2S, X1, X1 Carbon and X1E, and the eight Prusa models), 86 printer profiles and 107 printer types and
nozzles, 57 of them Bambu Lab's; 389 catalog filaments, 388 of Orca's and one of the slice service's own, with
7,783 filament profiles; and 288 sets of Orca print settings. Of the 234 catalog filaments of Bambu Lab
printers, 136 also fit a Prusa. It lists the 590 profiles of
Orca's it leaves out (12 printer profiles, 530 filament profiles and 48 sets of Orca print
settings) from the Bambu Lab files, with the reason for each. It is 832 files, about 11.6 MB, kept in the
repository and read once when the slice service starts. It is regenerated from Orca's own
files whenever the Orca version moves, by the same command that moves the version.

**The offered list.** Everything in the catalog is offered unless a short file in the
repository, the **offered list**, names it with its reason: a printer type and nozzle, a
catalog filament or a set of Orca print settings that is **no longer offered**, or one the
build leaves out of the catalog altogether. A configuration that names an entry no longer
offered keeps it and still slices with it; the entry only leaves the lists a user adds
from. The list's rules (every entry a name the catalog holds, with a reason, and listed
once) are checked when the catalog is built and again when the slice service starts, which
does not start on a list that breaks them. As built the list names one entry: the slice
service's own catalog filament, kept for pages of before only (below).

**The one-off slice.** Each time the catalog is built, a small sample part is sliced once
with the real Orca on every printer type and nozzle, with that printer profile's default
Orca print settings and Generic PLA High Speed. A printer type and nozzle whose slice fails,
or whose sliced file names another nozzle, goes into the offered list as no longer offered,
with what the slice showed. It is a calibration run outside every suite, run by whoever
builds the catalog. On Thu 2026-12-17 all 57 sliced, each sliced file naming its own
nozzle, flow and printer type
([the record](../docs/orchestration/catalog/records/2026-12-17-one-off-slice.md)), so the
offered list names none. On Tue 2026-12-29 all 107 sliced
([the record](../docs/orchestration/catalog/records/2026-12-29-one-off-slice-prusa-models.md)). For a printer of
another maker the run slices more: each set of its row of the table of layers in PETG, PLA and TPU, and on
each 0.4 mm nozzle every profile of the built-in default. The one-off slice shows that Orca accepts each
printer type and nozzle, not that
the prints are good.

**The table of layers.** A profile of an Onshape group's configuration names its layer
height by one of three words, its **Layers**: Thin, Medium or Thick. The catalog's build
writes, for each of Orca's printer profiles, which set of Orca print settings each word
means there, by one rule
([the profiles design](../docs/specs/2026-12-15-group-profiles-design-details.md#the-table-of-layers)):
the candidates are the general-purpose sets that fit the printer profile; with three layer
heights among them, Thin, Medium and Thick are the three in order; with more, Medium is
Orca's default for that printer profile and Thin and Thick the next thinner and thicker;
with fewer, a missing word takes Medium's set. The rows that differ from Orca's own choice:
on the A1's 0.6 mm nozzle Orca's default is no candidate, so Medium is the standard set at
the same height; on the H2S's and the P2S's 0.6 and 0.8 mm nozzles the rule of three gives
a Medium other than Orca's default; and on the H2S's and the P2S's 0.2 mm nozzles there is
nothing thinner, so Thin is Medium's set. Every row's three sets fit every flow of their
printer profile, and the real Orca slices the sample part with each row's three sets on one
nozzle of each printer type.

**The start with the whole catalog.** The slice service reads the whole catalog, works out
every set of Orca print settings' value of every setting, and makes the answers that never
change, once, when it starts. Measured on an aarch64 Linux machine on Thu 2026-12-17, three
starts each answered within about 0.3 seconds (one took 1.0 second), and the started
service's memory peaked at about 79 MB. The requirement it was held to: under 3,000 MB, half
the slice container's 6,000 MB memory ceiling, and a start under 150 seconds, half of the
300 seconds Railway's health check waits for a new slice container. Both are met by far.
The same figures at Railway are not yet seen
([Unmeasured](#unmeasured)).

Of the catalog filaments, one is the slice service's own: Polymaker G-Flex PETG, a tough
PETG that bends, for which the pinned Orca has no profile. An **own
filament profile** is one of Orca's filament profiles, its parent, with a few settings
replaced by figures the filament's maker publishes, and fits only printers its parent
fits. G-Flex PETG's parent is Orca's Generic PETG: it prints at 245 °C instead of 255 °C,
with Polymaker's fan, retraction, flow and hole figures, on the 0.4 and 0.6 mm nozzles,
and keeps Generic PETG's flow limit of 12 mm³/s, so that it prints no faster than PETG
does until a part has been bent by hand and held. Each own filament profile is a short
file written by hand, listing only what it changes and where the figures come from; the
catalog is built from it and its parent, so the catalog as checked in is still exactly
what the build writes. A plate configuration names an own filament profile exactly as it
names one of Orca's, and nothing outside the slice service can tell the two kinds apart.

Since stage 1 the built-in default's G-Flex PETG is no longer this own filament profile:
it is Orca's Generic PETG with G-Flex's values written over it as the profile's filament
changes ([Accept settings](#accept-settings)), and its filament id stays G-Flex's own. The
own filament profile stays in the catalog as a catalog filament of its own, no longer
offered, only so that a page of before, which still names it, slices as it did; it goes
in a later release ([the plan's Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work),
"Retiring the shapes kept for pages of before"). The two give the same G-code but for the
lines that name the filament profile, seen with the real Orca on Thu 2026-12-17. What an
administrator sees change: a G-Flex PETG plate's sliced file now names its filament profile
"Generic PETG" where it named "Polymaker G-Flex PETG", in the sliced file's summary and in
the front server's report of sends. Its filament id, which printer delivery matches against
the printer's spool, is unchanged, so a send goes to the same spool as before.

The build refuses an own filament profile that would quietly do something other than its
file says: a setting its parent does not have (the pinned Orca ignores a setting it does
not know without a word, so a misspelt name would otherwise change nothing), a value in
another form than the parent's, a value equal to the parent's, a name or a filament id of
one of Orca's own profiles (an id differing only in capitals or spaces counts as the same,
as the printer side compares them), an empty name or filament id, no printer or one printer
named twice, a parent the catalog does not hold, a printer the parent does not fit, a setting
the build writes itself, or a file that is not a well-formed profile file at all. Each refusal
names the file and the fault.

A plate configuration names its three profiles by Orca's own names, and the flow beside
the printer profile. The printer type and nozzle must be in the catalog, and the filament
profile and the Orca print settings must fit it; anything else is refused with a sentence
asking the user to choose from the list. A plate configuration that leaves the flow out is
sliced for the High Flow nozzle, or the standard one for a 0.2 mm nozzle, as pages of
before expect. A plate configuration that names no printer gets the **default set**: a
Bambu Lab H2S with the 0.6 mm High Flow nozzle, Generic PETG, the 0.24 mm Balanced Quality
Orca print settings and the Textured PEI build plate, and may name no other filament or Orca
print settings. Two facts of every slice, the flow and the build plate, are in none of
Orca's profiles; the slice service writes them into the printer profile itself, because
without them Orca falls back to the standard nozzle and the smooth build plate without saying so.

**The build plate** is the plate configuration's choice, Textured PEI when it names none. Orca heats the
bed for it, and the printer's start commands correct the height of the first layer for the textured
one. Orca's profiles say which build plates each Bambu Lab printer takes and, by a temperature above
zero, which each filament supports; the service tells the page both, and refuses a build plate that
fails either. A Prusa's profiles make no difference between build plates, so it has no such choice
([the design](../docs/specs/2027-01-01-build-plate-design.md)).

Which profiles a user is offered is not the slice service's business. An Onshape group's
configuration, which the front server keeps, holds for each profile a user can pick its
catalog filament, its Layers and its changes, under a name of the Onshape group's own; the
page works out from them the Orca names that go into a plate configuration. In stage 1 the
page still slices for the built-in default's printer type and nozzle, the H2S's 0.6 mm
High Flow nozzle; choosing a nozzle comes with stage 2. The slice service's part is to
refuse a name it does not know and to answer what the page and the front server need to
work the names out: the table of settings with the catalog's printer types and nozzles
([Where the wizard gets the list of settings and the profile catalog's names](#where-the-wizard-gets-the-list-of-settings-and-the-profile-catalogs-names)),
the catalog's entries for one configuration (for each catalog filament asked, its filament
profiles and what each fits; for each printer type and nozzle, its row of the table of
layers; and each set of Orca print settings' values), every offered catalog filament, for
adding a filament, and one catalog filament's values on one printer type and nozzle.

#### Who notices a configuration that names a profile the catalog has lost

A catalog entry is **lost** when the catalog no longer holds it, which happens only when
the Orca version moves (or an own filament profile is removed). Nothing compares the
configurations with the catalog. When the page asks for a configuration's entries, the
slice service lists every name it was asked for that it does not hold (a printer type and
nozzle, a catalog filament, a set of Orca print settings), and the page marks each lost
entry where it shows it; the check of an Onshape group's profiles refuses a lost catalog
filament with "PenguinSlicer no longer has the filament Generic PETG." (the filament named
as asked); and a plate configuration that names a lost profile is refused with the sentence
to choose from the list. So a lost entry is met first where the configuration is read, not
at a slice ([the wider profile catalog's design](../docs/specs/2026-12-15-wider-profile-catalog-design.md#lost-and-no-longer-offered)).
The version stays at 2.4.2 until the catalog can be made from Orca 2.5.x, so no entry has
been lost yet.

### Accept settings

*Built in phase 2: every setting of the Orca print settings that is a parameter with a
value, the table of settings they are checked against, and the supplying of that table to
the front server. Built in stage 1: the filament settings, checked the same way, and the
plate's filament changes written into the slice job's own filament profile.*

The slice service accepts **every setting Orca allows that is a parameter with a value**:
a choice from a list or a number. At the pinned Orca 2.4.2 that is 334 of its 355 settings
of the Orca print settings, all of them available in the wizard's advanced settings, and
101 of its 126 filament settings. It refuses every setting that is **programmatic**, of
which there are three kinds:

- a setting that runs a program, such as a script Orca runs on the finished file;
- a setting that names a file on the server;
- custom G-code, the printer commands a user can write into a profile by hand.

The reason for the line: a parameter can only choose among things Orca already does,
while a programmatic setting would let a user run something on the server or direct a
shared printer. Three of the settings of the Orca print settings are programmatic: the
scripts Orca runs on the finished file, the name Orca gives the sliced file (which the
slice service sets itself), and the printer commands written in at each change of what is
being printed. Three filament settings are programmatic too, each printer commands of the
filament profile's. The printer profile's custom printer commands are refused with every
other setting of the printer profile.

Eighteen more settings of the Orca print settings are **not offered**: thirteen that Orca
itself shows on no page of its print settings (among them the profile's own records of which printers it
fits and what it was made from), so there is nowhere in advanced settings to show them; one
that holds a whole table of figures, which no kind of entry in the table of settings can
describe; and four that hold text in a form of Orca's own, which no entry can check: the
profile's notes, the list of layers to make solid, and the two templates of infill angles.
The owner left those four out on Wed 2026-12-02 rather than give them a limit of length.
They are refused like a programmatic setting.

Twenty-two filament settings are not offered: those that hold text (the material, which
printer delivery's check of the plate reads, the maker's name, the profile's own records,
notes and lists of figures in a form of Orca's own), the two that only feed Orca's warnings
about a temperature, and those Orca shows on no page of its filament settings. They are
refused like a programmatic setting.

**A setting replaces a value of the Orca print settings or of the filament profile, never
of the printer profile.** A plate configuration carries two sets of changes: settings
that replace values of the Orca print settings, which come from the wizard's advanced
settings and from the profile's own changes, and, since stage 1, the profile's **filament
changes**, which replace values of the filament profile (a G-Flex PETG profile is Generic
PETG with G-Flex's temperatures, fan, retraction and flow). The slice service writes the
filament changes into the slice job's own filament profile, so Orca slices with them and
the sliced file's summary reads the filament id from it. The printer's values are never
replaced: the placement check trusts the printer profile's plate size and height, and a
wrong printer value can harm a shared printer where a wrong print setting spoils one
print. Filament changes reached the G-code when sliced with the real Orca on Thu 2026-12-17
(a nozzle temperature of 240 °C after the first layer, the part fan held at half).

**Filament settings have rules of their own.** Some filament settings hold one value for
each flow of nozzle; a profile's filament changes may give such a setting a value for the
standard nozzle, the High Flow nozzle or both, and a plate configuration gives the one value
for the nozzle it is sliced for, which the page works out. On Orca's "Setting Overrides"
page a filament setting may be left to the printer's or the Orca print settings' own value,
as in Orca. A few figures get a stricter bound than Orca's table gives, each where Orca
itself refuses past it: a filament diameter of at least 1 mm, a flow ratio above 0.

**Each value is checked before Orca runs.** Each value is written as Orca writes it in a
profile. A choice is checked against its setting's list, a number against its form (a
whole number, a decimal, a percentage with its sign) and its range. A value
that does not fit is refused with the setting named by Orca's own label, page and group
("Wall loops (Strength, Walls) must be at most 1000, not 1001."), so a value outside
those limits fails at once and not minutes later inside Orca. The limits are only the ones
Orca gives each setting on its own: Orca weighs some settings against others only while it
slices, so a value inside them can still fail there (a layer height of 50 mm, for one),
and that failure then carries Orca's own reason. A setting that is programmatic, not
offered, of the printer profile, of the filament profile among the changes of the Orca print
settings, or simply not one of Orca's, is refused in the same way, named and with the
reason. Every value each catalog profile itself gives passes the checks.

The table of settings can still describe a setting that holds a piece of text, checked
against a greatest length set from the length of Orca's default for it, for a setting a
later Orca adds; at the pinned Orca no setting offered is of that kind.

**Where a profile holds a value for each nozzle, Orca uses the first.** Bambu Lab's
profiles give some speeds two values, one for the standard nozzle and one for the High
Flow nozzle, but the pinned Orca keeps those speeds once and reads the first value, the
standard nozzle's, even on the High Flow nozzle of the default printer. This was checked
by slicing: five of the H2S's sixteen sets of Orca print settings print some walls and
infill at the standard nozzle's lower speeds (eight of the P2S's), and the catalog marks
every set that does. The values the page is given are the ones Orca really slices with, so
what a user sees as the profile's value is what is printed.

**One part may have settings of its own.** A part of a plate may replace settings for itself alone: every
instance of it is sliced with them, and the other parts keep the plate's. They are checked like the
plate's, and one rule more: 266 of the 334 settings can be one part's own, since Orca keeps those for
each thing it prints. The rest Orca keeps once for everything it prints together (how fast the nozzle travels, the first layer's height),
and would ignore without a word on one part, so such a setting is refused with a sentence naming
the part. The placement check asks each part for its own supports and raft: between two
instances the larger of the two distances holds, and only an instance on a raft loses what the raft
lifts it from its height. The time, the filament and the settings the sliced file tells of stay
the plate's, since Orca gives them for the plate only. A plate with no such settings is given to
Orca exactly as it was before they existed. *Seen in what the real Orca slices: infill, supports
and a raft on one of two parts. Never printed.*

**The checks know supports and a raft, and no other setting.** The placement check's
spacing asks whether supports are on and whether the plate has a raft, its height asks what a
raft lifts the instances, and the two estimates ask about supports alone. Other accepted settings
can make an instance need more room (a wide brim, a raft made wider, printing one object at a
time); the
placement check does not know them, so such a plate passes the check and Orca refuses it
with the report that names the pair. The cost is a refusal that arrives after Orca has
started and not at once.

#### How the list of accepted settings is made

*Built in phase 2; the filament settings, Orca's defaults and the settings that follow the
nozzle built in stage 1.*

The slice service knows which settings it accepts from the **table of settings**: for
every setting of the pinned Orca's print settings and filament settings, its name, its
kind (a choice, a number, a text), its permitted values, Orca's own default, and Orca's own
label, group and explanation for it. The table is taken from Orca's source for the pinned
version each time an Orca version is integrated, and is never written by hand: a program
reads four of Orca's source files as data (the lists of settings, their definitions, the
pages Orca shows them on, and which of them Orca keeps for each thing it prints), and nothing of Orca's code is copied. It reads nothing of
the profile catalog: each set of Orca print settings' own values are worked out from the
catalog when the slice service starts. The source is GitHub's archive of the version's
release tag, checked against a checksum kept beside the version, so taking a new Orca
version needs that version's source as well as its release.

Thirteen settings of the Orca print settings **follow the nozzle**: the layer height, the
eleven line widths (Orca sizes a line in millimetres for one nozzle) and one setting Orca
bounds by the nozzle's diameter. An Onshape group's profile never changes one of them,
since a profile serves every nozzle; its Layers and the nozzle set them. A plate may still
change one in advanced settings.

Orca's source does not say which settings are programmatic, so each setting is
classified, as a parameter, as programmatic or as not offered, by the agent doing the
work: every setting when the table is first made, and each new setting as part of taking
a new Orca version. The programmatic and the not offered settings are listed in the
repository by name, each with its reason, so the line can be read and disputed setting by
setting. Taking a new version is not
finished until every new setting is classified, and the upstream check, run against the
new version, fails when it finds a setting classified nowhere. A setting that a new Orca adds is
therefore never accepted, and never offered, without someone having looked at it.

#### Where the wizard gets the list of settings and the profile catalog's names

*Built in phase 2; its second form, with the catalog's printer types and nozzles and the
filament settings, built in stage 1.*

The slice service holds the table of settings and supplies it to the front server in two
forms. The second form, which the page reads since stage 1, holds the accepted settings of
the Orca print settings and the filament settings, and the catalog's 107 printer types and
nozzles, each with its plate size and whether it is offered; it is about 208 kilobytes. A
set of Orca print settings' own values come with the catalog's entries for a
configuration, only for the sets that configuration can use. The first form, about 375
kilobytes, is a kept copy of the table as it was before stage 1, with the H2S's names and
values; it is served unchanged for pages of before, until it is retired
([the plan's Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work),
"Retiring the shapes kept for pages of before"). The front server passes each to the wizard
and keeps no copy from one start to the next
([the front server's guide](../front/README.md#the-list-of-settings-and-the-profile-catalogs-names)).
The table supplied holds the accepted settings only; a programmatic setting is not in it.
Each is sent compressed when the caller can take it so, and anyone who can reach the slice
service may ask for it, since it is the same for every user.

The wizard's advanced settings are drawn from the table: they show Orca's own labels,
groups and explanations, so a user who knows Orca finds each setting where Orca has it
([the wizard's guide](../wizard/README.md#advanced-settings)). Because the table comes from
the slice service that will do the slicing, advanced settings offer exactly what the slice
service accepts, and after a new Orca version new settings appear and removed ones vanish
with no change to the wizard. What this costs is a new part of the HTTP interface, a
contract for the shape of the table, and a wizard that draws each setting from its kind
and not from a design made by hand for that setting.

### Check an Onshape group's profiles

*Built in stage 1.*

One check holds an Onshape group's profiles to what the slice service accepts, so that a
profile is refused when it is made and not when someone slices with it. The front server
asks for it at two moments: when a configuration is saved, with no printer named, and on
the wizard's Settings step, for the printer type and nozzle the plate is sliced for. The
answer lists every problem it finds, at most 50, each naming the profile and the setting
with a sentence a user reads.

**Whatever the printer,** it holds each profile's changes of the Orca print settings as a
plate's are held, and refuses a change of one that follows the nozzle; it holds each
filament change to the filament settings, a setting that takes a value for each flow
given for the standard nozzle, the High Flow nozzle or both; it lets a filament setting
outside the table pass only with a value one of the built-in default's own profiles
holds, so the built-in default's own values pass and no typed text reaches Orca; and it
refuses a catalog filament the catalog no longer holds.

**For one printer type and nozzle** it also holds the changes to two limits of Orca's
printer profile, each held only because the real Orca was seen to misbehave past it on Thu
2026-12-17: an acceleration above the printer's greatest acceleration while printing,
which Orca writes into the G-code unchanged (30,000 mm/s² on the H2S, whose limit is
20,000), and a layer height above the nozzle's greatest, which Orca refuses on the 0.2 mm
nozzle: "Layer height must be at most 0.14 on a Bambu Lab H2S with a 0.2 mm nozzle, not
0.2." A speed above the printer's greatest is not held, since Orca's flow limit slows it
before it reaches the G-code, and no limit on the plate's temperature is held, since none
has a source. A profile whose catalog filament does not fit that printer type and nozzle
is passed over there, not refused. Every profile of the built-in default meets the check on
each of the 107 printer types and nozzles, all of which its catalog filament fits.

**What the check cannot hold: the H2S's 0.8 mm nozzle and supports.** Sliced with the real
Orca on Thu 2026-12-17, every built-in default profile slices on the H2S's 0.2 mm nozzle
and is refused on its 0.8 mm nozzle. Each profile turns supports on, and
Orca refuses with its own reason "Organic support tree tip diameter must not be smaller
than support material extrusion width."; the same Orca print settings slice with supports
off. No setting of Orca's printer profile bounds it, so the check cannot find it before
Orca does. In stage 1 no page can choose that nozzle, so no user meets it. Once a nozzle can
be chosen (stage 2), a user who slices a built-in default profile for the 0.8 mm nozzle is
refused at the Preview step with "The slicer cannot use these print settings together on
this printer.", followed by the settings the plate changes from its Orca print settings:
for PLA · Standard, whose one change turns supports on, "This plate changes Enable support
from the profile." and the remedy "Put that setting back to the profile's value, and slice
again."; for a profile with more changes, up to five of them by name, "and" a count of the
rest, and the remedy "Put one of those settings back to the profile's value, and slice
again."; the wizard offers Back to Settings, and Orca's own reason goes to the log only.
This is an open finding: the built-in default's profiles need supports that hold on that
nozzle, or the built-in default must say which nozzles each profile is for
([the plan's Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work),
"Profiles for the real printer").

### Run one slice at a time, and let a few wait

*Built: one slice running and four waiting, each count a **setting of the slice service** (a
value fixed when the slice service is deployed, not chosen by a user, from phase 3); a
plate's later slice replacing its earlier one; a repeated submission answered with the
first attempt's slice job; and a waiting slice job that says how many are ahead.*

One Orca runs at a time, and four slice jobs may wait behind it. These five are the
slice service's **places**. A further slice job is not accepted: its user is told the
slicer is busy and to try again in a minute, and the page does not try again by itself. A
slice job that is being ended early gives up its place at once, even though its Orca may
take a moment more to stop.

**Memory decides how many run at once.** The slice service never runs more Orcas than fit
in its memory with each at the **memory ceiling**, the most memory one Orca is allowed.
Hosted, with the ceiling of 6,000 MB that the hosted service starts from, that is one; the
slice container's own memory limit is set in Railway, above the ceiling and what the slice
service needs beside Orca (see [The limits](#the-limits)). Two at once would need a ceiling of about 3,000 MB each, and so
smaller plates: every plate measured so far would still fit, and a plate over about
3,000 MB would be stopped as too large. Processors do not argue for a second Orca either:
Orca uses several by itself, so a second would share them, not use idle ones. Whether one
Orca stays the right number is read from the measurements on the host and from the log
in use ([Unmeasured](#unmeasured)).

**Everyone shares the places.** Nothing limits the slice jobs of one user. A user with
the wizard open in several tabs, each with its own plate, may have a slice of each
running or waiting, and one tab's slice never stops another's. One user can therefore
hold all five places while everyone else is told the slicer is busy. That is accepted,
and capacity is added if it proves too little.

**A plate's later slice replaces its earlier one.** The page makes an id for each plate,
and every plate configuration it submits for that plate carries it. When a plate
configuration arrives while an earlier slice job of the same plate, from the same user
key, is still waiting or running, the slice service ends the earlier one early. This is what
the wizard's Preview step needs when a plate changes: the slice of the plate as it was is
no longer wanted. The earlier slice job gives up its place before the new one is counted,
so a user who slices a changed plate while every place is taken is not refused on account
of their own earlier slice. A slice job is never ended early on account of another
plate's. How a slice job is ended early, and what its page is told, is under
[End a slice job early](#end-a-slice-job-early).

**A slice job that waits says so.** Its progress report carries the number of slice jobs
ahead of it, those running and those waiting before it, and a new report is sent whenever
that number changes. A slice that is being ended early still counts as running until its
Orca is gone, because until then it holds the one Orca.

How many may wait is a trade between two bad experiences: being told "busy, try again",
and waiting behind slices that may each run to the time limit, the longest one Orca may
run (240 seconds). The owner set four waiting on Wed 2026-12-02, so that the slice
service does not turn away users it could have served. With one running and four waiting,
the last in line waits for four slices before its own starts: about two and a quarter minutes
behind four of the slowest plates measured (34.3 seconds each, 137 seconds in all), and in the worst case four
full time limits, during which its slicing card says how many are ahead. Both counts
are settings of the slice service and start at one and four, because how often several
users slice at the same moment is not known; the log in use says when to change them.

#### A plate configuration submitted twice

*Built.*

The page tries a request again when its answer does not arrive, so the same submission
can arrive twice. Without a rule, the repeat would count as the plate's later slice and
end the slice job its own first attempt made. So the page makes a value for each
submission, the slice service remembers that value beside the slice job, and a repeat
that carries the same value is answered with the first attempt's slice job and starts
nothing. The repeat is recognised before the plate is checked at all, and even when every
place is taken, so a repeat is never refused. Two attempts that arrive at the same moment
are answered with one slice job. A submission that was refused started nothing, so the
same value sent again is checked afresh. The same value from two users is two
submissions. The front server passes the value in and the answer back
([the front server's guide](../front/README.md#a-plate-configuration-submitted-twice)).

### Report progress

*Built.*

A slice job is followed on a **progress stream**: a connection on which the slice service
sends each progress report as it happens. Every report carries the state, the stage in
words, how far through when that is known, the seconds run so far, and the seconds
expected in all. There are five states: waiting, running, done, failed, and ended early,
which is the state of a slice job the slice service stopped for a reason that is no
failure of the plate ([End a slice job early](#end-a-slice-job-early)). A stream that is opened
late gets the latest report at once, and the same latest report can be asked for directly
without a stream. That second way is the fallback if Cloudflare or Railway holds a
stream's reports back, which neither promises not to do: the page then asks for the latest
report every second or two.

Most stages are Orca's own. Two are the slice service's: "Building the plate", while it
writes the plate for Orca, and "Slicing the plate", sent the moment Orca has started and
before Orca says anything, so an Orca that stalls while loading is not shown as still
building the plate. What a user sees while waiting, in order:

| Stage, as the user reads it | How far through |
|---|---|
| Waiting for the slicer | Not shown |
| Building the plate | Not shown |
| Slicing the plate | Not shown |
| Loading the plate | Orca's own percentage |
| Preparing to slice | Orca's |
| Slicing the parts into layers | Orca's |
| Generating walls | Orca's |
| Generating infill | Orca's |
| Checking and generating supports | Orca's |
| Optimizing the toolpath | Orca's |
| Generating G-code | Orca's |
| Writing the sliced file | Orca's |
| Reading the sliced file | Not shown |

The fraction is never invented. Orca announces each of its stages with a percentage, and
the slice service passes that on and makes up nothing between announcements. The cost is a
bar that moves in steps: on a large plate, generating G-code takes most of the time, so
the bar sits at 75 percent longest.

The seconds expected come from a rough estimate, right only to within about a factor of
two (see [The estimates of memory and time](#the-estimates-of-memory-and-time)). Every
progress report carries them and every log line of the slice job records them, but no
screen shows them: the owner ruled on Wed 2026-12-02 that an estimate this far off (five
times over on the 100 spacers) would tell users a slice running normally was late, so the wizard shows the time
elapsed only. They are kept so that a better estimate can be fitted in phase 3, and a time
left can come back if it proves accurate.

A stream with nothing new to say must not go silent, because the hosts in front of it
close a quiet connection: Railway after five minutes without data, and Cloudflare after
125 seconds ([the architecture](../docs/architecture.md#progress-streams)). So a stream
with nothing new sends an empty comment line every 15 seconds, which keeps the connection
open without pretending something happened; the slice service of phase 2 repeated its
latest report instead, and the front server takes either. Railway also closes any request after fifteen
minutes, whatever it carries; whoever follows the stream opens it again and gets the
latest report at once.

### End a slice job early

*Built: stopping a slice job at any stage, on a request made of the HTTP interface,
when the same plate's later slice arrives, or when the slice service itself is asked to
stop, with the reason in the last progress report.*

**A slice is not cancelled by hand.** The wizard has no button for it, and neither the
wizard nor the front server asks the slice service to cancel a slice job. A user who no
longer wants a slice changes the plate or leaves the slice to finish
([the wizard's guide](../wizard/README.md#slicing)). The HTTP interface as built has a
request that cancels a slice job. It stays as built, the front server does not use it,
and it is not extended.

Stopping a slice job stays the slice service's own ability, and it has four uses:

| Use | How the slice job ends |
|---|---|
| The time limit passes | Failed: the slice ran out of time |
| The memory ceiling is passed | Failed: the plate needs too much memory |
| The same plate's later slice arrives | Ended early, with the reason that it was replaced |
| The slice service is asked to stop, as at a deploy | Ended early, with the reason that the slice service was asked to stop |

The first two are failures and are described under
[Bounding Orca's memory](#bounding-orcas-memory) and
[When things go wrong](#when-things-go-wrong). A slice job that is **ended early** has no
sliced file and no error report. Its last progress report says which of the two reasons
applies, because the page does different things with them: for a slice job that was
replaced it does nothing, since it is already following the later one, and for one ended
because the slice service was asked to stop it submits the plate again by itself. The
request made of the HTTP interface, which nothing sends, gives a third reason of its own.
Which slice jobs are ended early when the
slice service is asked to stop is under
[What a user sees while the slice service stops](#what-a-user-sees-while-the-slice-service-stops).

Whatever the use, the stop reaches the work itself:

- A waiting slice job is ended early at once.
- A slice job still building its plate stops at the next part or instance it writes. On
  the largest plate the checks accept, where building takes 24 to 28 seconds, the end was
  reported 0.05 to 0.17 seconds after it was asked.
- A slice job whose Orca is running is reported as ended early only after Orca and every
  process Orca started are gone. Nothing is ever reported as stopped while it is still
  running.
- A slice job ended early discards its sliced file, even one Orca finished at the same
  instant: a replaced slice is of a plate that has since changed, and a slice ended
  because the slice service was asked to stop is submitted again by its page.
- Ending early a slice job that has already ended changes nothing.

If the slice had already failed for another reason when it was to be ended early (it ran
out of memory, ran out of time, or Orca crashed), that failure is what is reported.

Afterwards nothing of the slice job is left on the disk, and the same plate can be
submitted again.

### Go on without the page

*Built, with the three things of the slice service's side listed below.*

Once submitted, a slice job runs to its end whether or not anything is following it:
through a refresh, a dropped connection or a closed laptop lid. A user who comes back
finds the slice done.

The cost is accepted: a slice whose user never returns holds the one Orca until it ends.
The time limit bounds that.

This only works because the front server, not the page, collects the result. The front
server follows every unfinished slice job itself, whether or not a page is open, fetches
the sliced file when the slice ends and stores it
([the front server's guide](../front/README.md#the-front-server-follows-every-slice-job-itself)).
The slice service's side of that bargain is three small things:

- **It can list its slice jobs.** A front server that has just restarted asks for every
  slice job the slice service process knows, with whose it is, its latest progress report
  and whether its sliced file is still there, then follows the unfinished ones and
  collects the finished ones.
- **It remembers a slice job for two hours after it ends,** so a page
  that returns within two hours of the slice's end still gets an answer about it. After
  that a finished slice is known by its sliced file, which the front server keeps until
  two hours after the slice ended or two hours after its last print ended, whichever is
  later.
- **It deletes its own copy of the sliced file as soon as the front server says it has
  stored it.** The record of the slice job stays until it expires. A sliced file that is
  never collected goes with its record. A slice job lets go of its parts as soon as its
  plate is sliced; the part store keeps each part by its own rule.

## How it does the hard parts

### Running Orca

*Built.*

For each slice job the slice service makes a scratch folder inside the slice job's own
folder (which also holds the plate file and the slice job's own hold on its parts), writes the whole plate into
one file for Orca (every part's surface once, and every instance with its exact position
and turn), writes the Orca print settings with the user's settings folded in, and the
filament profile with the profile's filament changes when it has any, and starts Orca
on them. Orca is told not to arrange and not to orient: every instance stays exactly where
the plate configuration put it. The upstream check proves this by slicing nine
interleaved instances of three parts and finding each one's first layer within 0.25 mm of
where it was placed.

Orca is started so that it can be contained and stopped:

- **With almost no environment.** Five harmless variables are passed and nothing else, and
  its home and settings folders are inside the scratch folder. No secret can reach Orca,
  and two slices never share state.
- **As the head of a process group of its own,** so Orca and every process it starts can
  be measured and stopped together.
- **Tied to the slice service's life.** If the slice service is killed outright, the
  kernel kills Orca too. No Orca is ever left running with nobody watching it.

Three things watch Orca while it runs: a channel on which Orca announces its stages, which
feeds the progress reports; the **memory watchdog**, described next; and a timer for the
**time limit**, the longest one Orca may run. The time limit counts Orca's run only.
Building the plate before Orca starts is outside it and took up to 28 seconds on the
largest plate the checks accept.

### Bounding Orca's memory

*Built, at a ceiling of 2,000 MB on one machine and 6,000 MB in the slice container, the
hosted figure to start from until it is measured there.*

Memory is the resource that decides everything about this service, and Orca's memory is
hard to bound for one reason: its peak is a spike. The pinned Orca's memory jumps near the
end of a slice, while it writes the sliced file, and the spike lasts less than a tenth of
a second. A watcher that looks at how much memory Orca holds now, a few times a second,
misses it most of the time.

The approach has three parts.

1. **Read the kernel's high-water mark, not only the current figure.** For every process,
   the kernel keeps the most memory that process has ever held. The memory watchdog, a
   thread of the slice service, reads both figures for Orca and every process Orca
   started, and sums them. A spike that came and went between two readings is still in the
   high-water mark at the next reading.
2. **Read at the moments that matter.** The watchdog reads at once when Orca starts, then
   every quarter of a second, and also immediately after each stage Orca announces. Orca's
   last announcement comes once the sliced file is written, about 30 milliseconds before
   Orca exits, so the reading that follows it catches the final spike.
3. **Stop Orca when the peak passes the memory ceiling.** The slice fails, and the user is
   told the plate is too large to slice, with the ceiling named and a remedy of removing
   some instances and printing them later (for a plate of a single instance, simplifying or splitting
   the part).

Why this approach: it needs nothing from the host but what any Linux gives, it measures
Orca alone and not the slice service beside it, and it ends one slice where the host's own
limit would end the whole container and every waiting slice job with it.

What it costs, plainly:

- **The ceiling is not an exact bound.** Orca can pass it by as much as it grows between
  two readings before it is stopped. The largest such rise measured was 502 MB in 0.26
  seconds. So the host must have room for the ceiling plus that rise.
- **A plate at the edge can go either way.** A plate whose peak passes the ceiling only in
  its last moments may be stopped, or may finish before the next reading. When Orca has
  written a complete sliced file, that file is delivered even though the peak was over the
  ceiling, and the log line for the slice job says so. The same plate sent twice can get
  the two answers. It is never silent: either the user gets an error or the log gets a
  note.
- **The logged peak of a failed slice can be low.** An Orca that fails by itself between
  two readings, after a spike and with no announcement following it, is not read again, so
  the peak in the log can be under its true peak. For a slice that succeeds, the upstream check
  proves that the watchdog's figure reaches the kernel's own.

The ceiling protects the server from a slice that keeps growing. It is not a promise that
no delivered slice ever touched it.

A slice is reported as out of memory in three cases only: the watchdog stopped it; the
kernel killed Orca and the kernel's own count of out-of-memory kills rose; or Orca itself
said an allocation failed. A kill with none of these is reported as something on the
server having stopped the slicer, and never guessed to be memory.

### Stopping Orca, and deciding how a slice ended

*Built for the time limit, the memory ceiling, the cancel request and a stop of the
slice service. Phase 2 adds the plate's later slice, on the same sequence and under the
same rule.*

A stop of Orca, for any of the four uses under
[End a slice job early](#end-a-slice-job-early), is the same sequence: ask the whole
process group to end, wait 5 seconds, then kill whatever is left. Only when Orca and all
its children are gone is anything reported.

Several things can end a slice at nearly the same instant: Orca finishing, a stop from the
slice service, a crash, a kill from outside. One rule, applied in one place, decides what
is reported, in this order:

1. **A complete sliced file is never thrown away by the time limit or the memory
   ceiling.** If the timer or the watchdog fired in the moment after Orca wrote the file,
   the slice succeeds. Complete is a strict test: the file is under its final name
   (Orca writes under a temporary name and renames at the end), it opens as an archive
   with its directory intact, it holds the G-code and the list of objects, and every entry
   passes its checksum. A file cut anywhere fails the test. The log line records that a
   stop arrived after the file was complete.
2. **Otherwise, a stop that the slice service sent and that ended Orca is the reason:**
   out of time, out of memory, or ended early. Ending early is the exception to rule 1:
   it discards even a complete file. Of two stops, the first one asked is the one
   reported.
3. **Otherwise it is Orca's own ending.** A crash is reported as a crash and a kill from
   outside as a kill, even if the slice service was about to stop Orca at that moment; the
   stop that did not land is noted only in the evidence for the log.

The point of the rule is that the user is told the true reason. A crash is never reported
as "took too long", and a finished plate is never withheld on a technicality.

Every way out removes the scratch folder: success, failure, the time limit and an early
end. Orca's own reasons are read out of it first.

### Reading what Orca says

*Built.*

Orca says almost nothing useful on its ordinary output, so its reasons are gathered from
three places.

- **Its result file** gives a code, a general reason, and sometimes one specific reason
  ("Object can't be printed for empty layer between 9.9 and 11.34 ... Object: Tower #1").
  The slice service turns the specific ones into sentences that name the instance and the
  height.
- **Its debug log** holds every warning Orca raised while slicing. The result file holds
  at most one of them, and on a plate with several warned instances which one it holds
  changes from run to run. So the slice service reads the log for the full set, and for
  the one line that names the two instances whose paths meet.
- **Its last printed lines** carry two reasons that reach no file: "no layers were
  detected" and "the print is empty".

The same plate gives the same list of warnings every time, whatever order Orca's threads
ran in.

One honesty rule governs failures. When Orca fails with only its general reason, the log
may hold warnings, but it cannot say which warning, if any, caused the failure: a part
that slices soundly warns too. So the sentence keeps the general failure, "The slicer could
not slice this plate.", and the warnings go to the log beside it, where support can read
them; Orca's words reach a user only in the one place described under
[Orca's own sentence in an error report](#orcas-own-sentence-in-an-error-report). The slice
service never states a reason Orca did not give.

Reading is bounded like everything else: no sentence, evidence or log line grows with
what was sent.

After a good slice two guards run before the sliced file is released. Every instance of
the plate configuration must be in the sliced file's list of objects, because Orca leaves
out an instance that lies wholly off the plate without reporting an error. And every entry
of the archive must pass its checksum.

A third guard follows them: **a sliced file is at most 50 MB.** A slice whose file is
larger ends as a failed slice, with a sentence of the slice service's own, and the file is
removed. Every size a user reads, in the slice service's sentences as on the panel, counts
a megabyte as 1,024 × 1,024 bytes, so the limit is 52,428,800 bytes and its sentence says
"50 MB", the figure the panel shows for a file at the limit. The largest sliced file measured is 14.1 MB. The limit bounds what every preview,
download and print moves, and keeps each fetch of a sliced file well inside the 100 MB
that Cloudflare allows one request. The front server refuses to store a larger file all
the same, as a second defence
([the front server's guide](../front/README.md#the-front-server-follows-every-slice-job-itself)).

### The estimates of memory and time

*Built, fitted to plates under 2,600 MB on aarch64 machines. Phase 3 refits them on
the host.*

For every plate the slice service estimates Orca's peak memory and its running time before
Orca starts. Both estimates have the same simple shape: a base, plus an amount for each
instance, plus an amount for each cubic centimetre of part on the plate, all multiplied by
a factor when supports are on. For memory the figures are 170 MB, 3 MB for each instance,
0.985 MB for each cubic centimetre, and 1.4 for supports. A part's volume is that of its
surface when the surface is closed, and of its bounding box when it is not.

How far they can be trusted: not far.

- **Memory.** The estimate was fitted to sit above the measured plates, and on plates
  unlike those it is wrong in both directions: over by more than four times on a solid
  cube, under on parts with many triangles. A solid 100 mm cube is
  estimated at 1,158 MB and slices at 269 MB. Twenty-five hubs of 20,000 triangles each
  are estimated at 792 MB and peak at 842 MB, because the estimate ignores triangles. The
  100 spacers are estimated at 507 MB, close to their measured 488 to 513 MB.
- **Time.** It is within about a factor of two of the plates it was fitted to, and
  over-estimates the 100 spacers five times (36 seconds for 7).

So the estimates decide nothing. The memory estimate refuses no plate; it is written to
the log beside the measured peak and the ceiling, so that its error can be seen and the
estimate improved. The time estimate is the "seconds expected" in each progress report and
in the log, and nothing else; no screen shows it. Both are refitted on the hosted machine from the measurements phase 3 makes,
and extended to plates heavier than any measured so far.

### The same plate, sliced twice

*Built.*

Orca's output is not byte for byte the same between two slices of the same plate, on any
number of processors: its threads order and split the paths differently, and a few fields
change in every slice. The slice service hands Orca an identical plate every time, which a
test checks, so the variation is Orca's. What is stable, and tested for every plate the
upstream check slices: the number of layers exactly, the print time and filament within 2
percent, the same warnings, and every instance where it was placed. The prints are the
same; the bytes are not. Nothing may be built on two slices of one plate having the same
bytes.

## How well it must do it

Every figure below is either measured, chosen without a measurement, or someone else's
limit, and says which.
All measurements below are from aarch64 Linux machines, almost all from one with 4 processors, with the pinned Orca
2.4.2 and the default set, one slice at a time. The hosted machines are x86_64; one series
of plates measured there is under [Unmeasured](#unmeasured).

### What was measured

Three sets of plates were measured: a grid of small spacers (the plate a user is expected
to want most often), the eight real parts of the robot of the Popcorn Penguins (FRC Team
6238), and a set of reference plates built to be heavy.

| Plate | Instances | Supports | Orca's peak memory (MB) | Orca's time (s) | Sliced file (MB) |
|---|---|---|---|---|---|
| Hex shaft spacers, 10 by 10 | 100 | off | 488 to 513 | 6.2 to 7.1 | 1.81 to 1.82 |
| Spacers, 13 by 12 | 150 | off | 643 to 649 | 9.4 | 2.72 |
| Any one of the eight real parts alone | 1 | off | 97 to 218 | 0.1 to 1.5 | 0.08 to 1.10 |
| One of each real part | 8 | on | 753 to 761 | 9.4 to 12.8 | 4.69 |
| The Popcorn Penguins' target: two of each real part | 16 | off | 863 to 915 | 13.4 to 17.7 | 6.85 to 6.87 |
| The same target | 16 | on | 1,368 to 1,415 | 20.0 to 22.5 | 8.77 to 8.82 |
| Twelve of the largest block (Elevator Block Bottom Inner) | 12 | off | 1,410 | 19.1 | 10.8 |
| The same twelve, in a measuring run with the ceiling raised to 3,000 MB | 12 | on | 2,307 | 34.3 | 14.1 |
| Pulleys | 50 | off | 1,074 | 27.3 | 3.68 |
| Pulleys | 150 | off | passed 2,500 MB and was stopped there, in a measuring run with the ceiling raised | | |
| Six copies of a standard test model of a rabbit (112,402 triangles each), measured on a second aarch64 machine; the heaviest plate ever measured | 6 | on | 2,569 | | |

What these show. The twelve blocks with supports on pass the built ceiling of 2,000 MB and
are stopped there; their figures are from a run with the ceiling raised to 3,000 MB for
the measurement. The plates the Popcorn Penguins actually print peak at 1,415 MB at most
and take 22.5 seconds at most. The slowest plate of their parts measured took 34.3
seconds. Memory grows with the size of the parts far more than with their number: each
further spacer on the grid adds 3 to 4 MB, and each pulley about 20 MB. That is why the limit on
instances is not what protects the machine.

### The limits

There is no target for how long a slice may take beyond the time limit, and none for how
long the check of an arriving part may take; the measured figures are 0.17 to 0.19 seconds
to read all eight real parts and up to 5.8 seconds to accept the largest plate. Measuring
the spacing between shadows keeps the check of a plate near that: every plate of the real
parts is decided in hundredths of a second, and 150 instances of a made-up part of the most
triangles a part may have, every triangle on its outline, nested so that every
neighbouring pair must be measured, take 0.55 to 0.57 seconds, or 2.7 to 2.8 seconds when
they are 25 different such parts. The slowest plate measured is the same 150 instances each
laid by a turn of its own, which makes the slice service turn and look at the part 150
times: 5.5 to 5.6 seconds, where the check on footprints alone took 6.5 seconds on it.
Plates made to defeat the check, a part of 39,321 separate specks standing in the hole
of a ring of 156,000 triangles, take 0.5 seconds for one ring, 3.2 to 3.3 seconds for 13
rings (accepted), and 3.5 seconds for 72 rings, refused once the check has measured
its ten million pairs; with long thin triangles laid over the ring as well, 2.2 to 2.6
seconds, refused. Before the work was bounded the same plates took 23 seconds for one ring
and nearly two minutes for 13, holding the request all that time. The worst case for the
edges of outline is 150 instances of a part of 39,321 separate specks, each laid by a turn
of its own: it is refused once the check has taken eight million edges, after 5.2 to 5.5
seconds and with the slice service holding under 300 MB, where the check on footprints
alone took 7.0 seconds on it; without that bound it took 15.4 seconds and 775 MB. The same
150 instances laid flat are refused in 2.8 to 3.0 seconds, once the ten million pairs are
measured. The worst case for the edges moved into place is the part of three tiny clouds
at the corners of a large triangle, many instances 7 mm apart: 20 are accepted in 1.3 to
1.4 seconds, and 40, 60 or 150 are refused once forty million edges have been moved, in
under 1.8 seconds and 160 MB, where before that figure was counted 40 took 30 seconds and
2 GB, and 60 ran out of memory after 47 seconds.

| Limit | Figure | What it bounds, and where the figure comes from | How it is checked |
|---|---|---|---|
| Memory ceiling, as built | 2,000 MB | The most memory one Orca may reach. Chosen from the measurements: the Popcorn Penguins' heaviest target plate is 585 MB under it. Twelve of the largest block with supports on, and about 95 pulleys or more, pass it and are stopped, with printing some instances later as the remedy | A real slice at a 100 MB ceiling shows the stop; a real slice at a ceiling 5 percent under the plate's own peak shows the spike is caught |
| Memory ceiling, hosted | 6,000 MB, the figure to start from on the hosted service, chosen without a measurement and accepted by the owner as that starting figure on Wed 2026-12-02. The plates measured in the slice container at Railway on Sat 2026-12-05 reached 2,562 MB at most, so the figure is kept but untested at the top | The same, in the slice container, where it is a setting of the slice service. The slice container's own memory limit is set in Railway (its Hobby plan allows one service far more), and Railway stops a container that passes it, which would take the waiting slice jobs too; so that limit is set above the ceiling and what the slice service needs beside Orca. By the measurements: 6,000 MB, plus the 502 MB Orca can rise between two readings, plus 400 MB for the slice service, is 6,902 MB (the sum is a calculation, not a measurement). The slice container's limit at Railway is 8,000,000,000 bytes, above it | A plate between 2,600 MB and the ceiling, measured on the slice container, confirms the figure or changes it ([Unmeasured](#unmeasured)) |
| Time limit | 240 seconds, a setting of the slice service | The longest one Orca may run. It must be long enough that every plate which would finish does finish, and no longer, because a slice that hangs holds up everyone behind it. 240 seconds is about seven times the slowest real plate measured on aarch64 (34.3 s) and eight times the slowest plate measured in the slice container at Railway (29.8 s, Sat 2026-12-05). A plate near 6,000 MB will take longer than anything measured: by the trend of that series, of the order of 70 seconds, inside the limit | A test fires the timer by hand; no test waits |
| Slices at once | 1, a setting of the slice service | Orcas running. Decided by memory, as above | A test with two stand-in Orcas running at once |
| Slice jobs waiting | 4, a setting of the slice service | Places behind the running slice, shared by all users with no limit for one user; the fifth to arrive while four wait is told "busy". The owner's figure (Wed 2026-12-02), so that users the slice service could serve are not turned away; a starting figure, to be changed from what is seen in use | Tests fill the queue: four wait and the fifth is told "busy" |
| Instances on a plate | 150 | The work of the placement check and of writing the plate, not memory. 100 spacers is the plate a user needs; 150 used a third of the 2,000 MB ceiling. No real plate came near it | Tests at 150 and 151 |
| Different parts on a plate | 25 | The upload and the disk: 25 parts of 7.5 MB each is 187.5 MB. Not a measured limit | Tests |
| One part | 157,284 triangles; 7.5 MB (7,864,320 bytes) | The time to read and check one part, and one upload. The owner set the limit on Wed 2026-12-02 so that the two limits meet, and ruled that the times measured with parts of 150,000 triangles, 4.9 percent fewer, stand without being measured again. Reading all eight real parts (7 MB together) took 0.17 to 0.19 seconds | Tests at each limit and one past it |
| A plate configuration without its files | 1 MB, from phase 2; chosen without a measurement, and accepted by the owner on Wed 2026-12-02 | The description alone, and with it all the settings of one plate together. No plate of 150 instances has been measured against it | Tests at the limit and one over |
| The text of one text setting | The length of Orca's default for that setting, never under one character | What one setting can add to the profile written for Orca and to a line of the log. The figure is read from Orca's source when the table of settings is made; no setting offered at the pinned Orca holds text | Tests at the limit and one over |
| A sliced file | 50 MB | What each preview, download and print moves, and each fetch against the 100 MB Cloudflare allows one request. The largest measured is 14.1 MB | A test with a stand-in Orca that writes a larger file |
| Margin, spacing, least size | 3 mm; 5 mm, 8 mm with a raft and 12 mm with supports; 0.1 mm | See [Check a plate before it is sliced](#check-a-plate-before-it-is-sliced). The spacings are measured between shadows, side by side and nested, with room to spare | The upstream check slices the tightest pairs exactly the spacing apart, and the nested plates that pass by a hundredth of a millimetre |
| A part in the part store | Two hours after last use; no count for one user | Disk, and how long a stranger's model rests on the server. The part store's overall limit on disk is what bounds the number of parts: 1,024 MB on one machine, a starting figure chosen without a measurement; the slice container's is not set ([Unmeasured](#unmeasured)) | Tests that move a clock; tests that fill a small limit and see the least recently used part go |
| A slice job remembered | Two hours after it ends; its sliced file only until the front server has stored it | Memory of the slice service process | Tests that move a clock |
| A quiet progress stream | An empty comment line every 15 seconds | Railway's 5 minutes and Cloudflare's 125 seconds without data, both theirs | A test |
| Grace when stopping Orca | 5 seconds, then killed | How long a stop can take to be reported | Tests with a stand-in Orca that ignores the request |
| Retrying a submission while the slice service stops | 300 seconds; the wizard's figure | On one machine a stopping slice service finishes its running slice and turns new submissions away meanwhile ([What a user sees while the slice service stops](#what-a-user-sees-while-the-slice-service-stops)). The page goes on submitting by itself for this long before it says the server could not be reached, so the time limit and the time a new slice service takes to start must together stay under it. At Railway the new slice service is already running when the old one stops | Phase 3's trial of a deploy during a slice |
| A stop at Railway | 20 seconds, a setting of the slice service, set only at Railway; Railway's draining time for the slice service is 30 seconds | The stop ends by itself, ending the running slice and saying what it lost, before Railway kills the container. On one machine there is no such bound | Tests of the bound reached and of a drain before it, with a clock the test moves |
| The start with the whole profile catalog (from stage 1) | Under 3,000 MB and 150 seconds, the requirement; measured about 79 MB and about 0.3 seconds on an aarch64 Linux machine on Thu 2026-12-17 | Half the 6,000 MB ceiling and half the 300 seconds Railway's health check waits for a new slice container. Not yet seen at Railway ([Unmeasured](#unmeasured)) | A test holds the loaded service under 3,000 MB and the catalog loaded once however many requests ask; the time is reported, never a failure |
| The start-up slice (Thu 2026-12-17) | 60 seconds at most, chosen without a measurement; measured about 0.2 seconds, the slice service healthy 0.5 seconds after it was launched, on an aarch64 Linux machine on Thu 2026-12-17 | A slice service that cannot slice never passes Railway's health check ([A new release proves it can slice before it serves](#a-new-release-proves-it-can-slice-before-it-serves)); the bound only ends a hang, far inside the 300 seconds Railway waits. Not yet seen at Railway | Tests of each failure with a stand-in slicer, one of them past the bound on a clock the test moves; one test with the real slicer, its time reported, never a failure |
| The check of an Onshape group's profiles (from stage 1) | 50 problems in one answer; 512 kB for one request, chosen without a measurement | What one check can cost and say | Tests at each limit |
| Near-miss warning in the log (for a slice that came close to a limit without reaching it) | 80 percent of the memory ceiling or of the time limit, chosen without a measurement | At 6,000 MB and 240 s: a peak over 4,800 MB, or Orca running over 192 s | Tests |

### What the slice service itself costs

The largest plate the checks accept is 150 instances of parts at 157,284 triangles each,
23.6 million triangles in all. It was measured at the earlier limit, 150 instances of
150,000 triangles each, 22.5 million in all, and the owner ruled on Wed 2026-12-02 that the
rise is too small to measure again. Measured with a stand-in for Orca, so that only the slice
service's own work was counted: accepting and checking it took 1.8 to 5.8 seconds,
building the plate for Orca took 24 to 28 seconds, the slice job's folder held 269 to
448 MB, and the slice service's own memory peaked at 261 MB at most for one such plate at
a time (276 MB with three sent at the same moment). The plate is written
part by part before Orca starts, so the slice service's peak and Orca's never coincide and
the number of different parts adds disk, not memory. The slice service's memory creeps up
by about 4 MB a plate as one process serves plate after plate, for a reason not found. A
host is sized for 400 MB of it. Idle, it held 48 MB in the slice container at Railway on
Sat 2026-12-05, before stage 1; with the whole profile catalog loaded since stage 1 it
peaks at about 79 MB at its start, measured on an aarch64 Linux machine on Thu 2026-12-17.

With the built ceiling of 2,000 MB a host gives the slice service 3.5 GB: Orca at about
2,500 MB in the worst case measured, 400 MB for the slice service, and a fifth more for
what was not measured.

## Security

**Who can reach it.** Only the front server. Hosted, the slice container is on Railway's
private network and has no address on the internet: it listens there on one fixed port,
over both IPv6 and IPv4, since Railway's private names resolve to either, and Railway gives
it no public address. On one machine (phase 2) it listens
only on that machine's loopback address, as built. Nothing proves that a request
comes from the front server: the private network, or the loopback address, is the only
guard. The slice service does not sign anyone
in and cannot tell a true user key from a false one: it trusts the front server to set the
user key from the user's sign-in, where the browser cannot name one. Its own part is to
keep user keys apart. Every request about a part or a slice job must carry a user key,
and one without it is refused; a part or a slice job is found only under the user key that
sent it; and a request about another user's slice job is answered exactly as if the slice
job did not exist, so nobody learns that it does, and the refusal is logged. A user key
never names a folder itself (see [the part store](#keep-each-part-once-the-part-store)), so
no user key, however it is written, reaches a file outside its own folder. The id of a
plate and the value of a submission, both made by the page, are compared only among slice
jobs of the same user key, so no page can end or be handed another user's slice job by
naming its id or value.

**What it holds.** No credentials: no sign-in secret, no key to the state bucket or the log bucket, no
token of Onshape's or of a printer's. That is why the front server fetches each sliced
file and each batch of log lines from the slice service, where the slice service would
otherwise have needed a credential to store them itself. Its one secret is the address of
PenguinSlicer's project in Sentry ([the log](#the-log)), which lets it send errors and log
lines there and nothing more. Someone who stole it could read nothing with it, but could
spend the month's allowance of errors that PenguinSlicer shares with the statbotics mirror; that
is why it is a private setting of the service, never in the repository, and replaced in
everything the slice service sends. Sentry is the only service outside Railway the slice
service talks to. Beyond that, what it holds is users'
models: each part for two hours after its last use, and each sliced file for the moments
until the front server has stored it.

**What it treats as hostile.** Everything a user can send: part files, the plate
configuration, and every setting.

- **Part files** are read by the slice service's own strict reader before Orca ever sees
  them. A file must be exactly a binary STL of the length its header claims, within the
  size limits, with finite coordinates. Random and deliberately damaged files are thrown
  at the reader in the tests.
- **The plate configuration** is refused if it holds any field the contract does not list.
  Names are bounded in length. Nothing that was sent is echoed at length into a sentence
  or a log line.
- **Settings** are the widest door. The rule is the one under
  [Accept settings](#accept-settings): every setting that is a parameter with a value is
  accepted, for the Orca print settings and the filament profile only and with its value
  checked before Orca runs, and
  every programmatic setting (one that runs a program, one that names a file on the
  server, custom G-code) is refused. A setting that nobody has classified is refused too.
  The G-code a printer needs to start and end a print comes from Orca's own profiles in
  the catalog, never from a user, and no user can replace a value of the printer's or the
  filament's profile.

**Orca as the surface most likely to break.** Orca is a large program written for a
desktop, parsing a file built from a stranger's input. It is confined in layers:

- it receives only parts that passed the slice service's reader, in a plate file the slice
  service wrote itself;
- it runs with an almost empty environment and a home folder inside its scratch folder;
- it is bounded in memory and time, and its whole process group is stopped together;
- in the slice container it runs as a Unix user of its own, with no privilege and no way to
  gain one, that can write only the scratch folder of its slice job: a flaw in Orca cannot
  alter the slice service, read or alter another slice job's files or another user's parts,
  or signal the slice service. When Orca is gone, any process it left is ended, and the
  sliced file delivered is a copy the slice service made, which no later Orca can touch. On
  one machine Orca runs as the same Unix user as the slice service;
- the slice container around all of it holds nothing worth stealing but other users'
  parts.

**How the slice container is built for this.** The slice service itself runs as a second
unprivileged Unix user, never as the administrator of the machine (root): its start command
switches to that user at once, keeping only the three abilities that starting Orca as
another user and stopping it need. One of them, changing user, would let a flaw that runs
code inside the slice service become any user; what the split guards against is a flaw in
Orca, and a mistake in the slice service that writes where it should not. Each file the
slice service writes is its own alone, and it lets Orca's user into one slice's folder and
nothing more. These are checked by running the container's image: a stand-in Orca that
tries to write outside its scratch folder, read another slice job's file or signal the slice
service is refused. If Railway's runtime does not grant those three abilities, the slice
service refuses to start rather than run an Orca it could not stop; Orca's own user can
then be turned off in Railway's settings until it does, at the cost of this confinement.

**What a flaw would expose.** A flaw in Orca reaches one slice job's scratch folder. A flaw in the slice service itself is worse: until the slice
container restarts, it could read every part uploaded, and hand the front server any file
as a sliced file, which the front server would store and a printer would then run. The
slice container can also call the front server over the private network, where it meets
the same sign-in as anyone else.

**What is accepted.**

- A parameter with a permitted value can still make a slice slow or heavy (very thin
  layers, solid infill). The memory ceiling and the time limit bound each slice.
- One user can occupy the whole service. Nothing limits the slice jobs of one user, so
  one user with a plate in each of five tabs can hold all five places, each for up to
  the time limit, while everyone else is told the slicer is busy. Capacity is added if
  that proves too little. How fast one user may submit plates is limited by the front
  server, to 30 submissions a minute for each user
  ([its guide](../front/README.md#the-limits-that-matter)).
- No user can fill the disk: the part store's overall limit on disk bounds all users'
  parts together, each part is at most 7.5 MB and leaves two hours after its last use.
  Nothing counts the parts of one user, so one user with many plates can push other
  users' parts out of the part store. Those users' pages upload them again, and the cost
  is a slice that starts later than usual. The front server limits how fast one user may
  upload parts, which bounds how much one user can push out.
- A slice whose user has left still runs to its end.
- Anything that can reach the slice service's address is believed to be the front server,
  with whatever user key it names; the private network, or the loopback address, is the
  only guard.

## When things go wrong

*Built, except where a phase is named.*

Every failure reaches the user as one sentence saying what happened and one saying what to
do, with a single action offered when one action fixes it. The slice service writes those
sentences and the wizard shows them as they are. The underlying evidence (Orca's own
words, its exit, the measured peak) goes to the log and is never shown as it is, with the
one exception described under
[Orca's own sentence in an error report](#orcas-own-sentence-in-an-error-report).

PenguinSlicer is a hosted service, and its sentences are those of one: a user reads what
they can do something about, and nothing of how the service works inside. Every failure is
one of two kinds ([the error report's contract](../contracts/error-report.md)). A failure
the user can act on, something about the plate, a part, the settings or a busy slicer, says
what is wrong and what to change, with no figure of the inside: "This plate is too large to
slice." says enough, and the memory behind it goes to the log. A failure of the service,
which nothing the user changes can fix, shows every user the same two sentences,
"Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you
were doing when it happened.", with no action and no way of reaching them spelled out. Its
own account (files that cannot be written, a full disk, the slicer missing, crashed or
stopped, a sliced file damaged, a question the page should never have sent) goes to the log
with the failure's own code, first in its evidence, so whoever runs PenguinSlicer can still
tell every failure apart from the log alone. The owner ruled this on Wed 2026-12-02. In the
table below, "the service's words" means those two sentences.

| What happened | What the user is told | What they can do |
|---|---|---|
| A part cannot be used | What is wrong with "this part" (it arrives without a name): not an STL, a text STL, too detailed, too small, flat, nothing to print, larger than any printer; or, when a plate names it, which part is larger than the plate's printer | Export the part again, or simplify it. This arrives on the Parts step and the part is not added |
| A part arrives without its units, or the request without its user key, or a plate that cannot be read | The service's words: faults of the page or of the front server, never of the user | Tell PenguinSlicer developers; the log says which |
| The plate is not acceptable | Which instance is off the plate or too tall, or which two instances are closer than the spacing | Move them, press Arrange, turn supports off, or remove some and print them later |
| A profile or setting is not accepted | To choose from the lists. A setting the slice service does not take is named ("cannot be changed here"), its reason going to the log; a value that does not fit is named with what it must be | Choose again |
| A filament change of a profile is not accepted (from stage 1) | The same, for the filament setting | Change that setting, or put it back to the profile's value |
| A profile's change passes a limit of the printer, found by the check of an Onshape group's profiles (from stage 1) | The setting, the limit, the printer type and the nozzle ("Layer height must be at most 0.14 on a Bambu Lab H2S with a 0.2 mm nozzle, not 0.2.") | Change that setting, or choose another printer |
| Orca refuses settings that each passed the table of settings but do not work together or on this printer (a first layer higher than the nozzle is wide, for one) | That the slicer cannot use these print settings together on this printer, naming the settings the plate changes from its profile. Orca's own reason goes to the log only | Put one of those settings back to the profile's value; the wizard offers Back to Settings |
| The slicer is busy: all five places are taken | "The slicer is busy with other plates." | Wait a minute and slice again; the same plate may succeed unchanged. The page does not try again by itself |
| The plate needs too much memory | "This plate is too large to slice." The memory ceiling and the peak go to the log | Remove some instances or the largest part and print them later; for a single instance, split or simplify the part |
| The slice ran out of time | "The slicer took too long on this plate." | The same remedies |
| Orca found two instances' paths would meet | Which two, and that supports are the likely cause when they are on | Spread them out, turn supports off, or remove some and print them later |
| A part has a gap with nothing under it | Which instance, and between which heights nothing would be printed. The error report also carries Orca's own sentence | Turn supports on, offered as the single action. With supports already on, the part must be repaired |
| Nothing printable was found | That no layers were found (a surface with holes, a part too thin), or that the print is empty (a part thinner than the nozzle prints), naming the part when the plate has one | Repair the part in CAD, or check its size |
| An instance lies partly or wholly off the plate in Orca's eyes | That it is not on the plate | Move it |
| Orca failed and gave only a general reason | "The slicer could not slice this plate." Orca's warnings go to the log only | Try another orientation or other print settings |
| Orca failed so, and an instance touches the plate only along an edge or at a point, too narrow there for one line of the first layer | Which instance, and that the slicer can give it no first layer | Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion to Raft (only the one missing is named) |
| Orca crashed, or something on the server killed it | The service's words | Tell PenguinSlicer developers; where trying again may help, the wizard offers Slice again |
| Orca finished but its file is missing, damaged or incomplete | The service's words | The same |
| The sliced file is larger than 50 MB | That the sliced file is too large, and how large it may be ("50 MB") | Remove some instances and print them later; for a single instance, split or simplify the part |
| The server could not write into the slice job's folder (a full disk, for one), or could not save the sliced file, or could not read its own settings | The service's words | The same |
| Orca is missing from the server or will not start on it | The service's words | Tell PenguinSlicer developers |
| An uploaded part cannot be kept (a full disk, for one), or arrives without its size or cut off | The service's words, on the Parts step | Tell PenguinSlicer developers |
| The slice service has a bug | The service's words. The full trace goes to the log | Tell PenguinSlicer developers |
| The slice job is not known (it expired, or the slice service restarted) | From phase 2: if the slice was waiting or running and was submitted less than two hours ago, nothing, the page submits it again by itself. If it had finished, nothing: the page finds its sliced file through the front server, which keeps it until two hours after the slice ended or two hours after its last print ended, whichever is later. Once the sliced file itself has expired, the page keeps the plate and, on its Preview or Send step, says that the slice has expired | Nothing, or slice again |
| A part is no longer in the part store (phase 2) | Nothing: the page uploads it again and submits again | Nothing |

A user sees nothing new for Sentry. The owner hears of a failure of the service in this
table as a Sentry error, once while it keeps happening, and a failure a user can act on is a
Sentry log line with its code, which mails nobody ([Errors and long work, in Sentry](#errors-and-long-work-in-sentry)).

Two endings of a slice job are not failures and appear in no error report: a slice job
replaced by the same plate's later slice, and one ended because the slice service was
asked to stop ([End a slice job early](#end-a-slice-job-early)). The user sees nothing of
the first, and of the second only what
[What a user sees while the slice service stops](#what-a-user-sees-while-the-slice-service-stops)
describes.

The sentences a user can act on call the slice service "the slicer", as in a busy slicer
or one restarting. None names a person or a role; the only people named are the
PenguinSlicer developers of the service's words. Where a remedy is to print some instances another time,
the sentences say "print the rest later" or "print them later", the words of the wizard's
panel. A test for every failure checks that the
sentences say nothing of the inside (no disk, file or folder of the service's, memory,
crash, request or "needs fixing"), and that its log line holds its code and its whole
account.

Two failures have a known weak spot. A part whose very first layer is empty because the
part is too thin where it stands (a needle thinner than the nozzle prints, for example)
fails with only the general sentence, because the pinned Orca writes that reason nowhere
the slice service can read. That is a known limit and stays as it is: no check is added for
such a part and Orca is not patched for it. The one empty first layer the slice service
explains is a part resting on no face of its own, as described under the placement check
above, found by the slice service's own measure and never by a reason Orca did not give.

### Orca's own sentence in an error report

*Built.*

The rule is that Orca's own words go to the log and are never shown: the slice service
writes its own sentence from them, naming the instance and the heights. There is one
exception. On the two failures about a gap with nothing under it, with supports off and
with supports already on, the error report carries Orca's own sentence as well, as a
quotation for the user ("Object can't be printed for empty layer between 9.9 and
11.34"). The wizard shows it under the folded Details of the failure, marked as Orca's,
for the user who knows Orca or who searches for the failure
([the wizard's guide](../wizard/README.md#orcas-own-sentence-under-details)). Nowhere
else are Orca's words shown.

It costs little. The slice service already reads that sentence to write its own, and the
upstream check pins its wording, so a new Orca version that changes it is noticed before
any user sees the change. The slice service's part is one more field of the error
report, filled on those two failures and on no other, with a test for each;
[the error report's contract](../contracts/error-report.md) has the field. The quotation is
at most 300 characters: a longer sentence of Orca's is left out rather than cut, since a
cut quotation would no longer be Orca's words. With supports on, Orca can name other
heights for the same part, and the quotation is whatever Orca said.

### What a restart does

A slice service process that restarts has forgotten every slice
job, and from phase 2 it empties the part store as it starts. At start it also removes every
slice job's folder left by an earlier process that is no longer running; a folder's name records
which process made it and when that process started, so a living process's folder is never
taken for a dead one's. What the user sees, case by case, is the table "The slice
container restarts" in [the architecture](../docs/architecture.md#what-a-restart-does). The
one loss is time: a slice that was cut off runs again from its start.

### A new release proves it can slice before it serves

*Built Thu 2026-12-17.*

That morning a release was deployed whose slice service started, passed Railway's health
check and the deploy check, and then failed every real slice: in the slice container the
slicer runs as a user of its own, and the new code had left files where that user could not
read them. The checks never sliced anything, so nothing showed the fault until the walk after
the deploy, when the release was already serving users; it was put back by hand three minutes
later.

So a slice service now slices one small plate of its own as it starts, before it tells
Railway it is healthy. The plate is the smallest that still does what a user's slice does:
one small built-in part on the built-in default's printer and nozzle (the H2S with its 0.6 mm
High Flow nozzle), with its first filament (PETG) and the print settings its medium layers
choose, the printer, filament and print settings put together from the profile catalog as for
a user's plate, and the sliced file written. It goes through exactly the steps a user's slice
takes, with the slicer run the same way, as its own user in the container, so a fault of the
kind seen that morning fails it. Until it has sliced, the health check answers "not healthy"
with a short reason. If it fails, the slice service stays not healthy for as long as it runs:
Railway never moves the name to it and keeps the previous release serving, and the reason,
with the slicer's own words, goes to the log and to Sentry as a failure at start.

It costs almost nothing. On an aarch64 Linux machine the slice took about 0.2 seconds and the
slice service was healthy half a second after it was launched, against the 300 seconds
Railway's health check waits for a new slice container. It is bounded at 60 seconds, after
which it counts as failed. It takes the place of one of the slices that may run at once, so
it never runs beside a user's slice in a way the limits forbid, and nothing of it is seen by
a user: it is no slice job, nothing of it is left behind, and nothing is stored. A request to
stop during it ends it at once, as it ends a user's slice. A setting turns it off, for the
test suites that start the slice service without a real slicer; it is on by default, as in
the container.

The container's own checks stay. They are run by hand in the deployed container, slice the
same plate, and also check what the start-up slice cannot: that the slicer is confined to its
own folder and that the slice service stops properly. The start-up slice is the part of them
that runs at every start, by itself.

### What a user sees while the slice service stops

*Built in phase 2; the stop at Railway, with its own time bound, built in phase 3.*

**What Railway does at a deploy.** Railway starts the new slice container while the old one
still runs. When the new one passes Railway's health check, Railway moves the slice
service's name to it, and within three seconds tells the old one to stop. A new container
that cannot start, or cannot slice, never passes its health check and never takes over
([A new release proves it can slice before it serves](#a-new-release-proves-it-can-slice-before-it-serves)). So by the time the old slice service
is asked to stop, every new request of the front server already reaches the new one. Railway
gives the old container 30 seconds, its draining time, before it kills it; the time was
chosen short because nothing can count on reaching the old process once the name has moved,
and a short time frees its memory sooner (Railway took about 45 seconds in practice).

**When asked to stop.** A deploy asks the slice service to stop, and the project is
deployed continuously, so this happens while people are slicing. It does four things:

1. **It finishes the slice it is running,** bounded by the time limit, and keeps
   answering until the front server has fetched and stored that sliced file. Then it
   finishes writing the answers it is in the middle of, above all the one that tells the
   front server its copy is deleted, waiting at most ten seconds for them, so that the
   front server is never left asking again for an answer that was cut off. On one machine it
   then goes on answering until the front server has fetched every line of its log, for at
   most ten seconds more ([the log](#the-log)), finishes writing the answer that told it so,
   and exits. At Railway the stop has a time bound of its own, 20 seconds, under the
   draining time: a slice not finished and collected by then is stopped as at a second
   request to stop (below), and the slice service does not wait for its log to be fetched,
   since the front server's fetches already reach the new one. What follows the 20
   seconds, waiting for the slicer to go and for the answers being written, shares 8
   seconds more, so the whole stop takes at most 28 seconds. So the old slice service
   always ends by itself, saying what it lost, before Railway would kill it.
2. **It ends the slice jobs still waiting,** each ended early with the reason that the
   slice service was asked to stop, so that its page submits the plate again by itself.
3. **It answers each new submission with an answer of its own,** different from "busy",
   which says the slice service is stopping.
4. **On a second request to stop it stops the running slice too,** which is then ended
   early for the same reason, and exits as soon as Orca is gone, without waiting for any
   sliced file to be collected; a sliced file not yet collected is lost with it, and that
   slice runs again when its page submits again.

A slice that finished before the request to stop, and whose sliced file the front server
has not yet collected, holds the stop just as the running slice does. Run by hand on one
machine with no front server, nothing collects a sliced file, so a slice service that has
sliced anything waits for the second request to stop.

Nothing else holds a submission meanwhile. The front server keeps nothing back for
later: it passes the slice service's answer to the page
([the front server's guide](../front/README.md#a-plate-configuration-submitted-while-the-slice-service-stops)).
At Railway it first makes the request once more on a new connection, which reaches the new
slice service; only a second "stopping" reaches the page. The wizard shows the slice as
waiting, says that the slicer is restarting, and submits again by itself until the new
slice service accepts, for up to 300 seconds. The new slice service starts with an empty
part store, so the page uploads the plate's parts again when it is told they are missing.

What each user sees at a deploy at Railway, with the time limit of 240 seconds:

| The user | What they see |
|---|---|
| Their slice was running | If it ends within the 20 seconds and its sliced file is collected, nothing unusual. Otherwise it is stopped there, and the page, finding the slice gone, submits it to the new slice service by itself: its progress starts again from nothing, as after any restart |
| Their slice was waiting | Their slice job is ended early and the page submits the plate again; the new slice service, already running, accepts it |
| They submit while the old slice service is stopping | Their submission reaches the new slice service, which accepts it as usual |

On one machine, where nothing starts a new slice service first and the stop has no bound
of its own, the running slice goes on to its end and its sliced file arrives as always; a
user who submits meanwhile sees a slice that is waiting, with words saying the slicer is
restarting, until the new slice service has started and accepted it. That wait is the rest
of the running slice (at most the time limit of 240 seconds), the moment the front server
takes to store its sliced file, and the time the new slice service takes to start. If it
passes 300 seconds, the wizard treats the server as one that cannot be reached: the user is
told so and must press to try again. Their plate is kept either way.

A user is thus shown what is true, a slice that is waiting or starting again, and never an
error for a deploy that goes as designed. At Railway the cost of a deploy is at most one
running slice done over again.

**Old and new versions together.** A deploy replaces one container and not the other, so
a new front server meets the previous slice service and the reverse. Each container's
previous version must work against the other's new one: a change to the plate
configuration's contract or to the HTTP interface is made so that the previous front
server still works against the new slice service, and the previous slice service against
the new front server.

## The log

*Built: one line for every change of a slice job's state, written to the process's
output and kept for the front server to collect, with the name of the component, the time
and the user key on every line, and from phase 3 the figures for sizing and three more kinds
of line; and, built Wed 2026-12-16 and its test error and line seen at the real Sentry that
day, the slice service's own errors and the lines of each slice job sent to Sentry.*

The owner runs the service alone and cannot look at a user's screen, so the log has
to answer what went wrong and whether the service is the right size. The slice service
writes one line for every change of a slice job's state, and one for a plate refused
before any slice job exists. The line that accepts a slice job says how many slice jobs
were running or waiting before it, so that the log shows whether slicing queued. The line
that ends a slice job carries the figures for
sizing: how long it waited, how long Orca ran, Orca's peak memory beside the memory
ceiling and beside the estimate, the estimated and actual time with Orca's processor time,
the sizes of the parts and of the sliced file in bytes, and the number of parts and of
instances.

The record is kept in full only for the Onshape groups the front server says so of, with each
request. Every other line is reduced as it is written, before the process's output, the front
server or Sentry has it: it keeps ids, figures, settings and Orca's sentences, in which each part
is "part 1", "part 2" and so on, and no name, address or whole serial number
([the contract](../contracts/slice-http-interface.md#the-record-of-a-group)).

Three more kinds of line. A warning for a near miss, a slice that passes 80 percent of the
memory ceiling or of the time limit without reaching it: near misses are what says a limit
is about to start refusing real plates. One line a minute with the memory the slice service
and its Orcas hold together and the number of slices running and waiting, which shows how
close the container came to its limit. And a line for every exception, with where it
happened, and every refusal.

The slice service does not store its own log: hosted, it holds no credential to store
anything with. It keeps its most recent 10,000 lines in memory, each numbered and stamped
with the time to the thousandth of a second, and writes every line to its own output as
well, so a line that falls out of memory before the front server fetches it is still in
the host's log view; the front server is told how many it missed. The front server fetches
the slice service's new lines every 5 seconds, up to 1,000 at a time, and writes them,
with every other component's, into one file each minute, adding the user's Onshape group, which
the slice service never knows. Every line carries the component that wrote it, so a
reader of the one log can pick out the slice service's lines or read them among the
front server's in the order things happened. In phase 2 the files go into a folder on
the one machine, and from phase 3 into the log bucket. Where the log goes and how it is
read is in [the architecture](../docs/architecture.md#reading-what-happened) and
[the front server's guide](../front/README.md#the-log).

**Lines at a stop.** *Built.* On one machine no line is lost at a stop. A slice service
asked to stop, once its sliced files are collected and its last line written, goes on
answering until the front
server has fetched every line it wrote, and only then exits; a line written while it waits
(a refused plate, for one) must be fetched too. Only lines the slice service has actually
sent count as fetched: a front server that still holds its place in the previous slice
service's lines, as it does when it first asks a new one, is told nothing is fetched and
starts again from the first line. It tells the front server it is stopping
with every answer about its lines, and the front server then asks again at once, so the
wait is normally a fraction of a second and at most about 5 seconds. The wait is bounded
at 10 seconds, the front server's 5 seconds between fetches and 5 more for one late or
failed fetch; past it the slice service writes a line saying how far the front server got
and exits, and its last lines stay only in its own output. A front server that is itself
restarting at that moment, or one of the previous version that fetches once a minute,
meets that bound. A second request to stop ends the wait at once. The owner chose this on
Wed 2026-12-02, together with the fetch every 5 seconds.

At Railway the slice service does not wait for its lines to be fetched. By the time it is
asked to stop, Railway has moved its name to the new slice container, so the front server's
fetches reach the new one and nothing can count on reaching the old. Its lines up to the
last fetch, at most 5 seconds before the stop, are in the log bucket; its last lines (that it
is stopping, what it ended, that it stopped) stay in Railway's own log view, which keeps
seven days, and are not in the log bucket. Every line the new slice service writes reaches
the log bucket. A crash, here as on one machine, loses at most the last 5 seconds' lines
from the log bucket, and those too are in the host's log view
([the architecture](../docs/architecture.md#the-slice-services-lines-at-a-deploy)).

**Its version on its lines.** The slice service's version, the moment its image was built
and the commit it was built from, is on its line at start and on its line once a minute,
as it is on its answer to Railway's health check. The deploy check finds the
slice service's release by it in the log bucket, whether or not the slice service was
deployed just then. On one machine it has no version.

### Errors and long work, in Sentry

*Built Wed 2026-12-16, tested against stand-ins for Sentry, and tried against the real
Sentry that day
([the calibration record](../docs/orchestration/sentry/records/2026-12-16-calibration.md)):
the slice service's test error and test line were sent from the slice container and read
back, and the report of a restart without a stop arrived after its process was killed at
Railway. What Sentry does beyond what that run read is believed.*

The log bucket keeps everything but tells nobody anything: nothing in it mails the owner
when the slicer breaks. So the slice service also sends to Sentry, a hosted service that
collects errors, mails the owner about each new one, and keeps log lines that can be
searched. The log bucket still gets every line, whole; Sentry gets the lines that matter for
noticing and understanding a problem. The front server sends to the same Sentry project for
itself, printer delivery and the page. It does not pass on the slice service's lines it
gathers, since the slice service has already sent what it sends: each thing is reported once,
by the component where it happened.

**What becomes a Sentry error, which mails the owner.** A slice that fails inside the
service (Orca crashed, was killed or is missing, its output cannot be read), titled with the
failure's code, so the mail says what failed and where in one line under 100 characters. An
exception in the slice service's own code, with its message and where it
happened, including one that ends the process, which is sent before the process exits. A
setting the slice service refuses at start, sent before it exits, naming the setting. And a
slice service that starts again and finds that the one before it never stopped cleanly:
it says when the previous one was last seen and which slice jobs it held. That last report
needs the work folder to outlive the process. It does on one machine, and at Railway too:
on Wed 2026-12-16 the slice service process was killed in the slice container, its work
folder was still there when it served again, and the report arrived. A slice service killed outright by the system
sends nothing itself; the front server then reports each slice job it held as lost.

**What becomes a log line, which mails nobody.** A failure the user can act on, with its code
and the user key: the plate too large to slice, two instances too close. These are the
user's situation, not a fault of the service. A part that does not fit or instances too close
is never a Sentry error, and its line carries only the code and the figures, never the
sentence, which names the part. A routine answer to the front server that is no fault (a
slice job not known after a restart, a file already gone at a deploy) is a quiet line. So is
the slice service starting and stopping. An early warning, sent once while it stands: a slice
past 80 percent of the memory ceiling or the time limit, every place taken, the container's
memory past three quarters of its limit.

**The lines of each slice job.** A slow, stuck or failed slice has to be understood from
Sentry alone. Each slice job sends a start line when it is accepted (how many parts and
instances, the bytes uploaded, the printer, filament and process, how many slice jobs were
ahead, the limits and the estimates), a progress line every 5 seconds while Orca runs (the
stage Orca reports, how long each stage has taken so far, and Orca's memory now and at its
peak), and a finish line however it ends (how it ended, the code and Orca's own reason and
warnings when it failed, the stage it failed in, how Orca exited, the wait, the times, the
peak beside the ceiling, the size of the sliced file). Five seconds because the plates
measured at Railway took 4 to 30 seconds: a line a minute would show none of them, while at
5 seconds they send up to five and a slice at the time limit 48. A shorter slice sends no
progress line and loses nothing, since its finish line holds every stage's time. The
interval is a setting. The slice service never learns a user's Onshape group or names, so the front
server sends its own line when it accepts the slice job, and a reader joins the two by the
slice job's id.

**What never goes.** The inside of a user's documents (part and instance names as fields,
geometry, the contents of parts and sliced files), secrets, and anything shaped like an IP
address, which is replaced. Everything else an error carries goes, its cause text included:
the slice service's own account of a failure and Orca's reason and warnings, each cut at
8,192 characters (the log bucket keeps them whole). **The known limit:** Orca's warnings and
the slice service's account of a failure can quote a part's name ("It seems object Bracket #1
has floating regions"), and that text is sent, but never for the placement failures above.

**Keeping it within the free plan, and quiet.** A fault that keeps happening is mailed once;
while it goes on, at most one line a minute counts its repeats. It is mailed again only when
it has been quiet a week, when it comes back after a new release, or when it has stood a
week since its last mail. One slice job makes at most one error. The slice service sends at
most 10 errors a day for each slice service process; past that it sends one more saying it
is holding errors back, and the rest become lines. It remembers what it sent in its work
folder, so a restart on the same folder does not send a standing fault again. Its lines
have day ceilings of their own (17,280 progress lines, one slice running all day; 4,000
start and finish lines; 1,000 others), each counted apart, so a flood of progress lines
never costs a finish line.

**When Sentry fails.** A send that Sentry refuses, drops or never answers changes no answer
and holds no slice: it is counted and printed. The slice service's own sending faults are
caught the same way. At a stop it waits at most one second for what is still to be sent,
inside the stop's time bound at Railway. A hosted slice service without the project's
address does not start, so a deploy that lacks it fails its check and the running version
keeps serving. On one machine, with no address, nothing is sent and everything else runs as
it would.

## Taking a new Orca version

*Built: the upgrade command and the checks that guard it, the table of settings taken
from Orca's source, the classifying of each setting, and the new version rolled out as a
new image of the slice container.*

The slice service rests on Orca's program, its profiles, its command line, its codes, the
wording of some of its messages and the format of its debug log. Any of these can change
in a new version. The design makes taking a new version routine and makes a broken
assumption loud.

- **The version is stated in one place.** Everything else reads it from there.
- **One command moves it.** It downloads the new release and verifies it against the
  publisher's checksums, installs it beside the current one so that a failed download
  changes nothing, regenerates the profile catalog, its table of layers and the default set
  from the new Orca's own profiles, with each own filament profile written again over its
  new parent and the offered list checked against the new catalog, and runs
  the upstream check, whose tests pin every behaviour of Orca the
  slice service relies on. Each of those tests states
  what it protects, so a failure names the assumption that broke.
- **It needs the new version's source as well as its release,** because the table of
  settings is taken from the source: each setting's name, kind and permitted values, and
  Orca's own label, group and explanation for it. Orca publishes no checksum of its source,
  so the command keeps the checksum of the source it downloads, and every later download is
  checked against it. The command regenerates the table after the profile catalog.
- **Every new setting is classified before the work is finished,** as a parameter, as
  programmatic or as not offered, by the agent taking the version. Making the table stops,
  naming each setting classified nowhere, and the upstream check fails when it finds one
  or when the table in the repository is not the one the source gives
  ([How the list of accepted settings is made](#how-the-list-of-accepted-settings-is-made)).
- **Going back is the same command** with the old version.
- **Everything that knows Orca's quirks is in one part of the code,** with its stand-in
  for the fast tests, so a change is made in one place and its stand-in beside it.

After the command passes, three things deserve a person's eye: what changed in the default
set's values, since a changed default changes every slice; which settings appeared in or
left the table of settings; and which profiles appeared in or left the catalog, since an
Onshape group's configuration may name one
([Who notices a configuration that names a profile the catalog has lost](#who-notices-a-configuration-that-names-a-profile-the-catalog-has-lost)).
Then the one-off slice of every printer type and nozzle is run with the new Orca
([Offer profiles: the profile catalog](#offer-profiles-the-profile-catalog)), and the
offered list gains whatever no longer slices.

A fourth thing stops the command instead of waiting for an eye: an own filament profile
that fails the build. A new version in which a
replaced setting is gone, has changed its form, or has taken the own value as its own
stops the build at that setting, which is the moment to look at it. A new version that
ships a profile of the same name or filament id stops it too: when Orca's values are
acceptable, the own file is deleted, and every saved document keeps working, since the name
is the same. Keeping the own values instead needs a new name, and the old name is then
lost to an Onshape group whose saved configuration names it
([Who notices a configuration that names a profile the catalog has lost](#who-notices-a-configuration-that-names-a-profile-the-catalog-has-lost)).

Hosted, a new Orca version is a new image of the slice container, built with the version
after the upstream check passes, and deployed like any other change. The image installs
Orca from the one place its version is stated, and its build fails when Orca lacks a
library the image does not have; it ends by slicing a small part with the real Orca, so an
Orca that does not run on the host's kind of processor never reaches a user. The upstream
check itself is run when the version moves, not at every build, since it takes minutes and
a gigabyte or two.

**Where it stands.** The version stays at 2.4.2. Orca 2.5.1 packs the Bambu Lab profiles
into a single file of a format the catalog's generator cannot read yet, so the catalog
cannot be regenerated from it. The upgrade and the return were both tried on real versions
and left no change behind.

**The rule on patching Orca.** The strong preference is not to patch. A workaround that
avoids a patch is almost always preferred. A small patch is reasonable when it is needed
to reach a goal, whether for an error, for progress or for a minor feature. Every patch is
paid for again at each new version, and for Orca the price is high: a patched Orca can no
longer be the published release and must be built from source, which is why each patch to
Orca is the owner's decision and why the upgrade command stops when a patch exists. There
is no patch as built. The one place a patch would buy something is the reason for a part
whose first layer is empty ([When things go wrong](#when-things-go-wrong)), and none is
made for it.

**The rule on reading Orca's source.** An implementer may read Orca's source to
understand its algorithms and methods, and never copies its code. Orca is licensed under
the AGPL and PenguinSlicer under the MIT licence; the licence covers the code as written,
not the idea behind it.

## How it is tested

*Built, for everything this guide marks as built.*

Two suites, with different jobs.

**The fast suite proves the slice service's own behaviour.** It runs no real Orca, opens
no network connection and never waits. It reaches every branch of the code, and a change
that leaves a branch unreached fails. Its rules:

- **Time never passes by itself.** A test never sleeps and never waits a number of seconds
  to see whether something happened. The time limit's timer is replaced by one the test
  fires; expiry is tested by moving a clock, and the sweeper that removes what expired
  waits on the test's clock too; a test waits on an event, never on a duration.
- **Orca is a stand-in that misbehaves on demand.** It is a real separate process with a
  mode for each way Orca can go wrong, so the hard cases of stopping and of deciding how a
  slice ended are all exercised in an exact order chosen by the test.
- **Every failure the front server can be answered with is produced on purpose,** through the code that really
  raises it, and its sentence, remedy, action and evidence are asserted.
- **Hostile files.** A kept collection of bad part files, and randomly generated and
  damaged files, are thrown at the part reader, with the same examples on every run.
- **The placement check is held to the wizard's.** The shared set of plates, some just
  passing and some just failing, is run by this suite and by the wizard's
  ([Shared plates for the two placement checks](#shared-plates-for-the-two-placement-checks)).
- **No test can hang.** Behind every wait is a backstop that fails the test and names what
  never happened.
- **Nothing reaches Sentry.** The fast suite replaces the Sentry sender with a list the test
  reads, and refuses to run with a real project's address in its environment. The few tests
  that use the real Sentry library send to a small stand-in receiver on the machine: one
  checks that what leaves holds only the allowed fields, and two start the slice service as
  its own process to show that an exception that ends it, and a setting it refuses at start,
  arrive before it exits. A test plants a part name, a secret and an address on every path
  the slice service sends from, and fails if any arrives (but the part name in free text,
  the known limit); with the replacement turned off it fails for each. One test runs each
  required slicer failure from the stand-in Orca through to what would be sent, and checks
  there is one finish line for each, with Orca's reason whole, and an error only for a
  failure of the service.
- **Any order, any number of times.** The suite is run in random order and repeatedly; a
  test that fails once is fixed at its cause.

**The upstream check proves what only the real Orca can.** It runs one slice at a time,
since a slice can take 1 to 2 GB. It slices the 100 spacers and the eight real parts,
alone and on mixed plates, and holds the summary, the warnings and every instance's
placement to the measured values. It pins Orca's stages, its codes, the wording the slice
service reads, the debug log's format, the two spacings side by side and nested, the stop
at the memory ceiling
and the catching of the spike. It also keeps the stand-in honest, by comparing the
stand-in's progress lines and log line with the real ones. It fails when the pinned Orca
has a setting that is classified nowhere or when the table of settings is not the one its
source gives, and it slices with the table's values and with a setting of every kind
changed, and finds each in the settings Orca says it used. It also pins the wording of the
one sentence of Orca's that a user is shown, with supports off and on. Since stage 1 it
also slices the H2S's 0.4 mm standard nozzle and the A1's 0.4 mm nozzle and holds each
sliced file's nozzle, flow and printer type; slices every built-in default profile as the
configuration's first form named it and as converted to its second form, on the H2S's
0.6 mm High Flow nozzle, and finds the G-code the same but for the lines that name the
profiles; slices the sample part with each row of the table of layers on one nozzle of
each printer type; and slices filament changes, the least filament values accepted, and
values past the printer's limits, holding what Orca does with each. Every real-Orca run
takes a lock, so that one real Orca runs on a machine at a time, and is bounded in time
and memory.

**The one-off slice is a calibration run, not a test.** It slices the sample part on every
printer type and nozzle of the catalog with the real Orca, once each time the catalog is
built, and writes its record; it was run on Thu 2026-12-17, when all 57 sliced
([Offer profiles: the profile catalog](#offer-profiles-the-profile-catalog)).

**The container's image is checked by running it.** Four checks run the image as the
host would, outside the fast suite since they need the container tool: it answers on its
port; its processes run as the intended users with only the intended abilities, and a
stand-in Orca that tries to write outside its scratch folder, read another slice job's
file or signal the slice service is refused; the real Orca slices a small part as its own
user; and a request to stop it, as the host sends at a deploy, ends it cleanly. They show
what a single user with no privileges, which the fast suite runs as, cannot.

**The previous release is kept.** The fast suite keeps the previous release's example
requests and answers and checks that the new slice service still answers them as the
previous front server expects, so that either container can be deployed before the other.

**What only the host can prove.** The memory and time of plates between 2,600 MB and the
hosted ceiling, a stop at a deploy while a slice runs, and the start and memory of the
slice service with the whole profile catalog. What the host has already shown,
on Sat 2026-12-05: Orca slices there, eleven plates measured; Railway's runtime grants the
slice container the abilities its start command asks for; and a stopping container is given
the draining time set for it.

From phase 2, each row of the table "The slice container restarts" in
[the architecture](../docs/architecture.md#what-a-restart-does) is tested in two ways. The
slice service's own fast suite proves its half of each row through its interface: a new
slice service starts with an empty part store and knows no earlier slice job, so it lists
the missing parts when a plate names them; a slice still waiting at a stop is ended early
with the reason that the slice service was asked to stop; a submission during a stop gets
the answer that it is stopping. The front server's and the wizard's suites prove their
halves against their own stand-ins. And one joined suite, outside the fast suites, runs the
real front server and the real slice service together, with the stand-in Orca, drives the
wizard in a browser, and restarts the slice service at each row's moment
([the architecture](../docs/architecture.md#keeping-it-true)).

A change to the slice service is checked once, as a finished whole before it merges, by
someone who did not write it: the suites are rerun in random order, the riskiest changed
checks are broken on purpose to see a test fail, and hostile inputs are tried wherever the
change reads something from outside.

## What is built and what is not

**Built and tested, for one slice service process on one machine:**

- the HTTP interface, with the user key on every request about a part or a slice job, and
  each user's parts and slice jobs kept apart;
- the part store, with each part uploaded once, checked on arrival in its units, kept for
  two hours after its last use and bounded by a limit on disk of 1,024 MB on one machine
  and by no count for one user;
- the units of each part, applied only here, and the refusal of a part without a units
  label;
- plate configurations that name parts by hash and carry no files, of at most 1 MB, each
  instance turned by one of the six axes or by a general rotation, with every part the part
  store lacks listed in one answer;
- the checks on every part and on every plate;
- the profile catalog and the default set, for Orca 2.4.2, with one own filament profile, Polymaker G-Flex PETG;
- every setting that is a parameter with a value, for the Orca print settings, each value
  checked before Orca runs;
- the table of settings, taken from Orca's source, with every setting classified, and
  supplied to the front server;
- slicing with Orca, with Orca's own stages and percentages as progress;
- one slice at a time and four waiting, with "busy" beyond that, both settings of the slice
  service;
- stopping a slice job at any stage, leaving no Orca and no files, with a request that
  cancels a slice job;
- the memory watchdog at a ceiling of 2,000 MB, a setting of the slice service;
- the time limit of 240 seconds, a setting of the slice service;
- Orca's reasons read from its result file, its debug log and its output;
- one log line for every change of a slice job's state;
- the upgrade command and the upstream check;
- the shared set of plates for the two placement checks, the first piece of phase 2, run
  through the slice service's own interface;
- the spacing measured between instances' shadows, their true shapes seen from above, so
  that parts nested by hand pass, with the check's work bounded whatever the parts (the owner's
  feedback on the phase 2 review);
- a plate's later slice replacing its earlier one, by the id the page gives each plate;
- a repeated submission answered with the first attempt's slice job;
- the reason in the last progress report of a slice job ended early;
- the number of slice jobs ahead, in a waiting slice job's progress report;
- a slice job that goes on without its page;
- a slice job remembered for two hours, and its sliced file deleted once the front server
  has stored it;
- the list of slice jobs, for a restarted front server;
- the limit of 50 MB on a sliced file;
- Orca's own sentence in the error reports of the two failures about a gap with nothing
  under it;
- "print the rest later" (or "print them later") in every sentence whose remedy is to print
  some instances another time, the wizard's words, and the two limits on instances and on
  different parts said as what "can be printed together";
- plain words in every sentence, in two kinds: a failure the user can act on says what to
  change, with nothing of how the service works inside; every failure of the service says
  "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you
  were doing when it happened.", the one sentence that names people to tell, its detail going to
  the log; no sentence names a role, and the slice service is "the slicer";
- finishing the running slice when asked to stop, ending the waiting ones, answering new
  submissions meanwhile with an answer of its own, and stopping the running slice too on a
  second request to stop;
- its log lines kept for the front server to collect, each carrying the component's name,
  the time and the user key, and its output made of those lines alone, with none of the web
  server's lines for each request among them;
- a test of its own part in each row of the architecture's table of what a restart of the
  slice container does.

With that, everything phase 2 asks of the slice service is built.

**Built and left as it is, unused:** the request that cancels a slice job. The
front server never sends it.

**Phase 3, hosted on Railway, built and tested in the fast suite and, for the container,
by checks run inside the running container** (run once on Railway on Sat 2026-12-05, where
every check passed: it answers over both address families on the private network, has no
public address, runs as the intended users with only the intended privileges, keeps Orca
to its own folder, slices with the real Orca, and stops cleanly at a deploy):

- the time limit, the number of slices at once and the number waiting as settings of the
  slice service;
- the memory ceiling set for the slice container, starting from 6,000 MB;
- the command that measures plates of rising weight inside the slice container;
- the comment line on a quiet progress stream;
- Orca as a Unix user of its own, the slice service as another, and the slice container's
  image with its start command, listening only on Railway's private network over IPv6 and
  IPv4;
- a new Orca version as a new image;
- the previous release's requests and answers kept, so either container can be deployed
  first;
- the log's figures for sizing and its three new kinds of line;
- of the hosting design, built in the fast suite and run on Railway (its container
  deployed in the Railway project's production environment and its checks passed there,
  Sat 2026-12-05 18:55 PT): the answer to Railway's health check, with nothing else done
  (from Thu 2026-12-17 "healthy" only once the start-up slice has sliced, shipped Thu 2026-12-17); the
  slice service's version, written when its image is built, on that answer and on its lines
  at start and once a minute; and the stop's own time bound of 20 seconds, under Railway's
  draining time of 30, at which a stop at a deploy ends the running slice and with which it
  does not wait for its log to be fetched.

**Phase 3 still needs:** a plate heavier than any measured so far, between 2,600 MB and
the hosted ceiling, to confirm the ceiling and the time limit, and the estimates refitted
on the plates measured at Railway and on aarch64 together. Eleven plates were measured in
the slice container at Railway on Sat 2026-12-05, up to 2,562 MB and 29.8 seconds; they
keep the ceiling at 6,000 MB, the time limit at 240 seconds and the places at one running
and four waiting ([Unmeasured](#unmeasured)).

**Errors and long work in Sentry, built Wed 2026-12-16**
([Errors and long work, in Sentry](#errors-and-long-work-in-sentry)): the slice service's own
sending, set up before it reads any other setting so that a refused setting is sent; its
errors and lines; the start, progress and finish lines of each slice job, with each stage's
time and Orca's memory from the watchdog's last reading; its limits and its memory of what it
sent; the report of a restart without a stop; the one-second wait for what is still to be
sent at a stop; and a test command, run in the slice container, that sends one marked error
and one marked line. That test error and line were sent to the real Sentry and read back
on Wed 2026-12-16
([the calibration record](../docs/orchestration/sentry/records/2026-12-16-calibration.md)),
and the same day the work folder was seen to survive the slice service process killed at
Railway, with the report of a restart without a stop sent.

**Stage 1 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
built Thu 2026-12-17 and tested in the fast suite, shipped that day:**

- the profile catalog of every Bambu Lab printer with one nozzle, with its printer types
  and nozzles, catalog filaments, offered list and table of layers, read once at the start
  ([Offer profiles: the profile catalog](#offer-profiles-the-profile-catalog));
- a plate configuration's flow, and the printer type in the sliced file's summary, with the
  summary's needs read from the profiles Orca was given;
- the filament settings, checked like the Orca print settings, and a plate's filament
  changes written into the slice job's own filament profile
  ([Accept settings](#accept-settings));
- the table of settings in its second form, with Orca's defaults and the settings that
  follow the nozzle, and the first form kept for pages of before;
- the catalog's entries for a configuration, the offered catalog filaments, one catalog
  filament's values, and the check of an Onshape group's profiles with two printer limits
  ([Check an Onshape group's profiles](#check-an-onshape-groups-profiles));
- three new failures a user can act on: a filament change not accepted, a catalog filament
  the catalog lacks for a printer, and a change past a printer's limit.

Tried with the real Orca on Thu 2026-12-17: the one-off slice of all 57 printer types and
nozzles; every built-in default profile sliced as before and as converted, with the same
G-code but for the lines that name the profiles (G-Flex PETG's summary now names "Generic
PETG"); filament changes reaching the G-code; the two printer limits; and every built-in
default profile refused on the H2S's 0.8 mm nozzle
([Check an Onshape group's profiles](#check-an-onshape-groups-profiles)). The start with the
whole catalog was measured on an aarch64 Linux machine only. Believed: that the prints are
good on every printer type and nozzle, since the one-off slice shows only that Orca accepts
each, and what Orca does past a printer's limits on every printer type but the H2S. No print
has been made from a plate sliced for a printer type other than the H2S.

**Phases 4 and 5 add nothing here.** Parts from Onshape arrive as any part does, and
printing does not pass through the slice service.

## What is undecided or unmeasured

Everything below is still open. Each item says what is to be learned or decided, why it
matters and what depends on it. How each measurement is made is in
[README-details.md](README-details.md).

### Unmeasured

These are things only the hosted machines, or the service in use, can show.

**Orca on the hosted machines, up to the hosted ceiling.** *To be learned:* the memory
and the time Orca takes on the slice container for plates between about 2,600 MB and the
starting ceiling of 6,000 MB. *What is known:* on Sat 2026-12-05 eleven plates of rising
weight were sliced in the slice container on Railway, an x86_64 machine on which the
container sees 8 processors and up to 8 GB of memory. Every one finished. The plates
measured before on aarch64 took the same memory there, within 7 percent, and 1.2 to 1.8
times as long; Orca kept about 2.4 to 3.7 processors busy. The heaviest plate, the largest
single body the plate takes with supports, peaked at 2,562 MB and took 30 seconds, so no
plate near the ceiling has been measured anywhere. *Why it matters:* the time limit is
240 seconds, eight times the slowest plate measured on the host, and a plate near the
ceiling has not been seen to finish in it.
*What depends on it:* the hosted memory ceiling, which starts at 6,000 MB and is
confirmed or changed by these measurements; the time limit (a few times the slowest
plate that finishes); the two estimates; and, with the next item and the log in use,
whether one Orca at 6,000 MB or two at about 3,000 MB each serves users better. By a
calculation, not a measurement, two would take 2 × 3,000 MB, plus 2 × 502 MB for the rise
of each between two readings, plus 400 MB for the slice service, which is 7,404 MB, against 6,902 MB for one at
6,000 MB. *How it is measured:* one command run inside the slice container slices plates
of rising weight and prints for each Orca's peak memory, its elapsed time and its
processor time; its plates were meant to pass the starting ceiling but reach about
2,600 MB on the host, so heavier plates must be added to it.

**What the slice service needs beside Orca.** *To be learned:* the slice service's own
memory with the part store and the checks of parts on arrival, both of which phase 2
adds; the 400 MB a host is sized for was measured without them. The log's line once a
minute now records it in use. *Why it matters:* the slice container's memory limit in
Railway has to cover it above the ceiling, together with the 502 MB Orca can rise between
two readings and the operating system. *What depends on it:* the hosted memory ceiling, or
the container's limit, if the true figure is much larger.

**The start and the memory at Railway with the whole profile catalog.** *To be learned:*
how long the slice service takes at Railway, from its start until it answers the health
check, now that it reads the whole profile catalog and works out its answers at the start,
and how much memory it then holds. *What is known:* on an aarch64 Linux machine on Thu
2026-12-17, about 0.3 seconds and about 79 MB, against a requirement of 150 seconds and
3,000 MB. *Why it matters:* a start longer than Railway's health check waits (300 seconds)
never takes over from the running release, and the memory is held beside Orca's under the
container's limit. *How it is learned:* the deploy check's health step and the slice
service's line at start and once a minute after the first deploy of stage 1.

**Disk.** *To be learned:* what the part store takes on the slice container's disk, and
what finished slice jobs hold. The known figures are 187.5 MB of parts for one full
plate, and 269 to 448 MB for one slice job's folder on the largest plate. *Why it
matters:* a full disk fails every slice, and the overall limit is the only bound on the
number of parts the part store holds. *What depends on it:* the part store's overall
limit. On one machine in phase 2 the starting figure is 1,024 MB, about five full plates
of the largest parts; the figure for the slice container is set from this measurement
before phase 3.

**A stop at Railway during a slice.** *To be learned:* that a deploy during a slice goes as
[What a user sees while the slice service stops](#what-a-user-sees-while-the-slice-service-stops)
says: the old slice service ends the running slice at its 20-second bound, says so in
Railway's log view and exits before the draining time of 30 seconds, and the page's slice
runs again in the new one. *What is known:* Railway's order at a deploy was seen in ten
deploys (the new container first, the name moved when it answers its health check, the old
one told to stop within three seconds after); at one deploy of the idle slice container on
Sat 2026-12-05 the old one stopped at once, having nothing to finish. A stop during a slice
has not been seen on Railway, and the stop's bound is built and tested on one machine only.
*Why it matters:* a stop that outlasts the draining time is killed by Railway without
saying what it lost.

**How long a new slice service takes to start.** *To be learned:* the time from a deploy's
start to the new slice service accepting a plate. *Why it matters:* on one machine a user
who submits during a stop waits for the running slice to end and then for this, and the
page submits again by itself for 300 seconds only. At Railway the new one starts before the
old one stops, so a deploy makes no user wait for it; a restart after a crash does. *What
depends on it:* how high the time limit may be set on one machine. *What is known:* on
Railway on Sat 2026-12-05 a deployed slice service started 6 seconds after its image was
ready, and 14 seconds when the new container started while the old one still ran. That was
before stage 1, whose start reads the whole profile catalog
([The start and the memory at Railway with the whole profile catalog](#unmeasured)).

**Railway's limit on the body of a request.** *To be learned:* whether a part of 7.5 MB
passes it. *What depends on it:* the limit on one part. The item is the front server's,
since the upload arrives there
([Railway's limit on one request](../front/README.md#railways-limit-on-one-request)).

**How often two users slice at once.** *To be learned:* from the log in use, how often a
slice job waits, for how long, and how often one is told the slicer is busy. The
once-a-minute log line and the wait recorded on each slice job's last line are there to
answer it. *Why it matters:* everyone shares five places, and one user may hold them
all. *What depends on it:* the two counts, one running and four waiting, and the choice
between one Orca and two
([Run one slice at a time, and let a few wait](#run-one-slice-at-a-time-and-let-a-few-wait)).

**Orca's processor time,** as distinct from elapsed time. *Why it matters:* only if a
second Orca at once is considered, since two would share the processors. *How it is
measured:* the line that ends each slice job records it, and so does the measuring command
above; on the lightest reference plate, on an aarch64 machine, Orca used 11.9 seconds of
processor time in 3.1 seconds, and in the slice container at Railway on Sat 2026-12-05 Orca
kept 2.4 to 3.7 of its 8 processors busy over the eleven plates (the heaviest, 81.5 seconds
of processor time in 29.8). What is not yet known is how it behaves in use, with plates
users send. *What depends on it:* the same choice between one Orca and two.

### Undecided

Nothing of the slice service's is undecided. Who notices a configuration that names a
profile the catalog has lost is settled by the wider profile catalog's design
([Who notices a configuration that names a profile the catalog has lost](#who-notices-a-configuration-that-names-a-profile-the-catalog-has-lost)).

### Open findings

**Every built-in default profile is refused on the H2S's 0.8 mm nozzle.** Seen with the
real Orca on Thu 2026-12-17; no user meets it before a nozzle can be chosen in stage 2
([Check an Onshape group's profiles](#check-an-onshape-groups-profiles); the plan's
[Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work), "Profiles
for the real printer").

### Known future work

**Taking Orca 2.5.x.** It needs the catalog's generator to read the new packed profile
file, or Orca's own export of it. The size of that work is unknown until the format is
examined. Until then the slice service stays on 2.4.2 and takes no fixes from newer
versions.

**More than one slice container.** The design has one, and one slice service process in
it. Because slice jobs live in that process's memory, growing beyond one is new design,
not a setting.
