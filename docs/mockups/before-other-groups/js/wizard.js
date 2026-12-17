/* PenguinSlicer mockup "before other Onshape groups": the main panel. The header with the gear,
   the printer-status icon and its details, the five steps faked in their simplest form, the
   printer choice on the Layout and Send steps, advanced settings with Save as profile. */
(function () {
  var PS = window.PS, S = PS.S, H = PS.h;
  var $ = H.$, $all = H.$all, el = H.el, btn = H.btn, link = H.link, msg = H.msg;
  var STEPS = ['parts', 'settings', 'layout', 'preview', 'send'];
  var GEAR = '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M6.9 1h2.2l.35 1.85 1.2.5 1.55-1.07 1.56 1.56-1.07 1.55.5 1.2L15 6.9v2.2l-1.85.35-.5 1.2 1.07 1.55-1.56 1.56-1.55-1.07-1.2.5L9.1 15H6.9l-.35-1.85-1.2-.5-1.55 1.07-1.56-1.56 1.07-1.55-.5-1.2L1 9.1V6.9l1.85-.35.5-1.2-1.07-1.55 1.56-1.56 1.55 1.07 1.2-.5zM8 5.6a2.4 2.4 0 1 0 0 4.8 2.4 2.4 0 0 0 0-4.8z"/></svg>';
  var CHEV = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 3.5 10.5 8 6 12.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  PS.CHEV = CHEV;

  /* ================================================================ a menu of rows with states (the printer choice, the Filament menu) */
  var openPick = null;
  PS.pickMenu = function (items, chosen, onPick, opts) {
    opts = opts || {};
    var wrap = el('div', 'pick' + (opts.inline ? ' inline' : ''));
    var cur = items.filter(function (i) { return i.key === chosen; })[0] || items[0];
    var b = el('button', 'pick-btn'); b.type = 'button'; b.setAttribute('aria-haspopup', 'listbox'); b.setAttribute('aria-expanded', 'false');
    if (opts.label) b.setAttribute('aria-label', opts.label + ': ' + cur.label);
    b.appendChild(el('span', 'pick-label', cur.label));
    if (cur.state && !opts.noStateInButton) b.appendChild(el('span', 'pick-state ' + (cur.stateCls || ''), ' · ' + cur.state));
    var ch = el('span', 'pick-chev'); b.appendChild(ch);
    wrap.appendChild(b);
    var list = el('ul', 'pick-list'); list.setAttribute('role', 'listbox'); list.hidden = true;
    items.forEach(function (it) {
      if (it.heading) { list.appendChild(el('li', 'pick-head', it.heading)); return; }
      var li = el('li', 'pick-item' + (it.disabled ? ' off' : '') + (it.key === cur.key ? ' on' : ''));
      li.setAttribute('role', 'option'); li.tabIndex = it.disabled ? -1 : 0;
      if (it.title) li.title = it.title;
      var top = el('div', 'pick-top');
      top.appendChild(el('span', 'pick-label', it.label));
      if (it.state) top.appendChild(el('span', 'pick-state ' + (it.stateCls || ''), ' · ' + it.state));
      li.appendChild(top);
      if (it.line) li.appendChild(el('div', 'pick-line', it.line));
      if (!it.disabled) {
        li.addEventListener('click', function (e) { e.stopPropagation(); closePick(); if (it.key !== cur.key) onPick(it.key); });
        li.addEventListener('keydown', function (e) { if (e.key === 'Enter') li.click(); });
      }
      list.appendChild(li);
    });
    wrap.appendChild(list);
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = list.hidden; closePick();
      if (open) { list.hidden = false; b.setAttribute('aria-expanded', 'true'); openPick = wrap; }
    });
    return wrap;
  };
  function closePick() { if (openPick) { openPick.querySelector('.pick-list').hidden = true; openPick.querySelector('.pick-btn').setAttribute('aria-expanded', 'false'); openPick = null; } }
  document.addEventListener('click', function () { closePick(); });

  /* ================================================================ the printer's word and line */
  /* the row of a printer in the printer choice */
  /* compare: at the Send step, a printer with another nozzle fitted than the one chosen says so */
  PS.choiceRow = function (it, compare) {
    var cfg = PS.config(), fil = PS.findFilament(cfg, S.plate.filamentId);
    if (it.download) return { key: it.key, label: 'Bambu Lab ' + PS.pparts(it.download).model, heading: null };
    var p = it.printer, r = { key: it.key, label: p.name };
    if (fil && !PS.fits(fil.catalog, PS.targetKey(it.key))) { r.state = 'Not for ' + fil.name; r.disabled = true; r.line = fil.catalog + ' cannot be printed on a Bambu Lab ' + p.model + '.'; return r; }
    /* each printer's fitted nozzle; at Send, one short line when it is not the nozzle chosen */
    var f = PS.fitted(p);
    if (PS.connected(p) && f) r.line = compare && !PS.fittedMatches(p, S.plate.nozzle) ? 'Has a ' + PS.nozzleWords(f) + ', not the ' + PS.nozzleShort(S.plate.nozzle) + ' chosen.' : 'Has a ' + PS.nozzleWords(f) + '.';
    if (!PS.connected(p)) { r.state = 'Not connected'; r.stateCls = 'muted'; return r; }
    if (p.state === 'waiting') { r.state = 'Waiting for a person'; r.stateCls = 'amber'; return r; }
    if (p.state === 'printing' || p.state === 'sending') { r.state = (p.state === 'sending' ? 'Sending ' : 'Printing ') + p.job.pct + '%' + (p.job.sender ? ', ' + (p.job.you ? 'you' : p.job.sender) : ''); r.stateCls = 'blue'; return r; }
    if (!p.nozzleKnown) { r.state = 'Nozzle not known'; r.stateCls = 'muted'; return r; }
    r.state = 'Free'; r.stateCls = 'green'; return r;
  };
  PS.choiceRows = function (compare) {
    var items = PS.choiceItems(), rows = [], dl = false;
    items.forEach(function (it) {
      if (it.download && !dl && items.some(function (x) { return x.printer; })) { rows.push({ heading: 'For download' }); dl = true; }
      rows.push(PS.choiceRow(it, compare));
    });
    return rows;
  };

  /* ================================================================ the header */
  function renderHeader() {
    var info = $('#config-info'); info.innerHTML = '';
    var p = el('p', 'config-status');
    p.appendChild(el('span', 'cfg-label', 'Config: '));
    var nm = el('span', 'cfg-name', PS.GROUP); nm.title = PS.GROUP; p.appendChild(nm);
    var g = el('button', 'gear-btn'); g.type = 'button'; g.id = 'config-open'; g.innerHTML = GEAR;
    g.title = 'Configuration'; g.setAttribute('aria-label', 'Configuration of ' + PS.GROUP);
    g.addEventListener('click', function () { PS.openConfig(); });
    p.appendChild(g);
    info.appendChild(p);
  }

  /* ================================================================ the printer-status icon */
  function wordOf(p) {
    if (!PS.connected(p)) return { word: 'Not connected', cls: 's-offline' };
    if (!p.nozzleKnown) return { word: 'Nozzle not known', cls: 's-offline' };
    if (p.state === 'waiting') return { word: 'Waiting', cls: 's-waiting' };
    if (p.state === 'sending') return { word: 'Sending ' + p.job.pct + '%', cls: 's-sending' };
    if (p.state === 'printing') return { word: 'Printing ' + p.job.pct + '%', cls: 's-printing' };
    return { word: 'Free', cls: 's-idle' };
  }
  PS.wordOf = wordOf;
  function freeNow(p) { return p.nozzleKnown && PS.connected(p) && p.state === 'free'; }
  PS.iconState = function () {
    var sp = PS.supportedPrinters();
    if (!sp.length) return { word: 'No printer', cls: 's-offline', rule: 0 };
    if (sp.length === 1) { var w = wordOf(sp[0]); w.rule = 0; return w; }
    var mine = sp.filter(function (p) { return p.job && p.job.you && (p.state === 'printing' || p.state === 'sending' || p.state === 'waiting'); });
    if (mine.length) { var m = mine.filter(function (p) { return p.state === 'waiting'; })[0] || mine[mine.length - 1]; var r = wordOf(m); r.rule = 1; return r; }
    var free = sp.filter(freeNow).length;
    if (free) return { word: free + ' of ' + sp.length + ' free', cls: 's-idle', rule: 2 };
    if (sp.some(PS.connected)) return sp.some(function (p) { return PS.connected(p) && p.state === 'waiting'; }) ? { word: 'None free', cls: 's-waiting', rule: 3 } : { word: 'None free', cls: 's-busy', rule: 3 };
    return { word: 'Not connected', cls: 's-offline', rule: 4 };
  };
  function badgeOf(p) { return p.ending && p.ending.news && !S.seenEndings[p.ending.id] ? p.ending.kind : null; }
  PS.renderIcon = function () {
    var st = PS.iconState(), b = $('#pstat');
    b.className = 'pstat ' + st.cls;
    b.querySelector('.ptext').textContent = st.word;
    var badge = PS.supportedPrinters().map(badgeOf).filter(Boolean)[0];
    var bd = b.querySelector('.pbadge');
    bd.hidden = !badge; bd.className = 'pbadge ' + (badge === 'failed' ? 'b-failed' : badge === 'done' ? 'b-done' : 'b-stopped');
    bd.textContent = badge === 'failed' ? '!' : badge === 'done' ? '✓' : '';
    b.setAttribute('aria-description', st.word);
    if (!$('#pstat-pop').hidden) renderPop();
  };

  /* ---- the printer details: every supported printer, a row opening the printer's details as built */
  function endingLine(e) {
    if (e.kind === 'failed') return 'Last print failed ' + e.when + ' (' + e.who + ').';
    if (e.kind === 'done') return 'Last print finished ' + e.when + ' (' + e.who + ').';
    return 'Last print stopped ' + e.when + ' (' + e.who + ').';
  }
  function rowLine(p) {
    var c = PS.connectorOf(p);
    if (!c.online) return 'Printer connector ' + c.name + ' offline since ' + c.offlineSince;
    if (!p.nozzleKnown) return 'Nozzle not known';
    if (p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending')) return (p.job.you ? 'You' : p.job.sender || 'Started on the printer\'s screen') + ', ' + p.job.left + ' left';
    return 'Printer connector: ' + c.name;
  }
  function dlrow(g, k, v) { g.appendChild(el('dt', null, k)); g.appendChild(el('dd', null, v)); }
  function renderPop() {
    var pop = $('#pstat-pop'); pop.innerHTML = '';
    var sp = PS.supportedPrinters();
    var head = el('div', 'pp-head'); head.appendChild(el('span', 'pp-title', sp.length ? (sp.length === 1 ? 'Printer' : 'Printers') : 'No printer'));
    var x = el('button', 'pp-close', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close the printer details'); x.addEventListener('click', closePop); head.appendChild(x);
    pop.appendChild(head);
    if (!sp.length) {
      var n = el('div', 'pp-note', 'PenguinSlicer needs to be paired with a printer. ');
      n.appendChild(link('How to pair a printer', function () { closePop(); PS.openConfig('printers', { type: 'pair' }); }));
      pop.appendChild(n);
    }
    var ul = el('ul', 'pp-list');
    sp.forEach(function (p) {
      var w = wordOf(p), li = el('li', 'pp-row' + (S.ppOpen === p.id ? ' open' : ''));
      var rb = el('button', 'pp-row-btn'); rb.type = 'button'; rb.setAttribute('aria-expanded', S.ppOpen === p.id ? 'true' : 'false');
      var dot = el('span', 'pp-dot ' + w.cls); rb.appendChild(dot);
      var mid = el('span', 'pp-mid');
      var top = el('span', 'pp-top'); top.appendChild(el('span', 'pp-name', p.name)); top.appendChild(el('span', 'pp-word ' + w.cls, p.nozzleKnown ? w.word : 'Nozzle not known'));
      mid.appendChild(top); mid.appendChild(el('span', 'pp-line', rowLine(p)));
      rb.appendChild(mid);
      var bk = badgeOf(p); if (bk) { var bd = el('span', 'pp-badge ' + (bk === 'failed' ? 'b-failed' : bk === 'done' ? 'b-done' : 'b-stopped'), bk === 'failed' ? '!' : bk === 'done' ? '✓' : ''); rb.appendChild(bd); }
      var chev = el('span', 'chev' + (S.ppOpen === p.id ? ' open' : '')); chev.innerHTML = CHEV; rb.appendChild(chev);
      rb.addEventListener('click', function (e) {
        e.stopPropagation();
        S.ppOpen = S.ppOpen === p.id ? null : p.id;
        if (S.ppOpen && p.ending) S.seenEndings[p.ending.id] = true;
        PS.renderIcon(); renderPop();
      });
      li.appendChild(rb);
      if (S.ppOpen === p.id) li.appendChild(printerDetails(p));
      ul.appendChild(li);
    });
    if (sp.length) pop.appendChild(ul);
    placePop();
  }
  /* one printer's details as built: printing figures, last ending, or the case of a printer not connected */
  function printerDetails(p) {
    var d = el('div', 'pp-detail'), c = PS.connectorOf(p);
    var f = PS.fitted(p);
    d.appendChild(el('div', 'pp-sub', 'Bambu Lab ' + p.model + (f ? ' with a ' + PS.nozzleWords(f) : '') + ' · Printer connector: ' + c.name + ' · Serial number ending ' + p.serialEnd));
    if (!c.online) {
      d.appendChild(el('div', 'pp-note pp-ending', 'The printer connector is offline.'));
      d.appendChild(el('div', 'pp-note', 'PenguinSlicer last heard from it at ' + c.offlineSince + '.'));
      d.appendChild(el('div', 'pp-note', 'The printer connector is the program that links PenguinSlicer to the printer. PenguinSlicer cannot tell whether the printer is on until the printer connector is online again.'));
      d.appendChild(el('div', 'pp-todo-head', 'What to do'));
      var ol = el('ol', 'pp-steps');
      ol.appendChild(el('li', null, 'Check that the computer running the printer connector is on, awake and connected to the internet.'));
      ol.appendChild(el('li', null, 'Check that the printer connector is running on that computer. If it is not, start it.'));
      var li = el('li'); li.appendChild(link('How to check and start the printer connector', function () {})); ol.appendChild(li);
      d.appendChild(ol);
      d.appendChild(el('div', 'pp-note', 'When it works, the printer\'s status appears here within 1 minute.'));
      return d;
    }
    if (!p.nozzleKnown) { d.appendChild(el('div', 'pp-note', 'PenguinSlicer reads this printer\'s nozzle when its printer connector reaches it.')); return d; }
    if (p.job && (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending')) {
      var g = el('dl', 'pp-grid');
      dlrow(g, 'Sent by', p.job.sender ? (p.job.you ? p.job.sender + ' (you)' : p.job.sender) : 'Started at the printer, not from PenguinSlicer.');
      dlrow(g, 'Done', p.job.pct + '%');
      if (p.state !== 'waiting') { dlrow(g, 'Time left', p.job.left); dlrow(g, 'Expected finish', p.job.finish); }
      d.appendChild(g);
      if (p.state === 'waiting') d.appendChild(el('div', 'pp-note pp-amber', 'The printer\'s screen shows a message for a person.'));
    } else {
      d.appendChild(el('div', 'pp-note', 'Nothing is printing.'));
    }
    if (p.ending) d.appendChild(el('div', 'pp-note ' + (p.ending.kind === 'failed' ? 'pp-amber' : 'pp-ending'), endingLine(p.ending)));
    return d;
  }
  function placePop() {
    var pop = $('#pstat-pop'), b = $('#pstat'), host = pop.parentNode;
    if (pop.hidden || !host) return;
    var hr = host.getBoundingClientRect(), br = b.getBoundingClientRect();
    pop.style.top = (br.bottom - hr.top - 1) + 'px';
    pop.style.right = Math.max(0, hr.right - br.right) + 'px';
    pop.style.left = 'auto';
    pop.style.width = Math.min(br.right - hr.left - 8, 360) + 'px';
  }
  function openPop() { var pop = $('#pstat-pop'); pop.hidden = false; $('#pstat').setAttribute('aria-expanded', 'true'); renderPop(); }
  function closePop() { $('#pstat-pop').hidden = true; $('#pstat').setAttribute('aria-expanded', 'false'); }
  PS.openPop = openPop; PS.closePop = closePop;
  /* the icon and its details move into whichever view covers the panel */
  PS.placeIcon = function (host) {
    var b = $('#pstat'), pop = $('#pstat-pop');
    host.querySelector('.brand-row').appendChild(b); host.appendChild(pop);
    closePop();
  };

  /* ================================================================ steps */
  PS.gotoStep = function (name) {
    S.step = name;
    $all('#stepbar li').forEach(function (li) {
      var i = STEPS.indexOf(li.getAttribute('data-step')), at = STEPS.indexOf(name);
      li.className = i === at ? 'active' : i < at ? 'done' : '';
    });
    $all('section.step').forEach(function (s) { s.hidden = s.getAttribute('data-step') !== name; });
    var nav = $('#wiz-nav'); nav.classList.toggle('on-send', name === 'send');
    $('#btn-back').disabled = name === 'parts';
    $('#btn-next').hidden = name === 'send';
    $('#final-action').hidden = name !== 'send';
    renderSummary();
    if (name === 'parts') renderParts();
    if (name === 'settings') renderSettings();
    if (name === 'layout') renderLayout();
    if (name === 'preview') renderPreview();
    if (name === 'send') renderSend();
    $('#wiz-body').scrollTop = 0;
  };
  PS.rerender = function () { PS.renderIcon(); PS.gotoStep(S.step); };

  function renderSummary() {
    var s = $('#wiz-summary');
    if (S.step === 'parts') { s.hidden = true; return; }
    s.hidden = false; s.innerHTML = '';
    var cfg = PS.config(), f = PS.findFilament(cfg, S.plate.filamentId), pr = f && PS.findProfile(cfg, f.id, S.plate.profileId);
    s.appendChild(el('div', 'sum-line', '5 parts, 16 instances'));
    /* what the parts are sliced with, the same two lines at every width on every step from Settings on:
       the filament and the profile, then the printer (the printer type with no printer) and the nozzle */
    var set = el('div', 'sum-line sum-set');
    set.appendChild(el('span', 'sum-text', (f ? f.name : '') + ' · ' + (pr ? pr.name : '')));
    var n = Object.keys(S.plate.changes).length;
    if (n) set.appendChild(el('span', 'chip adv', '+' + n + (n === 1 ? ' change' : ' changes')));
    s.appendChild(set);
    s.appendChild(el('div', 'sum-line sum-target', PS.targetLine()));
  }
  PS.renderSummary = renderSummary;

  /* ---- Parts: the list, faked. Outside Onshape (in a browser tab) the upload area and the switch
     "Read STL files in", kept by the browser as the built page keeps it, in place of the prompt */
  var uploadUnits = 'in';
  function renderParts() {
    var tab = !$('#standalone').hidden;
    $('#parts-step-prompt').hidden = tab; $('#parts-upload').hidden = !tab;
    if (tab) {
      var u = $('#upload-units'); u.innerHTML = '';
      u.appendChild(document.createTextNode('Read STL files in: '));
      [['in', 'inches'], ['mm', 'millimetres']].forEach(function (x, i) {
        if (i) u.appendChild(document.createTextNode(' / '));
        var l = el('label'), r = el('input'); r.type = 'radio'; r.name = 'upload-units'; r.value = x[0]; r.checked = uploadUnits === x[0];
        r.addEventListener('change', function () { if (r.checked) uploadUnits = x[0]; });
        l.appendChild(r); l.appendChild(document.createTextNode(' ' + x[1])); u.appendChild(l);
      });
    }
    var ul = $('#parts-list'); ul.innerHTML = '';
    PS.PARTS.forEach(function (p) {
      var li = el('li', 'part-item'), row = el('div', 'row');
      var th = el('div', 'thumb'); th.style.background = 'linear-gradient(135deg, ' + p.colour + ', #ffffff)'; row.appendChild(th);
      var meta = el('div', 'meta'); meta.appendChild(el('div', 'name', p.name)); meta.appendChild(el('div', 'dims', p.w + ' × ' + p.d + ' × ' + p.h + ' mm'));
      row.appendChild(meta);
      var q = el('input', 'part-qty'); q.type = 'number'; q.value = p.qty; q.min = 1; q.disabled = true; q.title = 'Quantities are fixed in this mockup'; row.appendChild(q);
      li.appendChild(row); ul.appendChild(li);
    });
    $('#parts-total').textContent = '5 parts, 16 instances.';
  }

  /* ---- Settings: in this order the filament, the printer, the nozzle and the profile, then the
     quiet line of the Orca print settings taken, then the way into advanced settings */
  function filamentRows(cfg, key) {
    return cfg.filaments.map(function (f) {
      var r = { key: f.id, label: f.name };
      if (f.lost) { r.disabled = true; r.state = 'Can no longer be sliced'; }
      else if (!PS.fits(f.catalog, key)) { r.disabled = true; r.line = 'Not for this printer'; r.title = f.catalog + ' cannot be printed on a Bambu Lab ' + PS.pparts(key).model + '.'; }
      return r;
    });
  }
  function nozzleKey(n) { return n.size + '|' + PS.normFlow(n.size, n.flow); }
  function nozzleRows() {
    var p = PS.targetPrinter();
    return PS.nozzleChoices().map(function (n) {
      var r = { key: nozzleKey(n), label: PS.nozzleShort(n), nozzle: n };
      if (n.fitted) {
        /* a printer not connected: "last reported by", grey, never "now" */
        if (PS.connected(p)) { r.state = 'on ' + p.name + ' now'; r.stateCls = 'green'; }
        else r.state = 'last reported by ' + p.name;
      }
      return r;
    });
  }
  function sliceAgain() { S.plate.slices = {}; }
  function renderSettings() {
    var cfg = PS.config(), key = PS.targetKey(), box = $('#settings-body'); box.innerHTML = '';
    var f = PS.findFilament(cfg, S.plate.filamentId) || cfg.filaments[0];
    var pr = PS.findProfile(cfg, f.id, S.plate.profileId) || f.profiles[0];
    S.plate.filamentId = f.id; S.plate.profileId = pr.id;
    /* Filament */
    var fl = el('div', 'field'); fl.appendChild(el('span', null, 'Filament'));
    fl.appendChild(PS.pickMenu(filamentRows(cfg, key), f.id, function (id) {
      var nf = PS.findFilament(PS.config(), id); S.plate.filamentId = id; S.plate.profileId = nf.profiles[0].id; S.plate.changes = {}; sliceAgain(); renderSettings(); renderSummary();
    }, { label: 'Filament' }));
    box.appendChild(fl);
    /* Printer: a menu of the supported printers; one printer is a plain line; no printer, the printer type for a download */
    var sp = PS.supportedPrinters(), items = PS.choiceItems();
    var pf = el('div', 'field');
    if (!sp.length) {
      pf.appendChild(el('span', null, 'Printer type'));
      var models = PS.DOWNLOAD_MODELS, cur = PS.pparts(key).model;
      var ts = el('select'); ts.setAttribute('aria-label', 'Printer type');
      models.forEach(function (m) { var o = el('option', null, 'Bambu Lab ' + m); o.value = m; if (m === cur) o.selected = true; ts.appendChild(o); });
      ts.addEventListener('change', function () {
        var n = S.plate.nozzle, hf = PS.MODELS[ts.value].flows;
        PS.setTarget('d:' + PS.pkey(ts.value, n.size, hf ? n.flow : 'std')); sliceAgain(); renderSettings(); renderSummary();
      });
      pf.appendChild(ts);
      pf.appendChild(el('p', 'grey-line field-after', 'For a download. This Onshape group has no printer yet.'));
    } else if (items.length === 1) {
      pf.appendChild(el('span', null, 'Printer'));
      pf.appendChild(el('div', 'plain-line', PS.targetName()));
    } else {
      pf.appendChild(el('span', null, 'Printer'));
      pf.appendChild(PS.pickMenu(PS.choiceRows(false), S.plate.target, function (k) {
        PS.setTarget(k); S.plate.targetGone = null; sliceAgain(); renderSettings(); renderSummary();
      }, { label: 'Printer' }));
    }
    box.appendChild(pf);
    /* Nozzle: the printer's nozzles, the one it reports marked; for a printer type, the catalog's */
    var nf2 = el('div', 'field'); nf2.appendChild(el('span', null, 'Nozzle'));
    nf2.appendChild(PS.pickMenu(nozzleRows(), nozzleKey(S.plate.nozzle), function (k) {
      var a = k.split('|'); S.plate.nozzle = { size: parseFloat(a[0]), flow: a[1] }; sliceAgain(); renderSettings(); renderSummary();
    }, { label: 'Nozzle' }));
    var tp = PS.targetPrinter();
    if (tp && !PS.fitted(tp)) nf2.appendChild(el('p', 'grey-line field-after', tp.name + ' has not reported its nozzle yet.'));
    box.appendChild(nf2);
    /* Profile */
    var pl = el('label', 'field'); pl.appendChild(el('span', null, 'Profile'));
    var sel = el('select'); f.profiles.forEach(function (p) { var o = el('option', null, p.name); o.value = p.id; o.title = p.purpose; if (p.id === pr.id) o.selected = true; sel.appendChild(o); });
    sel.addEventListener('change', function () { S.plate.profileId = sel.value; S.plate.changes = {}; sliceAgain(); renderSettings(); renderSummary(); });
    pl.appendChild(sel); box.appendChild(pl);
    /* the quiet line: the Orca print settings taken for this printer type, nozzle size and Layers */
    box.appendChild(el('p', 'grey-line orca-line', PS.orcaLine(key, pr)));
    var flow = PS.pparts(key).flow;
    Object.keys(pr.fchanges).forEach(function (k) {
      var v = pr.fchanges[k];
      if (v && typeof v === 'object' && ((v.hf != null && v.std == null && flow === 'std') || (v.std != null && v.hf == null && flow === 'hf'))) {
        box.appendChild(el('p', 'grey-line', pr.name + ' sets the ' + PS.SETTING[k].label.toLowerCase() + ' for a ' + (v.hf != null ? 'High Flow' : 'standard') + ' nozzle only. On a ' + PS.nozzleWords(S.plate.nozzle) + ' it prints ' + f.catalog + '\'s.'));
      }
    });
    if (pr.lost) box.appendChild(msg('error', pr.name + ' holds ' + pr.lost.label + ', a setting PenguinSlicer no longer has.', 'Choose another profile, or drop the setting on ' + pr.name + '\'s screen in the configuration.'));
    var n = Object.keys(S.plate.changes).length;
    if (n) {
      var ch = el('div', 'adv-effect');
      ch.appendChild(el('strong', null, n + (n === 1 ? ' setting changed from ' : ' settings changed from ') + pr.name));
      var ul = el('ul'); Object.keys(S.plate.changes).forEach(function (k) {
        var s = PS.SETTING[k], li = el('li');
        li.appendChild(link(s.label + ' ' + fmt(S.plate.changes[k], s) + (s.filament ? ' (filament)' : ''), function () { PS.openAdvanced(s.filament ? 'filament' : 'print'); }));
        ul.appendChild(li);
      });
      ch.appendChild(ul); ch.appendChild(btn('Advanced settings', function () { PS.openAdvanced(); }));
      box.appendChild(ch);
    } else {
      var ae = el('div', 'adv-entry'); ae.appendChild(btn('Advanced settings', function () { PS.openAdvanced(); })); box.appendChild(ae);
    }
  }
  function fmt(v, s) { if (s.toggle) return v ? 'On' : 'Off'; if (v === null) return s.nil; return v + (s.unit ? (s.unit === '%' ? ' %' : ' ' + s.unit) : ''); }
  PS.fmt = fmt;

  /* ---- Layout: the line of figures with the printer choice, and the plate from above */
  PS.figuresLine = function () {
    var key = PS.targetKey(), size = PS.psize(key);
    return size[0] + ' × ' + size[1] + ' mm, up to ' + size[2] + ' mm tall, 12 mm apart';
  };
  function renderLayout() {
    var key = PS.targetKey(), size = PS.psize(key), box = $('#layout-body'); box.innerHTML = '';
    var tb = el('div'); tb.id = 'layout-toolbar';
    tb.appendChild(btn('Arrange', function () { S.plate.places = PS.PACKED_PLACES.map(function (p) { return p.slice(); }); S.plate.slices = {}; renderLayout(); }));
    tb.appendChild(el('span', 'spacer'));
    box.appendChild(tb);
    var off = PS.offPlate(key);
    var alert = el('div', 'layout-alert' + (off ? '' : ' ok'));
    alert.appendChild(el('span', 'first', off ? off + (off === 1 ? ' instance does' : ' instances do') + ' not fit on the plate.' : '✓ All 16 instances fit the plate.'));
    box.appendChild(alert);
    if (S.plate.laidOutFor) {
      var lo = msg('info', 'Laid out for ' + PS.targetName() + ', chosen on the Send step.', null, [link('Go back to ' + PS.targetName(S.plate.laidOutFor.from), function () {
        S.plate.target = S.plate.laidOutFor.from; S.plate.places = S.plate.laidOutFor.places; S.plate.laidOutFor = null; renderLayout(); renderSummary();
      })]);
      box.appendChild(lo);
    }
    /* the plate from above: an SVG stands in for the 3D view */
    var W = 340, scale = W / 360, svgNS = 'http://www.w3.org/2000/svg';
    var view = el('div', 'gl-view plate-view');
    var svg = document.createElementNS(svgNS, 'svg'); svg.setAttribute('viewBox', '-180 -180 360 360'); svg.setAttribute('class', 'plate-svg');
    var r = document.createElementNS(svgNS, 'rect'); r.setAttribute('x', -size[0] / 2); r.setAttribute('y', -size[1] / 2); r.setAttribute('width', size[0]); r.setAttribute('height', size[1]); r.setAttribute('class', 'plate-rect'); svg.appendChild(r);
    PS.instances().forEach(function (c) {
      var o = Math.abs(c.x) + c.w / 2 > size[0] / 2 || Math.abs(c.y) + c.d / 2 > size[1] / 2;
      var q = document.createElementNS(svgNS, 'rect');
      q.setAttribute('x', c.x - c.w / 2); q.setAttribute('y', c.y - c.d / 2); q.setAttribute('width', c.w); q.setAttribute('height', c.d); q.setAttribute('rx', 2);
      q.setAttribute('fill', c.colour); q.setAttribute('class', 'inst' + (o ? ' off' : ''));
      var t = document.createElementNS(svgNS, 'title'); t.textContent = c.part; q.appendChild(t);
      svg.appendChild(q);
    });
    view.appendChild(svg);
    view.appendChild(el('div', 'view-note', 'Seen from above, drawn for this mockup in place of the 3D view'));
    box.appendChild(view);
    var msgs = el('div'); msgs.id = 'layout-errors';
    if (S.plate.targetGone) msgs.appendChild(msg('info', S.plate.targetGone, null, null));
    box.appendChild(msgs);
    /* the line of figures holds only the sizes: the printer and the nozzle are in the summary at the top */
    var info = el('p', 'hint figures', PS.figuresLine());
    box.appendChild(info);
  }

  /* ---- Preview: a fake slice */
  var sliceTimer = null;
  function renderPreview() {
    var key = PS.targetKey(), box = $('#preview-body'); box.innerHTML = '';
    if (S.plate.slices[key]) { showResult(box); return; }
    var card = el('div', 'slice-card');
    var top = el('div', 'slice-top'), tx = el('div', 'slice-text');
    var title = el('div', 'slice-title'); var pct = el('span', null, '0%'); title.appendChild(pct); title.appendChild(document.createTextNode(' Slicing'));
    tx.appendChild(title); var bar = el('div', 'slice-bar'), fill = el('div'); fill.id = 'slice-bar-fill'; bar.appendChild(fill); tx.appendChild(bar);
    top.appendChild(tx); card.appendChild(top); box.appendChild(card);
    var t = 0; clearInterval(sliceTimer);
    sliceTimer = setInterval(function () {
      t += 10; pct.textContent = t + '%'; fill.style.width = t + '%';
      if (t >= 100) { clearInterval(sliceTimer); S.plate.slices[key] = true; S.plate.configChangedAfter = false; if (S.step === 'preview') renderPreview(); }
    }, 90);
  }
  function showResult(box) {
    var st = el('div', 'stats');
    [['2 h 35 min', 'print time'], ['86 g', 'filament'], ['412', 'layers']].forEach(function (x) { var d = el('div', 'stat'); d.appendChild(el('strong', null, x[0])); d.appendChild(document.createTextNode(x[1])); st.appendChild(d); });
    box.appendChild(st);
    if (S.plate.configChangedAfter) box.appendChild(configChangedLine());
    var v = el('div', 'gl-view preview-ph'); v.appendChild(el('div', 'view-note', 'The layer preview is not drawn in this mockup')); box.appendChild(v);
  }
  function configChangedLine() {
    var p = el('p', 'grey-line'); p.appendChild(document.createTextNode('The configuration changed after these parts were sliced. '));
    p.appendChild(link('Slice again', function () { S.plate.slices = {}; S.plate.configChangedAfter = false; PS.gotoStep('preview'); }));
    return p;
  }

  /* ================================================================ Send */
  var sendView = { chosen: null };
  function plateClear(p) {
    var c = PS.connectorOf(p), several = S.connectors.length > 1, f = PS.findFilament(PS.config(), S.plate.filamentId);
    var m = el('div', 'msg warn'), w = el('div', 'what');
    w.appendChild(el('strong', null, 'Check that the plate of ' + p.name + (several ? ' (printer connector ' + c.name + ')' : '') + ' is clear'));
    w.appendChild(document.createTextNode(' and ' + f.name + ' is loaded. Send starts the print at once.'));
    m.appendChild(w); return m;
  }
  function otherPrintCard(p) {
    var box = el('div', 'print-card' + (p.state === 'waiting' ? ' waiting' : ''));
    var head = el('div', 'pc-head'), dot = el('span', 'dot pulse'); dot.style.background = p.state === 'waiting' ? 'var(--warn-line)' : 'var(--accent)';
    head.appendChild(dot); head.appendChild(el('span', 'pc-state', p.state === 'waiting' ? 'Waiting for a person' : 'Printing')); head.appendChild(el('span', 'pc-pct', p.job.pct + '%'));
    box.appendChild(head);
    box.appendChild(el('div', 'pc-file', p.job.sender ? p.job.desc + ', sent by ' + p.job.sender : 'Started at the printer, not from PenguinSlicer.'));
    var bar = el('div', 'pc-bar'), fill = el('div'); fill.style.width = p.job.pct + '%'; bar.appendChild(fill); box.appendChild(bar);
    var g = el('div', 'pc-grid');
    [[p.job.left, 'time left'], [p.job.finish, 'expected finish']].forEach(function (c) { var d = el('div'); d.appendChild(el('strong', null, c[0])); d.appendChild(document.createTextNode(c[1])); g.appendChild(d); });
    box.appendChild(g);
    return box;
  }
  /* the user's own print card, after Send */
  function myPrintCard() {
    var mp = S.myPrint, p = S.printers.filter(function (x) { return x.id === mp.printerId; })[0];
    var box = el('div', 'print-card' + (mp.phase === 'sending' ? ' uploading' : '') + (mp.removed ? ' failed' : ''));
    var head = el('div', 'pc-head'), dot = el('span', 'dot' + (mp.removed ? '' : ' pulse'));
    if (mp.phase === 'sending') dot.style.background = 'var(--accent)';
    if (mp.removed) dot.style.background = 'var(--danger)';
    head.appendChild(dot);
    head.appendChild(el('span', 'pc-state', mp.removed ? 'Print not followed' : mp.phase === 'sending' ? 'Sending to ' + mp.printerName : mp.phase === 'starting' ? 'Starting the print' : 'Printing'));
    if (!mp.removed) head.appendChild(el('span', 'pc-pct', mp.pct + '%'));
    box.appendChild(head);
    box.appendChild(el('div', 'pc-file', '16 instances, on ' + mp.printerName));
    var track = el('ol', 'pc-track'), at = mp.phase === 'sending' ? 0 : mp.phase === 'starting' ? 1 : 3;
    ['Sending', 'Starting', 'Heating', 'Printing', 'Done'].forEach(function (n, i) { track.appendChild(el('li', i < at ? 'done' : i === at ? (mp.removed ? 'bad' : 'now') : '', n)); });
    box.appendChild(track);
    var bar = el('div', 'pc-bar'), fill = el('div'); fill.style.width = mp.pct + '%'; bar.appendChild(fill); box.appendChild(bar);
    if (mp.removed) box.appendChild(msg('error', mp.removed[0], mp.removed[1]));
    return box;
  }
  /* what changing to another item does */
  function changeOutcome(fromKey, item) {
    var toKey = PS.targetKey(item.key), name = PS.targetName(item.key);
    if (toKey === fromKey) return { kind: 'same' };
    var toModel = PS.pparts(toKey).model;
    if (PS.normFlow(S.plate.nozzle.size, S.plate.nozzle.flow) === 'hf' && !PS.MODELS[toModel].flows) {
      return { kind: 'settings', lines: ['A Bambu Lab ' + toModel + ' has no High Flow nozzle. Choose a nozzle for ' + name + ' on the Settings step.'] };
    }
    /* the slice service's check of the profile's changes (the plate's own on top) for that printer type and nozzle, in the Settings step's words */
    var bad = [], maxAccel = PS.MODELS[toModel].maxAccel;
    var pr = PS.findProfile(PS.config(), S.plate.filamentId, S.plate.profileId), acc = S.plate.changes.outer_wall_acceleration != null ? S.plate.changes.outer_wall_acceleration : pr && pr.changes.outer_wall_acceleration;
    if (acc != null && acc > maxAccel) bad.push(pr.name + ' sets Outer wall acceleration to ' + acc + ' mm/s². A Bambu Lab ' + toModel + ' takes at most ' + maxAccel + ' mm/s². Choose another nozzle or profile.');
    if (bad.length) return { kind: 'settings', lines: bad };
    var off = PS.offPlate(toKey), size = PS.psize(toKey);
    if (off) return { kind: 'layout', line: off + ' of 16 instances do not fit on ' + name + ' (' + size[0] + ' × ' + size[1] + ' mm) as they are laid out.' };
    var p = PS.targetPrinter(item.key);
    return { kind: 'slice', line: p ? p.name + ' is a Bambu Lab ' + p.model + '. The parts are sliced again for it.' : 'The parts are sliced again for ' + PS.pwith(toKey) + '.' };
  }
  function takesAsIs(p, key) { return PS.targetKey('p:' + p.id) === key && PS.fittedMatches(p, S.plate.nozzle) && PS.fits(PS.findFilament(PS.config(), S.plate.filamentId).catalog, key); }

  function renderSend() {
    var box = $('#send-body'); box.innerHTML = '';
    var key = PS.targetKey(), sliced = !!S.plate.slices[key];
    var anySlice = Object.keys(S.plate.slices)[0];
    if (S.myPrint) box.appendChild(myPrintCard());
    if (!anySlice) { box.appendChild(msg('info', 'Nothing sliced yet.', 'The parts are sliced on the Preview step.', [['Back to Preview', function () { PS.gotoStep('preview'); }]])); setSendButton(null); return; }
    var cfg = PS.config(), f = PS.findFilament(cfg, S.plate.filamentId);
    var chosenKey = S.plate.target, item = PS.choiceItems().filter(function (i) { return i.key === chosenKey; })[0] || PS.choiceItems()[0];
    var p = item.printer, slicedKey = sliced ? key : anySlice;
    /* the card "What will be printed" */
    var card = el('div', 'card'), g = el('dl', 'send-sum');
    g.appendChild(el('dt', null, 'Printer'));
    var dd = el('dd');
    var items = PS.choiceItems();
    if (items.length >= 2) dd.appendChild(PS.pickMenu(PS.choiceRows(true), item.key, function (k) { pickAtSend(k, slicedKey); }, { label: 'Printer' }));
    else dd.appendChild(el('span', 'big', PS.targetName(item.key)));
    /* the nozzle chosen, and the nozzle the printer reports */
    var nzl = el('div', 'send-nozzle');
    nzl.appendChild(el('div', null, 'Nozzle chosen: ' + PS.nozzleShort(S.plate.nozzle)));
    if (item.printer && PS.connected(item.printer)) {
      var ft = PS.fitted(item.printer);
      nzl.appendChild(el('div', ft && !PS.fittedMatches(item.printer, S.plate.nozzle) ? 'amber' : null,
        'On ' + item.printer.name + ' now: ' + (ft ? PS.nozzleShort(ft) : 'not reported yet')));
    } else if (item.printer && PS.fitted(item.printer)) {
      /* a printer not connected: the nozzle it last reported, never "now" */
      nzl.appendChild(el('div', null, 'Last reported by ' + item.printer.name + ': ' + PS.nozzleShort(PS.fitted(item.printer))));
    }
    dd.appendChild(nzl);
    g.appendChild(dd);
    g.appendChild(el('dt', null, 'Instances')); var ii = el('dd'); ii.appendChild(el('div', 'big', '16 instances'));
    var ul = el('ul'); PS.PARTS.forEach(function (x) { ul.appendChild(el('li', null, (x.qty > 1 ? x.qty + ' × ' : '') + x.name)); }); ii.appendChild(ul); g.appendChild(ii);
    g.appendChild(el('dt', null, 'Print time')); var tt = el('dd'); tt.appendChild(el('span', 'big', '2 h 35 min')); g.appendChild(tt);
    g.appendChild(el('dt', null, 'Filament')); var ff = el('dd'); ff.appendChild(el('span', 'big', '86 g')); ff.appendChild(document.createTextNode(' of ' + f.name)); g.appendChild(ff);
    card.appendChild(g); box.appendChild(card);

    var lines = el('div', 'send-lines'), sendOn = true;
    var sp = PS.supportedPrinters();
    if (!sp.length) {
      var nm = msg('warn', 'Sliced file cannot be sent directly to printer.', null);
      nm.appendChild(el('div', 'todo', 'This Onshape group has no printer yet.'));
      nm.appendChild(el('div', 'todo', 'To add one, press No printer at the top of the panel.'));
      lines.appendChild(nm); box.appendChild(lines); setSendButton(null, true); return;
    }
    /* 1. the nozzle chosen at the Settings step, against the one the printer reports fitted now */
    var chosen = S.plate.nozzle, refused = false, notes = [];
    /* checked once the parts are sliced for this printer type; before that, the change line below says what happens */
    if (p && PS.connected(p) && sliced) {
      var fit = PS.fitted(p);
      if (!fit) {
        lines.appendChild(msg('warn', p.name + ' has not reported its nozzle yet, so PenguinSlicer cannot check it.', ['Send turns on when it does. You can download the file now.'])); sendOn = false; refused = true;
      } else if (!PS.fittedMatches(p, chosen)) {
        /* wait for the swap: Send turns on by itself when the printer reports the chosen nozzle */
        var instead = { size: fit.size, flow: PS.normFlow(fit.size, fit.flow) };
        lines.appendChild(msg('warn', p.name + ' has a ' + PS.nozzleWords(fit) + '. Fit the ' + PS.nozzleWords(chosen) + '.', null,
          [['Slice for the ' + PS.nozzleWords(instead) + ' instead', function () { S.plate.nozzle = instead; S.plate.slices = {}; S.plate.sliceFrom = null; PS.gotoStep('preview'); }]]));
        sendOn = false; refused = true;
      } else if (fit.flow === null) {
        notes.push(p.name + ' does not report its nozzle flow. Check that it has a ' + PS.nozzleWords(chosen) + '.');
      }
    }
    if (p && S.plate.storageCard && p.model === 'P1S') { lines.appendChild(msg('error', p.name + ' has no storage card in it.', 'Put a microSD card in the printer, then send again.')); sendOn = false; }
    /* 2. the chosen item's line */
    if (item.download) { sendOn = false; }
    else if (!PS.connected(p)) {
      var c = PS.connectorOf(p);
      var m = msg('warn', c.online ? 'PenguinSlicer cannot connect to the printer.' : 'The printer connector ' + c.name + ' is offline.', [
        c.online ? 'Send is off until the printer is connected.' : 'Send is off until the printer connector is online again.',
        'Open the printer details to see what to do.',
        'Your sliced plate is kept until ' + S.plate.keepUntil + '. You can download the file now.'], [['Download', function () { toast('Downloaded the sliced file. (Nothing is saved in this mockup.)'); }]]);
      lines.appendChild(m); sendOn = false;
    } else if (p.state === 'printing' || p.state === 'waiting' || p.state === 'sending') {
      if (!(S.myPrint && S.myPrint.printerId === p.id)) lines.appendChild(otherPrintCard(p));
      lines.appendChild(msg('info', p.name + ' can take a new print once this one ends. PenguinSlicer does not queue prints.'));
      sendOn = false;
    }
    /* 3. the change line, when the chosen item is not what was sliced */
    if (!sliced && !refused) {
      var oc = changeOutcome(slicedKey, item); sendOn = false;
      var tname = PS.targetName(item.key), from = S.plate.sliceFrom;
      var back = from && from !== item.key ? link('Go back to ' + PS.targetName(from), function () { S.plate.target = from; S.plate.sliceFrom = null; renderSend(); renderSummary(); }) : null;
      if (oc.kind === 'settings') lines.appendChild(msg('warn', null, oc.lines, [['Change settings', function () { PS.gotoStep('settings'); }]].concat(back ? [back] : [])));
      else if (oc.kind === 'layout') lines.appendChild(msg('warn', oc.line, null, [['Lay out for ' + tname, function () {
        S.plate.laidOutFor = { from: from || slicedTarget(slicedKey), places: S.plate.places.map(function (x) { return x.slice(); }) }; PS.gotoStep('layout');
      }]].concat(back ? [back] : [])));
      else lines.appendChild(msg('info', oc.line, null, [['Slice for ' + tname, function () { PS.gotoStep('preview'); }]].concat(back ? [back] : [])));
    }
    /* 4. the blue line: another printer is free and takes the parts as they are */
    if (p && sliced && (!PS.connected(p) || p.state !== 'free')) {
      var other = sp.filter(function (x) { return x !== p && freeNow(x) && takesAsIs(x, key); })[0];
      if (other) lines.appendChild(msg('info', other.name + ' is free and can print these parts as they are laid out.', null, [link('Choose ' + other.name, function () { S.plate.target = 'p:' + other.id; renderSend(); renderSummary(); })]));
    }
    /* 5. the amber warning of a printer that may not take commands */
    if (p && S.plate.signedWarn && p.model === 'P1S') {
      var sw = msg('warn', p.name + ' may not take commands from PenguinSlicer.', null);
      var st = el('div', 'todo'); st.appendChild(document.createTextNode('If the print does not start, check that LAN Only Mode and Developer Mode are on. ')); st.appendChild(link('How to check', function () {})); sw.appendChild(st);
      lines.appendChild(sw);
    }
    if (S.myPrint && S.myPrint.printerId === (p && p.id) && !S.myPrint.removed) sendOn = false;
    /* 6. the plate-clear line, only while Send is on, with the nozzle's reminders under it */
    if (p && sendOn) lines.appendChild(plateClear(p));
    notes.forEach(function (t) { lines.appendChild(el('p', 'grey-line send-grey', t)); });
    if (S.plate.configChangedAfter) lines.appendChild(configChangedLine());
    box.appendChild(lines);
    setSendButton(p && sendOn ? p : null, !!item.download, p);
  }
  function slicedTarget(slicedKey) {
    var it = PS.choiceItems().filter(function (i) { return PS.targetKey(i.key) === slicedKey; })[0];
    return it ? it.key : 'd:' + slicedKey;
  }
  function pickAtSend(k, slicedKey) {
    if (!S.plate.sliceFrom) S.plate.sliceFrom = slicedTarget(slicedKey);
    S.plate.target = k;
    if (PS.targetKey(k) === slicedKey) S.plate.sliceFrom = null;
    renderSend(); renderSummary();
  }
  function setSendButton(p, downloadOnly, named) {
    var b = $('#btn-do');
    if (downloadOnly || (!p && !named)) { b.textContent = 'Download the sliced file'; b.disabled = !Object.keys(S.plate.slices).length; b.onclick = function () { toast('Downloaded the sliced file. (Nothing is saved in this mockup.)'); }; return; }
    var name = (p || named).name;
    b.textContent = 'Send to ' + name; b.disabled = !p;
    b.onclick = function () { if (p) sendTo(p); };
  }
  function toast(t) { var x = $('#send-toast'); x.textContent = t; x.hidden = false; setTimeout(function () { x.hidden = true; }, 2600); }
  PS.toast = toast;

  var printTimer = null;
  function sendTo(p) {
    S.lastSent = p.id;
    S.myPrint = { printerId: p.id, printerName: p.name, phase: 'sending', pct: 0 };
    p.state = 'sending'; p.job = { sender: PS.ME, you: true, pct: 0, left: '2 h 35 min', finish: '5:15 pm', desc: '16 instances' };
    clearInterval(printTimer);
    printTimer = setInterval(function () {
      var mp = S.myPrint; if (!mp || mp.removed) { clearInterval(printTimer); return; }
      var pr = S.printers.filter(function (x) { return x.id === mp.printerId; })[0]; if (!pr) { clearInterval(printTimer); return; }
      if (mp.phase === 'sending') { mp.pct = Math.min(100, mp.pct + 20); pr.job.pct = mp.pct; if (mp.pct >= 100) { mp.phase = 'starting'; mp.pct = 0; } }
      else if (mp.phase === 'starting') { mp.phase = 'printing'; mp.pct = 1; pr.state = 'printing'; pr.job.pct = 1; }
      else { mp.pct = Math.min(99, mp.pct + 1); pr.job.pct = mp.pct; if (mp.pct >= 3) clearInterval(printTimer); }
      PS.renderIcon(); if (S.step === 'send') renderSend();
    }, 500);
    PS.renderIcon(); renderSend();
  }
  PS.renderSend = renderSend;

  /* ================================================================ advanced settings, with the Filament tab and Save as profile */
  var adv = { tab: 'print', section: null, dialog: null };
  PS.openAdvanced = function (tab) {
    adv.tab = tab || 'print'; adv.section = null; adv.dialog = null; adv.saved = null;
    $('#advanced').hidden = false; PS.placeIcon($('#advanced')); renderAdvanced();
  };
  function closeAdvanced() { $('#advanced').hidden = true; PS.placeIcon($('#wiz-header')); PS.gotoStep('settings'); }
  function profileValue(s, pr, flow) {
    var v = s.filament ? pr.fchanges[s.key] : pr.changes[s.key];
    if (v && typeof v === 'object') v = v[flow];
    return v != null ? v : s.base;
  }
  function renderAdvanced() {
    var cfg = PS.config(), key = PS.targetKey(), flow = PS.pparts(key).flow;
    var f = PS.findFilament(cfg, S.plate.filamentId), pr = PS.findProfile(cfg, f.id, S.plate.profileId);
    var n = Object.keys(S.plate.changes).length;
    var nf = Object.keys(S.plate.changes).filter(function (k) { return PS.SETTING[k].filament; }).length;
    $('#adv-sub').textContent = pr.name + (n ? ', ' + n + ' changed' : '');
    var head = $('#adv-actions'); head.innerHTML = '';
    head.appendChild(btn('Reset all', function () { S.plate.changes = {}; adv.dialog = null; renderAdvanced(); }));
    var sap = btn('Save as profile', function () { adv.dialog = { choice: 'new', name: '', purpose: '' }; adv.saved = null; renderAdvanced(); });
    sap.disabled = !n; head.appendChild(sap);
    var body = $('#adv-body'); body.innerHTML = '';
    var wrap = el('div', 'adv-wrap');
    if (adv.saved) wrap.appendChild(msg('ok', adv.saved));
    if (adv.dialog) wrap.appendChild(saveDialog(cfg, f, pr, flow));
    /* the two tabs */
    var tabs = el('div', 'adv-tabs'); tabs.setAttribute('role', 'tablist');
    [['print', 'Print settings', n - nf], ['filament', 'Filament', nf]].forEach(function (t) {
      var b = el('button', 'adv-tab' + (adv.tab === t[0] ? ' on' : ''), t[1] + (t[2] ? ' · ' + t[2] + ' changed' : '')); b.type = 'button'; b.setAttribute('role', 'tab');
      b.addEventListener('click', function () { adv.tab = t[0]; adv.section = null; renderAdvanced(); });
      tabs.appendChild(b);
    });
    wrap.appendChild(tabs);
    wrap.appendChild(el('p', 'adv-based', adv.tab === 'print' ? 'Based on ' + PS.orcaPrint(key, pr.layers).name : 'Based on ' + f.catalog));
    if (adv.tab === 'filament' && S.filamentFail) {
      wrap.appendChild(msg('error', 'Something went wrong inside PenguinSlicer.', 'Tell PenguinSlicer developers what you were doing when it happened.'));
      body.appendChild(wrap); return;
    }
    var sections = adv.tab === 'print' ? PS.PRINT_SECTIONS : PS.FILAMENT_SECTIONS;
    if (!adv.section) adv.section = sections[0].name;
    var wide = $('#wizard').getBoundingClientRect().width >= 480;
    var area = el('div', 'adv-area' + (wide ? ' wide' : ''));
    if (wide) {
      var rail = el('div', 'adv-rail');
      sections.forEach(function (s) {
        var c = s.groups.reduce(function (a, g) { return a + g.rows.filter(function (r) { return S.plate.changes.hasOwnProperty(r.key); }).length; }, 0);
        var b = el('button', adv.section === s.name ? 'on' : '', s.name); b.type = 'button';
        if (c) b.appendChild(el('span', 'n', String(c)));
        b.addEventListener('click', function () { adv.section = s.name; renderAdvanced(); });
        rail.appendChild(b);
      });
      area.appendChild(rail);
      var list = el('div', 'adv-list'), col = el('div', 'adv-col');
      var s = sections.filter(function (x) { return x.name === adv.section; })[0];
      var ct = el('div', 'adv-col-top'); ct.appendChild(el('span', 'adv-col-name', s.name)); col.appendChild(ct);
      s.groups.forEach(function (g) { col.appendChild(groupRows(g, pr, flow, f)); });
      if (adv.tab === 'filament' && pr.alsoSet && s === sections[sections.length - 1]) col.appendChild(alsoSet(pr));
      list.appendChild(col); area.appendChild(list);
    } else {
      var acc = el('div', 'adv-list adv-accordion');
      sections.forEach(function (s) {
        var sec = el('div', 'adv-sec open'), sh = el('div', 'adv-sec-head'), sb = el('button', 'adv-sec-btn', s.name); sb.type = 'button';
        sh.appendChild(sb); sec.appendChild(sh);
        var bd = el('div', 'adv-sec-body'); s.groups.forEach(function (g) { bd.appendChild(groupRows(g, pr, flow, f)); }); sec.appendChild(bd);
        acc.appendChild(sec);
      });
      if (adv.tab === 'filament' && pr.alsoSet) acc.appendChild(alsoSet(pr));
      area.appendChild(acc);
    }
    wrap.appendChild(area);
    body.appendChild(wrap);
  }
  function alsoSet(pr) {
    var d = el('div', 'also-set'); d.appendChild(el('div', 'adv-sub', 'Also set by ' + pr.name));
    pr.alsoSet.forEach(function (a) { var r = el('div', 'adv-row'); r.appendChild(el('label', null, a[0])); r.appendChild(el('span', 'ctl', a[1])); d.appendChild(r); });
    return d;
  }
  function groupRows(g, pr, flow, f) {
    var d = el('div', 'adv-grp open'); d.appendChild(el('div', 'adv-sub', g.name));
    var rows = el('div', 'adv-rows');
    g.rows.forEach(function (s) {
      var changed = S.plate.changes.hasOwnProperty(s.key);
      var pv = profileValue(s, pr, flow), v = changed ? S.plate.changes[s.key] : pv;
      var row = el('div', 'adv-row' + (changed ? ' changed' : ''));
      var lab = el('label', null, s.label); row.appendChild(lab);
      var ctl = el('div', 'ctl'), input;
      if (s.toggle) { input = el('input'); input.type = 'checkbox'; input.checked = !!v; input.addEventListener('change', function () { set(s, input.checked, pv); }); }
      else if (s.choices) { input = el('select'); s.choices.forEach(function (c) { var o = el('option', null, c); if (c === v) o.selected = true; input.appendChild(o); }); input.addEventListener('change', function () { set(s, input.value, pv); }); }
      else if (s.nil) {
        input = el('select'); [s.nil, '0.6', '0.8', '1.0'].forEach(function (c) { var o = el('option', null, c); if ((v === null && c === s.nil) || String(v) === c) o.selected = true; input.appendChild(o); });
        input.addEventListener('change', function () { set(s, input.value === s.nil ? null : parseFloat(input.value), pv); });
      } else {
        input = el('input', 'num-text'); input.type = 'text'; input.value = v; input.inputMode = 'decimal';
        input.addEventListener('change', function () {
          var x = parseFloat(input.value);
          if (s.ceiling && x > s.ceiling) { renderAdvanced(); var r = document.querySelector('[data-k="' + s.key + '"]'); if (r) { var b = el('div', 'bad', s.label + ' must be at most ' + s.ceiling + ', not ' + input.value + '.'); r.appendChild(b); } return; }
          set(s, isNaN(x) ? pv : x, pv);
        });
      }
      ctl.appendChild(input); ctl.appendChild(el('span', 'unit', s.unit && !s.toggle && !s.choices ? s.unit : ''));
      row.appendChild(ctl); row.setAttribute('data-k', s.key);
      if (changed) { var was = el('div', 'was', 'Profile ' + fmt(pv, s) + ' '); was.appendChild(link('Reset', function () { delete S.plate.changes[s.key]; renderAdvanced(); }, 'reset')); row.appendChild(was); }
      if (s.perFlow && changed) row.appendChild(el('div', 'was flow-note', flow === 'hf' ? 'For a High Flow nozzle. Set the standard nozzle\'s in ' + pr.name + '\'s advanced settings in the configuration.' : 'For a standard nozzle. Set the High Flow nozzle\'s in ' + pr.name + '\'s advanced settings in the configuration.'));
      if (s.key === 'nozzle_temperature' && (changed || pr.fchanges[s.key] != null)) {
        var range = rangeOf(pr, f);
        if (range && (v < range[0] || v > range[1])) row.appendChild(el('div', 'was', v + ' °C is outside the ' + range[0] + ' to ' + range[1] + ' °C that ' + f.catalog + ' recommends.'));
      }
      rows.appendChild(row);
    });
    d.appendChild(rows); return d;
  }
  function rangeOf(pr, f) { if (pr.alsoSet) return [220, 240]; return PS.RANGE[f.catalog]; }
  function set(s, v, pv) {
    if (v === pv) delete S.plate.changes[s.key]; else S.plate.changes[s.key] = v;
    S.plate.slices = {}; adv.saved = null; renderAdvanced();
  }
  /* the dialog Save as profile */
  function saveDialog(cfg, f, pr, flow) {
    var d = adv.dialog, box = el('div', 'save-dialog card');
    box.appendChild(el('div', 'sd-title', 'Save as profile'));
    function radio(val, label) {
      var l = el('label', 'sd-choice'), r = el('input'); r.type = 'radio'; r.name = 'sd'; r.checked = d.choice === val;
      r.addEventListener('change', function () { d.choice = val; renderAdvanced(); });
      l.appendChild(r); l.appendChild(document.createTextNode(' ' + label)); return l;
    }
    box.appendChild(radio('new', 'New profile for ' + f.name));
    var taken = f.profiles.some(function (p) { return p.name.toLowerCase() === d.name.trim().toLowerCase(); });
    if (d.choice === 'new') {
      var fl = el('div', 'sd-fields');
      var n1 = el('label', 'field'); n1.appendChild(el('span', null, 'Name')); var i1 = el('input'); i1.type = 'text'; i1.maxLength = 40; i1.value = d.name; n1.appendChild(i1); fl.appendChild(n1);
      var tk = el('div', 'field-bad', taken ? f.name + ' already has a profile named ' + d.name.trim() + '. Choose another name.' : ''); fl.appendChild(tk);
      var n2 = el('label', 'field'); n2.appendChild(el('span', null, 'What it is for')); var i2 = el('input'); i2.type = 'text'; i2.maxLength = 120; i2.value = d.purpose; n2.appendChild(i2); fl.appendChild(n2);
      i1.addEventListener('input', function () { d.name = i1.value; var t = f.profiles.some(function (p) { return p.name.toLowerCase() === d.name.trim().toLowerCase(); }); tk.textContent = t ? f.name + ' already has a profile named ' + d.name.trim() + '. Choose another name.' : ''; upd(); });
      i2.addEventListener('input', function () { d.purpose = i2.value; upd(); });
      fl.appendChild(el('p', 'hint', 'It takes ' + pr.name + '\'s layers, ' + pr.layers + ', and serves every printer and nozzle.'));
      box.appendChild(fl);
    }
    box.appendChild(radio('replace', 'Replace ' + pr.name));
    var perFlow = Object.keys(S.plate.changes).some(function (k) { return PS.SETTING[k].perFlow; });
    if (perFlow) box.appendChild(el('p', 'hint', 'Filament settings are saved for a ' + (flow === 'hf' ? 'High Flow' : 'standard') + ' nozzle.'));
    if (Object.keys(S.plate.changes).some(function (k) { return PS.FOLLOWS_NOZZLE.indexOf(k) >= 0; })) box.appendChild(el('p', 'hint', 'Layer height and line widths are not saved. They follow the nozzle and the layers.'));
    var msgHost = el('div'); box.appendChild(msgHost);
    var acts = el('div', 'sd-acts');
    var save = btn('Save', null, 'primary'), cancel = btn('Cancel', function () { adv.dialog = null; renderAdvanced(); });
    acts.appendChild(save); acts.appendChild(cancel); box.appendChild(acts);
    function upd() { save.disabled = d.choice === 'new' && (!d.name.trim() || !d.purpose.trim() || f.profiles.some(function (p) { return p.name.toLowerCase() === d.name.trim().toLowerCase(); })); }
    upd();
    save.addEventListener('click', function () {
      PS.saveFlow({
        msgHost: msgHost, buttons: acts, saveBtn: save, wizardButtons: true, itemName: d.choice === 'new' ? f.name : pr.name, check: true,
        leave: function () { adv.dialog = null; renderAdvanced(); },
        lines: d.choice === 'new' ? ['Added the profile ' + d.name.trim() + ' of ' + f.name + '.'] : ['Changed the settings of ' + pr.name + ' of ' + f.name + '.'],
        op: function () {
          var ch = H.clone(S.plate.changes), name = d.name.trim(), purpose = d.purpose.trim(), fid = f.id, pid = pr.id, fl2 = flow, newId = H.uid('g-');
          return { fn: function (cfg2) {
            var fil = PS.findFilament(cfg2, fid); if (!fil) return;
            var base = PS.findProfile(cfg2, fid, pid) || fil.profiles[0];
            var target = d.choice === 'new' ? { id: newId, name: name, purpose: purpose, layers: base.layers, changes: H.clone(base.changes), fchanges: H.clone(base.fchanges) } : base;
            Object.keys(ch).forEach(function (k) {
              var s = PS.SETTING[k];
              if (PS.FOLLOWS_NOZZLE.indexOf(k) >= 0) return;
              if (!s.filament) target.changes[k] = ch[k];
              else if (s.perFlow) { var o = target.fchanges[k]; if (!o || typeof o !== 'object') o = {}; o[fl2] = ch[k]; target.fchanges[k] = o; }
              else target.fchanges[k] = ch[k];
            });
            if (d.choice === 'new') fil.profiles.push(target);
          }, newId: newId };
        },
        done: function (opObj) {
          var newName = d.choice === 'new' ? d.name.trim() : null;
          if (newName) S.plate.profileId = opObj.newId;
          S.plate.changes = {}; adv.dialog = null;
          adv.saved = newName ? 'Saved ' + newName + ' for ' + f.name + '. Everyone in ' + PS.GROUP + ' can now choose it.' : 'Saved the new settings of ' + pr.name + '.';
          renderAdvanced();
        }
      });
    });
    return box;
  }
  PS.renderAdvanced = function () { if (!$('#advanced').hidden) renderAdvanced(); };

  /* ================================================================ nav */
  function bind() {
    $all('#stepbar li').forEach(function (li) { li.addEventListener('click', function () { PS.gotoStep(li.getAttribute('data-step')); }); });
    $('#btn-back').addEventListener('click', function () { var i = STEPS.indexOf(S.step); if (i > 0) PS.gotoStep(STEPS[i - 1]); });
    $('#btn-next').addEventListener('click', function () { var i = STEPS.indexOf(S.step); if (i < 4) PS.gotoStep(STEPS[i + 1]); });
    $('#btn-do-caret').addEventListener('click', function (e) { e.stopPropagation(); var m = $('#do-menu'); m.hidden = !m.hidden; });
    document.addEventListener('click', function () { $('#do-menu').hidden = true; });
    $('#do-download').addEventListener('click', function () { toast('Downloaded the sliced file. (Nothing is saved in this mockup.)'); });
    $('#pstat').addEventListener('click', function (e) { e.stopPropagation(); if ($('#pstat-pop').hidden) openPop(); else closePop(); });
    $('#pstat-pop').addEventListener('click', function (e) { e.stopPropagation(); });
    document.addEventListener('click', function () { if (!$('#pstat-pop').hidden) closePop(); });
    $('#adv-done').addEventListener('click', closeAdvanced);
    $('#dropzone').addEventListener('click', function () { PS.notify('info', 'Uploading files is not faked in this mockup.'); });
    window.addEventListener('resize', function () { PS.renderAdvanced(); placePop(); });
  }
  PS.startPanel = function () { renderHeader(); PS.renderIcon(); PS.gotoStep(S.step); };
  PS.renderParts = function () { if (S.step === 'parts') renderParts(); };
  PS.bindPanel = bind;
})();
