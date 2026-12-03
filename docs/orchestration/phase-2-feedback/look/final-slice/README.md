# The final review, round 1: the slice service's words

Pictures of the screens whose words changed when "a new plate" became "print the rest
later" (items 1 and 2 of the owner's phase 2 review), at panel widths 320 and 680 px. The
built page is served by the wizard's fake front server, so the two failures carry the slice
service's sentences written out in the picture script, exactly as the slice service now
says them. Made by `make -C wizard look-final-slice`; [index.html](index.html) shows each
state at both widths. The record is [Round 1, slice](../../records/final-review.md#round-1-slice).

- `320-too-close-supports.png`, `680-too-close-supports.png`: the Preview step after the
  slicer found two instances too close with supports on: "Bracket #1 and Spacer #1 are
  closer than 12 mm, the room supports need between instances." and "Spread the instances
  out (or press Arrange), turn supports off, or remove some and print them later; then slice
  again."
- `320-output-too-large.png`, `680-output-too-large.png`: the Preview step after a sliced
  file over 50 MB: "The sliced file of this plate is larger than the 50 MB a sliced file may
  be." and "Remove some instances, print them later, and slice again."
- `320-layout-beside.png`, `680-layout-beside.png`: the Layout step with an instance laid
  down where no spot is free, waiting beside the plate. Its words did not change ("press
  Arrange to make room"); it is the state before the next picture.
- `320-arrange-partial.png`, `680-arrange-partial.png`: both instances laid flat, then
  Arrange: "Arrange placed 1 of 2 instances; 1 instance does not fit and waits beside the
  plate." and "Lower some quantities and print the rest later, or turn or lay instances
  another way to make room."
- Not pictured: the Layout step's message for an instance that waits beside the plate with
  no move of the user's behind it (a page opened again), "Press Arrange to make room, or
  lower some quantities and print the rest later.", which the fast suite checks word for
  word; and the slice service's two limit sentences, which the wizard's own checks reach
  first on every plate this page makes.
