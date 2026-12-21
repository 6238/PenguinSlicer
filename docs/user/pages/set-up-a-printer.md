# Set up a printer

This page sets up a Bambu Lab printer so that everyone in your
[Onshape group](glossary.md#onshape-group) can send prints to it from PenguinSlicer. It is done
once per printer, by anyone in the Onshape group. When you finish, the printer is listed in
PenguinSlicer with the word Free, and the next page prints on it.

The example on this page and the next is Sam Rivera of the Onshape group Quillmont Makers, who
sets up the printer Shop H2S, a Bambu Lab H2S in the workshop.

Why there is a setup at all: a Bambu Lab printer takes commands only from its own network, and
PenguinSlicer runs on a server on the internet. So a small program, the
[printer connector](glossary.md#printer-connector), runs on a computer on the same network as
the printer. It fetches each print from PenguinSlicer, passes it to the printer, and reports
back what the printer is doing. Setting up a printer means getting the printer ready, starting
the printer connector, and telling PenguinSlicer about both.

## What you need

- A Bambu Lab printer PenguinSlicer sends to. The H2S is the model PenguinSlicer has printed on.
  It also sends to the X1, P1 and A1 families, but on what is believed of them: nobody has yet
  printed on one through PenguinSlicer, so watch the printer's own screen during the first
  prints. The P2S is sliced for but not sent to yet: you can add it as a
  [printer type](glossary.md#printer-type) for download and print the file another way.
  Printers with two nozzles, such as the H2D, are not offered.
  [Printer models and nozzles](printer-models.md#which-models-penguinslicer-sends-to) gives
  each model's standing.
- A computer on the same network as the printer, which stays on. Windows, macOS or Linux all
  work. The printer connector runs only while that computer is on and awake and its window is
  open. One printer connector serves up to 10 printers on its network, so you usually need only
  one.
- The printer's [serial number](glossary.md#serial-number), IP address and
  [access code](glossary.md#access-code), which you read from the printer's own screen in the
  next section. The access code is a password the printer shows for programs on its network.
- Someone at that computer and someone signed in to PenguinSlicer. They can be the same person,
  or two people on the phone.
- About a quarter of an hour. The printer connector shows a pairing code, which you type into
  PenguinSlicer to link the two, and the code is good for 15 minutes.

## Get the printer ready

PenguinSlicer reaches a printer only when two settings on the printer's screen are both on:

- [LAN Only Mode](glossary.md#lan-only-mode): the printer works on its own network only,
  without Bambu Lab's cloud.
- [Developer Mode](glossary.md#developer-mode): the printer takes commands from programs on its
  network that are not Bambu Lab's own.

Both are needed because of a change Bambu Lab made to its firmware in January 2025: since then,
a Bambu Lab printer takes another program's commands only with both modes on.

Before you turn them on, know what they change for everyone who uses the printer, not only
through PenguinSlicer. The printer stops connecting to Bambu Lab's cloud, so the Bambu Handy app
and printing over the internet from Bambu Studio stop working for it. It no longer updates its
firmware by itself. And Bambu Lab says it gives no customer support for Developer Mode. You can
turn LAN Only Mode off again on the same screen, but PenguinSlicer then cannot reach the
printer. [What this changes on the printer](printer-models.md#what-this-changes-on-the-printer)
has the details.

On an H2S:

1. On the printer's screen, open Settings, then the page LAN Only.
2. On that page, switch on LAN Only Mode. The printer warns that this ends its connection to
   Bambu Lab's cloud and its phone app.
3. On the same page, switch on Developer Mode.
4. On the same page, write down the access code and the IP address.
5. On the page Device and Serial Number, write down the serial number.

When it worked, the page LAN Only shows both switches on.

The menus differ on other models, and printers of the P1 and A1 families print only from a
microSD card, which must be in the printer.
[Turning the two modes on](printer-models.md#turning-the-two-modes-on) gives the steps for each
family.

## Run the printer connector the first time

This part is done on the computer that will run the printer connector. The printer connector is
one file, `connector.py`, and it runs with uv, a small free program that runs Python programs
and fetches what they need. uv brings its own Python, so nothing else needs installing.

1. On that computer, open a terminal window: PowerShell on Windows (from the Start menu),
   Terminal on macOS (in Applications, then Utilities).
2. Install uv by typing the line for your computer and pressing Enter. On Windows:

   ```
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

   On macOS or Linux:

   ```
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   If uv is already installed, type `uv self update` instead. The printer connector needs uv
   0.8.14 or later.
3. Close the terminal window and open a new one, so that it finds uv.
4. Make a new folder for the printer connector, used for nothing else. Do not put it in a folder
   that is synced to a cloud, such as OneDrive, iCloud Drive, Dropbox or Google Drive: the
   printer connector keeps its settings beside its file, and they hold the printers' access
   codes.
5. In the terminal window, go to that folder: type `cd`, a space and the folder's path, then
   press Enter.
6. Download the printer connector into that folder. On Windows, open
   https://penguinslicer.popcornpenguins.com/connector.py in the browser and save the file into
   the folder. On macOS or Linux, type this line and press Enter:

   ```
   curl -fLo connector.py https://penguinslicer.popcornpenguins.com/connector.py && chmod +x connector.py
   ```

7. Start the printer connector: type `uv run connector.py run` on Windows, or
   `./connector.py run` on macOS or Linux, and press Enter.

The first start takes a little longer, while it fetches what it needs. It asks you nothing.
When it is ready, the window shows a line with a pairing code of eight letters and digits,
like this:

```
2026-12-15 10:14:02 Pairing code: B6MQ-DN77. Type it into PenguinSlicer, under Add a printer connector, within 15 minutes.
```

Leave this window open. You can make it small, but closing it stops the printer connector. If
the 15 minutes run out, it shows a new code by itself.

The file already knows which PenguinSlicer it came from, so you never type an address into it.
If the browser saved the file under another name, such as `connector (1).py`, use that name in
the command.

## Add the printer connector

Now, in PenguinSlicer, on any computer:

![The Printers section with no printer connector](picture:printers-empty)

1. At the top of the panel, press the gear after the configuration's name. The
   [configuration area](glossary.md#configuration-area) opens over the panel.
2. In its list of sections, choose **Printers**. In a panel narrower than 480 pixels, the list
   is a menu you open from the band at the top. With nothing set up, the section says "No
   printer connector is paired yet."
3. Choose **Add a printer connector**. The screen says where the printer connector runs, with
   a link, **How to run it**, to the steps above.
4. Under **Code**, type the code the printer connector shows. Capitals or small letters both
   work, with or without the hyphen.
5. Under **Name for this printer connector**, type a name people will know it by, such as the
   room it is in. Sam types Shop.
6. Press **Pair**.

![Add a printer connector](picture:pair-task)

When it worked, the panel says "The printer connector Shop is paired. Add its printers next.",
and the printer connector's window shows a new line:

```
2026-12-15 10:16:40 The printer connector is paired with PenguinSlicer as Shop.
```

If the panel says "No printer connector is showing that code right now." with "Check the code
and try again in a moment.", look at the code again. Every wrong code gets this same answer,
whether it was mistyped, ran out, or was already used. If you are sure of the code, wait ten
seconds and type it again: the printer connector offers its code to PenguinSlicer every six
seconds, and a code typed in between waits for the next offer.

A pairing is kept: switching that computer off and on again needs no new pairing, only starting
the printer connector again.

## Add the printer

1. In the **Printers** section, under Shop, choose the line Add a printer to Shop. The screen
   **Add a printer** opens.
2. Under **Name**, type how people will know the printer. Sam types Shop H2S.
3. Under **Serial number**, **IP address** and **Access code**, type what you wrote down from
   the printer's screen.
4. Press **Add printer**.

![Add a printer, its fields filled](picture:add-printer-task)

The panel then says "Shop is connecting to the printer." The printer connector checks that the
printer at that IP address has that serial number and accepts that access code. This usually
takes a few seconds. PenguinSlicer passes the access code to the printer connector and does not
keep it; only the computer running the printer connector holds it.

When it worked, the panel says "Shop H2S is added. Everyone in Quillmont Makers can now send to
it." It also names the nozzle the printer reports, with its size and its flow: standard, or
[High Flow](glossary.md#high-flow), the faster nozzles some Bambu Lab printers take. For Shop
H2S it says "It reports a 0.6 mm High Flow nozzle, now in its list of nozzles. Add its other
nozzles on its screen." For a model PenguinSlicer has not
printed on yet, a line adds "PenguinSlicer has not printed on a Bambu Lab P1S yet. Watch the
printer's own screen during its first prints."

When it did not work, the panel says what the printer connector found, and what you typed stays
in the form so you can correct one field and press **Add printer** again. The answers you are
most likely to meet:

- "The printer rejected the access code." Read it again on the printer's screen. It changes if
  someone changes it there.
- "Nothing answered at that IP address within 15 seconds." Check the IP address on the
  printer's screen, and that the printer is on and on the same network.
- "The printer answered, but the printer connector could not connect to it." Check that LAN
  Only Mode and Developer Mode are both on.

[Add a printer](printers-section.md#add-a-printer) lists every answer. Adding a printer this way
has so far been tried only against a simulated printer, not a real one, so if what you see
differs from this page, the message on the screen is the one to follow.

## The nozzles

PenguinSlicer slices for one nozzle at a time: the nozzle you choose on the Settings step. A
print sliced for a 0.6 mm nozzle comes out wrong from a 0.4 mm one, so before it sends,
PenguinSlicer compares the nozzle you chose with the nozzle the printer reports. For that, each
printer has a list of the nozzles you fit to it.

1. In the **Printers** section, choose Shop H2S. Its screen opens and asks Shop for the
   printer's serial number, IP address and access code. These show only on this screen and only
   while the printer connector is running, since PenguinSlicer itself does not keep the access
   code.
2. Under **Nozzles for this printer**, find the nozzle the printer reported when it was added.
3. Press **Add a nozzle** for each other nozzle you fit to this printer, and choose its **Size**
   and **Flow**.
4. Press **Save**.

![The printer's screen with its values and its nozzles](picture:printer-screen)

When it worked, a green line names each nozzle you added, such as "Added a 0.4 mm standard
nozzle to Shop H2S."

A printer holds up to eight nozzles. One known limit: on the H2S's 0.8 mm nozzle, every
built-in profile fails at the Preview step, because Orca Slicer refuses their supports at that
size. To print with that nozzle, use a profile with supports off.
[Nozzle sizes and flows](printer-models.md#nozzle-sizes-and-flows) says which sizes
PenguinSlicer slices for on each model.

## The first send

The setup is done. In the **Printers** section, Shop is listed as Online with Shop H2S under it,
showing its model, the word Free and how many nozzles it has. At the top of the panel, the
[printer-status icon](glossary.md#printer-status-icon) shows **Free** in place of
**No printer**, and everyone in Quillmont Makers sees the same.

![The Printers section with Shop and its two printers](picture:printers-rows)

Close the configuration area with **Close** at the right end of its band. The first print goes
through the five steps, and the next page follows Sam through them. On the Send step, Shop H2S is
the printer chosen, and the button reads Send to Shop H2S.

Two things to remember from here:

- The printer connector must keep running. After the computer restarts, someone must start it
  again; page 5 says how, and what to do when PenguinSlicer says it is offline.
- To add another printer on the same network, choose Add a printer to Shop again. A printer on
  another network needs its own printer connector there, added the same way.
