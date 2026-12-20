const {chromium}=require('../../../../tool/icons/node_modules/playwright-core');
(async()=>{const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const p=await b.newPage({viewport:{width:1720,height:1000}});p.on('pageerror',e=>console.log('E',e.message));p.on('console',m=>{if(m.type()=='error')console.log('C',m.text())});
await p.goto('file:///'+process.argv[2]);await p.waitForTimeout(800);
if(process.argv[4]==='1')await p.click('#s1');
await p.waitForTimeout(3500);await p.screenshot({path:process.argv[3],fullPage:true});await b.close();})();
