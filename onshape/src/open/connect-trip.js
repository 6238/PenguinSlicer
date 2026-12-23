// The trip by Connect (contracts/wizard-front-server.md, "Inside Onshape's panel";
// contracts/onshape-front-server.md, "The Connect page"), for the Connect page's script and for
// the wizard's home in Onshape's panel alike. A press opens the small window that makes the trip
// to Onshape, in the click itself and before any request, so that the browser counts it as the
// user's own act. The window's last page tells its opener the outcome and closes itself; the page
// never depends on that message, since a trip through another site can cut the window off from
// its opener (PenguinCAM's experience in production), and also watches the window: when it has
// closed, it asks who is signed in. After CHECK_OPEN_S with the window still open it asks once,
// and goes on watching; it shows a failure only once the window has closed.
import { NO_ANSWER } from './open-sentences.js';

// How often the window is looked at (PenguinCAM's panel looks every 500 ms), and when the page
// asks once with the window still open (a first approval of the app may take longer).
export const WATCH_MS = 500;
export const CHECK_OPEN_S = 180;
export const WINDOW_NAME = 'penguinslicer_signin';
export const WINDOW_FEATURES = 'width=520,height=720';
const CODE_CHARS = 64;

// The address the small window opens: the trip, marked as made in the window, naming the page.
// `press`: the window's last page asks for a press of Continue before it closes, which a browser
// that keeps the sign-in out of the panel wants before it lets the panel ask for it (connect-access.js).
export function signInAddress(pageId, press = false) {
  return `/signin?window=1&page=${encodeURIComponent(pageId ?? '')}${press ? '&press=1' : ''}&return=${encodeURIComponent('/')}`;
}

// The report shown when the page could not ask who is signed in once the window closed.
const noAnswerReport = () => ({ code: 'onshape.no_answer', ...NO_ANSWER, retryable: true, detail: 'who is signed in: no answer after the sign-in window closed' });

// createConnectTrip({open, listen, clock, whoIsSignedIn, record, pageId, origin, restricted}):
//   open(address)   opens the small window (window.open with WINDOW_NAME and WINDOW_FEATURES):
//                   the window, or null when the browser gave none
//   listen(handler) the window's message events: handler({data, origin, source})
//   clock           the clock seam
//   whoIsSignedIn() resolves to {outcome: 'signed_in', me}, {outcome: 'not_signed_in', report}
//                   or {outcome: 'no_answer'}: GET /api/me, without the panel's user
//   record(kind, fields)  a line of the page's (signin_window, signin_check)
//   pageId          the page id, named in the trip's address
//   origin          the front server's own origin, the only one a message is heard from
//   restricted()    whether the browser said it keeps the panel's cookies from it: the trip then asks
//                   for the press of Continue
// press(): makes the trip. subscribe(listener): told {outcome: 'signed_in', me},
// {outcome: 'failed', report, withheld} or {outcome: 'blocked'}, once a trip. `withheld`: the trip may
// well have signed in, and the browser keeps the cookie from the panel.
export function createConnectTrip({ open, listen, clock, whoIsSignedIn, record, pageId, origin, restricted = () => false }) {
  const listeners = new Set();
  let trip = null;          // {window, pressedAt, timer, heardReport, heardSignedIn, ended, checkedOpen}

  const ms = (t) => Math.max(0, Math.round(clock.now() - t.pressedAt));
  const tell = (event) => { for (const listener of [...listeners]) listener(event); };

  function finish(t, event) {
    if (t.ended) return;
    t.ended = true;
    if (t.timer !== null) clock.cancel(t.timer);
    t.timer = null;
    if (trip === t) trip = null;
    if (event) tell(event);
  }

  async function check(t, after) {
    const answer = await whoIsSignedIn();
    if (t.ended) return answer;
    record('signin_check', { after, outcome: answer.outcome, ms: ms(t) });
    if (answer.outcome === 'signed_in') finish(t, { outcome: 'signed_in', me: answer.me });
    return answer;
  }

  function watch(t) {
    t.timer = clock.after(WATCH_MS, async () => {
      t.timer = null;
      if (t.ended) return;
      let closed = false;
      try { closed = Boolean(t.window.closed); } catch { closed = false; }
      if (closed) {
        record('signin_window', { state: 'closed', ms: ms(t) });
        const answer = await check(t, 'closed');
        if (t.ended) return;
        const report = t.heardReport ?? (answer.outcome === 'not_signed_in' ? answer.report : noAnswerReport());
        const withheld = answer.outcome === 'not_signed_in' && !t.heardReport && (t.heardSignedIn || restricted());
        finish(t, { outcome: 'failed', report, ...(withheld ? { withheld } : {}) });
        return;
      }
      if (!t.checkedOpen && clock.now() - t.pressedAt >= CHECK_OPEN_S * 1000) {
        t.checkedOpen = true;
        record('signin_window', { state: 'still_open_180', ms: ms(t) });
        await check(t, 'still_open_180');
        if (t.ended) return;
      }
      watch(t);
    });
  }

  listen(({ data, origin: from, source }) => {
    const t = trip;
    if (!t || t.ended || from !== origin || source !== t.window) return;
    if (data === null || typeof data !== 'object') return;
    const said = data.penguinslicer;
    if (said !== 'signed_in' && said !== 'sign_in_failed') return;
    const report = said === 'sign_in_failed' && data.report && typeof data.report === 'object' ? data.report : null;
    record('signin_window', {
      state: 'message', ms: ms(t), outcome: said,
      ...(report && typeof report.code === 'string' ? { code: Array.from(report.code).slice(0, CODE_CHARS).join('') } : {}),
    });
    if (report) t.heardReport = report;
    if (said === 'signed_in') t.heardSignedIn = true;
    check(t, 'message');
  });

  return {
    press() {
      if (trip) finish(trip, null);       // a press while a trip runs starts it afresh
      const t = { window: null, pressedAt: clock.now(), timer: null, heardReport: null, heardSignedIn: false, ended: false, checkedOpen: false };
      let opened = null;
      try { opened = open(signInAddress(pageId, restricted())); } catch { opened = null; }
      record('signin_window', { state: 'pressed', ms: 0 });
      if (!opened) {
        record('signin_window', { state: 'blocked', ms: ms(t) });
        t.ended = true;
        tell({ outcome: 'blocked' });
        return;
      }
      t.window = opened;
      trip = t;
      record('signin_window', { state: 'opened', ms: ms(t) });
      watch(t);
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
  };
}
