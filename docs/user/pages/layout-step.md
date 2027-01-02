# The Layout step

<!-- covers: screens step:layout -->

The Layout step is where you place every instance on the printer's plate, lying the way it should
print. An [instance](glossary.md#instance) is one copy of a part: a part with quantity 3 on the Parts
step is three instances. PenguinSlicer names each instance by its part and a number, such as
Bracket #2.

The step is a 3D view of the plate that you work in directly. There are no modes and no tools to pick
up: you drag, turn and click. It does not change the list of parts. There is no duplicate, delete,
undo or redo here, and no scale, cut or mirror; the number of each part is set on the Parts step.

Everything on this step happens in your browser, so it works even while PenguinSlicer's server is
slow, and every sentence on it is PenguinSlicer's own. PenguinSlicer checks the layout against the
same placement rules its slicer uses, so a layout the step accepts is one the slicer accepts.

From top to bottom the step has: a toolbar, the status line, the view, the selection line, the
messages and the figures line.

## The view and its controls

![The Layout step after Arrange, with the instances placed in the middle of the plate](picture:layout-step)

The view fills the panel's width: square in a narrow panel, a little wider than tall in a wide one.
The mouse works as it
does in Onshape, not as in Orca, since Onshape is where your hand has just been.

| To do this | Do this |
|---|---|
| Move an instance | Drag it. |
| Turn an instance | Drag its round handle. Hold Shift to turn in 45° steps. |
| Look around | Right-drag, or left-drag on empty plate. |
| Slide the view | Shift-drag, middle-drag, or Ctrl + right-drag. |
| Zoom | Scroll. |
| Select several instances | Shift-click or Ctrl-click each one. Dragging one of them moves them all. |
| Lay an instance on a face | Select it, then click one of the white patches on its faces, or double-click a flat face. |
| Zoom to the instances | Press F, or press **Zoom to instances**. |
| Look from above | Press Ctrl+1, or press **Top**. |
| See the whole plate | Press **Whole plate**. |
| Select every instance | Press Ctrl+A. |
| Clear the selection | Press Escape. |

Looking around turns the view about the point under the pointer when the drag begins, as Onshape
does. That point stays still on the screen through the whole drag.

The three view buttons sit in a corner of the view: **Zoom to instances**, **Whole plate** and
**Top**. Their tooltips are "Zoom to the instances (F)", "Show the whole plate" and "Look straight
down (Ctrl+1)".

At the view's bottom left, the pointer line says what is under the pointer: an instance's name, what
laying it on the face under the pointer would give and how tall it would stand, or "Drag to turn ·
Shift: 45° steps" over the handle.

The keyboard does only four things here, the four keys of the table above: F, Ctrl+1, Ctrl+A and
Escape. To move, turn or lay an instance you need a mouse or a trackpad.

## View tips

The ? button at the right of the toolbar opens the [view tips](glossary.md#view-tips): a small box
that says how to move instances and the view. Its label is "How to move instances and the view". It
says:

- "Drag an instance to move it, its round handle to turn it. Right-drag to look around, Shift-drag to
  slide, scroll to zoom." "Select an instance: its faces show as white patches; click one to lay it
  on that face."
- "Left-drag on empty plate also looks around; middle-drag, Ctrl + right-drag or Shift-drag slides
  the view."
- "Shift- or Ctrl-click adds an instance to the selection; drag one to move them all."
- "Hold Shift while turning to turn in 45° steps."
- "Laying on a face and Auto-orient change every instance of the part. Hold Alt to change only the
  selected ones."
- "Double-click a flat face to lay the instance down on it."
- "F zooms to the instances; Ctrl+1 looks from above; Ctrl+A selects every instance; Escape clears
  the selection."

The view tips are only about moving things. For what the step is for, use the help icon (the
question mark at the top right of the panel) or this page.

## Selection

A selected instance is drawn in one strong blue, whatever its part, with a dashed line along its
outline and the round handle beside it. The other instances keep their parts' own pale colours. An
instance that breaks a placement rule is red; one that breaks a rule while selected is a darker red.
Colour is never the only sign: the dashed outline and the handle also mark the selection.

The handle sits just outside the instance's outline and turns with it. While you drag it, a small
readout beside it shows the instance's turn on the plate, such as ↺ 37°. With several instances
selected, they turn together about their common centre, like one rigid piece.

The selection line, under the view, says what is selected:

- With nothing selected: how many instances are on the plate, and how many wait beside it. An
  instance waits beside the plate when PenguinSlicer found no free spot for it
  ([Placement rules](layout-step.md#placement-rules)).
- With one instance: its name, the size of its outline on the plate and its height, in its part's
  units.
- With several: how many move and turn together.

Beside it, one link at most:

- **Lay it the best way**, when the selection does not lie the way PenguinSlicer judges best;
- **Put back as modelled**, when it lies differently from how it was modelled.

## Lay on a face and Auto-orient

### Laying an instance on a face

Select one instance and translucent white patches appear on the faces it could lie on. Click a patch
to lay the instance down on that face. A double-click on a flat face does the same. With two or more
instances selected, no patches show.

Two kinds of patch are offered. Most lie on the flat faces of the part's outer shell, the shape a
rubber skin stretched over the part would take, since those are the only faces a rigid part can rest
on. Faces on which the part would touch the plate only along an edge are left out, because the part
could not get a first layer there. Other patches lie on the sides of the box around the part where no
flat face points that way. That is what lets you stand a pulley on its rim. Orca has no such patches.

Clicking a patch lays every instance of that part on that face, not only the one you clicked. Copies
of a part usually print with the same layer lines, so each is as strong as the others. Hold Alt
(Option on a Mac keyboard) while clicking to lay only the instance you clicked. Alt counts if it is
still down when you let go of the mouse button. Over a patch of a part with several instances, the
pointer line says so too. The selection line's links follow the same rule; when the part has
instances outside the selection, their tooltip says "Every instance of this part. Alt-click: only the
selected ones."

Each other instance of the part is laid down where it stands, keeping its own turn. Nothing else
moves. If one of them then breaks a placement rule, it turns red with the usual message.

Laying an instance down never moves another instance. If the instance no longer fits where it stood,
it moves to the nearest free spot, turned if need be, and a green message says, for example, "Bracket
#1 no longer fitted where it stood, so it was moved to the nearest free spot." If no spot is free, it
waits beside the plate, and an amber message says, for example, "Bracket #1 no longer fits on the
plate and waits beside it." with "No spot on the plate is free for it lying this way. The other
instances stay where you put them; press Arrange to make room."

New instances of a part, added by raising its quantity, arrive with the same face down as the part's
other instances, when those all lie the same way.

### Parts arrive lying their best way

A new part's instances are laid down automatically the way PenguinSlicer judges best for printing,
and nothing is said about it. Most parts are modelled the way they sit in the finished assembly,
which is rarely the way they print best, so keeping them as modelled would make you lay nearly every
part down by hand.

### Auto-orient

**Auto-orient**, in the toolbar, lays instances their best way on request. Its tooltip says "Lay every
instance of the selected parts, or every instance when none is selected, the best way. Alt-click: only
the selected ones."

- With nothing selected, it lays every instance its best way, and arranges the plate again if that
  breaks a rule. It then says "Arranged the plate again to make room."
- With a selection, it lays the selected instances and every other instance of their parts, and moves
  nothing. Any instance that then breaks a rule turns red with its message.
- With Alt held, it lays only the selected instances, and arranges the plate again if needed.

## Arrange

**Arrange**, in the toolbar, places every instance on the plate in a compact pile around the plate's
middle, at the spacing the settings ask for. Its tooltip says "Place every instance on the plate
automatically". It reports how many instances it placed.

Arrange never turns an instance, unlike Orca's arranging. Each keeps the way it lies and its turn. If
you turned an instance to 37° on purpose, it is still at 37° after Arrange.

When Arrange cannot fit everything, it says how many it placed, for example "Arrange placed 12 of 16
instances; 4 instances do not fit and wait beside the plate." What it says next depends on whether
laying instances their best way would help:

- If it would, it says "Arrange keeps how each instance lies. With 5 instances laid the best way,
  everything would fit. Or lower some quantities and print the rest later." with a button that lays
  them the best way and says how many more would fit.
- If not, "Lower some quantities and print the rest later, or turn or lay instances another way to
  make room."

PenguinSlicer turns an instance by itself only when it has just laid it down itself and the instance
is then too long for the plate. It turns it a quarter, an eighth or three eighths of a turn, the
first that fits. A 353 mm part on a 340 × 320 mm plate fits only on the diagonal, and you should not
have to find that out yourself.

## The figures line and the status line

### The status line

The status line sits under the toolbar, above the view.

- Green when everything fits, for example "✓ All 16 instances fit the plate."
- "No instances yet: add parts on the Parts step." when there are none.
- Red while anything holds Next: it names the first problem, with a count of the others and an arrow,
  and a click on it brings the messages under the view into sight. In a narrow panel the sentence is
  cut short with an ellipsis; the whole sentence is its tooltip and the red message under the view.
- Grey "Checking the layout…" after the page reopens (a refresh, a sign-in or PenguinSlicer's own
  reload). Until the check answers, there is no count and no message, and Next and the later tabs are
  held. The check usually takes well under a second. A layout that broke a rule
  before the refresh breaks it after, so a refresh can never take a bad layout to the Preview step.

### The figures line

Under the messages, one line gives the plate's figures: its size, how tall a part may stand, and how
far apart instances must be, for example "340 × 320 mm, up to 340 mm tall, 12 mm apart". The size and
height are those of the [printer type](glossary.md#printer-type) and nozzle chosen on the Settings step, as PenguinSlicer's
[catalog](glossary.md#catalog) gives them, the same the slicer uses. With a
[raft](settings-step.md#bed-adhesion) the height is less by what the raft lifts a part. The line names no printer; the
third line of the [summary](glossary.md#summary) under the header names it.

### Lines under the view

- If another user removed the printer your parts were laid out for, a blue message names who and what
  the parts are now laid out for, for example "Alex Chen removed Shop H2S. The parts are now laid out
  for Lab P1S." When the plate size changes, every instance moves by the difference between the two
  plates' centres, so the layout keeps its place around the centre.
- After you choose another printer on the Send step and press its Lay out for button (Lay out for
  Lab P1S, say), a line says, for example, "Laid out for Lab P1S, chosen on the Send step.", with a
  button to go back to the printer before. It stays until the parts
  are sliced ([The printer choice](send-step.md#the-printer-choice)).

## Placement rules

![Two instances too close together: the red status line at the top and the red message under the view](picture:layout-problem)

Every instance must:

- sit at least 3 mm inside the plate's edge;
- on a Bambu Lab P1P, P1S, X1, X1 Carbon or X1E, stay at least 3 mm away from the plate's front left
  corner, an area 18 mm wide and 28 mm deep that these printers keep empty;
- stand no taller than the printer prints, counting the raft when there is one;
- keep its distance from every other instance: 12 mm with supports on, 5 mm with supports off, or
  8 mm with supports off and a raft.

Every built-in profile has supports on, so the 12 mm applies until you turn supports off on the
Settings step. Next is off while any rule is
broken.

The distance is measured between the instances' real outlines seen from above, holes and hollows
included. So you can nest parts by hand: a row of L-shaped brackets each tucked into the hollow of the
last, or a small part standing in the hole of a ring, passes as long as each stays the spacing from
the others. An overhang counts as far as it reaches, because supports stand under it.

The rules are checked live, while you drag or turn. The instances a problem names turn red at the same
moment the status line turns red and the message appears, and go back to their colour as soon as the
rule holds again.

Under the view, after "Fix this before Next:" (or "Fix these 2 before Next:" for several), each
problem has one red message with the button that fixes it. A click on a message selects the instances
it names. The messages about distance name what asks for it: supports, or a raft.

| Problem | The message | Its button |
|---|---|---|
| Two instances too close | "Bracket #1 and Pulley #2 are 6 mm apart; instances need 12 mm between them with supports on." then "Drag one away, or press Arrange." | **Arrange** |
| Many instances too close | One message for all: "23 instances are closer than 12 mm with supports on." then "Press Arrange, or drag them apart." Each stays marked in the view. | **Arrange** |
| An instance across the plate's edge | "Bracket #3 is not fully on the plate: it crosses the left and front edges." (it names each edge crossed) then "Drag it inward, or press Arrange." | **Arrange** |
| An instance longer or wider than the plate takes, as it is turned | "Pulley #1 is 352.7 mm (13.885 in) from left to right as it is turned; the plate takes 334 mm." then "Press Turn it to fit to turn it and arrange the plate again." When it still stands on the plate, the message starts by saying that it is not fully on the plate. | **Turn it to fit**, which turns it as a new part is turned and arranges again. Arrange never turns, so it cannot help. |
| An instance too close to the corner the printer keeps empty | "Bracket #1 is too close to the plate's front left corner, which must stay empty on this printer." then "Drag it away, or press Arrange." | **Arrange** |
| An instance so large that, as it is turned, it reaches that corner wherever it lies | "Bracket #1 does not fit as it is turned: the plate's front left corner must stay empty on this printer." then "Press Turn it to fit to turn it and arrange the plate again." | **Turn it to fit** |
| A part that fits the plate at no turn | The same first sentence, then "Lay it down another way." | None |
| An instance too tall | "Pulley #1 stands 352 mm tall; the printer prints up to 340 mm." then "Lay it down another way, or press Auto-orient." | **Auto-orient** |
| An instance waiting beside the plate that no other message counts | "Pulley #3 waits beside the plate: no spot on the plate is free for it." then "Press Arrange to make room, or lower some quantities and print the rest later." | **Arrange** |
| Instances beside the plate after a lay-down | "1 instance does not fit on the plate." A click selects them. | None |

Printer and plate figures are always in millimetres, as the printer's maker gives them. When a part
is in inches, a comparison gives its inches in brackets, as in the table.

A message about a move PenguinSlicer made, and Arrange's own report, go at your next move or turn of
an instance, or when you leave the step. A problem stays until it is fixed.

- An instance that Arrange left beside the plate has no message of its own: Arrange's message already
  counts it.
- An instance you drag off the plate is across the plate's edge, even if it ends up wholly beside the
  plate.
- A page opened again cannot tell who put an instance beside the plate. Every instance found wholly
  to the right of the plate is taken to be waiting beside it, and gets the waiting message until you
  move it.
- Turning supports or a raft on after arranging moves nothing. Instances that were 5 mm apart are then too
  close, and the usual message stays until you press Arrange or drag them. PenguinSlicer never
  rearranges the plate behind your back.

## Print the rest later

The limits on what can be printed together, 150 instances and 25 different parts, and the size of
the printer's plate, mean that sometimes not everything fits at once. PenguinSlicer's messages then
say to print the rest later: lower some quantities on the Parts step, print what fits, and add the
rest to a later print. Nothing is queued or kept for you: you add the remaining parts again
afterwards.

When the parts reach the Preview step and the layout no longer passes, the Preview step does not
slice. It comes back here with "Not sliced: the layout needs a change first." When the Preview step's
**Turn on Supports and slice again** finds instances closer than supports need, it comes back here
with "Not sliced: with Supports on, instances need 12 mm between them." In both cases the usual
messages say what to fix.

[Errors and warnings](errors.md#the-layout-step) lists the messages of this step.
