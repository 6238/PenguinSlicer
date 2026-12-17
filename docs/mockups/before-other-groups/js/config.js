/* PenguinSlicer mockup "before other Onshape groups": the configuration area, on the approved
   design (navigation-concept-a.html, its six rules).

   1. One dark band says where the user is: "Configuration · 6238 (Popcorn Penguins)", Close at
      its right end. Close only leaves, asking first when a form has changes not saved.
   2. The sections are one list: Printers; under "Filaments" each filament and Add a filament;
      under "Other" Uploaded files and History. From 480 px it stands down the left; below
      480 px it is the menu behind the current section's name in the band's second row.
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

   Sections: 'printers', 'f:<filament id>', 'add-filament', 'files', 'history'. An item or task
   (C.sub) is one step below its section: a printer, a printer connector, a profile, and the
   tasks Add a printer connector, Add a printer, Add a profile and Add a printer type for
   download. */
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
    out.push({ lab: 'Other' }, { id: 'files', name: 'Uploaded files' }, { id: 'history', name: 'History' });
    return out;
  }
  function sectionName(sec) {
    var fid = filId(sec);
    if (fid) { var f = PS.findFilament(PS.config(), fid); return f ? f.name : 'Filament'; }
    return { printers: 'Printers', 'add-filament': 'Add a filament', files: 'Uploaded files', history: 'History' }[sec];
  }
  var TASKS = { pair: 'Add a printer connector', add: 'Add a printer', addProfile: 'Add a profile', addDl: 'Add a printer type for download' };
  function subTitle() {
    var s = C.sub; if (!s) return null;
    if (TASKS[s.type]) return TASKS[s.type];
    if (s.type === 'printer') { var p = printerById(s.id); return p ? p.name : ''; }
    if (s.type === 'connector') { var c = connectorById(s.id); return c ? c.name : ''; }
    if (s.type === 'profile') { var pf = PS.findProfile(PS.config(), filId(C.section), s.pid); return pf ? pf.name : ''; }
    return '';
  }

  /* ================================================================ opening, moving and leaving */
  PS.openConfig = function (section, sub) {
    C.section = section || 'printers'; C.sub = sub || null; C.form = null; C.flash = null; C.leaving = null; C.confirm = null; C.menuOpen = false;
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
    C.section = section || C.section; C.sub = sub || null; C.form = null; C.leaving = null; C.confirm = null; C.menuOpen = false; C.flash = flash || null;
    render(); $('#cfg-body').scrollTop = 0;
  }
  PS.cfgGo = go;
  PS.cfgRender = function () { if (!$('#config').hidden) render(); };
  PS.cfgReset = function () { C.results = {}; C.form = null; C.leaving = null; C.confirm = null; C.menuOpen = false; C.flash = null; };
  function formDirty() { return !!(C.form && C.form.dirty && C.form.dirty()); }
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
    else if (C.section === 'files') renderFiles(col);
    else if (C.section === 'history') renderHistory(col);
    refreshFoot();
  }
  function backButton() {
    var b = bt('‹ ' + sectionName(C.section), 'cfg-back', function () { guarded(function () { go(C.section); }); });
    b.setAttribute('aria-label', 'Back to ' + sectionName(C.section));
    return b;
  }
  /* the band: the caption, Close, and below 480 px the second row (the section's menu, or the way
     back and the title) */
  function renderBand() {
    var line = $('#cfg-line'); line.innerHTML = '';
    if (C.sub) {
      line.appendChild(backButton());
      var t = el('span', 'cfg-line-title', subTitle()); t.title = subTitle(); line.appendChild(t);
    } else {
      var m = bt(sectionName(C.section), 'cfg-menu-btn', function (e) { e.stopPropagation(); C.menuOpen = !C.menuOpen; renderMenu(); });
      m.setAttribute('aria-haspopup', 'menu'); m.setAttribute('aria-expanded', C.menuOpen ? 'true' : 'false');
      m.appendChild(el('span', 'cfg-caret', '▾'));
      line.appendChild(m);
    }
    renderMenu();
  }
  function sectionButtons(host, cls) {
    sectionList().forEach(function (s) {
      if (s.lab) { host.appendChild(el('div', cls + '-lab', s.lab)); return; }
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
  function renderRail() { var nav = $('#cfg-nav'); nav.innerHTML = ''; sectionButtons(nav, 'cfg-rail'); }
  function renderMenu() {
    var m = $('#cfg-menu'); m.innerHTML = '';
    m.hidden = !(C.menuOpen && !C.sub);
    var mb = document.querySelector('#cfg-line .cfg-menu-btn'); if (mb) mb.setAttribute('aria-expanded', m.hidden ? 'false' : 'true');
    if (!m.hidden) sectionButtons(m, 'cfg-mn');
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
    a.appendChild(el('b', null, C.form.name + ' has changes that are not saved.'));
    var acts = el('div', 'cfg-foot');
    var then = C.leaving;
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
      if (outcome === 'conflict_other') { S.ops.push(PS.OPS.tough); addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Changed the settings of Structural.'] }); }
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
    if (!PS.choiceItems().some(function (i) { return i.key === S.plate.target; })) S.plate.target = PS.startTarget(cfg);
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
  function keptCount(p) { var n = p.kept.length; return n === 1 ? '1 nozzle kept' : n + ' nozzles kept'; }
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
        var lines = PS.supported(p) ? ['Bambu Lab ' + p.model + ' · ' + stateWords(p) + ' · ' + keptCount(p)] : [['amber', PS.unsupportedLine(p)]];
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
    if (cfg.downloads.length >= 10) { ad.disabled = true; ad.title = 'For download holds at most 10 printer types.'; }
    col.appendChild(ad);
  }

  /* ---- a printer: one form. Name, access code, IP address and the nozzles kept for it, all saved
     by its Save; the printer connector's answer about a new access code or IP address arrives after */
  function printerDraft(p) {
    return function () { return { name: p.name, code: null, ip: null, kept: p.kept.map(function (k) { return { size: k.size, flow: k.flow, name: k.name, was: k }; }) }; };
  }
  function nozzleOfRow(k, flows) { var s = parseFloat(k.size); return { size: s, flow: flows ? PS.normFlow(s, k.flow) : 'std', name: (k.name || '').trim() || null }; }
  function renderPrinter(col) {
    var p = printerById(C.sub.id);
    if (!p) { go('printers'); return; }
    var c = PS.connectorOf(p), make = printerDraft(p);
    var F = form('printer:' + p.id, make); F.make = make; F.name = p.name;
    var d = F.d, flows = PS.MODELS[p.model] && PS.MODELS[p.model].flows, res = C.results[p.id] || {};
    /* what it is and what it belongs to */
    var kp = ['Printer on ', [c.name]];
    if (!c.online) kp.push(' (offline since ' + c.offlineSince + ')');
    if (p.model) kp.push(' · Bambu Lab ' + p.model);
    if (PS.supported(p)) kp.push(' · ' + stateWords(p));
    kp.push(' · Serial number ending ' + p.serialEnd);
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
    /* the access code and the IP address: each changed in its own field, kept only by the printer connector */
    col.appendChild(secretField('Access code', 'code', '••••••••', 'access code'));
    col.appendChild(secretField('IP address', 'ip', '', 'IP address'));
    function secretField(label, key, shown, word) {
      var box = el('div', 'cfg-in cfg-sec'), note = el('div', 'cfg-note');
      if (d[key] === null) {
        box.classList.add('ro'); box.appendChild(el('span', 'cfg-sec-val', shown));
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
    /* the nozzles kept for it: a new nozzle is a new row here; removing a row takes it off the list */
    if (PS.supported(p)) {
      col.appendChild(grp('Nozzles kept for this printer'));
      var f = PS.fitted(p), match = PS.keptMatching(p);
      if (!f) col.appendChild(el('p', 'cfg-note cfg-fitline', p.name + ' has not reported the nozzle fitted now. PenguinSlicer reads it when ' + c.name + ' reaches the printer.'));
      else if (!match.length) col.appendChild(el('p', 'cfg-note cfg-fitline amber', p.name + ' reports a ' + PS.nozzleWords(f) + ' fitted now. It is not one of the nozzles kept for it.'));
      var keptLeft = d.kept.length;
      d.kept.forEach(function (k, i) {
        if (k.was) {
          var r = el('div', 'cfg-row');
          var t = el('div', 'cfg-row-text'), top = el('div');
          top.appendChild(el('b', null, PS.nozzleWords(k).replace(/ nozzle$/, '')));
          if (k.name) top.appendChild(el('span', 'cfg-tag', k.name));
          t.appendChild(top);
          if (match.indexOf(k.was) >= 0) {
            t.appendChild(el('small', null, match.length === 1 ? 'Fitted now, as ' + p.name + ' reports it' + (f.flow === null ? '. It does not report the flow.' : '')
              : 'May be the one fitted now. ' + p.name + ' cannot tell nozzles of the same size and flow apart.'));
          }
          r.appendChild(t);
          var rm = lk('Remove', 'cfg-rowlk', function () { d.kept.splice(i, 1); render(); });
          if (keptLeft === 1) { rm.disabled = true; rm.title = 'A printer keeps at least one nozzle.'; }
          r.appendChild(rm);
          col.appendChild(r);
        } else col.appendChild(newNozzleRow(k, i));
      });
      /* one new row at a time, as the approved picture draws it: the row stands where the link was */
      if (!d.kept.some(function (k) { return !k.was; })) col.appendChild(lk('Add a nozzle', 'cfg-add', function () {
        var ff = PS.fitted(p);
        d.kept.push({ size: String(ff ? ff.size : 0.4), flow: ff && ff.flow ? PS.normFlow(ff.size, ff.flow) : 'std', name: '' });
        render(); var rows = $all('#cfg-body .cfg-row.new'); if (rows.length) rows[rows.length - 1].querySelector('select').focus();
      }));
    }
    function newNozzleRow(k, i) {
      var r = el('div', 'cfg-row new');
      var pair = el('div', 'cfg-pair');
      pair.appendChild(select(PS.NOZZLE_SIZES.map(function (s) { return [String(s), s + ' mm']; }), k.size, function (v) { k.size = v; if (v === '0.2') k.flow = 'std'; render(); }));
      if (flows && k.size !== '0.2') pair.appendChild(select([['std', 'Standard'], ['hf', 'High Flow']], k.flow, function (v) { k.flow = v; render(); }));
      pair.firstChild.setAttribute('aria-label', 'Size'); if (pair.childNodes[1]) pair.childNodes[1].setAttribute('aria-label', 'Flow');
      r.appendChild(pair);
      var nm = el('div', 'cfg-in cfg-sec');
      var ni = el('input', 'cfg-sec-input'); ni.type = 'text'; ni.value = k.name; ni.maxLength = 40; ni.placeholder = 'No name'; ni.autocomplete = 'off';
      ni.setAttribute('aria-label', 'Name, if this nozzle is kept for one use');
      ni.addEventListener('input', function () { k.name = ni.value; checkRow(); refreshFoot(); });
      nm.appendChild(ni); nm.appendChild(lk('Remove', 'cfg-inlk', function () { d.kept.splice(i, 1); render(); }));
      var bad = el('div', 'cfg-bad');
      var f2 = fld('Name, if this nozzle is kept for one use', nm, bad); f2.classList.add('tight');
      r.appendChild(f2);
      function checkRow() { bad.textContent = rowErr(k, i); }
      checkRow();
      return r;
    }
    function rowErr(k, i) {
      var n = nozzleOfRow(k, flows);
      var same = d.kept.some(function (o, j) { return j !== i && PS.sameNozzle(nozzleOfRow(o, flows), n) && ((o.name || '').trim().toLowerCase() === (n.name || '').toLowerCase()) && (o.was || j < i); });
      if (!same) return '';
      return n.name ? p.name + ' already keeps a ' + PS.nozzleNamed(n) + '.' : p.name + ' already keeps a ' + PS.nozzleWords(n) + ' with no name. Give this one a name.';
    }
    F.dirty = function () {
      if (d.name.trim() !== p.name) return true;
      if (d.code !== null && d.code.trim()) return true;
      if (d.ip !== null && d.ip.trim()) return true;
      if (d.kept.length !== p.kept.length) return true;
      return d.kept.some(function (k, i) { return k.was !== p.kept[i]; });
    };
    F.valid = function () { return !nameErr() && !d.kept.some(function (k, i) { return !k.was && rowErr(k, i); }); };
    F.save = function (then) {
      var lines = [], old = p.name, v = d.name.trim();
      F.busy = true; refreshFoot(); if (C.foot) C.foot.save.textContent = 'Saving…';
      setTimeout(function () {
        F.busy = false;
        if (v !== old) { p.name = v; lines.push('Renamed the printer ' + old + ' to ' + v + '.'); }
        var keptNow = [];
        d.kept.forEach(function (k) { if (k.was) keptNow.push(k.was); else { var n = nozzleOfRow(k, flows); keptNow.push(n); lines.push('Added a ' + PS.nozzleNamed(n) + ' to ' + v + '.'); } });
        p.kept.forEach(function (k) { if (keptNow.indexOf(k) < 0) lines.push('Removed the ' + PS.nozzleNamed(k) + ' from ' + v + '.'); });
        p.kept = keptNow;
        if (lines.length) addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: lines });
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
    var F = form('pair', function () { return { code: '', name: '' }; }); F.name = TASKS.pair; F.dirty = null;
    var d = F.d;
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
    var F = form('add:' + c.id, function () { return { name: '', serial: '', ip: '', code: '' }; }); F.name = TASKS.add; F.dirty = null;
    var d = F.d;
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
          S.printers.push(p);
          addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Added the printer ' + name + ' to the printer connector ' + c.name + '.'] });
          var lines = [name + ' is added. ' + (PS.supported(p) ? 'Everyone in ' + PS.GROUP + ' can now send to it.' : PS.unsupportedLine(p))];
          if (p.standing === 'believed') lines.push(PS.firstPrintsLine(p));
          if (PS.supported(p)) lines.push('It reports a ' + PS.nozzleWords(PS.fitted(p)) + ', now kept for it. Add its other nozzles on its screen.');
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
    var had = cfg.downloads.some(function (x) { return x.key === key; });
    if (had) col.appendChild(el('div', 'cfg-bad', PS.pname(key) + ' is already under For download.'));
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
      S.plate.target = PS.startTarget(PS.config());
      var sliced = Object.keys(S.plate.slices).length > 0;
      S.plate.targetGone = sliced ? who + ' removed ' + p.name + '. ' + PS.targetName() + ' is chosen in its place.' : who + ' removed ' + p.name + '. The parts are now laid out for ' + PS.targetName() + '.';
      if (sliced) PS.notify('info', S.plate.targetGone);
    }
  }
  PS.afterPrinterGone = afterPrinterGone;

  /* ================================================================ a filament's section */
  function hasHF() { return PS.groupProfiles().some(function (k) { return PS.pparts(k).flow === 'hf'; }); }
  function filamentLines(f) {
    var out = [], c = PS.catalogByName[f.catalog];
    if (f.lost) out.push(['amber', 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.']);
    else if (f.noLonger) out.push(['', 'No longer offered. It still slices.']);
    else if (c && !c.hf && hasHF()) out.push(['', 'Standard nozzle values on a High Flow nozzle.']);
    return out;
  }
  function nozzleLine(p) { return 'For a ' + PS.nozzleWords(p.nozzle) + (p.nozzle.name ? ', the one named ' + p.nozzle.name : ''); }
  /* its profiles first, then "This filament": its few values, one form with its own foot */
  function renderFilament(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section));
    var idx = cfg.filaments.indexOf(f);
    var make = function () { return { name: f.name, colour: f.colour, place: idx }; };
    var F = form('filament:' + f.id, make); F.make = make; F.name = f.name;
    var d = F.d;
    col.appendChild(grp('Profiles'));
    f.profiles.forEach(function (p) {
      var lines = [p.purpose + ' · ' + nozzleLine(p)];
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
    var pair = el('div', 'cfg-pair');
    var ci = el('input', 'cfg-colour'); ci.type = 'color'; ci.value = d.colour; ci.setAttribute('aria-label', 'Colour');
    ci.addEventListener('input', function () { d.colour = ci.value; refreshFoot(); });
    pair.appendChild(fld('Colour', ci));
    pair.appendChild(fld('Place in the Filament menu', select(cfg.filaments.map(function (x, i) { return [i, ordinal(i + 1)]; }), d.place, function (v) { d.place = parseInt(v, 10); refreshFoot(); })));
    col.appendChild(pair);
    var notes = el('div'); filamentLines(f).forEach(function (l) { notes.appendChild(el('div', 'cfg-note ' + l[0], l[1])); });
    col.appendChild(fld('From PenguinSlicer\'s catalog', ro(f.catalog), notes));
    F.dirty = function () { return d.name.trim() !== f.name || d.colour !== f.colour || d.place !== idx; };
    F.valid = function () { return !err(); };
    var mh = el('div'); col.appendChild(mh);
    F.save = function (then) {
      var lines = [], v = d.name.trim(), id = f.id, colour = d.colour, place = d.place;
      if (v !== f.name) lines.push('Renamed the filament ' + f.name + ' to ' + v + '.');
      if (colour !== f.colour) lines.push('Changed the colour of ' + v + '.');
      if (place !== idx) lines.push('Moved ' + v + ' to ' + ordinal(place + 1) + ' in the Filament menu.');
      PS.saveFlow({ msgHost: mh, buttons: footRefs().el, saveBtn: footRefs().save, fromForm: true, itemName: f.name, lines: lines,
        removeOp: function () { S.ops.push({ fn: function (cf2) { cf2.filaments = cf2.filaments.filter(function (x) { return x.id !== id; }); } }); },
        op: function () { return { fn: function (cf2) { var x = PS.findFilament(cf2, id); if (!x) return; x.name = v; x.colour = colour; var i = cf2.filaments.indexOf(x); cf2.filaments.splice(i, 1); cf2.filaments.splice(Math.min(place, cf2.filaments.length), 0, x); } }; },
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

  /* ---- a profile: one form. Name, what it is for, its nozzle, its filament values, its print
     settings for each printer type; one Save, one Revert, Remove at the right */
  function changeText(k, v) { var s = PS.SETTING[k]; return s.label + ' ' + PS.fmt(v, s) + (s.filament ? ' (filament)' : ''); }
  function keptNames(size, flow) {
    var out = [];
    PS.supportedPrinters().forEach(function (p) { p.kept.forEach(function (k) { if (k.name && PS.sameNozzle(k, { size: size, flow: flow }) && out.indexOf(k.name) < 0) out.push(k.name); }); });
    return out;
  }
  function renderProfile(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section)), p = f && PS.findProfile(cfg, f.id, C.sub.pid);
    if (!p) { go(C.section); return; }
    var keys = PS.profileKeys(p, cfg), flows = [];
    PS.groupProfiles(cfg).forEach(function (k) { var fl = PS.pparts(k).flow; if (flows.indexOf(fl) < 0) flows.push(fl); });
    flows.sort();
    var perFlow = Object.keys(p.fchanges).filter(function (k) { return p.fchanges[k] && typeof p.fchanges[k] === 'object'; });
    var make = function () {
      var fv = {};
      perFlow.forEach(function (k) { var v = p.fchanges[k]; fv[k] = { std: v.std != null ? String(v.std) : '', hf: v.hf != null ? String(v.hf) : '' }; });
      var pr = {}; keys.forEach(function (k) { pr[k] = p.processes[k] || ''; });
      return { name: p.name, purpose: p.purpose, size: String(p.nozzle.size), flow: PS.normFlow(p.nozzle.size, p.nozzle.flow), kname: p.nozzle.name || '', fv: fv, drop: false, procs: pr };
    };
    var F = form('profile:' + f.id + ':' + p.id, make); F.make = make; F.name = p.name + ' of ' + f.name;
    var d = F.d;
    col.appendChild(kindLine(['Profile of ', [f.name]]));
    /* name and what it is for */
    var bad = el('div', 'cfg-bad');
    col.appendChild(fld('Name', input(d.name, function (v) { d.name = v; bad.textContent = nameErr(); refreshFoot(); }, { max: 40 }), bad));
    function nameErr() {
      var v = d.name.trim();
      if (!v) return 'A name has 1 to 40 characters.';
      if (f.profiles.some(function (x) { return x !== p && x.name.toLowerCase() === v.toLowerCase(); })) return f.name + ' already has a profile named ' + v + '. Choose another name.';
      return '';
    }
    bad.textContent = nameErr();
    col.appendChild(fld('What it is for', input(d.purpose, function (v) { d.purpose = v; refreshFoot(); }, { max: 120 })));
    /* the nozzle it is made for: the print follows it on every printer */
    var nz = el('div', 'cfg-pair three');
    var sz = select(PS.NOZZLE_SIZES.map(function (s) { return [String(s), s + ' mm']; }), d.size, function (v) { d.size = v; if (v === '0.2') d.flow = 'std'; d.kname = ''; render(); });
    sz.setAttribute('aria-label', 'Nozzle size'); nz.appendChild(fld('Nozzle size', sz));
    if (d.size !== '0.2') { var fl = select([['std', 'Standard'], ['hf', 'High Flow']], d.flow, function (v) { d.flow = v; d.kname = ''; render(); }); nz.appendChild(fld('Flow', fl)); }
    var names = keptNames(parseFloat(d.size), d.flow);
    if (d.kname && names.indexOf(d.kname) < 0) names.push(d.kname);
    nz.appendChild(fld('Kept nozzle', select([['', names.length ? 'Any of this size and flow' : 'No name']].concat(names.map(function (n) { return [n, n]; })), d.kname, function (v) { d.kname = v; refreshFoot(); })));
    col.appendChild(nz);
    col.appendChild(el('p', 'cfg-note cfg-nz-note', 'The print follows this nozzle on every printer. At Send, PenguinSlicer checks it against the nozzle the printer reports.'));
    /* what it changes */
    var plain = Object.keys(p.changes).map(function (k) { return changeText(k, p.changes[k]); })
      .concat(Object.keys(p.fchanges).filter(function (k) { return typeof p.fchanges[k] !== 'object'; }).map(function (k) { return changeText(k, p.fchanges[k]); }));
    col.appendChild(fld('What it changes', ro(plain.length ? plain.join(' · ') : 'Nothing.')));
    /* filament values with one field for each nozzle flow */
    var fvErr = {};
    perFlow.forEach(function (k) {
      var s = PS.SETTING[k], vals = d.fv[k];
      var row = el('div', 'cfg-fld');
      row.appendChild(el('label', null, s.label + ' (filament)'));
      var grid = el('div', 'cfg-pair'), notes = el('div');
      flows.forEach(function (flw) {
        var w = el('div', 'cfg-unit');
        var i = input(vals[flw], function (v) { vals[flw] = v; check(); refreshFoot(); }, {}); i.placeholder = f.catalog + '\'s'; i.inputMode = 'decimal';
        i.setAttribute('aria-label', s.label + ', ' + (flw === 'hf' ? 'High Flow nozzle' : 'standard nozzle'));
        w.appendChild(el('span', 'cfg-unit-l', flw === 'hf' ? 'High Flow nozzle' : 'Standard nozzle'));
        var iw = el('span', 'cfg-unit-w'); iw.appendChild(i); iw.appendChild(el('span', 'cfg-unit-u', s.unit)); w.appendChild(iw);
        grid.appendChild(w);
      });
      row.appendChild(grid); row.appendChild(notes);
      function check() {
        notes.innerHTML = ''; var ok = true;
        flows.forEach(function (flw) {
          var t = vals[flw].trim(); if (!t) return;
          var x = parseFloat(t);
          if (!/^-?\d+(\.\d+)?$/.test(t)) { notes.appendChild(el('div', 'cfg-bad', s.label + ' is a number, such as ' + s.base + '.')); ok = false; return; }
          if (s.ceiling && x > s.ceiling) { notes.appendChild(el('div', 'cfg-bad', s.label + ' must be at most ' + s.ceiling + ', not ' + t + '.')); ok = false; return; }
          var range = p.alsoSet ? [220, 240] : PS.RANGE[f.catalog];
          if (k === 'nozzle_temperature' && range && (x < range[0] || x > range[1])) notes.appendChild(el('div', 'cfg-note amber', x + ' °C is outside the ' + range[0] + ' to ' + range[1] + ' °C that ' + f.catalog + ' recommends.'));
        });
        fvErr[k] = !ok;
      }
      check();
      col.appendChild(row);
    });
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
    if (p.alsoSet) col.appendChild(fld('Also set by ' + p.name, ro(p.alsoSet.map(function (a) { return a[0] + ' ' + a[1]; }).join(' · '))));
    /* print settings, one menu per printer type: each model of the Onshape group's printers with this profile's nozzle */
    col.appendChild(grp('Print settings'));
    keys.forEach(function (k) {
      var printers = PS.printersOfProfile(k), download = PS.config().downloads.some(function (x) { return x.key === k; });
      var label = PS.pname(k) + (printers.length ? ' · ' + printers.map(function (x) { return x.name; }).join(', ') : download ? ' · For download' : '');
      var kp = PS.pparts(k);
      if (kp.flow === 'hf' && PS.MODELS[kp.model] && !PS.MODELS[kp.model].flows) { col.appendChild(fld(label, ro('PenguinSlicer cannot slice for a Bambu Lab ' + kp.model + ' with a High Flow nozzle.'))); return; }
      if (!PS.fits(f.catalog, k)) { col.appendChild(fld(label, ro(f.catalog + ' cannot be printed on ' + PS.pwith(k) + '.'))); return; }
      var auto = PS.processFor({ processes: Object.keys(p.processes).filter(function (x) { return x !== k; }).reduce(function (o, x) { o[x] = p.processes[x]; return o; }, {}) }, k).name;
      var note = el('div', 'cfg-note');
      var sel = select([['', 'Automatic: ' + auto]].concat(PS.PROCESSES[String(kp.nozzle)].map(function (n) { return [n, n]; })), d.procs[k], function (v) { d.procs[k] = v; slowNote(); refreshFoot(); });
      function slowNote() { note.textContent = kp.flow === 'hf' && PS.SLOWED_ON_HF[d.procs[k] || auto] ? 'Prints at the standard nozzle\'s speeds on a High Flow nozzle.' : ''; }
      slowNote();
      col.appendChild(fld(label, sel, note));
    });
    function nozzleNow() { return { size: parseFloat(d.size), flow: d.flow, name: d.kname || null }; }
    function nozzleChanged() { return d.size !== String(p.nozzle.size) || d.flow !== PS.normFlow(p.nozzle.size, p.nozzle.flow) || (d.kname || null) !== (p.nozzle.name || null); }
    function fvChanged(k) { var v = p.fchanges[k]; return ['std', 'hf'].some(function (flw) { return flows.indexOf(flw) >= 0 && d.fv[k][flw].trim() !== (v[flw] != null ? String(v[flw]) : ''); }); }
    function procsChanged() { return keys.filter(function (k) { return (d.procs[k] || '') !== (p.processes[k] || ''); }); }
    F.dirty = function () {
      return d.name.trim() !== p.name || d.purpose.trim() !== p.purpose || nozzleChanged() || d.drop || perFlow.some(fvChanged) || procsChanged().length > 0;
    };
    F.valid = function () { return !nameErr() && !!d.purpose.trim() && !Object.keys(fvErr).some(function (k) { return fvErr[k]; }); };
    var mh = el('div'); col.appendChild(mh);
    F.save = function (then) {
      var fid = f.id, pid = p.id, lines = [], v = d.name.trim(), pu = d.purpose.trim(), nn = nozzleNow(), drop = d.drop;
      var fvs = {}; perFlow.filter(fvChanged).forEach(function (k) { var nv = {}; flows.forEach(function (flw) { if (d.fv[k][flw].trim() !== '') nv[flw] = parseFloat(d.fv[k][flw]); }); fvs[k] = nv; });
      var pc = {}; procsChanged().forEach(function (k) { pc[k] = d.procs[k]; });
      if (v !== p.name) lines.push('Renamed the profile ' + p.name + ' of ' + f.name + ' to ' + v + '.');
      if (pu !== p.purpose) lines.push('Changed what ' + v + ' of ' + f.name + ' is for.');
      if (nozzleChanged()) lines.push('Changed the nozzle of ' + v + ' of ' + f.name + ' to a ' + PS.nozzleNamed(nn) + '.');
      if (drop || Object.keys(fvs).length) lines.push('Changed the settings of ' + v + ' of ' + f.name + '.');
      Object.keys(pc).forEach(function (k) { lines.push('Changed the print settings of ' + v + ' of ' + f.name + ' for ' + PS.pname(k) + '.'); });
      PS.saveFlow({ msgHost: mh, buttons: footRefs().el, saveBtn: footRefs().save, fromForm: true, check: Object.keys(fvs).length > 0 || Object.keys(pc).length > 0, itemName: p.name + ' of ' + f.name, lines: lines,
        removeOp: function () { S.ops.push({ fn: function (cf) { var x = PS.findFilament(cf, fid); if (x) x.profiles = x.profiles.filter(function (y) { return y.id !== pid; }); } }); },
        op: function () {
          return { fn: function (cf) {
            var x = PS.findProfile(cf, fid, pid); if (!x) return;
            x.name = v; x.purpose = pu; x.nozzle = H.clone(nn);
            if (drop) delete x.lost;
            Object.keys(fvs).forEach(function (k) { var o = {}; if (x.fchanges[k] && typeof x.fchanges[k] === 'object') o = x.fchanges[k]; ['std', 'hf'].forEach(function (flw) { if (flows.indexOf(flw) >= 0) { if (fvs[k][flw] != null) o[flw] = fvs[k][flw]; else delete o[flw]; } }); x.fchanges[k] = o; });
            Object.keys(pc).forEach(function (k) { if (pc[k]) x.processes[k] = pc[k]; else delete x.processes[k]; });
          } };
        },
        done: function () { C.form = null; if (then) then(); else go(C.section, { type: 'profile', pid: pid }, lines); } });
    };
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

  /* ---- the task Add a profile: a new profile of this filament, starting as a copy of one of its own */
  function renderAddProfile(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, filId(C.section));
    var F = form('addProfile:' + f.id, function () { return { name: '', purpose: '', from: f.profiles[0].id }; }); F.name = TASKS.addProfile; F.dirty = null;
    var d = F.d;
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
      fromNote.textContent = 'The new profile takes the nozzle and settings of ' + base().name + ': ' + nozzleLine(base()).replace(/^For/, 'for') + '. Change them on its screen.';
      tf.btn.disabled = !v || taken || !d.purpose.trim();
    }
    upd();
    F.run = function () {
      var v = d.name.trim(), pu = d.purpose.trim(), b = base(), fid = f.id, bid = b.id, newId = H.uid('g-');
      var line = 'Added the profile ' + v + ' of ' + f.name + '.';
      PS.saveFlow({ msgHost: mh, buttons: tf.el, saveBtn: tf.btn, itemName: f.name, lines: [line],
        op: function () { return { fn: function (cf) { var x = PS.findFilament(cf, fid); if (!x) return; var bp = PS.findProfile(cf, fid, bid) || x.profiles[0]; x.profiles.push({ id: newId, name: v, purpose: pu, nozzle: H.clone(bp.nozzle), changes: H.clone(bp.changes), fchanges: H.clone(bp.fchanges), processes: H.clone(bp.processes) }); } }; },
        done: function () { go(C.section, { type: 'profile', pid: newId }, [line]); } });
    };
  }

  /* ================================================================ Add a filament: the search of the catalog filaments */
  function renderSearch(col) {
    var cfg = PS.config(), keys = PS.groupProfiles(cfg), models = PS.groupModels();
    var sb = form('add-filament', function () { return { ticked: {}, q: '', brand: '', material: '', printer: 'yours' }; }); sb.name = 'Add a filament'; sb.dirty = null;
    var st = sb.d;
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
      var names = Object.keys(st.ticked), nozzle = PS.newProfileNozzle(), firstId = null;
      var lines = names.map(function (n) { return 'Added the filament ' + n + '.'; });
      PS.saveFlow({ msgHost: mh, buttons: tf.el, saveBtn: tf.btn, itemName: 'the filaments', lines: lines,
        op: function () { return { fn: function (cf) { names.forEach(function (n) { if (cf.filaments.length >= 20) return; var id = 'g-' + n.replace(/\W+/g, '').slice(0, 6).toLowerCase(); if (!firstId) firstId = id; cf.filaments.push({ id: id, name: n, catalog: n, colour: '#9aa0a6', profiles: [{ id: id + '-std', name: 'Standard', purpose: n + ' as Orca ships it', nozzle: H.clone(nozzle), changes: {}, fchanges: {}, processes: {} }] }); }); } }; },
        done: function () { go(firstId ? 'f:' + firstId : 'printers', null, lines); } });
    };
  }

  /* ================================================================ Uploaded files: as the first mockup had it */
  function renderFiles(col) {
    var cfg = PS.config();
    var make = function () { return { units: cfg.units }; };
    var F = form('files', make); F.make = make; F.name = 'Uploaded files';
    var d = F.d;
    col.appendChild(fld('Units', select([['mm', 'Millimetres'], ['in', 'Inches']], d.units, function (v) { d.units = v; refreshFoot(); })));
    var mh = el('div'); col.appendChild(mh);
    col.appendChild(foot({ noRevert: true }));
    F.dirty = function () { return d.units !== cfg.units; };
    F.save = function (then) {
      var u = d.units, line = 'Changed the units of uploaded files to ' + (u === 'in' ? 'inches' : 'millimetres') + '.';
      PS.saveFlow({ msgHost: mh, buttons: footRefs().el, saveBtn: footRefs().save, fromForm: true, itemName: 'the units of uploaded files', lines: [line],
        op: function () { return { fn: function (cf) { cf.units = u; } }; }, done: function () { C.form = null; if (then) then(); else go('files', null, [line]); } });
    };
  }

  /* ================================================================ History */
  function visibleHistory() {
    var firstGroup = -1;
    for (var i = S.history.length - 1; i >= 0; i--) if (S.history[i].kind !== 'default') { firstGroup = i; break; }
    return S.history.filter(function (e, i) { return e.kind !== 'default' || (firstGroup >= 0 && i < firstGroup); });
  }
  function renderHistory(col) {
    C.form = null;
    var list = visibleHistory();
    if (!list.length) { col.appendChild(el('p', 'cfg-empty', 'No changes yet.')); return; }
    var newestSave = list.filter(function (e) { return e.kind === 'save'; })[0];
    var ul = el('ul', 'cfg-history');
    list.forEach(function (e) {
      var li = el('li', 'cfg-entry');
      var head = el('div', 'cfg-e-head');
      head.appendChild(document.createTextNode(e.who + ' · ' + (e.kind === 'default' ? e.day : PS.when(e))));
      if (e.kind === 'save' && e !== newestSave) { head.appendChild(document.createTextNode(' ')); head.appendChild(H.link('Put back', function () { C.confirm = { putback: e }; render(); })); }
      li.appendChild(head);
      e.lines.forEach(function (l) { li.appendChild(el('div', 'cfg-e-line', l)); });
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
          addEntry({ kind: 'save', who: 'Sam Rivera', day: null, time: '2:40 pm', lines: ['Changed the settings of Structural.'] }); S.history[0].snap = S.ops.concat([PS.OPS.tough]); S.ops.push(PS.OPS.tough);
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
