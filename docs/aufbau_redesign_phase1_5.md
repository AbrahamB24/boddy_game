# Aufbau-Redesign, Phase 1.5: Pyramide, Stats und wachsende Stadt

Stand 2026-12-24. Entwurf und Rechenmodell, Entscheide in §9. **Kein Commit, kein Deploy.**
Baut auf `docs/aufbau_redesign_phase1.md` auf und ersetzt dort die Berufe/Sterne (Vorschlag 1)
und den Ära-Umbau, der das alte Gebäude ersetzt.

Vorgaben des Users (2026-12-23):
- Die **Monster-Stats bleiben** (gathering, production, construction, crafting, breeding,
  medicine, trade, logistics, carry). Keine Berufe/Sterne.
- Die **alten Gebäude behalten Legitimität**, die Stadt wird immer grösser.
- **Erweiterbar**, easy to learn, hard to master.
- **Mittelalter** bis Ära 8 (kein Kaffee, Tee, Parfum, Kristall, Äther).

Rechenmodelle: `tool/aufbau_phase1/pyramide.js`, `pyramide2.js`, `pyramide3.js`
(Aufruf `node pyramide3.js <Kostenfaktor> <Bauzeitfaktor>`). Nicht gespielt.

---

## 1. Die drei Regeln

1. **Jedes Gebäude gehört zu einem Monster-Stat.** Der Ertrag (oder die Zeitkürzung) hängt an
   der Summe dieses Stats bei den Arbeitern.
2. **Jede Ära setzt eine neue Ware oben auf die Pyramide, und diese Ware verbraucht die Ware
   darunter.**
3. **Die Stadt wächst über Building Plots (6×6).** Plots kommen als Belohnung der Pfad-Map. Es gibt keine Ringe und keine Positionsboni.

## 2. Ressourcen bis Ära 8

| Ära | Zeitgefühl | Rohstoff | Baustoff = Rohstoff + Vorgänger | Proviant |
|---|---|---|---|---|
| I | Siedlung im Wald | Holz, Stein | (Basis) | Fisch |
| II | Fachwerkdorf | Lehm | **Ziegel** = Lehm + Holz | Fleisch |
| III | Steinburg | Kalk | **Mörtel** = Kalk + Ziegel | Brot |
| IV | Schmiedestadt | Eisenerz | **Eisenbeschlag** = Erz + Mörtel | Salz |
| V | Rüstkammer | Kohle | **Stahl** = Kohle + Eisenbeschlag | Käse |
| VI | Gotik | Sand | **Glas** = Sand + Stahl (Werkzeug, Ofen) | Bier |
| VII | Kathedralenstadt | Marmor | **Marmorwerk** = Marmor + Glas | Wein |
| VIII | Spätmittelalter | Silber | **Silberzier** = Silber + Marmorwerk | Gewürze |

Dazu für immer: Gold (Zeit, Skip, Markt), Meisterpunkte (Wunder, mit Gilde).
Offen: Glas = Sand + Stahl ist die einzige Zeile, die nicht von selbst einleuchtet.

Eine Einheit Baustoff Ära e zieht je eine Einheit Rohstoff 1 bis e. Der Rohbedarf wächst damit
**linear** mit der Ära, nicht verdoppelnd wie die heutige Element-Kette (4 → 382).

## 3. Stats: jeder hat ein Zuhause

| Stat | Heimat-Gebäude | Wirkung |
|---|---|---|
| production | Holzfäller, Steinbruch, Fischer, jede Rohstoff-Familie, Manufakturen | Ertrag |
| construction | Bauhütte | Bauzeit |
| breeding | Zuchtfarm, Brutstätte | Zuchtzeit |
| medicine | Hospital | Heilzeit |
| logistics | Lagerhaus, Tresor | Lagerraum |
| trade | Handelszentrum, Markt | Kurse |
| crafting | Werkstatt | Items, Köder |
| gathering, carry | Späherposten | Fundmenge, Last |

**Stat-Hebel (Dienstgebäude).** Wirkung = Kappe × S / (S + Sref). S = Summe der Arbeiter-Stats,
Sref = Plätze × Stat eines Allrounders. Kappe 60 % Zeitkürzung. Spezialist = 3,3 ×
Allrounder (aus `kWorkPriorityWeights` 3 / 1,8 / 1 / 0,4).

| Team | Zeit |
|---|---|
| fehlbesetzt (0,44) | ×0,82 |
| Allrounder (1,0) | ×0,70 |
| Zweitstat (1,8) | ×0,61 |
| Spezialist (3,3) | ×0,54 |

Heute wirken Bauen, Zucht und Heilung nur mit ~0,1 %. Die Referenz Sref wächst mit der Ära,
damit der Hebel in jeder Ära gleich spürbar bleibt.

**Erzeuger (Ertrag/h, voll besetzt):** Ära I (Stufe 7): fehlbesetzt 35 / Allrounder 55 /
Spezialist 139. Ära VIII (Stufe 77): 1 378 / 1 853 / 3 807.

## 4. Warum alte Gebäude bleiben (Legitimität)

1. **Pyramide.** Holz und Stein sind in jeder Baustoff-Einheit enthalten. Ihr Anteil am
   Rohbedarf fällt von 100 % auf 22 %, der absolute Bedarf wächst um etwa das 80-Fache. Die
   alten Camps müssen dafür von Stufe 7 auf 77 wachsen (55 → 1 850 /h) und von 2 auf 4
   Gebäude.
2. **Level-Bänder.** Jede Ära schaltet 10 weitere Stufen aller alten Gebäude frei, bezahlt mit
   dem neuen Baustoff. Das System mit 80 Stufen und 20 Plätzen bleibt.
3. **Baurecht.** Jede Ära erlaubt mehr Gebäude je Familie (die Obergrenze steigt mit der Ära).
4. **Kein Positionsbonus** (User 2026-12-24): kein Altstadt-Bonus, keine Nachbarschaft, kein
   Strassen-Nähe-Bonus. Wo ein Gebäude steht, ändert nur den Weg, nie den Ertrag.

## 5. Rechenergebnis (Kostenfaktor 1,9, Bauzeitfaktor 1,45)

Annahmen: Ära-Dauer 6 / 9 / 11 / 13 / 15 / 17 / 19 / 21 Tage (111 Tage), 7 von 10 Stufen je Ära
gebaut, alle Gebäude am Ära-Ende auf Stufe 10·(Ära−1)+7, Startkosten 100 Einheiten
(trifft die heutige Ära I mit ~23 000 Einheiten), Ertrag nach Ist-Formel, Auslastung 80 %,
jede neue Ware 10 % langsamer. Gebäude je Ära: 13 + 2·(Ära−1).

| Ära | Erzeuger Allrounder | Zweitstat | Spezialist | Manufakturen | Bauplätze nötig | Lager nötig | Monster nötig / Nachschub |
|---|---|---|---|---|---|---|---|
| I | 3,6 | 2,3 | 1,4 | – | 0,7 | 1 000 | 31 / 65 |
| II | 3,0 | 2,0 | 1,3 | 0,7 | 0,8 | 2 400 | 72 / 162 |
| III | 4,3 | 2,9 | 1,8 | 0,7 | 1,0 | 3 800 | 100 / 281 |
| IV | 6,6 | 4,4 | 2,7 | 0,8 | 1,4 | 5 200 | 158 / 421 |
| V | 10,1 | 6,9 | 4,3 | 0,9 | 2,0 | 6 900 | 216 / 583 |
| VI | 16,0 | 11,2 | 7,1 | 1,2 | 2,8 | 8 700 | 336 / 767 |
| VII | 24,3 | 17,3 | 11,3 | 1,6 | 3,9 | 12 500 | 496 / 972 |
| VIII | 36,6 | 26,8 | 17,8 | 2,1 | 5,6 | 23 700 | 752 / 1 199 |

Erzeuger = Gebäude über alle Waren zusammen (Holz und Stein zählen beide). Kalibriert auf das
Zweitstat-Team.

**Kostenfaktor je Ära:** 1,5 = Stadt wächst nicht (1 Gebäude je Ware), 1,8 bis 1,9 = moderat,
2,0 = 38 Erzeuger in Ära VIII, 2,3 = 102 Erzeuger und die Monster reichen nicht mehr.

**Fläche** (Zellen, mit 40 % Wege): Ära I ~850, Ära VIII ~1 800, das Zweifache. Das
Start-Grundstück hat 576 Zellen (24 × 24 = 16 Plots). Ein Building Plot ist 6 × 6 = 36 Zellen
(`kPlotSize`, seit 2026-12-21). Bedarf: Ära I ~24 Plots (+8), Ära VIII ~50 Plots (+34), also
rund 4–5 neue Plots je Ära.

**Bauzeit.** Mit ×1,25 je Ära reichen 2 Bauplätze bis Ära VIII (2,0 nötig). Mit ×1,45 steigt
der Bedarf auf 5,6. Vorschlag Bauplätze: 2 / 2 / 3 / 3 / 4 / 5 / 5 / 6.

**Lager.** Regel: Lager ≥ max(12 h Produktion, teuerste Stufe × 1,1). Ab Ära VII bestimmt die
teuerste Stufe. Die Lagerkurve muss etwa ×24 von Ära I bis VIII wachsen (Erzeuger ×19).

**Monster.** Nachschub (6,5 Fänge am Tag + Eier, ~10,8 am Tag) liegt in allen Ären rund 60 %
über dem Bedarf. Der Überschuss geht in die Box und wird ausgewildert (Gold).

**Gebäudezahl.** ~16 in Ära I, ~45 in Ära VIII (ohne Häuser). Spezialisten sparen ein Drittel
der Erzeuger.

## 6. Erweiterbarkeit

Eine neue Ära ist eine Datenzeile: Ware mit `refined_from`, Erzeuger, Manufaktur, Band mit 10
Stufen je Familie, Pfad-Knoten mit Plot-Belohnung, Boss. Neue Berufe oder Boni sind zusätzliche Tags, kein
Umbau. Zwei Tests: jede Zutat hat einen Erzeuger in derselben oder früheren Ära; kein Code
nennt eine Ära oder Ressource beim Namen.

## 7. Easy to learn, hard to master

- **Easy:** drei Regeln (Stat → Gebäude, Pyramide, Plots), Soll/Ist-Balken im Gebäude.
- **Hard:** Platzierung nur als Layout-Puzzle (Wege, Platz), nie als Bonus; Teamzuweisung (Rucksack über ~700
  Plätze, Auto-Zuweisen ist gut, aber nicht optimal), Engpass in der Pyramide finden, Typ-Bonus
  am passenden Gebäude, Bauplätze und Lager als Rhythmus.

## 8. Risiken und ungeprüfte Annahmen

1. Neue Familien starten bei Stufe 1 und holen auf. Das ist nur angenommen.
2. Monster-Level der Arbeiter = Ära-Kappe angenommen.
3. Erzeuger-Ertrag wächst stark mit der Stufe: wenige hoch gelevelte Gebäude schlagen viele
   niedrige.
4. Der 10-%-Raten-Abstand je Ware ist geraten und der wichtigste Messhebel.
5. Gold, Meisterpunkte, Wunder und Energie sind nicht gerechnet.
6. Kein Live-Durchlauf. Pflicht je umgebauter Ära.

## 9. Entscheide des Users (2026-12-24)

1. Stats bleiben, keine Berufe/Sterne. Keine Ringe, **keine Positionsboni**.
2. **Plots als Belohnung der Pfad-Map** (die vorhandenen 6×6-Plots): Boss + 3–4 Zwischenknoten,
   ca. 5 je Ära. Der Pfad wird um die neuen Ären erweitert.
3. Ära-Aufstieg **nur durch den Boss**. **Keine Weltfunde/Essenzen.**
4. Erste Umsetzung **Ära I + II**. Ära II "alles Notwendige, nur rechnerisch" (Daten, keine neue Art).
5. Dazu: Stat-Hebel für Dienstgebäude, Lager-Regel, Bauplätze 2 → 6, Box + Auswildern.
6. Bestehende Accounts: **Siedlung zurücksetzen, Monster behalten.**

Annahmen, solange nichts anderes gesagt wird: Pyramide nur mit der direkten Vorgänger-Ware,
Kostenfaktor 1,9 und Bauzeitfaktor 1,45 ab Ära II, Glas = Sand + Stahl.

## 10. Umsetzungsstand (2026-12-24)

Im Code (alle Tests angepasst, `test/pyramid_economy_test.dart` neu):

| Schritt | Stand | Wo |
|---|---|---|
| Pyramide (Baustoff N = Baustoff N−1 + Rohstoff N, 1:1) | fertig | `goods_definitions.dart` |
| Kosten ab Ära II ×1,9, 40 % Baustoff / 60 % Holz+Stein, kein eigener Rohstoff-Preis | fertig | `_rosterCost`, `kEraCostStep` |
| Bauzeit je Ära-Band 1,45 | fertig | `Dials.bandTimeStep` |
| Ära II freigegeben, Ziegelei `refinery_e2` (Platzhalter-Optik, Effekt `frame`) | fertig | `kReservedEras = {}`, `building_effects.dart` |
| Pfad bis Battle 38 (Ära I + II) mit Plot-Belohnungen (6 + 5) und Ära-II-Freischaltungen 21–36 (Handelszentrum bleibt ungegated) | fertig | `kLastPathBattle`, `kPlotRewardBattles`, `kBuildingUnlockBattle` |
| Stat-Hebel: Bauhütte K 300, Zucht K 250, Hospital mult 0,002 | fertig für Ära I+II | `dials.dart`, `building_effects.dart` |
| Lager: Lagerhaus hält Lehm und Ziegel | fertig | `building_effects.dart` |
| Bauplätze 2 → 6 | war schon so (Basis 2 + Halle +1, L10, L30, L55) | `builder_camp` |
| SQL: Siedlung zurücksetzen, Pfad Ära II, Plot-Belohnungen | geschrieben, **nicht angewendet** | `supabase/aufbau_pyramide_2026-12-24.sql`, `building_roster.sql` |

Offen:
- ~~Box + Auswildern~~ **fertig (2026-12-24):** Fang und Schlüpfen sind nie mehr durch volle Häuser blockiert.
  Die Box ist abgeleitet (`boxedIdsFor` im CreaturesController): Monster über der Wohnkapazität, Team vor
  Arbeitern vor Reisenden vor Stärke. Boxmonster kämpfen nicht (`_isBattleReady`) und lassen sich nicht
  zuweisen (`assignCreatureToWorkshop`). Die Kopfzeile zeigt "N in box". Auswildern zahlt Gold
  (`kReleaseGoldPerLevel` 0,5 × Stufe × (1 + Seltenheitsstufe)). Boxmonster sind in der Expeditions-, Zucht- und Arbeiterauswahl
  gesperrt (Zuweisen zeigt "In box"). Offen: eigene Box-Ansicht im Housing-Screen.
- **Fleisch:** bleibt ohne Erzeuger (der Metzger wurde am 2026-12-23 bewusst gelöscht). Fleisch kommt nur als
  Pfad-Belohnung (jeder fünfte Kampf). Heilen und Zucht zahlen reichstes Gut zuerst, Fisch reicht.
- **Stat-Hebel pro Ära skalieren.** K ist ein fester Wert; ab Ära III würde der Hebel überschießen
  (Allrounder-Crew 52 % ab Stufe 20, 94 % bei Stufe 80). Spätere Ären brauchen K je Ära.
- **Lager-Kurve ab Ära VII** (teuerste Stufe bestimmt die Größe).
- **Ära-I-Neumessung** mit dem Simulator und ein Live-Durchlauf Ära I → II.
- Ära III bis VIII: Namen im Code sind mittelalterlich, aber Köder, Items und Gebäude für Kaffee/Tee/Parfum
  müssen noch umbenannt werden.

### Messung Ära I nach den Änderungen (2026-12-24)
`sim_aera1_seats.js`, 30 Läufe je Starter, Aktiv: Bosssieg Feuer 7,9 / Wasser 6,5 / Pflanze 7,8 Tage
(vorher 8,5 / 6,8 / 7,8). Ära-I-Kosten und -Zeiten sind unverändert, die Stat-Hebel wirken im Simulator
noch nicht. Ära II ist nur gerechnet (pyramide3.js), nicht simuliert und nicht live gespielt.

### Nachtrag 2026-12-24 (alles, was ohne Live-Daten geht)
- **Stat-Hebel je Ära:** `kEraStatScale` (1,6 je Ära, `kStatCurveEra` wird beim Laden und beim Ära-Aufstieg gesetzt)
  skaliert K für Bauhütte und Zucht und teilt die Heil-Punkte. Eine gleich gute Crew kürzt in jeder Ära gleich viel.
- **Lager:** keine Änderung nötig. Das Lagerhaus wächst ×1,25 je Stufe und liegt ab Stufe 20 weit über jeder Einzelstufe.
- **Boxmonster:** gesperrt in Expedition, Zucht, Arbeiterauswahl; Housing-Kopf zeigt "in box".
- **Tests:** ganze Suite grün (1 727). `building_rotation_test` nutzt `workshop` statt dem gelöschten `warehouse`.
- **Nicht gemacht (braucht Art oder Live-Daten):** Namen/Icons für Ära III–VIII (Brot, Bier, Käse brauchen neue
  Icons), echte Optik für Ära II, Live-Durchlauf Ära I → II.
