// A page of a user with several configurations, for the tests of choosing a printer: the opening with
// the printers list, the configuration no longer had and the settings joined as the page's entry
// module joins them, on the fake front server, the fake clock and the fakes of the browser's storage.
// Three printers of two configurations: "Shop H2S" of 6238 (Popcorn Penguins), the last printer of
// the example; "Home H2S" of Only me, of the same printer type and nozzle; and "Home X1C" of Only me.
import { createApi } from '../../src/api.js';
import { createGroups } from '../../src/groups.js';
import { openWizard } from '../../src/opening.js';
import { createPrintersList } from '../../src/printer.js';
import { createSettings } from '../../src/settings.js';
import { createStore } from '../../src/state.js';
import { createStorage } from '../../src/storage.js';
import { FakeClock } from './clock.js';
import { FakeFrontServer, VERSION, builtInDefaultAnswer, choosingExample } from './front_server.js';
import { FakeLocks, FakeRecords, FakeTab } from './storage.js';

export const ME = choosingExample('wizard-front/me.json');
export const [ONLY_ME, POPCORN] = ME.configurations;
const EXAMPLE = choosingExample('wizard-front/printers-every-configuration.json');
export const SHOP = EXAMPLE.printers.find((p) => p.name === 'Shop H2S');
export const HOME = { ...SHOP, id: 'p00000000000000aa', name: 'Home H2S', configuration: ONLY_ME.id };
export const X1C = { ...HOME, id: 'p00000000000000bb', name: 'Home X1C', model: 'Bambu Lab X1 Carbon', nozzle: { diameter_mm: 0.4, flow: 'standard' } };
export const listOf = (...printers) => ({ ...EXAMPLE, printers });
export const PRINTERS = listOf(HOME, X1C, SHOP);

// A configuration as answered: the built-in default named `name`, its filaments changed by `change`.
export function answerOf(name, change = (filaments) => filaments, revision = null) {
  const body = builtInDefaultAnswer(name);
  body.configuration.filaments = change(structuredClone(body.configuration.filaments));
  return { ...body, revision };
}

// The choice of `printer` as the Settings and Send steps write it.
export const choosing = (printer) => ({
  group: printer.configuration, plate: { target: { printer: printer.id, name: printer.name, model: printer.model }, nozzlePreselected: true },
});

export function browser({ printers = PRINTERS } = {}) {
  let n = 0;
  const server = new FakeFrontServer();
  const own = server.unscripted.bind(server);
  const b = { records: new FakeRecords(), locks: new FakeLocks(), clock: new FakeClock(), server, printers, newId: () => `plate-${(n += 1)}` };
  server.unscripted = (method, path, ...rest) => {
    const step = own(method, path, ...rest);
    return method === 'GET' && path.startsWith('/api/printers?configurations=all') && !server.choosingBefore ? { ...step, body: JSON.stringify(b.printers) } : step;
  };
  return b;
}

// One page in the tab `tab`: `opening` its opening under way, or opened when `wait`.
export async function openPage(b, { tab = new FakeTab(), name = 'A', wait = true } = {}) {
  const store = createStore();
  const notices = [];
  const panel = { notify: (n) => notices.push(n), onReloadConfiguration(listener) { this.reload = listener; } };
  let groups = null;
  const api = createApi({
    transport: b.server.transport, clock: b.clock, version: VERSION, currentGroup: () => store.get().group, random: () => 0.5,
    groupRefused: { refused: (group) => groups.refused(group) },
  });
  const storage = createStorage({ openRecords: () => b.records.open(), locks: b.locks.forTab(name), tab, clock: b.clock, newId: b.newId, report: () => {} });
  const printersList = createPrintersList({ api, clock: b.clock, store });
  groups = createGroups({ api, store, printersList });
  const settings = createSettings({ store, storage });
  const opening = openWizard({ api, store, panel, storage, printersList, clock: b.clock, random: () => 0.5, version: VERSION, doc: null });
  const page = { tab, store, panel, notices, api, storage, settings, printersList, opening };
  if (wait) {
    page.opened = await opening;
    await settings.resume();
  }
  return page;
}

// What the page has chosen: [printer's name, configuration in use, filament, profile].
export function chosen(page) {
  const { group, plate } = page.store.get();
  return [plate.target?.name ?? null, group, plate.filament, plate.profile];
}
