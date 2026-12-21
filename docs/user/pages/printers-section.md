# Printers, printer connectors and nozzles in the configuration area

The Printers section of the [configuration area](glossary.md#configuration-area) lists every
printer your [Onshape group](glossary.md#onshape-group) can send to, grouped under the
[printer connector](glossary.md#printer-connector) that reaches it. This page covers every screen of
the section: the list, a printer's screen with its nozzles, a printer connector's screen, the two
tasks that add them, For download, and removing things. For the first setup from start to finish,
read [Set up a printer](set-up-a-printer.md); this page is the reference behind it.

Some words first:

- The configuration area is the view behind the gear on the panel's Config line, where anyone in
  the Onshape group edits what it shares. An Onshape group is the Onshape company or classroom whose
  users share one PenguinSlicer configuration and its printers.
- A printer connector is a small program that runs on a computer on the same network as your
  printers. A Bambu Lab printer in [LAN Only Mode](glossary.md#lan-only-mode) takes commands only
  from its own network, so PenguinSlicer's server cannot reach it directly: the printer connector
  passes each print on and reports back. One printer connector can serve several printers. See
  [The printer connector](printer-connector.md).
- A printer's [serial number](glossary.md#serial-number), IP address and
  [access code](glossary.md#access-code) are shown on the printer's own screen. The printer
  connector needs all three to reach a printer.
- A printer's nozzle has a size and a [nozzle flow](glossary.md#nozzle-flow): standard or
  [High Flow](glossary.md#high-flow). A [printer type](glossary.md#printer-type) is a model with one
  nozzle size and flow, which is what PenguinSlicer slices for.
- [Developer Mode](glossary.md#developer-mode) is the printer's switch that lets programs other
  than Bambu Lab's give it commands; PenguinSlicer needs it on, with LAN Only Mode.
- The [printer details](glossary.md#printer-details) are the box that opens from the word at the
  top right of the panel and says what the printer is doing.

<!-- covers: screens config:printers/list config:printers/printer config:printers/connector config:printers/pair config:printers/add config:printers/add_download -->

## The rows

![The Printers section with Shop and its two printers](picture:printers-rows)

The section lists the Onshape group's printer connectors by name. Under each stand its printers,
and under each printer connector a button to add a printer to it. At the foot stand
**Add a printer connector** and the list **For download**.

A printer connector's row gives its name and its status:

- **Online**: PenguinSlicer heard from it within the last 2 minutes.
- Offline since a time, such as Offline since 11:12 am: it has not been heard from for 2
  minutes or more. When PenguinSlicer knows only that it was silent from some earlier time on, the
  row reads Offline since at least, and that time; with no time at all, Offline.
- "Not heard from since it was paired": it was paired, and has not run since.
- **Pairing**: a code was typed for it and the pairing is not finished yet.

A printer's row gives its name, then its model, its state and how many nozzles it has listed,
such as Bambu Lab H2S · Free · 2 nozzles. The state uses the words of the
[printer-status icon](glossary.md#printer-status-icon) at the top of the panel, with who sent the
print when one is going, such as Printing 61%, Sam Rivera. A printer whose fitted nozzle PenguinSlicer
does not know yet reads Nozzle not known in place of the count. See
[The printer-status icon and the printer details](printer-status.md#every-state) for every state.

Lines in amber on a printer's row say what keeps it from being an ordinary printer to send
to:

- A model PenguinSlicer cannot send to, with the reason, in place of the model, state and count.
  For example: "PenguinSlicer cannot send to a
  Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." The other reasons are
  listed under [Printer models](printers-section.md#printer-models-on-these-screens) below.
- A model PenguinSlicer sends to but has not printed on yet: "PenguinSlicer has not printed on a
  Bambu Lab X1 Carbon yet. Watch the printer's own screen during its first prints." See
  [First prints on a new model](printer-models.md#first-prints-on-a-new-model).
- Two printers of the same model, on two printer connectors, whose serial numbers end the same way,
  are named together: "Shop H2S and Lab H2S are both Bambu Lab H2S printers with serial numbers
  ending 4F2A. If they are one printer, remove one of them." One printer added on two printer
  connectors would be reached two ways at once, so PenguinSlicer points it out.

With nothing paired, the section says "No printer connector is paired yet." and "A printer
connector is the program that links PenguinSlicer to the printers on its network. Pair one, then
add its printers."

While the list is first read it says "Reading the printers…". If PenguinSlicer is being updated at
that moment, it says "PenguinSlicer is being updated. Open this screen again in a minute."

## A printer's screen

![The printer's screen with its values and its nozzles](picture:printer-screen)

Choose a printer in the list to open its screen. Its title is the printer's name. The line under it
says which printer connector it is on, such as Printer on Shop, adding the printer connector's
status when it is not online, and then the model and, until the values below are shown, the last 4
characters of the serial number.

The screen is one form with one **Save**. It holds the printer's name, its three values and its
list of nozzles.

### The name

**Name** is the name everyone in the Onshape group sees in menus, on the Send step and on the
printer-status icon. It has 1 to 40 characters and may not be another printer's name in the Onshape
group. Under the field, a name that breaks a rule is refused with one of:

- "Another printer of this Onshape group is named Shop H2S." with "Choose another name."
- "A name has 1 to 40 characters."
- "A name cannot be empty."
- "A name cannot hold that character."

### The serial number, IP address and access code

PenguinSlicer's server does not keep a printer's access code. Only the printer connector does, in
its own files on its own computer. That way, anyone who could read PenguinSlicer's server could
still not send a command to your printer. So these three values are shown only here, and only by
asking the printer connector each time the screen opens:

- While it asks, the screen reads Asking Shop… in place of the values.
- Then the **Serial number**, **IP address** and **Access code** themselves.
- When the printer connector is offline: "These cannot be shown while Shop is not connected."
- When it does not answer within about 30 seconds: "Shop did not answer." with **Try again**.
- When the printer connector was started before an update of PenguinSlicer that it has not taken
  yet: "Shop needs a restart to take PenguinSlicer's update. Restart it on its computer, then try
  again."

The values stay in the page's memory only while the screen is open, and are never written to your
browser's storage. Under the access code, a note says "Only Shop keeps it."

### Changing the access code or the IP address

Each of the two has **Change**. Press it, type the
new value into **New access code** or **New IP address**, and press **Save**; **Do not change**
closes the field again. While the field is open the note reads "PenguinSlicer passes it to Shop and
does not keep it." You need this when the printer's access code changed (it changes when someone
asks the printer for a new one on its screen), or when the printer moved to a new IP address that
the printer connector did not find by itself. Both are on the printer's own screen; see
[Turning the two modes on](printer-models.md#turning-the-two-modes-on) for where, by model.

After Save, a line under the field follows the change:

- "Sending the new access code to Shop." while the printer connector takes it.
- "Shop H2S accepted the new access code." or "Shop H2S is connected at 192.0.2.41." when it
  worked.
- "Shop H2S rejected that access code. Read the access code on the printer's screen again and enter
  it."
- "PenguinSlicer cannot connect to Shop H2S right now. It will try the new access code as soon as
  the printer responds."
- "Shop is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start
  Shop on its computer to send it sooner." If it stays offline: "Shop stayed offline, and the new
  access code was not sent. Start Shop on its computer. Then enter the access code again."
- "Shop restarted before it could try the new access code. Enter the access code again."
- For an IP address with no printer: "PenguinSlicer could not find a printer at 192.0.2.99." and
  "It is still using 192.0.2.41." and "Read the IP address on the printer's screen again and enter
  it."
- For an IP address where another printer answers: "The printer at 192.0.2.99 has a different serial
  number, ending in 7C1D." The printer connector checks a printer's serial number before it sends
  the access code, so it never hands your access code to the wrong printer.
- "This printer connector is too old to take changes from this page. Restart it on its computer,
  then enter the change again." when the printer connector runs code from before this feature.
- When two people change the same value, the later one wins, and the screen says who entered what,
  such as "Alex Chen entered a new access code at 4:32 pm, after yours. Yours was not sent."

### The nozzles

**Nozzles for this printer** lists the nozzles you have for this printer, each a **Size** and a
**Flow**. List every nozzle you might fit, not just the one fitted now: the Settings step offers a
printer's listed nozzles, and PenguinSlicer slices for the one you choose there.

- **Add a nozzle** adds a row. A printer lists at most 8 nozzles.
- The sizes are 0.2, 0.4, 0.6 and 0.8 mm, each standard or High Flow, but for 0.2 mm, which is
  standard only.
- **Remove** takes a row away. It is off on the last row: "A printer has at least one nozzle."
- The same size and flow twice is refused, as in "Shop H2S already has a 0.4 mm standard nozzle."

The nozzle fitted now: a Bambu Lab H2S reports which nozzle is fitted, and PenguinSlicer marks
that row On Shop H2S now, or Last reported by Shop H2S while the printer is not connected. A printer
that reports the size but not the flow adds that it does not report the flow. The lines above the
list say when the report and the list disagree:

- "Shop H2S has not reported the nozzle fitted now. PenguinSlicer reads it when Shop reaches the
  printer."
- "Shop H2S reports a 0.8 mm standard nozzle fitted now. It is not in this list." (in amber). Add
  that nozzle, or the Send step will hold a send that needs another one.
- "Shop H2S last reported a 0.8 mm standard nozzle. It is not in this list."

Before every send PenguinSlicer checks that the printer has the nozzle the parts were sliced for;
see [The Send step](send-step.md#the-nozzle).

A fitted nozzle that the catalog holds no profile for
on that model reads, for example, "PenguinSlicer does not slice for a Bambu Lab A1 mini with a
0.2 mm High Flow nozzle yet." The H2S's 0.8 mm nozzle is in the catalog, but every built-in profile
fails at the Preview step on it: see
[Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows).

### Saving and removing a printer

One **Save** writes the name and the nozzles, and passes a new access code or IP address on to the
printer connector. A green line then says what changed, such as "Added a 0.4 mm standard nozzle to
Shop H2S." or "Renamed the printer Shop H2S to Garage H2S."

**Remove this printer** asks in place of the foot: "Remove Shop H2S? Nobody in Quillmont Makers can
send to it until it is added again." When a print is going on it, the question adds, for example,
"Sam Rivera's print on it keeps printing, but PenguinSlicer stops following it." Removing a printer
never stops a print. After the removal the list says "Removed the printer Shop H2S." and the
printer connector forgets the printer's access code.

If another user removes the printer while you have its screen open, the screen says "This printer is
no longer in this Onshape group."

## A printer connector's screen

![The printer connector's screen](picture:connector-screen)

Choose a printer connector in the list to open its screen. Its title is its name, and the line
under it names the Onshape group and its status, such as Printer connector of Quillmont Makers ·
Online. Below that:

- Which kind of computer it runs on, when PenguinSlicer knows: Runs on a Windows computer, Runs on a
  Mac or Runs on a Linux computer.
- Who paired it and when, such as Paired by Sam Rivera on Dec 5.
- **Its printers**, by name, or "None yet. Add them in Printers."
- **Name**, the one field: rename it here, with the same rules as a printer's name. The other
  printer connectors' names are compared, so "Another printer connector of this Onshape group is
  named Shop." refuses a name already used.
- **Moving this printer connector to another computer**, a link to the steps on
  [Keep the printer connector running](run-the-printer-connector.md#moving-the-printer-connector-to-another-computer).

**Remove this printer connector** asks in place of the foot, naming its printers: "Remove the
printer connector Shop and its 2 printers? If it will not run again, delete it from that computer.
Its files hold their access codes." With no printers, the question is "Remove the printer
connector Shop? If it will not run again, delete it from that computer." A print going on one of
its printers keeps printing, and the question says so, as in "Sam Rivera's print on Shop H2S keeps
printing, but PenguinSlicer stops following it."

Removing a printer connector removes its printers from the Onshape group. The program itself stays
on its computer until someone deletes it there, and PenguinSlicer no longer accepts it. Delete it
when it will not run again, because its files still hold the printers' access codes.

## Add a printer connector

**Add a printer connector** pairs a new printer connector with the Onshape group. The screen's line
reads, for example, "A new printer connector for Quillmont Makers", then two steps:

1. "On a computer on the same network as the printer, run the printer connector." The link
   **How to run it** opens the steps in [Set up a printer](set-up-a-printer.md#run-the-printer-connector-the-first-time).
2. "Type the code the printer connector shows." The printer connector shows a pairing code in its
   window when it starts and is not yet paired.

Type the code into **Code**, a name into **Name for this printer connector** (such as Shop, or the
room it serves), and press **Pair**.

The printer connector offers its code to PenguinSlicer when it starts and every few seconds after,
so the pairing may take a few seconds after you press Pair. A code is good for 15 minutes; the
printer connector shows a new one when it runs out. When it worked: "The printer connector Shop is
paired. Add its printers next."

What can go wrong:

- "No printer connector is showing that code right now." with "Check the code and try again in a
  moment." The code was mistyped, has run out, or the printer connector has stopped. Look at its
  window for the code it shows now.
- "Another printer connector of this Onshape group is named Shop." with "Choose another name."
- "This Onshape group already has 20 printer connectors." with "Remove one before pairing another."

## Add a printer

**Add a printer** adds a printer to one printer connector. Each printer connector's row in the list
has its own button for it, naming the printer connector, and the screen's line reads, for example,
"A new printer on Shop".

Before the fields, the screen says "PenguinSlicer reaches a printer only when LAN Only Mode and
Developer Mode are both on." Two links help: **What this changes on
the printer** and **Where to find these on the printer's screen**, which open
[Printer models and nozzles](printer-models.md).

The fields:

- **Name**: the printer's name in the Onshape group, 1 to 40 characters.
- **Serial number**: "A serial number has 8 to 32 letters and digits." Copy it from the printer's
  screen.
- **IP address**: the printer's address on its network, from the printer's screen.
- **Access code**: from the printer's screen.

Press **Add printer**. What you typed stays in your tab's memory only, and goes to the printer
connector, which connects to the printer to check it. That can take a while: the screen says, for
example, "Shop is connecting to the printer." and keeps following the addition for up to 10 minutes,
sending it again if it went missing.

When it worked: "Bench H2S is added. Everyone in Quillmont Makers can now send to it." A
printer that reports its nozzle adds, for example, "It reports a 0.6 mm High Flow nozzle, now in its
list of nozzles. Add its other nozzles on its screen." A printer of a model PenguinSlicer cannot
send to, or has not printed on, is still added, with that model's line after the word added (see
[Printer models](printers-section.md#printer-models-on-these-screens)).

When it did not work, the screen says what happened and what to do:

- "The printer rejected the access code." with "Check the access code on the printer's screen, then
  press Add printer again."
- "Nothing answered at that IP address within 15 seconds." with "Check the IP address on the
  printer's screen, and that the printer is on."
- "The printer at that IP address has another serial number." with "Check the serial number and the
  IP address on the printer's screen." The printer connector reads the serial number from the
  printer before it sends the access code, so a mistyped address never gives your access code to
  another printer.
- "The printer answered, but the printer connector could not connect to it." with "Check that LAN
  Only Mode and Developer Mode are on."
- "The printer connector Shop already has this printer, as Shop H2S."
- "The printer connector Shop did not finish adding Bench H2S within 10 minutes." with "Press Add
  printer again."
- "Alex Chen removed Bench H2S before it was added." with "Add it again to send to it."
- "The printer connector Shop is offline." with "Start it, then press Add printer again."
- "The printer connector Shop already serves 10 printers." with "Remove one before adding another."
- "That is not an access code." or "That is not an IP address." for a value of the wrong form, each
  with a step that says where the printer shows it.
- A name or serial number that breaks its rule, with the rule's sentence.

## For download

![For download with one printer type](picture:for-download)

**For download** lists printer types your Onshape group slices for without PenguinSlicer sending to
them, such as Bambu Lab X1 Carbon, 0.4 mm standard nozzle. Use it for a printer PenguinSlicer cannot
send to yet, such as a Bambu Lab P2S, or for a printer on another network that you print to some
other way. On the Settings step these printer types appear in the printer menu under For download;
when you choose one, the Send step offers Download only.

With none listed: "None. Add a printer type to slice for a printer PenguinSlicer does not send to."

An entry can carry a line from PenguinSlicer's catalog:

- "No longer offered. It still slices." The catalog no longer offers this printer type to add, but
  the entry keeps working.
- "PenguinSlicer can no longer slice for this printer type. Remove it and add another." (in amber)

**Remove** on an entry asks in its row: "Remove Bambu Lab X1 Carbon from For download?"

**Add a printer type for download** is a task: "A printer type to slice for and download, for
Quillmont Makers". Choose a **Model**, a **Nozzle** size and, where the size comes in both, a
**Flow**, then press **Add**. It starts on the first model not yet listed, with its 0.4 mm nozzle
where it has one, standard before High Flow. Each model can be listed once:
"Bambu Lab X1 Carbon is already under For download." Once every model PenguinSlicer offers is
listed, the task is off with "For download already holds every printer type PenguinSlicer offers."

When it worked, a green line says, for example, "Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle
under For download."

## Removing

Every removal asks first, in place of the foot or in the row, and names what goes:

| What | The question | What else happens |
|---|---|---|
| A printer | "Remove Shop H2S? Nobody in Quillmont Makers can send to it until it is added again." | A print going on it keeps printing; PenguinSlicer stops following it. The printer connector forgets its access code. |
| A printer connector | "Remove the printer connector Shop and its 2 printers? If it will not run again, delete it from that computer. Its files hold their access codes." | Its printers go with it. Prints on them keep printing. |
| A printer type for download | "Remove Bambu Lab X1 Carbon from For download?" | Parts already sliced for it can still be downloaded until their sliced files expire. |
| A nozzle | None: the row goes, and Save writes it | Off on the last nozzle. |

Removals are saved changes, so the History records each one with who made it. A printer or
printer connector removed by mistake is added again the same way it was added first.

## Printer models on these screens

PenguinSlicer reads each printer's model from the printer itself when it is added, and from then on
shows a line for any model that is not an ordinary one to send to:

| The line | What it means |
|---|---|
| "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." | The printer has not answered the question of its model yet. Sending is off until it does. |
| "PenguinSlicer cannot slice for a Bambu Lab H2C." | A model PenguinSlicer has no profile for at all, such as the H2C or the A2L. |
| "PenguinSlicer does not slice for a Bambu Lab X1 Carbon yet." | A model PenguinSlicer knows, on a printer whose listed nozzles it has no profile for. |
| "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." | A Bambu Lab H2D, H2D Pro or X2D. |
| "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." | PenguinSlicer slices for the model, but does not send to it yet. |
| "PenguinSlicer has not printed on a Bambu Lab X1 Carbon yet. Watch the printer's own screen during its first prints." | PenguinSlicer sends to the model, on what is believed about it. |

[Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to) gives each
model's standing and why.

## Limits

- A printer connector serves at most 10 printers.
- An Onshape group pairs at most 20 printer connectors.
- A printer lists at least 1 and at most 8 nozzles.
- A name of a printer or a printer connector has 1 to 40 characters.
- A serial number has 8 to 32 letters and digits.
- A pairing code is good for 15 minutes.

Every figure PenguinSlicer holds to is on [Limits and figures](limits.md).
