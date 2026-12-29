# Balancing-Referenz

Single Source of Truth für alle Zielwerte. Werkzeuge (Balance-Simulator,
Kampf-Monte-Carlo, Stat-Budget-Validator) prüfen die Ist-Werte **gegen dieses
Dokument** — geändert wird zuerst hier, dann im Code.

Stand: 2026-07-16 · Anker vom User festgelegt. Kampf-Design zuletzt 2026-12-05 (§4e), Nachmessung Arten/Starter/Fang 2026-12-09 (§4f), Kampagnen-Kurve 2026-12-09 (§4g).

## Gildenturm, Gildenmarken, Wiederholungen (2026-12-06)

Warum: nach den 20 Kampagnenkämpfen gab es nichts mehr zu kämpfen, und Expeditionen brauchen Laufen. Der Turm ist endloser Kampfinhalt ohne Schritte, nur für Gildenmitglieder. Migration `0075_guild_tower.sql`, Code `lib/features/guild/guild_tower.dart`.

| Stellschraube | Wo | Wert | Begründung |
|---|---|---|---|
| Marken pro Kampf | `kTowerFightMarks` | 1 | Eine Marke je Versuch, beim BEGINN abgebucht (App schliessen gibt keinen Gratis-Versuch) |
| Marken-Zufluss | `_marks_sync` (SQL), `kMarksCap` | 1 pro Stunde bis 12 | Ein Vorrat von 12 = eine Sitzung, danach Warten. Ein voller Vorrat sammelt keine Zeit an. Neue Spieler starten mit 12 |
| Turm-Etage | `towerEnemyLevel` | Lv 5 + 1 pro 2 Etagen, Boss alle 10 (+Boss-Bonus) | Etage 11 = Lv 10 = Ära-1-Limit: der Turm läuft einem Team am Limit von selbst davon, die nächste Ära öffnet ihn weiter. Gegner immer weniger als die eigene Gruppe |
| Turm-XP | `kGuildTowerXpFactor` | ×1.5 der Kill-XP | Über dem Ära-Limit verfällt XP ohnehin, der Bonus hilft nur Monstern darunter |
| Wiederholung Kampagne | `kReplayXpFactor` | ×0.4 | Einzelspieler ohne Gilde bleiben nicht stecken, aber Wiederholen schlägt den Turm nicht. Erster Sieg zahlt voll |
| Wochenbelohnung Turm | `guild_tower_claim` | 15 Gold je Etage; 3/6/10 Marken ab 10/25/50 Etagen | Einmal pro Woche, für abgeschlossene Wochen |
| Gildenpunkte | `guild_tower_end` | +2 je 5. Etage | Klein gehalten: Stufe 10 braucht 8000 Punkte |
| Tagesaufträge | `_guild_daily_ensure` | 3 Siege → 2 Marken, 3 Hilfen → 2, 5 Etagen → 3 | Pro Spieler und Tag, Lohn sofort |

**Nicht gemessen.** Alle Zahlen oben sind aus den Formeln hergeleitet. Offen: mit dem balance-systems-Agenten im echten Spiel prüfen, ob der Boss von Kampf 20 mit Lv 7–8 noch machbar ist und ob Faktor 6 plus Turm genug trägt.

## 1. Anker (Spielgefühl, entschieden)

| Anker | Ziel |
|---|---|
| Era-I-Abschluss (aktiver Spieler, täglich) | **~5–7 Tage** |
| Ressourcen-Split passiv (Gebäude) / aktiv (Expeditionen) | **≈40 % / 60 %** |
| Normaler Kampf (3er-Team vs. gleichstarkes Wild) | **~4–6 Aktionen**, ~10–25 % Team-HP-Verlust |
| Fang-Tempo (Commons, aktiver Tag) | **~5–8 / Tag** |

Annahmen: „aktiver Spieler" = ~20–30 min aktives Spielen + mehrfaches
Einchecken; Energie-Uptime ≈ 100 % (Energie-Pool: 5000 Schritte = 100 %, 10 000 = 125 %; 100 % reichen 24 h, 125 % reichen 30 h — Dials `energyFullSteps`, `energyFullHours`).

## 2. Abgeleitete Tagesziele (Era I)

**BP: GELÖSCHT.** Forschungspunkte, der Tech-Tree und die BP-Kosten der
Evolution existieren nicht mehr (`kFallbackTechDefs`, `kEvolutionBaseCostBp`,
`kBpPerResearchPowerHour` sind alle weg): Technologien sind **Orte auf der Karte**
— hinreisen, Prüfung gewinnen, freigeschaltet — und Evolution kostet nur noch
Level. Das ganze BP-Tagesziel, das hier stand, ist damit gegenstandslos; es blieb
als Rechnung stehen, die niemand mehr nachrechnen kann.

**Holz/Stein — neu abgeleitet am Schrittmodell (Balance-Lauf Aufbau 2026-11-28).**
Die alte Rechnung (Gebäude + Ära-Aufstieg 1000/800 ≈ 5 000/4 000 → 14 Holz/h
passiv) ist an drei Stellen überholt: der Ära-Aufstieg kostet seit 2026-09-05
nichts mehr (der Bosssieg auf Knoten 20 hebt die Region), die Burg produziert
selbst 20 Holz + 20 Stein/h, und jede Produktion läuft über den
**Energie-Pool** (Schritte). Was jetzt gilt:

- **Ausgaben Ära I** (Live-Roster, „voll ausgebaute" Ära-I-Siedlung: alle
  Einzelbauten auf Ära-Kappe 3, 2 Holzfäller + 2 Steinbrüche auf L5, je ein
  grosser auf L3, 6 Hütten, 2 Lager L3) ≈ **10 500 Holz / 7 300 Stein**, Bauzeit
  zusammen nur ~12 h. Über 6 Tage ≈ **1 750 Holz / 1 220 Stein pro Tag**.
- **Energie bestimmt den passiven Anteil.** Multiplikator = Poolstand/100,
  Abfluss 100 %/24 h, Boden 0 → ein Tag aus einem vollen Pool liefert nur
  ~12–13 effektive Stunden. Gemessen (Sim, Schritte bei 4 Check-ins
  gutgeschrieben): **6 000 Schritte/Tag ≈ Ø 82 %**, 10 000 ≈ 93 %,
  **3 000 ≈ 5 %** (kleine Gutschriften laufen fast sofort leer — die Kurve ist
  quadratisch, nicht linear). Ohne Schritte steht die Siedlung nach 24 h.
- **Ära-I-Kappe 10 (User 2026-12-16):** alle Ära-I-Gebäude gehen schon in Ära I
  bis Stufe 10 (Monsterlevel-Limit ebenfalls 10). Die Kappe 3 in der Rechnung
  oben ist damit nur noch der **Anker-Stand**, nicht mehr die Obergrenze: die
  Kosten/Zeiten pro Stufe sind unverändert (×1,5 / ×2 pro Stufe), Stufe 1–3
  kosten also wie bisher, Stufe 4–10 sind der lange Schwanz (Stufe 10 ≈ ×38
  Kosten, ≈ 2 Tage Bauzeit; alle zwölf zivilen Gebäude auf 10 ≈ das 24-fache
  einer Kappe-3-Siedlung). Der Ära-Aufstieg kostet nichts (Bosssieg), die hohen
  Stufen blockieren ihn also nicht. Live-Werte: `supabase/era1_building_level_10_2026-12.sql`.
  Neu gemessen ist das noch nicht.
- **Anker Städteausbau:** die volle Ära-I-Siedlung soll für einen aktiven
  Spieler (6 000 Schritte, 20–30 min/Tag) erst **gegen Tag 5–7** bezahlbar
  sein, nicht vorher — sonst gibt es ab der Ära-Mitte nichts mehr zu wollen.
- **Pro Arbeiter:** ein stationiertes Monster darf pro Stunde **nicht mehr**
  bringen als dasselbe Monster auf einem Sammel-Trip (~1,2 Holz/h je
  Gathering-Punkt, Ø-Monster ≈ 20–25 Holz/h), sonst ist Sammeln sinnlos.
  Daraus: **Produktions-mult 0,5** (Ø-Monster mit Produktion ~20–35 → 10–18/h
  nominal, ×0,82 Energie). **Überholt 2026-11-28b:** jedes Gebäude hat jetzt
  eine energiefreie Grundrate, der Arbeiter ist mit mult **0,2** der Bonus
  obendrauf — siehe §11.
- **Split 40/60 ist mit dem Schrittmodell nicht erreichbar.** Ein Sammel-Spot
  erscheint erst, wenn ein fertiges Gebäude dieselbe Ressource produziert
  (`resourcesProducedBy`) — Stein also erst nach dem ersten Steinbruch. Werte
  kommen aus `gather_defs` (Holz 1 200 / Regen 120 h⁻¹, Stein 1 000 / 100 h⁻¹),
  nicht aus den `area_defs`-Spots. Es gibt einen Expeditions-Slot; Arbeiter
  wachsen dagegen linear mit der Sammlung (5–8 Fänge/Tag × je ein Posten).
  Ergebnis: passiv ~73 % auch mit mult 0,5 (s. §10 Offene Folgen).

| Mess-Stand (Sim, 6 000 Schritte, 3 Kämpfe/Tag, 5 Seeds) | mult 2 (bis 2026-11-28) | **mult 0,5** |
|---|---|---|
| Passiv Holz / Stein pro Tag (Ø Tag 1–6) | 6 160 / 4 570 | **1 880 / 1 400** |
| Aktiv Holz / Stein pro Tag | ~1 050 / ~190 | ~880 / ~350 |
| Passiv-Anteil | 90 % | 73 % |
| Überlauf an der Lagerkappe pro Tag | ~7 800 | ~1 300 |
| Volle Ära-I-Siedlung bezahlbar ab | **Tag 4–5** | **Tag 6** |
| 1 Starter (Prod. 36) im L1-Holzfäller | 72/h nominal (live gemessen: HUD 21 → 96/h) | 18/h nominal |

**Fänge.** 5–8 Commons/Tag = ~2 Jagden à 3 Funde (je ~72 min + Reise) bei
~85–90 % QTE-Erfolg für Commons. Konsequenz: Basis-Slots (2) sind knapp → Slots
kommen heute vom **Scout Post** (`expeditionSlots`-Effekt, Ära I), nicht aus
einem Tech-Baum. **Folge-Baustelle:**
Release-/Verwertungs-Mechanik (5–8/Tag füllt Housing schnell).

**Kampf-Umrechnung.** „4–6 Aktionen": gleichstarkes Wild stirbt nach ~4–6
Treffern des Teams → Wild-EHP ≈ 5 × Ø-Teamschaden pro Aktion. Bosse (+20 %
Stats) ≈ 8–10 Aktionen. Messgröße im Monte-Carlo: Median-Aktionen bis Sieg,
Siegquote (Ziel ≥ 95 % bei gleichem Level, ~50 % bei Level +8 = nächste Stage).

## 3. Stat-Budget-Framework

**Skala-Anker (TIER 1, User 2026-07-17):** Gesamt-Base-Budget und Growth sind
FESTE Pro-Rarität-Werte, Growth = Base ÷ 30. Die Tabelle unten ist der
HISTORISCHE Anker; massgebend sind seit 2026-07-24 die Live-Werte in
`kSpeciesBalance` (`models/species_balance.dart`), die `budgetBaseTotal` /
`budgetGrowthTotal` lesen. Die frühere Konstante `kBaseBudgetByRarity` war
eine zweite, abgedriftete Kopie und wurde 2026-09-21 entfernt.

| Rarität | Base | Growth (= Base ÷ 30) |
|---|---|---|
| Common | 270 | 9,00 |
| Uncommon | 280 | 9,33 |
| Rare | 290 | 9,67 |
| Epic | 300 | 10,00 |
| Legendary | 310 | 10,33 |

> **Spread KOMPRIMIERT (User 2026-07-17)** von 270→390 auf **270→310 (+10/Stufe)** —
> „seltene nur ein bisschen besser, fast alle Monster nützlich". Legendary = nur
> 1,15× Common ≈ ~1,5× Kampfkraft, also schlägt ein Level-Vorsprung den
> Rarität-Bonus (früher 1,44× → Lv30-Common gewann nur 1% vs Lv10-Legendary;
> jetzt 100% bei +10 Levels, Sim-geprüft). Zusätzlich **Combat-Floor 45–60%** im
> `rollBudget` (war 35–80%) → kein reines Kampf-Nietenmonster mehr.

Der Default-**Split** ist combat:work = **180:190** (`kDefaultCombatShare` ≈ 0,486)
— d. h. ein Common verteilt ~131 Base auf die 4 Kampf-Stats (HP/ATK/DEF/SPD) und
~139 auf die 10 Nicht-Kampf-Stats (8 Work-Roles + carry + catchRate). Nur der
Split ist frei, die Summe pro Rarität fix.

> **Änderungen 2026-07-17:** (1) `energy` als Stat **entfernt** (Kampf läuft über
> Aktionspunkte, §4a), `catchRate` ist **Nicht-Kampf-Utility** wie `carry`
> (`isWorkRole` false, wählbar als Work-Priorität). (2) Base/Growth sind jetzt
> **feste Pro-Rarität-Totals** (oben) statt `370 × budgetMultiplier`. Die alte
> `budgetMultiplier`/`kRarityBudgetBonus`/`kTierBudgetBonus`-Formel ist WEG.
> Der **Region-Tier-Soft-Gate (+20 %/Tier) entfällt vorerst** — die Werte sind
> die Tier-1-Spezifikation; Tier 2 wird später definiert (aktuell nutzt jeder
> Tier die Tier-1-Werte). ⚠️ Common-Base fiel 370→270 → Kampf-Stats ~27 %
> kleiner; **Combat-Kalibrierung (§4a) via ⚗️ Combat Lab neu prüfen.**

**Kampf-Archetypen** (`CombatArchetype`, je Summe 180 — vier isolierte +
Mischformen, User 2026-07-17):

| Archetyp | HP | ATK | DEF | SPD |
|---|---|---|---|---|
| Allrounder | 60 | 40 | 40 | 40 |
| Bulwark (HP) | 90 | 30 | 40 | 20 |
| Berserker (ATK) | 40 | 90 | 25 | 25 |
| Guardian (DEF) | 45 | 25 | 90 | 20 |
| Sprinter (SPD) | 40 | 30 | 20 | 90 |
| Tank (HP+DEF) | 75 | 25 | 60 | 20 |
| Bruiser (HP+ATK) | 65 | 65 | 30 | 20 |
| Glaskanone (ATK+SPD) | 35 | 70 | 20 | 55 |
| Skirmisher (schneller Angreifer) | 45 | 55 | 25 | 55 |
| Duelist (DEF+SPD) | 45 | 30 | 60 | 45 |

> **Seit 2026-11-29b bekommt jeder Archetyp einen eigenen Kampfbudget-Faktor**
> (Guardian 1,38 … Skirmisher 0,91, Allrounder 1,00) — „gleiche Summe" machte
> die Wand-Archetypen chancenlos (Guardian 7 % im Rundlauf). Tabelle und
> Herleitung §4d. Die Gewichte oben bestimmen weiter nur die *Form*.

**Zivile Archetypen** (10, `CivilArchetype`): Generalist, Träger, Sammler,
Produzent, Handwerker, Baumeister, Züchter, Mediziner, Händler, Quartiermeister.
Der Fokus-Stat bekommt `kCivilFocusShare` = **40 %** des 190er-Budgets, der Rest
verteilt sich gleichmässig. `quartermaster` ist mit dem Stat `logistics` am
2026-07-26 verschwunden und am **2026-07-30 zurückgekommen** — diesmal mit einem
eigenen Gebäude (Lager), s. §Lager. Der Editor nutzt heute aber v. a. **Work-Prioritäten**
(bis zu 3 Stats), nicht die Zivil-Archetypen. catchRate wird so als Priorität
gewählt (der „Fänger" ist eine Work-Priorität, kein Kampf-Archetyp mehr).

**Alles lebt in `creatures/services/stat_budget.dart`** — Audit
(`auditStatBudget`) und Bauer (`buildArchetypeCurves`) lesen dieselben
Pro-Rarität-Totals (`budgetBaseTotal`/`budgetGrowthTotal`), können also nicht
auseinanderdriften. Der Spezies-Editor wendet Archetypen per Knopf an; ein Test
prüft alle Kombinationen auf exaktes Budget. **Archetypen verteilen um und
bekommen ihren Budgetfaktor (§4d) — damit wird keiner stärker, sondern alle
gleich stark.** Nur die Rarität ändert die Summe (Tier-2-Skalierung TBD).

**Seltenheit als Power-Achse** (User 2026-07-17): Base 270→390 (Legendary ≈
1,44× Common), Ratio wie die alte +0/8/18/30/45 %-Kurve, aber jetzt absolute
Fixwerte statt Multiplikator. ⚠️ Base skaliert Power ~**kubisch** (§4c): Legendary
× 1,2 Boss-Elite ≈ 1,73 — knapp unter der ~1,8-Grenze, ab der der Region-Boss
unschaffbar wird. Ein Test wacht darüber.

## 4. Stellschrauben-Inventar (die Dials)

| Dial | Datei | Ist | Status |
|---|---|---|---|
| Grundproduktion leerer Gebäude (`idleBasePoints` / `idleBaseGrowth`) | Dials (Settlement → Grundproduktion), `BuildingDef.idleProductionAt` | **20 Punkte / +30 %/Level** (neu 2026-11-28b) | Jeder Posten, der eine Lagerware macht, arbeitet auch LEER: pro Level-1-Platz wie ein Monster mit 20 Punkten × Posten-mult, in Handelswert (Fisch 1/3,5). Läuft in Echtzeit, **nicht energiegebunden**, auch bei K.O.-Crew. Monster sind der Bonus obendrauf (× Energie). Herleitung §11 |
| WorkshopRole.mult (Holz/Stein-Posten) | building_effects (+ Live `building_defs.effects`) | **0.2** (war 2, 2026-11-28: 0.5, 2026-11-28b: 0.2) | Small/Large Wood Camp, Small Quarry, Large Quarry. Bei 2 brachte EIN Starter im L1-Holzfäller 72 Holz/h — 3,6× die ganze Burg und mehr als derselbe Starter auf einem Sammel-Trip; die volle Ära-I-Siedlung war ab Tag 4 bezahlbar. Live-Wert per `supabase/balance_aufbau_2026-11.sql`. Herleitung §2 |
| WorkshopRole.mult (Fisch/Fell-Posten) | building_effects | 0.5 | unverändert |
| WorkshopRole.mult (research/crafting) | building_definitions | 30–40 | Skala dokumentieren |
| kBuildPointsForHalfTime | building_definitions | 140 (war 100) | **Bauzeit-Kurve (2026-07-26 umgebaut, K 2026-09-28 angehoben).** Bau-Punkte sind keine Sekunden-Währung mehr, sondern kaufen **% Kürzung** auf die angeschriebene Bauzeit: `cut = P / (P + 140)`. 0 Punkte = −0 %, d. h. die eingetragene Zeit ist die echte Zeit und eine unbesetzte Baustelle steht **nicht** mehr still. 140 P = −50 %, 560 P = −80 %, 1260 P = −90 % — abflachend, aber **ohne Deckel** (gleiche Begründung wie beim Breeding-Cap: sonst wird Aufstufen ab einem Punkt wertlos). K war 100, bis ein Bericht (User 2026-09-28: Stat 114 im Breeding schon −66 %) zeigte, dass ein einzelner starker Arbeiter zu dominant war; siehe kBreedingK unten für dieselbe Rechnung am schlimmeren Fall. `kBuildSecondsPerPoint` / `kHallBuildPointsPerLevel` und der 20-Punkte-Eichwert sind ersatzlos weg. |
| Bau-Punkte (Arbeiter + passiv) | building_definitions / settlement_controller | Builder Camp mult 0.5 | Jeder Punkt zählt 1:1, egal woher. Arbeiter: Stat × mult × Stufenfaktor — das mult ist der Dial „Bau-Punkte pro Statpunkt" (10 = 1 Statpunkt → 10 Punkte). Passiv: ein `production`-Effekt mit Schlüssel `construction` landet roh als Punkte im selben Topf. Gegen die Kurve oben prüfen: mit mult 0.5 macht ein Bauarbeiter mit Stat 114 57 Punkte → −29 % (K=140). |
| kGatherRefStat / kTravelSeconds | gather_math | 25 / 300 | gegen Trip-Ziele prüfen — Anreise ist seit 2026-09-11 FLACH (keine Gefahrenstufe mehr, siehe Zeile darunter) |
| kTradeBaseHours / kTradeSpeedForHalfTime | trade_caravan | 2 h / 100 | **Handel ist eine Expedition (2026-07-26).** Ein Handel wird nicht mehr über die Theke abgewickelt: er lädt eine Karawane. `speed` (Σ der mitgeschickten Monster) kürzt die Reise über dieselbe abflachende Kurve wie Bauzeit/Breeding — `cut = S/(S+100)`, 0 Speed = volle 2 h, 100 = 1 h, 400 = 24 min, kein Deckel. `carry` deckelt die Ladung über die **bestehenden** `unitsPerCarry`-Dials, ein Tausch ist durch **beide** Beine begrenzt (hin **und** zurück). Preise bleiben Sache des Trade Centers (`tradeDiscount` = Gebäudestufe + stationierte `trade`-Arbeiter) — die Karawane ändert **wann** und **wieviel**, nie den Kurs. Scout Post (travelMult) und Warehouse (carryMult) wirken mit. Der Item-Shop bleibt bewusst sofort. |
| Trip-Verstärker-Posten | building_definitions | mult 0.002–0.003 | Jeder Posten liest den Wert, den er verstärkt: Scout Post → `speed`, Warehouse → `carry`, Smokehouse → `gathering` — **nicht** `logistics` (der Stat war 2026-07-26 genau deswegen gelöscht). DB-Zeilen mit `stat:"logistics"` werden in `WorkshopRole.fromJson` **nach Posten** aufgelöst, nicht per flachem Rename; seit 2026-07-30 gilt das nur noch für diese drei Trip-Keys, sonst meint der Name wieder den echten Stat. |
| Lager-Posten (`logistics`) | building_effects | Storehouse 10 je Ware, Gold Vault 40, je +25 %/Stufe | **Lager beherbergen Monster (2026-07-30, User).** Jeder Punkt `logistics` eines stationierten Monsters wird zu Lagerraum, **pro Ressource einzeln einstellbar** (`WorkshopRole.mults`, nach Ressourcen-Id; `mult` ist nur noch der Fallback für Waren ohne eigenen Dial). Die Dials kommen aus den `storage`-Effekten DESSELBEN Gebäudes — was das Lager nicht hält, bekommt keinen Raum. Deshalb 40 im Vault: der hält nur Gold, der Storehouse gibt allen vier Waren ihren eigenen Betrag. Raum ist **gebäudelokal** (`storageRoomPosted(b, resource)`), landet also NICHT in `workshopPower` — sonst würde ein Vault-Arbeiter den Storehouse verbreitern. Der Stat wächst standardmässig nur 10 + 1/Level: ohne Budget-Neuverteilung in Species-Budget sitzt jede Spezies auf dem Default. |
| Spot-Yields/Capacity/Regen | area.dart (+ area_defs DB) | s. Fallbacks | gegen 150–250/Trip prüfen |
| kCaptureHuntOptions / kCaptureBaseSeconds | capture_math | 1 Jäger, 1 Fund pro Jagd (2026-12-26), rarityBias 0.8–2.2, Level +0…+3 (seit 2026-12-22: Schritte = Qualität, nicht Menge) | passt zu 5–8/Tag |
| Scout Post: `huntOptions` / `expeditionSlots` | building_definitions | 1 +{2,3,5,7} / 1 +{4,8} | **Ersetzt die gelöschten Feature-Unlocks (2026-07-26).** Das ganze `unlockedFeatures`-System ist weg — Jagdlängen und Expeditions-Slots kommen jetzt aus dem **Scout Post** (dafür von Ära II auf **Ära I** gezogen), Zucht aus der Zuchthütte, Evolution allein aus dem **Level**. Beide Effekte sind ZÄHLER mit `levelSteps`, nicht die +50 %/Stufe-Ertragskurve. Stufe 1 → 2. Jagd + 1 Slot; alle sechs Jagdlängen ab Stufe 7, 3 Extra-Slots ab Stufe 8. `maxCount: 2` → zwei Posten stapeln. |
| QTE (BaseSeconds/Window/Slow/Hits) | capture_math | s. Konstanten | Erfolgsquote Commons ~85–90 % |
| catchHpThreshold | capture_math | 0.70…0.12 | ok, im Playtest prüfen |
| ~~Gefahrenstufe / Risiko-System~~ | ~~expedition_risk~~ | — | **Komplett gelöscht (2026-09-11, User).** Keine Area hatte je etwas anderes als den Default — die ganze Dimension (Areas' `dangerLevel`, die Verletzungs-/K.O.-Casualty-Würfe auf Trips, der Beuteverlust dadurch, die "±pro Gefahrenstufe"-Fangquote) tat in der Praxis nie etwas. `expedition_risk.dart` ist weg, `rarityWeights`/`biasedRarityWeights` nehmen keinen Danger-Parameter mehr, `kTravelSeconds` ist jetzt flach pro Trip. Der Legendary-Bias-Koeffizient (rareBias→Gewicht) wurde bei der Gelegenheit von ×2.2 auf ×0.6 gesenkt: ein 24h/12-Find-Hunt lag vorher bei ~87 % Chance auf mind. 1 Legendary, jetzt bei ~24 %. |
| wildLevelForStage / Boss ×1,0 (seit 2026-12-05 nur über das Level) | dungeon.dart / combatant | 5+8·(s−1) | via Monte-Carlo |
| CombatEngine.damageScale | combat_engine / CombatTuning | 0.55 | ✅ kalibriert (5 Akt. @ 3v1 gleich, level-stabil); jetzt Live-Dial im Dev-Tool ⚗️ Lab |
| CombatTuning.defenseWeight | combat_tuning | 1.0 | atk/(atk+def·w): >1 Def zählt mehr, <1 Angriff dominiert; Live-Dial ⚗️ Lab |
| kMaxHitHpFraction (Oneshot-Sperre) | Dials `maxHitHpFraction` | **0 = aus** (Doku korrigiert 2026-12-09) | War 0,5 als „harte Garantie" (User 2026-07-17); seit 2026-08-29 ein Dial mit Default **0 = keine Grenze** (User: „es soll keine Grenze geben" — bei grossem Level-Abstand landete jeder Move auf derselben gekappten Zahl). Live nicht gesetzt, also aus. Die Messgrösse „Treffer ≥ 50 % max-HP aus Vollleben" bleibt als Warnlampe in den Proben |
| ⚔️ KAMPFMODELL: Feld + Bank | combat_engine | `fieldSlots` = 3 | **Seit 2026-07-27 kämpfen bis zu 3 Monster pro Seite GLEICHZEITIG** (User: "wie in einem jrpg … sie tauchen in der Rundenleiste auf"), der Rest wartet auf der Bank und rückt bei K.O. nach (Gegner auto, Spieler per Picker). Ersetzt das 1v1-Reservemodell von 2026-07-17, in dem eine Vierergruppe vier aufeinanderfolgende Duelle war. Freiwilliger Switch kostet keine RUNDE, nur AP. ⚠️ Die alten symmetrischen 3v3-Anker sind gelöscht — via ⚗️ Combat Lab neu einstellen |
| Wilde Movesets: nur „ehrlich bezahlbare" Moves | combatant.dart `_wildMoveset` | Moves mit echtem AP-Preis ≤ AP-Vorrat der **aktuellen** Stufe | **2026-11-29 (Balance-Lauf Systeme).** Wilde nahmen die 3 STÄRKSTEN lernbaren Moves, und die Stufen-Kappung (`_capToStage`) drückte jeden Start-Move auf 4 AP — live haben alle 51 Moves `unlock_stage` 0 (`supabase/set_ability_unlock_stages.sql` nie angewendet). Ergebnis: jedes Lv-1-Wild trug Power-95–115-Moves (Inferno, Gaia's Wrath, Blitzschlag, Aderlass …) für 4 AP; 15–35 % aller Treffer aus Vollleben lagen ≥ 45 % max-HP (Sperre 50 %). Jetzt fieldet ein Wilder nur, was seine Stufe zum vollen Preis zahlen kann; die Kappung bleibt für **trainierte** Spieler-Moves (User 2026-07-19). Messung Knoten 1/2: Sieg 61→85 % / 72→90 %, grosse Treffer 15→9 % / 33→12 % |
| KI: nicht sparen, wenn der Treffer jetzt reicht | combat_engine.dart `performAutoAction` 3b | — | **2026-11-29 (Live-Test).** Die Auto-KI spart AP für einen klar stärkeren Move („builds AP…"), auch wenn ein bezahlbarer Treffer das Ziel JETZT umwirft. Kampf 3 live auf Auto: Tidelord Lv 5 sparte Zug um Zug für Splash, die doppelt so schnelle Shadowmouse (Lv 3) traf ihn K.O. — 0 eigene Treffer; derselbe Kampf manuell: **ein** Attack, Sieg, ★★★, 74 % HP. Jetzt: erreicht der beste bezahlbare Move (mind. Attack) die Rest-HP des Ziels, wird nicht gespart. **Zweite Hälfte 2026-11-30:** unter 45 % HP mit einer Heilung im Kit spart die KI nicht mehr (die gesparten AP flossen jeden Zug in die Heilung, dann wurde wieder gespart: Heilen/Sparen/K.O. ohne Treffer in 32–37 % der Kämpfe), und ein Treffer, der das Ziel jetzt umwirft, geht vor Notheilung und Buff. Live-Tidelord (echte Gene) gegen Knoten 3, Auto, 500 Kämpfe: Start 100 % HP Sieg 89→**97 %**, 74 % HP 67→**94 %**, 50 % HP 59→**77 %**. Test `auto_ai_heal_bank_test.dart` |
| Fähigkeits-EFFEKTE (Dauer + Wert) | ability_defs-Zeile (Dev: Fähigkeit → Effects) | 0 = Katalog-Default | **Pro Fähigkeit einstellbar seit 2026-07-30 (User).** Die Zahlen lagen als globale Konstanten in `status_effects.dart` — jeder Burn im Spiel war derselbe Burn. Jetzt trägt jeder Effekt seine eigene **Dauer** und seinen eigenen **Wert**; `0` heisst weiterhin Katalogwert, darum hat sich an keiner bestehenden Fähigkeit etwas geändert. Der Wert ist immer ein **positiver Bruchteil** („wieviel"): Schaden/Zug bei Burn+Poison, verlorene Speed bei Frost, Zugausfall-Chance bei Fear, verlorene Treffsicherheit bei Blind, gewonnener Stat beim Buff. Ein Effekt pro Familie (Status/Debuff/Buff/Heal/Lifesteal/Selbstkosten) — mehr könnte die Engine nicht anwenden. **Nicht** authorbar bleiben: Burns −20 % ATK, Frosts 10 % Zugausfall, Poisons +2 pp/Zug-Steigerung; die Form sagt sie aber explizit an |
| Power → AP Umrechnung | Dials (Monster → AP · Kosten) | Power pro AP 13, Boden 1, Buff-Boden 1, Prio 15 | **Alles Dials seit 2026-07-30** (vorher: `13` und `15` als Literale in der Formel, also genau die Zahlen, die jeden Preis bestimmen, nicht von aussen veränderbar). Kosten = (totalPower + Prio × PrioPower) ÷ PowerProAP, geklammert auf [Boden, AP-Vorrat der Endform]. Der **Buff-Dial ist ein BODEN**, kein Festpreis mehr — sonst war er für jeden Buff mit Effekt wirkungslos. Beide Böden 2026-09-08 auf **1** gesenkt (User: „damit es einige [Buffs/Debuffs] mit nur 1 AP gibt") — ändert nichts an bereits teureren Moves, senkt nur die Untergrenze für wirklich schwache. ⚠️ Über `kMaxPricedPower` (= 8 AP × 13 = **104 Power**) ist der Preis am Anschlag und jede weitere Stärke gratis; `AbilityDef.isOverPricedOut` meldet das, und die Form sagt um wieviel. Gleiches gilt für die Stufen-Kappung: ein zu starker Move als **Startfähigkeit** kostet nur 4 AP — die Form warnt jetzt auch hier |
| Effekt-POWER (→ AP) | ability_effects.dart `powerCoefficient` | 200 / 40 / 70 | **Jeder Effekt hat einen Powerwert (User 2026-07-30: „damit es vergleichbar wird mit den AP").** Power = Wert × Dauer × Chance × Koeffizient, negativ bei Selbstkosten. Drei Koeffizienten: **200** = bewegte HP (Anteil einer Lebensleiste), **40** = ein gebogener Zug (Speed/Treffer/ATK/DEF/Zugausfall), **70** = ein Anteil DIESES Treffers (Lifesteal/Rückstoss). Anker (bis 2026-09-08): Power 40 = Standardangriff = 3 AP — seit dem **PIN** unten gilt der Anker nur noch für generische Moves, nicht mehr für Attack selbst. Ersetzt die alten Pauschalen (+8 Status, +8 Debuff, +20 Lifesteal) **und den 4-AP-Deckel für Statusmoves** — der machte längere/stärkere Effekte gratis. Ein Standard-Status bei 30 % Chance ≈ 9 Power, also fast wie früher; ein 9-Züge-Burn mit 25 %/Zug kostet jetzt 8 AP. `AbilityDef.totalPower` ist die Summe, die Dev-Form zeigt sie pro Effekt und als Rechnung |
| Standardangriff: 2 AP (fest) | Dials.basicAttackApCost, combatant.dart/combat_engine.dart | 2 (war 3) | **2026-09-08 (User: „attack soll so balanciert werden, dass es nur 2 AP kostet").** Bis dahin war Attacks Preis eine REINE KALIBRIERUNGS-KOINZIDENZ: `apCost` stand auf 0 (auto), und `kBasicAttackPower` (40, fixe Konstante) war so gewählt, dass 40÷13≈3 exakt den Dial traf. Ein Dial-Wechsel allein hätte das auseinanderlaufen lassen — jetzt trägt Attack (die echte DB-Zeile UND beide Code-Fallbacks) einen EXPLIZITEN `apCost: kBasicAttackApCost`, unabhängig von Power/PowerProAP. Schaden/Power von Attack (40) bleibt unverändert — nur der Preis sank. Ein generischer Power-40-Move preist weiterhin über die normale Formel (≈3 AP), NICHT über diesen Pin |
| Neue billige Support-Moves | `supabase/add_cheap_support_moves.sql` | 5 neue, je 1 AP | **2026-09-08, gleicher User-Wunsch.** 3 schwache Selbst-Buffs (spurt/deckung/anheizen: 20 %, 1 Zug — bewusst schwächer als die bestehenden kampfrausch/zeitdruck/panzerung, die bei ihrer 2026-09-08 angehobenen Stärke weiter 3 AP kosten) und 2 „Growl"-artige 0-Schaden-Debuff-Moves (einschuechterung/stolperfalle: 60 % Chance, 20 %, 2 Züge). Alle NEUTRAL (jedes Monster lernbar), alle ERGÄNZEND — nichts an den bestehenden, stärkeren Buffs/Debuffs wurde verändert |
| Neue Effekte (Pokémon-Anleihen) | ability_effects.dart, Migration 0032 | — | **2026-07-30.** `sleep` (Hauptstatus, 85 % Zugausfall, 2 Züge — der schwerste Zugfresser, darum kurz), `attackDown`/`defenseDown` (Sekundär-Debuffs à la Growl/Screech — vorher konnte man nur Zugzahl senken, nie Härte), `regen` (HP/Zug auf dem Anwender, tickt im gleichen Upkeep wie ein DoT), `recoil` (Rückstoss, kann den Anwender selbst K.O. schlagen). Alle mit Power/AP-Preis wie oben. `attackDown`/`defenseDown`/`blind` waren bis 2026-09-08 von KEINEM Monster benutzt (nur die Engine existierte) — seit `supabase/add_ability_variety.sql` tragen 8 bestehende „Stark"-Moves (eine pro Typ) einen davon |
| Buff-/Debuff-Stärke & Dauer | Dials (Monster → Effekte · Buffs & Debuffs) | Armor/Haste/Slow/Expose 40 %, Rage/Blind/Weaken 35 %, Dauer je 3 Züge | **Angehoben 2026-09-08 (User: „Buffs und Debuffs sollen sich wirklich lohnen").** Vorher feste Konstanten in `status_effects.dart` (25-30 %, 2 Züge) — jetzt Dials, gelesen als `1 ± GameTuning.i.raw(...)`. Nur der KATALOG-Default steigt; eine Fähigkeit mit eigenem `self_buff_value`/`inflict_debuff_value`/`*_turns` bleibt unverändert. Bewusst NICHT umgesetzt: Stacking (Neu-Anwenden frischt weiterhin nur die Dauer auf) — würde die AP-Bepreisung bei variabler Stapeltiefe und die „ein Effekt pro Familie"-Regel aufbrechen. **2026-12-05 (§4e):** Buffs mit Ziel `allAllies`/`ally` landen jetzt wirklich auf dem Team bzw. dem bedürftigsten Verbündeten (vorher immer nur auf dem Anwender); die Fähigkeiten tragen ihre eigenen Werte (meist 3 Züge), der Katalog bleibt Rückfall |
| Mehrfachtreffer (Cleave/Serienangriff) | ability_defs.extra_hit_chance/extra_hit_same_target, Migration 0043 | 0 = einfacher Treffer, max. 3 Treffer | **2026-09-08 (User: „nicht nur 1 gegner treffen sondern 2 oder 3… mit jedem Treffer sinkt die Chance").** Nach dem 1. Treffer wird `extraHitChance` bis zu 2× gewürfelt — Treffer 3 braucht also `extraHitChance²`, sinkt also automatisch. `extraHitSameTarget=false` = **Cleave** (ein weiterer LEBENDER Gegner, tut allein nichts extra), `true` = **Serienangriff** (dasselbe Ziel erneut). Bepreisung folgt demselben Power-Modell: `totalPower += power×Chance + power×Chance²` — kein neuer Umrechnungs-Dial nötig. `CombatEngine._resolveOneHit` ist der EINE Treffer-Resolver, den sowohl der Haupttreffer als auch jeder Extra-Treffer aufrufen |
| ⚡ AP AKTIONSPUNKTE (statt Energie) | creature_enums + Dials (Monster → AP) | Vorrat 4/6/8, Regen 2/3/4 (Doku korrigiert 2026-12-05; Code seit 2026-09-07) | **Vorrat pro EVOLUTIONSSTUFE, Rest bleibt liegen** (User 2026-07-20; nicht level-abhängig): zu Beginn jedes eigenen Zuges kommen die Regen-AP dazu, gedeckelt auf den Vorrat — kein Vollauffüllen, alles darüber verfällt. Start: wer zuerst dran ist 2 AP, alle anderen 3. Angriff 2 AP (40 Power, typlos), Switch 2 AP (zahlt das ABGEHENDE Monster, das eintretende regeneriert nicht), Buff 2 AP, sonstige Fähigkeit 2–8 AP aus `AbilityDef.resolvedApCost`. Ein Zug endet erst, wenn die günstigste Aktion nicht mehr bezahlbar ist — oder per «End Turn», was den Rest anspart. Das `energyCost`-Feld ist gelöscht, Fähigkeiten kosten nur AP. **Seit 2026-12-05 (§4e)** trägt jede Fähigkeit einen expliziten AP-Preis UND eine Stufe (`unlock_stage`); vorher stand live jede auf Stufe 1, und `Combatant._capToStage` kappte darum jede 6–8-AP-Fähigkeit eines Spielers auf 4 AP |
| catchRate (Fang) | capture_math | — | NUR noch Fenster-Breite (kQteMaxWidthBonus +120%, kQteWindowCatchK 100), NICHT Ring-Tempo. Zählt das AKTIVE Monster beim Fang, nicht die Gruppe → Catcher einwechseln (User 2026-07-17) |
| kWildStatMult (nicht-Boss-Wilde) | combatant.dart | 0.95 (war 0.85, User 2026-11-30: etwas härter) | Nur Battle-Stats; gefangene behalten volle Gene. 3v1-Fangkampf gleiches Lv ≈ 100 % / ~17 % HP (nach Budget-Umstellung 2026-07-17) |
| kCaptureWildStatMult (nur Fang-Kämpfe) | capture_math | 0.75 | ×0.85 Wild-Malus ≈ 0.64 gesamt. Fangen ist QTE-Skill-Check, der Kampf davor nur der Hebel (User-Report 2026-07-17: Oneshots durch STAB×Typ×Crit-Stack bis 4,5×). Achtung: Stack kann Oneshots bei Off-Budget-Spezies weiterhin erlauben — Budgets via authoring ⚖️ fixen |
| xpToNextLevel (Faktor·L^Exponent) | xp_balance (Dev: ⚖️ → XP) | 6 · L^2.5 | Level-Tempo an Stage-Tempo koppeln. Seit 2026-07-26 dev-authorbar statt konstant — der Reiter zeigt zu jeder Kurve die XP UND die Stunden pro Level |
| Kill-XP (Faktor·Stufe^Exponent) | xp_balance (Dev: ⚖️ → XP) | **6** · L^1.8, Boss ×3 (**Faktor 9 → 6 am 2026-12-06**, Live-Wert per `supabase/balance_kill_xp_factor_6.sql`: die Kampagne soll ein Monster ca. 2 Level unter dem Ära-Limit lassen, den Rest holt der Gildenturm. Schätzung aus den Formeln, nicht gemessen: Faktor 9 → Lv 9 von 10 nach Kampf 20, Faktor 6 → ca. Lv 8. Exponent: war 1.3 seit 2026-07-29, angehoben 2026-11-02; Live-Wert Exponent per `supabase/balance_kill_xp_1_8.sql`) | **Kampagnen-Probe 2026-11-02**: jeder Pfadkampf einmal, XP auf die Gruppe verteilt, Ø ×1.25 Sterne. Bei 1.3 lag das Team bei Kampf 30 auf Lv 9 gegen Lv-15-Gegner, bei Kampf 57 auf Lv 14 gegen Lv 32 (60–85 % HP-Verlust pro Kampf, Auto-Kampf verliert). Bei 1.8: Kampf 1–10 identisch, Kampf 30 Lv 13/15, Kampf 57 Lv 21/32 — der Rest kommt aus Jagden und Training. Kills pro Level wachsen weiter mit L^0.7, also kein Schneeball. |
| ~~Kill-XP alt~~ | — | 9 · L^2.3, Boss ×6 | Was ein besiegtes Monster NACH SEINER STUFE zahlt, summiert über das Gegnerteam und auf die eigene Gruppe aufgeteilt. Seit 2026-07-26 authorbar — DIE Schraube fürs Level-Tempo, weil Kämpfen der Hauptweg ist. Der Reiter zeigt dazu „Siege bis zum Level-Up" |
| kTrainingXpPerHour (Training Grounds) | xp_balance (Dev: ⚖️ → XP) | 250 | Die HÖHERE der zwei automatischen Raten; Trainee produziert NICHTS (Opportunitätskosten). ~1,3 h/Level @ Lv5, ~7,6 h @ Lv10, ~1,8 d @ Lv20, ~5 d @ Lv30 — Kämpfen bleibt der schnellste Weg (40→100→250 am 2026-07-17) |
| workPerHour / workLevelGrowth (Arbeit) | xp_balance (Dev: ⚖️ → XP) | 10 XP/h, ×1,05 pro Gebäudestufe | EIN Wert für JEDES Gebäude mit Monster-Slots (User 2026-07-30: „Jedes Gebäude, welches Monster anstellt soll EP geben. Jedes Gebäude gibt genau gleich viel EP"). Wachstum bewusst schwach („nicht sehr stark"): ×1,6 auf Stufe 10, ×2,9 auf Stufe 24 — primäre EP-Quelle bleibt Kampf/Training. Ersetzt den per-Gebäude-`xp`-Effekt, der auf 11 Ära-I-Gebäuden lag und auf ~40 späteren mit Arbeitsplätzen NICHT |
| ~~per-Gebäude `xp`-Effekt~~ | — | GELÖSCHT 2026-07-30 | War pro Gebäude einstellbar und darum pro Gebäude anders — Lehmgruben, Raffinerien und Spezialgebäude ab Ära II zahlten gar nichts. Regel jetzt in `CreaturesController.xpRatePerHour`, Zahl in `XpConfig.workPerHour`; DB-Zeilen mit `xp` werden beim Laden verworfen |
| ~~kPassiveXpPerHour~~ / ~~eraXpMultiplier~~ | — | GELÖSCHT 2026-07-26 | Der pauschale Arbeits-Floor und der Ära-Aufholfaktor sind weg (User: „das braucht es nicht"). Seit 2026-07-30 zahlt jeder Arbeitsplatz wieder etwas — aber als EINE settlement-weite Rate, nicht als Floor pro Gebäude; eine spätere Ära zahlt mehr, weil ihre Monster höherstufig sind, nicht wegen eines Multiplikators |
| breedHours / hatchHours (pro Seltenheit) | species_balance (Dev: ⚖️ → Breeding) | **16/32/64/128 h** (Code = live seit 2026-07-29; die alte Zeile sagte 4/6/8/16) | ZWEI getrennte Uhren seit 2026-07-26 (Paarung im Breeding Hut, Ausbrüten in der Hatchery), gleich vorbelegt. Der Reiter rechnet Wunschdauer → nötige Power |
| kBreedingK (Halbwertspunkt) | Dials `breedingK` | **35 000** (live und Code seit 2026-11-30, `supabase/balance_expedition_2026-11-30.sql`; Doku nachgeführt 2026-12-09) — davor 260, davor 60 | **Stand 2026-11-30:** Ein Gebäude fasst später ~20 Monster; ein Top-Monster auf Max-Stufe soll ~4,5 % kürzen, 20 davon ~65 %, nie über 90 % (`kMaxTimeCut`). In Ära I kürzt ein Brüter damit praktisch nichts (Stat 50 → 0,14 %): Zucht dauert die nackte Rarität-Zeit (gewöhnlich 16 h Paarung + 16 h Brut). Achtung: `balance_alles_2026-11-29.sql` setzte noch 260 — der Block ist dort seit 2026-12-09 auskommentiert, damit ein zweiter Lauf den neuen Wert nicht überschreibt. Historie: | Arbeiter-Beschleunigung: Power = Σ(breeding-Stat × Rollen-mult × Stufenfaktor); Ersparnis = P/(P+260). KEIN Deckel mehr (2026-07-26, vorher −50 %) — nur abflachend: Power 260 = −50 %, 1040 = −80 %, 2340 = −90 %; Dauer geht gegen 0, wird aber nie 0. Der Deckel machte Gebäudestufen ab dem zweiten Brüter wertlos. **K angehoben 2026-09-28** (User-Report: ein einzelner Brüter mit Stat 114 war bei K=60 schon −66 %, und die Rolle hat mult 1 — Power IST der Stat — sodass über 10 Brüter die Dauer fast auf 0 drückten; bei K=260 macht derselbe Stat-114-Brüter ≈−30 %, zehn davon ≈−81 %). |
| Gebäude-/Era-Kosten, researchSeconds (=bpCost×72) | building/tech/era defs | — | gegen 5–7-Tage-Anker |
| buildingYieldFactor (Gebäude-Level) | building_definitions | 1+0.5·(L−1) | Ertrag/Boni pro Level: L5 = ×3. Skaliert workshopPower, Housing, buildSpeed/queue-Boni |
| buildingCostGrowth / buildingTimeGrowth (globale Kurve) | Dials (Code-Default), `BuildingDef.costFactor`/`timeFactor` | **×1,35 / ×1,8 pro Level** (2026-12-16, §13; davor ×1,5 / ×2,0 seit 2026-11-28b; vorher pro Gebäude 1,3 bzw. 1,3/1,55 in `metadata`) | Jedes Gebäude ohne eigenen Faktor folgt der Kurve — neue/umbenannte Gebäude automatisch. Ein im Gebäude-Datensatz bewusst gesetzter Faktor gilt weiter (und nur der wird gespeichert). Herleitung §11 |
| baseBuildSlots / baseQueueSlots / Builders Hall `buildSlots`, `queueSlots` | Dials / building_effects | Bauslots **1** / Queue **0** / Builders Hall **+1 / +1 ab L1**, weitere auf L4/10/30/55 (Slots) und L8/18/40/70 (Queue) | 2026-12-29 (User): am Start nur ein Bauplatz und keine Warteschlange, erst der Builder gibt mehr. Endwerte wie zuvor (6 Baustellen, 5 Queue). Die Builders Hall kommt erst mit Kampf 14, Ära I wird dadurch langsamer (nicht neu gemessen). |
| Scout Post `expeditionSlots` | building_effects | **2 auf L1**, +1 auf L4/20/40/60 (max. 6 je Post, seit 2026-12-22 über Stufe 1–80 verteilt; Monster-Plätze 1 + 19 Stufen = 20) | 2026-11-28b, Split Richtung 40/60. Basis-Pool bleibt 0 (User 2026-07-29: Scout Post ist die ganze Quelle; live steht er auf 1) |
| kFreeBuildingLevelCap / kMaxBuildingLevel | building_definitions | 5 / 10 | Level 1–5 ohne Forschung. kMaxBuildingLevel ist seit 2026-07-26 nur noch der DEFAULT für Defs ohne eigene `maxLevelPerEra` — eine authorierte Stufenzahl (z. B. 21) gilt wirklich, und alle per-Level-Effekte inkl. `slotSteps` skalieren mit hoch |

### Kampf-Kalibrierung (2026-07-16, per Monte-Carlo abgeschlossen)

Ursprünglicher Befund: Pokémon-Basis `((2·L/5+2)·Power·ATK/DEF)/50+2` machte
Kämpfe zu lang (Schaden zu niedrig vs. HP) und level-instabil (Level-Faktor
wuchs 7×, HP nur 2,7× → 16→7 Aktionen Drift); der reine ATK/DEF-Quotient
neutralisierte den Stat-Growth beider Seiten → Action-Economy dominierte
alles (3v1 trivial selbst bei −8; 3v3 = 80–89 % HP-Verlust bei 73–83 %).

**Fix (implementiert):**
- Neue Basis `(Power/40)·ATK·(ATK/(ATK+DEF))·damageScale + 2` — ATK trägt
  den Growth (Kampflänge level-stabil), DEF = %-Mitigation, Gaps wirken in
  beide Richtungen. Dial: `CombatEngine.damageScale = 0.55`.
- Wilde (nicht-Boss) kämpfen mit `kWildStatMult = 0.95` (combatant.dart) —
  nur Battle-Stats, gefangene behalten volle Gene. Boss bleibt ×1,2.

> **3v3-Anker GELÖSCHT (User 2026-07-17):** die alten symmetrischen
> „alle-gegen-alle"-Anker sind weg; nur der **3v1-Fangkampf** bleibt als Anker
> (Team von 3 gegen 1 Wild), und die Monte-Carlo-Probe testet nur noch
> enemyCount=1.
>
> ⚠️ Das *Modell* ist seit 2026-07-27 nicht mehr 1v1 — bis zu **3 Monster pro
> Seite** stehen gleichzeitig im Feld (s. Zeile «KAMPFMODELL» oben). Dieser
> Absatz behauptete beides gleichzeitig.

**Kalibrierter Ist-Stand (= neue Anker, gemessen — nach Budget-Umstellung
2026-07-17 neu geprüft):**

| Matchup | Ergebnis |
|---|---|
| 3v1 gleiches Lv (Fangkampf) | ~100 %, **~4 Aktionen**, ~17 % HP — im Anker-Bereich |
| 3v1, Team −8 | ~94 %, ~5 Akt., ~26 % HP |

Bewusste Abweichungen von den ursprünglich abgeleiteten Ankern: 3v1-Verlust
liegt UNTER 10–25 % (ok — Multi-Fund-Jagden ketten Kämpfe), und −8 heißt
nicht ~50 % Siege, sondern hohe Kosten (besseres Spielgefühl als Münzwurf).
Level-Sensitivität ist bei linearem 2,5 %-Growth SYSTEMISCH mild — große
Sprünge kommen designgemäß aus Evolution (Stufen-Bonus), Seltenheit und
Zucht, nicht aus Leveln allein.

### 4b. Kleine Teams & Dungeon-Länge (2026-07-16, Region-Redesign)

Der Start ist seit dem Region-Redesign **1v1** (Team-Größe ist selbst
tech-gegatet) — die Kampf-Kalibrierung (§4a) lief aber für 3er-Teams.
Nachgemessen (Team Lv5, Wilde Lv5, Boss Lv11 +20 %):

| Matchup | Sieg | HP/Kampf |
|---|---|---|
| 1 vs 1 | 100 % | **55 %** |
| 2 vs 1 | 100 % | 13 % |
| 2 vs 2 | 100 % | 42 % |
| 2 vs Boss | **24 %** | 95 % |
| 3 vs 1 | 100 % | 5 % |
| 3 vs 2 | 100 % | 18 % |
| 3 vs 3 | 100 % | 39 % |
| 3 vs Boss | 100 % | 41 % |

**Entscheidende Einsicht:** Ohne Heilung im Run summieren sich die HP-Kosten —
die Leiter-Länge ist damit *kein* freier Parameter. Zwei Blocker gefunden und
behoben:

1. **Tech-Gate war unmöglich**: `[1,1]` = 55 % + 55 % → der Starter stirbt im
   zweiten Kampf. → **`kTechDungeonPackSizes = [1]`** (ein Trial, danach heilen).
2. **Region-Dungeon war ein Deadlock**: `[1,2,2,3]`+Boss kostet selbst ein
   3er-Team 5+18+18+39+41 = **121 %** — und `team_size_3` ist Era II, also
   *hinter genau diesem Boss*. → **`kRegionDungeonPackSizes = [1,2]`** (2 Kämpfe
   + Boss), machbar für ein hochgeleveltes 2er-Team (Lv12-2er vs Boss: 100 % /
   13 % HP), unmöglich für ein frisches — korrektes Meilenstein-Gating.
3. **Kein Heil-Gebäude existierte** (nur die Konvention-ID): HP sind persistent
   ohne Regeneration → jeder Kampf drainte dauerhaft. → **Healing Hut als
   ungegateter Start-Content** (Gating hätte deadlockt: kein Heilen → Gate-Kampf
   nicht schaffbar → Heilung nie freischaltbar).

### 4c. Budget skaliert ~kubisch — die wichtigste Balancing-Regel

**Ein Budget-Multiplikator ist KEIN linearer Machtregler.** Er hebt HP, Angriff,
Verteidigung *und* Tempo gleichzeitig — vier multiplikative Vorteile (länger
überleben, härter treffen, weniger einstecken, öfter handeln). Gemessen
(2 Monster Lv10 gegen 1 Gegner Lv10):

| Gegner-Budget | Siegquote des 2er-Teams |
|---|---|
| ×1.00 | 100 % |
| ×1.20 | 98 % |
| **×1.40** | **15 %** |
| ×1.70 | 0 % |

**Ein Gegner mit +40 % Budget schlägt zwei gleichstufige Monster.** Jede
scheinbar kleine Prozentzahl hier ist also ein massiver Eingriff.

**Seltenheits-Kurve (User-Entscheid 2026-07-16):** „je seltener, desto mehr
Punkte" → **+0/8/18/30/45 %**. Legendary ×1.45 ≈ „zwei gewöhnliche Monster
wert". Ein erster Versuch mit +70 % machte den Region-Boss (ein Legendary,
plus ×1.2 Elite) **unschaffbar — 0 % selbst für ein Lv20-Team**.

**Boss-Machbarkeit mit den finalen Werten** (Boss = 1.45 × 1.2 = **1.74**;
Elite-Bonus bleibt, User-Entscheid):

| 3er-Team | Lv11 | Lv14 | Lv17 | **Lv20** | Lv24 |
|---|---|---|---|---|---|
| Siegquote | 3 % | 12 % | 54 % | **99 %** | 100 % |

Der Region-Boss verlangt also ein **gelevelltes 3er-Team (~Lv20)** — korrekt
für ein Ära-Gate. In der Praxis leichter, da die Simulation **Evolution nicht
abbildet** (Evolution I liegt in Era I und ist ein echter Power-Sprung).

> **Bug 2026-11-29 (behoben): wilde Legendäre kämpften auf der Lair-Kurve.**
> Seit 2026-11-07 nähert sich ein *eigenes* Legendäres asymptotisch einem
> Maximum (`LegendaryMath.equivalentLevel`: Lv 20 ≙ Lv 61). `Combatant.fromSpecies`
> rechnete die Stats eines **wilden** Bosses über dieselbe Instanz-Formel — der
> Lv-20-Solarion auf Knoten 20 kämpfte also mit Lv-61-Werten ×1,2 (HP 138,
> ATK 166, SPD 179). Gemessen (Live-Knoten, 200 Kämpfe): Viererteam Lv 16 → 0 %,
> Lv 28 → 0 % (nur Boss: 2 % / 21 %). Jetzt: ein **Wilder auf Level L kämpft auf
> Level L** (lineare Formel); die Lair-Kurve gilt nur für eigene Legendäre.

**Daraus folgt zwingend:** `team_size_3` musste von Era II nach **Era I**
wandern — ein 2er-Team schlägt den Boss bei *keinem* Level, und Era II liegt
hinter genau diesem Boss (sonst: Deadlock).

### 4d. Stat-Profile & Starter-Fairness (Balance-Lauf Systeme 2, 2026-11-29b)

Rohdaten + Probe: `docs/qa/balance/2026-11-29b/` (`probe2_test.dart.txt`,
Live-Dumps aus `2026-11-29/`, echte CombatEngine). Drei Messungen: **R1** jede
Live-Art mit ihrem echten HP/ATK/DEF/SPD-*Profil* auf das gleiche Budget gesetzt
(1v1 Rundlauf, nur Attack — misst nur die Verteilung), **R2** die echten Arten
mit Genen/Moves/Typ, **G** die Archetyp-Tabelle aus §3.

**Warum Spezialisten verlieren (Ursache, nicht Dial):** jeder Stat wirkt
*multiplikativ* (Züge × Schaden × Ausdauer), und bei gleicher Summe ist ein
Produkt am grössten, wenn es ausgeglichen ist — Allrounder/leicht gemischte
Profile gewinnen strukturell. Dazu zählen die Stats ungleich viel (Elastizität
bei ATK = DEF): **ATK 1,5 · HP 1 · SPD 1 · DEF 0,5** — ATK steckt doppelt im
Schaden (`ATK·ATK/(ATK+DEF)`), DEF halb. Live-Profile: HP-/DEF-lastige Arten mit
ATK < 15 % (Nightblade, Sparkit, Cinderhawk, Thornwood, Snowmote) gewinnen
0–12 %, Korrelation Anteil→Sieg HP −0,66, DEF −0,68, ATK +0,47, SPD +0,57.

**Geprüfte Formel-Dials** (beide neu, Dial-Defaults in `combat_tuning.dart`, **ausgeliefert
neutral** — identische Ergebnisse wie vorher, Test `combat_formula_dials_test.dart`):
`ctbSpeedExponent` (Züge ∝ Tempo^e) und `defenseRefBlend` (Mitigation misst
gegen einen Level-Referenzwert statt den eigenen Angriff → ATK zählt linear).

| Option (e · Blend · defenseWeight) | R1 Streuung (sd) | R1 im Band 35–65 % | G Guardian / Tank / Skirmisher | Boss Knoten 20 (Lv 12 vs 4× Lv 10) |
|---|---|---|---|---|
| 1 · 0 · 1 (**Ist**) | 27,6 | 8/30 | 7 / 18 / 96 % | 53 % |
| 0,7 · 0 · 1 | 26,8 | 11/30 | 7 / 18 / 92 % | 69 % |
| 0,5 · 0 · 1 | 26,9 | 10/30 | 8 / 27 / 85 % | 77 % |
| 0,7 · 1 · 1 | 24,8 | 9/30 | 8 / 22 / 85 % | 92 % |
| 0,5 · 1 · 1 | 23,9 | 9/30 | 9 / 34 / 78 % | 96 % |
| 0,7 · 1 · 2 (Schaden ×1,5 ausgeglichen) | 24,3 | 8/30 | 8 / 25 / 83 % | — |

**Ergebnis:** kein Dial bringt die Archetypen ins Band 35–65 % (Guardian bleibt
7–9 %, weil 90 DEF bei Elastizität ≤ 0,75 nie 25 ATK + 20 SPD aufwiegen). Der
Referenz-Blend halbiert zudem den Wild-Malus ×0,85 und den Boss-Bonus ×1,2 auf
der Angriffsseite (Boss 53 → 92–96 %) — er bräuchte eine Neukalibrierung von
`wildStatMult`/`bossStatMult`. **Darum bleiben beide Dials neutral.**

**Umgesetzt (User-Freigabe 2026-11-29): Kampfbudget pro ARCHETYP gewichtet.**
Erster Versuch — lineare Punktpreise pro Stat (HP 0,8 · ATK 1,2 · DEF 0,6 ·
SPD 1,0 Budgetpunkte pro Statpunkt, so freigegeben) — gemessen und **verworfen**:
ein Preis skaliert einen Stat für ALLE Monster gleich, also bleibt das
Verhältnis Guardian : Allrounder (90 : 40 DEF) dasselbe. Ergebnis Guardian 6 %,
Skirmisher 95 %, und jeder Kampf doppelt so lang (3v1 Lv 5: 5 → 10 Aktionen),
weil alle mehr DEF und weniger ATK hatten. Mathematisch: bei multiplikativen
Stats hängt der Grenznutzen eines Budgetpunkts nicht vom Preis ab, nur von der
Elastizität. Was wirkt, ist ein **Budgetfaktor je Archetyp**
(`kCombatArchetypeBudgetFactor`, `stat_budget.dart`): eine Verteilung auf den
schwächer zählenden Stats bekommt mehr Punkte. Startwert aus der Iso-Power-
Bedingung Π Anteil^w gleich für alle (Stat-Gewichte w: HP 1 · ATK 1,5 · DEF 0,5
· SPD 1,3 — mit den freigegebenen Gewichten 0,8/1,2/0,6/1,0 als w: Guardian 26 %,
Sprinter 82 %), dann drei gemessene Korrekturen:

| Archetyp | Faktor | Rundlauf Lv 10 vorher → nachher | Lv 3 / Lv 20 nachher |
|---|---|---|---|
| Allrounder | 1,00 | 74 → 54 % | 59 / 55 % |
| Bulwark | 1,21 | 28 → 58 % | 47 / 50 % |
| Berserker | 1,00 | 62 → 46 % | 59 / 59 % |
| Guardian | 1,38 | 7 → 54 % | 46 / 62 % |
| Sprinter | 1,03 | 67 → 53 % | 61 / 51 % |
| Tank | 1,26 | 18 → 61 % | 59 / 55 % |
| Bruiser | 1,05 | 53 → 50 % | 51 / 55 % |
| Glaskanone | 0,91 | 91 → 65 % | 54 / 68 % |
| Skirmisher | 0,91 | 96 → 58 % | 59 / 57 % |
| Duelist | 1,10 | 43 → 53 % | 61 / 43 % |

Allrounder = 1 → die Anker (§4a, Allrounder-basiert) bleiben: 3v1 Lv 5 5 Akt.
4 % HP, Wild +8 7 Akt., Boss Lv 11 9 Akt. Würfeln (`rollCurves`,
`buildCurves`, `buildArchetypeCurves`), Budget-Prüfung und die
„Fix"-Normalisierer rechnen den Faktor mit (Archetyp aus der Verteilung
abgeleitet). Wer den Faktor ändert, muss die Arten neu würfeln.

**Alle Arten neu gewürfelt** (`supabase/balance_alles_2026-11-29.sql`):
jede Art behält Rolle (Archetyp, Prios, Früh-/Spätstarter) und Arbeits-Stats,
nur die Kampf-Stats sind neu (jitter 0,35, Seed 20261129; Starter exakt ohne
Zufall). Übersicht `docs/qa/balance/2026-11-29b/rerolled_overview_*.txt`.

| Messung (echte Arten, Gene, Moves) | vorher | nachher |
|---|---|---|
| Starter-Spiegel Lv 1/5/10 Infernoclaw | 38/41/42 % | 46/48/49 % |
| … Tidelord / Vineguard | 52/52/51 · 61/59/61 % | 50/50/50 · 55/52/52 % |
| Infernoclaw gegen 10 Commons Lv 10 (Sieg / HP-Verlust) | 71 % / 60 % | 91 % / 35 % |
| Epic-Schnitt im Arten-Rundlauf Lv 10 (Min–Max) | 68 % (35–83) | 55 % (47–73) |
| Pfadknoten 1–19 (mit Pfad-SQL) | 95–100 % | 98–100 % |
| Boss Knoten 20 allein Lv 12 | 53 % | 99 % → **Boss + 1 Begleiter: 73 %, 15 Akt., 55 % HP** (Pfad-SQL angepasst) |
| 1v1 Common Lv 5 gegen Wild +8 | 39 % | 28 % |

Die verworfene Einzel-Korrektur (Infernoclaw ATK↔DEF tauschen, Spiegel 43–49 %)
ist im Neuwürfeln aufgegangen; ihre SQL-Datei wurde gelöscht (nie angewendet).

**Evolution an die Ära-Kappe (User-Freigabe 2026-11-29):** Stufe 2 lag bei
Uncommon/Rare/Epic auf Lv 21–30 (Ära III), nur Commons entwickelten sich vorher.
Jetzt Stufe 2 in Ära II: Epic 18–20 (Infernoclaw/Vineguard 18, Tidelord 20),
Rare 16–20, Uncommon 14–15; Stufe 3 behält den Abstand von 25 Level (Lv 39–45,
Ära IV–V). Commons (7–15 / 25–36) und Legendäre (Level = Gebäude) unverändert.
Gleiche SQL.

**Seltenheitskurve (User 2026-12-28, Max-Level 80; ersetzt den Absatz darüber,
sobald `supabase/balance_seltenheit_2026-12-28.sql` ausgeführt ist):** Stufe 2 / 3:
Common 7–15 / 22–32, Uncommon 18–24 / 36–44, Rare 27–33 / 48–55, Epic 36–42 /
58–65, Legendary 48–50 / 72–75.

### 4e. Kampf-Design: Fähigkeiten, AP, Buffs/Debuffs (combat-designer, 2026-12-05)

User-Auftrag: „Legendäre stärker, aber alle Fähigkeiten sinnvoll, Buffs und
Debuffs wichtig, Abwechslung, viel für den Trainer zu optimieren."
Werkzeug: `docs/qa/combat/2026-12-05/` — `design.js` ist die EINE Quelle der
Fähigkeiten-Tabelle (erzeugt `ability_defs_after.json` und
`supabase/balance_kampf_2026-12-05.sql`), `combat_probe_test.dart.txt` misst
gegen die echte Engine, `ability_inventory.md` ist das Inventar.

**Befund vorher (live 2026-12-05):**
- JEDE Fähigkeit stand auf `unlock_stage` 0. `Combatant._capToStage` kappt den
  Preis eines Spieler-Moves auf den Vorrat seiner Lernstufe → alle 6–8-AP-
  Ultimates kosteten Spieler 4 AP und gewannen 80–100 % der Duelle gegen
  Attack. Der eigentliche AP-Haushalt war ausser Kraft.
- Buffs landeten IMMER auf dem Anwender, egal welches Ziel die Fähigkeit
  nannte; Regen eines Heil-Moves ebenso. Ein „Team-Buff" war unmöglich.
- 11 Status-Arten hatten keine einzige Fähigkeit (Gift, Freeze, Petrify,
  Paralyse, Soaked, Dazzled, Schlaf, Verwirrung, Regression, Regen, Rückstoss).
- Riders bewegten die Siegchance < 3,3 Pp; 14 von 50 Fähigkeiten wurden in
  keinem optimierten Build gewählt.
- Falsche Texte: „Acts first" (Priorität holt nur den NÄCHSTEN eigenen Zug
  30 % näher), Bite „crit chance (not yet simulated)", Tsunami „slows".

**Regeln seither:**
1. *AP-Ökonomie.* Ein Zug endet erst, wenn nichts mehr bezahlbar ist; der
   Durchsatz ist also AP pro Zug (Regen 2/3/4). Messgrösse: Schaden-Äquivalent
   pro AP. Attack (40 P, 2 AP, typlos) = 20/AP ist die Rückfallebene; jeder
   getypte Schadens-Move liegt mit STAB (×1,5) darüber, die 8-AP-Ultimates
   bei ≈ 26–29/AP. Vorher lagen die 4-AP-„Mid"-Moves mit 18,75/AP UNTER
   Attack und waren tot.
2. *Stufe = Preis.* Jede Fähigkeit hat einen expliziten AP-Preis und eine
   Stufe, die ihn bezahlen kann: Stufe 1 ≤ 4 AP, Stufe 2 ≤ 6, Stufe 3 ≤ 8.
   Ein ausgerüsteter Move über der Stufe des Monsters bleibt gelernt, wird
   aber nicht ins Kampf-Deck gelegt (`Combatant._equippedMoves`).
3. *Riders zählen.* Status/Debuffs mit ≥ 50 % Chance oder sicher, meist 3
   Züge; Buffs 3 Züge. Heilchance eines Hauptstatus (Dials
   `statusCureChanceBase/Step`) 0,12/0,12 → 0,06/0,10, damit ein Status
   im Schnitt seine Dauer erlebt (User-Regel „jede Runde grösser" bleibt).
4. *Typ-Identität* (je Typ Offensiv / Debuff / Support / Utility):
   Feuer = Offensive (Brand, Rage-Selbstbuff „Kindle", grösster Nuke);
   Eis = Kontrolle (Frost, Slow-Nebel, Priorität, Team-Rüstung);
   Pflanze = Ausdauer (Gift, Lifesteal, Team-Regen „Bloom");
   Blitz = Tempo (Paralyse, Serien, Haste, priorisierter Nuke);
   Wasser = Support (Soaked, Einzel-/Team-Heilung mit Reinigung);
   Stein = Verteidigung (Expose, Petrify, Team-Wall);
   Licht = Präzision/Reinigung (Blind, Dazzle, „Purify", Team-Haste);
   Schatten = Debuffs (Furcht, Weaken, Blind-Feld, Fluch = Regression).
   Neutral (alle): 1-AP-Füller (Trip, Quick Sprint, Guard), War Cry (Team),
   Lullaby (Schlaf), Confuse Ray, Focus Strike (sicheres Expose).
5. *Wilde zeigen ihren Typ.* Wilde wählen bis zu zwei Moves ihres eigenen
   Typs zuerst, Rest nach Stärke; eine Grundform (Stufe 1) kennt nur Attack +
   zwei Moves (einer davon vom eigenen Typ). Vorher hatte jedes junge Wild
   dieselben zwei neutralen Support-Moves.
6. *Legendäre:* ein bis zwei Signatur-Fähigkeiten, nur von der eigenen Art
   lernbar (`ability_defs.signature_species`): Solarion „Solar Crown"
   (Team-Rage + Reinigung) und „Judgement Light" (Flächen-Dazzle), Terraking
   „Titan Bulwark" (Team-Rüstung + Regen) und „Primal Quake" (Flächen-
   Regression). Nie die einzige sinnvolle Wahl — gleiche AP-Bepreisung.

**NEU (3 Wirkungen, je mit Test + Kurztext):**
- *Team-/Verbündeten-Buff:* `self_buff` auf einer Fähigkeit mit Ziel
  `allAllies` landet auf jedem Verbündeten, mit Ziel `ally` auf dem
  bedürftigsten (`CombatEngine.neediestAlly`: niedrigster HP-Anteil, jedes
  Leiden zählt wie 15 % fehlende HP). Regen eines Heil-Moves landet auf
  seinen Zielen.
- *Reinigung (`cleanse`):* entfernt Hauptstatus UND alle Sekundär-Debuffs
  des Ziels (Buffs bleiben). Power-Wert 20 (`kCleansePower`).
- *Signatur (`signature_species`):* nur die genannte Art kann die Fähigkeit
  lernen; Kampfkarte zeigt „Signature move".

**Taktische KI** (`lib/features/creatures/services/combat_ai.dart`): bewertet
jede Option in HP-Äquivalent pro AP (Schaden, Kill, Riders × Restdauer,
Heilung, Buffs, Reinigung) und spart AP, wenn der beste Move nächsten Zug
bezahlbar ist. Sie ist der „optimale Trainer" der Messungen; im Spiel spielen
Gegner und Auto-Kampf weiter mit der bisherigen KI.

**Messung** (Probe, ≥ 200 Kämpfe je Zelle, Wilson-95 %-Intervall): siehe
Tabelle unten und `docs/qa/combat/2026-12-05/*_before.txt` / `*_after3.txt`.

„Vorher" = Live-Fähigkeiten mit dem neuen Code und derselben Probe
(`*_before_final.txt`), „Nachher" = Runde 4 (`*_after4.txt`); gleiche Seeds,
n je Zelle 216–600. Taktisch = `TacticalAi`, naiv = bisherige Auto-KI +
„die drei grössten Zahlen".

| Prüfung | Ziel | Vorher | Nachher |
|---|---|---|---|
| 3v1 gleiches Lv 10 (naiv / taktisch) | ≥ 95 % | 100 / 100 % | 100 / 100 % |
| 3v2 gleiches Lv 10, Aktionen (naiv) | 4–6 (3v2 länger) | 99 %, 6 | 99 %, 11 |
| 3v1 Wild +8 (naiv) | — | 99 % | 97 % |
| 1v1 Wild +8 (naiv / taktisch) | ≈ 50 % | 33 / 32 % | 15 / 24 % |
| Boss Knoten 20 (naiv / taktisch) | 8–10 Aktionen | 50 % / 71 %, 12 Akt. | 24 % / 50 %, 13 Akt. |
| Treffer ≥ 50 % Max-HP aus Vollleben (naiv) | ≤ 50 % | 33 % | 16–19 % |
| Leiter Lv 10 L>E / E>R / R>U / U>C | 65–80 %, keiner > 85 % | 76 / 51 / 58 / 36 % | 73 / 61 / 60 / 33 % |
| Leiter Lv 30 | dto. | 75 / 52 / 60 / 45 % | 63 / 58 / 59 / 40 % |
| Fenster Lv 10 (gut gebaut eine Stufe tiefer vs naiv) | ≥ 50 % | 24 / 24 / 35 / 69 % | 49 / 38 / 67 / 91 % |
| Fenster Lv 30 | ≥ 50 % | 36 / 31 / 34 / 70 % | 25 / 47 / 85 / 93 % |
| Ablation Buffs/Debuffs/Status: Boss | ≥ −15 Pp | 75 → 63 % (−12) | 53 → 38 % (−15) |
| Ablation: 3v2 Wild +4 | ≥ −15 Pp | 95 → 95 % (0) | 96 → 95 % (−1) |
| Typ-Rundlauf Spanne | 45–55 % | 38 (Pflanze) – 67 % (Schatten) | 43 (Blitz) – 60 % (Schatten) |
| Nie im optimalen Build (1v1 + Team) | 0 | 6 von 50 | 10 von 68 |
| Buff-Stapler (3 Selbst-Buffs) | kein Loop | 30 %, 0 % > 40 Akt. | 51 %, 1 % > 40 Akt. |

Pfad-Probe (balance-systems-Probe A, naive Auto-KI, Starter auf Knotenlevel,
`path_before.txt` → `path_after4.txt`): Knoten 2–4, 7–19 bei 93–100 %;
Knoten 1/3/5/6/10/13 von 95–100 % auf 87–93 % (junge Wilde haben jetzt ihren
Typ-Move); Knoten 15 (2v2) 72 → 75 %; **Region-Boss Knoten 20: 38 → 17 %**.
Die Signaturen sind es nicht (ohne sie 21 %); es ist die allgemein stärkere
Getypt-Offensive gegen die alten Arten-Movesets der Probe-Starter.

**Offen (bewusst nicht gelöst, User-Entscheidung):** Uncommon < Common
(33–40 %) und Epic ≈ Rare kommen aus den Arten (Commons entwickeln sich früher,
§4c/§4d), nicht aus den Fähigkeiten; ein kampfeigener Seltenheits-Multiplikator
wäre der Hebel (Probe-Option `PROBE_RARMULT`, nicht eingebaut). Der Boss ist
spürbar härter; Gegenmittel wären Boss-Multiplikator oder Solarions Level.
Riders bewegen die Siegchance je Move meist 2–8 Pp (Schlaf, Verwirrung,
Freeze bis 13 Pp, Regression/Weaken im 3v3 5–7 Pp); Armor, Haste, Paralyse,
Petrify und Cleanse bleiben unter 5 Pp.

### 4f. Nachmessung Archetypen/Arten/Starter/Fang (balance-systems, 2026-12-09)

Rohdaten + Probe: `docs/qa/balance/2026-12-09/` (`probe_test.dart.txt`, Live-Dumps
in `live/`, echte CombatEngine, In-Game-Auto-KI auf beiden Seiten). Gemessen mit
dem Live-Stand NACH `balance_alles_2026-11-29.sql` und `balance_kampf_2026-12-05.sql`
(beide live, s. §10). **Wichtig für jede künftige Messung:** ein Spieler-Monster
kämpft mit seinem **Start-Kit** (`backfillAbilities`: Attack + `species_defs.abilities`
der Stufe, davon nur Moves mit `unlock_stage` ≤ Stufe), solange er keine Moves
in der Combat School lernt. (**Richtigstellung 2026-12-09, Durchläufe:** die
Combat School ist live NICHT baubar — `availableBuildings` verlangt eine
Pfad-Belohnung (`buildingHasPathReward`), und kein Knoten vergibt sie; das
Baumenü im Live-Spiel zeigt sie nicht, Screenshot
`docs/qa/balance/2026-12-09-durchlaeufe/L1_07_baumenue_civic_keine_kampfschule.png`.
Bis die Gesamt-SQL läuft, kämpft also JEDER Spieler mit dem Start-Kit. Mit §4g
kommt sie auf Knoten 6.)
Das Start-Kit ist darum die richtige Basis für Art-Vergleiche; „Attack only"
und „Attack + 3 grösste" sind Grenzfälle.

**Archetypen (stilisiert, nur Attack, 200 Kämpfe je Paar) — §4d bestätigt:**
Lv 3: 46–61 %, Lv 10: 46–65 %, Lv 20: 43–68 % (Glaskanone 65/68 % am oberen
Rand). Identisch mit §4d, also wirkt der Budgetfaktor. Kein Formel-Eingriff
(Tempo-Exponent u. ä.) nötig. **Messerschneide:** Glaskanone 0,91 → 0,88 kippt
sie von 65 % auf 30 % (Lv 10) — die stilisierten Kämpfe haben keine Gen-Streuung,
eine Tempo-Schwelle entscheidet die Zugfolge. Faktor bleibt 0,91.

**Arten innerhalb der Seltenheit (1v1, Start-Kit, Lv 5/10/20 gemittelt,
60 Kämpfe je Paar und Level).** Vorher Nightblade 15 %, Sprout 29 %, Sparkit
30 %, Zappuppy 35 %, Mossgator 38 % gegen Tidewhisker 74 %, Shadowmouse 68 %,
Emberkit 67 %, Snowmote 66 % — Ursache ist der Würfel des Neuwürfelns (jitter
0,35) plus Typ und Kit, nicht der Archetyp. **Umgesetzt:** pro Art ein Faktor
auf alle vier Kampf-Kurven (Basis + Wachstum), iterativ gefittet, gedeckelt
auf 0,90–1,10 (Budget-Toleranz des Validators). Nachher alle Arten 48–53 %,
Nightblade 40 % (Deckel). Live per `supabase/balance_systeme_gesamt_2026-12-09.sql`,
Gene bestehender Monster mitskaliert. Bild:
`docs/qa/balance/2026-12-09/arten_rundlauf_vorher_nachher.png`.
⚠️ Wer die Arten neu würfelt (`rollCurves`), verliert diese Faktoren — dann
den Fit (`PROBE_EXP=fit`) wiederholen.

| Seltenheits-Schnitt gegen alle (1v1, Start-Kit) | Lv 5 | Lv 10 | Lv 20 |
|---|---|---|---|
| Common | 34 % | 60 % | 35 % |
| Uncommon | 51 % | 36 % | 51 % |
| Rare | 56 % | 41 % | 56 % |
| Epic | 70 % | 56 % | 67 % |

Bei Lv 10 sind die Commons schon entwickelt (Stufe 2 ab Lv 7–15), Uncommon/Rare
noch nicht (14–20) → die Leiter kippt am Ära-I-Limit. Das ist der offene
Punkt aus §4e (Uncommon < Common), keine Folge des Fits. **Evolutions-Level
gemessen** (Rundlauf aller Arten, Lv 10, Common/Uncommon/Rare/Epic):
heute 60/35/42/56 %; Commons +1 Level 43/45/52/66 %; Commons +3 37/48/55/69 %;
Uncommon −4 / Rare −6 44/59/58/42 % (überschiesst, Epic fällt). Lv 20 ist mit
jeder Variante 36/51/56/67 %. **Nicht umgesetzt:** schon +1 nimmt 5 von 10
Commons die Evolution in Ära I (Kappe Lv 10) und senkt den Nebenaktivitäts-
Spieler am Boss von 68 auf 49 % (§4g) — Gefühls-Entscheid, als auskommentierte
Option in der Gesamt-SQL.

**Typ-Dreieck — Dial `typeEffectStrength` (Monster → Kampf), Default 1,0.**
Multiplikator m → 1 + (m − 1) · Stärke. Gemessen (Starter-Paare, Start-Kit,
400 Kämpfe, Lv 1/5/10): Stärke 1,0 → Infernoclaw>Tidelord 0–1 %,
Infernoclaw>Vineguard 100 %, Tidelord>Vineguard 0 %; 0,75 und 0,6 gleich;
0,5 → 2–4 % / 99–100 % / 0–1 %; 0,25 → 4–6 % / 98–100 % / 0–1 %; erst 0
(Typen aus) → 43–54 % / 27–47 % / 35–51 %. **Nicht weicher gestellt:** das
gleichstufige 1v1-Duell ist fast deterministisch (Varianz 0,85–1,0, Krit
≤ 10 %), jeder Vorteil entscheidet es. Ein weicheres Dreieck nähme den
Teamkämpfen die Typ-Taktik und änderte die Starter-Duelle nicht. Abhilfe ist
das Pfad-Design: kein Pflicht-1v1 eines Starters gegen seinen Konter auf
gleichem Level (Knoten 3–5, §4g). Test `type_effect_strength_test.dart`.

**Start-Kits (14 Lücken in 12 Arten):** Kit-Einträge unter der Stufe ihrer
Fähigkeit (z. B. Tidelord Flutwelle @0, Fähigkeit Stufe 2) stehen jetzt auf
der echten Stufe; ein späterer Stufe-1-Zug ohne Sperre rückt nach (Tidelord
Panzerung, Vineguard Wurzelgriff, Mossgator Wurzelgriff, Shadowmouse/Umbros/
Nightblade Dunkelpuls, Solarion Regeneration, Terraking Erdstoss, Sprout
Wurzelgriff). Gleiche fünf Fähigkeiten, AP/Stufen aus §4e unverändert.
Starter-Paare danach 1 % / 100 % / 2 %, Spiegel 49–51 % (= vorher).

**Starter (Start-Kit, 400 Kämpfe je Paar).** Spiegel 49–51 % auf jedem Level
— aber nur, weil das Typ-Dreieck jedes Duell entscheidet: Infernoclaw schlägt
Vineguard 100 %, Tidelord schlägt Infernoclaw 98 %, Vineguard schlägt Tidelord
100 %. Gegen die 10 Commons (Lv 1–5, Sieg / HP-Verlust): vorher Infernoclaw
88 %/46 %, Tidelord 91 %/39 %, Vineguard 98 %/23 %; nachher 90 %/40 %,
92 %/38 %, 99 %/22 %. Mit „nur Attack" (kein Typ) wäre der Spiegel 13 / 53 /
85 % — DEF-Wand gegen ATK-Schwäche; im echten Spiel nicht der Fall, solange
das Kit den STAB-Move der Stufe 1 enthält.

**Pfad Knoten 3–5 (Starter allein, 1v1) waren gegen den Wasser-Starter
gebaut:** Shadowmouse/Nightblade (Schatten, trifft Wasser ×1,25) und Thornwood
(Pflanze, ×1,5). Tidelord 82 / 42 / 69 %, die anderen beiden je 100 %.
**Umgesetzt** (gleiche SQL): Pebblet (Stein), Zappuppy (Blitz), Snowmote (Eis)
— je ein Starter im Vorteil, einer neutral, einer im Nachteil. Mit Lv 3/3/4:
Infernoclaw 97 / 89 / 100 %, Tidelord 99 / 86 / 93 %, Vineguard 100 / 100 /
98 %. In der Kampagnen-Kurve (§4g) auf Lv 3/4/5 angehoben (Erstversuch
98 / 83 / 96 % im Starter-Mix). Knoten 1–2 sind im Tutorial gescriptet.

**Region-Boss Knoten 20 (Solarion Lv 12 + Vineguard Lv 10, Team = Starter +
2 Commons, Start-Kit, 300 Kämpfe):** Team Lv 7 18 %, **Lv 8 32 %** (vorher
34 %), Lv 9 43 %, Lv 10 68 %. Mit Kill-XP-Faktor 6 steht das Team nach der
Kampagne bei ~Lv 8 → der Boss braucht Gildenturm/Wiederholungen bis Lv 9–10
(so gewollt, §Gildenturm). Je Starter bei Lv 10: Infernoclaw 63 %, Tidelord
85 %, Vineguard 57 % (Licht trifft Pflanze ×1,5).

**Fang.** Ein Attack aus Vollleben wirft einen Lv-5-Fund (Fang-Malus ×0,75)
um: Jäger Lv 1 3 %, Lv 5 7 %, Lv 10 13 % (Commons 16 %) — nicht 20–30 % wie
2026-11-30 geschätzt (damals eine Formel-Näherung, keine Engine). Der Engpass
ist der **Köder**: jeder Wurf kostet einen, ein Fish-Bait-Wurf landet bei
~45 % (Start 5 % + Geschick bis 60), also ~2,2 Köder je Fang → **11–18 Köder
pro Tag** für den Anker 5–8 Fänge. Quellen in Ära I ohne Basteln: Starter-Ziele
3, Pfad 2 (Knoten 7/16), Truhe 3 pro Woche ≈ 1/Tag. **Umgesetzt:** Fish Bait
2 Fisch / 900 s → **1 Fisch / 450 s** (`item_definitions.dart`, Items sind
live nicht in der DB, Code gilt). Mit einem Crafting-15-Arbeiter im Thinker
Circle (40 Punkte je Stat und Stunde): 45 min statt 1,5 h je Köder, 18 Köder =
18 Fisch + 13,5 h statt 36 Fisch + 27 h. Kein Gold-Loop (gebastelte Items
verkaufen für 0). Test `catch_bait_economy_test.dart`. Die 45 % Wurfquote ist
eine Annahme, nicht im Spiel gemessen. Pfad-Köder seit §4g: 5 statt 2
(Knoten 3/7/11/13/16, Code-Seed `kNodeItemRewards` + SQL).

### 4g. Kampagnen-Kurve Ära I: „Pfad schwierig" (User 2026-12-09)

**Leitlinie (User):** Der Pfad soll schwierig und **nicht direkt lösbar** sein
ohne Nebenaktivitäten (Training/Kill-XP, Gildenturm, Wiederholungen, Fang,
Zucht, Bauen, Expeditionen). Starter allein schafft die ersten Knoten, danach
steigt die Anforderung; wer NUR den Pfad kämpft, scheitert ab spätestens Mitte
Ära I regelmässig. Boss Knoten 20 bleibt hart (Team Lv 8 ≈ 32 %, nicht
erleichtern). Ersetzt ab Knoten 6 die Faustregel „Gegner ≤ Party − 1" aus dem
Lauf 2026-11-29: jetzt Gegner = Party (2v2 ab Knoten 6, 3v3 ab Knoten 16).

**Messung (`PROBE_EXP=campaign`, 120 Kampagnen, Starter gemischt, echte
Engine, Arten-Faktoren + Kit-Korrektur):**
- **Pfad-only:** Starter Lv 1 + Tutorial-Common Lv 5, Start-Kit, nur Pfad-Kill-XP
  (×1,25 Sterne, auf die Party verteilt), Kappe Lv 10, bis 12 Versuche je
  Knoten, gemessen wird der **Erstversuch**.
- **Mit Nebenaktivitäten:** Level = Pfad-only + 2 (Kappe 10), volle Party,
  trainierte Moves („Attack + 3 grösste").

| Knoten | Gegner (neu) | Pfad-only Lv / Sieg | Neben. Lv / Sieg | Vorher: Gegner, Pfad-only |
|---|---|---|---|---|
| 1–2 | Tutorial | 1–2 / 88–100 % | 3–4 / 91–100 % | gleich |
| 3 | Pebblet 3 | 2 / 98 % | 4 / 98 % | Shadowmouse 3, 93 % |
| 4 | Zappuppy 4 | 3 / 83 % | 5 / 93 % | Nightblade 3, 83 % (Tidelord 42 %) |
| 5 | Snowmote 5 | 4 / 96 % | 6 / 100 % | Thornwood 4, 92 % |
| 6 | Vineguard 7 | 4 / 85 % | 6 / 90 % | Vineguard 6, 88 % |
| 7 | Prismalynx 6 + Droplet 4 | 5 / 86 % | 7 / 97 % | Prismalynx 5, 100 % |
| 8 | Voltglider 7 + Sparkit 5 | 5 / 93 % | 7 / 94 % | Glimmergnaw 6, 98 % |
| 9 | Waveshark 7 + Emberkit 7 | 6 / 86 % | 8 / 99 % | Waveshark 8, 100 % |
| 10 | Vineguard 7 + Frostpup 6 | 6 / **59 %** | 8 / 72 % | Vineguard 8, 82 % |
| 11 | Monolith 7 + Umbros 6 | 7 / **43 %** | 9 / 64 % | Glimmergnaw 10, 90 % |
| 12 | Tidewhisker 9 + Cragmole 8 | 7 / 79 % | 9 / 85 % | Shadowmouse 8, 100 % |
| 13 | Permafrost 7 + Mossgator 7 | 7 / **57 %** | 9 / 62 % | Vineguard 9, 85 % |
| 14 | Thunderwake 10 + Thornwood 9 | 8 / 74 % | 10 / 83 % | Thornwood 9, 99 % |
| 15 | Infernoclaw 10 + Voltglider 9 | 8 / **37 %** | 10 / 78 % | Droplet 10 + Emberkit 10, 57 % |
| 16 | Monolith 9 + Tidelord 9 + Glacielle 7 | 8 / **14 %** | 10 / 75 % | Sprout 10 + Tidelord 10, 48 % |
| 17 | Tidelord 10 + Nightblade 9 + Blazeling 7 | 8 / **11 %** | 10 / 88 % | Tidelord 10 + Nightblade 10, 60 % |
| 18 | Prismalynx 10 + Permafrost 10 + Cinderhawk 7 | 9 / **9 %** | 10 / 88 % | Prismalynx 10 + Emberkit 10, 86 % |
| 19 | Thunderwake 10 + Vineguard 9 + Tidewhisker 8 | 9 / **18 %** | 10 / 73 % | Waveshark 10 + Glimmergnaw 10, 84 % |
| 20 Boss | Solarion 12 + Vineguard 10 (unverändert) | 9 / 13 % | 10 / 68 % | gleich, 9 % |

Pfad-only scheitert ab Knoten 10 jeden zweiten Knoten im Erstversuch und ab
15 fast immer (426 „12 Versuche verloren"-Ereignisse auf 120 Kampagnen, vorher 118 — fast alle am Boss); wer
+2 Level und trainierte Moves mitbringt, gewinnt 62–99 %. Ära-I-Belohnungen
passend dazu: **Kampfschule auf Knoten 6** (vor der Wand ab 10),
**Zuchthütte + Brutstätte auf Knoten 9** (vorher 14), **5 Fischköder**
(Knoten 3/7/11/13/16). Vorbehalte: Heilkosten zwischen Versuchen sind nicht
modelliert (jeder Versuch mit vollen HP), der Nebenaktivitäts-Spieler ist eine
Näherung (+2 Level, nicht simuliert). Live per
`supabase/balance_systeme_gesamt_2026-12-09.sql`; Rohdaten
`docs/qa/balance/2026-12-09/campaign_*.txt`, Kurve `path_v5.txt`.

### 4h. Durchläufe Ära I, 6 Spielweisen (balance-tester, 2026-12-10)
Live läuft der ALTE Stand (Gesamt-SQL nicht angewendet). Lauf 1 live gespielt
[G], Läufe 2–6 und der neue Stand im Tagesmodell (Kampf aus der echten Engine,
Heilzeit/-fisch, Fang, Schritte) [S]. Protokoll + Rohdaten:
`docs/qa/balance/2026-12-09-durchlaeufe/` (`protokoll.md`, Chart `fortschritt_knoten_tage.png`).

| Spielweise | Boss-Tag alt | Boss-Tag neu | aktiv/Tag | Niederlagen neu |
|---|---|---|---|---|
| Pfad-only | 7,3 | **11,8** | 9 min | 7 |
| Aufbau zuerst | 6,8 | 7,8 | 23 min | 6 |
| Sammler | 3,6 | 4,6 | 58 min | 8 |
| Trainer | 5,3 | 6,5 | 30 min | 7 |
| Faul/AFK | 10,8 | 12,8 | 6 min | 7 |
| Optimierer | 1,6 | 2,6 (4,4 ohne Gold-Skip) | 78 min | 8 |

Bewertung: der neue Stand trifft das Ziel „schwierig, nicht allein durch den
Pfad" (Pfad-only +62 % Zeit, Nebenaktivitäten bringen die normalen Stile in
6,5–7,8 Tage). Die eigentliche Bremse ist nicht der Kampf, sondern **Heilzeit +
Fisch nach jeder Niederlage** (Lv 8–10: ≈ 3–4 h + ~100 Fisch je K.O.). Offen für
den User: (a) Optimierer 2,6 Tage — 1 355 Gold Heil-Skips, bezahlt aus
Erststern-Gold (60/Knoten); (b) Schritte werden JEDER laufenden Jagd voll
gutgeschrieben (2 Slots = doppelte Funde, 3 000 Schritte reichen schon für
~10 Fänge/Tag) — Aufteilen auf parallele Jagden wäre eine Mechanik-Änderung.
Behoben: Auto-Platz legte Fischladen/Scout Post mit der Tür an die Burgmauer
(kein Straßenanschluss → 0 Fisch, 0 Slots, Starter-K.O. nicht heilbar).

## 5. Werkzeuge & Vorgehen

1. ✅ **Expeditions-Ökonomie** (Dev → Balance → Expeditions): Ertrag/Tag pro
   Spot (Burst vs. nachhaltig), Trips/Tag, Fang-Durchsatz — gegen die
   Tagesziele. (`expedition_economy.dart`)
2. ✅ **Kampf-Monte-Carlo** (Dev → Balance → Combat): headless CombatEngine,
   Siegquote/Median-Aktionen/HP-Verlust pro Stage. Hat die Schadensformel-
   Kalibrierung getrieben (§4a). (`combat_monte_carlo.dart`)
3. ✅ **Stat-Budget-Validator** (Species-Editor): Live-Audit der Kurven gegen
   die §3-Budgets (rarity-skaliert, ±10 % Toleranz, Rahmen grün/rot);
   neue Spezies starten exakt auf Budget (Allrounder-Defaults).
   (`stat_budget.dart`)
4. Laufendes Vorgehen: Dial ändern → Tool misst → Playtest → hier nachführen.

## 6. Intro & Jumpstart (erste Spielstunde)

**Die Regel: der Jumpstart ist ein befristeter Multiplikator, NIE ein neuer
Basiswert.** Die Anker in §1 (Era I in 5–7 Tagen, 5–8 Fänge/Tag) sind **Raten**.
Ein einmaliger Zeitgewinn verschiebt die Kurve um eine Konstante — ~4–6 h auf
120–168 h ≈ 3 %, das liegt innerhalb der Breite des Ankers selbst. Würde man
stattdessen `kCaptureBaseSeconds` o. ä. dauerhaft senken, **kippt die Kurve**
und beide Anker sind hinfällig. Deshalb: `timeScale`/`statScale` sind
**Parameter mit Default 1.0** an den reinen Funktionen (`planGather`,
`captureDuration`, `Combatant.fromSpecies`, `buildTechDungeon`), und der
Aufrufer reicht den Boost rein. Ein Test bewacht, dass der Default-Pfad
unskaliert bleibt.

**Fenster: fortschrittsbasiert** (User-Entscheid 2026-07-16), nicht Wall-Clock
— wer nach 10 Minuten schliesst, verliert den Boost nicht. Aktiv = solange die
Intro-Kette läuft (`IntroStep.isActive`, persistiert auf `profiles.intro_step`,
Migration 0005).

Die Kette (`lib/features/onboarding/intro_flow.dart`) ist der **echte kritische
Pfad**, keine Führung nebenher: Starter wählen → sammeln → fangen → **eines in
ein Gebäude setzen** → erste **bewachte** Technologie.

**Die Reihenfolge ist von beiden Seiten festgenagelt, nicht Geschmack:**
- „Einsetzen" muss **nach** dem ersten Fang kommen: `availableForExpedition()`
  schliesst zugewiesene Kreaturen aus — mit *einem* Monster schliessen sich
  „einsetzen" und „losschicken" gegenseitig aus. Erst zu zweit ist die Wahl
  bezahlbar. (`battleTeam()` schliesst Zugewiesene **nicht** aus — ein
  stationiertes Monster kämpft weiter, nur Expeditionen sperren es.)
- „Einsetzen" muss **vor** die erste Technologie: `researchRatePerHour` ist die
  Summe der zugewiesenen **Research**-Arbeiter — ohne einen laufen die
  `researchSeconds` nie, und die Forschung wird nie fertig. Die geschenkten BP
  zahlen die **Kosten**, nicht die **Zeit**.

Der letzte Schritt zählt
bewusst nur bei `techIsGated` (bpCost > 0): `tribal_knowledge` ist gratis und
sofort fertig, daran zu enden hiesse, das Intro ohne je einen Mini-Dungeon zu
bestehen.

**Warum das Intro überhaupt existiert:** ein frischer Account hat **0
Kreaturen**, und Kreaturen SIND die Arbeitskraft (`workshopPower()` summiert
zugewiesene Kreaturen). Ohne Starter ist die Holz-, Forschungs- und Baurate
exakt **0** — das Spiel wirkt kaputt, und der Starter-Picker lag hinter einem
unbeschrifteten 🐾-Button.

| Boost | Wert | Wirkung in Stunde 1 |
|---|---|---|
| `kJumpstartTimeScale` | 0.2 | Erster Hunt 35 min → **~7 min**; `expansion` 28.8 min → **~5.8 min**; Bau ×5 |
| `kJumpstartEnemyStatMult` | 0.6 | Fang-Kampf + Tech-Prüfung (solo, sonst ~55 % HP-Kosten) |
| `kJumpstartGiftBp` | 60 | `expansion` kostet 24 BP bei **0 BP Einkommen** → Baum wäre sonst zu |
| `kJumpstartGiftFish` | 20 | Regions-Dungeon-Eintritt; Gebäude liefern bewusst kaum (mult 0.12). Nur Fisch — Fleisch kommt erst mit Region 2 |
| `kJumpstartFreeTechId` | `team_size_2` | Gratis **beim ersten Fang** → der letzte Mini-Dungeon ist 2v1, nicht solo |

**Trail Boots (2026-12-16, §13):** Kapitel 4 (Jagd/Fang) schenkt beim
Abschluss von `firstCapture` einmal das Item `pack_steps_500` („Trail
Boots“, Tasche › Packs, `kIntroHuntRewardItems` in `intro_flow.dart`). Öffnen
ruft die normale Schritte-Gutschrift `SettlementController.addSteps(500,
walked: false)`: Energie-Pool füllt sich, **jede laufende Jagd** bekommt die
500 Schritte, die Tagesaufgabe „Schritte gehen“ zählt NICHT mit (nicht
gelaufen). Kein Jumpstart-Multiplikator: das Item ist ein einmaliger
Blitzstart (500 Schritte = eine h500-Jagd = 1 Fund), kein neuer Basiswert.
Nicht kaufbar, nicht verkaufbar, nicht bastelbar. Dazu gibt derselbe Abschluss
**5 Fischköder** (`catch_lure`, 2026-12-26): der Tutorial-Wurf nutzt den
Übungsköder, danach war die Tasche leer. Live geprüft (Trail Boots): Energie
96 % → 102 %, „500 steps today“ (Bild `docs/qa/balance/2026-12-16-aera1/`).

**Invariante:** `statScale` senkt nur **Kampfwerte**, nie die Gene — ein im
Intro gefangenes Monster ist ein vollwertiges Individuum. Der QTE wird
ebenfalls **nicht** erleichtert: der Fang bleibt Skill, nur der Kampf davor
wird milder.

**Bekannte Kante:** fortschrittsbasiert heisst, wer die Kette nie abschliesst,
behält den Boost. Abgefangen wird nur der klare Fall (`dungeonMaxStage > 1` →
Intro sofort beendet). Wer bewusst nie eine bewachte Technologie erforscht,
kann bis zum ersten Regionsboss mit ×5 Bau/Forschung spielen — bewusst
akzeptiert (Solo-Spiel), aber hier notiert, falls die Era-I-Messung je
unerklärlich zu schnell aussieht.

## 7. Forschung = Stärke, nicht Voraussetzungen

**User-Entscheid 2026-07-16:** Technologien hängen **nicht mehr voneinander
ab**. Das `prerequisites`-Feld ist gelöscht. Zwei Dinge gaten eine Technologie:

1. **Region erreicht** — die Techs einer Ära liegen in ihrer Region (Region↔Ära
   1:1), und eine unerreichte Region liegt im Nebel.
2. **Prüfung gewonnen** — jede BP-kostende Technologie hat einen Mini-Dungeon,
   dessen Level mit dem Preis steigt.

**`bpCost` ist damit ein Schwierigkeits-Regler, nicht nur ein Preis.**

**Band pro Ära:** `techTrialLevel` verteilt die Prüfungen zwischen dem
gewöhnlichen Wild-Level der Ära und dem Level ihres Bosses — Era I **Lv 5…11**,
Era II **Lv 13…19**. Nie darüber: der Regionsboss ist das Ära-Tor, keine
Prüfung darin darf ihn überholen.

**Verteilt wird nach RANG, nicht nach absolutem Preis.** Interpolation auf den
Rohkosten klingt sauberer und spielt schlechter: Era I läuft 24…500 BP, der
500er-Ausreisser (`bronze_age_preparation`) presste **sechs** Techs auf Lv 5 —
gar keine Rampe. Ein Test bewacht das. Folge: das Prüfungs-Level einer
Technologie hängt von der *Menge* der Techs ihrer Ära ab — eine neue Technologie
verteilt die Ära neu. Gewollt: die Ära bleibt gleichmässig getaktet, egal wie
viel Content dazukommt.

**Nichts verfällt.** Forschung ist an die **erreichte Region** gebunden
(`techRegionReached`), nicht an den Ära-Index. Vorher waren nur Techs der
*aktuellen* Ära erforschbar — und `advanceEraFromBoss` schiebt die Ära ohne
Warnung weiter, also vernichtete ein Bosssieg jede unerforschte Ära-I-Technologie
(Evolution, Zucht, halbes Housing) **für immer**, während der Dungeon-Screen den
Ära-Aufstieg als Belohnung bewarb. Jetzt gilt dieselbe Regel wie auf der Karte:
was du siehst, kannst du erforschen. Eine Ära ist ein Meilenstein, kein Fenster.

**Empfohlenes Team-Level = Wild-Level der Prüfung** (`techTrialRecommendedLevel`).
Begründet in §4b: ein gleichstufiges 1v1 — die Form der Prüfung
(`kTechDungeonPackSizes = [1]`) — gewinnt zu 100 %, kostet aber ~55 % HP. Also
machbar, teuer, und mit einem zweiten Monster bequem. Eine **Empfehlung**, keine
Sperre: der Spieler darf unterlevelt reingehen und zahlen.

Angezeigt wird sie zweimal: als Abzeichen am Karten-Knoten und im Tech-Sheet,
beide **gegen das eigene Teamlevel eingefärbt** (grün bereit / gelb knapp / rot
zu schwach). Ist-Stand mit dem Fallback-Content:

| Ära I | Lv | | Ära II | Lv |
|---|---|---|---|---|
| Expansion (24 BP) | 5 | | Expedition Corps (250) | 13 |
| Pack Tactics (40) | 5 | | Great Hunts (250) | 15 |
| Primitive Woodworking/Masonry (50) | 6 | | Evolution II (400) | 17 |
| Trailblazing · Long Hunts (60) | 7 | | Grand Expeditions (600) | 19 |
| Fishing · Hunting · Husbandry (100) | 8 | | | |
| Evolution I (120) · Longhouse (150) | 9 | | | |
| Construction Planning (200) · Barter (250) | 10 | | | |
| Warband (250) · Bronze Age Prep (500) | 11 | | | |

`tribal_knowledge` (0 BP) hat keine Prüfung — der bewusst sanfte erste Griff.

**Offene Spannung (vorbestehend, nicht durch diese Änderung entstanden):** die
Level-Kurve sagt Region 2 = Lv 13, aber §4c misst, dass der Boss von Region 1
ein **Lv-20**-3er-Team braucht (Budget ×1.74). Prüfungen und Boss sind also
nicht auf derselben Skala. Beim nächsten Balancing-Durchgang anschauen.

## 8. Spezialressourcen: Senken & Skalierung

**Entfernt (User 2026-07-16):** das Needs-System der Wohngebäude (Hütte frisst
1 Fisch/h für +20 % Holz, Langhaus 1 Fell/h für +20 % Stein). Damit war der
einzige regelmässige Verbraucher weg — Fisch/Felle hatten nur noch den
Dungeon-Eintritt.

**Neue Senke: HEILEN.** Der mit Abstand häufigste Vorgang — HP sind persistent
und regenerieren nie, jeder Kampf zieht ab. Es war bisher **gratis und sofort**
(ein Tap = ganze Sammlung voll), womit jede HP-Kostenrechnung im Spiel
bedeutungslos war, inklusive der 55 %/Prüfung aus §4b. Jetzt:

- **pro Monster, proportional zu fehlenden HP** (`kHealGoodsPerHp = 0.1`) —
  nur Verletzte zahlen, und zwar was sie wirklich fehlen. Ein Pauschalpreis
  hätte belohnt, Schaden zu horten und alles auf einmal zu heilen.
- **K.O. kostet doppelt** (`kHealKoMultiplier = 2.0`) — sonst kostet
  Umgefallensein genauso viel wie mit 1 HP überleben, und Rückzug wäre sinnlos.
- Kosten runden pro Good **auf**: eine Heilung darf nie durch Rundung gratis
  werden.
- Grössenordnung: ein 3er-Team à ~60 HP nach einer Prüfung (−55 %) ≈ **10
  Goods**, gegen einen Gather-Trip mit dutzenden. Routine bezahlbar, ein
  schlechter Lauf spürbar.

**Heilen kostet auch ZEIT** (User 2026-07-16). Goods allein waren zu schwach:
sie sind leicht zu sammeln, also kostete ein Wipe eine Sammelrunde statt einer
Entscheidung. Die **Wartezeit** ist, was Rückzug bei 30 % von Weiterkämpfen
unterscheidet.

- `kHealSecondsPerHp = 25`, ×`kHealKoMultiplier` bei K.O. — dieselbe Regel wie
  beim Preis.
- Ein ~60-HP-Monster nach einer Prüfung (−55 %, ~33 HP) ≈ **~14 Min**. Dasselbe
  Monster **k.o.** ≈ **~50 Min**. Genau diese Lücke ist der Grund, nicht
  umzufallen.
- **Pro Monster, parallel** — ein Kratzer wartet nicht auf einen K.O.
  (`healDurationFor` = das Schlimmste, nicht die Summe).

**Seit 2026-07-26 dev-authorbar und PRO SELTENHEIT** (Species-Budget →
🩹 Heilung): Sekunden pro HP und Güter pro HP liegen in `RarityConfig`
(persistiert mit `species_balance`), der globale K.O.-Faktor in
`game_config`/`heal_balance`. Der Reiter rechnet jede Zeile sofort auf ein
Referenz-Monster um (−55 % und K.O.), weil ein Wert „pro HP" für sich nichts
aussagt.

Default-Leiter für die Dauer (Preis bleibt flach bei 0,1/HP): common 25 ·
uncommon 30 · rare 40 · epic 55 · legendary 75 Sekunden/HP. Bei ~60 HP heisst
das nach einer Prüfung ~14 Min (common) bis ~41 Min (legendary), k.o. ~50 Min
bis ~2,5 h.

**Welche** Güter bezahlt werden, richtet sich nach der **Ära des MONSTERS**
(= `SpeciesDef.tier`, Region N = Ära N), nicht nach der Siedlung: ein Region-1-
Fang kostet immer Ära-1-Güter, ein Region-3-Fang Ära-3-Güter. Da `goodsForEra`
kumulativ ist, wird von der NIEDRIGSTEN Ära zuerst abgerechnet — sonst frisst
ein spätes Monster die Fische, auf die ein frühes angewiesen ist. Rabatte kommen
weiterhin vom Gebäude (`heal`-Effekt speed/cost + besetzter `medicine`-Posten,
zusammen max. −90 %).
- Ein Monster in Behandlung ist **raus**: kein Team, keine Expedition, keine
  Zucht. Ohne das wäre die Zeit folgenlos.
- Persistiert als `creatures.healing_until` (Migration 0007), **lazy aufgelöst**
  auf Load und im Tick — wie Expeditionen und Zucht. Nicht energie-gekoppelt:
  ein Monster heilt, ob du gelaufen bist oder nicht.
- Mit **Gold abkürzbar** wie jeder andere Timer (§9), nach Restzeit bepreist.
- **Notfall-Regel (2026-11-29, Softlock-Fix).** Sind **alle** Monster K.O. und
  keines in Behandlung, kostet die **nächste** Behandlung höchstens, was im
  Lager liegt (bei 0 Fisch: gratis). Die **Zeit** bleibt voll. Gilt nur für die
  erste Behandlung — danach liegt jemand in der Hütte, der Zustand ist vorbei,
  ein ganzes K.O.-Team heilt also nicht gratis: ein Monster kommt zurück,
  verdient, und zahlt den Rest. Anlass: Epic-Starter K.O. kostet live
  56 HP × 0,35 × 2 ≈ **40–44 Fisch**, das Startgeschenk ist **20**, und ohne
  stehendes Monster gibt es keine Jagd, keinen Sammel-Trip, keinen Kampf, und
  der Markt liegt hinter einer Prüfung — das Konto war endgültig blockiert.
  Code: `isStrandedRoster` + `healCost(stranded:)` in `healing_cost.dart`, die
  Hütte zeigt „Emergency care". **Zweite Hälfte (Live-Test 2026-11-29):** eine
  unbesetzte Hütte heilt niemanden (User 2026-08-24), und ein K.O.-Monster ist
  „Unfit" und lässt sich nicht stationieren — ein einzelnes K.O.-Monster war
  also auch MIT Fisch unheilbar (Hospital „0/0 treating"). Im Notfall gilt
  darum auch die Platz-Kappe nicht (`CreaturesController.treatmentCapacity`),
  wie schon im Tutorial. Test: `test/emergency_heal_test.dart`.

**Skalierung (User-Anforderung: „muss skalierbar sein, da in einer neuen Ära
neue Ressourcen dazukommen").** Nichts, was Goods ausgibt, nennt `fish` oder
`fur` beim Namen:

- `GoodsDef.eraOrder` — eine Ära **führt** ein Good ein, es bleibt danach
  verfügbar (kumulativ: Fisch zählt auch in Ära III).
- `goodsForEra(order)` + `goodsCost(total, order, stock)` — **die eine Stelle**,
  bei der Senken nach Goods fragen.

  ⚠️ **Bezahlt wird aus dem, was du HAST** (reichstes Good zuerst), nicht „eines
  von jedem". Die erste Fassung teilte gleichmässig auf und rundete pro Good
  auf — womit **jede** Kostenstelle mindestens 1 von **jedem** Ära-Good
  verlangte. Ära I hat Fisch *und Fell*, Region 1 hat **keinen Fell-Spot**, und
  Fell gibt es erst hinter dem Boss von Region 1. Fell alle = keine Heilung
  mehr = kein Kampf mehr = kein Fell. Exakt der Deadlock, gegen den die
  Heilhütte in §4b ungegatet wurde, nur eine Ebene tiefer: nicht das Gebäude
  war gegatet, sondern die Währung. Die alte Regel machte **jedes Ära-Good ohne
  frühe Quelle** zu einer tickenden Sperre. Tests bewachen das.
- Speicherung: **`resources.goods` jsonb** (Migration 0006) statt einer Spalte
  pro Good. Vorher brauchte eine neue Ressource eine Migration **und** zwei
  Zeilen in `ResourceModel` — genau das, was „nächste Ära, neue Ressource"
  teuer machte. Alt-Zeilen werden gelesen (Fallback auf die Spalten), die alten
  `fish`/`fur`-Spalten bleiben vorerst stehen.
- Auch der **Dungeon-Eintritt** ist umgestellt: `regionDungeonEntryCost(stage)`
  = `spreadOverGoods(16 + 8·stage, stage)` — Region↔Ära ist 1:1, also zahlt
  jede Region in ihren eigenen Goods.

**Eine neue Ressource kostet damit genau einen Eintrag** in `kGoodsDefs` mit
der passenden `eraOrder`. Heilen und Dungeon-Eintritt greifen sie automatisch
ab. Ein Test prüft, dass ein unbekanntes Good (`bronze`) ohne Schemaänderung
durch Speichern/Abziehen läuft.

**Bewusst NICHT gewählt:** passiver Unterhalt (bestraft Pausen — und genau so
eine Mechanik wurde gerade abgebaut) und Expeditions-Proviant (Expeditionen
sind die Hauptquelle für Goods; das wird zirkulär). Züchten als zusätzliche
Senke bleibt offen — es ist seltener (tech-gegatet, 4h+/Auftrag), also Würze,
nicht Grundlast.

## 9. Gold: Überschuss → Zeit

**Befund (2026-07-16):** Gold hatte **null Senken** — kein Gebäude, keine
Technologie, kein Ära-Aufstieg, kein Dungeon-Eintritt kostete je Gold. Zwei
Kommentare behaupteten das Gegenteil (`spendResources`: „gold's decided
spending sink"; `catch_logic`: „protecting the gold sink") — beide Reste aus
der Zeit, als Gold die Dungeon-Währung war. Beim Region-Redesign zog der
Eintritt auf Fisch/Felle um, Gold blieb liegen.

**Entscheid (User):** Gold = **Beschleuniger + Handelsware**, abbaubar auf der
Karte und per Gebäude. Ein Kreislauf:

> Überschuss verkaufen → 🪙 → Wartezeit überspringen

**Gold gatet nichts.** Wer es ignoriert, verliert keinen Inhalt — nur Geduld.
Das ist der Punkt: es gibt jedem Überschuss einen Zweck (ein Holzstapel, den
man nicht ausgeben kann, ist totes Gewicht), ohne zur Pflicht zu werden.

**Der Wechselkurs des Spiels** (`services/gold_economy.dart`, eine Datei für
alles — Verkauf und alle drei Skip-Knöpfe lesen dieselben Raten):

| Regler | Wert | Bedeutung |
|---|---|---|
| `kBasicSellRate` | 0.1 | Handelswert: 10 Holz/Stein ≙ 🪙 1 (Tausch und Shop rechnen damit) |
| `kGoodsSellRate` | 0.35 | Handelswert: ~3 Fisch/Fell ≙ 🪙 1 |
| `kSellPayoutFactor` | 0.001 | **Ein Verkauf zahlt nur ein Tausendstel**: 10 000 Holz/Stein → 🪙 1, ~2 900 Waren → 🪙 1 |
| `kSecondsPerGold` | 6 | **🪙 1 ≈ 6 Sekunden: die erste Minute = 🪙 10** |
| `kSkipTimeExponent` | 0.75 | **seit 2026-11-28b konkav** (CoC-Gem-Kurve): 🪙 = 10 × Minuten^0,75 → 10 min 57, 1 h 216, 4 h 610, 1 Tag 2 338 (vorher linear 600/h, 14 400/Tag). §11 |

**Änderung 2026-09-22 (User: „Gold muss wirklich wertvoll sein“).** Gold wird nicht
mehr aus Überschuss gemacht, sondern **verdient**: Daily Tasks samt Tages-Truhe
und Serie, Expeditionen, Goldmine. Ein Tag Holz (~850) bringt beim Verkauf 0 Gold
(vorher ~85); im Gegenzug kostet das Überspringen zehnmal mehr als vorher
(vorher 🪙 1 ≈ 1 Minute). Ein Tag Aufgaben (~🪙 100) kauft rund 10 Minuten. Gold
gatet weiterhin nichts. **Handel und Kauf bleiben bei den alten Werten** — nur der
Verkaufs-Erlös wurde gekappt, damit Tausch und Shop nicht kippen. Tests:
`gold_economy_test.dart`.

**Preis nach RESTZEIT, nicht nach Gesamtdauer** (`goldToSkip`). Die letzte
Minute eines 8h-Zuchtauftrags kostet eine Minute. Damit ist Abwarten *immer*
der günstigere Weg und Gold bleibt Komfort statt Königsweg. Ein unfertiger
Timer kostet nie 0.

**Skip-Stellen:** Bau (Gebäude-Info), Forschung (Tech-Sheet), Expedition
(Expeditions-Karte). Der Bau-Preis rechnet mit der **echten** Wartezeit
(`buildRatePerHour`, ohne Teilung — jede Baustelle baut mit vollem Tempo) — ein
Gebäude mit zehn Bauarbeitern ist fast fertig und kostet fast nichts. Die Expedition kauft nur die **Reise**
frei: eine Fangjagd muss danach weiterhin von Hand gespielt werden. **Gold
kauft Zeit, nie ein Ergebnis.**

**Verfügbarkeit.** Gold war vorher praktisch unerreichbar (einzige Ader in
Region 3, Handelsposten hinter `barter_trade`) — ein Beschleuniger, an den man
nicht rankommt, beschleunigt nichts. Neu: `vh_placer` in **Region 1**
(6/h, Kapazität 90 — bewusst dünn, das ist der Bach, nicht die Mine). Der
**Markt** (Handelsposten → „🪙 Open Market") bleibt hinter `barter_trade`
(Prüfung Lv 10): früh hat man ohnehin keinen Überschuss, ab Mitte Ära I wird
er zu Zeit.

Skaliert wie die Goods: `sellRate` ist **abgeleitet** („ist das ein Good?"),
keine Tabelle pro Ressource — eine Ära-II-Ressource verkauft sich am Tag ihrer
Einführung ohne Codeänderung. Ein Test prüft genau das.

### 9a. Gold-Bilanz (2026-11-02, User: „Gold … damit es wirklich eine wichtige Ressource wird")

Gold war trotz der Aufwertung vom 2026-09-22 im Überfluss da — drei Quellen,
die nichts mit Spielen zu tun hatten, überschwemmten die verdienten:

| Quelle | vorher | nachher |
|---|---|---|
| Häuser (klein/gross) | 1 🪙/h je Haus — bei ~10 Häusern ≈ 250/Tag, rein passiv | **0,25 🪙/h** (Code + `supabase/balance_gold_2026_11.sql`) |
| Survival | volle Dreieckszahl JEDEN Lauf: 20 Etagen = 🪙 3150, beliebig oft | Dreieck nur für **neue Rekord-Etagen**, schon erreichte Etagen 1 🪙 (`goldRewardForFloors(…, previousBest:)`) |
| Craften → Verkaufen | 1 Fisch → Cleanse → 🪙 4; ein Werktisch ≈ 430/Tag | craftbare Items sind **unverkäuflich** (`itemSellValue`) — Verkaufen bleibt „Ausweg aus einer vollen Tasche" für gefundene Items |

Unverändert bleiben die VERDIENTEN Quellen: Tagesaufgaben (12–30) + Truhe
(25–150, Serie), Erst-Sterne (20/40 pro Kampf), Bossbelohnung
(60·1,8^(Region−1)), Gold-Spots auf Expeditionen, Burg/Kirche/Marktplatz/Schatzkammer.

**Ergebnis, aktiver Spieler Mitte Ära I:** ~100 🪙/Tag verdient (Aufgaben +
Truhe) plus ~100–150 passiv (Burg, Kirche, Marktplatz, Häuser) ≈ **200–250 🪙/Tag**
statt vorher 600+ mit Survival/Craften im vier- bis fünfstelligen Bereich.
Gegenwert: ~20–25 min Abkürzung (🪙 600/h), oder 4–5 Tränke, oder ein halber
Tag Holz am Markt (Aufschlag 2,5). Gold zwingt damit zur Wahl — genau das
Ziel. Erst-Sterne einer Region (bis 🪙 1140) sind der grosse Batzen und
belohnen gutes Spielen statt Wiederholung.

**Nachmessung 2026-11-30 (Tagessimulation `docs/qa/balance/2026-11-30/goldsim.js`,
5 Seeds, aktiv, 3 Kämpfe/Tag, Live-Werte nach den offenen SQL-Dateien):**
die passive Hälfte oben gibt es in Ära I **nicht** — live produziert nur das
Haus Gold (0,25 🪙/h, klein und gross), keine Burg/Kirche/Marktplatz. Der
Schnitt landet trotzdem im Ziel, aber aus einer anderen Quelle:

| Quelle (Ø Tag 1–7) | 🪙/Tag |
|---|---|
| Erst-Sterne (60 je Knoten mit ★★★) | ~136 (Tag 1–5 ~190, danach 0) |
| Tagesaufgaben (3 Aufgaben, Ø 41–45) + Truhe | ~37 + ~22 (Truhe ~50 bei gehaltener Serie) |
| Häuser | 2 → 36 (mit der Zahl der Häuser) |
| Gold-Trip (Tragkraft ≈ 8) | ~8 |
| Boss Region 1 | 60 einmal |
| **Summe** | **~232** (Tag 6–7, Pfad durch: **~110**) |

Senken in Ära I: nur der **Skip** (Markt und Item-Shop hängen am Handelsposten,
der auf keinem Knoten liegt). Bei 10 × Min^0,75 kauft ein Tag ~44 min (linear
600/h: ~23 min). ~~**Gold-Lager:** jede Gold-Belohnung wird an der Kappe
abgeschnitten (Basis 100, +100 Vault L1); wer spart, verliert ~200 🪙/Tag,
Survival-Erstläufe (675 / 2 175) gehen zu 75–90 % verloren.~~ **Falsch (2026-12-16):**
die Kappe kommt von der **Burg (2 000 🪙, ×1,25/Level)**, der Dial
`baseGoldStorage` 100 gilt nur, wenn KEIN Gebäude Gold lagert. Live ist nichts
abgeschnitten — siehe §9b.

### 9b. Gold-Nachmessung 2026-12-16 (balance-tester)

Rohdaten `docs/qa/balance/2026-12-16-gold/` (Live-Dumps, `gold_probe_test.dart.txt`
= echte Engine, `goldsim2.js` = Tagesbilanz, `sim_laeufe_gold.js` = Optimierer).
Drei Annahmen der Rechnung vom 2026-11-30 stimmen live nicht:

| Annahme 11-30 | live (Dump 2026-12-16) |
|---|---|
| Gold-Kappe 100 / 200 | **Burg 2 000** (+ Vault 100 ×1,15/Lv) — Kappe greift in Ära I praktisch nie |
| nur Häuser machen Gold | **Burg 1 🪙/h** (×1,5/Level) dazu: 24–54/Tag |
| Boss Region 1 zahlt 60 | **Knoten 20 vergibt kein Gold** (kein `pack_gold_*`, Code-Fallback schon) |
| — | neu: Starter-Ziele (195 einmalig), Gildenboss, Gildenturm (15/Etage) |

**Zwei Quellen sprengen das Ziel** (Engine-Probe, Ära-I-Teams aus Starter +
Commons, Start-Kit; Survival und Gildenboss erlauben **6 Monster**, unabhängig
von der Kampagnen-Partygrösse):

| Team | Survival Median-Etagen → Erstlauf-Gold (15/Etage) | Gildenboss Ø Punkte/Versuch (Lv 12 ×1,6) → 🪙/Tag bei 3 Versuchen |
|---|---|---|
| 2 × Lv 5 | 4 → 150 | 25 → 149 |
| 4 × Lv 8 | 14 → 1 575 | 82 → 489 |
| 6 × Lv 8 | 16 → 2 040 | 94 → 561 |
| 6 × Lv 10 | 20 → 3 150 | 100 → 597 |

- **Survival:** ein Era-I-Team holt einmalig ~3 200 🪙 Rekordgold — mehr als
  alle anderen Quellen der Ära zusammen. Die Entscheidung vom 2026-11-02 (15 je
  Rekord-Etage) ging davon aus, dass die Kappe 75–90 % davon frisst.
- **Gildenboss (Bug/Exploit):** 3 Versuche **pro Tag** à bis 100 Punkte, 2 🪙
  je Punkt, aber der Balken hat nur 300 Punkte **je Mitglied** (mind. 3 000). In
  einer vollen Gilde fällt der Boss nach ~300 Punkten je Mitglied (→ 900 🪙/Woche),
  in einer **Solo-Gilde** fällt er nie und jeder Versuch zahlt weiter: gemessen
  ~3 300 🪙/Woche. Wer allein eine Gilde gründet, verdient also das Vierfache.

**Änderungen (je ein Dial, neu gemessen mit `goldsim2.js`, 20 Seeds, aktiver Spieler):**

| Stellschraube | vorher | nachher | Wo |
|---|---|---|---|
| `survivalGoldPerFloor` | 15 | **3** (6 × Lv 10 Rekordlauf = 630 statt 3 150) | Code-Default + `supabase/balance_gold_2026-12-16.sql` |
| Gildenboss-Auszahlung | `damage × 2 + 300` | **`min(damage, 300) × 1 + 150`** (≤ 450 🪙/Woche, Gildengrösse egal) | `supabase/balance_gold_2026-12-16.sql` (Funktion `guild_boss_claim`) |
| Boss Knoten 20 | kein Gold | **`pack_gold_50` ×1** (wie der Code-Fallback) | gleiche SQL |

| Profil (Ø Tag 1–7) | vorher 🪙/Tag | nachher 🪙/Tag | Ziel 200–250 |
|---|---|---|---|
| aktiv, ohne Gilde | 752 | **399** (davon Sterne 130, einmalig) | wiederkehrend ~220 ✓ |
| aktiv, Solo-Gilde | 1 257 | **472** | |
| aktiv, volle Gilde | 910 | **493** | |

Wiederkehrend (Aufgaben + Truhe + Burg + Häuser + Trip) sind es ~220 🪙/Tag —
genau im Ziel; der Rest sind einmalige Batzen (Erst-Sterne ~900, Survival ~700,
Starter-Ziele 195), die gutes Spielen belohnen sollen.

**Gold-Skip-Rush (offen, User-Entscheid):** der Optimierer (78 min/Tag, 6
Sitzungen) schafft Ära I in **2,5–2,6 Tagen** — unabhängig davon, ob er 1 300
oder 2 000 🪙 zur Verfügung hat, und auch mit linearem Skip (600 🪙/h) noch in
2,6 (`optimierer_gold.txt`). Ohne Skip 4,4. Der Hebel ist also **nicht** die
Goldmenge, sondern dass kurze Heil-Wartezeiten (< 2 h, 216–363 🪙) billig genug
sind, um jede einzeln zu kaufen. Mögliche Hebel (nicht umgesetzt): Heil-Skip
eigener Preis (z. B. ×2), Tageslimit für Skips, oder Heilen nach Niederlage
nicht skippbar.

**Gold Vault + Handelsposten (User-Entscheid 2026-12-16):** Der Vault war mit
+100 auf 2 000 wirkungslos. Jetzt: **Burg-Goldlager 2 000 → 400** (×1,25/Level,
Dial `baseGoldStorage` ebenfalls 400), **Gold Vault 2 000 je Vault** (×1,25/Level,
max. 2) — die Burg allein ist in ~2 Tagen voll, sparen braucht den Vault.
**Handelsposten (Trade Center) erst in Ära II** (`eraIds` era_2, kein Pfad-Knoten,
Starter-Ziel „Build a Trade Center" entfernt); in Ära I bleibt der Skip die
einzige Gold-Senke, der Vault ist das Sparziel. Der Karawanserei bleibt Ära I
(offen: ohne Markt in Ära I ist ihr Karawanenweg dort ohne Ziel). SQL: Teil 4 in
`supabase/balance_gold_2026-12-16.sql`.

## 10. Offene Folgen
- **Balance-Lauf Systeme 2026-12-09 (Rohdaten `docs/qa/balance/2026-12-09/`, §4f):**
  - **SQL-Stand live geprüft:** `balance_alles_2026-11-29`, `balance_kampf_2026-12-05`,
    `balance_kill_xp_1_8`, `balance_kill_xp_factor_6`, `balance_gold_2026_11`,
    `balance_aufbau_kurven_2026-11`, `balance_expedition_2026-11-30`,
    `tiger_fire_starter` sind angewendet. **Nicht erneut ausführen:**
    `balance_aufbau_2026-11` (überholt), `set_ability_power_and_ap` und
    `set_ability_unlock_stages` (von `balance_kampf_2026-12-05` überholt, ein
    Lauf würde dessen AP/Stufen zurückdrehen), `balance_alles` (sein
    `breedingK 260` hätte die neueren 35 000 überschrieben — jetzt auskommentiert).
    Offen und neu: **`balance_systeme_gesamt_2026-12-09.sql`** (eine Datei für
    alles Offene: Arten-Faktoren + Gene, Start-Kits, Pfad-Kurve Ära I,
    Kampfschule/Zucht/Köder-Belohnungen; ersetzt `balance_arten_pfad_2026-12-09`).
  - **Zucht:** live und Code `breedingK` 35 000 (seit 2026-11-30, nicht 260 —
    §4-Zeile nachgeführt). Brüter kürzen in Ära I praktisch nichts; ein
    gewöhnliches Paar braucht 16 h + 16 h. Zuchthütte + Brutstätte jetzt auf
    Knoten 9 statt 14 (User 2026-12-09) → in Ära I zwei bis drei Zyklen.
  - **Combat School:** live NICHT baubar (kein Knoten vergibt sie, und
    `availableBuildings` lässt nur Pfad-Belohnungen zu — im Live-Baumenü
    geprüft, Durchläufe 2026-12-09). Die Notiz „baubar ab Start" war falsch.
    Jetzt auf Knoten 6 (User 2026-12-09, §4g).
  - **Kit-Lücken (14 in 12 Arten):** in der Gesamt-SQL korrigiert (§4f).
  - **Typ-Dreieck entscheidet Starter-Duelle 98–100 %:** gemessen, nicht der
    Typ-Multiplikator, sondern das deterministische 1v1 (§4f, Dial
    `typeEffectStrength` bleibt 1,0).
  - **PvP-Arten-Rundlauf 3v3 Lv 10:** 20–89 % vorher, 18–83 % nachher — getrieben
    von der Entwicklungs-Stufe (Commons bei Lv 10 auf Stufe 2), nicht von der
    Art. Ohne PvP-Belohnung kein Blocker; Hebel wäre Level-/Stufen-Ausgleich.
- **Live-Durchlauf nach balance_alles (2026-11-30, Wegwerf-Account,
  Rohdaten/Screens `docs/qa/balance/2026-11-29b/live/`):**
  - **Softlock behoben: Tutorial-Jagd ohne Expeditions-Slot.** Schritt „Catch a
    second monster" verlangt eine Jagd, der Basis-Pool ist 0 und der Scout Post
    kommt erst mit Knoten 2 → Knopf „No expedition slots — build a Scout Post",
    das Tutorial hing fest (jeder neue Account). Jetzt hat die geführte Jagd
    (IntroStep.firstCapture) immer einen Platz (`expeditionSlotsFor`), sonst
    bleibt der Scout Post die ganze Quelle. Test `expedition_slots_test.dart`.
  - Tutorial-Heilung: Infernoclaw hat jetzt 83 HP (vorher ~50) → Heilung aus
    1 HP kostet 29 Fisch, Startvorrat 20 → wird auf 20 gedeckelt, der Spieler
    steht danach mit 0 Fisch da (Fish Shop kommt mit Knoten 2).
- **Balance-Lauf Systeme 2b 2026-11-29 (Rohdaten `docs/qa/balance/2026-11-29b/`):**
  - **Archetyp-/Tempo-Schieflage — behoben:** Formel-Dials wirkungslos
    (neutral ausgeliefert), lineare Stat-Preise wirkungslos; umgesetzt ist ein
    Kampfbudget-Faktor pro Archetyp, alle Arten neu gewürfelt (§4d,
    `supabase/balance_alles_2026-11-29.sql`). Archetypen 46–65 %.
  - **Starter:** im Neuwürfeln enthalten (Spiegel 46–55 %). Die Gene ALLER
    bestehenden Monster werden mitskaliert (User 2026-11-29, Spiel unreleased;
    Gen ÷ Art-Wert bleibt, idempotent). Alle offenen Balance-SQL liegen jetzt
    in EINER Datei: `supabase/balance_alles_2026-11-29.sql`.
  - **Bug behoben: Heil-Item belebte K.O.-Monster.** Die Monster-Detailseite bot
    einem K.O.-Monster die Heiltränke an, `useItemOn` nahm sie: ein Minor Potion
    (2 Fisch) holte einen Epic-Starter mit 40 HP zurück — billiger als der Revive
    Charm (4 Fleisch) und vorbei am K.O.-Aufschlag der Hütte (Lv 5 Epic ≈ 40
    Fisch + 1,7 h). Jetzt: Heil-Items nie auf K.O. (`canUseOn(isKo:)`,
    Controller + Detailseite; die Tasche filterte schon). Test `crafting_test.dart`.
  - **Feinschliff (gemeldet):** Minor Potion heilt 20 HP/Fisch, die Hütte 5
    (Common) bzw. 2,9 (Epic) HP/Fisch — Bremse ist allein die Werkbank-Zeit
    (Workshop, Forschung teilt sich die Slots). Bewusst so lassen, solange
    Tränke Belohnung/Werkbank-Zeit kosten.
  - **Evolution — angepasst:** Stufe 2 von Uncommon/Rare/Epic jetzt in Ära II
    (14–20, Starter 18–20) statt Ära III (§4d, gleiche SQL).
- **Balance-Lauf Systeme 2 2026-11-30 (Rohdaten `docs/qa/balance/2026-11-30/`):**
  - **Bug behoben: `battles_cleared` blieb nach einem Sieg stehen.** `_persist`
    löschte `_progressDirty` NACH den Schreibvorgängen; lief gerade ein
    Tick-Persist, wurde die neue Zahl nie geschrieben (Wegwerf-Account: Sterne
    für Knoten 3 gespeichert, `battles_cleared` 2). Flags werden jetzt vor dem
    Schreiben übernommen und bei Fehler zurückgesetzt, ein Aufruf während
    eines Laufs schreibt danach nach. Test `persist_race_test.dart`.
  - **Bug behoben: Auto-KI Heilen/Sparen-Schleife** (Zeile „KI" in §4).
  - **Tagesaufgaben:** Sammel-/Fang-/Holz-Aufgaben wurden auch ohne
    Expeditions-Slot (vor dem Scout Post) gewürfelt, „Eier ausbrüten" schon mit
    der Brutstätte allein — jede kostete Truhe und Serie. Jetzt ausgeschlossen
    (`impossibleDailyTaskKinds`, Test `daily_tasks_reachable_test.dart`).
  - **Survival-Rekord live nie gespeichert** (Spalte aus Migration 0042 fehlt)
    → jeder erste Lauf einer Sitzung zahlt die volle Dreieckszahl;
    `supabase/balance_alles_2026-11-29.sql` legt sie an. Floorkurve
    (200 Läufe/Zelle, ohne Heilung): 1 Monster Lv 5 Median 3 Etagen, 3er Lv 5 9,
    3er Lv 10 11, 6er Lv 10 19, 6er Lv 20 25 — Teamgrösse wirkt stark, kein Dial-Bedarf.
  - **Zucht:** live `breedingK` 60 statt der entschiedenen 260 → gleiche SQL.
    Zuchthütte + Brutstätte erst auf Knoten 14: Zucht ist in Ära I praktisch
    Ära-II-Inhalt (gewöhnliches Paar 32 h Basis, mit einem Ø-Brüter 27 h).
  - **Fang:** Köder sind die Grenze, nicht der Kampf. Jeder Fangversuch kostet
    einen Köder (Fish Bait: 2 Fisch + 15 min Werkbank, d. h. ~1,5–1,8 h mit
    einem Crafting-15-Monster), Belohnungen geben in Ära I nur 2 (Knoten 7/16)
    plus die Truhe. Und 20–30 % aller Funde fallen schon durch EINEN Attack aus
    Vollleben → nie fangbar (es gibt keinen schwächeren Move). Messung
    (`probe_C2_*`, Mensch-Strategie „mit Attack anschlagen, dann fangen"):
    gefangen 53–69 % der Funde; 1 Monster gegen 3 Funde gewinnt nur 26–53 %,
    gegen 1–2 Funde 95–100 %. 5–8 Fänge/Tag gehen erst mit 2+ Monstern,
    kurzen Jagden (500/1 000 Schritte: die ertragreichsten pro Schritt) und
    einem Crafter, der ~10 Köder/Tag macht.
  - **Tote Belohnung:** Knoten 5/15 vergeben `pack_fur_10`, Fell ist kein Gut
    mehr → gleiche SQL tauscht auf Fisch.
  - **PvP:** nur Freundes-Herausforderungen, ±15 Wertung, keine Belohnung,
    kein Level-Ausgleich. Arten-Rundlauf 3v3 Lv 10 (4 000 Kämpfe): Siegquote
    5 % (Glacielle) bis 88 % (Shadowmouse) — derselbe Tempo/DEF-Befund wie
    beim Archetyp-Rundlauf; ohne Belohnung kein Blocker.
- **Balance-Lauf Systeme 2026-11-29 (Rohdaten `docs/qa/balance/2026-11-29/`):**
  - **Messmethode:** der stilisierte Monte-Carlo (Allrounder ohne Moves) sagt
    „alles im Anker" — erst mit den LIVE-Daten (Spezies, Moves, Pfadknoten)
    in der echten Engine zeigt sich die Lage (`systems_probe_test.dart.txt`).
  - **Lange Kämpfe 3v2 … 5v4 (10–27 Aktionen) sind gewollt:** es sind ~5
    Team-Aktionen **pro Gegner** (= der Anker „4–6", der für EIN Wild gilt)
    bzw. 3–4 Runden. Kein Dial-Bedarf.
  - **Pfad Ära I** brach die Regel „Gegner ≤ Party − 1" (2v3, 2v4) und die
    Level-Kappe 10 (Gegner bis Lv 30, Boss Lv 20 + 3 Begleiter) →
    `supabase/balance_alles_2026-11-29.sql` (nicht angewendet). Danach Knoten
    4–19 95–100 % Sieg, 5–28 % HP; Boss Lv 12 allein ≈ 58 % gegen ein
    Viererteam Lv 10 (Auto).
  - **Scout Post erst auf Knoten 8** bei Basis-Pool 0 → nach dem Tutorial
    keine Jagd/kein Sammeln bis Knoten 8. Gleiche SQL legt ihn zusätzlich auf
    Knoten 2.
  - **Offen (Formel, User-Entscheid):** Tempo zählt linear in die
    Zugfrequenz, Schaden ~ATK²/(ATK+DEF): im Archetyp-Rundlauf (1v1, Lv 10)
    gewinnt Skirmisher 96 %, Glaskanone 91 %, Guardian 7 %, Tank 18 %,
    Bulwark 28 %. Weder `defenseWeight` 2 noch Tempo^0,5 hebt Guardian/Tank
    über 30 %. Folge: der Feuer-Starter (Infernoclaw, DEF-Bau) ist der
    schwächste Starter (Lv 1 gegen die 10 Commons Ø ~45 % statt ~90 %).
- **Aufbau-Lauf 2026-11-28 (Rohdaten `docs/qa/balance/2026-11-28/`):**
  - Softlock: Starter (Epic) K.O. mit nur einem Monster kostet 44 Fisch, das
    Startgeschenk sind 20 — kein freies Monster für Jagd/Sammeln/Fish Shop,
    kein Markt. Braucht eine Notfall-Regel (User-Entscheid). **Teil gelöst
    2026-11-28b:** Produktion steht bei K.O. nicht mehr still (Grundrate, §11),
    ein leerer Fish Shop macht ~1,4 Fisch/h (L1). Die Heilkosten selbst bleiben
    offen.
  - ~~Arbeiter-Output wächst linear mit der Sammlung, Sammeln hat einen Slot →
    passiv bleibt ~73 % statt 40 %.~~ 2026-11-28b: 50 % (§11).
  - ~~Bauzeiten Ära I sind Minuten~~ 2026-11-28b: Bauzeit ×2/Level (§11).
  - Pfad-Knoten 7/9 vergaben umbenannte ids (Fix in
    `supabase/balance_aufbau_kurven_2026-11.sql`), Knoten 18 vergibt nicht
    existierende Gebäude; Trade Center/Training Grounds/Caravanserai/Butcher
    Shop sind auf keinem Knoten → nie baubar.
  - `kJumpstartTimeScale` ist im Code **0.02** (×50), §6 sagt 0.2 — daher der
    1-Gold-Skip im Tutorial. Nach dem Intro ist jeder Skip einheitlich
    600 🪙/h (Bau, Heilung, Training; Jagd über 100 Schritte/min).
- Release-/Verwertungs-Mechanik (Fang-Tempo 5–8/Tag).
- Era II+: Kosten so staffeln, dass spätere Eras länger dauern dürfen.
- Energie-Pool (5000 Schritte = 100 % = 24 h, 10 000 = 125 % = 30 h, Überschuss verfällt) bewusst beibehalten — einzige
  Fitness-Kopplung.

## 11. Aufbau-Kurven: Grundproduktion, Level-Kurven, Slots (2026-11-28b)

User 2026-11-28: „Produktion läuft immer weiter, auch wenn kein Monster im
Gebäude ist oder alle zugewiesenen Monster K.O. sind“ — und Kosten, Bauzeiten
und Produktion so abstimmen, dass es sich anfühlt wie vergleichbare Spiele;
alles datengetrieben (Kurven statt Einzelwerte), weil das Gebäude-Roster sich
parallel ändert. Rohdaten, Simulator und Tabellen: `docs/qa/balance/2026-11-28b/`.

### 11.1 Benchmarks (Recherche 2026-11-28)

| Benchmark | Wert | Quelle |
|---|---|---|
| Clash of Clans, Goldmine L1→L8 | Kosten 150 → 300 → 700 → 1 400 → 3 000 → 7 000 → 14 000 → 28 000 (≈ ×2/Level); Bauzeit 1 min → 5 min → 15 min → 1 h → 2 h → 6 h → 12 h → 1 d; Ertrag 200 → 400 → … → 1 900/h (+200–300/h je Level, also ×1,2–1,3 ab L3); Füllzeit L1 ≈ 2,5 h | [Pocket Gamer: Gold Mine breakdown](https://www.pocketgamer.com/clash-of-clans/gold-mine-breakdown/) |
| CoC Skip-Preis (Gems) | 1 min ≈ 1, 1 h ≈ 20, 1 Tag ≈ 260, 1 Woche ≈ 1 000 — stückweise linear, pro Stunde fallend (sublinear) | [Game Developer: Clash of Clans time monetization formulas](https://gamedeveloper.com/business/clash-of-clans-time-monetization-formulas-demistifyed) |
| CoC Baumeister | 2. Baumeister im Tutorial (250 Gems), dann 500 / 1 000 / 2 000 | [Clash.Ninja: Builders](https://Clash.Ninja/guides/how-to-unlock-5-builders-for-free) |
| Idle-Games: Kosten pro Stufe | ×1,07 (AdVenture Capitalist, pro Exemplar) bis ×1,15 pro Upgrade-Level, Ertrag ×1,1 pro Level — Kosten wachsen schneller als Ertrag, Amortisation wird länger | [Game Developer: The Math of Idle Games I](https://gamedeveloper.com/design/the-math-of-idle-games-part-i), [Eric Guan: Idle Game Design Principles](https://ericguan.substack.com/p/idle-game-design-principles) |
| Amortisation als Tuning-Metrik | Upgradekosten ÷ zusätzlicher Ertrag; Verdopplungszeit < 10 min wirkt „kaputt“ | [West Games: Idle growth rate calculator](https://west-games.com/?p=31458) |

Daraus die Zielregeln für Boddy (Ära I = eine Woche, nicht Monate wie CoC):
Bauzeit **Minuten auf L1, ~1–2 h auf L5, Tage ab L9**, also ×1,5–2 pro Level;
Kosten **×1,4–1,8**; Ertrag **deutlich flacher (×1,2–1,3)**; Amortisation
**~1 Tag für ein neues Gebäude**, länger für Upgrades; Lager reicht
**8–12 h**; **1 Bauslot zu Beginn, 2 früh**; Skip-Preis **sublinear**.

### 11.2 Modell (Code)

- **Zwei Ströme** (`GameEngine.tick`): `basePower` = was die GEBÄUDE selbst
  machen — Grundrate jedes Produzenten (`BuildingDef.idleProductionAt`) plus
  authored `production`-Effekte auf Lagerwaren (Burg 20/20, Hausgold) — läuft
  in **Echtzeit, unabhängig von Energie und Crew**. `workshopPower` = Bonus der
  Monster, **× Energie** wie bisher. Live-Tick und Offline-Nachrechnung sind
  derselbe Aufruf (Test: ein 20-h-Tick = 240 Fünf-Minuten-Ticks).
- **Grundrate (Formel, kein Einzelwert):** pro Level-1-Platz eines Postens,
  der eine Lagerware macht, wie ein Monster mit **`idleBasePoints` = 20**
  Punkten × Posten-mult, **× (1 + `idleBaseGrowth` 0,3)^(L−1)**, in
  Handelswert (Ware mit 3,5× Holzwert → 1/3,5 Einheiten). Service-Posten
  (Heilen, Bauen, Trips, Lager) haben keine — deren Timer laufen ohnehin.
  Kleiner Holzfäller L1: 4 Holz/h leer; grosser: 8/h; Fish Shop: 1,4 Fisch/h.
- **Arbeiter-Bonus:** Holz/Stein-Posten mult **0,2** (Ø-Monster ≈ 4/h ×
  Energie, so viel wie der leere L1-Holzfäller).
- **Globale Level-Kurven:** Kosten **×`buildingCostGrowth` 1,5**, Bauzeit
  **×`buildingTimeGrowth` 2,0** pro Level (seit 2026-12-16: 1,35 / 1,8, 2 Bauslots, §13) für jedes Gebäude ohne eigenen
  Faktor; die Level-1-Werte (Kosten, Minuten) bleiben pro Gebäude in der DB.
- **Slots:** 1 Bauslot, **+1 mit dem Builder Camp L1** (Kampf 4), **1
  Warteschlangen-Platz** (`baseQueueSlots`); Scout Post **2 Trip-Slots auf L1**.
- **Skip:** 🪙 = 10 × Minuten^0,75 (§9).

### 11.3 Leiter pro Level (Kleiner Holzfäller, L1 120 H / 80 S, 6 min; ein Ø-Arbeiter Prod. 20, Energie 82 %)

| Lv | Kosten vorher (H+S) | nachher | Bauzeit vorher | nachher | Output vorher (voll besetzt) | nachher leer / 1 Arbeiter / voll | Amortisation des Upgrades vorher | nachher |
|---|---|---|---|---|---|---|---|---|
| 1 | 200 | 200 | 6 min | 6 min | 8,2/h | 4,0 / 7,3 / 7,3 | 24 h | 27 h |
| 2 | 260 | 300 | 9 min | 12 min | 17,2/h | 5,2 / 8,6 / 12,1 | 29 h | 62 h |
| 3 | 338 | 450 | 14 min | 24 min | 27,1/h | 6,8 / 10,4 / 17,6 | 34 h | 82 h |
| 5 | 571 | 1 013 | 35 min | 1,6 h | 49,8/h | 11,4 / 15,4 / 31,4 | 48 h | 137 h |
| 7 | 965 | 2 278 | 1,4 h | 6,4 h | 76,9/h | 19,3 / 23,7 / 50,1 | 68 h | 225 h |
| 10 | 2 121 | 7 689 | 5,2 h | 2,1 d | 127/h | 42 / 48 / 93 | 117 h | 451 h |

Ein neues Gebäude amortisiert sich in ~1 Tag, ein Upgrade ab L3 in 3–6 Tagen
— Upgrades sind eine Entscheidung (Platz + Bauslot gegen Rendite), kein
Selbstläufer. Lv 6–10 sind Investitionen über Ära I hinaus.

### 11.4 Messung (sim2.js, 5 Seeds, volle Ära-I-Siedlung = 62 Gebäudelevel, ~23 000 H+S)

Spielstile: **aktiv** 6 000 Schritte, 4 Check-ins à 6 min, 3 Kämpfe/Tag ·
**passiv** 2 000 Schritte, 2 Check-ins · **Pause** aktiv, aber Tag 3–4 nichts ·
**3 000 Schritte** aktiv mit halber Bewegung.

| Stil | Tag volle Siedlung vorher → nachher | Passiv-Anteil vorher → nachher | Überlauf/Tag | Lager voll h/Tag |
|---|---|---|---|---|
| aktiv | 8,0 → **6,6** | 69 % → **50 %** | 1 917 → 817 | 5,6 → 3,0 |
| passiv (2 000 Schritte) | nie (>14) → **10,0** | 21 % → 66 % | 868 → 811 | 5,7 → 2,2 |
| Pause Tag 3–4 | 9,9 → **8,3** | 53 % → 58 % | 789 → 394 | 2,4 → 2,2 |
| 3 000 Schritte | 8,3 → **6,6** | 14 % → 43 % | 640 → 496 | 0,9 → 2,8 |
| aktiv + Gold-Skip | 8,0 → 6,5 | — | — | Skip: 1 105 🪙 für 1,8 h → 841 🪙 für 3,0 h |
| live heute (mult 2) aktiv | 7,9 | 90 % | 6 259 | 13,2 |

Ein Dial pro Schritt, kumulativ (aktiv, 5 Seeds; `ablation.js`):

| Schritt | Tag voll | Passiv | Überlauf/Tag | passiver Stil |
|---|---|---|---|---|
| Code-Stand nach Lauf 1 | 8,0 | 69 % | 1 917 | >14 |
| + Grundrate (20 P, +30 %/Lv, energiefrei) | 8,0 | 83 % | 3 537 | 13,0 |
| + Posten-mult 0,5 → 0,2 | 7,9 | 68 % | 1 819 | 13,0 |
| + Kurven ×1,5 / ×2,0 | 8,1 | 64 % | 1 390 | 14,1 |
| + Builder Camp 2. Slot ab L1 | 7,7 | 64 % | 1 367 | 13,6 |
| + Warteschlange 1 | **6,5** | 54 % | 972 | 10,2 |
| + Scout Post 2 Slots | **6,6** | **50 %** | 817 | 10,2 |

**Befunde, die die Entscheidungen tragen:**
- Der eigentliche Engpass war **nicht Holz, sondern Bau-Aktionen**: 1 Slot,
  keine Warteschlange, Bauzeiten von Minuten → ein Spieler mit 4 Check-ins
  startet ~4 Bauten/Tag, während das Lager vollläuft (vorher 5,6 h/Tag voll).
  Die Warteschlange ist der grösste Einzelhebel (−1,2 Tage).
- Grundrate allein treibt den Passiv-Anteil auf 83 % → **Arbeiter-Bonus
  kleiner** (mult 0,2) statt Grundrate klein: sonst wäre die Grundrate „nicht
  0, aber bedeutungslos“. Zusammen mit 2 Trip-Slots ab Scout Post landet der
  Split bei 50/50 (Ziel 40/60 — Rest-Abstand: Trips sind durch Spot-Regeneration
  und Tragkraft gedeckelt, siehe §2).
- Die **Energie-Klippe** (3 000 Schritte ≈ 5 % Output) betrifft jetzt nur den
  Arbeiter-Bonus; der 3 000-Schritte-Spieler ist so schnell wie der aktive.
- Pause 2 Tage kostet ~1,7 Tage — kein Hartverlust, nur die Lager-Kappe.

**Bewusst NICHT geändert:** Lager-Grössen (Füllzeit gemessen 8–30 h je nach
Ausbau), Burg-Ertrag 20/20, Energie-Regeln (User-Entscheid), Basis-Trip-Pool 0
(User 2026-07-29 — live steht er auf 1).

## 12. Zeit-Boden und unbegrenzte Spots (2026-11-30)

- **`kMaxTimeCut` = 0,9** (`creature_enums.dart`): Bauzeit, Zucht und Reisezeit
  verlieren höchstens 90 % ihrer Zeit, Heilen ebenfalls (`healMaxCut` 0,9).
  Auch mit voll ausgebauter Siedlung und perfekten Monstern bleibt jeder Vorgang
  bei mindestens einem Zehntel. Expeditionen dauern mindestens 60 s (vor dem
  Tutorial-Zeitfaktor).
- **Expeditions-Spots sind unbegrenzt**: `availableStock` liefert immer einen
  Riesenwert, ein Trip baut immer bis zur Tragkraft ab. „Haul" und „Carry cap"
  sind dadurch dieselbe Zahl und heissen im Planer jetzt **Load**.
- Test `level_growth_audit_test.dart`: jeder Posten (Produktion und Lager) wächst
  von Level zu Level.
- **Expeditions-Werte (2026-11-30):** Rechnung bei unbegrenzten Spots —
  Dauer = Tragkraft ÷ Rate = `carry × unitsPerCarry × spu / (gather × 3600)`.
  Mit `unitsPerCarry` 20 brauchte ein Ø-Trio (je ~14 Punkte) 17 h für Holz;
  jetzt **Holz/Stein 10 pro Carry-Punkt**: Ø-Trio ~8 h, ein Team aus einem
  Sammler (Gathering ~76) plus zwei Trägern (Carry ~76) 2–4 h. Der Durchsatz
  bleibt `1,2 × Gathering/h` (≈ die alte Regenerationsgrenze). Carry und
  Gathering wachsen beide linear mit dem Level, das Verhältnis bleibt stabil.
  Live-Werte: `supabase/balance_expedition_2026-11-30.sql`.
- **Stat-Reroll:** nicht erneut gewürfelt — Budgets und Archetypen haben sich
  nicht geändert (zuletzt 2026-11-29b), ein neuer Wurf wäre nur Zufall.

### Boss ohne Aufschlag (User-Entscheid 2026-12-05)
`bossStatMult` ist 1,0 (vorher 1,2): Bosse werden nur über ihr Level gesteuert
(`bossLevelBonus`, Solarion-Level), nicht über einen Stat-Aufschlag. Ebenso gibt
es keinen Seltenheits-Multiplikator im Kampf — nur Stats. Frühe Wild-Monster
behalten ihren Typ-Move wie in §4e. Der Boss-Test in §4e (Region-Boss 17–24 %
naiv) ist damit neu zu messen; Hebel ist das Boss-Level, nicht ein Multiplikator.

## Starter-Ziele (2026-12-06)

Problem: Das Tutorial verbraucht die 750 Holz / 300 Stein Startgeschenk, danach hat ein neuer Spieler ~130/130 und eine absichtlich langsame Produktion. *(Live nachgemessen 2026-12-16: 678 Holz / 258 Stein nach dem Tutorial; seit §13 kommt die Ziel-Leiter dazu — 18 Ziele, zusammen ~15 450 Holz / ~10 040 Stein / ~365 Gold.)*
Lösung: 12 einmalige Ziele (`lib/features/settlement/services/starter_goals.dart`), im Ziele-Dialog unter «Getting started». Reihenfolge frei, immer die nächsten 4 sichtbar. Fortschritt wird aus dem Spielstand gelesen (Gebäude, Kämpfe, Monster), gespeichert wird nur «eingelöst» (im `daily_tasks`-Blob, keine Migration). Belohnung ≈ 1–3 Gebäude der Stufe, die das Ziel verlangt, und wird über dem Lager-Limit gutgeschrieben. Summe aller 12: ~4 400 Holz, ~2 800 Stein, ~195 Gold + Tränke/Köder. Bestehende Konten sehen erledigte Ziele sofort als einlösbar.
Ungemessen: Werte sind aus den Gebäudekosten (120·k Holz, 80·k Stein, ×1.5 pro Stufe) abgeleitet, nicht im echten Spiel gespielt.

### Starter-Ziele, dichter Anfang (User 2026-12-24)

Anlass: "zum Start zu wenig Ressourcen … fast alles, was ich mache, soll eine Aufgabe sein (Holzfäller bauen, auf Level 2 …), und besser gezeigt". Gemessen im Lauf (docs/master_run/STATE.md): nach dem Tutorial 678 Holz / 258 Stein; drei Erstbauten (Fischladen 108/72, Holzlager 120/80, Steinlager 120/80) lassen 29 Stein übrig, die Burg bringt 20/h. Stein ist die erste Wand.

Neu in `starter_goals.dart` (vorn in der Kette, 9 Ziele): Holzlager, Steinlager, Fischladen bauen (je 60 Holz / 80 Stein), 10 Strassenkacheln (30/40), erstes Monster im Lager/Laden (40/50 + 5 Gold; zählt NICHT den Hospital-Arbeiter des Tutorials), Holzlager / Steinlager / Fischladen auf Stufe 2 (120/120, 120/120, 100/100), Hospital Stufe 2 (80/80). Weiter hinten: 3 Monster im Einsatz (80/80), Holzlager / Steinlager Stufe 3 (je 200/200), 5 Gebäude (80/100). Summe neu: ~1 230 Holz / ~1 330 Stein. Gesamtkette weiter unter 20 000 Holz (Test). Die ersten vier sichtbaren Ziele sind genau die nächsten vier Handgriffe.

Anzeige: eine Pille unter der Kopfleiste (`_nextGoalChip`) zeigt immer das nächste Ziel mit Fortschritt und Belohnung; fertig = gold, Antippen löst direkt ein, sonst öffnet sie «Getting started». Ausgeblendet während Tutorial, Platzieren und offenem Baumenü.
Ungemessen im echten Spiel (nur Test); Rückmeldung nach dem nächsten Durchlauf.

### 4i. Pfad nochmals härter (User 2026-12-12)
Auftrag: kein Durchmarsch ab Kampf 4, Boss herausfordernd, Pfad ohne Zusatz-XP
nicht schaffbar. Kampf 2 (Tutorial) bekommt `kJumpstartSecondNodeStatMult = 0.6`
statt 0.2. Knoten 3–20: höhere Gegnerlevel (Knoten 3–5 Einzelgegner Lv 6/9/10,
ab Knoten 6 Gegner = Party), Boss `solarion 16 + vineguard 13`. Messung
`docs/qa/balance/2026-12-12/campaign_v6.txt` (120 Läufe, alle Starter):
Pfad-only Erstversuch 70 % (3–4), 24–35 % (5–6), 31–67 % (7–15), 9–22 %
(16–19), Boss 7 %; mit Nebenaktivität (+2 Lv, volle Party) Boss 40 %.
Live per `supabase/balance_pfad_haerter_2026-12-12.sql` (ersetzt die
Gegnerlisten aus dem Gesamt-SQL 12-09; Gesamt-SQL zuerst, dieses danach).
Vorbehalt: Heilkosten/Zeit nicht modelliert, Nebenaktivitäts-Spieler genähert.

## 13. Ära I mit allen drei Startern (balance-tester, 2026-12-16)

Auftrag (User über Agent): Kampf bis ~5 leicht, ab Kampf 5 nur mit Training;
Ära I frühestens nach 5, spätestens ~7 Tagen aktivem Spiel; alle Ära-I-Gebäude
bis Stufe 10, nach 5–7 Tagen **einige** auf 10, **viele** auf 5; Anfang mit
viel zu tun und befriedigenden ersten Bauzeiten; Tutorial-Item „500 Schritte".
Rohdaten, Sim und Probe: `docs/qa/balance/2026-12-16-aera1/`.

### 13.1 Live-Stand geprüft (DB-Dump 2026-12-16, nur lesend)
- `building_defs`: Ära-I-Kappe **10 ist live schon gesetzt** (SQL
  `era1_building_level_10_2026-12.sql` offenbar angewendet). Ausnahmen live:
  `workshop` (früher thinker_circle), `lux_meat` Kappe 3, Burg 1. `combat_school` hat keine
  DB-Zeile (nur Code). Grosse Holz-/Steinlager gibt es live nicht mehr — die
  Pfad-Belohnungen von Knoten 6/7 zeigen noch darauf (tote Belohnung).
- Die Messungen unten nutzen **Live-Daten** (Pfad, Arten, Fähigkeiten,
  Gebäude aus dem Dump) und Code-Defaults nur dort, wo live nichts steht.
- **Startbestand nach dem Tutorial: 678 Holz / 258 Stein / 0 Fisch / 86 Gold**
  (live gespielt, Feuer-Starter) — nicht ~130/130 wie im Abschnitt
  „Starter-Ziele“ angenommen. Das Startgeschenk 750 Holz liegt über der
  Burg-Kappe 500: die Burg produziert in der ersten Stunde kein Holz.
- **Erste Bauzeiten:** L1 dauert real **24 s**, L2 **96 s** (live gemessen:
  Holzfäller L1 „24s“). Der Code-Kommentar „÷0,4 → 60 s real“ war veraltet
  (die Engine schreibt 3 600 Bausekunden pro Stunde gut, kein ÷0,4 mehr).
  Ergebnis: der erste Bau wirkt „sofort fertig“.

### 13.2 Aufbau: Messung und Entscheidung (sim_aera1.js, 60 Läufe/Stil)
Stile: **Aktiv** = 4 Check-ins à ~7 min, 6 000 Schritte, 2 Jagden;
**Optimierer** = 6 Check-ins, 8 000 Schritte, Gold-Skip; **Fokus** = der
Spieler zieht 20 % seiner Gebäude hoch statt breit.
Gebäude auf ≥ L5 / = L10 (von 19 Ära-I-Gebäuden) an Tag 5 / 6 / 7:

| Variante | Aktiv breit | Aktiv Fokus | Optimierer breit |
|---|---|---|---|
| Live (×1,5 / ×2,0, 1 Slot + Camp, Queue 1, L1 24 s, keine Leiter) | 1–3 / 0 bis Tag 7 | — | ~3 / 0 |
| ×1,3 / ×1,8 + Leiter, Queue 1, 1 Slot | 5 / 13 (Tag 6) | — | — |
| ×1,3 / ×1,8 + Leiter, **2 Slots**, Queue 1, L1 60 s / L2 240 s | **5 / 8–10 / 14–17**, L10 0–1 | **5–6 / 6 / 7–8**, L10 **1–2** | 18 / 19 / 19, L10 1 |
| ×1,3 / ×1,8 + Leiter, 2 Slots, **Queue 2** | 5 / 18 / 19 (alles L5 an Tag 6) | 6 / 7–8 / 11–14, L10 1–4 | 18 / 19 / 19 |
| ×1,5 / ×2,0 + Leiter, 2 Slots, Queue 2 | 4–6 / 13–15 / 17 | 6 / 6 / 9–10, L10 0 | 17 / 18 / 19 |

Ohne Leiter (nur die alten 11 Ziele) erreicht auch die beste Variante nur
5–6 / 13 Gebäude auf L5 — **die Ziel-Leiter ist der zweitgrösste Hebel nach
den Slots**. Queue 2 füllt alle 19 Gebäude schon an Tag 6 auf L5 (kein langer
Schwanz mehr) → verworfen. ×1,5/×2,0 lässt L10 in 7 Tagen unerreichbar.

**Entschieden (Code-Default + SQL):**
- `buildingCostGrowth` **1,5 → 1,35**, `buildingTimeGrowth` **2,0 → 1,8**
  (L10-Upgrade ≈ 15× statt 38× der L1-Kosten; Bauzeit L10 ≈ 6 min × 1,8⁸
  ≈ 11 h statt 25,6 h). Nicht 1,3: die Kosten müssen schneller wachsen als
  die Grundrate (×1,3/Lv), sonst ist jedes Upgrade gleich rentabel (Test
  „upgrading is a choice“). 1,35 misst praktisch gleich wie 1,3 (Aktiv breit
  5 / 8–9 / 15–17 auf L5, Fokus L10 = 1 an Tag 7).
- `baseBuildSlots` **1 → 2** (Builder Camp +1 → 3): „mehrere Dinge parallel“
  ab Minute 1. Warteschlange bleibt 1.
- `kFirstBuildCapSeconds` **24 → 60**, `kSecondLevelCapSeconds` **96 → 240**:
  erster Bau 1 min, L2 4 min (die ursprüngliche Absicht).
- Starter-Ziele um eine **Ziel-Leiter** erweitert (Gebäude-Stufen 4/5/7,
  „4 Gebäude auf L3“, „6 auf L4“, „4 auf L5“, „8 auf L5“; zusammen
  11 900 Holz / 7 800 Stein / 170 Gold), damit „viele auf L5“ bezahlbar ist.
  `StarterProgress` zählt dafür Gebäude je Stufe.

### 13.3 Kampf: typ-ausgewogener Pfad (Knoten 3–20)
Messung `table_live.json` (echte CombatEngine, Live-Arten, 100 Kämpfe je
Starter × Knoten × Level): der Pfad vom 12-12 war **pro Starter schief** —
Feuer: Knoten 5 (snowmote 10) 100 % im Erstversuch, Knoten 10 Durchmarsch;
Wasser: Knoten 4 (zappuppy 9) 37–45 %, Knoten 5/6 22–32 %; Pflanze: Knoten 4
95–100 %, Knoten 8 95 %. Ein einzelner Gegner hat zwangsläufig einen
Typvorteil gegen einen der drei Starter.
Neu (`curves2.json`: Gewinnkurve je Kandidat × Starter über das Teamlevel,
gewählt nach Level-bei-50 %-Sieg nahe Ziel und kleiner Streuung zwischen den
Startern; `path_v2a.json`): Knoten 3/4 sparkit 4/5, ab Knoten 5 zwei Gegner
gemischter Typen, 16–19 drei Gegner Lv 10–12, Boss solarion 15 + vineguard 12.

| Erstversuch Aktiv (Sim, Median-Level) | Knoten 3 | 4 | 5 | 6 | 8 | 10 | 15 |
|---|---|---|---|---|---|---|---|
| Feuer vorher → nachher | 83 → 100 % | 48 → 100 % | 100 → 43 % | 80 → 65 % | 43 → 60 % | 100 → 75 % | 57 → 60 % |
| Wasser | 100 → 98 % | 45 → 98 % | 32 → 73 % | 25 → 42 % | 65 → 60 % | 78 → 62 % | 77 → 52 % |
| Pflanze | 100 → 100 % | 100 → 100 % | 38 → 88 % | 65 → 52 % | 93 → 77 % | 75 → 42 % | 53 → 48 % |

Boss bei Teamlevel 10 (Kit): vorher 39/60/37 %, nachher 44/72/43 %.
Rest-Unwucht: Pflanze kippt erst an Knoten 6 (Knoten 5 88 %), Feuer ist im
Spätspiel der schwächste Starter (Boss 44 %). Live per
`supabase/balance_aera1_2026-12-16.sql`.

### 13.4 Dauer bis Bosssieg (Sim, Median aus 100 Läufen, p10–p90)
Sim-Korrekturen in diesem Lauf: Arbeits-XP (10/h × Energie für jedes Monster
auf einem Posten) war nicht modelliert; „Kampfschule = naive Zugwahl“ war
falsch (naiv ist ab Knoten 15 schlechter als das Kit). Heilzeit ist nicht der
Engpass (Heil-Kürzung 30–50 % ändert den Aktiv-Bosstag um < 0,1 Tage).

| Starter | Aktiv vorher → nachher | Optimierer ohne Skip | Optimierer mit Gold-Skip | Pfad-only |
|---|---|---|---|---|
| Feuer | 8,3 → **8,8** (6,5–11,8) | 5,4 → 5,5 | 4,3 → 4,4 | 13,3 → 13,8 |
| Wasser | 7,3 → **6,8** (5,9–8,3) | 4,8 → 4,5 | 3,4 → 2,9 | 10,8 → 9,8 |
| Pflanze | 6,9 → **7,8** (5,9–9,8) | 4,8 → 4,8 | 3,3 → 3,4 | 9,8 → 10,5 |

**Offen (User-Entscheid):** Der Abstand Aktiv (25 min/Tag) ↔ Optimierer
(60–70 min/Tag, Turm, Wiederholungen, Gold-Skip der Heilung) ist strukturell
~2×; kein Pfad-Dial erfüllt „Aktiv ≤ 7“ UND „Optimierer ≥ 5“ zugleich. Eine
harte Untergrenze von 5 Tagen braucht ein Zeit-Tor (z. B. Gold-Skip der
Heilung sperren/verteuern, Turm-XP erst nach dem Boss, Tageslimit für
Pfadkämpfe) — das ist eine neue Mechanik und wurde nicht gebaut.

Gebäude auf ≥ L5 / = L10 an Tag 5 / 6 / 7 (Aktiv, nachher): breit
5 / 9 / 17 (L10 0), Fokus 6 / 6 / 7 (L10 **1** an Tag 7); Optimierer breit
alle 19 auf L5 ab Tag 5, Fokus 13–14 / L10 1. Vorher: Aktiv breit 2 / 3 / 4.
Erste Bauzeiten nachher: L1 1 min, L2 4 min, L3 ≈ 11 min, L4 ≈ 19 min, L5
≈ 35 min, L10 ≈ 11 h (6-min-Gebäude) — vorher 24 s / 96 s / 12 / 24 / 48 min
/ 25,6 h.
Chart: `docs/qa/balance/2026-12-16-aera1/chart_fortschritt.png`.

### 13b. Heil-Skip mit Gold ×5 (User 2026-12-17)

`kHealSkipGoldMult = 5` (gold_economy.dart) auf den Gold-Preis, die Heilung einer
Behandlung sofort zu beenden (`CreaturesController.healSkipCost`). Bau-, Trainings-
und Jagd-Skips behalten den normalen Preis; das Tutorial ist ausgenommen (Börse
~40–80 Gold). Gemessen mit `sim_aera1.js` (Tag-Modell, Tabelle v2a, 100 Läufe,
Optimierer): Boss-Tag Feuer 4,4 → ~4,8, Wasser 2,9 → ~3,6, Pflanze 3,4 → ~3,9
(Faktor 6: 4,9 / 3,9 / 4,3; ohne Gold-Skip überhaupt: 5,5 / 4,5 / 4,8). Aktiv-
Spieler unverändert (sie skippen nicht). Das Tor für „Optimierer ≥ 5 Tage“ ist
damit **nur teilweise** geschlossen; der Rest ist doppelte Spielzeit und der
Gildenturm. Reine Code-Änderung, kein SQL nötig.

## 14. 80 Level, 20 Monster pro Gebäude (User 2026-12-22)

Auftrag (User, verbindlich): **alle Gebäude bis Level 80, maximal 20 Monster
pro Gebäude bei Level 80; mit jedem Ära-Aufstieg die nächsten 10 Level für
Gebäude UND Monster** (Ära I = L1–10 … Ära VIII = L80); die Plätze sollen
nicht bei jedem Gebäude gleich verteilt sein. Anlass: „ein hohes Gebäudelevel
bringt mir nichts, wenn ich nicht genügend Monster habe“. Rohdaten und Rechnung:
`docs/qa/balance/2026-12-22-level80/` (`seats.js`, `seats_out.txt`).
**Alles in diesem Abschnitt ist gerechnet, nicht gespielt** (ausser der
Ära-I-Platzzahl, die gegen den gemessenen Ausbaustand aus §13 gerechnet ist).

### 14.1 Befund vorher
- Kappe: Ära-I-Gebäude in jeder Ära 10, Ära-II-Gebäude 3/6/9/10 — kein Gebäude
  erreichte 80. Monster-Kappe war schon Ära × 10 (`creatureLevelCap`).
- Plätze: +1 pro Level (Camps bis 10), bei 8 Gebäuden Leitern bis L24 (Altlast).
  Ära-I-Endstand (§13, Tag 7, 13 besetzbare Gebäude) = **62 Plätze** bei
  ~33–45 Monstern eines aktiven Spielers → ein Drittel dauerhaft leer.
- Alle Zinseszins-Faktoren waren auf 10 Level gebaut und explodieren bei 80:
  Kosten 1,35^79 ≈ 2·10¹² Holz, Bauzeit 1,8^78 ≈ 10¹⁷ Tage, Grundrate
  1,3^79 → 4·10⁹ Holz/h, Lager 1,25^79 → 2·10¹⁰, Hausgold 1,12^79 → 1 900/h je
  Haus, Arbeits-EP 1,05^79 → 470/h (über Trainingsplatz 250/h).
- Bugs: Builders Hall `maxCount 0` (= unbegrenzt, live 1) — jede weitere Halle
  +1 Bauplatz; Workshop `maxCount 0` (live 1) — Werkbänke summieren sich;
  Ära-II-Pens ohne Housing-Effekt → 25 × (+50 %/Lv) = 1 012 Wohnplätze bei L80;
  Handel % auf der +50 %/Lv-Kurve → 60-%-Deckel schon bei L23; Jagd-Optionen
  bis L23 gestaffelt, obwohl es nur 5 Jagdlängen gibt (ab der 4. Stufe tot).

### 14.2 Regeln (Code)
- **Kappe = Ära × 10** für jedes Gebäude (`buildingLevelCapForEra`,
  `_rosterCapEra`, `kMaxBuildingLevel` = 80). Ära-II-Gebäude haben in Ära II
  sofort L1–20. Ausnahme: **Burg** — ihr Level IST die Ära (1–8), wie live.
  Strasse, Bauplatz, Gildenhalle haben kein Level.
- **Plätze:** `seats(L) = round(1 + 19·((L−1)/79)^p)`, monoton, max. +1/Level
  (`SeatCurve`, `seatSteps`, building_effects.dart). Gebäude mit zwei Posten
  (Trade Center) teilen sich die 20 (je 10).

| Kurve | p | L10 | L20 | L30 | L40 | L50 | L60 | L70 | L80 | Gebäude (Begründung) |
|---|---|---|---|---|---|---|---|---|---|---|
| früh | 0,6 | 6 | 9 | 11 | 13 | 15 | 17 | 19 | 20 | Holzfäller, Steinbruch, Fish Shop, Butcher Shop, Lehm-Camps — die Plätze SIND der Ertrag; Ära I muss dem wachsenden Kader Arbeit geben |
| gleich | 1,0 | 3 | 6 | 8 | 10 | 13 | 15 | 18 | 20 | Hospital, Breeding Farm, Hatchery, Builders Hall, Scout Post, Workshop, Trade Center — Dienste: ein Platz kürzt nur einen Timer (Baupunkte, Heilung, Zucht wirken in Ära I im %-Bereich) |
| spät | 1,4 | 2 | 4 | 6 | 8 | 11 | 14 | 17 | 20 | Storehouse, Gold Vault, Training Grounds — Lager/EP zählen erst bei grossem Kader; Trainingsplatz (250 EP/h je Platz) ist die stärkste EP-Quelle |

Builders Hall und Scout Post bewusst **gleich** statt früh (Vorschlag im
Auftrag): mit „früh“ hätte der Ära-I-Endstand 45 Plätze, mit „gleich“ 40 —
näher an 33–45 Monstern. Baupunkte (17 500 für halbe Zeit) und Scout-Reisezeit
bringen in Ära I pro Monster < 1 %, die Plätze fehlen also nicht.

| Ära-I-Stand (Ausbau aus §13) | vorher | nachher | Monster (gerechnet) |
|---|---|---|---|
| Tag 3 | 32 | 24 | 15–22 |
| Tag 5 | 43 | 33 | 25–32 |
| Tag 7 (Endstand) | 62 | **40** | 33–45 |

- **Wachstum ab Level 11:** jeder Zinseszins-Faktor (Grundrate ×1,3, Lager
  ×1,25, Arbeiter ×1,05, Hausgold, Arbeits-EP) läuft bis L10 unverändert, danach
  mit dem Anteil **`lateLevelGrowthShare` = 0,18** seines Exponenten
  (`lateLevelExponent`, Dial): ×1,3 → ×1,048/Lv ≈ ×1,6 pro Ära (= der alte
  Nachfolger-Schritt `regionProductionMult`). Ära I bleibt exakt gleich.
- **Kosten** starten jedes Ära-Band neu (L11 in Ära-II-Material zum Ära-II-
  Grundpreis), ×1,35 je Level im Band; ein weiteres Band im selben Material
  (Ära-II-Gebäude L11–20) ×`kSameEraBandCostStep` 1,4.
- **Bauzeit** startet jedes Band neu, ×1,8 je Level im Band, jedes Band
  ×**`bandTimeStep` = 1,25** (Dial) langsamer.

| Kleiner Holzfäller | L1 | L5 | L10 | L11 | L20 | L30 | L50 | L80 |
|---|---|---|---|---|---|---|---|---|
| Holz-Kosten | 120 | 399 | 1 787 | 168 (+Frame/Lehm) | 2 502 | 3 500 | 6 866 | 18 841 |
| Bauzeit | 1 min | 35 min | 11 h | 7,5 min | 13,8 h | 17,2 h | 1,1 d | 2,2 d |
| Grundrate leer | 4/h | 11/h | 42/h | 44/h | 68/h | 109/h | 281/h | 1 157/h |
| Lager (Storehouse) | 500 | 1 221 | 3 725 | 3 878 | 5 567 | 8 318 | 18 574 | 61 976 |

Längste Bauzeit L80: Large Clay Camp (12-min-Basis) 4,4 Tage ohne Baupunkte.
Arbeits-EP L80: 29/h (vorher 470/h). Hausgold L80: 2,9/h (klein), 2,0/h (gross).

### 14.3 Effekt-Leitern (Wert am Ära-Ende L10/20/…/80)

| Effekt (Gebäude) | Ä1 | Ä2 | Ä3 | Ä4 | Ä5 | Ä6 | Ä7 | Ä8 | Begründung |
|---|---|---|---|---|---|---|---|---|---|
| Bauplätze gesamt (Basis 2 + Halle) | 4 | 4 | 5 | 5 | 5 | 6 | 6 | 6 | Halle +1 ab L1, +1 L10/L30/L55; Ära I wie §13 (3) bis L10 |
| Warteschlange gesamt (Basis 1 + Halle) | 2 | 3 | 3 | 4 | 4 | 4 | 5 | 5 | L8/L18 wie bisher, +L40/L70; §13: Queue 2 früh = zu schnell |
| Heilplätze (Hospital) | 4 | 5 | 6 | 7 | 7 | 8 | 9 | 9 | ≈ Partygrösse (4 → 6) + Expeditionsverletzte |
| Heil-Warteschlange | 3 | 5 | 6 | 6 | 7 | 8 | 8 | 9 | |
| Trainingsplätze (Combat School) | 3 | 4 | 4 | 5 | 6 | 6 | 7 | 8 | Ära-II-Gebäude: 4 bei L20 (vorher 3 bei Kappe 3) |
| Trainings-Warteschlange | 2 | 3 | 4 | 5 | 5 | 6 | 6 | 7 | |
| Werkbänke (Workshop) | 2 | 4 | 4 | 5 | 6 | 6 | 7 | 8 | jetzt einmalig (maxCount 1) |
| Werkbank-Warteschlange | 4 | 5 | 6 | 7 | 7 | 8 | 9 | 9 | |
| Paarungen (Breeding Farm) | 3 | 4 | 4 | 5 | 6 | 6 | 7 | 8 | Ära I unverändert 3 |
| Brutplätze (Hatchery) | 2 | 3 | 4 | 5 | 5 | 6 | 7 | 8 | eine Stufe hinter den Paarungen |
| Expeditionsplätze je Scout Post | 3 | 4 | 4 | 5 | 5 | 6 | 6 | 6 | **unverändert** (2, L4/20/40/60): Schritte, nicht Plätze, begrenzen Jagden (5–8 Fänge/Tag ≈ 3–6 Jagden) |
| Jagdlängen-Freigaben (Scout Post) | 3 | 4 | 4 | 4 | 4 | 4 | 4 | 4 | nur 5 Jagdlängen: L3/L7/L11, danach nichts Totes mehr |
| Karawanen (Trade Center) | 2 | 3 | 4 | 4 | 5 | 5 | 6 | 6 | vorher 3 bei L8, Ende |
| Handel % (Trade Center) | 7 | 10 | 12 | 15 | 17 | 20 | 22 | 25 | 5 + 0,25/Lv statt +50 %/Lv (60-%-Deckel bei L23) |
| Wohnplätze Small House | 4 | 6 | 8 | 10 | 12 | 14 | 16 | 18 | Ära I unverändert, +1 alle 5 Lv |
| Wohnplätze Large House | 32 | 36 | 40 | 44 | 48 | 52 | 56 | 60 | Ära I unverändert, +2 alle 5 Lv |
| Wohnplätze Clay Small/Large House | 31/43 | 40/55 | 46/63 | 55/75 | 61/83 | 70/95 | 76/103 | 85/115 | vorher flach × +50 %/Lv → 1 012 bei L80 |

**Wohnplätze ≠ Arbeitsplätze:** die 20er-Regel gilt für Monster, die in einem
Gebäude ARBEITEN (Auftrag: „20 Monster (Arbeitsplätze)“). Häuser würden mit
20 je Haus für ~300–450 Plätze im Endspiel 20+ Häuser brauchen; so reichen
~12 Large Houses (gerechnet). **User-Entscheid offen**, falls auch Häuser
auf 20 gedeckelt werden sollen.

### 14.4 Monster-Nachschub vs. Plätze (gerechnet, nicht gemessen)
Annahme: Ära I 6 Tage, danach 7 Tage je Ära, 6,5 Fänge/Tag + 1 Ei pro
Paarungsplatz und Tag, kein Verkauf; typische Siedlung (Ära II+: 3 Holz,
3 Stein, 3 Lager, je 1 übrige), Level = 70 % der Kappe.

| Ära | Plätze (70 % / voll) | Monster kumuliert |
|---|---|---|
| I | 41 / 51 | ~51 |
| II | 113 / 152 | ~118 |
| III | 152 / 196 | ~191 |
| IV | 184 / 240 | ~265 |
| VI | 262 / 345 | ~426 |
| VIII | 318 / 440 | ~594 |

Ab Ära III übersteigt der Nachschub die Plätze; die Wohnplätze (nicht die
Arbeitsplätze) werden zum Engpass, wie gewollt. Ab Ära III gibt es im Roster
keinen Erzeuger der Ära-III+-Baustoffe (Ära III+ gelöscht, User 2026-12-20) —
Level 21+ sind deshalb erst baubar, wenn diese Inhalte zurückkommen.

### 14.5 Monster-Seite
Kappe Ära × 10 war schon so (`creatureLevelCap`, Dials `maxEras` 8 /
`levelsPerEra` 10) und wird auch für die Gebäude-Bänder benutzt. EP-Kurve
6·L^2,5: L79→80 = 333 000 EP, Kill-EP L80 = 16 000 → ~21 Kills je Level
(L10: 5) — ein Anstieg, kein Abbruch. Trainingsplatz 250 EP/h flach: bei L70+
~1 300 h je Level, also spät bedeutungslos — **offen** (balance-systems:
Training mit dem Level des Trainingsplatzes wachsen lassen?).

Live: `supabase/balance_level80_2026-12-22.sql` (generiert von
`test/gen_level80_sql_test.dart`, **anzuwenden**), Roster:
`building_roster.sql` (neu generiert).

## 15. Arena (balance-systems, 2026-12-25)

Arena = asynchrone Duelle gegen eingefrorene Verteidigungsteams, Saison 28
Tage, Elo K 24 (min. 3), 8 Angriffe/Tag, Saisongold nach Liga 100/200/350/500/800
(Bronze < 1000, Silber, Jade 1100, Saphir 1200, Diamant ≥ 1300) + 500 für Rang
1–3 (Migration `0093_arena.sql`, live). Gibt es weniger als drei echte
Verteidiger in der Nähe der Wertung, füllt der Client mit **Wanderern** auf
(`ArenaOpponent.team()`); der Server bucht einen Wanderer immer zur eigenen
Wertung (±12). Ziel: Bots allein tragen höchstens bis Silber/Jade, die oberen
Ligen brauchen echte Gegner; Arena-Gold bleibt klein gegen ~220 🪙/Tag (§9b).

**Befund vorher** (Engine-Probe `docs/qa/balance/2026-12-25/arena_before.txt`,
200 Kämpfe je Zelle, Live-Arten, Start-Kits; Saison-Sim `arena_elo_sim.js`,
2 000 Saisons):

| Problem | Messwert | Ursache |
|---|---|---|
| Bot-Farm bis Diamant | 6 eigene vs. 4 Wanderer gleiches Level: **91–97 %** Sieg → +86 Wertung/Tag, **Diamant an Tag 4**, 800 🪙 + 500 Top-3 für jeden | Wanderer immer 4 Monster, Level = eigenes, unabhängig von der Wertung |
| kleine Sammlung chancenlos | 3 vs. 4 gleiches Level: **30–32 %** (Lv 5/10) → Bronze | gleiche Ursache |
| Wanderer schwächer als echte Verteidigung | 6v6 gleiches Level Lv 10: 80 % (Lv 20: 91 %) gegen 54 % gegen eine echte Verteidigung | Wanderer = Wild (`fromSpecies`) ohne Entwicklungs-Boni |
| angezeigter Einsatz falsch | Liste zeigte Wanderer bei eigener Wertung ±30, `arena_begin` bucht ±0 | Client-Anzeige |
| Top-3-Aufschlag für alle | jeder mit 3 Angriffen ist bei der heutigen Spielerzahl Top 3 → +500 🪙/Saison | Rang zählt auch Spieler ohne Kampf |

**Änderungen:**

| Stellschraube | vorher | nachher | Wo |
|---|---|---|---|
| Wanderer-Aufbau | Wild + Handicap entfernt, Wild-Moveset | **generierte Verteidigung**: Gene + Entwicklungs-Boni + Start-Kit, über `snapshotDefense` eingefroren | `arena_service.dart` (`wandererMonster`) |
| Wanderer-Grösse | 4 | **so viele, wie der Angreifer besitzt** (max. 6) | `arenaWandererSize` |
| Wanderer-Level | Ø der besten 3 | Ø der besten *n* **+1 Level je 40 Wertung über 1000** (−4 … +12) | `kArenaWandererRatingPerLevel`, `arenaWandererLevel` |
| Wanderer-Anzeige | eigene Wertung ±30 | eigene Wertung (wie gebucht), dazu „Lv n“ | `arena_service.dart`, `arena_pane.dart` |
| Top-3-Aufschlag | Rang unter allen Zeilen | nur unter gewerteten Spielern (≥ 3 Angriffe) **und nur bei ≥ 10 gewerteten Spielern** | `supabase/balance_arena_2026-12-25.sql` (anzuwenden) |

**Nachher** (echte `ArenaOpponent.team()`, `arena2_after.txt`; Angreifer „era1“ =
Starter + Commons, „any“ = beliebige Arten; Saison-Sim, nur Wanderer):

| Angreifer | Sieg bei gleichem Level | Ende der Saison (Median) | Liga | Gold/Saison |
|---|---|---|---|---|
| era1 Lv 5, 2/3/6 Monster | 59 / 52 / 33 % | 1 048 / 1 000 / 928 | Silber / Silber / Bronze | 200 / 165 / 105 |
| era1 Lv 10 | 64 / 66 / 68 % | 1 048 / 1 048 / 1 072 | Silber | 209–218 |
| any Lv 10 | 50 / 53 / 53 % | 1 000–1 024 | Silber | 168–181 |
| era1/any Lv 20 | 53–56 % | 976–1 048 | Bronze–Silber | 123–217 |

Diamant über Bots: vorher 100 % der Saisons ab Tag 4, nachher **0 %**. Der
Schritt (25/40/60 Wertung je Level) ändert nachher wenig (Silber in allen
Varianten), weil der Wanderer schon auf gleichem Level ~50 % gewinnt; 40 ist der
Wert, bei dem kein Profil über Jade hinauskommt. Arena-Gold ohne echte Gegner:
~4–8 🪙/Tag. Elo-Gleichgewicht = jeder Spieler landet gegen Bots bei ~50 %
Siegen, auch mit kleiner Sammlung.

Bewusst so gelassen: Arena-Kämpfe kosten echte HP der Angreifer (wie Turm und
Survival) — die Heilung ist die Senke; Ergebnis vertraut dem Client (wie
Live-PvP und Gildenboss).

## 16. Ära II spielbar machen + Ziegel-Rezept (balance-tester, 2026-12-25)

Auftrag: Ära I und II (Aufbau, Produktion, Gebäudekosten, Gold, Expeditionen)
gegen die Anker prüfen. Ära II war bis heute nur gerechnet (Pyramide, Phase 1.5).
Rohdaten, Simulator und Sonde: `docs/qa/balance/2026-12-25-aera2/`.

### 16.1 Softlock: in Ära II war nichts baubar (behoben)
Live und Code gleich: **jedes** Ära-II-Gebäude kostete Ziegel (`frame`), der
einzige Ziegel-Erzeuger (Ziegelei `refinery_e2`) kostete selbst 266 Ziegel, das
Lehm-Camp 190, und vor Boss 38 zahlt kein Knoten Ziegel. Ein Spieler nach dem
Ära-I-Boss hätte nichts bauen können (auch keine Ära-I-Stufe 11+, die ebenfalls
Ziegel kostet). Live hat noch niemand Knoten 20 erreicht (max. 17 von 19 Konten).
Der Test „jede Kosten-Ware hat einen Erzeuger“ war grün, weil er Erreichbarkeit
nicht prüft.

**Regel neu (`_rosterCost` bootstrap):** die zwei Gebäude, die eine Pyramiden-Stufe
STARTEN (das kleine Rohstoff-Camp und die Raffinerie der Ära), zahlen ihr
Einführungs-Band nur in Holz/Stein (gleiche Summe: k × 1,9 × 120 H / 80 S).
Lehm-Camp L1 228 H / 152 S, Ziegelei L1 319 H / 213 S. Alles andere zahlt
weiter Ziegel. Test: `pyramid_economy_test` „every era-II cost is REACHABLE from
wood and stone alone“. Live: `supabase/balance_aera2_2026-12-25.sql`.

### 16.2 Ziegel = 1 Lehm + **0,25** Holz (vorher 1 : 1)
Die Ziegelei macht durch die Ära-Skala im Posten-mult (4,8 vs. 0,2, Handelswert
3,5×) **~7× so viele Einheiten/h** wie ein gleich hoher Holzfäller (L1: 27 vs. 4/h)
und zieht das Holz aus dem **Lagerbestand**, jeden Tick. Bei 1 : 1 frass eine
Ziegelei L1 mit Crew ~36 Holz/h, zwei L1 mehr als die ganze Ära-I-Holzproduktion
(~59/h). Folge im Tagesmodell (`sim_aera2.js`, 14 Tage, Ära-I-Endstand §13):

| Holz je Ziegel | Holz erzeugt | davon in Ziegel | Ära-I-Ausbau | Ziegel am Lagerlimit | Holz-Bestand |
|---|---|---|---|---|---|
| 1 (vorher) | 33 900 | **16 300 (48 %)** | 4 900 | ~700 h | meist ~0 |
| **0,25** | 37 200 | 4 600 (12 %) | **13 400** | ~600 h | wächst |

Die Hälfte des Holzes wurde zu Ziegeln, die dann verfielen, während nichts, was
Holz kostet, bezahlbar war (mit 2 Ziegeleien dauerhaft 0 Holz: Holzfäller-Neubau
120 H nicht mehr möglich, harter Stillstand). 0,25 lässt die Pyramide stehen
(Ziegel essen Lehm UND Holz) und eine Ziegelei braucht etwa einen gleich hohen
Holzfäller. Reine Code-Änderung (`goods_definitions.dart`), Waren stehen nicht in
der DB.

### 16.3 Dauer Ära II (Tagesmodell, Pfad 2,5 Knoten/Tag, 4 Check-ins, 3 Bauplätze + 2 Warteschlange)
Start = Ära-I-Endstand (18 Gebäude L6, 2 Lager L7). „Fertig“ = alle Ära-II-Gebäude
gebaut (2 Lehm-Camps, 1 Ziegelei, Lehmwerk, 3 Pferche, Handel, Werkstatt,
Trainingsplatz) und auf Ziel-Stufe, Ära-I-Gebäude auf t1, Knoten 38 erreicht.

| Ziel (Ära-I t1 / Ära-II t2) | 1 : 1 | 0,25 |
|---|---|---|
| alle Ära-II-Gebäude gebaut | Tag 6,5 | Tag 6,5 (durch Freischaltungen getaktet) |
| t1 6 / t2 5 | 17,6 | **10,6** |
| t1 7 / t2 5 | 25,5 | 14,5 |
| t1 8 / t2 5 | 37,5 | 19,5 |

Phase 1.5 rechnet Ära II mit ~9 Tagen (kein Anker in §1). Mit 0,25 liegt der
Grundausbau bei ~10–11 Tagen. Was danach bremst, ist **Holz/Stein für den
Ära-I-Schwanz L6–L10** (pro Gebäude ~3 000–5 400 Holz, Bauzeit bis 11 h), nicht
Ziegel: Ziegel, Lehm und Stein stehen lange am Lager-Limit. **Offen
(User-Entscheid):** soll Ära II den Ära-I-Schwanz bezahlen müssen (dann bleibt
Ära II wood-gebunden und lang), oder sollen Ära-I-Erzeuger in Ära II mehr
abwerfen (Burg-Ertrag pro Ära, Holz-/Stein-Grundrate)? Nicht geändert.

### 16.4 Live-Daten weichen vom Code ab (gelesen 2026-12-25)
- Ära-I-Boss live **Knoten 20** (20 Knoten, Belohnung Training Grounds + 2 Plots),
  Code-Pfad Boss **19** (`kFallbackBattlesPerRegion`). `kPlotRewardBattles` und
  der Kommentar „6 Plots in Ära I“ gelten nur im Code: live gibt Ära I **10 Plots**
  (Knoten 3, 4, 6, 10, 13, 15, 16, 19 + 2 am Boss).
- Knoten 18 verschenkt zwei gelöschte Gebäude (`special_materials_e1`,
  `special_treasury_e1`), Knoten 1 die Ära-II-Werkstatt (in Ära I nicht baubar,
  macht sie in Ära II sofort frei statt an Knoten 30). Beides im SQL bereinigt.
- Knoten 20 (Boss) **ohne Gold** (siehe §15.1): `aufbau_pyramide_2026-12-24.sql`
  upsertet ihn mit `rewards || excluded.rewards` — ein FLACHES Merge, das ganze
  `items`-Objekt ersetzt das `pack_gold_50` aus der Gold-SQL 12-16. Fix:
  `balance_aera2_2026-12-25.sql` §3 mischt `pack_gold_50` wieder tief in `items`
  (idempotent). Die Pyramiden-SQL ist generiert (`gen_aufbau_pyramide_sql_test`)
  und unverändert: ein erneuter Lauf löscht das Gold wieder, danach die
  Ära-II-SQL nochmals laufen lassen. Code-Pfad: Boss zahlt 60 × 1,8^(R−1).

### 16.5 Nebenbei: Tutorial-Softlock beim Wasser-Starter (behoben)
Die Engine plant den ersten Zug mit den ECHTEN Geschwindigkeiten, bevor das
Tutorial-Kit sie angleicht; `forceOpeningActor` wurde nirgends mehr gerufen.
Tidelord (langsam) gegen Vineguard: der Gegner eröffnete, das Skript lag einen
Schritt hinten und leuchtete Guard (2 AP) bei 1 AP an, während End Turn
abgedunkelt war → kein Weiterkommen (live reproduziert). Fix: Spieler eröffnet
(`battle_screen.dart`), und der Coach verlangt End Turn, wenn ein Zug nicht
bezahlbar ist (`guided_fight.dart`, Test in `guided_fight_test.dart`).
Zweiter Live-Lauf: der Spieler eröffnete, aber der Zeitplan lag noch auf den
echten Tempi, der Gegner zog danach zweimal (Attack + Surge). Fix:
`CombatEngine.rescheduleOpening()` plant nach dem Kit Zugzeiten, Eröffner und
Eröffnungs-AP neu (Test „a slow starter still opens and the turns alternate").

### 15.1 Systeme-Nachmessung 2026-12-25 (Live-Dump, `probe_test.dart.txt`)
Live-Stand gelesen: `survivalGoldPerFloor` 3 (Gold-SQL 12-16 angewendet),
Pfad = Stand 12-16 (`balance_aera1`), Knoten 20 **ohne** `pack_gold_50` (die
Gold-SQL-Zeile wurde vom späteren Pfad-SQL überschrieben; nur gemeldet),
Knoten 18 vergibt weiter `special_*_e1`. Keine Abweichung, die einen Dial
braucht:

| Messung (120 Kampagnen / 300 Kämpfe je Knoten) | Ergebnis | Ziel |
|---|---|---|
| Pfad-only Erstversuch Knoten 5–15 / 16–19 / Boss | 35–53 % / 3–24 % / 9 % | „Pfad schwierig“ (§4g/§4i) ✓ |
| Nebenaktivität (+2 Lv, volle Party) Boss | 45 % | herausfordernd, nicht leichter als 40 % ✓ |
| Pfad Kit, Team = Knotenlevel (Kap 10), Knoten 6–19 | 55–92 %, Starter-Spanne ≤ 30 Pp | — |
| Fang: ein Attack tötet einen vollen Fund (Jäger Lv 1–10) | 4–14 % (Commons 5–18 %) | vorher 20–30 % (§10) ✓ |
| Tutorial-Kampf 1 (Skript) | Sieg in 12 Takten für jeden Starter (Test) — live mit Tidelord Softlock vor dem Fix vom 2026-12-25 (Eröffnung nach echter Speed) | — |

## Erste Spielstunde (2026-12-26)

**Ziel (User):** nach 60 min ohne einen echten Schritt 8–10 Monster (mit
Starter, Doppelte ok), 3–4 Gebäude auf Level 4, Kampagne etwa bis Kampf 8.
Nur der Start ist grosszügiger; bezahlt wird über Ziel-Belohnungen.

**Befund vorher** (echtes Spiel, frisches Konto): Nach Tutorial + Kampf 3 war
der Starter bei 19/~89 HP → ~65 min Heilzeit und 25 Fisch bei 0 Fisch. Bis
Level 4 brauchte ein Lager ~35 min reine Bauzeit. Jagden brauchen Schritte.

| Änderung | alt | neu |
|---|---|---|
| Heilzeit und -kosten | voll ab Level 1 | × `healLevelFactor` = (Level/20)², min 0,06, ab Level 20 voll |
| Bauzeit L2 / L3 / L4 (Deckel) | 4 / – / – min | 2 / 4 / 7 min |
| Start-Ziele | fast nur Holz/Stein | dazu Schrittpakete, Köder, Fisch, Tränke; neues Ziel „2 kleine Häuser“ |
| Kampf 5–8 (SQL) | 2 Gegner L5–10 | `supabase/first_hour_path_2026-12-26.sql` |

**Modell** (`docs/qa/balance/2026-12-26-stunde1/sim_stunde1.js`, Median, je
Starter Feuer / Wasser / Pflanze): Monster 9 / 8 / 8, Gebäude auf L4 4 / 4 / 4,
höchster Kampf 6 / 6 / 8. Kampfquoten aus der echten CombatEngine; Annahmen:
Tutorial 8 min, 45 % Fang je Köder, Aktionszeiten. Begrenzend ist im Modell die
Zeit des Spielers, nicht die Schwierigkeit.

**Offen:** sparkit, pebblet, zappuppy haben kein Bild. Holz/Stein sammeln sich im Modell an
(~2000+ Überschuss). Die Ära-I-Zeitziele (5–7 Tage) sind mit den neuen Dials
nicht nachgemessen.

### 4j. Kampf nur über Zahlen: gegen Attack-/Typ-Spam (User 2026-12-29)

Auftrag: „Kein Attack-Button-Smashing; mehr AP-Kosten sollen mehr Schaden geben;
Buffs/Debuffs sollen sich lohnen — alles nur über Werte (Schaden/Buffs) und AP-Kosten."
Keine neue Mechanik, keine KI-Änderung, kein Code.

**Befund (Messung `docs/qa/combat/2026-12-29/messung_vorher.txt`):**
- Schaden pro AP (inkl. Typ-Bonus) war flach: 2 AP ≈ 20, 3 AP ≈ 18, 5 AP ≈ 16, nur
  6 AP ≈ 28. Teurer ≠ stärker; ein 5-AP-Move war schlechter als Attack.
- Spam des billigsten Typ-Moves schlug Attack-Spam um 16–25 Pp (61–79 %): Smashing
  mit anderem Knopf.
- Einzel-Buffs/-Debuffs lagen im 1v1 im Rauschen zu „nur Attack" (Armor Lv 30 sogar
  schlechter). Rage 2 AP/+35 %/3 Z bringt ≈ 1,05 Angriffe für 1 Angriff Kosten.

**Änderung** (`supabase/balance_kampf_zahlen_2026-12-29.sql`, 60 Fähigkeiten + 18 Beschreibungstexte,
erzeugt aus `gen.py` + `gen_config.json`):
1. Schadens-Moves: Soll-Schaden pro AP inkl. Typ-Bonus 20 (1–2 AP, = Attack), 24 (3), 30 (4–5),
   31 (6). Erste Fassung mit 16 für 1–2 AP drückte Pfadknoten 5/8/14 (Wasser-Starter) um 15–35 Pp; 20 holt sie zurück. Attack (40 P, 2 AP = 20/AP) bleibt Anker und ist jetzt der Ersatz, nicht
   die Wahl. Flächen ×0,6 pro Ziel, Priorität ×0,75, starker Rider ×0,92/0,8, Selbstkosten ×1,1.
   Grösster Einzeltreffer bei gleichen Werten ≈ 94 % Max-HP (Gaia-Zorn bleibt 125, vorher ebenfalls ≈ 94 %): kein
   Ein-Treffer-K.o.
2. Reine Buffs/Debuffs (Power 0): Wirkung ×1,8 (Buff) / ×1,6 (Debuff), 4 Züge,
   AP −1 (min. 1; Intimidate bleibt 2 AP, −40 %, 4 Z). Armor/Guard +160 %. Rider auf
   Schadensmoves unverändert.
3. `damage_scale` bleibt 0.55.

**Nachher** (Taktik-KI gegen Spiel-KI, n = 100 je Zelle, ±8–10 Pp; Lv 10 / Lv 30):

| Spielweise | 1v1 Lv10 | 1v1 Lv30 | 3v3 Lv10 | 3v3 Lv30 |
|---|---|---|---|---|
| Nur Attack (vorher) | 46 | 42 | 55 | 51 |
| Nur Attack (nachher) | 40 | 15 | 35 | 19 |
| Spam billigster Typ-Move (vorher) | 61 | 60 | 79 | 71 |
| Spam billigster Typ-Move (nachher) | 54 | 39 | 56 | 38 |
| Spam bester Typ-Move/AP (nachher) | 52 | 34 | 46 | 35 |
| Schadensleiter 2/4/max AP (taktisch) | 62 | 42 | 58 | 41 |
| Leiter + Rage | 73 | 61 | 75 | 76 |
| Leiter + Intimidate | 64 | 47 | 71 | 76 |

Plan (Leiter + Buff/Debuff) liegt 18–40 Pp über dem besten Ein-Knopf-Spam. Armor allein bleibt
der schwächste (+10–18 Pp), Intimidate lohnt sich vor allem im 3v3.

**Pfad-Feinschliff:** Schatten-/Licht-/Stein-Moves der mittleren Stufe (Dunkelpuls 42, Krallenserie 38, Strahlenstoss 72, Prisma 50, Felsschlag 72, Felssturm 50, Lichtblitz 25, Nachtschwinge 125, Sonnenzorn 125) zur Hälfte zurückgenommen: Pfad-Schnitt kit 78 % (vorher 77 %), naive 80 % (71 %); Knoten 5/7/8/14 = 62/75/80/48 % (68/79/90/57). Boss (Knoten 20) naive 69 % statt 47 %: etwas leichter. Erzeugung: `docs/qa/combat/2026-12-29/build_sql.py`.

**Offen:** Boss naive leichter (s.o.); Armor allein bleibt der schwächste Buff (+9–18 Pp). SQL (79 Updates) noch nicht auf die Live-DB gespielt.
