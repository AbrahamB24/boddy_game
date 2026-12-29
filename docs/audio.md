# Audio

Stand 2026-11-30. Alles Neue ist **synthetisch erzeugt** (tool/audio) — ohne Hörprobe
geschrieben und nur gemessen (Pegel, Clipping, Loop-Naht, Spektrogramm,
Browser-Wiedergabe). **Das Gehör des Users ist die eigentliche Abnahme.**
Vorschau zum Anhören: die veröffentlichte Seite „Boddy Klangvorschau" (Artifact).

## Neu bauen

```
blender -b --python tool/audio/build_sfx.py                      # assets/sfx + lib/core/ui/sfx.g.dart
blender -b --python tool/audio/build_music.py -- assets/music docs/qa/audio [theme]
```

Blender, weil es das einzige Python mit numpy + MP3-Encoder (`aud`) auf der
Dev-Maschine ist. Deterministisch (fester Seed). Ein Stück braucht ~1–2 Minuten.

| Datei | Inhalt |
|---|---|
| `tool/audio/synth.py` | Oszillatoren, Hüllkurven, FFT-Filter, Hall (loop-fähig), Instrumente, Schlagzeug |
| `tool/audio/sfx.py` | 34 Effekte der ersten Runde (UI, Bau, Fortschritt, Fang, Zucht, Rufe) |
| `tool/audio/sfx2.py` | 50 Effekte der Kampfrunde (Schwung, Einschlag, Status, Debuffs, Kosten, UI, Element-Rufe) |
| `tool/audio/sfx_monsters.py` | Monster-Stimmen und Signatur-Attacken je Art (2026-12-29, `docs/monster_moves.md`): `cry_<linie>`, `cry_<linie>_b`, `move_<linie>_cast`, `move_<linie>_hit`; eigene Zufallsgeneratoren je Clip |
| `tool/audio/music.py` | vier Stücke aus einem Leitmotiv |
| `tool/audio/analyze.py` | Pegel, Clipping, DC, Loop-Naht, Spektrogramm-PNG |
| `tool/audio/archive/` | das frühere Kampf-Theme (2026-08), nicht mehr im Spiel |

## Musik: ein Thema, vier Kostüme (alle Dur, 96–131 s)

Das Leitmotiv (`MOT` + `ANS`, je 4 Takte) kehrt in jedem Stück wieder. Aufbau je Stück:
Thema → Gegenthema → ruhiger Teil → Finale, in 8-Takt-Abschnitten, die sich steigern.

| `Music` | Wo | Tonart / Tempo | Kostüm |
|---|---|---|---|
| `village` | Siedlungskarte (Basis) | C-Dur, 104 | sanft: Marimba, Flöte, Zupfharfe |
| `title` | Login | D-Dur, 88 | breit: jede Note doppelt so lang, Horn, Streicher, Pauken |
| `wild` | Pfad-Karte, Jagd | G-Dur, 120 | hüpfend, Swing, Pizzicato-Bass, Holzblock |
| `expedition` | Rotation | D-Dur, 116 | weniger gemütlich: Marsch, Snare, stakkatierte Streicher, Blech |
| `horizon` | Rotation | A-Dur, 96 | weit wie Filmmusik: Streicherwellen, Harfe, Pauken, Steigerungen |
| `drift` | Rotation | E-lydisch, 112 | schwebend: pulsierende 16tel-Arpeggien im Ping-Pong, Flöte mit Echo |
| `harbor` | Rotation | B-Dur, 108 | Shanty-Shuffle: Flöte, Marimba, Walking-Bass |
| `lanterns` | Rotation | G-Dur, 76 | Schlaflied: Glocken, Harfe, Cello, kaum Rhythmus |
| `festival` | Rotation | D-Dur, 128 | Jahrmarkt: Marimba, Horn, Pauken, flott |
| `dawn` | Rotation | F-Dur, 84 | Sonnenaufgang: Cello, weiches Horn, Harfenwellen |
| `stay` | Rotation (Karte) | Es-Dur, 135 | Pop-Rock nach Jeans for Jesus „Wosch no chli blibä" (≈135 bpm, Cm–B♭–E♭): Snare-Backbeat, treibender Bass, Marimba-Hook mit synkopiertem Auftakt, Flöte und Glöckchen. Eigene Melodie |
| `battle` | jeder Kampf | Es-Dur, 152 | Angriff: Blech, Power-Akkorde, galoppierender Bass, Pauken, Fills; der ruhige Teil ist ein Spannungsaufbau (Snare-Wirbel, Rauschband). Kein Marimba, Flöte, Glöckchen, Harfe |

**Nur zwei Situationen (User 2026-11-30):** Kampf und Nicht-Kampf. Zehn Stücke (Dorf, Titel, Wildnis, Expedition, Horizon, Drift, Harbor, Lanterns, Festival, Dawn; je 2–3,5 Min.)
laufen überall ausser im Kampf (Login, Karte, Jagd, Menüs), im Wechsel: gemischte Reihenfolge,
nie dasselbe Stück zweimal hintereinander, Überblendung 2,5 s vor dem Ende (im Browser geprüft:
Dorf lief 110 s, dann Wildnis). Das erste ist immer das Dorf (das einzige vorgeladene). Nach einem
Kampf kommt das nächste Stück der Rotation. Die Spalte „Wo" unten beschreibt nur noch die Herkunft.

`MusicDirector` (`lib/core/ui/music_director.dart`): zählt offene Kampf-Screens (`enterBattle` /
`leaveBattle`), `startCalm()` schaltet die Rotation ein (einmal in `main.dart`). Pause im
Hintergrund, `Feel.duckMusic()` unter Jingles, Autoplay-Entsperrung bei jedem Tippen (down und
up, wegen iOS). Die anderen Stücke streamen, wenn sie dran sind (je ~1,5–2 MB, gesamt 7 MB).

Schalter im Profil: *Sound effects* und *Music* getrennt.

## Regeln aus dem Hör-Feedback (2026-11-30)

* **Kein Klingeln, kein Übersteuern:** Glocken liegen nie über ~A6, keine Sättigung, jeder Clip
  hat ein Tiefpass-Dach (9 kHz, geräuschlastige Familien tiefer, Tabelle `LP` in `build_sfx.py`),
  Pegel ca. −17 dB RMS, Spitze ≤ 0,8. Messwert dahinter: `analyze.hf_db` (Energieanteil über 5 kHz).
* **Ein Effekt = eine Bewegung.** Siege, Niederlagen, K.O., Schlüpfen, Level-up, Evolution usw.
  sind in `sfx3.py` je ein gleitender oder anschwellender Klang (`_scoop_chord`, `_sag_chord`,
  `_bloom`, `_tone`), keine hintereinandergereihten Töne. Neue Effekte nach demselben Muster bauen.
* **Kampfmusik darf nicht idyllisch sein:** Blech, Rhythmus, Spannung. Das Leitmotiv bleibt, das
  Kostüm ist aggressiv.
* Die sechs ältesten Klick-Cues (`tap`, `place`, `success`, `collect`, `fanfare`, `deny`) wurden neu
  gebaut; die Element-Angriffe Feuer/Wasser/Pflanze/Licht/Schatten/Neutral sind die Dateien des
  Users und unverändert.

## Kampfsound: Schichten statt ein Clip pro Fähigkeit

`battle_screen._actionSounds` baut jede Aktion aus Schichten, ca. 200 Fähigkeiten ergeben
so tausende Kombinationen. Die Engine liefert dafür `lastAbility`, `CombatEvent.status`
und `CombatEvent.debuffKind`.

| Schicht | Quelle |
|---|---|
| Schwung (Element, zum Ausholen) | `Feel.attackSound`: 9 Elementclips (Eis, Blitz, Stein neu) |
| Fläche (alle Gegner/Verbündete) | `attackWide` |
| Einschlag je Treffer (Mehrfachtreffer gestaffelt) | `hitLight/Heavy/Crit` + `impact<Element>`, Fehlschlag `miss` |
| Typ-Wirkung (erster Treffer) | `effective` / `resisted` |
| Hängengebliebener Status | `status<Name>`, 11 Stück |
| Debuff | `debuffBlind/Slow/Attack/Defense/Regress` |
| Selbst | `heal`, `drain` (Lebensraub), `recoil`, `buffArmor/Rage/Haste`, `regenTick` |
| Dauerschaden | `tickBurn/Poison/Generic` (statt des Neutral-Angriffs wie früher) |
| Rundenablauf | `battleStart` + Ruf des Gegners (Element; Boss/Legendär: `cryRoar`), `turnStart`, `apCharge`, `switchIn`, `itemUse`, `flee`, `skipTurn`, `faint`, `victory`, `defeat` |

Zuordnung Konzept → Cue: `ElementSfx`, `MainStatusSfx`, `DebuffSfx`, `SelfBuffSfx` am Ende von
`feel.dart` (Switches ohne Default: ein neues Element oder ein neuer Status bricht den Build,
bis er einen Klang hat).

## Weitere Einbauten

UI: `uiOpen/uiClose` (alle Dialoge und Sheets, `AudioRouteObserver`), `uiTab` (KitTabs,
KitSegment), `coin` (Marktgeschäft), `remove` (Alles zurücknehmen), `message` (soziale
Hinweise). Bau: `buildStart`, `buildDone`, `upgrade`. Fortschritt: `levelup`, `evolve`.
Fang: `catchThrow`, 3× `catchShake`, `catchSuccess`/`catchFail`. Zucht: `eggCrack`, `hatch`.

**Alles verdrahtet.** `xpTick` (XP-Balken im Siegesbildschirm füllt sich), `coinsBig` (Tageskiste mit Gold).

## Klang-Engine (2026-11-30, Audit "wo fehlt / wo zu viel / was ist professionell")

Alles läuft durch `Feel._playCue`:

* **Zentraler Tap-Klick.** `Pressable` (145 Buttons) spielt `Feel.click()` (Opt-out
  `sound: false`, bei Tabs und Segmenten). Der Klick wartet 35 ms und lässt es, wenn schon
  etwas Reicheres antwortete (Dialog, Bildschirmwechsel, Erfolgston): ein Tippen = ein Ton.
* **Stimmen-Verwaltung** (`lib/core/ui/sfx_gate.dart`, rein und getestet): Mindestabstand je Cue
  (Tippen 80 ms, sonst 40 ms) und höchstens 8 gleichzeitige Stimmen. Ein wichtigerer Cue verdrängt
  den leisesten laufenden, ein gleich- oder niedriger priorisierter wird verworfen. Priorität 1
  (Tick, Tippen) bis 5 (Sieg, Level-up); Prioritäten und Längen stehen im generierten `sfx.g.dart`.
  `Feel.soundStats` zeigt gespielt/verworfen/verdrängt/Spitze.
* **Varianten:** 2–4 leicht verschiedene Versionen der häufigsten Cues (Tippen, Treffer, Einschläge,
  Ticks, Wackeln u.a.; Liste `VARIANTS` in `build_sfx.py`), nie dieselbe zweimal hintereinander.
* **Lautstärke-Regler** im Profil: Effekte (auch Ambiente) und Musik getrennt, gespeichert.
* **Auto-Kampf** dünnt aus: nur Schwung, Gewicht und Status; Einschlags-Farbe, Wirkungston, Fläche und
  Aufladen entfallen.
* **Vibration** zu den grossen Momenten (`Feel.sfx(..., haptic: FeelHaptic.x)`): Level-up, Evolution,
  Schlüpfen, Fang, Sieg, Bau, Upgrade u.a.
* **Musikübergänge:** Kampf schneidet schnell hinein (0,35 s), danach kommt die Ruhe-Rotation langsam
  zurück (1,6 s).

## Atmosphäre und Gebäude

* `AmbienceDirector`: Tag (Wind, Vögel) und Nacht (Wind, Grillen) mischen sich nach der Tageszeit
  der Karte (`nightK()`); sie laufen nur, solange die Karte der oberste Bildschirm ist
  (`AudioRouteObserver` zählt aufgesetzte Seiten). Dateien `assets/ambience/*.mp3`
  (`blender -b --python tool/audio/build_ambience.py`).
* **Gebäude-Regel (User 2026-11-30):** Geräusche für ein Gebäude werden erst gemacht, wenn dieses
  Gebäude fertig ist, und immer in dem Schritt, in dem es fertig wird. Bisher ist nur das Hospital
  (`healing_hut`) fertig: `hospital_start`, `hospital_done`, `hospital_revive` und die leise
  Schleife `amb_hospital` (Topf, Windspiele), solange sein Bildschirm offen ist. Ein neues Gebäude
  bekommt seine Cues in `sfx4.py`/`ambience.py` und seine Schleife in `AmbienceDirector._files`.
* Weitere Ereignisse: `welcome` (Anmeldung), `pvpFound`, `energyFull`/`energyEmpty`, `page`
  (Bildschirmwechsel), `paper` (neue Tutorial-Karte), `breedStart`, `researchDone`; Login-Fehler und
  abgelehnte Aktionen spielen `deny`; die Detailseite eines Monsters spielt seine Typ-Stimme.

## Sound-Pass 2026-12-10 (Lücken, Synchronität, Varianten)

* **Kampf: Aufprall synchron.** Seit dem Kampf-FX-Pass (2026-12-06) erscheinen Zahl, Balken und
  Zucken erst nach Lunge + Hit-Stop (~505–580 ms); der Treffer-Klang lag fest bei 156 ms, also
  ~⅓ s zu früh. `_actionSounds` gibt die Aufprall-Schichten (Gewicht, Element-Einschlag,
  Wirkungston, Status/Debuff, Lebensraub, Rückstoss) jetzt als Callback zurück, den `_playHit`s
  `onImpact` auslöst; Vibration ebenso. Kommt der Aufprall sofort (Debuff-Welle ohne Lunge), wartet
  er bis zum alten Landepunkt, damit der Schlag nie vor dem Schwung klingt.
* **Letzter Schlag hörbar:** der entscheidende Treffer (Kampf vorbei, keine Lunge) war stumm; jetzt
  `hitHeavy/hitCrit` + Element-Einschlag unter dem Sieg/Niederlage-Cue.
* **Zu wenig AP:** eine Fähigkeit antippen, deren AP nicht reichen, spielt `deny` und die Kachel
  schüttelt den Kopf (`FxNudge`, 280 ms). Vorher: nichts.
* **Fehler-Toasts:** jeder `context.snack(..., error: true)` spielt `deny`, ausser die Aufrufstelle
  hat in den letzten 300 ms schon selbst geklungen (`Feel.denyUnlessAnswered`). 30 Fehler-Toasts
  (Gilde, Hort, Teams, Kampfschule, Soziales …) waren stumm. Der Toast schüttelt dabei den Kopf und
  blendet am Ende weich aus (vorher harter Schnitt).
* **Neue Hooks:** Anmeldung `welcome` (existierte, war nie verdrahtet), Passwörter ungleich `deny`,
  Tagesaufgabe einlösen `collect`, Gilde (Turm-/Boss-Belohnung `coinsBig`, Aktion/Hilfe/Brett
  `success`, Leih-Zucht `breedStart`), Hort-Ausbau `buildStart`, Trainer `success`, Kampfschule
  `success`, Herausforderung gesendet `success`, „Sitze füllen" `success`.
* **Tabs:** Gilden-Leiste (vorher nackter GestureDetector: stumm, ohne Drückeffekt), Taschen-Reiter
  und Handwerks-Gruppen klingen mit `uiTab` statt Klick; `KitSegment` klickt nur bei echtem Wechsel.
  Die Gilden-Seiten blenden über (`FxSwap`, 150 ms).
* **Varianten:** `deny`, `build_start`, `heal`, `buff` je 3 Takes (Round-Robin wie die übrigen).
* **Spitzen-Dach für Takes:** der +0,7-dB-Take hob 11 Clips über 0,8 (0,81–0,87); der Generator
  skaliert Takes jetzt auf ≤ 0,8 (nur Pegel, sonst bitgleich). Die drei User-Element-Clips
  `light/neutral/shadow_attack` liegen weiter bei 0,80–0,87 (Dateien des Users, unverändert).

## Element-Schwünge 2026-12-11 (Takes + Pegel, auf User-Entscheid)

* **Takes:** jeder der 9 Element-Schwünge hat zwei leicht verstimmte Fassungen `<el>_attack_v2`
  (×0,955, −0,8 dB) und `_v3` (×1,045, +0,7 dB), 128 kbit. `build_sfx.py` erzeugt sie aus dem
  Original und schreibt `kAttackTakes` in `sfx.g.dart`; `Feel.attackSound` spielt sie Round-Robin
  (`Feel.nextTake`, nie zweimal dieselbe hintereinander). Getestet in `test/music_director_test.dart`.
* **Pegel:** `light/neutral/shadow_attack` sind nur leiser gestellt (Spitze ≤ 0,8, Zieldach 0,74
  wegen bis +0,5 dB MP3-Überschwinger), Charakter bitgleich bis auf den Faktor; 320 kbit bleibt.
  Der Schritt ist idempotent (bereits leise Dateien werden nicht neu kodiert).
* **`ATTACK_DB` eingefroren** (−16,503 dB): früher der Mittelwert der Original-Clips; seit die drei
  leiser sind, würde der Mittelwert wandern und alle synthetischen Schwünge mitziehen.
* **MP3-Falle:** über `aud.Sound.buffer` geschriebene MP3 bekamen am Dateiende einen Knack
  (Spitze bis 1,06). Fix: 60 ms Stille anhängen und über ein temporäres 16-bit-WAV kodieren.
* **Offen:** `fire_attack` (Original des Users, nicht Teil des Entscheids) hat Kanal-Spitze 0,893.
* Hörprobe: Artifact „Boddy Klangvorschau", Abschnitt „Varianten" (Version 2026-12-11).

## Live-Durchgang Web-Build 2026-12-11 (Abspiel-Protokoll statt Gehör)

Geprüft mit einem Wegwerf-Account im Release-Web-Build: `HTMLMediaElement.play` wird per
Playwright mitgeschrieben, so sieht man welcher Clip wann startet (Reihenfolge stimmt, absolute
Zeiten im Headless-Chromium nicht). Befunde und Fixes:

* **Kampf-Items waren stumm:** Trank/Buff/Heilmittel änderten nur Balken und Text. Jetzt Klang und
  Bild der passenden Fähigkeit (`heal` + Heil-Glühen, `buffArmor/Rage/Haste` + Buff-Glühen,
  gelungene Heilung von Status/Debuffs `buff` + Reinigungs-Wisch). Der generische `itemUse` spielt
  nur noch, wenn das Item nichts bewirkt hat (eine Geste, ein Klang).
* **Tutorial-Debuff stumm:** das Skript setzt „Verteidigung gesenkt" von Hand, ohne Kampf-Ereignis;
  der Hinweis erklärt genau diesen Moment. Jetzt Debuff-Klang + dunkle Welle beim Aufprall.
* **Letzter K.O. doppelt:** `faint` kam ~0,9 s nach dem Sieg-Jingle als zweite Geste. Endet der
  Kampf mit dem Sturz, schweigt `faint` (der Sieg-/Niederlage-Cue trägt den Moment).
* **Level-up-Szene stumm:** jetzt EIN `fanfare` beim Landen von Hüpfer und „LEVEL a → b"
  (1,5 s in die 4,6-s-Szene); wird die Szene übersprungen, entfällt er.
* **Effekt-Szenen (Schlüpfen, Entwicklung, Level-up) bekamen das Dialog-Wusch** (`ui_open`/
  `ui_close`) unter ihren eigenen Klang; `showFx`-Routen heissen jetzt `kFxRouteName` und der
  `AudioRouteObserver` lässt sie still.
* **Bau-Menü-Karten:** Antippen war stumm und ohne Drückeffekt (nackter GestureDetector). Jetzt
  `Pressable` (Klick, Eintauchen, ohne dunkles Rechteck: `wash: false`), nicht baubare Karten
  antworten mit `deny` + Kopfschütteln.

## Pegel-Regeln

* SFX ~−17 dB RMS; UI −20, Treffer −14, Jingles −15 (nach dem Hör-Feedback 3–4 dB leiser). Neue
  Element-Schwünge werden auf den Mittelwert der vorhandenen Clips (−16,5 dB) gelegt.
* Ambiente −33 dB RMS (ein Bett, kein Ereignis).
* Musik −22 dB RMS, Lautstärke je Track im Enum (0,45–0,5).
* Clips > 0,9 s als MP3 80 kbit, kurze als WAV.

## Ehrliche Grenzen

* Klingt nach „sehr gutes MIDI mit Physical-Modeling", nicht nach Studio. Monster-Rufe sind
  Formant-Synthese (Charakter ja, Tier nein).
* Für „professionell": Hauptmusik durch KI-/Komponisten-Stücke ersetzen (gleiche
  Dateinamen), SFX-Material (Holz, Stein, Wasser) durch lizenzierte Bibliothek.
* Nicht gebaut: Musik pro Ära/Gebiet, Ambiente-Schleifen, Lautstärke-Regler, eigene Sounds
  je einzelner Fähigkeit (stattdessen die Schichten oben).

**Länge + Übergänge (2026-12-12):** die sechs alten Stücke haben zwei Zusatzabschnitte (Gegenthema und Finale wiederholt, davor 4 Takte ohne Rhythmus als Atempause, `Score(reprise=True)`). Überblendung: Handover 14 s vor Ende, alt blendet 9 s aus, neu startet nach 6 s und blendet 7 s ein, alles mit Smoothstep-Kurve.

**Eigene Melodien (2026-12-12):** nur `village` und `battle` benutzen das Leitmotiv. `title`, `wild`, `expedition`, `horizon`, `drift`, `harbor`, `lanterns`, `festival`, `dawn` haben je eigene A-/B-/C-Themen (`MEL` in music.py, 8 Takte je Thema, `form()` setzt sie zu 64 Takten zusammen). Neue Kampfstücke `clash` (A-Dur 140, galoppierend) und `siege` (G-Dur 118, Halbzeit-Stampfen) mit eigenen Themen (`BMEL`, `charge()`); pro Kampf wird eines der drei gezogen, nie dasselbe zweimal hintereinander (`Music.fights`).

## Lückenpass 2026-12-25 (klein)

Inventur: alle 95 `Sfx`-Einträge sind verdrahtet. Restlücken: Jagd-Längen-Zeilen (Expedition) waren nackte
GestureDetector (stumm, ohne Drückeffekt; gesperrte Länge antwortete nicht) -> `Pressable`, gesperrt = `deny`.
Filter-Menüzeilen der Sammlung stumm -> `uiTab`. Hartschnitt zwischen Tabs im Markt (Verkaufen/Tausch/Shop) und
in der Monster-Detailseite -> `FxSwap` (150 ms). Nachtrag (Animationspass): jetzt auch Bag-Tabs
(Liste + Detail je eigener `FxSwap`, die Flex-Verhältnisse springen weiter, nur der Inhalt blendet), Social-Panes,
Lager (Meine Lager/Markt) und Heldenbauer (Körper/Kopf/Item) mit `FxSwap`. Press-Feedback-Audit (nur per Grep): übrige nackte
`GestureDetector` sind Barrieren, Info-Badge im Gebäude-Karussell, Passwort-Auge und Dev-Knöpfe (bewusst belassen). Kein Live-Durchgang
(Playwright) möglich: Maschine/Build durch parallele Agenten blockiert; geprüft über analyze + Widget-Tests.
