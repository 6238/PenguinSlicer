// A 3MF's transforms: twelve numbers, a row for each axis and one for the move, applied to a point
// written as a row. Here a transform is {m, t}: m the matrix for a point written as a column, t the move.
//
//   readTransform(text)     a transform's text, AS_IS for none; null for a text that is none
//   after(a, b)             the transform b, then the transform a
//   turnAndShape(transform) {turn, shape}: the transform's matrix as a turn after a change of shape
//                           (scale, skew and mirroring), or null for one that flattens
//   lieOf(turn)             {down, angle}: the direction, in the coordinates of what is turned, that
//                           points down after the turn, and the degrees about the vertical that follow
//                           the shortest turn putting that direction down
import { layFor, matrixOfQuaternion } from '../../src/geometry/turn.js';

const AXES = [0, 1, 2];
const SAME = 1e-6;
const IDENTITY = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
const MIRROR = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]];
export const AS_IS = Object.freeze({ m: IDENTITY, t: [0, 0, 0] });

const times = (a, b) => AXES.map((i) => AXES.map((j) => a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j]));
const transposed = (a) => AXES.map((i) => AXES.map((j) => a[j][i]));
const determinant = (a) => a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0]) + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]);
const rounded = (a) => a.map((row) => row.map((v) => Math.round(v * 1e6) / 1e6 + 0));
const near = (a, b) => AXES.every((i) => AXES.every((j) => Math.abs(a[i][j] - b[i][j]) < SAME));

// The inverse of the transpose, from the cofactors.
function inverseTranspose(a, det) {
  const c = (i, j) => a[(i + 1) % 3][(j + 1) % 3] * a[(i + 2) % 3][(j + 2) % 3] - a[(i + 1) % 3][(j + 2) % 3] * a[(i + 2) % 3][(j + 1) % 3];
  return AXES.map((i) => AXES.map((j) => c(i, j) / det));
}

export const moved = ({ m, t }, [x, y, z]) => AXES.map((i) => m[i][0] * x + m[i][1] * y + m[i][2] * z + t[i]);

export function readTransform(text) {
  if (text === undefined) return AS_IS;
  const v = text.trim().split(/\s+/).map(Number);
  if (v.length !== 12 || !v.every((n) => Number.isFinite(n) && Math.abs(n) < 1e6)) return null;
  return { m: AXES.map((i) => AXES.map((j) => v[j * 3 + i])), t: v.slice(9) };
}

export const after = (a, b) => ({ m: times(a.m, b.m), t: moved(a, b.t) });

// The polar form of a matrix: the turn nearest to it, found by halving the way to its inverse
// transpose, which comes to rest within a few steps.
export function turnAndShape({ m }) {
  let turn = m;
  if (!(Math.abs(determinant(m)) > 1e-9)) return null;
  for (let n = 0; n < 60; n += 1) {
    const other = inverseTranspose(turn, determinant(turn));
    const next = AXES.map((i) => AXES.map((j) => (turn[i][j] + other[i][j]) / 2));
    const still = near(next, turn);
    turn = next;
    if (still && n > 5) break;
  }
  if (determinant(turn) < 0) turn = times(turn, MIRROR);
  const shape = rounded(times(transposed(turn), m));
  return { turn, shape: near(shape, IDENTITY) ? IDENTITY : shape };
}

export function lieOf(turn) {
  const down = AXES.map((j) => Math.round(-turn[2][j] * 1e9) / 1e9 + 0);
  const lay = matrixOfQuaternion(layFor(down));
  const about = times(turn, transposed(lay));
  const exact = (Math.atan2(about[1][0], about[0][0]) * 180) / Math.PI;
  return { down, lay, about, angle: ((Math.round(exact) % 360) + 360) % 360 };
}
