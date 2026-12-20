const fs=require('fs');const f='lib/features/creatures/guided_fight.dart';
let s=fs.readFileSync(f,'utf8');const crlf=s.includes('\r\n'); if(crlf) s=s.replace(/\r\n/g,'\n');
const a=s.indexOf("          '${e.actor!.name} powered up.");
const b=s.indexOf(");",a);
if(a<0) throw 1;
s=s.slice(0,a)+"          'Guard is up: the foe\\'s next hits land softer. It wears off by '\n              'itself after a few turns.',\n        "+s.slice(b);
fs.writeFileSync(f,crlf?s.replace(/\n/g,'\r\n'):s);
