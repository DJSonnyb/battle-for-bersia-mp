/* sky and light: pick the cave sky, export, check the .stg header, undo, project save/load keeps it, reopen shows it */
const { chromium } = require('playwright'); const fs = require('fs'), cp = require('child_process');
const L = '/home/claude/game/Data/Mission/Live/', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  const open = async (files) => { await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
    await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
    await pg.setInputFiles('#fileIn', files); await pg.waitForTimeout(700); };
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(300);
  const before = await pg.evaluate(() => [$('sky').disabled, $('skyHint').textContent.slice(0, 30)]);
  await open([L + '6_DryGlade.map', L + '6_DryGlade.stg', L + '6_DryGlade.dds']);
  const s0 = await pg.evaluate(() => [$('sky').disabled, $('sky').selectedOptions[0].textContent, $('sky').options.length]);
  const cave = await pg.evaluate(() => SKIES.findIndex(k => k[3] === 'black29.smf'));
  await pg.selectOption('#sky', String(cave)); await pg.waitForTimeout(300);
  const s1 = await pg.evaluate(() => [S.stg.light, S.stg.sky, $('sky').selectedOptions[0].textContent]);
  await pg.screenshot({ path: OUT + '06_sky.png' });
  await pg.fill('#expName', 'Cave_Test');
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#bExport')]); await dl.saveAs(OUT + 'sky.zip');
  const dir = OUT + 'sky_unz'; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir); cp.execSync(`cd ${dir} && unzip -q ../sky.zip`);
  const C = require('./core.js'); const st = C.parseStg(new Uint8Array(fs.readFileSync(dir + '/Data/Mission/Live/Cave_Test.stg')).buffer);
  const orig = C.parseStg(new Uint8Array(fs.readFileSync(L + '6_DryGlade.stg')).buffer);
  const raw = fs.readFileSync(dir + '/Data/Mission/Live/Cave_Test.stg'), o = fs.readFileSync(L + '6_DryGlade.stg');
  let other = 0; for (let i = 0; i < o.length; i++) if (raw[i] !== o[i] && !(i >= 0x20 && i < 0xa0) && !(i >= 0x120 && i < 0x1a0)) other++;
  /* project: save and reopen with the original */
  const [dp] = await Promise.all([pg.waitForEvent('download'), pg.click('#bProject')]); await dp.saveAs(OUT + 'sky.mapforge.json');
  await pg.keyboard.press('Control+z'); await pg.waitForTimeout(200);
  const s2 = await pg.evaluate(() => [S.stg.sky, $('sky').selectedOptions[0].textContent.slice(0, 20)]);
  await open([L + '6_DryGlade.map', L + '6_DryGlade.stg', L + '6_DryGlade.dds', OUT + 'sky.mapforge.json']);
  const s3 = await pg.evaluate(() => [S.stg && S.stg.sky, S.stg && S.stg.light]);
  await open([dir + '/Data/Mission/Live/Cave_Test.map', dir + '/Data/Mission/Live/Cave_Test.stg']);
  const s4 = await pg.evaluate(() => $('sky').selectedOptions[0].textContent);
  /* a map whose pair is not in the list */
  await open(['/home/claude/inbox/0a52800c-Live/9_Spiral.map', '/home/claude/inbox/0a52800c-Live/9_Spiral.stg']);
  const s5 = await pg.evaluate(() => $('sky').selectedOptions[0].textContent);
  console.log(JSON.stringify({ before, s0, s1, exported: [st.light, st.sky], otherBytesChanged: other, origTroops: orig.troops.length, expTroops: st.troops.length, undo: s2, project: s3, reopened: s4, spiral: s5, errs }, null, 1));
  await b.close();
})();
