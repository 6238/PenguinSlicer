// The help icon and the help overlay (the user documentation's design, "The help icon and the help
// overlay"; its details' section of that name). Three help icons, one in each "PenguinSlicer" line
// (the header's, advanced settings' and the configuration area's), each opening the one dialog
// `#screen-help` with the help text for the screen the user is on (screen-help-choice.js).
//   - Opening: a press of an icon (Enter and Space press a button) chooses the help text, fills the
//     dialog with text only (never markup), calls showModal(), which makes the rest of the page inert
//     and keeps Tab inside, and puts the focus on ×.
//   - Closing: ×, Escape (the dialog's own cancel), or a press on the backdrop (a press whose target is
//     the dialog itself, outside its box). The focus goes back to the icon that opened it.
//   - The link in the foot opens its documentation page in a new tab, with from=help added; no link
//     is drawn when the help text's address is not a relative /docs address.
//   - While it is open the store's `screenHelpOpen` is true, and reloading for a new version waits.
//   - The help lines: screen_help_opened and screen_help_link_followed, each at most once per help id
//     per page load, through reports.screenHelpLine (its own budget and family, reports.js).
// No request is made to open it: the help texts ship in the page.
//
// createScreenHelp({doc, store, reports, texts, inOnshape}):
//   texts      SCREEN_HELP_TEXTS (screen-help-texts.js), or a test's own
//   inOnshape  whether the page is in Onshape's panel, the field of screen_help_opened
// Returns {open(icon), close(), isOpen()}.
import { SCREEN_HELP_CLOSE, SCREEN_HELP_KIND, SCREEN_HELP_NAME, SCREEN_HELP_TIP } from '../sentences/screen-help-sentences.js';
import { screenHelpFor } from './screen-help-choice.js';

export const SCREEN_HELP_ICONS = ['#screen-help-open', '#adv-screen-help-open', '#cfg-screen-help-open'];

// A documentation address as the help texts write it: /docs, or /docs/<page> with an optional
// #<anchor>, the page and anchor of the renderer's forms; nothing else, no query, no other host.
const DOCS_ADDRESS = /^\/docs(?:\/([a-z0-9][a-z0-9-]*))?(#[a-z0-9_-]+)?$/;

// docsHrefOf(href): the address the link opens, with from=help added before the fragment, or null
// when `href` is not a relative /docs address.
export function docsHrefOf(href) {
  const m = typeof href === 'string' ? href.match(DOCS_ADDRESS) : null;
  if (!m) return null;
  return `/docs${m[1] ? `/${m[1]}` : ''}?from=help${m[2] ?? ''}`;
}

// The page id an address names: its page, or index for the contents page.
const pageOf = (href) => href.match(DOCS_ADDRESS)[1] ?? 'index';

export function createScreenHelp({ doc, store, reports, texts, inOnshape = false }) {
  const $ = (selector) => doc.querySelector(selector);
  const dialog = $('#screen-help');
  const icons = SCREEN_HELP_ICONS.map($).filter(Boolean);
  if (!dialog || !icons.length) return { open() {}, close() {}, isOpen: () => false };
  const kind = $('.screen-help-kind');
  const title = $('#screen-help-title');
  const closeButton = $('#screen-help-close');
  const body = $('#screen-help-body');
  const foot = $('#screen-help-foot');
  if (kind) kind.textContent = SCREEN_HELP_KIND;
  closeButton.setAttribute('aria-label', SCREEN_HELP_CLOSE);

  const make = (tag, content) => {
    const node = doc.createElement(tag);
    if (content !== undefined) node.textContent = content;
    return node;
  };
  // a run is {text} or {bold}, set as text
  const runsOf = (runs) => runs.map((run) => ('bold' in run ? make('strong', String(run.bold)) : make('span', String(run.text ?? ''))));

  const openedSent = new Set();
  const followedSent = new Set();
  let opener = null;
  let shown = false;
  let current = null;           // the help id shown

  function fill(id, help) {
    title.textContent = String(help.title);
    const blocks = [];
    for (const block of help.blocks ?? []) {
      if (Array.isArray(block.p)) {
        const p = make('p');
        p.append(...runsOf(block.p));
        blocks.push(p);
      } else if (Array.isArray(block.ul)) {
        const ul = make('ul');
        for (const item of block.ul) {
          const li = make('li');
          li.append(...runsOf(item));
          ul.append(li);
        }
        blocks.push(ul);
      }
    }
    body.replaceChildren(...blocks);
    const href = docsHrefOf(help.link && help.link.href);
    if (!href) { foot.replaceChildren(); return; }
    const link = make('a', String(help.link.text));
    link.setAttribute('href', href);
    link.setAttribute('target', '_blank');
    link.setAttribute('rel', 'noopener');
    link.setAttribute('referrerpolicy', 'no-referrer');
    const page = pageOf(help.link.href);
    link.addEventListener('click', () => {
      if (followedSent.has(id)) return;
      followedSent.add(id);
      reports.screenHelpLine('screen_help_link_followed', { help: id, docs_page: page }).catch(() => {});
    });
    foot.replaceChildren(link);
  }

  function open(icon) {
    const chosen = screenHelpFor(store.get(), texts);
    if (!chosen) return;
    opener = icon ?? icons[0];
    current = chosen.id;
    fill(chosen.id, chosen.text);
    if (!shown) {
      dialog.showModal();
      shown = true;
      store.set({ screenHelpOpen: true });
    }
    closeButton.focus();
    if (!openedSent.has(current)) {
      openedSent.add(current);
      reports.screenHelpLine('screen_help_opened', { help: current, in_onshape: Boolean(inOnshape) }).catch(() => {});
    }
  }

  // The dialog's own close event, however it closed (×, Escape, the backdrop, or the browser).
  dialog.addEventListener('close', () => {
    if (!shown) return;
    shown = false;
    store.set({ screenHelpOpen: false });
    if (opener) opener.focus();
  });
  const close = () => { if (shown) dialog.close(); };
  closeButton.addEventListener('click', close);
  // A press on the backdrop reaches the dialog itself, outside its box; a press on the dialog's own
  // padding is inside its box and keeps it open.
  dialog.addEventListener('click', (event) => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    const inside = event.clientX >= box.left && event.clientX <= box.right && event.clientY >= box.top && event.clientY <= box.bottom;
    if (!inside) close();
  });

  // Tab kept inside: showModal() makes the rest of the page inert, but from the dialog's last control
  // Chromium moves the focus out of the page (to the browser, or to Onshape's page around the
  // panel's frame); Tab from the last control goes to the first, Shift+Tab from the first to the last.
  dialog.addEventListener('keydown', (event) => {
    if (event.key !== 'Tab' || typeof dialog.querySelectorAll !== 'function') return;
    const controls = [...dialog.querySelectorAll('button, a[href]')].filter((c) => c.offsetParent !== null || c === closeButton);
    if (!controls.length) return;
    const first = controls[0];
    const last = controls[controls.length - 1];
    const active = doc.activeElement;
    if (event.shiftKey && (active === first || !dialog.contains(active))) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && (active === last || !dialog.contains(active))) { event.preventDefault(); first.focus(); }
  });

  // The icons: the tooltip, and the accessible name naming the help text a press would open.
  function name() {
    const chosen = screenHelpFor(store.get(), texts);
    const label = chosen ? SCREEN_HELP_NAME(chosen.text.title) : SCREEN_HELP_TIP;
    for (const icon of icons) if (icon.getAttribute('aria-label') !== label) icon.setAttribute('aria-label', label);
  }
  for (const icon of icons) {
    icon.title = SCREEN_HELP_TIP;
    icon.addEventListener('click', () => open(icon));
  }
  name();
  store.subscribe(name);

  return { open, close, isOpen: () => shown, shownId: () => (shown ? current : null) };
}
