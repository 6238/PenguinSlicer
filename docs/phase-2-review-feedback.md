# Phase 2: the owner's review feedback

The owner's feedback on [the guide for the owner's review](phase-2-review-guide.md) and on
the workflows it describes, appended in the order given and in the owner's words. Nothing
here is built until the owner says the feedback is complete; then every item is built in a
single build.

## Feedback items

### 1. The New plate button and its confirmation: say "remove all parts", not "plate"

**Refers to:** the Parts step's New plate button and the confirmation it opens, as pictured
in [look/wizard-2/](orchestration/phase-2/look/wizard-2/index.html) under "A confirmation
(designed in the guide; the mockup has none)". As built, the button reads "New plate", the
confirmation reads "Start a new plate? The parts on this plate are dropped.", and its two
buttons read "Keep this plate" and "New plate". In the guide:
[the wizard's behaviour table, first row](phase-2-review-guide.md#behaviour) and
[the departures from the mockup, Confirmation and Parts step](phase-2-review-guide.md#the-wizard-departures-from-the-mockup).

**The owner's words (Wed 2026-12-02):**

> The new UI for the new plate button ("Keep this plate") and the confirmation dialog box
> introduce some terminology of a plate, which I don't think is really used broadly in the
> tool. I think it's easier just to explain that this button is going to remove all parts
> and then have the dialog in that language of confirming to remove all parts or canceling.

**What is asked:** the button says that it removes all parts; the confirmation asks, in the
same words, whether to remove all parts, with one button that confirms removing all parts
and one that cancels. No "plate" in the button or the confirmation.

### 2. Messages that stop the user from moving on: one style, at the top of the step

**Refers to:** the Parts step's two messages about limits, which are styled differently and
sit in different places as built (pictures in
[look/wizard-4/](orchestration/phase-2/look/wizard-4/index.html)):

- The notification for too many different parts, at the top of the step above the "Parts"
  heading: a white card with a red left edge, bold black first line, a close button.
  "A plate takes up to 25 different parts, so Part 21 was not added." / "Remove a part, or
  print it on a new plate."
- The message for too many instances, lower in the step: a card with a red left edge and a
  pale red outline, bold red first line, no close button. "This plate would hold 153
  instances." / "Up to 150 instances per plate; print the rest on a new plate."

**The owner's words (Wed 2026-12-02):**

> Warnings for having too many parts, part instances, or Other errors that prevent the user
> from moving to the next step should be styled the same way. Since they are global they
> should be at the top.

**What is asked:** every message about too many parts, too many instances, or any other
error that prevents the user from moving to the next step has the same style, and sits at
the top.

**Which style:** asked which of the two pictured styles to keep, the owner answered
(Wed 2026-12-02):

> I'm indifferent. I just want to make sure that they're both either at the top or the
> bottom and I prefer the top.

So the style is the builder's to choose, as long as it is one style; the place is the top.
Claude's note: both sentences use "plate" and "new plate", the wording item 1 removes from
the button.

### 3. The Parts step's list of parts: one column at every width

**Refers to:** the Parts step's rows of parts, which as built sit in two columns when the
panel is wide (pictured with Outer Clamp and Elevator Block Carriage in the left column,
Elevator Block Top and Elevator Block Bottom Inner in the right).

**The owner's words (Wed 2026-12-02):**

> I don't actually like having two columns on the parts panel. Let's just have a single
> column no matter the width.

**What is asked:** the parts are listed in a single column at every panel width.

Claude's note: the wizard's guide orders the two columns from 680 px
([The three widths](../wizard/README.md#the-three-widths)), so the guide's table changes
with the code.

### 4. The Settings step: one column, and a greatest width for its menus and for advanced mode

**Refers to:** the Settings step, whose Filament and Profile menus sit side by side and
whose quick changes (Infill, Walls, Supports, Brim) sit two to a row from 480 px, each menu
stretching to half the panel however wide the panel is; and advanced mode, pictured from
the mockup, where a setting's value sits at the right end of its row, far from its name.

**The owner's words (Wed 2026-12-02):**

> Similarly Only a single column instead. We probably want to limit the maximum width on
> these dropdowns to be a certain number of pixels. Is there a default max width that would
> make sense for our UI design, given the overall set of screens that we have? There's
> another screen in Advanced Settings which also should have a max width. We really don't
> want to have the edit fields getting too far from the labels on the Advanced Mode. What
> are your thoughts on the max width?

**What is asked:** the Settings step's menus are in a single column at every panel width;
the menus have a greatest width; advanced mode's rows have a greatest width, so a value
stays near its name.

**What the code does today:** advanced mode's setting groups are already one column of at
most 480 px (the wizard's guide, "The setting groups are always one column, at most 480 px
wide, so a value stays near its name"; `.adv-col` in the style sheet). The Settings step's
menus and the Parts step's rows have no greatest width.

**The figure is decided: 480 px.** The owner, Wed 2026-12-02: "Sounds good. Use 480px."

**Claude's answer on the figure, which the owner accepted:** 480 px for all three: the
Parts step's rows (item 3), the Settings step's menus, and advanced mode's setting groups,
each column held at the left. 480 px is already advanced mode's figure and the first width
at which the layout changes, so below it nothing changes and above it the column stops
growing; one figure serves every column of rows and fields. The 3D views and the cards
that hold them keep the panel's full width. If 480 px still leaves a value too far from
its name in advanced mode, the next figure down that fits the design is 400 px; at the
narrowest panel a row is about 290 px.

### 5. The menus' chevron: a little more space before the right edge

**Refers to:** the menus of the Settings step (Filament, Profile, Infill, Walls, Supports,
Brim, as pictured), whose chevron sits close to the right edge of the menu's rounded
rectangle.

**The owner's words (Wed 2026-12-02):**

> The down-arrow dropdown on the boxes: the chevron is too close to the border of the round
> rec. Should be just a little bit more white space there.

**What is asked:** a little more white space between a menu's chevron and the right edge of
its rounded rectangle.

Claude's note: the same menus appear on other steps and in advanced mode; Claude reads the
request as covering every menu of the wizard, which is a reading, not the owner's words.

### 6. The values the Infill and Walls menus offer

**Refers to:** the Settings step's quick changes Infill (15, 25, 40, 60, 100 percent) and
Walls (2, 3, 4, 6).

**The owner's words (Wed 2026-12-02):**

> How did we select the options for infill and walls for the settings? Should there be more
> options for infill and walls? What does Orca Slicer use?

**What Claude found:**

- The values are the mockup's. The wizard's guide says "Each offers the mockup's values",
  and the code takes them from the mockup's script. Neither the mockup's decisions nor the
  guide gives a reason for these particular values; they were chosen when the mockup was
  drawn and never revisited.
- Orca offers no list for either. In the table of settings taken from the pinned Orca's
  source, sparse infill density is a number from 0 to 100 percent and wall loops is a whole
  number from 0 to 1,000; a user types any value.
- Orca's own profiles for the H2S: all 16 process profiles have 15 percent infill; 13 have
  2 walls and 3 have 4 walls.
- Any value is already reachable in advanced mode, and then shows as one more entry at the
  top of its menu.

**Claude's suggestion:** Infill 10, 15, 20, 30, 40, 50 and 100 percent; Walls 2, 3, 4, 5
and 6. The present Infill list jumps from 15 to 25 and has no 20 or 50, which are common
choices; the Walls list skips 5 for no stated reason.

**The owner's answer (Wed 2026-12-02):**

> I like your options for infill but also add 90%.

**What is asked:** the Infill menu offers 10, 15, 20, 30, 40, 50, 90 and 100 percent.

**Not yet said by the owner:** whether the Walls menu changes to 2, 3, 4, 5 and 6 or stays
2, 3, 4 and 6. Until the owner says, Walls stays as built.

### 7. Advanced mode: the controls line up at the right, whatever the unit's label

**Refers to:** advanced mode's rows, where the unit after a value has a different width from
row to row, so the value boxes do not line up. As pictured: the boxes of "Conditional
overhang threshold" (%), "Scarf length" (mm), "Scarf steps" and "Scarf joint flow ratio" (no
unit) share a right edge; the box of "Scarf joint speed" (mm/s or %) and of "Scarf start
height" (mm or %) are each pushed further left by their longer label; the Off/On menu of
"Scarf around entire wall" lines up with the boxes' right edge. The guide lists this as a
kept departure from the mockup: "a setting in 'mm or %' sits further left than its
neighbours" ([the wizard's departures from the mockup, Settings step](phase-2-review-guide.md#the-wizard-departures-from-the-mockup)).

**The owner's words (Wed 2026-12-02):**

> The advanced settings should have consistent right margin for controls, the mm or % lable
> messed up

**What is asked:** every control in advanced mode's rows keeps the same right margin, so the
value boxes and menus line up in one column whatever the unit's label is, "mm or %" and
"mm/s or %" included.

### 8. Advanced mode: the three levels do not read as three levels

**Refers to:** advanced mode as pictured below 480 px: the section's heading ("Strength ·
1 changed"), the setting groups' headings ("Walls", "Top/bottom shells") and the settings'
rows ("Wall loops").

**The owner's words (Wed 2026-12-02):**

> The visual hierarchy for the advanced mode dialog still does not read very well. Do you
> have any ideas for how we can make this be more distinct?

**What is asked:** the section, the setting group and the setting are told apart at a
glance. The owner asked for ideas; which of them to build is not yet decided.

**What makes them alike today (Claude's reading of the picture):** the section's heading
and a setting group's heading are both bold black text of nearly one size, each with the
same chevron at the same left position; a setting group's heading has a rule under it of
the same weight as the rules between rows; a row's name starts almost under the heading's
text, so nothing shows that the rows belong to the heading above.

**Claude's ideas, in the order Claude would apply them:**

1. *Make the section's heading a band.* Give it a tinted background across the card's full
   width, so it reads as the card's title bar and not as one more line of the list.
2. *Make a setting group's heading a different kind of text from the section's,* not a
   smaller copy: small capitals in the muted grey, semi-bold, with its "· 1 changed" beside
   it. Size alone does not separate two bold black headings; kind does.
3. *Make the group's chevron smaller and lighter than the section's,* or move it to the
   right end of the heading, so the two chevrons stop reading as one column of equals.
4. *Drop the rule under a setting group's heading* and put more space above the heading
   than below it, so the heading attaches to its rows and the gap separates the groups.
5. *Indent the rows under their group's heading* by one clear step, the same step the
   group's heading is indented under the section's.
6. *Keep the section's heading in sight while its rows scroll,* so a user deep in a long
   section still sees which section it is.

Ideas 1, 2 and 4 together are the smallest change that Claude expects to settle it; 3, 5
and 6 add to them. From 480 px the sections are a rail at the left, so ideas 1 and 6 apply
below 480 px only, and 2 to 5 at every width.

**The owner's decision (Wed 2026-12-02):**

> Let's go with 1, 2, and 4 as you suggest. I don't like lightning chevron. I think it makes
> it a little bit harder to read. I don't like indenting the rows since we are constrained
> for horizontal space, especially at narrower renderings such as 320 pixels. I think we
> should do 6 as well. It's important to have a pinned header of a section.

**To build:** ideas 1, 2, 4 and 6. The section's heading is a tinted band; a setting group's
heading is a different kind of text from the section's; the rule under a setting group's
heading goes and space separates the groups; the section's heading stays pinned in sight
while its rows scroll.

**Not to build:** idea 3 (the group's chevron stays as it is; a lighter one is harder to
read) and idea 5 (the rows are not indented; horizontal space is short, above all at
320 px).

### 9. "Advanced mode" is renamed

**Refers to:** the name "Advanced mode": the button on the Settings step, the view it opens,
and every sentence that names it (for instance a quick change's tooltip, "Sparse infill
density in advanced mode").

**The owner's words (Wed 2026-12-02):**

> Let's change "Advanced mode" to "Advance settings"

**What is asked:** the name a user reads changes from "Advanced mode" to the new name,
everywhere it appears.

**To confirm with the owner:** the exact spelling. The message says "Advance settings";
Claude reads it as "Advanced settings", which is a reading, not the owner's words.

Claude's note: "advanced mode" is also the term in the plan, the guides, the details files
and the contracts. By the rule of one name per thing, the term changes there too, unless
the owner wants the new name on the screen only.

### 10. The Layout step performs very well on the owner's MacBook Air (an observation; nothing to build)

**Refers to:** the Layout step's 3D view in Chrome on the owner's Mac, which the guide lists
as not measured: "30 frames a second with a graphics card, in both 3D views" in
[What falls short of a target, the wizard](phase-2-review-guide.md#the-wizard), and the
owner's part of the first trial in
[1.4](phase-2-review-guide.md#14-the-owners-part-of-each-of-the-two-trials).

**The owner's words (Wed 2026-12-02):**

> My initial testing on the layout panel is that performance is very good on my Macintosh
> Air.

**What it records:** the owner's first impression of the Layout step on a MacBook Air is
that it performs very well. It is an impression from initial testing: no frame rate was
given, nor how many instances were on the plate, so the guide's 30 frames a second at 150
instances stays unmeasured, and the layer preview on the Mac is not covered by it.

### 11. The Layout step's rotation handle does not feel right

**Refers to:** the rotation handle on the Layout step, the round handle beside the selection
that turns it
([the wizard's guide, Moving, turning and looking](../wizard/README.md#moving-turning-and-looking)).

**The owner's words (Wed 2026-12-02; the message ends mid-sentence):**

> The rotation drag handle on the layout panel is still behaving kind of weird. It appears
> to be connected to the bounding box although its distance from the center of the part is
> constant. The actual way it's run appears relative to the bounding box. I'm not quite sure
> what the algorithm is here but it just doesn't feel

**The owner's words, completing it (Wed 2026-12-02):**

> It doesn't feel right. It really feels like the drag operation should be on the part not
> on the bounding box.

**What is asked:** the rotation handle and the turn belong to the part, not to the bounding
box: a turn feels like turning the part itself. How to achieve that is the builder's to
work out; the owner named the outcome, not a technique. Checked by the owner turning real
parts on the Layout step, several turns in a row, and finding that it feels right.

**The feel, in the owner's words (Wed 2026-12-02):**

> I'm trying to get a feel that you're manipulating the object, not manipulating the
> bounding rect.

**Claude's statement of that feel, given to the owner in chat and awaiting any correction:**

- The handle is attached to the part: it sits at a spot fixed relative to the part and turns
  with it, so after a turn it is where the pointer left it, with no jump.
- The part turns about a steady point of its own, which does not move between turns, so
  several small turns end the same as one large turn.
- The pointer and the part stay locked: the part turns through the angle the pointer sweeps
  round that point.
- The selection's outline follows the part and never reshapes itself at release.
- Nothing moves by itself: the handle does not hop to another side while the user is working
  with it.
- With several instances selected, the handle grips the group and turns it about the group's
  steady centre in the same way.

**The owner confirmed the statement and the last point (Wed 2026-12-02):**

> Yes for several parts, there should be some physicality to it where you have a center of
> the group of parts and then you're rotating the parts around that center.

So with several instances selected, the group has a centre and the instances turn round that
centre, with the same physical feel as one part.

**What the code does today (Claude's reading of the Layout view's code):**

- *At rest,* the handle is tied to the selection's box, the dashed rectangle drawn round the
  selection, whose sides are always parallel to the plate's edges whatever the instance's
  angle. The handle sits on a line from the box's centre at a remembered angle, 28 px
  outside the box in that direction, joined to the box by a stem.
- *The pivot is the centre of that box,* not a point of the part.
- *During a drag,* the box is hidden and the handle rides a circle round the pivot, at the
  radius it had at the press, turning through the same angle as the instance. This is the
  constant distance the owner saw.
- *At release,* the box is worked out again for the turned instance. A turned instance's
  box has another width and height, and for a part that is not symmetric another centre, so
  the handle jumps to a new distance, the dashed rectangle reappears with a new shape, and
  the next turn pivots about a slightly different point.
- *Outside a drag,* the handle also hops by 45° steps round the box when it would cover one
  of the blue face patches.

**Claude's reading of why it feels wrong (not the owner's words):** the handle belongs to a
rectangle that changes with every turn and not to the part, so its distance and its pivot
change between turns though they are steady within one.

### 12. Orientations seemed to survive New plate

**Refers to:** New plate on the Parts step, then adding again parts that had been on the
plate before, then the Layout step.

**The owner's words (Wed 2026-12-02):**

> It was a strange thing. When I hit New Plate I reimported some parts that matched parts
> that were previously on the plate. It feels like the orientation was maintained on the
> layout. I said it feels like if I go back to change the parts then I should lose
> orientations. Certainly if I do a new plate, I should lose orientation on the layout.

**What is asked:** after New plate, nothing of the earlier layout's orientations remains: a
part added again is laid as a part never seen before. The owner also feels that going back
to change the parts should lose the orientations; what "change the parts" covers (removing a
part, adding one, changing a quantity) is not yet said.

**What the code does today (Claude's reading, not yet reproduced):** New plate drops the
stored parts, the layout and the slice and begins a plate with a new identity. An arriving
instance is laid by auto-orient, which gives the same answer for the same part every time.
So two explanations fit what the owner saw, and the builder must find which is true before
changing anything:

- The orientations seen after New plate were auto-orient's, the same as before because the
  owner had not changed them by hand. Then nothing was kept, and it only looked kept.
- An orientation the owner had set by hand (a turn with the rotation handle, or a face
  chosen by its patch) came back after New plate. Then something is kept that should not be,
  which is a fault.

**The owner settled which (Wed 2026-12-02):**

> Actually specifically, I was rotation that was maintained.

So it is the second: a rotation the owner had made came back after New plate, on a part
added again. That is a fault. New plate is written to drop the stored layout, so the
rotation is kept somewhere New plate does not clear; where, Claude has not found. The
builder reproduces it first (turn an instance, New plate, add the same file, open the Layout
step), finds the cause, and fixes it with a test that fails before the fix.

**What "change the parts" covers, in the owner's words (Wed 2026-12-02):**

> Basically if I go to the Parts tab and remove a part, I should remove all memory of its
> rotation orientation of that part. Yes if I remove a part and add it again, it should be
> fresh. Now if I just change the quantity, it should keep the orientation and the existing
> instances should keep the place.

**The rule, then:**

- Removing a part on the Parts step removes every memory of its instances' rotation and
  orientation. The same part added again arrives fresh, as a part never seen before.
- New plate does the same for every part.
- Changing a quantity keeps the existing instances' orientation and place.

- Adding a different part keeps the existing instances' orientation and place. The owner,
  Wed 2026-12-02: "Yeah adding a different part: existing instances keep their orientation
  in place."

### 13. The Layout step's warnings: red while dragging

**Refers to:** the Layout step while an instance is dragged into a place that breaks a rule
(too close to another instance, off the plate).

**The owner's words (Wed 2026-12-02):**

> Few things about the warnings when doing layout: 1. The warning that goes at the top of
> the screen appears immediately as you're doing a drag during the drag operation but the
> parts don't change color to be red until you drop. The parts should change color
> immediately so you get that live feedback as you're dragging.

**What is asked:** the instances turn red during the drag, at the moment the message at the
top appears, not at the drop. The colour and the message always agree.

Claude's note: the hold at the start of a drag and the frame rate on a full plate are close
to their targets ([the guide, Part 2](phase-2-review-guide.md#the-wizard)), so the builder
measures both again after this change.

### 14. The spacing rule should follow the printed shape, so that L-shaped parts nest

**Refers to:** the placement check's rule that two instances keep apart (5 mm with supports
off, 12 mm with supports on), on the Layout step and in the slice service.

**The owner's words (Wed 2026-12-02):**

> Second thing: it appears that the warnings are based on the bounding box of the parts and
> not based on the actual printed size. What I'm seeing here is that, for example, if you
> have a part that's L-shaped, you can't nest a series of L's where the actual printed part
> is more than 5 mm away but the bounding boxes are overlapping.

**What is asked:** two instances are too close only when what is actually printed of them is
closer than the spacing. A row of L-shaped parts nested into one another, each more than
5 mm from the next, passes.

**What the code does today:** the rule measures each instance's footprint, and a footprint
is the part's convex hull seen from above: the shape a rubber band stretched round the part
would take, not its bounding box, though for an L the result is the same, since the band
covers the L's hollow corner. This is by design and is written in both guides:
[the slice service's](../slice/README.md#check-a-plate-before-it-is-sliced) ("A footprint is
the outline of the turned part seen from above (its convex hull)") and
[the wizard's](../wizard/README.md), which says of Arrange "two curved ribs cannot nest one
inside the other. Packing true outlines would fix that and is a much larger piece of work;
it is not planned."

**What the change touches (Claude's reading; this is the largest item so far):**

- The slice service's check of a plate before it is sliced, which refuses a plate whose
  convex footprints are closer than the spacing, whatever the wizard shows. Changing the
  wizard alone would let the user nest the parts and then have the plate refused.
- The wizard's placement check, which must agree exactly with the slice service's and runs
  on every movement of a drag with up to 150 instances.
- The shared set of plates that holds the two checks in agreement.
- Arrange, which packs convex outlines. If the check allows nesting and Arrange does not
  nest, a user can nest by hand what Arrange never will. The owner decided this, below.
- What is measured. The printed shape differs by height: two parts can clear at the plate
  and overlap higher up. The measure would be the part's true outline seen from above (its
  shadow on the plate), not its first layer.

**Not known:** whether the pinned Orca slices nested L-shaped parts 5 mm apart without its
refusal of "instances whose paths meet"; the 5 mm and 12 mm figures were measured on eight
real parts placed side by side, none nested. With supports on, tree supports may grow into
the hollow of a neighbour. Both are to be measured with the real Orca before the rule
changes.

**The owner's decision on Arrange (Wed 2026-12-02):**

> I think for now let's just do nesting by hand. We'll probably want to do a range packing
> of true outlines in the future.

**To build:** the placement check, in the wizard and in the slice service, follows the
printed shape, so parts nested by hand pass. Arrange keeps packing convex outlines and is
not changed in this build. Arrange packing true outlines is future work, to be entered in
the plan as such and not built now.

### 15. The slicing card's "taking longer than the expected 0:07"

**Refers to:** the line under the slicing card's stage, as pictured: "97% Writing the sliced
file", "0:18 elapsed · taking longer than the expected 0:07".

**The owner's words (Wed 2026-12-02):**

> Where does the expectation for time go? You mentioned this message. Do we really need to
> tell people this or is it just not actually a good basis of this and we should just remove
> the message?

**Where the expected time comes from:** the slice service puts "seconds expected" in every
progress report, from a rough formula fitted to a handful of measured plates. The slice
service's guide says of it: "right only to within about a factor of two", it "over-estimates
the 100 spacers five times (36 seconds for 7)", and "the estimates decide nothing"; it is to
be fitted again on the hosted machine in phase 3
([The estimates of memory and time](../slice/README.md#the-estimates-of-memory-and-time)).
The wizard shows "about 0:05 left" while the slice is inside the expected time, "finishing"
near its end, and "taking longer than the expected 0:07" once the slice has run 1.3 times
the expected time, a factor taken from the mockup. In the picture the slice ran 0:18 against
an expected 0:07, which is 2.6 times: inside the estimate's known error.

**The owner's decision (Wed 2026-12-02):**

> Yeah remove the "taking long" and "expected". Let's remove the countdown. Keep logging it.
> We'll see if we can fit a better approximation in the future.

**To build:** the slicing card shows no "taking longer than the expected" and no countdown
of time left; the elapsed time, the percentage and the stage stay. The seconds expected are
still logged. A better estimate is future work.

**Claude's answer, which the owner accepted:** it is not a good enough basis, and the
message should go. An estimate that is wrong by two to five times makes "taking longer than
expected" appear on slices that are running normally; it tells the user something is wrong
when nothing is, and there is nothing the user could do about it anyway. For the same
reason "about 0:05 left" is not to be trusted either. Claude's recommendation: the line
shows the elapsed time only, with the percentage and stage above it as now; the slice
service keeps sending the seconds expected and writing them to the log, so the estimate can
be fitted again in phase 3, and a time left can come back if it then proves accurate.

### 16. The warnings that begin "It seems object" (a question; nothing to build)

**Refers to:** the warnings listed with the result on the Preview step, as pictured: "It
seems object Elevator_Block_Carriage #1 has floating cantilever…".

**The owner's words (Wed 2026-12-02):**

> Where does the words "It seems object" come from? Wording-wise that's not particularly
> good for an error message. It probably should just say the elevator block carriage number
> 1 but if this comes from Orca Slicer we don't need to fix it.

**Claude's answer:** the sentence is Orca's own, shown unchanged. Orca writes "It seems
object X has floating cantilever." and "It seems object X has floating regions. Please
re-orient the object or enable support generation." as it slices; the slice service reads
them from Orca's report and its debug log and passes them on as Orca's warnings, and the
wizard lists them as they come. The only part that is PenguinSlicer's is the name inside
the sentence, "Elevator_Block_Carriage #1", which is the name the slice service gives the
instance when it hands the plate to Orca.

**Outcome:** by the owner's own condition ("if this comes from Orca Slicer we don't need to
fix it"), nothing is built.


### 17. The Send step's message when no printer is paired: shorter

**Refers to:** the message on the Send step when no printer is paired, as pictured. Heading:
"No printer is paired with PenguinSlicer, so nothing can be sent." Body: "Anyone in
Development Group can pair one: start the PenguinSlicer program on the computer beside the
printer and type the code it shows. Pair a printer. Meanwhile, download the file and print
it from Orca Slicer or Bambu Studio." This message is part of the printer work, built after
phase 2 ([the printer work's guide](printer-review-guide.md)).

**The owner's words (Wed 2026-12-02):**

> This message is too verbose. The top-level heading should just be "Sliced file cannot be
> sent directly to printer." The body text should just read: "Follow these instructions to
> pair a printer with Penguin Slicer" and then have that link to a web page with
> instructions. The final link is probably going to wait until we have a full website but in
> the interim it can link directly to GitHub.

**What is asked:**

- The heading reads "Sliced file cannot be sent directly to printer."
- The body reads "Follow these instructions to pair a printer with Penguin Slicer", linked
  to a web page of instructions for pairing a printer.
- Until there is a full website, the link goes to the instructions on GitHub.

**Claude's notes, for the build:**

- The product's name is written "PenguinSlicer" everywhere else a user reads it; Claude
  takes the body's "Penguin Slicer" as that name and would write it "PenguinSlicer". To
  confirm with the owner.
- Today's "Pair a printer" link opens pairing inside the wizard, where the user types the
  code. With the link going to instructions instead, pairing itself must still be reachable
  in the wizard; where from (the printer-status icon's details, for one) is for the builder
  to state, and the instructions must say where.
- The page of instructions on GitHub must exist and be written for a user: whether one
  exists already is to be checked at the build, and written if not.
- The sentence about downloading the file and printing it from Orca Slicer or Bambu Studio
  goes; the Download button beside the message still offers the file.

### 18. The slice service lets four slice jobs wait, not two

**Refers to:** the slice service's limit on waiting slice jobs. The slice service's guide,
in its table of limits: "Slice jobs waiting | 2 | Places behind the running slice, shared by
all users with no limit for one user; one more slice job is told 'busy'. A starting figure,
to be changed from what is seen in use" ([How well it must do it](../slice/README.md#how-well-it-must-do-it)).

**The owner's words (Wed 2026-12-02):**

> I think the queue in the slicer is only 2 deep. Let's actually make it 4 deep. I'm just
> concerned that We won't serve users that we could otherwise serve.

**What is asked:** four slice jobs may wait behind the running one; the fifth to arrive is
told "busy". The reason: with two, users are turned away who could have been served.

**Claude's notes, for the build:** the owner is right that the figure is 2 today. One slice
runs at a time, so the last of four waiting slice jobs waits for up to four slices before
its own starts; the slowest measured plate took 34.3 s, so that wait can pass two minutes,
during which the slicing card says how many are ahead. The builder checks that nothing else
is sized for two waiting slice jobs: the tests that fill the queue, the figure wherever the
guides, the details files and the contracts state it, and any time limit of the wizard or
the front server that a longer wait could meet.

### 19. The slice service's lines at a deploy (a question; the choice is still open)

**Refers to:** the row "A deploy of the slice container | loses up to 60 s of the slice
service's lines from the log bucket | lines lost only at a crash" in
[What falls short of a target, the slice service](phase-2-review-guide.md#the-slice-service),
and the choice in [Part 4](phase-2-review-guide.md#the-slice-services-lines-at-a-deploy).

**The owner's words (Wed 2026-12-02):**

> I want to make sure I understand this correctly. At a crash of the container we might lose
> up to 60 seconds but if the Orca process crashes but the container continues to live,
> we'll still get the log file messages. During a normal redeploy, in a clean restart of the
> container, we would still get all the log messages. Is that correct?

**Claude's answer:** two of the three are right, and the third is the shortfall the row
reports.

- A crash of the container loses up to 60 s of lines. Right.
- A crash of Orca with the container alive loses nothing. Right: the slice service is a
  separate process that goes on running, writes the failure, and its lines are gathered at
  the front server's next asking.
- A normal deploy of the slice container keeps every line. Not as built: it loses up to
  60 s of the slice service's lines from the log bucket. The front server gathers the lines
  every 60 s, and a slice service asked to stop exits as soon as its sliced files are
  collected, without waiting to be gathered. Those lines stay in Railway's log view for
  seven days, not the log bucket's ninety. The target was the owner's understanding, lines
  lost only at a crash; the code does not meet it. A deploy of the front server loses no
  line.

**The choice that makes the owner's understanding true** is in
[the architecture](architecture.md#the-slice-services-lines-at-a-deploy): the slice service
waits at a stop until its lines are gathered (every line kept at a deploy), or the front
server gathers every 5 s (at most 5 s lost at a deploy and at a crash), or both. The owner
has not chosen yet.

**The owner's decision on item 19 (Wed 2026-12-02):**

> I think we should do both. Also when we go ahead in the phase where we deploy this at
> Railway, we should make sure we add some tests: during a deploy, where we are updating
> both the front server and the slice service, we don't actually lose log lines in practice.

**To build now:** both. The slice service waits at a stop until its lines are gathered, and
the front server gathers every 5 s. The outcome: a deploy of the slice container loses no
line of the slice service from the log bucket, and a crash of it loses at most 5 s. The
architecture's section, which holds this as an open choice, is rewritten to state it as
decided.

**To enter in the plan for phase 3, the phase that deploys on Railway, and not built now:**
tests on the hosted service which show that a deploy that updates both the front server and
the slice service loses no log line in practice.

Claude's note: the architecture says the time Railway allows a stopping container "is not
yet known"; the wait at a stop must fit inside it, which phase 3 measures.

### 20. A megabyte is 1,024 × 1,024 bytes, and the screen says "7.5 MB" and "50 MB"

**Refers to:** the decision
[A megabyte is a million bytes](phase-2-review-guide.md#a-megabyte-is-a-million-bytes) in
Part 3 of the guide.

**The owner's words (Wed 2026-12-02):**

> Change this "Every file size a user reads counts a megabyte as 1,000,000 bytes and a
> kilobyte as 1,000. The limit on a sliced file stays 52,428,800 bytes, the contracts'
> "50 MB", and the two sentences a user can read about it now say "52.4 MB"." I think the
> most expedient thing is to have a megabyte be a real megabyte = 1024*1024 And then
> interpret 7.5 as 7.5 × 1024 × 1024. and similarly a slice file being 50 MB And then the UI
> should just say 7.5 MB and 50 MB. Does that make sense?

**What is asked:** the builders' decision is overruled. Every file size a user reads counts
a megabyte as 1,048,576 bytes and a kilobyte as 1,024, written "MB" and "kB" as now. The
limit on a part is 7.5 × 1,024 × 1,024 = 7,864,320 bytes and reads "7.5 MB"; the limit on a
sliced file stays 52,428,800 bytes, which is exactly 50 × 1,024 × 1,024, and reads "50 MB".

**Claude's answer:** it makes sense, and it leaves one megabyte on the screen, in memory
figures and in the limits alike. Three things follow, for the build:

- *The part's limit in bytes is tied to the limit in triangles.* Today it is 7,500,084
  bytes, chosen as the size of a binary STL of exactly 150,000 triangles, the other limit
  on a part ([the part set](../contracts/part-set.md)). At 7,864,320 bytes the two limits
  part: a binary STL meets the 150,000 triangles first, at a size that will read "7.2 MB",
  and only a text STL can reach 7.5 MB. Nothing breaks; the two limits simply no longer
  coincide, and the contract's sentence that ties them is rewritten. Claude takes it that
  150,000 triangles stays.
- *Every figure derived from 7,500,084 changes with it:* the front server's refusal of a
  body before it is read (7,500,085 bytes today), the contracts' and guides' statements of
  the limit, the tests at the limit, and the sizes shown on a part's row and in Download's
  notification, each about 4.6 percent smaller than now for the same file.
- *A Mac's Finder counts a megabyte as 1,000,000 bytes,* so a file the Finder calls 7.8 MB
  is accepted and shown as 7.4 MB. Windows counts as the wizard will.

**The owner's decision on the triangle limit (item 20, Wed 2026-12-02):**

> Raise the triangle limit to keep together

**To build:** the limit on a part's triangles rises from 150,000 to 157,284, the most a
binary STL can hold inside 7.5 × 1,024 × 1,024 bytes (84 bytes of header and 50 bytes a
triangle: 84 + 50 × 157,284 = 7,864,284 bytes, 36 bytes under the 7,864,320). The two limits
meet again: a binary STL of exactly 157,284 triangles is the largest part accepted and reads
"7.5 MB".

Claude's note: the 150,000 was the bound on the time the slice service spends reading and
checking one part, and on what the wizard's worker and 3D views were measured with. The
rise is 4.9 percent. The builder runs again the measurements made at the limit (a part of
the most triangles: the slice service's checks, auto-orient and the faces to lay on, the
Layout view) and reports any target that no longer holds.

**The owner overruled the note above (Wed 2026-12-02):**

> Don't rerun the measurement, this is small enough a change it isn't material

So the measurements made at 150,000 triangles are not run again for the new limit. The
figures in the guides stay as measured, each still naming the 150,000 it was measured at.

### 21. The slice service's failure sentences: nothing about the inside of the service

**Refers to:** the decision
[The slice service's failure sentences reworded](phase-2-review-guide.md#the-slice-services-failure-sentences-reworded)
in Part 3 of the guide, and its table of old and new sentences.

**The owner's words (Wed 2026-12-02):**

> For "The slice service's failure sentences reworded" The sentences are giving too much
> information about the server to the user. This is a hosted service and the user isn't
> going to care about whether there is free disk space, or whether they can write files, or
> whether the service needs to be fixed, or the fact that something crashed. These should
> really be worded more in the manner of The host service where you're going to contact the
> Penguin Slicer team to fix something, but it shouldn't refer to internal implementation
> details. For example the 2,000 MB of memory is an internal implementation detail. Disk
> space running out is an internal implementation detail. Working files are internal
> implementation details. Those should go in logs because those are read by the person
> running Penguin Slicer but the end user does not know or should not see those messages.

**What is asked:** the sentences a user reads are those of a hosted service. They say
nothing of how the service works inside: no free disk space, no working files or folders,
no memory figure, no "the server needs fixing", no account of what crashed. Where the fault
is the service's, the user is told so in the manner of a hosted service and pointed to the
PenguinSlicer team. The inside details go to the log, for whoever runs PenguinSlicer.

**Claude's reading of what follows, for the build (not the owner's words):**

- The failures fall into two kinds. In one the user can do something about the plate (a
  plate too large to slice, settings Orca refuses together, a part resting on an edge, a
  printer not in the list): the sentence says what to change, without the inside figure, so
  "This plate is too large to slice" stays and "the 2,000 MB of memory it may use" goes. In
  the other the fault is the service's (working files, the sliced file that cannot be
  saved, profiles that cannot be read, the slicer missing or not starting, stopped or
  crashed, a request not offered): these can share one plain sentence and one remedy, since
  the user's part is the same in all of them.
- Each failure keeps its own code and its full detail in the log, so support can still tell
  them apart from the log alone.
- The rule covers every sentence a user reads, not only those in the guide's table: the
  front server's and the wizard's own sentences are held to it as well.
- The error report's contract and the examples that quote these sentences change with them.

**To ask the owner:** how a user contacts the PenguinSlicer team. No document gives a
means (an address, a page, a link), and the remedy needs one to point to.

**The owner's answer on contacting the team (item 21, Wed 2026-12-02):**

> Let's not worry about contacting the Penguin Slicer team in the future. I think it'll be
> pretty clear from context. It'll be just using our main website (most likely) but we don't
> need to spell that out. The human can figure that out.

So the sentences give no means of contact: no address, page or link. A sentence may name the
PenguinSlicer team and leaves it to the user to find them.

### 22. No change to the inputs may leave an old sliced file on offer: a review of every case

**Refers to:** the row of the wizard's behaviour table in Part 3 of the guide, "A quantity
changed after slicing makes the plate 'changed': the Send step is held until the plate is
sliced again, and the Preview step places the new instances itself, from whatever step the
user came", whose reason reads "The final review found the old sliced file offered for
download" ([Behaviour](phase-2-review-guide.md#behaviour)).

**The owner's words (Wed 2026-12-02):**

> This is a serious bug that was caught late in the reviews "A quantity changed after
> slicing makes the plate "changed": the Send step is held until the plate is sliced again,
> and the Preview step places the new instances itself, from whatever step the user came"
> Perhaps there should be another review to make sure that any change on the parts panel, or
> on the settings panel, or on the layout panel invalidates the slice files (so we don't end
> up with the user getting out-of-date information). I may be misinterpreting what's going
> on here but we really need to make sure that there's no way we're serving up an old slice
> file after the user's made changes to the inputs

**Claude's answer on the reading:** the owner reads it rightly. Before the fix, a user who
sliced a plate and then changed a quantity could still download the sliced file of the plate
as it was before the change. The final review caught it and it is fixed for a quantity. That
it was caught late, and for one input, is the reason to check every other input.

**What is asked:** there is no way for the wizard to offer, preview, download or send a
sliced file made from inputs other than the ones the user now has. Any change on the Parts
step, the Settings step or the Layout step makes the sliced file out of date, and it is
neither shown as current nor served until the plate is sliced again. This is established by
a review whose whole subject is this rule, not by trusting the one fix.

**The review, as Claude would set it (the scope is Claude's, for the owner to cut or add
to):** a reviewer who did not write the code lists every input a slice depends on and every
way each can change, and for each one shows by a test what happens to a sliced file already
made. The list at least:

- Parts step: a part added, removed, removed and added again, a quantity raised or lowered,
  the units changed, New plate.
- Settings step: the filament, the profile, each quick change, any setting in advanced
  mode, Reset all, and a filament or profile dropped because the configuration changed.
- Layout step: an instance moved, turned, laid on another face, auto-orient, Arrange, Turn
  it to fit.
- A change made while the slice is still running, and one made after it has finished.
- The ways round the steps: the step tabs, Back, a reload, the page coming back to a stored
  plate, a second tab on the same plate, a sign-in trip in the middle.
- Every place a sliced file is used: the layer preview, the figures of the result,
  Download, and Send to a printer.
- The front server: that it never answers a request for a plate's sliced file with one made
  from an earlier plate configuration.

The review reports each case as held or broken, and every broken case is fixed with a test
that fails before the fix. Whether the rule can be made true by construction, so that a
sliced file is only ever shown beside the plate configuration it was made from, is for the
builder to judge.

**The owner accepted the review's scope (item 22, Wed 2026-12-02):** "Sounds good. I think
you've got this under control."

### 23. The five proposals of the slice service's guide: all fine as built

**Refers to:** [The five proposals of the slice service's guide](phase-2-review-guide.md#the-five-proposals-of-the-slice-services-guide)
in Part 4: (1) a part is checked on arrival against the largest printer of the profile
catalog; (2) a part that arrives without a units label is refused; (3) no warning that every
side is under 5 mm for a part labelled in inches; (4) a plate configuration without its
files is at most 1 MB; (5) the memory ceiling on the hosted slice service starts at
6,000 MB.

**The owner's words (Wed 2026-12-02):**

> Regarding " The five proposals of the slice service's guide" -- These all look fine.

**What it settles:** the owner rules on the proposals as built. No code changes. In the
slice service's guide, proposals 1 to 4 stop being proposals and are stated as decided, and
its section "Proposals nobody has ruled on" loses them.

**Claude's reading of the fifth:** the guide recommended leaving the fifth open until
phase 3 measures the slice container. Claude takes "all look fine" as: 6,000 MB is accepted
as the figure to start from, and phase 3's measurement may still change it. That is a
reading, not the owner's words.

### 24. A user in very many groups: cut the list short, by the least work

**Refers to:** [A user in sixty groups whose cookie passes 4 KB](phase-2-review-guide.md#a-user-in-sixty-groups-whose-cookie-passes-4-kb)
in Part 4.

**The owner's words (Wed 2026-12-02):**

> Regarding "A user in sixty groups whose cookie passes 4 KB" We don't care about users' 60
> groups. Real users don't have more than 2 or 3 groups in my experience. It would be fine
> if we just had a hard cap of 50 groups and if the user has more than that, we just
> truncate the list to 50 or do some other fix That requires the least amount of work.

**What is asked:** no work for users in very many groups. A hard cap on the list of groups,
the rest dropped, or whatever other fix takes the least work. None of the guide's larger
options (ids only in the cookie, several cookies, the list kept on the server) is wanted.

**Claude's answer, for the owner to confirm:** a cap of 50 groups would not make the cookie
fit. By the guide's own figures, under a browser's 4,096 bytes fit at most 22 groups with
80-character names, 32 with 40-character names, or 42 with 20-character names, and fewer if
Onshape's tokens are long. So a user in 50 groups would still fail to sign in. The fix of
the least work that does what the owner wants is to cap by size instead of by count: the
front server keeps the groups in the order Onshape gives them for as long as the cookie
stays under its line of 3,800 bytes, drops the rest, and writes a log line when it drops
any. A user in 2 or 3 groups is never touched. A user in more groups than fit signs in and
finds only the first groups in the list.

**Not known, as in the guide:** how long Onshape's tokens are, which phase 3 learns with a
real account. Tokens of 1,000 characters would take about 2,700 bytes and leave room for
few groups; the guide's option of taking the tokens out of the cookie until phase 4 needs
them would then be the next step.

**The owner's decision (item 24, Wed 2026-12-02):** "Yes just cap by size."

**To build:** the front server keeps a user's groups, in the order Onshape gives them, for
as long as the cookie stays under 3,800 bytes, drops the rest, and writes a log line when it
drops any.

**The owner's question on item 24 (Wed 2026-12-02):**

> Although what happens if a user has more than that many groups? Can the user still use
> Penguin Slicer and they just cannot be associated with the additional groups?

**Claude's answer:** yes. The user signs in and uses PenguinSlicer fully with the groups that
fit: each one's configuration and paired printer. A dropped group cannot be chosen, so its
configuration and printer are out of reach; which groups are dropped follows Onshape's
order, not the user's choice; and as recorded only the log says that any were dropped.
Claude offered one line under the list of groups saying that some groups are not shown; the
owner has not asked for it, so it is not in the build.

### 25. The front server's fast suite at 7 to 10 seconds: accepted

**Refers to:** [The front server's fast suite at 7 to 10 seconds](phase-2-review-guide.md#the-front-servers-fast-suite-at-7-to-10-seconds)
in Part 4, and its option "Accept 7 to 10 s as 'seconds'".

**The owner's words (Wed 2026-12-02):**

> For tests "Accept 7 to 10 s as "seconds"." Yeah 7 to 10 seconds is fine and fast enough.

**What it settles:** 7 to 10 seconds meets the target "finishes in seconds". No code
changes. The front server's guide states the target as met, and the item leaves the list of
what falls short.

### 26. The layer preview's memory at the heaviest plate: accepted as built

**Refers to:** [The layer preview's memory at the heaviest plate](phase-2-review-guide.md#the-layer-previews-memory-at-the-heaviest-plate)
in Part 4: 992 to 1,016 MiB over five runs against a target of under 1,024 MiB.

**The owner's words (Wed 2026-12-02):**

> For "The layer preview's memory at the heaviest plate" Let's accept what we have. If we
> have problems end users report, we'll deal with it later

**What it settles:** the layer preview's memory stays as built. No code changes. It is
looked at again only if users report a problem.

### 27. The four text settings: left out of advanced mode

**Refers to:** [The four text settings take one character](phase-2-review-guide.md#the-four-text-settings-take-one-character)
in Part 4: notes, extra solid infill layers, and the two infill rotation templates, each of
which accepts at most one character as built. The guide recommended a fixed limit for text
settings; the owner chose the third option.

**The owner's words (Wed 2026-12-02):**

> Let's "Leave the four out of advanced mode," regarding "The four text settings take one
> character"

**To build:** the four text settings are not offered in advanced mode, marked "not offered"
with the reason, as the settings that advanced mode already leaves out are. The count of
settings advanced mode offers falls from 338 to 334 wherever the documents state it, and the
plan's "keep every slicing setting reachable" is worded to match.

Claude's note: whether the slice service also refuses a plate configuration that sets one of
the four, as it refuses the other settings that are not offered, follows the existing rule
for those and is the builder's to apply the same way.

### 28. The High Flow speeds Orca does not use: to be raised when the real profiles are made

**Refers to:** [The High Flow speeds Orca does not use](phase-2-review-guide.md#the-high-flow-speeds-orca-does-not-use)
in Part 4: five of the sixteen process profiles give some walls and infill a faster speed
for the High Flow nozzle, and the pinned Orca 2.4.2 slices with the standard nozzle's speed
even on the High Flow nozzle (outer wall 120 mm/s, not 500, at 0.30 mm).

**The owner's words (Wed 2026-12-02):**

> Hmmm, "The High Flow speeds Orca does not use" This is interesting since we have high-flow
> nozzles for our bambu printer. Do we have any information on whether 2.5 has support for
> high-flow nozzles? At some point we're going to make the real profiles to use with our
> real printer and we're going to want to make sure this gets addressed. Let's highlight
> this at the point in time we're doing the work to actually replace the temporary profiles
> with the profiles we plan to use with our real printer.

**What is asked:** nothing is built now. The plan's item for replacing the temporary
profiles with the profiles for the real printer names this matter as one it must settle:
the printer has High Flow nozzles, so the profiles must print at the High Flow speeds.

**Claude's answer on Orca 2.5:** the repository holds nothing; the guide lists "Whether a
newer Orca reads the High Flow values" as not known. A web search on Wed 2026-12-02 found
Orca's own release notes for 2.5.0 and 2.5.1 and two articles about them. They say that
Orca 2.5 brings from Bambu Studio a choice of Standard or High Flow for each nozzle, with
speeds and motion limits set separately for each flow type, and that 2.5.1 keeps Standard
and High Flow values apart in the process and printer settings. That reads as the support
the owner asks about. It is not checked: nobody has sliced with Orca 2.5 here, and the
sources do not list which speeds are held for each nozzle. The slice service stays on 2.4.2
until its profile catalog can be made from Orca 2.5's packed profiles, which the plan
already lists as "Taking Orca 2.5.x". So the two pieces of work meet: the High Flow speeds
are checked by slicing when Orca 2.5 is taken, and again when the real profiles are made.

Sources: [Orca's release notes for 2.5.0](https://www.orcaslicer.com/wiki/releases/release_2_5_0.html),
[for 2.5.1](https://www.orcaslicer.com/wiki/releases/release_2_5_1),
[bambuhub on the 2.5 alpha](https://bambuhub.net/articles/orcaslicer-2-5-alpha).

### 29. The Layout step's selection: much too subtle

**Refers to:** the Layout step's 3D view with one or several instances selected, after the
build of items 1 to 28. As built then, a selected instance kept its part's colour with a faint
dark-blue glow and a dashed outline, so several selected among instances of several parts were
hard to tell from the rest.

**The owner's words (Thu 2026-12-03):**

> Found a couple of additional issue:
> - the highlight of the selection on the layout tab is much too subtle, this is especially notable with multi select. The set of colors for different items should be distinctly different when selected vs unselected

**What is asked:** a selected instance is unmistakable at a glance among unselected instances
of any part colour, with one selected and with many, at every panel width, with the coarse
copies the view draws on heavy plates and without a graphics card; its shape still reads. An
instance that breaks a rule while selected shows both facts. No part colour is close to the
selection's colour.

**The owner's answers (four questions asked before the build of items 29 and 30, Thu
2026-12-03):**

1. **Selection look: one selection colour.** Every selected instance turns the same strong
   blue, the accent the rotation handle and the face patches use (or a shade of it that reads
   well as a lit solid); unselected instances keep their own part colours. This is the answer
   that decides item 29.
2. **What carries to all instances of the part: which face is down, only** (item 30).
3. **The control: all by default, a key for one** (item 30): no new switch on screen, so the
   view gains nothing but the colour.
4. **Places: stay put, warn as usual** (item 30): instances a change leaves too close or off the
   plate turn red with the usual message, so the red must stay readable beside the selection's
   blue.

### 30. The same face down for every instance of a part

**Refers to:** laying an instance on a face (a click on a blue patch) and Auto-orient on the
Layout step, which as built then changed only the instances selected.

**The owner's words (Thu 2026-12-03):**

> - there shoud be away when changing orientation of one instance to change orientation of all instances of that part, this might even be the default since typically you'll want all instances printed with same layer lines to keep strength consistent across parts.

**What is asked:** a way to give every instance of a part the orientation given to one, so that
they print with the same layer lines and the same strength, perhaps as what happens by default.

**The owner's answers (asked before the build, Thu 2026-12-03):**

1. **Selection look: one selection colour** (item 29).
2. **What carries to all instances of the part: which face is down, only.** Laying on a face (a
   click on a blue patch) and Auto-orient carry to every instance of the same part. A turn
   about the vertical with the rotation handle stays with the instance or instances turned.
3. **The control: all by default, a key for one.** A lay or an Auto-orient applies to all
   instances of the part or parts concerned; holding Alt (Option on a Mac) while clicking a
   patch, or while pressing Auto-orient, changes only the selected instance or instances. No
   new switch on screen.
4. **Places: stay put, warn as usual.** Each other instance is laid again where it stands,
   about its own centre, keeping its own turn about the vertical, as a lay does for the
   instance clicked. If instances are then too close or off the plate they turn red with the
   usual message and its Arrange button. Nothing moves by itself and nothing is arranged
   automatically.

## The owner's answers to the three points left open (Wed 2026-12-02)

Asked before the build, the owner answered:

- **Item 9:** the new name is "Advanced settings", everywhere: the button, the view, every
  sentence a user reads, and the term in the plan, the guides, the details files and the
  contracts.
- **Item 6:** the Walls menu offers 2, 3, 4, 5 and 6.
- **Item 17:** the product's name in the sentence is written "PenguinSlicer".

## The feedback is complete (Wed 2026-12-02)

The owner said: "I've completed my feedback on the Phase II review. I want you to go ahead
and do a full implementation of this work." No further review of specs was asked for: the
items above are built as written, in one build, with complete pull requests, and the running
copy is restarted on the result. Items 10, 16, 25 and 26 need no code; items 23 and 28 change
documents only.
