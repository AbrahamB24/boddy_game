const {execSync}=require('child_process');const fs=require('fs');
const PACKW=[0,0,0,0,50,60,70,80,90,90,100,100,100,100,100,200,200,200,200,200].reduce((a,b)=>a+b),PACKS=1860-0;
for(const steps of [3000,6000,10000]) for(const m of (process.argv[2]||'2,1,0.75,0.5').split(',')){
 const rows=[];for(const seed of [1,2,3,4,5]){execSync(`node sim.js ${steps} 3 live 7 ${seed}`,{env:{...process.env,MULT:m}});
 const d=JSON.parse(fs.readFileSync(`days_live_${m}_${steps}_3.json`));rows.push(d);}
 const avg=(f,days)=>rows.reduce((a,d)=>a+days.reduce((x,i)=>x+f(d[i]),0)/days.length,0)/rows.length;
 const D=[0,1,2,3,4,5];
 let cumW=0,cumS=0,dayW=null,dayS=null;const r=rows[0];
 for(let i=0;i<7;i++){const x=r[i];cumW+=x.pW+x.lostW+x.aW;cumS+=x.pS+x.lostS+x.aS;if(dayW==null&&cumW>=10534)dayW=i+1;if(dayS==null&&cumS>=7332)dayS=i+1;}
 console.log(`steps ${steps} mult ${m}: passiveW/d ${avg(x=>x.pW+x.lostW,D)|0} passiveS/d ${avg(x=>x.pS+x.lostS,D)|0} activeW/d ${avg(x=>x.aW,D)|0} activeS/d ${avg(x=>x.aS,D)|0} | share passive ${(100*avg(x=>x.pW+x.lostW+x.pS+x.lostS,D)/avg(x=>x.pW+x.lostW+x.pS+x.lostS+x.aW+x.aS,D)).toFixed(0)}% | lost/d ${avg(x=>x.lostW+x.lostS,D)|0} | fullEraI-build affordable day W ${dayW} S ${dayS} | energy ${r[3].energyAvg}`);
}
