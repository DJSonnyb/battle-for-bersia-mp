/* e2e19 (2026-12-20, Nokinsu: "the resize box for spawn areas is not working"): drag each corner of area A0 in the 3D view - both edges of that corner must move, no stray keys, no page errors */
const { chromium } = require('playwright');
const SRC = process.env.E2E_WM || '/tmp/dh3b/wm2/Data/Mission/Live/45_wall_maria';
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] }); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + process.cwd() + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [SRC + '.map', SRC + '.stg']); await pg.waitForTimeout(1500);
  await pg.click('#b3d'); await pg.waitForTimeout(800);
  const res = [];
  for (const corner of ['rt', 'lb', 'rb', 'lt']) {
    const r = await pg.evaluate((corner) => {
      const a = S.stg.rects[0]; V3.focus((a.l + a.r) / 2, (a.t + a.b) / 2); V3.draw && V3.draw();
      const x = corner[0] === 'r' ? a.r : a.l, y = corner[1] === 't' ? a.t : a.b;
      const q = V3._t.project(x, groundHeight(S.m, x, y), V3._t.Z(y));
      const cv = [...document.querySelectorAll('canvas')].find(c => c.offsetParent && c.id !== 'view' && c.width > 100) || null;
      const rc = cv ? cv.getBoundingClientRect() : null;
      return { q, rc: rc && { x: rc.x, y: rc.y }, before: { l: a.l, r: a.r, t: a.t, b: a.b }, v3: S.v3, cvid: cv && cv.id };
    }, corner);
    if (!r.q || !r.rc) { res.push({ corner, r }); continue; }
    const px = r.rc.x + r.q[0], py = r.rc.y + r.q[1];
    await pg.mouse.move(px, py); await pg.mouse.down(); await pg.mouse.move(px + 30, py + 20, { steps: 6 }); await pg.mouse.up(); await pg.waitForTimeout(150);
    const after = await pg.evaluate(() => { const a = S.stg.rects[0]; return { l: a.l, r: a.r, t: a.t, b: a.b, junk: 'undefined' in a }; });
    const changed = Object.keys(after).filter(k => k !== 'junk' && Math.abs(after[k] - r.before[k]) > 1);
    res.push({ corner, changed, junk: after.junk });
    await pg.evaluate(() => { doUndo(); });
  }
  const ok = res.length === 4 && res.every(r => r.changed && r.changed.length === 2 && !r.junk) && !errs.length; console.log(JSON.stringify({ res, errs })); console.log(ok ? "e2e19 PASS" : "e2e19 FAIL"); if (!ok) process.exitCode = 1;
  await b.close();
})();
