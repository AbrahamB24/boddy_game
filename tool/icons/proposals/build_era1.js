// node build_era1.js <usage.json> <out.html>
// Era-1 icon overview: every icon the game uses today (Era 2+ resource icons left out), what it means,
// where it appears, the shipped picture, and 5 alternative drawings from the proposal engine.
const fs = require('fs'), path = require('path');
const { cv, R } = require('./engine.js');
const FILES = ['resources', 'combat', 'status', 'places', 'things', 'tools', 'more1', 'life', 'more2', 'ui', 'era1_extra'];
const CONCEPTS = FILES.flatMap((n) => require(`./designs_${n}.js`).CONCEPTS);
const usage = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const ICON_DIR = path.resolve(__dirname, '../../../assets/images/icons');
const picks = Object.fromEntries(fs.readFileSync(path.join(__dirname, 'picks.txt'), 'utf8').trim().split(' · ').map((s) => { const m = s.match(/^(.*): Nr\. (\d+)$/); return [m[1], +m[2]]; }));

// Era 2 and later: resources, supplies and building elements. Not part of this overview.
const ERA2PLUS = new Set('meat wine chili salt coffee tea flower clay lime sand coal gem crystalBlue crystalCyan brick nut frame saw'.split(' '));

const SCREEN = {
  creature_detail_screen: 'Monsterseite', enemy_card: 'Gegnerkarte', trading_card: 'Monsterkarte', chat_pane: 'Chat', friends_pane: 'Freunde',
  visit_city_screen: 'Stadtbesuch', battle_screen: 'Kampf', collection_screen: 'Monster-Sammlung', ability_effects: 'Fähigkeits-Texte', status_effects: 'Status-Texte',
  building_definitions: 'Gebäude-Kosten & -Texte', stars_overview: 'Sterne-Übersicht', game_events: 'Glocke / Ereignisse', creature_enums: 'Typ-/Seltenheits-Anzeige',
  breeding_screen: 'Zucht', creature_family: 'Monster-Familie', ui_art: 'Hauptleiste (HUD)', building_upgrade_sheet: 'Gebäude-Upgrade', capture_encounter_screen: 'Fangbegegnung',
  workshop_role_effects: 'Arbeitsposten', egg_card: 'Eier-Karte', egg_detail_screen: 'Ei-Details', egg_details: 'Ei-Details', versus_kit: 'Kampf-Gegenüberstellung', creature_power: 'Kraft-Anzeige',
  notification_button: 'Glocken-Knopf', profile_screen: 'Profil', ranking_pane: 'Rangliste', work_overview: 'Arbeitsübersicht', building_detail_dialog: 'Gebäude-Dialog',
  combat_engine: 'Kampf-Meldungen', settlement_screen: 'Hauptbildschirm', overworld_screen: 'Weltkarte', expedition_launch_sheet: 'Expeditions-Start', expeditions_screen: 'Expeditionen',
  area: 'Gebiets-Texte', crafting_screen: 'Handwerk', item_definitions: 'Items (Tasche, Markt)', resource_icons: 'Ressourcen-Leiste', resource_model: 'Ressourcen-Texte',
  battle_rewards: 'Kampfbelohnung', game_tuning: 'Spiel-Texte', goods_definitions: 'Waren-Texte', quick_pad: 'Schnellleiste', teams_screen: 'Teams',
  slot_kit: 'Team-Plätze', cream_kit: 'Menü-Bausteine', assign_workers_screen: 'Arbeiter zuweisen', auth_screens: 'Anmeldung', energy_screen: 'Energie-Seite',
  settlement_map: 'Siedlungskarte', building_carousel: 'Bau-Menü', building_preview_dialog: 'Gebäude-Vorschau', intro_flow: 'Tutorial', market_screen: 'Markt',
  hatchery_screen: 'Brutstätte', healing_hut_screen: 'Heilhütte', healing_cost: 'Heilkosten', daily_tasks: 'Tagesaufgaben', guild_quests: 'Gilden-Aufträge', bag_screen: 'Tasche',
  caravan_picker_screen: 'Karawane', work_screen: 'Arbeit', picker_stage: 'Monster-Auswahl', battle_prep_screen: 'Kampfvorbereitung', filter_pills: 'Filter-Leiste', egg_picker_screen: 'Ei-Auswahl',
  gene_bar_toggle: 'Gen-Balken-Schalter', overworld_focus: 'Weltkarte (Fokus)', overworld_layout: 'Weltkarte', parchment_page: 'Menü-Seiten', app_back_button: 'Zurück-Knopf',
  phone_frame: 'Web-Rahmen', pvp_pane: 'PvP', pvp_service: 'PvP', bestiary_screen: 'Bestiarium', lair_screen: 'Monster-Lager', capture_bait_picker: 'Köder-Auswahl',
  capture_bar_screen: 'Fang-Balken', building_icon: 'Gebäudebild-Platzhalter', building_life: 'Gebäude-Zustände', building_model: 'Gebäude-Daten', building_art: 'Gebäudebilder',
  building_effects: 'Gebäude-Effekttexte', gather_defs: 'Sammel-Texte', settlement_controller: 'Meldungen', settlement_service: 'Meldungen', game_engine: 'Meldungen',
  expedition: 'Expeditions-Texte', expedition_economy: 'Expeditions-Texte', gold_economy: 'Gold-Texte', breeding_cost: 'Zucht-Kosten', creatures_controller: 'Meldungen',
  breeding_job: 'Zucht-Auftrag', building_art_box: 'Gebäudebild-Rahmen', expedition_targets: 'Expeditionsziele', resource_detail_screen: 'Ressourcen-Details',
  social_screen: 'Soziales', trade_center: 'Handelszentrum', strategy_theme: 'Zurück/Weiter', terrain_layer: 'Karte', creature_backdrop: 'Monster-Hintergrund', intro: 'Tutorial', ability_def: 'Fähigkeits-Daten',
};
const DEV = /^(dev_|.*_form$|effects_editor|path_|species_balance|xp_balance|stat_budget|game_tuning|gold_economy|expedition_economy|species_def|dev)/;
const labelFiles = (files) => {
  const live = [], dev = [];
  for (const [f, n] of Object.entries(files).sort((a, b) => b[1] - a[1])) (DEV.test(f) ? dev : live).push(SCREEN[f] || f);
  const uniq = (a) => [...new Set(a)];
  let t = uniq(live).slice(0, 6).join(', ');
  const d = uniq(dev);
  if (d.length && !t) t = 'nur Dev-Modus';
  else if (d.length) t += ' (+ Dev-Modus)';
  return t || '—';
};

// key: [Name, was es verdeutlichen soll]
const M = {
  wood: ['Holz', 'Basis-Rohstoff Holz, gesammelt in Holzfäller-Lagern'], stone: ['Stein', 'Basis-Rohstoff Stein, gebrochen im Steinbruch'],
  coin: ['Gold / Münze', 'Währung: Gold zum Kaufen, Handeln, Heilen'], fish: ['Fisch', 'Versorgungsgut der Ära 1, wird bei Heilung, Zucht, Expeditionen verbraucht'],
  pickaxe: ['Spitzhacke', 'Bergbau / Expedition als Arbeit; auch Rohstoff-Sammeln'], axe: ['Axt', 'Status «Exposed» (Verteidigung gesenkt): der Treffer spaltet die Rüstung'],
  hammer: ['Hammer', 'Bauen und Handwerk'], tools: ['Werkzeugset', 'Werkstatt / allgemeines Handwerk / Konfiguration'],
  sword: ['Schwert', 'Nahkampf, Herausforderung (Duell)'], swords: ['Gekreuzte Schwerter', 'Kampf, Angriff, Kampfwert'],
  shield: ['Schild', 'Verteidigung, Rüstung, Militär-Kategorie'], heart: ['Herz', 'Leben / HP, Zuneigung'],
  heartPink: ['Herz (rosa)', 'Wiederbelebung (Revive Charm)'], heartGreen: ['Herz (grün)', 'Heilung / Regeneration als Effekt'],
  bolt: ['Blitz', 'Energie, Kraft, Tempo; Typ Blitz; Lähmung'], flame: ['Flamme', 'Typ Feuer, Brennen, Feuer-Effekte'],
  drop: ['Tropfen', 'Typ Wasser, Durchnässt'], blood: ['Blut', 'Lebensraub (Lifesteal)'], skull: ['Totenkopf', 'K.O., besiegt'], skullBones: ['Totenkopf mit Knochen', 'Gift'],
  boom: ['Explosion', 'Rückstoß (Recoil), Wucht'], anger: ['Wut', 'Wut (Rage)-Effekt'], dizzy: ['Schwindel', 'Verwirrung (Confusion)'], zzz: ['Schlaf', 'Schlaf / erschöpft / Angriff gesenkt'],
  snow: ['Schneeflocke', 'Frost'], wind: ['Wind', 'Flucht, Tempo, Windstoß'], target: ['Ziel', 'Zielen / Ziel erreicht (Tagesaufgaben, Bau-Effekte)'], warning: ['Warnung', 'Achtung, Nebenwirkung (Self-cost)'],
  banned: ['Verboten', 'Nicht möglich / gesperrt'], faceFear: ['Gesicht Angst', 'Furcht (Fear)'], faceSleep: ['Gesicht schlafend', 'Schlaf (Sleep)'], faceCold: ['Gesicht frierend', 'Gefrieren (Freeze)'],
  eye: ['Auge', 'Blind (Blindness) / Sicht'], eyeOff: ['Auge durchgestrichen', 'Verborgen / ausgeblendet'], moai: ['Moai', 'Versteinerung (Petrify)'], snail: ['Schnecke', 'Verlangsamung (Slow)'],
  rewind: ['Zurückspulen', 'Rückschritt (Regression)'], sparkles: ['Funken', 'Blendung (Dazzled), Magie, besondere Belohnung'], trap: ['Falle', 'Fangen, Jagd, Expeditionsfallen'],
  crown: ['Krone', 'Boss, Anführer, Legendär'], star: ['Stern', 'Sterne (Rang, Seltenheit), Level-Up'], starO: ['Stern-Umriss', 'Noch nicht erreichter Stern'],
  bandage: ['Verband', 'Heilen, Heilhütte, Heilkosten'], stethoscope: ['Stethoskop', 'Heil-Arbeitsposten'], syringe: ['Spritze', 'Medizin-Item'], microscope: ['Mikroskop', 'Forschung'],
  dna: ['DNA', 'Gene, Evolution, Zucht-Werte'], alembic: ['Destillierkolben', 'Handwerk / Alchemie'], testtube: ['Reagenzglas', 'Tränke, Items'], compass: ['Kompass', 'Expedition, Erkundung'],
  cycle: ['Kreislauf', 'Wiederholen / Runde / Handel-Tausch'], crane: ['Baukran', 'Bauen / Bau-Arbeitsposten'], factory: ['Fabrik', 'Produktion (Energie-Seite)'], castle: ['Burg', 'Hauptgebäude, Gebäude-Bilder, Anmeldung'],
  tent: ['Zelt', 'Lager, Gebäude fertig (Glocke)'], worker: ['Arbeiter', 'Arbeiter / Bauarbeiter'], trash: ['Mülleimer', 'Löschen, Zurücknehmen'], sprout: ['Setzling', 'Typ Pflanze, Regeneration'],
  herb: ['Kraut', 'Reinigung / Kräuter (aktuell ungenutzt)'], beaver: ['Biber', 'Biber-Monster in Texten / Gebiet'], gi: ['Kampfanzug', 'Training'], cart: ['Karren', 'Handel, Paket 500, Markt'],
  exchange: ['Tauschen', 'Handel-Arbeitsposten'], check: ['Haken', 'Bestätigt / erledigt'], arrowUp: ['Pfeil hoch', 'Steigerung, Evolution möglich'], play: ['Wiedergabe', 'Fang-Expedition starten (Play-Knopf), Fang-Balken rechts'],
  playBack: ['Wiedergabe zurück', 'Zurück im Fang-Balken'], forward: ['Vorspulen', 'Überspringen / Beschleunigen'], pause: ['Pause', 'Pausiert (Gebäude, Karte, Arbeit)'], chartBars: ['Balkendiagramm', 'Werte / Statistik'],
  ice: ['Eis', 'Typ Eis'], moon: ['Mond', 'Typ Schatten'], sun: ['Sonne', 'Typ Licht, Tageszeit'], wave: ['Welle', 'Wasser-Hintergrund der Monster'], horse: ['Pferd', 'Expedition / Reittier'], camel: ['Kamel', 'Karawane'],
  fox: ['Fuchs', 'Fuchs-Monster / Gebiet'], basket: ['Korb', 'Paket 10'], goal: ['Tor', 'Fang-Ziel / Gilden-Ziel'], candle: ['Kerze', 'Furcht-Heilmittel (Item)'], battery: ['Batterie', 'Lähmungs-Heilmittel (Item)'],
  shades: ['Sonnenbrille', 'Blendungs-Heilmittel (Item)'], sponge: ['Schwamm', 'Durchnässt-Heilmittel (Item)'], wand: ['Zauberstab', 'Heil-Item (Full Restore)'], train: ['Zug', 'Paket 10 000 (passt nicht zur Ära)'],
  truck: ['Lastwagen', 'Paket 5 000 (passt nicht zur Ära)'], truckSmall: ['Kleiner Wagen', 'Paket 1 000'], gradcap: ['Doktorhut', 'Forschung (aktuell ungenutzt)'], tasks: ['Aufgabenliste', 'Tagesaufgaben'],
  stopwatch: ['Stoppuhr', 'Zeit bis Fertig (Brüten, Heilen, Bauen)'], chick: ['Küken', 'Schlüpfen'], derelict: ['Ruine', 'Lager voll / verfallen (Arbeitsposten Lagerraum)'], party: ['Konfetti', 'Sieg / Fang geschafft'],
  gift: ['Geschenk', 'Belohnung, Tagesgeschenk'], boot: ['Stiefel', 'Reisezeit (Expedition), Karawane'], shoe: ['Schuh', 'Schritte (Energie, Tagesaufgabe)'], dumbbell: ['Hantel', 'Training / Stärke'],
  clipboard: ['Klemmbrett', 'Liste / Auftrag'],
  scroll: ['Reiter «Allgemein»', 'Allgemeine Infos eines Monsters'], statBars: ['Reiter «Werte»', 'Kampf- und Arbeitswerte'], sparkle: ['Reiter «Fähigkeiten»', 'Fähigkeiten / Magie'],
  male: ['Männlich', 'Geschlecht männlich'], female: ['Weiblich', 'Geschlecht weiblich'],
  paw: ['Pfote', 'Monster, Fang, Tierwelt, Monster-Reiter'], house: ['Haus', 'Siedlung / Wohnen / Startseite'], egg: ['Ei', 'Zucht, Eier, Brutstätte'], bell: ['Glocke', 'Benachrichtigungen'],
  trophy: ['Pokal', 'Rangliste, Sieg'], medal: ['Medaille', 'Belohnung / Rang im Kampf und auf der Weltkarte'], backpack: ['Rucksack', 'Tasche, Expedition'], crate: ['Kiste', 'Lager, Pakete, Gebäude-Lager'],
  person: ['Person', 'Spieler / Profil / Schritte'], groups: ['Gruppe', 'Bevölkerung, Team, Freunde'], personAdd: ['Person hinzufügen', 'Freund hinzufügen'], lock: ['Schloss', 'Gesperrt'],
  flag: ['Flagge', 'Aufgeben / Kapitulieren im Kampf'], hourglass: ['Sanduhr', 'Wartet / läuft'], clock: ['Uhr', 'Zeit, Dauer'], bank: ['Bank', 'Sparen, Verteilung von Gold, Belohnung'],
  gear: ['Zahnrad', 'Arbeiter / Betrieb im Bau-Menü'], tree: ['Baum', 'Kategorie Produktion (Wald)'], grass: ['Gras', 'Kategorie Habitate'], balance: ['Waage', 'Balance (nur Dev-Modus)'],
  chat: ['Sprechblase', 'Chat'], medical: ['Heilkreuz', 'Heilen'], bookmark: ['Lesezeichen', 'Merken (Markt)'], road: ['Straße', 'Straße bauen'], roadOff: ['Straße entfernen', 'Straße abreißen'],
  map: ['Karte', 'Weltkarte, Gebiete'], book: ['Buch', 'Bestiarium'], globe: ['Globus', 'Weltkarte / Erkunden'], ball: ['Fangball', 'Fangen'], tag: ['Preisschild', 'Gratis-Schild an Plätzen'],
  scroll_: [], chart: ['Diagramm', 'Statistik'], grid: ['Raster', 'Kachel-Ansicht'], hex: ['Sechseck', 'Spezial-Kategorie / Marker im Kampf'], move: ['Verschieben', 'Gebäude verschieben (Umbaumodus)'],
  door: ['Tür', 'Abmelden / Verlassen'], box: ['Kästchen leer', 'Auswahlfeld'], boxOn: ['Kästchen an', 'Auswahlfeld aktiv'], ring: ['Ring', 'Unerfüllte Bedingung'],
  vibration: ['Vibration', 'Einstellung Vibration'], volume: ['Lautstärke', 'Einstellung Ton'], wifiOff: ['Keine Verbindung', 'Offline'],
  plus: ['Plus', 'Hinzufügen, mehr'], minus: ['Minus', 'Entfernen, weniger'], x: ['Schließen', 'Dialog schließen, Abbrechen'], left: ['Winkel links', 'Zurück, vorherige Seite'],
  right: ['Winkel rechts', 'Weiter, öffnen'], up: ['Winkel hoch', 'Einklappen'], down: ['Winkel runter', 'Aufklappen'], arrowLeft: ['Pfeil links', 'Zurück'], arrowRight: ['Pfeil rechts', 'Weiter'],
  arrowDown: ['Pfeil runter', 'Menü / Auswahl öffnen'], caretDown: ['Dreieck runter', 'Dropdown'], caretUp: ['Dreieck hoch', 'Dropdown offen'], checkCircle: ['Haken im Kreis', 'Auswahl bestätigt / Bedingung erfüllt'],
  search: ['Suche', 'Suchen'], sort: ['Sortieren', 'Sortier-Menü'], filter: ['Filter', 'Filter-Menü'], swapH: ['Tauschen', 'Monster tauschen'], refresh: ['Neu laden', 'Zurücksetzen, neu laden'],
  info: ['Info', 'Hinweise'], help: ['Hilfe', 'Hilfe'], error: ['Fehler', 'Fehlermeldung'], question: ['Fragezeichen', 'Unbekannt (Tasche)'], pencil: ['Stift', 'Bearbeiten'],
  picture: ['Bild', 'Bild fehlt (Platzhalter)'],
};
// Where the shipped icon is shown as a result of the code path, not of a grep hit.
const EXTRA_USE = {
  flame: 'Typ Feuer', drop: 'Typ Wasser', sprout: 'Typ Pflanze', bolt: 'Typ Blitz', ice: 'Typ Eis', sun: 'Typ Licht', moon: 'Typ Schatten',
};
const AMBIG = new Set('target goal tag check eye play pause ball ring box grid hex move info error help left right up down search sort filter plus minus x door picture chart wave sun moon ice horse fox camel candle'.split(' '));

const cats = [
  ['Rohstoffe & Währung', 'wood stone coin fish'],
  ['Kampf & Zustände', 'sword swords shield heart heartPink heartGreen bolt flame drop blood skull skullBones boom anger dizzy zzz snow wind target warning banned faceFear faceSleep faceCold eye moai snail rewind sparkles trap axe pickaxe ball crown'],
  ['Typen & Natur', 'sprout ice sun moon wave tree grass herb'],
  ['Monster, Zucht & Tiere', 'paw egg chick dna scroll statBars sparkle male female beaver fox horse camel'],
  ['Spieler & Soziales', 'person groups personAdd worker gi chat flag trophy medal star starO bell'],
  ['Gebäude, Karte & Orte', 'house castle tent factory bank derelict road roadOff map globe compass crate backpack cart lock gear crane tree hex move door'],
  ['Handwerk, Heilung & Items', 'hammer tools alembic testtube syringe bandage stethoscope microscope medical clipboard dumbbell sponge wand candle battery shades basket gift train truck truckSmall'],
  ['Zeit, Aufgaben & Reisen', 'clock hourglass stopwatch tasks book bookmark tag balance exchange cycle boot shoe goal party cart pause play playBack forward bolt'],
  ['Bedienelemente', 'plus minus x left right up down arrowLeft arrowRight arrowUp arrowDown caretDown caretUp check checkCircle search sort filter swapH refresh info help error question eyeOff pencil picture chart chartBars grid box boxOn ring vibration volume wifiOff trash'],
];

// Key -> concept and the member index (for family rendering).
const conceptOf = {};
for (const k of CONCEPTS) {
  const outs = k.outs || (k.cols ? Object.entries(k.cols).map(([key, [lbl, hex]]) => [key, lbl, hex]) : [[k.key, k.name]]);
  k.outList = outs;
  for (const o of outs) if (!conceptOf[o[0]]) conceptOf[o[0]] = k;
}
const uri = (buf, mime = 'image/png') => `data:${mime};base64,${buf.toString('base64')}`;
const img = (src, alt, cls = '') => `<img class="px ${cls}" src="${src}" alt="${alt}" width="72" height="72">`;
const cur = (k) => (fs.existsSync(path.join(ICON_DIR, k + '.webp')) ? uri(fs.readFileSync(path.join(ICON_DIR, k + '.webp')), 'image/webp') : '');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');

// Which 5 of the other 9 designs to show: evenly spread so the five really differ.
// Always: one GOLD version (the shipped drawing recoloured; if none shipped, design 1) and one natural-colour
// alternative, plus three more evenly spread designs.
function pickFive(k) {
  const chosen = picks[k.name] || 1;
  const rest = k.designs.map((_, i) => i + 1).filter((i) => i !== chosen);
  const normal = rest[0];
  const others = rest.slice(1);
  const three = others.length <= 3 ? others : [0, 1, 2].map((j) => others[Math.round((j * (others.length - 1)) / 2)]);
  return [{ i: chosen, gold: true }, { i: normal }, ...three.map((i) => ({ i }))];
}
// Recolour a drawn icon to the gold ramp, keeping its light/shade structure (by luminance rank).
function goldify(c) {
  const lum = (rgb) => 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2];
  const cells = [];
  for (const row of c.p) for (const cell of row) if (cell) cells.push(cell);
  const ls = cells.map((cl) => lum(cl[0][cl[1]])).sort((x, y) => x - y);
  if (!ls.length) return c;
  const q = (v) => { const r = ls.filter((x) => x < v).length / ls.length; return r < 0.2 ? 1 : r < 0.5 ? 2 : r < 0.8 ? 3 : 4; };
  const tone = cells.map((cl) => q(lum(cl[0][cl[1]])));
  cells.forEach((cl, n) => { cl[0] = R.gold; cl[1] = tone[n]; });
  return c;
}

const assigned = new Set();
let total = 0, concepts = 0;
const sections = [];
for (const [catName, list] of cats) {
  const keys = list.split(' ').filter((k) => usage[k] && usage[k].tot > 0 && !ERA2PLUS.has(k) && !assigned.has(k));
  const byConcept = new Map();
  for (const key of keys) {
    const k = conceptOf[key] || (['train', 'truck', 'truckSmall'].includes(key) ? conceptOf.cart : null);
    if (!k) { console.error('NO CONCEPT', key); continue; }
    if (!byConcept.has(k)) byConcept.set(k, []);
    byConcept.get(k).push(key); assigned.add(key);
  }
  const rows = [];
  for (const [k, ks] of byConcept) {
    concepts++; total += ks.length;
    const outs = k.outList;
    const isVehicle = ks.some((x) => ['train', 'truck', 'truckSmall'].includes(x)) && k.key === 'cart';
    // members to render per card = every member of the concept that is in use (keeps families aligned)
    const memberOuts = outs.filter((o) => usage[o[0]] && !ERA2PLUS.has(o[0]) && cur(o[0]) && assigned.has(o[0]));
    const showOuts = memberOuts.length ? memberOuts : outs.slice(0, 1);
    const chosen = picks[k.name];
    const five = pickFive(k);
    const nowImgs = showOuts.map((o) => `<figure>${img(cur(o[0]), o[0])}<figcaption>${o[0]}</figcaption></figure>`).join('');
    const cards = five.map(({ i, gold }, j) => {
      const fn = k.designs[i - 1][2];
      const imgs = showOuts.map(([ok, cn, hex, pre, post]) => { const c = cv(); if (pre) pre(c); fn(c, hex); if (post) post(c); if (gold) goldify(c); return img(uri(c.render()), cn, 'sm'); }).join('');
      return `<button type="button" class="card" data-v="${'ABCDE'[j]}" aria-pressed="false"><span class="no">${'ABCDE'[j]}</span><span class="art">${imgs}</span><b>${esc(k.designs[i - 1][0])}${gold ? ' · Gold' : j === 1 ? ' · farbig' : ''}</b><small>${esc(k.designs[i - 1][1])}</small></button>`;
    }).join('');
    const facts = ks.map((key) => {
      const [nm, mean] = M[key] || [key, '—'];
      const u = usage[key];
      const where = (EXTRA_USE[key] ? EXTRA_USE[key] + (u.tot ? ', ' : '') : '') + labelFiles(u.files);
      return `<li><b>${esc(nm)}</b> <code>${key}</code><span class="mean">${esc(mean)}</span><span class="where">Benutzt in: ${esc(where)}</span></li>`;
    }).join('');
    const note = isVehicle ? '<p class="note">Zug, Lastwagen und kleiner Wagen teilen sich diesen Karren-Entwurf. Alle drei sind heute moderne Fahrzeuge, die nicht zum Mittelalter passen (Vorschlag: Handkarren, Pferdewagen, Schiff).</p>' : '';
    rows.push(`<section class="concept" data-name="${esc(k.name)}" data-keys="${ks.join(' ')}"><div class="info"><h3>${esc(k.name)}</h3><ul>${facts}</ul>${note}</div><div class="vars"><div class="now"><button type="button" class="keep" data-v="bleibt" aria-pressed="false">Bisher behalten</button><span>Bisher im Spiel</span><div class="nowimgs">${nowImgs}</div></div><div class="cards">${cards}</div></div></section>`);
  }
  if (rows.length) sections.push(`<h2>${catName}</h2>${rows.join('')}`);
}
const leftover = Object.keys(usage).filter((k) => usage[k].tot > 0 && !ERA2PLUS.has(k) && !assigned.has(k));
console.error('NOT PLACED', leftover.join(' '));
const unused = Object.keys(usage).filter((k) => usage[k].tot === 0);
console.error('UNUSED', unused.join(' '));

const html = fs.readFileSync(path.join(__dirname, 'era1_template.html'), 'utf8')
  .replace('{{TOTAL}}', total).replace('{{CONCEPTS}}', concepts).replace('{{BODY}}', sections.join(''))
  .replace('{{EXCL}}', [...ERA2PLUS].join(', ')).replace('{{UNUSED}}', unused.join(', '));
fs.writeFileSync(process.argv[3], html);
console.error('icons', total, 'concepts', concepts);
