# Signing in, signing out and your Onshape group

PenguinSlicer has no accounts or passwords of its own. You sign in with your Onshape account, and
PenguinSlicer reads who you are and which Onshape companies you belong to. Each of those is an
[Onshape group](glossary.md#onshape-group), and everyone in it shares one configuration: the same
filaments, profiles and printers.

## Signing in with Onshape in a tab

You can open PenguinSlicer at its address in a Chrome tab. The first time, PenguinSlicer sends the
tab to Onshape, and Onshape asks you to allow PenguinSlicer to read three things: your name, the
companies you belong to, and your documents. PenguinSlicer never asks to change anything in
Onshape. [What PenguinSlicer keeps about you](privacy.md) says what it reads and keeps. Once you allow it, Onshape sends the tab back and PenguinSlicer opens on its first step,
the Parts step.

After that, PenguinSlicer does not ask again as long as you use it at least once every 30 days in
that browser. Each visit extends the sign-in by another 30 days.

If your sign-in runs out while a page is open, the page sends you to Onshape and back by itself. It
waits for a quiet moment first: no mouse button held down, no menu or question open, nothing being
typed. So it never takes you away in the middle of dragging a part. It comes back to the same step
with your parts, layout and settings as they were, because those are kept in your browser
([What the browser keeps](signing-in.md#what-the-browser-keeps)).

### When signing in fails

You only see a message about signing in when the sign-in fails. That happens when you are signed
out of Onshape and do not sign in there, when you refuse Onshape's request, or when Onshape does
not answer. The tab then shows a plain page. It says "PenguinSlicer could not sign you in with
Onshape.", then what went wrong, then "Your parts, layout and settings are kept in this browser."
Its one button, **Sign in with Onshape**, tries again.

What went wrong is one of these:

| You see | What it means | What to do |
|---|---|---|
| "You did not allow PenguinSlicer to read your account in your CAD program. It reads your name, the companies and classrooms you belong to, and your documents, and it never changes anything there." | You refused PenguinSlicer on Onshape's page. | "Sign in again, and allow PenguinSlicer when you are asked." |
| "Your sign-in could not be finished." | You came back from Onshape without a sign-in PenguinSlicer could use. | "Sign in again." |
| "Your CAD program did not answer when PenguinSlicer asked who you are." | Onshape did not answer in time. | "Wait a moment, then sign in again." |
| "Too many sign-ins failed in the last minute." | After many failed sign-ins in one minute, from your network or from everyone at once, PenguinSlicer stops asking Onshape until the minute is over. | "Wait a minute, then sign in again." |
| "Onshape asked PenguinSlicer to wait." | Onshape limits how fast PenguinSlicer may ask it, and said how long to wait. | The page names the time, as in "Sign in again after 3:45 pm." |

Two of these messages say "your CAD program" rather than Onshape because PenguinSlicer's server writes
them, and the server cannot tell whether you are in Onshape's right panel or a tab.

A fault inside PenguinSlicer shows "Something went wrong inside PenguinSlicer." with "Tell
PenguinSlicer developers what you were doing when it happened."
[Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) says what to send and to whom. [Errors and warnings](errors.md#signing-in-and-onshape) lists the other messages about
signing in.

## In Onshape's panel: Connect

Inside Onshape's right panel, PenguinSlicer cannot send the whole panel to Onshape and back. So the
first time you open it in a browser, the panel shows a plain page with the word PenguinSlicer and
one button, **Connect**.

1. In Onshape's right panel, press **Connect**.
2. A small window opens on Onshape's page. The first time, Onshape asks you to allow PenguinSlicer,
   as in a tab. Allow it.
3. The small window closes by itself.

The panel now shows the Parts step. From then on, opening Onshape's right panel shows the steps
straight away, with nothing about signing in. There you stay signed in for as long as you
stay signed in to Onshape.

If the browser blocks the small window, the panel says "Your browser blocked the sign-in window."
and "Allow pop-ups for Onshape in your browser and press Connect again."
Chrome keeps that permission for the Onshape tab, not for PenguinSlicer.

If the small window closes without signing you in, the panel shows the same messages as the failed
sign-in page above, in place of the step, with **Connect** under them. If PenguinSlicer does not
answer once the window has closed, the panel says "PenguinSlicer did not answer." and "Wait a
moment, then press Connect again."

The panel waits for the small window for as long as it stays open, since a first approval in
Onshape can take a while. It shows a failure only once the window has closed.

If your sign-in runs out while the panel is open, **Connect** appears in place of the step's
content. Press it. Once the small window closes with you signed in, the step comes back and
PenguinSlicer repeats what it was doing.

### Connect in Safari, Firefox and Brave

These browsers keep a panel inside another site signed out until you allow it. Chrome does the same
if you block cookies from other sites. So **Connect** takes one step more there:

1. Press **Connect** and sign in as above. The small window says "You are signed in to
   PenguinSlicer. Press Continue to go back to Onshape." Press it.
2. The panel says "Your browser keeps this panel signed out." and "Press Connect again, and press
   Allow if your browser asks." Do so. The Parts step opens.

Next time, the panel opens by itself or after one press of **Connect**. If it says "You are not
signed in to PenguinSlicer." and "Press Connect again.", your sign-in ran out or the browser took its
permission back.

Some browsers refuse, and Brave is expected to. The panel then says "Your browser does not let
PenguinSlicer sign in inside Onshape." and "Open PenguinSlicer in its own tab and upload your parts
there. Or allow cookies from other sites for Onshape in your browser's settings, then open this panel
again." The link under it, **Open PenguinSlicer in its own tab**, opens the tab. It does everything
the panel does except take clicks from Onshape.

### A different person at the same computer

PenguinSlicer follows Onshape. When the person signed in to Onshape is not the one PenguinSlicer
has signed in, PenguinSlicer signs in again for the new person. The parts kept in the browser belong
to the person who made them, so when a different person signs in, PenguinSlicer clears the previous
person's stored parts. Nobody is shown another person's work.

## Browsers

Chrome is the supported browser. Edge is tested and works.

Safari, Firefox and Brave are expected to work, going by what their makers document, but nobody has
tested them. In a tab they work like Chrome. In Onshape's right panel, Safari and Firefox need
[one more press](signing-in.md#connect-in-safari-firefox-and-brave), and Brave needs you to allow cookies from
other sites for Onshape. If something does not work in one of them, use Chrome, and
[report it](when-something-goes-wrong.md#reporting-a-problem).

Internet Explorer cannot run PenguinSlicer, and neither can an old version of another browser.
You see "PenguinSlicer does not work in this browser. Use a current version of Chrome, Edge,
Firefox, Safari or Brave."

## Sign out

In a browser tab, a quiet **Sign out** link sits at the foot of every step, under the Back and Next
buttons. Inside Onshape's right panel there is none, since there you stay signed in for as long as you are
signed in to Onshape.

**Sign out** ends your PenguinSlicer sign-in and shows a plain page: "You are signed out of
PenguinSlicer." with one button, **Sign in with Onshape**. Nothing on that page sends you to Onshape
by itself, since that would sign you straight back in.

Signing out leaves your work in the browser. PenguinSlicer shows it again only to you, the next time
you sign in there. Like any stored work, it is dropped after 12 hours without use, and it is cleared
if a different person signs in on that browser.

## What the browser keeps

Your work is kept in your browser's storage, not on PenguinSlicer's server. That is deliberate:
PenguinSlicer's servers restart several times a day when new versions go out, and a restart never
touches your work.

For each browser tab, the browser keeps:

- the parts, each exactly as it arrived, with its name and its units;
- the layout: where each [instance](glossary.md#instance) sits and how it is turned;
- the settings you chose: the filament, the profile and every change;
- which slice belongs to the parts, so a running slice can be found again;
- the step you are on;
- which printer the parts are for, and the nozzle chosen.

It also keeps a few choices of yours: how STL files are read (inches or millimetres), the Onshape
group you chose in a tab, and the printer you last sent to in each Onshape group.

- A refresh keeps your work. It has to: the page reloads itself after each new version of
  PenguinSlicer, and a reload that dropped your work would lose it several times a day.
- Each tab has its own work. A part added in one tab never appears in another. A new tab, or
  Onshape's right panel opened again, takes up your most recent work in its Onshape group, if you used that work in
  the last 12 hours and no other open tab holds it. Otherwise it starts empty.
- Work does not follow you to another computer or browser. Onshape's right panel and a Chrome tab on the
  same computer also keep their storage apart.
- Work left unused for 12 hours is dropped, unless an open tab is showing it. Remove all parts on the
  Parts step, or a change of Onshape group, also drops it.
- A different person signing in on that browser clears everything stored there.

If the browser refuses to store a part, because its storage for the site is full, the part is still
added and can be sliced, with an amber line on its row: "This part could not be saved in this
browser, so a refresh will lose it." [A part's row](parts-step.md#a-parts-row) describes the row.

## Several Onshape groups

Nearly everyone belongs to one Onshape group and has nothing to choose. The header's second line
names the configuration in use by the Onshape company's name, or by your own name if you belong to no
company.

![The Onshape group menu open in a browser tab, with two Onshape groups and the current one ticked](picture:group-details)

### In a browser tab

If you belong to more than one Onshape group, the name on the header's second line is a button. Its
tooltip says "Choose which configuration and printer to use". Press it to open the Onshape group
menu: your Onshape groups, one to a row, with the current one ticked. Choose another to switch to it.
Press elsewhere, press Escape or press the name again to close the menu.

Changing the Onshape group clears your parts, layout, settings and slice, since all of them were made
for the other Onshape group's configuration and printers. When there is work to lose, PenguinSlicer
asks first: "Change to Quillmont Makers? Your parts, layout and settings are cleared." with
**Change** and **Cancel**. A print already sent keeps printing on its printer.

Your choice is kept in the browser, and a new tab starts in that Onshape group. Tabs that are already
open keep their own Onshape group and their own work.

If PenguinSlicer finds that you are no longer in the Onshape group a tab was using, it switches to the
first of your Onshape groups with empty work. A notification first says that you are no longer in
that Onshape group, then "PenguinSlicer now uses Quillmont Makers's configuration and printer."

### In Onshape's panel

In Onshape's right panel there is nothing to choose: the Onshape group follows the document. When you
open PenguinSlicer in a document that belongs to a company you are in, that company is the current Onshape
group.

When the document belongs to a company you are not in, or to none (a public document, or one shared
from another company), the panel uses the Onshape group a tab would use: the one your most recent work
was in, else your last choice in a tab, else the first of your Onshape groups.

If you were just added to a company, you do not need to do anything: PenguinSlicer reads your list of
Onshape groups again when a document names a company it has not seen for you. If you turn out not to
be in that company, the browser remembers it and does not ask about that company again for 24 hours,
since each such question costs PenguinSlicer one of a limited number of requests to Onshape.

## When the configuration changes

PenguinSlicer reads your Onshape group's configuration again whenever you move between steps, come
back to the page from another tab or window, or open the Filament or Profile menu. So a change another
user makes reaches you without a reload.

If the filament or profile you chose is gone from the new configuration, PenguinSlicer chooses another,
and an amber notification names both, for example "PETG-CF is no longer in the configuration." and
"The parts now use PETG · Structural." A filament or profile that was only renamed stays chosen.
