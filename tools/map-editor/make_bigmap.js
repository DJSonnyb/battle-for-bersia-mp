/* make a 1000x1000 Map Forge map + stage with 255 starting troops; write the files the way Save does */
const { chromium } = require('playwright');
const fs = require('fs'); const L = '/home/claude/game/Data/Mission/Live/'; const OUT = '/tmp/bigmap/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + process.cwd() + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [L + '6_AgerSanguini.map', L + '6_AgerSanguini.stg']); await pg.waitForTimeout(900);
  const stg = await pg.evaluate(() => { const s = S.stg, src = s.troops.find(t => t.start); while (s.troops.filter(t => t.start).length < 255) addTroop(s, src, null);
    const u = buildStg(s); let x = ''; for (let i = 0; i < u.length; i++) x += String.fromCharCode(u[i]); return btoa(x); });
  await pg.click('#bNew'); await pg.waitForTimeout(100); await pg.selectOption('#nSize', '1000'); await pg.waitForTimeout(100);
  await pg.click('#formNew button[value=ok]'); await pg.waitForTimeout(1500);
  const f = await pg.evaluate(() => { const m = S.m; for (let r = 400; r < 420; r++) for (let c = 100; c < 900; c++) m.attr[r * m.W + c] |= 0x60;
    for (let i = 0; i < m.heights.length; i++) m.heights[i] += (i * 2654435761 >>> 24) & 7;   /* bumpy, so the bytes are not all alike */
    const enc = u => { let x = ''; for (let i = 0; i < u.length; i += 8192) x += String.fromCharCode.apply(null, u.subarray(i, i + 8192)); return btoa(x); };
    return { map: enc(buildMap(m)), nav: enc(buildNav(m)), dds: enc(encodeDDS(minimapRGBA(), 512, 512)) }; });
  fs.writeFileSync(OUT + 'Big1000.stg', Buffer.from(stg, 'base64'));
  for (const [k, e] of [['map', '.map'], ['nav', '.nav'], ['dds', '.dds']]) fs.writeFileSync(OUT + 'Big1000' + e, Buffer.from(f[k], 'base64'));
  console.log('errors', errs); await b.close();
})();
