# Aufbau-Redesign, Phase 1: Test, Analyse, Konzept

Stand 2026-12-22. Phase 1 = messen, bewerten, Konzept. **Kein Umbau, kein Commit, kein Deploy.**
Grundlage: Code (`building_definitions.dart`, `building_effects.dart`, `goods_definitions.dart`,
`game_engine.dart`, `level_curve.dart`, `dials.dart`), `building_roster.sql`, `docs/balancing.md`
§1–§14, Live-Dump vom 2026-12-16 (`docs/qa/balance/2026-12-16-aera1/live/`), die Simulatoren
der letzten Läufe und zwei neue Rechenskripte (`tool/aufbau_phase1/`).

Vorgaben des Users: 8 Ären, aber per Daten erweiterbar · Langzeit-Idle (Monate bis Jahre,
2–4 kurze Sitzungen am Tag, 1–3 Wochen je Ära) · Spass zuerst · Vorbilder Forge of Empires
und Monster-Sammler · legendäre Gebäude · leicht zu verstehen, viel Tiefe · kein Echtgeld ·
Art bleibt, Regeln/Ressourcen/Level/DB dürfen neu.

---

## 0. Kurzfazit

1. **Der Aufbau ist heute ein gut gestimmtes Ära-I-Spiel ohne Fortsetzung.** Ära I trifft das
   Tempo (Bosssieg Tag 6,8–8,5, aktiver Spieler, 26–28 min/Tag), aber danach ist nichts mehr
   baubar: Ära II steht in der Reserve, und die Stufen 11–20 der Ära-I-Gebäude kosten Timber
   Frame, für das es keinen Erzeuger mehr gibt. Für ein Spiel über Monate ist das die grösste
   Sackgasse.
2. **Monster spielen im Aufbau kaum eine Rolle.** Von zehn zivilen Stats wirken in Ära I nur
   Produktion und Lager spürbar. Bauen, Zucht und Heilen kürzen um 0,1 %. Welches Monster wo
   arbeitet, ist früh egal, später nur Klickarbeit für bis zu 20 Plätze je Gebäude.
3. **Die 80-Stufen-Kurve hat Sägezähne und tote Enden.** Mit jedem Ära-Band fallen die Kosten
   um 88 % und die Bauzeit von 11 h auf 8 min. Die letzten Stufen jedes Bandes amortisieren sich
   erst nach 55–64 Tagen.

Empfehlung: **Vorschlag 1 „Monster-Werkstatt“** (§5.1). Gebäudefamilien laufen durch alle Ären,
jede Ära ist ein Datensatz, Monster haben lesbare Berufe mit Sternen, dazu Wunderwerke im
FoE-Stil mit Meisterpunkten und Gilden-Beiträgen.

---

## 1. Ist-Zustand (Inventar)

### 1.1 Ressourcen

| Rolle | Ära I | Ära II | Ära III–VIII (nur Daten, kein Inhalt) |
|---|---|---|---|
| Grundstoff (Feld in `resources`) | Holz, Stein | (Holz, Stein) | (Holz, Stein) |
| Gold (Feld) | Burg 1/h ×1,5/Lv, Häuser 0,25/h, Aufgaben, Truhe, Sterne | dto. + Markt | dto. |
| Proviant (`GoodsKind.supply`, jsonb) | Fisch | Fleisch | Wein, Gewürze, Salz, Kaffee, Tee, Parfum |
| Rohstoff der Ära (`raw`) | — | Lehm | Kalk, Erz, Kohle, Sand, Kristall, Äther |
| Bauelement (`element`, veredelt) | — | Timber Frame = 2 Holz + 2 Stein | Daub, Plaster, Truss, Clinker, Glaswork, Vault (je 2 × Vorgänger + 2 × Rohstoff) |

Senken: Bauen (Holz/Stein, ab Band 2 plus Element + Rohstoff), Heilen/Dungeon/Köder (Proviant),
Skip (Gold). Das jsonb-Modell (`resources.goods`) ist schon skalierbar: eine neue Ware braucht
nur einen `GoodsDef`-Eintrag.

### 1.2 Gebäude (Code-Roster = `building_roster.sql`, 25 Einträge)

| Ära I (12 + Burg) | Effekt | Plätze L80 (Kurve) |
|---|---|---|
| Burg (10×10, Level = Ära) | 20 Holz + 20 Stein/h, 1 Gold/h, Lager 500/400 Gold, 5 Wohnplätze | — |
| Small Wood Camp / Small Stone Camp | Grundrate 4/h leer, Arbeiter 0,2 × Produktion | 20 (früh) |
| Fish Shop | Fisch, mult 0,5 | 20 (früh) |
| Small House / Large House | Wohnplätze 2→4 / 5→32 (L10), Gold 0,25/h | — |
| Builders Hall (max 1) | +1 Bauplatz, Queue, Baupunkte (K 17 500) | 20 (gleich) |
| Hospital (max 1) | Heilplätze/-queue, Heilkürzung mult 0,00003 | 20 (gleich) |
| Breeding Farm / Hatchery (je max 1) | Paarungs-/Brutplätze, Kürzung K 35 000 | 20 (gleich) |
| Scout Post (max 2) | 2 Trip-Plätze (+1 L4/20/40/60), Jagdlängen | 20 (gleich) |
| Storehouse (max 4) / Gold Vault (max 2) | Lager 500 / 2 000 ×1,25/Lv, 10 / 40 Raum je Logistik-Punkt | 20 (spät) |

Ära II (alle in `kReservedEras = {2}`, also nicht baubar): Small/Large Clay Camp, Clay
Small/Large House, Butcher Shop, Trade Center, Workshop, Combat School, Training Grounds.
Ära III+ gelöscht (User 2026-12-20). Legendäre Gebäude (Grand Works/Treasury) gibt es seit
2026-11-04 nicht mehr.

### 1.3 Kurven und Kappen

| Grösse | Regel (Code) |
|---|---|
| Level-Kappe Gebäude | Ära × 10 (max 80), Burg = Ära |
| Level-Kappe Monster | Ära × 10, EP 6·L^2,5, Kill-EP 6·L^1,8 |
| Kosten | ×1,35 je Level, **Neustart jedes 10er-Bandes** in den Materialien der Band-Ära, gleiche Materialien ×1,4 je Band |
| Bauzeit | L1 ≤ 60 s, L2 ≤ 4 min, dann ×1,8 je Level, Neustart je Band, ×1,25 je Band |
| Grundrate | 20 Punkte × mult × 1,3^(L−1) bis L10, danach 18 % des Exponenten |
| Plätze | `1 + 19·((L−1)/79)^p`, p = 0,6 / 1,0 / 1,4 |
| Energie | Schritte → Pool, betrifft nur den Arbeiter-Bonus |
| Bauplätze / Queue | 2 Basis + Builders Hall / 1 |
| Skip | 10 × Minuten^0,75 Gold, Heilung ×5 |

---

## 2. Befunde mit Messwerten

Messquellen: [S1] `docs/qa/balance/2026-12-22-level80/sim_aera1_seats.js` mit den aktuellen Dials
(×1,35/×1,8, 2 Bauplätze, Queue 1, L1 60 s / L2 240 s), 60 Läufe je Starter, Stil „Aktiv“.
[S2] `tool/aufbau_phase1/ist_kurven.js` (die Formeln aus dem Code, L1–80, kleiner Holzfäller).
[D] Code/Daten gelesen. [B] Werte aus `docs/balancing.md`.

| # | Bereich | Messwert | Ziel | Abweichung | Prio |
|---|---|---|---|---|---|
| B1 | Ären | Ära II in Reserve: nach dem Boss nichts Neues baubar. L11–20 der Ära-I-Gebäude kosten Timber Frame + Lehm. Frame-Erzeuger (`refinery_e2`) gelöscht, **0 Quellen** [D] | Aufbau läuft über 8 Ären weiter | Sackgasse ab Tag ~7–9 | **Blocker** |
| B2 | Ären | Ära III–VIII ohne Gebäude/Pfad; nur Burg-Lagerzeilen und `costPerEra`-Schlüssel [D] | 8 Ären spielbar | 7 von 8 Ären leer | **Blocker** (für das Ziel) |
| T1 | Kurve | Sägezahn am Band-Wechsel: L10 → L11 Kosten 2 979 → 370 Rohwert (−88 %), Bauzeit 11 h → 8 min [S2] | stetig steigend | −88 % / −99 % | Tempo |
| T2 | Kurve | Amortisation eines Upgrades springt 245 h (L10) → 37 h (L12) → **1 363 h (L20)**; jedes Band-Ende 1 300–1 540 h = 55–64 Tage [S2] | 1–7 Tage | ×8–×9 | Tempo |
| T3 | Kurve | Element-Kette verdoppelt den Rohbedarf je Ära: 4 → 382 Rohwert je Element. L80 kostet 62 584 Rohwert in Elementen plus 31 396 Holz/Stein, gleichzeitig wächst die Grundrate auf 1 157/h [S2] | ein Engpass je Ära, lesbar | Holz/Stein inflationieren, Engpass in Raffinerien, die es nicht gibt | Tempo |
| M1 | Monster | Dienst-Stats in Ära I: Bauen 0,1 % (Stat 30, K 17 500), Zucht 0,09 % (K 35 000), Heilen ~0,1 % (mult 0,00003), Scout-Reise ~4,5 %. Wirksam nur Produktion (+4–6/h je Monster = so viel wie ein leerer L1-Holzfäller) und Lager (+10 Raum je Punkt) [D] | Monsterwahl spürbar | 6 von 10 Zivil-Stats wirkungslos | **Gefühl (Kern)** |
| M2 | Monster | Spät 20 Plätze je Gebäude × ~25 Gebäude ≈ 500 Plätze, jeder bringt ~1/20 des Gebäudes [B §14] | jede Zuweisung eine Entscheidung | Klickarbeit | Gefühl |
| M3 | Monster | Monster-Kappe Lv 10 erreicht an Tag 6–7, Boss Tag 6,8–8,5 [S1] | Kappe ≈ Boss | 1–2 Tage EP verfallen | Feinschliff |
| H1 | Housing | Large House L10 = 32 Plätze auf 9 Feldern (3,6/Feld), Small House 4 auf 4 Feldern (1/Feld) [D] | beide sinnvoll | Small House ab L4 tot (nur noch 0,25 Gold/h, unbegrenzt baubar) | Gefühl |
| H2 | Housing | Voll = Fang/Schlüpfen blockiert („House full“), Freilassen bringt nichts (offen seit 2026-07-16) [D, B §2] | Fang nie verloren, Verwertung | fehlt | Gefühl |
| P1 | Produktion | Lager-Überlauf 1 500–2 150 Holz/Stein bis Tag 4 [S1], Lager ~3 h/Tag voll [B §11.4]; Burg-Kappe 500 < Startgeschenk 750 | Nacht ohne Verlust (8–12 h) | ~15 % der frühen Produktion verloren | Gefühl |
| P2 | Produktion | Passiv/aktiv ≈ 50/50 [B §11] | 40/60 | +10 Pp | ok |
| P3 | Tempo | Bosssieg (Ära I) Aktiv: Feuer 8,5 (6,5–11,8), Wasser 6,8, Pflanze 7,8 Tage; L5-Gebäude an Tag 7: 9 von 19, L10: 0 [S1] | 5–7 Tage | +0 bis +21 % | ok / Feinschliff |
| Go1 | Gold | Wiederkehrend ~220/Tag [B §9b]; einzige Senke in Ära I = Skip, Markt erst Ära II (Reserve) | Gold verdient und ausgegeben | Vault ist ein Sparziel ohne Ziel | Gefühl |
| S1 | Spezialgebäude | Keine legendären Gebäude, kein Meilenstein-Gebäude in Ära I [D] | FoE-Wunder | fehlt | Gefühl (User-Wunsch) |
| C1 | Verständlichkeit | 7 überlagerte Kurven (Kosten, Zeit, Grundrate, Late-Exponent, Band-Schritt, Same-Era-Schritt, 3 Platzkurven) plus Energie, Strassenpflicht und Lager je Gebäude [D] | „einfach verstehen“ | für Spieler und Designer schwer lesbar | Gefühl |
| X1 | Exploit | Jede laufende Jagd bekommt alle Schritte (2 Slots = doppelte Funde) [B §4h] | Schritte teilen | offen | Feinschliff |
| X2 | Daten | Live-Pfad (Dump 12-16) vergibt gelöschte Gebäude (`thinker_circle`, `large_wood_camp`, `large_quarry`, `special_*_e1`, `refinery_e2`) [D] | — | tote Belohnungen, prüfen ob die SQL vom 12-16/12-22 das schon ersetzt | Feinschliff |

Was gut ist und bleiben soll: die Startrampe (erster Bau 1 min, L2 4 min, L5 ~35 min), die
energiefreie Grundrate (Wegsein bestraft nicht), 2 Bauplätze ab Minute 1, die Ziel-Leiter, der
Umbaumodus, das datengetriebene Roster (Generator = SQL) und das jsonb-Warenmodell.

**Live gespielt wurde in dieser Phase nicht.** Die Befunde sind strukturell (Daten und Formeln),
und Ära I wurde am 2026-12-10 und 2026-12-16 live durchgespielt (Protokolle in
`docs/qa/balance/2026-12-09-durchlaeufe/`, `2026-12-16-aera1/`). Ein neuer Durchlauf hätte B1 nur
nach 7 Sim-Tagen am Boss zeigen können. Für Phase 2 ist ein Live-Durchlauf je umgebauter Ära
Pflicht.

**Echte Accounts:** 3 Profile (angelegt 2026-06-30, 2026-09-15, 2026-11-26) und 1 Gilde,
gezählt per Anon-Lesezugriff, ohne persönliche Daten. Das Spiel ist nicht veröffentlicht.
Migrationsbedarf: klein (§7).

---

## 3. Referenzspiele: was wir übernehmen, was nicht

| Spiel | Übernehmen | Vermeiden |
|---|---|---|
| **Forge of Empires** | Ären als klarer Rahmen mit eigenen Gütern; **Legendäre Bauwerke** (einzigartig, Level über Forge Points, andere Spieler zahlen ein und werden belohnt); Ära-Aufstieg als Meilenstein; Platz als Puzzle; „Motivieren“ der Nachbarn | Jede Ära ein komplett neues Gebäudeset (Abriss-Zwang, 8× Art); Güter-Flut (5 Güter je Ära); Pflicht-Klicks im 5-min-Takt |
| **Palworld / Pokémon (Sleep, Café)** | **Arbeitseignung je Art** (Holzfällen ★2, Heilen ★1 …), sofort lesbar und spürbar; die Basis arbeitet sichtbar mit den Monstern; Box für Überzählige statt Fangstopp | Hunger/Stimmung als Unterhalt (bestraft Pausen, wurde hier schon einmal entfernt) |
| **Clash of Clans / Township** | Bauzeit als Rhythmus (Minuten früh, Stunden mittel, Tage spät); Lager = „so lange darfst du weg sein“; wenige Bauplätze als Entscheidung | Kosten, die schneller wachsen als alles andere (Grind-Wand) |

---

## 4. Designprinzipien und skalierbares Datenmodell

### 4.1 Prinzipien

1. **Eine Ära ist ein Datensatz.** Neue Ära = Zeilen in `era_defs`, `resource_defs`,
   `building_defs`/`wonder_defs`, Pfadknoten. Kein Codepfad nennt eine Ära- oder Ressourcen-Id.
2. **Pro Ära genau zwei neue Ressourcen:** ein Baustoff (das Tor der Ära) und ein Proviant (für
   Monster: Heilen, Zucht, Training). Holz, Stein und Gold bleiben für immer.
3. **Alte Produktion bleibt nützlich, aber nie exponentiell.** Ein Ära-Baustoff wird aus dem
   neuen Rohstoff plus einem älteren Gut im festen Verhältnis gemacht (1 : 1), keine Verdopplung
   über die Kette.
4. **Monster sind die Arbeitskraft, und jede Zuweisung ist sichtbar.** Ein Monster hat 1–3
   Berufe mit 1–4 Sternen. Ein Stern ist im Gebäude als Zahl spürbar (Richtwert +50 % Ertrag je
   Stern), auch in Ära I.
5. **Stetige Kurven, Meilensteine statt Sägezahn.** Kosten und Ertrag wachsen stetig. Der
   Band-Wechsel (L11, L21 …) ist ein **Ära-Umbau**: teuer, mit neuem Art-Stand (r1…r3 sind schon
   gerendert) und einer neuen Fähigkeit des Gebäudes.
6. **Wegsein ist nie Verlust.** Lager hält ~12 h Grundproduktion, Fänge gehen in die Box statt
   verloren, kein Unterhalt.
7. **Gold ist Zeit und Komfort, nie Inhalt.** Skip, Markt, Wunder-Beschleunigung.
   Kein Echtgeld.
8. **Tiefe kommt aus Kombination, nicht aus Zahlen:** Berufe × Gebäude × Typ-Wunder ×
   Nachbarschaft (Platz) × Gilde.

### 4.2 Datenmodell

```
era_defs           id, order, name, theme, level_cap (=order*10), target_days,
                   build_resource_id, supply_id, castle_tier, boss_node_id,
                   cost_mult, yield_mult, time_mult         -- je Ära die drei Hebel
resource_defs      id, kind (bulk|build|supply|currency|points), era_order,
                   refined_from jsonb {"clay":1,"wood":1} (nur build), sell_value,
                   storage_group                             -- Lagerzuordnung
building_families  id, name, role (produce|house|service|store|wonder),
                   footprint, max_count, seat_curve, job_id (Beruf), art_tiers
building_tiers     family_id, era_order, cost jsonb, umbau_cost jsonb,
                   umbau_hours, effects jsonb                -- eine Zeile je Familie und Ära
wonder_defs        id, era_order, type_affinity, footprint, blueprint_source,
                   effects jsonb (Wert je Level), mp_curve
job_defs           id (wood, stone, supply, build, heal, breed, craft, trade, scout, store),
                   effect_per_star, building_roles
species_jobs       species_id, job_id, stars (1..4)      -- aus Typ + Zivil-Archetyp generiert
```

Formeln (je ein Dial, keine Sonderfälle):

| Grösse | Formel | Startwert (Phase-2-Vorschlag) |
|---|---|---|
| Kosten Stufe L | `tier.cost × gC^(L−bandStart)`; Umbau eigener Preis ≥ 1,5 × Kosten von L−1 | gC 1,30 |
| Ertrag Stufe L | `y1 × era.yield_mult × gY^(L−bandStart) × (1 + 0,5 × Σ Sterne der Arbeiter / Plätze)` | gY 1,15 |
| Bauzeit Stufe L | `t1 × era.time_mult × gT^(L−bandStart)`, Umbau eigene Zeit | gT 1,75 |
| Ära-Hebel | `cost_mult` ×1,72, `yield_mult` ×1,60, `time_mult` ×1,25 je Ära | Ära-Länge wächst von 6 auf ~22 Tage |
| Lager | `12 h × Grundproduktion der Siedlung` + Lagergebäude | — |

Weil Kosten und Ertrag einer Ära über denselben Faktor laufen, fällt L11 nicht unter L10. Der
Umbau ist das Tor, und darin steckt der neue Baustoff.

**Neue Ära anlegen (Checkliste, nur Daten):** 1 `era_defs`-Zeile · 2 `resource_defs` · 1
Produzent für den Baustoff und 1 für den Proviant (neue Familie oder neuer Tier einer
bestehenden) · `building_tiers` für alle Familien · 2 `wonder_defs` · Pfadknoten mit Boss ·
Art-Tier (oder Tönung der Vorgänger-Art). Ein Test prüft, dass jede Ressource, die eine Ära
kostet, in derselben oder einer früheren Ära einen Erzeuger hat. Dieser Test hätte B1 gefunden.

---

## 5. Drei Vorschläge

### 5.1 Vorschlag 1: „Monster-Werkstatt“ (empfohlen)

**Kernidee.** Die Siedlung ist eine Werkstatt, in der deine Monster sichtbar arbeiten. Wenige
Gebäudefamilien begleiten dich durch alle 8 Ären und wachsen mit jedem Ära-Umbau. Wer welches
Monster wohin setzt, entscheidet über den Ertrag. Wunderwerke sind die Langzeitziele.

**Ressourcen (je Ära +2):**

| Ära | Thema (Art-Material) | Baustoff (Tor) | aus | Proviant |
|---|---|---|---|---|
| I | Holz | — (Holz, Stein) | — | Fisch |
| II | Lehm | Ziegel | Lehm + Holz | Fleisch |
| III | Terrakotta | Kalkmörtel | Kalk + Stein | Wein |
| IV | Putz | Eisenbeschlag | Erz + Ziegel | Gewürze |
| V | Eisen | Stahl | Kohle + Eisenbeschlag | Salz |
| VI | Schmiede | Glas | Sand + Kalkmörtel | Kaffee |
| VII | Glas | Kristall | Kristallerz + Stahl | Tee |
| VIII | Kristall | Äthersteine | Äther + Glas | Parfum |

Je Baustoff ein Produzent (Rohstoff) und eine Manufaktur (veredelt 1 : 1). Ein älteres Gut ist
immer Zutat, also bleibt jede alte Produktion nützlich, ohne die 382-fache Kette von heute.
Die vorhandenen Ids (clay, lime, ore …) können bleiben. Nur `refined_from` ändert sich.

**Gebäude-/Housing-Logik.**
- ~12 Familien: Holz, Stein, Proviant, Ära-Rohstoff, Manufaktur, Unterkunft, Lager, Bauhütte,
  Hospital, Zucht/Brut, Späher, Markt. Jede Familie hat Stufe 1–80 (10 je Ära). An jedem
  Band-Start steht ein **Ära-Umbau**: neuer Art-Stand, ein neuer Effekt (z. B. Späher-Umbau
  II: Küstenjagd), ein Sprung im Ertrag.
- **Unterkunft = Betten + Komfort.** Betten begrenzen die *aktive* Sammlung (Team + Arbeiter).
  Überzählige landen in der **Box**: kein Fangstopp, sie arbeiten nur nicht. Ausgeruhte Monster
  (mit Bett) heilen passiv 5 %/h und arbeiten mit +10 %. Small House = günstige Betten,
  Large House = Komfort-Bonus für Nachbargebäude (Platzpuzzle). Damit hat jedes Haus eine Rolle.
- **Auswildern** gibt Gold plus „Zuchtmaterial“ (für Zucht-Rerolls). Das ist die fehlende
  Verwertung.

**Legendäre Gebäude („Wunderwerke“), 2 je Ära, je einem Monstertyp zugeordnet:**

| Ära | Wunder | Typ | Effekt (Richtwert je Level, Kappe in Klammern) |
|---|---|---|---|
| I | Kapelle | Licht | Heilzeit −2 % (−40 %), Licht-Monster +1 % HP |
| I | Marktplatz | Neutral | +1 Gold/h, Tagesaufgaben-Gold +3 %; öffnet den kleinen Markt in Ära I |
| II | Hafen | Wasser | Proviant +3 %, +1 Expeditionsplatz bei L5/L10, Küsten-Fangorte |
| II | Brunnen der Fruchtbarkeit | Pflanze | Zucht/Brut −2 % (−40 %), Zwillingsei-Chance |
| III | Kathedrale | Licht/Stein | Komfort +2 %, Team heilt 3 % zwischen Pfadkämpfen |
| III | Kolosseum | Feuer | Kampf-EP +2 %, Gildenturm-Marken +1 |
| IV | Leuchtturm | Blitz | Jagd-Fundqualität +1 %, Seltenheits-Bias |
| IV | Zunfthaus | Neutral | Bauzeit −1 %, +1 Bauplatz bei L10 |
| V | Titanenschmiede | Stein | Manufaktur +3 %, Lager +5 % |
| V | Wachturm | Schatten | Arena-Verteidigung +1 %, Box +10 Plätze |
| VI | Observatorium | Schatten | Chance auf schillernde Funde |
| VI | Akademie | Eis | Moves lernen −3 % Kosten, Training +2 % |
| VII | Glaspalast | Pflanze | Proviant aller Ären +2 % |
| VII | Sturmspitze | Blitz | Expeditionsreise −2 % |
| VIII | Ätherturm | Neutral | alle Produktion +1 % |
| VIII | Drachenhort | Feuer | Legendären-Lair-Level +1 je 5 Level |

Freischaltung über einen **Bauplan** (Pfad-Boss, Gildenturm-Etage, seltene Jagdbeute), Bau mit
den Ära-Gütern, Level mit **Meisterpunkten (MP)**: die Burg macht 1 MP/h (Vorrat 24), dazu
Tagesaufgaben. **Gildenmitglieder können MP einzahlen** und bekommen dafür Gold, Eier oder Köder
(wie FoE). Das ist soziale Tiefe ohne PvP-Zwang. Level 10 je Ära, wie bei allen Gebäuden. Kampfwirksame Effekte bleiben klein
und gehen vor dem Einbau zum balance-systems-Agenten.

**Monster-Anbindung.** 10 Berufe (`job_defs`). Jede Art bekommt 1–3 Berufe mit ★1–3, generiert
aus Typ und Zivil-Archetyp. Mit Stufe 3 kommt +1 Stern (★4). Die bestehenden Zivil-Stats werden
zu Sternen umgerechnet (Schwellen), die Gene bleiben. Richtwerte: Produktion +50 % je Stern im
Platz. Bauhütte: jeder Bau-Stern −3 % Bauzeit (Kappe −60 %), sichtbar ab Ära I. Hospital:
Heil-Stern −4 %. Zucht: Zucht-Stern −3 %. Typ-Wunder geben zusätzlich ihrem Typ Arbeits- oder
Kampfboni. So hat ein Team aus Spezialisten im Aufbau einen Wert, und Fangen bekommt einen
zweiten Grund („ich brauche einen Bau-★3“).

**Level-Cap.** Gebäude und Monster: Ära × 10 (User-Entscheid bleibt). Wunder: 10 je Ära.
Burg = Ära-Stufe. 20 Plätze bei L80 bleiben, mit Sternen zählt aber jeder Platz.

**Ären-Skalierung (gerechnet, `tool/aufbau_phase1/v1_aeren_schablone.js`, 70 % des Bandes
gebaut, aktiv, ohne Skip):**

| Ära | Gebäude | Bauplätze | Tage (Ressourcen) | Tage (Bauzeit) | Ziel | längste Stufe |
|---|---|---|---|---|---|---|
| I | 13 | 2 | 5,8 | 2,1 | 6 | 2,9 h |
| II | 15 | 3 | 8,0 | 2,2 | 9 | 3,6 h |
| III | 17 | 3 | 9,7 | 3,2 | 11 | 4,5 h |
| IV | 19 | 4 | 11,7 | 3,3 | 13 | 5,6 h |
| V | 21 | 4 | 13,9 | 4,6 | 15 | 7,0 h |
| VI | 23 | 5 | 16,3 | 5,0 | 17 | 8,8 h |
| VII | 25 | 5 | 19,1 | 6,8 | 19 | 11,0 h |
| VIII | 27 | 6 | 22,2 | 7,6 | 21 | 13,7 h |

Summe ≈ 107 Tage bis Ära VIII. Danach bleibt es offen: restliche 30 % der Bänder, Wunder-Level,
Arena-Saisons, und neue Ären als Daten. Die Rechnung ist eine Schablone, sie ist nicht
gespielt. In Phase 2 wird sie mit dem echten Tick (Gebäude-Simulation aus `sim_aera1.js`)
nachgemessen. Bauzeit bindet bewusst weniger als die Ressourcen. Wer Gold skippt, spart Zeit,
aber keine Güter.

**Tagesrhythmus (3 Sitzungen à 5–10 min):**
- Morgens: einsammeln (das Lager hat die Nacht gehalten), zwei lange Bauten starten, Manufaktur
  auf 8 h, Jagd mit Schritten starten.
- Mittags: kurze Bauten, 1–2 Pfadkämpfe, neue Fänge zuweisen (Sterne prüfen).
- Abends: Turm/Zucht, Wunder-MP einzahlen (eigene und Gilde), Nacht-Bauten, 12-h-Expedition.

**Aufwand / Risiko.** Mittel. Datenmodell + Migration (M), Berufe und Sterne mit UI (M),
Box/Auswildern (S), Kurven-Umbau (S), Wunder-System mit MP und Gilde (L), Inhalt Ära II–VIII
als Daten (L, vor allem Balancing). Art: Gebäudefamilien vorhanden (r1–r3). Neu nötig sind
16 Wunder-Gebäude (zuerst Kapelle und Marktplatz) und Tönungen/Props für die Ären-Stände.
Risiko: Stern-Balance (zu stark = Pflicht-Spezialisten), Zahl der Wunder-Effekte.

**Stärken.** Monster werden zum Kern des Aufbaus. Die Regel ist einfach („Sterne = mehr“), die
Tiefe gross (Berufe × Typ-Wunder × Platz × Gilde). Bestehender Code (Roster-Generator,
Seat-Kurven, jsonb-Waren, Umbaumodus) wird weiterverwendet. Die Art bleibt. B1, T1–T3, M1,
H1/H2 und S1 sind gelöst.
**Schwächen.** Weniger „neue Stadt je Ära“-Gefühl als FoE. Wunder brauchen neue Art. Die
Umrechnung Zivil-Stats → Sterne verändert den Charakter bestehender Monster.

### 5.2 Vorschlag 2: „Ären-Stadt“ (nah an Forge of Empires)

**Kernidee.** Jede Ära bringt ein eigenes Gebäudeset, das das alte ablöst (FoE). Produktion
läuft in **gewählten Zyklen** (15 min / 1 h / 4 h / 8 h / 24 h, kurze Zyklen pro Stunde
ergiebiger). Eine Bevölkerung mit Zufriedenheit (Deko/Kultur) bestimmt die Produktivität. Platz
ist knapp, der Umbaumodus wird zum Kernwerkzeug.

**Ressourcen.** Je Ära 3 Güter (zwei Rohgüter + ein veredeltes) plus Proviant, dazu
Münzen (Gold) und Meisterpunkte. Holz/Stein nur in Ära I–II, danach ersetzt.
**Gebäude/Housing.** Häuser geben Bevölkerung (nötig, um Produktionen zu betreiben) und Münzen
im Zyklus. Kultur-/Deko-Gebäude geben Zufriedenheit (unter 100 % −Produktion, über 120 %
+Produktion). Jede Ära ersetzt Häuser und Produzenten durch grössere, die mehr je Feld geben.
Alte Gebäude abreissen oder per „Ära-Upgrade“ (Gut der Ära) heben.
**Legendäre Gebäude.** Wie in V1 (16 Wunder, MP, Gilden-Einzahlung mit Rangbelohnung), dazu
**Nachbarschaft**: täglich 5 Städte anderer Spieler „unterstützen“ (+Zyklus-Bonus für sie, Gold
für dich).
**Monster-Anbindung.** Schwächer: ein **Vorarbeiter-Platz** je Gebäude (Beruf-Sterne
multiplizieren den Zyklus). Monster sind nicht die Bevölkerung.
**Level-Cap.** Gebäude ohne Level (Ersatz je Ära), nur Wunder und Burg leveln. Das widerspricht
dem User-Entscheid „80 Level / 20 Plätze“.
**Ären-Skalierung.** Je Ära ~10 neue Gebäude-Defs mit eigener Art (8 × 10 = 80 Gebäude) oder
Tönung. Länge über Güterpreise.
**Tagesrhythmus.** 3–4 Sitzungen, getaktet über die Zyklen: wer kurze Zyklen fährt, ist
schneller (FoE-Sog, aber auch Klickdruck).
**Aufwand / Risiko.** Hoch. Neues Produktionsmodell, Zufriedenheit, Nachbarschaft, sehr viel
Art. Risiko: Klickpflicht, Abrisszwang, Monster werden Nebensache.
**Stärken.** Stärkstes FoE-Gefühl, sichtbarer Stadtwandel je Ära, soziale Tiefe.
**Schwächen.** Monster-Sammler-Kern geht verloren, Art-Bedarf ×8, kippt zwei User-Entscheide
(80 Level, 20 Plätze), schwerer zu verstehen.

### 5.3 Vorschlag 3: „Reservat und Expedition“ (Monster-Ökologie)

**Kernidee.** Die Siedlung ist ein Reservat. Monster leben in **Habitaten** nach Typ
(8 Biome). Ein bewohntes Habitat erzeugt die **Essenz** seines Typs. Essenzen sind die Währung
für Monster-Fortschritt (Training, Evolution, Moves) und für Habitat-Ausbau. Der klassische
Rohstoff-Aufbau schrumpft auf Holz/Stein für Grundbauten.

**Ressourcen.** Holz, Stein, Gold + 8 Typ-Essenzen. Proviant nur Fisch/Fleisch. Ären bringen
keine neuen Ressourcen, sondern neue Biom-Stufen und Arten.
**Gebäude/Housing.** Housing IST die Produktion. Habitat-Plätze je Biom. **Nachbarschafts-Boni**
zwischen Biomen (Wasser neben Pflanze +10 %, Feuer neben Eis −10 %): ein Typ-Puzzle auf der
Karte. Dienstgebäude (Hospital, Zucht, Späher) bleiben Funktionsgebäude mit wenigen Stufen.
**Legendäre Gebäude.** **Schreine**: jedes gefangene oder geschlüpfte Legendäre schaltet seinen
Schrein frei. Level mit der Essenz seines Typs, globale Typ-Boni. Sammeln = Bauen.
**Monster-Anbindung.** Maximal: jede Art erzeugt im passenden Biom, Seltenheit und Level
skalieren die Essenz, Habitate locken auf Expeditionen passende Arten an.
**Level-Cap.** Monster Ära × 10. Habitate 1–20 (je Ära +2–3). Die 80-Level-Regel für Gebäude
entfällt.
**Ären-Skalierung.** Je Ära ein neuer Biom-Stand und neue Arten im Pfad. Kaum neue Gebäude, also
wenig Art-Bedarf, aber neue Monster.
**Tagesrhythmus.** 2 Sitzungen reichen (Essenz läuft passiv), aktive Zeit geht in Expeditionen
und Kämpfe.
**Aufwand / Risiko.** Mittel. Neues Habitat-/Essenz-Modell, Fortschrittswährung des Kampfteils
ändert sich (balance-systems betroffen). Risiko: der Aufbau wird dünn, FoE-Gefühl fehlt,
Typ-Puzzle kann zu Pflicht-Layouts führen.
**Stärken.** Einzigartig, klar Monster-Sammler, sehr leicht zu verstehen, wenig Art.
**Schwächen.** Wenig Stadtbau-Tiefe. Die vorhandenen Ressourcen-Gebäude und die Art verlieren an
Bedeutung. Die 80-Level-Entscheidung entfällt.

### 5.4 Vergleich und Empfehlung

| Kriterium | V1 Werkstatt | V2 Ären-Stadt | V3 Reservat |
|---|---|---|---|
| Spass Monster-Sammler | hoch | niedrig | sehr hoch |
| Spass FoE / Stadtbau | mittel–hoch | sehr hoch | niedrig |
| Leicht verständlich | hoch | niedrig | sehr hoch |
| Tiefe | hoch | sehr hoch | mittel |
| Passt zu User-Entscheiden (80 Lv, 20 Plätze, Art) | ja | nein | teilweise |
| Weiterverwendung Code/Art | hoch | niedrig | mittel |
| Aufwand | mittel | hoch | mittel |
| Löst B1/T1–T3/M1/H1/H2/S1 | alle | alle ausser M1 nur teilweise | B1, M1, H1, H2, S1; T1–T3 entfallen |

**Empfehlung: Vorschlag 1.** Er ist der einzige, der beide Vorbilder bedient: Monster als
lesbare Arbeitskraft wie in Palworld/Pokémon und Wunder mit Gilden-Einzahlung wie in FoE. Die
gerade getroffenen User-Entscheide (80 Level, 20 Plätze, Art bleibt) bleiben bestehen, und
der bestehende Code wird weiterverwendet. Aus V3 lohnt sich später ein Baustein: der
**Legendären-Schrein** als drittes Wunder je Ära, sobald die Legendären-Liste steht. Aus V2
übernimmt V1 nur die Wunder und die Gilden-Einzahlung, nicht Zyklen und Zufriedenheit.

**Umsetzungsreihenfolge (Phase 2, je Schritt messen):**
1. Ohne Reue, sofort: Lager auf 12 h, Small-House-Rolle, Box statt Fangstopp, Schritte je Jagd
   teilen (X1), Erzeuger-Test (§4.2), tote Pfad-Belohnungen (X2).
2. Kurven: stetige Kosten/Ertrag, Ära-Umbau am Band-Start, Element-Kette 1 : 1.
3. Berufe + Sterne (Umrechnung der Zivil-Stats, UI im Zuweisen-Screen).
4. Wunder Ära I (Kapelle, Marktplatz) + MP + Gilden-Einzahlung.
5. Ära II als erste reine Daten-Ära (Reserve auflösen), live durchspielen, dann III–VIII.

---

## 6. Wie es ineinandergreift (V1)

```
Fangen/Züchten ──► Monster mit Berufen (★) ──► Plätze in Gebäuden ──► Ertrag / kürzere Zeiten
      ▲                    │                                              │
      │                    └─► Betten/Komfort (Unterkunft) ─► passive Heilung, +10 % Arbeit
      │                                                                   ▼
 Expeditionen (Schritte) ◄── Proviant (Heilen/Zucht/Köder) ◄── Ressourcen + Ära-Baustoff
      │                                                                   │
      ▼                                                                   ▼
 Pfad/Boss ──► Ära-Aufstieg ──► Level-Kappe +10 (Gebäude, Monster, Wunder) + Ära-Umbau
      ▲                                                                   │
      └──── Typ-Wunder (Kampf-/Arbeitsboni je Typ) ◄── Meisterpunkte (+ Gilde) ◄┘
```

Jede Schleife hat eine Quelle und eine Senke in derselben Ära. Gold: Quellen wie heute
(~220/Tag), Senken Skip + Markt (Marktplatz-Wunder, Ära I) + Wunder-Beschleunigung.

---

## 7. Migration

- **Accounts:** 3 Profile, 1 Gilde, nicht veröffentlicht. Vorschlag: Siedlung zurücksetzen
  (Gebäude, Ressourcen, Bau-Queues), **Monster behalten**. Sterne werden aus den Genen berechnet,
  an `creatures` ändert sich nichts.
- **Schema (eine Migration, vom User anzuwenden):** `era_defs`, `resource_defs`,
  `building_families`, `building_tiers`, `wonder_defs`, `job_defs`, `species_jobs`,
  `player_wonders` (Level, MP-Konto, Beiträge), `mp_contributions`. `building_defs` bleibt als
  Sicht oder Übergang. Keine Spalte je Ressource (jsonb bleibt).
- **Code:** Roster-Generator liest `era_defs`/`building_tiers` statt der festen Schleife `era 1..2`.
  `kReservedEras` entfällt. `resourceCostAt`/`constructionSecondsAt` bekommen den Umbau-Fall.
  `WorkshopRole` liest Sterne statt Stat × mult.

---

## 8. Offene Fragen an den User

1. **Richtung:** Vorschlag 1 als Basis einverstanden? Oder lieber näher an FoE (V2) oder an
   Monster-Ökologie (V3)?
2. **Ära-Aufstieg:** weiter nur durch den Boss (Entscheid 2026-09-05)? Oder Boss **plus**
   Burg-Umbau mit dem Ära-Baustoff? Das zweite würde Aufbau und Kampf koppeln und das
   „Optimierer in 2,6 Tagen“-Problem bremsen.
3. **Housing:** Box statt Fangstopp (Fänge nie verloren) einverstanden? Sollen Betten die aktive
   Sammlung begrenzen?
4. **Berufe/Sterne:** dürfen die zehn Zivil-Stats durch 1–3 Berufe mit Sternen ersetzt werden
   (Gene bleiben, Anzeige wird einfacher)?
5. **Ressourcen:** zwei neue je Ära (Baustoff + Proviant) und Holz/Stein für immer, passt das?
   Sollen die Ära-Themen (Holz, Lehm, Terrakotta, Putz, Eisen, Schmiede, Glas, Kristall) bleiben?
6. **Wunder:** zwei je Ära, je einem Monstertyp zugeordnet? Dürfen Gildenmitglieder einzahlen?
   Welche zwei sollen als erste Voxel-Gebäude entstehen (Vorschlag: Kapelle, Marktplatz)?
7. **Energie/Schritte:** nur den Arbeiter-Bonus koppeln (wie heute) oder einfacher machen
   (Schritte nur für Jagden)?
8. **Ära II:** zuerst Vorschlag 1 in Ära I einbauen und Ära II danach als erste Daten-Ära
   freigeben, oder Ära II sofort?
9. **Endspiel nach Ära VIII:** offen lassen (Wunder, Restlevel, Arena) oder eine
   Prestige-/Neustart-Schleife?
10. **Sitzungen:** passen 3 × 5–10 min am Tag als Zielbild, oder eher 2 längere?

---

## Anhang: Messwerte und Skripte

- `tool/aufbau_phase1/ist_kurven.js`: Ist-Formeln L1–80 (Kosten, Elemente als Rohwert, Bauzeit,
  Grundrate, Plätze, Amortisation). Ausgabe §2 T1–T3.
- `tool/aufbau_phase1/v1_aeren_schablone.js`: Ären-Schablone von Vorschlag 1 (Tage je Ära).
- Sim Ära I mit aktuellen Dials: `node docs/qa/balance/2026-12-22-level80/sim_aera1_seats.js v2a 60
  '{"costGrowth":1.35,"timeGrowth":1.8,"l1cap":60,"l2cap":240,"slotsBase":2,"queue":1,"debug":true,"styles":["Aktiv (Ziel-Spieler)"]}'`.
  Ergebnis: Bosstag 8,5 / 6,8 / 7,8, L5 an Tag 7: 9 von 19, Überlauf 1 500–2 145.

Auszug `ist_kurven.js` (kleiner Holzfäller, Rohwert = Holz + Stein + Elemente als Rohstoff):

| L | Ära | Rohwert | Bauzeit | Ertrag voll/h | Amortisation |
|---|---|---|---|---|---|
| 5 | I | 664 | 0,6 h | 38 | 171 h |
| 10 | I | 2 979 | 11,0 h | 93 | 245 h |
| 11 | II | 370 | 0,1 h | 108 | 142 h |
| 20 | II | 5 511 | 13,8 h | 172 | 1 363 h |
| 21 | III | 581 | 0,2 h | 197 | 132 h |
| 50 | V | 21 819 | 26,9 h | 644 | 1 354 h |
| 80 | VIII | 94 054 | 52,6 h | 2 029 | 1 542 h |
