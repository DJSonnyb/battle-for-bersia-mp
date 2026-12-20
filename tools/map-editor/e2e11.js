/* Nokinsu 2026-12-07 (Camp Ambush, 20 waves): waves went on past 20 and the next wave came early. IceStorm as the test map:
   Number of waves read from the script (29), wave count fix, new troops below id 200, ids 200+ renumbered by the button. */
const { chromium } = require('playwright');
const D = '/home/claude/game/Data/Mission/Live/9_IceStorm', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(900);
  await pg.click('#bWaves'); await pg.waitForTimeout(400);
  const n0 = await pg.$eval('#wvBegin', i => i.value);
  /* groups only to wave 20, and three wave troops with high ids (as a map made with the old Map Forge) */
  await pg.evaluate(() => { const w = waveModel(S.stg); for (const l of w.lines) { const g = lineGet(l); if (g.to > 20) lineSet(l, { from: Math.min(g.from, 20), to: 20 }); }
    const l0 = w.lines[0]; const ids = lineGet(l0).troops; const hi = [205, 231, 380];
    ids.slice(0, 3).forEach((id, k) => { const t = S.stg.troops.find(x => x.id === id); new DataView(t.raw.buffer, t.raw.byteOffset).setInt32(0x20, hi[k], true); refreshTroop(t); });
    lineSet(l0, { troops: ids.map((id, k) => k < 3 ? hi[k] : id) }); buildWaves(); });
  const warn = await pg.$$eval('.wv-warn li', l => l.map(x => x.textContent));
  await pg.screenshot({ path: OUT + '11_waves_warn.png' });
  await pg.click('text=Make it 20 waves'); await pg.waitForTimeout(200);
  await pg.click('text=Give them ids below 200'); await pg.waitForTimeout(200);
  const after = await pg.evaluate(() => ({ n: document.getElementById('wvBegin').value, end: waveEnd(S.stg), l0: lineGet(waveModel(S.stg).lines[0]).troops,
    warn: [...document.querySelectorAll('.wv-warn li')].map(x => x.textContent), dup: S.stg.troops.length - new Set(S.stg.troops.map(t => t.id)).size }));
  const nt = await pg.evaluate(() => { const t = addTroop(S.stg, S.stg.troops[5], null); return t.id; });
  await pg.screenshot({ path: OUT + '11_waves_fixed.png' });
  console.log(JSON.stringify({ errs, n0, warn, after, newTroopId: nt }, null, 1)); await b.close();
})();
