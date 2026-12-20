// Screenshots every fire style of the mockup (right canvas). usage: node shots.js <playwright-core path> <chrome exe>
const {chromium} = require(process.argv[2]);
(async () => {
  const b = await chromium.launch({executablePath: process.argv[3]});
  const p = await b.newPage({viewport: {width: 1400, height: 760}});
  p.on('pageerror', e => console.log('E', e.message));
  await p.goto('file:///C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim/fire_mockup/tiger_fire_mockup.html');
  await p.waitForTimeout(1200);
  await p.click('#bl');
  const names = ['glut', 'lod', 'zung', 'blau', 'spur'];
  const btns = await p.$$('#styles button');
  for (let i = 1; i < btns.length; i++) {
    await btns[i].click();
    await p.waitForTimeout(2400);
    await p.screenshot({path: 'C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim/fire_mockup/alt_' + names[i - 1] + '.png', clip: {x: 700, y: 60, width: 660, height: 620}});
  }
  await b.close();
})();
