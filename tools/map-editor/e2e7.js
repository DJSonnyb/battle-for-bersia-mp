/* Block round props: open Nokinsu's camp map, select the camp pieces, press the button, check Block under them, undo, export nav */
const { chromium } = require('playwright'); const fs = require('fs');
const D = process.env.E2E_CAMP || '/home/claude/work/e2emaps/camp/67_Camp_Ambush_Custom';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(800);
  const r = await pg.evaluate(async () => {
    setTool('selprop'); const m = S.m; for (const q of m.props) if (q.id >= 458 && q.id <= 469) S.psel.add(q); buildToolOpts();
    const cnt = () => { let n = 0; for (const a of m.attr) if ((a & 0x60) === 0x60) n++; return n; };
    const before = cnt(); const btn = [...document.querySelectorAll('#toolOpts button')].find(x => x.textContent === 'Block round them');
    btn.click(); await new Promise(r => setTimeout(r, 500)); const after = cnt();
    const cw = m.W * CELL / m.aw; let under = 0, tot = 0; for (const q of S.psel) { tot++; const k = Math.floor(q.y / cw) * m.aw + Math.floor(q.x / cw); if ((m.attr[k] & 0x60) === 0x60) under++; }
    const nav = buildNav(m); S.m === m; doUndo(); const und = (() => { let n = 0; for (const a of S.m.attr) if ((a & 0x60) === 0x60) n++; return n; })();
    return { sel: S.psel.size, before, after, under, tot, nav: nav && nav.counts, und };
  });
  await pg.screenshot({ path: __dirname + '/out/07_blockprops.png' });
  console.log(JSON.stringify({ errs, ...r })); await b.close();
})();
