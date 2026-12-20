// The task Add a printer type for download and the Printers section with For download after it, drawn
// in the fake host (tests/fakes/config-host.js) with a stand-in for the area's configuration: the
// task's title, its line naming the Onshape group, its back button, its one button Add, never asking
// before leaving (three menus are nothing typed), its save of one entry going back to the section;
// For download drawn after the section's own screen, which keeps a part of the body of its own.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { ADD_DOWNLOAD_SCREEN, withForDownload } from '../src/config/for-download.js';
import { createPrintersSection } from '../src/config/printers/section.js';
import { FakeConfigHost } from './fakes/config-host.js';
import { installDocument } from './fakes/dom.js';
import { builtInDefaultAnswer, settingsTable2 } from './fakes/front_server.js';

function hostWith({ downloads = [] } = {}) {
  const { doc } = installDocument();
  const read = builtInDefaultAnswer('6238 (Popcorn Penguins)');
  read.configuration.download_printers = downloads;
  const saves = [];
  const configuration = { current: () => read, save: async (spec) => { saves.push(spec); return true; } };
  const store = { get: () => ({ settingsTable: settingsTable2() }) };
  const host = new FakeConfigHost({ context: { store, configuration } });
  host.element = doc.createElement('div');      // a body that elements can be put in
  return { host, saves };
}

test('the task: its title, its line, the way back to Printers, one button Add, and it leaves without asking', () => {
  const { host } = hostWith();
  const section = withForDownload(createPrintersSection({}));
  host.draw(section, ADD_DOWNLOAD_SCREEN);
  assert.equal(host.titleText, 'Add a printer type for download');
  assert.equal(host.line, 'A printer type to slice for and download, for 6238 (Popcorn Penguins)');
  assert.equal(host.backLabel, 'Printers');
  assert.equal(host.formSpec.button, 'Add');
  assert.equal(host.formSpec.task, 'Add a printer type for download');
  assert.equal(host.formSpec.dirty(), false);
  assert.equal(host.formSpec.valid(), true);
  host.pressBack();
  assert.deepEqual(host.opened, [{ section: 'printers', screen: null, params: {} }]);
});

test('Add saves the one entry and goes back to the section; the history\'s line names it', async () => {
  const { host, saves } = hostWith({ downloads: [{ printer: 'Bambu Lab A1 0.4 nozzle', nozzle_flow: 'standard' }] });
  host.draw(withForDownload(createPrintersSection({})), ADD_DOWNLOAD_SCREEN);
  assert.equal(await host.formSpec.save(), true);
  const [spec] = saves;
  assert.deepEqual(spec.apply({ format: 2 }), { format: 2, download_printers: [{ printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' }] });
  assert.deepEqual(spec.line, { what: 'download_printer', how: 'added', name: 'Bambu Lab H2S', printer: 'Bambu Lab H2S 0.4 nozzle', nozzle_flow: 'standard' });
  assert.deepEqual(spec.then, { section: 'printers', screen: null });
});

test('a printer type already there is refused: Add stays off', () => {
  const { host } = hostWith({ downloads: [{ printer: 'Bambu Lab X1 Carbon 0.4 nozzle', nozzle_flow: 'standard' }] });
  host.draw(withForDownload(createPrintersSection({})), ADD_DOWNLOAD_SCREEN, { model: 'Bambu Lab X1 Carbon' });
  assert.equal(host.formSpec.valid(), false);
});

test('the section\'s own screen draws into a part of the body of its own, For download after it', () => {
  const { host } = hostWith();
  let ownBody = null;
  const section = withForDownload({ id: 'printers', label: 'Printers', first: 'list', screens: { list: (h) => { ownBody = h.body(); h.title('Printers', null); } } });
  host.draw(section);
  const [own, tail] = host.element.children;
  assert.equal(ownBody, own);
  assert.equal(host.titleText, 'Printers', 'the section\'s screen still reaches the host');
  assert.equal(tail.className, 'cfg-download');
  assert.equal(tail.children[0].textContent, 'For download');
  assert.equal(tail.children[1].textContent, 'None. Add a printer type to slice for a printer PenguinSlicer does not send to.');
});
