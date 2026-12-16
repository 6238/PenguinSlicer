/* PenguinSlicer mockup "before other Onshape groups": the configuration area. One level of
   sections, always in view (a row below 480 px, a list down the left from 480 px); an opened item
   (a printer, a printer connector, a filament, a profile, Add a filament) one step below its
   section, with a return button named for the section; one line that says where the user is; a
   band of its own with the one way out, Close configuration. The sections Printers (with each
   printer's kept nozzles), Filaments, Profiles, Uploaded files and History, the one save with its
   outcomes, and Put back. */
(function () {
  var PS = window.PS, S = PS.S, H = PS.h;
  var $ = H.$, el = H.el, btn = H.btn, link = H.link, msg = H.msg;
  /* section: the open section; sub: the open item ({ type, ... }) or null; leaving: what to do once
     the user agrees to leave an unsaved change */
  var C = PS.C = { section: 'printers', sub: null, form: null, flash: null, dirty: null, leaving: null, results: {}, additions: [] };
  var SECTIONS = [['printers', 'Printers'], ['filaments', 'Filaments'], ['profiles', 'Profiles'], ['files', 'Uploaded files'], ['history', 'History']];
  var clockMin = 41;
  function nowTime() { return '2:' + (clockMin++) + ' pm'; }
  function sectionName(id) { return SECTIONS.filter(function (s) { return s[0] === id; })[0][1]; }

  /* ================================================================ opening, moving and leaving */
  PS.openConfig = function (section) {
    C.section = section || 'printers'; C.sub = null; C.form = null; C.flash = null; C.dirty = null; C.leaving = null;
    $('#config').hidden = false; PS.placeIcon($('#config'));
    render();
  };
  function closeConfig() {
    $('#config').hidden = true; PS.placeIcon($('#wiz-header'));
    PS.afterConfig(); PS.rerender();
  }
  PS.closeConfig = closeConfig;
  function go(section, sub) { C.section = section || C.section; C.sub = sub || null; C.form = null; C.dirty = null; C.leaving = null; render(); $('#cfg-body').scrollTop = 0; }
  PS.cfgGo = go;
  PS.cfgRender = function () { if (!$('#config').hidden) render(); };
  /* every way off a screen asks first when a change is unsaved */
  function guarded(fn) { if (C.dirty) { C.leaving = fn; renderFoot(); return; } C.flash = null; fn(); }

  /* the name of the open item, for the line that says where the user is */
  function itemName() {
    var s = C.sub; if (!s) return null;
    var cfg = PS.config();
    if (s.type === 'printer') { var p = printerById(s.id); return p ? p.name : null; }
    if (s.type === 'connector') { var c = connectorById(s.id); return c ? c.name : null; }
    if (s.type === 'filament') { var f = PS.findFilament(cfg, s.id); return f ? f.name : null; }
    if (s.type === 'add') return 'Add a filament';
    if (s.type === 'profile') { var pf = PS.findProfile(cfg, s.fid, s.pid), ff = PS.findFilament(cfg, s.fid); return pf ? pf.name + ' of ' + ff.name : null; }
    return null;
  }
  function printerById(id) { return S.printers.filter(function (p) { return p.id === id; })[0]; }
  function connectorById(id) { return S.connectors.filter(function (c) { return c.id === id; })[0]; }

  function render() {
    var body = $('#cfg-body'); body.innerHTML = '';
    var col = el('div', 'cfg-col'); body.appendChild(col);
    /* the item's return button, named for where it goes */
    if (C.sub) {
      var back = el('div', 'cfg-backrow');
      back.appendChild(link('‹ ' + sectionName(C.section), function () { guarded(function () { go(C.section); }); }, 'cfg-back'));
      col.appendChild(back);
    } else if (S.unusable) col.appendChild(unusableMsg());
    if (C.flash) col.appendChild(msg('ok', null, C.flash));
    if (C.section === 'printers') { if (C.sub && C.sub.type === 'printer') renderPrinter(col); else if (C.sub && C.sub.type === 'connector') renderConnector(col); else renderPrinters(col); }
    else if (C.section === 'filaments') { if (C.sub && C.sub.type === 'add') renderSearch(col); else if (C.sub) renderFilament(col); else renderFilaments(col); }
    else if (C.section === 'profiles') { if (C.sub) renderProfile(col); else renderProfiles(col); }
    else if (C.section === 'files') renderFiles(col);
    else if (C.section === 'history') renderHistory(col);
    renderWhere(); renderNav(); renderFoot();
  }
  function renderWhere() {
    var w = $('#cfg-where'); w.innerHTML = '';
    w.appendChild(el('span', 'cfg-where-group', 'Configuration, ' + PS.GROUP));
    w.appendChild(el('span', 'cfg-where-sep', ' › '));
    w.appendChild(el('span', C.sub ? 'cfg-where-sec' : 'cfg-where-now', sectionName(C.section)));
    var it = itemName();
    if (it) { w.appendChild(el('span', 'cfg-where-sep', ' › ')); w.appendChild(el('span', 'cfg-where-now', it)); }
  }
  function renderNav() {
    var nav = $('#cfg-nav'); nav.innerHTML = '';
    SECTIONS.forEach(function (s) {
      var b = el('button', 'cfg-nav-btn' + (C.section === s[0] ? ' on' : ''), s[1]); b.type = 'button';
      if (C.section === s[0]) b.setAttribute('aria-current', C.sub ? 'true' : 'page');
      b.addEventListener('click', function () { if (C.section === s[0] && !C.sub) return; guarded(function () { go(s[0]); }); });
      nav.appendChild(b);
    });
  }
  function renderFoot() {
    var foot = $('#cfg-foot'); foot.innerHTML = '';
    foot.hidden = !C.leaving;
    if (!C.leaving) return;
    foot.appendChild(el('p', 'foot-q', 'Leave without saving your change to ' + C.dirty.name + '?'));
    foot.appendChild(btn('Leave', function () { var fn = C.leaving; C.leaving = null; C.dirty = null; C.flash = null; fn(); }, 'primary'));
    foot.appendChild(btn('Cancel', function () { C.leaving = null; renderFoot(); }));
  }
  function unusableMsg() {
    var m = msg('warn', 'The saved configuration of ' + PS.GROUP + ' cannot be used.', 'PenguinSlicer uses its default until a change is saved here.');
    var dt = el('details'); dt.appendChild(el('summary', null, 'Details')); dt.appendChild(el('div', null, 'Rule 9: the filament "PETG" names the profile "Structural" twice.')); m.appendChild(dt);
    return m;
  }

  /* ================================================================ the one save, from every screen */
  /* o: msgHost, buttons, saveBtn, lines, op() -> {fn}, check, itemName, section, removeOp, leave(), done(op) */
  PS.saveFlow = function (o) {
    o.msgHost.innerHTML = '';
    var label = o.saveBtn.textContent;
    o.saveBtn.textContent = 'Saving…'; o.saveBtn.disabled = true;
    setTimeout(function () {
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
        var sec = C.section;
        o.removeOp(); addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Removed ' + o.itemName + '.'] });
        o.msgHost.appendChild(msg('warn', 'Alex Chen removed ' + o.itemName + ' at ' + t + ', after you opened this screen.', 'Go back to ' + sectionName(sec) + ' to see it as it is now.'));
        swapButtons(o, [btn('‹ ' + sectionName(sec), function () { C.dirty = null; C.flash = null; go(sec); }, 'primary')]);
        return;
      }
      if (outcome === 'conflict_other') { S.ops.push(PS.OPS.tough); addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Changed the settings of Structural.'] }); }
      else addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: t, lines: ['Changed ' + (o.section || 'Profiles') + '.'] });
      var same = outcome === 'conflict_same';
      o.msgHost.appendChild(msg('warn', same ? 'Alex Chen changed ' + o.itemName + ' at ' + t + ', after you opened this screen.' : 'Alex Chen saved a change at ' + t + ', after you opened this screen.',
        same ? 'Save again to replace their change with yours, or leave without saving.' : 'Save again to add your change to theirs, or leave without saving.'));
      swapButtons(o, [btn('Save again', function () { o.msgHost.innerHTML = ''; restore(o); commit(o); }, 'primary'), btn('Leave without saving', function () { C.dirty = null; restore(o); if (o.leave) o.leave(); else go(C.section); })]);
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
    C.dirty = null;
    PS.afterConfig(true);
    if (o.done) { o.done(opObj); return; }
    C.flash = o.lines; go(C.section, C.sub);
  }
  PS.addEntry = addEntry;

  /* after any change of the configuration: the open plate follows */
  PS.afterConfig = function () {
    var cfg = PS.config(), key = PS.targetKey();
    var f = PS.findFilament(cfg, S.plate.filamentId);
    if (!f) {
      var nf = cfg.filaments.filter(function (x) { return !x.lost && PS.fits(x.catalog, key); })[0] || cfg.filaments[0];
      PS.notify('warn', (S.plate.filamentName || 'The filament') + ' is no longer in the configuration.', 'The plate now uses ' + nf.name + ' · ' + nf.profiles[0].name + '.');
      S.plate.filamentId = nf.id; S.plate.profileId = nf.profiles[0].id; S.plate.slices = {};
    } else if (!PS.findProfile(cfg, f.id, S.plate.profileId)) {
      PS.notify('warn', (S.plate.profileName || 'The profile') + ' is no longer in the configuration.', 'The plate now uses ' + f.name + ' · ' + f.profiles[0].name + '.');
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
  function chevron() { var c = el('span', 'chev'); c.innerHTML = PS.CHEV; return c; }
  function renderPrinters(col) {
    var cfg = PS.config();
    var top = el('div', 'cfg-top');
    if (C.form && C.form.type === 'pair') top.appendChild(pairForm());
    else top.appendChild(btn('Add a printer connector', function () { C.form = { type: 'pair', code: '', name: '' }; C.flash = null; render(); }));
    col.appendChild(top);
    if (!S.connectors.length) {
      col.appendChild(el('p', 'cfg-empty', 'No printer connector is paired yet.'));
      col.appendChild(el('p', 'hint cfg-empty-how', 'A printer connector is the program that links PenguinSlicer to the printers on its network. Pair one, then add its printers.'));
    }
    S.connectors.forEach(function (c) { col.appendChild(connectorCard(c)); });
    /* For download */
    col.appendChild(el('h3', 'cfg-h', 'For download'));
    var dls = el('div', 'cfg-card');
    if (!cfg.downloads.length) dls.appendChild(el('p', 'hint cfg-dl-none', 'None. Add a printer type to slice for a printer PenguinSlicer does not send to.'));
    cfg.downloads.forEach(function (d) {
      var r = el('div', 'cfg-printer');
      r.appendChild(el('div', 'cfg-p-name', PS.pname(d.key)));
      if (d.noLonger) r.appendChild(el('div', 'cfg-p-line', 'No longer offered. It still slices.'));
      if (d.lost) r.appendChild(el('div', 'cfg-p-line amber', 'PenguinSlicer can no longer slice for this printer type. Remove it and add another.'));
      var acts = el('div', 'cfg-acts'), mh = el('div');
      if (C.form && C.form.type === 'removeDl' && C.form.key === d.key) {
        r.appendChild(confirmBox('Remove ' + PS.pname(d.key) + ' from For download?', 'Remove', function (b) {
          PS.saveFlow({ msgHost: mh, buttons: b.parentNode, saveBtn: b, section: 'Printers', itemName: PS.pname(d.key), lines: ['Removed ' + PS.pname(d.key) + ' from For download.'],
            op: function () { var k = d.key; return { fn: function (cf) { cf.downloads = cf.downloads.filter(function (x) { return x.key !== k; }); } }; } });
        }, mh));
      } else {
        acts.appendChild(link('Remove', function () { C.form = { type: 'removeDl', key: d.key }; C.flash = null; render(); }));
        r.appendChild(acts);
      }
      dls.appendChild(r);
    });
    if (C.form && C.form.type === 'addDl') dls.appendChild(addDownloadForm(cfg));
    else { var ab = el('div', 'cfg-acts'); var b = btn('Add a printer type for download', function () { C.form = { type: 'addDl', model: 'X1 Carbon', nozzle: '0.4', flow: 'std' }; C.flash = null; render(); }); b.disabled = cfg.downloads.length >= 10; ab.appendChild(b); dls.appendChild(ab); }
    col.appendChild(dls);
  }
  /* a printer connector in the Printers section: its head opens its screen, each printer row opens the printer's */
  function connectorCard(c) {
    var card = el('div', 'cfg-card');
    var h = el('button', 'cfg-c-head cfg-open'); h.type = 'button';
    var t = el('span', 'cfg-row-text');
    t.appendChild(el('span', 'cfg-c-name', c.name));
    t.appendChild(el('span', 'cfg-c-line' + (c.online ? ' ok' : ' muted'), c.online ? 'Online' : 'Offline since ' + c.offlineSince));
    h.appendChild(t); h.appendChild(chevron());
    h.addEventListener('click', function () { C.flash = null; go('printers', { type: 'connector', id: c.id }); });
    card.appendChild(h);
    var printers = S.printers.filter(function (p) { return p.conn === c.id; }).sort(H.byName);
    printers.forEach(function (p) { card.appendChild(printerRow(p)); });
    C.additions.filter(function (a) { return a.conn === c.id; }).forEach(function (a) { card.appendChild(a.node); });
    if (C.form && C.form.type === 'add' && C.form.conn === c.id) card.appendChild(addForm(c));
    else {
      var acts = el('div', 'cfg-acts');
      acts.appendChild(btn('Add a printer', function () { C.form = { type: 'add', conn: c.id, name: '', serial: '', ip: '', code: '' }; C.flash = null; render(); }));
      card.appendChild(acts);
    }
    return card;
  }
  function keptCount(p) { var n = p.kept.length; return n === 1 ? '1 nozzle kept' : n + ' nozzles kept'; }
  function printerRow(p) {
    var r = el('button', 'cfg-printer cfg-open' + (PS.supported(p) ? '' : ' unsupported')); r.type = 'button';
    var t = el('span', 'cfg-row-text');
    var top = el('span', 'cfg-p-top'); top.appendChild(el('span', 'cfg-p-name', p.name));
    if (PS.supported(p)) top.appendChild(el('span', 'cfg-p-state', stateWords(p)));
    t.appendChild(top);
    if (PS.supported(p)) t.appendChild(el('span', 'cfg-p-line muted', 'Bambu Lab ' + p.model + ' · ' + keptCount(p)));
    else t.appendChild(el('span', 'cfg-p-line amber', PS.unsupportedLine(p)));
    dupWarnings(p).forEach(function (w) { t.appendChild(el('span', 'cfg-p-line amber', w)); });
    r.appendChild(t); r.appendChild(chevron());
    r.addEventListener('click', function () { C.flash = null; go('printers', { type: 'printer', id: p.id }); });
    return r;
  }

  /* ---- one printer's screen: what it is, the nozzles kept for it with the one fitted now, and its actions */
  function renderPrinter(col) {
    var p = printerById(C.sub.id);
    if (!p) { go('printers'); return; }
    var c = PS.connectorOf(p);
    if (C.form && C.form.type === 'renamePrinter' && C.form.id === p.id) col.appendChild(renameForm(p, 'printer'));
    else col.appendChild(el('h3', 'cfg-h', p.name));
    var info = el('div', 'cfg-info');
    if (PS.supported(p)) {
      info.appendChild(el('div', 'cfg-p-line', 'Bambu Lab ' + p.model + ' · ' + stateWords(p)));
      if (p.standing === 'believed') info.appendChild(el('div', 'cfg-p-line muted', PS.firstPrintsLine(p)));
    } else {
      if (p.model) info.appendChild(el('div', 'cfg-p-line', 'Bambu Lab ' + p.model));
      info.appendChild(el('div', 'cfg-p-line amber', PS.unsupportedLine(p)));
    }
    info.appendChild(el('div', 'cfg-p-line muted', 'Printer connector: ' + c.name + (c.online ? '' : ', offline since ' + c.offlineSince) + ' · Serial number ending ' + p.serialEnd));
    dupWarnings(p).forEach(function (w) { info.appendChild(el('div', 'cfg-p-line amber', w)); });
    (C.results[p.id] || []).forEach(function (t) { info.appendChild(el('div', 'cfg-p-line' + (t.bad ? ' bad' : ''), t.text)); });
    col.appendChild(info);
    if (PS.supported(p)) renderNozzles(col, p);
    /* the printer's actions, each opening in place */
    col.appendChild(el('h3', 'cfg-h', 'Printer'));
    var box = el('div', 'cfg-card');
    if (C.form && C.form.type === 'removePrinter' && C.form.id === p.id) {
      var going = p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending');
      var second = going ? (p.job.sender ? (p.job.you ? PS.ME : p.job.sender) + '\'s print on it keeps printing, but PenguinSlicer stops following it.' : 'The print on it keeps printing, but PenguinSlicer stops following it.')
        : 'Nobody in ' + PS.GROUP + ' can send to it until it is added again.';
      box.appendChild(confirmBox('Remove ' + p.name + '? ' + second, 'Remove', function () { removePrinter(p); }));
    } else if (C.form && (C.form.type === 'code' || C.form.type === 'ip') && C.form.id === p.id) box.appendChild(changeForm(p, C.form.type));
    else {
      var acts = el('div', 'cfg-acts cfg-acts-first');
      acts.appendChild(link('Rename', function () { C.form = { type: 'renamePrinter', id: p.id, value: p.name }; C.flash = null; render(); }));
      acts.appendChild(link('Change the access code', function () { C.form = { type: 'code', id: p.id, value: '' }; C.flash = null; render(); }));
      acts.appendChild(link('Change the IP address', function () { C.form = { type: 'ip', id: p.id, value: '' }; C.flash = null; render(); }));
      acts.appendChild(link('Remove', function () { C.form = { type: 'removePrinter', id: p.id }; C.flash = null; render(); }));
      box.appendChild(acts);
    }
    col.appendChild(box);
  }
  /* the nozzles kept for a printer. The printer reports only the size and flow of the one fitted
     now, so with two kept nozzles of that size and flow the page names both. */
  function renderNozzles(col, p) {
    col.appendChild(el('h3', 'cfg-h', 'Nozzles kept for ' + p.name));
    var card = el('div', 'cfg-card');
    var f = PS.fitted(p), fl = el('div', 'cfg-fitted');
    if (!f) fl.appendChild(document.createTextNode('Fitted now: not known. PenguinSlicer reads it when the printer connector reaches the printer.'));
    else {
      fl.appendChild(el('strong', null, 'Fitted now: '));
      fl.appendChild(document.createTextNode(PS.nozzleWords(f) + ', as ' + p.name + ' reports it.' + (f.flow === null ? ' It does not report the flow.' : '')));
      var m = PS.keptMatching(p), named = m.filter(function (k) { return k.name; });
      var line = !m.length ? 'It is not one of the nozzles kept below.'
        : m.length === 1 ? (m[0].name ? 'That matches the one named ' + m[0].name + '.' : '')
        : 'It may be ' + m.map(function (k) { return k.name ? 'the one named ' + k.name : 'the one with no name'; }).join(' or ') + '. The printer cannot tell them apart.';
      if (named.length || !m.length || m.length > 1) { if (line) fl.appendChild(el('div', 'hint', line)); }
    }
    card.appendChild(fl);
    var ul = el('ul', 'cfg-nozzles');
    p.kept.forEach(function (k, i) {
      var li = el('li', 'cfg-nozzle');
      var t = el('div', 'cfg-nz-text'); t.appendChild(el('span', 'cfg-nz-what', PS.nozzleWords(k).replace(/ nozzle$/, '')));
      if (k.name) t.appendChild(el('span', 'cfg-nz-name', k.name));
      li.appendChild(t);
      if (C.form && C.form.type === 'removeNozzle' && C.form.id === p.id && C.form.i === i) {
        li.appendChild(confirmBox('Remove the ' + PS.nozzleNamed(k) + ' from the nozzles kept for ' + p.name + '? Profiles made for it still slice for a ' + PS.nozzleWords(k) + '.', 'Remove', function () {
          var line = 'Removed the ' + PS.nozzleNamed(k) + ' from ' + p.name + '.';
          p.kept.splice(i, 1);
          PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: [line] });
          C.form = null; C.flash = [line]; render();
        }));
      } else {
        var rm = link('Remove', function () { C.form = { type: 'removeNozzle', id: p.id, i: i }; C.flash = null; render(); });
        if (p.kept.length === 1) { rm.disabled = true; rm.title = 'A printer keeps at least one nozzle.'; }
        li.appendChild(rm);
      }
      ul.appendChild(li);
    });
    card.appendChild(ul);
    if (C.form && C.form.type === 'addNozzle' && C.form.id === p.id) card.appendChild(addNozzleForm(p));
    else {
      var a = el('div', 'cfg-acts');
      a.appendChild(btn('Add a nozzle', function () { var ff = PS.fitted(p); C.form = { type: 'addNozzle', id: p.id, size: String(ff ? ff.size : 0.4), flow: ff && ff.flow ? PS.normFlow(ff.size, ff.flow) : 'std', name: '' }; C.flash = null; render(); }));
      card.appendChild(a);
    }
    col.appendChild(card);
  }
  function addNozzleForm(p) {
    var fm = C.form, box = el('div', 'cfg-form card');
    box.appendChild(el('div', 'sd-title', 'Add a nozzle to ' + p.name));
    var flows = PS.MODELS[p.model] && PS.MODELS[p.model].flows;
    var grid = el('div', 'cfg-nz-grid');
    grid.appendChild(selectField('Size', PS.NOZZLE_SIZES.map(function (s) { return [String(s), s + ' mm']; }), fm.size, function (v) { fm.size = v; render(); }));
    if (flows && fm.size !== '0.2') grid.appendChild(selectField('Flow', [['std', 'Standard'], ['hf', 'High Flow']], fm.flow, function (v) { fm.flow = v; render(); }));
    box.appendChild(grid);
    var bad = el('div', 'field-bad');
    var nf = field('Name (optional)', fm.name, function (v) { fm.name = v; upd(); }, { max: 40, placeholder: 'PA6-CF only' });
    box.appendChild(nf); box.appendChild(bad);
    box.appendChild(el('p', 'hint cfg-nz-hint', 'A name tells two nozzles of the same size and flow apart, and a profile can name the one it is for.'));
    var acts = el('div', 'acts'), add = btn('Add', null, 'primary');
    acts.appendChild(add); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    function nozzle() { var s = parseFloat(fm.size); return { size: s, flow: flows ? PS.normFlow(s, fm.flow) : 'std', name: fm.name.trim() || null }; }
    function upd() {
      var n = nozzle(), same = p.kept.filter(function (k) { return PS.sameNozzle(k, n) && (k.name || '').toLowerCase() === (n.name || '').toLowerCase(); })[0];
      bad.textContent = same ? (n.name ? p.name + ' already keeps a ' + PS.nozzleNamed(n) + '.' : p.name + ' already keeps a ' + PS.nozzleWords(n) + ' with no name. Give this one a name.') : '';
      add.disabled = !!same;
    }
    upd();
    add.addEventListener('click', function () {
      var n = nozzle(), line = 'Added a ' + PS.nozzleNamed(n) + ' to ' + p.name + '.';
      p.kept.push(n);
      PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: [line] });
      C.form = null; C.flash = [line]; render();
    });
    return box;
  }

  /* ---- one printer connector's screen */
  function renderConnector(col) {
    var c = connectorById(C.sub.id);
    if (!c) { go('printers'); return; }
    var printers = S.printers.filter(function (p) { return p.conn === c.id; }).sort(H.byName);
    if (C.form && C.form.type === 'renameConn' && C.form.id === c.id) col.appendChild(renameForm(c, 'connector'));
    else col.appendChild(el('h3', 'cfg-h', c.name));
    var info = el('div', 'cfg-info');
    info.appendChild(el('div', 'cfg-c-line' + (c.online ? ' ok' : ' muted'), c.online ? 'Online' : 'Offline since ' + c.offlineSince));
    info.appendChild(el('div', 'cfg-c-line muted', c.system[0].toUpperCase() + c.system.slice(1) + ' · Paired by ' + c.pairedBy + ' on ' + c.pairedOn));
    info.appendChild(el('div', 'cfg-c-line', printers.length ? 'Its printers: ' + printers.map(function (p) { return p.name; }).join(', ') + '.' : 'It has no printers yet. Add them in Printers.'));
    col.appendChild(info);
    var box = el('div', 'cfg-card');
    if (C.form && C.form.type === 'removeConn' && C.form.id === c.id) {
      var going = printers.filter(function (p) { return p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending'); });
      var q = 'Remove the printer connector "' + c.name + '" and its ' + printers.length + (printers.length === 1 ? ' printer' : ' printers') + '? If it will not run again, delete its folder on that computer, which holds their access codes.';
      var extra = going.map(function (p) { return p.job.sender ? (p.job.you ? PS.ME : p.job.sender) + '\'s print on ' + p.name + ' keeps printing, but PenguinSlicer stops following it.' : 'The print on ' + p.name + ' keeps printing, but PenguinSlicer stops following it.'; });
      box.appendChild(confirmBox(q, 'Remove', function () { removeConnector(c, printers); }, null, extra));
    } else {
      var acts = el('div', 'cfg-acts cfg-acts-first');
      acts.appendChild(link('Rename', function () { C.form = { type: 'renameConn', id: c.id, value: c.name }; C.flash = null; render(); }));
      acts.appendChild(link('Remove', function () { C.form = { type: 'removeConn', id: c.id }; C.flash = null; render(); }));
      box.appendChild(acts);
    }
    col.appendChild(box);
  }

  /* a confirmation in place of the screen's buttons */
  function confirmBox(question, verb, onYes, mh, extra) {
    var box = el('div', 'cfg-confirm');
    box.appendChild(el('p', null, question));
    (extra || []).forEach(function (t) { box.appendChild(el('p', 'hint', t)); });
    if (mh) box.appendChild(mh);
    var acts = el('div', 'acts');
    var yes = btn(verb, function () { onYes(yes); }, 'danger-outline');
    acts.appendChild(yes); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    return box;
  }
  function field(label, value, onInput, o) {
    o = o || {};
    var f = el('label', 'field'); f.appendChild(el('span', null, label));
    var i = el('input'); i.type = o.type || 'text'; i.value = value || ''; if (o.max) i.maxLength = o.max; if (o.placeholder) i.placeholder = o.placeholder;
    i.autocomplete = 'off'; i.addEventListener('input', function () { onInput(i.value, i); });
    f.appendChild(i); return f;
  }
  function selectField(label, opts, value, on) {
    var f = el('label', 'field'); f.appendChild(el('span', null, label));
    var s = el('select'); opts.forEach(function (o) { var op = el('option', null, o[1]); op.value = o[0]; if (o[0] === value) op.selected = true; s.appendChild(op); });
    s.addEventListener('change', function () { on(s.value); }); f.appendChild(s); return f;
  }

  /* ---- pairing a printer connector */
  function pairForm() {
    var fm = C.form, box = el('div', 'cfg-form card');
    box.appendChild(el('div', 'sd-title', 'Add a printer connector'));
    var s1 = el('p', 'cfg-step'); s1.appendChild(document.createTextNode('1. On a computer on the same network as the printers, start the printer connector. ')); s1.appendChild(link('How to start it.', function () {})); box.appendChild(s1);
    box.appendChild(el('p', 'cfg-step', '2. It shows a pairing code. Type it here, with a name that says where the printer connector is.'));
    var bad = el('div', 'field-bad');
    box.appendChild(field('Pairing code', fm.code, function (v) { fm.code = v; upd(); }, { max: 12 }));
    box.appendChild(field('Name', fm.name, function (v) { fm.name = v; upd(); }, { max: 40 }));
    box.appendChild(bad);
    var mh = el('div'); box.appendChild(mh);
    var acts = el('div', 'acts'), pair = btn('Pair', null, 'primary');
    acts.appendChild(pair); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    function upd() { pair.disabled = !fm.code.trim() || !fm.name.trim(); }
    upd();
    pair.addEventListener('click', function () {
      mh.innerHTML = '';
      var name = fm.name.trim();
      if (S.connectors.some(function (c) { return c.name.toLowerCase() === name.toLowerCase(); })) { mh.appendChild(msg('error', 'Another printer connector of this Onshape group is named ' + name + '.', 'Choose another name.')); return; }
      if (S.nextPair === 'wrong') { mh.appendChild(msg('error', 'No printer connector is showing that code right now.', 'Check the code and try again in a moment.')); return; }
      if (S.nextPair === 'too_many') { mh.appendChild(msg('error', 'This Onshape group already has 20 printer connectors.', 'Remove one before pairing another.')); return; }
      S.connectors.push({ id: H.uid('c'), name: name, online: true, system: 'a Linux computer', pairedBy: PS.ME, pairedOn: 'Wed Dec 16', offlineSince: null });
      PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Paired the printer connector ' + name + '.'] });
      C.form = null; C.flash = ['The printer connector "' + name + '" is paired. Add its printers next.'];
      render(); PS.renderIcon();
    });
    return box;
  }

  /* ---- adding a printer to a printer connector */
  var MODEL_OF = {
    'H2S': { model: 'H2S', nozzle: 0.6, flow: 'hf', standing: 'seen' }, 'X1 Carbon': { model: 'X1 Carbon', nozzle: 0.4, flow: 'std', standing: 'believed' },
    'P1S': { model: 'P1S', nozzle: 0.4, flow: null, standing: 'believed', flowReported: false }, 'A1': { model: 'A1', nozzle: 0.4, flow: 'std', standing: 'believed' },
    'H2D': { model: 'H2D', standing: 'two' }, 'P2S': { model: 'P2S', nozzle: 0.4, flow: 'std', standing: 'p2s' }, 'H2C': { model: 'H2C', standing: 'outside' },
    'not_known': { model: null, standing: 'not_known' }, 'disagree': { model: null, standing: 'disagree' }
  };
  function addForm(c) {
    var fm = C.form, box = el('div', 'cfg-form card');
    box.appendChild(el('div', 'sd-title', 'Add a printer to "' + c.name + '"'));
    var s = el('p', 'cfg-step'); s.appendChild(document.createTextNode('PenguinSlicer reaches a printer only when LAN Only Mode and Developer Mode are both on. ')); s.appendChild(link('What this changes on the printer', function () {})); box.appendChild(s);
    var w = el('p', 'cfg-step'); w.appendChild(link('Where to find these on the printer\'s screen', function () {})); box.appendChild(w);
    var nameBad = el('div', 'field-bad'), serialBad = el('div', 'field-bad');
    box.appendChild(field('Name', fm.name, function (v) { fm.name = v; upd(); }, { max: 40, placeholder: 'Garage H2S' })); box.appendChild(nameBad);
    box.appendChild(field('Serial number', fm.serial, function (v) { fm.serial = v; upd(); }, { max: 32 })); box.appendChild(serialBad);
    box.appendChild(field('IP address', fm.ip, function (v) { fm.ip = v; upd(); }, { max: 64 }));
    box.appendChild(field('Access code', fm.code, function (v) { fm.code = v; upd(); }, { max: 16 }));
    var mh = el('div'); box.appendChild(mh);
    var acts = el('div', 'acts'), add = btn('Add printer', null, 'primary');
    acts.appendChild(add); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    function upd() {
      var name = fm.name.trim(), taken = S.printers.some(function (p) { return p.name.toLowerCase() === name.toLowerCase(); });
      nameBad.textContent = taken ? 'Another printer of this Onshape group is named ' + name + '.' : '';
      var sOk = /^[A-Za-z0-9]{8,32}$/.test(fm.serial.trim());
      serialBad.textContent = fm.serial.trim() && !sOk ? 'A serial number has 8 to 32 letters and digits.' : '';
      add.disabled = !name || taken || !sOk || !fm.ip.trim() || !fm.code.trim();
    }
    upd();
    add.addEventListener('click', function () {
      mh.innerHTML = '';
      if (!c.online) { mh.appendChild(msg('error', 'The printer connector "' + c.name + '" is offline.', 'Start it, then press Add printer again.')); return; }
      var name = fm.name.trim(), serialEnd = fm.serial.trim().slice(-4).toUpperCase();
      var line = el('div', 'msg info adding'); line.appendChild(el('span', 'spin')); line.appendChild(document.createTextNode(' The printer connector "' + c.name + '" is connecting to the printer.'));
      var addition = { conn: c.id, node: line }; C.additions.push(addition);
      C.form = null; render();
      setTimeout(function () {
        var out = S.nextAdd, node = null;
        if (out === 'added') {
          var mk = S.addModel === 'auto' ? 'H2S' : S.addModel, m = MODEL_OF[mk];
          var dup = S.printers.filter(function (p) { return p.conn === c.id && p.serialEnd === serialEnd && p.model === m.model; })[0];
          if (dup) node = msg('error', 'The printer connector "' + c.name + '" already has this printer, as ' + dup.name + '.');
          else {
            var p = PS.makePrinter({ name: name, conn: c.id, model: m.model, nozzle: m.nozzle || 0.4, flow: m.flow === undefined ? 'std' : m.flow, serialEnd: serialEnd, standing: m.standing, flowReported: m.flowReported !== false });
            S.printers.push(p);
            PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Added the printer ' + name + ' to the printer connector ' + c.name + '.'] });
            var lines = [PS.supported(p) ? 'Everyone in ' + PS.GROUP + ' can now send to it.' : PS.unsupportedLine(p)];
            if (p.standing === 'believed') lines.push(PS.firstPrintsLine(p));
            if (PS.supported(p)) lines.push('It reports a ' + PS.nozzleWords(PS.fitted(p)) + ', now kept for it. Add its other nozzles on its screen.');
            node = msg('ok', name + ' is added.', lines);
            dupWarnings(p).forEach(function (w2) { node.appendChild(el('div', 'todo amber', w2)); });
          }
        } else if (out === 'rejected') node = msg('error', 'The printer rejected the access code.', 'Check the access code on the printer\'s screen, then press Add printer again.');
        else if (out === 'timeout') node = msg('error', 'The printer connector "' + c.name + '" did not finish adding ' + name + ' within 10 minutes.', 'Press Add printer again.');
        else if (out === 'silent') node = msg('error', 'Nothing answered at that IP address within 15 seconds.', 'Check the IP address on the printer\'s screen, and that the printer is on.');
        else if (out === 'other_serial') node = msg('error', 'The printer at that IP address has another serial number.', 'Check the serial number and the IP address on the printer\'s screen.');
        else if (out === 'not_accepting') node = msg('error', 'The printer answered, but the printer connector could not connect to it.', 'Check that LAN Only Mode and Developer Mode are on.');
        else if (out === 'removed') node = msg('error', 'Sam Rivera removed ' + name + ' before it was added.', 'Add it again to send to it.');
        addition.node = node;
        if (out !== 'added') { /* the fields keep what was typed: Add printer again reopens them */
          var again = btn('Add printer again', function () { C.additions.splice(C.additions.indexOf(addition), 1); C.form = fm; fm.type = 'add'; render(); });
          var a = el('div', 'acts'); a.appendChild(again); node.appendChild(a);
        } else {
          var x = el('button', 'n-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.addEventListener('click', function () { C.additions.splice(C.additions.indexOf(addition), 1); render(); });
          node.classList.add('closable'); node.appendChild(x);
        }
        PS.cfgRender(); PS.renderIcon();
      }, 1400);
    });
    return box;
  }

  /* ---- rename, change the access code or the IP address */
  function renameForm(item, kind) {
    var fm = C.form, box = el('div', 'cfg-inline');
    var bad = el('div', 'field-bad');
    var f = field('Name', fm.value, function (v) { fm.value = v; upd(); }, { max: 40 });
    box.appendChild(f); box.appendChild(bad);
    var acts = el('div', 'acts'), save = btn('Save', null, 'primary');
    acts.appendChild(save); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    function upd() {
      var v = fm.value.trim(), list = kind === 'printer' ? S.printers : S.connectors;
      var taken = list.some(function (x) { return x !== item && x.name.toLowerCase() === v.toLowerCase(); });
      bad.textContent = taken ? (kind === 'printer' ? 'Another printer of this Onshape group is named ' + v + '.' : 'Another printer connector of this Onshape group is named ' + v + '.') : !v ? 'A name has 1 to 40 characters.' : '';
      save.disabled = taken || !v || v === item.name;
    }
    upd();
    save.addEventListener('click', function () {
      var old = item.name; item.name = fm.value.trim();
      var line = kind === 'printer' ? 'Renamed the printer ' + old + ' to ' + item.name + '.' : 'Renamed the printer connector ' + old + ' to ' + item.name + '.';
      PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: [line] });
      C.form = null; C.flash = [line]; render(); PS.renderIcon();
    });
    setTimeout(function () { var i = f.querySelector('input'); if (i) i.focus(); }, 0);
    return box;
  }
  function changeForm(p, type) {
    var fm = C.form, box = el('div', 'cfg-inline'), c = PS.connectorOf(p);
    var word = type === 'code' ? 'access code' : 'IP address';
    box.appendChild(field(type === 'code' ? 'New access code' : 'New IP address', fm.value, function (v) { fm.value = v; ch.disabled = !v.trim(); }, { max: 64 }));
    box.appendChild(el('p', 'hint', type === 'code' ? 'The access code is on the printer\'s screen under Settings, then LAN Only.' : 'The IP address is on the printer\'s screen under Settings, then LAN Only.'));
    var acts = el('div', 'acts'), ch = btn('Change', null, 'primary'); ch.disabled = true;
    acts.appendChild(ch); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    ch.addEventListener('click', function () {
      C.form = null;
      if (!c.online) { C.results[p.id] = [{ text: 'The printer connector is offline. PenguinSlicer will keep trying to send the new ' + word + ' for 10 minutes. Start the printer connector on its computer to send it sooner.' }]; render(); return; }
      C.results[p.id] = [{ text: 'Sending the new ' + word + ' to the printer connector.' }]; render();
      setTimeout(function () {
        C.results[p.id] = [{ text: type === 'code' ? 'The printer accepted the new access code.' : 'The printer is connected at the new IP address.' }];
        PS.cfgRender();
      }, 1200);
    });
    return box;
  }

  /* ---- removing */
  function removePrinter(p) {
    var c = PS.connectorOf(p);
    S.printers = S.printers.filter(function (x) { return x !== p; });
    PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: ['Removed the printer ' + p.name + ' from the printer connector ' + c.name + '.'] });
    afterPrinterGone(p, PS.ME);
    go('printers'); C.flash = ['Removed the printer ' + p.name + '.']; render(); PS.renderIcon();
  }
  function removeConnector(c, printers) {
    S.printers = S.printers.filter(function (x) { return x.conn !== c.id; });
    S.connectors = S.connectors.filter(function (x) { return x !== c; });
    var lines = ['Removed the printer connector ' + c.name + '.'].concat(printers.map(function (p) { return 'Removed the printer ' + p.name + '.'; }));
    PS.addEntry({ kind: 'printers', who: PS.ME, day: null, time: nowTime(), lines: lines });
    printers.forEach(function (p) { afterPrinterGone(p, PS.ME); });
    go('printers'); C.flash = ['Removed the printer connector "' + c.name + '" and its ' + printers.length + (printers.length === 1 ? ' printer.' : ' printers.')];
    render(); PS.renderIcon();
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

  /* ---- printer types for download */
  function addDownloadForm(cfg) {
    var fm = C.form, box = el('div', 'cfg-form card');
    box.appendChild(el('div', 'sd-title', 'Add a printer type for download'));
    function menu(label, opts, value, on) { return selectField(label, opts, value, function (v) { on(v); render(); }); }
    box.appendChild(menu('Model', PS.DOWNLOAD_MODELS.map(function (m) { return [m, 'Bambu Lab ' + m]; }), fm.model, function (v) { fm.model = v; }));
    box.appendChild(menu('Nozzle', [['0.2', '0.2 mm'], ['0.4', '0.4 mm'], ['0.6', '0.6 mm'], ['0.8', '0.8 mm']], fm.nozzle, function (v) { fm.nozzle = v; }));
    var both = PS.MODELS[fm.model].flows && fm.nozzle !== '0.2';
    if (both) box.appendChild(menu('Flow', [['std', 'Standard'], ['hf', 'High Flow']], fm.flow, function (v) { fm.flow = v; }));
    var key = PS.pkey(fm.model, parseFloat(fm.nozzle), both ? fm.flow : 'std');
    var had = cfg.downloads.some(function (d) { return d.key === key; });
    if (had) box.appendChild(el('div', 'field-bad', PS.pname(key) + ' is already under For download.'));
    var mh = el('div'); box.appendChild(mh);
    var acts = el('div', 'acts'), add = btn('Add', null, 'primary'); add.disabled = had;
    acts.appendChild(add); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    add.addEventListener('click', function () {
      PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: add, section: 'Printers', itemName: PS.pname(key), lines: ['Added ' + PS.pname(key) + ' under For download.'],
        op: function () { return { fn: function (cf) { cf.downloads.push({ key: key }); } }; } });
    });
    return box;
  }

  /* ================================================================ Filaments */
  function hasHF() { return PS.groupProfiles().some(function (k) { return PS.pparts(k).flow === 'hf'; }); }
  function filamentLines(f) {
    var out = [], c = PS.catalogByName[f.catalog];
    if (f.lost) out.push(['amber', 'PenguinSlicer can no longer slice with this filament. Add another filament and remove this one.']);
    else if (f.noLonger) out.push(['', 'No longer offered. It still slices.']);
    else if (c && !c.hf && hasHF()) out.push(['', 'Standard nozzle values on a High Flow nozzle.']);
    return out;
  }
  function renderFilaments(col) {
    var cfg = PS.config(), ul = el('ul', 'cfg-list');
    cfg.filaments.forEach(function (f) {
      var li = el('li'), b = el('button', 'cfg-row'); b.type = 'button';
      var sw = el('span', 'cfg-swatch'); sw.style.background = f.colour; b.appendChild(sw);
      var t = el('span', 'cfg-row-text'), nl = el('span', 'cfg-row-name', f.name); t.appendChild(nl);
      t.appendChild(el('span', 'cfg-row-sum', f.catalog));
      filamentLines(f).forEach(function (l) { t.appendChild(el('span', 'cfg-row-line ' + l[0], l[1])); });
      b.appendChild(t); b.appendChild(chevron());
      b.addEventListener('click', function () { C.flash = null; go('filaments', { type: 'filament', id: f.id }); });
      li.appendChild(b); ul.appendChild(li);
    });
    col.appendChild(ul);
    var a = el('div', 'cfg-acts'); var ab = btn('Add a filament', function () { C.flash = null; go('filaments', { type: 'add', ticked: {}, q: '', brand: '', material: '', printer: 'yours' }); });
    ab.disabled = cfg.filaments.length >= 20; ab.title = cfg.filaments.length >= 20 ? 'The configuration holds at most 20 filaments.' : '';
    a.appendChild(ab); col.appendChild(a);
  }
  function ordinal(n) { return n + (n === 1 ? 'st' : n === 2 ? 'nd' : n === 3 ? 'rd' : 'th'); }
  function renderFilament(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, C.sub.id);
    if (!f) { go('filaments'); return; }
    var idx = cfg.filaments.indexOf(f), st = C.sub.edit = C.sub.edit || { name: f.name, colour: f.colour, place: idx };
    col.appendChild(el('h3', 'cfg-h', f.name));
    col.appendChild(el('p', 'hint', f.catalog));
    filamentLines(f).forEach(function (l) { col.appendChild(el('p', 'hint ' + l[0], l[1])); });
    var bad = el('div', 'field-bad');
    col.appendChild(field('Name', st.name, function (v) { st.name = v; upd(); }, { max: 40 }));
    col.appendChild(bad);
    var cf = el('label', 'field'); cf.appendChild(el('span', null, 'Colour')); var ci = el('input', 'colour-input'); ci.type = 'color'; ci.value = st.colour;
    ci.addEventListener('input', function () { st.colour = ci.value; upd(); }); cf.appendChild(ci); col.appendChild(cf);
    var pf = el('label', 'field'); pf.appendChild(el('span', null, 'Place in the Filament menu')); var ps = el('select');
    cfg.filaments.forEach(function (x, i) { var o = el('option', null, ordinal(i + 1)); o.value = i; if (i === st.place) o.selected = true; ps.appendChild(o); });
    ps.addEventListener('change', function () { st.place = parseInt(ps.value, 10); upd(); }); pf.appendChild(ps); col.appendChild(pf);
    var pr = el('div', 'field'); pr.appendChild(el('span', null, 'Its profiles'));
    var pl = el('div'); pl.appendChild(document.createTextNode(f.profiles.map(function (p) { return p.name; }).join(', ') + '. ')); pl.appendChild(link('Change its profiles in Profiles', function () { guarded(function () { go('profiles'); }); })); pr.appendChild(pl); col.appendChild(pr);
    var mh = el('div'); col.appendChild(mh);
    var acts = el('div', 'acts cfg-buttons'), save = btn('Save', null, 'primary');
    var rm = btn('Remove this filament', function () {
      acts.hidden = true;
      var q = confirmBox('Remove ' + f.name + ' and its ' + (f.profiles.length === 1 ? 'profile ' : 'profiles ') + listWords(f.profiles.map(function (p) { return p.name; })) + '? Everyone in ' + PS.GROUP + ' loses them.', 'Remove', function (b) {
        PS.saveFlow({ msgHost: mh2, buttons: b.parentNode, saveBtn: b, section: 'Filaments', itemName: f.name, lines: ['Removed the filament ' + f.name + '.'],
          op: function () { var id = f.id; return { fn: function (cf2) { cf2.filaments = cf2.filaments.filter(function (x) { return x.id !== id; }); } }; },
          done: function () { go('filaments'); C.flash = ['Removed the filament ' + f.name + '.']; render(); } });
      }, null);
      var mh2 = el('div'); q.insertBefore(mh2, q.lastChild);
      q.querySelector('.acts .btn:last-child').onclick = function () { q.remove(); acts.hidden = false; };
      col.appendChild(q);
    }, 'danger-outline');
    if (cfg.filaments.length === 1) { rm.disabled = true; }
    acts.appendChild(save); acts.appendChild(rm); col.appendChild(acts);
    if (cfg.filaments.length === 1) col.appendChild(el('p', 'hint', 'The configuration needs at least one filament.'));
    function upd() {
      var v = st.name.trim(), taken = cfg.filaments.some(function (x) { return x !== f && x.name.toLowerCase() === v.toLowerCase(); });
      bad.textContent = taken ? 'Another filament is already named ' + v + '.' : (!v || v.length > 40) ? 'A name has 1 to 40 characters.' : '';
      var changed = v !== f.name || st.colour !== f.colour || st.place !== idx;
      save.disabled = taken || !v || !changed;
      C.dirty = changed ? { name: f.name } : null;
    }
    upd();
    save.addEventListener('click', function () {
      var lines = [], v = st.name.trim(), id = f.id, colour = st.colour, place = st.place;
      if (v !== f.name) lines.push('Renamed the filament ' + f.name + ' to ' + v + '.');
      if (colour !== f.colour) lines.push('Changed the colour of ' + v + '.');
      if (place !== idx) lines.push('Moved ' + v + ' to ' + ordinal(place + 1) + ' in the Filament menu.');
      PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: save, section: 'Filaments', itemName: f.name, lines: lines,
        removeOp: function () { S.ops.push({ fn: function (cf2) { cf2.filaments = cf2.filaments.filter(function (x) { return x.id !== id; }); } }); },
        op: function () { return { fn: function (cf2) { var x = PS.findFilament(cf2, id); if (!x) return; x.name = v; x.colour = colour; var i = cf2.filaments.indexOf(x); cf2.filaments.splice(i, 1); cf2.filaments.splice(Math.min(place, cf2.filaments.length), 0, x); } }; },
        done: function () { go('filaments'); C.flash = lines; render(); } });
    });
  }
  function listWords(a) { return a.length <= 1 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }

  /* ---- Add a filament: the search of the catalog filaments */
  function renderSearch(col) {
    var cfg = PS.config(), sb = C.sub, keys = PS.groupProfiles(cfg), models = PS.groupModels();
    var noPrinter = !models.length && !cfg.downloads.filter(function (d) { return !d.lost; }).length;
    var brands = [], materials = [];
    PS.CATALOG.forEach(function (c) { if (brands.indexOf(c.brand) < 0) brands.push(c.brand); if (materials.indexOf(c.material) < 0) materials.push(c.material); });
    materials.sort();
    col.appendChild(el('h3', 'cfg-h', 'Add a filament'));
    var count = el('p', 'cfg-count'); col.appendChild(count);
    var q = el('input', 'cfg-search'); q.type = 'search'; q.placeholder = 'Search by name, brand or material'; q.value = sb.q; q.setAttribute('aria-label', 'Search by name, brand or material');
    col.appendChild(q);
    var menus = el('div', 'cfg-menus');
    function menu(label, opts, val, on) { return selectField(label, opts, val, function (v) { on(v); draw(); }); }
    /* the printer menu names the models: the nozzle now follows the profile, not the printer */
    var scopes = models.map(function (m) { return [m, 'Bambu Lab ' + m]; });
    cfg.downloads.filter(function (d) { return !d.lost; }).forEach(function (d) { var m = PS.pparts(d.key).model; if (!scopes.some(function (s) { return s[0] === m; })) scopes.push([m, 'Bambu Lab ' + m]); });
    menus.appendChild(menu('Brand', [['', 'All brands']].concat(brands.map(function (b) { return [b, b]; })), sb.brand, function (v) { sb.brand = v; }));
    menus.appendChild(menu('Material', [['', 'All materials']].concat(materials.map(function (m) { return [m, m]; })), sb.material, function (v) { sb.material = v; }));
    menus.appendChild(menu('Printer', [['yours', 'Your printers']].concat(scopes).concat([['all', 'All printers']]), sb.printer, function (v) { sb.printer = v; }));
    col.appendChild(menus);
    var list = el('ul', 'cfg-results'); col.appendChild(list);
    var mh = el('div'); col.appendChild(mh);
    var acts = el('div', 'acts cfg-buttons sticky'), add = btn('Add', null, 'primary');
    acts.appendChild(add); acts.appendChild(btn('Cancel', function () { go('filaments'); })); col.appendChild(acts);
    q.addEventListener('input', function () { sb.q = q.value; draw(); });
    var yours = scopes.map(function (s) { return s[0]; }); if (!yours.length) yours = [PS.pparts(keys[0]).model];
    function draw() {
      list.innerHTML = '';
      var scope = sb.printer === 'all' ? null : sb.printer === 'yours' ? yours : [sb.printer];
      var base = PS.CATALOG.filter(function (c) { return !scope || scope.some(function (m) { return c.fits.indexOf(m) >= 0; }); });
      var words = sb.q.toLowerCase().split(/\s+/).filter(Boolean);
      var shown = base.filter(function (c) {
        if (sb.brand && c.brand !== sb.brand) return false;
        if (sb.material && c.material !== sb.material) return false;
        var hay = (c.name + ' ' + c.brand + ' ' + c.material).toLowerCase();
        return words.every(function (w) { return hay.indexOf(w) >= 0; });
      });
      var head = sb.printer === 'all' ? base.length + ' filaments.' : (sb.printer === 'yours' && !noPrinter) ? base.length + ' filaments fit your printers.' : base.length + ' filaments fit a Bambu Lab ' + scope[0] + '.';
      count.textContent = head + (shown.length < base.length ? ' ' + shown.length + ' shown.' : '');
      if (!shown.length) list.appendChild(el('li', 'cfg-none hint', 'No filament matches. Change the search or the menus.'));
      shown.forEach(function (c) {
        var li = el('li', 'cfg-result'), l = el('label');
        var cb = el('input'); cb.type = 'checkbox'; cb.checked = !!sb.ticked[c.name];
        cb.addEventListener('change', function () { if (cb.checked) sb.ticked[c.name] = true; else delete sb.ticked[c.name]; upd(); });
        l.appendChild(cb);
        var t = el('span', 'cfg-r-text'); t.appendChild(el('span', 'cfg-r-name', c.name)); t.appendChild(el('span', 'cfg-r-sub', c.brand + ' · ' + c.material));
        var inUse = cfg.filaments.filter(function (f) { return f.catalog === c.name; });
        if (inUse.length) t.appendChild(el('span', 'cfg-r-line', 'In use as ' + listWords(inUse.map(function (f) { return f.name; }))));
        var notFor = yours.filter(function (m) { return c.fits.indexOf(m) < 0; });
        if (notFor.length === yours.length && sb.printer === 'all') t.appendChild(el('span', 'cfg-r-line amber', 'Not for your printers.'));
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
    function upd() { add.disabled = !Object.keys(sb.ticked).length; }
    draw();
    add.addEventListener('click', function () {
      var names = Object.keys(sb.ticked), nozzle = PS.newProfileNozzle();
      var lines = names.map(function (n) { return 'Added the filament ' + n + '.'; });
      PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: add, section: 'Filaments', itemName: 'Filaments', lines: lines,
        op: function () { return { fn: function (cf) { names.forEach(function (n) { if (cf.filaments.length >= 20) return; var id = 'g-' + n.replace(/\W+/g, '').slice(0, 6).toLowerCase(); cf.filaments.push({ id: id, name: n, catalog: n, colour: '#9aa0a6', profiles: [{ id: id + '-std', name: 'Standard', purpose: n + ' as Orca ships it', nozzle: H.clone(nozzle), changes: {}, fchanges: {}, processes: {} }] }); }); } }; },
        done: function () { go('filaments'); C.flash = lines; render(); } });
    });
  }

  /* ================================================================ Profiles */
  function nozzleLine(p) { return 'For a ' + PS.nozzleWords(p.nozzle) + (p.nozzle.name ? ', the one named ' + p.nozzle.name : ''); }
  function renderProfiles(col) {
    var cfg = PS.config();
    cfg.filaments.forEach(function (f) {
      col.appendChild(el('h3', 'cfg-h', f.name));
      var ul = el('ul', 'cfg-list');
      f.profiles.forEach(function (p) {
        var li = el('li'), b = el('button', 'cfg-row'); b.type = 'button';
        var t = el('span', 'cfg-row-text'); t.appendChild(el('span', 'cfg-row-name', p.name)); t.appendChild(el('span', 'cfg-row-sum', p.purpose));
        t.appendChild(el('span', 'cfg-row-line', nozzleLine(p)));
        if (p.lost) t.appendChild(el('span', 'cfg-row-line amber', p.name + ' holds ' + p.lost.label + ', a setting PenguinSlicer no longer has.'));
        b.appendChild(t); b.appendChild(chevron());
        b.addEventListener('click', function () { C.flash = null; go('profiles', { type: 'profile', fid: f.id, pid: p.id }); });
        li.appendChild(b); ul.appendChild(li);
      });
      col.appendChild(ul);
    });
    col.appendChild(el('p', 'hint cfg-foot-line', 'A new profile is made in advanced settings, with Save as profile.'));
  }
  function changeText(k, v) { var s = PS.SETTING[k]; return s.label + ' ' + PS.fmt(v, s) + (s.filament ? ' (filament)' : ''); }
  /* the names of the kept nozzles of a size and flow, across the Onshape group's printers */
  function keptNames(size, flow) {
    var out = [];
    PS.supportedPrinters().forEach(function (p) { p.kept.forEach(function (k) { if (k.name && PS.sameNozzle(k, { size: size, flow: flow }) && out.indexOf(k.name) < 0) out.push(k.name); }); });
    return out;
  }
  function renderProfile(col) {
    var cfg = PS.config(), f = PS.findFilament(cfg, C.sub.fid), p = f && PS.findProfile(cfg, f.id, C.sub.pid);
    if (!p) { go('profiles'); return; }
    var keys = PS.profileKeys(p, cfg), flows = [];
    PS.groupProfiles(cfg).forEach(function (k) { var fl = PS.pparts(k).flow; if (flows.indexOf(fl) < 0) flows.push(fl); });
    flows.sort();
    col.appendChild(el('h3', 'cfg-h', p.name + ' of ' + f.name));
    var mh = el('div', 'cfg-msgs'); col.appendChild(mh);
    var dirty = {};
    function setDirty(k, on) { if (on) dirty[k] = 1; else delete dirty[k]; C.dirty = Object.keys(dirty).length ? { name: p.name } : null; }
    function saveRow(row, lines, check, opFn) {
      var acts = el('div', 'acts'), s = btn('Save', null, 'primary'); s.disabled = true; acts.appendChild(s); row.appendChild(acts);
      s.addEventListener('click', function () {
        PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: s, check: check, section: 'Profiles', itemName: p.name, lines: lines(),
          removeOp: function () { var fid = f.id, pid = p.id; S.ops.push({ fn: function (cf) { var x = PS.findFilament(cf, fid); if (x) x.profiles = x.profiles.filter(function (y) { return y.id !== pid; }); } }); },
          op: function () { return { fn: opFn() }; }, done: function () { C.flash = lines(); C.sub = { type: 'profile', fid: f.id, pid: p.id }; C.dirty = null; render(); } });
      });
      return s;
    }
    /* name and purpose */
    var nm = { name: p.name, purpose: p.purpose };
    var r1 = el('div', 'cfg-field-row'), bad = el('div', 'field-bad');
    r1.appendChild(field('Name', nm.name, function (v) { nm.name = v; u1(); }, { max: 40 })); r1.appendChild(bad);
    var s1 = saveRow(r1, function () { return ['Renamed the profile ' + p.name + ' of ' + f.name + ' to ' + nm.name.trim() + '.']; }, false, function () { var fid = f.id, pid = p.id, v = nm.name.trim(); return function (cf) { var x = PS.findProfile(cf, fid, pid); if (x) x.name = v; }; });
    function u1() { var v = nm.name.trim(), taken = f.profiles.some(function (x) { return x !== p && x.name.toLowerCase() === v.toLowerCase(); }); bad.textContent = taken ? f.name + ' already has a profile named ' + v + '. Choose another name.' : !v ? 'A name has 1 to 40 characters.' : ''; s1.disabled = taken || !v || v === p.name; setDirty('name', v !== p.name); }
    col.appendChild(r1);
    var r2 = el('div', 'cfg-field-row');
    r2.appendChild(field('What it is for', nm.purpose, function (v) { nm.purpose = v; s2.disabled = !v.trim() || v === p.purpose; setDirty('purpose', v !== p.purpose); }, { max: 120 }));
    var s2 = saveRow(r2, function () { return ['Changed what ' + p.name + ' of ' + f.name + ' is for.']; }, false, function () { var fid = f.id, pid = p.id, v = nm.purpose.trim(); return function (cf) { var x = PS.findProfile(cf, fid, pid); if (x) x.purpose = v; }; });
    col.appendChild(r2);
    /* the nozzle it is made for: the print follows it, on any printer */
    var nzv = { size: String(p.nozzle.size), flow: PS.normFlow(p.nozzle.size, p.nozzle.flow), name: p.nozzle.name || '' };
    var r3 = el('div', 'cfg-flow-row cfg-nozzle-row'); r3.appendChild(el('div', 'cfg-flow-name', 'Nozzle'));
    var nzGrid = el('div', 'cfg-nz-grid'); r3.appendChild(nzGrid);
    var nzNote = el('p', 'hint', 'The print follows this nozzle on every printer. At Send, PenguinSlicer checks it against the nozzle the printer reports.');
    var s3;
    function drawNozzle() {
      nzGrid.innerHTML = '';
      nzGrid.appendChild(selectField('Size', PS.NOZZLE_SIZES.map(function (s) { return [String(s), s + ' mm']; }), nzv.size, function (v) { nzv.size = v; if (v === '0.2') nzv.flow = 'std'; nzv.name = ''; drawNozzle(); u3(); }));
      if (nzv.size !== '0.2') nzGrid.appendChild(selectField('Flow', [['std', 'Standard'], ['hf', 'High Flow']], nzv.flow, function (v) { nzv.flow = v; nzv.name = ''; drawNozzle(); u3(); }));
      var names = keptNames(parseFloat(nzv.size), nzv.flow);
      if (nzv.name && names.indexOf(nzv.name) < 0) names.push(nzv.name);
      nzGrid.appendChild(selectField('Kept nozzle', [['', names.length ? 'Any of this size and flow' : 'No name']].concat(names.map(function (n) { return [n, n]; })), nzv.name, function (v) { nzv.name = v; u3(); }));
    }
    drawNozzle();
    r3.appendChild(nzNote);
    s3 = saveRow(r3, function () { var n = { size: parseFloat(nzv.size), flow: nzv.flow, name: nzv.name || null }; return ['Changed the nozzle of ' + p.name + ' of ' + f.name + ' to a ' + PS.nozzleNamed(n) + '.']; }, false, function () {
      var fid = f.id, pid = p.id, n = { size: parseFloat(nzv.size), flow: nzv.flow, name: nzv.name || null }; return function (cf) { var x = PS.findProfile(cf, fid, pid); if (x) x.nozzle = n; };
    });
    function u3() { var ch = nzv.size !== String(p.nozzle.size) || nzv.flow !== PS.normFlow(p.nozzle.size, p.nozzle.flow) || (nzv.name || null) !== (p.nozzle.name || null); s3.disabled = !ch; setDirty('nozzle', ch); }
    u3();
    col.appendChild(r3);
    /* what it changes */
    var wc = el('div', 'field'); wc.appendChild(el('span', null, 'What it changes'));
    var plain = Object.keys(p.changes).map(function (k) { return changeText(k, p.changes[k]); })
      .concat(Object.keys(p.fchanges).map(function (k) { return typeof p.fchanges[k] !== 'object' ? changeText(k, p.fchanges[k]) : PS.SETTING[k].label + ' (filament)'; }));
    wc.appendChild(el('div', 'cfg-changes', plain.length ? plain.join(' · ') : 'Nothing.'));
    col.appendChild(wc);
    Object.keys(p.fchanges).filter(function (k) { return p.fchanges[k] && typeof p.fchanges[k] === 'object'; }).forEach(function (k) {
      var s = PS.SETTING[k], v = p.fchanges[k], vals = { std: v.std != null ? String(v.std) : '', hf: v.hf != null ? String(v.hf) : '' };
      var row = el('div', 'cfg-flow-row'); row.appendChild(el('div', 'cfg-flow-name', s.label + ' (filament)'));
      var grid = el('div', 'cfg-flow-grid'), notes = el('div');
      flows.forEach(function (fl) {
        var lab = el('label', 'cfg-flow-field'); lab.appendChild(el('span', null, fl === 'hf' ? 'High Flow nozzle' : 'Standard nozzle'));
        var i = el('input', 'num-text'); i.type = 'text'; i.value = vals[fl]; i.placeholder = f.catalog + '\'s'; i.inputMode = 'decimal';
        i.addEventListener('input', function () { vals[fl] = i.value; check(); });
        lab.appendChild(i); lab.appendChild(el('span', 'unit', s.unit)); grid.appendChild(lab);
      });
      row.appendChild(grid); row.appendChild(notes);
      var sv = saveRow(row, function () { return ['Changed the settings of ' + p.name + '.']; }, true, function () {
        var fid = f.id, pid = p.id, nv = {}; flows.forEach(function (fl) { if (vals[fl] !== '') nv[fl] = parseFloat(vals[fl]); });
        return function (cf) { var x = PS.findProfile(cf, fid, pid); if (!x) return; var o = {}; if (x.fchanges[k] && typeof x.fchanges[k] === 'object') o = x.fchanges[k]; ['std', 'hf'].forEach(function (fl) { if (flows.indexOf(fl) >= 0) { if (nv[fl] != null) o[fl] = nv[fl]; else delete o[fl]; } }); x.fchanges[k] = o; };
      });
      function check() {
        notes.innerHTML = ''; var ok = true, changed = false;
        flows.forEach(function (fl) {
          var t = vals[fl].trim(); if (t !== (v[fl] != null ? String(v[fl]) : '')) changed = true;
          if (!t) return;
          var x = parseFloat(t);
          if (!/^-?\d+(\.\d+)?$/.test(t)) { notes.appendChild(el('div', 'field-bad', s.label + ' is a number, such as ' + s.base + '.')); ok = false; return; }
          if (s.ceiling && x > s.ceiling) { notes.appendChild(el('div', 'field-bad', s.label + ' must be at most ' + s.ceiling + ', not ' + t + '.')); ok = false; return; }
          var range = p.alsoSet ? [220, 240] : PS.RANGE[f.catalog];
          if (k === 'nozzle_temperature' && range && (x < range[0] || x > range[1])) notes.appendChild(el('div', 'hint amber', x + ' °C is outside the ' + range[0] + ' to ' + range[1] + ' °C that ' + f.catalog + ' recommends.'));
        });
        sv.disabled = !ok || !changed; setDirty(k, changed);
      }
      check();
      col.appendChild(row);
    });
    if (p.lost) {
      var lr = el('div', 'cfg-lost');
      lr.appendChild(el('span', null, p.lost.label + ' ' + p.lost.value + ' (filament): a setting PenguinSlicer no longer has. '));
      var dropActs = el('span', 'acts-inline'); var db = btn('Drop this setting', function () {
        PS.saveFlow({ msgHost: mh, buttons: dropActs, saveBtn: db, section: 'Profiles', itemName: p.name, lines: ['Changed the settings of ' + p.name + '.'],
          op: function () { var fid = f.id, pid = p.id; return { fn: function (cf) { var x = PS.findProfile(cf, fid, pid); if (x) delete x.lost; } }; },
          done: function () { C.flash = ['Changed the settings of ' + p.name + '.']; render(); } });
      });
      dropActs.appendChild(db); lr.appendChild(dropActs);
      col.appendChild(lr);
    }
    if (p.alsoSet) { var as = el('div', 'field'); as.appendChild(el('span', null, 'Also set by ' + p.name)); as.appendChild(el('div', 'cfg-changes', p.alsoSet.map(function (a) { return a[0] + ' ' + a[1]; }).join(' · '))); col.appendChild(as); }
    /* print settings, one line per printer type: each model of the Onshape group's printers with this profile's nozzle */
    var psf = el('div', 'field'); psf.appendChild(el('span', null, 'Print settings')); col.appendChild(psf);
    keys.forEach(function (k) {
      var printers = PS.printersOfProfile(k), download = PS.config().downloads.some(function (d) { return d.key === k; });
      var label = PS.pname(k) + (printers.length ? ' · ' + printers.map(function (x) { return x.name; }).join(', ') : download ? ' · For download' : '');
      var row = el('div', 'cfg-proc-row'); row.appendChild(el('div', 'cfg-proc-name', label));
      var kp = PS.pparts(k);
      if (kp.flow === 'hf' && PS.MODELS[kp.model] && !PS.MODELS[kp.model].flows) { row.appendChild(el('div', 'hint', 'PenguinSlicer cannot slice for a Bambu Lab ' + kp.model + ' with a High Flow nozzle.')); col.appendChild(row); return; }
      if (!PS.fits(f.catalog, k)) { row.appendChild(el('div', 'hint', f.catalog + ' cannot be printed on ' + PS.pwith(k) + '.')); col.appendChild(row); return; }
      var auto = PS.processFor({ processes: Object.keys(p.processes).filter(function (x) { return x !== k; }).reduce(function (o, x) { o[x] = p.processes[x]; return o; }, {}) }, k).name;
      var sel = el('select'); var o0 = el('option', null, 'Automatic: ' + auto); o0.value = ''; sel.appendChild(o0);
      PS.PROCESSES[String(PS.pparts(k).nozzle)].forEach(function (n) { var o = el('option', null, n); o.value = n; if (p.processes[k] === n) o.selected = true; sel.appendChild(o); });
      row.appendChild(sel);
      var note = el('div', 'hint'); row.appendChild(note);
      function slowNote() { note.textContent = PS.pparts(k).flow === 'hf' && PS.SLOWED_ON_HF[sel.value || auto] ? 'Prints at the standard nozzle\'s speeds on a High Flow nozzle.' : ''; }
      slowNote();
      var sv = saveRow(row, function () { return ['Changed the print settings of ' + p.name + ' for ' + PS.pname(k) + '.']; }, true, function () {
        var fid = f.id, pid = p.id, v = sel.value; return function (cf) { var x = PS.findProfile(cf, fid, pid); if (!x) return; if (v) x.processes[k] = v; else delete x.processes[k]; };
      });
      sel.addEventListener('change', function () { var ch = (sel.value || null) !== (p.processes[k] || null); sv.disabled = !ch; setDirty('proc' + k, ch); slowNote(); });
      col.appendChild(row);
    });
    /* remove */
    var rmActs = el('div', 'acts cfg-buttons');
    var rm = btn('Remove this profile', function () {
      rmActs.hidden = true;
      var mh2 = el('div');
      var q = confirmBox('Remove ' + p.name + ' from ' + f.name + '? Parts set to print with it change to ' + f.profiles.filter(function (x) { return x !== p; })[0].name + ', the first profile of ' + f.name + '.', 'Remove', function (b) {
        PS.saveFlow({ msgHost: mh2, buttons: b.parentNode, saveBtn: b, section: 'Profiles', itemName: p.name, lines: ['Removed the profile ' + p.name + ' of ' + f.name + '.'],
          op: function () { var fid = f.id, pid = p.id; return { fn: function (cf) { var x = PS.findFilament(cf, fid); if (x) x.profiles = x.profiles.filter(function (y) { return y.id !== pid; }); } }; },
          done: function () { go('profiles'); C.flash = ['Removed the profile ' + p.name + ' of ' + f.name + '.']; render(); } });
      });
      q.insertBefore(mh2, q.lastChild);
      q.querySelector('.acts .btn:last-child').onclick = function () { q.remove(); rmActs.hidden = false; };
      col.appendChild(q);
    }, 'danger-outline');
    if (f.profiles.length === 1) { rm.disabled = true; rm.title = f.name + ' needs at least one profile.'; }
    rmActs.appendChild(rm); col.appendChild(rmActs);
  }

  /* ================================================================ Uploaded files */
  function renderFiles(col) {
    var cfg = PS.config(), v = { units: cfg.units };
    var f = el('label', 'field'); f.appendChild(el('span', null, 'Units'));
    var s = el('select'); [['mm', 'Millimetres'], ['in', 'Inches']].forEach(function (o) { var op = el('option', null, o[1]); op.value = o[0]; if (o[0] === cfg.units) op.selected = true; s.appendChild(op); });
    f.appendChild(s); col.appendChild(f);
    col.appendChild(el('p', 'hint', cfg.units === 'in' ? 'Uploaded files are read in inches.' : 'Uploaded files are read in millimetres.'));
    var mh = el('div'); col.appendChild(mh);
    var acts = el('div', 'acts cfg-buttons'), save = btn('Save', null, 'primary'); save.disabled = true; acts.appendChild(save); col.appendChild(acts);
    s.addEventListener('change', function () { v.units = s.value; save.disabled = v.units === cfg.units; C.dirty = v.units !== cfg.units ? { name: 'the units of uploaded files' } : null; });
    save.addEventListener('click', function () {
      var u = v.units, line = 'Changed the units of uploaded files to ' + (u === 'in' ? 'inches' : 'millimetres') + '.';
      PS.saveFlow({ msgHost: mh, buttons: acts, saveBtn: save, section: 'Uploaded files', itemName: 'the units of uploaded files', lines: [line],
        op: function () { return { fn: function (cf) { cf.units = u; } }; }, done: function () { go('files'); C.flash = [line]; render(); } });
    });
  }

  /* ================================================================ History */
  function visibleHistory() {
    var firstGroup = -1;
    for (var i = S.history.length - 1; i >= 0; i--) if (S.history[i].kind !== 'default') { firstGroup = i; break; }
    return S.history.filter(function (e, i) { return e.kind !== 'default' || (firstGroup >= 0 && i < firstGroup); });
  }
  function renderHistory(col) {
    var list = visibleHistory();
    if (!list.length) { col.appendChild(el('p', 'cfg-empty', 'No changes yet.')); return; }
    var newestSave = list.filter(function (e) { return e.kind === 'save'; })[0];
    var ul = el('ul', 'cfg-history');
    list.forEach(function (e) {
      var li = el('li', 'cfg-entry');
      var head = el('div', 'cfg-e-head');
      head.appendChild(document.createTextNode(e.who + ' · ' + (e.kind === 'default' ? e.day : PS.when(e))));
      if (e.kind === 'save' && e !== newestSave) { head.appendChild(document.createTextNode(' ')); head.appendChild(link('Put back', function () { C.form = { type: 'putback', entry: e }; render(); })); }
      li.appendChild(head);
      e.lines.forEach(function (l) { li.appendChild(el('div', 'cfg-e-line', l)); });
      if (C.form && C.form.type === 'putback' && C.form.entry === e) li.appendChild(putBackBox(e, list));
      ul.appendChild(li);
    });
    col.appendChild(ul);
  }
  function putBackBox(e, list) {
    var box = el('div', 'cfg-confirm');
    if (C.form.conflict) box.appendChild(msg('warn', C.form.conflict));
    var moved = list.slice(0, list.indexOf(e)).some(function (x) { return x.kind === 'default'; });
    box.appendChild(el('p', null, 'Put back this Onshape group\'s changes as they were after ' + e.who + '\'s save of ' + (e.day ? e.day + ', ' : '') + e.time + '? Put back undoes later changes. The History keeps them.' + (moved ? ' PenguinSlicer\'s own changes since then stay.' : '')));
    var acts = el('div', 'acts'), yes = btn('Put back', null, 'danger-outline');
    acts.appendChild(yes); acts.appendChild(btn('Cancel', function () { C.form = null; render(); }));
    box.appendChild(acts);
    yes.addEventListener('click', function () {
      yes.textContent = 'Saving…'; yes.disabled = true;
      setTimeout(function () {
        if (S.nextSave.indexOf('conflict') === 0) {
          S.nextSave = 'ok'; PS.syncBar();
          PS.addEntry({ kind: 'save', who: 'Sam Rivera', day: null, time: '2:40 pm', lines: ['Changed the settings of Structural.'] }); S.history[0].snap = S.ops.concat([PS.OPS.tough]); S.ops.push(PS.OPS.tough);
          C.form = { type: 'putback', entry: e, conflict: 'Sam Rivera saved a change at 2:40 pm, after you opened the History.' }; render(); return;
        }
        S.nextSave = 'ok'; PS.syncBar();
        S.ops = e.snap.slice();
        var line = 'Put back this Onshape group\'s changes as they were on ' + (e.day || PS.NOW_TEXT) + ', ' + e.time + '.'; /* "on" needs a day, so today's reads its date too */
        PS.addEntry({ kind: 'save', who: PS.ME, day: null, time: nowTime(), lines: [line] });
        PS.afterConfig(true);
        C.form = null; C.flash = [line]; render();
      }, 450);
    });
    return box;
  }

  document.addEventListener('DOMContentLoaded', function () {
    $('#cfg-close').addEventListener('click', function () { guarded(closeConfig); });
  });
})();
