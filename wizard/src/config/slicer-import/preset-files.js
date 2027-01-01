// The files of an import from Bambu Studio or Orca Slicer, read in the page: the six kinds of file, and
// the JSON inside the ones that are zip archives (the design of Fri 2027-01-01, "Reading the files").
// The files come from outside, so a file is held to the limits below before its bytes are used: the
// number of entries, the bytes of one preset, and the bytes unpacked over all the files of one
// choice, counted as they are unpacked and never taken from what the archive says of itself. An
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
export const MAX_ENTRIES = 1000;
export const MAX_UNPACKED_BYTES = 32 * 1024 * 1024;
export const MAX_PRESET_BYTES = 1024 * 1024;
export const FILE_FAULTS = Object.freeze(['kind', 'unreadable', 'damaged', 'locked', 'too_large', 'empty']);

const KINDS = ['json', 'zip', 'bbscfg', 'bbsflmt', 'orca_printer', 'orca_filament'];
export const ACCEPT = KINDS.map((kind) => `.${kind}`).join(',');

const END = 0x06054b50;
const CENTRAL = 0x02014b50;
const LOCAL = 0x04034b50;
const END_BYTES = 22;
const CENTRAL_BYTES = 46;
const LOCAL_BYTES = 30;
const WHOLE_16 = 0xffff;
const WHOLE_32 = 0xffffffff;
const ENCRYPTED = 0x1 | 0x40;
const STORED = 0;
const DEFLATED = 8;

class Fault extends Error {
  constructor(fault) { super(fault); this.fault = fault; }
}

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

const CRC_ROW = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
function crc32(bytes) {
  let c = WHOLE_32;
  for (const b of bytes) c = CRC_ROW[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ WHOLE_32) >>> 0;
}

// The archive's entries from its central directory: {method, crc, packed, name's bytes, at}.
function entriesOf(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let end = -1;
  for (let at = bytes.length - END_BYTES; at >= 0 && at >= bytes.length - END_BYTES - WHOLE_16; at -= 1) {
    if (view.getUint32(at, true) === END && at + END_BYTES + view.getUint16(at + 20, true) === bytes.length) { end = at; break; }
  }
  if (end < 0) throw new Fault('damaged');
  const count = view.getUint16(end + 10, true);
  const start = view.getUint32(end + 16, true);
  // an archive over several disks, or of the large form (zip64), is none either program writes
  if (view.getUint16(end + 4, true) !== 0 || view.getUint16(end + 8, true) !== count || count === WHOLE_16 || start === WHOLE_32) throw new Fault('damaged');
  if (count > MAX_ENTRIES) throw new Fault('too_large');
  const entries = [];
  let at = start;
  for (let n = 0; n < count; n += 1) {
    if (at + CENTRAL_BYTES > end || view.getUint32(at, true) !== CENTRAL) throw new Fault('damaged');
    const nameBytes = view.getUint16(at + 28, true);
    const next = at + CENTRAL_BYTES + nameBytes + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
    if (next > end) throw new Fault('damaged');
    entries.push({
      flags: view.getUint16(at + 8, true),
      method: view.getUint16(at + 10, true),
      crc: view.getUint32(at + 16, true),
      packed: view.getUint32(at + 20, true),
      at: view.getUint32(at + 42, true),
      name: new TextDecoder().decode(bytes.subarray(at + CENTRAL_BYTES, at + CENTRAL_BYTES + nameBytes)),
    });
    at = next;
  }
  return entries;
}

// Whether an entry may be a preset: JSON, and neither the list of a bundle's contents (which names
// the user's account) nor the file macOS adds beside each.
function mayBePreset(name) {
  const base = name.split(/[\\/]/).pop();
  return /\.json$/i.test(base) && base.toLowerCase() !== 'bundle_structure.json' && !base.startsWith('._');
}

async function inflated(packed, limit) {
  const reader = new Blob([packed]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
  const pieces = [];
  let size = 0;
  for (;;) {
    let step;
    try { step = await reader.read(); } catch { throw new Fault('damaged'); }
    if (step.done) break;
    size += step.value.length;
    if (size > limit) { reader.cancel().catch(() => {}); throw new Fault('too_large'); }
    pieces.push(step.value);
  }
  const whole = new Uint8Array(size);
  let at = 0;
  for (const piece of pieces) { whole.set(piece, at); at += piece.length; }
  return whole;
}

async function unpacked(bytes, entry, limit) {
  if (entry.flags & ENCRYPTED) throw new Fault('locked');
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (entry.at + LOCAL_BYTES > bytes.length || view.getUint32(entry.at, true) !== LOCAL) throw new Fault('damaged');
  const from = entry.at + LOCAL_BYTES + view.getUint16(entry.at + 26, true) + view.getUint16(entry.at + 28, true);
  if (from + entry.packed > bytes.length) throw new Fault('damaged');
  const packed = bytes.subarray(from, from + entry.packed);
  let whole;
  if (entry.method === STORED) {
    if (packed.length > limit) throw new Fault('too_large');
    whole = packed;
  } else if (entry.method === DEFLATED) whole = await inflated(packed, limit);
  else throw new Fault('damaged');
  if (crc32(whole) !== entry.crc) throw new Fault('damaged');
  return whole;
}

const textOf = (bytes) => new TextDecoder().decode(bytes);

// Whether a file's bytes are JSON and no archive, whatever its ending says: programs have written a
// plain preset under an archive's ending.
const isJson = (bytes) => textOf(bytes.subarray(0, 64)).trimStart().startsWith('{');
const isZip = (bytes) => bytes[0] === 0x50 && bytes[1] === 0x4b;

export async function readPresetFiles(files) {
  const texts = [];
  const faults = [];
  let left = MAX_UNPACKED_BYTES;
  for (const file of files) {
    const kind = fileKindOf(file.name);
    try {
      if (kind === null) throw new Fault('kind');
      if (file.size > MAX_UNPACKED_BYTES) throw new Fault('too_large');
      let bytes;
      try { bytes = new Uint8Array(await file.arrayBuffer()); } catch { throw new Fault('unreadable'); }
      const own = [];
      const take = (whole) => { left -= whole.length; if (left < 0) throw new Fault('too_large'); own.push({ file: file.name, text: textOf(whole) }); };
      if (kind === 'json' ? !isZip(bytes) : isJson(bytes)) {
        if (bytes.length > MAX_PRESET_BYTES) throw new Fault('too_large');
        take(bytes);
      } else {
        for (const entry of entriesOf(bytes).filter((e) => mayBePreset(e.name))) take(await unpacked(bytes, entry, Math.min(MAX_PRESET_BYTES, left)));
        if (!own.length) throw new Fault('empty');
      }
      texts.push(...own);
    } catch (error) {
      if (!(error instanceof Fault)) throw error;
      faults.push({ file: file.name, fault: error.fault });
    }
  }
  return { texts, faults };
}
