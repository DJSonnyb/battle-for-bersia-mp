/* USER 2026-12-19 (Nokinsu's 45_wall_maria, 400 x 400: crash when a trigger removes a prop, empty minimap; Keaton: the game plays
   200, 320, 520 and, with the community patch, 640-1000): no 400 in New map; a map of an unplayable size is flagged and "Resize to"
   pads it to the next good size with everything kept in place; the fixed files (map, nav, minimap, stage) are written to out/ */
const { chromium } = require('playwright'); const fs = require('fs');
const SRC = process.argv[2], OUT = process.argv[3] || __dirname + '/out/fixed';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  const sizes = await pg.$$eval('#nSize option', o => o.map(x => +x.value));
  await pg.setInputFiles('#fileIn', [SRC + '.map', SRC + '.stg']); await pg.waitForTimeout(1200);
  const before = await pg.evaluate(() => ({ W: S.m.W, warn: !!document.getElementById('bFixSize'), troops: S.stg.troops.length, props: S.m.props.length }));
  await pg.click('#bFixSize'); await pg.waitForTimeout(800);
  const after = await pg.evaluate(() => { const m = S.m; const mb = buildMap(m), nav = buildNav(m), dds = encodeDDS(minimapRGBA(), 512, 512), stg = buildStg(S.stg);
    const back = parseMap(mb.buffer.slice(mb.byteOffset, mb.byteOffset + mb.length));
    let lit = 0; const px = minimapRGBA(); for (let i = 0; i < px.length; i += 4) if (px[i] + px[i + 1] + px[i + 2] > 30) lit++;
    return { W: back.W, warn: !!document.getElementById('bFixSize'), troops: S.stg.troops.length, props: back.props.length, undo: S.undo.length, lit,
             files: { map: Array.from(mb), nav: nav ? Array.from(nav) : null, dds: Array.from(dds), stg: Array.from(stg) } }; });
  fs.mkdirSync(OUT, { recursive: true }); const nm = SRC.split('/').pop();
  for (const [k, v] of Object.entries(after.files)) if (v) fs.writeFileSync(OUT + '/' + nm + '.' + k, Buffer.from(v));
  delete after.files;
  console.log(JSON.stringify({ errs, sizes, before, after }));
  await b.close();
})();
