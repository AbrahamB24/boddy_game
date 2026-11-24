# Definition of Done: Schildkroete (turtle) und Shadowcat (Nightblade)

Stand 2026-11-24. Stufen: User zaehlt Stufe 1/2/3 = Code s0/s1/s2.
Referenz: Sheet des Users (Shadowcat: docs/refs/nightblade_sheet.jpg; Turtle-Sheet: Pfad vom User, wird turtle_cmp.ps1 / turtle_measure.py als Argument uebergeben).
Ein Monster ist FERTIG erst wenn ALLE Punkte pro Stufe erfuellt sind. "Sieht ok aus" zaehlt nicht.

## A. Statische Form (je Stufe, je Ansicht front / 3/4 / side / back = 12 Gates pro Monster)
1. Silhouetten-IoU gegen Sheet-Crop >= 0.85 (Turtle: turtle_measure.py; Shadowcat: shadowcat_measure.py, Aura des Sheets maskieren). IoU allein reicht NICHT (der Optimierer kann Form gegen Score tauschen).
2. Visueller Vergleich cmp_sN.png (Sheet oben / Render unten): Proportionen (Kopf:Koerper:Beine), Kopfform, Beinstellung, Schweif/Flossen, Musterverteilung muessen stimmen. Pro Ansicht Note 0-100, Mittel pro Stufe >= 90 %.
3. Farb-Klassen-IoU (Turtle: Panzerbraun, Moos, Haut) >= 0.6; Hauptfarben per COL-Zeilen innerhalb ~10 % des Sheets. User-Regeln: Turtle Stufe 3 Haut = Mischton ZWISCHEN dem Gruen von Stufe 1/2 und dem Oliv des Sheets (User-Entscheidung 2026-11-24, ersetzt alle fruehere Aussagen); Shadowcat Fell violett-schwarz.
4. Pflichtmerkmale
   - Turtle: Stufe 1 glatte Meeresschildkroete, klare Plattenoberseiten, glatte Flossen; Stufe 2 Moos als zusammenhaengende Flecken + Sprossen; Stufe 3 stufiger Panzerbogen ueber dem Kopf, grosser eckiger Kopf hoch unter dem Bogen, Beine dicke gestufte Bloecke, 6-8 aufrechte dunkle Farne + Rindenstueck, Moos-Kragen.
   - Shadowcat: Stufe 1 Kaetzchen (kein Horn: der "Horn" im Sheet ist der Schweif von hinten); Stufe 2 Luchs mit hohen spitzen Ohren, violette Ruecken-/Schweif-/Pfotenflammen; Stufe 3 Loewe mit Maehne (bzw. vom User abgenommenem Flammen-Ersatz), Schulterkristalle, grosse geschwungene Schweifflamme (Back-View: breit, rechte Haelfte).
5. Keine losen/schwebenden Teile ausser gewollten Funken; keine fehlenden Teile (Shadowcat: Log darf kein "UNION LOST PARTS" zeigen; immer Stufen 0,1,2 zusammen rendern und pruefen).

## B. Augen
- Phoenix-Rezept KOMPLETT: dunkles Auge, weisser Aussen-Patch, dunkle Braue (owl.eyes() / face() aus phoenix3.py), nach Kopfgroesse skaliert; nie vereinfachen oder weglassen (User hat das 4x wiederholt).
- Hoechstens 1 Highlight-Voxel pro Auge.
- Nicht versunken, nicht abstehend; in Front, 3/4 und Seite lesbar; Kopf-Close-up neben Phoenix-Crop als Beleg (turtle_eyes.py / turtle_eyes_cmp.ps1).
- Shadowcat: keine "Hut"-Braue (zu grosser Brauenwulst, war schon einmal Bug).

## C. Boden / Nahtfreiheit
- Kein Voxel unter der Bodenebene in irgendeinem Frame irgendeiner Animation (ground_report / ground_clamp in monster_rig.py, 0 Verletzungen). Statisch: zmin >= -0.004.
- Keine Nahten/Schlitze zwischen Teilen, kein Flackern (Frame-zu-Frame-Test, AO-Samples >= 24, 40+ Render-Samples, fester Seed). Keine fast koplanaren Ueberlappungen; Bemalung per tw.PAINT statt zweitem Mesh.

## D. Animation (erst NACH A-C erfuellt; bei beiden aktuell NICHT begonnen)
- Pro Stufe EINE eigene Idle (Stufe 1/2/3 verschieden, zum Charakter passend), echte Atmung im Koerper (Brustkorb/Panzer hebt, Kopf folgt verzoegert), kein reiner Root-Bob.
  - Vorschlag Turtle: S1 Kopf rein/raus + Flossenpaddeln, S2 Umschauen/Gaehnen, S3 Kopf heben + Schnauben, Farne wippen.
  - Vorschlag Shadowcat: S1 Schweifschwung + Pfote putzen, S2 Ohren-/Flammenzucken, S3 Bruellen mit echt oeffnendem Kiefer / Flammenwogen.
- Kampf: Anticipation, Strike, Follow-through, Recovery, ganzer Koerper; plus Hurt-Reaktion.
- Lauf (Karte): anatomisch korrekt (Turtle: diagonale Flossen/Beine; Katze: Diagonalgang, Schweifnachschwingen), Fuesse planted; walk_in/walk_out-Blendclips.
- Gates vor jedem Bake: --seams (Clips starten/enden exakt in Idle-Ruhepose), --clearance (0 Verletzungen), Ground-Check, Flackertest; Sheets ansehen.
- Rigid-Parts-Stil; Koerper nicht in zwei gegeneinander kippende Teile teilen (Pose.grow).

## E. Integration (nach Freigabe durch User)
Bake (webp), Spezies-ID + Namen waehlen, monster_sheet.dart, SQL (image_urls), Bestiary-Portrait. Nur lokal committen; Push/Deploy nur auf User-Befehl.

## F. Berichtspflicht
Bei jedem Update das neueste cmp_*/alle_stufen.png zeigen (Read) plus kurze Zahlen (IoU je Ansicht, Prozent je Stufe).
