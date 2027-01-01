# Choosing a printer: design

Written Fri 2027-01-01. How it is built is in
[the plan](../plans/2027-01-01-printer-choice-plan.md).

## In short

A person with a file open thinks "I want to print this at home", "at the shop" or "at school". PenguinSlicer
therefore shows **every printer the person can use, in every document**, and the person picks one. Where the file is
stored has no influence. Filaments and profiles follow the printer.

## Three words

- An **Onshape group** is a company or a classroom at Onshape.
- A **configuration** is a set of printers, filaments and profiles that the same people use. Each Onshape group has
  one. Each person also has one of their own, called **Only me**.
- The **printer connector** is the program on a computer on the same network as the printers. One printer connector can serve several
  printers.

## The Settings step

![The Settings step with the Printer menu open](2027-01-01-printer-choice-design/1-printer-menu.png)

- **Printer comes first,** then Nozzle, Filament and Profile. Each field depends only on the fields above it, so
  nothing above the field a person clicks ever changes.
- **The Printer menu lists all the person's printers,** under the name of the configuration each belongs to. A person
  with one configuration sees no such headings.
- **The gear is on the top line,** between the help icon and the printer widget. The line "Config: Popcorn Penguins" is
  not there. The three summary lines are on every step.
- **The printer widget** counts all the person's printers, and its list has the same headings as the Printer menu.

New parts start on the printer the person last printed to, whichever file is open and whichever computer they use. For
someone who has never printed, it is the first printer that is connected.

### After choosing another printer

![The Settings step after choosing the printer Home P1P](2027-01-01-printer-choice-design/2-printer-changed.png)

The parts stay. They are laid out and sliced again when the new printer needs it.

The Filament and Profile menus now offer the new printer's configuration. A filament or profile with the same name
stays chosen. When there is none, PenguinSlicer picks one and a line says so, as in the picture. The open Filament and
Profile menus carry the configuration's name as a heading, for a person with more than one.

## The Send step

![The Send step after choosing a printer that cannot take the sliced parts as they are](2027-01-01-printer-choice-design/3-send.png)

The Send step has the same Printer menu. When the sliced parts suit the new printer, they go to it as they are. When
something has to change first, a line says what, with a button to change it and a button to go back. If the parts
have to be sliced again and the new printer's configuration lacks the filament or profile, the line says so and sends the
person to the Settings step to choose.

### When the chosen printer is busy

![The Send step with the chosen printer printing and another one free](2027-01-01-printer-choice-design/4-send-free-printer.png)

When the chosen printer is printing, PenguinSlicer looks through **all the printers the person can use**, in every
configuration, for one that is free and can print the sliced parts as they are. It names that printer, with a button to
choose it. Such a printer is of the same type and has the same nozzle.

## The configuration screen

![The configuration screen with the menu in the blue bar open](2027-01-01-printer-choice-design/5-configuration-menu.png)

The screen looks as it does today: blue bar, list at the left, Close. **The name in the blue bar is a menu** of the
person's configurations. The screen opens on the configuration of the printer in use. Choosing another one here shows
and edits it, and does not change the printer for the open parts. The History belongs to the configuration shown.

In a narrow panel the blue bar also holds the menu that stands in for the list at the left:

![The configuration screen in a narrow panel](2027-01-01-printer-choice-design/6-configuration-narrow.png)

A person in no Onshape group has only "Only me", so the name is plain text:

![The configuration screen of a person in no Onshape group](2027-01-01-printer-choice-design/7-one-configuration.png)

## Adding a printer

![Add a printer connector, for the configuration Popcorn Penguins](2027-01-01-printer-choice-design/8-add-connector.png)

A new printer connector goes into **the configuration named in the blue bar**, and the screen says which one that is.
To add a printer for oneself, a person first chooses "Only me" in the blue bar. Every printer added to a printer
connector belongs to the same configuration as the printer connector.

A person who has no printer yet finds the configuration screen open on "Only me".

## Moving a printer connector to another configuration

![A printer connector's screen with Popcorn Penguins chosen as its configuration](2027-01-01-printer-choice-design/9-move-connector.png)

The printer connector's screen has the field "Configuration". Choosing another one moves the printer connector and all
its printers there, and they take that configuration's filaments and profiles. The line in the picture appears only once
another configuration is chosen. Anyone who can use the printers can move them, as anyone who can use them can remove
them today. Both Histories record it.

Nobody has to do anything at the printer connector's computer
([how, in the plan](../plans/2027-01-01-printer-choice-plan.md#moving-a-running-printer-connector)). If that proves
impossible, the person pairs the printer connector again after moving it.

## Who belongs to an Onshape group

PenguinSlicer reads a person's Onshape groups from Onshape when they sign in, and again when **30 days** have passed
since the last time. Someone who joins an Onshape group sees its printers after 30 days at most, or at once by signing
out and in again in a browser tab.

Each reading is one request to Onshape: about 20 a month for 20 people.

## What changes from today

| Part | Today | Change |
|---|---|---|
| Printers shown | One Onshape group's, chosen by the open document | All the person's |
| Filaments and profiles | One Onshape group's, for as long as the page is open | Those of the chosen printer's configuration |
| Changing Onshape group | A menu in a browser tab, none inside Onshape; it clears the parts | No such menu |
| "Only me" | Only for people in no Onshape group | For everyone |
| Adding a printer connector | Goes to the Onshape group in use | Goes to the configuration named in the blue bar |
| Moving a printer connector to another configuration | Remove and add again | On the printer connector's screen |
| Free printer suggested at the Send step | One of the same Onshape group | Any the person can use |
| Onshape groups | Read at sign-in | Read again after 30 days |
| Last printer used | Kept in each browser, for each Onshape group | Kept on the server, for the person |

Printers, filaments and profiles that exist now stay in the configuration they are in, and show up at once.

The user documentation changes with the build: the Settings and Send steps, the configuration screen, setting up a
printer and the pictures. The instructions for getting a printer ready stay as they are. The privacy page
gains a line on the last printer used.

## The riskiest parts, first

1. **Filaments and profiles that change while the page is open.** Many screens assume one set for the whole visit.
2. **Moving a printer connector without touching its computer.** It is the one part that depends on programs already
   running on people's computers.
3. **People with a page open when the release goes out.** The page they have must keep working until it reloads.

## Left as it is

- Two people who each add the same printer, in two configurations, see it twice.
- A printer type used only for downloads stays in the Printer menu, under the configuration it was added to.
