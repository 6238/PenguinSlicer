// The panel line, the one line under the step tabs, with its two uses (wizard/README-details.md,
// "The header"):
// - passing: the step that holds a click on a tab, and why; it goes at the user's next move or
//   after PANEL_LINE_PASSING_S;
// - lasting: the retry messages, from the retry board, until a request is answered.
// When both apply, the lasting use is shown and the passing one is not.
import { PANEL_LINE_PASSING_S } from '../page-constants.js';
import { moment } from '../outage-model.js';
import { ONSHAPE_WAIT, ONSHAPE_WAIT_UNTIL } from '../../../onshape/src/onshape-sentences.js';
import { SERVER_SLOW, SERVER_UNREACHABLE, STOP, TRY_AGAIN, TRY_NOW } from '../sentences.js';

// The amber line's links, while the wait before the next attempt is longer than 15 s (the board's
// `long`): Try now makes the attempt at once; Stop ends the retries of everything waiting.
const LONG_WAIT_LINKS = [{ id: 'now', label: TRY_NOW }, { id: 'stop', label: STOP }];

// What the line shows, from the retry board's state and the passing text (or null). `now` is the
// clock's time of day, for the moment a long wait ends: the first whole minute after it.
export function lineContent(boardState, passing, now) {
  if (boardState.kind === 'onshape_wait') {
    const text = boardState.seconds !== null ? ONSHAPE_WAIT(boardState.seconds)
      : ONSHAPE_WAIT_UNTIL(moment(Math.ceil(boardState.at / 60_000) * 60_000, { now }).at);
    return { kind: 'slow', text, links: [] };
  }
  if (boardState.kind === 'slow') return { kind: 'slow', text: SERVER_SLOW(boardState.seconds), links: boardState.long ? LONG_WAIT_LINKS : [] };
  if (boardState.kind === 'unreachable') return { kind: 'unreachable', text: SERVER_UNREACHABLE, action: TRY_AGAIN };
  if (passing) return { kind: 'passing', text: passing };
  return { kind: 'none' };
}

const same = (a, b) => a.kind === b.kind && a.text === b.text && a.action === b.action
  && (a.links ?? []).length === (b.links ?? []).length;

// createPanelLine({board, clock, show}): `show(content)` is called each time what the line
// shows changes. held(text) gives the passing use; moved() is the user's next move.
export function createPanelLine({ board, clock, show }) {
  let passing = null;
  let timer = null;
  let shown = { kind: 'none' };

  function update() {
    const now = lineContent(board.state(), passing, clock.now());
    if (!same(now, shown)) {
      shown = now;
      show(now);
    }
  }

  function clearPassing() {
    if (timer !== null) { clock.cancel(timer); timer = null; }
    if (passing !== null) { passing = null; update(); }
  }

  const unsubscribe = board.subscribe(update);
  return {
    content: () => shown,
    held(text) {
      if (timer !== null) clock.cancel(timer);
      passing = text;
      timer = clock.after(PANEL_LINE_PASSING_S * 1000, () => { timer = null; clearPassing(); });
      update();
    },
    moved: clearPassing,
    dispose() { unsubscribe(); if (timer !== null) clock.cancel(timer); },
  };
}
