# Masteragent – Zustand (STATE.md)

Gestartet: 2026-12-24. Regeln: siehe Masteragent-Prompt. Frühere Messwerte zählen nicht als Nachweis.

## Durchgang 1  (Status: läuft)

| # | Bereich | Status |
|---|---|---|
| 1 | Tutorial/Einstieg | Starter Feuer gespielt (D1): OK, 3 Befunde offen; Wasser/Pflanze-Starter noch offen |
| 2 | Aufbau/Produktion/Kosten/Zeiten | gespielt + gemessen (Holz/Stein/Fisch/Gold pro Stunde, Kosten, Starter-Ziele dicht). Offen: Scout Post, Stufe-2-Bauten live, F11-F13/F15 |
| 3 | Wirtschaft (Gold, Ressourcen, Handel) | begonnen: Live-Config gelesen (survivalGoldPerFloor=3 live => Gold-SQL vom 16.12. ist angewendet), Gold-Kappe live 400 (Lager), +1 Gold/h Burg. Spielen/Messen der Gold-Quellen offen |
| 4 | Kampf | offen |
| 5 | Monster (Budgets, XP, Evolution) | offen |
| 6 | Expeditionen/Fang/Schritte | offen |
| 7 | Zucht/Brut | offen |
| 8 | Heilung/Items/Handwerk | offen |
| 9 | Forschung/Pfad/Orte/Ära-Übergang | offen |
| 10 | Gilde/Turm/Tagesaufgaben | offen |
| 11 | Arena/PvP/Survival | offen |
| 12 | Sonderressourcen/Shop/Avatar | offen |
| 13 | Zeit-Tore Ära I | offen |
| 14 | UI-Fluss kleine Screens | offen |
| 15 | Audio/Animation Sichtprüfung | offen |
| 16 | Performance-Stichprobe | offen |

## Protokoll
- 2026-12-24 Start. Baseline: HEAD 949548e8, 690 ungeommittete Änderungen im Arbeitsbaum.
  Andere Sitzungen offen (idle): „Neues Starter-Monster Pflanze", „Gebäude-Übersicht für Animation und Optik".
  Nächster Schritt: flutter analyze + flutter test Baseline.
- 2026-12-24 11:10 Baseline: flutter test = 1727 grün (EXIT 0, ~11 min). flutter analyze = 19 Hinweise (infos + 3 unused-warnings in test/, kein Fehler). Dateien: baseline_test.txt, baseline_analyze.txt.
  Nächster Schritt: Web-Build + Playwright-Harness aufsetzen, Bereich 1 (Tutorial) spielen.
- 2026-12-24 11:30 Live-DB lesbar per `supabase db query --linked` (game_config: heal_balance, species_balance, tuning_campaign, tuning_settlement, xp_balance; killFactor live = 6, killExponent 1.8). Noch zu klären: welche der offenen SQL-Bündel (balance_systeme_gesamt_2026-12-09, Gold, Level80/Plätze …) live schon angewendet sind – vor jeder Messung gegen den Repo-Stand abgleichen.
  Nächster Schritt: Release-Web-Build (Hauptbaum, Fallback Worktree), Playwright-Harness, Bereich 1.
- 2026-12-24 12:00 Web-Release-Build aus Hauptbaum OK (333 s, build/web). Harness im Scratchpad: serve.js (Port 8765), login.js (Playwright, headless-shell 1255, Swiftshader), Tap = move/down/up mit Waits. Login mit altem QA-Account (qa-boddy-tutorial-2026-09-30@mailinator.com) klappt; Laden in Swiftshader dauert >60 s bis zum Dorf (nicht als Hänger werten). Account-Stand: lastUpdatedAt heute 10:41 -> wird evtl. von anderen Agenten mitbenutzt; für saubere Läufe eigenen Account anlegen oder per Profile > Reset progress (RESET) zurücksetzen.
  Befund (offen, prüfen): AudioPlayers-Exception "Failed to set source music/theme_horizon.mp3" im Web (Headless, evtl. nur Codec-Problem von headless-shell; in echtem Chrome gegenprüfen).
  Nächster Schritt: eigenen Wegwerf-Account / Reset, Tutorial (Bereich 1) von vorn durchspielen. Persistenter Treiber (HTTP) statt Einzel-Skripte bauen.
- 2026-12-24 12:40 Eigenen Account anlegen scheitert: Registrierung ok, aber keine Bestätigungsmail im Mailinator (3 Min). User-Entscheid: alten QA-Account zurücksetzen -> erledigt (Profil > Reset progress). Start-Stand nach Reset: Holz 750, Stein 300, Fisch 20, Gold 20 (+1/h), Energie 100 %, 0/5 Monster. Persistenter Treiber: Scratchpad drv.js + q.sh (tap/type/key/wheel/shot/logs), Port 9000.
  Bereich 1 (Tutorial) läuft: Kapitel 1 „Your Monster" Willkommenskarte (Wick).
- 2026-12-24 13:30 Durchgang 1, Bereich 1 Tutorial (Starter Emberkit/Feuer), bis Kampf 1 gespielt: Willkommen → Starterwahl → Karte → Kampf 1 (Tidelord, scripted) → Sieg 2 Sterne, Lv 1→2, +20 Gold. Gefuehrte Hinweise (Rundenfolge, AP, Guard, Trank, Surge ×0,5) funktionieren, kein Softlock.
  Beobachtungen (noch NICHT behoben, einordnen):
  F1 Anzeige-Zahlen: Emberkit Starterkarte 373, Detail 380, Team-Picker-Karte 216, im Kampf HP 40, Detail-HP 83/83 → mehrere Kennzahlen für dasselbe Monster; pruefen was jede bedeutet (Macht/HP-Skalierung im Tutorial?).
  F2 Gegner-Macht Kampf 1 schwankt je Ansicht 315 → 310 → 302 (Wildwurf pro Oeffnen?) – bei scripted Tutorialgegner sollte der Wert fest sein.
  F3 Starter-Macht: Emberkit 373, Tidelord 331, Vineguard 381 (Wasser ~13 % unter den anderen).
  F4 Vineguard-Kartenbild: Tier fast aus dem Bild (Kunst, nicht mein Auftrag → nur melden).
  F5 Kampf 1 ist hart: 3 Gegnerzuege bringen den Starter auf 14/40 HP (Trank-Lehre beabsichtigt); Sieg mit 2 Sternen.
  Nächster Schritt: Weiter im Tutorial: Kapitel 3 Hospital, Kapitel 4 Fang, Kapitel 5.
- 2026-12-24 14:10 Tutorial Kap. 3+4 gespielt, ohne Softlock: Hospital 72 Holz/48 Stein/1 min (Fertigstellen 1 Gold), Strasse frei, Arbeiter stationieren (Heilzeit nur -1 %), Heilung 27 Fisch/1m24 (Gold-Skip 13), Jagd 500 Schritte (im Tutorial 10), Gold-Skip 1, Fang per QTE (Übungsköder 10 %) → 2. Emberkit Lv5. Jetzt Kapitel 5 „Push on".
  Weitere Beobachtungen: F6 Emberkit Lv2 HP 86 / ATK 25 / DEF 75 / SPD 19 → DEF 3× ATK bei Feuer-Starter (Kampfbereich 4/5 prüfen). F7 gefangener wilder Emberkit Lv5 hat Macht 79, eigener Lv2 394 → Machtskala wild vs. eigen inkonsistent. F8 Ködermenue-Titel abgeschnitten („CHOOSE YOUR BA…"). F9 Wild-Fang-QTE: ohne jede Eingabe nach ~15 s gefangen (Tutorial, korrekt).
- 2026-12-24 14:40 Bereich 1 (Starter Emberkit): Tutorial komplett gespielt (≈12 min), kein Softlock, Graduation-Karte kommt. Endstand: Holz 678, Stein 258, Fisch 0, Gold 86, Lv3 Emberkit + wilder Emberkit Lv5, 2/5 Monster. Kampf 2: Quackling Lv2 (Macht 170) → 3 Sterne, +60 Gold, +32 XP; Belohnung Kampf 2 = Holzlager, Fischladen, Steinlager, Scout Post; Kampf 3 = Sparkit Lv4 (351), Belohnung Köder/Kleines Haus/Bauplatz/Gebiet.
  F10 Siegbildschirm: Belohnungs-Chips unter der XP-Leiste erscheinen winzig/leer (Layout-Bug? bei nächstem Sieg gegenprüfen).
  F11 Fisch 0 nach dem Tutorial (Heilung kostet 27 Fisch) → nächste Heilung erst nach Fischladen möglich, Gold-Skip 13 Gold; Lauf zeigt, ob das als Sackgasse wirkt (Bereich 2/8).
  Beweisbilder: docs/qa/master_run_2026-12-24/.
  Nächster Schritt: Bereich 2 Aufbau ab diesem Stand (Fischladen/Holzlager/Steinlager bauen, Produktion messen), danach Wasser- und Pflanze-Starter-Tutorial.
- 2026-12-24 15:30 Bereich 2 (Aufbau) begonnen, Emberkit-Lauf nach Tutorial. Gebaut (je 1 Bauplatz, Bauzeit je 1 min, ein Baumeister): Fischladen 108 Holz/72 Stein, Holzlager 120/80, Steinlager 120/80. Scout Post 84/56 (Civic-Tab). Hospital-Upgrade L2 98/65, 1m59. Holzlager-Upgrade L2: 162 Holz/108 Stein/4 min, „Wood 5.2/h, Workers 2".
  Fakten: Burg +20 Holz, +20 Stein, +1 Gold/h; Lager 500 Holz/500 Stein/500 Fisch/400 Gold; Wohnplätze 5; Hammer-Anzeige 1/1 → nach 1. Strassenstück 1/2.
  Nach Bau liefern die Lager nichts: Dialog „No road / offline / Connect to a road to staff this workshop". Strassen entstehen als Kette (✓ → Pfeile) — ein Stück an der Burg schaltete bereits das Steinlager online (Stein +20 → +24/h).
  F12 Steinvorrat nach 3 Bauten (≈4 min): 29. Burg-Stein 20/h → nächster Bau erst nach ~2–3 h oder Steinlager-Produktion; Wartezeit-Tor gewollt? → Bereich 13 messen.
  F13 Holz steht bei 332 + 20/h, Lagerkappe 500; Tutorial gab 750 (Überlauf, wird gekappt?).
  Nächster Schritt: Strassen zu Holzlager + Fischladen legen, Arbeiter stationieren, Produktion pro Stunde messen (Energie 98 %), Scout Post bauen, dann Zeit per Dev-Modus vorspulen.
- 2026-12-24 17:30 Bereich 2 Fortsetzung (Strassen/Anschluss), Emberkit-Lauf.
  Regel (game_engine.dart connectedBuildingIds): Gebäude läuft nur, wenn auf der Zelle VOR seinem Eingang (kBuildingEntrance) eine Strasse liegt, die per Flood-Fill von einem Burgtor erreichbar ist. Burg hat 4 Tore (Süd (5,9), Ost (9,4), Nord (4,0), West (0,5)).
  Stand DB (QA-Account): Burg (25,19), Fischladen (21,22) – Westtor der Burg zugebaut, Eingang (23,25)→Strassenzelle (23,26) bzw. (22,21) NOCH OHNE STRASSE → Fischladen offline, Fisch bleibt 0. Holzlager (35,22) jetzt online (Holz +20 → +24/h), Steinlager (28,14) online (Stein +24/h).
  F14 Strassen-UI (Bereich 14): (a) beim Weiterlaufen der Pfeil-Kette über EXISTIERENDE Strassen löscht jeder Schritt die Strasse unter dem Kopf („Rückweg = löschen", gewollt, aber im Test ungewollt 6 Strassen verloren – kein Hinweis); (b) ✓-Knopf der Strassen-Kette liegt bei Kopf am rechten Rand unter den Seitenknöpfen (Glocke/Aufträge) → nicht antippbar, Karte muss gezogen werden; (c) die Kamera springt beim Öffnen des Strassenmodus zurück auf Standard, Pfeile am oberen Rand verschwinden unter der Kopfleiste; (d) 10 Strassenkacheln für einen Fischladen = ca. 25 Taps, Neuling hat dafür kein Auto-Verbinden. → Vorschlag: „Strasse zum Eingang automatisch" beim Bauen.
  F15 Auto-Platz setzt den Fischladen so, dass er das Burg-Westtor zubaut (nur Süd-/Nord-/Ost-Tor frei) → pruefen ob der Auto-Platz Burgtore meiden soll.
  Fazit Spielgeschwindigkeit: ein Bau+Strasse+Arbeiter-Zyklus kostet im UI >40 Tool-Aufrufe; fuer die Breite (6 Spielweisen x 3 Starter x alle Bereiche) braucht es zusaetzlich die Simulatoren (docs/qa/balance/*/sim_*.js, probe_*.dart.txt) gegen Live-Config; UI-Spiel bleibt fuer kritische Fluesse (Tutorial, Bauen, Kampf, Fang, Heilung, Expedition).
  Nächster Schritt: Fischladen anschliessen (Strasse (30,18)..(22,18) → (22,19..21) via Nordtor), Arbeiter einsetzen, Produktion messen; dann Zeit per DB-Zeitstempel (nur QA-Account) vorspulen.
- 2026-12-24 18:30 ZEIT-SKIP #1 (QA-Account, nur resources+energy_state last_updated_at −6 h, protokolliert in docs/master_run/timelog.md): Ära I, Burg + Holzlager L1 + Steinlager L1 + Fischladen L1 + Hospital L1, KEINE Arbeiter, Energie 93,4 % → 68,4 % (−25 %/6 h). Ertrag laut Willkommen-zurück-Karte: Holz +144, Stein +144, Gold +6, Fisch +17 → 24 Holz/h, 24 Stein/h, 1 Gold/h, 2,9 Fisch/h. → Grundrate ohne Arbeiter: Holzlager +4/h, Steinlager +4/h, Fischladen +2,9/h (+Burg 20/20/1).
  Energie-Pool hat Verteilung dist_wood/stone/food/build je 25 %.
  Fischladen jetzt online (Strasse (23,26) über Südtor-Reihe y=29). 22 Strassenkacheln.
  Nächster Schritt: Arbeiter einsetzen (Emberkit → Holzlager, wilder Emberkit → Steinlager), erneut 6 h, Differenz = Arbeiterwert (Soll laut Doku: mult 0,2).
- 2026-12-24 19:10 Arbeiterwert (UI, Holzlager L1): Basis +4,0/h (energiefrei), Arbeiter +0,2 je Statpunkt → Emberkit Lv3 (Stat 6) +0,8/h, wilder Emberkit Lv5 +0,7/h = ~3 % der Gesamtholzrate (Burg 20 + Lager 4). Holzlager L2: 5,2/h (+30 %) für 162 Holz/108 Stein/4 min → Amortisation ~225 h (nur Holz gerechnet). Befund F16: Aufwertung L1→L2 rechnet sich nicht als Produktion (Zweck = Slots/Ära-Fortschritt?) → in Bereich 2/3 mit Simulator (sim_aera1.js) gegenrechnen.
  Doku-Abgleich: Bauzeit L1 1 min ✓ (docs §13.2), 2 Bauplätze ✓ (HUD 1/2…), Startbestand 678/258/0/86 ✓ (Live), Willkommen-zurück-Karte funktioniert.
  F17 Kosmetik: im Arbeiter-Picker bricht das Label „Production" um („Productio/n").
  Plan UI-Kampf: Auto-Knopf im Kampf nutzen (ca. 8 Aufrufe pro Knoten), Heilung per Gold-Skip oder Fisch.

## Protokoll 2026-12-24 (Nachtrag)
- User: Kartendrehung NICHT hier, macht ein anderer Chat.
- Starter-Ziele dicht + Pille (_nextGoalChip) gebaut; im Live-Build bestätigt: Pille zeigt «Claim: Build a Woodcutter's Camp 60/80» in Gold.
- Slot-/Warteschlangen-Chips im Baumenü wiederhergestellt (Sichtprüfung offen).
- Falle: build/web war nach abgebrochenem fremdem Build leer (assets/assets leer, AssetManifest 404) -> Karte schwarz. Neu gebaut (build_web3.log).
- Falle: drv.js /eval nimmt den Code als Query-Parameter js=..., nicht als Body; Service-Worker vor Reload löschen.
- Offen: Sichtprüfung Ziele-Liste + Slot-Chips, volle Testsuite, Bereich 2 (Scout Post, Upgrade-Wirtschaft), Bereiche 3-16.
- Voller Test nach den Änderungen: 1734 grün (test_after.txt). Pille + Einlösekette live geprüft (Holz/Stein steigen, Pille springt weiter), Slot-Chips 0/2 + 0/1 im Baumenü sichtbar (docs/qa/master_run_2026-12-24/z1,z3).
- Fund F18: Ziele-Zeile «…level 2» klebte am Zähler «1/2» -> 8 px Abstand (settlement_screen.dart). Wirkt erst nach nächstem Web-Build.
- F16 eingeordnet: Upgrade L1->L2 amortisiert sich mit leerem Lager erst nach ~225 h, mit 1 Arbeiter/voll besetzt nach 29-62 h (docs/balancing.md 11.3). Gewollt (Upgrade = Entscheidung); die neuen Starter-Ziele (Lager auf Stufe 2: 120/120) decken die Upgrade-Kosten fast. Kein Eingriff.
- Scout Post live platziert (✓ ohne Verschieben): Kosten 84/56 exakt abgebucht, Bauzeit 1 min. Der Auto-Platz setzt ihn an eine freie Stelle; Strassenanschluss noch nicht geprüft.
- Befund F19: Ziel-Pille schneidet lange Titel ab («Upgrade the Woodcutter's Camp to le…»). Befund F20: im Platzier-Modus verschiebt ein Zug auf der Karte nur die Kamera, nicht die Vorschau (Harness: Vorschau per Tap platzieren).
- Harness: Web-Build jetzt in eigenen Ordner scratchpad/qaweb (flutter build web -o ...), Server serve.js zeigt dorthin; build/web wird von anderen Chats überschrieben.
- Bereich 3 Stand: Gold live: Kappe 400 (Burg-Lager), +1/h; Kampf 1 +20, Kampf 2 +60, Tagesziele 15-25. Memory 2026-12-16 nannte 2000 als Burg-Kappe (Code) – live gilt 400; beim Gold-Messen gegenprüfen.
- ZEIT-SKIP #2 (24 h, QA-Konto, timelog.md): Holz/Stein standen schon an der Kappe 500 -> 0 Gewinn sichtbar (Lager voll nach <1 Tag ohne Ausgeben); Gold +24 (= 1/h, passiv nur ~24/Tag), Fisch +69 (2,9/h), Energie 45% -> 0%, Emberkit Lv3 -> Lv4 (Arbeits-XP), Scout Post fertig. Willkommen-zurück-Karte zeigt nur Gold+Fisch (Holz/Stein fehlen, weil nichts dazukam).
  Befund F21: Wer einen Tag nichts ausgibt, verliert die Produktion (Kappe 500 bei 24/h = 21 h bis voll). Mit dichten Starter-Zielen/Bauen unproblematisch, aber Lager-Upgrade/Storehouse früh sichtbar machen. Gold passiv nur 24/Tag: Gold kommt fast nur aus Kämpfen/Tagesaufgaben.
- F22 (ECHTER FEHLER, behoben im Code): beim Laden lief der Offline-Tick VOR dem Laden der Tagesaufgaben. Ein offline fertiggestellter Bau meldete finishBuildings -> _saveDailyTasks speicherte den leeren Default-Zustand ueber den gespeicherten => eingeloeste Starter-Ziele (goals_claimed) und Tagesfortschritt gingen verloren, Ziele wieder einloesbar (Gratis-Belohnung). Live in der DB bestaetigt (goals_claimed [] nach 4 Einloesungen). Fix: Tagesaufgaben-Restore vor den Tick gezogen (settlement_controller.dart, load()). Live-Verifikation nach Web-Build offen.
- F22 live nachgeprueft (neuer Build): Einloesung wird gespeichert (goals_claimed in DB: build_wood_camp, build_stone_camp, build_fish_shop, roads_10), bleibt nach Neuladen. Der Sonderfall "Bau wird offline fertig" konnte nicht ausgeloest werden (2. Scout Post wurde nicht platziert) -> nur per Code-Logik abgesichert.
- Voller Test nach F22-Fix + F18: siehe test_after2.txt
- Bereich 4 Kampf live: Battle 3 (Sparkit Lv4, Macht 341 vs eigene 420 = 1.23x) per AUTO gewonnen, 2 Sterne, Team 33% HP uebrig, +91 XP (Lv5), +20 Gold erstmalig. Anzeige: Reward-Chips unten winzig (F10 bestaetigt).
- Heilung live: K.O. Lv5 = 63 Fisch + 2h43m (Gold-Skip 2290!), leicht verletzt Lv4 = 5 Fisch/10m54s; Hospital 1 Slot ('No room - treat somebody first'). Fisch 2.9/h => ein K.O. = ~22 h Fischproduktion; laut balancing.md ~l.766 gewollt (Niederlage soll weh tun). Niederlage bei 15% HP vs Sparkit Lv5 gegatet ('Your team needs healing'). Pre-Fight-Macht zeigt 420 trotz 15% HP (Hinweis fehlt).
- Bereich 4: Battle 4 (Sparkit Lv5 ~340-350) mit gesundem Emberkit Lv4 (420) gewonnen: 2 Sterne, nur 20% HP uebrig, +136 XP (Lv5-Monster bekam bei Battle 3 +91). Mit 15% HP verloren -> Schwierigkeit/Gating plausibel. Builders Hall freigeschaltet.
- Bereich 6 Expeditionen live: Expedition-Dialog zeigt "No expedition slots — build a Scout Post", obwohl der Scout Post fertig ist (Auto-Platz (32,13), kein Strassenanschluss). F23: Falle fuer Spieler (Starter-Ziel verlangt Scout Post, Slots kommen erst mit Strasse). Fix: Controller-Getter scoutPostWithoutRoad + Text "Scout Post has no road — connect it" im Launch-Sheet (expedition_launch_sheet.dart). Analyse laeuft; Sichtpruefung nach naechstem Build offen.
- F23 live bestaetigt: Dialog zeigt jetzt 'Scout Post has no road — connect it'. Ursache bestaetigt (kein Strassenanschluss).
- Voller Test nach F23-Fix: test_after3.txt
- F15/F23 Ursachenfix (Code): firstFreeSpotFor (settlement_controller.dart) prueft jetzt bei "Tuer kann Strasse nehmen" zusaetzlich, ob die Tuerzelle vom Strassennetz (Strassen + Burgtore) ueber <=14 legale Strassenzellen erreichbar ist (BFS einmal pro Aufruf). Vorher landete der Scout Post (32,13) hinter Burg/eigenem Fussabdruck ohne erreichbaren Anschluss. Analyse laeuft; Live-Pruefung (neuer Account/Reset noetig, sonst Bestand) offen.
- Test auto_placement_test.dart: neuer Test 'door of the auto spot can reach the castle gates by road' (gruen). Auto-Platz-Fix kompiliert, 12 Platzierungstests gruen.

## Entscheide des Users (2026-12-25)
- F21 Lager-Kappe 500: bleibt wie sie ist (bewusst knapp).
- Gold-Kappe der Burg: 400 ist richtig (Gedaechtnis "2000" falsch) -> keine Aenderung am Spiel.
- F14/F20 Strassen-UI: "Ziehen zum Bauen" gewuenscht. Umgesetzt in settlement_map.dart (_chainPointerDown/Move, _chainFollow; Kamera-Pan waehrend einer Kette aus, Pinch bleibt). analyze: nur 1 alte Info (Zeile 860), nicht von mir. LIVE NOCH NICHT GEPRUEFT (naechster Web-Build).
- Gebaeude-Review (fish_shop/gold_vault/healing_hut, 5 Punkte): User sagte "stopp, ignorieren" und danach "Ignorieren, kein Auftrag". Nichts angefasst.
- Web-Build qaweb (08:30) enthaelt die Auto-Platzierung (BFS), aber noch NICHT das Ziehen.

## Live-Pruefung Auto-Platzierung (2026-12-25, qaweb 08:30)
- Zweites small_wood_camp per Auto-Platz gebaut (Kosten 120/80 abgezogen, Slot belegt). DB: Camps bei (35,22) und (21,17); (35,22) ueberdeckt die Strassenzelle des Ost-Tors (35,23) -> vermutlich das alte Tutorial-Camp, (21,17) das neue. Nicht eindeutig (placed_buildings hat keine created_at-Spalte), Sichtpruefung auf der Karte bei Standard-Zoom nicht moeglich (Strassenzellen ~6 px).
- Scout Post (32,13) bleibt ohne Strasse; Tor-N-Strasse (29,18),(30,18) -> Tuerzelle (35,19) waeren ~6 Strassen, per UI-Kette im aktuellen Build nur mit Zoom machbar. Ziehen-zum-Bauen kommt erst im naechsten Build.

## Live-Pruefung Ziehen + Auto-Platz Scout Post (2026-12-25, qaweb 2. Build)
- ZIEHEN ZUM BAUEN LIVE OK: Strassen-Session -> erstes Feld bestaetigt -> ein Fingerzug von (465,215) nach (530,250) legte 4 Strassen ("5 laid"), Kamera blieb stehen. DB: Strassen (37..41,31).
- Auto-Platz Scout Post (2.): landet bei (21,30) rot 0, Tuerzelle (24,36). Weg von den Strassen (27,29)->(27,36)->(24,36) ~10 Zellen, also innerhalb der BFS-Reichweite 14 (der alte bei (32,13) hinter der Burg war unerreichbar). Anschluss per Strasse noch nicht gelegt: Ghost startet in Bildmitte, Zoom-Stufe macht Zellen ~6 px -> Anbindung per UI bleibt Fummelei.
- Offen: Scout Post anbinden (Ghost nach Zug mit Kamera nahe Tuerzelle starten), dann Bereich 6 (Expedition) spielen.
- F24 (selbst gefunden, behoben): Ziehen ueber BESTEHENDE Strassen loeschte sie (alte "Zurueck loescht"-Regel der Pfeile) -> Nordtor-Strasse (29,18) war weg. Mit der Kette-✗ zurueckgenommen (DB wieder ok). Fix: _chainStep(drag: true) laeuft ueber alte Strassen ohne Loeschen; nur Strassen DIESES Zugs werden beim Zurueckziehen genommen. Neuer Build laeuft, live noch zu pruefen.
- F24 live bestaetigt behoben: Ziehen ueber alte Strassen (28..31,18) loescht nichts mehr. Zug nach Westen endet bei "Space is occupied" (24,18): das neue Holzlager (21,17) belegt x21-24,y17-20. Zug nach Osten endet bei (31,18): Scout Post (32,13) belegt x32-37,y13-18, Burg x25-34,y19-28, altes Holzlager (35,22) belegt die Ost-Tor-Zelle. Scout Post 1 (32,13) ist auf dieser Insel wirklich nicht anbindbar (nur per Umbaumodus verschieben). Stroke mit ✗ zurueckgenommen, Nordtor-Strassen (29,18),(30,18) intakt.
- F25: auf diesem QA-Konto ist die Burg von Gebaeuden eingekesselt -> Expedition erst nach Umbau; Bereich 6 per Sim/Test statt Live.

## Bereich 5 Monster (2026-12-25, Live-Daten species_defs, nur gelesen)
- Unit-Tests xp_balance/species_budget/species_balance/level_growth/stat_budget: 51 gruen.
- 30 Arten. Summe der 4 Kampfwerte (hp+atk+def+spd) Stufe 1 / Stufe 3, Mittel je Seltenheit: common 123/-, uncommon 140, rare 140, epic 159, legendary 156 (nur 2 Arten: terraking 168/262, solarion 145/226).
- F26: Rohsumme ist kein Mass fuer Staerke (Archetyp-Budget, hp billig), aber Auffaelligkeiten: Solarion (legendary) Stufe 3 = 226 liegt UNTER Sparkit (common, tank) 252, Glacielle (uncommon) 273, Nightblade (rare) 280; Epic Infernoclaw/Vineguard 296. Legendary Mittel (156) < Epic (159), Rare = Uncommon (140). Evo-Level passt (common 7-15/25-36 ... legendary 26/51).
- Entscheid noetig: sollen Legendary im Kampf sichtbar ueber Epic liegen (Kampfsonde mit Live-Daten + Budget-Anhebung), oder reicht der Archetyp-Mix? Nichts geaendert.
- Kampfsonde (Live-Daten, Round-Robin 30 Arten, gleiche Stufe, 12 Laeufe/Paar; Skript docs/master_run/probe_round_robin_test.dart.txt, Ergebnis probe_round_robin_2026-12-25.txt): Siegquote je Seltenheit bei L60 (alle entwickelt): common 32 < uncommon 51 < rare 54 < epic 63 < legendary 93. Legendary sind also im Kampf klar am staerksten (L8 87, L20 56, L40 78, L60 93); die Rohsumme taeuschte. Einbruch bei L20 (56%) und Rare/Epic bei L40 schwach (33/45%) sind Evolutions-Timing (Rare/Epic entwickeln erst bei 41-45, Legendary 26/51).
- F26 geschlossen: KEINE Anhebung noetig. Kleinigkeit: rare (54) kaum ueber uncommon (51) bei L60.

## Bereich 7 Zucht/Brut + 8 Items/Heilung (2026-12-25, Live-game_config nur gelesen)
- Zucht: breedHours/hatchHours common 16 / uncommon 32 / rare 64 / epic 128 (= Doku 16/32/64/128), breedingK 35000 (= Doku), breedGoods 10/18/30/60/90. Legendary 24 h ist absichtlich (Legendaere paaren nicht: breeding_controller.dart:231, "Legendary creatures cannot breed."). Keine Abweichung.
- Fang: catchRate 1.2/1.05/0.9/0.75/0.6, catchHits 1/2/3/4/5 stimmen mit Code-Default ueberein.
- Heilung: heal_balance koMultiplier 2, healSecondsPerHp 25/30/40/55/75, healGoodsPerHp .2/.25/.3/.35/.4 (steigend, plausibel). healMaxCut 0.9.
- Items: Live-Tabelle item_defs ist LEER -> Code-Defaults gelten (item_definitions.dart). Preise streng steigend: minor_potion 40HP 20g, potion 100HP 45g, revive 70g; Koeder 20g(+5%) ... 420g(+40%), Verkauf ~30% vom Kauf. Fruehe Goldquelle 1 g/h -> ein Trank = 20 h Gold: gewollte Goldknappheit (Gold-Balance 2026-12-16). Keine Abweichung, nichts geaendert.
- F27 (Hinweis): game_config.baseGoldStorage = 100 (Start); die Burg hebt auf 400 bei Lv1 -> deckt sich mit "400 ist richtig".

## Bereich 9-11 (2026-12-25, Live-DB gelesen + Tests)
- Pfad: 38 Knoten; 1-20 Era I (Gebiet verdant_hollow, Gegner-Stufe 1->15, Boss auf 20 mit Training Grounds + 2 Erweiterungen), 21-38 Era II OHNE Gebiet/Gegner (ne=0): reine Belohnungs-Huelle, bekannt (Aufbau-Redesign, Ära II zuerst Konzept). Era-II-Kosten 1000 Holz + 800 Stein (> Basislager 500, braucht Storehouse-Ausbau; Doku Lager-Tabelle deckt das). Knoten 2 und 8 schenken beide scout_post (2. Posten erlaubt, maxCount 2) -> gewollt.
- Tests gruen: arena_rules, daily_tasks_reachable, daily_tasks_v2, guild_boss, guild_tower, guild_studs, pvp_determinism, survival_run (32).
- Keine Aenderung, keine neue SQL.

## Bereich 12-16 (2026-12-25)
- 12 Sonderressourcen/Shop/Avatar: nur ueber Tests (portrait_test, workshop_role_effects, Voll-Suite 1735 gruen), nicht live gespielt.
- 13 Zeit-Tore Ära I: Doku §13.4/13b bleibt der Stand (Aktiv 6,8-8,8 Tage, Optimierer 2,9-5,5, Heil-Skip x5). Offener User-Entscheid "harte Untergrenze 5 Tage braucht Zeit-Tor" besteht weiter, keine neue Mechanik gebaut. Neue Start-Ziele (dichter Anfang) aendern nur den Anfang (Ressourcengeschenke), nicht die Kampf-/Pfadkurve.
- 14 UI kleine Screens: ui_responsive_smoke_test (105 Faelle bis 568x320) + mobile/overworld/ui_layout_kit/portrait gruen.
- 15 Audio: sfx_gate_test, ambient_gate_test gruen; Hoerprobe nicht moeglich (headless).
- 16 Performance: Web-Build 3x erfolgreich (~470-630 s), main.dart.js ~6,0 MB; keine Profilmessung in diesem Lauf.

## Durchgang 2 (2026-12-25)
- F17 behoben: pickerCompareRow (picker_stage.dart) – Label jetzt 72 px, FittedBox scaleDown, 1 Zeile ("Production" brach als "Productio/n"). analyze ohne neue Befunde, Picker-/Responsive-/Karten-Tests gruen (61). Live nicht gesehen.
- F13 geschlossen: Holz ueber Kappe ist Absicht (Ziel-Belohnungen werden "ueber dem Lager-Limit gutgeschrieben", balancing.md 1498).
- F11/F12 durch die neuen Start-Ziele (Fischladen-Ziel, Stein-/Holzlager-Ziele mit Ressourcen) entschaerft; kein Eingriff.
- Offen: F8, F10 (Siegbildschirm-Chips, beim naechsten Sieg ansehen), F19, F20, Live-Pruefung Expeditionen/Fang.

- Live (Build 2026-12-25 17:2x): F17 bestaetigt, "Production" im Worker-Picker einzeilig. Volle Suite 1736 gruen.
- Expeditionen/Fang live: nicht spielbar, weil die Scout Posts des QA-Kontos ohne Strasse sind (Karte klein, Zeilen in der Arbeitsliste nicht antippbar). Abdeckung nur per Tests + Probe. F10/F19/F20 bleiben offen.
- F19 behoben: Ziel-Chip maxWidth 380 -> 440 (laengster Titel 39 Zeichen). Analyze sauber, Tests gruen, live nicht gesehen.
- F20 geschlossen (gewollt): Vorschau wird am Gebaeude gezogen (_ghostScale*), Tippen daneben setzt um, Ziehen auf freier Flaeche schwenkt die Karte.
- Rest offen: F8, F10 (echter Sieg noetig), Expeditionen/Fang live (frisches QA-Konto), Zeit-Tore (neue Mechanik), Audio, Performance.
