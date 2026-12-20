const fs=require('fs'),path=require('path');
const j=(s)=>JSON.parse(fs.readFileSync(path.join(__dirname,'noice','otter_s'+s+'_q_ice.json')));
const D={};for(const s of [1,2])D['s'+s]={noice:'noice/otter_s'+s+'_q.png',json:j(s)};
fs.writeFileSync(path.join(__dirname,'ice_alternatives.html'),fs.readFileSync(path.join(__dirname,'alt_template.html'),'utf8').replace('__DATA__',JSON.stringify(D)));console.log('ok');
