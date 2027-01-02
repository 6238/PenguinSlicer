// A call's own clock, of the clock seam's form (src/seams/clock.js): the page's modules poll and wait
// for as long as a page is open, so when the call is over every timer it set is stopped and no other
// is set.
export function callClock(clock) {
  const timers = new Set();
  let over = false;
  return {
    now: () => clock.now(),
    after(ms, fn) {
      const timer = { handle: null };
      if (over) return timer;
      timers.add(timer);
      timer.handle = clock.after(ms, () => { timers.delete(timer); fn(); });
      return timer;
    },
    cancel(timer) {
      if (!timers.delete(timer)) return;
      clock.cancel(timer.handle);
    },
    stop() {
      over = true;
      for (const timer of timers) clock.cancel(timer.handle);
      timers.clear();
    },
  };
}
