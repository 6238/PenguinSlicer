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
    PS.renderAdvanced(); PS.cfgRender();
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
    if (k === 'config_changed') { S.ops.push(PS.OPS.tough); PS.addEntry({ kind: 'save', who: 'Alex Chen', day: null, time: '2:45 pm', lines: ['Changed the settings of Structural.'] }); if (Object.keys(S.plate.slices).length) S.plate.configChangedAfter = true; }
    /* the chosen printer reports another nozzle fitted (fit:<size>:<flow>), or none yet (fit:none) */
    if (k.indexOf('fit:') === 0) {
      p = PS.targetPrinter() || PS.supportedPrinters()[0];
      if (p) {
        var a = k.split(':');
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
    closeOverlays(); C = PS.C; C.results = {}; C.additions = []; C.form = null; S.ppOpen = null;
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
  function target(name) { var p = byName(name); if (p) S.plate.target = 'p:' + p.id; }
  function packed() { S.plate.places = PS.PACKED_PLACES.map(function (p) { return p.slice(); }); }
  function step(n) { PS.gotoStep(n); }
  function pop(row) { PS.openPop(); if (row) { var p = byName(row); S.ppOpen = p.id; if (p.ending) S.seenEndings[p.ending.id] = true; PS.renderIcon(); } }
  function cfg(sec, sub) { PS.openConfig(sec); if (sub) PS.cfgGo(sec, sub); }
  function form(f) { PS.C.form = f; PS.cfgRender(); }
  function conn(n) { var c = S.connectors.filter(function (x) { return x.name === n; })[0] || S.connectors[0]; return c.id; }
  function pid(n) { return (byName(n) || PS.supportedPrinters()[0]).id; }
  /* an item of the configuration: a printer's screen, a printer connector's screen */
  function printerItem(n) { cfg('printers', { type: 'printer', id: pid(n) }); }
  function connItem(n) { cfg('printers', { type: 'connector', id: conn(n) }); }
  function profileOf(fid, pidv) { S.plate.filamentId = fid; S.plate.profileId = pidv; }
  function openPick(sel) { setTimeout(function () { var b = document.querySelector(sel + ' .pick-btn'); if (b) { b.click(); var l = b.parentNode.querySelector('.pick-list'); if (l) l.scrollIntoView({ block: 'nearest' }); } }, 0); }
  function addPrinter(connName, name, serial) {
    cfg('printers'); form({ type: 'add', conn: conn(connName), name: name, serial: serial, ip: '192.168.1.52', code: '31415926' }); clickText('Add printer');
  }
  function profile(fid, pidv) { cfg('profiles', { type: 'profile', fid: fid, pid: pidv }); }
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
    ['Settings and Layout steps', [
      ['settings-nozzle', 'Settings: the grey line naming the nozzle the profile is for (PA6-CF, Strong)', 'one', function () { profileOf('g-pa6cf001', 'g-pa6-strong'); step('settings'); }],
      ['settings-flow', 'Settings: the grey line of a profile set for one nozzle flow only (Warm)', 'several', function () { target('Alex\'s X1C'); S.plate.profileId = 'g-warm0001'; step('settings'); }],
      ['settings-notfit', 'Settings: a filament that does not fit, greyed in the Filament menu', 'several', function () { target('Alex\'s A1'); step('settings'); openPick('#settings-body'); }],
      ['settings-lost', 'Settings: a profile holding a setting PenguinSlicer no longer has', 'several', function () { S.plate.profileId = 'g-lowfan1'; step('settings'); }],
      ['layout-menu', 'Layout: the line of figures with the printer choice', 'several', function () { step('layout'); }],
      ['layout-menu-open', 'Layout: the printer choice opened', 'several', function () { step('layout'); openPick('#layout-body'); }],
      ['layout-redrawn', 'Layout: redrawn for Alex\'s X1C, instances kept from the centre', 'several', function () { target('Alex\'s X1C'); step('layout'); }],
      ['layout-one', 'Layout: one printer, its name as plain text', 'one', function () { step('layout'); }],
      ['layout-default', 'Layout: no printer, the built-in default\'s printer type', 'none', function () { step('layout'); }],
      ['layout-sliced', 'Layout: after a slice, the name as plain text', 'several', function () { sliceNow(); step('layout'); }],
      ['layout-removed', 'Layout: the target removed by another user', 'several', function () { target('Garage H2S'); step('layout'); PS.event('remove_target'); }]
    ]],
    ['The Send step', [
      ['send-printing', 'Chosen printer printing (another user\'s print), with the blue line', 'several', function () { sliceNow(); step('send'); }],
      ['send-menu', 'The printer choice opened: every state, greyed rows, For download', 'several', function () { sliceNow(); step('send'); openPick('#send-body'); }],
      ['send-free', 'A free printer: the plate-clear line naming the place', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); }],
      ['send-one-free', 'One printer, free: the name as plain text', 'one', function () { sliceNow(); step('send'); }],
      ['send-one-mismatch', 'One printer: it reports another nozzle than the profile\'s, Send off', 'one', function () { PS.event('fit:0.6:std'); sliceNow(); step('send'); }],
      ['send-one-named', 'One printer: the profile names a kept nozzle (PA6-CF only), the reminder', 'one', function () { profileOf('g-pa6cf001', 'g-pa6-strong'); PS.event('fit:0.6:std'); sliceNow(); step('send'); }],
      ['send-one-unknown', 'One printer: no nozzle reported yet, Send off', 'one', function () { PS.event('fit:none'); sliceNow(); step('send'); }],
      ['send-flow-not-reported', 'A printer that does not report its nozzle flow (Shop P1S)', 'several', function () { PS.event('nozzle_known'); profileOf('d-petg', 'g-warm0001'); target('Shop P1S'); sliceNow(); step('send'); }],
      ['send-screen', 'Printing a print started on the printer\'s screen (no sender)', 'several', function () { PS.preset('screen'); sliceNow(); step('send'); }],
      ['send-waiting', 'Printing, waiting for a person', 'several', function () { PS.preset('waitShop'); sliceNow(); step('send'); }],
      ['send-notconn', 'Not connected: the four amber lines', 'offline', function () { target('Alex\'s X1C'); sliceNow(); step('send'); }],
      ['send-same', 'Switched to a printer of the same printer type: the same slice is sent', 'several', function () { sliceNow(); target('Garage H2S'); step('send'); }],
      ['send-slice-again', 'Switched to another printer type, every instance fits: Slice for', 'several', function () { packed(); sliceNow(); S.plate.sliceFrom = S.plate.target; target('Alex\'s X1C'); step('send'); }],
      ['send-lay-out', 'Switched to another printer type, instances do not fit: Lay out for', 'several', function () { sliceNow(); S.plate.sliceFrom = S.plate.target; target('Alex\'s X1C'); step('send'); }],
      ['send-laid-out', 'After Lay out for: the Layout step with Go back', 'several', function () { sliceNow(); S.plate.sliceFrom = S.plate.target; target('Alex\'s X1C'); step('send'); clickText('Lay out for Alex\'s X1C'); }],
      ['send-settings', 'Switched printer with a setting the other printer does not allow', 'several', function () { packed(); S.plate.changes.hot_plate_temp = 115; sliceNow(); S.plate.sliceFrom = S.plate.target; target('Alex\'s X1C'); step('send'); }],
      ['send-filament', 'A filament that does not fit a printer (Black PPA): its row greyed', 'several', function () { S.plate.filamentId = 'g-blackppa'; S.plate.profileId = 'g-blackppa-std'; sliceNow(); step('send'); openPick('#send-body'); }],
      ['send-refusal', 'The printer now reports another nozzle than the profile\'s: Send off', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('fit:0.4:std'); }],
      ['send-storage', 'A model that needs a storage card reports none (Shop P1S)', 'several', function () { PS.event('nozzle_known'); profileOf('d-petg', 'g-warm0001'); target('Shop P1S'); sliceNow(); PS.event('storage_card'); step('send'); }],
      ['send-signed', 'The amber warning: may not take commands from PenguinSlicer', 'several', function () { PS.event('nozzle_known'); profileOf('d-petg', 'g-warm0001'); target('Shop P1S'); sliceNow(); PS.event('signed'); step('send'); }],
      ['send-download', 'A printer type for download chosen: Download only', 'several', function () { S.plate.target = 'd:X1 Carbon|0.4|std'; sliceNow(); step('send'); }],
      ['send-none', 'No printer of this Onshape group can be sent to', 'none', function () { sliceNow(); step('send'); }],
      ['send-card', 'After Send: the print card naming the printer', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); clickText('Send to Garage H2S', $('#wiz-nav')); }],
      ['send-target-removed', 'The chosen printer removed by another user at the Send step', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('remove_target'); }],
      ['send-config-changed', 'The configuration changed after these parts were sliced', 'several', function () { target('Garage H2S'); sliceNow(); step('send'); PS.event('config_changed'); }]
    ]],
    ['The configuration area', [
      ['area', 'The area opens on Printers: its band, the line of where you are, the sections', 'several', function () { cfg(); }, ALL],
      ['area-empty', 'The area of an Onshape group with nothing changed', 'none', function () { cfg(); }],
      ['area-unusable', 'A saved configuration that cannot be used', 'one', function () { S.unusable = true; cfg(); }, ALL],
      ['printers', 'Printers: the printer connectors and their printers, For download', 'several', function () { cfg('printers'); }, ALL],
      ['printers-empty', 'Printers: no printer connector yet', 'none', function () { cfg('printers'); }],
      ['printers-offline', 'Printers: a printer connector offline', 'offline', function () { cfg('printers'); }],
      ['printers-unsupported', 'Printers: printers PenguinSlicer does not support, a lost printer type', 'unsupported', function () { cfg('printers'); }],
      ['printer', 'A printer\'s screen: the nozzles kept for it, the one fitted now', 'one', function () { printerItem('Shop H2S'); }, PRN],
      ['printer-fitted-two', 'A printer\'s screen: the fitted nozzle matches two kept nozzles', 'one', function () { PS.event('fit:0.6:std'); printerItem('Shop H2S'); }],
      ['printer-fitted-unknown', 'A printer\'s screen: no nozzle reported yet (Shop P1S)', 'several', function () { printerItem('Shop P1S'); }],
      ['printer-unsupported', 'A printer\'s screen: a printer PenguinSlicer does not support', 'several', function () { printerItem('Shop H2D'); }],
      ['nozzle-add', 'Adding a nozzle to a printer', 'one', function () { printerItem('Shop H2S'); form({ type: 'addNozzle', id: pid('Shop H2S'), size: '0.4', flow: 'hf', name: '' }); }, PRN],
      ['nozzle-remove', 'Removing a kept nozzle: the question', 'one', function () { printerItem('Shop H2S'); form({ type: 'removeNozzle', id: pid('Shop H2S'), i: 1 }); }],
      ['connector', 'A printer connector\'s screen', 'several', function () { connItem('Shop'); }, PRN],
      ['pair', 'Pairing a printer connector: the form', 'several', function () { cfg('printers'); form({ type: 'pair', code: '', name: '' }); }, ALL],
      ['pair-wrong', 'Pairing: a wrong code', 'several', function () { S.nextPair = 'wrong'; PS.syncBar(); cfg('printers'); form({ type: 'pair', code: 'K7M2Q9', name: 'Library' }); clickText('Pair'); }, ALL],
      ['pair-done', 'Pairing: paired', 'several', function () { cfg('printers'); form({ type: 'pair', code: 'K7M2Q9', name: 'Library' }); clickText('Pair'); }, ALL],
      ['add', 'Adding a printer: the form', 'several', function () { cfg('printers'); form({ type: 'add', conn: conn('Shop'), name: '', serial: '', ip: '', code: '' }); }, PRN],
      ['add-checking', 'Adding a printer: the check running, then added (H2S)', 'several', function () { addPrinter('Shop', 'Shop H2S 2', '0938AC5H4J8P'); }],
      ['add-believed', 'Added: a believed model, with the first-prints line', 'several', function () { S.addModel = 'P1S'; PS.syncBar(); addPrinter('Shop', 'Garage P1S', '01P00A3B9K22'); }],
      ['add-two', 'Added: a printer with two nozzles (not supported)', 'several', function () { S.addModel = 'H2D'; PS.syncBar(); addPrinter('Shop', 'Garage H2D', '0948BB1C2D3E'); }],
      ['add-unknown', 'Added: a printer that has not told its model', 'several', function () { S.addModel = 'not_known'; PS.syncBar(); addPrinter('Shop', 'Garage printer', 'ZZ9000ABCD12'); }],
      ['add-rejected', 'Adding: the access code rejected', 'several', function () { S.nextAdd = 'rejected'; PS.syncBar(); addPrinter('Shop', 'Garage X1C', '00M09A1B2C3D'); }],
      ['add-offline', 'Adding: the printer connector offline', 'offline', function () { addPrinter('Alex\'s house', 'Alex\'s P1S', '01P00A3B9K22'); }],
      ['add-timeout', 'Adding: not finished in 10 minutes', 'several', function () { S.nextAdd = 'timeout'; PS.syncBar(); addPrinter('Shop', 'Garage X1C', '00M09A1B2C3D'); }],
      ['dup', 'The warning that one printer may be on two printer connectors', 'several', function () { S.addModel = 'H2S'; PS.syncBar(); addPrinter('Alex\'s house', 'Big H2S', '0938AC5H3K9D'); }],
      ['rename', 'Renaming a printer, the name taken', 'several', function () { printerItem('Garage H2S'); form({ type: 'renamePrinter', id: pid('Garage H2S'), value: 'Shop H2S' }); }],
      ['change-code', 'Changing the access code', 'several', function () { printerItem('Garage H2S'); form({ type: 'code', id: pid('Garage H2S'), value: '' }); }, PRN],
      ['change-ip', 'Changing the IP address', 'several', function () { printerItem('Garage H2S'); form({ type: 'ip', id: pid('Garage H2S'), value: '' }); }, PRN],
      ['remove-printer', 'Removing a printer: the question', 'several', function () { printerItem('Garage H2S'); form({ type: 'removePrinter', id: pid('Garage H2S') }); }, PRN],
      ['remove-printing', 'Removing a printer that is printing: the question', 'several', function () { printerItem('Shop H2S'); form({ type: 'removePrinter', id: pid('Shop H2S') }); }],
      ['removed-printer', 'Removed: the message, the printer gone, back on Printers', 'several', function () { printerItem('Garage H2S'); form({ type: 'removePrinter', id: pid('Garage H2S') }); clickText('Remove', $('.cfg-confirm')); }, PRN],
      ['remove-conn', 'Removing a printer connector (online): the question', 'several', function () { connItem('Alex\'s house'); form({ type: 'removeConn', id: conn('Alex\'s house') }); }, PRN],
      ['remove-conn-offline', 'Removing a printer connector that is offline: the question', 'offline', function () { connItem('Alex\'s house'); form({ type: 'removeConn', id: conn('Alex\'s house') }); }],
      ['removed-conn', 'Removed a printer connector: the message', 'offline', function () { connItem('Alex\'s house'); form({ type: 'removeConn', id: conn('Alex\'s house') }); clickText('Remove', $('.cfg-confirm')); }],
      ['download-add', 'Adding a printer type for download', 'several', function () { cfg('printers'); form({ type: 'addDl', model: 'A1 mini', nozzle: '0.4', flow: 'std' }); }],
      ['download-remove', 'Removing a printer type for download: the question', 'several', function () { cfg('printers'); form({ type: 'removeDl', key: 'X1 Carbon|0.4|std' }); }],
      ['filaments', 'Filaments: the list', 'several', function () { cfg('filaments'); }, ALL],
      ['filament', 'A filament\'s screen', 'several', function () { cfg('filaments', { type: 'filament', id: 'd-petg' }); }, ALL],
      ['filament-leave', 'Leaving an item with an unsaved change by "‹ Filaments": the question', 'several', function () { cfg('filaments', { type: 'filament', id: 'd-petg' }); setTyped('#cfg-body input[type=text]', 'Blue PETG'); clickText('‹ Filaments'); }, ALL],
      ['filament-leave-section', 'Leaving it by another section (History): the same question', 'several', function () { cfg('filaments', { type: 'filament', id: 'd-petg' }); setTyped('#cfg-body input[type=text]', 'Blue PETG'); clickText('History', $('#cfg-nav')); }, ALL],
      ['filament-leave-close', 'Leaving it by Close configuration: the same question', 'several', function () { cfg('filaments', { type: 'filament', id: 'd-petg' }); setTyped('#cfg-body input[type=text]', 'Blue PETG'); clickText('Close configuration', $('#config')); }, ALL],
      ['filament-remove', 'Removing a filament: the question', 'several', function () { cfg('filaments', { type: 'filament', id: 'g-blackppa' }); clickText('Remove this filament'); }],
      ['search', 'Add a filament: the search', 'several', function () { cfg('filaments', { type: 'add', ticked: {}, q: '', brand: '', material: '', printer: 'yours' }); }, ALL],
      ['search-typed', 'Add a filament: "petg bambu" typed, one ticked', 'several', function () { cfg('filaments', { type: 'add', ticked: { 'Bambu PETG HF': true }, q: 'petg bambu', brand: '', material: '', printer: 'yours' }); }, ALL],
      ['search-all', 'Add a filament: All printers', 'several', function () { cfg('filaments', { type: 'add', ticked: {}, q: '', brand: '', material: 'PA-CF', printer: 'all' }); }, ALL],
      ['search-empty', 'Add a filament: nothing matches', 'several', function () { cfg('filaments', { type: 'add', ticked: {}, q: 'nylon glow', brand: '', material: '', printer: 'yours' }); }, ALL],
      ['profiles', 'Profiles: the list, each profile with its nozzle', 'several', function () { cfg('profiles'); }, ALL],
      ['profile', 'A profile\'s screen: its nozzle, print settings for each printer type', 'several', function () { profile('d-petg', 'd-petg-structural'); }, ALL],
      ['profile-nozzle', 'A profile for a kept nozzle (PA6-CF, Strong: PA6-CF only)', 'one', function () { profile('g-pa6cf001', 'g-pa6-strong'); }],
      ['profile-flow', 'A profile\'s filament setting, one field for each nozzle flow (Warm)', 'several', function () { profile('d-petg', 'g-warm0001'); }],
      ['profile-ceiling', 'The temperature ceiling\'s refusal and the range note', 'several', function () { profile('d-petg', 'g-warm0001'); var i = document.querySelectorAll('.cfg-flow-field input'); if (i[0]) { i[0].value = '2400'; i[0].dispatchEvent(new Event('input')); } if (i[1]) { i[1].value = '280'; i[1].dispatchEvent(new Event('input')); } }],
      ['profile-lost', 'A saved setting PenguinSlicer no longer has, Drop this setting', 'several', function () { profile('d-petg', 'g-lowfan1'); }],
      ['profile-gflex', 'G-Flex PETG\'s Standard, a profile of the same shape', 'several', function () { profile('d-gflex', 'd-gflex-standard'); }],
      ['profile-remove', 'Removing a profile: the question', 'several', function () { profile('d-petg', 'g-lowfan1'); clickText('Remove this profile'); }],
      ['files', 'Uploaded files', 'several', function () { cfg('files'); }, ALL],
      ['history', 'History: printers, PenguinSlicer\'s entry, saves with Put back', 'several', function () { cfg('history'); }, PRN],
      ['history-putback', 'Put back: the question', 'several', function () { cfg('history'); clickText('Put back'); }],
      ['history-putback-done', 'Put back: done', 'several', function () { cfg('history'); clickText('Put back'); clickText('Put back'); }],
      ['history-empty', 'History: no changes yet', 'none', function () { cfg('history'); }]
    ]],
    ['Advanced settings and Save as profile', [
      ['adv', 'Advanced settings: the two tabs', 'several', function () { step('settings'); PS.openAdvanced('print'); }],
      ['adv-filament', 'The Filament tab with a change for one nozzle flow and the range note', 'several', function () { S.plate.changes.nozzle_temperature = 280; step('settings'); PS.openAdvanced('filament'); }],
      ['adv-ceiling', 'The Filament tab: a temperature past the ceiling refused', 'several', function () { step('settings'); PS.openAdvanced('filament'); setTyped('[data-k=nozzle_temperature] input', '2400'); }],
      ['adv-save', 'Save as profile: the dialog', 'several', function () { S.plate.changes.fan_min_speed = 5; S.plate.changes.nozzle_temperature = 255; step('settings'); PS.openAdvanced('filament'); clickText('Save as profile'); }],
      ['adv-save-taken', 'Save as profile: a name taken', 'several', function () { S.plate.changes.fan_min_speed = 5; step('settings'); PS.openAdvanced('filament'); clickText('Save as profile'); setTyped('.save-dialog input[type=text]', 'Low fan'); }],
      ['adv-gflex', 'G-Flex PETG on the Filament tab, "Also set by Standard"', 'several', function () { S.plate.filamentId = 'd-gflex'; S.plate.profileId = 'd-gflex-standard'; step('settings'); PS.openAdvanced('filament'); }],
      ['adv-fail', 'The Filament tab when its values cannot be read', 'several', function () { S.filamentFail = true; step('settings'); PS.openAdvanced('filament'); }]
    ]],
    ['Saving', [
      ['conflict-other', 'Another user saved first (another item): Save again, Leave without saving', 'conflict', function () { S.nextSave = 'conflict_other'; PS.syncBar(); cfg('filaments', { type: 'filament', id: 'd-petg' }); setTyped('#cfg-body input[type=text]', 'Blue PETG'); clickText('Save'); }, ALL],
      ['conflict-same', 'Another user changed the same item', 'one', function () { S.nextSave = 'conflict_same'; PS.syncBar(); cfg('filaments', { type: 'filament', id: 'd-petg' }); setTyped('#cfg-body input[type=text]', 'Blue PETG'); clickText('Save'); }, ALL],
      ['conflict-removed', 'Another user removed the item', 'several', function () { S.nextSave = 'conflict_removed'; PS.syncBar(); cfg('filaments', { type: 'filament', id: 'g-blackppa' }); setTyped('#cfg-body input[type=text]', 'Black PPA-CF'); clickText('Save'); }],
      ['save-refused', 'A save refused by the slice service\'s check', 'several', function () { S.nextSave = 'refused'; PS.syncBar(); profile('d-petg', 'd-petg-structural'); var s = document.querySelector('.cfg-proc-row select'); if (s) { s.value = s.options[2].value; s.dispatchEvent(new Event('change')); } setTimeout(function () { var b = document.querySelector('.cfg-proc-row .btn.primary'); if (b) b.click(); }, 0); }],
      ['save-unreachable', 'The slice service not reachable during a save', 'several', function () { S.nextSave = 'unreachable'; PS.syncBar(); profile('d-petg', 'd-petg-structural'); var s = document.querySelector('.cfg-proc-row select'); if (s) { s.value = s.options[2].value; s.dispatchEvent(new Event('change')); } setTimeout(function () { var b = document.querySelector('.cfg-proc-row .btn.primary'); if (b) b.click(); }, 0); }],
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
