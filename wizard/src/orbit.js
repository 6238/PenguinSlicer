// Turning a 3D view about what the user looks at (wizard/README-details.md, "The orbit centre"),
// shared by the Layout view and the layer preview. When a drag that turns the view begins, the
// view picks its orbit centre once: the surface under the pointer (an instance, the sliced model
// or the plate), else the surface at the centre of the view, else the centre of the plate's
// contents. The view then turns rigidly about that point, so the point stays still on the screen
// through the whole drag and nothing jumps when the drag begins.
//
// Everything here but `orbitAboutWhatIsSeen` is pure geometry on plain arrays [x, y, z] in
// millimetres, with the plate's +z up, as the views' cameras have it (camera.up = (0, 0, 1)).
// A camera is {position, target}: where it is, and the point it looks at, which three.js's
// OrbitControls keep on the view's axis.

const UP = [0, 0, 1];
// The polar angle is kept this far from straight up and straight down, as three.js's Spherical
// keeps it (makeSafe), so that a view from above never loses which way is up.
const POLAR_EPS = 1e-6;
// A centre nearer the camera than this along the view's axis, or behind it, is not used.
export const MIN_DEPTH_MM = 1;

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const length = (a) => Math.hypot(a[0], a[1], a[2]);
const unit = (a) => scale(a, 1 / length(a));

// `v` turned by `angle` radians about the unit `axis` through the origin (Rodrigues' formula).
function rotate(v, axis, angle) {
  const c = Math.cos(angle), s = Math.sin(angle);
  return add(add(scale(v, c), scale(cross(axis, v), s)), scale(axis, dot(axis, v) * (1 - c)));
}

// The point of the view's axis at the depth of `point`, or null when `point` is behind the
// camera or nearer than MIN_DEPTH_MM. Moving the camera's target there changes nothing on the
// screen, since the camera still looks the same way.
export function alongView({ position, target }, point) {
  const f = unit(sub(target, position));
  const depth = dot(sub(point, position), f);
  return depth >= MIN_DEPTH_MM ? add(position, scale(f, depth)) : null;
}

// The camera turned rigidly about `centre`: by `yaw` radians about the vertical (counter-clockwise
// seen from above), then by `pitch` radians about the camera's own horizontal axis, `pitch`
// positive tilting the view toward the horizon (the polar angle of the camera seen from its target
// grows). The polar angle is kept within [minPolar, maxPolar]; one already outside them is never
// pushed further out, nor pulled in with a jump. Since the camera, its target and its view turn
// together and the view keeps its up, `centre` keeps its place on the screen.
export function orbitAbout(camera, centre, yaw, pitch, { minPolar = 0, maxPolar = Math.PI } = {}) {
  let p = sub(camera.position, centre), t = sub(camera.target, centre);
  if (yaw) { p = rotate(p, UP, yaw); t = rotate(t, UP, yaw); }
  if (pitch) {
    const o = sub(p, t);
    const phi0 = Math.acos(Math.max(-1, Math.min(1, o[2] / length(o))));
    const lo = Math.max(minPolar, POLAR_EPS), hi = Math.min(maxPolar, Math.PI - POLAR_EPS);
    const phi = pitch > 0 ? Math.min(phi0 + pitch, Math.max(hi, phi0)) : Math.max(phi0 + pitch, Math.min(lo, phi0));
    const turn = phi - phi0;
    if (turn) {
      let axis = cross(UP, o);
      // straight down from above: any horizontal axis will do, and +x is the camera's own there
      // for the views' "from above" (they look from a hair to the -y side)
      axis = length(axis) > 1e-9 ? unit(axis) : [1, 0, 0];
      p = rotate(p, axis, turn); t = rotate(t, axis, turn);
    }
  }
  return { position: add(centre, p), target: add(centre, t) };
}

// The orbit centre: what `pickAt` finds under the pointer at `ndc` (the pointer in the view's
// normalised coordinates, -1 to 1 each way, +y up), else at the view's centre, else the centre
// of the plate's contents `contents()`; null when none of them gives a point.
export function chooseOrbitCentre(pickAt, ndc, contents) {
  return pickAt(ndc) ?? pickAt([0, 0]) ?? contents();
}

// The distance along the ray from `origin` in the unit direction `dir` to where it enters the
// box [minX, minY, minZ, maxX, maxY, maxZ], 0 when it starts inside, or null when it misses.
export function rayHitsBox(origin, dir, box) {
  let near = 0, far = Infinity;
  for (let a = 0; a < 3; a++) {
    const lo = box[a], hi = box[a + 3];
    if (Math.abs(dir[a]) < 1e-12) {
      if (origin[a] < lo || origin[a] > hi) return null;
      continue;
    }
    let t0 = (lo - origin[a]) / dir[a], t1 = (hi - origin[a]) / dir[a];
    if (t0 > t1) [t0, t1] = [t1, t0];
    near = Math.max(near, t0);
    far = Math.min(far, t1);
    if (near > far) return null;
  }
  return near;
}

// Where the ray meets the plate, the rectangle {min: [x, y], max: [x, y]} at height 0, seen from
// above; null when it misses it or meets it from below.
export function rayHitsPlate(origin, dir, plate) {
  if (!(dir[2] < 0) || !(origin[2] > 0)) return null;
  const p = add(origin, scale(dir, -origin[2] / dir[2]));
  const inside = p[0] >= plate.min[0] && p[0] <= plate.max[0] && p[1] >= plate.min[1] && p[1] <= plate.max[1];
  return inside ? [p[0], p[1], 0] : null;
}

// The nearest point the ray meets: on one of `boxes` (a flat array of boxes, six numbers each,
// each cut at height `top` when given), else on the plate; null when it meets neither.
export function rayHitsBoxesOrPlate(origin, dir, boxes, plate, top = Infinity) {
  let best = null;
  for (let i = 0; i + 6 <= boxes.length; i += 6) {
    const box = [boxes[i], boxes[i + 1], boxes[i + 2], boxes[i + 3], boxes[i + 4], Math.min(boxes[i + 5], top)];
    if (box[5] < box[2]) continue;
    const d = rayHitsBox(origin, dir, box);
    if (d !== null && (best === null || d < best)) best = d;
  }
  if (best !== null) return add(origin, scale(dir, best));
  return plate ? rayHitsPlate(origin, dir, plate) : null;
}

// Hooks the orbit centre into three.js's OrbitControls (release 170, wizard/vendor/), leaving
// every gesture as the controls have it: whatever the controls take as a turn (a mouse button
// set to ROTATE, one finger, the keys) now turns about the orbit centre picked when it began;
// panning and zooming are the controls' own. `pick(ndc)` gives the orbit centre for the pointer
// at `ndc`, or null; it runs once, when a turn begins, never on a frame. The controls' target is
// moved along the view's axis to the centre's depth at that moment, which changes nothing on the
// screen and keeps the controls' own zoom, which closes on the target, near what the user looks at.
export function orbitAboutWhatIsSeen(controls, element, pick) {
  const camera = controls.object;
  let centre = null, last = null;
  let yaw = 0, pitch = 0;
  const state = () => ({ position: camera.position.toArray(), target: controls.target.toArray() });
  function begin(clientX, clientY) {
    const r = element.getBoundingClientRect();
    centre = null;
    last = null;
    if (!(r.width > 0 && r.height > 0)) return;
    const found = pick([((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1]);
    const onAxis = found && alongView(state(), found);
    if (!onAxis) return;
    centre = last = found;
    controls.target.set(...onAxis);
  }
  const mouseDown = controls._handleMouseDownRotate;
  controls._handleMouseDownRotate = function onMouseDownRotate(event) {
    mouseDown.call(this, event);
    begin(event.clientX, event.clientY);
  };
  const touchStart = controls._handleTouchStartRotate;
  controls._handleTouchStartRotate = function onTouchStartRotate(event) {
    touchStart.call(this, event);
    // the controls start a two-finger turn from the fingers' middle, in page coordinates
    if (this._pointers.length === 1) begin(event.clientX, event.clientY);
    else begin(this._rotateStart.x - window.scrollX, this._rotateStart.y - window.scrollY);
  };
  // the controls' two ways of turning, which their update would apply about the target, are
  // taken here and applied about the orbit centre before it
  controls._rotateLeft = (angle) => { yaw -= angle; };
  controls._rotateUp = (angle) => { pitch -= angle; };
  const update = controls.update.bind(controls);
  controls.update = (deltaTime = null) => {
    if (yaw || pitch) {
      const next = orbitAbout(state(), centre ?? controls.target.toArray(), yaw, pitch,
        { minPolar: controls.minPolarAngle, maxPolar: controls.maxPolarAngle });
      yaw = 0; pitch = 0;
      camera.position.set(...next.position);
      controls.target.set(...next.target);
    }
    return update(deltaTime);
  };
  controls.addEventListener('end', () => { centre = null; });
  // for the tests: the centre the last turn picked, kept after it ends; null when none was
  return { lastCentre: () => last };
}
