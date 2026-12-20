/* troop picker (2026-12-07): "+ troop" opens a searchable picker; categories, search, keyboard, pick adds the troop; grass painter */
const { chromium } = require('playwright');
const D = '/home/claude/game/Data/Mission/Live/9_IceStorm';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(800);
  await pg.click('#bWaves'); await pg.waitForTimeout(400);
  const n0 = await pg.evaluate(() => lineGet(waveModel(S.stg).lines[0]).troops.length);
  const btns = await pg.$$('.wv-addbtn'); await btns[0].click(); await pg.waitForTimeout(150);
  const cats = await pg.$$eval('.tp-cat', c => c.map(x => x.textContent));
  await pg.screenshot({ path: '/tmp/picker1.png' });
  await pg.keyboard.type('golem'); await pg.waitForTimeout(100);
  const found = await pg.$$eval('.tp-item', c => c.map(x => x.textContent));
  await pg.screenshot({ path: '/tmp/picker2.png' });
  await pg.keyboard.press('ArrowDown'); const foc = await pg.evaluate(() => document.activeElement.className);
  await pg.keyboard.press('Enter'); await pg.waitForTimeout(200);
  const n1 = await pg.evaluate(() => lineGet(waveModel(S.stg).lines[0]).troops.length);
  const last = await pg.evaluate(() => { const l = lineGet(waveModel(S.stg).lines[0]); const id = l.troops[l.troops.length - 1]; const t = S.stg.troops.find(t => t.id === id); return jobName(t.job); });
  await (await pg.$$('.wv-addbtn'))[0].click(); await pg.waitForTimeout(100); await pg.keyboard.press('Escape');
  const closed = await pg.$$eval('.tp-pop', p => p.length);
  await (await pg.$$('.wv-addbtn'))[1].click(); await pg.waitForTimeout(100); await pg.mouse.click(5, 5); const closed2 = await pg.$$eval('.tp-pop', p => p.length);
  console.log(JSON.stringify({ errs, n0, n1, last, cats, found, foc, closed, closed2 }, null, 1));
  await b.close();
})();
