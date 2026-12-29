// node docs/mockups/levelup/make.js — ten level-up screen proposals in the game's
// own art (monster sheets, card backgrounds, icons, Jersey15), 932x430 each.
// Writes levelup_01..10.png and overview.png beside this file.
const path = require('path');
const fs = require('fs');
const root = path.resolve(__dirname, '../../..');
const { chromium } = require(path.join(root, 'tool/icons/node_modules/playwright-core'));
const A = (p) => 'file:///' + path.join(root, 'assets', p).replace(/\\/g, '/');

// One frame of a 8-column sheet (560x448 per cell), w px wide.
const mon = (name, w, extra = '') =>
  `<div class="mon" style="width:${w}px;height:${w * 0.8}px;background-image:url('${A(`images/monsters/${name}/front_idle.webp`)}');${extra}"></div>`;
const ic = (n, s = 22) => `<img src="${A(`images/icons/${n}.webp`)}" style="width:${s}px;height:${s}px;vertical-align:middle">`;
const bg = (n) => `background:url('${A(`images/cards/${n}.webp`)}') center/cover`;

const S = [['statHp', 'HP', 142, 150], ['statAttack', 'ATK', 38, 41], ['statDefense', 'DEF', 31, 33], ['statSpeed', 'SPD', 27, 28]];
const power = [238, 252];

const css = `
@font-face{font-family:J;src:url('${A('fonts/Jersey15-Regular.ttf')}')}
*{box-sizing:border-box;margin:0;padding:0;font-family:J,sans-serif;color:#F5F0EB}
body{width:932px;height:430px;overflow:hidden;background:#0B252A;position:relative}
.abs{position:absolute}
.mon{background-size:800% auto;background-position:0 0;background-repeat:no-repeat;filter:drop-shadow(0 6px 4px rgba(0,0,0,.45))}
.panel{background:linear-gradient(#6F4234,#4B291F);border:3px solid #2A1A14;box-shadow:0 5px 0 #0B252A,inset 0 2px 0 rgba(255,255,255,.14)}
.gold{color:#EBB752}.green{color:#4AE08F}.soft{color:#CDBCA8}
.t{text-shadow:0 3px 0 #2A1A14,-2px 0 0 #2A1A14,2px 0 0 #2A1A14,0 -2px 0 #2A1A14}
.btn{background:linear-gradient(#FFD777,#D99A2B);color:#2A1A14;border:3px solid #2A1A14;box-shadow:0 4px 0 #2A1A14;padding:6px 34px;font-size:24px;text-align:center}
.btn *{color:#2A1A14}
.row{display:flex;align-items:center;gap:8px}
.bar{height:12px;background:#3D2119;border:2px solid #2A1A14;position:relative;overflow:hidden}
.bar i{position:absolute;top:0;bottom:0;left:0}
.dim{background:rgba(5,22,26,.72)}
.glow{box-shadow:0 0 28px 6px rgba(235,183,82,.55)}
`;

const full = (style, inner) => `<div class="abs" style="inset:0;${style}">${inner}</div>`;
const scene = (n = 'bg_plant_2') => full(bg(n), '') + '<div class="abs dim" style="inset:0"></div>';
const sparks = (cx, cy, n = 26, r = 190, c = '#FFE27A') => Array.from({ length: n }, (_, i) => {
  const a = i * 2.399, d = r * (0.35 + ((i * 37) % 100) / 150), s = 4 + (i % 3) * 3;
  return `<div class="abs" style="left:${cx + Math.cos(a) * d}px;top:${cy + Math.sin(a) * d * 0.7}px;width:${s}px;height:${s}px;background:${c};transform:rotate(45deg)"></div>`;
}).join('');
const btn = (x, y, label = 'Continue') => `<div class="abs btn" style="left:${x}px;top:${y}px">${label}</div>`;

const card = (o) => `<div class="abs" style="left:${o.x}px;top:${o.y}px;width:${o.w}px;height:${o.h}px;padding:7px;background:linear-gradient(135deg,#8FE08A,#3F8F4C,#1F5A31);border:3px solid #2A1A14;box-shadow:5px 5px 0 rgba(0,0,0,.45);${o.css || ''}">
  <div style="position:relative;width:100%;height:100%;overflow:hidden;${bg('bg_plant_3')}">
    <div style="position:absolute;left:${(o.w - 20) / 2 - o.w * 0.58}px;bottom:${o.h * 0.08}px">${mon(o.m || 'deer_s1', o.w * 1.16)}</div>
    <div class="t abs" style="left:8px;top:4px;font-size:${o.w * 0.11}px">Lv ${o.lv}</div>
    <div class="t abs gold" style="right:8px;top:2px;font-size:${o.w * 0.15}px">${ic('crown', o.w * 0.1)} ${o.pw}</div>
    <div class="t abs" style="left:0;right:0;bottom:4px;text-align:center;font-size:${o.w * 0.12}px">Blossom Deer</div>
  </div></div>`;

const statRows = (w, fs = 22) => S.map(([i, n, a, b]) => `<div class="row" style="width:${w}px;font-size:${fs}px;margin:7px 0">
  ${ic(i, fs + 4)}<span style="width:44px">${n}</span><span class="soft">${a}</span><span class="gold">▶</span><span>${b}</span><span class="green" style="margin-left:auto;font-size:${fs + 4}px">+${b - a}</span></div>`).join('');

const M = [];
// 1 — Trading card levels up
M.push(['Kartenaufwertung', scene('bg_plant_1') + sparks(250, 215, 30, 240) +
  card({ x: 130, y: 45, w: 230, h: 320, lv: 13, pw: power[1], css: 'box-shadow:0 0 30px 8px rgba(235,183,82,.6);transform:rotate(-4deg)' }) +
  `<div class="abs t gold" style="left:430px;top:45px;font-size:62px">LEVEL UP!</div>
   <div class="abs panel" style="left:430px;top:122px;padding:10px 18px">${statRows(360, 24)}</div>` + btn(600, 352)]);
// 2 — Before / after
M.push(['Vorher / Nachher', scene('bg_plant_4') +
  card({ x: 90, y: 75, w: 200, h: 278, lv: 12, pw: power[0], css: 'filter:saturate(.35) brightness(.75)' }) +
  card({ x: 640, y: 55, w: 220, h: 306, lv: 13, pw: power[1], css: 'box-shadow:0 0 32px 8px rgba(235,183,82,.65)' }) +
  `<div class="abs t gold" style="left:0;right:0;top:12px;text-align:center;font-size:46px">LEVEL 12 ▶ 13</div>
   <div class="abs panel" style="left:336px;top:96px;width:258px;padding:8px 14px">${S.map(([i, n, a, b]) => `<div class="row" style="font-size:26px;margin:8px 0">${ic(i, 28)}<span>${n}</span><span class="green" style="margin-left:auto">+${b - a}</span></div>`).join('')}</div>` + btn(384, 340)]);
// 3 — Huge power number
M.push(['Kampfkraft im Zentrum', full('background:radial-gradient(circle at 50% 46%,#7A5A22,#2A1A14 45%,#08191C)', '') + sparks(466, 190, 40, 330) +
  `<div class="abs" style="left:40px;top:70px">${mon('deer_s1', 330)}</div>
   <div class="abs t soft" style="left:400px;top:52px;font-size:28px">Blossom Deer · Level 13</div>
   <div class="abs t gold" style="left:400px;top:78px;font-size:150px;line-height:1">${ic('crown', 80)} ${power[1]}</div>
   <div class="abs t green" style="left:420px;top:228px;font-size:44px">▲ +${power[1] - power[0]} Power</div>
   <div class="abs row" style="left:400px;top:288px;gap:10px">${S.map(([i, n, a, b]) => `<div class="panel" style="padding:5px 10px;text-align:center;min-width:92px"><div>${ic(i, 30)}</div><div style="font-size:24px">${b} <span class="green">+${b - a}</span></div></div>`).join('')}</div>` + btn(575, 368)]);
// 4 — Radar chart
const rad = (vals, r) => [[0, -1], [1, 0], [0, 1], [-1, 0]].map(([x, y], i) => `${190 + x * r * vals[i]},${180 + y * r * vals[i]}`).join(' ');
M.push(['Netz-Diagramm', scene('bg_stone_2') +
  `<div class="abs" style="left:20px;top:90px">${mon('deer_s1', 300)}</div>
   <div class="abs t gold" style="left:40px;top:20px;font-size:52px">LEVEL 13</div>
   <svg class="abs" style="left:330px;top:35px" width="380" height="360">
     ${[0.34, 0.67, 1].map((k) => `<polygon points="${rad([k, k, k, k], 140)}" fill="none" stroke="#CDBCA8" stroke-opacity=".35" stroke-width="2"/>`).join('')}
     <polygon points="${rad([0.72, 0.66, 0.58, 0.54], 140)}" fill="rgba(205,188,168,.25)" stroke="#CDBCA8" stroke-width="3" stroke-dasharray="7 6"/>
     <polygon points="${rad([0.86, 0.8, 0.68, 0.62], 140)}" fill="rgba(235,183,82,.45)" stroke="#EBB752" stroke-width="5"/>
   </svg>` +
  [[492, 18, 0], [668, 196, 1], [492, 388, 2], [268, 196, 3]].map(([x, y, k]) => `<div class="abs t row" style="left:${x}px;top:${y}px;font-size:24px">${ic(S[k][0], 26)} ${S[k][3]} <span class="green">+${S[k][3] - S[k][2]}</span></div>`).join('') + btn(748, 360)]);
// 5 — Spotlight podium
M.push(['Podest im Scheinwerfer', full('background:#06171B', '') +
  `<div class="abs" style="left:276px;top:-30px;width:380px;height:380px;background:linear-gradient(rgba(255,226,122,.55),rgba(255,226,122,.04));clip-path:polygon(38% 0,62% 0,100% 100%,0 100%)"></div>
   <div class="abs" style="left:316px;top:282px;width:300px;height:60px;border-radius:50%;background:linear-gradient(#A56E5D,#4B291F);border:4px solid #2A1A14;box-shadow:0 14px 0 #3D2119"></div>
   <div class="abs" style="left:296px;top:58px">${mon('deer_s1', 340)}</div>` + sparks(466, 190, 24, 200) +
  `<div class="abs panel t" style="left:40px;top:30px;padding:6px 26px;font-size:44px" ><span class="gold">LEVEL 13</span></div>
   <div class="abs t" style="right:40px;top:46px;font-size:32px">${ic('crown', 30)} <span class="soft">${power[0]} ▶</span> <span class="gold">${power[1]}</span></div>` +
  S.map(([i, n, a, b], k) => `<div class="abs panel" style="left:${[44, 176, 648, 780][k]}px;top:${[186, 270, 270, 186][k]}px;width:110px;padding:6px;text-align:center">${ic(i, 36)}<div class="t green" style="font-size:36px">+${b - a}</div><div class="soft" style="font-size:18px">${n} ${b}</div></div>`).join('') + btn(380, 370)]);
// 6 — Level road with next unlock
M.push(['Level-Weg zur Evolution', scene('bg_plant_5') +
  `<div class="abs" style="left:30px;top:20px">${mon('deer_s1', 300)}</div>
   <div class="abs panel" style="left:360px;top:30px;padding:8px 18px">${statRows(330, 22)}</div>
   <div class="abs panel" style="left:735px;top:48px;width:170px;height:176px;text-align:center;padding-top:8px"><div class="soft" style="font-size:20px">Evolves at Lv 16</div><div style="margin:-2px 0 0 8px;filter:brightness(0) opacity(.6)">${mon('deer_s2', 150)}</div></div>
   <div class="abs bar" style="left:70px;top:312px;width:792px;height:16px"><i style="width:40%;background:#EBB752"></i></div>` +
  [11, 12, 13, 14, 15, 16].map((l, k) => `<div class="abs" style="left:${70 + k * 158 - 24}px;top:295px;width:50px;height:50px;border-radius:50%;background:${l <= 13 ? '#EBB752' : '#4B291F'};border:4px solid #2A1A14;text-align:center;font-size:26px;line-height:42px;${l === 13 ? 'box-shadow:0 0 22px 8px rgba(255,226,122,.8);transform:scale(1.25)' : ''}"><span style="color:${l <= 13 ? '#2A1A14' : '#F5F0EB'}">${l === 16 ? '★' : l}</span></div>`).join('') +
  btn(380, 366)]);
// 7 — Parchment certificate
M.push(['Urkunde mit Siegel', scene('bg_temple') +
  `<div class="abs" style="left:126px;top:26px;width:680px;height:378px;background:linear-gradient(#F6E7C4,#E2C98F);border:4px solid #2A1A14;box-shadow:0 8px 0 rgba(0,0,0,.45)"></div>
   <div class="abs" style="left:140px;top:40px;width:652px;height:350px;border:3px solid #A0762A"></div>
   <div class="abs" style="left:0;right:0;top:46px;text-align:center;font-size:46px;color:#4B291F">Blossom Deer has grown</div>
   <div class="abs" style="left:150px;top:96px">${mon('deer_s1', 290)}</div>` +
  `<div class="abs" style="left:460px;top:120px;width:300px">${S.map(([i, n, a, b]) => `<div class="row" style="font-size:27px;margin:9px 0;border-bottom:2px dotted #A0762A;padding-bottom:4px">${ic(i, 28)}<span style="color:#4B291F">${n}</span><span style="margin-left:auto;color:#4B291F">${b}</span><span style="color:#2F7A3F;width:44px;text-align:right">+${b - a}</span></div>`).join('')}</div>
   <div class="abs" style="left:700px;top:296px;width:110px;height:110px;border-radius:50%;background:radial-gradient(#E0503C,#8A2418);border:5px dashed #5A140C;text-align:center;box-shadow:0 5px 8px rgba(0,0,0,.4)"><div style="font-size:18px;margin-top:20px;color:#F6E7C4">LEVEL</div><div style="font-size:52px;line-height:.9;color:#F6E7C4">13</div></div>` + btn(384, 330)]);
// 8 — Dealt stat cards
M.push(['Belohnungskarten', scene('bg_plant_2') +
  `<div class="abs" style="left:346px;top:-6px">${mon('deer_s1', 240)}</div>
   <div class="abs t gold" style="left:40px;top:48px;font-size:58px">LEVEL<br>12 ▶ 13</div>
   <div class="abs t" style="right:40px;top:70px;text-align:right;font-size:30px">${ic('crown', 34)} <span class="gold" style="font-size:54px">${power[1]}</span><br><span class="green">+${power[1] - power[0]}</span></div>` +
  S.map(([i, n, a, b], k) => `<div class="abs panel" style="left:${170 + k * 156}px;top:${[200, 188, 188, 200][k]}px;width:132px;height:166px;transform:rotate(${[-7, -2.5, 2.5, 7][k]}deg);text-align:center;padding-top:10px;border-color:#EBB752">${ic(i, 52)}<div class="soft" style="font-size:22px">${n}</div><div class="t green" style="font-size:54px;line-height:1">+${b - a}</div><div style="font-size:19px">${a} ▶ ${b}</div></div>`).join('') + btn(384, 376)]);
// 9 — Compact banner over the battlefield
M.push(['Schmales Banner (kein Vollbild)', full(bg('bg_plant'), '') +
  `<div class="abs" style="left:60px;top:190px">${mon('deer_s1', 280)}</div>
   <div class="abs" style="right:70px;top:200px;transform:scaleX(-1);opacity:.35">${mon('otter_s2', 260)}</div>` + sparks(200, 280, 20, 150) +
  `<div class="abs panel row" style="left:110px;top:24px;width:712px;height:116px;gap:18px;padding:8px 18px;border-color:#EBB752">
     <div style="width:96px;height:96px;overflow:hidden;background:#3D2119;border:3px solid #2A1A14"><div style="margin:4px 0 0 -30px">${mon('deer_s1', 152)}</div></div>
     <div><div class="t gold" style="font-size:40px;line-height:1">LEVEL 13</div><div class="soft" style="font-size:20px">Blossom Deer</div><div class="bar" style="width:170px;margin-top:6px"><i style="width:24%;background:#4AE08F"></i></div></div>
     <div class="row" style="margin-left:auto;gap:16px">${S.map(([i, n, a, b]) => `<div style="text-align:center">${ic(i, 34)}<div class="t green" style="font-size:30px">+${b - a}</div></div>`).join('')}</div></div>
   <div class="abs t" style="left:0;right:0;top:150px;text-align:center;font-size:20px">Tap to continue</div>`]);
// 10 — The whole team at once
M.push(['Ganzes Team auf einen Blick', scene('bg_water_2') +
  `<div class="abs t gold" style="left:0;right:0;top:8px;text-align:center;font-size:46px">LEVEL UP ×3</div>` +
  [['deer_s1', 'Blossom Deer', 13, [8, 3, 2, 1], 14], ['otter_s2', 'Frost Otter', 21, [11, 4, 3, 2], 22], ['dragon_s2', 'Dragon', 9, [6, 5, 1, 1], 17]]
    .map(([m, name, lv, g, pw], k) => `<div class="abs panel" style="left:${36 + k * 292}px;top:66px;width:276px;height:296px">
      <div class="abs" style="left:28px;top:-4px">${mon(m, 210)}</div>
      <div class="abs t gold" style="left:10px;top:6px;font-size:30px">Lv ${lv}</div>
      <div class="abs t" style="left:0;right:0;top:160px;text-align:center;font-size:26px">${name}</div>
      <div class="abs t green" style="left:0;right:0;top:188px;text-align:center;font-size:28px">${ic('crown', 24)} +${pw}</div>
      <div class="abs row" style="left:0;right:0;top:232px;justify-content:center;gap:14px">${S.map(([i], j) => `<div style="text-align:center">${ic(i, 26)}<div style="font-size:22px">+${g[j]}</div></div>`).join('')}</div></div>`).join('') + btn(384, 374)]);

(async () => {
  const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
  const pg = await b.newPage({ viewport: { width: 932, height: 430 } });
  const tmp = path.join(__dirname, '_tmp.html');
  const shots = [];
  for (let i = 0; i < M.length; i++) {
    const n = String(i + 1).padStart(2, '0');
    fs.writeFileSync(tmp, `<!doctype html><meta charset="utf-8"><style>${css}</style><body>${M[i][1]}</body>`);
    await pg.goto('file:///' + tmp.replace(/\\/g, '/'));
    await pg.evaluate(async () => { await document.fonts.ready; });
    await pg.waitForTimeout(700);
    const file = path.join(__dirname, `levelup_${n}.png`);
    await pg.screenshot({ path: file });
    shots.push([n, M[i][0], file]);
  }
  await pg.setViewportSize({ width: 1400, height: 1820 });
  fs.writeFileSync(tmp, `<!doctype html><meta charset="utf-8"><style>${css} body{width:1400px;height:1820px;display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:14px;align-content:start}</style><body>${shots.map(([n, t, f]) => `<div><div style="font-size:30px" class="gold">${Number(n)}. ${t}</div><img src="file:///${f.replace(/\\/g, '/')}" style="width:679px"></div>`).join('')}</body>`);
  await pg.goto('file:///' + tmp.replace(/\\/g, '/'));
  await pg.waitForTimeout(800);
  await pg.screenshot({ path: path.join(__dirname, 'overview.png') });
  fs.unlinkSync(tmp);
  await b.close();
})();
