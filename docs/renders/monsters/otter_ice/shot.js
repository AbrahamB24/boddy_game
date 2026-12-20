// usage: node shot.js <html> <out png> [stage 1|2] [style index]
const {chromium}=require('../../../../tool/icons/node_modules/playwright-core');
(async()=>{const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const p=await b.newPage({viewport:{width:1400,height:660}});p.on('pageerror',e=>console.log('E',e.message));
await p.goto('file:///'+process.argv[2]);await p.waitForTimeout(800);
if(process.argv[4]==='1')await p.click('#s1');
const st=+(process.argv[5]||0);if(st)await p.click('#styles button:nth-child('+st+')');
await p.waitForTimeout(1800);await p.screenshot({path:process.argv[3]});await b.close();})();
