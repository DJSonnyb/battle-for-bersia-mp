/* waves from scratch: clear the groups, add built-in kinds (no borrowing), turn one into another kind, export and read back */
const { chromium } = require('playwright'); const fs = require('fs'), cp = require('child_process');
const D = __dirname + '/../../assets/maps/9_Spiral', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(800);
  await pg.click('#bWaves'); await pg.waitForTimeout(400);
  const before = await pg.evaluate(() => ({ troops: S.stg.troops.length, groups: waveModel(S.stg).lines.length, kinds: KINDS.size }));
  await pg.click('#wvFresh'); await pg.waitForTimeout(300);
  const mid = await pg.evaluate(() => ({ troops: S.stg.troops.length, groups: waveModel(S.stg).lines.length }));
  for (const k of ['k:43', 'k:56', 'k:17', 'k:2']) { await pg.evaluate(([q, v]) => { const s = document.querySelector(q); s.value = v; s.onchange(); }, ['#wn0', k]); await pg.waitForTimeout(150); }
  await pg.click('text=Add a group (for the next wave)'); await pg.waitForTimeout(150);
  for (const k of ['k:46', 'k:39']) { await pg.evaluate(([q, v]) => { const s = document.querySelector(q); s.value = v; s.onchange(); }, ['#wn1', k]); await pg.waitForTimeout(150); }
  const tid = await pg.evaluate(() => { const l = lineGet(waveModel(S.stg).lines[0]); return S.stg.troops.find(t => t.id === l.troops[3]).idx; });
  await pg.selectOption('#wk' + tid, 'k:59'); await pg.waitForTimeout(200);
  await pg.screenshot({ path: OUT + '09_scratch.png', fullPage: false });
  const opts = await pg.$$eval('#wn0 optgroup', g => g.map(x => x.label + ' (' + x.children.length + ')'));
  await pg.fill('#expName', 'Spiral_Fresh');
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#bExport')]); await dl.saveAs(OUT + 'fresh.zip');
  const dir = OUT + 'fresh_unz'; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir); cp.execSync(`cd ${dir} && unzip -q ../fresh.zip`);
  const C = require('./core.js'); const st = C.parseStg(new Uint8Array(fs.readFileSync(dir + '/Data/Mission/Live/Spiral_Fresh.stg')).buffer);
  const w = C.waveModel(st), g = w.lines.map(l => C.lineGet(l));
  const rows = g.map(x => x.troops.map(id => { const t = st.troops.find(y => y.id === id); return [id, t.job, t.unit, t.w * t.d, t.player, t.raw[0x51], t.raw[0xA0]]; }));
  console.log(JSON.stringify({ errs, before, mid, after: st.troops.length, groups: g.map(x => [x.from, x.to, x.level, x.ai]), rows, opts }, null, 0)); await b.close();
})();
