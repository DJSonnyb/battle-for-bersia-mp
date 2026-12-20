/* Test 40: big maps (520-1000 cells) and the troops-at-start count (70 / 255) */
const { chromium } = require('playwright');
const L = '/home/claude/game/Data/Mission/Live/';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  const sizes = await pg.$$eval('#nSize option', o => o.map(x => +x.value));
  await pg.click('#bNew'); await pg.waitForTimeout(100);
  const noteSmall = await pg.isHidden('#nBigNote');
  await pg.selectOption('#nSize', '1000'); await pg.waitForTimeout(100);
  const noteBig = await pg.isVisible('#nBigNote');
  const t0 = Date.now();
  await pg.click('#formNew button[value=ok]'); await pg.waitForTimeout(1500);
  const made = await pg.evaluate(() => ({ W: S.m.W, H: S.m.H, info: document.getElementById('info').textContent }));
  /* paint, raise, a wall, then build the files the way Save does */
  const files = await pg.evaluate(() => { const m = S.m; for (let r = 400; r < 420; r++) for (let c = 100; c < 900; c++) m.attr[r * m.W + c] |= 0x60;
    const mb = buildMap(m), nav = buildNav(m), dds = encodeDDS(minimapRGBA(), 512, 512), back = parseMap(mb.buffer.slice(mb.byteOffset, mb.byteOffset + mb.length));
    return { map: mb.length, nav: nav && nav.length, dds: dds.length, backW: back.W }; });
  const tBuild = Date.now() - t0;
  /* 3D view on the big map */
  let v3 = 'n/a'; try { await pg.click('#b3d'); await pg.waitForTimeout(1500); v3 = await pg.evaluate(() => !!document.querySelector('canvas')); await pg.click('#b3d'); } catch (e) { v3 = 'no 3D button: ' + e.message.slice(0, 60); }
  /* troops at start: Ager Sanguini stage, then 80 and 260 copies */
  await pg.setInputFiles('#fileIn', [L + '6_AgerSanguini.map', L + '6_AgerSanguini.stg']); await pg.waitForTimeout(900);
  const base = await pg.evaluate(() => ({ start: S.stg.troops.filter(t => t.start).length, warn: [...document.querySelectorAll('#troopList .note.warn')].map(e => e.textContent) }));
  const w80 = await pg.evaluate(() => { const s = S.stg, src = s.troops.find(t => t.start); while (s.troops.filter(t => t.start).length < 80) addTroop(s, src, null); buildTroopList(); return [...document.querySelectorAll('#troopList .note.warn')].map(e => e.textContent); });
  const w260 = await pg.evaluate(() => { const s = S.stg, src = s.troops.find(t => t.start); while (s.troops.filter(t => t.start).length < 260) addTroop(s, src, null); buildTroopList(); return [...document.querySelectorAll('#troopList .note.warn')].map(e => e.textContent); });
  console.log(JSON.stringify({ errs, sizes, noteSmall, noteBig, made, files, tBuild, v3, base, w80, w260 }, null, 1));
  await b.close();
})();
