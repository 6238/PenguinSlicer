// The sign-in inside a browser that keeps other sites' cookies from a page embedded in another site
// (contracts/onshape-front-server.md, "A browser that keeps the sign-in from the panel"), for the
// Connect page. Safari, Firefox and Brave do so by default, and Chrome when its user asks for it.
// The one standard way in is the browser's Storage Access API: the page asks, in a press of the
// user's, and the browser grants it, asks the user, or refuses. Nothing here reads a browser's name.
//
// The user's cookie works in the panel once access is granted, and the page then loads itself again,
// which keeps the access. A load that ends on the Connect page all the same, just after that, is
// never tried again by itself: so no browser can make the page load for ever.

// Set in the browser's storage once access was granted here: a later panel's first press asks for
// access, which the browser then grants without a question, and opens no window.
export const GRANTED_KEY = 'penguinslicer.storage_access';
// Set in the tab as the page loads itself again: how it came to be signed in, and when.
export const RELOADED_KEY = 'penguinslicer.connect_reload';
export const RELOADED_S = 60;

const read = (storage, key) => { try { return storage().getItem(key); } catch { return null; } };
const write = (storage, key, value) => {
  try {
    if (value === null) storage().removeItem(key); else storage().setItem(key, value);
    return true;
  } catch {
    return false;
  }
};

// createAccess({doc, win, now, clock, whoIsSignedIn, record}):
//   now()   milliseconds since 1970, which one load can compare with the next
// reloaded     how the load before this one was signed in, when it loaded this page itself (`after` is
//              in the address) less than RELOADED_S ago: 'trip', 'access', or null
// possible     whether the browser has the Storage Access API
// remembered() whether access was granted in this browser before
// restricted() whether the browser said, at the start, that it keeps the panel's cookies from it
// started      resolves once restricted() is known
// ask(when)    asks for access; resolves to who is signed in then ({outcome, me}), or to
//              {outcome: 'refused'}. Call it in the press itself, before any wait.
// reloading(how)  notes that the page is about to load itself again; false when it cannot be noted
//              (a browser that gives the page no storage) and this load is itself such a one
export function createAccess({ doc, win, now, clock, whoIsSignedIn, record }) {
  const kept = () => win.localStorage;
  const tab = () => win.sessionStorage;
  const possible = typeof doc.requestStorageAccess === 'function';
  let restricted = false;

  const [how, at] = (read(tab, RELOADED_KEY) ?? '').split(':');
  const age = now() - Number(at);
  const again = new URLSearchParams(win.location.search).has('after');
  const reloaded = again && (how === 'trip' || how === 'access') && age >= 0 && age < RELOADED_S * 1000 ? how : null;
  write(tab, RELOADED_KEY, null);

  const started = (async () => {
    if (typeof doc.hasStorageAccess !== 'function') return;
    try { restricted = !(await doc.hasStorageAccess()); } catch { restricted = false; }
  })();

  return {
    reloaded,
    possible,
    started,
    restricted: () => restricted,
    remembered: () => read(kept, GRANTED_KEY) === '1',
    async ask(when) {
      const askedAt = clock.now();
      let answer;
      try {
        await doc.requestStorageAccess();
        answer = await whoIsSignedIn();
      } catch {
        answer = { outcome: 'refused' };
      }
      if (when === 'press' || answer.outcome === 'signed_in') write(kept, GRANTED_KEY, answer.outcome === 'refused' ? null : '1');
      record('storage_access', { when, outcome: answer.outcome, ms: Math.max(0, Math.round(clock.now() - askedAt)) });
      return answer;
    },
    reloading: (by) => write(tab, RELOADED_KEY, `${by}:${now()}`) || !again,
  };
}
