// The loop guard (wizard/README-details.md, "The loop guard"): a fail-safe at the page's three
// primitives that send anything (a request to the front server, a message to Onshape's page, a
// line of the page's own), so that a fault higher up cannot make the page send without bound.
// Each primitive asks `allow(primitive, kind)` before it sends; past the ceiling of that
// primitive for one kind (a request path, a message name, a line kind) in the sliding window,
// that kind trips: every later call of it is refused at the primitive, unsent, for as long as the
// page lives, and `onTrip` is called once for that kind, with what tripped and the first frames of
// the stack that tried. It holds the page's code to its honest rates with room to spare; it cannot
// stop a loop that never yields (a synchronous `while (true)`), which no code inside the page can.
import { LOOP_GUARD_CEILINGS, LOOP_GUARD_WINDOW_S } from './page-constants.js';

const STACK_FRAMES = 6;

// The ceilings raised by the page's tag `penguinslicer-loop-guard-times` (a whole number from 1
// to 1,000, which a joined run's front server writes): LOOP_GUARD_CEILINGS when there is none or
// it is not one.
export function ceilingsOf(content) {
  const times = typeof content === 'string' && /^\d{1,4}$/.test(content) ? Number(content) : NaN;
  if (!(times >= 1 && times <= 1000)) return { ...LOOP_GUARD_CEILINGS };
  return Object.fromEntries(Object.entries(LOOP_GUARD_CEILINGS).map(([k, v]) => [k, v * times]));
}

function framesOf(stack) {
  return String(stack ?? '').split('\n').slice(1, 1 + STACK_FRAMES).map((l) => l.trim()).join(' | ').slice(0, 600);
}

// createLoopGuard({clock, onTrip, ceilings, windowS})
//   clock      the clock seam (its now() in milliseconds)
//   onTrip({primitive, kind, count, window_s, stack})  called once for each kind that trips
//   ceilings   {request, message, line}: the most calls of one kind in the window
export function createLoopGuard({ clock, onTrip, ceilings = LOOP_GUARD_CEILINGS, windowS = LOOP_GUARD_WINDOW_S }) {
  const seen = new Map();          // `${primitive}\n${kind}`: the moments of its calls in the window
  const tripped = new Set();

  return {
    allow(primitive, kind) {
      const key = `${primitive}\n${kind}`;
      if (tripped.has(key)) return false;
      const now = clock.now();
      const times = seen.get(key) ?? [];
      while (times.length && times[0] <= now - windowS * 1000) times.shift();
      times.push(now);
      seen.set(key, times);
      const ceiling = ceilings[primitive];
      if (ceiling === undefined || times.length <= ceiling) return true;
      tripped.add(key);
      seen.delete(key);
      try {
        onTrip({ primitive, kind: String(kind).slice(0, 200), count: times.length, window_s: windowS, stack: framesOf(new Error('loop guard').stack) });
      } catch {
        // the guard's own report never throws back into the primitive
      }
      return false;
    },
    tripped: () => [...tripped].map((key) => { const [primitive, kind] = key.split('\n'); return { primitive, kind }; }),
  };
}
