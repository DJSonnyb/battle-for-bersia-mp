/* Test 46: a Map Forge project for in-game testing of the colour layers on the player's own 4_ToukenCliff (props and trees).
   node make_colourtest.js OUT_DIR   -> ColourTest.mapforge.json (changes only: no game data in it) */
const { chromium } = require('playwright');
const L = '/home/claude/game/Data/Mission/Live/', OUT = process.argv[2] || '/tmp/ctest/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 }, acceptDownloads: true });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [L + '4_ToukenCliff.map', L + '4_ToukenCliff.stg', L + '4_ToukenCliff.dds']); await pg.waitForTimeout(1500);
  const info = await pg.evaluate(() => {
    const m = S.m, W = m.W, H = m.H, mk = () => new Uint8Array(W * H * 3).fill(128);
    m.tint = [mk(), mk(), mk()];
    const put = (k, r, c, col, w) => { const L = m.tint[k], i = 3 * (r * W + c); for (let ch = 0; ch < 3; ch++) L[i + ch] = Math.round(128 + (col[ch] - 128) * w); };
    /* ground (rows south -> north): west third sun-baked, east third frosty, a scorched band north-south through the middle
       with soft edges, and a lighter ring around the map centre - easy to tell apart from any start */
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
      const x = c / W;
      if (x < 0.33) put(0, r, c, [216, 144, 96], Math.min(1, (0.33 - x) / 0.08) * 0.8);
      else if (x > 0.67) put(0, r, c, [127, 143, 184], Math.min(1, (x - 0.67) / 0.08) * 0.85);
      const d = Math.abs(x - 0.5); if (d < 0.06) put(0, r, c, [106, 82, 64], Math.min(1, (0.06 - d) / 0.03));
      const rr = Math.hypot(c - W / 2, r - H / 2); if (Math.abs(rr - 40) < 6) put(0, r, c, [168, 168, 168], 1 - Math.abs(rr - 40) / 6);
    }
    /* props: everything strong red; vegetation: north half autumn orange, south half violet */
    for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) { put(1, r, c, [200, 70, 50], 1); put(2, r, c, r >= H / 2 ? [224, 130, 60] : [150, 110, 190], 1); }
    const n = m.props.length, v = m.props.filter(p => VEG_IDS.has(p.id)).length;
    return { W, H, props: n - v, veg: v };
  });
  await pg.fill('#expName', 'ColourTest');
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#bProject')]);
  await dl.saveAs(OUT + 'ColourTest.mapforge.json');
  console.log(JSON.stringify({ info, errs }));
  await b.close();
})();
