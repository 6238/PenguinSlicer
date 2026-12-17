/* PenguinSlicer mockup "before other Onshape groups": the mockup's own controls (the yellow bar,
   not part of the product), the stand-in Onshape tab or browser tab around the panel, and the
   index of screens, each reachable by a link (index.html#setup=<setup>&s=<screen>). */
(function () {
  var PS = window.PS, S = PS.S, H = PS.h, C;
  var $ = H.$, el = H.el;

  /* ================================================================ notifications on the main screen */
  PS.notify = function (kind, what, todo) {
    var n = el('div', 'notice ' + kind), b = el('div', 'n-body');
    b.appendChild(el('div', 'n-what', what)); if (todo) b.appendChild(el('div', 'n-todo', todo));
    n.appendChild(b);
    var x = el('button', 'n-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.addEventListener('click', function () { n.remove(); });
    n.appendChild(x);
    $('#notices').appendChild(n);
  };

  /* ================================================================ the panel's place and width */
  function setWidth(v) {
    var wide = v === 'tab';
    var px = wide ? 800 : parseInt(v, 10);
    document.documentElement.style.setProperty('--panel-width', px + 'px');
    $('#frame').hidden = wide; $('#standalone').hidden = !wide;
    (wide ? $('#sa-slot') : $('#panel-slot')).appendChild($('#wizard'));
    $('#sc-width').value = v;
    PS.renderAdvanced(); PS.cfgRender(); if (S.step) PS.renderParts();
  }
  PS.setWidth = setWidth;

  /* ================================================================ presets of the printers' states */
  function byName(n) { return S.printers.filter(function (p) { return p.name === n; })[0]; }
  function job(sender, pct, left, finish, you) { return { sender: sender, you: !!you, pct: pct, left: left, finish: finish, desc: '12 instances' }; }
  function setState(n, state, j) { var p = byName(n); if (!p) return; p.state = state; p.job = j || null; }
  PS.preset = function (k) {
    var one = S.printers.length === 1 || S.setup === 'one' || S.scenario === 'unsupported';
    S.connectors.forEach(function (c) { c.online = true; c.offlineSince = null; });
    if (S.scenario === 'offline') { var a = S.connectors.filter(function (c) { return c.id === 'c-alex'; })[0]; if (a) { a.online = false; a.offlineSince = '9:12 am'; } }
    S.printers.forEach(function (p) { if (!(S.myPrint && S.myPrint.printerId === p.id)) { p.state = 'free'; p.job = null; } });
    if (one) {
      if (k === 'printing') setState('Shop H2S', 'printing', job('Alex Chen', 61, '1 h 10 min', '3:50 pm'));
      if (k === 'waiting') setState('Shop H2S', 'waiting', job('Alex Chen', 30, '2 h', '4:40 pm'));
      if (k === 'screen') setState('Shop H2S', 'printing', job(null, 61, '1 h 10 min', '3:50 pm'));
      if (k === 'offline') { S.connectors[0].online = false; S.connectors[0].offlineSince = '9:12 am'; }
      if (k === 'badge') { var s = byName('Shop H2S'); if (s) s.ending = { id: 'e9', kind: 'failed', when: 'at 10:05 am', who: 'Sam Rivera', news: true }; delete S.seenEndings.e9; }
    } else {
      setState('Shop H2S', 'printing', job('Alex Chen', 61, '1 h 10 min', '3:50 pm'));
      if (k === 'r1') setState('Garage H2S', 'printing', job(PS.ME, 34, '1 h 40 min', '4:20 pm', true));
      if (k === 'r1w') setState('Garage H2S', 'waiting', job(PS.ME, 34, '1 h 40 min', '4:20 pm', true));
      if (k === 'r3' || k === 'r3w') {
        setState('Garage H2S', k === 'r3w' ? 'waiting' : 'printing', job('Sam Rivera', 22, '2 h 5 min', '4:45 pm'));
        setState('Alex\'s X1C', 'printing', job('Sam Rivera', 80, '20 min', '3:00 pm'));
        setState('Alex\'s A1', 'printing', job('Alex Chen', 45, '50 min', '3:30 pm'));
      }
      if (k === 'r4') S.connectors.forEach(function (c) { c.online = false; c.offlineSince = '9:12 am'; });
      if (k === 'screen') setState('Shop H2S', 'printing', job(null, 61, '1 h 10 min', '3:50 pm'));
      if (k === 'waitShop') setState('Shop H2S', 'waiting', job('Alex Chen', 30, '2 h', '4:40 pm'));
      if (k === 'badge') { var g = byName('Garage H2S'); if (g) g.ending = { id: 'e1', kind: 'failed', when: 'at 10:05 am', who: 'Sam Rivera', news: true }; delete S.seenEndings.e1; }
    }
    PS.rerender(); PS.cfgRender();
  };

  /* ================================================================ things that happen */
  PS.event = function (k) {
    var p;
    if (k === 'nozzle_known') { p = byName('Shop P1S'); if (p) { p.nozzleKnown = true; } }
    if (k === 'remove_target') { p = PS.targetPrinter(); if (p) { S.printers = S.printers.filter(function (x) { return x !== p; }); PS.addEntry({ kind: 'printers', who: 'Sam Rivera', day: null, time: '2:44 pm', lines: ['Removed the printer ' + p.name + '.'] }); PS.afterPrinterGone(p, 'Sam Rivera'); } }
    if (k === 'remove_mine') { p = S.myPrint && S.printers.filter(function (x) { return x.id === S.myPrint.printerId; })[0]; if (p) { S.printers = S.printers.filter(function (x) { return x !== p; }); PS.addEntry({ kind: 'printers', who: 'Sam Rivera', day: null, time: '2:44 pm', lines: ['Removed the printer ' + p.name + '.'] }); PS.afterPrinterGone(p, 'Sam Rivera'); } }
    if (k === 'config_changed') { S.ops.push(PS.OPS.tough); PS.addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: '2:45 pm', lines: [PS.toughLine()] }); if (Object.keys(S.plate.slices).length) S.plate.configChangedAfter = true; }
    /* the chosen printer reports another nozzle fitted (fit:<size>:<flow>), or none yet (fit:none) */
    if (k.indexOf('fit:') === 0) {
      p = PS.targetPrinter() || PS.supportedPrinters()[0];
      if (p) {
        var a = k.split(':');
        if (a[1] === 'chosen') a = ['fit', String(S.plate.nozzle.size), PS.normFlow(S.plate.nozzle.size, S.plate.nozzle.flow)];
        if (a[1] === 'none') p.nozzleKnown = false;
        else { p.nozzleKnown = true; p.nozzle = parseFloat(a[1]); p.flow = PS.MODELS[p.model] && !PS.MODELS[p.model].flows ? 'std' : a[2]; }
      }
    }
    if (k === 'storage_card') S.plate.storageCard = true;
    if (k === 'signed') S.plate.signedWarn = true;
    if (k === 'filament_fail') S.filamentFail = true;
    if (k === 'unusable') S.unusable = true;
    if (k === 'alex_offline' || k === 'alex_online') { var a = S.connectors.filter(function (c) { return c.id === 'c-alex'; })[0]; if (a) { a.online = k === 'alex_online'; a.offlineSince = a.online ? null : '9:12 am'; } }
    PS.rerender(); PS.cfgRender(); PS.renderAdvanced();
  };

  /* ================================================================ the bar */
  /* the controls that make no sense in the chosen setup are hidden (an option or a group of
     options) or, when nothing is left in a menu, disabled */
  function fitBar() {
    ['#sc-states', '#sc-event'].forEach(function (sel) {
      var s = $(sel), any = false;
      Array.prototype.slice.call(s.querySelectorAll('optgroup, option')).forEach(function (o) {
        var want = o.getAttribute('data-setups'), group = o.parentNode.tagName === 'OPTGROUP' ? o.parentNode.getAttribute('data-setups') : null;
        var on = (!want || want.split(' ').indexOf(S.setup) >= 0) && (!group || group.split(' ').indexOf(S.setup) >= 0);
        o.hidden = !on; o.disabled = !on;
        if (on && o.tagName === 'OPTION' && o.value) any = true;
      });
      s.disabled = !any; s.parentNode.classList.toggle('sc-off', !any);
      s.parentNode.title = any ? '' : 'Nothing to set with ' + PS.SETUPS[S.setup].toLowerCase();
    });
  }
  PS.syncBar = function () {
    $('#sc-setup').value = S.setup; $('#sc-save').value = S.nextSave; $('#sc-add').value = S.nextAdd; $('#sc-model').value = S.addModel; $('#sc-pair').value = S.nextPair;
    fitBar();
  };
  function closeOverlays() { $('#config').hidden = true; $('#advanced').hidden = true; PS.placeIcon($('#wiz-header')); $('#notices').innerHTML = ''; }
  function start(name) {
    closeOverlays(); PS.cfgReset(); S.ppOpen = null;
    PS.startScenario(name); PS.startPanel(); PS.syncBar();
  }
  PS.start = start;
  function bindBar() {
    var sc = $('#sc-setup');
    Object.keys(PS.SETUPS).forEach(function (k) { var o = el('option', null, PS.SETUPS[k]); o.value = k; sc.appendChild(o); });
    sc.addEventListener('change', function () { start(sc.value); buildIndex(); history.replaceState(null, '', '#setup=' + sc.value); });
    $('#sc-width').addEventListener('change', function () { setWidth($('#sc-width').value); });
    $('#sc-save').addEventListener('change', function () { S.nextSave = $('#sc-save').value; });
    $('#sc-add').addEventListener('change', function () { S.nextAdd = $('#sc-add').value; });
    $('#sc-model').addEventListener('change', function () { S.addModel = $('#sc-model').value; });
    $('#sc-pair').addEventListener('change', function () { S.nextPair = $('#sc-pair').value; });
    $('#sc-states').addEventListener('change', function () { var v = $('#sc-states').value; if (v) PS.preset(v); $('#sc-states').value = ''; });
    $('#sc-event').addEventListener('change', function () { var v = $('#sc-event').value; if (v) PS.event(v); $('#sc-event').value = ''; });
    $('#sc-reset').addEventListener('click', function () { start(S.setup); history.replaceState(null, '', '#setup=' + S.setup); });
    $('#sc-hide').addEventListener('click', function () { $('#scenario').hidden = true; $('#sc-show').hidden = false; });
    $('#sc-show').addEventListener('click', function () { $('#scenario').hidden = false; $('#sc-show').hidden = true; });
    buildIndex();
    window.addEventListener('hashchange', fromHash);
  }

  /* ================================================================ the index of screens */
  function clickText(t, root) {
    var b = Array.prototype.slice.call((root || $('#wizard')).querySelectorAll('button')).filter(function (x) { return x.textContent.trim() === t && x.offsetParent !== null; })[0];
    if (b) b.click(); return b;
  }
  function sliceNow() { S.plate.slices[PS.targetKey()] = true; }
  function target(name) { var p = byName(name); if (p) PS.setTarget('p:' + p.id); }
  /* at the Send step, another printer chosen: the nozzle chosen stays */
  function targetKeep(name) { var p = byName(name); if (p) S.plate.target = 'p:' + p.id; }
  function nozzle(size, flow) { S.plate.nozzle = { size: size, flow: flow }; }
  function printerShown(n) { printerItem(n); var p = byName(n) || PS.supportedPrinters()[0]; PS.C.asked[p.id] = 'shown'; PS.cfgRender(); }
  function advOf(fid, pidv, sec) { PS.C.advSec = sec || 'print:Quality'; cfg('f:' + fid, { type: 'profile', pid: pidv, adv: true }); }
  /* choosing a file in Put back from a file: the file Download saved of the given History entry */
  function entryOn(day) { return S.history.filter(function (e) { return e.kind === 'save' && e.day === day; })[0] || S.history[S.history.length - 1]; }
  function chooseFile(day) { var e = entryOn(day); PS.cfgFromFile(PS.cfgFileName(e), PS.cfgFileText(e)); }
  function packed() { S.plate.places = PS.PACKED_PLACES.map(function (p) { return p.slice(); }); }
  function step(n) { PS.gotoStep(n); }
  function pop(row) { PS.openPop(); if (row) { var p = byName(row); S.ppOpen = p.id; if (p.ending) S.seenEndings[p.ending.id] = true; PS.renderIcon(); } }
  function cfg(sec, sub) { PS.openConfig(sec, sub); }
  /* change the open form's draft as a user would by typing, then draw the screen again */
  function draft(fn) { fn(PS.C.form.d); PS.cfgRender(); }
  function ask(key) { PS.C.confirm = key; PS.cfgRender(); }
  function conn(n) { var c = S.connectors.filter(function (x) { return x.name === n; })[0] || S.connectors[0]; return c.id; }
  function pid(n) { return (byName(n) || PS.supportedPrinters()[0]).id; }
  /* an item of the configuration: a printer's screen, a printer connector's screen, a profile's screen */
  function printerItem(n) { cfg('printers', { type: 'printer', id: pid(n) }); }
  function connItem(n) { cfg('printers', { type: 'connector', id: conn(n) }); }
  function profileOf(fid, pidv) { S.plate.filamentId = fid; S.plate.profileId = pidv; }
  function openPick(sel) { setTimeout(function () { var b = document.querySelector(sel + ' .pick-btn'); if (b) { b.click(); var l = b.parentNode.querySelector('.pick-list'); if (l) l.scrollIntoView({ block: 'nearest' }); } }, 0); }
  function addPrinter(connName, name, serial) {
    cfg('printers', { type: 'add', conn: conn(connName) });
    draft(function (d) { d.name = name; d.serial = serial; d.ip = '192.168.1.52'; d.code = '31415926'; });
    PS.C.form.run();
  }
  function profile(fid, pidv) { cfg('f:' + fid, { type: 'profile', pid: pidv }); }
  function search(d) { cfg('add-filament'); draft(function (x) { for (var k in d) x[k] = d[k]; }); }
  /* a change to the filament PETG's own values, not saved */
  function petgChanged() { cfg('f:d-petg'); draft(function (d) { d.name = 'Blue PETG'; }); }
  function saveNow() { PS.C.form.save(); }
  function setTyped(sel, v) { var i = document.querySelector(sel); if (i) { i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); } }

  /* each entry: id, label, the scenario it starts, what it does, and the setups it also opens in
     (#setup=<setup>&s=<id>); with none listed it opens only in its own */
  var ALL = ['none', 'one', 'several'], PRN = ['one', 'several'];
  var INDEX = [
    ['The main panel and the printer-status icon', [
      ['main', 'Parts step, the gear in the header', 'one', function () {}, ALL],
      ['icon-one-free', 'One printer: icon Free, its details as a list of one', 'one', function () { pop('Shop H2S'); }],
      ['icon-one-printing', 'One printer: icon Printing 61%', 'one', function () { PS.preset('printing'); pop('Shop H2S'); }],
      ['icon-one-waiting', 'One printer: icon Waiting (amber)', 'one', function () { PS.preset('waiting'); pop('Shop H2S'); }],
      ['icon-one-offline', 'One printer: icon Not connected', 'one', function () { PS.preset('offline'); pop('Shop H2S'); }],
      ['icon-one-badge', 'One printer: the badge of a last ending', 'one', function () { PS.preset('badge'); }],
      ['icon-none', 'No printer: icon and details as built', 'none', function () { pop(); }],
      ['icon-none-pair', 'No printer: "How to pair a printer" opens Printers with the pairing form', 'none', function () { pop(); clickText('How to pair a printer', $('#pstat-pop')); }],
      ['icon-r1', 'Several: rule 1, your own print is going', 'several', function () { PS.preset('r1'); pop(); }],
      ['icon-r1w', 'Several: rule 1, your own print waits for a person', 'several', function () { PS.preset('r1w'); pop(); }],
      ['icon-r2', 'Several: rule 2, "3 of 5 free", with the badge', 'several', function () { pop(); }],
      ['icon-r3', 'Several: rule 3, "None free"', 'several', function () { PS.preset('r3'); pop(); }],
      ['icon-r3w', 'Several: rule 3, "None free" in amber', 'several', function () { PS.preset('r3w'); pop(); }],
      ['icon-r4', 'Several: rule 4, "Not connected"', 'several', function () { PS.preset('r4'); pop(); }],
      ['details-row', 'Printer details: a row opened (last ending seen, badge gone)', 'several', function () { pop('Garage H2S'); }],
      ['details-printing-row', 'Printer details: a printing printer opened', 'several', function () { pop('Shop H2S'); }],
      ['details-offline-row', 'Printer details: a printer whose printer connector is offline, opened', 'offline', function () { pop('Alex\'s X1C'); }]
    ]],
    ['Parts, Settings, Layout and Preview steps', [
      ['parts-upload', 'Parts, in a browser tab: the upload area and "Read STL files in"', 'one', function () { setWidth('tab'); step('parts'); }, ALL],
      ['settings', 'Settings: Filament, Printer, Nozzle, Profile, and the Orca print settings taken', 'several', function () { step('settings'); }, ALL],
      ['settings-printer-open', 'Settings: the Printer menu opened, each printer\'s fitted nozzle', 'several', function () { step('settings'); openPick('#settings-body .field:nth-child(2)'); }],
      ['settings-nozzle-open', 'Settings: the Nozzle menu opened, the fitted one marked "on Shop H2S now"', 'one', function () { step('settings'); openPick('#settings-body .field:nth-child(3)'); }, PRN],
      ['settings-nozzle-unknown', 'Settings: a printer that has not reported its nozzle (Shop P1S), none marked, the first chosen', 'several', function () { target('Shop P1S'); step('settings'); openPick('#settings-body .field:nth-child(3)'); }],
      ['settings-fine', 'Settings: a Thin profile on a 0.4 mm nozzle takes Orca\'s 0.16 mm print settings (Pulley)', 'one', function () { profileOf('d-petg', 'd-petg-pulley'); target('Shop H2S'); nozzle(0.4, 'std'); step('settings'); }],
      ['settings-only', 'Settings: a 0.2 mm nozzle has nothing thinner, so Thin prints as Medium (Pulley)', 'none', function () { profileOf('d-petg', 'd-petg-pulley'); PS.setTarget('d:' + PS.pkey('H2S', 0.2, 'std')); step('settings'); }],
      ['settings-none', 'Settings, no printer: Printer type for a download, the catalog\'s nozzles opened', 'none', function () { step('settings'); openPick('#settings-body .field:nth-child(3)'); }],
      ['settings-flow', 'Settings: a profile that sets a value for one nozzle flow only (Warm)', 'several', function () { target('Garage H2S'); nozzle(0.4, 'std'); S.plate.profileId = 'g-warm0001'; step('settings'); }],
      ['settings-notfit', 'Settings: a filament that does not fit, greyed in the Filament menu', 'several', function () { target('Alex\'s A1'); step('settings'); openPick('#settings-body .field:nth-child(1)'); }],
      ['settings-lost', 'Settings: a profile holding a setting PenguinSlicer no longer has', 'several', function () { S.plate.profileId = 'g-lowfan1'; step('settings'); }],
      ['layout-line', 'Layout: the printer and the nozzle in the summary, the sizes under the view', 'several', function () { step('layout'); }, ALL],
      ['layout-redrawn', 'Layout: redrawn for Alex\'s X1C, instances kept from the centre', 'several', function () { target('Alex\'s X1C'); step('layout'); }],
      ['layout-default', 'Layout: no printer, the built-in default\'s printer type', 'none', function () { step('layout'); }],
      ['layout-removed', 'Layout: the target removed by another user', 'several', function () { target('Garage H2S'); step('layout'); PS.event('remove_target'); }],
      ['preview-line', 'Preview: sliced, the printer and the nozzle in the summary', 'several', function () { sliceNow(); step('preview'); }, ALL]
    ]],
    ['The Send step', [
      ['send-printing', 'Chosen printer printing (another user\'s print), with the blue line', 'several', function () { sliceNow(); step('send'); }],
      ['send-menu', 'The printer choice opened: every state, greyed rows, For download', 'several', function () { sliceNow(); step('send'); openPick('#send-body'); }],
      ['send-free', 'A free printer: the plate-clear line naming the place', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); }],
      ['send-one-free', 'One printer, free: the name as plain text', 'one', function () { sliceNow(); step('send'); }],
      ['send-one-mismatch', 'One printer: another nozzle fitted, Send off, "Fit the 0.6 mm High Flow nozzle", Slice for the fitted one instead', 'one', function () { sliceNow(); PS.event('fit:0.4:std'); step('send'); }],
      ['send-one-swapped', 'One printer: the printer now reports the nozzle chosen, Send on by itself', 'one', function () { sliceNow(); PS.event('fit:0.4:std'); step('send'); PS.event('fit:chosen'); }],
      ['send-one-instead', 'One printer: "Slice for the 0.4 mm standard nozzle instead", back through slicing', 'one', function () { sliceNow(); PS.event('fit:0.4:std'); step('send'); clickText('Slice for the 0.4 mm standard nozzle instead'); }],
      ['send-one-unknown', 'One printer: no nozzle reported yet, Send off', 'one', function () { sliceNow(); PS.event('fit:none'); step('send'); }],
      ['send-flow-not-reported', 'A printer that does not report its nozzle flow (Shop P1S)', 'several', function () { PS.event('nozzle_known'); target('Shop P1S'); sliceNow(); step('send'); }],
      ['send-no-hf', 'Switched to a printer type with no High Flow nozzle (Alex\'s A1) with a High Flow nozzle chosen', 'several', function () { packed(); sliceNow(); S.plate.sliceFrom = S.plate.target; targetKeep('Alex\'s A1'); step('send'); }],
      ['send-screen', 'Printing a print started on the printer\'s screen (no sender)', 'several', function () { PS.preset('screen'); sliceNow(); step('send'); }],
      ['send-waiting', 'Printing, waiting for a person', 'several', function () { PS.preset('waitShop'); sliceNow(); step('send'); }],
      ['send-notconn', 'Not connected: the four amber lines', 'offline', function () { target('Alex\'s X1C'); sliceNow(); step('send'); }],
      ['send-same', 'Switched to a printer of the same printer type: the same slice is sent', 'several', function () { sliceNow(); targetKeep('Garage H2S'); step('send'); }],
      ['send-slice-again', 'Switched to another printer type, every instance fits: Slice for', 'several', function () { packed(); sliceNow(); S.plate.sliceFrom = S.plate.target; targetKeep('Alex\'s X1C'); step('send'); }],
      ['send-lay-out', 'Switched to another printer type, instances do not fit: Lay out for', 'several', function () { sliceNow(); S.plate.sliceFrom = S.plate.target; targetKeep('Alex\'s X1C'); step('send'); }],
      ['send-laid-out', 'After Lay out for: the Layout step with Go back', 'several', function () { sliceNow(); S.plate.sliceFrom = S.plate.target; targetKeep('Alex\'s X1C'); step('send'); clickText('Lay out for Alex\'s X1C'); }],
      ['send-settings', 'Switched printer with a setting the other printer does not allow', 'several', function () { packed(); nozzle(0.4, 'std'); S.plate.changes.outer_wall_acceleration = 20000; sliceNow(); S.plate.sliceFrom = S.plate.target; targetKeep('Alex\'s A1'); step('send'); }],
      ['send-filament', 'A filament that does not fit a printer (Black PPA): its row greyed', 'several', function () { S.plate.filamentId = 'g-blackppa'; S.plate.profileId = 'g-blackppa-std'; sliceNow(); step('send'); openPick('#send-body'); }],
      ['send-refusal', 'The printer now reports another nozzle than the profile\'s: Send off', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('fit:0.4:std'); }],
      ['send-storage', 'A model that needs a storage card reports none (Shop P1S)', 'several', function () { PS.event('nozzle_known'); profileOf('d-petg', 'g-warm0001'); target('Shop P1S'); sliceNow(); PS.event('storage_card'); step('send'); }],
      ['send-signed', 'The amber warning: may not take commands from PenguinSlicer', 'several', function () { PS.event('nozzle_known'); profileOf('d-petg', 'g-warm0001'); target('Shop P1S'); sliceNow(); PS.event('signed'); step('send'); }],
      ['send-download', 'A printer type for download chosen: Download only', 'several', function () { PS.setTarget('d:X1 Carbon|0.4|std'); sliceNow(); step('send'); }],
      ['send-none', 'No printer: "This Onshape group has no printer yet.", Download on', 'none', function () { sliceNow(); step('send'); }],
      ['send-card', 'After Send: the print card naming the printer', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); clickText('Send to Garage H2S', $('#wiz-nav')); }],
      ['send-target-removed', 'The chosen printer removed by another user at the Send step', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('remove_target'); }],
      ['send-config-changed', 'The configuration changed after these parts were sliced', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('config_changed'); }]
    ]],
    ['The configuration area', [
      ['area', 'The area opens on Printers: the band, the list of sections', 'several', function () { cfg(); }, ALL],
      ['area-menu', 'Below 480 px: the menu of sections, opened from the section\'s name in the band', 'several', function () { cfg(); setTimeout(function () { var b = document.querySelector('#cfg-line .cfg-menu-btn'); if (b) b.click(); }, 0); }, ALL],
      ['area-empty', 'The area of an Onshape group with nothing changed', 'none', function () { cfg(); }],
      ['area-unusable', 'A saved configuration that cannot be used', 'one', function () { S.unusable = true; cfg(); }, ALL],
      ['printers', 'Printers: the printer connectors and their printers, For download', 'several', function () { cfg('printers'); }, ALL],
      ['printers-empty', 'Printers: no printer connector yet', 'none', function () { cfg('printers'); }],
      ['printers-offline', 'Printers: a printer connector offline', 'offline', function () { cfg('printers'); }],
      ['printers-unsupported', 'Printers: printers PenguinSlicer does not support, a lost printer type', 'unsupported', function () { cfg('printers'); }],
      ['printer', 'A printer: asking its printer connector for the serial number, IP address and access code, then shown', 'one', function () { printerItem('Shop H2S'); }, PRN],
      ['printer-shown', 'A printer: the three values shown whole, its nozzles, the one on it now', 'one', function () { printerShown('Shop H2S'); }, PRN],
      ['printer-offline', 'A printer whose printer connector is not connected: the values cannot be shown', 'offline', function () { printerItem('Alex\'s X1C'); }],
      ['printer-fitted-unknown', 'A printer: no nozzle reported yet (Shop P1S)', 'several', function () { printerShown('Shop P1S'); }],
      ['printer-unsupported', 'A printer PenguinSlicer does not support', 'several', function () { printerShown('Shop H2D'); }],
      ['nozzle-add', 'Adding a nozzle: a new row with two menus, Changes not saved', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.nozzles.push({ size: '0.8', flow: 'std' }); }); }, PRN],
      ['nozzle-add-taken', 'Adding a nozzle the printer already has: the refusal', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.nozzles.push({ size: '0.4', flow: 'std' }); }); }],
      ['nozzle-remove', 'Removing a nozzle: the row gone, Changes not saved', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.nozzles.splice(2, 1); }); }],
      ['rename', 'A printer\'s name taken', 'several', function () { printerShown('Garage H2S'); draft(function (d) { d.name = 'Shop H2S'; }); }],
      ['change-code', 'Changing the access code in its field', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.code = '4188027'; }); }, PRN],
      ['change-code-saved', 'After Save: the printer connector trying the new access code, then the result', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.code = '4188027'; }); saveNow(); }, PRN],
      ['change-ip', 'Changing the IP address in its field', 'one', function () { printerShown('Shop H2S'); draft(function (d) { d.ip = ''; }); }, PRN],
      ['remove-printer', 'Removing a printer: the question in place of the foot', 'several', function () { printerItem('Garage H2S'); ask('removePrinter'); }, PRN],
      ['remove-printing', 'Removing a printer that is printing: the question', 'several', function () { printerItem('Shop H2S'); ask('removePrinter'); }],
      ['removed-printer', 'Removed: the message, the printer gone, back on Printers', 'several', function () { printerItem('Garage H2S'); ask('removePrinter'); clickText('Remove', $('.cfg-confirm')); }, PRN],
      ['connector', 'A printer connector: its form', 'several', function () { connItem('Shop'); }, PRN],
      ['remove-conn', 'Removing a printer connector (online): the question', 'several', function () { connItem('Alex\'s house'); ask('removeConn'); }, PRN],
      ['remove-conn-offline', 'Removing a printer connector that is offline: the question', 'offline', function () { connItem('Alex\'s house'); ask('removeConn'); }],
      ['removed-conn', 'Removed a printer connector: the message', 'offline', function () { connItem('Alex\'s house'); ask('removeConn'); clickText('Remove', $('.cfg-confirm')); }],
      ['pair', 'The task Add a printer connector', 'several', function () { cfg('printers', { type: 'pair' }); }, ALL],
      ['pair-wrong', 'Add a printer connector: a wrong code', 'several', function () { S.nextPair = 'wrong'; PS.syncBar(); cfg('printers', { type: 'pair' }); draft(function (d) { d.code = 'K7M2Q9'; d.name = 'Library'; }); PS.C.form.run(); }, ALL],
      ['pair-done', 'Add a printer connector: paired, back on Printers', 'several', function () { cfg('printers', { type: 'pair' }); draft(function (d) { d.code = 'K7M2Q9'; d.name = 'Library'; }); PS.C.form.run(); }, ALL],
      ['add', 'The task Add a printer', 'several', function () { cfg('printers', { type: 'add', conn: conn('Shop') }); }, PRN],
      ['add-checking', 'Add a printer: the check running, then added (H2S)', 'several', function () { addPrinter('Shop', 'Shop H2S 2', '0938AC5H4J8P'); }],
      ['add-believed', 'Added: a believed model, with the first-prints line', 'several', function () { S.addModel = 'P1S'; PS.syncBar(); addPrinter('Shop', 'Garage P1S', '01P00A3B9K22'); }],
      ['add-two', 'Added: a printer with two nozzles (not supported)', 'several', function () { S.addModel = 'H2D'; PS.syncBar(); addPrinter('Shop', 'Garage H2D', '0948BB1C2D3E'); }],
      ['add-unknown', 'Added: a printer that has not told its model', 'several', function () { S.addModel = 'not_known'; PS.syncBar(); addPrinter('Shop', 'Garage printer', 'ZZ9000ABCD12'); }],
      ['add-rejected', 'Add a printer: the access code rejected', 'several', function () { S.nextAdd = 'rejected'; PS.syncBar(); addPrinter('Shop', 'Garage X1C', '00M09A1B2C3D'); }],
      ['add-offline', 'Add a printer: the printer connector offline', 'offline', function () { addPrinter('Alex\'s house', 'Alex\'s P1S', '01P00A3B9K22'); }],
      ['add-timeout', 'Add a printer: not finished in 10 minutes', 'several', function () { S.nextAdd = 'timeout'; PS.syncBar(); addPrinter('Shop', 'Garage X1C', '00M09A1B2C3D'); }],
      ['dup', 'The warning that one printer may be on two printer connectors', 'several', function () { S.addModel = 'H2S'; PS.syncBar(); addPrinter('Alex\'s house', 'Big H2S', '0938AC5H3K9D'); }],
      ['download-add', 'The task Add a printer type for download', 'several', function () { cfg('printers', { type: 'addDl' }); draft(function (d) { d.model = 'A1 mini'; }); }],
      ['download-remove', 'Removing a printer type for download: the question in its row', 'several', function () { cfg('printers'); ask('dl:X1 Carbon|0.4|std'); }],
      ['filament', 'A filament: its profiles, then This filament', 'several', function () { cfg('f:d-petg'); }, ALL],
      ['filament-remove', 'Removing a filament: the question in place of the foot', 'several', function () { cfg('f:g-blackppa'); ask('removeFilament'); }],
      ['leave-back', 'Leaving a profile with changes not saved by its back button: the question', 'several', function () { profile('d-petg', 'd-petg-structural'); draft(function (d) { d.name = 'Structural 2'; }); clickText('‹ PETG', $('#config')); }, ALL],
      ['leave-section', 'Leaving PETG with changes not saved for another section: the same question', 'several', function () { petgChanged(); PS.cfgGuarded(function () { PS.cfgGo('history'); }); }, ALL],
      ['leave-close', 'Leaving PETG with changes not saved by Close: the same question', 'several', function () { petgChanged(); clickText('Close', $('#config')); }, ALL],
      ['leave-task', 'Leaving the task Add a printer connector with a code typed: Leave or Keep going', 'several', function () { cfg('printers', { type: 'pair' }); draft(function (d) { d.code = 'K7M2Q9'; }); clickText('Close', $('#config')); }, ALL],
      ['search', 'Add a filament: the search', 'several', function () { search({}); }, ALL],
      ['search-typed', 'Add a filament: "petg bambu" typed, one ticked', 'several', function () { search({ ticked: { 'Bambu PETG HF': true }, q: 'petg bambu' }); }, ALL],
      ['search-all', 'Add a filament: All printers', 'several', function () { search({ material: 'PA-CF', printer: 'all' }); }, ALL],
      ['search-empty', 'Add a filament: nothing matches', 'several', function () { search({ q: 'nylon glow' }); }, ALL],
      ['profile', 'A profile: name, what it is for, Layers, What it changes, Edit advanced settings', 'several', function () { profile('d-petg', 'd-petg-structural'); }, ALL],
      ['profile-same-name', 'Structural of PA6-CF: the other profile named Structural', 'several', function () { profile('g-pa6cf001', 'g-pa6-strong'); }, PRN],
      ['profile-adv', 'A profile\'s advanced settings: the groups of settings in place of the sections', 'several', function () { advOf('d-petg', 'd-petg-structural', 'print:Strength'); }, ALL],
      ['profile-adv-menu', 'Below 480 px: the menu of the groups of settings in the band', 'several', function () { advOf('d-petg', 'd-petg-structural', 'print:Strength'); setTimeout(function () { var b = document.querySelector('#cfg-line .cfg-menu-btn'); if (b) b.click(); }, 0); }, ALL],
      ['profile-adv-flow', 'Advanced settings, Filament: a value for each nozzle flow (Warm)', 'several', function () { advOf('d-petg', 'g-warm0001', 'filament:Filament'); }],
      ['profile-adv-changed', 'Advanced settings: a value changed from Orca\'s, Changes not saved', 'several', function () { advOf('d-petg', 'd-petg-structural', 'print:Strength'); draft(function (d) { d.vals.top_shell_layers = 7; }); }, ALL],
      ['profile-adv-back', 'Back to the profile with changes not saved: kept, its foot says so', 'several', function () { advOf('d-petg', 'd-petg-structural', 'print:Strength'); draft(function (d) { d.vals.top_shell_layers = 7; }); clickText('‹ Structural', $('#config')); }, ALL],
      ['profile-ceiling', 'Advanced settings: a temperature past the ceiling refused, the range note', 'several', function () { advOf('d-petg', 'g-warm0001', 'filament:Filament'); setTyped('[data-k=nozzle_temperature] input', '2400'); }],
      ['profile-lost', 'A saved setting PenguinSlicer no longer has, Drop this setting', 'several', function () { profile('d-petg', 'g-lowfan1'); }],
      ['profile-gflex', 'G-Flex PETG\'s Standard, a profile of the same shape', 'several', function () { profile('d-gflex', 'd-gflex-standard'); }],
      ['profile-remove', 'Removing a profile: the question in place of the foot', 'several', function () { profile('d-petg', 'g-lowfan1'); ask('removeProfile'); }],
      ['add-profile', 'The task Add a profile, from a filament', 'several', function () { cfg('f:d-petg', { type: 'addProfile' }); }, ALL],
      ['history', 'History: Put back from a file, entries with Put back and Download', 'several', function () { cfg('history'); }, PRN],
      ['history-download', 'Download: the line after it', 'several', function () { cfg('history'); clickText('Download', $('#cfg-body')); }, PRN],
      ['history-putback', 'Put back: the question', 'several', function () { cfg('history'); clickText('Put back'); }],
      ['history-putback-done', 'Put back: done', 'several', function () { cfg('history'); clickText('Put back'); clickText('Put back'); }],
      ['history-file', 'Put back from a file: what it holds, when it was saved, the question', 'several', function () { cfg('history'); chooseFile('Tue Dec 15'); }, PRN],
      ['history-file-done', 'Put back from a file: done, a new entry', 'several', function () { cfg('history'); chooseFile('Tue Dec 15'); clickText('Put back', $('.cfg-fromfile')); }, PRN],
      ['history-file-refused', 'Put back from a file: a file that is not a PenguinSlicer configuration', 'several', function () { cfg('history'); PS.cfgFromFile('robot-parts.csv', 'part,qty\nBearing Block,4'); }, ALL],
      ['history-empty', 'History: no changes yet', 'none', function () { cfg('history'); }]
    ]],
    ['Advanced settings and Save as profile', [
      ['adv', 'Advanced settings: the two tabs', 'several', function () { step('settings'); PS.openAdvanced('print'); }],
      ['adv-filament', 'The Filament tab with a change for one nozzle flow and the range note', 'several', function () { S.plate.changes.nozzle_temperature = 280; step('settings'); PS.openAdvanced('filament'); }],
      ['adv-ceiling', 'The Filament tab: a temperature past the ceiling refused', 'several', function () { step('settings'); PS.openAdvanced('filament'); setTyped('[data-k=nozzle_temperature] input', '2400'); }],
      ['adv-save', 'Save as profile: the dialog', 'several', function () { S.plate.changes.fan_min_speed = 5; S.plate.changes.nozzle_temperature = 255; S.plate.changes.layer_height = 0.2; step('settings'); PS.openAdvanced('filament'); clickText('Save as profile'); }],
      ['adv-save-taken', 'Save as profile: a name taken', 'several', function () { S.plate.changes.fan_min_speed = 5; step('settings'); PS.openAdvanced('filament'); clickText('Save as profile'); setTyped('.save-dialog input[type=text]', 'Low fan'); }],
      ['adv-gflex', 'G-Flex PETG on the Filament tab, "Also set by Standard"', 'several', function () { S.plate.filamentId = 'd-gflex'; S.plate.profileId = 'd-gflex-standard'; step('settings'); PS.openAdvanced('filament'); }],
      ['adv-fail', 'The Filament tab when its values cannot be read', 'several', function () { S.filamentFail = true; step('settings'); PS.openAdvanced('filament'); }]
    ]],
    ['Saving', [
      ['conflict-other', 'Another user saved first (another item): Save again, Leave without saving', 'conflict', function () { S.nextSave = 'conflict_other'; PS.syncBar(); petgChanged(); saveNow(); }, ALL],
      ['conflict-same', 'Another user changed the same item', 'one', function () { S.nextSave = 'conflict_same'; PS.syncBar(); petgChanged(); saveNow(); }, ALL],
      ['conflict-removed', 'Another user removed the item', 'several', function () { S.nextSave = 'conflict_removed'; PS.syncBar(); cfg('f:g-blackppa'); draft(function (d) { d.name = 'Black PPA-CF'; }); saveNow(); }],
      ['save-refused', 'A save refused by the slice service\'s check', 'several', function () { S.nextSave = 'refused'; PS.syncBar(); advOf('d-petg', 'd-petg-structural', 'print:Quality'); draft(function (d) { d.vals.layer_height = 0.42; }); saveNow(); }],
      ['save-unreachable', 'The slice service not reachable during a save', 'several', function () { S.nextSave = 'unreachable'; PS.syncBar(); advOf('d-petg', 'd-petg-structural', 'print:Quality'); draft(function (d) { d.vals.layer_height = 0.42; }); saveNow(); }],
      ['save-as-conflict', 'Save as profile when another user saved first', 'conflict', function () { S.plate.changes.fan_min_speed = 5; step('settings'); PS.openAdvanced('filament'); clickText('Save as profile'); clickText('Replace Structural'); var r = document.querySelectorAll('.save-dialog input[type=radio]'); if (r[1]) { r[1].checked = true; r[1].dispatchEvent(new Event('change')); } setTimeout(function () { clickText('Save', $('.save-dialog')); }, 0); }]
    ]]
  ];
  PS.INDEX = INDEX;
  /* the setup a link opens a screen in: the chosen setup where the screen opens in it, else the screen's own */
  function setupFor(s, want) { return want && (PS.SETUP_OF[s[2]] === want || (s[4] && s[4].indexOf(want) >= 0)) ? want : PS.SETUP_OF[s[2]]; }
  /* the index follows the bar's Setup: each link opens its screen in the chosen setup where it can */
  function buildIndex() {
    var box = $('#sc-index-list'); box.innerHTML = '';
    INDEX.forEach(function (g) {
      box.appendChild(el('div', 'ix-head', g[0]));
      var ul = el('ul');
      g[1].forEach(function (s) {
        var li = el('li'), su = setupFor(s, S.setup), a = el('a', null, s[1]); a.href = '#setup=' + su + '&s=' + s[0]; li.appendChild(a);
        if (su !== S.setup) li.appendChild(el('span', 'ix-other', ' (' + PS.SETUPS[su] + ')'));
        ul.appendChild(li);
      });
      box.appendChild(ul);
    });
  }
  function jump(id, want) {
    var found = null;
    INDEX.forEach(function (g) { g[1].forEach(function (s) { if (s[0] === id) found = s; }); });
    if (!found) return false;
    var su = setupFor(found, want);
    start(su === PS.SETUP_OF[found[2]] ? found[2] : su);
    found[3]();
    buildIndex();
    return true;
  }
  PS.jump = jump;
  function fromHash() {
    var h = location.hash;
    var w = /[#&]w=(\w+)/.exec(h);
    if (w) setWidth(w[1]);
    var st = /[#&]setup=(\w+)/.exec(h), want = st && PS.SETUPS[st[1]] ? st[1] : null;
    var m = /[#&]s=([\w-]+)/.exec(h);
    if (m) jump(m[1], want);
    else if (want && want !== S.setup) { start(want); buildIndex(); }
  }
  PS.buildIndex = buildIndex;

  /* ================================================================ start */
  document.addEventListener('DOMContentLoaded', function () {
    PS.bindPanel(); bindBar();
    setWidth('320');
    start('several'); buildIndex();
    fromHash();
  });
})();
