const {chromium}=require('playwright-core');const http=require('http'),fs=require('fs'),path=require('path');
const root=path.resolve(__dirname,'../../build/tiger_preview'),out=path.resolve(__dirname,'../../docs/renders/monsters/tiger_anim/fire_live');
fs.mkdirSync(out,{recursive:true});
const mime={'.html':'text/html','.js':'application/javascript','.json':'application/json','.webp':'image/webp','.png':'image/png','.wasm':'application/wasm'};
const srv=http.createServer((q,r)=>{let p=decodeURIComponent(q.url.split('?')[0]);if(p=='/')p='/index.html';const f=path.join(root,p);fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'Content-Type':mime[path.extname(f)]||'application/octet-stream'});r.end(d)})}).listen(8765,async()=>{
 const b=await chromium.launch({executablePath:process.argv[2],args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
 const pg=await b.newPage({viewport:{width:760,height:600}});
 for(const s of [0,1,2])for(const v of [0,1])for(const a of ['calm','attack']){
  await pg.goto(`http://localhost:8765/?s=${s}&b=${v}&a=${a}`);await pg.waitForTimeout(6000);
  for(let i=0;i<2;i++){await pg.screenshot({path:`${out}/s${s}_${v?'back':'front'}_${a}_${i}.png`});await pg.waitForTimeout(900);}
 }
 await b.close();srv.close();});
