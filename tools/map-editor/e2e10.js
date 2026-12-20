/* Maskullking 2026-12-06: after "Start the waves from scratch" new troops went to the allied computer player and only AI 1 was
   offered. IceStorm: player 3 is an allied computer (team of player 0), player 4 the enemy. */
const { chromium } = require('playwright'); const fs = require('fs'), cp = require('child_process');
const D = '/home/claude/game/Data/Mission/Live/9_IceStorm', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(900);
  await pg.click('#bWaves'); await pg.waitForTimeout(400);
  await pg.click('#wvFresh'); await pg.waitForTimeout(300);
  await pg.click('text=Add a group (for the next wave)'); await pg.waitForTimeout(150);
  for (const k of ['k:43', 'k:2']) { await pg.evaluate(([q, v]) => { const s = document.querySelector(q); s.value = v; s.onchange(); }, ['#wn0', k]); await pg.waitForTimeout(150); }
  await pg.evaluate(([q, v]) => { const s = document.querySelector(q); s.value = v; s.onchange(); }, ['#wn1', 'k:46']); await pg.waitForTimeout(150);
  const fb = await pg.evaluate(() => { const keep = S.waveSide; S.waveSide = null; const w = waveModel(S.stg); const save = w.lines; w.lines = []; const p = wavePlayer(w); w.lines = save; S.waveSide = keep; return p; });
  const aiOpts = await pg.$$eval('select', ss => { const s = ss.find(x => [...x.options].some(o => /engage/.test(o.text))); return s ? [...s.options].map(o => o.value) : []; });
  const r = await pg.evaluate(() => { const w = waveModel(S.stg); return w.lines.map(l => lineGet(l).troops.map(id => S.stg.troops.find(t => t.id === id).player)); });
  /* a map made with the old Map Forge: group troops on the allied player 3 -> the warning and its button fix them */
  await pg.evaluate(() => { const w = waveModel(S.stg); for (const l of w.lines) for (const id of lineGet(l).troops) { const t = S.stg.troops.find(x => x.id === id); t.raw[0x24] = 3; refreshTroop(t); } buildWaves(); });
  const warn = await pg.$eval('#wvSide', b => b.textContent).catch(() => null);
  await pg.screenshot({ path: OUT + '10_scratch_side.png' });
  await pg.click('#wvSide'); await pg.waitForTimeout(200);
  const fixed = await pg.evaluate(() => { const w = waveModel(S.stg); return w.lines.map(l => lineGet(l).troops.map(id => S.stg.troops.find(t => t.id === id).player)); });
  const warn2 = await pg.$('#wvSide');
  console.log(JSON.stringify({ errs, players: r, fallback: fb, warn, fixed, warnGone: !warn2, aiOpts })); await b.close();
})();
