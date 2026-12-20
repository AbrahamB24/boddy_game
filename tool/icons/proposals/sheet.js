const fs=require('fs');const {createCanvas,loadImage}=require('@napi-rs/canvas');
const D='../../../assets/images/icons/';const n=process.argv.slice(3);
(async()=>{const c=createCanvas(n.length*100,120),g=c.getContext('2d');g.fillStyle='#4a3f9a';g.fillRect(0,0,c.width,120);g.imageSmoothingEnabled=false;g.fillStyle='#fff';g.textAlign='center';
for(let i=0;i<n.length;i++){g.drawImage(await loadImage(D+n[i]+'.webp'),i*100+10,5,80,80);g.fillText(n[i],i*100+50,105);}
fs.writeFileSync(process.argv[2],c.toBuffer('image/png'));})();
