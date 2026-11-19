// node apply_era1.js <outDir>
// Writes the Era-1 icon set exactly as proposed on the review pages (rounds 1-4) as 48x48 webp (24x24 art, 2x nearest).
// Round-1 picks are letters of build_era1.js (A = shipped design in gold, B = first other design, ...).
const fs = require('fs'), path = require('path');
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const E = require('./engine.js');
const { cv, poly } = E;
const R2 = require('./build_round2.js');
const R3 = require('./build_round3.js');
const R4 = require('./build_round4.js');
const FILES = ['resources', 'combat', 'status', 'places', 'things', 'tools', 'more1', 'life', 'more2', 'ui', 'era1_extra'];
const CONCEPTS = FILES.flatMap((n) => require(`./designs_${n}.js`).CONCEPTS);
const picks = R3.picks;
const { tint, LIGHT1 } = R3;
const OUT = process.argv[2];
fs.mkdirSync(OUT, { recursive: true });

// ---- round 1 ----
const outsOf = (k) => k.outs || (k.cols ? Object.entries(k.cols).map(([key, [lbl, hex]]) => [key, lbl, hex]) : [[k.key, k.name]]);
const conceptOf = (key) => CONCEPTS.find((k) => outsOf(k).some((o) => o[0] === key)) || (['train', 'truck', 'truckSmall'].includes(key) ? CONCEPTS.find((k) => k.key === 'cart') : null);
function pickFive(k) {
  const chosen = picks[k.name] || 1;
  const rest = k.designs.map((_, i) => i + 1).filter((i) => i !== chosen);
  const normal = rest[0], others = rest.slice(1);
  const three = others.length <= 3 ? others : [0, 1, 2].map((j) => others[Math.round((j * (others.length - 1)) / 2)]);
  return [{ i: chosen, gold: true }, { i: normal }, ...three.map((i) => ({ i }))];
}
// NOTE: the first review page used pickFive with 5 of the OTHER designs picked by a different spread; keep that exact spread.
function pickFive1(k) {
  const chosen = picks[k.name];
  const idx = k.designs.map((_, i) => i + 1).filter((i) => i !== chosen);
  const five = idx.length <= 5 ? idx : [0, 1, 2, 3, 4].map((j) => idx[Math.round((j * (idx.length - 1)) / 4)]);
  return { chosen: chosen || 1, five };
}
function round1(key, letter) {
  const k = conceptOf(key);
  const outs = outsOf(k); const o = outs.find((x) => x[0] === key) || outs[0];
  const j = 'ABCDE'.indexOf(letter);
  // The first page was built with the very first pickFive (gold design = chosen, then the first four spread designs): replicate it.
  const { chosen, five } = pickFive1(k);
  const spec = j === 0 ? { i: chosen, gold: true } : { i: five[j - 1] };
  // first page: A = gold(chosen), B = rest[0], C..E = spread over the rest
  const rest = k.designs.map((_, i) => i + 1).filter((i) => i !== chosen);
  const idx = j === 0 ? chosen : j === 1 ? rest[0] : (() => { const others = rest.slice(1); const three = others.length <= 3 ? others : [0, 1, 2].map((t) => others[Math.round((t * (others.length - 1)) / 2)]); return three[j - 2]; })();
  return (c) => { if (o[3]) o[3](c); k.designs[idx - 1][2](c, o[2]); if (o[4]) o[4](c); if (j === 0) tint(c, 'gold'); };
}
// ---- rounds 2-4 ----
const ROWS = [...R2.rows, ...R3.rows, ...R4.confirmRows, ...R4.newRows];
function row(name, letter, m) {
  const r = [...ROWS].reverse().find((x) => x.name === name); // later rounds win
  if (!r) throw new Error('no row ' + name);
  const card = r.cards[('ABCDE').indexOf(letter)];
  if (!card || typeof card[2] !== 'function') throw new Error('no card ' + name + ' ' + letter);
  return (c) => card[2](c, m);
}
const G = (fn, th) => (c) => { fn(c); tint(c, 'gold', th); };

const flameNoCore = (c) => c.shape(poly([[12, 1], [16, 7], [19, 12], [18, 18], [12, 22], [6, 18], [5, 12], [8, 9], [9, 12], [10, 6]]), 'orange', 'vert');
const chatLight = (c) => { c.shape(E.either(E.ell(12, 11, 9.5, 7.5), E.poly([[6, 15], [4, 21], [11, 17.5]])), 'gold', 'vert', 0.28); for (const x of [7.5, 12, 16.5]) c.shape(E.ell(x, 11, 1.3, 1.3), 'face', 'flat'); };

const spec = {};
const R1 = {
  wood: 'B', stone: 'B', coin: 'A', fish: 'B', sword: 'A', swords: 'A', shield: 'A', bolt: 'A', skull: 'B', skullBones: 'B', boom: 'A', banned: 'A', sun: 'B', paw: 'A', dna: 'A',
  scroll: 'A', statBars: 'A', male: 'A', female: 'A', trophy: 'A', medal: 'A', starO: 'A', bell: 'A', house: 'B', derelict: 'A', road: 'A', roadOff: 'A', map: 'A', globe: 'A', compass: 'A',
  crate: 'A', cart: 'A', train: 'A', truck: 'A', truckSmall: 'A', lock: 'A', gear: 'A', hex: 'A', move: 'A', hammer: 'A', syringe: 'A', bandage: 'A', medical: 'A', clipboard: 'A', battery: 'A',
  gift: 'A', clock: 'A', hourglass: 'A', stopwatch: 'A', exchange: 'A', play: 'A', playBack: 'A', forward: 'A', rewind: 'A', pause: 'A', left: 'A', right: 'A', up: 'A', down: 'A',
  arrowLeft: 'A', arrowRight: 'A', arrowUp: 'A', arrowDown: 'A', caretDown: 'A', caretUp: 'A', check: 'A', checkCircle: 'A', search: 'A', sort: 'A', filter: 'A', swapH: 'A', info: 'A', help: 'A',
  error: 'A', question: 'A', pencil: 'A', picture: 'A', chart: 'A', chartBars: 'A', grid: 'A', box: 'A', boxOn: 'A', ring: 'A', vibration: 'A', volume: 'A', wifiOff: 'A', trash: 'A',
  bank: 'A', // unchanged choice: kept as the shipped picture below
};
delete R1.bank;
for (const [k, l] of Object.entries(R1)) spec[k] = round1(k, l);
// aufgabenliste = klemmbrett
spec.tasks = spec.clipboard;
// crown (A) and pickaxe (design B shape, gold)
spec.crown = G(R3.design('crown', R3.shipped('crown')));
spec.pickaxe = G(R3.design('pickaxe', 2));
// round 2
spec.flame = flameNoCore;
spec.drop = row('Tropfen & Blut (nur ein Tropfen)', 'B', 'water');
spec.blood = row('Tropfen & Blut (nur ein Tropfen)', 'B', 'red');
for (const k of ['heart', 'heartPink', 'heartGreen']) spec[k] = row('Herz (alle rot)', 'A');
spec.anger = row('Wut (in Rottönen)', 'A'); spec.dizzy = row('Schwindel (nicht Gold)', 'A');
spec.zzz = row('Schlaf (Weisstöne)', 'A'); spec.faceSleep = spec.zzz;
spec.snow = row('Schnee (Weisstöne)', 'A'); spec.faceCold = spec.snow;
spec.wind = row('Wind (Weisstöne wie bisher)', 'A'); spec.target = row('Ziel (ohne Pfeil)', 'A');
spec.warning = row('Warnung (Ausrufezeichen braun)', 'A');
spec.moai = row('Versteinert (mit Steinen)', 'B'); spec.snail = row('Langsam (statt Schnecke)', 'A');
spec.trap = row('Falle / Fangnetz (auch für den Ball)', 'A'); spec.ball = spec.trap;
spec.sparkles = row('Funken (violett)', 'A'); spec.sparkle = row('Fähigkeiten (Reiter) im Spielstil', 'B');
spec.sprout = row('Setzling: ein grünes Blatt', 'D'); spec.ice = row('Eis (Eisfarben)', 'A'); spec.moon = row('Mond (Weiss und Grau)', 'A');
spec.axe = row('Axt (Verteidigung gesenkt)', 'B');
spec.egg = row('Ei (in der Farbe des Typs)', 'B', '#8B95A5');
for (const [n, hex] of R2.EGG_TYPES) spec['egg_' + { Feuer: 'fire', Wasser: 'water', Pflanze: 'plant', Blitz: 'lightning', Stein: 'stone', Eis: 'ice', Licht: 'light', Schatten: 'shadow', Neutral: 'neutral' }[n]] = row('Ei (in der Farbe des Typs)', 'B', hex);
spec.tree = G(row('Rohstoff-Icon für Ressourcengebäude', 'C'));
spec.grass = G(R3.design('house', 2), LIGHT1);
// round 3
spec.star = row('Stern (weniger dunkle Fläche)', 'A');
spec.plus = row('Plus, Minus, Schliessen (weniger dunkle Fläche)', 'A', 'plus'); spec.minus = row('Plus, Minus, Schliessen (weniger dunkle Fläche)', 'A', 'minus'); spec.x = row('Plus, Minus, Schliessen (weniger dunkle Fläche)', 'A', 'x');
spec.book = row('Buch (aufgeklappt, Gold)', 'B');
spec.cycle = row('Kreislauf und Neu laden (deutlichere Pfeile)', 'B', 'cycle'); spec.refresh = row('Kreislauf und Neu laden (deutlichere Pfeile)', 'B', 'refresh');
// round 4
spec.chat = chatLight;
spec.flag = row('Flagge (Tuch weiss, Stange Gold)', 'C');
spec.backpack = row('Rucksack (Gold, gross, ohne Griff)', 'A');
spec.person = row('Person (neue Ideen)', 'A', 'p'); spec.personAdd = row('Person (neue Ideen)', 'A', 'add');
spec.groups = row('Gruppe (neue Ideen)', 'A'); spec.worker = row('Arbeiter mit Helm', 'B'); spec.tools = row('Werkzeugset (neue Ideen)', 'A');
spec.eyeOff = row('Auge aus (UI, Gold, neue Ideen)', 'B'); spec.eye = row('Blind (Effekt, neue Ideen)', 'D');
spec.alembic = (c) => R4.SETS[0][3](c, 'red'); spec.testtube = (c) => R4.SETS[0][2](c, 'red');

// battery: own drawing (gold tint + diag shading made a dark triangle over the cells)
spec.battery = (c) => {
  const { rect } = E;
  c.shape(rect(21, 9, 23, 15), 'gold', 'vert'); c.shape(rect(1, 4, 21, 20), 'gold', 'vert');
  c.shape(rect(3, 6, 19, 18), 'leatherd', 'flat');
  for (let i = 0; i < 3; i++) c.shape(rect(4 + i * 5, 8, 7 + i * 5, 16), 'goldl', 'vert');
};

(async () => {
  let n = 0;
  for (const [key, fn] of Object.entries(spec)) {
    const c = cv(); fn(c);
    const img = await loadImage(c.render());
    const cvs = createCanvas(48, 48), g = cvs.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, 48, 48);
    fs.writeFileSync(path.join(OUT, key + '.webp'), cvs.toBuffer('image/webp', 100)); n++;
  }
  console.log('written', n, 'to', OUT);
})();
