// The numbers written on a picture: each digit five pixels wide and seven high, drawn `size` times as
// large in white on a box of its own colour, so that it reads on anything.
const DIGITS = {
  0: '01110 10001 10011 10101 11001 10001 01110', 1: '00100 01100 00100 00100 00100 00100 01110',
  2: '01110 10001 00001 00010 00100 01000 11111', 3: '11111 00010 00100 00010 00001 10001 01110',
  4: '00010 00110 01010 10010 11111 00010 00010', 5: '11111 10000 11110 00001 00001 10001 01110',
  6: '00110 01000 10000 11110 10001 10001 01110', 7: '11111 00001 00010 00100 01000 01000 01000',
  8: '01110 10001 10001 01110 10001 10001 01110', 9: '01110 10001 10001 01111 00001 00010 01100',
  '-': '00000 00000 00000 11111 00000 00000 00000',
};
const WIDE = 5, HIGH = 7, EDGE = 2;

export const labelSize = (number, size) => [(String(number).length * (WIDE + 1) - 1 + 2 * EDGE) * size, (HIGH + 2 * EDGE) * size];

// Writes `number` with the middle of its box at x, y, moved as far as keeps it in the picture. `ink` and
// `box` are 0xrrggbb; no box when `box` is null.
export function writeNumber(picture, number, [x, y], { size = 2, ink = 0xffffff, box = 0x202830 } = {}) {
  const [wide, high] = labelSize(number, size);
  const left = Math.round(Math.min(picture.width - wide, Math.max(0, x - wide / 2)));
  const top = Math.round(Math.min(picture.height - high, Math.max(0, y - high / 2)));
  const put = (px, py, colour) => {
    if (px < 0 || py < 0 || px >= picture.width || py >= picture.height) return;
    picture.pixels.set([(colour >> 16) & 255, (colour >> 8) & 255, colour & 255, 255], (py * picture.width + px) * 4);
  };
  if (box !== null) for (let j = 0; j < high; j += 1) for (let i = 0; i < wide; i += 1) put(left + i, top + j, box);
  [...String(number)].forEach((digit, n) => {
    DIGITS[digit].split(' ').forEach((row, j) => {
      [...row].forEach((on, i) => {
        if (on !== '1') return;
        for (let a = 0; a < size; a += 1) for (let b = 0; b < size; b += 1) put(left + (EDGE + n * (WIDE + 1) + i) * size + a, top + (EDGE + j) * size + b, ink);
      });
    });
  });
  return { left, top, wide, high };
}
