const {chromium}=require(process.argv[2]);
(async()=>{const b=await chromium.launch({executablePath:process.argv[3]});
const p=await b.newPage({viewport:{width:900,height:820}});
p.on('pageerror',e=>console.log('E',e.message));
await p.goto('file:///'+process.argv[4]);await p.waitForTimeout(3500);
await p.screenshot({path:process.argv[5]});await b.close();})();
