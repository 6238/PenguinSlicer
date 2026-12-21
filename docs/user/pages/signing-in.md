# Signing in, signing out and your Onshape group

PenguinSlicer has no accounts or passwords of its own. You sign in with your Onshape account, and
PenguinSlicer reads who you are and which Onshape companies and classrooms you belong to. Each of
those is an [Onshape group](glossary.md#onshape-group): the people who share one configuration (the
filaments, profiles and printers PenguinSlicer offers) and its printers.

This page covers everything about signing in: how it works in a browser tab and in Onshape's right
panel, what you see when it fails, signing out, what your browser keeps, and how PenguinSlicer
picks an Onshape group when you belong to more than one.

## Signing in with Onshape in a tab

You can open PenguinSlicer at its address in a Chrome tab. The first time, PenguinSlicer sends the
tab to Onshape and Onshape asks you to allow PenguinSlicer to read three things: your name, the
companies and classrooms you belong to, and your documents. PenguinSlicer never asks to change
anything in Onshape. Once you allow it, Onshape sends the tab back and the wizard opens on its
first step, the Parts step. The wizard is PenguinSlicer's page itself: five steps (Parts, Settings,
Layout, Preview and Send) that take your parts from Onshape to a printer.

After that you are not asked again while you use PenguinSlicer at least once every 30 days in that
browser. Each visit extends the sign-in by another 30 days.

If your sign-in runs out while a page is open, the page makes the same trip to Onshape by itself.
It waits for a quiet moment first (no mouse button held down, no menu or question open, nothing
being typed), so it never takes you away in the middle of dragging a part. It comes back to the
same step with your parts, layout and settings as they were, because those live in your browser,
not on PenguinSlicer's server.

### When the trip fails

You only read anything about signing in when the trip to Onshape fails. That happens when you are
signed out of Onshape and do not sign in there, when you refuse Onshape's request, or when Onshape
does not answer. The tab then shows a plain page with the line "PenguinSlicer could not sign you in
with Onshape.", then what went wrong, then "Your parts, layout and settings are kept in this
browser." It has one button, **Sign in with Onshape**, which makes the trip again.

What went wrong is one of these:

| You see | What it means | What to do |
|---|---|---|
| "You did not allow PenguinSlicer to read your account in your CAD program. It reads your name, the companies and classrooms you belong to, and your documents, and it never changes anything there." | You pressed the refuse button on Onshape's page. | "Sign in again, and allow PenguinSlicer when you are asked." |
| "Your sign-in could not be finished." | The trip came back without a sign-in PenguinSlicer could use. | "Sign in again." |
| "Your CAD program did not answer when PenguinSlicer asked who you are." | Onshape did not answer in time. | "Wait a moment, then sign in again." |
| "Too many sign-ins failed in the last minute." | PenguinSlicer stops asking Onshape for a minute after many failed sign-ins, from your network or from everyone at once. Onshape is not asked again during that minute. | "Wait a minute, then sign in again." |

These sentences say "your CAD program" rather than Onshape because PenguinSlicer's server writes
them, and the server cannot tell whether you are in Onshape's panel or a tab.

A failure of PenguinSlicer itself shows "Something went wrong inside PenguinSlicer." with "Tell
PenguinSlicer developers what you were doing when it happened." See
[Errors and warnings](errors.md#signing-in-and-onshape) for every message of this kind.

## In Onshape's panel: Connect

Inside Onshape's right panel PenguinSlicer cannot send the whole panel to Onshape and back. So the
first time you open the panel in a browser, it shows a plain page with the word PenguinSlicer and
one button, **Connect**.

1. In Onshape's right panel, press **Connect**.
2. A small window opens and makes the trip to Onshape. The first time, Onshape asks you to allow
   PenguinSlicer, as in a tab. Allow it.
3. The small window closes by itself.

When it worked, the panel shows the wizard on the Parts step. After that, opening the panel shows
the wizard straight away, and you see nothing about signing in. Inside the panel your sign-in lasts
as long as you stay signed in to Onshape.

If the browser blocks the small window, the panel says "Your browser blocked the sign-in
window." and "Allow pop-ups for Onshape (the icon at the right of the address bar) and press Connect
again." Chrome keeps that permission for the Onshape tab, not for PenguinSlicer.

If the small window closes without signing you in, the panel shows the same sentences as the
failed-trip page above, in place of the step, with **Connect** under them. If PenguinSlicer does
not answer once the window has closed, the panel says "PenguinSlicer did not answer." and "Wait a
moment, then press Connect again."

The page waits for the small window for as long as it stays open, since a first approval in
Onshape can take a while. It shows a failure only once the window has closed.

If your sign-in runs out while the panel is open, **Connect** appears in place of the step's
content. Press it, and once the small window closes signed in, the step comes back and PenguinSlicer
repeats what it was doing.

### A different person at the same computer

PenguinSlicer follows Onshape. When the person signed
in to Onshape is not the one PenguinSlicer has signed in, PenguinSlicer signs in again for the new
person. The parts kept in the browser belong to the person who made them, so when a different
person signs in, the previous person's stored parts are cleared. Nobody is shown another person's
work.

## Browsers

Chrome is the supported browser. Edge is tested and works. Firefox is not tested.

Safari is refused. Opening PenguinSlicer in Safari, in a tab or in Onshape's panel, shows a plain
page: "PenguinSlicer needs Chrome." and "It does not work in Safari. Open this address in Chrome;
Edge works too." Safari is refused rather than half supported because parts of the wizard cannot
be relied on there.

## Sign out

In a browser tab, a quiet **Sign out** link sits at the foot of every step, under the Back and Next
buttons. Inside Onshape's panel there is none, since there you stay signed in for as long as you
are signed in to Onshape.

Pressing **Sign out** ends your PenguinSlicer sign-in and shows a plain page: "You are signed out of
PenguinSlicer." with one button, **Sign in with Onshape**. Nothing on that page goes to Onshape by
itself, because the trip would sign you straight back in.

Signing out leaves your work in the browser. It is shown again only to you, the next time you sign
in there. Like any stored work, it is dropped after 12 hours without use, and it is cleared if a
different person signs in at that browser.

## What the browser keeps

Your work lives in your browser's storage, not on PenguinSlicer's server. This is a deliberate
choice: it means a restart of PenguinSlicer's servers, which happens several times a day when new
versions go out, never touches your work.

For each browser tab, the browser keeps:

- the parts, each exactly as it arrived, with its name and its units;
- the layout: where each instance sits and how it is turned (an
  [instance](glossary.md#instance) is one copy of a part placed for printing);
- the settings you chose: the filament, the profile and every change;
- which slice belongs to the parts, so a running slice can be found again;
- the step you are on;
- which printer the parts are for, and the nozzle chosen.

It also keeps a few small choices of yours: how STL files are read (inches or millimetres), the
Onshape group you chose in a tab, and the printer you last sent to in each Onshape group.

Some things follow from this:

- A refresh keeps your work. It has to: the page reloads itself after each new version of
  PenguinSlicer, and a reload that dropped your work would lose it several times a day.
- Each tab has its own work. A part added in one tab never appears in another. A new tab, or the
  panel opened again, takes up your most recent work in its Onshape group if it was used in the last
  12 hours and no other open tab holds it. Otherwise it starts empty.
- Work does not follow you to another computer or browser. Onshape's panel and a Chrome tab on the
  same computer also keep their storage apart.
- Work unused for 12 hours is dropped, unless an open tab is showing it. Remove all parts on the
  Parts step, or a change of Onshape group, also drops it.
- A different person signing in clears everything stored in that browser.

If the browser refuses to store a part, because its storage for the site is full, the part is still
added and can be sliced, with an amber line on its row: "This part could not be saved in this
browser, so a refresh will lose it." The [Parts step](parts-step.md#a-parts-row) describes the row.

## Several Onshape groups

Nearly everyone belongs to one Onshape group and has nothing to choose. The header's second line
names the configuration in use, by the Onshape company's or classroom's name, or by your own name if
you belong to none.

![The Onshape group menu open in a browser tab, with two Onshape groups and the current one ticked](picture:group-details)

### In a browser tab

If you belong to more than one Onshape group, the name on the header's second line is a button. Its
tooltip says "Choose which configuration and printer to use". Pressing it opens the Onshape group
menu: your Onshape groups, one to a row, the current one ticked. Choosing another switches to it.
Pressing elsewhere, pressing Escape or pressing the name again closes the menu.

Changing the Onshape group clears your parts, layout, settings and slice, since all of them were
made for the other Onshape group's configuration and printers. When there is work to lose,
PenguinSlicer asks first: "Change to Quillmont Makers? Your parts, layout and settings are
cleared." with **Change** and **Cancel**. A print already sent keeps printing on its printer.

The choice is kept in the browser, and it is the Onshape group a new tab starts in. Other tabs that
are already open keep their own Onshape group and their own work.

If PenguinSlicer finds that you are no longer in the Onshape
group a tab was using, it switches to the first of your Onshape groups with empty work, and a
notification says so: first the server's sentence that you are no longer in it, then
"PenguinSlicer now uses Quillmont Makers's configuration and printer."

### In Onshape's panel

In Onshape's panel there is nothing to choose: the Onshape group follows the document. When you
open the panel in a document that belongs to an Onshape company you are in, that company is the
current Onshape group.

When the document belongs to a company you are not in, or to none (a public document, or one shared
from another company), the panel uses the Onshape group a tab would use: the one your most recent
work was in, else your last choice in a tab, else the first of your Onshape groups.

If you were just added to a company, you do not need to do anything: PenguinSlicer reads your list
of Onshape groups again when a document names a company it has not seen for you. That costs a call
to Onshape, which counts against a yearly allowance, so when you turn out not to be in that company
the browser remembers it and does not ask about that company again for 24 hours.

### When the configuration changes

PenguinSlicer reads the Onshape group's configuration again whenever you move between steps, come
back to the page from another tab or window, or open the Filament or Profile menu. So a change
another user makes reaches you without a reload.

If the filament or profile you chose is gone from the new configuration, another takes its place,
and an amber notification names both, for example "PETG-CF is no longer in the configuration." and
"The parts now use PETG · Structural." A filament or profile that was only renamed stays chosen.
