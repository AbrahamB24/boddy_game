// usage: node shot_stage.js <playwright-core> <chrome exe> <html file> <out png> [clip mode]
const {chromium} = require(process.argv[2]);
(async () => {
  const b = await chromium.launch({executablePath: process.argv[3]});
  const p = await b.newPage({viewport: {width: 1400, height: 760}});
  p.on('pageerror', e => console.log('E', e.message));
  await p.goto('file:///' + process.argv[4]);
  await p.waitForTimeout(1200);
  await p.click('#bl');
  await p.waitForTimeout(2600);
  await p.screenshot({path: process.argv[5]});
  await p.click('#ba');
  await p.waitForTimeout(1600);
  await p.screenshot({path: process.argv[5].replace('.png', '_attack.png')});
  await b.close();
})();
