/* wave troops "Led by": set a hero on a foot troop of 9_Spiral, undo/redo, export, the .stg has the hero as leader */
const { chromium } = require('playwright'); const fs = require('fs'), cp = require('child_process');
const D = __dirname + '/../../assets/maps/9_Spiral', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(800);
  await pg.click('#bWaves'); await pg.waitForTimeout(400);
  const sels = await pg.$$eval('select[id^="wh"]', l => l.map(s => s.id));
  const id = sels[0]; await pg.selectOption('#' + id, '36'); await pg.waitForTimeout(300);
  const r1 = await pg.evaluate(i => { const t = S.stg.troops[+i.slice(2)]; return [t.id, t.job, t.raw[0x58], tLabel(t)]; }, id);
  await pg.screenshot({ path: OUT + '08_ledby.png' });
  await pg.keyboard.press('Escape');
  await pg.fill('#expName', 'Spiral_Hero');
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#bExport')]); await dl.saveAs(OUT + 'hero.zip');
  const dir = OUT + 'hero_unz'; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir); cp.execSync(`cd ${dir} && unzip -q ../hero.zip`);
  const C = require('./core.js'); const st = C.parseStg(new Uint8Array(fs.readFileSync(dir + '/Data/Mission/Live/Spiral_Hero.stg')).buffer);
  const t = st.troops.find(x => x.id === r1[0]);
  console.log(JSON.stringify({ errs, n: sels.length, r1, exported: [t.raw[0x58], t.raw[0x59]] })); await b.close();
})();
