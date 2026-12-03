// The rotation handle's geometry (wizard/README-details.md, "Moving, turning and looking"): the
// user turns the part itself, never a box round it. Everything here is fixed to the selected
// instances, so that it turns with them and nothing moves by itself:
//   the pivot   one instance: its footprint's centre (x, y), a point of the part that a turn
//               does not move; several: the middle of their centres, which a turn of the
//               group about it does not move either. Several small turns end as one large one.
//   the handle  on a direction fixed to the selection (`rel`, radians, counted from the first
//               selected instance's angle), just outside the selection's outline that way:
//               its distance from the pivot is the same at every angle, so after a turn it is
//               where the pointer left it
//   the outline each selected instance's outline as it lies (the placement check's `shape`),
//               turned and moved with it
// An instance here is the layout model's: {id, angle (degrees), x, y, shape}, `shape` the outline
// at angle 0 about the footprint's centre, or null before the placement check has answered.

const RAD = Math.PI / 180;

// The point the selection turns about.
export function pivotOf(list) {
  if (list.length === 1) return [list[0].x, list[0].y];
  let x = 0, y = 0;
  for (const i of list) { x += i.x; y += i.y; }
  return [x / list.length, y / list.length];
}

// Each instance of `start` ({id, x, y, angle}) turned `deg` degrees about `pivot`, rigidly: its
// centre round the pivot, its angle by the same amount. An instance turned alone about its own
// centre keeps its place exactly.
export function turnedAbout(start, pivot, deg) {
  const c = Math.cos(deg * RAD), s = Math.sin(deg * RAD);
  return start.map((st) => {
    const vx = st.x - pivot[0], vy = st.y - pivot[1];
    const alone = vx === 0 && vy === 0;
    return {
      id: st.id,
      x: alone ? st.x : pivot[0] + vx * c - vy * s,
      y: alone ? st.y : pivot[1] + vx * s + vy * c,
      angle: st.angle + deg,
    };
  });
}

// An instance's outline on the plate as it stands: its shape turned by its angle about its
// centre and put at (x, y). Null before its shape is known.
export function placedShape(instance) {
  if (!instance.shape) return null;
  const c = Math.cos(instance.angle * RAD), s = Math.sin(instance.angle * RAD);
  return instance.shape.map(([x, y]) => [instance.x + c * x - s * y, instance.y + s * x + c * y]);
}

// How far the selection reaches from `pivot` in the direction `dir` (radians): the most any
// point of its outlines lies that way. Null while any outline is unknown.
export function reachOf(list, pivot, dir) {
  const ux = Math.cos(dir), uy = Math.sin(dir);
  let most = 0;
  for (const instance of list) {
    const outline = placedShape(instance);
    if (!outline) return null;
    for (const [x, y] of outline) most = Math.max(most, (x - pivot[0]) * ux + (y - pivot[1]) * uy);
  }
  return most;
}

// The handle of the selection `list` (the first instance is the one `rel` counts from), `gap`
// millimetres outside its outline: {pivot, dir, reach, edge, end}, `edge` the point of the
// outline's reach on the handle's line and `end` the handle's centre. Null while any outline is
// unknown.
export function gripOf(list, rel, gap) {
  if (!list.length) return null;
  const pivot = pivotOf(list);
  const dir = rel + list[0].angle * RAD;
  const reach = reachOf(list, pivot, dir);
  if (reach === null) return null;
  const ux = Math.cos(dir), uy = Math.sin(dir);
  return {
    pivot, dir, reach,
    edge: [pivot[0] + ux * reach, pivot[1] + uy * reach],
    end: [pivot[0] + ux * (reach + gap), pivot[1] + uy * (reach + gap)],
  };
}

// The `rel` that puts the handle at the world direction `dir` (radians) for a selection whose
// first instance stands at `angle` degrees.
export const relFor = (dir, angle) => dir - angle * RAD;

// The turn a drag of the handle makes: the pointer's angle round the pivot followed as it goes,
// any number of times round, kept to whole degrees (the form the plate configuration takes, so
// that nothing changes when the drag ends). `first0` is the first instance's orientation on the
// plate at the press; with `shift` that orientation snaps to multiples of 45 degrees.
export function createSweep(a0) {
  let prev = a0;
  let raw = 0;
  return {
    to(a) {
      let da = a - prev;
      while (da > Math.PI) da -= 2 * Math.PI;
      while (da < -Math.PI) da += 2 * Math.PI;
      raw += da;
      prev = a;
    },
    degrees(shift = false, first0 = 0) {
      const deg = raw / RAD;
      return Math.round(shift ? Math.round((first0 + deg) / 45) * 45 - first0 : deg);
    },
  };
}
