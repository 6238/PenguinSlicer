/* PenguinSlicer mockup "before other Onshape groups": the configuration area, on the approved
   design (navigation-concept-a.html, its six rules).

   1. One dark band says where the user is: "Configuration · 6238 (Popcorn Penguins)", Close at
      its right end. Close only leaves, asking first when a form has changes not saved.
   2. The sections are one list: Printers; under "Filaments" each filament (alphabetical) and
      Add a filament; then History, set apart by a line. From 480 px it stands down the left;
      below 480 px it is the menu behind the current section's name in the band's second row.
      The one exception: a profile's advanced settings put their own groups of settings in that
      place, and its back button is the way out.
   3. The way back from an item or a task is a bordered button naming where it goes
      ("‹ PETG"), before the title: in the band's second row below 480 px, at the head of the
      right column from 480 px.
   4. Every item's title is followed by a line saying what it is and what it belongs to.
   5. Every item's screen is one form with one foot: Save and Revert on the left, Remove on the
      right; Save grey until something changed, "Changes not saved" beside it when something
      has.
   6. Nothing opens below an item: a nozzle is a new row of the printer's list, the access code
      and the IP address are changed in their own fields, confirmations open in place of the
      foot.

   Sections: 'printers', 'f:<filament id>', 'add-filament', 'history'. An item or task (C.sub) is
   one step below its section: a printer, a printer connector, a profile, and the tasks Add a
   printer connector, Add a printer, Add a profile and Add a printer type for download. A
   profile's advanced settings (C.sub.adv) are part of the profile's form, one step below it. */
(function () {
  var PS = window.PS, S = PS.S, H = PS.h;
  var $ = H.$, el = H.el, msg = H.msg;
  /* section, sub: where the user is. form: the open form's draft and its rules. leaving: what to
     do once the user answers the question about changes not saved. confirm: a confirmation open
     in place of the foot. results: the printer connector's answers after a printer's Save. */
  var C = PS.C = { section: 'printers', sub: null, form: null, flash: null, leaving: null, confirm: null, menuOpen: false, results: {}, foot: null };
  var clockMin = 41;
  function nowTime() { return '2:' + (clockMin++) + ' pm'; }

  /* ================================================================ small builders */
  function bt(label, cls, fn) { var b = el('button', 'cfg-b' + (cls ? ' ' + cls : ''), label); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; }
  function lk(label, cls, fn) { var b = el('button', 'cfg-lk' + (cls ? ' ' + cls : ''), label); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; }
  function kindLine(parts) {
    /* parts: strings, with [text] for the bold name of what the item belongs to */
    var k = el('div', 'cfg-kind');
    parts.forEach(function (p) { if (Array.isArray(p)) k.appendChild(el('b', null, p[0])); else k.appendChild(document.createTextNode(p)); });
    return k;
  }
  function fld(label, control, note) {
    var f = el('div', 'cfg-fld');
    var l = el('label', null, label); f.appendChild(l);
    f.appendChild(control);
    if (note) f.appendChild(note);
    return f;
  }
  function input(value, onInput, o) {
    o = o || {};
    var i = el('input', 'cfg-in' + (o.cls ? ' ' + o.cls : '')); i.type = o.type || 'text'; i.value = value == null ? '' : value;
    if (o.max) i.maxLength = o.max; if (o.placeholder) i.placeholder = o.placeholder; i.autocomplete = 'off';
    i.addEventListener('input', function () { onInput(i.value, i); });
    return i;
  }
  function select(opts, value, on) {
    var s = el('select', 'cfg-in');
    opts.forEach(function (o) { var op = el('option', null, o[1]); op.value = o[0]; if (String(o[0]) === String(value)) op.selected = true; if (o[2]) op.disabled = true; s.appendChild(op); });
    s.addEventListener('change', function () { on(s.value); });
    return s;
  }
  function ro(text) { return el('div', 'cfg-in ro', text); }
  function grp(text, small) { var g = el('div', 'cfg-grp', text); if (small) g.appendChild(el('small', null, small)); return g; }
  function chev() { return el('span', 'cfg-chev', '›'); }
  /* a row that opens an item: name, a muted line or two, a chevron */
  function openRow(name, lines, fn, cls) {
    var r = el('button', 'cfg-row cfg-open' + (cls ? ' ' + cls : '')); r.type = 'button';
    var t = el('span', 'cfg-row-text'); t.appendChild(el('b', null, name));
    (lines || []).forEach(function (l) { if (!l) return; var s = el('small', Array.isArray(l) ? l[0] : null, Array.isArray(l) ? l[1] : l); t.appendChild(s); });
    r.appendChild(t); r.appendChild(chev());
    r.addEventListener('click', fn);
    return r;
  }
  function listWords(a) { return a.length <= 1 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }
  function ordinal(n) { return n + (n === 1 ? 'st' : n === 2 ? 'nd' : n === 3 ? 'rd' : 'th'); }

  /* ================================================================ where the user is */
  function filId(sec) { return sec && sec.indexOf('f:') === 0 ? sec.slice(2) : null; }
  function printerById(id) { return S.printers.filter(function (p) { return p.id === id; })[0]; }
  function connectorById(id) { return S.connectors.filter(function (c) { return c.id === id; })[0]; }
  /* the one list of sections, in order, with its two small labels */
  function sectionList() {
    var out = [{ id: 'printers', name: 'Printers' }, { lab: 'Filaments' }];
    PS.config().filaments.forEach(function (f) { out.push({ id: 'f:' + f.id, name: f.name }); });
    out.push({ id: 'add-filament', name: 'Add a filament', add: true });
    out.push({ sep: true }, { id: 'history', name: 'History' });
    return out;
  }
  function sectionName(sec) {
    var fid = filId(sec);
    if (fid) { var f = PS.findFilament(PS.config(), fid); return f ? f.name : 'Filament'; }
    return { printers: 'Printers', 'add-filament': 'Add a filament', history: 'History' }[sec];
  }
  function advOpen() { return !!(C.sub && C.sub.type === 'profile' && C.sub.adv); }
  var TASKS = { pair: 'Add a printer connector', add: 'Add a printer', addProfile: 'Add a profile', addDl: 'Add a printer type for download' };
  function subTitle() {
    var s = C.sub; if (!s) return null;
    if (TASKS[s.type]) return TASKS[s.type];
    if (s.type === 'printer') { var p = printerById(s.id); return p ? p.name : ''; }
    if (s.type === 'connector') { var c = connectorById(s.id); return c ? c.name : ''; }
    if (s.type === 'profile') { if (s.adv) return 'Advanced settings'; var pf = PS.findProfile(PS.config(), filId(C.section), s.pid); return pf ? pf.name : ''; }
    return '';
  }

  /* ================================================================ opening, moving and leaving */
  PS.openConfig = function (section, sub) {
    C.section = section || 'printers'; C.sub = sub || null; C.form = null; C.flash = null; C.leaving = null; C.confirm = null; C.menuOpen = false; C.askedFor = null; C.downloaded = null; C.fromFile = null; C.advBad = null;
    $('#config').hidden = false; PS.placeIcon($('#config'));
    render(); $('#cfg-body').scrollTop = 0;
  };
  function closeConfig() {
    C.form = null; C.leaving = null; C.menuOpen = false;
    $('#config').hidden = true; PS.placeIcon($('#wiz-header'));
    PS.afterConfig(); PS.rerender();
  }
  PS.closeConfig = closeConfig;
  function go(section, sub, flash) {
    C.section = section || C.section; C.sub = sub || null; C.form = null; C.leaving = null; C.confirm = null; C.menuOpen = false; C.flash = flash || null; C.askedFor = null; C.downloaded = null; C.fromFile = null; C.advBad = null;
    render(); $('#cfg-body').scrollTop = 0;
  }
  PS.cfgGo = go;
  PS.cfgRender = function () { if (!$('#config').hidden) render(); };
  PS.cfgReset = function () { C.results = {}; C.form = null; C.leaving = null; C.confirm = null; C.menuOpen = false; C.flash = null; };
  function formDirty() { return !!(C.form && C.form.dirty && C.form.dirty()); }
  /* whether anything was typed in a task's fields */
  function typed() { for (var i = 0; i < arguments.length; i++) if (String(arguments[i] || '').trim()) return true; return false; }
  /* every way off a form with changes not saved asks first, at the top of the form */
  function guarded(fn) {
    C.menuOpen = false;
    if (formDirty()) { C.leaving = fn; render(); $('#cfg-body').scrollTop = 0; return; }
    fn();
  }
  PS.cfgGuarded = guarded;

  /* ================================================================ the frame: band, list, head */
  function render() {
    var cfg = PS.config();
    if (filId(C.section) && !PS.findFilament(cfg, filId(C.section))) { C.section = 'printers'; C.sub = null; C.form = null; }
    renderBand(); renderRail(); renderHead();
    var body = $('#cfg-body'); body.innerHTML = '';
    var col = el('div', 'cfg-col'); body.appendChild(col);
    C.foot = null;
    if (C.leaving && C.form) col.appendChild(askBox());
    if (!C.sub && S.unusable) col.appendChild(unusableMsg());
    if (C.flash) col.appendChild(msg('ok', null, C.flash));
    var s = C.sub, fid = filId(C.section);
    if (s) {
      if (s.type === 'printer') renderPrinter(col);
      else if (s.type === 'connector') renderConnector(col);
      else if (s.type === 'profile') renderProfile(col);
      else if (s.type === 'pair') renderPair(col);
      else if (s.type === 'add') renderAddPrinter(col);
      else if (s.type === 'addProfile') renderAddProfile(col);
      else if (s.type === 'addDl') renderAddDownload(col);
    } else if (C.section === 'printers') renderPrinters(col);
    else if (fid) renderFilament(col);
    else if (C.section === 'add-filament') renderSearch(col);
    else if (C.section === 'history') renderHistory(col);
    refreshFoot();
  }
  function backButton() {
    if (advOpen()) {
      /* out of advanced settings, back to the profile: the same form, its changes kept */
      var pf = PS.findProfile(PS.config(), filId(C.section), C.sub.pid), nm = pf ? pf.name : 'Profile';
      var ab = bt('‹ ' + nm, 'cfg-back', function () { C.sub = { type: 'profile', pid: C.sub.pid }; C.menuOpen = false; C.flash = null; render(); $('#cfg-body').scrollTop = 0; });
      ab.setAttribute('aria-label', 'Back to ' + nm);
      return ab;
    }
    var b = bt('‹ ' + sectionName(C.section), 'cfg-back', function () { guarded(function () { go(C.section); }); });
    b.setAttribute('aria-label', 'Back to ' + sectionName(C.section));
    return b;
  }
  /* the groups of settings of advanced settings, in place of the sections: its two tabs and their groups */
  function advGroups() {
    var out = [];
    [['print', 'Print settings', PS.PRINT_SECTIONS], ['filament', 'Filament', PS.FILAMENT_SECTIONS]].forEach(function (t) {
      out.push({ lab: t[1] });
      t[2].forEach(function (s) { out.push({ id: t[0] + ':' + s.name, name: s.name, tab: t[0], section: s }); });
    });
    return out;
  }
  function advCurrent() { var g = advGroups().filter(function (x) { return x.id && x.id === C.advSec; })[0]; if (!g) { g = advGroups()[1]; C.advSec = g.id; } return g; }
  function advButtons(host, cls) {
    var cur = advCurrent(), d = C.form && C.form.d;
    advGroups().forEach(function (g) {
      if (g.lab) { host.appendChild(el('div', cls + '-lab', g.lab)); return; }
      var on = g.id === cur.id;
      var b = el('button', cls + '-it' + (on ? ' on' : '')); b.type = 'button';
      b.appendChild(el('span', 'cfg-it-name', g.name));
      var n = d ? g.section.groups.reduce(function (a, gr) { return a + gr.rows.filter(function (r) { return d.vals.hasOwnProperty(r.key); }).length; }, 0) : 0;
      if (n) b.appendChild(el('span', 'cfg-n', String(n)));
      if (on) b.setAttribute('aria-current', 'true');
      b.addEventListener('click', function (e) { e.stopPropagation(); C.advSec = g.id; C.menuOpen = false; render(); $('#cfg-body').scrollTop = 0; });
      host.appendChild(b);
    });
  }
  /* the band: the caption, Close, and below 480 px the second row (the section's menu, or the way
     back and the title; in a profile's advanced settings, the way back and the menu of its groups) */
  function renderBand() {
    var line = $('#cfg-line'); line.innerHTML = '';
    if (advOpen()) {
      line.appendChild(backButton());
      var am = bt(advCurrent().name, 'cfg-menu-btn', function (e) { e.stopPropagation(); C.menuOpen = !C.menuOpen; renderMenu(); });
      am.setAttribute('aria-haspopup', 'menu'); am.setAttribute('aria-expanded', C.menuOpen ? 'true' : 'false');
      am.setAttribute('aria-label', 'Groups of settings: ' + advCurrent().name);
      am.appendChild(el('span', 'cfg-caret'));
      line.appendChild(am);
    } else if (C.sub) {
      line.appendChild(backButton());
      var t = el('span', 'cfg-line-title', subTitle()); t.title = subTitle(); line.appendChild(t);
    } else {
      var m = bt(sectionName(C.section), 'cfg-menu-btn', function (e) { e.stopPropagation(); C.menuOpen = !C.menuOpen; renderMenu(); });
      m.setAttribute('aria-haspopup', 'menu'); m.setAttribute('aria-expanded', C.menuOpen ? 'true' : 'false');
      m.appendChild(el('span', 'cfg-caret'));
      line.appendChild(m);
    }
    renderMenu();
  }
  function sectionButtons(host, cls) {
    sectionList().forEach(function (s) {
      if (s.lab) { host.appendChild(el('div', cls + '-lab', s.lab)); return; }
      if (s.sep) { host.appendChild(el('div', cls + '-sep')); return; }
      var on = C.section === s.id;
      var b = el('button', cls + '-it' + (s.add ? ' add' : '') + (on ? ' on' : ''), s.name); b.type = 'button';
      if (on) b.setAttribute('aria-current', C.sub ? 'true' : 'page');
      b.addEventListener('click', function (e) {
        e.stopPropagation();
        if (on && !C.sub) { C.menuOpen = false; renderMenu(); return; }
        guarded(function () { go(s.id); });
      });
      host.appendChild(b);
    });
  }
  function renderRail() {
    var nav = $('#cfg-nav'); nav.innerHTML = '';
    nav.classList.toggle('adv-groups', advOpen());
    nav.setAttribute('aria-label', advOpen() ? 'Groups of settings' : 'Sections of the configuration');
    if (advOpen()) advButtons(nav, 'cfg-rail'); else sectionButtons(nav, 'cfg-rail');
  }
  function renderMenu() {
    var m = $('#cfg-menu'); m.innerHTML = '';
    m.hidden = !(C.menuOpen && (!C.sub || advOpen()));
    m.setAttribute('aria-label', advOpen() ? 'Groups of settings' : 'Sections of the configuration');
    var mb = document.querySelector('#cfg-line .cfg-menu-btn'); if (mb) mb.setAttribute('aria-expanded', m.hidden ? 'false' : 'true');
    if (!m.hidden) { if (advOpen()) advButtons(m, 'cfg-mn'); else sectionButtons(m, 'cfg-mn'); }
  }
  function renderHead() {
    var h = $('#cfg-head'); h.innerHTML = '';
    h.hidden = !C.sub;
    if (!C.sub) return;
    h.appendChild(backButton());
    var t = el('span', 'cfg-ttl', subTitle()); t.title = subTitle(); h.appendChild(t);
  }
  function unusableMsg() {
    var m = msg('warn', 'The saved configuration of ' + PS.GROUP + ' cannot be used.', 'PenguinSlicer uses its default until a change is saved here.');
    var dt = el('details'); dt.appendChild(el('summary', null, 'Details')); dt.appendChild(el('div', null, 'Rule 9: the filament "PETG" names the profile "Structural" twice.')); m.appendChild(dt);
    return m;
  }
  /* the question when leaving a form with changes not saved */
  function askBox() {
    var a = el('div', 'cfg-ask');
    var acts = el('div', 'cfg-foot');
    var then = C.leaving;
    /* a task (Add a printer connector, Add a printer, Add a filament, Add a profile) has nothing to
       save: once something was typed in it, leaving asks only whether to drop what was typed */
    if (C.form.task) {
      a.appendChild(el('b', null, 'Leave ' + C.form.name + '? What you typed is not kept.'));
      acts.appendChild(bt('Leave', 'pri', function () { C.leaving = null; C.form = null; then(); }));
      acts.appendChild(bt('Keep going', null, function () { C.leaving = null; render(); }));
      a.appendChild(acts);
      return a;
    }
    a.appendChild(el('b', null, C.form.name + ' has changes that are not saved.'));
    var sv = bt('Save', 'pri', function () {
      C.leaving = null;
      C.form.save(function () { then(); });
    });
    sv.disabled = C.form.valid && !C.form.valid();
    acts.appendChild(sv);
    acts.appendChild(bt('Leave without saving', null, function () { C.leaving = null; C.form = null; then(); }));
    acts.appendChild(bt('Keep editing', null, function () { C.leaving = null; render(); }));
    a.appendChild(acts);
    return a;
  }

  /* ================================================================ forms: draft, foot, Save, Revert */
  /* the open form keeps its draft across renders while it stays on the same screen */
  function form(key, make) {
    if (!C.form || C.form.key !== key) C.form = { key: key, d: make() };
    return C.form;
  }
  /* the one foot of a form: Save and Revert at the left, "Changes not saved", Remove at the right */
  function foot(o) {
    var f = el('div', 'cfg-foot');
    var save = bt('Save', 'pri', function () { if (!save.disabled) C.form.save(); });
    var rev = bt('Revert', null, function () { C.form.d = C.form.make ? C.form.make() : C.form.d; C.leaving = null; render(); });
    var note = el('span', 'cfg-dirty', 'Changes not saved');
    f.appendChild(save); if (!o.noRevert) f.appendChild(rev); f.appendChild(note);
    if (o.remove) {
      var rm = lk(o.remove, 'cfg-rm', function () { C.confirm = o.confirmKey; render(); });
      if (o.removeOff) { rm.disabled = true; rm.title = o.removeOff; }
      f.appendChild(rm);
    }
    C.foot = { save: save, rev: rev, note: note, el: f };
    return f;
  }
  /* the foot's parts, or stand-ins while a confirmation is open in its place */
  function footRefs() {
    if (!C.foot) C.foot = { el: el('div'), save: el('button'), rev: el('button'), note: el('span') };
    return C.foot;
  }
  function refreshFoot() {
    var ft = C.foot; if (!ft || !C.form) return;
    var d = formDirty(), v = !C.form.valid || C.form.valid();
    ft.save.disabled = !d || !v || !!C.form.busy;
    ft.save.classList.toggle('off', ft.save.disabled);
    ft.rev.disabled = !!C.form.busy;
    ft.note.hidden = !d;
  }
  /* a task's one button, at its foot */
  function taskFoot(label) {
    var f = el('div', 'cfg-foot');
    var b = bt(label, 'pri', function () { if (!b.disabled) C.form.run(); });
    f.appendChild(b);
    C.foot = null;
    return { el: f, btn: b };
  }
  /* a confirmation, in place of the foot */
  function confirmBox(question, extra, verb, onYes, host) {
    var box = el('div', 'cfg-confirm');
    box.appendChild(el('p', null, question));
    (extra || []).forEach(function (t) { box.appendChild(el('p', 'cfg-note', t)); });
    if (host) box.appendChild(host);
    var acts = el('div', 'cfg-foot');
    var yes = bt(verb, 'danger', function () { onYes(yes, acts); });
    acts.appendChild(yes); acts.appendChild(bt('Cancel', null, function () { C.confirm = null; render(); }));
    box.appendChild(acts);
    return box;
  }

  /* ================================================================ the one save of the configuration */
  /* o: msgHost, buttons, saveBtn, lines, op() -> {fn}, check, itemName, section, removeOp, leave(), done(op) */
  PS.saveFlow = function (o) {
    o.msgHost.innerHTML = '';
    var label = o.saveBtn.textContent;
    o.saveBtn.textContent = 'Saving…'; o.saveBtn.disabled = true;
    if (C.form && o.fromForm) C.form.busy = true;
    setTimeout(function () {
      if (C.form) C.form.busy = false;
      var outcome = S.nextSave;
      if ((outcome === 'refused' || outcome === 'unreachable') && !o.check) outcome = 'ok';
      if (outcome === 'conflict_removed' && !o.removeOp) outcome = 'conflict_same';
      o.saveBtn.textContent = label; o.saveBtn.disabled = false;
      if (outcome === 'ok') { S.nextSave = 'ok'; PS.syncBar(); commit(o); return; }
      S.nextSave = 'ok'; PS.syncBar();
      if (outcome === 'refused') {
        o.msgHost.appendChild(msg('error', 'Layer height 0.42 mm is more than a 0.4 mm nozzle prints, at most 0.28 mm.', 'Change the value, then save again.'));
        return;
      }
      if (outcome === 'unreachable') {
        o.msgHost.appendChild(msg('error', 'Something went wrong inside PenguinSlicer.', 'Tell PenguinSlicer developers what you were doing when it happened.'));
        return;
      }
      var t = '2:31 pm';
      if (outcome === 'conflict_removed') {
        /* nothing that navigates sits at the foot: the way on is the back button or the list */
        o.removeOp(); addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Removed ' + o.itemName + '.'] });
        if (C.form) C.form.dirty = function () { return false; };
        o.msgHost.appendChild(msg('warn', 'Alex Chen removed ' + o.itemName + ' at ' + t + ', after you opened this screen.',
          C.sub ? 'Your change is not saved. The button at the top goes back.' : 'Your change is not saved. Choose another section.'));
        swapButtons(o, []);
        return;
      }
      if (outcome === 'conflict_other') { S.ops.push(PS.OPS.tough); addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: [PS.toughLine()] }); }
      else addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Changed ' + (o.itemName || 'the configuration') + '.'] });
      var same = outcome === 'conflict_same';
      var what = same ? 'Alex Chen changed ' + o.itemName + ' at ' + t + ', after you opened this screen.' : 'Alex Chen saved a change at ' + t + ', after you opened this screen.';
      if (o.wizardButtons) {
        o.msgHost.appendChild(msg('warn', what, same ? 'Save again to replace their change with yours, or leave without saving.' : 'Save again to add your change to theirs, or leave without saving.'));
        swapButtons(o, [H.btn('Save again', function () { o.msgHost.innerHTML = ''; restore(o); commit(o); }, 'primary'),
          H.btn('Leave without saving', function () { restore(o); if (o.leave) o.leave(); })]);
        return;
      }
      /* in the configuration area the choice stays on the form: Save again, or Revert to theirs */
      o.msgHost.appendChild(msg('warn', what, same ? 'Save again to replace their change with yours, or Revert to see theirs.' : 'Save again to add your change to theirs, or Revert to see theirs.'));
      swapButtons(o, [bt('Save again', 'pri', function () { o.msgHost.innerHTML = ''; restore(o); commit(o); }),
        bt('Revert', null, function () { C.form = null; render(); })]);
    }, 450);
  };
  function swapButtons(o, list) {
    o.saved = Array.prototype.slice.call(o.buttons.childNodes);
    o.buttons.innerHTML = ''; list.forEach(function (b) { o.buttons.appendChild(b); });
  }
  function restore(o) { if (o.saved) { o.buttons.innerHTML = ''; o.saved.forEach(function (n) { o.buttons.appendChild(n); }); o.saved = null; } }
  function addEntry(e) { S.history.unshift(e); e.snap = S.ops.slice(); }
  function commit(o) {
    var opObj = o.op();
    S.ops.push(opObj);
    addEntry({ kind: 'save', who: PS.ME, day: null, time: nowTime(), lines: o.lines });
    PS.afterConfig(true);
    if (o.done) { o.done(opObj); return; }
    go(C.section, C.sub, o.lines);
  }
  PS.addEntry = addEntry;

  /* after any change of the configuration: the open plate follows */
  PS.afterConfig = function () {
    var cfg = PS.config();
    var f = PS.findFilament(cfg, S.plate.filamentId);
    if (!f) {
      var nf = cfg.filaments.filter(function (x) { return !x.lost && PS.fits(x.catalog, PS.targetKey()); })[0] || cfg.filaments[0];
      PS.notify('warn', (S.plate.filamentName || 'The filament') + ' is no longer in the configuration.', 'The parts now use ' + nf.name + ' · ' + nf.profiles[0].name + '.');
      S.plate.filamentId = nf.id; S.plate.profileId = nf.profiles[0].id; S.plate.slices = {};
    } else if (!PS.findProfile(cfg, f.id, S.plate.profileId)) {
      PS.notify('warn', (S.plate.profileName || 'The profile') + ' is no longer in the configuration.', 'The parts now use ' + f.name + ' · ' + f.profiles[0].name + '.');
      S.plate.profileId = f.profiles[0].id; S.plate.slices = {};
    }
    var f2 = PS.findFilament(cfg, S.plate.filamentId), p2 = PS.findProfile(cfg, f2.id, S.plate.profileId);
    S.plate.filamentName = f2.name; S.plate.profileName = p2.name;
    if (!PS.choiceItems().some(function (i) { return i.key === S.plate.target; })) PS.setTarget(PS.startTarget(cfg));
  };

  /* ================================================================ Printers */
  function stateWords(p) {
    if (!PS.connected(p)) return 'Not connected';
    if (p.state === 'waiting') return 'Waiting for a person';
    if (p.state === 'printing' || p.state === 'sending') return 'Printing ' + p.job.pct + '%' + (p.job.sender ? ', ' + (p.job.you ? 'you' : p.job.sender) : '');
    if (!p.nozzleKnown) return 'Nozzle not known';
    return 'Free';
  }
  function dupWarnings(p) {
    return S.printers.filter(function (q) { return q !== p && q.model && q.model === p.model && q.serialEnd === p.serialEnd; }).map(function (q) {
      var a = [p.name, q.name].sort();
      return a[0] + ' and ' + a[1] + ' are both Bambu Lab ' + p.model + ' printers with serial numbers ending ' + p.serialEnd + '. If they are one printer, remove one of them.';
    });
  }
  function nozzleCount(p) { var n = p.nozzles.length; return n === 1 ? '1 nozzle' : n + ' nozzles'; }
  function renderPrinters(col) {
    var cfg = PS.config();
    if (!S.connectors.length) {
      col.appendChild(el('p', 'cfg-empty', 'No printer connector is paired yet.'));
      col.appendChild(el('p', 'cfg-note cfg-empty-how', 'A printer connector is the program that links PenguinSlicer to the printers on its network. Pair one, then add its printers.'));
    }
    S.connectors.forEach(function (c) {
      col.appendChild(openRow(c.name, [[c.online ? 'ok' : null, 'Printer connector · ' + (c.online ? 'Online' : 'Offline since ' + c.offlineSince)]], function () { go('printers', { type: 'connector', id: c.id }); }, 'cfg-conn'));
      var list = el('div', 'cfg-under');
      S.printers.filter(function (p) { return p.conn === c.id; }).sort(H.byName).forEach(function (p) {
        var lines = PS.supported(p) ? ['Bambu Lab ' + p.model + ' · ' + stateWords(p) + ' · ' + nozzleCount(p)] : [['amber', PS.unsupportedLine(p)]];
        dupWarnings(p).forEach(function (w) { lines.push(['amber', w]); });
        list.appendChild(openRow(p.name, lines, function () { go('printers', { type: 'printer', id: p.id }); }, PS.supported(p) ? '' : 'unsupported'));
      });
      list.appendChild(lk('Add a printer to ' + c.name, 'cfg-add', function () { go('printers', { type: 'add', conn: c.id }); }));
      col.appendChild(list);
    });
    col.appendChild(lk('Add a printer connector', 'cfg-add', function () { go('printers', { type: 'pair' }); }));
    /* For download: a list of printer types, each removed with a question in its own row */
    col.appendChild(grp('For download'));
    if (!cfg.downloads.length) col.appendChild(el('p', 'cfg-note cfg-dl-none', 'None. Add a printer type to slice for a printer PenguinSlicer does not send to.'));
    cfg.downloads.forEach(function (d) {
      var r = el('div', 'cfg-row');
      var t = el('div', 'cfg-row-text'); t.appendChild(el('b', null, PS.pname(d.key)));
      if (d.noLonger) t.appendChild(el('small', null, 'No longer offered. It still slices.'));
      if (d.lost) t.appendChild(el('small', 'amber', 'PenguinSlicer can no longer slice for this printer type. Remove it and add another.'));
      r.appendChild(t);
      if (C.confirm === 'dl:' + d.key) {
        r.classList.add('asking');
        var mh = el('div');
        r.appendChild(confirmBox('Remove ' + PS.pname(d.key) + ' from For download?', null, 'Remove', function (b, acts) {
          PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: b, itemName: PS.pname(d.key), lines: ['Removed ' + PS.pname(d.key) + ' from For download.'],
            op: function () { var k = d.key; return { fn: function (cf) { cf.downloads = cf.downloads.filter(function (x) { return x.key !== k; }); } }; },
            done: function () { go('printers', null, ['Removed ' + PS.pname(d.key) + ' from For download.']); } });
        }, mh));
      } else r.appendChild(lk('Remove', 'cfg-rowlk', function () { C.confirm = 'dl:' + d.key; C.flash = null; render(); }));
      col.appendChild(r);
    });
    var ad = lk('Add a printer type for download', 'cfg-add', function () { go('printers', { type: 'addDl' }); });
    var dlModels = {}; cfg.downloads.forEach(function (x) { dlModels[PS.pparts(x.key).model] = true; });
    if (PS.DOWNLOAD_MODELS.every(function (m) { return dlModels[m]; })) { ad.disabled = true; ad.title = 'For download already holds every printer type PenguinSlicer offers.'; }
    col.appendChild(ad);
  }

  /* ---- a printer: one form. Name, its serial number, IP address and access code (asked of its
     printer connector when the screen opens, shown whole only here), and its nozzles, all saved by
     its Save; the printer connector's answer about a new access code or IP address arrives after */
  function printerDraft(p) {
    return function () { return { name: p.name, code: null, ip: null, nozzles: p.nozzles.map(function (k) { return { size: String(k.size), flow: k.flow, was: k }; }) }; };
  }
  function nozzleOfRow(k, flows) { var s = parseFloat(k.size); return { size: s, flow: flows ? PS.normFlow(s, k.flow) : 'std' }; }
  /* the printer connector's answer to "show me this printer's serial number, IP address and access code" */
  C.asked = {};
  function askWhole(p) {
    var c = PS.connectorOf(p);
    if (!c.online) { C.asked[p.id] = 'offline'; return; }
    C.asked[p.id] = 'asking';
    setTimeout(function () { if (C.asked[p.id] === 'asking') { C.asked[p.id] = PS.connectorOf(p) && PS.connectorOf(p).online ? 'shown' : 'offline'; PS.cfgRender(); } }, C.askMs);
  }
  C.askMs = 1200;
  function renderPrinter(col) {
    var p = printerById(C.sub.id);
    if (!p) { go('printers'); return; }
    var c = PS.connectorOf(p), make = printerDraft(p);
    var F = form('printer:' + p.id, make); F.make = make; F.name = p.name;
    /* asked once each time the screen is opened, not again after its own Save */
    if (C.askedFor !== p.id) { C.askedFor = p.id; askWhole(p); }
    var d = F.d, flows = PS.MODELS[p.model] && PS.MODELS[p.model].flows, res = C.results[p.id] || {};
    /* what it is and what it belongs to */
    var kp = ['Printer on ', [c.name]];
    if (!c.online) kp.push(' (offline since ' + c.offlineSince + ')');
    if (p.model) kp.push(' · Bambu Lab ' + p.model);
    if (PS.supported(p)) kp.push(' · ' + stateWords(p));
    /* the whole serial number stands in its field below once shown; until then the last four characters */
    if (C.asked[p.id] !== 'shown') kp.push(' · Serial number ending ' + p.serialEnd);
    col.appendChild(kindLine(kp));
    if (p.standing === 'believed') col.appendChild(el('p', 'cfg-note cfg-under-kind', PS.firstPrintsLine(p)));
    if (!PS.supported(p)) col.appendChild(el('p', 'cfg-note amber cfg-under-kind', PS.unsupportedLine(p)));
    dupWarnings(p).forEach(function (w) { col.appendChild(el('p', 'cfg-note amber cfg-under-kind', w)); });
    /* Name */
    var nameBad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; checkName(); refreshFoot(); }, { max: 40 }), nameBad));
    function nameErr() {
      var v = d.name.trim();
      if (!v) return 'A name has 1 to 40 characters.';
      if (S.printers.some(function (x) { return x !== p && x.name.toLowerCase() === v.toLowerCase(); })) return 'Another printer of this Onshape group is named ' + v + '.';
      return '';
    }
    function checkName() { nameBad.textContent = nameErr(); }
    checkName();
    /* the serial number, IP address and access code: asked of the printer connector as the screen opens,
       shown whole here and nowhere else, never kept by PenguinSlicer; the IP address and the access code
       are changed in their own fields */
    var asked = C.asked[p.id];
    {
      if (asked === 'asking') { var al = el('p', 'cfg-note cfg-asking'); al.appendChild(el('span', 'spin')); al.appendChild(document.createTextNode(' Asking ' + c.name + '…')); col.appendChild(al); }
      else if (asked === 'offline') col.appendChild(el('p', 'cfg-note amber cfg-asking', c.name + ' is not connected, so these cannot be shown.'));
      var sv = el('div', 'cfg-in ro cfg-whole');
      sv.textContent = asked === 'shown' ? p.serial : '';
      col.appendChild(fld('Serial number', sv));
      col.appendChild(secretField('IP address', 'ip', 'IP address'));
      col.appendChild(secretField('Access code', 'code', 'access code'));
    }
    function secretField(label, key, word) {
      var box = el('div', 'cfg-in cfg-sec'), note = el('div', 'cfg-note');
      if (d[key] === null) {
        box.classList.add('ro'); box.appendChild(el('span', 'cfg-sec-val cfg-whole', asked === 'shown' ? p[key] : ''));
        box.appendChild(lk('Change', 'cfg-inlk', function () { d[key] = ''; C.results[p.id] = {}; render(); var i = $('#cfg-body .cfg-sec.edit input'); if (i) i.focus(); }));
        var r = res[key];
        if (r === 'trying') { note.textContent = key === 'code' ? 'Saved. ' + c.name + ' is trying the new access code on ' + p.name + '.' : 'Saved. ' + c.name + ' is trying the new IP address for ' + p.name + '.'; note.classList.add('amber'); }
        else if (r === 'accepted') { note.textContent = key === 'code' ? p.name + ' accepted the new access code.' : p.name + ' is connected at the new IP address.'; note.classList.add('ok'); }
        else if (r === 'rejected') { note.textContent = p.name + ' rejected the new access code. Check it on the printer\'s screen, then change it again.'; note.classList.add('bad'); }
        else if (r === 'offline') { note.textContent = 'Saved. ' + c.name + ' is offline. PenguinSlicer keeps trying to pass the new ' + word + ' to ' + c.name + ' for 10 minutes.'; note.classList.add('amber'); }
        else note.textContent = 'Only ' + c.name + ' keeps it.';
      } else {
        box.classList.add('edit');
        var i = el('input', 'cfg-sec-input' + (key === 'code' ? ' code' : '')); i.type = 'text'; i.value = d[key]; i.autocomplete = 'off'; i.maxLength = key === 'code' ? 16 : 64;
        i.setAttribute('aria-label', 'New ' + word);
        i.addEventListener('input', function () { d[key] = i.value; refreshFoot(); });
        box.appendChild(i);
        box.appendChild(lk('Do not change', 'cfg-inlk', function () { d[key] = null; render(); }));
        note.textContent = 'PenguinSlicer passes it to ' + c.name + ' and does not keep it.';
      }
      return fld(label, box, note);
    }
    /* its nozzles: rows of size and flow only, the fitted one marked; a new nozzle is a new row with
       two menus; removing a row takes it off the list until Save */
    if (PS.supported(p)) {
      col.appendChild(grp('Nozzles for this printer'));
      var f = PS.fitted(p), marked = false;
      var matchOf = function (k) { if (marked || !f || !PS.fittedMatches(p, k)) return false; marked = true; return true; };
      if (!f) col.appendChild(el('p', 'cfg-note cfg-fitline', p.name + ' has not reported the nozzle fitted now. PenguinSlicer reads it when ' + c.name + ' reaches the printer.'));
      else if (p.catalogLine) col.appendChild(el('p', 'cfg-note cfg-fitline amber', PS.catalogLineOf(p)));
      else if (!p.nozzles.some(function (k) { return PS.fittedMatches(p, k); })) col.appendChild(el('p', 'cfg-note cfg-fitline amber', PS.connected(p) ? p.name + ' reports a ' + PS.nozzleWords(f) + ' fitted now. It is not in this list.' : p.name + ' last reported a ' + PS.nozzleWords(f) + '. It is not in this list.'));
      var left = d.nozzles.length;
      d.nozzles.forEach(function (k, i) {
        if (k.was) {
          var r = el('div', 'cfg-row');
          var t = el('div', 'cfg-row-text');
          t.appendChild(el('b', null, PS.nozzleShort(k.was)));
          if (matchOf(k.was)) t.appendChild(el('small', PS.connected(p) ? 'ok' : null, (PS.connected(p) ? 'On ' + p.name + ' now' : 'Last reported by ' + p.name) + (f.flow === null ? '. It does not report the flow.' : '')));
          r.appendChild(t);
          var rm = lk('Remove', 'cfg-rowlk', function () { d.nozzles.splice(i, 1); render(); });
          if (left === 1) { rm.disabled = true; rm.title = 'A printer has at least one nozzle.'; }
          r.appendChild(rm);
          col.appendChild(r);
        } else col.appendChild(newNozzleRow(k, i));
      });
      /* one new row at a time, as the approved picture draws it: the row stands where the link was */
      if (!d.nozzles.some(function (k) { return !k.was; })) col.appendChild(lk('Add a nozzle', 'cfg-add', function () {
        var free = PS.catalogNozzles(p.model).filter(function (n) { return !d.nozzles.some(function (k) { return PS.sameNozzle(nozzleOfRow(k, flows), n); }); })[0] || { size: 0.4, flow: 'std' };
        d.nozzles.push({ size: String(free.size), flow: free.flow });
        render(); var rows = $all('#cfg-body .cfg-row.new'); if (rows.length) rows[rows.length - 1].querySelector('select').focus();
      }));
    }
    function newNozzleRow(k, i) {
      var r = el('div', 'cfg-row new');
      var pair = el('div', 'cfg-pair cfg-nzrow');
      pair.appendChild(select(PS.NOZZLE_SIZES.map(function (s) { return [String(s), s + ' mm']; }), k.size, function (v) { k.size = v; if (v === '0.2') k.flow = 'std'; render(); }));
      /* Orca's catalog: no High Flow at 0.2 mm, nor on a model without it */
      var hfOk = flows && k.size !== '0.2';
      pair.appendChild(select(hfOk ? [['std', 'Standard'], ['hf', 'High Flow']] : [['std', 'Standard']], hfOk ? k.flow : 'std', function (v) { k.flow = v; render(); }));
      pair.firstChild.setAttribute('aria-label', 'Size'); pair.childNodes[1].setAttribute('aria-label', 'Flow');
      pair.appendChild(lk('Remove', 'cfg-inlk', function () { d.nozzles.splice(i, 1); render(); }));
      r.appendChild(pair);
      var bad = el('div', 'cfg-bad', rowErr(k, i)); r.appendChild(bad);
      return r;
    }
    function rowErr(k, i) {
      var n = nozzleOfRow(k, flows);
      var same = d.nozzles.some(function (o, j) { return j !== i && PS.sameNozzle(nozzleOfRow(o, flows), n) && (o.was || j < i); });
      return same ? p.name + ' already has a ' + PS.nozzleWords(n) + '.' : '';
    }
    F.dirty = function () {
      if (d.name.trim() !== p.name) return true;
      if (d.code !== null && d.code.trim()) return true;
      if (d.ip !== null && d.ip.trim()) return true;
      if (d.nozzles.length !== p.nozzles.length) return true;
      return d.nozzles.some(function (k, i) { return k.was !== p.nozzles[i]; });
    };
    F.valid = function () { return !nameErr() && !d.nozzles.some(function (k, i) { return !k.was && rowErr(k, i); }); };
    F.save = function (then) {
      var lines = [], old = p.name, v = d.name.trim();
      F.busy = true; refreshFoot(); if (C.foot) C.foot.save.textContent = 'Saving…';
      setTimeout(function () {
        F.busy = false;
        if (v !== old) { p.name = v; lines.push('Renamed the printer ' + old + ' to ' + v + '.'); }
        var now = [];
        d.nozzles.forEach(function (k) { if (k.was) now.push(k.was); else { var n = nozzleOfRow(k, flows); now.push(n); lines.push('Added a ' + PS.nozzleWords(n) + ' to ' + v + '.'); } });
        p.nozzles.forEach(function (k) { if (now.indexOf(k) < 0) lines.push('Removed the ' + PS.nozzleWords(k) + ' from ' + v + '.'); });
        p.nozzles = now;
        if (lines.length) addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: lines });
        if (d.ip !== null && d.ip.trim()) p.ip = d.ip.trim();
        if (d.code !== null && d.code.trim() && S.nextAdd !== 'rejected') p.code = d.code.trim();
        var r = {}, code = d.code !== null && d.code.trim(), ip = d.ip !== null && d.ip.trim();
        if (code) r.code = c.online ? 'trying' : 'offline';
        if (ip) r.ip = c.online ? 'trying' : 'offline';
        C.results[p.id] = r;
        C.form = null;
        if (r.code === 'trying' || r.ip === 'trying') {
          var rejected = S.nextAdd === 'rejected';
          setTimeout(function () {
            var rr = C.results[p.id]; if (!rr) return;
            if (rr.code === 'trying') rr.code = rejected ? 'rejected' : 'accepted';
            if (rr.ip === 'trying') rr.ip = 'accepted';
            if (rejected) { S.nextAdd = 'added'; PS.syncBar(); }
            PS.cfgRender();
          }, 1800);
        }
        PS.renderIcon();
        if (then) then(); else render();
      }, 450);
    };
    var mh = el('div'); col.appendChild(mh);
    if (C.confirm === 'removePrinter') {
      var going = p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending');
      var second = going ? (p.job.sender ? (p.job.you ? PS.ME : p.job.sender) + '\'s print on it keeps printing, but PenguinSlicer stops following it.' : 'The print on it keeps printing, but PenguinSlicer stops following it.')
        : 'Nobody in ' + PS.GROUP + ' can send to it until it is added again.';
      col.appendChild(confirmBox('Remove ' + p.name + '? ' + second, null, 'Remove', function () { removePrinter(p); }));
    } else col.appendChild(foot({ remove: 'Remove this printer', confirmKey: 'removePrinter' }));
  }
  function $all(s) { return Array.prototype.slice.call(document.querySelectorAll(s)); }

  /* ---- a printer connector: one form, its name; Remove at the right */
  function renderConnector(col) {
    var c = connectorById(C.sub.id);
    if (!c) { go('printers'); return; }
    var printers = S.printers.filter(function (p) { return p.conn === c.id; }).sort(H.byName);
    var make = function () { return { name: c.name }; };
    var F = form('connector:' + c.id, make); F.make = make; F.name = c.name;
    var d = F.d;
    col.appendChild(kindLine(['Printer connector of ', [PS.GROUP], ' · ' + (c.online ? 'Online' : 'Offline since ' + c.offlineSince)]));
    col.appendChild(el('p', 'cfg-note cfg-under-kind', 'Runs on ' + c.system + ' · Paired by ' + c.pairedBy + ' on ' + c.pairedOn));
    var bad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; bad.textContent = err(); refreshFoot(); }, { max: 40 }), bad));
    function err() {
      var v = d.name.trim();
      if (!v) return 'A name has 1 to 40 characters.';
      if (S.connectors.some(function (x) { return x !== c && x.name.toLowerCase() === v.toLowerCase(); })) return 'Another printer connector of this Onshape group is named ' + v + '.';
      return '';
    }
    bad.textContent = err();
    col.appendChild(fld('Its printers', ro(printers.length ? printers.map(function (p) { return p.name; }).join(', ') : 'None yet. Add them in Printers.')));
    /* the guide's page is not in the mockup: a link that goes nowhere, like the other guide links */
    var mv = el('p', 'cfg-note cfg-guide'); mv.appendChild(lk('Moving this printer connector to another computer', 'cfg-txtlk', function () {})); col.appendChild(mv);
    F.dirty = function () { return d.name.trim() !== c.name; };
    F.valid = function () { return !err(); };
    F.save = function (then) {
      F.busy = true; refreshFoot(); if (C.foot) C.foot.save.textContent = 'Saving…';
      setTimeout(function () {
        F.busy = false;
        var old = c.name; c.name = d.name.trim();
        addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Renamed the printer connector ' + old + ' to ' + c.name + '.'] });
        C.form = null; PS.renderIcon();
        if (then) then(); else render();
      }, 450);
    };
    if (C.confirm === 'removeConn') {
      var going = printers.filter(function (p) { return p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending'); });
      var q = 'Remove the printer connector ' + c.name + ' and its ' + printers.length + (printers.length === 1 ? ' printer' : ' printers') + '? If it will not run again, delete its folder on that computer, which holds their access codes.';
      var extra = going.map(function (p) { return p.job.sender ? (p.job.you ? PS.ME : p.job.sender) + '\'s print on ' + p.name + ' keeps printing, but PenguinSlicer stops following it.' : 'The print on ' + p.name + ' keeps printing, but PenguinSlicer stops following it.'; });
      col.appendChild(confirmBox(q, extra, 'Remove', function () { removeConnector(c, printers); }));
    } else col.appendChild(foot({ remove: 'Remove this printer connector', confirmKey: 'removeConn' }));
  }

  /* ---- the task Add a printer connector (pairing) */
  function renderPair(col) {
    var F = form('pair', function () { return { code: '', name: '' }; }); F.name = TASKS.pair;
    var d = F.d;
    F.task = true; F.dirty = function () { return typed(d.code, d.name); };
    col.appendChild(kindLine(['A new printer connector for ', [PS.GROUP]]));
    var ol = el('ol', 'cfg-steps');
    var s1 = el('li'); s1.appendChild(document.createTextNode('On a computer on the same network as the printer, run the printer connector. ')); s1.appendChild(lk('How to run it', 'cfg-txtlk', function () {})); ol.appendChild(s1);
    ol.appendChild(el('li', null, 'Type the code the printer connector shows.'));
    col.appendChild(ol);
    col.appendChild(fld('Code', input(d.code, function (v) { d.code = v; upd(); }, { max: 12, cls: 'big' })));
    col.appendChild(fld('Name for this printer connector', input(d.name, function (v) { d.name = v; upd(); }, { max: 40, placeholder: 'Garage' })));
    var mh = el('div'); col.appendChild(mh);
    var tf = taskFoot('Pair'); col.appendChild(tf.el);
    function upd() { tf.btn.disabled = !d.code.trim() || !d.name.trim(); }
    upd();
    F.run = function () {
      mh.innerHTML = '';
      var name = d.name.trim();
      if (S.connectors.some(function (c) { return c.name.toLowerCase() === name.toLowerCase(); })) { mh.appendChild(msg('error', 'Another printer connector of this Onshape group is named ' + name + '.', 'Choose another name.')); return; }
      if (S.nextPair === 'wrong') { mh.appendChild(msg('error', 'No printer connector is showing that code right now.', 'Check the code and try again in a moment.')); return; }
      if (S.nextPair === 'too_many') { mh.appendChild(msg('error', 'This Onshape group already has 20 printer connectors.', 'Remove one before pairing another.')); return; }
      S.connectors.push({ id: H.uid('c'), name: name, online: true, system: 'a Linux computer', pairedBy: PS.ME, pairedOn: 'Wed Dec 16', offlineSince: null });
      addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Paired the printer connector ' + name + '.'] });
      PS.renderIcon();
      go('printers', null, ['The printer connector ' + name + ' is paired. Add its printers next.']);
    };
  }

  /* ---- the task Add a printer, for one printer connector */
  var MODEL_OF = {
    'H2S': { model: 'H2S', nozzle: 0.6, flow: 'hf', standing: 'seen' }, 'X1 Carbon': { model: 'X1 Carbon', nozzle: 0.4, flow: 'std', standing: 'believed' },
    'P1S': { model: 'P1S', nozzle: 0.4, flow: null, standing: 'believed', flowReported: false }, 'A1': { model: 'A1', nozzle: 0.4, flow: 'std', standing: 'believed' },
    'H2D': { model: 'H2D', standing: 'two' }, 'P2S': { model: 'P2S', nozzle: 0.4, flow: 'std', standing: 'p2s' }, 'H2C': { model: 'H2C', standing: 'outside' },
    'not_known': { model: null, standing: 'not_known' }, 'disagree': { model: null, standing: 'disagree' }
  };
  function renderAddPrinter(col) {
    var c = connectorById(C.sub.conn) || S.connectors[0];
    if (!c) { go('printers'); return; }
    var F = form('add:' + c.id, function () { return { name: '', serial: '', ip: '', code: '' }; }); F.name = TASKS.add;
    var d = F.d;
    F.task = true; F.dirty = function () { return typed(d.name, d.serial, d.ip, d.code); };
    col.appendChild(kindLine(['A new printer on ', [c.name]]));
    var s = el('p', 'cfg-note'); s.appendChild(document.createTextNode('PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on. ')); s.appendChild(lk('What this changes on the printer', 'cfg-txtlk', function () {})); col.appendChild(s);
    var w = el('p', 'cfg-note'); w.appendChild(lk('Where to find these on the printer\'s screen', 'cfg-txtlk', function () {})); col.appendChild(w);
    var nameBad = el('div', 'cfg-bad'), serialBad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; upd(); }, { max: 40, placeholder: 'Garage H2S' }), nameBad));
    col.appendChild(fld('Serial number', input(d.serial, function (v) { d.serial = v; upd(); }, { max: 32 }), serialBad));
    col.appendChild(fld('IP address', input(d.ip, function (v) { d.ip = v; upd(); }, { max: 64 })));
    col.appendChild(fld('Access code', input(d.code, function (v) { d.code = v; upd(); }, { max: 16 })));
    var mh = el('div'); col.appendChild(mh);
    if (F.outcome) mh.appendChild(F.outcome);
    var tf = taskFoot(F.busy ? 'Adding…' : 'Add printer'); col.appendChild(tf.el);
    function upd() {
      var name = d.name.trim(), taken = S.printers.some(function (p) { return p.name.toLowerCase() === name.toLowerCase(); });
      nameBad.textContent = taken ? 'Another printer of this Onshape group is named ' + name + '.' : '';
      var sOk = /^[A-Za-z0-9]{8,32}$/.test(d.serial.trim());
      serialBad.textContent = d.serial.trim() && !sOk ? 'A serial number has 8 to 32 letters and digits.' : '';
      tf.btn.disabled = !!F.busy || !name || taken || !sOk || !d.ip.trim() || !d.code.trim();
    }
    upd();
    F.run = function () {
      F.outcome = null; mh.innerHTML = '';
      if (!c.online) { F.outcome = msg('error', 'The printer connector ' + c.name + ' is offline.', 'Start it, then press Add printer again.'); render(); return; }
      var name = d.name.trim(), serialEnd = d.serial.trim().slice(-4).toUpperCase();
      var line = el('div', 'msg info'); line.appendChild(el('span', 'spin')); line.appendChild(document.createTextNode(' ' + c.name + ' is connecting to the printer.'));
      F.outcome = line; F.busy = true; render();
      setTimeout(function () {
        F.busy = false;
        if (C.form !== F) return;
        var out = S.nextAdd;
        if (out === 'added') {
          var m = MODEL_OF[S.addModel];
          var dup = S.printers.filter(function (p) { return p.conn === c.id && p.serialEnd === serialEnd && p.model === m.model; })[0];
          if (dup) { F.outcome = msg('error', 'The printer connector ' + c.name + ' already has this printer, as ' + dup.name + '.'); render(); return; }
          var p = PS.makePrinter({ name: name, conn: c.id, model: m.model, nozzle: m.nozzle || 0.4, flow: m.flow === undefined ? 'std' : m.flow, serialEnd: serialEnd, standing: m.standing, flowReported: m.flowReported !== false });
          p.serial = d.serial.trim().toUpperCase(); p.ip = d.ip.trim(); p.code = d.code.trim();
          S.printers.push(p);
          addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Added the printer ' + name + ' to the printer connector ' + c.name + '.'] });
          var lines = [name + ' is added. ' + (PS.supported(p) ? 'Everyone in ' + PS.GROUP + ' can now send to it.' : PS.unsupportedLine(p))];
          if (p.standing === 'believed') lines.push(PS.firstPrintsLine(p));
          if (PS.supported(p)) lines.push('It reports a ' + PS.nozzleWords(PS.fitted(p)) + ', now in its list of nozzles. Add its other nozzles on its screen.');
          dupWarnings(p).forEach(function (w2) { lines.push(w2); });
          PS.renderIcon();
          go('printers', null, lines);
          return;
        }
        S.nextAdd = 'added'; PS.syncBar();
        if (out === 'rejected') F.outcome = msg('error', 'The printer rejected the access code.', 'Check the access code on the printer\'s screen, then press Add printer again.');
        else if (out === 'timeout') F.outcome = msg('error', 'The printer connector ' + c.name + ' did not finish adding ' + name + ' within 10 minutes.', 'Press Add printer again.');
        else if (out === 'silent') F.outcome = msg('error', 'Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer is on.');
        else if (out === 'other_serial') F.outcome = msg('error', 'The printer at that IP address has another serial number.', 'Check the serial number and the IP address on the printer\'s screen.');
        else if (out === 'not_accepting') F.outcome = msg('error', 'The printer answered, but the printer connector could not connect to it.', 'Check that LAN Only Mode and Developer Mode are on.');
        else if (out === 'removed') F.outcome = msg('error', 'Sam Rivera removed ' + name + ' before it was added.', 'Add it again to send to it.');
        PS.cfgRender();
      }, 1400);
    };
  }

  /* ---- the task Add a printer type for download */
  function renderAddDownload(col) {
    var cfg = PS.config();
    var F = form('addDl', function () { return { model: 'X1 Carbon', nozzle: '0.4', flow: 'std' }; }); F.name = TASKS.addDl; F.dirty = null;
    var d = F.d;
    col.appendChild(kindLine(['A printer type to slice for and download, for ', [PS.GROUP]]));
    col.appendChild(fld('Model', select(PS.DOWNLOAD_MODELS.map(function (m) { return [m, 'Bambu Lab ' + m]; }), d.model, function (v) { d.model = v; render(); })));
    var both = PS.MODELS[d.model].flows && d.nozzle !== '0.2';
    var pair = el('div', 'cfg-pair');
    pair.appendChild(fld('Nozzle', select([['0.2', '0.2 mm'], ['0.4', '0.4 mm'], ['0.6', '0.6 mm'], ['0.8', '0.8 mm']], d.nozzle, function (v) { d.nozzle = v; render(); })));
    if (both) pair.appendChild(fld('Flow', select([['std', 'Standard'], ['hf', 'High Flow']], d.flow, function (v) { d.flow = v; render(); })));
    col.appendChild(pair);
    var key = PS.pkey(d.model, parseFloat(d.nozzle), both ? d.flow : 'std');
    /* one entry per printer type: refused when the model has an entry, whatever its nozzle */
    var had = cfg.downloads.some(function (x) { return PS.pparts(x.key).model === d.model; });
    if (had) col.appendChild(el('div', 'cfg-bad', 'Bambu Lab ' + d.model + ' is already under For download.'));
    var mh = el('div'); col.appendChild(mh);
    var tf = taskFoot('Add'); tf.btn.disabled = had; col.appendChild(tf.el);
    F.run = function () {
      PS.saveFlow({ msgHost: mh, buttons: tf.el, saveBtn: tf.btn, itemName: PS.pname(key), lines: ['Added ' + PS.pname(key) + ' under For download.'],
        op: function () { return { fn: function (cf) { cf.downloads.push({ key: key }); } }; },
        done: function () { go('printers', null, ['Added ' + PS.pname(key) + ' under For download.']); } });
    };
  }

  /* ---- removing a printer or a printer connector */
  function removePrinter(p) {
    var c = PS.connectorOf(p);
    S.printers = S.printers.filter(function (x) { return x !== p; });
    addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Removed the printer ' + p.name + ' from the printer connector ' + c.name + '.'] });
    afterPrinterGone(p, PS.ME);
    PS.renderIcon();
    go('printers', null, ['Removed the printer ' + p.name + '.']);
  }
  function removeConnector(c, printers) {
    S.printers = S.printers.filter(function (x) { return x.conn !== c.id; });
    S.connectors = S.connectors.filter(function (x) { return x !== c; });
    var lines = ['Removed the printer connector ' + c.name + '.'].concat(printers.map(function (p) { return 'Removed the printer ' + p.name + '.'; }));
    addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: lines });
    printers.forEach(function (p) { afterPrinterGone(p, PS.ME); });
    PS.renderIcon();
    go('printers', null, ['Removed the printer connector ' + c.name + ' and its ' + printers.length + (printers.length === 1 ? ' printer.' : ' printers.')]);
  }
  /* a printer that leaves: the user's print card, and the plate's target */
  function afterPrinterGone(p, who) {
    if (S.myPrint && S.myPrint.printerId === p.id && !S.myPrint.removed) {
      var mp = S.myPrint;
      mp.removed = mp.phase === 'sending' ? [who + ' removed ' + p.name + ' before the print started.', 'Choose another printer, then send again.']
        : mp.phase === 'starting' ? [who + ' removed ' + p.name + ' as the print was starting.', 'Check the printer\'s screen to see whether it started.']
        : [who + ' removed ' + p.name + ', and PenguinSlicer no longer follows this print.', 'Check the printer\'s screen to see how it ends.'];
    }
    if (S.plate.target === 'p:' + p.id) {
      PS.setTarget(PS.startTarget(PS.config()));
      var sliced = Object.keys(S.plate.slices).length > 0;
      S.plate.targetGone = sliced ? who + ' removed ' + p.name + '. ' + PS.targetName() + ' is chosen in its place.' : who + ' removed ' + p.name + '. The parts are now laid out for ' + PS.targetName() + '.';
      if (sliced) PS.notify('info', S.plate.targetGone);
    }
  }
  PS.afterPrinterGone = afterPrinterGone;

  /* ================================================================ a filament's section */
  function hasHF() { return PS.groupKeys().some(function (k) { return PS.pparts(k).flow === 'hf'; }); }
  function filamentLines(f) {
    var out = [], c = PS.catalogByName[f.catalog];
    if (f.lost) out.push(['amber', 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.']);
    else if (f.noLonger) out.push(['', 'No longer offered. It still slices.']);
    else if (c && !c.hf && hasHF()) out.push(['', 'Standard nozzle values on a High Flow nozzle.']);
    return out;
  }
  /* its profiles first, then "This filament": its name and the catalog filament it comes from, one
     form with its own foot */
  function renderFilament(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section));
    var make = function () { return { name: f.name }; };
    var F = form('filament:' + f.id, make); F.make = make; F.name = f.name;
    var d = F.d;
    col.appendChild(grp('Profiles'));
    f.profiles.forEach(function (p) {
      var lines = [p.purpose + ' · ' + p.layers];
      if (p.lost) lines.push(['amber', p.name + ' holds ' + p.lost.label + ', a setting PenguinSlicer no longer has.']);
      col.appendChild(openRow(p.name, lines, function () { guarded(function () { go(C.section, { type: 'profile', pid: p.id }); }); }));
    });
    col.appendChild(lk('Add a profile', 'cfg-add', function () { guarded(function () { go(C.section, { type: 'addProfile' }); }); }));
    col.appendChild(grp('This filament'));
    var bad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; bad.textContent = err(); refreshFoot(); }, { max: 40 }), bad));
    function err() {
      var v = d.name.trim();
      if (!v || v.length > 40) return 'A name has 1 to 40 characters.';
      if (cfg.filaments.some(function (x) { return x !== f && x.name.toLowerCase() === v.toLowerCase(); })) return 'Another filament is already named ' + v + '.';
      return '';
    }
    bad.textContent = err();
    var notes = el('div'); filamentLines(f).forEach(function (l) { notes.appendChild(el('div', 'cfg-note ' + l[0], l[1])); });
    col.appendChild(fld('From PenguinSlicer\'s catalog', ro(f.catalog), notes));
    F.dirty = function () { return d.name.trim() !== f.name; };
    F.valid = function () { return !err(); };
    var mh = el('div'); col.appendChild(mh);
    F.save = function (then) {
      var lines = [], v = d.name.trim(), id = f.id;
      if (v !== f.name) lines.push('Renamed the filament ' + f.name + ' to ' + v + '.');
      PS.saveFlow({ msgHost: mh, buttons: footRefs().el, saveBtn: footRefs().save, fromForm: true, itemName: f.name, lines: lines,
        removeOp: function () { S.ops.push({ fn: function (cf2) { cf2.filaments = cf2.filaments.filter(function (x) { return x.id !== id; }); } }); },
        op: function () { return { fn: function (cf2) { var x = PS.findFilament(cf2, id); if (x) x.name = v; } }; },
        done: function () { C.form = null; if (then) then(); else go(C.section, null, lines); } });
    };
    if (C.confirm === 'removeFilament') {
      var mh2 = el('div');
      col.appendChild(confirmBox('Remove ' + f.name + ' and its ' + (f.profiles.length === 1 ? 'profile ' : 'profiles ') + listWords(f.profiles.map(function (p) { return p.name; })) + '? Everyone in ' + PS.GROUP + ' loses them.', null, 'Remove', function (b, acts) {
        PS.saveFlow({ msgHost: mh2, buttons: acts, saveBtn: b, itemName: f.name, lines: ['Removed the filament ' + f.name + '.'],
          op: function () { var id = f.id; return { fn: function (cf2) { cf2.filaments = cf2.filaments.filter(function (x) { return x.id !== id; }); } }; },
          done: function () { var first = PS.config().filaments[0]; go('f:' + first.id, null, ['Removed the filament ' + f.name + '.']); } });
      }, mh2));
    } else col.appendChild(foot({ remove: 'Remove this filament', confirmKey: 'removeFilament', removeOff: cfg.filaments.length === 1 ? 'The configuration needs at least one filament.' : null }));
  }

  /* ---- a profile: one form. Name, what it is for, its Layers (Thin, Medium, Thick) and what it changes, which its
     advanced settings edit. It is tied to no nozzle and no printer type: one profile serves every
     printer and nozzle. One Save, one Revert, Remove at the right */
  function settingText(k, v) {
    var s = PS.SETTING[k];
    if (v && typeof v === 'object') {
      var a = [];
      if (v.std != null) a.push(PS.fmt(v.std, s) + ' on a standard nozzle');
      if (v.hf != null) a.push(PS.fmt(v.hf, s) + ' on a High Flow nozzle');
      return s.label + ' ' + a.join(', ');
    }
    return s.label + ' ' + PS.fmt(v, s);
  }
  /* a profile's changes as one map, print and filament settings alike; a per-flow value is {std, hf} */
  function profileVals(p) {
    var v = {};
    Object.keys(p.changes).forEach(function (k) { v[k] = p.changes[k]; });
    Object.keys(p.fchanges).forEach(function (k) { var x = p.fchanges[k]; v[k] = x && typeof x === 'object' ? H.clone(x) : x; });
    return v;
  }
  function canon(v) {
    var o = {};
    Object.keys(v).sort().forEach(function (k) { var x = v[k]; if (x && typeof x === 'object') { var y = {}; Object.keys(x).sort().forEach(function (q) { y[q] = x[q]; }); x = y; } o[k] = x; });
    return JSON.stringify(o);
  }
  /* a quiet example: what the profile becomes on the first of the Onshape group's printers, with its fitted nozzle */
  function exampleLine(name, layers) {
    var p = PS.supportedPrinters()[0], key, on;
    if (p) {
      var ft = PS.fitted(p) || p.nozzles[0], n = { size: ft.size, flow: ft.flow === null ? 'std' : PS.normFlow(ft.size, ft.flow) };
      key = PS.pkey(p.model, n.size, n.flow); on = 'on ' + p.name + ' with a ' + PS.nozzleWords(n);
    } else { key = PS.DEFAULT_PROFILE; on = 'on a Bambu Lab H2S with a 0.6 mm High Flow nozzle'; }
    return 'For example, ' + on + ', ' + name + ' prints with Orca\'s ' + PS.orcaPrint(key, layers).name + ' and these changes.';
  }
  function renderProfile(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section)), p = f && PS.findProfile(cfg, f.id, C.sub.pid);
    if (!p) { go(C.section); return; }
    var make = function () { return { name: p.name, purpose: p.purpose, layers: p.layers, vals: profileVals(p), drop: false }; };
    var F = form('profile:' + f.id + ':' + p.id, make); F.make = make; F.name = p.name + ' of ' + f.name;
    var d = F.d;
    function nameErr() {
      var v = d.name.trim();
      if (!v) return 'A name has 1 to 40 characters.';
      if (f.profiles.some(function (x) { return x !== p && x.name.toLowerCase() === v.toLowerCase(); })) return f.name + ' already has a profile named ' + v + '. Choose another name.';
      return '';
    }
    function valsChanged() { return canon(d.vals) !== canon(profileVals(p)); }
    F.dirty = function () { return d.name.trim() !== p.name || d.purpose.trim() !== p.purpose || d.layers !== p.layers || d.drop || valsChanged(); };
    F.valid = function () { return !nameErr() && !!d.purpose.trim(); };
    var mh = el('div');
    F.save = function (then) {
      var fid = f.id, pid = p.id, lines = [], v = d.name.trim(), pu = d.purpose.trim(), q = d.layers, drop = d.drop, vals = H.clone(d.vals), vc = valsChanged(), adv = !!C.sub.adv;
      if (v !== p.name) lines.push('Renamed the profile ' + p.name + ' of ' + f.name + ' to ' + v + '.');
      if (pu !== p.purpose) lines.push('Changed what ' + v + ' of ' + f.name + ' is for.');
      if (q !== p.layers) lines.push('Changed the layers of ' + v + ' of ' + f.name + ' to ' + q + '.');
      if (drop || vc) lines.push('Changed the settings of ' + v + ' of ' + f.name + '.');
      PS.saveFlow({ msgHost: mh, buttons: footRefs().el, saveBtn: footRefs().save, fromForm: true, check: vc, itemName: p.name + ' of ' + f.name, lines: lines,
        removeOp: function () { S.ops.push({ fn: function (cf) { var x = PS.findFilament(cf, fid); if (x) x.profiles = x.profiles.filter(function (y) { return y.id !== pid; }); } }); },
        op: function () {
          return { fn: function (cf) {
            var x = PS.findProfile(cf, fid, pid); if (!x) return;
            x.name = v; x.purpose = pu; x.layers = q;
            if (drop) delete x.lost;
            x.changes = {}; x.fchanges = {};
            Object.keys(vals).forEach(function (k) { if (PS.SETTING[k].filament) x.fchanges[k] = H.clone(vals[k]); else x.changes[k] = vals[k]; });
          } };
        },
        done: function () { C.form = null; if (then) then(); else go(C.section, { type: 'profile', pid: pid, adv: adv }, lines); } });
    };
    if (C.sub.adv) { renderProfileAdvanced(col, f, p, F, mh); return; }
    col.appendChild(kindLine(['Profile of ', [f.name]]));
    /* name, what it is for, Layers */
    var bad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; bad.textContent = nameErr(); refreshFoot(); }, { max: 40 }), bad));
    bad.textContent = nameErr();
    col.appendChild(fld('What it is for', input(d.purpose, function (v) { d.purpose = v; refreshFoot(); }, { max: 120 })));
    var qs = select(PS.LAYERS.map(function (q) { return [q, q]; }), d.layers, function (v) { d.layers = v; render(); });
    qs.setAttribute('aria-label', 'Layers');
    col.appendChild(fld('Layers', qs));
    /* what it changes, edited in its advanced settings */
    col.appendChild(grp('What it changes'));
    var keys = Object.keys(d.vals);
    if (keys.length) { var ul = el('ul', 'cfg-changes'); keys.forEach(function (k) { ul.appendChild(el('li', null, settingText(k, d.vals[k]))); }); col.appendChild(ul); }
    else col.appendChild(el('p', 'cfg-note', 'Nothing yet: Orca\'s print settings and ' + f.catalog + '\'s values as they are.'));
    /* a setting PenguinSlicer no longer has: dropped by this form's Save */
    if (p.lost) {
      var lr = el('div', 'cfg-lost');
      if (!d.drop) {
        lr.appendChild(document.createTextNode(p.lost.label + ' ' + p.lost.value + ' (filament): a setting PenguinSlicer no longer has. '));
        lr.appendChild(lk('Drop this setting', 'cfg-txtlk', function () { d.drop = true; render(); }));
      } else {
        lr.appendChild(document.createTextNode(p.lost.label + ' is dropped when you save. '));
        lr.appendChild(lk('Keep it', 'cfg-txtlk', function () { d.drop = false; render(); }));
      }
      col.appendChild(lr);
    }
    var eb = bt('Edit advanced settings', null, function () { C.sub = { type: 'profile', pid: p.id, adv: true }; C.menuOpen = false; C.flash = null; C.advBad = null; render(); $('#cfg-body').scrollTop = 0; });
    var ew = el('div', 'cfg-adv-entry'); ew.appendChild(eb); col.appendChild(ew);
    col.appendChild(el('p', 'cfg-note cfg-example', exampleLine(d.name.trim() || p.name, d.layers)));
    if (p.alsoSet) col.appendChild(fld('Also set by ' + p.name, ro(p.alsoSet.map(function (a) { return a[0] + ' ' + a[1]; }).join(' · '))));
    col.appendChild(mh);
    if (C.confirm === 'removeProfile') {
      var mh2 = el('div');
      var other = f.profiles.filter(function (x) { return x !== p; })[0];
      col.appendChild(confirmBox('Remove ' + p.name + ' from ' + f.name + '? Parts set to print with it change to ' + other.name + ', the first profile of ' + f.name + '.', null, 'Remove', function (b, acts) {
        PS.saveFlow({ msgHost: mh2, buttons: acts, saveBtn: b, itemName: p.name + ' of ' + f.name, lines: ['Removed the profile ' + p.name + ' of ' + f.name + '.'],
          op: function () { var fid = f.id, pid = p.id; return { fn: function (cf) { var x = PS.findFilament(cf, fid); if (x) x.profiles = x.profiles.filter(function (y) { return y.id !== pid; }); } }; },
          done: function () { go(C.section, null, ['Removed the profile ' + p.name + ' of ' + f.name + '.']); } });
      }, mh2));
    } else col.appendChild(foot({ remove: 'Remove this profile', confirmKey: 'removeProfile', removeOff: f.profiles.length === 1 ? f.name + ' needs at least one profile.' : null }));
  }

  /* ---- a profile's advanced settings: the wizard's advanced settings (the same settings, tabs and
     controls), part of the profile's form. The left side (or the band's menu below 480 px) lists
     its groups of settings; Save and Revert at its foot act on the profile; values that differ
     from Orca's are marked as the wizard marks a changed value. */
  C.advBad = null;
  function renderProfileAdvanced(col, f, p, F, mh) {
    var d = F.d, g = advCurrent();
    col.appendChild(el('div', 'cfg-adv-ttl', 'Advanced settings'));
    col.appendChild(kindLine(['Profile ', [p.name], ' of ', [f.name]]));
    /* the two tabs, as the wizard's */
    var tabs = el('div', 'adv-tabs cfg-adv-tabs'); tabs.setAttribute('role', 'tablist');
    [['print', 'Print settings', PS.PRINT_SECTIONS], ['filament', 'Filament', PS.FILAMENT_SECTIONS]].forEach(function (t) {
      var n = 0; t[2].forEach(function (s) { s.groups.forEach(function (gr) { gr.rows.forEach(function (r) { if (d.vals.hasOwnProperty(r.key)) n++; }); }); });
      var b = el('button', 'adv-tab' + (g.tab === t[0] ? ' on' : ''), t[1] + (n ? ' · ' + n + ' changed' : '')); b.type = 'button'; b.setAttribute('role', 'tab');
      b.addEventListener('click', function () { if (g.tab !== t[0]) { C.advSec = t[0] + ':' + t[2][0].name; render(); } });
      tabs.appendChild(b);
    });
    col.appendChild(tabs);
    col.appendChild(el('p', 'adv-based', g.tab === 'print' ? 'Based on Orca\'s print settings for this profile\'s layers on the printer and nozzle chosen.' : 'Based on ' + f.catalog + '.'));
    var area = el('div', 'adv-col cfg-adv-col');
    var ct = el('div', 'adv-col-top'); ct.appendChild(el('span', 'adv-col-name', g.name)); area.appendChild(ct);
    if (g.tab === 'filament' && S.filamentFail) area.appendChild(msg('error', 'Something went wrong inside PenguinSlicer.', 'Tell PenguinSlicer developers what you were doing when it happened.'));
    else {
      g.section.groups.forEach(function (gr) {
        var gd = el('div', 'adv-grp open'); gd.appendChild(el('div', 'adv-sub', gr.name));
        var rows = el('div', 'adv-rows');
        gr.rows.forEach(function (s) { rows.appendChild(advRow(s, d, f, p)); });
        gd.appendChild(rows); area.appendChild(gd);
      });
      if (g.tab === 'filament' && p.alsoSet && g.section === PS.FILAMENT_SECTIONS[PS.FILAMENT_SECTIONS.length - 1]) {
        var as = el('div', 'also-set'); as.appendChild(el('div', 'adv-sub', 'Also set by ' + p.name));
        p.alsoSet.forEach(function (a) { var r = el('div', 'adv-row'); r.appendChild(el('label', null, a[0])); r.appendChild(el('span', 'ctl', a[1])); as.appendChild(r); });
        area.appendChild(as);
      }
    }
    col.appendChild(area);
    col.appendChild(mh);
    col.appendChild(foot({}));
  }
  /* one setting's row, its controls the wizard's; a value Orca gives per flow has two values */
  function advRow(s, d, f, p) {
    var changed = d.vals.hasOwnProperty(s.key), v = d.vals[s.key];
    var row = el('div', 'adv-row' + (changed ? ' changed' : '') + (s.perFlow ? ' two' : '')); row.setAttribute('data-k', s.key);
    row.appendChild(el('label', null, s.label));
    var ctl = el('div', 'ctl');
    /* num: a typed value, read as a number and held to the setting's ceiling */
    function put(flw, raw, num) {
      var x = raw;
      if (num) {
        x = x.trim() === '' ? (s.base === null ? null : s.base) : parseFloat(x);
        if (typeof x === 'number' && isNaN(x)) { C.advBad = { key: s.key, text: s.label + ' is a number, such as ' + (s.base === null ? 0.8 : s.base) + '.' }; render(); return; }
        if (s.ceiling && x > s.ceiling) { C.advBad = { key: s.key, text: s.label + ' must be at most ' + s.ceiling + ', not ' + raw.trim() + '.' }; render(); return; }
      }
      C.advBad = null;
      if (flw) {
        var o = d.vals[s.key] && typeof d.vals[s.key] === 'object' ? H.clone(d.vals[s.key]) : {};
        if (x === s.base) delete o[flw]; else o[flw] = x;
        if (Object.keys(o).length) d.vals[s.key] = o; else delete d.vals[s.key];
      } else if (x === s.base) delete d.vals[s.key]; else d.vals[s.key] = x;
      render();
    }
    if (s.perFlow) {
      [['std', 'Standard'], ['hf', 'High Flow']].forEach(function (fw) {
        var one = el('span', 'flow-one');
        one.appendChild(el('span', 'flow-l', fw[1]));
        var cur = v && typeof v === 'object' && v[fw[0]] != null ? v[fw[0]] : s.base;
        var i = el('input', 'num-text' + (v && typeof v === 'object' && v[fw[0]] != null ? ' differs' : '')); i.type = 'text'; i.inputMode = 'decimal'; i.value = cur === null ? '' : cur;
        if (cur === null) i.placeholder = s.nil;
        i.setAttribute('aria-label', s.label + ', ' + (fw[0] === 'hf' ? 'High Flow nozzle' : 'standard nozzle'));
        i.addEventListener('change', function () { put(fw[0], i.value, true); });
        one.appendChild(i); one.appendChild(el('span', 'unit', s.unit || ''));
        ctl.appendChild(one);
      });
    } else {
      var cv = changed ? v : s.base, input2;
      if (s.toggle) { input2 = el('input'); input2.type = 'checkbox'; input2.checked = !!cv; input2.addEventListener('change', function () { put(null, input2.checked); }); }
      else if (s.choices) { input2 = el('select'); s.choices.forEach(function (c) { var o = el('option', null, c); if (c === cv) o.selected = true; input2.appendChild(o); }); input2.addEventListener('change', function () { put(null, input2.value); }); }
      else if (s.nil) {
        input2 = el('select'); [s.nil, '0.6', '0.8', '1.0'].forEach(function (c) { var o = el('option', null, c); if ((cv === null && c === s.nil) || String(cv) === c) o.selected = true; input2.appendChild(o); });
        input2.addEventListener('change', function () { put(null, input2.value === s.nil ? null : parseFloat(input2.value)); });
      } else { input2 = el('input', 'num-text'); input2.type = 'text'; input2.inputMode = 'decimal'; input2.value = cv; input2.addEventListener('change', function () { put(null, input2.value, true); }); }
      input2.setAttribute('aria-label', s.label);
      ctl.appendChild(input2); ctl.appendChild(el('span', 'unit', s.unit && !s.toggle && !s.choices ? s.unit : ''));
    }
    row.appendChild(ctl);
    if (changed) {
      var was = el('div', 'was', 'Orca\'s value ' + PS.fmt(s.base, s) + (s.perFlow ? ' for both flows ' : ' '));
      was.appendChild(H.link('Reset', function () { delete d.vals[s.key]; C.advBad = null; render(); }, 'reset'));
      row.appendChild(was);
    }
    if (s.key === 'nozzle_temperature') {
      var range = p.alsoSet ? [220, 240] : PS.RANGE[f.catalog], vs = v && typeof v === 'object' ? [v.std, v.hf] : [];
      vs.forEach(function (t) { if (range && t != null && (t < range[0] || t > range[1])) row.appendChild(el('div', 'was', t + ' °C is outside the ' + range[0] + ' to ' + range[1] + ' °C that ' + f.catalog + ' recommends.')); });
    }
    if (C.advBad && C.advBad.key === s.key) row.appendChild(el('div', 'bad', C.advBad.text));
    return row;
  }

  /* ---- the task Add a profile: a new profile of this filament, starting as a copy of one of its own */
  function renderAddProfile(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section));
    var F = form('addProfile:' + f.id, function () { return { name: '', purpose: '', from: f.profiles[0].id }; }); F.name = TASKS.addProfile;
    var d = F.d;
    F.task = true; F.dirty = function () { return typed(d.name, d.purpose); };
    col.appendChild(kindLine(['A new profile of ', [f.name]]));
    var bad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; upd(); }, { max: 40 }), bad));
    col.appendChild(fld('What it is for', input(d.purpose, function (v) { d.purpose = v; upd(); }, { max: 120 })));
    var base = function () { return f.profiles.filter(function (x) { return x.id === d.from; })[0] || f.profiles[0]; };
    var fromNote = el('div', 'cfg-note');
    col.appendChild(fld('Start from', select(f.profiles.map(function (x) { return [x.id, x.name]; }), d.from, function (v) { d.from = v; upd(); }), fromNote));
    var mh = el('div'); col.appendChild(mh);
    var tf = taskFoot('Add profile'); col.appendChild(tf.el);
    function upd() {
      var v = d.name.trim(), taken = f.profiles.some(function (x) { return x.name.toLowerCase() === v.toLowerCase(); });
      bad.textContent = taken ? f.name + ' already has a profile named ' + v + '. Choose another name.' : '';
      fromNote.textContent = 'The new profile starts with the layers and changes of ' + base().name + '. Change them on its screen.';
      tf.btn.disabled = !v || taken || !d.purpose.trim();
    }
    upd();
    F.run = function () {
      var v = d.name.trim(), pu = d.purpose.trim(), b = base(), fid = f.id, bid = b.id, newId = H.uid('g-');
      var line = 'Added the profile ' + v + ' of ' + f.name + '.';
      PS.saveFlow({ msgHost: mh, buttons: tf.el, saveBtn: tf.btn, itemName: f.name, lines: [line],
        op: function () { return { fn: function (cf) { var x = PS.findFilament(cf, fid); if (!x) return; var bp = PS.findProfile(cf, fid, bid) || x.profiles[0]; x.profiles.push({ id: newId, name: v, purpose: pu, layers: bp.layers, changes: H.clone(bp.changes), fchanges: H.clone(bp.fchanges) }); } }; },
        done: function () { go(C.section, { type: 'profile', pid: newId }, [line]); } });
    };
  }

  /* ================================================================ Add a filament: the search of the catalog filaments */
  function renderSearch(col) {
    var cfg = PS.config(), keys = PS.groupKeys(cfg), models = PS.groupModels();
    var sb = form('add-filament', function () { return { ticked: {}, q: '', brand: '', material: '', printer: 'yours' }; }); sb.name = 'Add a filament';
    var st = sb.d;
    /* typed: words in the search, or a filament ticked; the three menus are not typing */
    sb.task = true; sb.dirty = function () { return typed(st.q) || Object.keys(st.ticked).length > 0; };
    var noPrinter = !models.length && !cfg.downloads.filter(function (x) { return !x.lost; }).length;
    var brands = [], materials = [];
    PS.CATALOG.forEach(function (c) { if (brands.indexOf(c.brand) < 0) brands.push(c.brand); if (materials.indexOf(c.material) < 0) materials.push(c.material); });
    materials.sort();
    col.appendChild(kindLine(['Filaments from PenguinSlicer\'s catalog, for ', [PS.GROUP]]));
    var count = el('p', 'cfg-count'); col.appendChild(count);
    var q = el('input', 'cfg-in cfg-search'); q.type = 'search'; q.placeholder = 'Search by name, brand or material'; q.value = st.q; q.setAttribute('aria-label', 'Search by name, brand or material');
    col.appendChild(q);
    var menus = el('div', 'cfg-pair three cfg-menus');
    var scopes = models.map(function (m) { return [m, 'Bambu Lab ' + m]; });
    cfg.downloads.filter(function (x) { return !x.lost; }).forEach(function (x) { var m = PS.pparts(x.key).model; if (!scopes.some(function (s) { return s[0] === m; })) scopes.push([m, 'Bambu Lab ' + m]); });
    menus.appendChild(fld('Brand', select([['', 'All brands']].concat(brands.map(function (b) { return [b, b]; })), st.brand, function (v) { st.brand = v; draw(); })));
    menus.appendChild(fld('Material', select([['', 'All materials']].concat(materials.map(function (m) { return [m, m]; })), st.material, function (v) { st.material = v; draw(); })));
    menus.appendChild(fld('Printer', select([['yours', 'Your printers']].concat(scopes).concat([['all', 'All printers']]), st.printer, function (v) { st.printer = v; draw(); })));
    col.appendChild(menus);
    var list = el('ul', 'cfg-results'); col.appendChild(list);
    var mh = el('div'); col.appendChild(mh);
    var tf = taskFoot('Add'); tf.el.classList.add('sticky'); col.appendChild(tf.el);
    q.addEventListener('input', function () { st.q = q.value; draw(); });
    var yours = scopes.map(function (s) { return s[0]; }); if (!yours.length) yours = [PS.pparts(keys[0]).model];
    function draw() {
      list.innerHTML = '';
      var scope = st.printer === 'all' ? null : st.printer === 'yours' ? yours : [st.printer];
      var basel = PS.CATALOG.filter(function (c) { return !scope || scope.some(function (m) { return c.fits.indexOf(m) >= 0; }); });
      var words = st.q.toLowerCase().split(/\s+/).filter(Boolean);
      var shown = basel.filter(function (c) {
        if (st.brand && c.brand !== st.brand) return false;
        if (st.material && c.material !== st.material) return false;
        var hay = (c.name + ' ' + c.brand + ' ' + c.material).toLowerCase();
        return words.every(function (w) { return hay.indexOf(w) >= 0; });
      });
      var head = st.printer === 'all' ? basel.length + ' filaments.' : (st.printer === 'yours' && !noPrinter) ? basel.length + ' filaments fit your printers.' : basel.length + ' filaments fit a Bambu Lab ' + scope[0] + '.';
      count.textContent = head + (shown.length < basel.length ? ' ' + shown.length + ' shown.' : '');
      if (!shown.length) list.appendChild(el('li', 'cfg-none cfg-note', 'No filament matches. Change the search or the menus.'));
      shown.forEach(function (c) {
        var li = el('li', 'cfg-result'), l = el('label');
        var cb = el('input'); cb.type = 'checkbox'; cb.checked = !!st.ticked[c.name];
        cb.addEventListener('change', function () { if (cb.checked) st.ticked[c.name] = true; else delete st.ticked[c.name]; upd(); });
        l.appendChild(cb);
        var t = el('span', 'cfg-r-text'); t.appendChild(el('span', 'cfg-r-name', c.name)); t.appendChild(el('span', 'cfg-r-sub', c.brand + ' · ' + c.material));
        var inUse = cfg.filaments.filter(function (x) { return x.catalog === c.name; });
        if (inUse.length) t.appendChild(el('span', 'cfg-r-line', 'In use as ' + listWords(inUse.map(function (x) { return x.name; }))));
        var notFor = yours.filter(function (m) { return c.fits.indexOf(m) < 0; });
        if (notFor.length === yours.length && st.printer === 'all') t.appendChild(el('span', 'cfg-r-line amber', 'Not for your printers.'));
        else if (notFor.length && notFor.length < yours.length) {
          notFor.forEach(function (m) {
            var ps = PS.supportedPrinters().filter(function (p) { return p.model === m; });
            t.appendChild(el('span', 'cfg-r-line amber', ps.length ? 'Not for ' + listWords(ps.map(function (p) { return p.name; })) + '.' : 'Not for a Bambu Lab ' + m + '.'));
          });
        }
        if (!c.hf && keys.some(function (k) { return PS.pparts(k).flow === 'hf' && c.fits.indexOf(PS.pparts(k).model) >= 0; })) t.appendChild(el('span', 'cfg-r-line', 'Standard nozzle values on a High Flow nozzle.'));
        l.appendChild(t); li.appendChild(l); list.appendChild(li);
      });
      upd();
    }
    var full = cfg.filaments.length >= 20;
    function upd() { tf.btn.disabled = full || !Object.keys(st.ticked).length; }
    if (full) tf.btn.title = 'The configuration holds at most 20 filaments.';
    draw();
    sb.run = function () {
      var names = Object.keys(st.ticked), firstId = null;
      var lines = names.map(function (n) { return 'Added the filament ' + n + ', with the profile Standard.'; });
      PS.saveFlow({ msgHost: mh, buttons: tf.el, saveBtn: tf.btn, itemName: 'the filaments', lines: lines,
        op: function () { return { fn: function (cf) { names.forEach(function (n) { if (cf.filaments.length >= 20) return; var id = 'g-' + n.replace(/\W+/g, '').slice(0, 6).toLowerCase(); if (!firstId) firstId = id; cf.filaments.push({ id: id, name: n, catalog: n, profiles: [{ id: id + '-std', name: 'Standard', purpose: n + ' as Orca ships it', layers: 'Medium', changes: {}, fchanges: {} }] }); }); } }; },
        done: function () { go(firstId ? 'f:' + firstId : 'printers', null, lines); } });
    };
  }

  /* ================================================================ History */
  function visibleHistory() {
    var firstGroup = -1;
    for (var i = S.history.length - 1; i >= 0; i--) if (S.history[i].kind !== 'default') { firstGroup = i; break; }
    return S.history.filter(function (e, i) { return e.kind !== 'default' || (firstGroup >= 0 && i < firstGroup); });
  }
  /* ---- a file of an entry's configuration, and putting one back from a file */
  var DAYS = { 'Fri Dec 11': '2026-12-11', 'Sat Dec 12': '2026-12-12', 'Sun Dec 13': '2026-12-13', 'Mon Dec 14': '2026-12-14', 'Tue Dec 15': '2026-12-15', 'Wed Dec 16': '2026-12-16' };
  function entryDay(e) { return e.day || PS.NOW_TEXT; }
  function fileName(e) { return 'penguinslicer-6238-' + (DAYS[entryDay(e)] || '2026-12-16') + '.json'; }
  /* the file holds the configuration's differences over the built-in default (in this mockup, a
     filament's name and its profiles' names), never a summary of what it holds */
  function fileText(e) {
    var cf = snapConfig(e), dflt = PS.DEFAULT(), ids = {};
    dflt.filaments.forEach(function (f) { ids[f.id] = true; });
    var short = function (f) { return { id: f.id, name: f.name, profiles: f.profiles.map(function (p) { return p.name; }) }; };
    return JSON.stringify({ kind: 'PenguinSlicer configuration', onshape_group: PS.GROUP, after: { who: e.who, day: entryDay(e), time: e.time },
      differences: { filaments: {
        added: cf.filaments.filter(function (f) { return !ids[f.id]; }).map(short),
        removed: dflt.filaments.filter(function (d) { return !cf.filaments.some(function (f) { return f.id === d.id; }); }).map(function (d) { return d.id; }),
        changed: cf.filaments.filter(function (f) { return ids[f.id]; }).map(short) } } }, null, 2);
  }
  /* the filaments a file holds, worked out from its differences over the built-in default */
  function fileFilaments(o) {
    var df = (o.differences && o.differences.filaments) || {}, out = [];
    PS.DEFAULT().filaments.forEach(function (d) {
      if ((df.removed || []).indexOf(d.id) >= 0) return;
      var ch = (df.changed || []).filter(function (c) { return c.id === d.id; })[0];
      out.push(ch ? { name: ch.name, profiles: ch.profiles } : { name: d.name, profiles: d.profiles.map(function (p) { return p.name; }) });
    });
    (df.added || []).forEach(function (a) { out.push({ name: a.name, profiles: a.profiles }); });
    return out.sort(H.byName);
  }
  PS.cfgFileName = fileName; PS.cfgFileText = fileText;
  function snapConfig(e) { var keep = S.ops; S.ops = e.snap.slice(); var cf = PS.config(); S.ops = keep; return cf; }
  /* Download: saves the entry's configuration as a file on this computer (the browser's own download) */
  function download(e) {
    try {
      var a = document.createElement('a'), url = URL.createObjectURL(new Blob([fileText(e)], { type: 'application/json' }));
      a.href = url; a.download = fileName(e); document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    } catch (x) { /* the line below is what the page shows either way */ }
    C.downloaded = e; C.fromFile = null; C.confirm = null; render();
  }
  /* a chosen file: what it holds and when it was saved, then Put back's question; or a refusal */
  PS.cfgFromFile = function (name, text) {
    var o = null;
    try { o = JSON.parse(text); } catch (x) { o = null; }
    C.downloaded = null; C.confirm = null;
    if (!o || o.kind !== 'PenguinSlicer configuration' || !o.after) { C.fromFile = { name: name, refused: true }; render(); return; }
    var hit = S.history.filter(function (e) { return e.who === o.after.who && entryDay(e) === o.after.day && e.time === o.after.time; })[0];
    C.fromFile = { name: name, entry: hit || null, held: o };
    render();
  };
  function fromFileBox() {
    var ff = C.fromFile;
    if (ff.refused) return msg('error', ff.name + ' is not a PenguinSlicer configuration, so nothing was put back.');
    var box = el('div', 'cfg-confirm cfg-fromfile'), o = ff.held, other = o.onshape_group !== PS.GROUP;
    var held = fileFilaments(o), names = held.map(function (f) { return f.name; }), np = held.reduce(function (a, f) { return a + f.profiles.length; }, 0);
    box.appendChild(el('p', null, ff.name + ' holds the configuration of ' + o.onshape_group + ' after ' + o.after.who + '\'s change of ' + o.after.day + ', ' + (o.after.time || 'the day it was added') + ': the ' + (names.length === 1 ? 'filament ' : 'filaments ') + listWords(names) + ', with ' + np + (np === 1 ? ' profile.' : ' profiles.')));
    if (other) box.appendChild(el('p', null, 'Replace the filaments and profiles of ' + PS.GROUP + ' with those in this file? Printers stay as they are. The History keeps what is replaced.'));
    else if (!ff.entry) { box.appendChild(el('p', 'cfg-note amber', 'That change is not in this History any more, so this mockup cannot put it back.')); }
    else box.appendChild(el('p', null, 'Put back this Onshape group\'s changes as they were in this file? Put back undoes later changes. The History keeps them.'));
    var acts = el('div', 'cfg-foot'), yes = bt(other ? 'Replace' : 'Put back', 'danger');
    yes.disabled = !other && !ff.entry;
    acts.appendChild(yes); acts.appendChild(bt('Cancel', null, function () { C.fromFile = null; render(); }));
    box.appendChild(acts);
    yes.addEventListener('click', function () {
      yes.textContent = 'Saving…'; yes.disabled = true;
      setTimeout(function () {
        S.nextSave = 'ok'; PS.syncBar();
        var line;
        if (other) {
          /* another Onshape group's file: its filaments and profiles replace this Onshape group's (in this mockup, by name, as Orca ships each) */
          S.ops = S.ops.concat([{ fn: function (cf) {
            cf.filaments = held.map(function (f, i) { var id = 'g-file' + i; return { id: id, name: f.name, catalog: f.name, profiles: f.profiles.map(function (pn, j) { return { id: id + '-' + j, name: pn, purpose: pn, layers: 'Medium', changes: {}, fchanges: {} }; }) }; });
          } }]);
          line = 'Replaced this Onshape group\'s filaments and profiles with those of ' + o.onshape_group + ', from the file ' + ff.name + '.';
        } else {
          S.ops = ff.entry.snap.slice();
          line = 'Put back this Onshape group\'s changes from the file ' + ff.name + '.';
        }
        addEntry({ kind: 'save', who: PS.ME, day: null, time: nowTime(), lines: [line] });
        PS.afterConfig(true);
        C.fromFile = null;
        go('history', null, [line]);
      }, 450);
    });
    return box;
  }
  function renderHistory(col) {
    C.form = null;
    /* at the top: Put back from a file, through the browser's own file chooser */
    var top = el('div', 'cfg-file-top');
    var fi = el('input'); fi.type = 'file'; fi.accept = '.json,application/json'; fi.hidden = true; fi.id = 'cfg-file-input';
    fi.addEventListener('change', function () {
      var file = fi.files && fi.files[0]; if (!file) return;
      var rd = new FileReader(); rd.onload = function () { PS.cfgFromFile(file.name, String(rd.result)); }; rd.onerror = function () { PS.cfgFromFile(file.name, ''); }; rd.readAsText(file);
    });
    top.appendChild(fi);
    top.appendChild(bt('Put back from a file', null, function () { fi.value = ''; fi.click(); }));
    col.appendChild(top);
    if (C.fromFile) col.appendChild(fromFileBox());
    var list = visibleHistory();
    if (!list.length) { col.appendChild(el('p', 'cfg-empty', 'No changes yet.')); return; }
    var newestSave = list.filter(function (e) { return e.kind === 'save'; })[0];
    var ul = el('ul', 'cfg-history');
    list.forEach(function (e) {
      var li = el('li', 'cfg-entry');
      var head = el('div', 'cfg-e-head');
      head.appendChild(el('span', 'cfg-e-when', e.who + ' · ' + (e.kind === 'default' ? e.day : PS.when(e))));
      var acts = el('span', 'cfg-e-acts');
      if (e.kind === 'save' && e !== newestSave) acts.appendChild(H.link('Put back', function () { C.confirm = { putback: e }; C.downloaded = null; C.fromFile = null; render(); }));
      acts.appendChild(H.link('Download', function () { download(e); }));
      head.appendChild(acts);
      li.appendChild(head);
      e.lines.forEach(function (l) { li.appendChild(el('div', 'cfg-e-line', l)); });
      if (C.downloaded === e) li.appendChild(el('div', 'cfg-note ok cfg-saved', 'Saved ' + fileName(e) + ' to this computer.'));
      if (C.confirm && C.confirm.putback === e) li.appendChild(putBackBox(e, list));
      ul.appendChild(li);
    });
    col.appendChild(ul);
  }
  function putBackBox(e, list) {
    var box = el('div', 'cfg-confirm');
    if (C.confirm.conflict) box.appendChild(msg('warn', C.confirm.conflict));
    var moved = list.slice(0, list.indexOf(e)).some(function (x) { return x.kind === 'default'; });
    box.appendChild(el('p', null, 'Put back this Onshape group\'s changes as they were after ' + e.who + '\'s save of ' + (e.day ? e.day + ', ' : '') + e.time + '? Put back undoes later changes. The History keeps them.' + (moved ? ' PenguinSlicer\'s own changes since then stay.' : '')));
    var acts = el('div', 'cfg-foot'), yes = bt('Put back', 'danger');
    acts.appendChild(yes); acts.appendChild(bt('Cancel', null, function () { C.confirm = null; render(); }));
    box.appendChild(acts);
    yes.addEventListener('click', function () {
      yes.textContent = 'Saving…'; yes.disabled = true;
      setTimeout(function () {
        if (S.nextSave.indexOf('conflict') === 0) {
          S.nextSave = 'ok'; PS.syncBar();
          addEntry({ kind: 'save', who: 'Sam Rivera', day: null, time: '2:40 pm', lines: [PS.toughLine()] }); S.history[0].snap = S.ops.concat([PS.OPS.tough]); S.ops.push(PS.OPS.tough);
          C.confirm = { putback: e, conflict: 'Sam Rivera saved a change at 2:40 pm, after you opened the History.' }; render(); return;
        }
        S.nextSave = 'ok'; PS.syncBar();
        S.ops = e.snap.slice();
        var line = 'Put back this Onshape group\'s changes as they were on ' + (e.day || PS.NOW_TEXT) + ', ' + e.time + '.'; /* "on" needs a day, so today's reads its date too */
        addEntry({ kind: 'save', who: PS.ME, day: null, time: nowTime(), lines: [line] });
        PS.afterConfig(true);
        go('history', null, [line]);
      }, 450);
    });
    return box;
  }

  document.addEventListener('DOMContentLoaded', function () {
    $('#cfg-close').addEventListener('click', function () { guarded(closeConfig); });
    /* the menu of sections closes on a click anywhere else, and on Escape */
    document.addEventListener('click', function (e) { if (C.menuOpen && !e.target.closest('#cfg-menu')) { C.menuOpen = false; renderMenu(); } });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && C.menuOpen) { C.menuOpen = false; renderMenu(); } });
  });
})();
