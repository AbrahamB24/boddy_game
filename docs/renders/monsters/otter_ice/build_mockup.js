// Builds ice_mockup.html: voxel-crystal render (left) vs crystal-free render + live ice (right), per stage.
const fs=require('fs'),path=require('path');
const j=(s)=>JSON.parse(fs.readFileSync(path.join(__dirname,'noice','otter_s'+s+'_q_ice.json')));
const D={};for(const s of [1,2])D['s'+s]={full:'full/otter_s'+s+'_q.png',noice:'noice/otter_s'+s+'_q.png',json:j(s)};
fs.writeFileSync(path.join(__dirname,'ice_mockup.html'),fs.readFileSync(path.join(__dirname,'template.html'),'utf8').replace('__DATA__',JSON.stringify(D)));
console.log('ok');
