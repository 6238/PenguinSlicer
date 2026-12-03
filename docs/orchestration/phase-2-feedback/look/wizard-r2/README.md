# The final review, round 2: the wizard's changed screens

Made by `make -C wizard look-wizard-r2` on Thu 2026-12-03 01:00 PT, the built page served by the
fake front server, at panel widths 320 and 680 px. [index.html](index.html) shows each pair side
by side.

- `320-waiting-restarting.png`, `680-waiting-restarting.png`: a plate still waiting behind
  another slice when the slice service was asked to stop. The page submits it again while the
  slice service stops: the card says "The slicer is restarting; your plate will start when it
  is back." with the time waited, and nothing under the stages but the usual line. The plate
  had never begun, so the line "This slice began again from the start." is not there.
- `320-began-restarted.png`, `680-began-restarted.png`: a slice that had begun (a running
  report at 42%), ended the same way and submitted again. Its card has the line "This slice
  began again from the start.", as before this round.
- `320-layout-after-remove.png`, `680-layout-after-remove.png`: the Layout step after the
  user dragged the bracket onto the spacer (both red, Next held), went back to the Parts step
  and removed the bracket. The spacer is drawn alone, the status line is green ("✓ Spacer #1
  fits the plate."), the selection line says "1 instance on the plate." and Next is free.

The 8 px the panel lost under a held drag at 680 px is not a picture: nothing on the screen
looks different, the view only stays where it was.
