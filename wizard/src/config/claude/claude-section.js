// The Claude screen of the configuration area (docs/specs/2027-01-01-claude-prints-design.md,
// "Connecting", "Seeing and ending Claude connections"), the user's own whichever configuration the
// area shows: Add to Claude, which opens Claude's own page, PenguinSlicer's address for Claude with Copy,
// Show a connection code with a Copy of the sentence to give Claude, and the Claude connections, each
// with End. What it holds is claude-model.js's.
//
// createClaudeSections(deps) gives the provider {id, sections()} for the area's registry
// (sections.js's registerEach): the one section Claude, last in the list under a thin line, only for a
// user who may use PenguinSlicer through Claude (the store's `claude`, GET /api/me's). deps:
//   api, store, clock, doc   the page's own
//   offsetMin, timeZone      given by a test
import { DOCS_LINKS } from '../../docs-links.js';
import { el, message } from '../../panel/telling.js';
import {
  CLAUDE_ADD, CLAUDE_ADDRESS, CLAUDE_CODE, CLAUDE_CODE_EARLIER, CLAUDE_CODE_OVER, CLAUDE_CODE_UNTIL, CLAUDE_CONNECTED, CLAUDE_CONNECTION_ENDED,
  CLAUDE_CONNECTIONS, CLAUDE_COPIED, CLAUDE_COPY, CLAUDE_END, CLAUDE_END_LINE, CLAUDE_HOW, CLAUDE_LABEL, CLAUDE_NONE, CLAUDE_SHOW_CODE,
} from '../../sentences/claude-sentences.js';
import { FORM_CANCEL } from '../../sentences/config-sentences.js';
import { button, field, pageLink, quiet } from '../printers/dom.js';
import { createClaudeModel } from './claude-model.js';

export const CLAUDE_SECTION = 'claude';
export const CLAUDE_SCREENS = Object.freeze({ connections: 'connections' });

export function createClaudeSections(deps = {}) {
  const { api, store, clock, offsetMin, timeZone } = deps;

  function connections(host) {
    const doc = deps.doc ?? host.body().ownerDocument;
    const claude = createClaudeModel({
      api, clock, offsetMin, timeZone, connected: () => host.tell({ kind: 'ok', text: CLAUDE_CONNECTED }),
    });
    host.title(CLAUDE_LABEL, null);

    const address = el('input', 'cfg-in cfg-claude-address');
    address.type = 'text';
    address.readOnly = true;
    address.setAttribute('aria-label', CLAUDE_ADDRESS);
    // (the browser's older way, which needs no permission inside another site's page: it copies what is
    // selected, so what is copied is a field's text)
    const copyOf = (input) => {
      const copy = button(CLAUDE_COPY, 'cfg-b', () => {
        input.select();
        copy.textContent = doc.execCommand('copy') ? CLAUDE_COPIED : CLAUDE_COPY;
      });
      return copy;
    };
    const add = pageLink(CLAUDE_ADD, '');
    add.className = 'cfg-b cfg-claude-add';
    const copy = copyOf(address);
    const line = el('div', 'cfg-claude-line');
    line.append(address, copy);
    const how = el('p', 'cfg-note');
    how.append(pageLink(CLAUDE_HOW, DOCS_LINKS.claude));
    const codePlace = el('div', 'cfg-claude-code');
    let drawn = null;             // the code drawn, which is drawn once: its Copy says Copied until another
    const show = button(CLAUDE_SHOW_CODE, 'cfg-b', () => claude.showCode());
    const said = el('div', 'cfg-claude-said');
    const list = el('div', 'cfg-claude-list');
    const whole = el('div', 'cfg-claude');
    whole.append(add, field(CLAUDE_ADDRESS, line, how), codePlace, show, said, el('h3', 'cfg-grp', CLAUDE_CONNECTIONS), list);
    whole.hidden = true;
    const fault = el('div');
    host.body().replaceChildren(fault, whole);

    function rowOf(c) {
      const row = el('div', `cfg-row${c.asked ? ' asking' : ''}`);
      row.dataset.connection = c.id;
      const text = el('span', 'cfg-row-text');
      text.append(el('b', null, c.client));
      if (c.made) text.append(el('small', null, c.made));
      if (c.ended) text.append(el('small', 'amber', c.ended), el('small', 'amber', c.todo));
      else if (c.used) text.append(el('small', null, c.used));
      row.append(text);
      if (c.asked) {
        const box = el('div', 'cfg-confirm');
        const acts = el('div', 'cfg-foot');
        const yes = button(CLAUDE_END, 'cfg-b danger', async () => {
          const ended = await claude.end(c.id);
          if (ended) host.tell({ kind: 'ok', text: CLAUDE_CONNECTION_ENDED(ended) });
        });
        yes.dataset.act = 'yes';
        yes.disabled = c.ending;
        const no = button(FORM_CANCEL, 'cfg-b', () => claude.ask(null));
        no.dataset.act = 'no';
        no.disabled = c.ending;
        acts.append(yes, no);
        box.append(el('p', null, c.question), el('p', 'cfg-note', CLAUDE_END_LINE), acts);
        row.append(box);
      } else if (c.question) {
        const end = quiet(CLAUDE_END, 'cfg-rowlk', () => claude.ask(c.id));
        end.dataset.act = 'end';
        row.append(end);
      }
      return row;
    }

    function draw() {
      const m = claude.model();
      fault.replaceChildren(...(m.fault && !m.ready ? [message({ kind: 'error', what: m.fault.message, todo: m.fault.remedy })] : []));
      whole.hidden = !m.ready;
      if (!m.ready) return;
      if (address.value !== m.address) address.value = m.address ?? '';
      if (m.add && add.href !== m.add) add.href = m.add;
      const code = [];
      if (m.code) {
        const shown = el('output', 'cfg-claude-symbols', m.code.text);
        shown.setAttribute('aria-label', CLAUDE_CODE);
        const say = el('input', 'cfg-claude-say');
        say.type = 'text';
        say.readOnly = true;
        say.tabIndex = -1;
        say.value = m.code.say;
        say.setAttribute('aria-hidden', 'true');
        const given = el('div', 'cfg-claude-given');
        given.append(shown, say, copyOf(say));
        code.push(el('div', 'cfg-claude-code-name', CLAUDE_CODE), given, el('p', 'cfg-note', CLAUDE_CODE_UNTIL(m.code.until)));
      } else if (m.over) code.push(el('p', 'cfg-note', CLAUDE_CODE_OVER));
      else if (m.earlier) code.push(el('p', 'cfg-note', CLAUDE_CODE_EARLIER(m.earlier)));
      if (!m.code || m.code.text !== drawn) codePlace.replaceChildren(...code);
      drawn = m.code ? m.code.text : null;
      show.disabled = m.asking;
      said.replaceChildren(...(m.refusal ? [message({ kind: 'error', what: m.refusal.message, todo: m.refusal.remedy })] : []));
      list.replaceChildren(...(m.connections.length ? m.connections.map(rowOf) : [el('p', 'cfg-note', CLAUDE_NONE)]));
    }

    claude.subscribe(draw);
    claude.read();
    return { close: () => claude.close() };
  }

  const section = { id: CLAUDE_SECTION, label: CLAUDE_LABEL, apart: true, first: CLAUDE_SCREENS.connections, screens: { [CLAUDE_SCREENS.connections]: connections } };
  return { id: 'of_the_user', sections: () => (store.get().claude === true ? [section] : []) };
}
