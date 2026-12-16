/* PenguinSlicer mockup "before other Onshape groups": helpers, names, the state and the
   scenarios. Everything is in memory; a reload starts again. */
(function () {
  var PS = window.PS;

  /* ================================================================ helpers */
  function $(s, r) { return (r || document).querySelector(s); }
  function $all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function btn(label, fn, cls) { var b = el('button', 'btn small' + (cls ? ' ' + cls : ''), label); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; }
  function link(label, fn, cls) { var b = el('button', 'linkish' + (cls ? ' ' + cls : ''), label); b.type = 'button'; if (fn) b.addEventListener('click', fn); return b; }
  function msg(kind, what, todo, acts) {
    var m = el('div', 'msg ' + kind);
    if (what) m.appendChild(el('div', 'what', what));
    (Array.isArray(todo) ? todo : todo ? [todo] : []).forEach(function (t) {
      if (typeof t === 'string') m.appendChild(el('div', 'todo', t)); else { var d = el('div', 'todo'); d.appendChild(t); m.appendChild(d); }
    });
    if (acts && acts.length) { var a = el('div', 'acts'); acts.forEach(function (x) { a.appendChild(x.nodeType ? x : btn(x[0], x[1], x[2])); }); m.appendChild(a); }
    return m;
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function byName(a, b) { return a.name.toLowerCase() < b.name.toLowerCase() ? -1 : a.name.toLowerCase() > b.name.toLowerCase() ? 1 : 0; }
  function uid(p) { return p + Math.random().toString(16).slice(2, 10); }
  PS.h = { $: $, $all: $all, el: el, btn: btn, link: link, msg: msg, clone: clone, byName: byName, uid: uid };

  /* ================================================================ names of printer profiles */
  function normFlow(nozzle, flow) { return (nozzle === 0.2 || flow !== 'hf') ? 'std' : 'hf'; }
  function pkey(model, nozzle, flow) { return model + '|' + nozzle + '|' + normFlow(nozzle, flow); }
  function parts(key) { var a = key.split('|'); return { model: a[0], nozzle: parseFloat(a[1]), flow: a[2] }; }
  function nozzleText(key) { var p = parts(key); return p.nozzle + ' mm ' + (p.flow === 'hf' ? 'High Flow' : 'standard') + ' nozzle'; }
  function pname(key) { return 'Bambu Lab ' + parts(key).model + ', ' + nozzleText(key); }
  function pwith(key) { return 'a Bambu Lab ' + parts(key).model + ' with a ' + nozzleText(key); }
  function psize(key) { return PS.MODELS[parts(key).model].size; }
  PS.pkey = pkey; PS.pparts = parts; PS.pname = pname; PS.pwith = pwith; PS.nozzleText = nozzleText; PS.psize = psize;
  PS.DEFAULT_PROFILE = 'H2S|0.6|hf';

  /* ================================================================ printers */
  /* standing: seen, believed, not_known, disagree, outside, nozzle_outside, not_offered, two, p2s */
  PS.printerKey = function (p) { return pkey(p.model, p.nozzle, p.flow); };
  PS.supported = function (p) { return p.standing === 'seen' || p.standing === 'believed'; };
  PS.connectorOf = function (p) { return S.connectors.filter(function (c) { return c.id === p.conn; })[0]; };
  PS.connected = function (p) { var c = PS.connectorOf(p); return !!c && c.online && p.state !== 'unreachable'; };
  PS.supportedPrinters = function () { return S.printers.filter(PS.supported).sort(byName); };
  PS.unsupportedLine = function (p) {
    switch (p.standing) {
      case 'not_known': return p.name + ' has not told PenguinSlicer which Bambu Lab model it is.';
      case 'disagree': return 'PenguinSlicer cannot tell which Bambu Lab model ' + p.name + ' is.';
      case 'outside': return 'PenguinSlicer cannot slice for a Bambu Lab ' + p.model + '.';
      case 'nozzle_outside': return 'PenguinSlicer cannot slice for ' + pwith(pkey(p.model, p.nozzle, 'hf')).replace(' standard', ' High Flow') + '.';
      case 'not_offered': return 'PenguinSlicer does not slice for ' + pwith(PS.printerKey(p)) + ' yet.';
      case 'two': return 'PenguinSlicer cannot slice for or send to a printer with two nozzles yet.';
      case 'p2s': return 'PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download.';
    }
    return '';
  };
  PS.firstPrintsLine = function (p) { return 'PenguinSlicer has not printed on a Bambu Lab ' + p.model + ' yet. Watch the printer\'s own screen during its first prints.'; };
  PS.FLOW_NOT_REPORTED = 'The printer does not report its nozzle flow. PenguinSlicer slices for a standard nozzle.';

  /* ================================================================ the configuration: the built-in default with the Onshape group's changes over it */
  PS.config = function () {
    var cfg = PS.DEFAULT();
    S.ops.forEach(function (op) { op.fn(cfg); });
    return cfg;
  };
  PS.findFilament = function (cfg, id) { return cfg.filaments.filter(function (f) { return f.id === id; })[0]; };
  PS.findProfile = function (cfg, fid, pid) { var f = PS.findFilament(cfg, fid); return f && f.profiles.filter(function (p) { return p.id === pid; })[0]; };
  /* every printer profile the Onshape group slices for: its supported printers' (nozzle known), then For download; else the built-in default's */
  PS.groupProfiles = function (cfg) {
    var keys = [], seen = {};
    PS.supportedPrinters().forEach(function (p) { if (p.nozzleKnown) { var k = PS.printerKey(p); if (!seen[k]) { seen[k] = 1; keys.push(k); } } });
    (cfg || PS.config()).downloads.forEach(function (d) { if (!d.lost && !seen[d.key]) { seen[d.key] = 1; keys.push(d.key); } });
    if (!keys.length) keys.push(PS.DEFAULT_PROFILE);
    return keys;
  };
  PS.printersOfProfile = function (key) { return PS.supportedPrinters().filter(function (p) { return p.nozzleKnown && PS.printerKey(p) === key; }); };
  PS.fits = function (catalogName, key) { var c = PS.catalogByName[catalogName]; return !!c && c.fits.indexOf(parts(key).model) >= 0; };
  /* the process profile a profile slices with on a printer profile: chosen, else by name, else Orca's default */
  PS.processFor = function (profile, key) {
    var list = PS.PROCESSES[String(parts(key).nozzle)];
    if (profile.processes[key]) return { name: profile.processes[key], chosen: true };
    var chosen = Object.keys(profile.processes).map(function (k) { return profile.processes[k]; });
    for (var i = 0; i < chosen.length; i++) if (list.indexOf(chosen[i]) >= 0) return { name: chosen[i], chosen: false };
    return { name: PS.ORCA_DEFAULT[String(parts(key).nozzle)], chosen: false, fellBack: chosen.length ? chosen[0] : null };
  };

  /* ================================================================ time words */
  PS.when = function (t) { return t.day ? t.day + ', ' + t.time : t.time; };

  /* ================================================================ the state */
  var S = PS.S = {};

  function connector(id, name, online, system, pairedBy, pairedOn, offlineSince) {
    return { id: id, name: name, online: online, system: system, pairedBy: pairedBy, pairedOn: pairedOn, offlineSince: offlineSince || null };
  }
  function printer(o) {
    var p = { id: uid('p'), name: '', conn: 'c-shop', model: 'H2S', nozzle: 0.6, flow: 'hf', nozzleKnown: true, serialEnd: '7Q2X', standing: 'seen', state: 'free', job: null, ending: null, flowReported: true };
    for (var k in o) p[k] = o[k];
    return p;
  }
  PS.makePrinter = printer;
  function op(fn) { return { fn: fn }; }

  /* the Onshape group's changes, each a function over the configuration */
  var OPS = {
    lowFan: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push({ id: 'g-lowfan1', name: 'Low fan', purpose: 'Stronger layers: less part cooling', changes: { wall_loops: 6 }, fchanges: { fan_min_speed: 10, fan_max_speed: 30 }, processes: {} }); }),
    lowFanLost: op(function (cfg) { var p = PS.findProfile(cfg, 'd-petg', 'g-lowfan1'); p.fchanges.fan_max_speed = 25; p.lost = { key: 'pressure_advance_model', label: 'Pressure advance model', value: '0.02' }; }),
    blackPPA: op(function (cfg) { cfg.filaments.push({ id: 'g-blackppa', name: 'Black PPA', catalog: 'Bambu PPA-CF', colour: '#222222', profiles: [{ id: 'g-blackppa-std', name: 'Standard', purpose: 'Bambu PPA-CF as Orca ships it', changes: {}, fchanges: {}, processes: {} }] }); }),
    dlX1C: op(function (cfg) { cfg.downloads.push({ key: 'X1 Carbon|0.4|std' }); }),
    dlP1P: op(function (cfg) { cfg.downloads.push({ key: 'P1P|0.2|std', noLonger: true }); }),
    dlX1ELost: op(function (cfg) { cfg.downloads.push({ key: 'X1E|0.8|hf', lost: true }); }),
    warm: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push({ id: 'g-warm0001', name: 'Warm', purpose: 'Better layer bonding: hotter nozzle', changes: {}, fchanges: { nozzle_temperature: { hf: 260 } }, processes: {} }); }),
    silkLost: op(function (cfg) { cfg.filaments.push({ id: 'g-silkblue', name: 'Silk Blue', catalog: 'Bambu PLA Silk', colour: '#3b6fd8', lost: true, profiles: [{ id: 'g-silk-std', name: 'Standard', purpose: 'As Orca ships it', changes: {}, fchanges: {}, processes: {} }] }); }),
    redPLA: op(function (cfg) { cfg.filaments.push({ id: 'g-redpla01', name: 'Red PLA', catalog: 'Bambu PLA Basic', colour: '#d0312d', profiles: [{ id: 'g-redpla-std', name: 'Standard', purpose: 'Bambu PLA Basic as Orca ships it', changes: {}, fchanges: {}, processes: {} }] }); }),
    tough: op(function (cfg) { var p = PS.findProfile(cfg, 'd-pla', 'd-pla-structural'); p.changes.wall_loops = 6; })
  };
  PS.OPS = OPS;

  function save(who, day, time, lines, ops) { return { kind: 'save', who: who, day: day, time: time, lines: lines, ops: ops }; }
  function prn(who, day, time, lines) { return { kind: 'printers', who: who, day: day, time: time, lines: lines }; }
  function dflt(day, lines) { return { kind: 'default', who: 'PenguinSlicer', day: day, time: null, lines: lines }; }

  /* build ops and history from a list of entries, oldest first */
  function history(entries) {
    S.ops = []; S.history = [];
    entries.forEach(function (e) {
      if (e.ops) e.ops.forEach(function (o) { S.ops.push(o); });
      e.snap = S.ops.slice();
      S.history.unshift(e);
    });
  }

  PS.SCENARIOS = {
    none: 'No printer, nothing changed from the built-in default',
    one: 'One printer',
    several: 'Several printers on two printer connectors',
    unsupported: 'A printer not supported',
    conflict: 'Another user saved first',
    offline: 'A printer connector offline'
  };

  PS.startScenario = function (name) {
    S.scenario = name;
    S.connectors = []; S.printers = [];
    S.nextSave = 'ok'; S.nextAdd = 'added'; S.addModel = 'H2S'; S.nextPair = 'paired';
    S.lastSent = null; S.myPrint = null; S.filamentFail = false; S.unusable = false;
    S.seenEndings = {};
    var shop = connector('c-shop', 'Shop', true, 'a Windows computer', 'Alex Chen', 'Fri Dec 11');
    var alex = connector('c-alex', 'Alex\'s house', true, 'a Mac', 'Alex Chen', 'Tue Dec 15');
    if (name === 'none') {
      history([]);
    } else if (name === 'one' || name === 'conflict') {
      S.connectors = [shop];
      S.printers = [printer({ name: 'Shop H2S', serialEnd: '7Q2X' })];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '9:30 am', ['Added the profile Low fan of PETG.'], [OPS.lowFan]),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG.']),
        save('Alex Chen', 'Tue Dec 15', '4:32 pm', ['Added the filament Red PLA.'], [OPS.redPLA])
      ]);
      S.lastSent = S.printers[0].id;
      if (name === 'conflict') S.nextSave = 'conflict_other';
    } else if (name === 'several' || name === 'offline') {
      S.connectors = [shop, alex];
      S.printers = [
        printer({ name: 'Shop H2S', serialEnd: '7Q2X', state: 'printing', job: { sender: 'Alex Chen', you: false, pct: 61, left: '1 h 10 min', finish: '3:50 pm', desc: '12 instances' } }),
        printer({ name: 'Garage H2S', serialEnd: '3K9D', ending: { id: 'e1', kind: 'failed', when: 'at 10:05 am', who: 'Sam Rivera', news: true } }),
        printer({ name: 'Shop P1S', model: 'P1S', nozzle: 0.4, flow: null, flowReported: false, nozzleKnown: false, serialEnd: 'M41C', standing: 'believed' }),
        printer({ name: 'Alex\'s X1C', conn: 'c-alex', model: 'X1 Carbon', nozzle: 0.4, flow: 'std', serialEnd: 'A8F2', standing: 'believed' }),
        printer({ name: 'Alex\'s A1', conn: 'c-alex', model: 'A1', nozzle: 0.4, flow: 'std', serialEnd: '5TZ7', standing: 'believed' })
      ];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        prn('Alex Chen', 'Sat Dec 12', '9:02 am', ['Added the printer Garage H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '9:30 am', ['Added the profile Low fan of PETG.'], [OPS.lowFan]),
        prn('Sam Rivera', 'Sun Dec 13', '6:10 pm', ['Added the printer Shop P1S to the printer connector Shop.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG.']),
        save(PS.ME, 'Mon Dec 14', '3:10 pm', ['Added the filament Black PPA.'], [OPS.blackPPA]),
        save('Alex Chen', 'Tue Dec 15', '4:32 pm', ['Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For download.', 'Added Bambu Lab P1P, 0.2 mm standard nozzle under For download.'], [OPS.dlX1C, OPS.dlP1P]),
        prn('Alex Chen', 'Tue Dec 15', '5:02 pm', ['Paired the printer connector Alex\'s house.']),
        prn('Alex Chen', 'Tue Dec 15', '5:10 pm', ['Added the printer Alex\'s X1C to the printer connector Alex\'s house.']),
        save('Sam Rivera', null, '11:20 am', ['Added the profile Warm of PETG.'], [OPS.warm]),
        save('Alex Chen', null, '1:58 pm', ['Changed the settings of Low fan.'], [OPS.lowFanLost]),
        prn('Alex Chen', null, '2:05 pm', ['Added the printer Alex\'s A1 to the printer connector Alex\'s house.'])
      ]);
      S.lastSent = S.printers[0].id;
      if (name === 'offline') { alex.online = false; alex.offlineSince = '9:12 am'; }
    } else if (name === 'unsupported') {
      S.connectors = [shop];
      S.printers = [
        printer({ name: 'Shop H2S', serialEnd: '7Q2X' }),
        printer({ name: 'Garage printer', model: null, serialEnd: 'Q0W1', standing: 'not_known' }),
        printer({ name: 'Shop H2D', model: 'H2D', serialEnd: 'B7N4', standing: 'two' }),
        printer({ name: 'Garage P2S', model: 'P2S', nozzle: 0.4, flow: 'std', serialEnd: 'N2K8', standing: 'p2s' }),
        printer({ name: 'Lab H2C', model: 'H2C', serialEnd: 'C3P0', standing: 'outside' }),
        printer({ name: 'Shop A1', model: 'A1', nozzle: 0.4, flow: 'hf', serialEnd: 'X9R2', standing: 'nozzle_outside' }),
        printer({ name: 'Old P1P', model: 'P1P', nozzle: 0.2, flow: 'std', serialEnd: 'D4D4', standing: 'not_offered' })
      ];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '10:15 am', ['Added the filament Silk Blue.'], [OPS.silkLost]),
        save('Sam Rivera', 'Sat Dec 12', '10:20 am', ['Added Bambu Lab X1E, 0.8 mm High Flow nozzle under For download.'], [OPS.dlX1ELost]),
        prn('Alex Chen', 'Sun Dec 13', '2:10 pm', ['Added the printer Garage printer to the printer connector Shop.']),
        prn('Alex Chen', 'Sun Dec 13', '2:20 pm', ['Added the printer Shop H2D to the printer connector Shop.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG.']),
        prn('Sam Rivera', 'Tue Dec 15', '9:00 am', ['Added the printer Garage P2S to the printer connector Shop.', 'Added the printer Lab H2C to the printer connector Shop.']),
        prn('Sam Rivera', null, '10:00 am', ['Added the printer Shop A1 to the printer connector Shop.', 'Added the printer Old P1P to the printer connector Shop.'])
      ]);
      S.lastSent = S.printers[0].id;
    }
    PS.resetPlate();
  };

  /* ================================================================ the plate */
  PS.resetPlate = function () {
    var cfg = PS.config();
    S.plate = {
      filamentId: 'd-petg', profileId: 'd-petg-structural', changes: {},
      target: null, places: PS.WIDE_PLACES.map(function (p) { return p.slice(); }),
      slices: {}, keepUntil: '4:15 pm', configChangedAfter: false, laidOutFor: null, sliceRefusal: null,
      storageCard: false, signedWarn: false
    };
    S.step = 'parts';
    S.plate.target = PS.startTarget(cfg);
  };
  /* the one rule for a new plate's target */
  PS.startTarget = function (cfg) {
    var sp = PS.supportedPrinters();
    var last = sp.filter(function (p) { return p.id === S.lastSent; })[0];
    if (last) return 'p:' + last.id;
    var conn = sp.filter(PS.connected)[0];
    if (conn) return 'p:' + conn.id;
    if (sp[0]) return 'p:' + sp[0].id;
    var d = (cfg || PS.config()).downloads.filter(function (x) { return !x.lost; })[0];
    if (d) return 'd:' + d.key;
    return 'd:' + PS.DEFAULT_PROFILE;
  };
  PS.targetPrinter = function (t) { t = t || S.plate.target; return t && t.indexOf('p:') === 0 ? S.printers.filter(function (p) { return 'p:' + p.id === t; })[0] : null; };
  PS.targetKey = function (t) {
    t = t || S.plate.target;
    var p = PS.targetPrinter(t);
    if (p) return PS.printerKey(p);
    return t ? t.slice(2) : PS.DEFAULT_PROFILE;
  };
  PS.targetName = function (t) { var p = PS.targetPrinter(t); return p ? p.name : pname(PS.targetKey(t)); };
  /* the printer choice: supported printers by name, then For download */
  PS.choiceItems = function () {
    var cfg = PS.config(), items = [];
    PS.supportedPrinters().forEach(function (p) { items.push({ key: 'p:' + p.id, printer: p }); });
    cfg.downloads.filter(function (d) { return !d.lost; }).forEach(function (d) { items.push({ key: 'd:' + d.key, download: d.key }); });
    if (!items.length) items.push({ key: 'd:' + PS.DEFAULT_PROFILE, download: PS.DEFAULT_PROFILE, builtin: true });
    return items;
  };
  /* how many instances fall outside a printer profile's plate when kept at their places from the centre */
  PS.offPlate = function (key) {
    var size = psize(key), n = 0, list = PS.instances();
    list.forEach(function (c) { if (Math.abs(c.x) + c.w / 2 > size[0] / 2 || Math.abs(c.y) + c.d / 2 > size[1] / 2 || c.h > size[2]) n++; });
    return n;
  };
  PS.instances = function () {
    var out = [], i = 0;
    PS.PARTS.forEach(function (p) { for (var q = 0; q < p.qty; q++) { var pl = S.plate.places[i++]; out.push({ part: p.name, colour: p.colour, w: p.w, d: p.d, h: p.h, x: pl[0], y: pl[1] }); } });
    return out;
  };
})();
