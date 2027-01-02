# The listing in Claude's directory

The texts and answers for listing PenguinSlicer in the directory of connectors for Claude, prepared with
[the design of Claude printing](../specs/2027-01-01-claude-prints-design.md#the-directory-listing). Nothing of
this is published, and it is not to be submitted yet. The listing waits for two things: good testing, and
[use without Onshape](../plans/penguin-slicer-plan.md#use-without-onshape) with everyone let in. The texts below are
written for that day: **every sentence is checked again against the product before it is submitted.**

Submitting needs the owner's Claude account, which then owns the listing and accepts Anthropic's terms for the
directory. What a reviewer needs is in [the notes for a review](review-notes.md).

## The texts

| Field | Text |
|---|---|
| Name | PenguinSlicer |
| Address word, **permanent once published** | `penguinslicer` |
| Short description, at most 200 characters | Print what Claude designs: slice it with Orca Slicer, send it to your Bambu Lab or Prusa printer, and follow the print. |
| Website | `https://penguinslicer.popcornpenguins.com/` |
| Address for Claude | `https://penguinslicer.popcornpenguins.com/mcp` |
| Documentation | `https://penguinslicer.popcornpenguins.com/docs/claude` |
| Privacy | `https://penguinslicer.popcornpenguins.com/docs/privacy` |
| Terms | `https://penguinslicer.popcornpenguins.com/docs/eula` |
| Support, and reports of security problems | `penguinslicer@popcornpenguins.com` |

**Description, at most 2,000 characters:**

> PenguinSlicer takes a part from a design to your 3D printer. Claude sees which printers you have, how large a
> part they take and what filament is loaded, so it can design for them. It then lays the parts out, chooses a
> profile, slices with Orca Slicer, tells you the time and the grams, and starts the print.
>
> While it prints, Claude can tell you how far it is, take a camera picture on printers that allow it, and stop
> the print. If the printer stops with a warning, Claude tells you and asks you to look: only you can choose to go on.
>
> Claude reads your filaments and profiles to choose well, and changes none of them: you set those up, and your
> printers, in PenguinSlicer.
>
> You need to sign in to PenguinSlicer and, for sending prints, a printer that PenguinSlicer supports, with the
> PenguinSlicer printer connector running on a computer on the same network as the printer. You connect Claude once, with a code
> that PenguinSlicer shows you. Without a printer, Claude can slice and give you the file.

**What a person needs first:** to have signed in to PenguinSlicer once. To send a print, a Bambu Lab printer with one nozzle or a
Prusa that [the documentation](../user/pages/printer-models.md) lists, set up in PenguinSlicer. To let Claude send a design
by an upload address, PenguinSlicer's website allowed in Claude's settings.

## Three example requests

Each works for a person with one printer set up and PETG loaded.

1. "Design a hook for a 20 mm pipe that holds 2 kg, and print it in PETG on my printer." Claude looks at the
   printer, designs, slices, says the time and the grams, and starts the print.
2. "How is my print going? Show me a picture from the camera." Claude reads the print's progress and takes one
   picture.
3. "Slice this bracket with my strongest PETG profile and 60% infill, and tell me how long it takes." Claude
   reads the profiles, slices the part with that change and says the time and the grams.

## The icon

The icon is a white letter P on a blue square with round corners, `wizard/src/favicon.svg`. It is
PenguinSlicer's own drawing and holds no mark of Claude, Onshape, Bambu Lab, Prusa or Orca Slicer. The form takes
a picture made from that file, square, on no background of its own.

## Answers to the form

| Question | Answer |
|---|---|
| Company, website | The Popcorn Penguins, FRC Team 6238, `https://www.popcornpenguins.com` |
| Does it read or write? | Both. Each tool is marked as only looking, as changing only the plate Claude works on, or as having a real effect on a printer. None changes a filament, a profile or a printer |
| How does a person sign in? | OAuth 2.0, with a code that PenguinSlicer shows the person, told to Claude in the chat |
| Whose interface is underneath? | PenguinSlicer's own. Claude connects to nothing else. PenguinSlicer itself talks to the person's printer through its own printer connector, and reads a person's name and groups from Onshape when they sign in there |
| What data does it receive? | The design files and the values Claude sends. It asks for nothing else of the chat |
| How long is it kept? | A design file an hour, the parts Claude works on 7 days after their last use, a sliced file 2 hours after its slice or its last print, the record of what happened 90 days. All of it is on the privacy page |
| Health data, payments, sponsored content | None |
| Does it make images, video or audio with an AI model? | No. Its pictures are drawings of the parts and frames of the printer's camera |
| Categories | To be chosen from the form's own list; the nearest to design and making |
