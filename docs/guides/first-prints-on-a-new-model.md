# First prints on a new model

PenguinSlicer has printed on one kind of Bambu Lab printer so far, the H2S. It also sends to
other Bambu Lab models, listed on the page
[Getting a Bambu Lab printer ready for PenguinSlicer](https://penguinslicer.popcornpenguins.com/guides/bambu-lab-printer-ready#which-models-penguinslicer-sends-to),
on what is known about them from Bambu Lab's posts, from Orca Slicer's source and from guides
written by others. Until someone prints on such a model, nobody at PenguinSlicer has seen how
it really reports a print.

This page is for you if you added a printer of one of those models. When you added it,
PenguinSlicer said that it has not printed on that model yet, and it says so again on the
printer's own screen in the configuration.

## What may be wrong until then

PenguinSlicer reads what the printer reports about a print: whether it is preparing,
printing, paused or done, how far it has got, and which filament it is printing from. On a
model nobody has printed on yet, that reading is a belief. So during the first prints:

- **Watch the printer's own screen.** It is the one to trust. What PenguinSlicer shows about
  the print may be late, or wrong, and a print that ended may show as still going for a
  while.
- **A print is never started twice.** If PenguinSlicer cannot tell that the printer started
  the print it sent, it says that it could not see the print start, and does not send it
  again. Check the printer's screen to see whether it started.
- **A fault may show only as a code.** PenguinSlicer may show a fault code with no description
  for these models. Search for the code to read what it means.

## What PenguinSlicer developers do with your first prints

Every message the printer sends while it is added to PenguinSlicer is kept, as it is for the
H2S. PenguinSlicer developers read the messages of those first prints and compare them with
what PenguinSlicer believed about the model. Where the two differ, they correct what
PenguinSlicer believes. Once one whole print on that model has been read right, from sending
to the end of the print, PenguinSlicer counts the model as printed on, and stops saying that
it has not printed on it yet. A print on one model never counts for another: a print on a
P1P does not count for a P1S.

You do not need to send anything or tell anyone: the messages are kept by themselves.

## Prints that help the most

If you want to help, these prints tell PenguinSlicer developers the most about a new model.
Each is an ordinary print sent from PenguinSlicer's Send step.

1. **One print to its end.** Send a small print and let it finish on its own.
2. **A stop from PenguinSlicer.** Send another print, and while it is printing, press
   **Stop print** in PenguinSlicer. Check on the printer's screen that it stopped.
3. **A pause and a resume at the printer.** Send another print, and while it prints, pause it
   on the printer's own screen, wait a minute, then resume it there.
4. **For a P1P, P1S, A1 or A1 mini: a send with the card taken out.** Take the microSD card
   out of the printer, then send a print from PenguinSlicer. PenguinSlicer should refuse it
   and say that the printer has no storage card in it. Put the card back afterwards.

When these are done, there is nothing more to do: PenguinSlicer developers read the rest from
the messages.
