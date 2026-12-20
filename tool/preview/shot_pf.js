const {chromium}=require('playwright-core');
(async()=>{const b=await chromium.launch({executablePath:process.argv[2]});const pg=await b.newPage({viewport:{width:900,height:820}});
const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
await pg.goto('file:///C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim/player_fire.html');
await pg.waitForTimeout(4000);await pg.screenshot({path:'C:/Users/hirschi/Documents/GitHub/boddy_game/docs/renders/monsters/tiger_anim/fire_live/pf_s3.png'});

console.log('errs',errs.slice(0,5));await b.close();})();
