// node build_round4.js <round2.html> <out.html>
// Round 4: round-3 answers recorded, everything not picked gets new ideas, round-2 points still open are carried over.
const fs = require('fs'), path = require('path');
const X = require('./build_round3.js');
const { E, cv, ell, rect, poly, thick, minus, both, either, ring, uri, cur, esc, tint, G, LIGHT1, LIGHT2, bust, hardHat, eyeOpen, eyeClosed, eyeBanned, lens, dots3, cork, hammerPart, wrenchPart, design, shipped, picks } = X;

// ---------- people (new ideas) ----------
const glyph = (cx = 12, s = 1, shirt = 'blue') => (c) => {
  c.shape(minus(ell(cx, 21 * s + (1 - s) * 8, 8 * s, 7.4 * s), rect(0, 22, 24, 24)), shirt, 'diag'); c.shape(ell(cx, 7.5 + (1 - s) * 5, 4 * s, 4.2 * s), shirt, 'orb');
};
const cap = (c, cx, hy, r, ramp = 'red') => { c.shape(minus(ell(cx, hy - 0.5, r * 1.2, r * 1.1), rect(0, hy - 0.5, 24, 24)), ramp, 'orb'); c.shape(rect(cx - r * 0.2, hy - 0.9, cx + r * 1.9, hy + 0.4), ramp, 'vert'); c.px(cx - r, hy - r * 1.2, 'face', 4); };
const burgher = (c) => { bust(c, 12, 9, 3.8, 'brown'); cap(c, 12, 8.2, 3.8); c.line(14, 3, 18, 1, 'face', 3); };
const pawn = (cx = 12, shirt = 'blue', y0 = 0) => (c) => {
  c.shape(ell(cx, 6 + y0, 3.4, 3.4), shirt, 'orb'); c.shape(rect(cx - 1.4, 9 + y0, cx + 1.4, 11 + y0), shirt, 'diag');
  c.shape(poly([[cx - 2, 10.5 + y0], [cx + 2, 10.5 + y0], [cx + 5, 19 + y0], [cx - 5, 19 + y0]]), shirt, 'diag'); c.shape(ell(cx, 19.4 + y0, 6, 2), shirt, 'vert');
};
const profile = (c) => {
  c.shape(minus(ell(11, 22, 8.5, 7), rect(0, 22, 24, 24)), 'blue', 'diag'); c.shape(ell(11.5, 8, 4.4, 4.8), 'skin', 'orb'); c.shape(poly([[15.5, 8], [18, 10], [15.5, 11]]), 'skin', 'diag');
  c.shape(minus(ell(10.5, 6.4, 4.8, 4.2), rect(13, 0, 24, 24)), 'bark', 'orb');
};
const knight = (c) => {
  c.shape(minus(ell(12, 22, 8.5, 7), rect(0, 22, 24, 24)), 'iron', 'diag'); c.shape(ell(12, 9, 4.4, 5), 'steel', 'orb'); c.shape(rect(8.2, 8, 15.8, 9.4), 'black2', 'flat'); c.shape(rect(11.4, 8, 12.6, 13), 'black2', 'flat');
  c.shape(poly([[12, 1.5], [15.5, 4.5], [8.5, 4.5]]), 'red', 'diag');
};
const plusBadge = (c) => { c.shape(ell(18.3, 17.3, 5, 5), 'green', 'orb'); c.shape(rect(17.7, 14.4, 18.9, 20.2), 'face', 'flat'); c.shape(rect(15.4, 16.7, 21.2, 17.9), 'face', 'flat'); };
const pa = (fn) => (c, m) => { fn(c); if (m === 'add') plusBadge(c); };
const gold = (fn) => (c, m) => { fn(c, m); tint(c, 'gold', LIGHT1); if (m === 'add') plusBadge(c); };

const gGlyph = (c) => { for (const [x, s] of [[6, 0.62], [18, 0.62], [12, 0.85]]) glyph(x, s, 'blue')(c); };
const gPawns = (c) => { pawn(6, 'green', 2)(c); pawn(18, 'red', 2)(c); pawn(12, 'blue', -1)(c); };
const gBurgher = (c) => { bust(c, 6.5, 11, 2.7, 'green', 22); cap(c, 6.5, 10.4, 2.7, 'brown'); bust(c, 17.5, 11, 2.7, 'blue', 22); cap(c, 17.5, 10.4, 2.7, 'red'); bust(c, 12, 8, 3.3, 'brown', 22); cap(c, 12, 7.4, 3.3, 'orange'); };
const gPair = (c) => { glyph(7, 0.78, 'blue')(c); glyph(17, 0.78, 'iron')(c); };
const gCircle = (c) => { c.shape(ring(12, 13, 4, 2.2), 'wood', 'orb'); for (const [x, y, sh] of [[12, 4.5, 'blue'], [4.8, 15, 'green'], [19.2, 15, 'red']]) { c.shape(ell(x, y, 2.7, 2.7), sh, 'orb'); c.shape(minus(ell(x, y + 5.6, 3.6, 3.3), rect(0, y + 6.3, 24, 24)), sh, 'diag'); } };

// ---------- tools ----------
const bigHammer = (c, ox = 0) => { c.shape(thick(4 + ox, 21, 17 + ox, 8, 2.8), 'wood', 'diag'); c.shape(E.rrect(15.5 + ox, 8, 10, 6.4, 45), 'iron', 'orb'); c.shape(E.rrect(14 + ox, 9.4, 3.2, 6.4, 45), 'steel', 'orb'); };
const bigWrench = (c, ox = 0) => { c.shape(thick(20 + ox, 21, 8 + ox, 9, 3), 'steel', 'diag'); c.shape(ring(6.5 + ox, 6.5, 5, 2.4), 'steel', 'orb'); c.shape(poly([[6 + ox, 6.5], [3 + ox, 1.5], [7 + ox, 1]]), 'iron', 'flat'); };
const toolsBig = (c) => { bigWrench(c); bigHammer(c); };
const toolbox = (c) => {
  c.shape(thick(7, 12, 3.5, 3, 2.2), 'wood', 'diag'); c.shape(E.rrect(3.6, 3.2, 6, 4, 0), 'iron', 'orb'); c.shape(thick(17, 12, 20, 3, 2.4), 'steel', 'diag');
  c.shape(rect(2, 12, 22, 21), 'red', 'diag'); c.shape(rect(2, 12, 22, 14), 'red', 'vert', 0.2); c.shape(rect(10, 10, 14, 12.4), 'iron', 'vert'); c.shape(rect(10.4, 15.5, 13.6, 17.5), 'brass', 'orb');
};
const toolsParallel = (c) => { c.shape(thick(6, 21, 11, 8, 2.8), 'wood', 'diag'); c.shape(E.rrect(10, 6, 10, 6, 70), 'iron', 'orb'); c.shape(thick(15, 21, 20, 9, 3), 'steel', 'diag'); c.shape(ring(19.5, 6.5, 4, 1.9), 'steel', 'orb'); c.shape(poly([[19.5, 6.5], [18, 2], [22, 2.4]]), 'iron', 'flat'); };
const toolsGear = (c) => { c.shape(ring(12, 12, 9.5, 5.8), 'iron', 'orb'); for (let i = 0; i < 8; i++) { const a = (i * Math.PI) / 4; c.shape(ell(12 + 10.6 * Math.cos(a), 12 + 10.6 * Math.sin(a), 1.5, 1.5), 'iron', 'orb'); } hammerPart(c, -1); wrenchPart(c, 1); };
const toolsBelt = (c) => { c.shape(rect(2, 14, 22, 18), 'leather', 'vert'); c.shape(rect(10, 13.4, 14, 18.6), 'brass', 'orb'); c.shape(thick(6, 15, 4, 3, 2.2), 'wood', 'diag'); c.shape(rect(2, 3, 7.4, 6.6), 'iron', 'orb'); c.shape(thick(18, 15, 19, 3, 2.4), 'steel', 'diag'); c.shape(ring(19, 4, 2.6, 1.1), 'steel', 'orb'); };

// ---------- eyes ----------
const lensK = (k) => lens(12, 12, k);
const eyeGold = (slashR) => (c) => { c.shape(lensK(1.12), 'face', 'vert'); c.shape(ell(12, 12, 3.8, 3.8), 'blue', 'orb'); c.shape(ell(12, 12, 1.8, 1.8), 'black2', 'flat'); c.shape(thick(3, 21, 21, 3, 3), slashR, 'flat'); };
const eyeOutline = (c) => { c.shape(minus(lensK(1.15), lensK(0.8)), 'face', 'vert'); c.shape(ell(12, 12, 3, 3), 'face', 'orb'); c.shape(thick(3, 21, 21, 3, 3), 'face', 'flat'); };
const eyeLid = (c) => { c.shape(minus(ell(12, 9, 10, 6.6), ell(12, 6.4, 10, 6.6)), 'face', 'flat'); for (const [x, y] of [[4, 14], [7.5, 16.5], [12, 17.5], [16.5, 16.5], [20, 14]]) c.line(x, y - 1, x + (x < 12 ? -1 : x > 12 ? 1 : 0), y + 2, 'face', 3); c.shape(thick(3, 21, 21, 3, 3), 'face', 'flat'); };
const eyeSquare = (c) => { c.shape(rect(2, 2, 21, 21), 'iron', 'vert'); c.shape(lensK(0.78), 'face', 'vert'); c.shape(ell(12, 12, 2.6, 2.6), 'blue', 'orb'); c.shape(thick(3.5, 20, 20, 3.5, 2.4), 'face', 'flat'); };
const eyeX = (c) => { c.shape(lensK(1.12), 'face', 'vert'); c.shape(ell(12, 12, 3.4, 3.4), 'blue', 'orb'); c.shape(thick(7.5, 16.5, 16.5, 7.5, 2.2), 'red', 'flat'); c.shape(thick(7.5, 7.5, 16.5, 16.5, 2.2), 'red', 'flat'); };
const milky = (c) => { c.shape(lensK(1.12), 'face', 'vert'); c.shape(ell(12, 12, 4, 4), 'ice', 'orb'); c.shape(ell(12, 12, 2.2, 2.2), 'silver', 'flat'); c.shape(thick(3, 21, 21, 3, 2.6), 'red', 'flat'); };
const blindfold = (c) => { c.shape(lensK(1.12), 'face', 'vert'); c.shape(ell(12, 12, 3.4, 3.4), 'blue', 'orb'); c.shape(E.rrect(12, 12, 26, 6, -25), 'black', 'vert'); c.px(4, 16, 'face', 3); };
const darkEye = (c) => { c.shape(lensK(1.12), 'face', 'vert'); c.shape(ell(12, 12, 5, 5), 'black2', 'flat'); c.shape(thick(3, 21, 21, 3, 2.6), 'red', 'flat'); };

// ---------- chat / flag / backpack in gold ----------
const chatG = (c) => { c.shape(either(ell(12, 11, 9.5, 7.5), poly([[6, 15], [4, 21], [11, 17.5]])), 'gold', 'vert', 0.28); dots3(c, 11, 'leatherd'); };
const chatG2 = (c) => { c.shape(either(ell(12, 11, 9.5, 7.5), poly([[6, 15], [4, 21], [11, 17.5]])), 'goldl', 'vert', 0.12); dots3(c, 11, 'leatherd'); c.px(6, 7, 'face', 4); c.px(7, 6, 'face', 4); };
const chatG3 = (c) => { c.shape(either(ell(12, 11, 9.5, 7.5), poly([[6, 15], [4, 21], [11, 17.5]])), 'gold', 'vert', 0.28); for (const x of [7, 12, 17]) c.shape(ell(x, 11, 1.7, 1.7), 'leatherd', 'flat'); };
const pole = (c, x = 5) => c.shape(rect(x, 2, x + 2, 22), 'gold', 'diag');
const flagA = (c) => { pole(c); c.shape(poly([[7, 3], [21, 6.5], [7, 12.5]]), 'face', 'diag', 0.2); };
const flagB = (c) => { pole(c); c.shape(poly([[7, 3], [14, 4.5], [21, 3], [20, 9], [21, 14], [14, 12.5], [7, 14]]), 'face', 'diag', 0.2); };
const flagC = (c) => { pole(c); c.shape(poly([[7, 3], [21, 3], [17, 8.5], [21, 14], [7, 14]]), 'face', 'diag', 0.2); };
const flagD = (c) => { pole(c); c.shape(poly([[7, 3], [20, 3], [20, 14], [7, 14]]), 'face', 'diag', 0.2); };
const flagE = (c) => { pole(c, 3); c.shape(poly([[5, 3], [21, 3], [21, 15], [13, 19], [5, 15]]), 'face', 'diag', 0.2); };
const satchel = (variant) => (c) => {
  c.shape(rect(2, 6, 22, 21), 'leather', 'diag');
  c.shape(rect(5, 14, 19, 20), 'leatherd', 'vert'); c.shape(rect(6, 14.6, 18, 19.4), 'leather', 'vert', 0.1);
  c.shape(poly([[2, 4], [22, 4], [22, 11.5], [12, 15.5], [2, 11.5]]), 'leather', 'vert', -0.05); c.line(2, 11.8, 12, 15.8, 'leatherd', 1); c.line(22, 11.8, 12, 15.8, 'leatherd', 1);
  c.shape(rect(2, 3, 5, 6), 'leatherd', 'vert'); c.shape(rect(19, 3, 22, 6), 'leatherd', 'vert');
  if (variant === 1 || variant === 0) c.shape(rect(10.2, 13, 13.8, 17.4), 'brass', 'orb');
  if (variant === 2) { c.shape(rect(5.5, 11, 8.5, 15.4), 'brass', 'orb'); c.shape(rect(15.5, 11, 18.5, 15.4), 'brass', 'orb'); }
  if (variant === 3) c.shape(ell(12, 15, 2.2, 2.2), 'brass', 'orb');
  if (variant === 4) { c.shape(thick(3, 22, 21, 3, 2.2), 'leatherd', 'vert'); c.shape(rect(10.2, 13, 13.8, 17.4), 'brass', 'orb'); }
  tint(c, 'gold', [0.18, 0.46, 0.78]);
};

// ---------- potion sets: test tube (small), flask (medium), big flask (large) ----------
const bigRound = (c, liq) => { c.shape(rect(9.6, 2, 14.4, 7), 'ice', 'diag'); c.shape(ell(12, 14.5, 9.4, 8.6), 'ice', 'orb'); c.shape(minus(ell(12, 14.5, 8.1, 7.3), rect(0, 0, 24, 12.5)), liq, 'vert'); cork(c, 9.2, 14.8, 0.4); };
const bigErlen = (c, liq) => { c.shape(poly([[9, 2], [15, 2], [15, 8], [21.5, 21], [2.5, 21], [9, 8]]), 'ice', 'diag'); c.shape(poly([[6.6, 14], [17.4, 14], [21.5, 21], [2.5, 21]]), liq, 'vert'); cork(c, 8.6, 15.4, 0.2); };
const potionSet = (small, mid, big) => (c, m) => {
  const [liq, size] = m; const f = size === 0 ? small : size === 1 ? mid : big; f(c, liq);
};
const SETS = [
  ['Reagenzglas · Erlenmeyer · gross', 'Klein, mittel, gross (Erlenmeyer)', X.tube, X.erlen, bigErlen],
  ['Reagenzglas · Rundkolben · gross', 'Klein, mittel, gross (rund)', X.tube, X.roundFl, bigRound],
  ['Mit Blasen', 'Rundkolben brodelnd', X.tube, X.bubbly, (c, l) => { bigRound(c, l); c.px(10, 11, 'face', 4); c.px(14, 9, 'face', 4); c.px(12, 7, 'face', 4); }],
  ['Hohe Flaschen', 'Schlanke Flaschen', X.tube, X.tallFl, (c, l) => { c.shape(rect(9.6, 2, 14.4, 7), 'ice', 'diag'); c.shape(rect(6, 7, 18, 22), 'ice', 'diag'); c.shape(rect(7.4, 12, 16.6, 21), l, 'vert'); cork(c, 9.2, 14.8, 0.4); }],
  ['Rund mit Goldhals', 'Goldener Ring am Hals', (c, l) => { X.tube(c, l); c.shape(rect(9, 3, 15, 4.4), 'gold', 'flat'); }, (c, l) => { X.roundFl(c, l); c.shape(rect(9.6, 7.4, 14.4, 8.8), 'gold', 'flat'); }, (c, l) => { bigRound(c, l); c.shape(rect(9.2, 6.6, 14.8, 8), 'gold', 'flat'); }],
];
const COLS = [['red', 'Heilung'], ['bolt', 'AP']];
function potionArt(set) { // heal red, AP yellow; 3 sizes
  return COLS.map(([l]) => [0, 1, 2].map((sz) => { const c = cv(); [set[2], set[3], set[4]][sz](c, l); return `<img class="px xs" src="${uri(c.render())}" alt="" width="36" height="36">`; }).join('')).join('');
}

const mk = (draw, ms, xs) => (ms && ms.length ? ms : [null]).map((m) => { const c = cv(); draw(c, m); return `<img class="px ${xs ? 'xs' : 'sm'}" src="${uri(c.render())}" alt="" width="56" height="56">`; }).join('');
const card = (j, art, label, desc) => `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${art}</span><b>${esc(label)}</b><small>${esc(desc)}</small></button>`;
function section(r) {
  const nowImgs = r.now.map((k) => `<figure><img class="px" src="${cur(k)}" alt="${k}" width="72" height="72"><figcaption>${k}</figcaption></figure>`).join('');
  const cards = r.html ? r.html : r.cards.map(([label, desc, draw], j) => card(j, mk(draw, r.ms, r.xs), label, desc)).join('');
  return `<section class="concept" data-name="${esc(r.name)}" data-keys="${r.keys.replace(/, /g, ' ')}"><div class="info"><h3>${esc(r.name)}</h3><p class="want">${esc(r.want)}</p></div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs">${nowImgs}</div></div><div class="cards">${cards}</div></div></section>`;
}

// confirm: the picks with the user's changes applied
const confirmRows = [
  { name: 'Chat (rund, Gold)', keys: 'chat', want: 'Deine Wahl B (rund), jetzt in Gold. Die Punkte sind dunkel und bleiben lesbar.', now: ['chat'], cards: [['Rund · Gold', 'Dunkle Punkte', chatG], ['Rund · helles Gold', 'Mit Glanz', chatG2], ['Rund · grosse Punkte', 'Punkte besser lesbar', chatG3]] },
  { name: 'Flagge (Tuch weiss, Stange Gold)', keys: 'flag', want: 'Nur das Tuch ist weiss, die Stange ist golden. Deine Wahl A war der Wimpel.', now: ['flag'], cards: [['Wimpel', 'Dreieck (wie A)', flagA], ['Wehende Fahne', 'Mit Welle', flagB], ['Schwalbenschwanz', 'Zweizipflig', flagC], ['Rechteck', 'Einfaches Tuch', flagD], ['Wappenfahne', 'Unten spitz', flagE]] },
  { name: 'Rucksack (Gold, gross, ohne Griff)', keys: 'backpack', want: 'Deine Wahl D (Satteltasche), in Gold, grösser und ohne Griff oben.', now: ['backpack'], cards: [['Mit Schnalle', 'Eine Schnalle', satchel(1)], ['Zwei Schnallen', 'Links und rechts', satchel(2)], ['Mit Rundklappe', 'Knopf', satchel(3)], ['Mit Gurt', 'Schräger Riemen', satchel(4)], ['Mit Naht', 'Unterer Rand', satchel(0)]] },
  { name: 'Tränke (Reagenzglas klein, Kolben mittel und gross)', keys: 'alembic, testtube', want: 'Kleine Tränke sind Reagenzgläser, mittlere und grosse Kolben. Heilung ist rot, AP gelb, weitere Farben folgen nach Inhalt. Du hattest den Erlenmeyer-Kolben gewählt, schriebst aber Rundkolben. Darum beide Formen. Jede Karte zeigt klein, mittel, gross für Heilung (rot) und AP (gelb).', now: ['alembic', 'testtube'], html: SETS.map((s, j) => card(j, potionArt(s), s[0], s[1])).join('') },
];
// new ideas for the rows that were not picked
const newRows = [
  { cat: 'Menschen', name: 'Person (neue Ideen)', keys: 'person, personAdd', want: 'Nichts aus der letzten Runde hat gepasst. Neue Ideen. Jede Karte zeigt die Person und rechts die Person mit Plus.', now: ['person', 'personAdd'], ms: ['p', 'add'], cards: [
    ['Symbol · Gold', 'Kopf und Schultern, flach', gold(glyph())], ['Bürger mit Kappe', 'Rote Kappe, Feder', pa(burgher)], ['Spielfigur', 'Wie eine Brettspielfigur', pa(pawn())], ['Profil', 'Kopf von der Seite', pa(profile)], ['Ritter', 'Helm mit Visier', pa(knight)]] },
  { cat: 'Menschen', name: 'Gruppe (neue Ideen)', keys: 'groups', want: 'Neue Ideen für die Gruppe.', now: ['groups'], cards: [
    ['Drei Symbole · Gold', 'Flach, drei Personen', G(gGlyph, LIGHT1)], ['Drei Spielfiguren', 'Bunt', gPawns], ['Drei Bürger', 'Mit Kappen', gBurgher], ['Zwei · Gold', 'Paar', G(gPair, LIGHT1)], ['Runde', 'Drei um einen Ring', gCircle]] },
  { cat: 'Menschen', name: 'Arbeiter mit Helm', keys: 'worker', want: 'Deine Wahl E (nur der Helm) ist übernommen.', now: ['worker'], cards: [['Nur der Helm', 'Gelber Schutzhelm (E)', X.helm5], ['Helm · Gold', 'Dasselbe in Gold', G(X.helm5, LIGHT1)]] },
  { cat: 'Orte & Dinge', name: 'Werkzeugset (neue Ideen)', keys: 'tools', want: 'Schmiedehammer und Schraubenschlüssel in neuen Anordnungen. Nichts aus der letzten Runde hat gepasst.', now: ['tools'], cards: [
    ['Gekreuzt gross · Gold', 'Grosse Köpfe', G(toolsBig, LIGHT1)], ['Werkzeugkiste', 'Rot, Werkzeuge ragen raus', toolbox], ['Parallel', 'Nebeneinander schräg', toolsParallel], ['Vor Zahnrad', 'Gekreuzt vor Zahnrad', toolsGear], ['Werkzeuggürtel', 'Mit Hammer und Schlüssel', toolsBelt]] },
  { cat: 'Bedienelemente', name: 'Auge aus (UI, Gold, neue Ideen)', keys: 'eyeOff', want: 'Das durchgestrichene Auge als goldenes UI-Icon. Nichts aus der letzten Runde hat gepasst: grösser, mit klarerem Strich.', now: ['eyeOff'], cards: [
    ['Gross, Strich', 'Dicker Strich', G(eyeGold('iron'), [0.15, 0.45, 0.75])], ['Nur Umriss', 'Gold, Strich ausgespart', G(eyeOutline, [0.15, 0.45, 0.75])], ['Geschlossenes Lid', 'Wimpern, Strich', G(eyeLid, [0.15, 0.45, 0.75])], ['Auf Plättchen', 'Quadratischer Knopf', G(eyeSquare, [0.15, 0.45, 0.75])], ['Mit Kreuz', 'X über der Pupille', G(eyeX, [0.15, 0.45, 0.75])]] },
  { cat: 'Kampf & Zustände', name: 'Blind (Effekt, neue Ideen)', keys: 'eye', want: 'Das Auge für den Blind-Effekt, weiss und farbig. Nichts aus der letzten Runde hat gepasst.', now: ['eye'], cards: [
    ['Milchiges Auge', 'Graue Pupille, roter Strich', milky], ['Augenbinde', 'Dunkle Binde über dem Auge', blindfold], ['Schwarze Pupille', 'Grosse dunkle Pupille', darkEye], ['Weiss, blaue Iris', 'Roter Strich', eyeOpen('face', 'blue', 'red')], ['Im roten Ring', 'Verbotsring', eyeBanned('red', 'face')]] },
];

module.exports = { confirmRows, newRows, SETS, chatG, G };
if (require.main === module) {
// ---------- page ----------
const r2 = fs.readFileSync(process.argv[2], 'utf8');
let carried = r2.slice(r2.indexOf('</ul>', r2.indexOf('class="dec"')) + 5, r2.indexOf('<footer>'));
carried = carried.replace(/<section class="concept" data-name="Auge durchgestrichen"[\s\S]*?<\/section>/, '');
const dec = [
  ['Arbeiter', 'E: nur der Helm', X.helm5], ['Stern', 'A (weniger Dunkel)', G(design('star', 1), X.LIGHT1)], ['Plus, Minus, Schliessen', 'A (weniger Dunkel)', (c) => { X.E && 0; }],
  ['Buch', 'B: aufgeklappt von vorn, Gold', G(X.book2, LIGHT1)], ['Kreislauf und Neu laden', 'B: sehr dicke Köpfe', (c) => X.cyc(3.4, 4.2)(c, 'cycle')],
];
const decHtml = dec.filter((d) => d[0] !== 'Plus, Minus, Schliessen').map(([n, t, fn]) => { const c = cv(); fn(c); return `<li><img class="px sm" src="${uri(c.render())}" width="56" height="56" alt="${n}"><span><b>${esc(n)}:</b> ${esc(t)}</span></li>`; }).join('')
  + '<li class="txt"><span><b>Plus, Minus, Schliessen:</b> A (Gold, weniger Dunkel).</span></li><li class="txt"><span><b>Weiterhin gültig:</b> alle Streichungen und Zuordnungen aus den letzten Runden (Gras = Haus, Ball = Netz, Aufgabenliste = Klemmbrett, Zahnrad = Einstellungen, Bank = zivile Gebäude, Haus in Gold für Unterkünfte).</span></li>';
const cats = [];
let last = '';
const newHtml = newRows.map((r) => (r.cat !== last ? (last = r.cat, `<h2>${esc(r.cat)}</h2>`) : '') + section(r)).join('');
let html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8');
const count = (carried.match(/class="concept"/g) || []).length;
html = html.replace('<title>Icons Ära 1</title>', '<title>Icons Ära 1, Runde 4</title>')
  .replace('<h1>Icons Ära 1</h1>', '<h1>Icons Ära 1, Runde 4</h1>')
  .replace(/<p class="lead">[\s\S]*?<\/p>/, '<p class="lead">Alles, was noch offen ist, in einer Liste. Oben deine Änderungen zur Bestätigung, dann neue Ideen für alles, was dir nicht gepasst hat, unten die offenen Punkte aus Runde 2 (unverändert).</p>')
  .replace(/<div class="stats">[\s\S]*?<\/div>/, `<div class="stats"><span><b>${confirmRows.length}</b> zur Bestätigung</span><span><b>${newRows.length}</b> neue Ideen</span><span><b>${count}</b> offen aus Runde 2</span></div>`)
  .replace('{{BODY}}', `<h2>Übernommen</h2><ul class="dec">${decHtml}</ul><h2>Deine Änderungen, bitte bestätigen</h2>${confirmRows.map(section).join('')}${newHtml}<h2>Noch offen aus Runde 2</h2>${carried}`)
  .replace(/<footer>[\s\S]*?<\/footer>/, '<footer><p>Gold-Varianten sind das gezeichnete Motiv in Gold umgefärbt, mit wenig Dunkel.</p></footer>')
  .replace('</style>', '.px.xs{width:36px;height:36px}.want{margin:.5rem 0 0;max-width:62ch}.dec{list-style:none;margin:0;padding:0;display:grid;gap:.5rem}.dec li{display:flex;align-items:center;gap:.8rem}.dec li:not(.txt) .px{background:var(--ground);border-radius:4px;padding:.2rem}\n</style>');
fs.writeFileSync(process.argv[3], html);
console.error('confirm', confirmRows.length, 'new', newRows.length, 'carried', count);


}
