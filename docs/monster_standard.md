# Monster-Standard (Referenz: Feuer-Tiger, Stand 2026-12-09)

Der Feuer-Tiger (`tool/blender/tiger.py`, `tiger_anim.py`, `tiger_paint.py`, `deflicker.py`)
ist der **Standard für jedes Monster**, bestehende und künftige. Dieses Dokument
sammelt alle Regeln, die zu seiner Ausführung geführt haben. Jeder Chat und jeder
Agent, der ein Monster baut, animiert, backt oder einbaut, hält sich daran.

Stufen: der User zählt **Stufe 1–3**, im Code/Dateinamen heissen sie `s0`–`s2`.

## 1. Fantastisches Element (Pflicht für jedes Monster)

Jedes Monster hat **ein** prägendes fantastisches Element: Flammen, Rauch, Leuchten,
Pulsieren, Funken, Nebel, Blitze, Spiegelglanz, Sporen usw. Es muss **nicht** Voxel sein.

- Es wird **live in Flutter gezeichnet** (Partikel, Glow, Pulsieren), nicht in den
  Körper gebacken. Der Körper wird **ohne** das Element gebacken (`TIGER_NOFIRE`-Muster),
  darum bleiben die Sheets flackerfrei und das Element bleibt flüssig und skalierbar.
- Das Element folgt dem Körper über **Anker pro Frame** (`fire.json`, 9 Anker
  `x,y,upx,upy` in Quell-Pixeln je Ansicht und Clip, Export: `tiger_anim.py --stage N --fire out.json`).
- Es wächst mit der Stufe (Intensität z. B. .45 / .7 / 1.0) und reagiert auf Clips
  (Angriff/Spezial = kurze Verstärkung).
- Stil des Tigers = "Glut": viele kleine, langsam steigende Partikel aus dem ganzen
  Rücken/Schwanz, kräftiger Glow aufs Fell, gedämpfte Palette. Referenz-Code:
  `lib/features/creatures/widgets/fire_overlay.dart` (`FireSim`, `FireLayered`,
  `FireStyle`), Mockup `docs/renders/monsters/tiger_anim/fire_mockup/template.html`,
  Player `docs/renders/monsters/tiger_anim/player_fire.html`
  (`node build_player_fire.js`).
- Nichts schwebt losgelöst am **Körper** (siehe 3). Das live gezeichnete Element darf
  natürlich in der Luft sein: Funken, Rauch, Glühen.
- Neue Elemente (Rauch, Leuchten, Puls …) bekommen eigene `FireStyle`-artige Stile
  über denselben Ankermechanismus, statt eigener Sonderwege.

## 2. Modell (Blender, Voxel)

- Starte aus dem Muster des Tigers: ein Skript pro Linie, 3 Stufen, Gruppen pro
  Körperteil (body, head, jaw, ear, eye, leg f/h p/n, tail …).
- **1:1-Kopie des Referenzbogens** des Users; mit Silhouetten-IoU messen
  (`tiger_ov.py`) und Farben/Streifen per Projektion malen (`tiger_paint.py`).
- **Augen immer wie beim Phönix** (`owl.eyes()` / `face()`), Patch aussen,
  Braue, höchstens 1 Highlight-Voxel pro Auge. Nie vereinfachen.
- **Nichts schwebt** am Körper: jede Voxelgruppe hängt am Körper.
- Der Voxeliser darf nicht überlastet werden: wenige, grosse Formen (Tiger-Mähne
  stürzte bei zu vielen dünnen Flammen mit 10–23 GB ab).

## 3. Animation (Blender, starre Voxelteile)

Clips je Stufe: `calm` (40 f @12, Loop), `idle` (40 f @12, einmalig),
`attack` (26 f @16), `hurt` (10 f @14), Karte: `walk` (8 @10), `calm`, `walk_in/out`.

- **calm = immer leise Bewegung** (kleine Sinus mit ganzzahliger Frequenz, nullphasig:
  Kopfdrift, Schwanz, Ohrenzucken, Gewichtsverlagerung). **Kein** Aufblasen,
  kein Ganzkörper-Auf-und-ab. Der Player spielt `calm` im Loop und wechselt nach
  2.5–8 s an der Loop-Grenze einmal in `idle` (`MonsterSheetPlayer._twoTier`).
- **Ein eigenes Spezial-Idle pro Stufe**, passend zum Charakter, alle drei verschieden
  (Tiger: Stufe 1 neugierig, Stufe 2 Pirsch, Stufe 3 Brüllen).
- **Kampf** mit Antizipation, Schlag, Nachschwung, Erholung, ganzer Körper; eigene
  Treffer-Reaktion. **Gehen** mit echtem Gang, Füsse am Boden.
- **Füsse bleiben stehen** (`pin_feet`, Gate `--slide`).
- **Nie unter dem Boden** in irgendeinem Frame irgendeiner Animation (Gate `--ground`).
  Aufbäumen/Neigen dreht um die Füsse, nie um den Weltursprung.
- **Kein Glied löst sich vom Körper.** Schwünge klein (Vorderbein ≤ ~36°, keine
  Extra-Verschiebung). Immer die Gelenk-Crops der Extremframes ansehen; die Zahlen
  (`--attach`) fangen es nicht allein.
- **Nichts in den Körper** (Gate `--clearance`), Naht-Gate `--seams` (jeder Clip
  beginnt und endet in der Ruhepose).
- Keine zwei Teile, die gegeneinander kippen, mit Farbkante dazwischen; Körper aus
  einem Mesh, Atmung/Skalierung nur dort, wo es keine Naht öffnet.

## 4. Flackern: darf **nie** vorkommen

Das ist die härteste Regel des Users, für jedes Monster, jede Ansicht, jeden Frame.

- Ursachen, die wir gefunden haben: (a) isolierte anti-aliaste Cream-/Streifenflächen
  durch Palette-Snapping, (b) fragmentierte Streifen auf schmalen Beinen in der
  Rückansicht, (c) 2–4 px grosse dunkle Flecken an Gelenken für einen Frame.
  **Widerlegt**: Cycles-Rauschen, Subpixel-Popping, Lichtwinkel.
- Pflichtschritte beim Malen: `tiger_paint.py` mit Lone-Cream- und Speck-Filter
  (`TIGER_SPECK` .35). Keine Farbkante zwischen gegeneinander bewegten Teilen,
  keine fast koplanaren Überlappungen, AO-Samples ≥ 24, Render-Samples 64+.
- Nach dem Bake: `deflicker.py -- <dir> --thr 0.10 --passes 1` (nur Blob- und
  Lone-Dot-Regel; Originale in `_orig`). **Nicht mehr als 1 Durchgang**, Schwelle
  nicht unter 0.10, keine Mittelwerte (sie erzeugen Speckle im Fell).
- Danach `flicker_check.py` (Grenze 1.2 %) **und** immer ein Blick auf einen
  Hinterbein-/Rückansicht-Crop. Die Zahl allein versteckte eine Regression.
  Crops immer in **neue Dateinamen** schreiben (Read-Tool cached Bilder).

## 5. Bake

`tiger_anim.py --stage N --out DIR --views front,back,map --samples 64`
(Blender 5.2, absolute Pfade, ca. 2 h pro Stufe), dann Deflicker, dann Flicker-Check,
dann `--fire` für die Anker, dann in `assets/images/monsters/<name>_s<N>/` ablegen
(`{front,back}_{calm,idle,attack,hurt}.webp`, `fire.json`, Karte `<richtung>_{calm,walk,...}`).
Frames 560×448 (Karte 544×435), 8 Spalten, WebP q92.

## 6. Einbau in die App

- `MonsterSheets.fireTiger(stage, back:)` in `monster_sheet.dart` ist das Muster
  (Feld `fireAsset`, `fireView`, `fireStyle` im `MonsterSheetSet`).
- Pubspec-Eintrag je Ordner, Art-Budget des Handys beachten
  (`docs/performance.md`).
- Neue Species brauchen SQL-Datei (Rename/Stats) – nur anlegen, nie selbst anwenden.

## 7. Zusammenarbeit

- Bei "update" immer das neueste Render-/Vergleichsbild zeigen.
- Antworten an den User auf Deutsch, Stufen 1–3.
- Commit/Deploy nur auf ausdrücklichen Befehl ("gitpush" = Commit + Push).
- Kein `Stop-Process` auf alle Blender-Prozesse; lange Renders im Hintergrund,
  Speicherbedarf beachten (Stufe 3 bis ~23 GB).
