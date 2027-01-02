// The storage module: every read and write of the browser's storage goes through it, so that a
// refusal is handled in one place (wizard/README-details.md, "What the browser keeps" and "Which
// plate a tab shows"). The browser's storage is the record of a user's parts and plate; nothing on
// a server is. Each change is written at once, so a refresh at any moment loses nothing.
//
// The records, each under its key in the storage seam (src/seams/browser-storage.js):
//   owner                                  the user.id the stored work belongs to
//   uploadUnits                            the user's small choice
//   currentGroup                           written by a page of before; never read, and cleared
//                                          with a different user's work
//   plates/<plate_id>                      a plate: its user and `group`, the configuration its
//                                          target is of, its parts (each part's
//                                          sha256, units, name, record, whether its bytes are
//                                          saved and, for a part with settings of its own, its
//                                          `changes`, in the form of the plate's, with `raft_sets`
//                                          beside them, those its raft gives), its instances, its settings (filament and
//                                          profile by name, with the configuration's ids beside
//                                          them, config_filament_id and config_profile_id, once a
//                                          configuration of the new form named them; every
//                                          change), its slice, its step,
//                                          whether advanced settings is open, and the time last used;
//                                          from several printers, once set, the plate's target
//                                          (`target`: {printer, name} or {printer_type: {printer,
//                                          nozzle_flow}}), the nozzle chosen (`nozzle`:
//                                          {diameter_mm, flow}), whether that nozzle is the one
//                                          chosen by default, not picked by the user
//                                          (`nozzle_preselected`: true, else absent or false; a
//                                          plate stored before it was kept has none and keeps its
//                                          nozzle) and its sliced plates per printer
//                                          type and nozzle (`slices`: {"<printer>|<nozzle_flow>":
//                                          <slice id>}); a plate without them has none yet
//                                          and the build plate (`build_plate`, build-plate.js's
//                                          word; null on a new plate until it is settled, and
//                                          absent, which means Textured PEI, from a plate stored
//                                          before it was kept)
//   build_plates                           the build plate the user last picked for each printer,
//                                          {"printer/<id>" or "model/<model>": <word>}
//   lastPrinter/<group>                    the printer id of the user's last accepted send in
//                                          a configuration, written by a page of before and read
//                                          only while the front server names no last printer
//   part-bytes/<plate_id>/<sha256>.<units> one part's bytes, exactly as they arrived
//   seen_endings                           the printer's last endings this user has been shown
//                                          the badge of, and has seen, for the news window
//                                          (seen-endings.js)
// A part's bytes are a record of their own, so that a change to the layout or the settings
// rewrites a few kilobytes and never the plate's parts, which may reach 190 MB.
//
// Each tab works with its own plate. The tab names its plate in its sessionStorage (the tab seam),
// which survives a refresh and the page's own reload and dies with the tab, and holds the plate's
// lock (the locks seam, the browser's Web Locks), which the browser releases when the tab closes
// or crashes. A newly opened tab takes up the user's most recently used stored plate, of whichever
// configuration, that no tab holds and that was used less than PLATE_UNUSED_H ago; otherwise it
// begins an empty plate. A stored plate that no tab holds and that has not been used for PLATE_UNUSED_H is
// dropped, checked when any page opens.

import { stepIndex } from './panel/steps.js';

export const PLATE_UNUSED_H = 12;
// The format of a stored plate. A page leaves alone a plate of a format it does not know, which a
// later release's page wrote.
export const PLATE_FORMAT = 1;

const TAB_PLATE = 'penguinslicer.plate_id';
// Set in the tab once the storage holds `owner`: only then does a missing `owner` mean the
// storage was cleared, and not that the browser would not open it on an earlier load.
const TAB_STORED = 'penguinslicer.owner_stored';
// Set in the tab just before the page reloads itself for a new version, and cleared by the next
// load, which then says nothing (wizard/README-details.md, "Reloading for a new version"). In the
// tab and not in the shared records, so that another tab opening at that moment never takes it.
const TAB_SELF_RELOAD = 'penguinslicer.self_reload';
const PLATES = 'plates/';
const BYTES = 'part-bytes/';
const CHOICES = ['uploadUnits', 'currentGroup'];
const SEEN_ENDINGS = 'seen_endings';
const BUILD_PLATES = 'build_plates';
const LAST_PRINTER = 'lastPrinter/';
export const lastPrinterKey = (group) => `${LAST_PRINTER}${group}`;

export const plateLock = (plateId) => `penguinslicer-plate/${plateId}`;
const plateKey = (plateId) => `${PLATES}${plateId}`;
const bytesKey = (plateId, sha256, units) => `${BYTES}${plateId}/${sha256}.${units}`;
const partKey = (sha256, units) => `${sha256}.${units}`;

function emptyPlate(plateId, user, group, now, settings = null) {
  return {
    format: PLATE_FORMAT, plate_id: plateId, user, group, parts: [], instances: [],
    settings: settings ?? { filament: null, profile: null, changes: {} },
    slice: null, step: 'parts', advanced: false, last_used_ms: now,
    build_plate: null,
  };
}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const nameOrNull = (v) => v === null || typeof v === 'string';
const objectOrAbsent = (v) => v === undefined || v === null || isObject(v);

// Whether a stored plate of PLATE_FORMAT, under the key of `plateId`, has the shape the page
// takes up and opens: anything else would throw while the page opens, or open a panel with no
// step shown (a step not one of the five) or a filament or profile that is no name.
function readable(p, plateId) {
  return p.plate_id === plateId && typeof p.user === 'string' && typeof p.group === 'string'
    && Array.isArray(p.parts) && p.parts.every((part) => isObject(part) && typeof part.sha256 === 'string' && typeof part.units === 'string')
    && Array.isArray(p.instances)
    && isObject(p.settings) && isObject(p.settings.changes)
    && nameOrNull(p.settings.filament) && nameOrNull(p.settings.profile)
    && stepIndex(p.step) !== -1 && Number.isFinite(p.last_used_ms)
    && objectOrAbsent(p.target) && objectOrAbsent(p.nozzle) && objectOrAbsent(p.slices);
}

const failure = (err) => `${err && err.name ? err.name : 'Error'}: ${err && err.message ? err.message : String(err)}`;

// createStorage({openRecords, locks, tab, clock, newId, report}):
//   openRecords()  the storage seam's opening: resolves to {get, put, delete, keys}, or rejects
//                  when the browser will not give the page its storage
//   locks          the locks seam ({tryHold(name), held()}), or null where the browser has none
//                  (a page not served over HTTPS or from localhost): then a tab keeps its own
//                  plate through a refresh and never takes up another
//   tab            the tab seam ({get(name), set(name, value)}), the tab's sessionStorage
//   newId()        a new plate_id, a random UUID
//   report(what, {part_sha256, detail})  a failure report about the page itself
export function createStorage({ openRecords, locks, tab, clock, newId, report }) {
  let records = null;          // null when the browser will not give the page its storage
  let plate = null;
  let seenPlate = null;        // the plate revision() last saw, and its number
  let plateRevision = 0;
  let release = null;
  let writing = Promise.resolve();
  let plateRefusalReported = false;
  let plateStored = false;     // whether the plate's last write was stored
  const unsaved = new Map();   // the bytes of parts the browser refused to store, by sha256.units

  const keepsWork = () => records !== null && plateStored && unsaved.size === 0;

  // Writes in the order asked, each after the one before it, so the last change is the one kept.
  // A write the browser refuses resolves to false.
  function queue(work) {
    const done = writing.then(() => (records ? work(records) : false)).then((r) => r !== false, (err) => err);
    writing = done.then(() => undefined);
    return done;
  }

  async function writePlate() {
    const copy = structuredClone(plate);
    const outcome = await queue((r) => r.put(plateKey(copy.plate_id), copy));
    plateStored = outcome === true;
    if (outcome !== true && outcome !== false && !plateRefusalReported) {
      plateRefusalReported = true;
      report('storage_refused', { detail: `writing the plate: ${failure(outcome)}` });
    }
    return outcome === true;
  }

  async function dropPlate(plateId) {
    await queue(async (r) => {
      const keys = await r.keys();
      for (const key of keys) {
        if (key === plateKey(plateId) || key.startsWith(`${BYTES}${plateId}/`)) await r.delete(key);
      }
    });
  }

  async function hold(plateId) {
    if (!locks) return () => {};
    return locks.tryHold(plateLock(plateId));
  }

  // The stored plates of this page's format, {plates, unreadable}: `unreadable` names, by the
  // plate_id in their key, the plates of this format whose shape the page cannot use. A plate of
  // another format is in neither: a later release's page wrote it.
  async function readPlates() {
    const keys = await records.keys();
    const plates = [];
    const unreadable = [];
    for (const key of keys) {
      if (!key.startsWith(PLATES)) continue;
      const value = await records.get(key);
      if (!value || value.format !== PLATE_FORMAT) continue;
      if (readable(value, key.slice(PLATES.length))) plates.push(value);
      else unreadable.push(key.slice(PLATES.length));
    }
    return { plates, unreadable };
  }

  // Takes a stored plate into this tab: its parts whose bytes were never saved are gone with the
  // page that held them in memory.
  function takeUp(stored) {
    return { ...stored, parts: stored.parts.filter((p) => p.saved !== false) };
  }

  return {
    // Opens the storage for `user` and gives the tab its plate and the configuration in use:
    //   {plate, group, selfReload}
    // selfReload: this load is the page's own reload for a new version (markSelfReload), told once.
    // `configurations` is every configuration of the user's ([{id, name}], from /api/me). The plate
    // is taken whatever configuration it is of: `group` is the plate's while the user has it, else
    // the first of `configurations`. The stored plate keeps the one it names until its target is
    // settled (plate-target.js).
    async begin({ user, configurations }) {
      const now = clock.now();
      const selfReload = tab.get(TAB_SELF_RELOAD) === '1';
      if (selfReload) tab.set(TAB_SELF_RELOAD, '');
      try {
        records = await openRecords();
      } catch (err) {
        records = null;
        report('storage_refused', { detail: `opening the browser's storage: ${failure(err)}` });
      }
      const named = tab.get(TAB_PLATE);
      let own = null;
      let candidates = [];
      if (records) {
        try {
          const owner = await records.get('owner');
          if (owner === undefined && named && tab.get(TAB_STORED)) {
            report('storage_cleared', { detail: 'the owner record is gone while the tab still names its plate' });
          }
          // A different user's sign-in clears every stored plate, the plates other open tabs hold
          // included: they are the other user's work, and a page for the new user never shows it.
          if (owner !== undefined && owner !== user) {
            for (const key of await records.keys()) {
              if (key.startsWith(PLATES) || key.startsWith(BYTES) || key.startsWith(LAST_PRINTER) || CHOICES.includes(key) || key === SEEN_ENDINGS || key === BUILD_PLATES) await records.delete(key);
            }
          }
          if (owner !== user) await records.put('owner', user);
          tab.set(TAB_STORED, '1');
          // Drop every plate no tab holds and unused for PLATE_UNUSED_H.
          const held = locks ? await locks.held() : new Set();
          const fresh = [];
          const { plates, unreadable } = await readPlates();
          // A plate of this format the page cannot read is dropped unless a tab holds it.
          const dropped = unreadable.filter((id) => !held.has(plateLock(id)));
          for (const id of dropped) await dropPlate(id);
          if (dropped.length) {
            report('page_failed', { detail: `${dropped.length} stored plate${dropped.length === 1 ? '' : 's'} of format ${PLATE_FORMAT} the page could not read, dropped` });
          }
          for (const p of plates) {
            const unused = now - p.last_used_ms >= PLATE_UNUSED_H * 3600 * 1000;
            if (unused && !held.has(plateLock(p.plate_id))) await dropPlate(p.plate_id);
            else fresh.push(p);
          }
          own = named ? fresh.find((p) => p.plate_id === named && p.user === user) ?? null : null;
          candidates = fresh
            .filter((p) => p.user === user && p.plate_id !== named && !held.has(plateLock(p.plate_id)))
            .sort((a, b) => b.last_used_ms - a.last_used_ms);
        } catch (err) {
          report('storage_refused', { detail: `reading the browser's storage: ${failure(err)}` });
          own = null;
          candidates = [];
        }
      }
      // The tab's own plate first (unless a duplicated tab's original holds it), then the most
      // recently used plate no tab holds, then an empty plate.
      const tries = [...(own ? [own] : []), ...(locks ? candidates : [])];
      for (const candidate of tries) {
        const releaseIt = await hold(candidate.plate_id);
        if (releaseIt) {
          release = releaseIt;
          plate = { ...takeUp(candidate), last_used_ms: now };
          break;
        }
      }
      if (!plate) {
        const plateId = newId();
        release = await hold(plateId);
        plate = emptyPlate(plateId, user, configurations[0].id, now);
      }
      tab.set(TAB_PLATE, plate.plate_id);
      await writePlate();
      const group = configurations.some((c) => c.id === plate.group) ? plate.group : configurations[0].id;
      return { plate: structuredClone(plate), group, selfReload };
    },

    // Waits for every write asked for so far, so that the reloaded page finds the plate as this one
    // left it; then, when a reload would keep the tab's work (reloadKeepsWork), notes in the tab
    // that the page is about to reload itself and resolves to true. Otherwise it notes nothing and
    // resolves to false: the page does not reload.
    async markSelfReload() {
      await writing;
      if (!keepsWork()) return false;
      tab.set(TAB_SELF_RELOAD, '1');
      return true;
    },

    // Whether a reload would find the tab's work as it stands: the storage open, the plate's last
    // write stored, and no part whose bytes the browser refused (those live only in this page's
    // memory). The page's own reload for a new version waits while it would not.
    reloadKeepsWork: () => keepsWork(),

    // The tab's plate as it stands, in memory.
    plate: () => structuredClone(plate),
    // A number that moves on whenever the plate changes, so that what is worked out from the plate
    // can be kept until it does: every change of the plate here makes a new plate object.
    revision() {
      if (plate !== seenPlate) { seenPlate = plate; plateRevision += 1; }
      return plateRevision;
    },

    // Changes the plate and writes it at once; the time last used moves on.
    async update(patch) {
      plate = { ...plate, ...structuredClone(patch), last_used_ms: clock.now() };
      return writePlate();
    },

    // Adds a part to the plate: its bytes first, then the plate. A part whose bytes the browser
    // refuses is still added, marked unsaved and kept in memory, with one storage_refused report.
    // Resolves to {saved}.
    async addPart(part, bytes) {
      const key = partKey(part.sha256, part.units);
      let saved = false;
      if (records) {
        const outcome = await queue((r) => r.put(bytesKey(plate.plate_id, part.sha256, part.units), bytes));
        saved = outcome === true;
        if (!saved && outcome !== false) {
          report('storage_refused', { part_sha256: part.sha256, detail: `writing a part's bytes: ${failure(outcome)}` });
        }
      }
      if (!saved) unsaved.set(key, bytes);
      plate = { ...plate, parts: [...plate.parts, { ...part, saved }], last_used_ms: clock.now() };
      await writePlate();
      return { saved };
    },

    async removePart(sha256, units) {
      const plateId = plate.plate_id;
      unsaved.delete(partKey(sha256, units));
      plate = { ...plate, parts: plate.parts.filter((p) => !(p.sha256 === sha256 && p.units === units)), last_used_ms: clock.now() };
      await queue((r) => r.delete(bytesKey(plateId, sha256, units)));
      return writePlate();
    },

    // A part's bytes, exactly as they arrived, or null when the plate has no such part.
    async partBytes(sha256, units) {
      const key = partKey(sha256, units);
      if (unsaved.has(key)) return unsaved.get(key);
      if (!records) return null;
      await writing;
      try {
        return (await records.get(bytesKey(plate.plate_id, sha256, units))) ?? null;
      } catch {
        return null;
      }
    },

    // Drops this tab's plate and begins an empty one with a new plate_id, of the same
    // configuration, keeping the filament, the profile and the changes when `keepSettings`.
    // The old plate is dropped while this tab still holds its lock, and only then let go, so no
    // tab opening meanwhile can take up a plate whose records are being deleted.
    async newPlate({ keepSettings = false } = {}) {
      const old = plate;
      unsaved.clear();
      await dropPlate(old.plate_id);
      if (release) release();
      release = null;
      const plateId = newId();
      release = await hold(plateId);
      plate = emptyPlate(plateId, old.user, old.group, clock.now(), keepSettings ? structuredClone(old.settings) : null);
      tab.set(TAB_PLATE, plateId);
      await writePlate();
      return structuredClone(plate);
    },

    // The user's small choice: 'uploadUnits'.
    async choice(name) {
      if (!records) return null;
      await writing;
      try { return (await records.get(name)) ?? null; } catch { return null; }
    },
    async setChoice(name, value) {
      return queue((r) => r.put(name, value));
    },

    // The record `seen_endings` (seen-endings.js): its value as stored, or null when the browser
    // gives the page no storage, refuses the read, or holds none.
    async seenEndings() {
      if (!records) return null;
      await writing;
      try { return (await records.get(SEEN_ENDINGS)) ?? null; } catch { return null; }
    },
    // Writes it; resolves to whether it was stored.
    setSeenEndings: (value) => queue((r) => r.put(SEEN_ENDINGS, structuredClone(value))).then((outcome) => outcome === true),

    // Several printers: the plate's target, the nozzle chosen, its configuration and its sliced
    // plates per printer type and nozzle, {target, nozzle, nozzle_preselected, group, slices}, each
    // but `group` null (slices {}, nozzle_preselected false) until set.
    plateTarget: () => ({
      group: plate.group,
      target: structuredClone(plate.target ?? null),
      nozzle: structuredClone(plate.nozzle ?? null),
      nozzle_preselected: plate.nozzle_preselected === true,
      slices: structuredClone(plate.slices ?? {}),
    }),
    // Sets the target and the nozzle chosen together (the nozzle is set whenever the target is),
    // or the nozzle alone (the user's choice on the Nozzle menu), with whether the nozzle is
    // preselected and the id of the target's configuration when given; written at once.
    setPlateTarget({ target, nozzle, nozzle_preselected: preselected, group }) {
      const patch = { nozzle: structuredClone(nozzle ?? null) };
      if (group != null) patch.group = group;
      if (target !== undefined) patch.target = structuredClone(target);
      if (preselected !== undefined) patch.nozzle_preselected = preselected === true;
      plate = { ...plate, ...patch, last_used_ms: clock.now() };
      return writePlate();
    },
    // The plate's build plate: null while none is settled, Textured PEI for a plate stored before.
    buildPlate: () => (plate.build_plate === undefined ? 'textured_plate' : plate.build_plate),
    // The build plates the user last picked, by printer.
    async buildPlates() {
      if (!records) return {};
      await writing;
      try {
        const value = await records.get(BUILD_PLATES);
        return isObject(value) ? value : {};
      } catch { return {}; }
    },
    setBuildPlates: (value) => queue((r) => r.put(BUILD_PLATES, structuredClone(value))),

    // The slice id of one printer type and nozzle (sliceKey of printer-choice.js), or null to
    // forget it; written at once.
    setPlateSlice(key, sliceId) {
      const slices = { ...(plate.slices ?? {}) };
      if (sliceId === null) delete slices[key];
      else slices[key] = sliceId;
      plate = { ...plate, slices, last_used_ms: clock.now() };
      return writePlate();
    },

    // The printer id this browser kept, before the front server did, of the user's last accepted
    // send in a configuration, or null. Read only, while /api/me names no last printer.
    async lastPrinter(group) {
      if (!records) return null;
      await writing;
      try {
        const value = await records.get(lastPrinterKey(group));
        return typeof value === 'string' ? value : null;
      } catch { return null; }
    },

    // Resolves once every write asked for so far is done.
    written: () => writing,
  };
}
