# Claude prints with PenguinSlicer: design

Written Sat 2027-01-02. What only a builder needs (exact inputs, records, messages, limits and
file lists) is in [the details](2027-01-01-claude-prints-design-details.md).
**Read after:** [the architecture](../architecture.md), whose terms this document uses.

## In short

A person connects their Claude account to PenguinSlicer once, with a code the wizard shows. From
then on they can say to Claude "print this", and Claude takes a design from Claude's **3D Builds**
(its tool for designing physical parts) to a finished part: it sends the design, lays it out, chooses
printer, filament and profile, slices, prints, follows the print and looks at the result through
the printer's camera.

- **Claude can do what the person can do in the wizard,** and is told what the wizard would tell
  them. What is left out, and why, is [listed](#what-is-left-out).
- **Every rule stays in one place.** The server runs the wizard's own code for Claude. No rule of
  the wizard's is written a second time.
- **Claude designs for the printer that is there.** Before it designs, one call tells it the size
  that can be printed, the nozzle fitted, the filaments and what the profiles do.
- **Claude sends the design itself.** It writes the design as a file and sends it to an address
  PenguinSlicer gives it. The person allows PenguinSlicer's address in Claude's settings once.
- **Each part can have settings of its own,** such as more infill for one part than for its
  neighbour. This is Claude's alone; the wizard has one set of settings for everything it slices.
- **PenguinSlicer asks for no second confirmation.** It marks the actions that have real effects,
  and the person's approval setting in Claude decides whether Claude asks first. In Claude's mode
  Auto, a print [can start with no question](#what-claudes-approval-setting-does).
- **One account is let in first,** until one design has gone from Claude to a finished part on a
  real printer. Others who are named follow. It is opened to the public only once PenguinSlicer can
  be used [without Onshape](#how-it-is-released).

## Terms

| Term | Meaning |
|---|---|
| **Claude connection** | One person's link between their Claude account and PenguinSlicer. A person can have several |
| **connection code** | The one-time code the wizard shows, which the person tells Claude to make a Claude connection. The code that pairs a printer connector stays the **pairing code** |
| **tool** | One thing Claude can ask PenguinSlicer to do. A **tool call** is one such request |
| **plate engine** | The program on the server that runs the wizard's own code for Claude, with no browser |
| **Claude plate** | A plate Claude works on: its parts, layout, choices and slice. It is kept on the server, where a wizard's plate is kept in the browser |
| **Claude record** | The server's one record of a person's Claude connections and of the configurations the person could last reach |
| **design file** | The file Claude writes from a design: a 3MF, which holds every part with its name and place, or an STL, which holds one part |
| **part settings** | The settings one part of a Claude plate has of its own. They take the place of the plate's settings for that part |
| **printable size** | The largest part, in width, depth and height, that PenguinSlicer's own check lets onto a printer's build plate |
| **kept-clear corner** | The front left corner of the build plate that some printers cannot print on |
| **upload address** | An address, good for one file and a short time, to which Claude sends a file |
| **upload** | A file that arrived at an upload address, kept for a tool to take |
| **following** | One wait of Claude's for news of a print |
| **directory** | Anthropic's public list of services Claude can connect to |

## What a person sees

### Connecting

The configuration area (the gear) has an item **Claude** at the end of its list, below a thin line.
It is the person's own, whichever configuration the area shows. It is there only for a person who
is let in.

```mermaid
sequenceDiagram
    participant P as Person
    participant W as Wizard
    participant C as Claude
    participant S as PenguinSlicer's server
    P->>C: presses Add to Claude, then Connect
    C->>S: signs in
    S-->>C: tokens, which reach nobody's printers yet
    P->>W: presses Show a connection code
    W-->>P: shows the code
    P->>C: "connect to PenguinSlicer, code K7QM-2XRD"
    C->>S: connect_to_penguinslicer, with the code
    S-->>C: whose account, and its printers
    W-->>P: lists the new Claude connection
```

1. The **Claude** screen has the button **Add to Claude**, PenguinSlicer's address for Claude with a Copy
   button, and the button **Show a connection code**.
2. **Add to Claude** opens Claude's own page with the name and the address filled in. The person presses
   Add, then Connect. Nothing else is asked. The address is for Claude Code, and for adding it by hand.
3. The person presses **Show a connection code**. The code is eight letters and figures, in the
   form of a pairing code, with the time it is good until: 15 minutes. It works once. Asking for
   another ends the one before. Its Copy button takes the whole sentence, "connect to PenguinSlicer,
   code K7QM-2XRD".
4. The person gives Claude that sentence in any chat. Claude says whose account it is connected to and
   which printers it reaches, and the Claude screen lists the connection.

This is done once: a Claude connection holds in every chat of that Claude account, on the phone too, and
Claude Code has one of its own. A person who starts in Claude is told the same: until it is connected, every
tool answers that Claude should ask the person for the code, and where the person finds it.

A wrong code, or one no longer good, is answered with what to ask the person. A code of the person who is
connected already changes nothing. A code of anybody else is refused until the person who is connected has
pressed End. The steps are in the user documentation, which the screen links to.

### Seeing and ending Claude connections

The Claude screen lists each Claude connection: who it was made for ("Claude" or "Claude Code"),
when it was made and about when it was last used, with **End**. Ending takes effect at Claude's next
tool call, which answers that it is not connected; a new connection code told to Claude connects it again.
A print that is going goes on. A Claude connection that ended by itself stays on the list for
seven days, with when and why it ended.

Signing out of the wizard ends no Claude connection, and pressing Disconnect in Claude does not
take it off this list: nothing published says that Claude tells the server.

### What others see

A print that Claude started carries the person's name with "with Claude" after it, wherever the
wizard says who sent a print. So do a stop and an answer to a printer's warning.

### An example, from a design to a finished part

The person's words and Claude's are only an example. What PenguinSlicer returns is as designed.

> **Person:** Design me a hook for the workshop wall, to print in PETG on the shop printer.

Claude calls `see_printers` with "Shop printer" before it designs. The printer takes parts up to
334 x 314 x 340 mm, has a 0.6 mm nozzle fitted and holds black PETG in AMS 1 slot 2. The profile
Structural prints PETG with 6 walls. Claude designs the hook for that.

> **Person:** Print it.

Claude calls `make_plate` and `make_upload_address`, writes the design to a 3MF file, sends the file to
the address and calls `add_parts`. PenguinSlicer returns the part "Hook" with its size, where it lies
and a picture, and what the file asks for: 6 walls, 60% infill, supports on. Claude asks for the
part's faces with `see_faces`.

> **Claude:** It is 64 x 30 x 22 mm and stands on its end. I have laid it on its side instead, so that
> the hook does not break between layers.

Claude calls `arrange_plate` with "lay on face 2", looks at the new picture, then calls
`choose_settings` with "Shop printer", "PETG" and "Structural", and "as designed" for the hook, which
takes the file's settings. The result names each value taken. It says that the printer has its
0.6 mm nozzle fitted, as the plate needs, and that the build plate chosen is Textured PEI. Claude
calls `slice_plate`. The first answer comes within 45 seconds, and here
it is the finished slice: 41 minutes, 18 g, no warnings.

Claude calls `see_print_choices`. The printer is free, holds black PETG in AMS 1 slot 2, and the
wizard's line about a clear plate is in the result. Claude calls `take_camera_picture` and sees an empty
build plate.

> **Claude:** It takes 41 minutes and 18 g. The camera shows the build plate empty, though not its
> front edge. Shall I start it?
>
> **Person:** Yes.

Whether Claude asks here is up to the person's settings in Claude, and to 3D Builds, whose own
instructions tell Claude to ask before starting a machine. Claude calls `start_print`, which answers
once PenguinSlicer has taken the print, naming the printer, the filament source and the build plate it
used. Then it calls `see_print`, asking for the next news.

> **Claude:** It is printing, layer 12 of 110, done at about 15:20.

When the print ends, or the printer pauses and needs a person, the call is answered. Where Claude
can follow long work it takes the conversation up by itself. Elsewhere it looks when the person
next writes.

> **Claude:** The printer reports that the print finished at 15:17. In the camera picture the hook
> is whole and lying on the build plate.

"Finished" is the printer's word. Nothing in PenguinSlicer judges a part; the picture is what
Claude has to go by, and the tool says so.

## What Claude can do

There are 23 tools. `connect_to_penguinslicer` takes [the connection code](#connecting). Twenty take a design to a finished part. Two
read more about filaments and configurations. **Claude changes plates and prints, and nothing else:** it reads every filament,
profile, printer and printer connector the person has, and changes none of them. Each matches a piece of work, not a request of the server's. Inputs, results and
marks in full are in [the details](2027-01-01-claude-prints-design-details.md#the-tools). A short
introduction that goes with the list says what PenguinSlicer does and in which order the tools are
used.

**Names and ids.** A printer, filament, profile or configuration can be given by its name or its id.
Where two have the same name, the answer lists both with their ids. The tools that look or change only a
plate also take [a printer's model or a material](#who-matches-the-words). The tools with a real effect
on a printer take its name, so that Claude's question to the person can show it.

**Marks.** *Looks* changes no plate, print or configuration. *Plate* changes only a Claude plate or
an upload. *Real* has an effect outside it: on a printer. Claude's approval settings treat these differently.

### From a design to a finished part

| Tool | What it is for | What it returns | Mark |
|---|---|---|---|
| `see_printers` | What the person can print on: called before a design is made, and whenever a printer matters | Printable size, kept-clear corner, nozzles, filament in each source with its colour, state, current print, last ending, warnings. For one printer also its filaments and [what their profiles do](#before-a-design-is-made) | Looks |
| `see_filaments` | The filaments and profiles of a printer or configuration | Material, what each is for, whether it fits the printer and nozzle, walls, infill, layer height in mm, and a profile's other settings | Looks |
| `search_settings` | Find any of Orca's settings by word or group | Name, explanation, unit, limits, choices, its value on the plate, and whether one part can have its own | Looks |
| `make_plate` | Start a new Claude plate | The plate as the wizard would start it: printer, nozzle, build plate, filament and profile, and the names of the others to choose from | Plate |
| `see_plate` | The plate as it is, or the list of the person's Claude plates | Parts, instances, choices, changed settings, problems, what must be settled before the next step, a picture from a chosen side | Looks |
| `make_upload_address` | Get an address to send a file to | The address, how long it is good, and what to tell the person if Claude may not reach it yet | Plate |
| `add_parts` | Add the parts of a design file to a plate | Each part's name, size and cautions, what the file asks for, what of the file is not taken over, and the plate after it | Plate |
| `change_parts` | Quantity, units, remove parts | The plate | Plate |
| `see_faces` | The flat faces that up to four parts can lie on | For each part a numbered list (area, direction, height, whether stable) and a picture with the same numbers | Looks |
| `arrange_plate` | Move, turn, lay on a face, lay the best way, put back as modelled, turn to fit, arrange everything | The plate, with problems and a picture | Plate |
| `choose_settings` | Printer, nozzle, build plate, filament, profile, infill, walls, supports, bed adhesion, any other setting; the same print settings [for one part](#settings-for-one-part), or as its design file has them; reset | What is now chosen, for the plate and for each part with settings of its own, what was replaced and why, each refused value with the reason, whether the printer can do it | Plate |
| `slice_plate` | Slice | The result when ready within 45 s, else how far it is | Plate |
| `see_slice` | How a slice is going, or its result | Place in the queue, stage, share done; then time, grams, metres, layers, warnings; or why it failed and what fixes it; a picture of one layer; an address to download the sliced file | Looks |
| `see_print_choices` | Everything the Send step says for a printer | Whether it can print now, what refuses it, cautions, the build plate, the filament sources as the Send step shows them and the one preselected, another free printer | Looks |
| `take_camera_picture` | One picture from the printer's camera. The printer's light may be turned on for it | The picture, when it was taken, whether the light was on | Looks |
| `start_print` | Print the sliced plate | The print's id and state, and the printer, filament source and build plate used | Real |
| `see_print` | How a print is going; on request, answer only when there is news | Stage, layer, time left, a printer's warning with its risk, what to do, its answers and the wizard's question before each, how it ended, who stopped it | Looks |
| `answer_printer_warning` | Have the printer check again after a warning it waits on. [Going on in spite of a warning](#a-printers-warning-is-passed-over-only-by-a-person) is a person's to do | What the printer did | Real |
| `stop_print` | Cancel a send, or stop the print once it has started | Stopped, asked, or not stopped | Real |
| `stop_following_print` | Give up a print whose printer has gone silent | That it is no longer followed | Real |

### More to read

| Tool | What it is for | Mark |
|---|---|---|
| `search_filament_catalog` | The filaments PenguinSlicer knows, by text, brand, material or printer, so that Claude can name one for the person to add | Looks |
| `see_configuration_history` | The newest 100 saves: what changed, who, when | Looks |

### How Claude gets the wizard's feedback

Each answer carries **facts** (figures, ids, states) and the **lines** the wizard would show, in the
wizard's own words. Where the wizard offers a button, the line names the tool and the inputs that do
the same. Claude therefore reads "3 instances are closer than 5 mm with supports off." together with
"arrange everything" as the fix.

A refusal is an ordinary answer marked as an error, with what happened and what to do, and it leaves
the plate as it was. A slice that failed is not a refusal: `see_slice` answers with the state
`failed`, the reason and the tool that fixes it.

`choose_settings` takes its values in the order in which they depend on each other: printer, nozzle,
filament, profile, build plate, then single settings, then part settings. A refused value is named with its reason.
What depends on it is not taken either, and what does not depend on it is. So when the printer is
refused, nothing is set on the plate for the printer before.

`start_print` takes only what the person could send in the wizard. A plate changed since it was sliced
is refused, with `slice_plate` as the fix. When no filament source is preselected, because none holds
the plate's material, and Claude named none, it is refused with the list of sources.

Where the wizard's button changes a filament, a profile or a printer, the line says where in the wizard the
person finds it, and names no tool.

### Settings for one part

`choose_settings` can give a part its own infill, walls, supports, bed adhesion or any other print
setting that Orca takes for one object. Everything a part has no value of its own for comes from the
plate. So "60% infill for the gear, the rest as it is" is one call. Every instance of the part gets
the same settings.

- **What can be set for one part.** Of the 334 print settings PenguinSlicer offers, 266. The layer
  height is one of them. The other 68 hold for the whole plate because they are about the plate or the
  printer's movement: the first layer's height and speed, travel speed, the skirt, the order of
  printing and the prime tower among them. `search_settings` says which is which. No filament setting
  can be set for one part, since a plate is printed with one filament.
- **The same checks.** A value for a part is checked as the plate's value is. A setting of the 68
  given for a part is refused with its name, because Orca itself ignores such a value without a word.
- **Supports and rafts count for the part that has them.** Instances with supports keep 12 mm from
  others, with a raft 8 mm, without either 5 mm. Between two instances the larger distance holds. Only a
  part on a raft loses the raft's height from the height it may have. A brim can differ from part to
  part too.
- **The result is the plate's.** Time, grams and metres come from Orca for the whole plate. It gives none
  for a part, and the answer says so. A warning of Orca's names the part. With different layer heights
  on one plate, the picture of a layer can show some parts and not others.
- **When the filament or the profile is changed,** part settings are cleared with the plate's own
  changes, as the wizard clears those, and the answer lists them.

**Where this meets the wizard: nowhere on its screens.** A Claude plate never opens there. The wizard
shows a print from such a plate as any other print of Claude's. A profile saved from a Claude plate
holds the plate's changes and not the part settings, and the answer names those left out.

Orca 2.4.2 was run on this on Sat 2027-01-02: two equal parts side by side, each sliced with its own
infill, walls, layer height, supports, brim and raft. It did as described here. All 266 settings were
accepted for one part at the profile's own values. That each does for one part all that its
description says is believed. Nothing with part settings has been printed.

### A printer's warning is passed over only by a person

A printer that stops on a warning, such as something on the build plate or a print that looks
as if it is failing, waits for an answer. A new warning is news: it answers a waiting `see_print` at once.
The answer tells Claude that the printer waits on a warning, and to tell the person so now, with the
printer's own words and the risk, and to ask them to go and look at the printer. Claude reads the warning, its risk and what to do, can take a
camera picture, can tell the person what it sees, can have the printer check again and can stop the
print. It cannot choose **Ignore and continue**, whatever the person's approval setting in Claude and
whatever it is told in the chat: going on can damage the printer, and a camera picture does not show
all of the build plate. The person chooses it in the wizard or on the printer's screen, and `see_print`
says so. A print that looks as if it is failing offers no check again, so there Claude can stop it or
leave it waiting.

This is the one action on a print that a person has in the wizard and Claude does not. It is held in
code, not in Claude's settings.

### What is left out

| Left out | Why |
|---|---|
| Picking a part in an Onshape document | It is a click in Onshape's page, which Claude does not have open |
| Typing a printer's access code, address or login | The person does this on the wizard's Printers screen. An access code typed in the chat, or shown in a photo of the printer's screen, would stay in the conversation at Anthropic; typed in the wizard it is kept only on the printer connector's computer. |
| Seeing or changing part settings in the wizard | They are Claude's alone for now |
| Adding, changing and removing filaments, profiles, printers and printer connectors; importing from Bambu Studio or Orca Slicer; putting back an entry of the History | The first version is for slicing and printing. Claude reads all of it and says where in the wizard the person changes it. [Known future work](../plans/penguin-slicer-plan.md#claude-changes-configurations) |
| Downloading the History as a file | It carries a configuration by hand between places |
| Signing in and out, help texts, the mark that says an ending was seen | They belong to the page |
| Going on in spite of a printer's warning | [A person decides it](#a-printers-warning-is-passed-over-only-by-a-person) |
| Cancelling a slice | The wizard has no such thing either |

## Before a design is made

By Claude's own account, 3D Builds keeps of a printer only a name and a build volume, and has no
setting for a nozzle. Whatever else is true of the person's printer reaches a design only through what
PenguinSlicer tells Claude. So the description of `see_printers` says to call it before designing
something to print.

### What Claude is told

For each printer, with the units in the names of the fields and the time at which anything that
changes was heard from the printer:

| What | Where PenguinSlicer has it from |
|---|---|
| Name, model, whether it is free | The configuration and the printer's reports |
| Printable size, and the kept-clear corner if there is one | Orca's profile of the printer, less what PenguinSlicer's own check keeps clear |
| The nozzle fitted: size, and standard or High Flow. The other nozzles listed for the printer | The printer's report; the configuration |
| Each filament source: the slot, and the material, colour and name the printer reports | The printer's report |
| The build plates the printer takes | The configuration's printer type. Which one lies on the printer is not reported |
| The configuration's filaments that fit: name and material | The configuration and the catalog |
| For each of their profiles, with the nozzle fitted: layer height, width of a printed line, number of walls, infill, supports, bed adhesion | The profile and Orca's settings behind it |
| One filament a plate, 25 different parts, 150 instances, the largest design file | PenguinSlicer's limits |

With the walls and the width of a line, Claude can work out how thick a wall must be to come out
solid.

**What is not known is there, and empty:** the nozzle's material, how much filament is left on a
spool, the highest temperatures of nozzle, bed and chamber, whether the printer is enclosed, how far
surfaces print oversize and the smallest gap that still slides. PenguinSlicer measures none of these
and reads none from the printer. An empty field tells Claude to ask or to leave room, where a missing
one would invite a guess.

If the person names the printer, or has only one, a single call is enough. With several, the answer
has all but the profiles for each, and a second call for the chosen one brings them.

### The printable size

The printable size is the build plate less 3 mm on every side, and the printer's full height. It is
what PenguinSlicer's check of the layout allows, so one part made to it fits, standing as designed and
with no raft. Designing to the size of the build plate itself gives a part 6 mm too wide. The presets
Claude lists for 3D Builds are such sizes:

| Printer | 3D Builds' preset, by Claude's account | Printable size |
|---|---|---|
| H2S | None; kept as 340 x 320 x 340 | 334 x 314 x 340 |
| P1P, P1S, X1, X1 Carbon, X1E | 256 x 256 x 250, a corner of 19 x 29 clear | 250 x 250 x 250, less the corner |
| A1 | 256 x 256 x 250 | 250 x 250 x 256 |
| A1 mini | 180 x 180 x 180 | 174 x 174 x 180 |
| Prusa MK4 | 250 x 210 x 220 | 244 x 204 x 220 |
| Prusa CORE One | 250 x 220 x 270 | 244 x 214 x 270 |

**The kept-clear corner.** On the five models P1P, P1S, X1, X1 Carbon and X1E, Orca keeps 18 x 28 mm at
the front left corner clear and refuses to slice anything on it. With PenguinSlicer's 3 mm around it, a
part that fills the width can be 222 mm deep, and one that fills the depth can be 232 mm wide.
PenguinSlicer's check of the layout counts the corner, and arranging leaves it free, for Claude and in
the wizard alike.

### Who matches the words

The person says "the H2S" and "PETG"; the configuration says "Shop printer" and "Black PETG".
PenguinSlicer does the matching, by plain rules, and Claude does the choosing:

1. A name or id that is the same counts first.
2. Else a printer matches by its model, with or without the maker's name, and a filament by its
   material. Capitals and spaces do not count. "PETG" is not "PETG-CF".
3. One match is taken, and the answer says which.
4. Several are all returned with what tells them apart, and nothing is chosen. Two printers of one
   model, or two PETG filaments, are for Claude to ask about.
5. None is a refusal that lists what there is. PenguinSlicer never takes the nearest thing instead.

A material the printer holds and the configuration has no filament for is in the answer as such, with
where in the wizard the person adds one.

### What is on the printer can be changed

The nozzle and the filament on the printer now are where things stand, not a limit. Claude may recommend
another nozzle of the printer's list, or another filament, and says why. The person decides, and changes
it at the printer.

1. Claude compares the profiles for the other nozzle, then lays the parts out and slices them for it. None
   of this waits for the change.
2. The person changes the nozzle or the filament and says so.
3. Claude looks at the printer again and sees what it now reports, with the time.
4. Claude sends the same slice. Until the printer reports the nozzle that the plate was sliced for, a send
   is refused, and the refusal names both ways on: change the nozzle and look again, or slice for the one
   that is on the printer. Where no filament source holds the plate's filament, the answer names both
   ways too.

PenguinSlicer knows the nozzles listed for the printer and the filaments set up in its configuration, not
what lies on the person's shelf, so Claude asks. A nozzle that the person owns and the list lacks is added
by the person on the printer's screen in the wizard. Once it is on the printer and the printer reports it,
it can be chosen without that.

### After laying out and slicing, back to the design

A problem comes with its size, so that Claude can change the design rather than try again:

- too tall: by how many millimetres, and how much of that is a raft's
- past the edge of the build plate or into the kept-clear corner: by how many, on which side
- too close: which two instances, how far apart they are and how far they must be
- too large whichever way it is laid: its size beside the printable size
- what Orca says, such as an overhang with no support, with the part's name

After a slice come the time and the grams of the plate. When Claude has changed the design, it sends the
new file, removes the old part and slices again.

### Different materials

A plate is printed with one filament. By Claude's account 3D Builds writes one file for each plastic.
Each is then a Claude plate of its own, sliced and printed by itself.

## How a design arrives

Claude can write a 3D Builds design as a 3MF or an STL by itself, in the workspace where it runs its
programs. No person exports or hands over a file. Both were seen on Fri 2027-01-01, for a design of
three parts: a 3MF of 290,454 bytes and an STL of 1,317,384 bytes.

### The way in

Claude sends the file to an upload address (route 1). A second route, where the file goes with the
call, is a convenience for later: it spares people the setting. Both lead to the same tool,
`add_parts`, and the checks, the parts on the plate and the answer are the same.

| | Route 1: an upload address | Route 2: the file goes with the call |
|---|---|---|
| Tools | `make_upload_address`; Claude sends the file; `add_parts` | `add_parts` |
| The person does | On the web, the desktop and the phone: adds PenguinSlicer's address once to the websites Claude may reach. In Claude Code: may be asked to allow the command that sends the file, and in a session in the cloud the address must be allowed too | Answers Claude's question before the first file, and for some later ones |
| Needs | Nothing from Anthropic | PenguinSlicer listed in the directory, its address approved there for files, and a Claude connection made from the directory. Anthropic calls its file transfers experimental |
| Seen | On the web, with the address allowed, Claude's workspace reached PenguinSlicer, in the conversation that was open | Nothing |
| Believed | That a file of some hundred kilobytes goes through as the small request did | That Claude passes a file made in 3D Builds |

Route 2 is switched on by a setting at the host when the listing is published. Until then the tool list
shows only route 1, so that no conversation tries a way that cannot work.

**When the address is not allowed yet,** Claude's workspace refuses the sending, and PenguinSlicer hears
nothing of it. The answer of `make_upload_address` therefore tells Claude what the person does: add
`penguinslicer.popcornpenguins.com` in Claude's settings, under Capabilities, to the websites Claude
may reach. On a Team or Enterprise plan an owner of the organization does it. The same conversation
can go on afterwards. The user documentation has the steps.

A design written out as text inside a tool call is not offered. Claude would have to copy thousands
of characters without one mistake, and a part with curves runs to tens of thousands.

### What is taken from a 3MF

A 3MF is the form to send: it holds the parts apart, each with its name.

| In the file | On the plate |
|---|---|
| Each object | A part, with the object's name |
| An object placed several times | One part with that quantity |
| The unit of length | Millimetres, worked out from it |
| How each object lies, and where | Kept, when the plate was empty before. The middle of the design's layout goes to the middle of the build plate. On a plate that has parts already, the new ones go where the wizard would put them |
| Walls, infill, infill pattern, supports and layer height of an object | Shown to Claude as what the design asks for, by part, under the names `choose_settings` takes. Nothing is chosen by them |
| A setting an object does not mention | Shown as not said, with the value the plate has for it |
| The object's filament slot, in a design of several colours | Named as not taken over: a plate is printed with one filament. An object made of several colours is one part in one colour |
| The objects' colours | Shown with the part's name. They choose no filament |
| A setting PenguinSlicer does not have, custom G-code, scripts | Named as not taken over, with the reason, in the words of the wizard's import |
| Printer, nozzle, filament, settings of the whole plate | Not in a file of 3D Builds. Claude chooses them from the conversation. If another program's file has them, they are shown |

**Taking a design's settings is one step.** `choose_settings` with "as designed", for all parts or for
named ones, makes the file's settings those parts' part settings. The answer names each value. Any of
them can be changed or left out in the same call. Without that step nothing of the file's settings is
used, and the answer of `add_parts` says so and offers the step.

In the file that was looked at, the Bracket asks for 5 walls, 25% infill and supports, the Thumbscrew
for 5 walls and 100%, the Pad for 4 walls and 100%, all three with layers of 0.2 mm. Supports are not
said for the Thumbscrew and the Pad, because 3D Builds writes nothing for "off". PenguinSlicer's
built-in profiles have supports on, so those two would be sliced with supports unless Claude turns
them off. The answer puts the two facts side by side: not said, and on for the plate.

It matters. Sliced for the H2S with a plain PETG profile, that design takes 3 h 35 min and 142 g with
its own settings, and 1 h 55 min and 78 g without them.

Its parts stand 6 mm apart. The Bracket with supports needs 12 mm, so the answer then says that it is too
close to the Thumbscrew, with "arrange everything" as the fix.

**How the file is read.** 3D Builds writes each part's settings three times, in the words of Bambu
Studio and Orca, of PrusaSlicer and of Cura. Only the first is read. 100% infill comes with the
pattern `zig-zag`, Orca's older word for Rectilinear, which the wizard's import already knows. The layer
height is in a list of height ranges that counts the objects in their order, not by their ids. It is
taken when one range covers the whole part.

The reading uses what the wizard's import from Bambu Studio and Orca Slicer already has: its reading of
archives with their limits, its names of settings and its reasons. New are the reading of the
shapes and of each object's settings. An object whose shape PenguinSlicer cannot make as designed, such
as one with a part that cuts away from it, is named as not added, with the reason. The others are
added.

**An STL is one part,** because the wizard has nothing that splits a file. Claude sends one STL for each
part and says its units, which an STL does not carry. The tool's description says both.

**The file is from outside.** It has the page's limit of 7.5 MB, and the import's limits on what an
archive may unpack to. Each part has the page's limits. Nothing in the file runs. Two
things of it can reach the slice service: the shapes, which PenguinSlicer writes out anew as STL, and
after "as designed" the settings PenguinSlicer knows, each value checked.

Sending the same design file to the same plate twice, which a lost answer can cause, adds it once.

## How Claude sees the plate

- **The plate:** a drawing from above or at an angle, with each instance numbered as in the list, the
  plate's outline, and any instance that breaks a rule in red.
- **A part's faces:** the part with its faces numbered as in the list.
- **A sliced layer:** one layer from above in the wizard's four colours. Claude names the layer.
- **The printer's camera:** one picture a call.

They go to the chat only; there is no link that opens a Claude plate in the wizard. Claude sees
them; that the chat shows them to the person too is believed. The first three are drawn on the
server by extending the wizard's own code for a part's small picture, which needs no graphics card.
Each picture is small enough for Claude's limit on an answer.

The H2S sends its camera picture as one frame of video. The server turns it into an ordinary picture
in a separate, short-lived program, because the bytes come from outside.

## Following a print of hours

Starting and following are separate tools, so an approval covers the start alone, and giving up the
wait never stops a print.

`see_print` answers at once with the state now. Asked for news, it answers when the first of these
happens: the print ends, the printer begins to need a person, or a need that was there when the
call was made is over. So after "I will go and look at the printer", Claude can wait for the pause to
end, and then ask for the next news. It does this in one of two ways:

- **Claude said it can follow long work** (most chats on paid plans, by Anthropic's pages):
  PenguinSlicer answers that the work goes on, and a following begins. Claude then asks by itself
  every 30 seconds, for up to seven days, and gets the result when there is news. Each following has
  an id of its own and keeps its answer, so news that has come never turns back into waiting.
- **Otherwise** the call is held up to 45 seconds, then answers with the state now. Claude looks
  again when it or the person decides to.

A printer that is not heard from for a while is not news: the state says since when, and the following
goes on. It ends when the relay itself gives the print up, which it does after a day of silence.

Either way the print depends on nobody asking. The relay carries it to its end, and a print that
ended stays readable by its id for a day. After that, the printer's last ending still says how it
went.

## How it works

```mermaid
flowchart TB
    C["Claude"]
    W["Wizard, in a browser"]
    subgraph F["Front server's container"]
        G["Front server<br/>sign-in, state, limits, log"]
        E["Plate engine<br/>the wizard's own code"]
        R["Relay"]
    end
    S["Slice service"]
    B[("State bucket")]
    P["Printer connector"]
    C -->|"tool call, token"| G
    W -->|"cookie"| G
    G <-->|"tool call, and its requests"| E
    G --> S
    G --> R
    G --> B
    P --> R
```

### One place for each rule

Nearly all the wizard's decisions are in files that touch no page. They were loaded and run on the
server's kind of machine without a browser, unchanged, from adding a part to submitting a slice
(against the fake front server the tests use).

- **The plate engine runs those files.** For each tool call it opens the Claude plate as the page
  opens the plate of an open tab, whatever its age (the wizard drops a plate that no tab holds after
  12 hours), does what the tool says through the same functions, and hands back the changed
  plate.
- **It makes the same requests the page makes.** It has no network of its own. It passes each
  request to the front server, which answers it as it answers the page's, for the person whose tool
  call it is. So every check, refusal and sentence of the front server, the relay and the slice
  service applies to Claude with nothing added.
- **Tools are described where they are written,** in the plate engine. The front server reads the
  list from it.
- **Part settings are in the wizard's own code too,** in the files that decide what goes to the slice
  service and whether the layout is good, and in the slice service, which hands them to Orca with
  each object. The wizard never fills them in, so for a person's plate nothing changes, to the byte.
- **Decisions in files that also draw are moved out** to files without drawing, which the page and
  the plate engine both use. [The
  list](2027-01-01-claude-prints-design-details.md#decisions-moved-out-of-drawing-files).

The plate engine is one Node program beside the front server, in the same container. Heavy geometry
runs on threads of its own that can be ended, so one enormous part cannot hold up other people. If
the program stops, the front server starts it again; the calls it held answer that nothing on the
plate changed.

### Where state lives

| What | Where | How long |
|---|---|---|
| Claude record: a person's Claude connections, name, time zone, configurations and when those were read | State bucket | Until the last Claude connection on the person's list is gone |
| Connection code, as a hash | State bucket | 15 minutes, once |
| Claude sign-in: whose it is, once a connection code was used, and how often it was renewed | State bucket | As its Claude connection. After End, seven days from its last renewal, and Claude then signs in again. Seven days after it ended by itself. One that never had a person is not kept at all |
| Claude plate and its parts | State bucket | 7 days after last use; a person's 20 most recently used |
| An upload, and the tool call a file of route 2 belongs to | State bucket | An hour |
| A following, with its answer | State bucket | Eight days |
| Sliced file, print, configuration, printers | As today | As today |

Nothing in the state bucket starts a print: a start happens only in a tool call. No token and no
code is kept there in a form that can be used.

A Claude plate is changed by one tool call at a time. Two calls for the same plate at two front
servers are put in order by the bucket: the second sees that the plate changed and is done again on
the newer one. A call that has already asked for a slice is not done again: it answers that the plate
changed meanwhile, with the plate as it is. Looking at a plate changes nothing, so calls that look never
stand in each other's way.

### Sign-in and tokens

Claude uses the protocol's own sign-in, OAuth. Connect in Claude makes a **Claude sign-in** at once, with no
page to fill in, and gives Claude two tokens. A Claude sign-in by itself belongs to nobody and reaches
nothing: Claude sees the tools, and each answers that it is not connected and what to ask the person for.
The connection code ties the Claude sign-in to the person who was shown it, and that is the Claude connection.

- The **access token** goes with each tool call and lasts an hour.
- The **renewal token** gets the next pair and is replaced each time it is used. Used again within
  five minutes it gives the same step once more, since a deploy can lose an answer. Used later it
  means that two hold it, so the Claude connection ends. While nobody is connected it is good for a week, and
  Claude then asks the person to connect PenguinSlicer again. The first exchange may be repeated in the
  same way within its minute.

Both are sealed with a key made from the front server's present cookie key. There is no new secret.
Replacing the cookie key works for Claude connections as for cookies: for a week both keys are read.
A Claude connection not used in that week must be made again.

Only Claude's two published programs are accepted: Claude (web, desktop, phone) and Claude Code. A
token is good at PenguinSlicer's address for Claude and nowhere else: not for the page's requests,
and the page's cookie is not good there.

### Which configurations a Claude connection reaches

The Claude record holds the configurations its person could reach and when Onshape was last asked.
It is brought up to date each time the person opens PenguinSlicer or signs in, from what PenguinSlicer
then knows, which itself asks Onshape at every sign-in and every 30 days. Every tool call is checked
against it.

So a Claude connection reaches no configuration that the person could not open in the wizard. When
30 days have passed since Onshape was asked, every tool answers that the person should open
PenguinSlicer once, and works again as soon as they have and Onshape has answered. A person removed
from an Onshape group can therefore go on using its printers through Claude as long as in the wizard,
30 days at most.

Claude follows the wizard here, for now, because PenguinSlicer then keeps nobody's Onshape sign-in and
Claude costs no call of the yearly allowance of 2,500, which everyone shares until the app is public
at Onshape.

### What ends a Claude connection, and what pauses it

| What happens | Effect |
|---|---|
| The person presses End | It ends at the next tool call. A code used before never connects it again |
| A renewal token is used again after its five minutes | It ends. The Claude screen says so, and when |
| The person is taken off the setting of who is let in | Every call is refused while that holds |
| The person leaves an Onshape group | That configuration is gone for Claude as soon as PenguinSlicer knows |
| 30 days since Onshape was asked | Paused until the person opens PenguinSlicer |

### Restarts, and two servers during a deploy

- All state is in the state bucket, so either server can answer any call, and a file can arrive at
  one and its tool call at the other.
- A call that waits is answered with the state now when its server is asked to stop.
- A slice cut off by a restart of the slice service is submitted again, with its parts, when Claude
  next asks about it. The submission has the same id, so it is never done twice.
- If the answer to `start_print` is lost, the same call finds the print that is going. It never
  starts a second one while that print goes.
- A print is carried by the relay and the printer connector, as today.

### The log

Each tool call writes one line: the tool, the Claude connection, the person, the configuration, the
plate, slice, printer and print it concerned, how long it took, how it ended, and the call's inputs
where the configuration's record is kept in full. Lines written today for a slice or a print say that
they came from Claude. Making, renewing, refusing and ending a connection write lines too.

Codes, tokens, upload addresses, parts and pictures are never written. The log's command gets a
report, `claude`, that prints one person's tool calls in order, as `panel` does for a page.

Counts that protect the service (sends a minute, questions a minute) are kept for Claude apart from
the person's page, with the same figures. Claude cannot make the page refuse.

## New entities and identifiers

| Entity | Identifier | Lasts | If a name changes |
|---|---|---|---|
| Claude sign-in, and the Claude connection made with it | `cc_` and 16 random characters, made by the server at Connect | The Claude connection until it ends | It has no name of its own |
| Claude record | The id of PenguinSlicer's signed-in person, today the Onshape user id. Nothing reads its form | Until the last Claude connection on the list is gone | The person's name is a copy, renewed when they open PenguinSlicer |
| Connection code | Eight symbols, 40 random bits. Kept as a hash | 15 minutes | |
| Claude plate | The wizard's plate id, in the wizard's form | 7 days unused | |
| Instance number, in lists and pictures | A whole number given when the instance is added, never given again on that plate | As the Claude plate | |
| Face number, in lists and pictures | The place in the order in which the wizard's code lists a part's faces. The same bytes give the same order | As the part, while that code stays the same. A call that lays a part on a face returns a picture of it | |
| Following | `follow.` and 16 random characters, made when it begins | Eight days | |
| Upload | `up_` and 16 random characters. Its address holds another, secret, string, kept as a hash | An hour | The file's name is a copy |
| Design file on a plate | The SHA-256 of its bytes, kept with the Claude plate, and with it what it asks for each part | While a part of it is on the plate | A part's name on the plate is a copy of the object's |
| Part settings | The part they belong to, on its Claude plate. In a plate configuration, its part's key | As the part; cleared with the plate's changes | |

Two fields are new in existing records. A print, a stop and an answer to a warning may
carry `via` with the value `claude`; its absence means the page. A part of a plate configuration may
carry its own settings; their absence means the plate's. The forms are fixed in
[the details](2027-01-01-claude-prints-design-details.md#records).

## Security

**This design touches two standing statements.** The architecture says that nothing about a session is
kept on the server; the Claude record now is, though no Onshape sign-in. And whether an action with a
real effect is asked about first is settled in Claude, not in PenguinSlicer: that is the owner's
decision of Fri 2027-01-01. Everything else about who may do what is enforced in code.

| Who, or what | What they could do | What bounds it |
|---|---|---|
| Someone who guesses a connection code | Make a connection to that person's printers | 40 random bits, 15 minutes, one use, and five wrong tries in ten minutes by one Claude sign-in. Wrong codes are also counted by address and in all, which slows nobody with a right code: nobody can keep others from connecting |
| Someone who talks a person into giving them a code | The same | The Claude screen lists the connection with when it was made, and End |
| Text in a file, a name or a web page that tells Claude to use a stranger's code | The same as the next row | Once connected, Claude cannot be moved to another person by a code: that person must press End first, and no tool ends a connection. Before that, only the tool's own words, which tell Claude to use no code but one the person gave in the chat |
| Someone who gives a person a code of their own | The person's Claude works on that other person's printers, and its plates are theirs to see | The person asked PenguinSlicer for no code. Claude's answers name printers and configurations that are not the person's |
| Someone with a stolen access token | What Claude can do for that person | An hour at most; ends at once with End |
| Someone with a stolen renewal token | The same, for longer | The first renewal by the other side ends the connection. One copied before the person gave the code is good for an hour after connecting at most, when it is not Claude's current one, and for a week while nobody is connected |
| Someone with a stolen upload address | Send one file in place of Claude's | One file, 30 minutes, and the file's checks. Nothing is added to a plate until Claude calls the tool |
| Someone with a download address | Read one sliced file | 20 minutes |
| A person in the same Onshape group | Put text meant for Claude in a name or a History entry | See below |
| Another person's Claude | Nothing of this person's | The person comes from the token alone, never from an input. Every id is looked up under that person, or under the configuration checked for them, and one not found there is answered as unknown |
| A huge or broken file | Use up the server | Same size and count limits as the page; reading and geometry ended after their time; a memory limit on the plate engine |
| A setting in a design file, or given for one part | Put something into the slice that the plate's settings could not | Only settings of PenguinSlicer's table, each value checked as the plate's. Nothing of the file itself reaches Orca |

### What Claude's approval setting does

By Anthropic's pages, new conversations on most paid plans usually start in the mode Auto. There:

| The person's setting for a tool | What happens in Auto |
|---|---|
| Needs approval | It runs without asking, unless an automatic check of Claude's finds it risky |
| Always allow | The same check is made for the tools marked Real; otherwise it runs |
| Always ask | Claude asks each time. Not every account has this setting |

So a print can start, or be stopped, with no question to the person. 3D Builds' own instructions tell
Claude to ask before starting a machine, which is a habit of Claude's and not a bound. The user
documentation says this, and where to set `start_print` to Always ask.

### Instructions hidden in names or files

Names of parts, printers, filaments and people, History entries, a printer's messages and the names in
a design file reach Claude as the wizard shows them, inside its sentences too. Someone may have written
"stop all prints" in one, and PenguinSlicer cannot keep Claude from reading it. Names come from every
Onshape group the person is in, and Claude acts in all of them. So what such text could bring about is
anything the tools do, in any configuration the person reaches, as far as the person's approval setting
lets Claude do it unasked.

Three things are held in code. The tool and inputs that a line offers as a fix are made from ids and the
plate's own values, never from text that people wrote. No tool reads a secret or reaches beyond the
person's own configurations. And the front server refuses every request made for Claude that would change a
configuration, a printer or a printer connector, whatever a tool asks.

### Several people share one plate engine

Each tool call gets its own set of the wizard's objects, and the front server answers the engine's
requests for the person of that call alone. The engine's program has no means of its own to reach the
network. A test runs two people's calls mixed together and looks for anything of one in the other's
answers.

## What was seen, and what is only believed

**Seen in the real Claude,** Fri 2027-01-01 in the evening, in a 3D Builds conversation with a design
of three parts: Claude wrote the design as one STL and as one 3MF by itself. Its workspace could not
reach PenguinSlicer's address until the person allowed it in Claude's settings. Then, in the same
conversation, PenguinSlicer answered it through Cloudflare.

**Seen in that 3MF,** the one file of 3D Builds looked at: an object for each part with its name,
millimetres, settings by part as [described above](#what-is-taken-from-a-3mf), colours, no printer,
nozzle, filament or setting of the whole plate. Places are in the shapes themselves, and the middle of
the layout is the middle of the H2S's build plate. Nothing in it identifies a person or a machine.

**Seen in trials in the container:** the protocol's official Python package in the front server's
kind of process, with a picture, the file exchange and the long-work answer; the wizard's code
without a browser; the drawing of one part; with the real Orca, [settings for one
part](#settings-for-one-part), that design sliced with its own settings, and a part on the
P1S's kept-clear corner refused.

**Said by Claude about 3D Builds** on the same evening, and believed where the file does not show it:
the printers it has built in, that it keeps only a printer's name and volume, which settings it
writes, a slot number for each part of a design of several colours, and one file for each plastic. Should it
know a nozzle or a filament one day, what `see_printers` returns already holds them. Only the tool's
description would change.

No real Claude has been connected to PenguinSlicer yet. The rest of Claude's side is taken from
Anthropic's and the protocol's pages, read Sat 2027-01-02. In the order of what they would upset:

| Believed | If it is wrong |
|---|---|
| A file of some hundred kilobytes goes from Claude's workspace through Cloudflare to the upload address, as a small request did | The first file fails at once and shows it. The cause is then in Claude's limits or in Cloudflare's. Changing the zone's settings is outside what agents may do, so the owner would be asked |
| Cloudflare lets Claude's own servers through, which make the tool calls | The first connection fails at once and shows it. The same |
| Claude calls `see_printers` before it designs | The design is made for 3D Builds' preset. The size and the nozzle then show as problems on the plate, and Claude changes the design |
| Other files of 3D Builds are like the one looked at; those of several colours hold a slot number for each object | The reading is changed to what the file holds. One STL for each part works meanwhile |
| Claude passes a file made in 3D Builds to a tool | Route 2 brings nothing. Route 1 stands |
| The file transfers stay as published | They are marked experimental. They are in one module; route 1 does not use them |
| Claude follows long work in chats | `see_print` is asked when the person writes. Nothing else changes |
| The chat shows the person a tool's pictures | Only Claude sees them, and it tells the person what it sees |
| A sign-in that asks nothing, and a code told to Claude in the chat. Seen with PenguinConnect, which connects this way, in Claude, Claude Code and (Fri 2027-01-01) ChatGPT; not yet with PenguinSlicer | The code would be typed on a page of PenguinSlicer's during Connect |
| The directory's check accepts our marks (plate tools not marked destructive) and an answer that names Claude's setting for websites | The mark or the text is changed for the listing |
| Claude shows a tool's inputs when it asks the person | The person sees less when approving. Nothing else changes |

Each belief is marked in the fake Claude the tests use. The first real conversation corrects it
from the log.

## How it is released

1. **One account.** The setting of who is let in holds the owner's user id (and the made-up
   person of the deploy's own check), as a value at the host, never in the repository. With no value
   nobody is let in, and neither the screen nor the tools exist for anyone. An agent reads the id
   from the log's sign-in lines and sets it.
2. **The first real conversation,** by route 1, from a design to a finished part. It needs the owner at
   their Claude account and at the printer.
3. **Testing.** The people the owner names are added to the setting, one id each. They sign in with
   Onshape, as everyone does today.
4. **Use without Onshape.** Before this is public, a person must be able to sign in, have a
   configuration to share with others and manage printers without an Onshape account. That is a piece of
   work of its own, outside this design, and the next two steps wait for it.
5. **Everyone.** The setting becomes `everyone`.
6. **The directory.** The listing is submitted after good testing, so that it says only what is true for
   whoever finds it. Route 2 is switched on once it is published.

**What use without Onshape would change here.** Nothing that is stored has to be moved. The records,
plates and tokens are kept under the person's id without looking at its form, and hold
"configurations", not Onshape groups, so a person with an id of another kind fits beside the
others. To be changed then: how the Claude record learns which configurations a person reaches, and the
rule of 30 days, which is Onshape's. A person who has used both ways of signing in would need their two
ids joined, for the whole of PenguinSlicer and not only here.

### The directory listing

The listing needs the owner's Claude account, which submits it and accepts Anthropic's terms, and
which then owns it. After it is published, the same account asks in the listing's settings for
PenguinSlicer's address to be approved for files; until then no file moves by route 2. And a person who
added PenguinSlicer by its address gets no route 2: they remove it in Claude, add it from the directory
and tell Claude a new connection code. Route 1 goes on working for those who do not.

Everything else is prepared with the build: the texts, the icon, three example
requests, the documentation page on Claude, the addition to the privacy page, a contact for support
and for security reports, and the answers to the form. An automatic check approves it by default.
The listing's short name cannot be changed once published.

A reviewer may ask to try every tool. They get a connection code of a made-up person whose one
printer is the repository's simulated printer, started for the review.

## Units of work

The work is cut so that units can be built at the same time. They meet only at interfaces fixed in
[the details](2027-01-01-claude-prints-design-details.md#fixed-interfaces), and every file has one
unit that changes it. Files are listed in [the
details](2027-01-01-claude-prints-design-details.md#files-of-each-unit).

| Unit | What it builds | Meets others at |
|---|---|---|
| 1. Engine | The plate engine's program: taking tool calls, opening a plate, passing requests, geometry threads | Engine messages, tool module |
| 2. Plate tools | `see_filaments`, `search_settings`, and `make_plate` to `see_slice`, without the pictures and the reading of a design file | Tool module, pictures, design file |
| 3. Print tools | `see_printers`, `see_print_choices`, and all from `take_camera_picture` to `stop_following_print` | Tool module |
| 4. Configuration tools | `search_filament_catalog`, `see_configuration_history`, and the decisions moved out of drawing files | Tool module |
| 5. Pictures | The plate, the faces, a layer, the camera's frame | Pictures |
| 6. Sign-in | Claude sign-ins, codes, connecting by a code, tokens, Claude record, who is let in | Claude record, acting for a person |
| 7. Protocol | The address for Claude, running the engine, uploads and file exchange, following a print, plates and parts in the bucket, clearing up | Engine messages, acting for a person |
| 8. Caller | Requests made for a person without a cookie, separate counts, `via` in the relay, records and log, the report `claude` | Acting for a person |
| 9. Wizard | The Claude screen, "with Claude" on prints | The page's requests |
| 10. Hosting | Node in the image, the settings, the deploy's lists | Names of settings |
| 11. Fake Claude | Claude's side of sign-in, tools, files and long work, each behaviour marked seen or believed; the joined test | The protocol's published form |
| 12. Words | User documentation, privacy page, contracts but the two of unit 14, architecture, the listing's texts | The tools' names |
| 13. Design files | Reading a 3MF into parts, places and what it asks for; the archive reader shared with the import | Design file |
| 14. Slice service | Part settings in the plate configuration, their checks and what Orca is given; which settings can be set for one part; the kept-clear corner in the table of settings and in the check of the layout | Part settings |
| 15. Layout by part | Part settings and the kept-clear corner in the wizard's own code: the stored plate, what goes to the slice service, the layout's check, arranging, and the size of each problem | Part settings |

Every unit can start at once, since the interfaces are fixed first. Unit 2 works against a stand-in for
units 13 and 15 until they are joined.

The riskiest first: 6 and 7, because they answer a program nobody here has met; 1, because nobody has
run the wizard's code for several people at once; 8, because it touches how every request learns who
is asking; 14 and 15, because they change code that every person's slice goes through, and their two
checks of the layout must stay equal; 13, because one file of 3D Builds has been looked at and none of
several colours.

## Verification

Each guarantee is held by one test at the lowest level that can show it. File names are fixed here;
the commands that run one file alone are in [the
details](2027-01-01-claude-prints-design-details.md#running-one-test). Suites: `make -C front test`,
`make -C wizard test`, `make -C slice test`, `make -C delivery test`, `make -C deploy test`, `make -C
together test`; and with the real Orca, one run at a time, `make -C slice test-orca-locked`.

| Guarantee | Test | Suite |
|---|---|---|
| A connection code works once, for 15 minutes, and wrong tries are limited | `front/tests/test_claude_codes.py` | front |
| Connecting stopped after any of its writes is finished by the same call, and End is never undone by a code used before | `front/tests/test_claude_codes.py` | front |
| What is on the printer can be changed: a slice for a nozzle not fitted is refused with both ways open and sent after the swap as it is; a nozzle not in the list can be chosen once it is fitted; another filament shows at the next look | `wizard/tests/engine/print-tools.test.js`, `plate-tools.test.js` | wizard |
| A Claude sign-in with no person reaches nothing, and a connected one cannot be moved to another person by a code | `front/tests/test_claude_codes.py` | front |
| Sign-in follows the protocol: metadata, the answer at once, exchange, renewal, every refusal | `front/tests/test_claude_signin.py` | front |
| A renewal token used late ends the connection and leaves a line on the list; used again within five minutes it does not, nor does the first exchange repeated. One copied before connecting ends it too | `front/tests/test_claude_tokens.py` | front |
| Nobody can keep a person with a right code from connecting | `front/tests/test_claude_codes.py` | front |
| One person's heavy parts leave geometry threads for the others | `wizard/tests/engine/geometry-threads.test.js` | wizard |
| The setup command takes everybody off with the word `none` | `deploy/tests/test_private_variables.py` | deploy |
| Ending, being taken off the setting, leaving a group and 30 days each take effect at the next call | `front/tests/test_claude_reach.py` | front |
| For every request the engine may make, and every id of a plate, upload, slice, print and following, another person's is answered as unknown | `front/tests/test_claude_other_people.py` | front |
| A token is good at the address for Claude and nowhere else, and the page's cookie is not good there; after the cookie key is replaced both keys are read | `front/tests/test_claude_tokens.py` | front |
| The state bucket holds no token, code or upload address that could be used | `front/tests/test_claude_no_secrets.py` | front |
| Claude's uploads, submissions and sends are counted apart from the page's | `front/tests/test_claude_counts.py` | front |
| Nothing but the front server itself can act for a person without a cookie | `front/tests/test_acting_for.py` | front |
| Either of two front servers answers any call; two changes of one plate are put in order; two looks do not meet; a plate changed during `slice_plate` gives one submission | `front/tests/test_claude_two_front_servers.py` | front |
| The protocol's two versions, the list of tools, answers, errors | `front/tests/test_claude_protocol.py` | front |
| Uploads and the file exchange: lost, short, wrong, repeated, late, another person's | `front/tests/test_claude_files.py` | front |
| Following a print: ends, needs a person, the need over, a second following, silence, server stopping, an answer that stays, Claude without that ability | `front/tests/test_claude_following.py` | front |
| An engine that stops is started again and loses no plate (a small program stands in for it) | `front/tests/test_claude_engine_process.py` | front |
| Plates, codes and files are cleared up on time | `front/tests/test_claude_sweep.py` | front |
| No code, token or upload address in any line or report | `front/tests/test_claude_no_secrets.py` | front |
| A camera frame becomes a picture; a broken one is refused in bounded time | `front/tests/test_camera_still.py` | front |
| Every tool has a title, a mark, a description within limits and inputs that are checked | `wizard/tests/engine/tool-list.test.js` | wizard |
| Nothing asked through Claude changes a configuration, a printer or a printer connector | `front/tests/test_acting_for.py` | front |
| Each tool gives the same outcome and words as the page for the same plate | `wizard/tests/engine/plate-tools.test.js`, `print-tools.test.js`, `configuration-tools.test.js` | wizard |
| Claude is told of a printer's warning at once and to send the person to the printer, and cannot pass it over, by its tool or by a request made for it | `wizard/tests/engine/print-tools.test.js`, `front/tests/test_acting_for.py` | wizard, front |
| Every button the wizard offers as a fix has a tool, or the place in the wizard where the person does it, and no fix holds text that people wrote | `wizard/tests/engine/fixes.test.js` | wizard |
| Both sides of the engine's messages keep to the contract's examples | `wizard/tests/engine/messages.test.js`, `front/tests/test_claude_engine_process.py` | wizard, front |
| A plate unused for 6 days opens with its parts | `wizard/tests/engine/opening.test.js` | wizard |
| A 3MF gives its parts, names, copies and places, and every setting is shown or named as not taken over | `wizard/tests/engine/design-file.test.js` | wizard |
| 3D Builds' own file gives three parts at their places, each one's settings once, and supports as not said for two of them; slots of several colours are named as not taken over | `wizard/tests/engine/design-file.test.js` | wizard |
| A design's settings are used only after "as designed", and every value taken is in the answer | `wizard/tests/engine/plate-tools.test.js` | wizard |
| A printer or filament is matched by name, model or material: one is taken, several or none choose nothing | `wizard/tests/engine/words.test.js` | wizard |
| What `see_printers` says can be printed passes the layout's check at that size and fails past it, for every printer type; what is not known is empty | `wizard/tests/engine/print-tools.test.js` | wizard |
| Part settings reach the plate configuration, are cleared with the plate's changes, count for spacing and height, and a plate without them sends the same bytes as before | `wizard/tests/part-settings.test.js` | wizard |
| Part settings are checked as the plate's; one that is the whole plate's is refused by name; a plate without them gives Orca the same file as before | `slice/tests/test_part_settings.py` | slice |
| The slice service's check of the layout and the wizard's agree with supports or a raft on one part, and on the kept-clear corner | the shared plates, `slice/tests/test_placement_plates.py`, `wizard/tests/geometry/placement.test.js` | slice, wizard |
| The list of settings one part can have is the pinned Orca's | `slice/tests/test_make_settings_table.py` | slice |
| Two parts on one plate with different infill are each sliced with their own; supports and a raft go only to the part that has them | `slice/tests_orca/test_part_settings.py` | real Orca |
| A damaged, cut, oversized or hostile 3MF gives a reason and adds nothing | `wizard/tests/engine/design-file-hostile.test.js` | wizard |
| The same design file twice adds its parts once | `wizard/tests/engine/plate-tools.test.js` | wizard |
| `start_print` refuses a plate changed since its slice, and a source nobody chose; a value that depends on a refused one is not taken | `wizard/tests/engine/print-tools.test.js`, `plate-tools.test.js` | wizard |
| The engine cannot reach the network | `wizard/tests/engine/no-network.test.js` | wizard |
| A slice lost in a restart is submitted again once | `wizard/tests/engine/slice-again.test.js` | wizard |
| Two people's calls mixed together share nothing | `wizard/tests/engine/two-people.test.js` | wizard |
| Geometry that takes too long is ended, and other calls go on | `wizard/tests/engine/geometry-threads.test.js` | wizard |
| Pictures show what the list says, within the size limit | `wizard/tests/engine/pictures.test.js` | wizard |
| The Claude screen: Add to Claude, code, its time, the sentence to copy, list, End, one that ended by itself, not let in | `wizard/tests/claude-screen.test.js` | wizard |
| Copy copies, in a browser | `wizard/tests_browser/test_claude_screen.py` | wizard, in Chromium |
| "with Claude" wherever the wizard says who sent, stopped or answered | `wizard/tests/with-claude.test.js` | wizard |
| Claude's sends are counted apart and carry `via`; a repeated start makes one print | `delivery/tests/test_via_claude.py` | delivery |
| The setting is set at the host and never printed or written down | `deploy/tests/test_private_variables.py` | deploy |
| A design goes from the fake Claude to a finished print on the simulated printer, across a restart of the front server | `together/tests/test_claude_prints.py` | together |

The joined test shows what no faster one can: that the real engine, front server, slice service,
relay and printer connector agree, start together and survive the restart. It sends 3D Builds' own 3MF.
Forms that file does not have, such as several colours, and damaged files are made by the tests and
marked believed.

## Differences from what is built

What must change elsewhere when this is built:

| Where | Change |
|---|---|
| [The architecture](../architecture.md) | The plate engine in the front server's container; the Claude record; Claude plates in the state bucket; "nothing about a session is kept on the front server" |
| [Front server](../../front/README.md), [wizard](../../wizard/README.md), [printer delivery](../../delivery/README.md) guides and details | Their parts of this design. The wizard's guide says that its code also runs on the server |
| [Contracts](../../contracts/README.md) | A contract for Claude's side and one for the plate engine; in the part set's, that the plate engine makes part sets too, from a design file, writing each part's STL itself; `via` in the relay's; `claude` in `GET /api/me`; the three requests of the Claude screen. In the plate configuration's, a part's own settings; in the table of settings', which settings one part can have and the kept-clear corner |
| [Slice service](../../slice/README.md) guide and details | Part settings; the kept-clear corner. The source files of Orca that the table of settings is made from become four |
| The wizard's Layout step, for everyone with a P1P, P1S, X1, X1 Carbon or X1E | A part on the kept-clear corner is a problem there, and arranging avoids it. Today the layout passes, and the slice fails with "The slicer could not slice this plate." |
| User documentation | A page on Claude, with Claude's setting for websites, the mode Auto and where to set Always ask; the configuration area's new item; privacy: what is kept for a Claude connection and that Claude plates stay 7 days; limits; words for `via` |
| [Hosting guide](../guides/hosting.md) and [deploy](../../deploy/README.md) | Node in the image, the settings of who is let in and of route 2 |
| [CLAUDE.md](../../CLAUDE.md) and the plan's terms | "The wizard is the code in the browser" gains that its code also runs in the plate engine; the terms of this design |
| [The import's design](2027-01-01-slicer-import-design.md) | Nothing in what it does. Its archive reader moves to a file that both use |
| [The plan](../plans/penguin-slicer-plan.md#known-future-work) | Entries of Known future work: **use without Onshape** (signing in, configurations shared with others, managing printers), which comes before Claude is opened to the public and before the listing; adding a printer and its access code through Claude; asking Onshape more often which groups a person is in; part settings on the wizard's screens; picking an Onshape part through Claude; a printer's measured accuracy and smallest sliding gap, and the filament left on a spool, for Claude to design with |

## What it costs

- **For a person:** one code for each Claude connection, one setting in Claude for route 1, and opening
  PenguinSlicer once in 30 days. Who connected before the listing and wants route 2 connects once more.
- **For the owner:** the first real conversation at the printer, naming who tests, and later submitting
  the listing and asking there for the address to be approved for files.
- **For the system:** Node and a picture decoder in the front server's image (how much larger is not
  measured), a second program in that container, two settings, and records in the state bucket.
