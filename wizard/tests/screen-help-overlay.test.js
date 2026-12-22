// The help overlay (src/help/screen-help-overlay.js; the documentation's details, "The help icon and
// the help overlay"), on the fake document: a hostile help text drawn as text; a link that is not a
// relative /docs/ address drawn as none; from=help added before the fragment; each help line once per
// help id per page load; screenHelpOpen set while it is open and cleared when it closes, the focus
// then back on the icon that opened it; the icons' accessible names following the help text chosen.
// What only a browser shows (the modal dialog, Escape, Tab kept inside, the backdrop's place) is
// tests_browser/test_screen_help.py's.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { createScreenHelp, docsHrefOf } from '../src/help/screen-help-overlay.js';
import { SCREEN_HELP_TEXTS } from '../src/help/screen-help-texts.js';
import { SCREEN_HELP_CLOSE, SCREEN_HELP_KIND, SCREEN_HELP_NAME, SCREEN_HELP_TIP } from '../src/sentences/screen-help-sentences.js';
import { createStore } from '../src/state.js';
import { installDocument } from './fakes/dom.js';

const HOSTILE = '<img src=x onerror="alert(1)">';
const text = (more = {}) => ({
  title: `Parts ${HOSTILE}`,
  screens: ['step:parts'],
  blocks: [
    { p: [{ text: '<script>alert(2)</script> Add ' }, { bold: '<b>Parts</b>' }, { text: ' here.' }] },
    { ul: [[{ text: 'one &amp; ' }], [{ bold: 'two' }]] },
  ],
  link: { text: 'Read more: The Parts step', href: '/docs/parts-step#adding-parts' },
  source: '0'.repeat(64),
  ...more,
});
const ADVANCED = {
  title: 'Advanced settings', screens: ['advanced'], blocks: [{ p: [{ text: 'Every setting.' }] }],
  link: { text: 'Read more: Advanced settings', href: '/docs/advanced-settings' }, source: '1'.repeat(64),
};

function setUp({ texts = { 'step-parts': text(), 'advanced-settings': ADVANCED }, inOnshape = false } = {}) {
  const { doc } = installDocument();
  doc.activeElement = null;
  const $ = (selector) => doc.querySelector(selector);
  for (const selector of ['#screen-help-open', '#adv-screen-help-open', '#cfg-screen-help-open', '#screen-help-close']) {
    const node = $(selector);
    node.focus = () => { doc.activeElement = node; };
  }
  const dialog = $('#screen-help');
  dialog.open = false;
  dialog.showModal = () => { dialog.open = true; };
  dialog.close = () => {
    if (!dialog.open) return;
    dialog.open = false;
    for (const listener of dialog.listeners.get('close') ?? []) listener({ target: dialog });
  };
  dialog.getBoundingClientRect = () => ({ left: 100, right: 520, top: 0, bottom: 600 });
  const store = createStore();
  const lines = [];
  const reports = { screenHelpLine: async (what, fields) => { lines.push({ what, ...fields }); return true; } };
  const help = createScreenHelp({ doc, store, reports, texts, inOnshape });
  return { doc, $, dialog, store, lines, help };
}

// Every element under `node`, itself included.
const walk = (node) => [node, ...(node.children ?? []).flatMap((c) => (c && c.children ? walk(c) : []))];
const textOf = (node) => (node.children && node.children.length ? node.children.map(textOf).join('') : node.textContent ?? '');
const press = (dialog, clientX, clientY, target = dialog) => {
  for (const listener of dialog.listeners.get('click') ?? []) listener({ target, clientX, clientY });
};

test('opening fills the dialog with the help text for the screen, drawn as text, and focuses ×', () => {
  const { $, dialog, store, doc } = setUp();
  $('#screen-help-open').click();
  assert.equal(dialog.open, true);
  assert.equal(store.get().screenHelpOpen, true);
  assert.equal($('.screen-help-kind').textContent, SCREEN_HELP_KIND);
  assert.equal($('#screen-help-title').textContent, `Parts ${HOSTILE}`);
  assert.equal(doc.activeElement, $('#screen-help-close'));
  assert.equal($('#screen-help-close').getAttribute('aria-label'), SCREEN_HELP_CLOSE);
  const body = $('#screen-help-body');
  const tags = new Set(walk(body).slice(1).map((n) => n.tagName));
  assert.deepEqual([...tags].sort(), ['LI', 'P', 'SPAN', 'STRONG', 'UL']);
  for (const node of walk(body)) assert.equal(node.attributes.size, 0, 'no attribute set from a help text');
  const [p, ul] = body.children;
  assert.equal(textOf(p), '<script>alert(2)</script> Add <b>Parts</b> here.');
  assert.equal(p.children[1].tagName, 'STRONG');
  assert.deepEqual(ul.children.map(textOf), ['one &amp; ', 'two']);
});

test('the link: the help text\'s words, from=help before the fragment, a new tab with no opener and no referrer', () => {
  const { $ } = setUp();
  $('#screen-help-open').click();
  const [link] = $('#screen-help-foot').children;
  assert.equal(link.tagName, 'A');
  assert.equal(link.textContent, 'Read more: The Parts step');
  assert.equal(link.getAttribute('href'), '/docs/parts-step?from=help#adding-parts');
  assert.equal(link.getAttribute('target'), '_blank');
  assert.equal(link.getAttribute('rel'), 'noopener');
  assert.equal(link.getAttribute('referrerpolicy'), 'no-referrer');
});

test('docsHrefOf: from=help added to a relative /docs address; anything else gives none', () => {
  assert.equal(docsHrefOf('/docs/advanced-settings'), '/docs/advanced-settings?from=help');
  assert.equal(docsHrefOf('/docs/printers-section#a-printers-screen'), '/docs/printers-section?from=help#a-printers-screen');
  assert.equal(docsHrefOf('/docs'), '/docs?from=help');
  for (const bad of [
    'https://example.com/docs/parts-step', '//example.com/docs/parts-step', 'javascript:alert(1)', '/docs/../api/me',
    '/docsx', '/docs/parts-step?x=1', '/guides/printer-connector', '/docs/Parts', 'docs/parts-step', '', null, 7,
  ]) assert.equal(docsHrefOf(bad), null, String(bad));
});

test('a help text whose link is not a relative /docs/ address is drawn with no link', () => {
  for (const href of ['https://example.com/docs/x', 'javascript:alert(1)', '/docs/../x']) {
    const { $ } = setUp({ texts: { 'step-parts': text({ link: { text: 'Read more: X', href } }) } });
    $('#screen-help-open').click();
    assert.deepEqual($('#screen-help-foot').children, [], href);
  }
});

test('each help line once per help id per page load, with its fields', () => {
  const { $, dialog, lines } = setUp({ inOnshape: true });
  $('#screen-help-open').click();
  const link = () => $('#screen-help-foot').children[0];
  link().click();
  link().click();
  dialog.close();
  $('#screen-help-open').click();
  link().click();
  assert.deepEqual(lines, [
    { what: 'screen_help_opened', help: 'step-parts', in_onshape: true },
    { what: 'screen_help_link_followed', help: 'step-parts', docs_page: 'parts-step' },
  ]);
});

test('another help id sends its own lines; the contents page is the page index', () => {
  const texts = { 'step-parts': text({ link: { text: 'Read more: Contents', href: '/docs' } }), 'advanced-settings': ADVANCED };
  const { $, dialog, lines, store } = setUp({ texts });
  $('#screen-help-open').click();
  $('#screen-help-foot').children[0].click();
  dialog.close();
  store.set({ step: 'settings', advanced: true });
  $('#adv-screen-help-open').click();
  assert.deepEqual(lines.map((l) => [l.what, l.help, l.docs_page ?? l.in_onshape]), [
    ['screen_help_opened', 'step-parts', false],
    ['screen_help_link_followed', 'step-parts', 'index'],
    ['screen_help_opened', 'advanced-settings', false],
  ]);
});

test('closing by × clears screenHelpOpen and puts the focus back on the icon that opened it', () => {
  const { $, dialog, store, doc } = setUp();
  store.set({ step: 'settings', advanced: true });
  $('#adv-screen-help-open').click();
  assert.equal($('#screen-help-title').textContent, 'Advanced settings');
  $('#screen-help-close').click();
  assert.equal(dialog.open, false);
  assert.equal(store.get().screenHelpOpen, false);
  assert.equal(doc.activeElement, $('#adv-screen-help-open'));
});

test('a press on the backdrop closes it; a press inside its box does not', () => {
  const { $, dialog, store } = setUp();
  $('#screen-help-open').click();
  press(dialog, 300, 200);
  assert.equal(dialog.open, true, 'inside the box, on the dialog itself (its padding)');
  press(dialog, 50, 200, $('#screen-help-body'));
  assert.equal(dialog.open, true, 'a press on content never closes it');
  press(dialog, 50, 200);
  assert.equal(dialog.open, false);
  assert.equal(store.get().screenHelpOpen, false);
});

test('the dialog closed by the browser (Escape) clears screenHelpOpen too', () => {
  const { $, dialog, store, doc } = setUp();
  $('#screen-help-open').click();
  dialog.close();
  assert.equal(store.get().screenHelpOpen, false);
  assert.equal(doc.activeElement, $('#screen-help-open'));
});

test('the icons: the tooltip Help, and an accessible name naming the help text chosen, kept in step', () => {
  const { $, store } = setUp();
  const icons = ['#screen-help-open', '#adv-screen-help-open', '#cfg-screen-help-open'].map($);
  for (const icon of icons) {
    assert.equal(icon.title, SCREEN_HELP_TIP);
    assert.equal(icon.getAttribute('aria-label'), SCREEN_HELP_NAME(`Parts ${HOSTILE}`));
  }
  store.set({ step: 'settings', advanced: true });
  for (const icon of icons) assert.equal(icon.getAttribute('aria-label'), SCREEN_HELP_NAME('Advanced settings'));
});

test('the rendered help texts all open: each title and link drawn', () => {
  const { $, dialog, store } = setUp({ texts: SCREEN_HELP_TEXTS });
  for (const [id, help] of Object.entries(SCREEN_HELP_TEXTS)) {
    const key = help.screens[0];
    if (key.startsWith('step:')) store.set({ step: key.slice(5), advanced: false, configOpen: false });
    else if (key === 'advanced') store.set({ step: 'settings', advanced: true, configOpen: false });
    else {
      const [section, screen] = key.slice(7).split('/');
      store.set({ configOpen: true, configScreen: { section: section === 'filament' ? 'filament_dpla' : section, screen } });
    }
    $('#screen-help-open').click();
    assert.equal($('#screen-help-title').textContent, help.title, id);
    assert.equal($('#screen-help-foot').children.length, 1, `${id} has its link`);
    dialog.close();
  }
});
