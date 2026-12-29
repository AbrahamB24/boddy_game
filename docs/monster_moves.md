# Monster-Moves: eigene Stimme und Signatur-Attacke je Monster

Stand 2026-12-29. Ziel: jedes Monster klingt und greift anders an, und beides folgt aus
seinem Körper und seinem fantastischen Element (Stier mit Vulkan: Lava aus dem Krater).
Rein visuell/akustisch: Schaden, Typ und Trefferlogik bleiben bei der Engine.

## Wie es gebaut ist

| Teil | Datei |
|---|---|
| Daten je Art (Art-ID → Move) | `lib/features/creatures/widgets/monster_moves.dart` (`kMonsterMoves`, `MonsterMoves`) |
| Live-Attacke (Windup, Abschuss, Flug, Einschlag) | dieselbe Datei, `SignatureMoveFx` (ein Painter je `MoveKind`) |
| Quelle am Körper | `MonsterAnchorProbe` in `monster_sheet.dart`: liest den benannten Anker aus `aura.json` (beim Stier `crater`) im gerade gezeigten Bild, in Bildschirm-Koordinaten (Lunge, Spiegelung, Zoom inklusive) |
| Klänge | `tool/audio/sfx_monsters.py` (über `build_sfx.py`): `cry_<linie>`, `cry_<linie>_b`, `move_<linie>_cast`, `move_<linie>_hit` |
| Kampf | `battle_screen.dart`: `_signatureOf` / `_addMove` / `_movesLayer`; Klang-Schicht in `_actionSounds` |
| Ruf | Kampfstart (Gegner-Anführer, ausser Boss/Legendär = `cryRoar`), Detailseite des Monsters |
| Prüfen | Profil → Animation lab → „Signature moves" (Art, Stufe aus dem Picker, beide Richtungen, Ruf); `test/monster_moves_test.dart`; Stier offline: `docs/renders/monsters/bull/moves/player.html` (Lab-Frames ~57 B/s mit gedehnter Seitenuhr aufgenommen, echte Klänge eingebettet, Stufe/Richtung/Loop/Zeitlupe) |

**Wann spielt die Signatur?** Bei jeder Schadens-Fähigkeit im **eigenen Element** der Art
(Stier: alle Feuer-Attacken) und bei ihrer eigenen Signatur-Fähigkeit (`signatureSpecies`).
Die neutrale Grundattacke und fremde Elemente behalten die gemeinsame Kugel. Die Lava-Bomben
ersetzen dann die Element-Kugel; Treffer-Blitz, Zahlen und der gemeinsame Kampfsound bleiben.

**Timing (wie der Kampf):** Lunge 460 ms. Krater glüht 0–100 ms (Rückmeldung), Ausbruch bei
~100 ms, Bomben landen bei 460 ms (Ende der Lunge), Einschlag-Klang beim Aufprall
(`onImpact`, nach dem Hit-Stop), Ausklang bis ~1,1 s. Blockiert keine Eingabe.

**Stufen:** Intensität .45 / .7 / 1.0 (Funken, Rauch, Spritzer, Ring), 1 / 2 / 3 Lava-Bomben,
Lautstärke .78 / .9 / 1.0. Alle Kämpfer stehen gleich gross (normH), darum ist die
Zeichen-Einheit ein Zehntel der gezeichneten Körperhöhe, nicht der Modell-Massstab.

**Nebenbei behoben:** In der Arena läuft das Ruhe-Sheet (`calm`) unter dem Namen `idle`;
die Live-Elemente lasen dabei die Anker des Spezial-Idles (beim Stier wanderte der Rauch bis
zu 50 px vom Krater weg). `SheetAnim.anchorClip` = `calm` für diese Ansicht.

## Inventur (Stand 2026-12-29)

Heute haben **alle** Monster denselben Angriff: das gebackene `attack`-Sheet (im Kampf nur die
ersten ~7 Bilder, solange die Lunge läuft), die Lunge zum Ziel, eine Kugel in Elementfarbe,
der Treffer-Blitz. Klang: Element-Schwung + Gewicht + Element-Einschlag. Ruf: der Typ-Ruf
(`cry_fire`, `cry_water` …), also klingen alle Feuer-Monster gleich.

| Art (Stufen 1–3) | ID | Element | Körper / fantastisches Element | Ruf heute | Angriff heute | Befund |
|---|---|---|---|---|---|---|
| Kindlet / Blazepaw / Pyrelord (Roter Panda) | `infernoclaw` | Feuer | Fackel-Schwanz, Ohr-Flammen, ab 2 Flammenmähne | `cry_fire` | Standard + Feuerkugel | gleich wie Salamander/Stier/Phönix |
| Cindle / Ashscale / Lavazard (Salamander) | `emberkit` | Feuer | Lava-Adern, Schwanzflamme, Stufe 3 Schwanzkeule | `cry_fire` | Standard + Feuerkugel | dito |
| Emberchick / Pyrewing / Solphoenix (Phönix) | `blazeling` | Feuer | Flammenflügel, Federschweif | `cry_fire` | Standard + Feuerkugel | dito |
| **Embull / Forgehorn / Volcanox (Stier)** | `cinderhawk` | Feuer | Vulkan auf dem Rücken (Krater-Anker), glühende Hörner, Lava-Adern | `cry_fire` | Standard + Feuerkugel | **gebaut 2026-12-29** |
| Bubbli / Ripplotl / Abyssotl (Axolotl) | `tidelord` | Wasser | Kiemenfächer, Rückenkamm, Stufe 3 Panzer | `cry_water` | Standard + Wasserkugel | kein Anker, fester Offset nötig |
| Burrlet / Bramblespike / Thicketor (Igel) | `vineguard` | Pflanze | Blatt-Stachelkleid mit Beeren, Stufe 3 Dornenmähne | `cry_plant` | Standard + Pflanzenkugel | kein Anker |
| Inklet / Umbrapus / Noctkraken (Oktopus) | `umbros` | Schatten | Tentakel mit Rune-Augen, Hörner | `cry_shadow` | Standard + Schattenkugel | kein Anker |
| 23 weitere (Ente, Hai, Schildkröte, Katze, Frosch, Hirsch, Wolf, Eule, Pinguin, Mammut, Eichhörnchen, Corgi, Falke, Nashorn, Gürteltier, Maulwurf, Gorilla, Drache, Hase, Pferd, Löwe, Maus, Rabe) | `kPlaceholderArtSpecies` | – | Platzhalter, neue Art fehlt | Typ-Ruf | Standard | **nicht angefasst** (erst mit neuer Art) |

Bilder: `docs/renders/monsters/<name>/anim/s0..s2/`, Spiel-Sheets `assets/images/monsters/<name>_s0..2/`.

## Move-Konzepte (zur Freigabe; Reihenfolge = Bau-Reihenfolge)

Jede Attacke kommt aus einem **anderen Körperteil** und hat eine **andere Flugbahn**, damit
keine zwei gleich aussehen. Klang je in drei Phasen: Anlauf · Abschuss/Flug · Einschlag.

| # | Monster | Ruf | Signatur-Attacke (Quelle → Flug → Einschlag) | Klang | Stufen |
|---|---|---|---|---|---|
| 1 | **Stier** (gebaut) | hartes Schnauben, tiefes raues Brüllen, Vulkan-Rumpeln darunter (2 Takes) | **Vulkanausbruch**: stampft (Staubring), Krater glüht, Ausbruch mit Funkenfontäne und Rauch, Lava-Bomben im hohen Bogen, Einschlag mit Blitz, Glutspritzern, brennender Pfütze, Schockring | Rumpeln · dumpfer Wumms + dunkles Rauschen · schwerer Lava-Platscher + leises Zischen | 1 / 2 / 3 Bomben, mehr Funken und Spritzer |
| 2 | Roter Panda (Feuer-Starter) | helles Keckern/Zwitschern, leises Glutknistern | **Fackelschweif**: dreht sich, Schwanzfackel schlägt eine flache Flammensichel quer übers Feld (waagrecht, schnell), Einschlag als Funkenschnitt | Fauchen · Wusch der Sichel · zischender Schnitt | Sichel breiter, 1→2 Sicheln, Mähnenfunken |
| 3 | Axolotl (Wasser-Starter) | blubberndes Quietschen | **Kiemenblasen**: Kiemen stellen sich auf und leuchten, Kette von Blasen schlängelt sich (Sinuswelle) zum Ziel, platzen nacheinander | Gurgeln · Blubbern im Flug · Plopp-Kette | 3 / 5 / 8 Blasen, Stufe 3 grosse Blase zuletzt |
| 4 | Salamander | heiseres Zischen, Lava-Blubbern | **Magmaspucke**: Kehle und Adern glühen auf, flacher Strahl aus Magma-Klumpen aus dem Maul, Einschlag als Lavafleck, der dunkel erstarrt | Blubbern · „pthh"-Spucken · zähes Platschen | Strahl länger; Stufe 3 + Keulen-Stampfwelle am Boden |
| 5 | Phönix | gedämpfter Raubvogelschrei | **Federsturm**: Flügel schlagen auf, Fächer brennender Federn aus den Flügeln, gefächert, stecken und verpuffen im Glutwirbel | Flügelschlag · pfeifende Federn · weiche Verpuffung | 3 / 5 / 7 Federn |
| 6 | Igel | Schnüffeln, Grunzen, Laubrascheln | **Dornensalve**: sträubt das Blattkleid, gerade Salve aus Dornen/Blattklingen vom Rücken, Einschlag: Dornen stecken, Blätter wirbeln | Rascheln · „ffft-ffft"-Salve · Holz-Tock + Blätter | 3 / 5 / 7 Dornen, Beeren platzen bei 3 |
| 7 | Oktopus | tiefes, hohles Gluckern | **Tintenwurf**: hebt die Tentakel, Rune-Augen leuchten, Ballen Schattentinte im Wurf, Einschlag: Tintenfleck, Schattenranken greifen kurz | Saugen · Schwappen · dumpfer Klatscher + Nachgluckern | Fleck grösser, Ranken ab Stufe 2 |

Offen für die Arten ohne `aura.json`-Anker (2–7): Quelle als fester Offset je Art und Ansicht
(vorne/hinten, aus dem Sheet abgelesen) in `MonsterMoveSpec`, Kampf- und Karten-Ansicht prüfen.

## Klänge (Messwerte, `analyze.py` über `build_sfx.py`)

| Clip | Länge | Spitze | RMS | hf_db | Datei |
|---|---|---|---|---|---|
| `cry_bull` | 0,88 s | −3,3 dB | −16,6 dB | −25,8 | 77,7 KB WAV |
| `cry_bull_b` | 0,90 s | −5,0 dB | −16,7 dB | −29,8 | 79,4 KB WAV |
| `move_bull_cast` | 0,56 s | −1,9 dB | −15,5 dB | −36,5 | 49,8 KB WAV |
| `move_bull_hit` | 0,58 s | −1,9 dB | −15,4 dB | −29,1 | 50,8 KB WAV |

Zum Vergleich: `impact_fire` hf −17,7, `cry_fire` −19,1, `hit_heavy` −15,9 (die Stier-Clips
sind dunkler). **Noch nicht gehört** (ein Agent kann nicht hören): Hörprobe durch den User.

**Achtung beim Neubauen:** `build_sfx.py` kodiert alle MP3 neu, mit anderen Bytes (Header),
obwohl der Klang gleich bleibt. Danach die nicht beabsichtigten MP3-Änderungen mit
`git checkout -- assets/sfx/<datei>.mp3` zurücknehmen (nur wenn sie vorher sauber waren).
