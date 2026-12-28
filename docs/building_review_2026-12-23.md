# Gebäude-Review 2026-12-23 (User, per Review-Player `lib/building_review.dart`)

Quelle: Punkte des Users im Review-Player (107 Punkte, 45 Gebäude) + 10 globale Regeln.
Status-Spalte pflegen: `[ ]` offen, `[x]` erledigt, `[~]` teilweise.

## A. Globale Regeln (gelten für ALLE Gebäude, im Kit lösen, dann alle neu rendern)

- [ ] **Steinwege** enden an der Kachelgrenze (dort kommt die Strasse), nicht davor/dahinter.
- [ ] **Flaggen ohne eigene Bedeutung** zeigen die **Gildenfahne oder den Avatar** des Spielers.
- [x] **Beispiele wehende Flaggen** (Animation) zur Auswahl; dasselbe für **Springbrunnen** -> Vorschau-Seite.
- [x] **butcher_shop löschen** (alle Dreh-Stufen).
- [x] **Kleine, alte combat_school löschen** (alle Stufen, siehe Pin combat_school_r3).
- [ ] **Fenster sinnvoll beleuchtet:** gehört mehr als ein Fenster zum selben Raum, sind alle an oder alle aus.
      Grundsätzlich sehr viele Fenster beleuchtet.
- [ ] **Alle Dächer leicht überstehend** (auch Erkerdächer, Giebel).
- [ ] **Türlampen:** alle auf gleicher, realistischer (hoher) Höhe. Die meisten Türen: je eine Lampe links+rechts
      ODER eine oben in der Mitte.
- [ ] **Balkenproblem (durchdrückender dünner brauner Streifen)**: darf NIE sichtbar sein, überall beheben.
- [ ] **Klippen** Balken/Planken/Latten/Fenster/Stützen untereinander: nie. Alles automatisch prüfen.
- [ ] **Dach an Dach:** Dach bis zum anderen Dach ziehen, dabei so zuschneiden, dass es sich anschmiegt und unten in
      der Fassade nicht zu sehen ist. Dach darf nie in einen Turm/Nachbarn hineinragen.
- [ ] **Kamine:** keine Ziegel, die durchs Dach drücken (alle Gebäude kontrollieren).
- [ ] **Erker:** immer etwas niedriger als das Hauptdach, Erkerdach steht etwas über, Erker sind abgestützt
      (Stützen steil genug, nicht zu lang), alle vereinheitlicht.
- [ ] **Zinnen:** durchgehende, tiefe Mauer; Zinnen/Schiessscharten obendrauf (Beine geschützt).
- [ ] **Sturzsicherungen** (Fenster-/Türsturz) überall etwas tiefer.
- [ ] **Kleine Fenster an Steinstrukturen** (aussen) einheitlich wie builder_camp_r2 Pkt 3 (Ausnahme: gold_vault).
- [ ] **Objekte sind am Boden befestigt** (Pflanzen, Fische …): sie wiegen sich realistisch, drehen sich nie.
- [ ] **Kran/Seil/Last:** Seil oben befestigt und wird länger; nur Ware hoch/runter, Kran dreht/wackelt nie.
      Gilt für Spital-Fass, builder_camp, storehouse, trading_post, small_quarry, small_wood_camp.
- [ ] **Wasser überall animiert** wie auf der Karte; Strahl realistisch, unten plätschert es.
- [ ] **Kisten/Fässer schöner:** Riemen gerade und durchgehend, nicht fleckig.
- [ ] **Augen** (Otter): Pupille und Iris klar getrennt, wie beim grossen Otter.
- [ ] **Innenleben** der Lagerhäuser (storehouse) nicht überall gleich.

## B. Pro Gebäude (User-Pins; % von links / % von oben)

### breeding_hut
1. [51,84] Wasser nicht animiert; Strahl realistisch, unten plätschernd.
2. [76,49] soll sich leicht im Wind drehen.
3. [35,76] Feuerholzstapel.
- r1: [89,59] Balkenproblem (global). [38,68] Augen unklar (Pupille/Iris).
- r2: [85,81] Zaun bis an die Mauer. [38,91] Sockel löschen. [45,65] Dach bis zum anderen Dach ziehen, angeschmiegt.
- r3: [65,74] Augen wie grosser Otter. [52,85] + [80,71] Balken klippen mit Planken/Latten.

### builder_camp
1. [74,59] Seil oben befestigt, wird länger beim Absenken; Animation zu schnell.
2. [58,48] Seil fehlt, das das Gewicht nach hinten bringt.
3. [62,63] Balken etwas zu kurz.
4. [56,78] Innenraum sichtbar (echter Raum, kein Regal), erleuchtet.
5. [30,80] Stützen viel zu lang -> steiler abstützen.
- r1: [58,63] erleuchtete Fenster.
- r2: [70,84] Fenster etwas nach unten. [88,82] kleinen Stützbalken löschen (klippt). [73,88] kleine Steinfenster = Standard.
- r3: [46,69] Flagge weht nicht realistisch.

### building_plot
- [51,89] (ohne Text; Steinweg/Kachelgrenze? nachfragen falls unklar)

### castle
1. [51,68] Wasseranimation anpassen. 2.+3. Türe von [40,77] nach [40,75]. 4. [48,60] Balken von oben nach unten durchziehen.
- r1: [79,62] Fenster hinzufügen. [89,55] Zinnen-Regel (global).
- r2: [17,66] Sturzsicherung tiefer. [31,73] beide Sturzsicherungen verbinden.
- r3: [37,62] Fenster hinzufügen.

### combat_school -> LÖSCHEN (alle Stufen)

### fish_shop
1. [52,94] Wasser wie auf der Karte. 2. [58,65] Lampe fehlt. 3. [38,89] weisse+schwarze Striche im Wasser löschen.
4. [83,75] Korb leer (Innenraum sichtbar). 5. [71,44] kleines Fenster.
- r1: [73,76] Lampe. [24,72] Animation zu schnell und zu gross.

### gold_vault
1. [58,59] Fenster NICHT von der Steinfenster-Regel betroffen.
- r1: [30,62] kleine Treppe als Aufgang. r3: [25,36] Ziegel drücken durchs Dach (Kamine global).

### guild_hall
1. [69,71] Stützen zu wenig steil; Erker vereinheitlichen (siehe A).
- r1: [80,64] [89,64] [75,66] Verzierung an allen Ecken (wie bei Pkt 1).

### hatchery
1. [43,53] Dach überstehen. 2. [29,69] Lampe.
- r1: [29,81] + [30,78] klippt. r3: [50,71] Lampe.

### healing_hut (Spital)
1. [41,36] nicht die ganze Fahnenstange wackelt. 2. [79,47] Stange/Übergang zur Flagge. 3. [57,76] Fass hoch/runter,
   Seilbefestigung bleibt (wie Kran). 4. [58,80] Element löschen.
- r1: [38,61] Pflanzen drehen nie, sind befestigt (global).

### large_house
1. [71,46] Dach zuschneiden, nicht in den Turm. 2. [71,57] Balken klippt im Turm. 3. [74,59] Fenster klippt im Turm.
4. [70,70] Stützbalken löschen. 5. [68,63] Querbalken löschen. 6. [50,70] X-Balken löschen. 7. [42,79] Lampen. 8. [66,84] Wasser animieren.
- r2: [48,80] Lampe. [39,48] löschen. [37,53] nach links. [37,66] nach links. r3: [31,62] X-Balken löschen.

### scout_post
1. [49,87] Ballon+Korb langsamer hoch/tief; Halteseil dehnt sich, Verankerung am Boden bleibt.
2. [64,74] Fenster wie Pkt 3. 3. [74,87] diese Art Fenster. 4. [40,92] Zufahrt zum Landeplatz löschen.
5. [36,87] Gehweg rund um Landeplatz mit Abstand, davon Wege zu Türen/Treppen. 6. [73,81] Erker wie bei anderen.
7. [78,88] Lampe. 8. [50,93] (ohne Text).
- r1: [80,88] Balkenproblem. r3: [37,76] Lampe.

### small_house
1. [36,54] Fenster höher (nicht im Balken). 2. [41,86] diese Zaunseite löschen.
- r1: [72,58] Fenster höher. [72,80] Ebene: gehört hinter die Balken. r3: [43,76] Lampe.

### small_quarry (Small Stone Camp)
1. [35,56] Seilanimation. 2. [28,74] alle Öffnungen beleuchten. 3. [18,50] Klippingfehler.
4. [40,85] kleine Lampe auf Säule. 5. [30,81] kleine Lampe. 6. [34,58] Lampe. 7. [65,72] Lampe.

### small_wood_camp
1. [49,77] Seilanimation. 2. [30,71] Säge löschen. 3. [87,81] Zaun bis zur Steinmauer.
- r1: [56,51] Erkerdach überstehen.

### storehouse
1. [23,83] Kran dreht nie, nur hoch/runter; Kiste richtig an Seilen; Kisten/Fässer schöner (Riemen gerade).
- r2: [51,91] r3: [64,78] Innenleben nicht überall gleich.

### trading_post
1. [76,53] Kran wackelt nicht, nur Ware. 2. [43,57] Lampe. 3. [61,39] Lampe mittig über Tür.
4. [66,76] Klipping Balken/Säule. 5. [73,72] Schild falsch animiert (darf auch statisch sein).
- r2: [15,57] Lampe. r3: [52,63] Kamin.

### training_grounds
1. [71,84] Animation realistischer. 2. [33,79] Wasser animieren.

### butcher_shop -> LÖSCHEN

## Stand 2026-12-23 (spät)
- Gewählt vom User: **Flagge 1 (Klassisch)** + **Brunnen 2 (Zwei Schalen)**; Kit `tool/blender/flag_fountain_kit.py`.
- Guild Hall damit gebacken (4 Drehungen). In den anderen Gebäuden noch die alten Flaggen/Brunnen -> Nachtlauf.
- Noch offen: alle Kit-Regeln aus Abschnitt A, alle Einzelpunkte aus Abschnitt B, Nachtlauf, SQL `delete_butcher_combat_2026-12-23.sql` anwenden.

## Stand 2026-12-25
- Nachtlauf 1 (alle 17) + Lauf 2 (small_house, small_wood_camp, large_house, scout_post, healing_hut, builder_camp, trading_post, small_quarry) gebacken, 4-Ansichten-Blaetter in docs/renders/night/sheets/.
- Kit umgesetzt: Fensterlicht pro Raum, Tuerlampen (Paar/oben), Erkerdach-Ueberstand, Standardflagge (T.banner/E.flag/plot.flag).
- Einzelpunkte umgesetzt: small_house Zaunseite (West, geraten), small_wood_camp Saege+Zaun, large_house X-Balken, scout_post Zufahrt + Ballon langsamer, healing_hut Flaggentuch + Brunnen-Eimer, builder_camp/small_quarry/trading_post Seil fest + nur Last bewegt.
- Stand 2026-12-26 (Agent "Vorschau-Gebaeude fertig"): gold_vault r1 kleine Steintreppe auf den Suedwehrgang (Truhe verschoben);
  breeding_hut Pkt 2 Wetterfahne dreht leicht (8 Posen, +-25 Grad, Stange/Ei fest), Pkt 3 Feuerholzstapel (Scheite zwischen Pfosten,
  Pultdach aus Planken); small_quarry Pkt 3 Gegengewicht haengt an zwei Eisenbaendern unter dem Arm, Pkt 2 Laternen in beiden
  Kellerboegen + beiden Durchgaengen, Pkt 4-7 Laterne ueber der Haustuer, Paar an der Decktuer, kleine Laternen auf beiden Torpfosten;
  storehouse Pkt 1 Kran dreht nicht mehr (1 Pose), Schlingen enden auf der Kistenoberkante; small_wood_camp Pkt 1 Seil oben fest,
  nur der Stamm bewegt sich (camp_kit.crane = frameRope/frameLoad); HEADROOM bei allen 8 Vorschau-Gebaeuden auf 1.0
  (leere Bildstreifen oben weg, scout_post war 68 % leer). Neu gebacken.
- Offen: Steinwege, Kamine, Zinnen, Sturz, Erker-Stuetzen, Dach-an-Dach, Balkenproblem/Klipping, Wasser-Animation, Brunnen-Standard ausserhalb Guild Hall, doppelte Tuerlampen, Live-Wappen/Avatar in Flutter, storehouse/small_wood_camp Seil, restliche Einzelpins, SQL delete_butcher_combat anwenden.

## Prüfung 2026-12-26 abends (Zoom an jeder Pin-Position, nur Standbilder)
Stand der Bilder: assets vom 26.12. vor dem Lauf ab 21:54 (Guild Hall: neu gebacken 22:35). Bewegung/Tempo wurde NICHT angesehen.
Schreibweise: Nummer = Pin in Abschnitt B (rN = Drehung).

| Gebäude | erledigt | offen | nicht beurteilbar (Bewegung oder unklar) |
|---|---|---|---|
| breeding_hut | 2, 3 | 1 (Wasser dunkel), r1 Augen, r2 Zaun/Sockel/Dach, r3 Augen | r1 Balken, r3 Klippen |
| builder_camp | r3 Flagge (Tempo offen) | 2, 3, 4, 5, r1 Fenster, r2 Fenster/Stützbalken | 1 |
| castle | - | 1 (Wasser dunkel), 4, r1 Fenster/Zinnen, r2 Sturz, r3 Fenster | 2+3 (Türlage) |
| fish_shop | 2, r1 Lampe | 1, 3, 5 | 4, r1 Tempo |
| gold_vault | r1 Treppe | r3 Kamin | - |
| guild_hall | - | 1, r1 alle drei | - |
| hatchery | - | 2, r3 Lampe | 1, r1 Klippen |
| healing_hut | 1, 2, 4 | - | 3, r1 Pflanzen |
| large_house | - | 1-8, r2 alle, r3 X-Balken | - |
| scout_post | - | 2, 3, 5, 6, 7, r3 Lampe | 1, 4, r1 Balken; 8 ohne Text |
| small_house | r3 Lampe | 1, 2 (Zaun am Pin steht noch: falsche Seite entfernt), r1 beide | - |
| small_quarry | 2-7 | - | 1 |
| small_wood_camp | 3, r1 | - | 1, 2 |
| storehouse | - | Riemen (aus 1), r2, r3 Innenleben | 1 Kran |
| trading_post | r2 Lampe | 2, 3 (Lampe mittig) | 1, 4, 5, r3 Kamin |
| training_grounds | - | 2 (Wasser) | 1 |
| building_plot | - | - | Pin ohne Text |

Neuer Befund: Wasserstrahlen/Kräuselungen sind in den Standbildern fast schwarz, teils auch in den Animations-Ebenen
(breeding_hut_anim). Ursache noch nicht geprüft (Verdacht: alle Posen deckungsgleich im Standbild; einzelne Ebenen: unklar).
Flaggen wirken deutlich dunkler als vorher.

## Stand 2026-12-27 (Nachtlauf: Fixes + alle 17 Gebäude neu gebacken)
Alle 17 ohne Fehler gebacken (4 Drehungen), `flutter test` 1770 grün / 3 übersprungen, `flutter analyze` 0 Fehler (28 Warnungen/Hinweise).
Geprüft wurden Standbilder; **Bewegung/Tempo der Animationen wurde nicht angesehen**. Die Tabelle "Prüfung 2026-12-26 abends" ist damit überholt.

Ursache dunkles Wasser / dunkle Flaggen: versteckte Flip-Book-Posen waren nur für die Kamera unsichtbar und
schluckten das indirekte Licht (jetzt `hide_render`, make_building.py + anim_pass.py).

| Gebäude | in diesem Lauf behoben | noch offen / nicht geprüft |
|---|---|---|
| breeding_hut | Wasser, Lampenpaare, r2 Zaun an die Mauer, r2 Dach an Dach | r1+r3 Augen, r2 Sockel (unklar welcher), r1 Balken, r3 Klippen |
| builder_camp | 2 Seil zum Gewicht, 4 echter Lagerraum (teils verdeckt), 5 Stützen steiler, r1 Turmfenster | 3 (unklar welcher Balken), r2 alle drei, Tempo |
| castle | 1 Wasser, Giebelfenster (Treffer auf r1/r3-Pins nicht einzeln geprüft) | 2+3 Türlage, 4 Balken, r2 Sturz, r1 Zinnen |
| fish_shop | 1 Wasser, 3 Striche, Giebelfenster, Lampen | 4 Korb, r1 Tempo |
| gold_vault | r1 Treppe (früher); r3 Kamin im Standbild unauffällig, nicht geändert | - |
| guild_hall | 1 Stützen steiler, r1 Ecksteine an allen Turmecken | - |
| hatchery | Türlampen | 1 Dachüberstand (unverändert), r1 Klippen |
| healing_hut | 1, 2, 4 (früher) | Bewegung, r1 Pflanzen |
| large_house | Turm sauber, Stützbalken weg, Lampenpaare, Trog | r2-Pins nicht einzeln geprüft |
| scout_post | 4 Zufahrt weg, 5 Ringweg um Landeplatz, Lampen am Turmbalkon | 2+3 Fensterstil, 6 Erker, 8 (ohne Text), r1 Balken, Tempo |
| small_house | 1 Fenster höher, 2 Zaunseite, r1 | r1 "Ebene hinter die Balken" |
| small_quarry / small_wood_camp | früher erledigt | Seilbewegung nicht angesehen |
| storehouse | gerade Kisten-Riemen (alle Gebäude), drei verschiedene Innenräume | Kranbewegung |
| trading_post | Türlampen | 4 Klippen, 5 Schild, r3 Kamin |
| training_grounds | Wasser | 1 Animation realistischer |
| building_plot | neu gebacken | Pin ohne Text |

Global offen: Live-Gildenwappen/Avatar auf den Flaggen (Flutter), Zinnen, Sturz, Balkenstreifen/Klippen flächendeckend.
SQL `supabase/delete_butcher_combat_2026-12-23.sql` ist weiterhin nicht angewendet.
