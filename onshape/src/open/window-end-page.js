// The small window's last page's behaviour (contracts/onshape-front-server.md, "The small window's
// last page"), on the front server's markup: it tells the window's opener, when it has one, the
// outcome of the trip, addressed to the page's own origin and no other, then closes the window
// CLOSE_MS later, or at the press of Continue when the page has that button. A window it cannot close stays, showing the sentences. window-end.js runs it on
// the page's own document and window.
import { steadyClock } from './open-page.js';

export const CLOSE_MS = 300;

// endWindow({doc, win, clock}) gives the message sent, or null when the page has no outcome.
export function endWindow({ doc, win, clock = steadyClock }) {
  const outcome = doc.body ? doc.body.getAttribute('data-outcome') : null;
  let message = null;
  if (outcome === 'signed_in') {
    message = { penguinslicer: 'signed_in' };
  } else if (outcome === 'sign_in_failed') {
    const holder = doc.getElementById('window-end-report');
    let report = null;
    try { report = holder ? JSON.parse(holder.textContent) : null; } catch { report = null; }
    message = { penguinslicer: 'sign_in_failed', report };
  }
  if (!message) return null;
  try {
    if (win.opener) win.opener.postMessage(message, win.location.origin);
  } catch {
    // an opener cut off by the trip through another site: the page that opened the window
    // watches it and asks who is signed in once it has closed
  }
  const close = () => { try { win.close(); } catch { /* stays, showing the sentences */ } };
  const button = doc.getElementById('window-end-continue');
  if (button) button.addEventListener('click', close);
  else clock.after(CLOSE_MS, close);
  return message;
}
