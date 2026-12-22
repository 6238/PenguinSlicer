# Rulings on the two content reviews

The orchestrator's rulings (Mon 2026-12-21) on
[the cold reader's review](cold-reader-review.md) and
[the voice and audience review](voice-and-audience-review.md), so that every writer fixes
the same thing the same way. A writer applies every blocking, must-fix and should-fix
finding of both reviews that falls in its own pages, and the minor ones where the fix is
plain, under these rulings. Where a ruling and a review disagree, the ruling stands.

## Definitions (the two reviews pull in opposite directions here)

- A PenguinSlicer term counts as explained when its first use on a page is a link to the
  glossary and the glossary entry makes sense alone.
- **No block of definitions at the top of any page.** A reference page opens with what the
  screen or thing is for and goes straight to its facts.
- **How-to pages are read in order,** so the first how-to page that needs a term explains it
  in the flow of the sentence, in a few words, once; later how-to pages link the glossary and
  do not explain again.
- Never explain what the reader already knows: a nozzle, a slicer, slicing, filament, G-code,
  a build plate, Onshape's own things.
- A bracketed definition inside a sentence is rewritten as a plain clause or dropped.

## One name per thing

- **The printer's touchscreen** is the screen on the printer itself. **The printer's screen**
  is never used alone: the place in PenguinSlicer is "the printer's screen in the
  configuration area" at first use in a section and "its screen in PenguinSlicer" after.
  A quoted product message that says "on its screen" stays quoted exactly and is followed by
  a clause saying which is meant.
- **Printer type** has one meaning everywhere, the glossary's. The glossary's entry is made
  right from the code first; every other page conforms to it. The P2S (sliced for, download
  only) is described with that meaning and the how-to page says exactly how its owner adds it.
- Each of these words gets one meaning, and the other thing gets another word: panel, plate,
  card, code, instance, "the line under the tabs". The cold reader's review lists where each
  is double; "plate" is never the user's work (the project's rule), and "code" is always
  qualified (pairing code, access code, error code).
- "Wizard" is not a word a user sees: write "PenguinSlicer", or "the steps" for the five
  steps. Likewise no "trip", "deploy", "token", "tab's memory", "yearly allowance",
  "simulated printer", pixel widths or other words from how the product is built, unless the
  reader must type or recognise them.

## Honest about limits, in plain words

- Keep every caveat; change its wording. Not "believed", "standing", "span", "bound": say
  what was and was not tried ("PenguinSlicer has printed on an H2S. Nobody has yet tried it
  on a P1S, so the first print on one may show a problem this page does not describe.").
- "Loses nothing" always carries its condition: work left unused for 12 hours is dropped,
  and a different person signing in on that browser clears it. Take the exact figures from
  the code.
- The built-in PETG profiles: nothing recorded says they have been test printed since they
  were chosen. Say so once, plainly, where a reader picks a profile for a first print, and
  drop "a good first print" and "in minutes".
- Where two pages give two figures for one thing (the reviews name "within 1 minute" against
  "within 2 minutes", and "300 seconds" against "5 minutes"), read the code and use its
  figure, in the unit a person would say.
- The access code: read the printer connector's code for what `pair` asks and where the
  access code is changed, and make every page say that one true thing.

## Reaching the developers

The product's message says "Tell PenguinSlicer developers what you were doing when it
happened." and gives no way to reach them. The owner has been asked which contact to give.
Until he answers: the how-to page "When something goes wrong" gets one short section,
"Reporting a problem", saying what to send (what you were doing, the time, the exact
message, the printer's name) and to send it to whoever gave you access to PenguinSlicer;
every other page that quotes the message links to that section and says nothing else about
whom to tell. Do not invent an address.

## Voice

- Replace the formula "When it worked" with a natural sentence saying what the reader now
  sees.
- "Stands" for "is", "the card of the last print", "A click on … does" and the like: write
  it as a person would say it.
- Name the actor. Split a sentence with more than one subordinate idea.
- Interface text and section names are marked (bold for a control, a link for a section):
  never "start it as in Start it".
- Where a page says what a choice does without how to choose (Layers above all), add the
  one or two sentences that let the reader choose.
- No "This page…" opener; no closer that says nothing.
- "Classroom": keep only where it is Onshape's own word on the reader's screen.

## Particular pages

- **Built-in profiles.** Remove every robotics word and framing: describe a part by what it
  does (a part that takes load along its layers, a part with a press-fit bore), name test
  parts by their shape, cite no forum as an authority (state the reasoning). Cut the test
  plan, the rejected options and the repeated caveats: about a third shorter. Keep the
  rationale for each setting, the cost table and the flow-limit section.
- **Errors and warnings.** Quote each message exactly as the product writes it (the check
  finds the nearest product sentence for you); a row is found by the first words the user
  sees on screen; no paraphrased row, no empty cell; every message quoted on another page is
  on this page; and the page's claim about its coverage says what is true.
- **Configuration area.** The six navigation rules are told as what the reader experiences,
  not as a design list.
- **Help texts.** The reader, not the screen, is the actor of the opening; list items are
  actions; the P2S and the 0.8 mm nozzle take a clause, not a third of the text.

## What not to change

Each review quotes what works. Keep it: the specific reasons, the plain statements of what
has not been tried, the order of the how-to pages.
