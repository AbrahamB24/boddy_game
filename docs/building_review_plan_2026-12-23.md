# Plan zum Gebäude-Review 2026-12-23

Grundlage: `docs/building_review_2026-12-23.md` (alle Punkte, Status-Haken).
Regel: tagsüber nur **Einzel-Vorschauen** (vergrössert auf die gezeigte Stelle), das **Voll-Rendern aller Gebäude
läuft über Nacht** in einem Rutsch. Nichts wird committet oder deployt ohne Befehl.

## Phase 0 – Klärungen (vor Beginn, kurz)
1. **Flaggen mit Gildenfahne/Avatar:** Gildenfahne und Avatar sind pro Spieler verschieden. Ins Sheet backen geht nicht.
   Vorschlag: die Flaggen-Fläche wird im Sheet als **leere, wehende Stoff-Fläche** gebacken und in Flutter live mit
   Gildenzeichen bzw. Avatar bedeckt (wie die anderen Live-Elemente). Alternative: neutrales Wappen backen.
2. **Löschen:** `butcher_shop` und alte `combat_school` bedeuten auch Spiel-Folgen (Rezept-/Roster-Zeilen, Tests, bestehende
   Spielstände, Kampfschule als Pfad-Knoten). Vorschlag: aus Roster/Art/Tests entfernen, SQL-Datei, die bereits gebaute
   Exemplare entfernt und Material zurückerstattet. Ersatz der Kampfschule = Training Grounds (bestätigen).
3. Pins ohne Text: `building_plot` [51,89] und `scout_post` [50,93] – vermutlich Steinweg/Kachelgrenze. Wird so behandelt.

## Phase 1 – Aufräumen (kein Render nötig)
- Audit aller Verweise auf `butcher_shop` / `combat_school` (Defs, `building_roster.sql`, Art-Listen, Anim/Entrance/Walkway,
  Tests, Tutorial, Docs, Assets, Render-Presets). Entfernen, Tests grün, SQL-Datei.
- Review-Player zeigt danach automatisch nur noch vorhandene Gebäude.

## Phase 2 – Auswahl-Vorschauen für den User (tagsüber, schnell)
- **10 wehende Flaggen** (Animation: Wind, Welle, hängendes Ende) mit Gildenzeichen/Avatar-Platzhalter als Seite zum Wählen.
- **10 Springbrunnen** (Strahl realistisch, plätschert unten) – existiert Teilbasis in `tool/blender/fountain_mockups.py`.
- Beides als animierte HTML-/Review-Seite, Nummer nennen genügt. Wasser-Look der Karte (`water_kinds`) als Referenz.

## Phase 3 – Kit-Regeln einmal richtig (wirkt auf alle Gebäude)
In `fw_kit.py`, `civic_kit.py`, `town_kit.py`, jeweils mit **automatischer Prüfung**, die bei einem Verstoss den Render abbricht
(`clipcheck.py`, `audit.py` erweitern):
1. **Durchdrückende Streifen / Klippen:** Ursache (halbe Voxelreihen, koplanare Balken) im Raster beheben; Prüfung:
   Balken/Planken/Latten/Fenster/Stützen dürfen sich nicht durchdringen oder koplanar liegen.
2. **Dächer:** immer Überstand (auch Erker, Giebel); Dach-an-Dach angeschmiegt zuschneiden; nie in Turm/Nachbar.
3. **Erker:** niedriger als Hauptdach, Dach steht über, immer mit steilen, kurzen Stützen. Alle Gebäude gleich.
4. **Kamine:** Ziegel enden unter der Kaminhaube, nichts drückt durchs Dach.
5. **Türen/Lampen:** feste Lampenhöhe (hoch genug), Standard = je eine links+rechts oder eine mittig oben; alle Türen.
6. **Fenster:** Licht pro Raum (gleiche Raumgruppe gleich an/aus), viel Licht; Steinfenster-Standard aus builder_camp_r2
   (Ausnahme gold_vault); Sturzsicherung etwas tiefer, benachbarte verbunden.
7. **Zinnen:** durchgehende tiefe Mauer, Zinnen obendrauf.
8. **Steinwege** enden an der Kachelgrenze (Strassenanschluss).
9. **Animationsregeln:** Befestigtes bleibt befestigt (Pflanzen, Fische, Stangen: nur Stoff wehend); Kran/Seil: Seil oben
   fest, wird länger, nur die Last bewegt sich, Kran dreht nie; Wasser wie Karte; Fahnenstange starr.
10. **Kisten/Fässer:** gerade, durchgehende Riemen.

Nach jeder Regel: Probe-Render der betroffenen Stelle (Zoom) an 2-3 Gebäuden, bevor die nächste kommt.

## Phase 4 – Einzel-Punkte pro Gebäude (Liste in building_review_2026-12-23.md)
Reihenfolge nach Umfang: large_house, scout_post, builder_camp, small_quarry, trading_post, storehouse, breeding_hut,
healing_hut, fish_shop, castle, guild_hall, small_wood_camp, hatchery, small_house, training_grounds, gold_vault, building_plot.
Je Gebäude: alle Pins der Runde zusammen ändern, 4-Ansichten-Blatt + Zoom auf jeden Pin prüfen.

## Phase 5 – Nachtlauf (ein Skript, unbeaufsichtigt)
`all`-Lauf: für jedes Gebäude und jede Stufe (`<id>`, `_r1.._r3`) Voll-Render, Anim-Layer, Basis, Tiefenkarte, Packen/WebP,
Art-Box/Entrance/Walkway-Tabellen schreiben, Log je Gebäude, Fehler stoppen nur dieses Gebäude (nicht den Lauf).
Danach automatisch: Clip-/Audit-Prüfung, `flutter analyze`, `flutter test`. Ergebnis-Report in `docs/renders/review/`.

## Phase 6 – Morgen
Review-Player öffnen, Punkte abhaken/neu setzen; Rest in die nächste Runde. Flutter-Seite (Live-Flaggen, Wasser-Anpassung)
getrennt testen. Commit/Deploy nur auf Befehl.

## Risiken
- Kit-Änderungen verschieben andere Gebäude -> darum Prüf-Gates + Nacht-Vollrender als einzige „Wahrheit".
- Rotationen (r1-r3) zeigen Fehler oft nur in einer Ansicht -> Prüfung in allen vier.
- Ein Vollrender dauert ~5 Min pro Blatt (siehe building_standard §10) -> ca. 2-4 h für alles, passt über Nacht.
