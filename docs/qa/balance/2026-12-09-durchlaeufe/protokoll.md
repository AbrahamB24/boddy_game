# Durchläufe Ära I — 2026-12-09/10

**Stand live:** ALT. `supabase/balance_systeme_gesamt_2026-12-09.sql` ist NICHT
angewendet (Live-Dump `docs/qa/balance/2026-12-09/live`: Pfad 3–19 mit alten
Gegnern, keine Kampfschule auf einem Knoten, Fischköder nur auf 2 Knoten).
Der neue Stand ist nur **simuliert**: `make_new_state.js` baut aus dem Live-Dump
plus den SQL-Werten `live_neu/` (Arten-Faktoren, Kits, Pfad, Belohnungen).

Kennzeichnung: **[G]** = im echten Spiel gemessen (Playwright, Wegwerf-Account),
**[S]** = Simulation (Dart-Kampfengine 200 Läufe/Zelle + Tagesmodell `sim_laeufe.js`, 300 Läufe).

## Werkzeuge / Rohdaten
| Datei | Inhalt |
|---|---|
| `timelog.csv` | Lauf 1 live, jeder Schritt mit übersprungener Zeit und Methode |
| `L1_*.png` | Beweis-Screenshots Lauf 1 |
| `probe_durchlauf_test.dart.txt` | Kampf-Probe (nach `test/` kopieren, `PROBE_PATH`/`PROBE_OUT` setzen) |
| `table_alt.json`, `table_neu.json` | Siegquote/HP/Aktionen je Knoten × Team-Lv 1–10 × kit/naiv [S] |
| `hp_alt.json` | Instanz-Max-HP je Art/Level (für Heilkosten) [S, Engine] |
| `sim_laeufe.js` → `laeufe_alt.json`, `laeufe_neu.json`, `laeufe_neu_ohne_goldskip.json`, `laeufe_neu_3000schritte.json` | Tagesmodell der 6 Spielweisen [S] |
| `sim_fang.js` → `fang_wurfquote_sim.txt` | Fang-Minispiel, Wurfquote je Spielertyp [S] |
| `zeit_vs_schritte.js` → `zeit_vs_schritte_slots2.txt` | Schritte × Sitzungsprofil [S] |
| `chart_fortschritt.js` → `fortschritt_knoten_tage.png` | Fortschrittskurve alt vs. neu [S] |

## Läufe

| Lauf | Spielweise | Starter | Boss-Tag alt [S] | Boss-Tag neu [S] | aktiv/Tag neu | Niederlagen neu | Blocker |
|---|---|---|---|---|---|---|---|
| L1 | Pfad-only | Feuer | 7,3 | **11,8** (p90 16,5) | 9 min | 7 | **[G] Softlock-artig:** Fischladen + Scout Post automatisch mit Tür an die Burgmauer gesetzt → kein Straßenanschluss → 0 Fisch, 0 Expeditionsslots, K.O.-Starter braucht 59 Fisch. **Behoben** (Auto-Platz) |
| L2 | Aufbau zuerst | Wasser | 6,8 | 7,8 | 23 min | 6 | keiner |
| L3 | Sammler/Fänger | Pflanze | 3,6 | 4,6 | 58 min | 8 | keiner (Zeit ist der Engpass, nicht Schritte) |
| L4 | Trainer | Feuer | 5,3 | 6,5 | 30 min | 7 | Training Grounds/Kampfschule live nicht baubar [G] |
| L5 | Faul/AFK | Wasser | 10,8 | 12,8 | 6 min | 7 | Heilblockade (18 Sitzungen) |
| L6 | Optimierer | Pflanze | 1,6 | 2,6 (4,4 ohne Gold-Skip) | 78 min | 8 | keiner — Gold-Skip der Heilung ist der Turbo |

Nur L1 wurde live gespielt (bis zur Blockade am Ende von Tag 0, ~40 min echte
Spielzeit, ~160 min Wartezeit übersprungen bzw. blockiert, 15 Gold für
Tutorial-Skips). Die Läufe 2–6 wurden nach dem Straßen-Befund im Tagesmodell
gerechnet, weil jeder weitere Live-Lauf an derselben Stelle hängen geblieben
wäre und der Fix erst nach einem Neubau des Clients greift.

### L1 Pfad-only, Feuer (live, alter Stand) [G]
- Tutorial: Heilung verlangt 27 Fisch, Start hat 20 → Notregel zieht 20 ab, danach Fisch 0.
- Knoten 2–4 auf Auto gewonnen (Knoten 4 mit 14 % HP übrig); Knoten 5 mit dem angeschlagenen Starter verloren (Auto trinkt keine Tränke); Frostpup (Common Lv 5 aus der Tutorial-Jagd) gewinnt Knoten 5 mit 3 Sternen.
- Heilung K.O. Infernoclaw Lv 4: **59 Fisch + 2 h 32 min** bei 0 Fisch; Gold-Skip nicht leistbar.
- Fischladen + Scout Post per Auto-Platz an die Burgmauer → „No road"; Straße von Hand über die Pfeilkette erreicht die Tür nicht. → Lauf hier beendet.
- Baumenü: keine Kampfschule, keine Training Grounds (`L1_07`).
- UI: `healing_hut_screen.dart:515` RenderFlex 2 px Überlauf (`L1_11`); Taschen-Tabs Packs/Eggs reagieren nicht (`L1_12`); „setState() called during build" im Log; Expeditions-Tipp „A spot you empty out regenerates" veraltet; Frostpup-Karte zeigt Platzhalter-Topf.

### L2–L6 [S]
Siehe Tabelle. Annahmen je Stil stehen oben in `sim_laeufe.js` (Sitzungszeiten,
Schritte, Jagdmenge, Wiederholungen, Turm, Training, Fisch/Tag, Heilplätze, Gold-Skip).

## Fang / Köder [S]
Wurfquote Balkenjagd: normal 42–50 %, geübt 50–58 %, gelegentlich 31–43 % →
Annahme ~45 % (≈ 2,2 Köder je Fang) bestätigt. Live [G]: ohne jede Eingabe
sammelt der Übungswurf 17/60 Skillpunkte.

## Zeit vs. Schritte [S]
Mit 2 Jagd-Slots (Scout Post L1) bekommt JEDE laufende Jagd alle Schritte gutgeschrieben:
3 000 Schritte → 12 Funde ≈ 9,6 Fänge/Tag (über dem Anker 5–8), 6 000 → 18–24
Funde. Die Jagd-Spielzeit (28–56 min) übersteigt das Wunschbudget des
Gelegenheitsspielers (15 min). Sammler mit 3 000 statt 10 000 Schritten: Boss-Tag
4,8 statt 4,6 → **Schritte sind kein Engpass; Zeit und Heil-Timer sind es.**
Arbeiter-Energie: 3 000 Schritte ≈ 4–6 %, 6 000 ≈ 82–86 %, 10 000 ≈ 92 %.
