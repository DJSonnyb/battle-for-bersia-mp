/* custom mission mark (test 37): auto-ticked when a Versus map gets a trigger, can be unticked, saved in the stage file;
   an Invasion map can't be a mission */
const { chromium } = require('playwright');
const L = '/home/claude/game/Data/Mission/Live/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [L + '6_AgerSanguini.map', L + '6_AgerSanguini.stg']); await pg.waitForTimeout(900);
  await pg.click('#bTrig'); await pg.waitForTimeout(300);
  const m0 = await pg.evaluate(() => S.stg.mission);
  /* an all-human map stays Versus when it gets a trigger; one with a computer enemy becomes a mission */
  await pg.click('.tr-tpl .tp-item:has-text("Opening words")'); await pg.waitForTimeout(200);
  const vsStays = await pg.evaluate(() => S.stg.mission === undefined);
  await pg.evaluate(() => { S.stg.head[8 + 5] = 3; S.stg.playerType = Array.from(S.stg.head.subarray(8, 16)); });
  await pg.click('.tr-tpl .tp-item:has-text("Win: beat every enemy")'); await pg.waitForTimeout(200);
  const m1 = await pg.evaluate(() => [S.stg.mission, parseStg(buildStg(S.stg)).mission]);
  await pg.uncheck('.wv-card label.tr-chk input'); await pg.waitForTimeout(150);
  const m2 = await pg.evaluate(() => [S.stg.mission, parseStg(buildStg(S.stg)).mission]);
  await pg.check('.wv-card label.tr-chk input'); await pg.waitForTimeout(150);
  const bytes = await pg.evaluate(() => { const o = buildStg(S.stg); return String.fromCharCode(...o.subarray(o.length - 4)); });
  await pg.click('#bTrig'); await pg.waitForTimeout(100);
  await pg.setInputFiles('#fileIn', [L + '9_IceStorm.map', L + '9_IceStorm.stg', L + '9_IceStorm.dds']); await pg.waitForTimeout(900);
  await pg.click('#bTrig'); await pg.waitForTimeout(300);
  await pg.click('.tr-tpl .tp-item:has-text("Opening words")'); await pg.waitForTimeout(200);
  const inv = await pg.evaluate(() => [S.stg.mission, document.querySelector('.wv-card label.tr-chk input').disabled]);
  console.log(JSON.stringify({ errs, m0, vsStays, m1, m2, bytes, inv }));
  await b.close();
})();
