# Monster-Standard (Referenz: Feuer-Tiger, Stand 2026-12-09)

Der Feuer-Tiger (`tool/blender/tiger.py`, `tiger_anim.py`, `tiger_paint.py`, `deflicker.py`)
ist der **Standard für jedes Monster**, bestehende und künftige. Dieses Dokument
sammelt alle Regeln, die zu seiner Ausführung geführt haben. Jeder Chat und jeder
Agent, der ein Monster baut, animiert, backt oder einbaut, hält sich daran.

**Neue Voxel-Monster aus Gemini-Bildern (ab 2026-12-27): zuerst Abschnitt 8 lesen.**
Er ersetzt dort, wo er abweicht, die Abschnitte 1–6 (Referenz: Kindlet).
**Licht:** für alle Monster gleich und fest, siehe 8.3; kein Skript setzt eigene Werte.

Stufen: der User zählt **Stufe 1–3**, im Code/Dateinamen heissen sie `s0`–`s2`.

## 1. Fantastisches Element (Live-Effekt optional)

Jedes Monster hat ein fantastisches Element im Design. Ein **Live-Effekt** dazu ist
möglich, aber nicht Pflicht (User, 2026-12-26). Beispiele: Flammen, Rauch, Leuchten,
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

- **Ein Voxel = eine Farbe** (User, 2026-12-27, gilt für alle Monster): jede Fläche eines
  Voxels hat dieselbe Farbe. Nur Licht und Schatten dürfen den Ton ändern.
- **Der Körper besteht aus genau gleich grossen Voxeln** (User, 2026-12-27, gilt für alle
  Monster): ein Raster, keine skalierten, gestauchten oder feineren Voxel am Körper.
  **Ausnahme** für Details wie Blätter, Blumen oder Flammen: dort darf abgewichen werden,
  damit es gut aussieht.
- **Krallen wie im Original** (User, 2026-12-27, gilt für alle Monster; ersetzt die frühere Regel
  „rund/gebogen“): Krallen sind **Voxel**. Form, Farbe und Anzahl je Pfote genau wie im
  Referenzbild übernehmen (meist stufig: aus der Zehe heraus, ein Schritt nach vorn und hinunter
  bis zum Boden). Zeigt die Vorlage keine Krallen (oft Stufe 1), gibt es keine.

- Starte aus dem Muster des Tigers: ein Skript pro Linie, 3 Stufen, Gruppen pro
  Körperteil (body, head, jaw, ear, eye, leg f/h p/n, tail …).
- **1:1-Kopie des Referenzbogens** des Users; mit Silhouetten-IoU messen
  (`tiger_ov.py`) und Farben/Streifen per Projektion malen (`tiger_paint.py`).
- **Augen**: Patch aussen, Braue, höchstens 1 Highlight-Voxel pro Auge; bei neuen
  Monstern nach deren Referenzbild und über alle Stufen zusammenpassend (Abschnitt 8).
- **Nichts schwebt** am Körper: jede Voxelgruppe hängt am Körper.
- Der Voxeliser darf nicht überlastet werden: wenige, grosse Formen (Tiger-Mähne
  stürzte bei zu vielen dünnen Flammen mit 10–23 GB ab).

> Voxel-Monster: Abschnitte 4–6 beschreiben die Werkzeuge des Tigers. Für neue Voxel-Monster
> gilt Abschnitt 8.

## 3. Animation (Blender, starre Voxelteile)

Clips je Stufe: `calm` (40 f @12, Loop), `idle` (40 f @12, einmalig),
`attack` (26 f @16), `hurt` (10 f @14), Karte: `walk` (8 @10), `calm`, `walk_in/out`.

- **calm = immer leise Bewegung** (kleine Sinus mit ganzzahliger Frequenz, nullphasig:
  Kopfdrift, Schwanz, Ohrenzucken, Gewichtsverlagerung). **Kein** Aufblasen,
  kein Ganzkörper-Auf-und-ab. Der Player spielt `calm` im Loop und wechselt nach
  2.5–8 s an der Loop-Grenze einmal in `idle` (`MonsterSheetPlayer._twoTier`).
- **Ein eigenes Spezial-Idle pro Stufe**, alle drei verschieden. Es muss **zum Tier passen,
  für das Tier typisch sein und darf nicht langweilig sein** (User, 2026-12-27): zuerst
  überlegen, was man an diesem echten Tier sofort erkennt (roter Panda: stellt sich mit
  erhobenen Pfoten auf die Hinterbeine; Katze: putzt und streckt sich), und das deutlich
  und mit ganzem Körper spielen. Umschauen, Wippen oder ein kleiner Hüpfer genügen nicht.
  Dazu passt der Charakter der Stufe (1 verspielt, 2 frech, 3 mächtig).
  Die Idle-Ideen dem User vor dem Render kurz nennen.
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

## 8. Voxel-Monster aus Gemini-Bildern (Erkenntnisse aus Kindlet, 2026-12-27)

**Vor jeder neuen Linie auch Abschnitt 9 lesen.**

Vorbild: `tool/blender/kindlet.py` (Modell), `kindlet_anim.py` (Animation + Karte),
`kindlet_night.cmd` (Nacht-Render). Neue Linie = diese drei Dateien als Vorlage kopieren.

### 8.0 Schnellweg für das nächste Monster (in dieser Reihenfolge)

1. **Bilder ablegen** `docs/reference/<name>/` (8.2).
2. **Modell**: `kindlet.py` kopieren, Formen und Farben ersetzen. Nur Standbilder iterieren (8.6).
   Abnahme des Users abwarten. Vorher abhaken: gleich grosse Voxel, ein Voxel = eine Farbe,
   Krallen wie Vorlage, Augen-Familie, kein Rouge, nichts schwebt, nichts clippt.
3. **Idle-Ideen** (je Stufe, tiertypisch) dem User als kurze Tabelle nennen, mit Mund-Einsatz.
4. **Animation**: `kindlet_anim.py` kopieren und nur anpassen: `CFG` (Hüfte, Hals, Schwanz,
   Beine, Augenbox, `jaw`), `MAP_SIZE`, `idle()`. Alle anderen Clips und der Mund passen für
   Vierbeiner unverändert.
5. **Testen vor dem Render**: `probe` (2 Min) zum Einstellen, dann `strip` (35 Min) einmal
   für alles. Selbst ansehen: Glied gelöst? Teil im Kopf/Körper verschwunden? Oben oder
   seitlich abgeschnitten? Boden? Mund geschlossen wie vorher? Ausschnitte vergrössern,
   kleine Bilder täuschen.
6. **Grosser Render** (4–5 h) ohne Nachfragen starten, wenn der User "starten" gesagt hat:
   erst Kampf, dann `map`, beide mit `resume`; `<name>_night.cmd` als Rückfall.
7. **Ins Spiel kopieren**, dann `blender --background --python tool/blender/monster_check.py -- <name>`
   (leere Frames, abgeschnitten, Flackern). Nur betroffene Clips neu: `only=walk`.
8. **Einbau** (8.5), `flutter test` (ca. 6 Min), Player zeigen, SQL-Datei nennen, Commit nur
   auf Befehl.

Parallel arbeiten: Während Renders laufen Einbau, SQL und Tests erledigen.

### 8.1 Was der User will (nicht erneut erfragen)

- Stil der Gemini-Bilder **so nah wie möglich**: ruhige, grosse Farbflächen, klare Formen.
- Stufe 1 süss (Baby), Stufe 2 jugendlich und grösser, Stufe 3 mächtig erwachsen. Die
  Unterschiede müssen deutlich sein.
- **Körper aus genau gleich grossen Voxeln**; nur Details (Blätter, Blumen, Flammen)
  dürfen abweichen. Ein Voxel = eine Farbe.
- **Krallen**: Voxel, Form, Farbe und Anzahl genau wie im Referenzbild (`Model.claws`).
- **Augen**: eine Familie über alle 3 Stufen (gleiche Bauart als Bitmap, `Model.eyes`):
  schwarz, 1 weisses Glanzlicht auf derselben Seite beider Augen, eine schmale Farbzeile.
  Stufe 3 schmaler und ernster. Kein Rouge auf den Wangen.
- **Kein Clipping** (User, 2026-12-27): Blätter, Blumen, Äste und Beeren dürfen sich nicht
  durchschneiden und nicht in Körper, Gesicht oder Panzer stecken (Vorbild `settle()` in
  `tool/blender/hedgehog.py`).
- **Gesicht plastisch** (Schnauze steht deutlich vor, Brauen und Wangen als Relief), nie flach.
- **Keine animierten Live-Flammen** bei Kindlet (getestet: Voxel, "echt", 20 Mockups; verworfen).
  Flammen sind Teil des Modells. Ein Live-Effekt bei anderen Monstern nur auf Wunsch.
- Von Kindlet entfernt, weil störend: Flammen an Hals, Ohren und Füssen, rote Flecken vorne
  auf der Brust. Im Zweifel weniger Anbauteile.
- Rumpf nicht zu breit (Kritik an Stufe 3), Kopf nicht zu hoch (Kritik an Stufe 2).

### 8.2 Bauen

- Referenzbilder nach `docs/reference/<name>/`: `s<N>_stil.jpg` (3/4 vorne + hinten) und
  `s<N>_plan.jpg` (vorne, Seite, hinten, oben auf Magenta).
- Modell **aus Formen** in Bild-Pixelkoordinaten bauen (Superellipsoide, Segmente, Pixel-Art).
- **Nicht** die Plan-Bilder automatisch Voxel für Voxel scannen (`kindlet_scan.py`, getestet,
  klar schlechter): vier flache Ansichten sagen nichts über die Tiefe, Flammen und Panzer
  werden zu Blöcken. Von den Bildern nur Masse, Farben und Muster übernehmen.
- Form mit Silhouetten-Überdeckung prüfen (`kindlet.py ... check`), aber das Auge entscheidet.
- Fell glätten (`smooth_fur`): einzelne Höcker und Löcher weg, Flammen/Gesicht/Zehen nicht.
- Grosse Körperformen als Relief zeigen (z. B. `thighs`: Hinterschenkel).
- **Flammen**: gebogene Blätter (`Model.tongue`), jedes mit rotem Rand und roter Spitze,
  orange, Gold-Herz, Gelb nur an der Wurzel. Blätter **parallel** nach hinten, sonst kreuzen
  sie sich wie ein Gitter. Deutlich heller als das Fell.
- **Panzer/Rüstung**: gewölbt und voluminös, gestaffelte Lamellen, dunkel mit schmalen
  Goldkanten, hebt sich klar vom Fell ab.
- Nacken von hinten in Fellfarbe, sonst wirkt der Kopf abgetrennt.
- Kopf höher/tiefer setzen: Block zwischen `m.v, m.ground = m.v - d, m.ground - d` und zurück;
  **danach in `*_anim.py` `CFG` (Halsgelenk und Augenbox) um dasselbe d mitziehen.**
- `drop_floating` muss "floating voxels removed: 0" melden.

### 8.3 Licht (verbindlich für alle Monster) und Farben

**Ein Licht für jedes Monster** (User, 2026-12-28). Quelle ist allein `tool/blender/kindlet.py`;
Modell-, Anim- und Kartenskripte übernehmen es und **überschreiben es nicht** (kein
`K.SUNS`, `K.WORLD`, `K.AO_FLOOR` in einem Linienskript).

| Grösse | Wert |
|---|---|
| Hauptschein (Sonne) | Stärke 4.15, Drehung (40, 0, −38), warm (1.0, 0.93, 0.83) |
| Fülllicht (Sonne) | Stärke 0.4, Drehung (68, 0, 52), kühl (0.86, 0.9, 1.0) |
| Sonnenwinkel | 10° |
| Umgebungslicht `WORLD` | 0.22, Farbe (0.75, 0.76, 0.8) |
| Fugen `AO_FLOOR` | 0.26, AO-Abstand 3.5 |
| View-Transform | "Standard" |

- Wirkt ein Monster zu dunkel, zu flach oder farbstichig, werden **seine Farben** angepasst,
  nicht das Licht. Der User wollte zweimal **mehr** Kontrast.
- Keine Ausnahmen: auch der Axolotl nutzt seit 2026-12-28 dieses Licht (User). Passen Farben darunter
  nicht, werden die Farben angepasst.
- Farben gegen das Referenzbild **messen** (Helligkeits-Perzentile), nicht schätzen.
- Fell Kindlet: `c24e22 / a03a18 / 802713`, Creme `f0d8b6 / d6b48c`, Braun `45211a / 2c1410`.

### 8.4 Animation und Ansichten

- Teile: body, head, tail, 4 Beine (starr). Unsichtbarer Zapfen im Rumpf, damit sich kein
  Bein löst. Clips: calm, idle (je Stufe eigen), attack, hurt, **flee** (Seitenansicht,
  Blick nach links) und walk (Trab).
- Kampf: 560×448, Kamera 28°, Drehung vorne −40°, hinten −136°, Flucht −72°.
  Die Hinten-Ansicht schaut nach links oben; die Arena spiegelt sie (`battle_screen.dart`,
  `_sprite`), damit die eigene Reihe zum Gegner blickt. Nicht zusätzlich im Bake drehen.
- **Karte nicht vergessen** (Modus `map`): se/ne/nw/sw × walk (8) + calm (40), 544×435,
  Kamera 30°, Drehung = Richtung + 45°, Pfotenmitte bei 66 % Höhe, Sprite-Grösse
  (Wurzel aus Breite × Höhe) 107 / 146 / 165 px. Die Arena benutzt diese Karten-Sheets.
- Schatten darf den Bildrand nur blass berühren, die Figur nie.

- **Mund öffnen** (abgenommen als Teil des Renders, 2026-12-28): Unterkiefer als eigenes Teil
  `jaw` am Kopf (`CFG` `jaw=(Mundlinie, Kinn, Gelenk, halbe Breite)`). Nur Voxel, die bei
  geschlossenem Mund verdeckt sind, werden Mundhöhle/Zunge, so sieht das Gesicht zu gleich aus.
  Zähne ab Stufe 2. Mund in attack, hurt, flee (Hecheln) und im idle.
- **Spezial-Idles, die angenommen wurden** (Kindlet): Stufe 1 Männchen machen, quietschen,
  plumpsen; Stufe 2 Katzenwäsche (lecken, wischen, schütteln); Stufe 3 strecken mit Gähnen,
  aufbäumen, Brüllen. Muster: Vorbereitung, grosse Aktion mit ganzem Körper und Mund, Abschluss.
- **Aufrichten**: Pose `rear` dreht alles ausser den Hinterbeinen um die Hinterhüfte. Prüfen,
  dass nichts oben aus dem Bild ragt (Stufe 1: Kopf etwas einziehen).
- **Pfote ans Gesicht**: seitlich am Kopf vorbei führen, sonst verschwindet sie im grossen Kopf.
- **Gehen ohne Kopf-/Körperwippen**: auf der Karte kleiner als ein Bildpunkt, es flimmert nur
  (2–3,4 % im Flacker-Test, ohne Wippen 0,5–0,9 %).
- Testbilder vor dem grossen Render: `kindlet_anim.py ... strip` (jedes 2. Bild, ca. 35 Min)
  oder `probe` (4 Einzelbilder, ca. 2 Min).

### 8.5 Einbau

- `monster_sheet.dart`: eigener Block wie "Kindlet line", Eintrag in `hasBaked`, `battle`,
  `forUrl`, `map`. Anim `flee` nur in der Front; der Fangscreen (`FleeingFigure`) nimmt sie
  automatisch.
- Assets nach `assets/images/monsters/<name>_s0..2/`, `pubspec.yaml` anpassen, alten Ordner
  dort austragen. Umbenennung als SQL-Datei (`supabase/<name>_....sql`), nie selbst anwenden.

### 8.6 Ablauf und Zeiten

1. Nur **Standbilder** iterieren (alle 3 Stufen ca. 4 Min), bis der User zufrieden ist.
   Immer Vorlage, vorher und nachher nebeneinander zeigen, unter **neuem Dateinamen**.
2. Bei Gefallen an Details Varianten anbieten (Schulterpanzer: 6 Stück, eine Wahl).
3. Erst nach der Abnahme animieren: Kampf ca. 2–3 h, Karte ca. 1–2 h. **Alles zusammen 4–5 h,
   in die Nacht legen** (`.cmd` mit `resume`, überspringt Fertiges). Jede Modelländerung
   macht alle Sheets ungültig.
4. Danach Player (`docs/renders/monsters/<name>/player.html`), Flacker-Prüfung, Tests,
   Commit nur auf Befehl.

**Git**: Modell, Anim-Skript, Referenzbilder, Spiel-Sheets und SQL committen. Nicht:
`docs/renders/monsters/<name>/anim/` (doppelt), Vorschau-Renders, Mockups, Testskripte.

**Abgenommen**: Kindlet samt Animationen (User, 2026-12-28), SQL ausgeführt. Kein Deflicker
auf Voxel-Sheets (verändert Voxelfarben).

Flacker-Test bei Kindlet (2026-12-28, ohne Deflicker): alles unter 1,2 % ausser zwei Idles
(1,31 % Stufe 2 vorne, 1,21 % Stufe 3 hinten), im Bereich abgenommener Monster.
Noch nicht geprüft: Kindlet im laufenden Spiel.


## 9. Schneller zum nächsten Monster (Erkenntnisse aus dem Axolotl, 2026-12-28)

Vorlage: `tool/blender/axolotl.py` (Modell), `axolotl_anim.py` (Animation + Karte),
`axolotl_night.cmd`, `docs/renders/monsters/axolotl/player.html` (Kampf **und** Karte).
Für vierbeinige Monster mit Schwanz und Anbauteilen am Kopf diese Dateien kopieren.

### 9.1 Von Anfang an so bauen (hat beim Axolotl viele Runden gekostet)

- Gesicht zuerst und **Voxel für Voxel** von der Vorlage ablesen (`sheet_face`: Bitmap in
  Bild-Koordinaten). Stufe 1 und 2 müssen klar nach dem Tier aussehen, Stufe 1 sehr süss.
- Gesicht plastisch, Kopfform nicht flach. Kein Rouge, keine zufälligen dunklen Punkte
  an der Schnauze (Test: jeden dunklen Voxel im Gesicht begründen können).
- **Krallen**: Voxel wie im Original. **Zehen bei allen Stufen gespreizt**
  (`voxel_foot`), Füsse rund und hoch genug, nie flachgedrückt, keine Lücken zwischen den
  Zehenwurzeln.
- Keine Flossen oder Anhängsel an den Beinen, wenn sie die Form stören.
- Flache Anbauteile (Kiemen, Fächer, Flossen) von **hinten genauso ausarbeiten** wie von
  vorne (helle Struktur auf beiden Seiten). Immer alle Ansichten prüfen.
- Kamm der höchsten Stufe läuft bis auf den Kopf; Brust nicht zu steil; Panzer mit klaren
  Kanten, nicht "verwaschen". Original wirkt "clean": grosse ruhige Flächen.
- Automatischer Farbübertrag aus den Planbildern macht das Modell verrauscht (getestet,
  verworfen).

### 9.2 Animieren

- Vorschläge passend zum Tier in Worten machen und **wählen lassen, bevor** gerendert wird
  (Axolotl: Niesen mit Blase, Blasen pusten, Brüllen mit aufgestellten Kiemen).
- Anbauteile einzeln bewegen: beim Bauen die neuen Voxel je Teil mitschreiben
  (`record_gills`), statt sie nachträglich zu suchen.
- Dünnes Teil am Gelenk (Schwanzflosse) zeigt beim Drehen eine dunkle Fuge: zweite, leicht
  kleinere Kopie der Ansatz-Voxel mitbewegen (Teil `seam`).
- Voxel eines anderen Teils, die auf dem Kopf liegen (Kamm), dem Kopf zuordnen
  (`over_head`), sonst klafft beim Kopfdrehen ein Schlitz.
- `still`-Modus mit 12 Testposen je Stufe **vor** dem grossen Render: Fugen, Mund, Schlitze
  prüfen. Spart den zweiten Nachtlauf.
- **Kein `deflicker.py`** auf ruhigen Voxel-Monstern ohne Blick aufs Bild: beim Axolotl
  wurden die Zahlen besser, die Bilder körnig. Immer Original und Ergebnis vergleichen.
- Flacker-Werte über 1,2 % bei Laufen und grossen Bewegungen sind oft bewegte
  Voxelkanten; den schlechtesten Frame ansehen. `meta_*.json` braucht `cols`, `frame_w`,
  `frame_h` auf oberster Ebene.
- Nachtlauf nicht mit Strg+C im selben Fenster abbrechen; `resume` setzt fort.

### 9.3 Einbau (ca. 15 Minuten, ohne neue Zeichenlogik)

1. `anim/s0..2/*.webp` (17 je Stufe, ohne `still.png`) nach
   `assets/images/monsters/<name>_s0..2/`; Grösse ca. 15–17 MB je Linie und Stufe.
2. `monster_sheet.dart`: Kindlet-Block kopieren, `_kd` umbenennen, Art-ID setzen;
   Einträge in `hasBaked`, `battle`, `forUrl`, `map`. `battleIso` kommt von selbst.
3. `pubspec.yaml`: alte Ordner gegen neue tauschen.
4. SQL nur anlegen: Name und `stages`-Namen, Art-ID und Bild-URLs bleiben.
5. Projektile im Kampf kommen schon in Elementfarbe (`_addFlight`): Spritzer, Strahl und
   Ähnliches brauchen keinen eigenen Live-Effekt.
6. `test/monster_sheet_test.dart`: neue Ansichten/Stufen aufnehmen, dann `flutter analyze`
   und den Test laufen lassen.

### 9.4 Damit der User weniger Runden braucht

- Vorlage und aktuelles Bild nebeneinander, immer alle Figuren **ganz** (nie angeschnitten).
- Kritikpunkte einzeln abhaken und im selben Bild belegen; die am weitesten entfernte Stufe
  zuerst.
- Gilt eine Korrektur für "alle" (Zehen, Rouge, Krallen), sofort hier eintragen.
