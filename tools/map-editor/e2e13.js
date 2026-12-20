/* props off the ground (2026-12-07): shipped lifts kept through a height stroke; place a floating prop; raise a selected prop; export keeps the height */
const { chromium } = require('playwright');
const D = '/home/claude/game/Data/Mission/Live/9_IceStorm';
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1400, height: 900 } });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file://' + __dirname + '/Bersia_Map_Forge.html'); await pg.waitForTimeout(400);
  await pg.evaluate(() => { const d = document.getElementById('dlgHelp'); if (d && d.open) d.close(); });
  await pg.setInputFiles('#fileIn', [D + '.map', D + '.stg', D + '.dds']); await pg.waitForTimeout(900);
  const lifted = await pg.evaluate(() => { const l = S.m.props.filter(p => p.lift); return { n: l.length, of: S.m.props.length, ex: l.slice(0, 2).map(p => [p.id, p.lift]) }; });
  const r = await pg.evaluate(() => document.getElementById('view').getBoundingClientRect());
  /* a raise stroke over the whole middle: lifted props keep their lift */
  await pg.evaluate(() => { setTool('raise'); S.brush = 40; });
  await pg.mouse.move(r.left + 400, r.top + 400); await pg.mouse.down(); await pg.mouse.move(r.left + 700, r.top + 500, { steps: 6 }); await pg.mouse.up();
  const kept = await pg.evaluate(() => S.m.props.every(p => Math.abs(p.h - propHeight(S.m, p)) < 0.01) && S.m.props.filter(p => p.lift).length);
  /* place a floating rock 6 m up */
  await pg.evaluate(() => { setTool('prop'); S.propSel = 80; S.propLift = 6; });
  await pg.mouse.click(r.left + 300, r.top + 300);
  const placed = await pg.evaluate(() => { const q = S.m.props[S.m.props.length - 1]; return [q.id, q.lift, Math.round(q.h - groundHeight(S.m, q.x, q.y))]; });
  /* select it and raise it 0.5 m with Page Up, then set 2 m in the box */
  await pg.evaluate(() => { setTool('selprop'); S.psel.clear(); S.psel.add(S.m.props[S.m.props.length - 1]); buildToolOpts(); });
  await pg.mouse.move(r.left + 50, r.top + 50); await pg.keyboard.press('PageUp');
  const up = await pg.evaluate(() => S.m.props[S.m.props.length - 1].lift);
  await pg.fill('#o_lift', '2'); await pg.press('#o_lift', 'Tab');
  const set = await pg.evaluate(() => S.m.props[S.m.props.length - 1].lift);
  /* export and read back */
  console.log(await pg.evaluate(() => { const m2 = parseMap(buildMap(S.m)); const out = []; S.m.props.forEach((p, i) => { if (p.lift !== m2.props[i].lift) out.push([p.id, p.lift, m2.props[i].lift, Math.round(p.h), Math.round(m2.props[i].h), Math.round(groundHeight(S.m,p.x,p.y)), Math.round(groundHeight(m2,p.x,p.y))]); }); return JSON.stringify(out.slice(0, 5)); }));
  const back = await pg.evaluate(() => { const bytes = buildMap(S.m); const m2 = parseMap(bytes); const q = m2.props[m2.props.length - 1]; return [q.id, q.lift, m2.props.filter(p => p.lift).length]; });
  await pg.keyboard.press('Control+z'); const undone = await pg.evaluate(() => S.m.props[S.m.props.length - 1].lift);
  console.log(JSON.stringify({ errs, lifted, kept, placed, up, set, back, undone }));
  await b.close();
})();
