const fs=require('fs'),path=require('path');
const D={};for(const s of [1,2])D['s'+s]={full:'full/otter_s'+s+'_q.png',glass:'glass/otter_s'+s+'_q.png',json:JSON.parse(fs.readFileSync(path.join(__dirname,'glass','otter_s'+s+'_q_ice.json')))};
fs.writeFileSync(path.join(__dirname,'ice_proposal.html'),fs.readFileSync(path.join(__dirname,'prop_template.html'),'utf8').replace('__DATA__',JSON.stringify(D)));console.log('ok');
