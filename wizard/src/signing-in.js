// The sign-in trip (wizard/README-details.md, "Signing in and signing out"; the contract's
// "Signed in" and "Signing in and signing out"): a request answered front.not_signed_in on an open
// page sends the page on the trip to Onshape and back to its own address. In phase 2 the front
// server's development identity signs in again at once; from phase 3 the trip goes through
// Onshape. How the trip is made is the page's home's (home.js): the whole tab in phase 3, a small
// window from a Connect button inside Onshape's panel in phase 4.
//
// Before it leaves, the page notes the trip in the tab (SIGN_IN_TRIP, the moment), which
// survives the navigation and dies with the tab. A refusal while the note stands is a trip that
// failed (the browser withheld the cookie, or the sign-in did not hold): the page does not leave
// again by itself, so a browser that withholds the cookie cannot repeat sign-ins without end, and
// it shows the failed trip's message in place of the step (`onFailed`), with Sign in with Onshape,
// which makes the trip again when the user presses it. Any answer of the front server to a
// signed-in request clears the note.
//
// The page leaves at a quiet moment (the guide's "Signing in": no pointer down; no menu, joined box
// or confirmation open; no field being typed in), so that nobody is taken away in the middle of a
// drag; its plate and step are in the browser's storage, written at each change, so the trip loses
// nothing.
export const SIGN_IN_TRIP = 'penguinslicer.sign_in_trip';

const NOT_TYPED = new Set(['button', 'checkbox', 'file', 'radio', 'range', 'reset', 'submit']);
// What is open over the panel and would be closed under the user by leaving: a joined box (the
// printer details, the change details, the group details, the colour key and the layer preview's
// "?"), a confirmation, the Send button's menu. Each is in the document only while open, or not
// hidden while open; one counts only while it is shown. A menu of a <select> is the browser's own and cannot be seen from the page;
// while it is open the focus is on the <select>, which a quiet moment does not wait for.
export const OPEN_OVER_THE_PANEL = '.confirm-pop, #do-menu:not([hidden]), #pstat-pop:not([hidden]), #chg-pop:not([hidden]), #group-pop:not([hidden]), #pv-key:not([hidden]), #preview-help:not([hidden])';

// quietMoments(window, document): whenQuiet(run) for the trip, from the page's own events: a
// moment is quiet when no pointer is down, nothing is open over the panel and the focus is in no
// field one types in. A waiting run is tried again when a pointer is lifted, the focus leaves a
// field, or a click or a key closes something.
export function quietMoments(win, doc) {
  const down = new Set();
  let waiting = [];
  const typing = () => {
    const a = doc.activeElement;
    return Boolean(a) && (a.tagName === 'TEXTAREA' || (a.tagName === 'INPUT' && !NOT_TYPED.has(a.type)));
  };
  // open, and shown: a box left open on a step that is no longer shown is under nobody's hand
  const open = () => [...doc.querySelectorAll(OPEN_OVER_THE_PANEL)]
    .some((node) => !node.getClientRects || node.getClientRects().length > 0);
  const quiet = () => down.size === 0 && !typing() && !open();
  const changed = () => {
    if (!waiting.length || !quiet()) return;
    const runs = waiting;
    waiting = [];
    for (const run of runs) run();
  };
  // after the event's own handlers have run: the box it closed is gone, the focus has left the field
  const soon = () => queueMicrotask(changed);
  const options = { capture: true, passive: true };
  win.addEventListener('pointerdown', (e) => down.add(e.pointerId), options);
  for (const type of ['pointerup', 'pointercancel']) win.addEventListener(type, (e) => { down.delete(e.pointerId); soon(); }, options);
  doc.addEventListener('focusout', soon, options);
  for (const type of ['click', 'keyup']) win.addEventListener(type, soon, options);
  return (run) => { if (quiet()) run(); else waiting.push(run); };
}

// createSignInTrip({tab, clock, here, trip, whenQuiet, onFailed}):
//   tab             the tab seam (get, set)
//   here()          the page's address to come back to: its path and query
//   trip(path)      how the trip is made (home.js), coming back to `path`
//   whenQuiet(run)  runs `run` at the next quiet moment, at once when it is one now
//   onFailed(report, again)  told once, the first refusal after a trip that failed: the page shows
//                   the report's sentences in place of the step, and `again()` makes the trip anew
// refused(report): true when the request is to wait for nothing (the page leaves on the trip, or
//   shows the failed trip's message); false when the refusal is to be shown where it was made,
//   which is only so with no `onFailed`.
// answered(): the sign-in works.
// failed(): whether this load shows the failed trip's message.
// cameBack(): true for the whole of a load that began with the note standing, the page's own
//   trip having brought it back, so that coming back says nothing (the guide's "Signing in": a
//   moment's navigation and nothing else), as the page's own reload for a new version says nothing.
export function createSignInTrip({ tab, clock, here, trip, whenQuiet = (run) => run(), onFailed = null }) {
  let leaving = false;
  let failed = false;
  const arrived = Boolean(tab.get(SIGN_IN_TRIP));
  const leave = () => {
    tab.set(SIGN_IN_TRIP, String(clock.now()));
    trip(here());
  };
  return {
    cameBack() {
      return arrived;
    },
    failed() {
      return failed;
    },
    refused(report) {
      if (leaving || failed) return true;
      if (tab.get(SIGN_IN_TRIP)) {
        if (!onFailed) return false;
        failed = true;
        onFailed(report, () => { leaving = true; leave(); });
        return true;
      }
      leaving = true;
      whenQuiet(leave);
      return true;
    },
    answered() {
      if (!leaving && !failed && tab.get(SIGN_IN_TRIP)) tab.set(SIGN_IN_TRIP, '');
    },
    // signingOut(): the page is leaving for the signed-out page (signing-out.js): from now a
    // request answered front.not_signed_in, as one in flight while the cookie is removed is,
    // makes no trip, which would cut the leaving short and sign the user straight back in (found
    // by the joined suite, Sat 2026-12-05). Gives `stay()`, which undoes it when the sign-out
    // was refused and the page stays.
    signingOut() {
      const was = leaving;
      leaving = true;
      return () => { leaving = was; };
    },
  };
}
