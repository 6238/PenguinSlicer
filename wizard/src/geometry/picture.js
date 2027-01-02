// A part's picture: the small picture on its row of the Parts step, drawn in the worker so that a
// part of 150,000 triangles never holds the main thread (wizard/README.md, "Keeping the page
// answering"), and without a WebGL context of its own, of which a browser gives a page only a few.
// It is drawn from the part as read (in millimetres, as modelled), flat shaded in the part's
// colour, seen from the front, the right and above, as the mockup draws its pictures
// (docs/mockups/print-wizard/js/wizard.js, "thumbnails"): a camera of 30 degrees looking at the
// part's middle from the direction (0.55, -0.7, 0.45), far enough for the part's bounding sphere
// to fit with a twentieth to spare, lit by a sky above and a ground below and by two lights, the
// mockup's. Each pixel is the average of SUPERSAMPLE by SUPERSAMPLE samples, so edges are smooth;
// the ground is transparent, so the row's own background shows through.
//
// The same drawing serves the plate engine's larger pictures (wizard/engine/pictures/): a sheet of
// samples (newSheet), a camera (perspective, or parallel for a view of the plate), triangles drawn on
// the sheet by a camera (drawTriangles), and the sheet as pixels (pixelsOf).

export const MIN_PICTURE_PX = 16;
export const MAX_PICTURE_PX = 512;
const SUPERSAMPLE = 2;
const HALF_FOV = (15 * Math.PI) / 180;
const FIT = 1.05;
const VIEW = normalise([0.55, -0.7, 0.45]);
const SKY = [1, 1, 1];
const GROUND = [0x3a / 255, 0x44 / 255, 0x50 / 255];
const HEMISPHERE = 0.85;
const LIGHTS = [[normalise([-200, -300, 500]), 0.7], [normalise([400, 500, 200]), 0.3]];
// The light's sum reaches about 1.5 on a face turned to both the sky and the first light; this
// brings that face near the part's own colour rather than white, as the mockup's pictures show it.
const EXPOSURE = 0.72;

function normalise(v) {
  const l = Math.hypot(v[0], v[1], v[2]);
  return [v[0] / l, v[1] / l, v[2] / l];
}

// A sheet of samples to draw on, `width` by `height` pixels: nothing drawn yet.
export function newSheet(width, height) {
  const across = width * SUPERSAMPLE, down = height * SUPERSAMPLE;
  // depth is larger the nearer a sample is; 0 is nothing drawn
  return { width, height, across, down, depth: new Float32Array(across * down), shade: new Uint8Array(across * down * 3) };
}

// A camera's directions, looking along `view` (from the thing seen to the eye): right, up and ahead.
function axesOf(view) {
  const f = [-view[0], -view[1], -view[2]];
  // straight down, the back of the plate is up
  const r = Math.hypot(f[0], f[1]) < 1e-9 ? [1, 0, 0] : normalise([f[1], -f[0], 0]);                     // f × (0, 0, 1)
  const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  return { f, r, u };
}
const along = (a, x, y, z) => a[0] * x + a[1] * y + a[2] * z;

// A camera is {project(x, y, z, into), towards(x, y, z)}: where a point falls on the sheet, in samples,
// with its depth (into[0..2]), and the direction from a point to the eye.

// A camera of 30 degrees looking at `centre`, a ball of `radius` about it filling `size` samples.
function perspective({ view, centre, radius, size }) {
  const { f, r, u } = axesOf(view);
  const distance = (radius / Math.sin(HALF_FOV)) * FIT;
  const eye = [0, 1, 2].map((k) => centre[k] + view[k] * distance);
  const scale = size / 2 / Math.tan(HALF_FOV);
  return {
    project(x, y, z, into) {
      const vx = x - eye[0], vy = y - eye[1], vz = z - eye[2];
      const nearer = 1 / along(f, vx, vy, vz);
      into[0] = size / 2 + along(r, vx, vy, vz) * nearer * scale;
      into[1] = size / 2 - along(u, vx, vy, vz) * nearer * scale;
      into[2] = nearer;
    },
    towards: (x, y, z) => [eye[0] - x, eye[1] - y, eye[2] - z],
  };
}

// A camera that looks along `view` with no perspective, so that lengths in the picture are to scale.
// `box` is {min, max}, what must be seen; the sheet's `margin` pixels around it stay free.
export function parallel(sheet, { view, box, margin = 0 }) {
  const towards = normalise(view);
  const { f, r, u } = axesOf(towards);
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, far = Infinity, near = -Infinity;
  for (let k = 0; k < 8; k++) {
    const p = [k & 1 ? box.max[0] : box.min[0], k & 2 ? box.max[1] : box.min[1], k & 4 ? box.max[2] : box.min[2]];
    const x = along(r, ...p), y = along(u, ...p), d = -along(f, ...p);
    x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    far = Math.min(far, d); near = Math.max(near, d);
  }
  const scale = Math.min((sheet.width - 2 * margin) / (x1 - x0), (sheet.height - 2 * margin) / (y1 - y0)) * SUPERSAMPLE;
  return {
    // pixels to a millimetre
    scale: scale / SUPERSAMPLE,
    project(x, y, z, into) {
      into[0] = sheet.across / 2 + (along(r, x, y, z) - (x0 + x1) / 2) * scale;
      into[1] = sheet.down / 2 - (along(u, x, y, z) - (y0 + y1) / 2) * scale;
      // from 1 at the far end to 2 at the near one, and a little beyond for what is lifted off
      into[2] = 1 + (-along(f, x, y, z) - far) / (near - far || 1);
    },
    towards: () => towards,
  };
}

// The part's colour on a face with the normal `n`.
function lit(base, n) {
  const w = 0.5 * n[2] + 0.5;
  return [0, 1, 2].map((k) => {
    let light = HEMISPHERE * (GROUND[k] * (1 - w) + SKY[k] * w);
    for (const [d, strength] of LIGHTS) light += strength * Math.max(0, n[0] * d[0] + n[1] * d[1] + n[2] * d[2]);
    return Math.min(255, Math.round(base[k] * light * EXPOSURE));
  });
}

// Draws the triangles of `positions` (nine numbers each) in `colour` (0xrrggbb), nearest first
// whatever the order they come in. `flat`: in the colour as it is, by no light. `cover`, under 1: that
// share of the colour over what is behind it.
export function drawTriangles(sheet, camera, positions, { colour, flat = false, cover = 1 }) {
  const { across, down, depth, shade } = sheet;
  const base = [(colour >> 16) & 0xff, (colour >> 8) & 0xff, colour & 0xff];
  const p = positions;
  const sx = [0, 0, 0], sy = [0, 0, 0], iz = [0, 0, 0], at3 = [0, 0, 0];
  for (let t = 0, count = p.length / 9; t < count; t++) {
    const o = t * 9;
    for (let c = 0; c < 3; c++) {
      camera.project(p[o + c * 3], p[o + c * 3 + 1], p[o + c * 3 + 2], at3);
      sx[c] = at3[0]; sy[c] = at3[1]; iz[c] = at3[2];
    }
    const area = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0]);
    if (area === 0) continue;

    let rgb = base;
    if (!flat) {
      // The face's shade: its normal turned to the eye (so a part wound inside out still draws).
      const ax = p[o + 3] - p[o], ay = p[o + 4] - p[o + 1], az = p[o + 5] - p[o + 2];
      const bx = p[o + 6] - p[o], by = p[o + 7] - p[o + 1], bz = p[o + 8] - p[o + 2];
      let n = normalise([ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx]);
      if (!Number.isFinite(n[0])) continue;
      const e = camera.towards(p[o], p[o + 1], p[o + 2]);
      if (n[0] * e[0] + n[1] * e[1] + n[2] * e[2] < 0) n = [-n[0], -n[1], -n[2]];
      rgb = lit(base, n);
    }

    // Fill the samples whose centres the triangle covers, nearest first.
    const x0 = Math.max(0, Math.floor(Math.min(sx[0], sx[1], sx[2]))), x1 = Math.min(across - 1, Math.ceil(Math.max(sx[0], sx[1], sx[2])));
    const y0 = Math.max(0, Math.floor(Math.min(sy[0], sy[1], sy[2]))), y1 = Math.min(down - 1, Math.ceil(Math.max(sy[0], sy[1], sy[2])));
    const inv = 1 / area;
    for (let y = y0; y <= y1; y++) {
      const cy = y + 0.5;
      for (let x = x0; x <= x1; x++) {
        const cx = x + 0.5;
        const w0 = ((sx[1] - cx) * (sy[2] - cy) - (sx[2] - cx) * (sy[1] - cy)) * inv;
        const w1 = ((sx[2] - cx) * (sy[0] - cy) - (sx[0] - cx) * (sy[2] - cy)) * inv;
        const w2 = 1 - w0 - w1;
        if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        const z = w0 * iz[0] + w1 * iz[1] + w2 * iz[2];
        const at = y * across + x;
        if (z <= depth[at]) continue;
        const behind = cover < 1 && depth[at] > 0 ? 1 - cover : 0;
        depth[at] = z;
        for (let k = 0; k < 3; k++) shade[at * 3 + k] = behind ? rgb[k] * (1 - behind) + shade[at * 3 + k] * behind : rgb[k];
      }
    }
  }
}

// The sheet as {width, height, pixels}, RGBA and not premultiplied. Each pixel is the average of its
// samples: its cover the share of samples drawn, its colour the average of those drawn.
export function pixelsOf({ width, height, across, depth, shade }) {
  const out = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      let n = 0, sr = 0, sg = 0, sb = 0;
      for (let j = 0; j < SUPERSAMPLE; j++) {
        for (let i = 0; i < SUPERSAMPLE; i++) {
          const at = (y * SUPERSAMPLE + j) * across + x * SUPERSAMPLE + i;
          if (depth[at] === 0) continue;
          n += 1; sr += shade[at * 3]; sg += shade[at * 3 + 1]; sb += shade[at * 3 + 2];
        }
      }
      if (!n) continue;
      const o = (y * width + x) * 4;
      out[o] = Math.round(sr / n); out[o + 1] = Math.round(sg / n); out[o + 2] = Math.round(sb / n);
      out[o + 3] = Math.round((255 * n) / (SUPERSAMPLE * SUPERSAMPLE));
    }
  }
  return { width, height, pixels: out };
}

// Where a point falls in the picture, in pixels.
export function placeOf(camera, [x, y, z]) {
  const at = [0, 0, 0];
  camera.project(x, y, z, at);
  return [at[0] / SUPERSAMPLE, at[1] / SUPERSAMPLE];
}

// drawPicture(mesh, {px, colour}) gives {width, height, pixels}: px by px pixels, RGBA, not
// premultiplied, as an ImageData takes them. `mesh` is the part as stl.js reads it (`positions`,
// `min`, `max`, in millimetres); `colour` is 0xrrggbb.
export function drawPicture(mesh, { px, colour }) {
  const sheet = newSheet(px, px);
  const centre = [0, 1, 2].map((k) => (mesh.min[k] + mesh.max[k]) / 2);
  const radius = Math.hypot(mesh.max[0] - mesh.min[0], mesh.max[1] - mesh.min[1], mesh.max[2] - mesh.min[2]) / 2;
  if (radius > 0) drawTriangles(sheet, perspective({ view: VIEW, centre, radius, size: sheet.across }), mesh.positions, { colour });
  return pixelsOf(sheet);
}
