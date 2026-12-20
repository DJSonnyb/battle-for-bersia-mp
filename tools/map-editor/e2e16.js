/* test 37: human player slots on a map with computer sides; "A player's side wins" + Capture template; checks */
const { chromium } = require('playwright');
const L = '/home/claude/game/Data/Mission/Live/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [L + '6_AgerSanguini.map', L + '6_AgerSanguini.stg']); await pg.waitForTimeout(900);
  /* make it 2 humans + computer enemy in slot 3 (as a mission would be) */
  await pg.selectOption('#nPlayers', '2'); await pg.waitForTimeout(150);
  await pg.evaluate(() => { const s = S.stg; s.head[8 + 2] = 3; s.head[0x10 + 2] = 1; const src = s.troops.filter(t => t.player === 0); for (const t0 of src) { const t = addTroop(s, t0, null); t.raw[0x24] = 2; refreshTroop(t); } s.playerType = Array.from(s.head.subarray(8, 16)); buildTroopList(); });
  const opts = await pg.$$eval('#nPlayers option', o => o.map(x => x.value));
  await pg.selectOption('#nPlayers', '4'); await pg.waitForTimeout(150);
  const after4 = await pg.evaluate(() => ({ types: S.stg.playerType, groups: Array.from(S.stg.head.subarray(0x10, 0x18)), rows: [...document.querySelectorAll('#troopList .item .t')].map(e => e.textContent).slice(0, 5) }));
  await pg.selectOption('#nPlayers', '3'); await pg.waitForTimeout(150);
  const after3 = await pg.evaluate(() => S.stg.playerType);
  /* back to an all-human Versus map with 4 players, capture template */
  await pg.setInputFiles('#fileIn', [L + '4_Colonock.map', L + '4_Colonock.stg']); await pg.waitForTimeout(900);
  await pg.click('#bTrig'); await pg.waitForTimeout(300);
  await pg.click('.tr-tpl .tp-item:has-text("Capture the objective")'); await pg.waitForTimeout(200);
  const cap = await pg.evaluate(() => ({ mission: S.stg.mission, trigs: trigList(S.stg).filter(t => decName(t.name).includes('objective')).map(t => [decName(t.name), t.acts.map(a => [a.code, a.params.map(pVal)])]), winner: varIdByName(S.stg, 'Winner'), kinds: [...document.querySelectorAll('.tr-card[open] .tr-kind')].map(e => e.textContent).slice(0, 6) }));
  /* change the winner of the first trigger to player 3 */
  const ws = await pg.$$('.tr-card[open] .tr-row:has(.tr-kind:text("side wins")) select'); await ws[0].selectOption('2'); await pg.waitForTimeout(150);
  const changed = await pg.evaluate(() => trigList(S.stg).find(t => decName(t.name).includes('objective')).acts.find(a => a.code === 55).params.map(pVal));
  /* Mission complete on a Versus map -> warning */
  await pg.click('.tr-tpl .tp-item:has-text("Win: hold out")'); await pg.waitForTimeout(200);
  const warn = await pg.evaluate(() => trCheck(S.stg).filter(x => /EVERY side/.test(x)).length);
  const back = await pg.evaluate(() => { const s2 = parseStg(buildStg(S.stg)); return [s2.mission, varIdByName(s2, 'Winner')]; });
  console.log(JSON.stringify({ errs, opts, after4, after3, cap, changed, warn, back }, null, 1));
  await b.close();
})();
