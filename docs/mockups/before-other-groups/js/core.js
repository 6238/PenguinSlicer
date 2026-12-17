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

  /* ================================================================ nozzles: a size and a flow, nothing else */
  /* a nozzle: { size, flow ('std' | 'hf', or null when the printer does not report its flow) } */
  PS.nozzleShort = function (n) { return n.size + ' mm' + (n.flow === null ? '' : (normFlow(n.size, n.flow) === 'hf' ? ' High Flow' : ' standard')); };
  PS.nozzleWords = function (n) { return PS.nozzleShort(n) + ' nozzle'; };
  PS.sameNozzle = function (a, b) { return a.size === b.size && normFlow(a.size, a.flow) === normFlow(b.size, b.flow); };
  /* the nozzle a printer reports as fitted now, or null while it has reported none */
  PS.fitted = function (p) { return p.nozzleKnown ? { size: p.nozzle, flow: p.flowReported ? p.flow : null } : null; };
  /* whether what the printer reports agrees with a nozzle (a printer that does not report its flow agrees on the size) */
  PS.fittedMatches = function (p, n) { var f = PS.fitted(p); return !!f && f.size === n.size && (f.flow === null || normFlow(f.size, f.flow) === normFlow(n.size, n.flow)); };
  PS.plateProfile = function (cfg) { cfg = cfg || PS.config(); var f = PS.findFilament(cfg, S.plate.filamentId) || cfg.filaments[0]; return PS.findProfile(cfg, f.id, S.plate.profileId) || f.profiles[0]; };
  /* the nozzles a printer type has in Orca's catalog: four sizes, High Flow where the model has it (not at 0.2 mm) */
  PS.catalogNozzles = function (model) {
    var out = [], hf = !!(PS.MODELS[model] && PS.MODELS[model].flows);
    PS.NOZZLE_SIZES.forEach(function (s) { out.push({ size: s, flow: 'std' }); if (hf && s !== 0.2) out.push({ size: s, flow: 'hf' }); });
    return out;
  };
  /* the Nozzle menu at the Settings step for a target: the printer's nozzles (and the fitted one, should it
     not be in the list), or for a printer type for download its sizes and flows from the catalog */
  PS.nozzleChoices = function (t) {
    t = t || S.plate.target;
    var p = PS.targetPrinter(t);
    if (!p) return PS.catalogNozzles(parts(t ? t.slice(2) : PS.DEFAULT_PROFILE).model).map(function (n) { return { size: n.size, flow: n.flow, fitted: false }; });
    var out = p.nozzles.map(function (n) { return { size: n.size, flow: n.flow, fitted: PS.fittedMatches(p, n) }; });
    var f = PS.fitted(p);
    /* a fitted nozzle the catalog does not hold for the printer type is not offered */
    if (f && !p.catalogLine && !out.some(function (n) { return n.fitted; })) out.push({ size: f.size, flow: f.flow === null ? 'std' : normFlow(f.size, f.flow), fitted: true });
    /* a printer that does not report its flow: only the first nozzle of its size is marked */
    var seen = false; out.forEach(function (n) { if (n.fitted) { if (seen) n.fitted = false; seen = true; } });
    return out;
  };
  /* the nozzle preselected for a target: the fitted one, else the first; for download, the one it is listed with */
  PS.defaultNozzle = function (t) {
    t = t || S.plate.target;
    var p = PS.targetPrinter(t);
    if (!p) { var k = parts(t ? t.slice(2) : PS.DEFAULT_PROFILE); return { size: k.nozzle, flow: k.flow }; }
    var c = PS.nozzleChoices(t), f = c.filter(function (n) { return n.fitted; })[0] || c[0];
    return { size: f.size, flow: f.flow };
  };
  PS.setTarget = function (t) { S.plate.target = t; S.plate.nozzle = PS.defaultNozzle(t); };

  /* ================================================================ Orca's print settings for a printer type, nozzle size and Layers */
  PS.orcaPrint = function (key, layers) {
    var k = parts(key), code = PS.ORCA_CODE[k.model] || k.model;
    var table = (code === 'X1C' && PS.ORCA_LAYERS_X1C[String(k.nozzle)]) || PS.ORCA_LAYERS[String(k.nozzle)];
    var took = table[layers] ? layers : 'Medium', row = table[took];
    var name = row[0].toFixed(2) + 'mm ' + row[1] + ' @BBL ' + code + (k.nozzle === 0.4 ? '' : ' ' + k.nozzle + ' nozzle');
    return { name: name, asked: layers, took: took };
  };
  /* the quiet line under the Settings step's menus; a word with no Orca print settings of its own prints as Medium */
  PS.orcaLine = function (key, profile) {
    var o = PS.orcaPrint(key, profile.layers);
    var t = 'Print settings: Orca\'s ' + o.name + ', with ' + profile.name + '\'s changes.';
    if (o.asked !== o.took) t += ' Orca has nothing ' + (o.asked === 'Thin' ? 'thinner' : 'thicker') + ' for a ' + parts(key).nozzle + ' mm nozzle, so ' + o.asked + ' prints as Medium here.';
    return t;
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
  /* a supported printer whose fitted nozzle the catalog does not hold (catalogLine: nozzle_outside or
     not_offered) stays supported; the catalog's line stands above its nozzles on its screen */
  PS.catalogLineOf = function (p) {
    if (!p.catalogLine) return '';
    var q = {}; for (var k in p) q[k] = p[k]; q.standing = p.catalogLine;
    return PS.unsupportedLine(q);
  };
  PS.firstPrintsLine = function (p) { return 'PenguinSlicer has not printed on a Bambu Lab ' + p.model + ' yet. Watch the printer\'s own screen during its first prints.'; };
  PS.FLOW_NOT_REPORTED = 'The printer does not report its nozzle flow. PenguinSlicer slices for a standard nozzle.';

  /* ================================================================ the configuration: the built-in default with the Onshape group's changes over it */
  PS.config = function () {
    var cfg = PS.DEFAULT();
    S.ops.forEach(function (op) { op.fn(cfg); });
    /* filaments are listed alphabetically everywhere */
    cfg.filaments.sort(byName);
    return cfg;
  };
  PS.findFilament = function (cfg, id) { return cfg.filaments.filter(function (f) { return f.id === id; })[0]; };
  PS.findProfile = function (cfg, fid, pid) { var f = PS.findFilament(cfg, fid); return f && f.profiles.filter(function (p) { return p.id === pid; })[0]; };
  /* the models of the Onshape group's supported printers */
  PS.groupModels = function () { var m = []; PS.supportedPrinters().forEach(function (p) { if (m.indexOf(p.model) < 0) m.push(p.model); }); return m.sort(); };
  /* every printer type and nozzle the Onshape group slices for: each printer's nozzles, then For download */
  PS.groupKeys = function (cfg) {
    var keys = [], seen = {};
    function add(k) { if (!seen[k]) { seen[k] = 1; keys.push(k); } }
    PS.supportedPrinters().forEach(function (p) { p.nozzles.forEach(function (n) { add(pkey(p.model, n.size, n.flow)); }); });
    (cfg || PS.config()).downloads.forEach(function (d) { if (!d.lost) add(d.key); });
    if (!keys.length) add(PS.DEFAULT_PROFILE);
    return keys;
  };
  PS.fits = function (catalogName, key) { var c = PS.catalogByName[catalogName]; return !!c && c.fits.indexOf(parts(key).model) >= 0; };

  /* ================================================================ time words */
  PS.when = function (t) { return t.day ? t.day + ', ' + t.time : t.time; };

  /* ================================================================ the state */
  var S = PS.S = {};

  function connector(id, name, online, system, pairedBy, pairedOn, offlineSince) {
    return { id: id, name: name, online: online, system: system, pairedBy: pairedBy, pairedOn: pairedOn, offlineSince: offlineSince || null };
  }
  /* invented whole values, shown only on a printer's own screen, fetched from its printer connector */
  var WHOLE = {
    '7Q2X': ['0938AC5H1207Q2X', '192.0.2.41', '27183461'], '3K9D': ['0938AC5H1213K9D', '192.0.2.42', '31415926'],
    'M41C': ['01P00A3B90M41C', '192.0.2.43', '16180339'], 'A8F2': ['00M09A1B20A8F2', '192.0.2.77', '14142135'],
    '5TZ7': ['03919D4C205TZ7', '192.0.2.78', '17320508']
  };
  function printer(o) {
    /* nozzle and flow: the nozzle the printer reports as fitted now; nozzles: the short list of the
       nozzles the Onshape group has for it, each a size and a flow */
    var p = { id: uid('p'), name: '', conn: 'c-shop', model: 'H2S', nozzle: 0.6, flow: 'hf', nozzleKnown: true, serialEnd: '7Q2X', standing: 'seen', state: 'free', job: null, ending: null, flowReported: true, nozzles: null };
    for (var k in o) p[k] = o[k];
    if (!p.nozzles) p.nozzles = PS.supported(p) && p.model ? [{ size: p.nozzle, flow: p.flowReported ? normFlow(p.nozzle, p.flow) : 'std' }] : [];
    var w = WHOLE[p.serialEnd] || [('00000000000' + p.serialEnd).slice(-14), '192.0.2.' + (50 + S.printers.length), '20481024'];
    p.serial = w[0]; p.ip = w[1]; p.code = w[2];
    return p;
  }
  function nz(size, flow) { return { size: size, flow: flow }; }
  PS.makePrinter = printer;
  function op(fn) { return { fn: fn }; }

  /* the Onshape group's changes, each a function over the configuration */
  function prof(id, name, purpose, layers, changes, fchanges) { return { id: id, name: name, purpose: purpose, layers: layers, changes: changes || {}, fchanges: fchanges || {} }; }
  var OPS = {
    lowFan: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push(prof('g-lowfan1', 'Low fan', 'Stronger layers: less part cooling', 'Medium', { wall_loops: 6 }, { fan_min_speed: 10, fan_max_speed: 30 })); }),
    lowFanLost: op(function (cfg) { var p = PS.findProfile(cfg, 'd-petg', 'g-lowfan1'); p.fchanges.fan_max_speed = 25; p.lost = { key: 'pressure_advance_model', label: 'Pressure advance model', value: '0.02' }; }),
    blackPPA: op(function (cfg) { cfg.filaments.push({ id: 'g-blackppa', name: 'Black PPA', catalog: 'Bambu PPA-CF', profiles: [prof('g-blackppa-std', 'Standard', 'Bambu PPA-CF as Orca ships it', 'Medium')] }); }),
    dlX1C: op(function (cfg) { cfg.downloads.push({ key: 'X1 Carbon|0.4|std' }); }),
    dlP1P: op(function (cfg) { cfg.downloads.push({ key: 'P1P|0.2|std', noLonger: true }); }),
    dlX1ELost: op(function (cfg) { cfg.downloads.push({ key: 'X1E|0.8|hf', lost: true }); }),
    warm: op(function (cfg) { PS.findFilament(cfg, 'd-petg').profiles.push(prof('g-warm0001', 'Warm', 'Better layer bonding: hotter nozzle', 'Medium', {}, { nozzle_temperature: { hf: 260 } })); }),
    silkLost: op(function (cfg) { cfg.filaments.push({ id: 'g-silkblue', name: 'Silk Blue', catalog: 'Bambu PLA Silk', lost: true, profiles: [prof('g-silk-std', 'Standard', 'As Orca ships it', 'Medium')] }); }),
    redPLA: op(function (cfg) { cfg.filaments.push({ id: 'g-redpla01', name: 'Red PLA', catalog: 'Bambu PLA Basic', profiles: [prof('g-redpla-std', 'Standard', 'Bambu PLA Basic as Orca ships it', 'Medium')] }); }),
    /* the Several printers setup's fifth filament, so that PETG and PA6-CF each have a profile named Structural */
    pa6cf: op(function (cfg) { cfg.filaments.push({ id: 'g-pa6cf001', name: 'PA6-CF', catalog: 'Bambu PA6-CF', profiles: [prof('g-pa6-strong', 'Structural', 'Gearbox plates: 5 walls, 50% infill', 'Medium', { wall_loops: 5, sparse_infill_density: 50 })] }); }),
    tough: op(function (cfg) { var p = PS.findProfile(cfg, 'd-pla', 'd-pla-structural') || PS.findProfile(cfg, 'd-petg', 'd-petg-structural'); p.changes.wall_loops = 6; }),
    /* the One printer setup: PA6-CF, PETG and TPU, two or three profiles each */
    oneFilaments: op(function (cfg) {
      cfg.filaments = cfg.filaments.filter(function (f) { return f.id === 'd-petg'; });
      cfg.filaments.push({ id: 'g-tpu00001', name: 'TPU', catalog: 'Generic TPU', profiles: [
        prof('g-tpu-grip', 'Grip', 'Wheels and pads: soft, 3 walls', 'Medium', { wall_loops: 3, sparse_infill_density: 20 }),
        prof('g-tpu-bump', 'Bumper', 'Bumpers: dense and slow', 'Thin', { sparse_infill_density: 60 }, { filament_max_volumetric_speed: { std: 4 } })
      ] });
      cfg.filaments.push({ id: 'g-pa6cf001', name: 'PA6-CF', catalog: 'Bambu PA6-CF', profiles: [
        prof('g-pa6-strong', 'Structural', 'Gearbox plates: 5 walls, 50% infill', 'Medium', { wall_loops: 5, sparse_infill_density: 50 }),
        prof('g-pa6-light', 'Light', 'Brackets: 3 walls, 25% infill', 'Medium', { wall_loops: 3, sparse_infill_density: 25 }),
        prof('g-pa6-draft', 'Draft', 'Quick test fits', 'Thick', { sparse_infill_density: 10 })
      ] });
    })
  };
  PS.OPS = OPS;
  /* the history line of another user's change made by OPS.tough, naming the filament */
  PS.toughLine = function () { return 'Changed the settings of Structural of ' + (PS.findProfile(PS.config(), 'd-pla', 'd-pla-structural') ? 'PLA' : 'PETG') + '.'; };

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
      S.printers = [printer({ name: 'Shop H2S', serialEnd: '7Q2X', nozzles: [nz(0.6, 'hf'), nz(0.6, 'std'), nz(0.4, 'std')] })];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:50 pm', ['Added a 0.6 mm standard nozzle to Shop H2S.', 'Added a 0.4 mm standard nozzle to Shop H2S.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG, with the profile Standard.']),
        save('Sam Rivera', 'Tue Dec 15', '4:32 pm', ['Added the filament TPU, with the profiles Grip and Bumper.', 'Added the filament PA6-CF, with the profiles Structural, Light and Draft.', 'Removed the filaments PLA and G-Flex PETG.'], [OPS.oneFilaments])
      ]);
      S.lastSent = S.printers[0].id;
      if (name === 'conflict') S.nextSave = 'conflict_other';
    } else if (name === 'several' || name === 'offline') {
      S.connectors = [shop, alex];
      S.printers = [
        printer({ name: 'Shop H2S', serialEnd: '7Q2X', state: 'printing', job: { sender: 'Alex Chen', you: false, pct: 61, left: '1 h 10 min', finish: '3:50 pm', desc: '12 instances' }, nozzles: [nz(0.6, 'hf'), nz(0.6, 'std'), nz(0.4, 'std')] }),
        printer({ name: 'Garage H2S', serialEnd: '3K9D', ending: { id: 'e1', kind: 'failed', when: 'at 10:05 am', who: 'Sam Rivera', news: true }, nozzles: [nz(0.6, 'hf'), nz(0.4, 'std')] }),
        printer({ name: 'Shop P1S', model: 'P1S', nozzle: 0.4, flow: null, flowReported: false, nozzleKnown: false, serialEnd: 'M41C', standing: 'believed', nozzles: [nz(0.4, 'std'), nz(0.2, 'std')] }),
        printer({ name: 'Alex\'s X1C', conn: 'c-alex', model: 'X1 Carbon', nozzle: 0.6, flow: 'hf', serialEnd: 'A8F2', standing: 'believed', nozzles: [nz(0.6, 'hf'), nz(0.4, 'std'), nz(0.4, 'hf')] }),
        printer({ name: 'Alex\'s A1', conn: 'c-alex', model: 'A1', nozzle: 0.4, flow: 'std', serialEnd: '5TZ7', standing: 'believed', nozzles: [nz(0.4, 'std'), nz(0.2, 'std'), nz(0.8, 'std')] })
      ];
      S.printers.push(printer({ name: 'Shop H2D', model: 'H2D', serialEnd: 'B7N4', standing: 'two' }));
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        prn('Alex Chen', 'Sat Dec 12', '9:02 am', ['Added the printer Garage H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '9:30 am', ['Added the profile Low fan of PETG.'], [OPS.lowFan]),
        prn('Sam Rivera', 'Sun Dec 13', '6:10 pm', ['Added the printer Shop P1S to the printer connector Shop.']),
        prn('Sam Rivera', 'Sun Dec 13', '6:20 pm', ['Added the printer Shop H2D to the printer connector Shop.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG, with the profile Standard.']),
        save(PS.ME, 'Mon Dec 14', '3:10 pm', ['Added the filament Black PPA, with the profile Standard.'], [OPS.blackPPA]),
        save('Sam Rivera', 'Mon Dec 14', '5:25 pm', ['Added the filament PA6-CF, with the profile Structural.'], [OPS.pa6cf]),
        save('Alex Chen', 'Tue Dec 15', '4:32 pm', ['Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under For download.', 'Added Bambu Lab P1P, 0.2 mm standard nozzle under For download.'], [OPS.dlX1C, OPS.dlP1P]),
        prn('Alex Chen', 'Tue Dec 15', '5:02 pm', ['Paired the printer connector Alex\'s house.']),
        prn('Alex Chen', 'Tue Dec 15', '5:10 pm', ['Added the printer Alex\'s X1C to the printer connector Alex\'s house.']),
        save('Sam Rivera', null, '11:20 am', ['Added the profile Warm of PETG.'], [OPS.warm]),
        save('Alex Chen', null, '1:58 pm', ['Changed the settings of Low fan of PETG.'], [OPS.lowFanLost]),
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
        printer({ name: 'Shop A1', model: 'A1', nozzle: 0.4, flow: 'hf', serialEnd: 'X9R2', standing: 'believed', catalogLine: 'nozzle_outside', nozzles: [nz(0.4, 'std')] }),
        printer({ name: 'Old P1P', model: 'P1P', nozzle: 0.2, flow: 'std', serialEnd: 'D4D4', standing: 'believed', catalogLine: 'not_offered', nozzles: [nz(0.4, 'std')] })
      ];
      history([
        prn('Alex Chen', 'Fri Dec 11', '7:40 pm', ['Paired the printer connector Shop.']),
        prn('Alex Chen', 'Fri Dec 11', '7:46 pm', ['Added the printer Shop H2S to the printer connector Shop.']),
        save('Sam Rivera', 'Sat Dec 12', '10:15 am', ['Added the filament Silk Blue, with the profile Standard.'], [OPS.silkLost]),
        save('Sam Rivera', 'Sat Dec 12', '10:20 am', ['Added Bambu Lab X1E, 0.8 mm High Flow nozzle under For download.'], [OPS.dlX1ELost]),
        prn('Alex Chen', 'Sun Dec 13', '2:10 pm', ['Added the printer Garage printer to the printer connector Shop.']),
        prn('Alex Chen', 'Sun Dec 13', '2:20 pm', ['Added the printer Shop H2D to the printer connector Shop.']),
        dflt('Mon Dec 14', ['Added the filament G-Flex PETG, with the profile Standard.']),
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
      target: null, nozzle: null, places: PS.WIDE_PLACES.map(function (p) { return p.slice(); }),
      slices: {}, keepUntil: '4:15 pm', configChangedAfter: false, laidOutFor: null, sliceRefusal: null,
      storageCard: false, signedWarn: false
    };
    S.step = 'parts';
    PS.setTarget(PS.startTarget(cfg));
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
  /* the printer type and nozzle the plate slices for: the target's model with the nozzle chosen at the
     Settings step */
  PS.targetKey = function (t) {
    t = t || S.plate.target;
    var p = PS.targetPrinter(t), n = S.plate.nozzle;
    var model = p ? p.model : parts(t ? t.slice(2) : PS.DEFAULT_PROFILE).model;
    if (!n) return p ? pkey(p.model, p.nozzle, p.flow) : (t ? t.slice(2) : PS.DEFAULT_PROFILE);
    return pkey(model, n.size, n.flow);
  };
  PS.targetName = function (t) { var p = PS.targetPrinter(t); return p ? p.name : 'Bambu Lab ' + parts(PS.targetKey(t)).model; };
  /* "Shop H2S · 0.6 mm High Flow nozzle": the printer and nozzle line of the summary at the top of each step */
  PS.targetLine = function () { return PS.targetName() + ' · ' + (S.plate.nozzle ? PS.nozzleWords(S.plate.nozzle) : 'Nozzle not known'); };
  /* the printer choice: supported printers by name, then For download */
  PS.choiceItems = function () {
    var cfg = PS.config(), items = [];
    PS.supportedPrinters().forEach(function (p) { items.push({ key: 'p:' + p.id, printer: p }); });
    cfg.downloads.filter(function (d) { return !d.lost; }).forEach(function (d) { items.push({ key: 'd:' + d.key, download: d.key }); });
    /* no printer and nothing for download: the printer type chosen at the Settings step, else the built-in default's */
    if (!items.length) { var k = S.plate && S.plate.target && S.plate.target.indexOf('d:') === 0 ? S.plate.target : 'd:' + PS.DEFAULT_PROFILE; items.push({ key: k, download: k.slice(2), builtin: true }); }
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
