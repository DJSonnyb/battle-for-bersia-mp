/* Story and triggers panel (2026-12-07): templates, edit a row, story line, variable, export and read back */
const { chromium } = require('playwright');
const D = '/home/claude/game/Data/Mission/Live/6_AgerSanguini';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message)); pg.on('console', m => { if (m.type() === 'error' && !/ERR_TUNNEL|Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  const fs = require('fs'); const files = [D + '.map', D + '.stg']; if (fs.existsSync(D + '.dds')) files.push(D + '.dds');
  await pg.setInputFiles('#fileIn', files); await pg.waitForTimeout(900);
  await pg.click('#bTrig'); await pg.waitForTimeout(300);
  const t0 = await pg.evaluate(() => trigList(S.stg).length);
  for (const name of ['Opening words', 'Win: beat every enemy', 'Story step counter']) { await pg.click(`.tr-tpl .tp-item:has-text("${name}")`); await pg.waitForTimeout(150); }
  const t1 = await pg.evaluate(() => ({ n: trigList(S.stg).length, texts: S.stg.texts.slice(), vars: S.stg.varList.map(v => v.name) }));
  /* change the portrait of the opening line to Ellen, and type a new line */
  const sel = await pg.$('.tr-card[open] .tr-row select'); await sel.selectOption({ label: 'Ellen' }); await pg.waitForTimeout(150);
  const ta = await pg.$('.tr-card[open] textarea.tr-line'); await ta.fill('Ellen: We hold the bridge, whatever it costs.'); await ta.evaluate(e => e.dispatchEvent(new Event('change'))); await pg.waitForTimeout(100);
  /* add an action through the kind picker */
  const addBtn = (await pg.$$('.tr-card[open] .tr-add'))[1]; await addBtn.click(); await pg.waitForTimeout(150);
  await pg.keyboard.type('rain'); await pg.waitForTimeout(100); await pg.keyboard.press('Enter'); await pg.waitForTimeout(200);
  await pg.screenshot({ path: '/tmp/trig1.png' });
  const out = await pg.evaluate(() => { const o = buildStg(S.stg); const s2 = parseStg(o); const t = trigList(s2).find(t => decName(t.name) === 'Opening words');
    return { texts: s2.texts, acts: t.acts.map(a => [a.code, a.params.map(pVal)]), check: trCheck(S.stg) }; });
  await pg.keyboard.press('Control+z'); await pg.waitForTimeout(150);
  const undone = await pg.evaluate(() => trigList(S.stg).find(t => decName(t.name) === 'Opening words').acts.length);
  console.log(JSON.stringify({ errs, t0, t1, out, undone }, null, 1));
  await b.close();
})();
