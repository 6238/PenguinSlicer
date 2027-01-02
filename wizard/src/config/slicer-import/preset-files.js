// The files of an import from Bambu Studio or Orca Slicer, read in the page: the six kinds of file, and
// the JSON inside the ones that are zip archives (the design of Fri 2027-01-01, "Reading the files").
// The files come from outside, so a file is held to the limits below and the archive reader's
// (src/archive.js) before its bytes are used: the number of entries, the bytes of one preset, and the
// bytes unpacked over all the files of one choice, counted as they are unpacked and never taken from
// what the archive says of itself. An
// entry's name only says whether it is JSON: it is kept nowhere and told to nobody.
//
//   fileKindOf(name)            'json', 'zip', 'bbscfg', 'bbsflmt', 'orca_printer' or 'orca_filament'
//                               from the file's extension, or null
//   programOf(kinds)            'bambu_studio' or 'orca_slicer' when the kinds of file name one
//                               program and not the other, else null
//   readPresetFiles(files)      resolves to {texts: [{file, text}], faults: [{file, fault}]}: the JSON
//                               texts of the files in the order given, `file` being the file's name as
//                               the user's computer shows it, and for each file not read its fault,
//                               one of FILE_FAULTS
import { ArchiveFault, MAX_ENTRIES, MAX_UNPACKED_BYTES, entriesOf, isZip, unpacked } from '../../archive.js';

export { MAX_ENTRIES, MAX_UNPACKED_BYTES };
export const MAX_PRESET_BYTES = 1024 * 1024;
export const FILE_FAULTS = Object.freeze(['kind', 'unreadable', 'damaged', 'locked', 'too_large', 'empty']);

const KINDS = ['json', 'zip', 'bbscfg', 'bbsflmt', 'orca_printer', 'orca_filament'];
export const ACCEPT = KINDS.map((kind) => `.${kind}`).join(',');

export function fileKindOf(name) {
  const at = String(name).lastIndexOf('.');
  const kind = at < 0 ? '' : String(name).slice(at + 1).toLowerCase();
  return KINDS.includes(kind) ? kind : null;
}

export function programOf(kinds) {
  const bambu = kinds.some((k) => k === 'bbscfg' || k === 'bbsflmt');
  const orca = kinds.some((k) => k === 'orca_printer' || k === 'orca_filament');
  if (bambu === orca) return null;
  return bambu ? 'bambu_studio' : 'orca_slicer';
}

// Whether an entry may be a preset: JSON, and neither the list of a bundle's contents (which names
// the user's account) nor the file macOS adds beside each.
function mayBePreset(name) {
  const base = name.split(/[\\/]/).pop();
  return /\.json$/i.test(base) && base.toLowerCase() !== 'bundle_structure.json' && !base.startsWith('._');
}

const textOf = (bytes) => new TextDecoder().decode(bytes);

// Whether a file's bytes are JSON and no archive, whatever its ending says: programs have written a
// plain preset under an archive's ending.
const isJson = (bytes) => textOf(bytes.subarray(0, 64)).trimStart().startsWith('{');

export async function readPresetFiles(files) {
  const texts = [];
  const faults = [];
  let left = MAX_UNPACKED_BYTES;
  for (const file of files) {
    const kind = fileKindOf(file.name);
    try {
      if (kind === null) throw new ArchiveFault('kind');
      if (file.size > MAX_UNPACKED_BYTES) throw new ArchiveFault('too_large');
      let bytes;
      try { bytes = new Uint8Array(await file.arrayBuffer()); } catch { throw new ArchiveFault('unreadable'); }
      const own = [];
      const take = (whole) => { left -= whole.length; if (left < 0) throw new ArchiveFault('too_large'); own.push({ file: file.name, text: textOf(whole) }); };
      if (kind === 'json' ? !isZip(bytes) : isJson(bytes)) {
        if (bytes.length > MAX_PRESET_BYTES) throw new ArchiveFault('too_large');
        take(bytes);
      } else {
        for (const entry of entriesOf(bytes).filter((e) => mayBePreset(e.name))) take(await unpacked(bytes, entry, Math.min(MAX_PRESET_BYTES, left)));
        if (!own.length) throw new ArchiveFault('empty');
      }
      texts.push(...own);
    } catch (error) {
      if (!(error instanceof ArchiveFault)) throw error;
      faults.push({ file: file.name, fault: error.fault });
    }
  }
  return { texts, faults };
}
