// The colour of each instance's body in the Layout view (wizard/README-details.md, "The
// selection's colour"; the owner's review, item 29). One selection colour: every selected
// instance is the same strong blue, the accent the rotation handle and the selection's outline
// are drawn in, whatever its part; an instance that breaks a placement rule is red; one that is
// both is a darker red, so that it still reads as breaking a rule and as selected; every other
// instance keeps its part's own colour. The body is lit and shaded like any other, so the shape
// of a selected instance still reads. Kept apart from layout-view.js, which needs WebGL, so that
// the rule is tested on Node.
export const SELECTED = 0x2f81f7;
export const BAD = 0xd1242f;
export const SELECTED_BAD = 0x7a0f1a;

export function bodyColour(own, { bad, selected }) {
  if (bad) return selected ? SELECTED_BAD : BAD;
  return selected ? SELECTED : own;
}

// Each instance's body colour, id -> colour, from the layout's model ({instances, selected,
// marked}); `colourOf(part)` is asked once for each part.
export function bodyColours(model, colourOf) {
  const own = new Map();
  const selected = new Set(model.selected);
  const out = new Map();
  for (const { id, part } of model.instances) {
    if (!own.has(part)) own.set(part, colourOf(part));
    out.set(id, bodyColour(own.get(part), { bad: model.marked.has(id), selected: selected.has(id) }));
  }
  return out;
}
