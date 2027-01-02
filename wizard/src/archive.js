// A zip archive from outside, read without trusting what it says of itself: the files of an import from
// Bambu Studio or Orca Slicer (config/slicer-import/preset-files.js) and a design file Claude sends
// (wizard/engine/design-file/).
//
//   isZip(bytes)                    whether the bytes begin as an archive's do
//   entriesOf(bytes)                the archive's entries, from its central directory, at most
//                                   MAX_ENTRIES: [{name, flags, method, crc, packed, at}]. A name is
//                                   to be compared, never used as a path
//   unpacked(bytes, entry, limit)   resolves to an entry's bytes, at most `limit`, counted as they are
//                                   unpacked
//
// A reader holds the bytes it unpacks of one choice of files to MAX_UNPACKED_BYTES together. What cannot
// be read is thrown as an ArchiveFault, whose `fault` is 'damaged', 'locked' or 'too_large'.
export const MAX_ENTRIES = 1000;
export const MAX_UNPACKED_BYTES = 32 * 1024 * 1024;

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

export class ArchiveFault extends Error {
  constructor(fault) { super(fault); this.fault = fault; }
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
export function entriesOf(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let end = -1;
  for (let at = bytes.length - END_BYTES; at >= 0 && at >= bytes.length - END_BYTES - WHOLE_16; at -= 1) {
    if (view.getUint32(at, true) === END && at + END_BYTES + view.getUint16(at + 20, true) === bytes.length) { end = at; break; }
  }
  if (end < 0) throw new ArchiveFault('damaged');
  const count = view.getUint16(end + 10, true);
  const start = view.getUint32(end + 16, true);
  // an archive over several disks, or of the large form (zip64), is none either program writes
  if (view.getUint16(end + 4, true) !== 0 || view.getUint16(end + 8, true) !== count || count === WHOLE_16 || start === WHOLE_32) throw new ArchiveFault('damaged');
  if (count > MAX_ENTRIES) throw new ArchiveFault('too_large');
  const entries = [];
  let at = start;
  for (let n = 0; n < count; n += 1) {
    if (at + CENTRAL_BYTES > end || view.getUint32(at, true) !== CENTRAL) throw new ArchiveFault('damaged');
    const nameBytes = view.getUint16(at + 28, true);
    const next = at + CENTRAL_BYTES + nameBytes + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
    if (next > end) throw new ArchiveFault('damaged');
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

async function inflated(packed, limit) {
  const reader = new Blob([packed]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
  const pieces = [];
  let size = 0;
  for (;;) {
    let step;
    try { step = await reader.read(); } catch { throw new ArchiveFault('damaged'); }
    if (step.done) break;
    size += step.value.length;
    if (size > limit) { reader.cancel().catch(() => {}); throw new ArchiveFault('too_large'); }
    pieces.push(step.value);
  }
  const whole = new Uint8Array(size);
  let at = 0;
  for (const piece of pieces) { whole.set(piece, at); at += piece.length; }
  return whole;
}

export async function unpacked(bytes, entry, limit) {
  if (entry.flags & ENCRYPTED) throw new ArchiveFault('locked');
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (entry.at + LOCAL_BYTES > bytes.length || view.getUint32(entry.at, true) !== LOCAL) throw new ArchiveFault('damaged');
  const from = entry.at + LOCAL_BYTES + view.getUint16(entry.at + 26, true) + view.getUint16(entry.at + 28, true);
  if (from + entry.packed > bytes.length) throw new ArchiveFault('damaged');
  const packed = bytes.subarray(from, from + entry.packed);
  let whole;
  if (entry.method === STORED) {
    if (packed.length > limit) throw new ArchiveFault('too_large');
    whole = packed;
  } else if (entry.method === DEFLATED) whole = await inflated(packed, limit);
  else throw new ArchiveFault('damaged');
  if (crc32(whole) !== entry.crc) throw new ArchiveFault('damaged');
  return whole;
}

export const isZip = (bytes) => bytes[0] === 0x50 && bytes[1] === 0x4b;
