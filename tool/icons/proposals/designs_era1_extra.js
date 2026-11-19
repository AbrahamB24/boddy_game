// Era-1 overview: the five icons that had no proposal concept yet (creature-detail tabs + gender marks).
// 5 designs each, drawn with the same engine as everything else.
const { ell, rect, poly, thick, minus, ring, star } = require('./engine.js');

const CONCEPTS = [
  {
    key: 'scroll', name: 'Reiter «Allgemein» (Schriftrolle)', cat: 'Extra',
    designs: [
      ['Schriftrolle', 'Pergament mit Rollen oben und unten', (c) => {
        c.shape(rect(5, 6, 18, 17), 'paper', 'diag');
        c.shape(ell(11.5, 5.5, 8, 2), 'face', 'vert'); c.shape(ell(11.5, 18, 8, 2), 'face', 'vert');
        for (const y of [9, 11.5, 14]) c.line(7, y, 16, y, 'leatherd', 2);
      }],
      ['Herz-Karte', 'Karte mit Herz (wie das bisherige ❤️)', (c) => {
        c.shape(rect(4, 3, 19, 20), 'paper', 'diag');
        c.shape(poly([[12, 17], [7, 11], [7.5, 8], [10, 7], [12, 9], [14, 7], [16.5, 8], [17, 11]]), 'red', 'orb');
      }],
      ['Aufgeschlagenes Buch', 'Zwei Seiten mit Textzeilen', (c) => {
        c.shape(poly([[3, 6], [11.5, 8], [11.5, 19], [3, 17]]), 'paper', 'diag');
        c.shape(poly([[20, 6], [11.5, 8], [11.5, 19], [20, 17]]), 'face', 'diag');
        c.line(5, 10, 9, 11, 'leatherd', 2); c.line(5, 13, 9, 14, 'leatherd', 2);
        c.line(14, 11, 18, 10, 'leatherd', 2); c.line(14, 14, 18, 13, 'leatherd', 2);
      }],
      ['Steckbrief', 'Karte mit Porträt-Kreis und Zeilen', (c) => {
        c.shape(rect(3, 4, 20, 19), 'wall', 'diag');
        c.shape(ell(8.5, 10, 2.6, 2.6), 'skin', 'orb'); c.shape(ell(8.5, 15.5, 3.4, 2), 'blue', 'vert');
        c.line(13, 8, 18, 8, 'leatherd', 2); c.line(13, 11, 18, 11, 'leatherd', 2); c.line(13, 14, 17, 14, 'leatherd', 2);
      }],
      ['Siegelbrief', 'Brief mit rotem Siegel', (c) => {
        c.shape(rect(3, 6, 20, 18), 'paper', 'diag');
        c.shape(poly([[3, 6], [11.5, 13], [20, 6]]), 'face', 'vert');
        c.shape(ell(11.5, 13, 3, 3), 'red', 'orb'); c.px(11, 12, 'red', 4);
      }],
    ],
  },
  {
    key: 'statBars', name: 'Reiter «Werte» (Balken)', cat: 'Extra',
    designs: [
      ['Drei Säulen', 'Steigende Balken', (c) => {
        c.shape(rect(4, 13, 8, 19), 'blue', 'diag'); c.shape(rect(10, 8, 14, 19), 'green', 'diag'); c.shape(rect(16, 4, 20, 19), 'orange', 'diag');
      }],
      ['Waagrechte Balken', 'Drei Werte-Leisten', (c) => {
        c.shape(rect(3, 4, 18, 7), 'red', 'vert'); c.shape(rect(3, 10, 14, 13), 'green', 'vert'); c.shape(rect(3, 16, 20, 19), 'blue', 'vert');
      }],
      ['Netz', 'Fünfeck-Werteprofil', (c) => {
        c.shape(poly([[12, 3], [20, 9], [17, 19], [7, 19], [4, 9]]), 'ice', 'orb');
        c.shape(poly([[12, 7], [16, 10], [15, 16], [9, 16], [8, 10]]), 'blue', 'orb');
      }],
      ['Balken mit Rahmen', 'Balken in Holztafel', (c) => {
        c.shape(rect(3, 3, 20, 20), 'wood', 'diag'); c.shape(rect(5, 5, 18, 18), 'paper', 'flat');
        c.shape(rect(6, 13, 9, 17), 'blue', 'vert'); c.shape(rect(10, 9, 13, 17), 'green', 'vert'); c.shape(rect(14, 6, 17, 17), 'orange', 'vert');
      }],
      ['Tacho', 'Halbkreis-Anzeige mit Zeiger', (c) => {
        c.shape(minus(ell(12, 16, 9, 9), rect(0, 17, 24, 24)), 'paper', 'vert');
        c.shape(minus(ell(12, 16, 6, 6), rect(0, 17, 24, 24)), 'blue', 'flat');
        c.line(12, 16, 17, 10, 'red', 1); c.px(12, 16, 'black', 1);
      }],
    ],
  },
  {
    key: 'sparkle', name: 'Reiter «Fähigkeiten» (Funke)', cat: 'Extra',
    designs: [
      ['Großer Funke', 'Vierzack mit kleinem Begleiter', (c) => {
        c.shape(star(10, 12, 9, 2, 4), 'gold', 'orb'); c.shape(star(18, 6, 3.5, 1, 4), 'goldl', 'flat');
      }],
      ['Sternenstoß', 'Achtzack-Burst', (c) => {
        c.shape(star(12, 12, 9, 3.5, 8), 'gold', 'orb'); c.shape(ell(12, 12, 2.2, 2.2), 'goldl', 'flat');
      }],
      ['Zauberstab', 'Stab mit Funke an der Spitze', (c) => {
        c.shape(thick(5, 19, 15, 9, 3), 'wood', 'diag'); c.shape(star(17, 7, 5, 1.4, 4), 'goldl', 'orb');
      }],
      ['Kristallkugel', 'Blaue Kugel mit Glanz', (c) => {
        c.shape(ell(12, 11, 8, 8), 'crystal', 'orb'); c.shape(rect(7, 17, 17, 20), 'wood', 'vert');
        c.px(9, 8, 'face', 4); c.px(10, 7, 'face', 4); c.px(9, 9, 'face', 4);
      }],
      ['Blitzfunke', 'Funke mit Zacken-Strahlen', (c) => {
        c.shape(star(12, 12, 6, 2.4, 4), 'purple', 'orb');
        for (const [x, y] of [[4, 4], [20, 4], [4, 20], [20, 20]]) c.px(x, y, 'pink', 3);
        c.px(12, 3, 'pink', 3); c.px(12, 21, 'pink', 3); c.px(3, 12, 'pink', 3); c.px(21, 12, 'pink', 3);
      }],
    ],
  },
  {
    key: 'gender', name: 'Geschlecht (männlich / weiblich)', cat: 'Extra',
    outs: [['male', 'männlich', '#4f9bd6'], ['female', 'weiblich', '#f07aa0']],
    designs: [
      ['Symbol', 'Mars- und Venus-Zeichen', (c, hex) => {
        const f = hex === '#f07aa0';
        c.shape(ring(11, f ? 9 : 13, 6, 3.4), hex, 'orb');
        if (f) { c.shape(rect(10, 14, 12, 20), hex, 'diag'); c.shape(rect(7, 17, 15, 19), hex, 'diag'); }
        else { c.shape(thick(15, 9, 19, 5, 2.4), hex, 'diag'); c.shape(poly([[14, 4], [20, 4], [20, 10]]), hex, 'diag'); }
      }],
      ['Runde Marke', 'Farbige Scheibe mit hellem Zeichen', (c, hex) => {
        const f = hex === '#f07aa0';
        c.shape(ell(12, 12, 9, 9), hex, 'orb');
        c.shape(ring(12, f ? 10 : 13, 4, 2.2), 'face', 'flat');
        if (f) { c.shape(rect(11, 13, 13, 18), 'face', 'flat'); c.shape(rect(9, 15, 15, 16.5), 'face', 'flat'); }
        else c.shape(thick(15, 10, 18, 7, 2), 'face', 'flat');
      }],
      ['Schild', 'Wappenschild in der Farbe', (c, hex) => {
        c.shape(poly([[4, 4], [20, 4], [20, 13], [12, 21], [4, 13]]), hex, 'diag');
        c.shape(ell(12, 11, 3.4, 3.4), 'face', 'orb');
      }],
      ['Herz / Pfeil', 'Weiblich Herz, männlich Pfeilspitze', (c, hex) => {
        const f = hex === '#f07aa0';
        if (f) c.shape((x, y) => { const u = (x - 12) / 8, v = (-(y - 12) / 8) * 1.05 + 0.15; return (u * u + v * v - 1) ** 3 - u * u * v ** 3 <= 0; }, hex, 'orb');
        else c.shape(poly([[12, 3], [20, 20], [12, 15], [4, 20]]), hex, 'diag');
      }],
      ['Kugel', 'Glänzende Kugel in der Farbe', (c, hex) => {
        c.shape(ell(12, 12, 8, 8), hex, 'orb'); c.px(9, 8, 'face', 4); c.px(10, 7, 'face', 4); c.px(9, 9, 'face', 4);
      }],
    ],
  },
];
module.exports = { CONCEPTS };
