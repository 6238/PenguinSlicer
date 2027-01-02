// A picture's pixels as a PNG, on white. The colours are few (flat faces, lines and a ground), so the
// file holds a table of them: as many as 256 entries hold, each channel in steps as fine as that
// allows.
import { crc32, deflateSync } from 'node:zlib';

const SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const MOST = 256;

function chunk(type, data) {
  const out = Buffer.alloc(data.length + 12);
  out.writeUInt32BE(data.length, 0);
  out.write(type, 4, 'latin1');
  out.set(data, 8);
  out.writeUInt32BE(crc32(out.subarray(4, data.length + 8)), data.length + 8);
  return out;
}

// Each pixel's place in the table and the table, with channels in steps of 2^(8 - bits).
function indexed(rgb, bits) {
  const step = 2 ** (8 - bits);
  const near = (v) => Math.min(255, Math.round(v / step) * step);
  const places = new Map();
  const at = new Uint8Array(rgb.length / 3);
  for (let i = 0; i < at.length; i += 1) {
    const colour = (near(rgb[i * 3]) << 16) | (near(rgb[i * 3 + 1]) << 8) | near(rgb[i * 3 + 2]);
    let place = places.get(colour);
    if (place === undefined) {
      if (places.size === MOST) return null;
      place = places.size;
      places.set(colour, place);
    }
    at[i] = place;
  }
  return { at, table: Buffer.from([...places.keys()].flatMap((c) => [(c >> 16) & 255, (c >> 8) & 255, c & 255])) };
}

export function pngOf({ width, height, pixels }) {
  const rgb = new Uint8Array(width * height * 3);
  for (let i = 0; i < width * height; i += 1) {
    const cover = pixels[i * 4 + 3] / 255;
    for (let k = 0; k < 3; k += 1) rgb[i * 3 + k] = Math.round(pixels[i * 4 + k] * cover + 255 * (1 - cover));
  }
  let found = null;
  // (at 2 bits a channel there are 125 colours at most)
  for (let bits = 8; !found; bits -= 1) found = indexed(rgb, bits);
  const rows = Buffer.alloc((width + 1) * height);
  for (let y = 0; y < height; y += 1) rows.set(found.at.subarray(y * width, (y + 1) * width), y * (width + 1) + 1);
  const head = Buffer.alloc(13);
  head.writeUInt32BE(width, 0);
  head.writeUInt32BE(height, 4);
  head.set([8, 3, 0, 0, 0], 8);          // 8 bits a pixel, by the table
  return new Uint8Array(Buffer.concat([SIGNATURE, chunk('IHDR', head), chunk('PLTE', found.table), chunk('IDAT', deflateSync(rows, { level: 9 })), chunk('IEND', Buffer.alloc(0))]));
}
