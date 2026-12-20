/* water tool: draw two banks, dig, block, export, reopen, undo, 3D */
const { chromium } = require('playwright'); const fs = require('fs'), cp = require('child_process');
const L = '/home/claude/game/Data/Mission/Live/', OUT = __dirname + '/out/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [L + '9_IceStorm.map', L + '9_IceStorm.stg', L + '9_IceStorm.dds']); await pg.waitForTimeout(700);
  await pg.click('.tool[data-tool="water"]');
  const box = await pg.$eval('#view', v => { const r = v.getBoundingClientRect(); return [r.x, r.y]; });
  const at = (cx, cy) => pg.evaluate(([cx, cy]) => [S.ox + cx * S.zoom, S.oy + cy * S.zoom], [cx, cy]);
  const click = async (cx, cy, mod) => { const [x, y] = await at(cx, cy); if (mod) await pg.keyboard.down(mod); await pg.mouse.click(box[0] + x, box[1] + y); if (mod) await pg.keyboard.up(mod); await pg.waitForTimeout(60); };
  for (const [cx, cy] of [[30, 80], [70, 70], [110, 85], [150, 75], [175, 80]]) await click(cx, cy);
  await pg.click('#toolOpts button:has-text("Bank 2")'); await pg.waitForTimeout(100);
  for (const [cx, cy] of [[175, 100], [140, 108], [100, 104], [60, 110], [30, 102]]) await click(cx, cy);   /* drawn from the other end on purpose */
  const st1 = await pg.evaluate(() => [S.m.river.A.length, S.m.river.B.length, S.m.river.water, riverReady(S.m.river)]);
  await pg.fill('#o_wl', '400'); await pg.press('#o_wl', 'Enter'); await pg.waitForTimeout(100);
  console.log('st1', JSON.stringify(st1)); await pg.click('#toolOpts button:has-text("Dig the bed")'); await pg.waitForTimeout(200);
  const deep = await pg.evaluate(() => { const m = S.m, r = m.river, o = riverOutline(r, 80); let n = 0, d = 0; for (let y = 0; y < 128; y++) for (let x = 0; x < 128; x++) { const wx = (x + .5) * m.W * CELL / 128, wy = (y + .5) * m.H * CELL / 128; if (!insidePoly(o.poly, wx, wy)) continue; n++; if (groundHeight(m, wx, wy) < r.water - 100) d++; } return [n, d]; });
  await pg.click('#toolOpts button:has-text("Block the water")'); await pg.waitForTimeout(200);
  /* move a point, remove one with Alt-click */
  const [px, py] = await at(70, 70); await pg.mouse.move(box[0] + px, box[1] + py); await pg.mouse.down(); await pg.mouse.move(box[0] + px + 20, box[1] + py - 15, { steps: 4 }); await pg.mouse.up();
  await click(150, 75, 'Alt');
  const st2 = await pg.evaluate(() => [S.m.river.A.length, S.m.river.B.length, Math.round(S.m.river.A[1].x)]);
  await pg.screenshot({ path: OUT + '05_water2d.png' });
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#bExport')]); await dl.saveAs(OUT + 'water.zip');
  const dir = OUT + 'water_unz'; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir); cp.execSync(`cd ${dir} && unzip -q ../water.zip`);
  const C = require('./core.js'); const mf = cp.execSync(`cd ${dir} && find . -name '*.map'`).toString().trim();
  const m2 = C.parseMap(new Uint8Array(fs.readFileSync(dir + '/' + mf)));
  let cells = 0; for (let i = 8; i < m2.raw[4].length; i++) if (m2.raw[4][i] >= 0x80) cells++;
  const exp = { order: m2.order, A: m2.river.A.length, B: m2.river.B.length, water: m2.river.water, flood: m2.river.flood, riverCells: cells, bankB0: [Math.round(m2.river.B[0].x / 125)], nav: fs.existsSync(dir + '/' + mf.replace('.map', '.nav')) };
  /* undo back to no water */
  for (let i = 0; i < 20; i++) await pg.keyboard.press('Control+z');
  const st3 = await pg.evaluate(() => S.m.river);
  await pg.keyboard.press('Control+y'); await pg.keyboard.press('Control+y');
  /* reopen the export */
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  const files = cp.execSync(`cd ${dir} && find . -type f -name '*_Custom*'`).toString().trim().split('\n').filter(f => !f.endsWith('.nav')).map(f => dir + '/' + f.slice(2));
  await pg.setInputFiles('#fileIn', files); await pg.waitForTimeout(700);
  const re = await pg.evaluate(() => S.m.river && [S.m.river.A.length, S.m.river.B.length, S.m.river.water]);
  await pg.click('.tool[data-tool="water"]'); await pg.waitForTimeout(100);
  await pg.screenshot({ path: OUT + '05b_water_reopened.png' });
  const v3 = await pg.$('#b3d') || await pg.$('text=3D');
  if (v3) { await v3.click(); await pg.waitForTimeout(1200); await pg.evaluate(() => { if (window.V3 && V3.focus) V3.focus(100 * CELL, 112 * CELL, 9000, 0.6); }); await pg.waitForTimeout(800); await pg.screenshot({ path: OUT + '05c_water3d.png' }); }
  console.log(JSON.stringify({ errs: errs.filter(e => !/TUNNEL/.test(e)), st1, deep, st2, exp, undone: st3, re }));
  await b.close();
})();
