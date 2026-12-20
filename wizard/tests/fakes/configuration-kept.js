// An Onshape group's configuration kept by the fake front server (unit 3A, for the screens of stage 3),
// as the contract's "The configuration format 2, its history and the catalog" says the front server
// keeps it: the differences with their revision, each save written only on the revision it was
// based on (a stale one answered 409 front.configuration_changed), a repeat of a save's id answered
// as its first (with `repeated` once another save followed), and the history's entries, newest first,
// each save's differences kept for Put back and Download. Merged over the built-in default by the
// fake's merge (configuration-merge.js). The browser suite's fake keeps the same in Python
// (tests_browser/fake_configuration.py); tests/fake-front-server-stage3.test.js and
// tests/python/test_fake_front_server_stage3.py hold both to the same answers.
//
// What the fake does not work out as the front server does: the history's lines. A save's entry
// carries one line, `put_back` (with Put back), `put_back_file` or `replaced_from_file` (with a file,
// by its group), else `{"what": "section", "how": "changed", "name": "Filaments"}`; a test that needs
// other lines adds its own entry (addEntry).
import { merged } from './configuration-merge.js';

const SAVE_ID = /^[a-z0-9]{20}$/;
const START_MS = Date.parse('2026-12-16T22:40:00Z');

export class KeptConfiguration {
  // def: the built-in default (configuration-default-2.json); group, name: the Onshape group's id
  // and name; user: the signed-in user's name, who saves; differences: those kept at the start.
  constructor({ def, group, name, user, differences = null }) {
    this.def = def;
    this.group = group;
    this.name = name;
    this.user = user;
    this.writes = 0;
    this.revision = null;
    this.differences = null;
    this.entries = [];            // heads, oldest first
    this.documents = new Map();   // entry: differences
    this.saves = new Map();       // save id: the revision it wrote
    if (differences) this.write(differences, { save: 'k0start0000000000000', by: 'Sam Rivera', lines: [] });
  }

  nextAt() { this.writes += 1; return new Date(START_MS + this.writes * 60_000).toISOString().replace('.000Z', 'Z'); }

  // One save written: the differences with `saved`, a new revision, its entry and document.
  write(differences, { save, by, at = this.nextAt(), putBack = null, fromFile = null, lines }) {
    const kept = { ...structuredClone(differences), saved: { save, by: { name: by }, at } };
    this.revision = `r${this.saves.size + 1}`;
    this.differences = kept;
    this.saves.set(save, this.revision);
    this.documents.set(save, kept);
    this.entries.push({ entry: save, at, by: { name: by }, kind: 'save', put_back: putBack, has_document: true, lines, ...(fromFile ? { from_file: fromFile } : {}) });
    return this.revision;
  }

  // The answer of GET /api/configuration?shape=new.
  answer() {
    return {
      configuration: merged(this.def, this.differences), differences: structuredClone(this.differences),
      default_version: this.def.default_version, name: this.name, revision: this.revision, unusable: null,
    };
  }

  // PUT /api/configuration with a format 2 body: [status, body] (a refusal as {code}, for the fake
  // to make into an error report).
  save(body) {
    if (!body || typeof body !== 'object' || !SAVE_ID.test(body.save ?? '') || !body.differences || typeof body.differences !== 'object') return [400, { code: 'front.bad_request' }];
    if (this.saves.has(body.save)) {
      const revision = this.saves.get(body.save);
      return [200, { revision, name: this.name, ...(revision !== this.revision ? { repeated: true } : {}) }];
    }
    if ((body.based_on ?? null) !== this.revision) return [409, { code: 'front.configuration_changed' }];
    const at = this.nextAt();
    const lines = this.linesOf(body);
    const fromFile = body.from_file ? { group: body.from_file.group, entry: body.from_file.entry } : null;
    const revision = this.write(body.differences, { save: body.save, by: this.user, at, putBack: body.put_back ?? null, fromFile, lines });
    return [200, { revision, name: this.name }];
  }

  linesOf(body) {
    if (body.put_back) {
      const head = this.entries.find((e) => e.entry === body.put_back);
      // as the front server writes it: the Onshape group's name, and the entry's time as `value`
      return [{ what: 'put_back', how: 'changed', name: this.name, ...(head ? { value: head.at } : {}) }];
    }
    if (body.from_file) {
      const file = body.from_file;
      return file.group === this.group
        ? [{ what: 'put_back_file', how: 'changed', name: this.name, file_name: file.file_name }]
        : [{ what: 'replaced_from_file', how: 'changed', name: this.name, value: file.group_name, file_name: file.file_name }];
    }
    return [{ what: 'section', how: 'changed', name: 'Filaments' }];
  }

  // Another user's save, written now: the page's next save on the revision it read meets 409.
  saveFirst({ differences, by = 'Sam Rivera', at, save = `other${String(this.saves.size + 1).padStart(15, '0')}`, lines = [{ what: 'section', how: 'changed', name: 'Filaments' }] }) {
    return this.write(differences, { save, by, at: at ?? this.nextAt(), lines });
  }

  // An entry of the test's own (a printer's, PenguinSlicer's, or a save with lines of its choosing),
  // with its differences when it is a save; placed by `at` among the others.
  addEntry(head, differences = null) {
    this.entries.push({ put_back: null, has_document: Boolean(differences), ...head });
    this.entries.sort((a, b) => (a.at < b.at ? -1 : a.at > b.at ? 1 : 0));
    if (differences) this.documents.set(head.entry, structuredClone(differences));
  }

  // GET /api/configuration/history.
  history() { return { entries: [...this.entries].reverse() }; }

  // GET /api/configuration/history/<entry>: [status, body].
  entry(id) {
    if (!SAVE_ID.test(id)) return [400, { code: 'front.bad_request' }];
    if (!this.documents.has(id)) return [404, { code: 'front.configuration_save_unknown' }];
    return [200, { entry: id, differences: structuredClone(this.documents.get(id)) }];
  }

  // GET /api/configuration/history/<entry>/file: [status, body, headers], the configuration as it was
  // after that entry (the newest save's differences at or before it; empty differences when none).
  file(id) {
    if (!SAVE_ID.test(id)) return [400, { code: 'front.bad_request' }, {}];
    const at = this.entries.findIndex((e) => e.entry === id);
    if (at < 0) return [404, { code: 'front.configuration_save_unknown' }, {}];
    const head = this.entries[at];
    const save = this.entries.slice(0, at + 1).reverse().find((e) => this.documents.has(e.entry));
    // the entry's day in Pacific time (the fake's times are in December: eight hours behind UTC)
    const day = head.at.length === 10 ? head.at : new Date(Date.parse(head.at) - 8 * 3_600_000).toISOString().slice(0, 10);
    const body = {
      kind: 'penguinslicer_configuration', format: 1, group: this.group, group_name: this.name, entry: id, at: head.at, by: head.by,
      default_version: this.def.default_version, differences: save ? structuredClone(this.documents.get(save.entry)) : { format: 2 },
    };
    return [200, body, { 'Content-Disposition': `attachment; filename="penguinslicer-${this.group}-${day}.json"` }];
  }
}
