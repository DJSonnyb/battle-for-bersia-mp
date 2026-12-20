/* ---------- Story and triggers (2026-12-07, Nokinsu: "a mission editor" / "triggers for mission and invasion maps") ----------
   Every map's stage file carries the game's own mission script: triggers, each with conditions (all must be true) and actions
   (run in order). The game checks them about once a second; a trigger fires once unless its last action lets it fire again.
   The catalogue (triggerdefs.js, made by make_triggerdefs.py) has every condition and action with its parameters; the ones that
   would run differently on each PC online, or that only work in the campaign, are not offered.
   Story lines: the map's own text, saved at the end of the stage file; the patched game shows line k as text id 60000 + k. */
/* test 37 (USER: objectives two sides fight over): "Player N's side wins" - stored as "Set a variable" Winner = N (the patched game
   reads Winner in Versus: that player's lobby team wins, the others lose). Shown as its own action. */
const WIN_DEF = { code: 9055, id: 'BFB_SIDE_WINS', title: "A player's side wins (Versus)", p: [{ k: 'PlayerID', n: 'player', t: 'i' }], d: 'Versus maps: the lobby team of this player wins the battle and every other side loses. Use it for objectives the sides fight over. (In Missions use "Mission complete".) Needs test build 37 or later.', cat: 'Mission end', hide: null, used: '' };
const TRIG_A_UI = TRIG_A.concat([WIN_DEF]);
const TC_BY = new Map(TRIG_C.map(d => [d.code, d])), TA_BY = new Map(TRIG_A_UI.map(d => [d.code, d]));
const trWinVar = s => (s.varList || []).find(v => v.name.toLowerCase() === 'winner');
const trIsWin = (s, c) => { const v = trWinVar(s); return c.code === 55 && v && c.params[0] && pVal(c.params[0]) === v.id; };
function trWinCall(s, player) { const v = trWinVar(s); const id = v ? v.id : addVar(s, 'Winner', 0); return { code: 55, params: [mkInt(id), mkInt(player + 1)] }; }
const WAVE_ACTS = new Set([183, 184, 185, 186]);
const CMP_TXT = ['is not', 'is exactly', 'is more than', 'is at least', 'is less than', 'is at most'];
const DIR_TXT = ['0 (north)', '1 (north-east)', '2 (east)', '3 (south-east)', '4 (south)', '5 (south-west)', '6 (west)', '7 (north-west)'];
const TR = { open: new Set(), showBuiltIn: false, base: null, orig: new Set() };

function trName(t) { return decName(t.name) || 'Trigger ' + t.id; }
function trIsInvasion(s) { return s.groups.some(g => g.triggers.some(t => t.acts.some(a => WAVE_ACTS.has(a.code)))); }
function trOrigIds() {
  if (TR.base !== S.stgOrig) { TR.base = S.stgOrig; TR.orig = new Set(); try { if (S.stgOrig) for (const g of parseStg(S.stgOrig).groups) for (const t of g.triggers) TR.orig.add(t.id); } catch (_) {} }
  return TR.orig;
}
function trOrigVars() { if (TR.vbase !== S.stgOrig) { TR.vbase = S.stgOrig; TR.ovars = new Set(); try { if (S.stgOrig) for (const v of parseStg(S.stgOrig).varList) TR.ovars.add(v.id); } catch (_) {} } return TR.ovars; }
const pHuman = s => { const i = s.playerType.findIndex(x => x === 1 || x === 2); return i < 0 ? 0 : i; };
const pEnemy = s => { const i = s.playerType.findIndex(x => x === 3); return i < 0 ? 1 : i; };
function trLabelParam(n) { return n.replace(/_/g, ' ').replace(/\b(a|b)$/, m => m.toUpperCase()).replace(/^op$/, 'test').replace(/^var$/, 'variable').replace(/^ai$/, 'AI orders'); }
function trDefault(s, p, code) {
  const k = p.k;
  if (k === 'TroopID') { const e = s.troops.find(t => s.playerType[t.player] === 3) || s.troops[0]; return e ? e.id : 0; }
  if (k === 'AreaID') return s.rects[0] ? s.rects[0].id : 0;
  if (k === 'PlayerID') return p.n.includes('2') || p.n === 'target' ? pEnemy(s) : pHuman(s);
  if (k === 'Compare') return code === 13 || code === 14 || code === 34 ? 5 : 3;
  if (k === 'seconds') return code === 51 ? 3 : 10;
  if (k === 'percent') return code === 13 || code === 14 || code === 34 ? 0 : 50;
  if (k === 'float') return p.n === 'distance' ? 1500 : 1;
  if (k === 'VarID') return s.varList && s.varList.length ? s.varList[s.varList.length - 1].id : 0;
  if (k === 'TextID' || k === 'TextID-as-string') return s.texts && s.texts.length ? TEXT_BASE + s.texts.length - 1 : 0;
  if (k === 'PortraitID') return 0;
  if (k === '0/1') return 1;
  if (k === 'count') return 3;
  if (k === 'AI_ID') return 1;
  return 0;
}
function trNewCall(s, def) {
  if (def.code === 9055) return trWinCall(s, pHuman(s));
  if (def.p.some(p => p.k === 'TextID' || p.k === 'TextID-as-string') && !(s.texts && s.texts.length)) { s.texts = s.texts || []; s.texts.push('Type the line here.'); }
  if (def.p.some(p => p.k === 'VarID') && s.varList && !s.varList.length) addVar(s, 'Stage', 0);
  return newCall(def, def.p.map(p => { const v = trDefault(s, p, def.code); return p.t === 's' ? String(v) : v; }));
}
const trClean = v => v.replace(/[\r\n]+/g, ' ').replace(/[<>]/g, '').replace(/%/g, ' percent').slice(0, 300);
function trRefresh() { const sc = $('trigs').scrollTop; buildTriggers(); $('trigs').scrollTop = sc; needDraw = true; }
function trEdit(fn) {
  pushUndo(); fn();
  /* a map without waves but with computer enemies that gets triggers of its own becomes a custom mission (listed under Missions),
     unless unticked; an all-human map stays Versus (objectives the sides fight over) */
  const s = S.stg; if (s && s.mission === undefined && !trIsInvasion(s) && s.playerType.includes(3) && trigList(s).some(t => !trOrigIds().has(t.id))) { s.mission = true; toast('This map is now a custom mission: the game lists it under Missions. Untick "Custom mission" at the top to keep it a Versus map.', 6000); }
  trRefresh();
}

/* one parameter: a control that writes straight into the call */
function trParam(s, call, i, p, def) {
  const v = call.params[i], cur = v ? pVal(v) : 0, lab = trLabelParam(p.n);
  const wrap = el('label', { class: 'tr-p' }, el('span', { class: 'tr-pl', text: lab }));
  const set = x => trEdit(() => setParam(call, i, p.t, x));
  const sel = (opts, value) => {
    const e = el('select', { 'aria-label': lab });
    let found = false;
    for (const [val, txt] of opts) { const o = el('option', { value: String(val), text: txt }); if (String(val) === String(value)) { o.selected = true; found = true; } e.append(o); }
    if (!found) { const o = el('option', { value: String(value), text: '#' + value + ' (not in this map)' }); o.selected = true; e.prepend(o); }
    return e;
  };
  const num = (value, step, unit, conv) => {
    const e = el('input', { type: 'number', step: String(step || 1), value: String(conv ? conv.to(value) : value), 'aria-label': lab, style: 'width:84px' });
    e.onchange = () => { if (e.value !== '' && isFinite(+e.value)) set(conv ? conv.from(+e.value) : +e.value); };
    return unit ? [e, el('span', { class: 'tr-unit', text: unit })] : [e];
  };
  let ctl;
  if ((def.code === 71 || def.code === 84) && p.n === 'amount') { ctl = sel([[0, 'light'], [1, 'heavy']], cur); ctl.onchange = () => set(+ctl.value); wrap.append(ctl); return wrap; }
  switch (p.k) {
    case 'TroopID': {
      const opts = s.troops.slice().sort((a, b) => a.player - b.player || a.id - b.id).map(t => [t.id, `#${t.id} ${tLabel(t).replace(/ #\d+$/, '')} · player ${t.player + 1}${t.start ? '' : ' (arrives later)'}`]);
      ctl = sel(opts, cur); ctl.onchange = () => set(+ctl.value); break;
    }
    case 'AreaID': { ctl = sel(s.rects.map(a => [a.id, `A${a.id} ${a.name || ''}`.trim()]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'PlayerID': { ctl = sel([0, 1, 2, 3, 4, 5, 6, 7].map(k => [k, `Player ${k + 1}` + (s.playerType[k] ? ' · ' + sideLabel(k, s.playerType[k]) : ' (empty slot)')]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'Compare': { ctl = sel(CMP_TXT.map((t, k) => [k, t]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'VarID': {
      const opts = (s.varList || []).map(x => [x.id, x.name + ' (#' + x.id + ')']); opts.push(['new', '+ New variable']);
      ctl = sel(opts, cur); ctl.onchange = () => { if (ctl.value === 'new') trEdit(() => { const id = addVar(s, 'Var' + ((s.varList || []).length + 1), 0); setParam(call, i, p.t, id); }); else set(+ctl.value); }; break;
    }
    case 'TriggerID': { ctl = sel(trigList(s).map(t => [t.id, trName(t) + ' (#' + t.id + ')']), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'PortraitID': { ctl = sel(PORTRAIT_NAMES.map((n, k) => [k, n]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'AbilityID': { ctl = sel(ABILITY_NAMES.map((n, k) => [k, n]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'direction': { ctl = sel(DIR_TXT.map((n, k) => [k, n]), cur); ctl.onchange = () => set(+ctl.value); break; }
    case '0/1': { ctl = sel([[0, 'off'], [1, 'on']], cur); ctl.onchange = () => set(+ctl.value); break; }
    case 'TextID': case 'TextID-as-string': {
      const n = +cur, lines = s.texts || [], isOwn = n >= TEXT_BASE && n < TEXT_BASE + lines.length;
      const opts = lines.map((t, k) => [TEXT_BASE + k, `Line ${k + 1}: ${t.length > 40 ? t.slice(0, 40) + '…' : t}`]);
      opts.push(['new', '+ New story line'], ['game', 'Game text number…']);
      ctl = sel(opts, isOwn ? n : 'game');
      ctl.onchange = () => {
        if (ctl.value === 'new') trEdit(() => { s.texts = s.texts || []; s.texts.push('Type the line here.'); setParam(call, i, p.t, TEXT_BASE + s.texts.length - 1); TR.focusLine = s.texts.length - 1; });
        else if (ctl.value === 'game') set(isOwn ? 2000 : n);
        else set(+ctl.value);
      };
      wrap.append(ctl);
      if (!isOwn) { const [e] = num(n, 1); e.title = 'A line of the game\'s own text tables (only lines every map can show are safe: system texts)'; wrap.append(e); }
      return wrap;
    }
    case 'AI_ID': {
      const defs = (typeof BUILTIN_AI === 'object' && BUILTIN_AI['ai2_ruin.txt']) || {};
      const ids = [...new Set([+cur, ...Object.keys(S.ai && Object.keys(S.ai).length ? S.ai : defs).map(Number)])].sort((a, b) => a - b);
      const src = S.ai && Object.keys(S.ai).length ? S.ai : defs;
      ctl = sel(ids.map(id => [id, src[id] ? `${id} · ${src[id].sum}` : 'AI ' + id]), cur); ctl.onchange = () => set(+ctl.value); break;
    }
    case 'PropID': {
      const props = (S.m ? S.m.props : []).filter(q => !isTreeLike(q.id) && !(typeof GRASS_SET !== 'undefined' && GRASS_SET.has(q.id)) && q.inst >= 0).slice(0, 400);
      ctl = sel(props.map(q => [q.inst, `#${q.inst} ${propKind(q.id)}`]), cur); ctl.onchange = () => set(+ctl.value); break;
    }
    case 'seconds': wrap.append(...num(cur, 1, 's')); return wrap;
    case 'ticks': wrap.append(...num(cur, 1, 'ticks (30 = 1 s)')); return wrap;
    case 'percent': wrap.append(...num(cur, 1, '%')); return wrap;
    case 'float': if (p.n === 'distance') { wrap.append(...num(cur, 0.5, 'm', { to: x => +(x / 100).toFixed(2), from: x => x * 100 })); return wrap; } wrap.append(...num(cur, 0.1)); return wrap;
    case 'string': {
      const e = el('input', { type: 'text', value: String(cur), 'aria-label': lab, style: 'width:160px' }); e.onchange = () => set(e.value); wrap.append(e); return wrap;
    }
    default: wrap.append(...num(cur, p.t === 'f' ? 0.1 : 1)); return wrap;
  }
  wrap.append(ctl);
  return wrap;
}
function trPickKind(defs, btn, onPick, ph) {
  const cats = [];
  for (const d of defs) { if (d.hide) continue; let g = cats.find(c => c.short === d.cat); if (!g) { g = { short: d.cat, colour: 'var(--bronze)', opts: [] }; cats.push(g); } g.opts.push({ value: d.code, text: d.title + ' · ' + d.d.replace(/\s+/g, ' ').slice(0, 70) + (d.d.length > 70 ? '…' : ''), title: d.d }); }
  openPickerGroups(cats, btn, v => onPick(+v), ph);
}
function trRow(s, list, k, isCond, t) {
  const call = list[k], win = !isCond && trIsWin(s, call), def = win ? WIN_DEF : (isCond ? TC_BY : TA_BY).get(call.code) || { code: call.code, title: 'Code ' + call.code, p: call.params.map(() => ({ k: 'int', n: 'value', t: 'i' })), d: '', hide: 'unknown code' };
  const row = el('div', { class: 'tr-row' });
  const kind = el('button', { type: 'button', class: 'btn tr-kind', text: def.title, title: def.d + (def.hide ? '\n\nNot offered in new rows: ' + def.hide + '.' : '') + '\n\nClick to change it.' });
  kind.onclick = () => trPickKind(isCond ? TRIG_C : TRIG_A_UI, kind, code => trEdit(() => { list[k] = trNewCall(s, (isCond ? TC_BY : TA_BY).get(code)); }), isCond ? 'Search conditions, e.g. area, HP, time' : 'Search actions, e.g. says, appears, win');
  row.append(el('span', { class: 'tr-n', text: String(k + 1) }), kind);
  if (def.hide) row.append(el('span', { class: 'tr-warn', text: '(' + def.hide + ')' }));
  const ps = el('span', { class: 'tr-ps' });
  if (win) {   /* the player's slot is stored + 1 in the second parameter */
    const sel = el('select', { 'aria-label': 'player' });
    for (let q = 0; q < 8; q++) { const o = el('option', { value: String(q), text: `Player ${q + 1}` + (s.playerType[q] ? ' · ' + ((s.playerType[q] === 1 || s.playerType[q] === 2) ? 'human' : sideLabel(q, s.playerType[q])) : ' (empty slot)') }); if (q === pVal(call.params[1]) - 1) o.selected = true; sel.append(o); }
    sel.onchange = () => trEdit(() => setParam(call, 1, 'i', +sel.value + 1));
    ps.append(el('label', { class: 'tr-p' }, el('span', { class: 'tr-pl', text: 'player' }), sel));
  } else def.p.forEach((p, i) => { if (i < call.params.length) ps.append(trParam(s, call, i, p, def)); });
  row.append(ps);
  /* a story line used here: edit it right in the row */
  def.p.forEach((p, i) => {
    if ((p.k === 'TextID' || p.k === 'TextID-as-string') && call.params[i]) {
      const n = +pVal(call.params[i]) - TEXT_BASE;
      if (s.texts && n >= 0 && n < s.texts.length) {
        const ta = el('textarea', { class: 'tr-line', rows: '2', maxlength: '300', 'aria-label': 'Story line ' + (n + 1) });
        ta.value = s.texts[n]; ta.onchange = () => { pushUndo(); s.texts[n] = trClean(ta.value); ta.value = s.texts[n]; };
        if (TR.focusLine === n) { setTimeout(() => { ta.focus(); ta.select(); }, 0); TR.focusLine = null; }
        row.append(ta);
      }
    }
  });
  const tools = el('span', { class: 'tr-tools' });
  const b = (txt, lab, fn, dis) => { const x = el('button', { type: 'button', class: 'btn tr-sm', text: txt, 'aria-label': lab, title: lab }); x.disabled = !!dis; x.onclick = fn; tools.append(x); };
  const last = list.length - 1 - (!isCond && trRepeats(t) ? 1 : 0);
  b('↑', 'Move up', () => trEdit(() => { [list[k - 1], list[k]] = [list[k], list[k - 1]]; }), k === 0);
  b('↓', 'Move down', () => trEdit(() => { [list[k + 1], list[k]] = [list[k], list[k + 1]]; }), k >= last);
  b('×', 'Remove', () => trEdit(() => { list.splice(k, 1); }));
  row.append(tools);
  return row;
}
const trRepeats = t => t.acts.length > 0 && t.acts[t.acts.length - 1].code === 53;
function trCard(s, t, locked) {
  const card = el('details', { class: 'tr-card' + (locked ? ' tr-locked' : '') });
  card.open = TR.open.has(t.id);
  card.ontoggle = () => { if (card.open) TR.open.add(t.id); else TR.open.delete(t.id); };
  const nC = t.conds.length, nA = t.acts.length - (trRepeats(t) ? 1 : 0);
  card.append(el('summary', {}, el('b', { text: trName(t) }), el('span', { class: 'tr-sum', text: ` · #${t.id} · ${nC ? nC + ' condition' + (nC > 1 ? 's' : '') : 'at the start'} → ${nA} action${nA === 1 ? '' : 's'}${trRepeats(t) ? ' · repeats' : ''}` })));
  if (locked) { card.append(el('p', { class: 'note', text: 'Part of the Invasion wave script. Change waves in the Waves panel; edit this only if you know the wave script.' })); }
  const head = el('div', { class: 'row tr-head' });
  const nm = el('input', { type: 'text', value: trName(t), maxlength: '60', 'aria-label': 'Trigger name', style: 'flex:1;min-width:160px' });
  nm.onchange = () => trEdit(() => { t.name = name64(nm.value || 'Trigger'); });
  const rep = el('label', { class: 'tr-chk' }, el('input', { type: 'checkbox' }), document.createTextNode(' Can fire again'));
  rep.title = 'After its actions, the trigger waits for its conditions again (adds "Let this trigger fire again" as the last action).';
  rep.firstChild.checked = trRepeats(t);
  rep.firstChild.onchange = () => trEdit(() => { if (trRepeats(t)) t.acts.pop(); else t.acts.push(newCall(TA_BY.get(53))); });
  const list = trigList(s), at = list.indexOf(t);
  const tb = (txt, lab, fn, dis) => { const x = el('button', { type: 'button', class: 'btn tr-sm', text: txt, title: lab, 'aria-label': lab }); x.disabled = !!dis; x.onclick = fn; head.append(x); };
  head.append(nm, rep);
  tb('↑', 'Run earlier (triggers are checked from the top)', () => trEdit(() => { [list[at - 1], list[at]] = [list[at], list[at - 1]]; }), at <= 0);
  tb('↓', 'Run later', () => trEdit(() => { [list[at + 1], list[at]] = [list[at], list[at + 1]]; }), at >= list.length - 1);
  tb('Copy', 'Duplicate this trigger', () => trEdit(() => { const c = newTrigger(s, trName(t) + ' copy'); c.conds = t.conds.map(x => ({ code: x.code, params: x.params.map(v => ({ ...v, b: v.b && v.b.slice(), s: v.s && v.s.slice() })) })); c.acts = t.acts.map(x => ({ code: x.code, params: x.params.map(v => ({ ...v, b: v.b && v.b.slice(), s: v.s && v.s.slice() })) })); TR.open.add(c.id); }));
  tb('Delete', 'Delete this trigger', () => trEdit(() => { list.splice(list.indexOf(t), 1); toast('Trigger deleted. Ctrl+Z brings it back.'); }));
  card.append(head);
  card.append(el('div', { class: 'tr-h', text: 'When all of these are true' }));
  if (!t.conds.length) card.append(el('p', { class: 'note', text: 'No conditions: it fires as soon as the battle starts.' }));
  t.conds.forEach((c, k) => card.append(trRow(s, t.conds, k, true, t)));
  const ac = el('button', { type: 'button', class: 'btn tr-add', text: '+ Add a condition' });
  ac.onclick = () => trPickKind(TRIG_C, ac, code => trEdit(() => t.conds.push(trNewCall(s, TC_BY.get(code)))), 'Search conditions, e.g. area, HP, time');
  card.append(ac);
  card.append(el('div', { class: 'tr-h', text: 'Then do these, in order' }));
  const nAct = t.acts.length - (trRepeats(t) ? 1 : 0);
  for (let k = 0; k < nAct; k++) card.append(trRow(s, t.acts, k, false, t));
  const aa = el('button', { type: 'button', class: 'btn tr-add', text: '+ Add an action' });
  aa.onclick = () => trPickKind(TRIG_A_UI, aa, code => trEdit(() => { const c = trNewCall(s, TA_BY.get(code)); if (trRepeats(t)) t.acts.splice(t.acts.length - 1, 0, c); else t.acts.push(c); }), 'Search actions, e.g. says, appears, win');
  card.append(aa);
  return card;
}

/* ready-made triggers */
function trTemplates(s) {
  const H = pHuman(s), E = pEnemy(s), A0 = s.rects[0] ? s.rects[0].id : 0;
  const enemy = s.troops.find(t => s.playerType[t.player] === 3), later = s.troops.find(t => !t.start) || enemy;
  const tid = t => t ? t.id : 0;
  const mk = (name, conds, acts, rep) => { const t = newTrigger(s, name); for (const [c, v] of conds) t.conds.push(newCall(TC_BY.get(c), v)); for (const [c, v] of acts) t.acts.push(newCall(TA_BY.get(c), v)); if (rep) t.acts.push(newCall(TA_BY.get(53))); TR.open.add(t.id); return t; };
  const line = txt => { s.texts = s.texts || []; s.texts.push(txt); return TEXT_BASE + s.texts.length - 1; };
  return [
    ['Opening words', 'A character speaks when the battle starts.', () => { const a = line('Hold this ground until the reinforcements arrive!'); mk('Opening words', [[27, []]], [[51, [2]], [6, [0, a]]]); }],
    ['Reinforcements arrive', 'When any troop of player ' + (H + 1) + ' reaches an area, a troop that starts hidden joins in.', () => { mk('Reinforcements', [[26, [A0, H]]], [[8, [tid(later)]], [11, [tid(later), A0]], [99, [line('Reinforcements have arrived!'), 5, 0]]]); }],
    ['Ambush', 'When a player troop enters an area, an enemy troop that starts hidden appears (it fights with its own AI orders).', () => { mk('Ambush', [[26, [A0, H]]], [[8, [tid(later)]], [6, [9, line('Now! Attack them!')]]]); }],
    ['Win: beat the boss', 'The players win when one enemy troop is beaten.', () => { mk('Boss beaten', [[13, [tid(enemy), 0, 5]]], [[6, [0, line('Their leader has fallen!')]], [49, []]]); }],
    ['Win: beat every enemy', 'The players win when every troop of player ' + (E + 1) + ' is beaten.', () => { mk('All enemies beaten', [[20, [E, 0]]], [[49, []]]); }],
    ['Win: hold out', 'The players win after 10 minutes.', () => { mk('Held out', [[0, [600, 3]]], [[54, [line('We held them off!')]], [49, []]]); }],
    ['Lose: protect a troop', 'The players lose if one of their troops is beaten.', () => { const own = s.troops.find(t => t.player === H); mk('Protected troop lost', [[13, [tid(own), 0, 5]]], [[50, []]]); }],
    ['Reach the goal', 'The players win when a troop of theirs reaches an area.', () => { mk('Goal reached', [[26, [A0, H]]], [[97, [A0]], [49, []]]); }],
    ['Capture the objective (Versus)', 'The first side to get a troop into an area wins (only the first one counts): one trigger for each human player.', () => {
      s.playerType.forEach((pt, p) => { if (pt !== 1 && pt !== 2) return; const win = trWinCall(s, p), wv = pVal(win.params[0]); const t = newTrigger(s, 'Player ' + (p + 1) + ' takes the objective'); t.conds.push(newCall(TC_BY.get(26), [A0, p]), newCall(TC_BY.get(19), [wv, 0, 1])); t.acts.push(win, newCall(TA_BY.get(99), [line('Player ' + (p + 1) + '\'s side has taken the objective!'), 5, 0])); TR.open.add(t.id); });
    }],
    ['Story step counter', 'A variable remembers how far the story got; the next trigger waits for it.', () => {
      const v = addVar(s, 'Stage', 0);
      mk('Step 1', [[26, [A0, H]]], [[6, [0, line('The first part is done. On to the bridge!')]], [55, [v, 1]]]);
      mk('Step 2', [[19, [v, 1, 1]], [0, [30, 3]]], [[6, [0, line('Step two begins.')]], [55, [v, 2]]]);
    }],
  ];
}

function trCheck(s) {
  const w = [];
  const troops = new Set(s.troops.map(t => t.id)), areas = new Set(s.rects.map(a => a.id)), vars = new Set((s.varList || []).map(v => v.id)), trigs = new Set(trigList(s).map(t => t.id));
  const nl = (s.texts || []).length;
  for (const t of trigList(s)) for (const [isC, list] of [[true, t.conds], [false, t.acts]]) list.forEach((c, k) => {
    const def = (isC ? TC_BY : TA_BY).get(c.code); if (!def) return;
    def.p.forEach((p, i) => {
      if (!c.params[i]) return; const v = pVal(c.params[i]), where = `"${trName(t)}", ${isC ? 'condition' : 'action'} ${k + 1} (${def.title})`;
      if (p.k === 'TroopID' && v >= 0 && !troops.has(v)) w.push(`${where}: troop #${v} is not in this map.`);
      if (p.k === 'AreaID' && v >= 0 && !areas.has(v)) w.push(`${where}: area A${v} is not in this map.`);
      if (p.k === 'VarID' && v < 1000 && !vars.has(v)) w.push(`${where}: variable #${v} does not exist.`);
      if (p.k === 'TriggerID' && !trigs.has(v)) w.push(`${where}: trigger #${v} does not exist.`);
      if ((p.k === 'TextID' || p.k === 'TextID-as-string') && +v >= TEXT_BASE && +v >= TEXT_BASE + nl) w.push(`${where}: story line ${+v - TEXT_BASE + 1} does not exist.`);
      if (p.k === 'PlayerID' && !s.playerType[v]) w.push(`${where}: player ${v + 1} is an empty slot.`);
    });
  });
  { const all = trigList(s).flatMap(t => t.acts), endA = all.some(a => a.code === 49 || a.code === 50), winA = all.some(a => trIsWin(s, a));
    if (!s.mission && !trIsInvasion(s) && endA && s.playerType.filter(x => x === 1 || x === 2).length > 1) w.push('This is a Versus map: "Mission complete" makes EVERY side win (and "Mission failed" every side lose). For objectives the sides fight over use "A player\'s side wins (Versus)", or tick "Custom mission" if all players are on one side.');
    if ((s.mission || trIsInvasion(s)) && winA) w.push('"A player\'s side wins" only works on Versus maps; in Missions and Invasion use "Mission complete".'); }
  if (s.mission && !trIsInvasion(s)) {
    const acts = trigList(s).flatMap(t => t.acts.map(a => a.code));
    if (!acts.includes(49)) w.push('Nothing wins this mission: add "Mission complete (players win)" to a trigger (e.g. the "Win: beat every enemy" template). Without it the battle only ends when the players are wiped out.');
  }
  return w;
}

function buildTriggers() {
  const box = $('trigBody'); box.innerHTML = '';
  const s = S.stg;
  if (!s) { box.append(el('p', { class: 'note', text: 'Open a map first: press Open map files… and pick its .map, .stg and .dds files.' })); return; }
  const inv = trIsInvasion(s), orig = trOrigIds(), list = trigList(s);
  const builtIn = t => inv && orig.has(t.id) && !t.acts.some(a => a.code === 6);

  /* guide */
  const guide = el('details', { class: 'wv-card wv-guide' });
  try { if (localStorage.getItem('bmf.trGuide') !== 'closed') guide.open = true; } catch (_) { guide.open = true; }
  guide.ontoggle = () => { try { localStorage.setItem('bmf.trGuide', guide.open ? 'open' : 'closed'); } catch (_) {} };
  const ol = el('ol');
  [['Triggers. ', 'A trigger waits until ALL its conditions are true, then runs its actions from top to bottom, once. Tick "Can fire again" to let it run again the next time its conditions are true. The game checks the triggers about once a second, from the top of the list.'],
   ['No conditions = at the start. ', 'A trigger with no conditions (or "Always") runs as soon as the battle starts - good for opening words.'],
   ['Waiting. ', '"Wait (seconds)" holds the rest of that trigger\'s actions; other triggers keep running. "Character says a line" waits until the line is over.'],
   ['Story lines. ', 'Your own text, saved inside the map. Pick "+ New story line" in any text box, then type the line right under the action (300 letters at most). Lines have no voice; they stay on screen long enough to read.'],
   ['Steps of a story. ', 'Use a variable (e.g. "Stage"): one trigger sets it to 1, the next waits for "Stage is exactly 1". See the Story step counter template.'],
   ['Winning and losing. ', '"Mission complete" ends the battle with a win for the players, "Mission failed" with a loss. A custom mission is played in the game\'s Missions mode, all players on one side against the computer; if everyone is wiped out it is a loss.'],
   ['Online. ', 'Only conditions and actions that run the same on every PC are offered (no camera scenes, no "selected troop", no letterbox). Custom missions and story lines need the Battle for Bersia MP test build 37 or later on every PC.']
  ].forEach(([b, t]) => ol.append(el('li', {}, el('b', { text: b }), t)));
  guide.append(el('summary', { text: 'How triggers work' }), ol);
  box.append(guide);

  /* custom mission mark */
  { const mc = el('div', { class: 'wv-card' }, el('h3', { text: 'Custom mission' }));
    const lab = el('label', { class: 'tr-chk', style: 'color:var(--fg);font-size:14px' }, el('input', { type: 'checkbox' }), document.createTextNode(' This map is a custom mission (listed under Missions in the game)'));
    const cb = lab.firstChild; cb.checked = !!s.mission && !inv; cb.disabled = inv;
    cb.onchange = () => { pushUndo(); s.mission = cb.checked; trRefresh(); };
    mc.append(lab, el('p', { class: 'note', text: inv ? 'This is an Invasion map (it has waves): it stays under Invasion. Its triggers still work there.' : 'Missions: every player is on one side against the computer. Your triggers decide the win ("Mission complete") or the loss ("Mission failed"); if everyone is wiped out it is a loss. The number of players is the number of human slots in the map (Sides and spawn areas). Unticked, the map is listed under Versus.' }));
    box.append(mc); }
  const w = trCheck(s);
  if (w.length) { const wc = el('div', { class: 'wv-card wv-warn' }, el('h3', { text: 'Check these' })); const ul = el('ul'); w.slice(0, 30).forEach(x => ul.append(el('li', { text: x }))); if (w.length > 30) ul.append(el('li', { text: `… and ${w.length - 30} more.` })); wc.append(ul); box.append(wc); }

  /* triggers */
  const tc = el('div', { class: 'wv-card' }, el('h3', { text: 'Triggers' }));
  const mine = list.filter(t => !builtIn(t)), wave = list.filter(builtIn);
  if (!mine.length) tc.append(el('p', { class: 'note', text: 'No triggers of your own yet. Add one below, or start from a template.' }));
  for (const t of mine) tc.append(trCard(s, t, false));
  const nb = el('div', { class: 'row' });
  nb.append(el('button', { type: 'button', class: 'btn primary', text: '+ New trigger', onclick: () => trEdit(() => { const t = newTrigger(s, 'Trigger ' + (mine.length + 1)); TR.open.add(t.id); }) }));
  tc.append(nb);
  if (wave.length) {
    const wd = el('details', { class: 'tr-built' }); wd.open = TR.showBuiltIn; wd.ontoggle = () => { TR.showBuiltIn = wd.open; };
    wd.append(el('summary', { text: `Invasion wave script (${wave.length} triggers, built in)` }));
    for (const t of wave) wd.append(trCard(s, t, true));
    tc.append(wd);
  }
  box.append(tc);

  /* templates */
  const tp = el('div', { class: 'wv-card' }, el('h3', { text: 'Start from a template' }), el('p', { class: 'note', text: 'Adds ready-made triggers that you can then change. Check the troops and areas they name.' }));
  const tg = el('div', { class: 'tr-tpl' });
  for (const [name, desc, fn] of trTemplates(s)) tg.append(el('button', { type: 'button', class: 'tp-item', style: '--c:var(--bronze)', onclick: () => trEdit(() => { fn(); toast('Added "' + name + '". It is open at the bottom of Triggers.'); }) }, el('span', { class: 'tp-name', text: name }), el('span', { class: 'tp-sub', text: desc })));
  tp.append(tg); box.append(tp);

  /* story lines */
  const lc = el('div', { class: 'wv-card' }, el('h3', { text: 'Story lines' }), el('p', { class: 'note', text: 'Text shown by "Character says a line", subtitles and message windows. Saved inside the map file.' }));
  const uses = new Map();
  for (const t of list) for (const c of [...t.conds, ...t.acts]) { const def = (t.conds.includes(c) ? TC_BY : TA_BY).get(c.code); if (def) def.p.forEach((p, i) => { if ((p.k === 'TextID' || p.k === 'TextID-as-string') && c.params[i]) { const n = +pVal(c.params[i]) - TEXT_BASE; uses.set(n, (uses.get(n) || 0) + 1); } }); }
  (s.texts || []).forEach((txt, k) => {
    const ta = el('textarea', { rows: '2', maxlength: '300', class: 'tr-line', 'aria-label': 'Story line ' + (k + 1) }); ta.value = txt;
    ta.onchange = () => { pushUndo(); s.texts[k] = trClean(ta.value); ta.value = s.texts[k]; };
    const del = el('button', { type: 'button', class: 'btn tr-sm', text: 'Delete', title: uses.get(k) ? 'Used by ' + uses.get(k) + ' action(s): remove those first' : 'Delete this line' });
    del.disabled = !!uses.get(k);
    del.onclick = () => trEdit(() => { s.texts.splice(k, 1); trShiftText(s, k); });
    lc.append(el('div', { class: 'tr-lrow' }, el('span', { class: 'tr-n', text: String(k + 1) }), ta, el('span', { class: 'tr-unit', text: uses.get(k) ? 'used ' + uses.get(k) + '×' : 'not used' }), del));
  });
  lc.append(el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: '+ Add a story line', onclick: () => trEdit(() => { s.texts = s.texts || []; s.texts.push('Type the line here.'); }) })));
  box.append(lc);

  /* variables */
  const vc = el('div', { class: 'wv-card' }, el('h3', { text: 'Variables' }), el('p', { class: 'note', text: 'Numbers the script remembers (a story step, a counter). Each starts at its start value.' }));
  if (s.varList) {
    const vuse = new Map(), ov = trOrigVars();
    for (const t of list) for (const [isC, L] of [[true, t.conds], [false, t.acts]]) for (const c of L) { const def = (isC ? TC_BY : TA_BY).get(c.code); if (def) def.p.forEach((p, i) => { if (p.k === 'VarID' && c.params[i]) { const id = pVal(c.params[i]); vuse.set(id, (vuse.get(id) || 0) + 1); } }); }
    for (const v of s.varList) {
      const nm = el('input', { type: 'text', value: v.name, maxlength: '40', 'aria-label': 'Variable name', style: 'width:160px' });
      nm.onchange = () => { if (nm.value.trim()) trEdit(() => renameVar(v, nm.value.trim())); };
      const st = el('input', { type: 'number', value: String(v.v.t === 1 ? pFloat(v.v) : v.v.b ? pInt(v.v) : 0), 'aria-label': 'Start value', style: 'width:80px' });
      st.disabled = v.v.t !== 0; st.onchange = () => { if (isFinite(+st.value)) trEdit(() => { v.v = mkInt(Math.round(+st.value)); }); };
      const del = el('button', { type: 'button', class: 'btn tr-sm', text: 'Delete' }); del.disabled = !!vuse.get(v.id) || (inv && ov.has(v.id));
      del.title = del.disabled ? 'In use (or part of the Invasion script)' : 'Delete this variable';
      if (inv && ov.has(v.id)) { nm.disabled = true; nm.title = 'Part of the Invasion script: the game looks it up by this name'; }
      del.onclick = () => trEdit(() => { s.varList.splice(s.varList.indexOf(v), 1); });
      vc.append(el('div', { class: 'tr-lrow' }, el('span', { class: 'tr-n', text: '#' + v.id }), nm, el('span', { class: 'tr-unit', text: 'starts at' }), st, el('span', { class: 'tr-unit', text: vuse.get(v.id) ? 'used ' + vuse.get(v.id) + '×' : 'not used' }), del));
    }
    vc.append(el('div', { class: 'row' }, el('button', { type: 'button', class: 'btn', text: '+ Add a variable', onclick: () => trEdit(() => addVar(s, 'Var' + (s.varList.length + 1), 0)) })));
  }
  box.append(vc);
}
/* a deleted story line: later lines move up one */
function trShiftText(s, k) {
  for (const t of trigList(s)) for (const [isC, L] of [[true, t.conds], [false, t.acts]]) for (const c of L) {
    const def = (isC ? TC_BY : TA_BY).get(c.code); if (!def) continue;
    def.p.forEach((p, i) => { if ((p.k === 'TextID' || p.k === 'TextID-as-string') && c.params[i]) { const n = +pVal(c.params[i]); if (n > TEXT_BASE + k && n < TEXT_BASE + 1000) setParam(c, i, p.t, n - 1); } });
  }
}
function initTriggers() {
  { const real = buildTriggers; buildTriggers = function () { try { real(); } catch (e) { console.error(e); const box = $('trigBody'); box.innerHTML = ''; box.append(el('p', { class: 'note', text: 'The triggers page could not be shown for this map (' + (e && e.message || e) + '). Please send a screenshot of this to the map editor thread, with the name of the map you opened.' })); } }; }
  $('bTrig').onclick = () => {
    const p = $('trigs'), open = p.hidden;
    if (open && !$('waves').hidden) $('bWaves').click();
    p.hidden = !open; document.querySelector('.app').classList.toggle('wv-open', open); document.querySelector('.app').classList.toggle('tr-open', open);
    $('bTrig').setAttribute('aria-pressed', open ? 'true' : 'false'); $('bTrig').textContent = open ? 'Back to the map' : 'Triggers';
    if (open) buildTriggers(); needDraw = true;
  };
}
