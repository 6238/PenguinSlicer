# Set up a printer

Set up a Bambu Lab printer or a Prusa here so that everyone in your
[Onshape group](glossary.md#onshape-group) can send prints to it from PenguinSlicer. Anyone in
the Onshape group can do it, and each printer needs it once. At the end, PenguinSlicer lists the
printer with the word Free, and the next page prints on it.

The example on this page and the next is Sam Rivera of the Onshape group Quillmont Makers, who
sets up a Bambu Lab H2S in the workshop and names it Shop H2S. For a Prusa you follow the
same page. Two parts differ, getting the printer ready and adding it, and each has its own steps
for a Prusa.

Why there is a setup at all: these printers take commands only from their own network, and
PenguinSlicer runs on a server on the internet. So a small program, the
[printer connector](glossary.md#printer-connector), runs on a computer on the same network as
the printer. It fetches each print from PenguinSlicer, passes it to the printer, and reports
back what the printer is doing. Setting up a printer means getting the printer ready, starting
the printer connector, and telling PenguinSlicer about both. Sam names the printer connector
Shop, after the room, so on these pages Shop is the printer connector and Shop H2S the printer.

## What you need

- A printer PenguinSlicer sends to: a Bambu Lab H2S, one of Bambu Lab's X1, P1 and A1 families,
  or a Prusa: the MK3S+ with [PrusaLink](glossary.md#prusalink), or an MK3.5, MK4, MK4S, MINI+, XL,
  CORE One or CORE One L. PenguinSlicer slices for the P2S but does not send to it yet;
  the last section of this page says what to do with one. Printers with two nozzles, such as
  the H2D, are not offered.
  [Which models PenguinSlicer sends to](printer-models.md#which-models-penguinslicer-sends-to)
  lists every model.
- A Windows computer or a Mac on the same network as the printer, which stays on. The printer
  connector runs in a window on that computer, and only while the computer is on and awake and
  that window stays open. One printer connector serves up to 10 printers on its network, so you
  usually need only one. A Linux computer works too:
  [On Linux](printer-connector.md#on-linux) has its line.
- For a Bambu Lab printer, its [serial number](glossary.md#serial-number), IP address and
  [access code](glossary.md#access-code). The access code is a password the printer shows for
  programs on its network. You read all three on the printer's touchscreen in the next
  section.
- For a Prusa, its IP address, and the username and password of its PrusaLink. The next
  section says where to find them.
- Someone at that computer and someone signed in to PenguinSlicer. They can be the same person,
  or two people on the phone.
- About a quarter of an hour for the whole setup.

## Get the printer ready

Follow the part for your printer. The Prusas come after the Bambu Lab printers.

### A Bambu Lab printer

PenguinSlicer reaches a Bambu Lab printer only when two settings on the printer's touchscreen are
both on:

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
turn LAN Only Mode off again in the same place, but PenguinSlicer then cannot reach the
printer. [What this changes on the printer](printer-models.md#what-this-changes-on-the-printer)
has the details.

On an H2S:

1. On the printer's touchscreen, open Settings, then the page LAN Only.
2. On that page, switch on LAN Only Mode. The printer warns that this ends its connection to
   Bambu Lab's cloud and its phone app.
3. On the same page, switch on Developer Mode.
4. On the same page, write down the access code and the IP address.
5. On the page Device and Serial Number, write down the serial number.

The page LAN Only now shows both switches on.

If you want to see the inside of the printer from PenguinSlicer, also switch on
[LAN Only Liveview](glossary.md#lan-only-liveview) on the touchscreen. It is not needed for printing.
With it on, everyone in your Onshape group can take a picture with the printer's camera
([The camera](printer-status.md#the-camera)).

The menus differ on other models, and printers of the P1 and A1 families print only from a
microSD card, which must be in the printer.
[Turning the two modes on](printer-models.md#turning-the-two-modes-on) gives the steps for each
family.

### A Prusa MK3S+

PenguinSlicer reaches a Prusa through PrusaLink, Prusa's own program for printing over the
network. On an MK3S+ it runs on a Raspberry Pi, a small computer attached to the printer. If your
printer does not have PrusaLink yet, set it up first with Prusa's instructions, and finish its
first setup in a browser. You need PrusaLink 0.7 or later.

Nothing has to be switched on for PenguinSlicer. You need three values:

1. Find the IP address on the printer's own screen. Leave the printer idle for half a minute, and
   the screen shows it, four numbers with dots between them.
2. On a computer on the same network, open a browser, type that IP address where you type web
   addresses, and press Enter. The browser asks for a username and a password.
3. Type the username and the password of this PrusaLink. Whoever set up PrusaLink chose both then,
   on its page Credentials Setup.
4. When the PrusaLink page of the printer opens, write down the IP address, the username and the
   password. They are the three values PenguinSlicer asks for.

If your browser signs you in without asking, it has saved both: look in its saved passwords.
PrusaLink's Settings page shows the username, under User, but never the password. There you can
also set a new password, if you know the current one. Anyone who uses the old password then needs
the new one.

An MK3S works too. PenguinSlicer calls it a Prusa MK3S+.
[What works on a Prusa and what does not](printer-models.md#what-works-on-a-prusa-and-what-does-not) says
what PenguinSlicer does with it.

### A Prusa with its own PrusaLink

An MK3.5, MK4, MK4S, MINI+, XL, CORE One or CORE One L has PrusaLink inside it. You read all three values
on the printer's own screen:

1. Put a USB drive in the printer and leave it there. Every print sent to the printer is stored on it.
2. On the printer's screen, open Settings, then Network. Write down the IP address, four numbers with
   dots between them. If there is none, connect the printer to your network there first.
3. In the same menu, open PrusaLink. Check that it is enabled, and write down the user, which is `maker`,
   and the password.

[The Prusa MK3.5, MK4, MK4S, MINI+, XL, CORE One and CORE One L](printer-models.md#the-prusa-mk35-mk4-mk4s-mini-xl-core-one-and-core-one-l)
says what else to know about them.

## Run the printer connector the first time

You do this part on the computer that will run the printer connector. You copy a few lines, paste
them into a window and press Enter. They download the printer connector and start it. There is
nothing else to install.

### On Windows

1. Press the Windows key, type `PowerShell` and press Enter. A window opens in which you can type.
2. Copy these two lines. The first downloads the printer connector, and the second starts it:

   ```
   irm https://penguinslicer.popcornpenguins.com/connector/windows.exe -OutFile penguinslicer-connector.exe
   .\penguinslicer-connector.exe
   ```

3. Click in the PowerShell window, press Ctrl-V to paste them, and press Enter.
4. Wait for the pairing code. The download usually takes less than a minute.

Windows may ask whether the program may be reached from the network. You can press **Cancel**: the
printer connector works without it. If Windows shows another warning, see
[What your computer may say](printer-connector.md#what-your-computer-may-say).

### On a Mac

1. Press Command and the space bar together, type `Terminal` and press Return. A window opens in
   which you can type.
2. Copy these three lines. The first downloads the printer connector, the second lets your Mac run
   it, and the third starts it:

   ```
   curl -o penguinslicer-connector https://penguinslicer.popcornpenguins.com/connector/mac
   chmod +x penguinslicer-connector
   ./penguinslicer-connector
   ```

3. Click in the Terminal window, press Command-V to paste them, and press Return.
4. Wait for the pairing code. The download usually takes less than a minute.

macOS may ask whether Terminal may find devices on your local network. Press Allow: without
that, the printer connector cannot reach the printer. The question may come only later, when you
add the printer. If you refused it, or it never came and the printer does not answer, do this on
macOS 15 or later (an older macOS has no such setting):

1. Open System Settings, then Privacy & Security, then Local Network.
2. Turn on the switch for Terminal.
3. Quit Terminal, open it again, type `./penguinslicer-connector` and press Return. That starts
   the printer connector, and it keeps what you have set up.

### The pairing code

When the printer connector is ready, its window shows a pairing code of eight letters and digits.
You type it into PenguinSlicer in the next section, to link the two:

```
2026-12-15 10:14:02 Pairing code: B6MQ-DN77. Type it into PenguinSlicer, under Add a printer connector, within 15 minutes.
```

Leave this window open. You can make it small, but closing it stops the printer connector. If
the 15 minutes run out, it shows a new pairing code by itself.

If the window shows an error instead of a pairing code, check that the computer is connected to the
internet, then paste the lines again.

The printer connector is now in your home folder, the folder with your name that also holds
Documents and Downloads. Beside it is a folder named `printer-connector`, which holds its settings
and the printers' access codes and passwords, so leave that folder where it is. To start the printer connector
another time, open the same window and use only the last of the lines above.

## Add the printer connector

Now, in PenguinSlicer, on any computer:

![The Printers section with no printer connector](picture:printers-empty)

1. At the top of the panel, press the gear after the help icon. The
   [configuration area](glossary.md#configuration-area) opens over the panel.
2. In the bar at its top, choose whose printer it is to be. Sam chooses Quillmont Makers, so that
   everyone there can send to it. Without a printer yet, the bar starts on
   [Only me](glossary.md#only-me): leave it there for a printer that only you use. If you belong to no Onshape group, there is nothing to
   choose.
3. In the list of sections, choose **Printers**. In a narrow panel, open the list from the menu
   at the top of the configuration area. With nothing set up, the section says "No printer
   connector is paired yet."
4. Choose **Add a printer connector**. The screen names the configuration it goes into, and says where
   the printer connector runs, with a link, **How to run it**, to the steps above.
5. Under **Code**, type the pairing code the printer connector shows. Capitals or small letters
   both work, with or without the hyphen.
6. Under **Name for this printer connector**, type a name people will know it by, such as the
   room it is in. Sam types Shop.
7. Press **Pair**.

![Add a printer connector](picture:pair-task)

The panel then says "The printer connector Shop is paired. Add its printers next.", and the
printer connector's window shows a new line:

```
2026-12-15 10:16:40 The printer connector is paired with PenguinSlicer as Shop.
```

If the panel says "No printer connector is showing that code right now." with "Check the code
and try again in a moment.", look at the pairing code again. Every wrong pairing code gets this
same answer, whether it was mistyped, ran out, or was already used. If you are sure of it, wait
ten seconds and type it again: the printer connector offers its pairing code to PenguinSlicer
every six seconds, and a pairing code typed in between waits for the next offer.

PenguinSlicer keeps the pairing. Switching that computer off and on again needs no new pairing,
only starting the printer connector again.

## Add the printer

1. In the **Printers** section, choose the line Add a printer
   to Shop. The screen **Add a printer** opens.
2. Under **Kind of printer**, choose Bambu Lab, which is chosen already, or Prusa and then
   your printer's model under **Model**.
3. Under **Name**, type how people will know the printer. Sam types Shop H2S.
4. Type what you wrote down. For a Bambu Lab printer, that is its **Serial number**,
   **IP address** and **Access code**. For a Prusa, it is the **IP address**, **Username** and
   **Password** of its PrusaLink.
5. Press **Add printer**.

![Add a printer, its fields filled](picture:add-printer-task)

The panel then says "Shop is connecting to the printer.", Shop being the printer connector. The
printer connector checks that the printer at that IP address has that serial number and accepts
that access code, or that PrusaLink answers there and accepts that username and password. This
usually takes a few seconds. PenguinSlicer passes the access code or the password to the printer
connector and does not keep it; only the computer running the printer connector holds it.

If all is well, the panel says "Shop H2S is added. Everyone in Quillmont Makers can now send to
it." It also names the nozzle the printer reports, with its size and its flow: standard, or
[High Flow](glossary.md#high-flow), the faster nozzles some printers take. For Shop
H2S it says "It reports a 0.6 mm High Flow nozzle, now in its list of nozzles. Add its other
nozzles on its screen." Its screen there means the printer's screen in the configuration area,
which the next section opens, not the printer's touchscreen. For a Prusa MK4S, CORE One or CORE One L it
says instead "PrusaLink does not say whether its nozzle is High Flow. If it is, choose Shop MK4S here and
add that nozzle."

If a Prusa says that it is another model than the one you chose, the panel adds, for example, "The printer
says that it is a Prusa MK4." When the printer is right, remove it and add it again under that model.

If the printer could not be added, the panel says what the printer connector found, and what you
typed stays in the form, so you can correct one field and press **Add printer** again. The
answers you are most likely to meet:

- "The printer rejected the access code." Read it again on the printer's touchscreen. It
  changes if someone changes it there.
- "Nothing answered at that IP address within 15 seconds." Check the IP address on the printer's
  touchscreen, and that the printer is on and on the same network. On a Mac, also check the
  Local Network permission described above.
- "The printer answered, but the printer connector could not connect to it." Check that LAN
  Only Mode and Developer Mode are both on.

And for a Prusa:

- "PrusaLink rejected the username or the password." Type the ones that open the PrusaLink page of
  the printer in a browser, or the ones its own screen shows.
- "What answered at that IP address is not PrusaLink." Another device has that IP address. Read it
  again on the printer's own screen.
- "PrusaLink answered, but it has not reached its printer." The Raspberry Pi is on, but the printer
  is off or its cable to the Raspberry Pi is loose.

[Add a printer](printers-section.md#add-a-printer) lists every answer.

### If the printer connector cannot add a Prusa yet

A printer connector that was started before PenguinSlicer could send to a Prusa may not be able to
add one. When you choose a Prusa, the panel then shows no fields and says what to do instead. A
printer connector that can add an MK3S+ may still be too old for the other models, and the message then
names the model you chose:

- To restart it on its computer, for example "Shop cannot add a Prusa printer yet. Restart it on its
  computer: it then brings itself up to date." Press Ctrl-C in its window, then start it again
  with the last of the lines above. The fields appear by themselves once it is back.
- To wait, for example "Shop cannot add a Prusa printer yet. The printer connector for a Mac that can
  add one is not out yet, so a restart does not help. Look here again later."

[When the printer connector cannot add a Prusa](printers-section.md#when-the-printer-connector-cannot-add-a-prusa)
has every form of the message.

Bambu Lab printers go on working through it meanwhile. If another printer connector of the same
configuration can add the Prusa, the panel offers it. It must be on the same network as the printer.

## The nozzles

A Prusa reports the size of its nozzle, and PenguinSlicer lists it as a standard nozzle. If that is the
only nozzle you use on it, go on to the next section.

PenguinSlicer slices for one nozzle at a time: the nozzle you choose on the Settings step. A
print sliced for a 0.6 mm nozzle comes out wrong from a 0.4 mm one, so before it sends,
PenguinSlicer compares the nozzle you chose with the nozzle the printer reports. For that, each
printer has a list of the nozzles you fit to it, on the printer's screen in the configuration
area.

1. In the **Printers** section, choose Shop H2S. Its screen in PenguinSlicer opens and asks the
   printer connector for the printer's serial number, IP address and access code. These show
   only on this screen and only while the printer connector is running, since PenguinSlicer
   itself does not keep the access code.
2. Under **Nozzles for this printer**, find the nozzle the printer reported when it was added.
3. Press **Add a nozzle** for each other nozzle you fit to this printer, and choose its **Size**
   and **Flow**.
4. Press **Save**.

![Shop H2S's screen in the configuration area, with its values and its nozzles](picture:printer-screen)

A green line then names each nozzle you added, such as "Added a 0.4 mm standard nozzle to Shop
H2S."

A printer holds up to eight nozzles. One limit to know before you add a 0.8 mm nozzle to an
H2S: every built-in profile, meaning the profiles PenguinSlicer ships, fails at the Preview step
on that nozzle, because Orca Slicer refuses their supports at that size. To print with it, set the
**Supports** menu on the Settings step to Off. [Nozzle sizes and flows](printer-models.md#nozzle-sizes-and-flows) says which
sizes PenguinSlicer slices for on each model.

## When the setup is done

In the **Printers** section, Shop H2S is listed with its model, the word Free and how many nozzles it
has, and below it the printer connector Shop is listed as Online. The picture shows a second printer as well, Lab P1S,
added the same way. At the top of the panel, the
[printer-status icon](glossary.md#printer-status-icon) shows **Free** in place of
**No printer**, and everyone in Quillmont Makers sees the same.

![The Printers section with the printer connector Shop and its two printers](picture:printers-rows)

Close the configuration area with **Close** at the right end of its top line. Your first print
goes through the five steps, and the next page follows Sam through them.

Three things to remember from here:

- The printer connector must keep running. After the computer restarts, someone must start it
  again, unless you set the computer to start it by itself. Page 5 says how to do both, and what
  to do when PenguinSlicer says it is offline.
- To add another printer on the same network, choose Add a printer to Shop again. A printer on
  another network needs its own printer connector there, added the same way.
- For a printer PenguinSlicer slices for but does not send to, such as a P2S, add a
  [printer type](glossary.md#printer-type) instead, with the nozzle to slice for. In the **Printers** section, under **For download**, choose
  **Add a printer type for download**. Choose the **Model**, such as Bambu Lab P2S, its
  **Nozzle** and, where the size has both, its **Flow**, then press **Add**. The printer type
  then appears in the Printer menu on the Settings step, marked For download, and you print its files by
  downloading them.
