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
  PS.pkey = pkey; PS.pparts = parts; PS.pname = pname; PS.pwith = pwith; PS.nozzleText = nozzleText; PS.psize = psize; PS.normFlow = normFlow;
  PS.DEFAULT_PROFILE = 'H2S|0.6|hf';

  /* ================================================================ nozzles: a thing of their own, not part of the printer */
  /* a nozzle: { size, flow ('std' | 'hf' | null when the printer does not report it), name } */
  PS.nozzleWords = function (n) { return n.size + ' mm ' + (n.flow === null ? '' : (normFlow(n.size, n.flow) === 'hf' ? 'High Flow ' : 'standard ')) + 'nozzle'; };
  PS.nozzleNamed = function (n) { return PS.nozzleWords(n) + (n.name ? ' named ' + n.name : ''); };
  PS.sameNozzle = function (a, b) { return a.size === b.size && normFlow(a.size, a.flow) === normFlow(b.size, b.flow); };
  /* the nozzle a printer reports as fitted now, or null while it has reported none */
  PS.fitted = function (p) { return p.nozzleKnown ? { size: p.nozzle, flow: p.flowReported ? p.flow : null } : null; };
  /* whether what the printer reports agrees with a nozzle (a printer that does not report its flow agrees on the size) */
  PS.fittedMatches = function (p, n) { var f = PS.fitted(p); return !!f && f.size === n.size && (f.flow === null || normFlow(f.size, f.flow) === normFlow(n.size, n.flow)); };
  /* the kept nozzles a printer's report fits: it cannot tell two of the same size and flow apart */
  PS.keptMatching = function (p) { var f = PS.fitted(p); return f ? (p.kept || []).filter(function (k) { return k.size === f.size && (f.flow === null || normFlow(k.size, k.flow) === normFlow(f.size, f.flow)); }) : []; };
  PS.plateProfile = function (cfg) { cfg = cfg || PS.config(); var f = PS.findFilament(cfg, S.plate.filamentId) || cfg.filaments[0]; return PS.findProfile(cfg, f.id, S.plate.profileId) || f.profiles[0]; };
  /* a nozzle for a new profile: the first printer's fitted nozzle, else the built-in default's */
  PS.newProfileNozzle = function () {
    var p = PS.supportedPrinters().filter(function (x) { return x.nozzleKnown; })[0];
    return p ? { size: p.nozzle, flow: p.flowReported ? normFlow(p.nozzle, p.flow) : 'std', name: null } : { size: 0.6, flow: 'hf', name: null };
  };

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
  /* the models of the Onshape group's supported printers */
  PS.groupModels = function () { var m = []; PS.supportedPrinters().forEach(function (p) { if (m.indexOf(p.model) < 0) m.push(p.model); }); return m.sort(); };
  /* the printer types a profile slices for: each model of the Onshape group's printers with the profile's
     nozzle, then For download; else the built-in default's model with the profile's nozzle */
  PS.profileKeys = function (prof, cfg) {
    var keys = [], seen = {}, n = prof.nozzle;
    PS.groupModels().forEach(function (m) { var k = pkey(m, n.size, n.flow); if (!seen[k]) { seen[k] = 1; keys.push(k); } });
    (cfg || PS.config()).downloads.forEach(function (d) { if (!d.lost && !seen[d.key]) { seen[d.key] = 1; keys.push(d.key); } });
    if (!keys.length) keys.push(pkey('H2S', n.size, n.flow));
    return keys;
  };
  /* every printer type the Onshape group slices for: every profile's */
  PS.groupProfiles = function (cfg) {
    cfg = cfg || PS.config();
    var keys = [], seen = {};
    cfg.filaments.forEach(function (f) { f.profiles.forEach(function (p) { PS.profileKeys(p, cfg).forEach(function (k) { if (!seen[k]) { seen[k] = 1; keys.push(k); } }); }); });
    if (!keys.length) keys.push(PS.DEFAULT_PROFILE);
    return keys;
  };
  PS.printersOfProfile = function (key) { var m = parts(key).model; return PS.supportedPrinters().filter(function (p) { return p.model === m; }); };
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
    /* nozzle and flow: the nozzle the printer reports as fitted now; kept: the nozzles the Onshape group keeps for it */
    var p = { id: uid('p'), name: '', conn: 'c-shop', model: 'H2S', nozzle: 0.6, flow: 'hf', nozzleKnown: true, serialEnd: '7Q2X', standing: 'seen', state: 'free', job: null, ending: null, flowReported: true, kept: null };
    for (var k in o) p[k] = o[k];
    if (!p.kept) p.kept = PS.supported(p) && p.model ? [{ size: p.nozzle, flow: p.flowReported ? normFlow(p.nozzle, p.flow) : 'std', name: null }] : [];
    return p;
  }
  function nz(size, flow, name) { return { size: size, flow: flow, name: name || null }; }
  PS.makePrinter = printer;
  function op(fn) { return { fn: fn }; }

  /* the Onshape group's changes, each a function over the configuration */
  function prof(id, name, purpose, nozzle, changes, fchanges) { return { id: id, name: name, purpose: purpose, nozzle: nozzle, changes: changes || {}, fchanges: fchanges || {}, processes: {} }; }
  var OPS = {
    lowFan: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push(prof('g-lowfan1', 'Low fan', 'Stronger layers: less part cooling', nz(0.6, 'hf'), { wall_loops: 6 }, { fan_min_speed: 10, fan_max_speed: 30 })); }),
    lowFanLost: op(function (cfg) { var p = PS.findProfile(cfg, 'd-petg', 'g-lowfan1'); p.fchanges.fan_max_speed = 25; p.lost = { key: 'pressure_advance_model', label: 'Pressure advance model', value: '0.02' }; }),
    blackPPA: op(function (cfg) { cfg.filaments.push({ id: 'g-blackppa', name: 'Black PPA', catalog: 'Bambu PPA-CF', colour: '#222222', profiles: [prof('g-blackppa-std', 'Standard', 'Bambu PPA-CF as Orca ships it', nz(0.4, 'std'))] }); }),
    dlX1C: op(function (cfg) { cfg.downloads.push({ key: 'X1 Carbon|0.4|std' }); }),
    dlP1P: op(function (cfg) { cfg.downloads.push({ key: 'P1P|0.2|std', noLonger: true }); }),
    dlX1ELost: op(function (cfg) { cfg.downloads.push({ key: 'X1E|0.8|hf', lost: true }); }),
    warm: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push(prof('g-warm0001', 'Warm', 'Better layer bonding: hotter nozzle', nz(0.4, 'std'), {}, { nozzle_temperature: { hf: 260 } })); }),
    silkLost: op(function (cfg) { cfg.filaments.push({ id: 'g-silkblue', name: 'Silk Blue', catalog: 'Bambu PLA Silk', colour: '#3b6fd8', lost: true, profiles: [prof('g-silk-std', 'Standard', 'As Orca ships it', nz(0.6, 'hf'))] }); }),
    redPLA: op(function (cfg) { cfg.filaments.push({ id: 'g-redpla01', name: 'Red PLA', catalog: 'Bambu PLA Basic', colour: '#d0312d', profiles: [prof('g-redpla-std', 'Standard', 'Bambu PLA Basic as Orca ships it', nz(0.6, 'hf'))] }); }),
    /* the Several printers setup's fifth filament, so that PETG and PA6-CF each have a profile named Structural */
    pa6cf: op(function (cfg) { cfg.filaments.push({ id: 'g-pa6cf001', name: 'PA6-CF', catalog: 'Bambu PA6-CF', colour: '#3d3d3d', profiles: [prof('g-pa6-strong', 'Structural', 'Gearbox plates: 5 walls, 50% infill', nz(0.4, 'std'), { wall_loops: 5, sparse_infill_density: 50 })] }); }),
    tough: op(function (cfg) { var p = PS.findProfile(cfg, 'd-pla', 'd-pla-structural') || PS.findProfile(cfg, 'd-petg', 'd-petg-structural'); p.changes.wall_loops = 6; }),
    /* the One printer setup: PETG, TPU and PA6-CF, their profiles spread across the H2S's three nozzles */
    oneFilaments: op(function (cfg) {
      cfg.filaments = cfg.filaments.filter(function (f) { return f.id === 'd-petg'; });
      cfg.filaments.push({ id: 'g-tpu00001', name: 'TPU', catalog: 'Generic TPU', colour: '#e0a526', profiles: [
        prof('g-tpu-grip', 'Grip', 'Wheels and pads: soft, 3 walls', nz(0.6, 'std', 'TPU'), { wall_loops: 3, sparse_infill_density: 20 }),
        prof('g-tpu-bump', 'Bumper', 'Bumpers: dense and slow', nz(0.6, 'std', 'TPU'), { sparse_infill_density: 60 }, { filament_max_volumetric_speed: { std: 4 } })
      ] });
      cfg.filaments.push({ id: 'g-pa6cf001', name: 'PA6-CF', catalog: 'Bambu PA6-CF', colour: '#3d3d3d', profiles: [
        prof('g-pa6-strong', 'Structural', 'Gearbox plates: 5 walls, 50% infill', nz(0.6, 'std', 'PA6-CF only'), { wall_loops: 5, sparse_infill_density: 50 }),
        prof('g-pa6-light', 'Light', 'Brackets: 3 walls, 25% infill', nz(0.6, 'std', 'PA6-CF only'), { wall_loops: 3, sparse_infill_density: 25 }),
        prof('g-pa6-draft', 'Draft', 'Quick test fits', nz(0.6, 'std', 'PA6-CF only'), { sparse_infill_density: 10 })
      ] });
    })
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

  /* the three setups of the bar; the index's links may start a variant of one (S.scenario) */
  PS.SETUPS = { none: 'No printer', one: 'One printer', several: 'Several printers' };
  PS.SETUP_OF = { none: 'none', one: 'one', conflict: 'one', several: 'several', offline: 'several', unsupported: 'several' };

  PS.startScenario = function (name) {
    S.scenario = name; S.setup = PS.SETUP_OF[name];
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
      S.printers = [printer({ name: 'Shop H2S', serialEnd: '7Q2X', kept: [nz(0.6, 'hf'), nz(0.6, 'std', 'TPU'), nz(0.6, 'std', 'PA6-CF only')] })];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:50 pm', ['Added a 0.6 mm standard nozzle named TPU to Shop H2S.', 'Added a 0.6 mm standard nozzle named PA6-CF only to Shop H2S.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG.']),
        save('Sam Rivera', 'Tue Dec 15', '4:32 pm', ['Added the filament TPU, with the profiles Grip and Bumper.', 'Added the filament PA6-CF, with the profiles Structural, Light and Draft.', 'Removed the filaments PLA and G-Flex PETG.'], [OPS.oneFilaments])
      ]);
      S.lastSent = S.printers[0].id;
      if (name === 'conflict') S.nextSave = 'conflict_other';
    } else if (name === 'several' || name === 'offline') {
      S.connectors = [shop, alex];
      S.printers = [
        printer({ name: 'Shop H2S', serialEnd: '7Q2X', state: 'printing', job: { sender: 'Alex Chen', you: false, pct: 61, left: '1 h 10 min', finish: '3:50 pm', desc: '12 instances' } }),
        printer({ name: 'Garage H2S', serialEnd: '3K9D', ending: { id: 'e1', kind: 'failed', when: 'at 10:05 am', who: 'Sam Rivera', news: true }, kept: [nz(0.6, 'hf'), nz(0.4, 'std')] }),
        printer({ name: 'Shop P1S', model: 'P1S', nozzle: 0.4, flow: null, flowReported: false, nozzleKnown: false, serialEnd: 'M41C', standing: 'believed' }),
        printer({ name: 'Alex\'s X1C', conn: 'c-alex', model: 'X1 Carbon', nozzle: 0.6, flow: 'hf', serialEnd: 'A8F2', standing: 'believed', kept: [nz(0.6, 'hf'), nz(0.4, 'std')] }),
        printer({ name: 'Alex\'s A1', conn: 'c-alex', model: 'A1', nozzle: 0.4, flow: 'std', serialEnd: '5TZ7', standing: 'believed' })
      ];
      S.printers.push(printer({ name: 'Shop H2D', model: 'H2D', serialEnd: 'B7N4', standing: 'two' }));
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        prn('Alex Chen', 'Sat Dec 12', '9:02 am', ['Added the printer Garage H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '9:30 am', ['Added the profile Low fan of PETG.'], [OPS.lowFan]),
        prn('Sam Rivera', 'Sun Dec 13', '6:10 pm', ['Added the printer Shop P1S to the printer connector Shop.']),
        prn('Sam Rivera', 'Sun Dec 13', '6:20 pm', ['Added the printer Shop H2D to the printer connector Shop.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG.']),
        save(PS.ME, 'Mon Dec 14', '3:10 pm', ['Added the filament Black PPA.'], [OPS.blackPPA]),
        save('Sam Rivera', 'Mon Dec 14', '5:25 pm', ['Added the filament PA6-CF, with the profile Structural.'], [OPS.pa6cf]),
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
  /* the printer type the plate slices for: a printer's model with the chosen profile's nozzle (the
     nozzle follows the profile, not the printer); a printer type for download as it is listed */
  PS.targetKey = function (t, profile) {
    t = t || S.plate.target;
    var p = PS.targetPrinter(t);
    if (p) { var n = (profile || PS.plateProfile()).nozzle; return pkey(p.model, n.size, n.flow); }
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
