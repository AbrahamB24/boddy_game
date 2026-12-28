# Performance-Regeln

Ziel: Spielen fühlt sich butterweich an (60 fps bzw. Bildrate des Geräts), keine
Ruckler beim Pan/Zoom der Karte, beim ersten Öffnen eines Screens, im Kampf und
bei Effekten. **Die Startzeit ist egal**: was vor dem ersten Spielframe passieren
kann, passiert im Ladescreen (`settlement_screen.dart` `_bootstrap`).
Gegenpol: **Speicher**. Ein Tab-Absturz ist schlimmer als ein Ruckler.

## Budgets

| Grösse | Budget | Stand (2026-12-02) |
|---|---|---|
| Frame (60 Hz) | Build < 6 ms, Raster < 8 ms, total < 16 ms | siehe Messrezept |
| ImageCache (`main.dart`) | `maximumSizeBytes` 200 MB, `maximumSize` 3000 | 96–99 MB / 126–132 Bilder nach dem Laden (volles Dorf, Web) — keine Verdrängung |
| Monster-Sheets (`_sheetImages`, ausserhalb des ImageCache) | `sheetCacheBudgetBytes`: Web 256 MB, nativ 128 MB (LRU); Vorladen nativ ≤ `sheetPreloadBudgetBytes` 96 MB | 13–63 MB je Art+Stufe; eigene Monster gepinnt (nativ nur bis zum Vorlade-Budget), siehe unten |
| Grafikspeicher Handy (Android `summary.graphics`) | < ~700 MB auf einem 5-GB-Gerät | ~650 MB auf der Karte nach Runde 4 (vorher ~1,5 GB → LOW_MEMORY-Kill) |
| Terrain (eigene `ui.Image`s) | — | ~32 MB Einzelbilder + ~20 MB Prop-Sheet + Schatten-Sheet |
| Dekodierte Bilder gesamt (Web) | < ~400 MB | ImageCache + Sheets + Terrain |
| Karte: GPU-Last je Frame (Terrain) | nur was Kamera + ½ Sicht zeigt | Zoom 1: 1 026 Props / 697 Schatten / 24 k Wasser-Ecken (vorher 20 454 / 13 900 / 296 k) |
| Ambient-Repaints (Rauch, Licht, Wiegen) | nur nahe der Sicht | `AmbientGate` |

Speicher eines dekodierten Bildes = Breite × Höhe × 4 Byte.

## Die Karte (`lib/features/settlement/widgets/`)

- **Terrain** (`terrain_layer.dart`): Leinwand 10 240 × 5 120 px, 20 454 Props
  (Bäume, Büsche, Steine …), 13 900 Prop-Schatten, Wasser-Mesh ~296 000 Ecken,
  Strand ~29 500. Zwei Ebenen: still (`_TerrainPainter`: Gras-Shader ×3,
  Strand, Schatten-Atlas) und bewegt (`_TerrainLivePainter`, 15 Hz: Wasser +
  Prop-Atlas mit Wind).
- **Viewport-Culling des Terrains** (`TerrainLayer.visible`, `_CullWindow`,
  `_MeshChunks`): Beide Ebenen tragen nur die Props/Schatten/Mesh-Kacheln, die
  in „Sicht + ½ Sicht je Seite" reichen. Verlässt die Kamera diesen Bereich,
  meldet `_CullWindow` das noch **im selben Frame** (vor dem Paint) und die
  Ebene wird neu aufgezeichnet — es kann also nie ein Prop fehlen. Gepinnt
  durch `test/terrain_cull_test.dart` (Pixelgleichheit mit dem ungeschnittenen
  Bild, auch nach einem Sprung aus dem gedeckten Bereich).
- Wind/Wasser-Uhr des Terrains ist ein `Timer` (33/66 ms), kein `Ticker`:
  ein Ticker erzwang 60 Frames/s für ein 15-Hz-Bild. Pausiert unter
  `TickerMode` und im Hintergrund.
- Gebäude/Strassen: `_tileCache` (identische Widgets über Ticks),
  `RepaintBoundary` je Gebäude; **alle Strassen teilen sich EINE
  `RepaintBoundary`** (vorher eine je Strassenkachel, ~640 Layer).
- **Die ganze Karte liegt in einer `RepaintBoundary`** unter dem
  `InteractiveViewer`: ein Pan/Zoom ändert nur die Matrix, statt jeden Frame
  alle Kachel-Wrapper neu zu malen.
- **Ambient-Gate** (`ambient_gate.dart`): `AmbientView` reicht das Kamera-
  Rechteck an `AnimatedBuildingArt`, `BuildingLife` und die Nachtlichter; sie
  lassen Uhr-Ticks aus, solange `ambientAreaOf(iso)` ausserhalb Sicht + ½ Sicht
  liegt, und malen beim Eintreten sofort neu. Nachtlichter lassen Ticks bei
  Tag aus (sie malen dann nichts). Gepinnt: `test/ambient_gate_test.dart`.
- **Ebenen je Gebäude** (Runde 2 → in Runde 3 korrigiert): Rauch und
  Lampenlicht (`BuildingLife`, `isolated: false`) malen in die
  `RepaintBoundary` der Kachel; das Bild (`AnimatedBuildingArt`) behält seine
  eigene Ebene. 2 statt 3 Ebenen je Gebäude. Die Runde-2-Variante (auch das
  Bild und alle Nachtlichter in eine Ebene) zeichnete pro Tick die statischen
  Teile jeder Kachel mit auf und machte den Leerlauf beim Start-Zoom langsamer
  (Build p50 16–17 → 34–43 ms in 2 von 3 Paaren, verbundenes Dorf) — verworfen.
  Rote (abgeschnittene) Gebäude: Rauch behält seine Ebene (Badge/Marken sonst
  bei jedem Tick neu). Pixelgleichheit: `test/tile_one_layer_test.dart` (Uhr
  eingefroren über `AmbientClock.debugSeconds`).
- **Kein Culling der Gebäude-/Strassen-Widgets selbst** (bewusst offen, hohes
  Risiko — siehe „Offene Hebel").
- Alles, was die Painter sonst beim ersten Paint lazy bauen (Atlas-Batches,
  Mesh-Kacheln), wird in `_TerrainData.warm()` während des Ladescreens gebaut.

## Bilder: die ImageCache-Key-Regel

Flutter schlüsselt den ImageCache am `ImageProvider`. `cacheWidth` /
`memCacheWidth` wickeln den Provider in `ResizeImage`, dessen Key die Breite
enthält. **Ein Precache muss exakt denselben Provider benutzen wie das Widget**,
sonst: eine volle Dekodierung, die niemand liest, plus eine zweite beim Zeichnen,
plus Verdrängung der richtigen Einträge.

- Gebäude: `BuildingIcon.providerFor` / `decodeWidthFor` (Gerätepixel × 2, max 2048).
- Strassen: `ResizeImage(AssetImage(roadAsset(m)), width: kRoadDecodeWidth)`.
- Animierte Gebäude: `AnimatedBuildingArt.baseProvider` / `atlasProvider`.
- Monster-Sheets: eigener Cache `_loadSheet` (Key = Datei@Breite), nicht der
  ImageCache. Dekodiert mit `instantiateImageCodec(targetWidth:)`
  (`ImageDescriptor` fehlt im Web).
- Netzbilder (native): nur Bytes in `DefaultCacheManager` vorwärmen, nicht dekodieren.
- Kampf (Web): Arten mit gebackenen Sheets werden nicht mehr als `NetworkImage`
  vordekodiert (der Sprite zeichnet das Bild nie).

## Grösste Bilder (dekodiert in voller Grösse)

~990 Bilder (Stand Runde 1: 1 023, vor dem Löschen der UI-Altlasten), in voller Grösse dekodiert zusammen ~6 GB — deshalb wird nie
voll dekodiert. Die grössten Klassen und was die App wirklich hält:

| Datei (Beispiel) | Quelle | voll MB | dekodiert als | MB im Speicher | Weg |
|---|---|---|---|---|---|
| monsters/{griffin,turtle,shadowcat,leafwing,penguin}_s*/front\|back_idle | 4480×2240 | 38,3 | 2240×1120 | 9,6 | `_loadSheet` 0.5 |
| dieselben, {ne,nw,se,sw}_{idle,walk} | 4352×2175 | 36,1 | 2176×1088 | 9,0 | `_loadSheet` 0.5 |
| dieselben, front_attack / front_hurt | 4480×1344 / ×896 | 23 / 15 | halbe Grösse | 5,7 / 3,8 | bei Bedarf |
| buildings/castle*.webp (8 Dateien) | 2048×1950 | 15,2 | Gerätepx × 2, max 2048 | je nach Zoom | `BuildingIcon` |
| buildings/castle_r*_anim.webp | ~1150×2150 | 8–9,4 | voll (Atlas) | 8–9,4 | `AnimatedBuildingArt.atlasProvider` |
| monsters/owl_s*/back_idle, *_idle | 2240×1120 | 9,6 | 1120×560 | 2,4 | `_loadSheet` 0.5 |
| monsters/{phoenix,dragon,duck}_s*/back_idle | 2240×896 | 7,7 | 1120×448 | 1,9 | `_loadSheet` 0.5 |
| terrain/grass_tile.webp | 2002×1000 | 7,6 | 500×250 (÷4 gemittelt) | 0,5 | `_levelled` |
| terrain/sand_tile, water_tile | 2002×1000 | 7,6 | voll | 7,6 | Terrain |
| buildings/hatchery*.webp | 935×1130 | 4,0 | Gerätepx × 2 | je nach Zoom | `BuildingIcon` |

**Monster-Sheets je besessener Art+Stufe** (Ruheposen + 4 Lauf-/Idle-Richtungen,
halbe Grösse, im Ladescreen bzw. danach im Hintergrund): griffin/turtle/
shadowcat/leafwing/penguin **~63 MB**, owl ~16 MB, phoenix/dragon/duck ~13 MB,
tidelord/glimmergnaw ~6 MB. Alle 36 Stufen besessen: ~1,1 GB.

**Sheet-Budget (seit Runde 2):** Jeder neue Gegner im Kampf legte ~19 MB
(Arena-Sheets einer Seite) für immer dazu. Jetzt hält `_sheetImages` höchstens
`sheetCacheBudgetBytes` (Web 256 MB, nativ 128 MB); darüber fliegen die am
längsten unbenutzten Sheets raus — **nie** gepinnte (die eigenen Monster,
gesetzt in `precacheMonsterSheets`; nativ nur bis 96 MB), **nie** solche, die ein
`MonsterSheetPlayer` gerade zeichnet (Referenzzähler), und **nie** solche, die
in den letzten 60 s (nativ 15 s) angefragt wurden (der Kampf lädt seine Kämpfer vor dem
Einmarsch). Rausfliegen heisst nur Vergessen; wer das Bild hält, zeichnet
weiter. Gepinnt kann das Budget überschreiten (eigene Monster gehen vor).
Test: `test/sheet_cache_budget_test.dart`.

## Vorlade-Reihenfolge (Ladescreen)

1. Daten (`_ctrl.load()`).
2. **Terrain zuerst und allein** (`TerrainLayer.preload` inkl. `warm()`, Kappe
   240 s). Die ~80 Terrain-Bilder dekodieren in Viererbündeln.
   Im Web danach die anderen drei Drehungen (Runde 10).
3. Gebäudebilder nach Budget (`MapArtPreload`, 150 MB, Stufen, 4 gleichzeitig,
   Kappe 120 s). Danach parallel mit je 15 s Kappe: Schatten, Strassen, Ruheposen der eigenen Monster (nativ bis
   96 MB, eins nach dem anderen, Team zuerst), Sounds, Kampfboden, Kartenszene.
4. Im Hintergrund (nicht abgewartet): Lauf- und Arena-Sheets der eigenen
   Monster — nativ nur bis das Vorlade-Budget erreicht ist.
5. Drei unsichtbare Frames der echten Karte (`_warmPaintPipeline`) — Shader und
   Texturen werden beim ersten echten Zeichnen erzeugt, nicht beim Dekodieren.
   **Nur im Web zusätzlich:** Kippung der Karte (`_warmTurn`) und die
   Warm-up-Bühne (`_WarmUpStage`, 12 Karten). Auf dem Handy töteten beide den
   Prozess (siehe „Handy").

## Handy (Android, Runde 4, 2026-12-04)

Ein 5-GB-Android-Gerät: Karte erst ohne Gras/Bäume, dann App beim Laden bzw.
auf der Karte beendet. Ursachen und Regeln:

- **Grafikspeicher ≈ dekodierte Bytes.** Jedes dekodierte `ui.Image` liegt als
  Textur im Grafikspeicher (`summary.graphics` in `Debug.MemoryInfo`), nicht im
  Dart-Heap. Die vorgeladenen Monster-Sheets aller besessenen Arten+Stufen
  hielten ~1,5 GB. Nach den Budgets: ~650 MB.
- **LOW_MEMORY / lmkd.** Android beendet den Prozess ohne Absturzmeldung
  (kein Dart-Fehler, kein Stacktrace), sobald der Low-Memory-Killer zuschlägt.
  Im Web gäbe es dafür einen Tab-Absturz; nativ sieht es aus wie „App schliesst
  sich einfach".
- **Native Budgets** (`monster_sheet.dart`): `sheetPreloadBudgetBytes` 96 MB
  (Web: unbegrenzt), `sheetCacheBudgetBytes` 128 MB (Web 256), Gnadenfrist
  15 s (Web 60 s). `pinMonsterSheets` pinnt nativ nur schon dekodierte Sheets
  bis zum Vorlade-Budget — vorher pinnte es die ganze Sammlung für immer.
- **Warm-up nur im Web.** `_warmTurn` (Kippung der 10 240 × 5 120-Karte unter
  Perspektive) und `_WarmUpStage` (12 Karten, dekodiert die Evolutionslinien)
  sind Web-Shader-Vorwärmer; auf dem Handy brachten sie den Prozess um.
- **Decoder-Aushungern → Terrain zuerst und allein.** ~1000 gleichzeitige
  Dekodierungen (Gebäude, Strassen, Sheets, Terrain) liessen den Decoder des
  Handys nie bis zum Gras kommen: `grass_tile` hing „in decode". Jetzt lädt das
  Terrain vor allem anderen, in Bündeln von 4.
- **Pixel-Arbeit nicht im UI-Isolat.** Das Gras-Levelling (2 Mio. Pixel in
  Dart) läuft per `compute` in einem Helfer-Isolat, mit Zeitkappen; hängt das
  Zurücklesen (`toByteData`), wird das Gras nur verkleinert (gleiche
  Farbentsättigung per `ColorFilter`) und Prop-Schatten fallen weg
  (`_readbackBroken`), statt dass die Karte nie erscheint.
- **Keine ganze Karte rastern.** Die stille Terrain-Ebene trägt
  `willChange: true` (der Compositor soll die 10 240 × 5 120-Ebene nicht als
  Bitmap cachen), und die drei Gras-Füllungen decken nur Sicht + ½ Sicht statt
  der ganzen Leinwand.
- **Radier-Ebene der Walker nativ aus** (`building_occluder.dart`): der
  `dstOut`-Pfad malte die Monster als schwarze Silhouette.

**Diagnosemethode ohne Kabel:** `ActivityManager.getHistoricalProcessExitReasons`
(Android 11+, `ApplicationExitInfo`) sagt beim nächsten Start, warum der
vorige Prozess endete (`LOW_MEMORY`, `CRASH_NATIVE`, `ANR`, …) samt RSS/PSS;
`Debug.getMemoryInfo().memoryStats` liefert `summary.graphics` /
`native-heap` / `java-heap`. Für Runde 4 lief das über einen temporären
MethodChannel in `MainActivity.kt` plus einen Trace in `SharedPreferences`,
der den Absturz überlebt und beim nächsten Start eingeblendet wird. Beides ist
wieder entfernt — bei Bedarf neu einbauen und danach wieder entfernen.

**Web-Typfalle:** `Future.wait(...)` ist zur Laufzeit `Future<List<…>>`;
`.timeout(onTimeout: () {})` darauf wirft im Web → immer erst `.then<void>((_) {})`.

## Messrezepte

1. **Zähler (deterministisch, immer zuerst):** `TerrainLayer.debugFrameLoad(region, view)`
   liefert, was die Terrain-Ebenen der GPU je Frame geben; `debugPose` die
   CPU-Arbeit des Windes. ImageCache: `currentSizeBytes`, `currentSize`,
   `liveImageCount`.
2. **Web, A/B im selben Lauf:** `flutter build web --release`, statisch
   servieren, Playwright **headed** mit `--use-angle=d3d11`
   `--disable-background-timer-throttling --disable-renderer-backgrounding
   --disable-backgrounding-occluded-windows` (sonst drosselt Chrome das Fenster
   und die Zahlen sind Rauschen). Temporärer Probe: `addTimingsCallback`
   (Build/Raster getrennt) + rAF-Intervalle. Varianten über einen
   Query-Parameter umschalten, abwechselnd A/B/A/B, Median + p95.
   **Probe danach wieder entfernen.**
3. Headless-Chromium (SwiftShader) nur für Funktionschecks — ~5 fps überall.
4. Login ohne UI: Supabase-REST-Token des Wegwerf-Accounts in
   `localStorage['sb-<ref>-auth-token']`. Das Messdorf (100 Zusatzhäuser) wurde
   nach Runde 2 wieder entfernt; für Lastmessungen per REST neu anlegen, am
   besten mit Strassen, damit die Häuser verbunden sind. Volles Dorf = Last-Fixture (leere
   Fixtures zeigen nichts).

5. **CPU-Zuordnung:** `flutter build web --profile` (Namen nicht minifiziert),
   per Playwright-CDP `Profiler.start/stop`, Selbst-/Inklusivzeit nach
   Funktion. `main.dart.js:<Zeile>` → Klasse: rückwärts nach
   `A.<Klasse>.prototype = {` suchen.
7. **Kampf im Web erreichen (Runde 6):** Wegwerf-Account, Monster vorher per
   REST heilen (`PATCH /rest/v1/creatures?user_id=eq.<eigene id>` mit
   `current_hp: -1`, nur eigene Zeilen), dann „Welcome back"-Continue
   (466,298) ×2 → Schnellmenü (830,403) → Map (327,390) → Gegnerkarte (620,382)
   → Fight (855,390) → Attack (364,401) / Spark (548,401). rAF-Intervalle per
   `addInitScript` sammeln — kein Dart-Probe nötig.
6. **Vorher Last prüfen:** `Get-Process chrome-headless-shell` — ein verwaister
   Headless-Chrome (SwiftShader) hat einmal tagelang ~6 Kerne gefressen; die
   absoluten Zeiten sind dann wertlos, nur abwechselnde A/B-Läufe zählen.

## Messung 2026-12-02 (Web-Release, volles Dorf: 117 Gebäude + 637 Strassen)

Headed Chromium, Intel iGPU, Rechner durch fremden Prozess ~97 % ausgelastet →
absolute Werte langsam, Verhältnis zählt. A = alle neuen Pfade aus
(Terrain-Culling, Ambient-Gate, Strassen-Layer, Karten-Boundary), B = an.
Timer statt Ticker und Wash-Skip waren in beiden aktiv. A = Median aus 3
Läufen, B = 1 sauberer Lauf (ein zweiter B-Lauf wurde verworfen: der
„Welcome back"-Dialog lag über der Karte und schluckte Pan/Zoom).

| Szenario | Build p50 A → B (ms) | Raster p50 A → B (ms) | rAF-Intervall p50 A → B (ms) |
|---|---|---|---|
| S1 Idle, Start-Zoom | 116 → 41 | 47 → 29 | 200 → 100 |
| S2 Pan, Start-Zoom | 113 → 47 | 47 → 32 | 183 → 100 |
| S3 Wheel-Zoom rein/raus | 118 → 22 | 44 → 14 | 200 → 50 |
| S2b Pan, nah (Zoom ~2,5) | 109 → 19 | 15 → 9 | 150 → 33 |
| S1b Idle, nah | 82 → 20 | 13 → 10 | 100 → 33 |

Falle beim Messen: nach > ~15 min Abwesenheit öffnet die App „Welcome back"
— vor jeder Messung Startbild prüfen (Screenshot) und den Dialog schliessen.

Zähler (deterministisch): Terrain je Frame bei Zoom 1 −95 % Props/Schatten,
−92 % Wasser-Ecken; Terrain-Frames im Idle ohne andere Animation 60 → ~15/s;
Strassen-Layer ~640 → 1.

## Messung Runde 2, 2026-12-03 (eine Ebene pro Gebäude)

A = getrennte Ebenen, B = eine Ebene pro Kachel (damals noch auch für rote
Gebäude), je 3 Läufe abwechselnd, Median. Messdorf: 100 der 117 Gebäude rot.

| Szenario | Build p50 A → B | Build p95 A → B | Raster p50 A → B | Raster p95 A → B |
|---|---|---|---|---|
| S1 Idle, Start-Zoom | 59 → 68 | 103 → 123 | 36 → 29 | 77 → 65 |
| S2 Pan, Start-Zoom | 45 → 59 | 100 → 116 | 41 → 36 | 81 → 76 |
| S3 Zoom | 26 → 27 | 113 → 120 | 31 → 24 | 124 → 114 |
| S2b Pan nah | 17,6 → 14,7 | 50 → 42 | 8,6 → 8,2 | 35 → 26 |
| S1b Idle nah | 13,7 → 10,6 | 43 → 31 | 8,3 → 8,1 | 30 → 23 |

Raster überall besser, nah auch Build. Beim Start-Zoom kostete das Neu-
Aufzeichnen der statischen Badges/Marken der 100 roten Häuser mehr Build-Zeit
→ rote Gebäude behalten ihre getrennten Ebenen (für sie gilt wieder A). Für
**verbundene** Gebäude war die Runde-2-Variante beim Start-Zoom schlechter
und wurde in Runde 3 durch die konservative ersetzt (Zahlen unten).

**Screen-Wechsel (S5), Monsters-Screen, Web-Release:** erstes Öffnen
grösster Frame 1,2–1,7 s (Build max 250–280 ms, Raster max 250–280 ms),
zweites Öffnen grösster Frame 433 ms (Build max 199 ms). Noch nicht behoben.

## Runde 3, 2026-12-03: erstes Öffnen von Screens

Zerlegt per CPU-Profil (CDP) beim ersten Öffnen von Monsters (Web-Release):

| Ursache | Anteil im ersten Öffnen | Fix |
|---|---|---|
| `AudioContext`-Erzeugung im Hauptthread: jeder neue `AudioPlayer` (audioplayers_web) öffnet beim ersten `setSource` einen eigenen Context | 1,2–1,9 s Main-Thread im Profil | `core/ui/audio_player_pool.dart`: Player werden im Web geparkt statt verworfen und neu vergeben; `Feel.preloadClips` öffnet 20 Contexts im Ladescreen. Profil danach: 0 ms `AudioContext` beim Öffnen |
| Shader-Kompilierung (WebGL `getProgramParameter`) für die Karte unter **Perspektiv-Matrix** — der Seitenübergang (SubtleTurnTransitionsBuilder) kippt die Karte in 3-D | 0,5–1,0 s Raster in einem Frame | `_warmPaintPipeline`: zwei Frames der versteckten Karte mit derselben Kippung unter dem Ladescreen (`_warmTurn`) |
| Kartenbilder/Shader der Monster-Karten unter Überblendung | Teil des Rasters | `_WarmUpStage`: die eigenen Karten (max. 12) halb transparent unter dem Ladescreen gezeichnet |
| `toByteData` des ganzen Sheets (GPU-Readback) für den Karten-Zuschnitt | Teil des Builds | `_warmCrop` in `precacheMonsterSheets` |

Messung (Monsters erstes Öffnen, grösster Frame, ms; je Lauf eigener
Browser, also kalte Shader): A = ohne Warm-up-Bühne/Kippung, B = mit;
beide mit Audio-Pool.

| | Lauf 1 | Lauf 2 | (Raster max) |
|---|---|---|---|
| A ohne Warm-up | 1033 | 933 | 863 / 787 |
| B mit Warm-up | 100 | 233 | 55 / 71 |

Zweites Öffnen (warm): B 100–133 ms grösster Frame (Build 28–95 ms).
Bestiary, Team-Editor und Build-Menü (nach Monsters geöffnet): 17–167 ms —
kein eigener Hänger, der Kaltstart-Anteil ist global (Audio, Shader). Der
Ladescreen dauert dadurch nicht messbar länger (Karte nach ≤ 30 s sichtbar,
mit und ohne Warm-up, Screenshots alle 10 s). Collection = Monsters-Screen;
Bag, Research und Social sind nicht einzeln gemessen.

**Karte mit verbundenem Dorf (100 Häuser + 210 Strassen, Web-Release,
`WAIT=100000`, 1 Paar — das zweite Paar lief ins Zeitlimit):** konservative
Ebenen (Runde 3) gegen den Stand vor Runde 2 (alle Ebenen getrennt).

| Szenario | Build p50/p95 ms | Raster p50/p95 ms | rAF p50 ms |
|---|---|---|---|
| S1 Idle, Start-Zoom | 40 / 57 → 16 / 69 | 36 / 45 → 35 / 61 | 83 → 83 |
| S2 Pan, Start-Zoom | 40 / 82 → 14 / 52 | 31 / 59 → 23 / 33 | 83 → 50 |
| S3 Zoom | 15 / 62 → 13 / 50 | 13 / 47 → 9 / 40 | 50 → 33 |
| S2b Pan nah | 13 / 18 → 12 / 16 | 9 / 11 → 8 / 9 | 33 → 17 |
| S1b Idle nah | 13 / 17 → 12 / 16 | 9 / 11 → 7 / 8 | 33 → 17 |

Mediane überall gleich oder besser → Start-Zoom ist nicht schlechter als vor
Runde 2. S1-Ausreisser (Build p95, Raster p95) in diesem einen Paar höher —
bei 1 Paar unbelegt.

## Runde 5, 2026-12-09: Picker, Team-Editor, Kampf-Leerlauf

Gemessen mit deterministischen Zählern im Widget-Test (Debug-JIT, 932 × 430;
Probes liegen nicht im Repo). Web-Zeitmessung entfiel: fremde
`chrome-headless-shell`-Prozesse hielten die Maschine unter Last.

| Szenario | Messgrösse | vorher | nachher |
|---|---|---|---|
| Team-Editor öffnen, 100 Monster | `totalPower`-Aufrufe je Aufbau | 173 818 (≈ 630 ms im Test-VM) | 100 |
| Monster-Picker öffnen, 100 Monster | `totalPower`-Aufrufe je Aufbau | 14 018 (≈ 50 ms) | 100 |
| Picker mit 60 Sheet-Monstern, Leerlauf | Sheet-Repaints je Frame | 21,9 | 5,8 |
| Kampf Leerlauf (Spielerzug), 6 Kämpfer | gemalte RenderObjects je Frame (p50) | 626 | 461 |
| dito | Element-Rebuilds je Frame (p50) | 34 | 17 |

Fixes:
- **O(n²) in Pickern:** Jede Karte faltete über alle Monster (`top` für den
  Wertbalken), der Team-Editor filterte und **sortierte** dafür pro Karte die
  ganze Sammlung neu. Jetzt einmal pro Aufbau (`_powerOf`/`_top` in
  `monster_picker_screen.dart` und `teams_screen.dart`, `_topMemo` in
  `battle_prep_screen.dart`, `expedition_launch_sheet.dart`,
  `caravan_picker_screen.dart`, `_geneTopMemo` in `breeding_screen.dart`).
  Regel: **nie** in einer Zelle über die ganze Liste rechnen — einmal im
  Build, Ergebnis in die Zellen reichen. Sortieren mit vorberechnetem Schlüssel
  (auch `collection_screen.dart`).
- **Off-Screen-Pause der Sheet-Player** (`MonsterSheetPlayer._tick`): In einer
  Scroll-Ansicht hält ein Player sein Bild, solange er mehr als eine halbe
  Viewport-Länge ausserhalb der Sicht liegt (Prüfung bei jedem Scroll-Schritt
  und alle 250 ms). Ausserhalb von Scroll-Ansichten (Kampf, Karten-Walker)
  unverändert. Gepinnt: `test/monster_sheet_offscreen_test.dart`.
- **Kampf:** Die Sprite-Gruppen hörten alle auf `_idle` (läuft endlos, 60 Hz);
  jetzt nur die, die es lesen (am Zug, anvisiert, Status-Ambient).
- Verworfen: eigene `RepaintBoundary` je Kampf-Sprite — 461 vs. 457 gemalte
  Objekte, also kein Effekt (die Spalten liegen schon unter einer
  Opacity-Ebene).

## Runde 6, 2026-12-10: Picker lazy, Karten-Rebuild, Kampf-Effekte, Culling

| Szenario | Messgrösse | vorher | nachher | Methode |
|---|---|---|---|---|
| Monster-Picker öffnen, 100 Monster | gebaute Karten | 100 | 8 (12 beim Scrollen) | Widget-Test |
| dito | Position der sichtbaren Karten | — | identisch (alle 8 Rechtecke gleich) | Widget-Test |
| Karte, 100 Häuser + 300 Strassen: ein Eltern-Neuaufbau (= jede Controller-Meldung, z. B. 10-s-Tick) | zusätzliche Element-Rebuilds | +817 | +17 | Widget-Test, Ambient-Takt als Kontrolle abgezogen |
| dito | zusätzliche Paints | 0 | 0 | dito |
| Kampf erster Treffer/erster Angriff (Web-Release, kalte Shader, 3 A/B-Paare) | grösstes rAF-Intervall | 33 ms | 33 ms (mit Vorwärmen) | Playwright headed, d3d11 |

Fixes:
- **`PickerStage._grid` lazy:** `ListView.builder` über Zeilen (je eine `Row`,
  8 px Abstand, oben bündig, gleiche Spaltenzahl wie der alte `Wrap`) statt
  `Wrap` in `SingleChildScrollView`. Gebaut wird nur, was nahe der Sicht ist.
- **Karte bei Eltern-Neuaufbau:** Die `KeyedSubtree`-Hülle jeder Kachel
  (`_keyedTile`) und die Nachtlichter (`_nightLightOf`, `_lightCache`) werden
  wiederverwendet, solange Gebäude und Def dieselben Objekte sind — vorher
  neu je Build (Nachtlichter: `Positioned` → `_NightLightsOf` →
  `AnimatedBuildingArt` je Haus). Gepinnt: `test/map_parent_rebuild_test.dart`.

Gemessen und **bewusst nicht** geändert:
- **Kampf-Effekte vorwärmen:** Ein Vorwärmer (jede `BattleFxKind`, Flug-Orbs
  mit Unschärfe, Status-Ambient unter dem Ladescreen) brachte nichts — erster
  Angriff max 33 ms, erster Spark 17–34 ms mit wie ohne. Wieder ausgebaut.
  Die Effekte kompilieren im Web keine spürbaren Shader.
- **Gebäude-Culling:** Beim Start-Zoom liegen 275 von 304 Ebenen der Karte im
  Bild (100 Häuser, kompaktes Dorf) → Culling spart dort ~10 %; nah
  herangezoomt waren Pan/Idle schon Build ~12 ms / Raster ~8 ms (Runde 3).
  Gewinn klein, Risiko in `settlement_map.dart` hoch → offen gelassen.
- **HUD der Siedlungs-Ansicht:** Der Rest des Screens (Chrome/HUD) baut bei
  jeder Meldung weiter neu; der `SettlementScreen` lässt sich im Test nicht
  ohne Supabase bauen, die Karte (der grosse Teil) ist erledigt.

Neuer Befund: **Kampfeintritt** hat in allen 6 Läufen 3–4 Frames über 50 ms
(max 117–150 ms, mit und ohne Vorwärmen) — Ursache noch nicht zugeordnet
(Kandidaten: Seitenübergang, Sheet-Dekodierung der Gegner, Intro).

## Runde 7, 2026-12-10: Kampf-Repaints, Kampfeintritt

**Werkzeug:** `flutter build web --profile` + CDP-Profil (200 µs), die
Samples nach **Main-Thread-Arbeitsblöcken** gruppiert (Lücke < 1,5 ms = ein
Block), nicht nach rAF-Zeiten: die Profil-Zeitbasis und `performance.now()`
lassen sich nicht sauber ausrichten. Namen bleiben im Profil-Build lesbar;
Zeilennummer → Klasse über das nächste `A.<Klasse>.prototype = {` davor.

**Befund 1, Kampf-Leerlauf:** Der ganze Kampfscreen (die Seiten-
RepaintBoundary der Route, ~350 Render-Objekte) wurde **jeden Frame** neu
gezeichnet. Ursache: Jede tickende Animation in einem Feld-Slot (Atmen,
Ziel-Glühen, Status) sitzt in einem `LayoutBuilder`; ein schmutziges Element
in einem LayoutBuilder plant dessen Layout neu (`scheduleLayoutCallback`), das
Layout markiert `needsPaint` bis zur nächsten RepaintBoundary — und das war die
Seite. Dasselbe für Schadenszahlen (`_floatsLayer`), Zugleiste, Arena-
LayoutBuilder und die impliziten Animationen der Kommandoleiste.
Fix: `RepaintBoundary` um jeden Feld-Slot, die Zahlen-Ebene, die Zugleiste,
die Arena und die Kommandoleiste (`battle_screen.dart`). Gepinnt durch
`test/battle_idle_repaint_test.dart`.

| Kampf-Leerlauf (Widget-Test, 932×430, 3 gg. 3) | vorher | nachher |
|---|---|---|
| Paints je Frame p50 / p90 | 450–455 / 455–572 | 110 / 110 (4 von 4 Läufen) |
| Seiten-Boundary neu gezeichnet | jeden Frame (347–352 Objekte) | nie im Leerlauf (Test: < 40 von 120 Frames) |

Web-Release A/B (Runde 6 gegen Runde 7 ohne Warm-up, 3 Paare abwechselnd,
`battle-idle` 6 s): Frames 335/332/358 → 360/356/358, p95 33,3/33,3/16,8 →
16,8/16,8/16,8 ms. Karte und Kampfeintritt in diesen Läufen unverändert.

**Befund 2, Kampfeintritt:** Der grösste Block beim Eintritt (480–1430 ms
Main-Thread) ist zu ~240 ms **WebGL-Shader-Kompilierung**
(`getProgramParameter`/`getShaderParameter` im `Surface.flush`).
Fix: `BattleScreen(warmUp: true)` — der echte Kampfscreen wird einmal unter
dem Ladescreen gezeichnet (`_WarmUpStage`, nur Web; 3 eigene stehende Monster
gegen eines ihrer Art, halb transparent und 0,99 skaliert wie der
Seitenübergang). `warmUp` startet keine Musik, keine Sounds, kein Intro,
keine Züge, lädt keine Sheets (Test: keine geplanten Frames nach 5 s).

| Kampfeintritt, Profil-Build, 9 s ab „Fight" | A ohne | B mit Warm-up |
|---|---|---|
| Shader-Kompilierung gesamt, Lauf 1 / 2 | 334 / 481 ms | 249 / 261 ms |
| grösster Main-Thread-Block, Lauf 1 / 2 | 1434 / 553 ms | 480 / 512 ms |

Rest (~250 ms) kommt vermutlich vom Intro-Overlay und der kippenden alten
Seite (Pfad-Karte unter Perspektive) — nicht mitgewärmt.

## Runde 8, 2026-12-10: Siedlung im Leerlauf, Monsters-Screen

**Befund (Siedlung):** dieselbe LayoutBuilder-Falle wie im Kampf (Runde 7).
Die ganze Karte steht unter dem `LayoutBuilder` von `SettlementMap.build`;
jede tickende Sache darauf (Ambient-Uhr 11 Hz, Strassen-Walker,
„keine Strasse"-Plaketten 60 Hz) plant dessen Layout neu, und dieses Layout
markierte die nächste RepaintBoundary — die **Seite** der Siedlung — zum
Neuzeichnen: Kopfleiste (`_VoxelBarPainter`, `VoxelShape`), Quick-Pad, Glocke
usw. in jedem Frame (Debug-Web-Probe: 391 Render-Objekte je Leerlauf-Frame).
Fix: `RepaintBoundary` um den LayoutBuilder der Karte (`settlement_map.dart`).
Gepinnt durch `test/map_sibling_repaint_test.dart`: ein HUD-Painter neben der
Karte wird in 180 Leerlauf-Frames **0×** statt **180×** gezeichnet.

| Siedlung 25 s Leerlauf, Profil-Build, CDP (2 Paare, B zuerst) | A vorher | B nachher |
|---|---|---|
| Paint (`flushPaint`) gesamt | 5644 / 7737 ms | 1703 / 2095 ms |
| davon `_VoxelBarPainter._paintPx` (Kopfleiste) | 1500 / 2113 ms | 77 / 62 ms |
| Raster | 3977 / 5186 ms | 3402 / 4469 ms |
| Main-Thread belegt | 76 / 100 % | 55 / 72 % |
| rAF-Frames, p95 | 1506 / 1334, 16,8 / 33,4 ms | 1494 / 1505, 16,8 / 16,8 ms |

**Monsters-Screen erstes Öffnen:** Die ~83 ms unter
`_createErrorHandlerAndKey` sind kein Schlüssel-Problem: ~72 ms davon
liegen in `ImageCache.putIfAbsent`, und davon sind ~30 ms `TimelineTask`
(`performance.mark`) — **nur im Profil-/Debug-Build**, im Release entfällt
das. Der Rest sind echte Ladevorgänge (Cache-Fehlzugriffe: Asset-Bilder
~15 ms, Netzbilder) und Key-Hashing. Kein Fix in dieser Runde.

## Runde 9, 2026-12-10: Icons vorladen, Karten-Ticker

**Monsters-Screen, was beim ersten Öffnen nachgeladen wird** (Playwright
loggt die Requests ab dem Klick): 13 Pixel-Icons (`assets/images/icons/…`:
x, swords, sun, statTrainer, sprout, sort, search, moon, ice, groups, filter,
egg_base, book) und 1 Netzbild (`infernoclaw_0.png`, Art ohne Sheet).
Fix: `CardScene.precache` (läuft im Ladescreen, Web und Handy) dekodiert
alle 167 kleinen Icons mit demselben Provider wie `GameIcon` (`AssetImage`,
ohne cacheWidth): zusammen **~1,8 MB** dekodiert (24-px-Art), also auch auf
dem Handy unbedenklich. Das Voxel-Ei (320 px, je Grösse dekodiert) bleibt
draussen. Key-Gleichheit gepinnt durch `test/game_icon_precache_key_test.dart`.

| Monsters erstes Öffnen (Profil-Build, 2 Paare, B zuerst) | A vorher | B nachher |
|---|---|---|
| Bild-Requests ab Klick (Assets + Netz) | 14 | 2 (egg_base, 1 Netzbild) |
| Main-Thread-Blöcke > 40 ms, Summe | 723 / 579 ms | 672 / 587 ms |
| davon Bild-Laden/Dekodieren („img") | 30 / 27 ms | 12 / 14 ms |
| grösster Block | 265 / 381 ms | 562 / 398 ms |

Die Fehlzugriffe sind weg, die Bildarbeit halbiert — an der **Frame-Zeit**
ist das im Rauschen **unbelegt** (die Blöcke verschmelzen je Lauf anders).
Die grossen Posten beim ersten Öffnen sind Layout (~130–195 ms) und Raster
(~150–220 ms, kalte Shader) — nächster Hebel, nicht Bilder.

**Karten-Ticker aus dem LayoutBuilder lösen: nicht gemacht.** Nach Runde 8
kostet die Layout-Welle in der eigenen Boundary der Karte nur noch **12
Paints je Frame** (Test-Dorf, 180 Frames); der Rest sind die Animationen
selbst in ihren eigenen Boundaries (z. B. 24 Plaketten × 4). Ein Umbau
(eigene LayoutBuilder-Bereiche mit fester Grösse um Ambient, Walker,
Plaketten) brächte fast nichts.

## Runde 10, 2026-12-25: Gebäudebilder nach Budget, Terrain aller Drehungen

Seit die Karte drehbar ist (2026-12-24), dekodierte der Ladescreen **jede Seite
jedes platzierten Gebäudes** (Standbild + Schnitt-Basis + volles Atlas) plus das
Standbild jedes gebündelten Gebäudes — in einen ImageCache von 200 MB. Gezählt
aus den Datei-Headern (Breite × Höhe × 4, Dekodierbreite wie `BuildingIcon`):

| Dorf | DPR | vorher: Bilder / MB angefordert | nachher: Bilder / MB | davon Stufe 0 (Karte zeichnet sofort) |
|---|---|---|---|---|
| Start (Burg + 3) | 1,0 | 87 / 265 | 46 / 140 (alles, inkl. Drehungen) | 27 MB |
| Start (Burg + 3) | 2,75 | 87 / 455 | 30 / 150 | 43 MB |
| Alle 17 Typen | 1,0 | 204 / 608 | 49 / 150 | 111 MB |
| Alle 17 Typen | 2,75 | 204 / **1 001** | 34 / 159 (nur Stufe 0) | 159 MB |

Vorher war alles über 200 MB reine Dekodier-Arbeit mit anschliessender
Verdrängung; *was* im Cache überlebte, entschied die Dekodier-Reihenfolge, und
auf dem Handy lief das bei vollem Grafikspeicher (LOW_MEMORY-Gefahr).

Fix (`widgets/map_art_preload.dart`, `MapArtPreload.plan/budgeted`,
`MapArtWarm.warm`): dieselben Provider wie die Widgets, in Stufen, bis
`MapArtPreload.budgetBytes` (150 MB) verbraucht ist:
0. was die Karte jetzt zeichnet (laufende bewegte Gebäude: Basis + Atlas, sonst
   Standbild) — immer; 1. Standbilder platzierter/eingelagerter Gebäude
   (Umbaumodus-Geist, Pause) und die bewegten Teile von Baustellen; 2.
   Standbild jedes gebündelten Gebäudes in der aktuellen Ansicht (Geist beim
   Bauen); 3. die drei anderen Drehungen der platzierten Gebäude. Dekodiert in
   Reihenfolge, 4 gleichzeitig (vorher alle auf einmal). Bytes aus dem
   PNG/WebP-Header (`imageDims`), ohne Dekodieren. Gepinnt:
   `test/map_art_preload_test.dart`. Was nicht ins Budget passt, wird beim
   ersten Gebrauch dekodiert (beim Drehen deckt das „Turning map…"-Panel es ab).

**Terrain beim Drehen (nur Web):** Ein Terrain-Plan je Ansicht kostet im
Debug-VM unter Last **20–30 s** (4 Läufe: 29,7 / 28,5 / 20,5 / 27,6 s,
`planTerrainForTest`). Im Web läuft `compute` auf dem UI-Thread — das Drehen
fror das Spiel so lange ein. Jetzt plant der Ladescreen im Web die anderen drei
Ansichten mit (je 90 s Kappe; `TerrainLayer.preload(view:)`, `_cache` hält 4).
Kosten: Ladezeit und geschätzt ~10–25 MB WASM-Heap je Ansicht (Meshes),
**nicht gemessen**. Handy: unverändert (Isolat, kein UI-Hänger; Speicher bleibt
für Bilder). Wächst die Region (Bauplatz fertig), wird beim nächsten Drehen
wieder geplant.

Messumgebung: Rechner durch fremde `chrome-headless-shell` dauerhaft 100 %
ausgelastet → keine Web-Frame-Zeiten in dieser Runde, nur Zähler.

## Offene Hebel (nach erwartetem Gewinn)

-1. **Terrain-Plan nach Regionswechsel im Web** (Bauplatz fertig): weiterhin
   ein Plan auf dem UI-Thread (Sekunden). Lösung: Plan in kleinen Häppchen
   (`scheduleTask` idle) oder Web-Worker; oder alle 4 Ansichten der neuen
   Region still im Hintergrund — nur mit Messung.

0. **Kampfeintritt-Rest:** ~250 ms Shader-Kompilierung bleiben (Intro-Overlay,
   kippende Pfad-Karte) — beides im Ladescreen mitzeichnen.
1. Monsters-Screen erstes Öffnen: nach Runde 9 sind Layout (~130–195 ms)
   und Raster mit kalten Shadern (~150–220 ms) die Posten — die Karten-Grid
   unter dem Seitenübergang im Ladescreen mitwärmen (`_WarmUpStage` zeichnet
   bisher nur 12 Karten ohne MenuScaffold) und das Layout des Screens messen.
2. Gebäude-Ambient bei Start-Zoom bleibt der grösste Kartenposten (fast alle
   Häuser in Sicht, 11 Hz).
3. Widget-Culling der Gebäude/Strassen (Hit-Test unberührt) — hohes Risiko,
   laut Runde 6 beim Start-Zoom nur ~10 % Ebenen ausserhalb der Sicht.
4. Kampf-Precache (Web) für Arten ohne Sheets nutzt `NetworkImage` ohne
   `cacheWidth` → Key-Mismatch; Zielbreite ist dort unbekannt.
5. **Supabase-Zeilenlimit:** `SettlementService.loadBuildings` lädt
   `placed_buildings` ohne Paginierung; die REST-Antwort ist auf 1000 Zeilen
   begrenzt (Strassen zählen mit). Ein Dorf mit > 1000 platzierten Teilen
   verliert beim Laden still Gebäude. (Kein Performance-Thema, beim Messdorf
   aufgefallen.)

Erledigt in Runde 3: neu gefangene/geschlüpfte/entwickelte Monster werden
sofort im Sheet-Cache gepinnt (`pinMonsterSheets` über einen Listener auf
`CreaturesController` in `settlement_screen.dart`).

Erledigt in Runde 2: Sheet-LRU; 36 unbenutzte Dateien in `assets/images/ui/`
gelöscht (nur `menu_ground.png` wird benutzt).

## Fallen

- `Path.combine(difference…)` scheitert im Web still → `saveLayer` + `BlendMode.clear`.
- Mehrzeilige Edits nie per `perl -i`/`sed -i` (hat eine Datei geleert).
- Ein laufender `Ticker` erzwingt einen Frame je VSync, auch wenn sich nur
  alle 66 ms etwas ändert; ein `Timer` erzeugt nur Frames, wenn er etwas ändert.
- Was ein Painter „lazy" beim ersten Paint baut, kostet im ersten Spielframe —
  im Ladescreen vorbauen.
- **LayoutBuilder ist ein eigener Build-Bereich:** Jede tickende Animation
  irgendwo darunter plant das Layout des LayoutBuilders neu, und das Layout
  markiert `needsPaint` bis zur nächsten RepaintBoundary. Animiertes unter
  einem LayoutBuilder braucht eine RepaintBoundary dicht darüber (und eine
  feste Grösse, damit die Layout-Welle dort endet). So zeichnete der Kampf
  jeden Frame die ganze Seite.
- Probe-Fenster im Kampf-Widget-Test sind zufallsabhängig (KI-Reihenfolge):
  mehrere Läufe, und als Invariante „Seite neu gezeichnet in < N von 120
  Frames" statt einer Paint-Summe.
