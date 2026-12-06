// The Connect page's behaviour (contracts/onshape-front-server.md, "The Connect page"), on the
// front server's markup: at its start the line `opened` with `home` connect; a press of #connect
// makes the trip by Connect; signed in, the page loads its own address again with `after=<page
// id>`, which now answers the wizard; otherwise it shows the two sentences in #connect-message
// and #connect-remedy and leaves Connect in place. Every step is a line, sent without a sign-in.
// connect.js runs it on the page's own document and window.
import { readPanelContext } from './open-context.js';
import { WINDOW_FEATURES, WINDOW_NAME, createConnectTrip } from './connect-trip.js';
import { createLines, everySecondsOf, messageText } from './open-lines.js';
import { faultText, openedFields, pageIdOf, steadyClock } from './open-page.js';
import { createOpenApi } from './open-request.js';
import { WINDOW_BLOCKED } from './open-sentences.js';

// The page's own address with `after=<page id>`, replacing an `after` already there.
export function addressAfter(location, pageId) {
  const query = new URLSearchParams(location.search);
  query.set('after', pageId);
  return `${location.pathname}?${query.toString()}`;
}

// startConnectPage({doc, win, clock, fetch}) gives {trip, lines, pageId}.
export function startConnectPage({ doc, win, clock = steadyClock, fetch = (...args) => win.fetch(...args) }) {
  const meta = (name) => {
    const tag = doc.querySelector(`meta[name="${name}"]`);
    return tag ? tag.getAttribute('content') : null;
  };
  const pageId = pageIdOf(meta('penguinslicer-page-id'), () => win.crypto.randomUUID());
  const extraOrigin = meta('penguinslicer-onshape-extra-origin');
  const context = readPanelContext({
    search: win.location.search, ancestorOrigins: win.location.ancestorOrigins ? Array.from(win.location.ancestorOrigins) : [], extraOrigin,
  });
  const api = createOpenApi({ fetch, version: meta('penguinslicer-version'), pageId });
  const lines = createLines({ api, clock, pageId, everyS: everySecondsOf(meta('penguinslicer-panel-lines-s')), startedAt: 0 });
  const fault = (error) => lines.add('script_fault', { where: 'connect', detail: faultText(error) });
  win.addEventListener('error', (event) => fault(event.error ?? { name: 'Error', message: event.message }));
  win.addEventListener('unhandledrejection', (event) => fault(event.reason));

  const messageLine = doc.getElementById('connect-message');
  const remedyLine = doc.getElementById('connect-remedy');
  function show({ message, remedy }) {
    messageLine.textContent = message ?? '';
    remedyLine.textContent = remedy ?? '';
    messageLine.hidden = false;
    remedyLine.hidden = false;
  }

  const trip = createConnectTrip({
    open: (address) => win.open(address, WINDOW_NAME, WINDOW_FEATURES),
    listen: (handler) => win.addEventListener('message', (event) => handler({ data: event.data, origin: event.origin, source: event.source })),
    clock,
    whoIsSignedIn: () => api.whoIsSignedIn(),
    record: (kind, fields) => lines.add(kind, fields),
    pageId,
    origin: win.location.origin,
  });
  trip.subscribe((event) => {
    if (event.outcome === 'signed_in') {
      lines.flush();
      win.location.replace(addressAfter(win.location, pageId));
    } else if (event.outcome === 'blocked') {
      show(WINDOW_BLOCKED);
    } else {
      show(event.report ?? {});
    }
  });
  doc.getElementById('connect').addEventListener('click', () => trip.press());
  doc.addEventListener('visibilitychange', () => { if (doc.visibilityState === 'hidden') lines.flush(); });
  win.addEventListener('pagehide', () => lines.flush());

  // applicationInit with the three ids as they arrived, to the same origin the wizard sends to,
  // as PenguinCAM's panel does on every load, signed in or not (SEEN); sent at once, its line
  // `message_sent` written after the opened line.
  let sent = null;
  let framed = false;
  try { framed = win.parent !== win; } catch { framed = true; }
  if (framed) {
    const init = { messageName: 'applicationInit', ...context.messageIds };
    try {
      win.parent.postMessage(init, context.target.origin);
      sent = { target_origin: context.target.origin, ...messageText(init) };
    } catch (error) {
      fault(error);
    }
  }
  openedFields({ win, doc, context, home: 'connect' })
    .then((fields) => lines.add('opened', fields))
    .catch(fault)
    .then(() => { if (sent) lines.add('message_sent', sent); });
  return { trip, lines, pageId };
}
