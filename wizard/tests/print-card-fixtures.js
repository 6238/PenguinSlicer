// The print card's set-up for the tests of what stands on it while a print waits (pause-warning.test.js,
// print-picture.test.js): the page's printing over the fake front server's model of the relay, and a fake camera.
import { readFileSync } from 'node:fs';
import { createApi } from '../src/api.js';
import { createPrinterStatus } from '../src/printer.js';
import { createPrinting } from '../src/printing.js';
import { createStore } from '../src/state.js';
import { FakeClock } from './fakes/clock.js';
import { FakeFrontServer } from './fakes/front_server.js';

export const file = (name) => JSON.parse(readFileSync(new URL(`../../contracts/examples/wizard-front/${name}`, import.meta.url), 'utf8'));
const ANSWER = '/api/printer/warning-answer';
export const CAMERA = 'printer-waiting-with-hint.json';
export const BED = 'printer-warning-bed.json';

// A camera whose pictures the test hands over: `takes` the printers asked for, `give(result)`.
export function fakeCamera() {
  const takes = [];
  let resolve = null;
  return {
    takes,
    takePicture: (id) => { takes.push(id); return new Promise((r) => { resolve = r; }); },
    give: (result) => resolve(result),
  };
}

export async function setUp(example, { camera = fakeCamera(), change = {}, first = null } = {}) {
  const clock = new FakeClock();
  const server = new FakeFrontServer();
  if (first) server.setPrinter(first);
  const store = createStore();
  store.set({ group: '61a9c0d2e4b7f80012345678', groups: file('me.json').groups, step: 'send' });
  const api = createApi({ transport: server.transport, clock, version: 'v', currentGroup: () => store.get().group, random: () => 0.5 });
  const printerStatus = createPrinterStatus({ api, clock, store });
  const slicing = { model: () => ({ kind: 'none' }), subscribe: () => () => {} };
  const printing = createPrinting({
    api, clock, store, slicing, printerStatus, panel: { dropNotice() {}, notify() {} }, offsetMin: 0, random: () => 0.5,
    takePicture: camera.takePicture,
  });
  const t = {
    clock, server, printing, printerStatus,
    card: () => printing.model().card,
    warning: () => printing.model().card.warning,
    picture: () => printing.model().card.picture,
    // a press of Take a picture as the card draws it now, and what the camera gives
    async take(result) {
      const asked = printing.picture.take(printing.model().card.picture.of);
      camera.give(result);
      await asked;
    },
    // a press of the button as the card draws it now
    press(kind) {
      const w = t.warning();
      return printing.warning.answer(kind, { warning: w && w.warning });
    },
    async show(name, fields = {}) {
      const body = file(name);
      Object.assign(body.printer.current.pause_warning ?? {}, fields);
      server.setPrinter(body);
      await printerStatus.refresh();
      await clock.advance(0);
    },
    sent: () => server.made('POST', ANSWER).map((r) => JSON.parse(r.body)),
  };
  printerStatus.start();
  await clock.advance(0);
  if (example) await t.show(example, change);
  return t;
}
export const labels = (w) => w.buttons.map((b) => [b.label, b.disabled]);
export const OPEN = [['Try again', false], ['Ignore and continue', false]];
export const OFF = [['Try again', true], ['Ignore and continue', true]];
