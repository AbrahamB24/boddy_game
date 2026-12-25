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
