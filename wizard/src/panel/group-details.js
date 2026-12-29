// The group details (wizard/README-details.md, "A user in several groups, outside Onshape"; never
// drawn by the mockup, so in its patterns): for a user in several groups, the configuration's name
// on the header's second line is a button, in the mockup's own look for that name (a link in the
// accent colour), that opens a joined box under it: the user's groups, one to a row, the current
// one checked. A click on another makes it the current group, asking first in a confirmation when
// there is work to lose; a click elsewhere, Escape or the name again closes the box. For a user in
// one group, or where the page's home offers no choice, the name is plain text.
// A form of the configuration area kept beyond its closing (config/area.js, notSaved) goes with the
// reload too, so it is named in the same question.
import { CANCEL, CHANGE_GROUP, CHANGE_GROUP_QUESTION, GROUP_DETAILS_TIP } from '../sentences.js';
import { el, joinedBox } from './telling.js';

// The rows of the group details, from the store: [{id, name, current}].
export function groupRows(state) {
  return state.groups.map((g) => ({ id: g.id, name: g.name, current: g.id === state.group }));
}

// createGroupDetails(root, {store, groups, confirm, notSaved}): `groups` the current group's module
// (groups.js), `confirm(anchor, spec)` the panel's confirmation, `notSaved()` the area's.
export function createGroupDetails(root, { store, groups, confirm, notSaved = () => null }) {
  const $ = (selector) => root.querySelector(selector);
  const plain = $('#config-name');
  const name = $('#group-name');
  const pop = $('#group-pop');
  const header = $('#wiz-header');
  let box = null;
  let changing = false;
  name.title = GROUP_DETAILS_TIP;

  const isOpen = () => Boolean(box && box.isOpen());
  const close = () => { if (box) box.close(); };

  async function pick(id, label) {
    close();
    if (changing) return;
    const form = notSaved();
    if (form || groups.hasWork()) {
      const go = await confirm(name, { question: [form, CHANGE_GROUP_QUESTION(label)].filter(Boolean).join(' '), go: CHANGE_GROUP, keep: CANCEL });
      if (!go) { name.focus(); return; }
    }
    changing = true;
    name.setAttribute('aria-busy', 'true');
    const changed = await groups.change(id);
    if (!changed) { changing = false; name.removeAttribute('aria-busy'); }
  }

  function fill() {
    const list = el('ul', 'gp-list');
    list.setAttribute('role', 'menu');
    for (const row of groupRows(store.get())) {
      const item = el('li');
      const b = el('button', `gp-row${row.current ? ' current' : ''}`);
      b.type = 'button';
      b.setAttribute('role', 'menuitemradio');
      b.setAttribute('aria-checked', String(row.current));
      b.append(el('span', 'gp-check', row.current ? '✓' : ''), el('span', 'gp-name', row.name));
      b.addEventListener('click', () => { if (row.current) close(); else pick(row.id, row.name); });
      item.append(b);
      list.append(item);
    }
    pop.replaceChildren(list);
  }

  function open() {
    fill();
    name.setAttribute('aria-expanded', 'true');
    name.classList.add('open');
    box = joinedBox({
      anchor: name, box: pop, within: header, width: 300,
      onClose: () => { name.setAttribute('aria-expanded', 'false'); name.classList.remove('open'); },
    });
    const current = pop.querySelector('.gp-row.current') ?? pop.querySelector('.gp-row');
    if (current) current.focus();
  }

  name.addEventListener('click', () => { if (isOpen()) close(); else open(); });

  function draw(state) {
    const offered = groups.offered();
    plain.hidden = offered;
    name.hidden = !offered;
    name.textContent = state.configName ?? '';
    if (!offered && isOpen()) close();
  }
  store.subscribe(draw);
  draw(store.get());

  return { open, close, isOpen };
}
